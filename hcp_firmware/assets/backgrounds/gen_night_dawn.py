# -*- coding: utf-8 -*-
"""生成 HCP 两张新壁纸（同步自 HMP）：夜幕（近全黑微弱渐变）/ 黎明（暖紫橙日出）。
运行：python gen_night_dawn.py
输出：bg_night.png / bg_dawn.png（480×480）+ thumbs/thumb_night.png / thumb_dawn.png（142×120）
配色取自 HMP ha_mobile_panel/assets/backgrounds/bg_dawn.png 采样结果（480×320 横图），
此处按 HCP 480×480 方屏重排为竖向构图（旭日升至山脊之后）。
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
THUMBS = os.path.join(HERE, "thumbs")
S = 1.0
W = int(480 * S)
H = int(480 * S)


def lerp(c0, c1, t):
    return tuple(int(round(c0[i] + (c1[i] - c0[i]) * t)) for i in range(3))


def vgrad(stops):
    """按 [(位置 0..1, RGB), ...] 竖向渐变。"""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        c = stops[-1][1]
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                f = (t - p0) / (p1 - p0) if p1 > p0 else 0
                c = lerp(c0, c1, f)
                break
        d.line([(0, y), (W, y)], fill=c)
    return img


def night():
    """夜幕：顶部 (3,4,8) 极暗蓝黑 → 底部 (0,0,0)，几乎全黑，不抢前景卡片。"""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        t2 = 1.0 - (1.0 - t) ** 1.6
        c = lerp((3, 4, 8), (0, 0, 0), t2)
        d.line([(0, y), (W, y)], fill=c)
    return img


def dawn():
    random.seed(31)
    # 天空：深夜蓝 → 紫 → 玫红 → 橙 → 金黄（比例与 HMP 黎明一致，纵向拉长适配方屏）
    sky = vgrad([
        (0.00, (9, 19, 45)),
        (0.10, (16, 26, 58)),
        (0.24, (48, 36, 90)),
        (0.38, (120, 56, 112)),
        (0.50, (190, 84, 110)),
        (0.60, (236, 108, 104)),
        (0.70, (255, 150, 92)),
        (0.78, (255, 190, 105)),
        (0.86, (255, 224, 140)),
        (1.00, (255, 236, 170)),
    ])
    img = sky

    # 星星：上部夜空稀疏星点（避开太阳光晕）
    sx, sy = 304 * S, 336 * S
    d = ImageDraw.Draw(img)
    placed = 0
    while placed < 58:
        x = random.uniform(0, W)
        y = random.uniform(0, 185 * S)
        # 越靠下越稀疏
        if random.random() > (1.0 - 0.85 * y / (185 * S)):
            continue
        if math.hypot(x - sx, y - sy) < 130 * S:
            continue
        b = random.randint(110, 200)
        rr = random.choice([0.45, 0.5, 0.6, 0.75, 0.95])
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(b, b, min(255, b + 16)))
        placed += 1

    # 太阳光晕（径向渐变，乘性加到天空上）
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(140, 0, -1):
        r = i * S
        f = 1.0 - i / 140.0
        col = (int(255 * 0.62 * f ** 1.45), int(150 * 0.55 * f ** 1.6), int(70 * 0.45 * f ** 2.2))
        gd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(22 * S))
    from PIL import ImageChops
    img = ImageChops.add(img, glow)
    # 外围暖色柔晕（日面外圈）
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    for i in range(48, 0, -1):
        r = i * S
        a = int(130 * (1.0 - i / 48.0) ** 1.8)
        hd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 232, 150, a))
    halo = halo.filter(ImageFilter.GaussianBlur(4 * S))
    img = Image.alpha_composite(img.convert("RGBA"), halo).convert("RGB")
    d = ImageDraw.Draw(img)
    # 日面：亮黄白圆盘（略小、边界清晰）
    for i in range(26, 0, -1):
        r = i * S
        f = i / 26.0
        c = lerp((255, 255, 214), (255, 228, 122), f)
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=c)

    # 远山剪影（紫褐灰，带柔和起伏，远端在太阳处略低形成山口）
    far = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(far)
    pts = [(0, H)]
    x = 0
    while x <= W:
        y = 330 * S + math.sin(x / (90 * S) + 0.6) * 11 * S + math.sin(x / (37 * S) + 2.1) * 5 * S
        # 太阳下方压低形成缺口
        dip = math.exp(-((x - sx) / (70 * S)) ** 2) * 22 * S
        y += dip
        pts.append((x, y))
        x += 4 * S
    pts.append((W, H))
    fd.polygon(pts, fill=(83, 59, 72, 255))
    # 远山山脊受光边（极淡暖线）
    far = far.filter(ImageFilter.GaussianBlur(0.6 * S))
    img = Image.alpha_composite(img.convert("RGBA"), far).convert("RGB")

    # 近山剪影（深紫黑，盖住下部）
    near = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    nd = ImageDraw.Draw(near)
    pts = [(0, H)]
    x = 0
    while x <= W:
        y = 404 * S + math.sin(x / (120 * S) + 1.4) * 22 * S + math.sin(x / (55 * S) + 0.3) * 9 * S
        pts.append((x, y))
        x += 4 * S
    pts.append((W, H))
    nd.polygon(pts, fill=(21, 14, 30, 255))
    # 底部近全黑收尾
    near = near.filter(ImageFilter.GaussianBlur(0.8 * S))
    img = Image.alpha_composite(img.convert("RGBA"), near).convert("RGB")

    # 底部压暗（渐变到近黑，避免底部卡片区过亮）
    shade = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shade)
    for y in range(int(380 * S), H):
        a = int(150 * ((y - 380 * S) / (100 * S)) ** 1.4)
        sd.line([(0, y), (W, y)], fill=a)
    dark = Image.new("RGB", (W, H), (14, 10, 20))
    img = Image.composite(dark, img, shade.filter(ImageFilter.GaussianBlur(4 * S)))
    return img


def save_all():
    os.makedirs(THUMBS, exist_ok=True)
    for name, fn in (("night", night), ("dawn", dawn)):
        im = fn()
        im.save(os.path.join(HERE, "bg_%s.png" % name))
        th = ImageOps.fit(im, (142, 120), Image.LANCZOS)
        th.save(os.path.join(THUMBS, "thumb_%s.png" % name))
        print("generated: bg_%s.png (%dx%d) + thumb_%s.png" % (name, im.size[0], im.size[1], name))


if __name__ == "__main__":
    save_all()
