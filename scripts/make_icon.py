#!/usr/bin/env python3
"""Draws the addon-list icon (128x128) and the minimap button icon (64x64) into Textures/.
Crossed swords over a small shield on a deep teal field. Needs Pillow:  python3 scripts/make_icon.py
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SS = 4  # supersampling

OUT = (14, 20, 30)
GOLD = (245, 196, 52)
GOLD_D = (176, 120, 20)
STEEL = (214, 224, 238)
STEEL_D = (120, 136, 160)
TEAL = (24, 120, 140)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def sword(d, cx, cy, ang, length, w):
    """a sword centred on (cx,cy) pointing along `ang` (degrees, 0 = right)"""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux

    def P(t, s):
        return (cx + ux * t + px * s, cy + uy * t + py * s)

    half = length / 2
    # blade (tip toward +u)
    blade = [P(-half * 0.15, -w), P(half * 0.78, -w), P(half, 0), P(half * 0.78, w), P(-half * 0.15, w)]
    d.polygon(blade, fill=STEEL, outline=OUT)
    d.line([P(-half * 0.1, 0), P(half * 0.92, 0)], fill=STEEL_D, width=max(1, int(w * 0.5)))
    # crossguard
    g = [P(-half * 0.2, -w * 3.2), P(-half * 0.07, -w * 3.2), P(-half * 0.07, w * 3.2), P(-half * 0.2, w * 3.2)]
    d.polygon(g, fill=GOLD, outline=OUT)
    # grip and pommel
    d.polygon([P(-half * 0.2, -w * 0.8), P(-half * 0.78, -w * 0.8), P(-half * 0.78, w * 0.8), P(-half * 0.2, w * 0.8)],
              fill=(120, 70, 36), outline=OUT)
    x, y = P(-half * 0.86, 0)
    d.ellipse([x - w * 1.5, y - w * 1.5, x + w * 1.5, y + w * 1.5], fill=GOLD, outline=OUT)


def shield(d, cx, cy, r):
    pts = [(cx - r, cy - r * 0.85), (cx + r, cy - r * 0.85), (cx + r, cy + r * 0.1),
           (cx, cy + r * 1.05), (cx - r, cy + r * 0.1)]
    d.polygon(pts, fill=GOLD_D, outline=OUT)
    inner = [(cx - r * 0.78, cy - r * 0.68), (cx + r * 0.78, cy - r * 0.68), (cx + r * 0.78, cy + r * 0.04),
             (cx, cy + r * 0.82), (cx - r * 0.78, cy + r * 0.04)]
    d.polygon(inner, fill=GOLD)
    # tiny 3-tile "board" on the shield
    t = r * 0.3
    for i, col in enumerate(((60, 170, 200), (200, 70, 70), (110, 200, 90))):
        x0 = cx - t * 1.6 + i * t * 1.1
        d.rectangle([x0, cy - t * 0.9, x0 + t * 0.95, cy + t * 0.1], fill=col, outline=OUT)


def artwork(size, circle):
    S = size * SS
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # background field with a vertical gradient
    bg = Image.new("RGBA", (S, S))
    bd = ImageDraw.Draw(bg)
    for y in range(S):
        bd.line([(0, y), (S, y)], fill=lerp((10, 52, 66), (22, 28, 52), y / S) + (255,))
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    if circle:
        md.ellipse([2, 2, S - 3, S - 3], fill=255)
    else:
        md.rounded_rectangle([2, 2, S - 3, S - 3], radius=int(S * 0.18), fill=255)
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img)
    # soft glow behind the emblem
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([S * .2, S * .2, S * .8, S * .8], fill=TEAL + (150,))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.07))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)

    c = S / 2
    L = S * (0.86 if circle else 0.9)
    w = S * 0.036
    sword(d, c, S * 0.47, -45, L, w)
    sword(d, c, S * 0.47, -135, L, w)
    shield(d, c, S * 0.62, S * 0.17)

    # rim
    rim = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    width = max(3, int(S * 0.035))
    if circle:
        rd.ellipse([2, 2, S - 3, S - 3], outline=GOLD_D + (255,), width=width)
    else:
        rd.rounded_rectangle([2, 2, S - 3, S - 3], radius=int(S * 0.18), outline=GOLD_D + (255,), width=width)
    img = Image.alpha_composite(img, rim)
    # keep everything inside the shape
    a = ImageChops.multiply(img.getchannel("A"), mask)
    img.putalpha(a)
    return img.resize((size, size), Image.LANCZOS)


def main():
    out = os.path.join(ROOT, "Textures")
    os.makedirs(out, exist_ok=True)
    artwork(128, False).save(os.path.join(out, "AddonIcon.tga"))
    artwork(64, True).save(os.path.join(out, "MinimapIcon.tga"))
    print("wrote Textures/AddonIcon.tga and Textures/MinimapIcon.tga")


if __name__ == "__main__":
    main()
