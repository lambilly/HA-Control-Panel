# -*- coding: utf-8 -*-
"""land_style 扫尾（一次性）：首层卡片统一淡描边 0x34557A。
  - 全屏蒙层 env_dim_obj / 绿色主按钮(0x2BD98B) 还原 border_width 0（不算卡片，不加描边）
  - 其余首层有底色卡片（缺 border_color 的）在 border_width 行后插入 border_color: 0x34557A
"""
import io, os, glob, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'ui_ha_control_panel')
SKIP_PREFIX = ('v2mp_', 'v2ac_', 'v2cab_', 'v2_bar_', 'hcp_line_', 'v2div_')

def mi(node):
    return {k.value: (k, v) for k, v in node.value if isinstance(k, yaml.ScalarNode)}

def sv(node):
    return node.value if isinstance(node, yaml.ScalarNode) else None

for path in sorted(glob.glob(os.path.join(UI, 'page_*.yaml'))):
    raw = io.open(path, encoding='utf-8').read()
    lines = raw.split('\n')
    root = yaml.compose(raw, Loader=yaml.SafeLoader)
    rm = mi(root)
    if 'lvgl' not in rm or not isinstance(rm['lvgl'][1], yaml.MappingNode):
        continue
    lm = mi(rm['lvgl'][1])
    if 'pages' not in lm or not isinstance(lm['pages'][1], yaml.SequenceNode):
        continue
    repl = []   # (line, col0, col1, newtext)
    ins = []    # (after_line, text)
    n_ins = n_rev = 0
    for pg in lm['pages'][1].value:
        if not isinstance(pg, yaml.MappingNode):
            continue
        pm = mi(pg)
        if 'widgets' not in pm or not isinstance(pm['widgets'][1], yaml.SequenceNode):
            continue
        for w in pm['widgets'][1].value:
            if not isinstance(w, yaml.MappingNode):
                continue
            it = mi(w)
            if len(it) != 1:
                continue
            typ, (_, spec) = next(iter(it.items()))
            if typ not in ('button', 'obj', 'slider') or not isinstance(spec, yaml.MappingNode):
                continue
            m = mi(spec)
            wid = sv(m['id'][1]) if 'id' in m else ''
            if str(wid).startswith(SKIP_PREFIX):
                continue
            if 'bg_color' not in m or 'border_width' not in m:
                continue
            if 'border_color' in m:
                continue
            bgo = sv(m['bg_opa'][1]) if 'bg_opa' in m else ''
            if str(bgo) in ('0%', 'transp', 'TRANSP', '0'):
                continue
            wv = sv(m['width'][1]) if 'width' in m else ''
            hv = sv(m['height'][1]) if 'height' in m else ''
            try:
                big = (wv and int(wv) >= 480) or (hv and int(hv) >= 480)
            except ValueError:
                big = False
            bgc = str(sv(m['bg_color'][1]) or '').lower()
            bw = m['border_width'][1]
            if str(wid) == 'env_dim_obj' or big or bgc == '0x2bd98b':
                # 还原为无边框
                if sv(bw) != '0':
                    repl.append((bw.start_mark.line, bw.start_mark.column, bw.end_mark.column, '0'))
                    n_rev += 1
                continue
            kw = m['border_width'][0]
            indent = ' ' * kw.start_mark.column
            ins.append((bw.start_mark.line, indent + 'border_color: 0x34557A'))
            n_ins += 1
    if not repl and not ins:
        continue
    for ln, c0, c1, txt in sorted(repl, key=lambda x: -x[0]):
        lines[ln] = lines[ln][:c0] + txt + lines[ln][c1:]
    for ln, txt in sorted(ins, key=lambda x: -x[0]):
        lines.insert(ln + 1, txt)
    io.open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    print(os.path.basename(path), 'insert bc:', n_ins, 'revert bw:', n_rev)
