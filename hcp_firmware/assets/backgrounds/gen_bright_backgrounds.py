# -*- coding: utf-8 -*-
"""生成 HCP 480x480 亮丽背景图（极光 / 深海）。
运行：python gen_bright_backgrounds.py
输出：bg_aurora.png / bg_ocean.png
说明：2026-12-24 删除日落/霓虹/几何，极光去掉星点，新增深海。
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

W = H = 480


def vgrad(stops):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                f = (t - p0) / (p1 - p0) if p1 > p0 else 0
                c = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
                break
        else:
            c = stops[-1][1]
        d.line([(0, y), (W, y)], fill=c)
    return img


def soft_blobs(img, blobs, blur=55):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for cx, cy, r, col, a in blobs:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(col[0], col[1], col[2], a))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def vignette(img, strength=0.28):
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    for i in range(50):
        r = int((1 - i / 50) * 340)
        a = int(255 * (i / 50) ** 1.5 * strength)
        d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], outline=a, width=3)
    mask = mask.filter(ImageFilter.GaussianBlur(26))
    dark = Image.new("RGB", (W, H), (8, 6, 20))
    return Image.composite(img, dark, mask.point(lambda v: 255 - v))


def aurora():
    img = vgrad([(0, (16, 12, 48)), (0.5, (30, 18, 66)), (1, (12, 30, 58))])
    img = soft_blobs(img, [
        (120, 150, 200, (60, 240, 170), 150),
        (300, 110, 180, (150, 90, 255), 140),
        (240, 260, 170, (70, 200, 230), 120),
        (400, 300, 150, (255, 90, 190), 110),
    ], blur=60)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    random.seed(9)
    for _ in range(5):
        x = random.randint(60, 420)
        top = random.randint(0, 120)
        col = random.choice([(90, 255, 180), (150, 120, 255), (80, 220, 255)])
        d.line([(x, top), (x + random.randint(-60, 60), 300)],
               fill=(col[0], col[1], col[2], 55), width=random.randint(14, 30))
    layer = layer.filter(ImageFilter.GaussianBlur(22))
    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    # 2026-12-24 用户要求：极光不要星点
    return vignette(img, 0.30)


def ocean():
    img = vgrad([(0, (10, 54, 84)), (0.38, (8, 40, 68)), (0.72, (6, 26, 48)), (1, (4, 16, 32))])
    img = soft_blobs(img, [
        (140, 90, 210, (40, 190, 200), 120),
        (360, 60, 170, (60, 220, 210), 100),
        (240, 330, 200, (20, 90, 160), 110),
        (420, 430, 150, (30, 120, 140), 70),
    ], blur=60)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    random.seed(21)
    for _ in range(7):
        x = random.randint(-40, 420)
        w = random.randint(24, 60)
        skew = random.randint(60, 150)
        col = random.choice([(120, 235, 230), (90, 200, 240), (150, 245, 225)])
        d.polygon([(x, -10), (x + w, -10), (x + w + skew, 420), (x + skew, 420)], fill=(*col, 26))
    layer = layer.filter(ImageFilter.GaussianBlur(16))
    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    random.seed(5)
    for y in range(120, 480, 34):
        pts = [(x, y + math.sin(x / 48.0 + y / 70.0) * 7) for x in range(-10, W + 11, 12)]
        a = max(10, 42 - (y - 120) // 10)
        d.line(pts, fill=(140, 230, 235, a), width=2)
    layer = layer.filter(ImageFilter.GaussianBlur(2))
    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    random.seed(33)
    for _ in range(46):
        x = random.randint(20, W - 20)
        y = random.randint(30, H - 20)
        r = random.choice([1, 1, 2, 2, 3])
        a = random.randint(25, 90)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(190, 245, 250, a))
    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    return vignette(img, 0.32)


if __name__ == "__main__":
    aurora().save("bg_aurora.png")
    ocean().save("bg_ocean.png")
    print("generated: bg_aurora.png / bg_ocean.png")
