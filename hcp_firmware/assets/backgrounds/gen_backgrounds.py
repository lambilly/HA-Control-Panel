# -*- coding: utf-8 -*-
"""生成 HCP 480x480 深色背景图（星空 / 山水），供 LVGL 叠加半透明卡片。
运行：python gen_backgrounds.py
输出：bg_starry.png / bg_mountain.png（缩略图请用 ImageOps.fit 裁 142x120）
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

W = H = 480
BG_TOP = (10, 18, 34)      # 0x0A1222
BG_BOTTOM = (16, 28, 46)   # 0x101C2E


def base_gradient():
    """深蓝竖向渐变底。"""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    return img


def add_vignette(img, strength=0.55):
    """四周压暗，中心略亮，降低边缘干扰。"""
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    steps = 60
    for i in range(steps):
        r = int((1 - i / steps) * 340)
        a = int(255 * (i / steps) ** 1.6 * strength)
        d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], outline=a, width=3)
    mask = mask.filter(ImageFilter.GaussianBlur(24))
    dark = Image.new("RGB", (W, H), (4, 8, 16))
    return Image.composite(img, dark, mask.point(lambda v: 255 - v))


def starry():
    random.seed(7)
    img = base_gradient()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    # 银河带：斜向淡雾
    for i in range(120):
        x = random.randint(-100, W + 100)
        y = int(0.55 * x + random.gauss(120, 70))
        r = random.randint(30, 90)
        gd.ellipse([x - r, y - r, x + r, y + r], fill=(18, 30, 52))
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    img = Image.blend(img, Image.blend(img, glow, 0.5), 0.5)
    d = ImageDraw.Draw(img)
    # 星点
    for _ in range(280):
        x, y = random.randint(0, W), random.randint(0, H)
        r = random.choice([0.5, 0.6, 0.8, 1.0, 1.4])
        b = random.randint(120, 205)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b + 8, min(255, b + 22)))
    # 几颗亮星带十字光芒
    for _ in range(5):
        x, y = random.randint(40, W - 40), random.randint(30, H - 60)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(220, 232, 255))
        d.line([(x - 7, y), (x + 7, y)], fill=(120, 150, 190), width=1)
        d.line([(x, y - 7), (x, y + 7)], fill=(120, 150, 190), width=1)
    return add_vignette(img, 0.5)


def mountain():
    # 2026-12-26 R51：山峰重绘（圆顶主峰，见下）；R50 的 72px 余弦缓坡被用户反馈「太平」已废弃
    # 2026-12-26 R45：月亮改回灰白色；下方山峦/水面整体加亮（用户要求「适当加亮下方的山水」）
    random.seed(11)
    img = base_gradient()
    d = ImageDraw.Draw(img)
    mx, my = 360, 110
    # 层叠山峦（比旧版提亮，下方山体不再沉入底色）
    # R51：不规则的圆顶山峰——每层 2~3 座主峰（位置/高度/左右坡宽各自随机错开），山体剖面 h*(1-(d/w)^1.6)
    #      峰顶圆润（导数=0）不陡尖、两侧渐陡像真山，谷底再叠轻缓起伏；替换 R50 过于平板的正弦缓坡
    # R57：用户定稿「山峰还是改回第一版」——恢复最初山水壁纸的三层随机起伏山脊：
    #      每 24px 采样一点，y = base_y + randint(-45,25) + 18*sin(x/70)，三层基线 300/350/400（seed 11）；
    #      R50–R56 的余弦缓坡 / 圆顶主峰 / 五峰错落全部废弃；颜色沿用 R45 提亮后的三层蓝
    layers = [
        (300, (38, 62, 96)),
        (350, (30, 51, 80)),
        (400, (22, 41, 66)),
    ]
    for base_y, color in layers:
        pts = [(0, H)]
        x = 0
        while x <= W:
            y = base_y + random.randint(-45, 25) + int(18 * math.sin(x / 70))
            pts.append((x, y))
            x += 24
        pts.append((W, H))
        d.polygon(pts, fill=color)
    # 水面倒影微光（提亮）
    for y in range(430, H, 6):
        col = (46, 74, 112) if (y // 6) % 2 else (34, 56, 88)
        d.line([(random.randint(0, 120), y), (random.randint(250, W), y)],
               fill=col, width=1)
    img = add_vignette(img, 0.36)
    # R52/R53：左上部天空稀疏星星（约 18 颗，避开月亮及光晕；亮度柔和，不抢月亮；用户更正：右上→左上）
    d = ImageDraw.Draw(img)
    random.seed(52)
    placed = 0
    while placed < 18:
        sx = random.randint(6, 285)
        sy = random.randint(6, 198)
        if math.hypot(sx - mx, sy - my) < 52:
            continue
        b = random.randint(118, 196)
        rr = random.choice([0.6, 0.7, 0.9, 1.2])
        d.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=(b, b + 8, min(255, b + 20)))
        placed += 1
    # 月亮：在暗角之后叠加；灰白色（2026-12-24 曾改橙黄，12-26 用户要求改回原灰白）
    # R50：月晕共三圈（内圈 r22 / 中圈 r46 / 外圈 r68，r82 淡出归零），按半径线性过渡，颜色自然渐变不出现硬边
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gpx = glow.load()
    for yy in range(max(0, my - 84), min(H, my + 85)):
        for xx in range(max(0, mx - 84), min(W, mx + 85)):
            dd = math.hypot(xx - mx, yy - my)
            if dd <= 22:
                a = 112.0
            elif dd <= 46:
                a = 112.0 + (62.0 - 112.0) * (dd - 22) / 24.0
            elif dd <= 68:
                a = 62.0 + (24.0 - 62.0) * (dd - 46) / 22.0
            elif dd <= 82:
                a = 24.0 * (1.0 - (dd - 68) / 14.0)
            else:
                a = 0.0
            if a > 0.4:
                gpx[xx, yy] = (130, 134, 139, int(round(a)))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(img)
    d.ellipse([mx - 18, my - 18, mx + 18, my + 18], fill=(127, 130, 136))
    d.ellipse([mx - 13, my - 14, mx + 9, my + 10], fill=(138, 140, 143))
    return img


if __name__ == "__main__":
    starry().save("bg_starry.png")
    mountain().save("bg_mountain.png")
    print("generated: bg_starry.png / bg_mountain.png")
