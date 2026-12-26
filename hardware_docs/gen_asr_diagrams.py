# -*- coding: utf-8 -*-
"""生成 ASRPRO 接线放大标注图（大字高对比版，方便 51 岁老花眼查看）

来源：hardware_docs/png_lcd/page.png/page-0001.png（厂家原理图 YuYue LCD V1.0 高分辨率渲染）
输出：hardware_docs/ASRPRO接线大图/*.png（4 张）+ index.html（大图说明页）
用法：python hardware_docs/gen_asr_diagrams.py
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, 'png_lcd', 'page.png', 'page-0001.png')
OUT = os.path.join(HERE, 'ASRPRO接线大图')
FONT_CN = os.path.join(ROOT, 'hcp_firmware', 'fonts', 'NotoSansSC-SemiBold.ttf')

RED = (215, 25, 25)
BLU = (15, 70, 180)
GRN = (0, 135, 60)
BLK = (15, 15, 15)
YELBG = (255, 245, 185)

W = 1700


def font(sz):
    return ImageFont.truetype(FONT_CN, sz)


def new_canvas(title, sub, h=1120):
    im = Image.new('RGB', (W, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 168], fill=(18, 38, 78))
    d.text((40, 16), title, font=font(58), fill=(255, 255, 255))
    d.text((40, 100), sub, font=font(33), fill=(255, 230, 120))
    return im, d


def strip(box, zoom):
    src = Image.open(SRC).convert('RGB')
    c = src.crop(box)
    return c.resize((int(c.width * zoom), int(c.height * zoom)), Image.LANCZOS)


def pt(absxy, box, zoom, at):
    return (at[0] + (absxy[0] - box[0]) * zoom, at[1] + (absxy[1] - box[1]) * zoom)


def ring(d, center, rx, ry, color=RED, width=10):
    d.ellipse([center[0] - rx, center[1] - ry, center[0] + rx, center[1] + ry],
              outline=color, width=width)


def box_round(d, absrect, box, zoom, at, color=RED, pad=18, width=10, radius=26):
    l, t, r, b = absrect
    x0, y0 = pt((l, t), box, zoom, at)
    x1, y1 = pt((r, b), box, zoom, at)
    d.rounded_rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], radius=radius, outline=color, width=width)


def arrow(d, p1, p2, color=RED, width=10):
    d.line([p1, p2], fill=color, width=width)
    ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    L = 34
    for da in (2.55, -2.55):
        d.line([p2, (p2[0] + L * math.cos(ang + da), p2[1] + L * math.sin(ang + da))],
               fill=color, width=width)


def card(d, xy, lines):
    x, y = xy
    pad = 20
    w = 0
    h = 0
    for text, sz, col in lines:
        f = font(sz)
        l, t, r, b = d.textbbox((0, 0), text, font=f)
        w = max(w, r - l)
        h += (b - t) + 8
    box = (x, y, x + w + pad * 2, y + h + pad * 2 - 8)
    d.rounded_rectangle(box, radius=20, fill=(255, 255, 255), outline=BLK, width=6)
    cy = y + pad
    for text, sz, col in lines:
        f = font(sz)
        l, t, r, b = d.textbbox((0, 0), text, font=f)
        d.text((x + pad - l, cy - t), text, font=f, fill=col)
        cy += (b - t) + 8
    return box


def footer(d, lines, y):
    """黄色提示条，多行自动换行；自动缩到能塞进 W-80"""
    if isinstance(lines, str):
        lines = [lines]
    sz = 32
    while True:
        widths = []
        for ln in lines:
            f = font(sz)
            l, t, r, b = d.textbbox((0, 0), ln, font=f)
            widths.append((r - l, b - t))
        if max(w for w, _ in widths) <= W - 110 or sz <= 24:
            break
        sz -= 2
    line_h = max(h for _, h in widths) + 14
    total_h = line_h * len(lines) + 26
    d.rounded_rectangle([36, y, W - 36, y + total_h], radius=16, fill=YELBG, outline=(190, 130, 0), width=4)
    cy = y + 15
    for ln, (w, h) in zip(lines, widths):
        f = font(sz)
        d.text((56, cy), ln, font=f, fill=BLK)
        cy += line_h
    return y + total_h


def fig1():
    """拆 R9 / R14"""
    im, d = new_canvas('第一步：拆掉 R9 和 R14（两颗 0Ω 小电阻）',
                       '先找到芯片 U4（写着 THVD1406，蓝色方框）→ 它左边上下两颗就是 R9、R14')
    box = (930, 660, 1140, 802)
    z = 4.6
    at = (44, 250)
    im.paste(strip(box, z), at)
    # 高亮：R9（上）/ R14（下）——坐标由原理图网格核对
    box_round(d, (963, 680, 1020, 712), box, z, at, RED, 16, 10)
    box_round(d, (963, 737, 1020, 769), box, z, at, RED, 16, 10)
    c9 = pt((991, 696), box, z, at)
    c14 = pt((991, 753), box, z, at)
    c1 = card(d, (1040, 230), [('① 拆掉 R9', 60, RED), ('就是上面这颗 0Ω 电阻', 38, BLK)])
    arrow(d, (1040, (c1[1] + c1[3]) // 2), (c9[0] + 170, c9[1]), RED, 12)
    c2 = card(d, (1040, 470), [('② 拆掉 R14', 60, RED), ('就是下面这颗 0Ω 电阻', 38, BLK)])
    arrow(d, (1040, (c2[1] + c2[3]) // 2), (c14[0] + 170, c14[1]), RED, 12)
    card(d, (1040, 760), [('拆法：烙铁头轮流加热电阻两端，', 34, BLK),
                         ('用镊子夹走；两个焊盘之间不能连锡。', 34, BLK),
                         ('R13（5.1K）夹在中间，不要拆错。', 34, (170, 90, 0))])
    footer(d, ['原理图放大（不是实物照片）：实物上先找 U4 芯片（在 RS485 接线端子旁边），它左边紧挨着的两颗小电阻，',
               '电阻旁白字印着 R9 / R14，两颗都要拆。'], 985)
    return im


def fig2():
    """U1 38/39 脚焊信号线"""
    im, d = new_canvas('第二步：焊 2 根信号线（U1 的 38 脚、39 脚）',
                       'U1 = ESP32-S3 模块（板上带金属屏蔽罩、贴着板边天线的那块大模块）', 900)
    box = (452, 236, 616, 312)
    z = 4.6
    at = (44, 250)
    im.paste(strip(box, z), at)
    # 圈住模块丝印的 39 / 38 脚号（不是旁边的文字）
    box_round(d, (564, 247, 608, 269), box, z, at, BLU, 10, 10)
    box_round(d, (564, 271, 608, 291), box, z, at, RED, 10, 10)
    c1 = card(d, (860, 220), [('38 脚 = IO2（UART1_TX）', 38, RED),
                               ('→ 接 ASRPRO 的 15 脚 PB6（RX）', 33, BLK)])
    arrow(d, (860, (c1[1] + c1[3]) // 2), (800, 250 + (282 - 236) * z), RED, 12)
    c2 = card(d, (860, 480), [('39 脚 = IO1（UART1_RX）', 38, BLU),
                               ('→ 接 ASRPRO 的 16 脚 PB5（TX）', 33, BLK)])
    arrow(d, (860, (c2[1] + c2[3]) // 2), (800, 250 + (259 - 236) * z), BLU, 12)
    footer(d, ['交叉接：ESP 的 TX（38 脚）接 ASR 的 RX（15 脚）；ESP 的 RX（39 脚）接 ASR 的 TX（16 脚）。',
               '两根线不要接反、不要碰在一起；也可以直接焊在 R9 / R14 靠 ESP 一侧的焊盘上（同一个点）。'], 640)
    return im


def fig3():
    """5V / GND 取电"""
    im, d = new_canvas('第三步：接 5V 和 GND（在 C45 电容上取电）',
                       'C45 是 U9 芯片右边那颗 22uF 电容；“VIN_5V” 那个黑点就是 5V', 1100)
    box = (350, 1345, 470, 1485)
    z = 5
    at = (44, 240)
    im.paste(strip(box, z), at)
    p5 = pt((410, 1382), box, z, at)
    pg = pt((407, 1464), box, z, at)
    ring(d, p5, 105, 58, RED, 10)
    ring(d, pg, 105, 58, BLU, 10)
    c1 = card(d, (760, 220), [('5V：接 C45 正极', 56, RED),
                              ('（VIN_5V 那个黑点，电容上面那根脚）', 34, BLK),
                              ('→ 接 ASRPRO 的 17 脚 5V', 40, BLK)])
    arrow(d, (760, (c1[1] + c1[3]) // 2), (p5[0] + 110, p5[1]), RED, 12)
    c2 = card(d, (760, 560), [('GND：接 C45 负极', 56, BLU),
                              ('（电容下面那根脚，也就是地线）', 34, BLK),
                              ('→ 接 ASRPRO 的 18 脚 GND', 40, BLK)])
    arrow(d, (760, (c2[1] + c2[3]) // 2), (pg[0] + 110, pg[1]), BLU, 12)
    card(d, (760, 850), [('C40 / C41 的正极也是 5V，可任选一处；地线任意 GND 焊盘都行', 30, BLK)])
    footer(d, ['只接 VIN_5V（5V）！不要接 24V，也不要接 3.3V。调试建议用 24V 或 5V/2A 电源（USB 口 500mA 可能不够）。'], 975)
    return im


def fig4():
    """总接线示意"""
    Wt, H = 1700, 1010
    im = Image.new('RGB', (Wt, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, Wt, 130], fill=(18, 38, 78))
    d.text((40, 30), '总接线：HCP 面板  ⇄  ASRPRO 核心板（一共只接 4 根线）', font=font(56), fill=(255, 255, 255))

    d.rounded_rectangle([50, 190, 610, 880], radius=24, outline=BLU, width=8, fill=(238, 245, 255))
    d.text((90, 210), 'HCP 面板（ESP32-S3）', font=font(40), fill=BLU)
    d.text((90, 310), 'IO2 / 38 脚  TX', font=font(50), fill=RED)
    d.text((90, 440), 'IO1 / 39 脚  RX', font=font(50), fill=BLU)
    d.text((90, 570), 'C45 正极 = 5V', font=font(50), fill=GRN)
    d.text((90, 700), 'C45 负极 = GND', font=font(50), fill=BLK)

    d.rounded_rectangle([1090, 190, 1650, 880], radius=24, outline=(170, 80, 20), width=8, fill=(255, 246, 236))
    d.text((1130, 210), 'ASRPRO 核心板 V1.1', font=font(40), fill=(170, 80, 20))
    d.text((1140, 310), '15 脚  PB6（RX）', font=font(50), fill=RED)
    d.text((1140, 440), '16 脚  PB5（TX）', font=font(50), fill=BLU)
    d.text((1140, 570), '17 脚  5V', font=font(50), fill=GRN)
    d.text((1140, 700), '18 脚  GND', font=font(50), fill=BLK)

    arrow(d, (620, 345), (1080, 345), RED, 14)
    arrow(d, (1080, 475), (620, 475), BLU, 14)
    arrow(d, (620, 605), (1080, 605), GRN, 14)
    arrow(d, (620, 735), (1080, 735), BLK, 14)
    d.text((50, 930), '记住：TX 和 RX 要交叉（TX→RX、RX→TX）；5V / GND 不能接反；电平 3.3V 直连，不用转换板。',
           font=font(36), fill=BLK)
    return im


def html_page():
    steps = [
        ('1_拆电阻_R9_R14.png', '① 拆掉 R9、R14 两颗 0Ω 电阻（U4 芯片左边）'),
        ('2_信号线_U1引脚38_39.png', '② 焊 2 根信号线：38 脚 IO2 → ASR 15 脚 PB6；39 脚 IO1 → ASR 16 脚 PB5'),
        ('3_5V_GND_取电.png', '③ 接 5V（C45 正极 VIN_5V）和 GND（C45 负极）→ ASR 17 脚 5V、18 脚 GND'),
        ('4_总接线图.png', '④ 总接线对照（4 根线）'),
    ]
    cards = '\n'.join(
        f'<section class="step"><h2>{t}</h2>'
        f'<a href="{fn}" target="_blank"><img src="{fn}" alt="{t}"></a>'
        f'<div class="zoomtip">点图片可单独放大查看（浏览器里 Ctrl + 滚轮 再放大）</div></section>'
        for fn, t in steps)
    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>HCP · ASRPRO 接线大图</title>
<style>
  body{{margin:0;background:#0e1626;color:#f2f7ff;font-family:"Microsoft YaHei","PingFang SC",sans-serif;font-size:22px;line-height:1.7}}
  .wrap{{max-width:1280px;margin:0 auto;padding:24px 20px 60px}}
  h1{{font-size:40px;margin:10px 0 6px}}
  .sub{{font-size:22px;color:#ffd76a;margin-bottom:18px}}
  .warn{{background:#3a1d1d;border:3px solid #d73535;border-radius:14px;padding:16px 20px;font-size:24px;margin:18px 0 30px}}
  .warn b{{color:#ff8b8b}}
  .step{{background:#14233c;border:2px solid #2a5a8c;border-radius:18px;padding:18px 20px 14px;margin:26px 0}}
  .step h2{{font-size:30px;margin:0 0 14px;color:#9fd6ff;line-height:1.4}}
  .step img{{width:100%;height:auto;border-radius:12px;display:block;background:#fff;cursor:zoom-in}}
  .zoomtip{{font-size:18px;color:#8fb0d4;margin-top:10px}}
  .flow{{background:#102a1e;border:2px solid #2b8a5a;border-radius:16px;padding:16px 22px;margin:20px 0;font-size:24px}}
  .flow b{{color:#8fe8b8}}
  footer{{font-size:18px;color:#8fa6c4;margin-top:36px}}
</style></head><body><div class="wrap">
<h1>HCP 面板接 ASRPRO 语音模块 · 拆线 / 接线大图</h1>
<div class="sub">图为厂家原理图局部放大（非实物照片）。每张图只标一件事，照着做就行。</div>
<div class="warn"><b>动手前必看：</b>先拔掉电源和 USB；烙铁温度 330~350℃；拆完电阻后两个焊盘不要连锡；<br>接线顺序：<b>先拆 R9、R14 → 再焊 TX/RX 两根线 → 最后接 5V / GND</b>；烧录 ASRPRO 程序时要先拔掉这两根信号线。</div>
<div class="flow"><b>4 根线一句话：</b>38 脚→15 脚、39 脚→16 脚、C45 正极→17 脚、C45 负极→18 脚。</div>
{cards}
<footer>生成脚本：hardware_docs/gen_asr_diagrams.py · 文字版教程见 hardware_docs/HCP_实板引脚核对.md 「ASRPRO 落地教程」一节</footer>
</div></body></html>'''
    return html


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in [('1_拆电阻_R9_R14.png', fig1), ('2_信号线_U1引脚38_39.png', fig2),
                     ('3_5V_GND_取电.png', fig3), ('4_总接线图.png', fig4)]:
        im = fn()
        im.save(os.path.join(OUT, name))
        print('OK', name, im.size)
    with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(html_page())
    print('OK index.html')


if __name__ == '__main__':
    main()
