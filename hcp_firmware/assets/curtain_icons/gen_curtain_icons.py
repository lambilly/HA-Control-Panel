"""扁平矢量风窗帘/百叶插画（参考图配色与描边风格）→ SVG → 透明 PNG。

按房间出图（2026-12-25 用户定稿配色）：
  0 餐厅 布帘·蓝       1 书房 百叶·豆绿   2 主卧 布帘·紫
  3 次卧 百叶·粉       4 阳台左 布帘·黄   5 阳台右 布帘·黄
每个房间两张（open/closed），产物 preview/bg/cab_{0..5}_{open,closed}.png

用法：python assets/curtain_icons/gen_curtain_icons.py
"""
import os
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT_PNG = os.path.join(ROOT, 'preview', 'bg')
SVG_DIR = os.path.join(HERE, 'svg')
EDGE = [r'C://Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C://Program Files\Microsoft\Edge\Application\msedge.exe']
W, H, SCALE = 440, 400, 2

# 窗框/玻璃/窗帘杆沿用参考图配色；布艺按色系成组
BASE = {
    'rod_out': '#6A411F', 'rod': '#B5773F', 'fin': '#C98F52',
    'frame': '#97A3B8', 'frame_out': '#67738A', 'glass': '#CFE7FB', 'glint': '#E8F5FF',
    'sill': '#DDE4EF', 'sill_sh': '#A9B4C6', 'ring': '#F4EFF0', 'ring_out': '#6E7A90',
}

def _pal(fab, out, fold, hi, sh, tie, tie_out, slat=None, slat_out=None, slat_hi=None, rail=None, rail_out=None, back=None, cord=None):
    return dict(fab=fab, fab_out=out, fab_fold=fold, fab_hi=hi, fab_sh=sh, tie=tie, tie_out=tie_out,
                slat=slat or fab, slat_out=slat_out or out, slat_hi=slat_hi or hi,
                rail=rail or fold, rail_out=rail_out or tie_out, back=back or out, cord=cord or '#FFF0F2')

PAL = {
    'red':    _pal('#F05560', '#8E1F2A', '#D63B48', '#F79AA1', '#DE4450', '#C22E3B', '#7A1A25',
                   slat='#F25C66', slat_out='#8E1F2A', slat_hi='#F9A3A9', rail='#D63B48', rail_out='#7A1A25', back='#6B151F', cord='#FFE6E8'),
    'green':  _pal('#8FCB90', '#3F7C49', '#67AC6D', '#C6E8C6', '#77B67B', '#5F9E66', '#356A3E',
                   slat='#93CD94', slat_out='#3F7C49', slat_hi='#C9EBC9', rail='#6DB273', rail_out='#356A3E', back='#2F5F38', cord='#ECFBEC'),
    'purple': _pal('#A57BEA', '#4E3391', '#8A5FD4', '#CDB4F6', '#9468DC', '#7D52CC', '#452C86'),
    'pink':   _pal('#F59BB2', '#A24E68', '#DC7D97', '#FBCBD8', '#E88BA3', '#D5708C', '#8A3F58',
                   slat='#F7A5BA', slat_out='#A24E68', slat_hi='#FCD3DE', rail='#E2839D', rail_out='#8A3F58', back='#7A3449', cord='#FFE8EE'),
    'yellow': _pal('#F7CE5B', '#A6761A', '#E0AC33', '#FCE7A4', '#EBBF49', '#D9A22B', '#8F6414'),
    'blue':   _pal('#6F9BF0', '#2C56A8', '#4E7BD8', '#A6C4FA', '#5C88E4', '#4470CF', '#274B97'),
}

# 槽位 12..17 → 房间、帘型（cloth=布帘 shutter=百叶）、颜色
# R36：12 张改 2 套 —— 布帘（餐厅蓝）供 餐厅/主卧/阳台左/阳台右；百叶（书房绿）供 书房/次卧
ROOMS = [
    ('cloth', '餐厅/主卧/阳台左/阳台右', 'cloth', 'blue'),
    ('blind', '书房/次卧', 'shutter', 'green'),
]

C = dict(BASE, **PAL['red'])

SW = 3.5


def window_group():
    """窗框 + 玻璃 + 窗棂 + 窗台（布帘/百叶共用）"""
    return f'''
  <g id="window">
    <rect x="96" y="62" width="248" height="268" rx="6" fill="{C['frame']}" stroke="{C['frame_out']}" stroke-width="{SW}"/>
    <rect x="108" y="74" width="224" height="240" rx="2" fill="{C['glass']}" stroke="{C['frame_out']}" stroke-width="2.5"/>
    <clipPath id="glassclip"><rect x="110" y="76" width="220" height="236" rx="2"/></clipPath>
    <g clip-path="url(#glassclip)" fill="{C['glint']}" opacity="0.85">
      <path d="M 150,70 L 196,70 L 112,318 L 108,318 Z" transform="rotate(0)"/>
      <path d="M 206,70 L 222,70 L 138,318 L 124,318 Z" opacity="0.7"/>
    </g>
    <rect x="216.5" y="74" width="7" height="240" fill="{C['frame']}" stroke="{C['frame_out']}" stroke-width="2.5"/>
    <rect x="108" y="152" width="224" height="7" fill="{C['frame']}" stroke="{C['frame_out']}" stroke-width="2.5"/>
    <rect x="108" y="234" width="224" height="7" fill="{C['frame']}" stroke="{C['frame_out']}" stroke-width="2.5"/>
    <rect x="86" y="330" width="268" height="15" rx="4" fill="{C['sill']}" stroke="{C['frame_out']}" stroke-width="{SW}"/>
    <rect x="94" y="345" width="252" height="7" rx="3.5" fill="{C['sill_sh']}" stroke="{C['frame_out']}" stroke-width="2.5"/>
  </g>'''


def rod_group(rings):
    """窗帘杆：rings 为挂环 x 坐标列表（画在杆后，露出上下半圈）"""
    out = ['<g id="rod">']
    for x in rings:
        out.append(f'<circle cx="{x}" cy="36" r="7" fill="{C["ring"]}" stroke="{C["ring_out"]}" stroke-width="2.5"/>')
    out.append(f'<line x1="34" y1="36" x2="406" y2="36" stroke="{C["rod_out"]}" stroke-width="11" stroke-linecap="round"/>')
    out.append(f'<line x1="34" y1="36" x2="406" y2="36" stroke="{C["rod"]}" stroke-width="5.5" stroke-linecap="round"/>')
    for cx in (34, 406):
        out.append(f'<circle cx="{cx}" cy="36" r="11" fill="{C["fin"]}" stroke="{C["rod_out"]}" stroke-width="{SW}"/>')
        out.append(f'<circle cx="{cx - 3}" cy="32" r="2.6" fill="#F3D3A6" opacity="0.9"/>')
    out.append('</g>')
    return '\n  '.join(out)


def cloth_open():
    # 左幅：上沿 y=41，绑带收腰 y≈236，下摆略外扩
    left = f'''
    <path d="M 62,41 L 160,41 C 112,112 104,176 100,236 C 108,278 122,322 132,356
             C 106,370 68,372 48,352 C 44,312 58,278 66,236 C 54,190 52,110 62,41 Z"
          fill="{C['fab']}" stroke="{C['fab_out']}" stroke-width="{SW}" stroke-linejoin="round"/>
    <g fill="none" stroke="{C['fab_fold']}" stroke-width="3" stroke-linecap="round">
      <path d="M 84,43 C 78,110 82,180 86,226"/>
      <path d="M 112,43 C 104,120 98,180 93,228"/>
      <path d="M 136,43 C 126,120 112,180 100,230"/>
      <path d="M 68,246 C 64,285 60,320 58,350"/>
      <path d="M 84,246 C 84,290 88,325 94,360"/>
      <path d="M 98,246 C 108,290 116,325 122,352"/>
    </g>
    <g fill="none" stroke="{C['fab_hi']}" stroke-width="2.6" stroke-linecap="round" opacity="0.9">
      <path d="M 74,246 C 69,285 67,318 66,346"/>
      <path d="M 126,50 C 116,110 106,170 96,214"/>
    </g>
    <path d="M 64,224 L 104,230 Q 110,232 108,240 L 106,246 Q 104,250 98,248 L 60,240 Q 56,236 58,230 Z"
          fill="{C['tie']}" stroke="{C['tie_out']}" stroke-width="3" stroke-linejoin="round"/>
    <path d="M 72,226 L 70,244" fill="none" stroke="{C['tie_out']}" stroke-width="2" opacity="0.55"/>
    <path d="M 92,231 L 90,248" fill="none" stroke="{C['tie_out']}" stroke-width="2" opacity="0.55"/>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  {window_group()}
  {rod_group([70, 90, 110, 130, 150, 290, 310, 330, 350, 370])}
  <g id="curtain">{left}
  </g>
  <g id="curtain-r" transform="translate(440,0) scale(-1,1)">{left}
  </g>
</svg>'''


def cloth_closed():
    # 合拢：两幅并排盖满窗，下摆略宽过窗台；褶皱=柔影宽带 + 细折线 + 少量高光
    left_lines = [(110, 104, 106, 100), (140, 134, 137, 146), (172, 166, 164, 180), (200, 196, 195, 204)]
    right_lines = [(330, 336, 334, 342), (300, 306, 303, 294), (268, 274, 276, 260), (240, 244, 245, 236)]
    shade = ''
    for x0, x1, x2, x3 in left_lines + right_lines:
        shade += (f'<path d="M {x0},42 C {x1},140 {x2},270 {x3},366" fill="none" '
                  f'stroke="{C["fab_sh"]}" stroke-width="15" opacity="0.5" stroke-linecap="butt"/>')
    lines = ''
    for x0, x1, x2, x3 in left_lines + right_lines:
        lines += f'<path d="M {x0},42 C {x1},140 {x2},270 {x3},364" fill="none" stroke="{C["fab_fold"]}" stroke-width="2.8" stroke-linecap="round"/>'
    lines += f'<path d="M 220,42 C 215,140 224,270 221,372" fill="none" stroke="{C["fab_out"]}" stroke-width="3" stroke-linecap="round"/>'
    highs = ''.join(
        f'<path d="M {x},50 C {x - 4},140 {x - 4},260 {x + 3},352" fill="none" stroke="{C["fab_hi"]}" stroke-width="2.6" stroke-linecap="round" opacity="0.85"/>'
        for x in (124, 156, 186, 254, 284, 316))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  {window_group()}
  {rod_group([102, 122, 142, 162, 182, 202, 220, 238, 258, 278, 298, 318, 338])}
  <g id="curtain">
    <path d="M 92,41 L 348,41 C 352,150 356,270 356,360
             C 340,370 322,364 304,368 C 280,374 260,366 240,370
             C 232,372 228,372 220,372 C 212,372 208,372 200,370
             C 180,366 160,374 136,368 C 118,364 100,370 84,360
             C 84,270 88,150 92,41 Z"
          fill="{C['fab']}" stroke="{C['fab_out']}" stroke-width="{SW}" stroke-linejoin="round"/>
    {shade}
    <!-- 右幅压在左幅上：合缝左侧留一道布影 -->
    <path d="M 220,42 C 216,140 224,270 221,372 L 206,372 C 204,270 200,140 206,42 Z"
          fill="{C['fab_sh']}" opacity="0.55"/>
    {lines}
    {highs}
  </g>
  <g id="rod-front">
    <line x1="34" y1="36" x2="406" y2="36" stroke="{C['rod_out']}" stroke-width="11" stroke-linecap="round"/>
    <line x1="34" y1="36" x2="406" y2="36" stroke="{C['rod']}" stroke-width="5.5" stroke-linecap="round"/>
    <circle cx="34" cy="36" r="11" fill="{C['fin']}" stroke="{C['rod_out']}" stroke-width="{SW}"/>
    <circle cx="406" cy="36" r="11" fill="{C['fin']}" stroke="{C['rod_out']}" stroke-width="{SW}"/>
    <circle cx="31" cy="32" r="2.6" fill="#F3D3A6" opacity="0.9"/>
    <circle cx="403" cy="32" r="2.6" fill="#F3D3A6" opacity="0.9"/>
  </g>
</svg>'''


def shutter_closed():
    slats = []
    y = 76
    n = 13
    pitch = 238.0 / n
    for i in range(n):
        yy = y + i * pitch
        slats.append(
            f'<rect x="109" y="{yy:.1f}" width="222" height="12" rx="5.5" fill="{C["slat"]}" stroke="{C["slat_out"]}" stroke-width="2.5"/>'
            f'<line x1="122" y1="{yy + 3.2:.1f}" x2="318" y2="{yy + 3.2:.1f}" stroke="{C["slat_hi"]}" stroke-width="2" stroke-linecap="round" opacity="0.9"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  {window_group()}
  <g id="shutter">
    <rect x="108" y="74" width="224" height="242" fill="{C['back']}"/>
    {''.join(slats)}
    <rect x="148" y="74" width="5" height="242" fill="{C['cord']}" opacity="0.9"/>
    <rect x="287" y="74" width="5" height="242" fill="{C['cord']}" opacity="0.9"/>
    <rect x="107" y="312" width="226" height="15" rx="5.5" fill="{C['rail']}" stroke="{C['rail_out']}" stroke-width="3"/>
    <rect x="102" y="58" width="236" height="19" rx="5.5" fill="{C['rail']}" stroke="{C['rail_out']}" stroke-width="{SW}"/>
    <path d="M 330,76 L 330,196" fill="none" stroke="{C['cord']}" stroke-width="3" stroke-linecap="round"/>
    <rect x="325" y="196" width="10" height="20" rx="5" fill="#F4F2FF" stroke="{C['rail_out']}" stroke-width="2.5"/>
  </g>
</svg>'''


def shutter_open():
    slats = []
    for i in range(5):
        yy = 80 + i * 12.6
        slats.append(
            f'<rect x="109" y="{yy:.1f}" width="222" height="11" rx="5" fill="{C["slat"]}" stroke="{C["slat_out"]}" stroke-width="2.5"/>'
            f'<line x1="122" y1="{yy + 3:.1f}" x2="318" y2="{yy + 3:.1f}" stroke="{C["slat_hi"]}" stroke-width="2" stroke-linecap="round" opacity="0.9"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  {window_group()}
  <g id="shutter">
    {''.join(slats)}
    <rect x="107" y="143" width="226" height="15" rx="5.5" fill="{C['rail']}" stroke="{C['rail_out']}" stroke-width="3"/>
    <path d="M 152,78 L 152,146 M 288,78 L 288,146" fill="none" stroke="{C['cord']}" stroke-width="3" stroke-linecap="round"/>
    <path d="M 152,150 L 152,176 M 288,150 L 288,176" fill="none" stroke="{C['cord']}" stroke-width="2.5" stroke-linecap="round" opacity="0.65"/>
    <rect x="102" y="58" width="236" height="19" rx="5.5" fill="{C['rail']}" stroke="{C['rail_out']}" stroke-width="{SW}"/>
    <path d="M 330,76 L 330,176" fill="none" stroke="{C['cord']}" stroke-width="3" stroke-linecap="round"/>
    <rect x="325" y="176" width="10" height="20" rx="5" fill="#F4F2FF" stroke="{C['rail_out']}" stroke-width="2.5"/>
  </g>
</svg>'''


def render(svg_path, png_path):
    exe = next(p for p in EDGE if os.path.exists(p))
    prof = tempfile.mkdtemp(prefix='hcp_edge_')
    url = 'file:///' + svg_path.replace('\\', '/')
    cmd = [exe, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
           '--default-background-color=00000000', '--force-device-scale-factor=%d' % SCALE,
           '--window-size=%d,%d' % (W, H), '--user-data-dir=' + prof,
           '--screenshot=' + png_path, url]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    shutil.rmtree(prof, ignore_errors=True)
    if not os.path.exists(png_path):
        raise RuntimeError('render failed: %s\n%s' % (svg_path, r.stderr[-800:]))


def main():
    os.makedirs(SVG_DIR, exist_ok=True)
    os.makedirs(OUT_PNG, exist_ok=True)
    for old in list(os.listdir(SVG_DIR)) if os.path.isdir(SVG_DIR) else []:
        if old.startswith('cab_'):
            os.remove(os.path.join(SVG_DIR, old))
    for fn in os.listdir(OUT_PNG):
        if fn.startswith('cab_'):
            os.remove(os.path.join(OUT_PNG, fn))
    for tag, room, kind, col in ROOMS:
        C.clear()
        C.update(BASE)
        C.update(PAL[col])
        for state, svg in (('open', cloth_open() if kind == 'cloth' else shutter_open()),
                           ('closed', cloth_closed() if kind == 'cloth' else shutter_closed())):
            name = 'cab_%s_%s' % (tag, state)
            sp = os.path.join(SVG_DIR, name + '.svg')
            with open(sp, 'w', encoding='utf-8') as f:
                f.write(svg)
            pp = os.path.join(OUT_PNG, name + '.png')
            render(sp, pp)
            print('OK', name, room, kind, col, os.path.getsize(pp))


if __name__ == '__main__':
    main()
