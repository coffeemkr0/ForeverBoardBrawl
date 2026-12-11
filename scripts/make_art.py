#!/usr/bin/env python3
"""Generate the unit portraits for Forever Board Brawl.

Draws every unit (and summoned token) as a stylised portrait, packs them into one 1024x1024 atlas
(Textures/Units.tga, 8x8 cells of 128x128) and writes Art.lua, which maps unit names to atlas cells.

    python3 scripts/make_art.py            # regenerate Textures/Units.tga and Art.lua
    python3 scripts/make_art.py --sheet    # also write a labelled preview (preview/units.png)

Needs Pillow. Every portrait is drawn at 4x and scaled down for smooth edges. To change a unit, edit its
entry in UNITS below (species + a few style options) and run the script again.
"""
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 512            # working canvas
CELL = 128         # final portrait size
ATLAS = 1024
COLS = ATLAS // CELL
OL = (22, 16, 28, 255)
OLW = 7


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def shade(c, f):
    """f < 1 darkens, f > 1 lightens toward white"""
    if f >= 1:
        return tuple(int(c[i] + (255 - c[i]) * min(1, f - 1)) for i in range(3)) + (255,)
    return tuple(int(c[i] * f) for i in range(3)) + (255,)


def rgba(c, a=255):
    return (c[0], c[1], c[2], a)


class Canvas:
    def __init__(self):
        self.img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def refresh(self):
        self.d = ImageDraw.Draw(self.img)

    def glow(self, cx, cy, r, color, strength=0.8):
        mask = ImageOps.invert(Image.radial_gradient("L")).resize((int(2 * r), int(2 * r)))
        mask = mask.point(lambda v: int(v * strength))
        layer = Image.new("RGBA", (int(2 * r), int(2 * r)), rgba(color, 255))
        layer.putalpha(mask)
        self.img.alpha_composite(layer, (int(cx - r), int(cy - r)))
        self.refresh()


def ell(c, cx, cy, rx, ry, fill, ol=True, w=OLW):
    c.d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=OL if ol else None, width=w)


def poly(c, pts, fill, ol=True, w=OLW):
    c.d.polygon(pts, fill=fill)
    if ol:
        c.d.line(list(pts) + [pts[0]], fill=OL, width=w, joint="curve")


def line(c, pts, col, w):
    c.d.line(pts, fill=col, width=w, joint="curve")


def rrect(c, x0, y0, x1, y1, r, fill, ol=True, w=OLW):
    c.d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill, outline=OL if ol else None, width=w)


def eye(c, cx, cy, r, iris=(30, 30, 30), white=(250, 250, 245), look=(0, 0), pupil=0.5, glow=None):
    if glow:
        c.glow(cx, cy, r * 2.6, glow, 0.5)
    ell(c, cx, cy, r, r, rgba(white), w=max(4, int(r * 0.16)))
    ix, iy = cx + look[0] * r * 0.35, cy + look[1] * r * 0.35
    ell(c, ix, iy, r * 0.62, r * 0.62, rgba(iris), ol=False)
    ell(c, ix, iy, r * pupil * 0.7, r * pupil * 0.7, OL, ol=False)
    ell(c, ix - r * 0.2, iy - r * 0.22, r * 0.16, r * 0.16, (255, 255, 255, 255), ol=False)


def star(c, cx, cy, r1, r2, n, fill, ol=True):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.pi * i / n - math.pi / 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(c, pts, fill, ol)


def gear(c, cx, cy, r, fill, teeth=8, hole=True):
    pts = []
    for i in range(teeth * 2):
        rr = r if i % 2 == 0 else r * 0.78
        for off in (-0.18, 0.18):
            a = math.pi * (i + off) / teeth
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(c, pts, fill, w=5)
    if hole:
        ell(c, cx, cy, r * 0.32, r * 0.32, (30, 26, 36, 255), w=4)


# ---------------------------------------------------------------------------
# backgrounds (one per trait)
# ---------------------------------------------------------------------------
def background(c, base, pattern, seed=0):
    rnd = random.Random(seed)
    top, bot = shade(base, 0.30), shade(base, 0.72)
    grad = Image.linear_gradient("L").resize((S, S))
    c.img.paste(Image.composite(Image.new("RGBA", (S, S), bot), Image.new("RGBA", (S, S), top), grad))
    c.refresh()
    c.glow(256, 230, 230, shade(base, 1.15), 0.55)
    layer = Canvas()
    col = shade(base, 1.35)
    d = layer.d
    if pattern == "waves":
        for k in range(8):
            y = 60 + k * 64
            pts = [(x, y + 14 * math.sin(x / 38.0 + k)) for x in range(0, S + 10, 10)]
            d.line(pts, fill=col, width=5)
    elif pattern == "stripes":
        for k in range(-6, 14):
            d.line([(k * 60, 0), (k * 60 + 220, S)], fill=col, width=14)
    elif pattern == "rocks":
        for _ in range(28):
            x, y, r = rnd.randint(0, S), rnd.randint(0, S), rnd.randint(14, 34)
            d.polygon([(x + r * math.cos(a), y + r * math.sin(a) * 0.8) for a in
                       [i * math.pi / 3 + rnd.random() * 0.4 for i in range(6)]], fill=col)
    elif pattern == "claws":
        for k in range(3):
            for sx in (90, 360):
                d.line([(sx + k * 26, 40), (sx + k * 26 + 50, 470)], fill=col, width=10)
    elif pattern == "gears":
        for (x, y, r) in ((70, 80, 70), (450, 110, 90), (90, 430, 100), (440, 440, 64)):
            for i in range(10):
                a = i * math.pi / 5
                d.polygon([(x + (r + 14) * math.cos(a - .12), y + (r + 14) * math.sin(a - .12)),
                           (x + (r + 14) * math.cos(a + .12), y + (r + 14) * math.sin(a + .12)),
                           (x + r * math.cos(a + .2), y + r * math.sin(a + .2)),
                           (x + r * math.cos(a - .2), y + r * math.sin(a - .2))], fill=col)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)
            d.ellipse([x - r * .5, y - r * .5, x + r * .5, y + r * .5], fill=(0, 0, 0, 0))
    elif pattern == "leaves":
        for _ in range(16):
            x, y = rnd.randint(0, S), rnd.randint(0, S)
            a = rnd.random() * math.pi
            L = rnd.randint(50, 90)
            d.polygon([(x, y), (x + L * 0.5 * math.cos(a + .5), y + L * 0.5 * math.sin(a + .5)),
                       (x + L * math.cos(a), y + L * math.sin(a)),
                       (x + L * 0.5 * math.cos(a - .5), y + L * 0.5 * math.sin(a - .5))], fill=col)
    elif pattern == "coins":
        for _ in range(16):
            x, y, r = rnd.randint(0, S), rnd.randint(0, S), rnd.randint(22, 44)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)
            d.ellipse([x - r * .6, y - r * .6, x + r * .6, y + r * .6], fill=(0, 0, 0, 0))
    elif pattern == "mist":
        for _ in range(10):
            x, y = rnd.randint(0, S), rnd.randint(150, S)
            d.ellipse([x - 120, y - 30, x + 120, y + 30], fill=col)
        for i in range(5):
            x = 40 + i * 100
            d.line([(x, 60), (x + 30, 90), (x, 120), (x + 30, 150)], fill=col, width=8)
    layer.img = layer.img.filter(ImageFilter.GaussianBlur(2))
    layer.img.putalpha(layer.img.getchannel("A").point(lambda v: int(v * 0.18)))
    c.img.alpha_composite(layer.img)
    c.refresh()


def finish(c):
    """vignette + soft ground shadow, applied last"""
    vig = ImageOps.invert(Image.radial_gradient("L")).resize((S, S))
    vig = vig.point(lambda v: int((255 - v) * 0.55))
    dark = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    dark.putalpha(vig)
    c.img.alpha_composite(dark)
    c.refresh()


# ---------------------------------------------------------------------------
# accessories (drawn in front of a head centred on cx, cy)
# ---------------------------------------------------------------------------
GOLD = (240, 190, 40)
STEEL = (170, 178, 190)
WOOD = (130, 86, 48)


def crown(c, x, y, w, col=GOLD, gems=(200, 40, 60), tall=1.0):
    h = w * 0.42 * tall
    pts = [(x - w / 2, y), (x - w / 2, y - h * 0.7), (x - w / 4, y - h * 0.25), (x, y - h),
           (x + w / 4, y - h * 0.25), (x + w / 2, y - h * 0.7), (x + w / 2, y)]
    poly(c, pts, rgba(col))
    c.d.rectangle([x - w / 2, y - h * 0.18, x + w / 2, y], fill=rgba(shade(col, 0.8)), outline=OL, width=5)
    if gems:
        for gx in (x - w / 4, x, x + w / 4):
            ell(c, gx, y - h * 0.08, w * 0.05, w * 0.05, rgba(gems), w=3)


def horns(c, cx, y, spread, size, col=(235, 225, 200)):
    for sx in (-1, 1):
        poly(c, [(cx + sx * spread, y), (cx + sx * (spread + size * 0.35), y - size * 0.5),
                 (cx + sx * (spread + size * 0.15), y - size), (cx + sx * (spread - size * 0.25), y - size * 0.55),
                 (cx + sx * (spread - size * 0.35), y + size * 0.05)], rgba(col))


def spear(c, x1, y1, x2, y2, col=STEEL, shaft=WOOD):
    line(c, [(x1, y1), (x2, y2)], OL, 18)
    line(c, [(x1, y1), (x2, y2)], rgba(shaft), 10)
    ang = math.atan2(y2 - y1, x2 - x1)
    tip = (x2 + 56 * math.cos(ang), y2 + 56 * math.sin(ang))
    l = (x2 + 8 * math.cos(ang) + 22 * math.cos(ang + math.pi / 2), y2 + 8 * math.sin(ang) + 22 * math.sin(ang + math.pi / 2))
    r = (x2 + 8 * math.cos(ang) + 22 * math.cos(ang - math.pi / 2), y2 + 8 * math.sin(ang) + 22 * math.sin(ang - math.pi / 2))
    poly(c, [tip, l, r], rgba(col), w=5)


def trident(c, x1, y1, x2, y2, col=GOLD):
    line(c, [(x1, y1), (x2, y2)], OL, 18)
    line(c, [(x1, y1), (x2, y2)], rgba(shade(col, 0.8)), 10)
    ang = math.atan2(y2 - y1, x2 - x1)
    for off in (-1, 0, 1):
        px, py = x2 + 38 * off * math.cos(ang + math.pi / 2), y2 + 38 * off * math.sin(ang + math.pi / 2)
        tipx, tipy = px + (60 if off == 0 else 44) * math.cos(ang), py + (60 if off == 0 else 44) * math.sin(ang)
        line(c, [(px, py), (tipx, tipy)], OL, 14)
        line(c, [(px, py), (tipx, tipy)], rgba(col), 7)
    line(c, [(x2 + 38 * math.cos(ang + math.pi / 2), y2 + 38 * math.sin(ang + math.pi / 2)),
             (x2 - 38 * math.cos(ang + math.pi / 2), y2 - 38 * math.sin(ang + math.pi / 2))], OL, 14)
    line(c, [(x2 + 38 * math.cos(ang + math.pi / 2), y2 + 38 * math.sin(ang + math.pi / 2)),
             (x2 - 38 * math.cos(ang + math.pi / 2), y2 - 38 * math.sin(ang + math.pi / 2))], rgba(col), 7)


def sword(c, x1, y1, x2, y2, col=STEEL, glow=None):
    if glow:
        c.glow((x1 + x2) / 2, (y1 + y2) / 2, 120, glow, 0.5)
    ang = math.atan2(y2 - y1, x2 - x1)
    nx, ny = math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)
    poly(c, [(x1 + nx * 14, y1 + ny * 14), (x2 + nx * 8, y2 + ny * 8), (x2 + 26 * math.cos(ang), y2 + 26 * math.sin(ang)),
             (x2 - nx * 8, y2 - ny * 8), (x1 - nx * 14, y1 - ny * 14)], rgba(col), w=5)
    gx, gy = x1 + 18 * math.cos(ang), y1 + 18 * math.sin(ang)
    line(c, [(gx + nx * 40, gy + ny * 40), (gx - nx * 40, gy - ny * 40)], OL, 18)
    line(c, [(gx + nx * 40, gy + ny * 40), (gx - nx * 40, gy - ny * 40)], rgba(GOLD), 10)
    line(c, [(x1, y1), (x1 - 40 * math.cos(ang), y1 - 40 * math.sin(ang))], OL, 16)
    line(c, [(x1, y1), (x1 - 40 * math.cos(ang), y1 - 40 * math.sin(ang))], rgba(WOOD), 9)


def dagger(c, x, y, flip=1):
    sword(c, x, y + 70, x + 28 * flip, y - 40, STEEL)


def pickaxe(c, x1, y1, x2, y2):
    line(c, [(x1, y1), (x2, y2)], OL, 18)
    line(c, [(x1, y1), (x2, y2)], rgba(WOOD), 10)
    ang = math.atan2(y2 - y1, x2 - x1)
    nx, ny = math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)
    pts = [(x2 + nx * 70 - 20 * math.cos(ang), y2 + ny * 70 - 20 * math.sin(ang)),
           (x2 + 12 * math.cos(ang), y2 + 12 * math.sin(ang)),
           (x2 - nx * 70 - 20 * math.cos(ang), y2 - ny * 70 - 20 * math.sin(ang)),
           (x2 - nx * 70 + 4 * math.cos(ang), y2 - ny * 70 + 4 * math.sin(ang)),
           (x2 + 22 * math.cos(ang), y2 + 22 * math.sin(ang)),
           (x2 + nx * 70 + 4 * math.cos(ang), y2 + ny * 70 + 4 * math.sin(ang))]
    poly(c, pts, rgba(STEEL), w=5)


def bomb(c, x, y, r, spark=True):
    ell(c, x, y, r, r, (46, 46, 58, 255))
    ell(c, x - r * 0.3, y - r * 0.3, r * 0.22, r * 0.22, (120, 120, 140, 255), ol=False)
    line(c, [(x + r * 0.5, y - r * 0.8), (x + r * 0.9, y - r * 1.3), (x + r * 1.3, y - r * 1.4)], (150, 120, 70, 255), 8)
    if spark:
        c.glow(x + r * 1.4, y - r * 1.45, r * 0.9, (255, 190, 60), 0.9)
        star(c, x + r * 1.4, y - r * 1.45, r * 0.5, r * 0.18, 5, (255, 240, 150, 255), ol=False)


def flask(c, x, y, h, col=(90, 220, 120)):
    w = h * 0.55
    poly(c, [(x - w * 0.12, y - h * 0.5), (x + w * 0.12, y - h * 0.5), (x + w * 0.12, y - h * 0.15), (x + w * 0.5, y + h * 0.4),
             (x + w * 0.35, y + h * 0.5), (x - w * 0.35, y + h * 0.5), (x - w * 0.5, y + h * 0.4), (x - w * 0.12, y - h * 0.15)],
         rgba(shade(col, 0.9)), w=6)
    poly(c, [(x - w * 0.4, y + h * 0.1), (x + w * 0.4, y + h * 0.1), (x + w * 0.5, y + h * 0.4), (x + w * 0.35, y + h * 0.5),
             (x - w * 0.35, y + h * 0.5), (x - w * 0.5, y + h * 0.4)], rgba(col), ol=False)
    rrect(c, x - w * 0.18, y - h * 0.62, x + w * 0.18, y - h * 0.48, 4, rgba(WOOD), w=4)
    for bx, by, br in ((x - w * 0.1, y + h * 0.28, 7), (x + w * 0.15, y + h * 0.18, 5), (x + w * 0.0, y - h * 0.05, 4)):
        ell(c, bx, by, br, br, (255, 255, 255, 200), ol=False)


def sack(c, x, y, r, col=(180, 140, 80)):
    poly(c, [(x - r * 0.3, y - r), (x + r * 0.3, y - r), (x + r * 0.5, y - r * 0.55), (x + r, y + r * 0.4),
             (x + r * 0.6, y + r), (x - r * 0.6, y + r), (x - r, y + r * 0.4), (x - r * 0.5, y - r * 0.55)], rgba(col))
    line(c, [(x - r * 0.5, y - r * 0.55), (x + r * 0.5, y - r * 0.55)], OL, 8)
    ell(c, x, y + r * 0.2, r * 0.32, r * 0.32, rgba(GOLD), w=4)


def coin_pile(c, x, y, r):
    for i, (dx, dy) in enumerate(((-r, 0), (r, 0), (0, -r * 0.35), (-r * 0.5, r * 0.3), (r * 0.5, r * 0.3))):
        ell(c, x + dx, y + dy, r * 0.62, r * 0.3, rgba(GOLD), w=4)
        ell(c, x + dx, y + dy, r * 0.36, r * 0.14, rgba(shade(GOLD, 0.8)), ol=False)


def goggles(c, x, y, w, col=(200, 150, 60), lens=(120, 220, 255)):
    line(c, [(x - w * 0.75, y), (x + w * 0.75, y)], OL, 14)
    for sx in (-1, 1):
        ell(c, x + sx * w * 0.38, y, w * 0.3, w * 0.3, rgba(col), w=6)
        ell(c, x + sx * w * 0.38, y, w * 0.2, w * 0.2, rgba(lens), w=3)
        ell(c, x + sx * w * 0.32, y - w * 0.06, w * 0.06, w * 0.06, (255, 255, 255, 220), ol=False)


def candle_helmet(c, x, y, w, flame=True):
    poly(c, [(x - w / 2, y), (x - w * 0.42, y - w * 0.4), (x, y - w * 0.52), (x + w * 0.42, y - w * 0.4), (x + w / 2, y)],
         (232, 190, 60, 255))
    c.d.rectangle([x - w * 0.55, y - 4, x + w * 0.55, y + w * 0.08], fill=(150, 110, 40, 255), outline=OL, width=5)
    rrect(c, x - w * 0.06, y - w * 0.8, x + w * 0.06, y - w * 0.48, 3, (245, 240, 220, 255), w=4)
    if flame:
        c.glow(x, y - w * 0.92, w * 0.5, (255, 170, 60), 0.9)
        poly(c, [(x, y - w * 1.15), (x + w * 0.1, y - w * 0.92), (x, y - w * 0.82), (x - w * 0.1, y - w * 0.92)],
             (255, 200, 70, 255), w=3)


def eyepatch(c, x, y, r):
    line(c, [(x - r * 2.4, y - r * 1.5), (x + r * 2.4, y + r * 1.3)], OL, 10)
    ell(c, x, y, r * 1.1, r * 1.0, (24, 22, 30, 255), w=4)


def flames(c, x, y, w, h, outer=(255, 110, 40), inner=(255, 220, 90)):
    c.glow(x, y - h * 0.4, w * 1.0, outer, 0.6)
    for sc, col in ((1.0, outer), (0.62, inner)):
        poly(c, [(x - w * 0.5 * sc, y), (x - w * 0.42 * sc, y - h * 0.45 * sc), (x - w * 0.22 * sc, y - h * 0.3 * sc),
                 (x - w * 0.12 * sc, y - h * 0.85 * sc), (x + w * 0.05 * sc, y - h * 0.5 * sc), (x + w * 0.22 * sc, y - h * 1.0 * sc),
                 (x + w * 0.3 * sc, y - h * 0.4 * sc), (x + w * 0.5 * sc, y - h * 0.55 * sc), (x + w * 0.5 * sc, y)],
             rgba(col), ol=(sc == 1.0), w=5)


def shield(c, x, y, r, col, emblem=None):
    pts = [(x - r, y - r * 0.9), (x + r, y - r * 0.9), (x + r, y + r * 0.1), (x, y + r * 1.15), (x - r, y + r * 0.1)]
    poly(c, pts, rgba(col))
    inner = [(x - r * 0.72, y - r * 0.64), (x + r * 0.72, y - r * 0.64), (x + r * 0.72, y), (x, y + r * 0.82), (x - r * 0.72, y)]
    poly(c, inner, rgba(shade(col, 0.75)), w=4)
    if emblem == "skull":
        ell(c, x, y - r * 0.2, r * 0.28, r * 0.26, (235, 230, 210, 255), w=3)
        ell(c, x - r * 0.1, y - r * 0.22, r * 0.07, r * 0.07, OL, ol=False)
        ell(c, x + r * 0.1, y - r * 0.22, r * 0.07, r * 0.07, OL, ol=False)
    elif emblem == "cross":
        c.d.rectangle([x - r * 0.1, y - r * 0.5, x + r * 0.1, y + r * 0.4], fill=rgba(GOLD))
        c.d.rectangle([x - r * 0.4, y - r * 0.22, x + r * 0.4, y - r * 0.02], fill=rgba(GOLD))


def wing(c, x, y, w, h, sx, col):
    pts = [(x, y), (x + sx * w * 0.35, y - h), (x + sx * w * 0.7, y - h * 0.7), (x + sx * w, y - h * 0.15),
           (x + sx * w * 0.8, y + h * 0.1), (x + sx * w * 0.55, y + h * 0.35), (x + sx * w * 0.3, y + h * 0.4)]
    poly(c, pts, rgba(col))
    for k in (0.35, 0.6, 0.85):
        line(c, [(x + sx * w * 0.1, y - h * 0.05), (x + sx * w * k, y - h * 0.4 + k * h * 0.2)], rgba(shade(col, 0.6)), 6)


def skull_mark(c, x, y, r):
    ell(c, x, y, r, r * 0.9, (235, 232, 215, 255), w=4)
    ell(c, x - r * 0.35, y - r * 0.05, r * 0.24, r * 0.26, OL, ol=False)
    ell(c, x + r * 0.35, y - r * 0.05, r * 0.24, r * 0.26, OL, ol=False)


# ---------------------------------------------------------------------------
# species
# ---------------------------------------------------------------------------
def chain(c, cx, y, w=100):
    """gold chain with a medallion across the chest"""
    pts = [(cx - w + k * (2 * w / 12), y + 46 * math.sin(math.pi * k / 12)) for k in range(13)]
    line(c, pts, OL, 14)
    line(c, pts, rgba(GOLD), 8)
    ell(c, cx, y + 54, 17, 17, rgba(GOLD), w=5)
    ell(c, cx, y + 54, 7, 7, rgba(shade(GOLD, 0.6)), ol=False)


def bandolier(c, cx, y):
    """diagonal strap with little bombs / pouches"""
    line(c, [(cx - 190, y), (cx + 140, y + 130)], OL, 46)
    line(c, [(cx - 190, y), (cx + 140, y + 130)], (116, 76, 44, 255), 36)
    for k in range(4):
        t = 0.18 + k * 0.22
        x, yy = cx - 190 + 330 * t, y + 130 * t
        ell(c, x, yy + 4, 15, 15, (50, 50, 58, 255), w=4)
        line(c, [(x, yy - 10), (x + 6, yy - 24)], (240, 200, 90, 255), 3)


def pauldrons(c, cx, y):
    for sx in (-1, 1):
        ell(c, cx + sx * 160, y - 18, 74, 56, rgba(STEEL), w=6)
        ell(c, cx + sx * 160, y - 18, 46, 32, rgba(shade(STEEL, 0.85)), ol=False)
        line(c, [(cx + sx * 120, y - 40), (cx + sx * 200, y)], rgba(shade(STEEL, 1.2)), 5)


def scar(c, x0, y0, x1, y1):
    line(c, [(x0, y0), (x1, y1)], (150, 60, 60, 255), 9)
    for k in range(1, 4):
        t = k / 4
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        line(c, [(x - 9, y + 7), (x + 9, y - 7)], (230, 200, 190, 255), 3)


def murloc(c, p):
    s = p.get("scale", 1.0)
    cx, cy = 256, 250 + p.get("dy", 0)
    skin = p.get("skin", (66, 168, 178))
    fin = p.get("fin", (236, 112, 62))
    belly = shade(skin, 1.55)
    for sx in (-1, 1):
        poly(c, [(cx + sx * 120 * s, cy - 30 * s), (cx + sx * 222 * s, cy - 78 * s), (cx + sx * 196 * s, cy + 6 * s),
                 (cx + sx * 232 * s, cy + 52 * s), (cx + sx * 120 * s, cy + 50 * s)], rgba(fin))
        for k in (0.35, 0.65):
            line(c, [(cx + sx * 125 * s, cy + 10 * s), (cx + sx * (125 + 90 * k) * s, cy - 50 * k * s)], rgba(shade(fin, 0.7)), 5)
    poly(c, [(cx - 112 * s, cy - 70 * s), (cx - 140 * s, cy - 178 * s), (cx - 72 * s, cy - 122 * s), (cx - 46 * s, cy - 210 * s),
             (cx, cy - 128 * s), (cx + 46 * s, cy - 210 * s), (cx + 72 * s, cy - 122 * s), (cx + 140 * s, cy - 178 * s),
             (cx + 112 * s, cy - 70 * s)], rgba(fin))
    ell(c, cx, cy, 152 * s, 126 * s, rgba(skin))
    ell(c, cx, cy + 62 * s, 106 * s, 58 * s, rgba(belly), ol=False)
    for (dx, dy) in ((-60, -80), (30, -95), (80, -60), (-20, -60), (110, 0), (-110, 10)):
        ell(c, cx + dx * s, cy + dy * s, 11 * s, 9 * s, rgba(shade(skin, 0.78)), ol=False)
    er = 44 * s * p.get("eyes", 1.0)
    for sx in (-1, 1):
        eye(c, cx + sx * 66 * s, cy - 30 * s, er, iris=(240, 190, 40), white=(245, 245, 225), look=(sx * -0.4, 0.3),
            glow=p.get("eyeglow"))
    # wide mouth with teeth
    c.d.chord([cx - 92 * s, cy + 22 * s, cx + 92 * s, cy + 112 * s], 0, 180, fill=(120, 28, 44, 255), outline=OL, width=OLW)
    for k in range(-3, 4):
        tx = cx + k * 22 * s
        poly(c, [(tx - 8 * s, cy + 68 * s), (tx + 8 * s, cy + 68 * s), (tx, cy + 90 * s)], (250, 248, 235, 255), w=3)
    ell(c, cx - 10 * s, cy + 14 * s, 5 * s, 5 * s, OL, ol=False)
    ell(c, cx + 10 * s, cy + 14 * s, 5 * s, 5 * s, OL, ol=False)
    acc = p.get("acc", [])
    if "crown" in acc:
        crown(c, cx, cy - 112 * s, 150 * s)
    if "helm" in acc:
        poly(c, [(cx - 120 * s, cy - 40 * s), (cx - 100 * s, cy - 120 * s), (cx, cy - 150 * s), (cx + 100 * s, cy - 120 * s),
                 (cx + 120 * s, cy - 40 * s), (cx + 80 * s, cy - 70 * s), (cx - 80 * s, cy - 70 * s)], rgba(STEEL))
        horns(c, cx, cy - 120 * s, 70 * s, 70 * s)
    if "spear" in acc:
        spear(c, 440, 470, 350, 150)
    if "trident" in acc:
        trident(c, 80, 480, 130, 180)
    if "club" in acc:
        line(c, [(60, 470), (120, 200)], OL, 30)
        line(c, [(60, 470), (120, 200)], rgba(WOOD), 20)
        ell(c, 124, 180, 40, 52, rgba(shade(WOOD, 0.8)), w=6)
    if "shellstaff" in acc:
        line(c, [(86, 480), (110, 170)], OL, 18)
        line(c, [(86, 480), (110, 170)], rgba(WOOD), 10)
        c.glow(110, 150, 70, (90, 220, 255), 0.9)
        ell(c, 110, 150, 34, 34, (200, 245, 255, 255), w=5)
    if "sparkles" in acc:
        for (x, y) in ((70, 120), (440, 90), (410, 330), (60, 340)):
            star(c, x, y, 20, 6, 4, (210, 250, 255, 255), ol=False)
    if "warpaint" in acc:
        for sx in (-1, 1):
            for k in range(3):
                line(c, [(cx + sx * (90 + k * 14) * s, cy + 6 * s), (cx + sx * (118 + k * 14) * s, cy + 52 * s)], (210, 50, 50, 255), 9)
    if "stripes" in acc:
        for k in (-2, -1, 0, 1, 2):
            line(c, [(cx + k * 34 * s, cy - 118 * s + abs(k) * 12 * s), (cx + k * 26 * s, cy - 76 * s)], rgba(shade(skin, 0.6)), 9)
    if "pearls" in acc:
        for k in range(-4, 5):
            x = cx + k * 26 * s
            y = cy + (128 + 12 * (1 - abs(k) / 4.0)) * s
            ell(c, x, y, 11 * s, 11 * s, (246, 240, 232, 255), w=3)
    if "mscar" in acc:
        scar(c, cx - 96 * s, cy - 70 * s, cx - 56 * s, cy + 6 * s)


def humanoid(c, p):
    """hooded / helmeted human-like bust. Used for Defias and the heroes."""
    cx, cy = 256, 246
    skin = p.get("skin", (226, 178, 140))
    cloth = p.get("cloth", (120, 40, 40))
    hood = p.get("hood", True)
    # shoulders / collar
    poly(c, [(cx - 210, 470), (cx - 170, 350), (cx - 90, 320), (cx + 90, 320), (cx + 170, 350), (cx + 210, 470)],
         rgba(p.get("coat", shade(cloth, 0.7))))
    if hood:
        poly(c, [(cx - 150, 330), (cx - 165, 190), (cx - 100, 90), (cx, 60), (cx + 100, 90), (cx + 165, 190), (cx + 150, 330),
                 (cx + 90, 300), (cx - 90, 300)], rgba(cloth))
    if p.get("hair"):
        ell(c, cx, cy - 36, 122, 128, rgba(p["hair"]))
        if p.get("mohawk"):
            poly(c, [(cx - 26, cy - 100), (cx - 18, cy - 220), (cx, cy - 190), (cx + 20, cy - 240), (cx + 28, cy - 100)], rgba(p["hair"]))
    ell(c, cx, cy, 108, 124, rgba(skin))
    if p.get("beard"):
        poly(c, [(cx - 108, cy + 10), (cx - 90, cy + 130), (cx, cy + 190), (cx + 90, cy + 130), (cx + 108, cy + 10),
                 (cx + 60, cy + 40), (cx, cy + 30), (cx - 60, cy + 40)], rgba(p["beard"]))
    if hood:
        # hood rim in front of the forehead
        poly(c, [(cx - 130, cy - 40), (cx - 90, cy - 150), (cx, cy - 175), (cx + 90, cy - 150), (cx + 130, cy - 40),
                 (cx + 100, cy - 78), (cx, cy - 100), (cx - 100, cy - 78)], rgba(shade(cloth, 1.05)))
    # eyes
    angry = p.get("angry", 1)
    for sx in (-1, 1):
        ex, ey = cx + sx * 44, cy - 20
        ell(c, ex, ey, 24, 15, (250, 250, 245, 255), w=5)
        ell(c, ex + sx * -2, ey, 10, 10, rgba(p.get("iris", (60, 50, 40))), ol=False)
        ell(c, ex + sx * -2, ey, 5, 5, OL, ol=False)
        line(c, [(ex - sx * 30, ey - 10 + angry * 8), (ex + sx * 26, ey - 24 - angry * 4)], OL, 9)
    ell(c, cx, cy + 22, 14, 10, rgba(shade(skin, 0.85)), ol=False)
    line(c, [(cx - 28, cy + 70), (cx, cy + 62), (cx + 28, cy + 70)], OL, 7)
    if p.get("mask"):
        poly(c, [(cx - 112, cy + 18), (cx + 112, cy + 18), (cx + 100, cy + 110), (cx, cy + 148), (cx - 100, cy + 110)],
             rgba(p["mask"]))
        poly(c, [(cx + 100, cy + 30), (cx + 160, cy + 70), (cx + 130, cy + 98), (cx + 96, cy + 70)], rgba(shade(p["mask"], 0.8)))
        for sx in (-1, 1):
            ex, ey = cx + sx * 44, cy - 20
            line(c, [(ex - sx * 30, ey - 10 + angry * 8), (ex + sx * 26, ey - 24 - angry * 4)], OL, 9)
    acc = p.get("acc", [])
    if "helm" in acc:
        poly(c, [(cx - 118, cy - 20), (cx - 112, cy - 120), (cx, cy - 175), (cx + 112, cy - 120), (cx + 118, cy - 20),
                 (cx + 92, cy - 40), (cx + 20, cy - 60), (cx + 20, cy + 40), (cx - 20, cy + 40), (cx - 20, cy - 60), (cx - 92, cy - 40)],
             rgba(STEEL))
        line(c, [(cx, cy - 175), (cx, cy - 60)], OL, 6)
    if "horns" in acc:
        horns(c, cx, cy - 130, 90, 90)
    if "spikes" in acc:
        for sx in (-1, 1):
            for k in range(3):
                poly(c, [(cx + sx * (130 + k * 18), 330 + k * 24), (cx + sx * (170 + k * 22), 290 + k * 24 - 20),
                         (cx + sx * (150 + k * 18), 350 + k * 24)], rgba(STEEL), w=4)
    if "tophat" in acc:
        rrect(c, cx - 120, cy - 120, cx + 120, cy - 96, 8, (28, 26, 34, 255))
        rrect(c, cx - 76, cy - 250, cx + 76, cy - 108, 14, (36, 34, 44, 255))
        c.d.rectangle([cx - 76, cy - 142, cx + 76, cy - 118], fill=rgba(p.get("band", (170, 30, 30))), outline=OL, width=5)
    if "tricorn" in acc:
        poly(c, [(cx - 160, cy - 80), (cx - 90, cy - 190), (cx, cy - 150), (cx + 90, cy - 190), (cx + 160, cy - 80),
                 (cx, cy - 110)], (46, 40, 58, 255))
        star(c, cx, cy - 138, 22, 9, 5, rgba(GOLD), ol=False)
    if "eyepatch" in acc:
        eyepatch(c, cx - 44, cy - 20, 24)
    if "goggles" in acc:
        goggles(c, cx, cy - 72, 150)
    if "bandana_top" in acc:
        poly(c, [(cx - 112, cy - 60), (cx - 80, cy - 130), (cx + 80, cy - 130), (cx + 112, cy - 60), (cx, cy - 90)], rgba(p.get("band", (170, 30, 30))))
    if "dagger" in acc:
        dagger(c, 410, 330)
    if "bomb" in acc:
        bomb(c, 410, 400, 46)
    if "sword" in acc:
        sword(c, 440, 480, 400, 190, glow=p.get("swordglow"))
    if "tusks" in acc:
        for sx in (-1, 1):
            poly(c, [(cx + sx * 40, cy + 78), (cx + sx * 66, cy + 84), (cx + sx * 56, cy + 8)], (248, 244, 226, 255), w=5)
    if "wrench" in acc:
        line(c, [(420, 480), (420, 330)], OL, 22)
        line(c, [(420, 480), (420, 330)], rgba(STEEL), 14)
        ell(c, 420, 318, 34, 34, rgba(STEEL), w=6)
        c.d.rectangle([408, 276, 432, 312], fill=(60, 50, 70, 255))
    if "axe" in acc:
        line(c, [(430, 480), (390, 210)], OL, 20)
        line(c, [(430, 480), (390, 210)], rgba(WOOD), 12)
        poly(c, [(388, 150), (462, 190), (454, 266), (388, 238)], rgba(STEEL), w=6)
    if "shield" in acc:
        shield(c, 120, 400, 82, p.get("shieldcol", (80, 110, 170)), "cross")
    if "staff" in acc:
        line(c, [(430, 480), (410, 160)], OL, 18)
        line(c, [(430, 480), (410, 160)], rgba(WOOD), 10)
        c.glow(410, 140, 70, p.get("staffglow", (120, 200, 255)), 0.95)
        ell(c, 410, 140, 28, 28, rgba(shade(p.get("staffglow", (120, 200, 255)), 1.3)), w=5)
    if "lightning" in acc:
        for (x, y) in ((90, 140), (430, 110)):
            poly(c, [(x, y - 50), (x + 24, y - 6), (x + 6, y - 6), (x + 28, y + 50), (x - 18, y + 4), (x, y + 4)],
                 (255, 235, 110, 255), w=4)
    if "skull" in acc:
        skull_mark(c, cx, cy - 130, 26)
    if "snake" in acc:
        line(c, [(110, 460), (90, 380), (150, 330), (110, 270)], OL, 28)
        line(c, [(110, 460), (90, 380), (150, 330), (110, 270)], (90, 170, 70, 255), 18)
        ell(c, 110, 256, 26, 22, (90, 170, 70, 255), w=5)
        eye(c, 100, 252, 7, iris=(240, 50, 40))
    if "coins" in acc:
        coin_pile(c, 110, 430, 50)
    if "scar" in acc:
        scar(c, cx + 36, cy - 76, cx + 80, cy + 34)
    if "stubble" in acc:
        rnd = random.Random(7)
        for _ in range(46):
            x, y = cx + rnd.randint(-80, 80), cy + rnd.randint(60, 118)
            if ((x - cx) / 92.0) ** 2 + ((y - cy) / 126.0) ** 2 < 0.95:
                ell(c, x, y, 3, 3, rgba(shade(skin, 0.5)), ol=False)
    if "earring" in acc:
        c.d.ellipse([cx - 124, cy + 8, cx - 98, cy + 40], outline=rgba(GOLD), width=6)
    if "cigar" in acc:
        line(c, [(cx + 6, cy + 76), (cx + 92, cy + 52)], OL, 18)
        line(c, [(cx + 6, cy + 76), (cx + 92, cy + 52)], (150, 104, 62, 255), 11)
        ell(c, cx + 96, cy + 50, 9, 9, (255, 150, 50, 255), ol=False)
        for k in range(3):
            ell(c, cx + 110 + k * 8, cy + 20 - k * 30, 14 + k * 6, 12 + k * 4, (220, 220, 230, 110 - k * 30), ol=False)
    if "chain" in acc:
        chain(c, cx, 352)
    if "bandolier" in acc:
        bandolier(c, cx, 345)
    if "pauldrons" in acc:
        pauldrons(c, cx, 376)
    if "banner" in acc:
        line(c, [(60, 500), (60, 130)], OL, 16)
        line(c, [(60, 500), (60, 130)], rgba(WOOD), 9)
        poly(c, [(60, 140), (170, 160), (150, 200), (170, 240), (60, 230)], rgba(p.get("bannercol", (190, 40, 44))), w=5)
        star(c, 108, 192, 18, 7, 4, rgba(GOLD), ol=False)
    if "monocle" in acc:
        c.d.ellipse([cx + 44 - 34, cy - 20 - 34, cx + 44 + 34, cy - 20 + 34], outline=rgba(GOLD), width=6)
        line(c, [(cx + 44, cy + 14), (cx + 70, cy + 150)], rgba(GOLD), 4)
    if "fangs" in acc:
        for sx in (-1, 1):
            poly(c, [(cx + sx * 20, cy + 66), (cx + sx * 34, cy + 66), (cx + sx * 27, cy + 100)], (250, 248, 235, 255), w=4)
        line(c, [(cx, cy + 70), (cx, cy + 104), (cx - 12, cy + 124)], (210, 50, 70, 255), 6)
        line(c, [(cx, cy + 104), (cx + 12, cy + 124)], (210, 50, 70, 255), 6)
    if "braids" in acc:
        for sx in (-1, 1):
            for k in range(5):
                ell(c, cx + sx * (96 + k * 3), cy + 70 + k * 36, 16, 20, rgba(p["beard"]), w=4)
            ell(c, cx + sx * 98, cy + 252, 10, 10, rgba(GOLD), w=4)
    if "warmarks" in acc:
        for sx in (-1, 1):
            for k in range(3):
                line(c, [(cx + sx * (56 + k * 12), cy + 40), (cx + sx * (74 + k * 12), cy + 84)], (230, 70, 50, 255), 8)
    if "rune" in acc:
        line(c, [(cx, cy - 92), (cx, cy - 50)], (255, 235, 110, 255), 7)
        line(c, [(cx - 14, cy - 76), (cx + 14, cy - 66)], (255, 235, 110, 255), 6)
    if "skullmask" in acc:
        for k in range(-3, 4):
            c.d.rectangle([cx + k * 20 - 7, cy + 52, cx + k * 20 + 7, cy + 84], fill=(240, 236, 224, 255), outline=OL, width=3)


def kobold(c, p):
    cx, cy = 256, 262
    fur = p.get("fur", (176, 128, 80))
    belly = shade(fur, 1.45)
    for sx in (-1, 1):
        poly(c, [(cx + sx * 100, cy - 40), (cx + sx * 205, cy - 125), (cx + sx * 212, cy - 20), (cx + sx * 140, cy + 40)], rgba(fur))
        poly(c, [(cx + sx * 118, cy - 28), (cx + sx * 190, cy - 92), (cx + sx * 194, cy - 22), (cx + sx * 140, cy + 10)], rgba((236, 160, 150)), w=4)
    ell(c, cx, cy, 138, 118, rgba(fur))
    ell(c, cx, cy + 40, 92, 70, rgba(belly))
    ell(c, cx, cy + 6, 30, 22, (50, 36, 40, 255), w=5)
    ell(c, cx - 8, cy, 8, 5, (160, 150, 150, 255), ol=False)
    for sx in (-1, 1):
        eye(c, cx + sx * 56, cy - 36, 28, iris=(250, 200, 40), white=(250, 240, 210), look=(0, 0.2), glow=p.get("eyeglow"))
    c.d.arc([cx - 58, cy + 40, cx + 58, cy + 100], 20, 160, fill=OL, width=7)
    for sx in (-1, 1):
        rrect(c, cx + sx * 20 - 12, cy + 56, cx + sx * 20 + 12, cy + 92, 5, (250, 248, 235, 255), w=4)
    acc = p.get("acc", [])
    if "candle" in acc:
        candle_helmet(c, cx, cy - 78, 190)
    if "pickaxe" in acc:
        pickaxe(c, 400, 480, 370, 200)
    if "crystal" in acc:
        c.glow(110, 380, 100, (90, 170, 255), 0.8)
        for (dx, dy, sc) in ((0, 0, 1.0), (-36, 20, 0.7), (40, 24, 0.75)):
            poly(c, [(110 + dx, 440 + dy), (86 + dx * 1.0, 380 + dy), (110 + dx, 320 + dy - 20 * sc), (134 + dx, 380 + dy)],
                 (120, 200, 255, 255), w=5)
    if "goggles" in acc:
        goggles(c, cx, cy - 64, 190, col=(150, 110, 70))
    if "drill" in acc:
        poly(c, [(380, 420), (460, 420), (420, 310)], rgba(STEEL), w=6)
        for k in range(3):
            line(c, [(392 + k * 6, 400 - k * 30), (448 - k * 6, 400 - k * 30)], rgba(shade(STEEL, 0.6)), 5)
        rrect(c, 372, 420, 468, 480, 10, (150, 90, 50, 255))


def gnoll(c, p):
    cx, cy = 256, 252
    fur = p.get("fur", (190, 140, 76))
    dark = p.get("mane", (90, 56, 34))
    s = p.get("scale", 1.0)
    # mane
    poly(c, [(cx - 150 * s, cy - 20 * s), (cx - 170 * s, cy - 150 * s), (cx - 110 * s, cy - 110 * s), (cx - 90 * s, cy - 200 * s),
             (cx - 40 * s, cy - 130 * s), (cx, cy - 215 * s), (cx + 40 * s, cy - 130 * s), (cx + 90 * s, cy - 200 * s),
             (cx + 110 * s, cy - 110 * s), (cx + 170 * s, cy - 150 * s), (cx + 150 * s, cy - 20 * s)], rgba(dark))
    for sx in (-1, 1):
        ell(c, cx + sx * 124 * s, cy - 78 * s, 42 * s, 48 * s, rgba(fur))
        ell(c, cx + sx * 124 * s, cy - 74 * s, 22 * s, 28 * s, (150, 80, 70, 255), ol=False)
    ell(c, cx, cy, 134 * s, 120 * s, rgba(fur))
    for (dx, dy) in ((-80, -70), (70, -80), (-110, 0), (110, -10), (0, -100)):
        ell(c, cx + dx * s, cy + dy * s, 14 * s, 11 * s, rgba(shade(fur, 0.62)), ol=False)
    ell(c, cx, cy + 50 * s, 82 * s, 66 * s, rgba(shade(fur, 1.4)))
    poly(c, [(cx - 30 * s, cy + 4 * s), (cx + 30 * s, cy + 4 * s), (cx + 20 * s, cy + 36 * s), (cx - 20 * s, cy + 36 * s)], (40, 30, 34, 255), w=5)
    for sx in (-1, 1):
        ex, ey = cx + sx * 62 * s, cy - 36 * s
        ell(c, ex, ey, 26 * s, 17 * s, (250, 236, 150, 255), w=5)
        ell(c, ex, ey, 7 * s, 15 * s, OL, ol=False)
        line(c, [(ex - sx * 36 * s, ey - 8 * s), (ex + sx * 26 * s, ey - 28 * s)], OL, 10)
    c.d.chord([cx - 60 * s, cy + 40 * s, cx + 60 * s, cy + 120 * s], 0, 180, fill=(130, 36, 48, 255), outline=OL, width=6)
    for k in range(-2, 3):
        tx = cx + k * 20 * s
        poly(c, [(tx - 8 * s, cy + 78 * s), (tx + 8 * s, cy + 78 * s), (tx, cy + 98 * s)], (250, 248, 235, 255), w=3)
    acc = p.get("acc", [])
    if "scar" in acc:
        line(c, [(cx - 90 * s, cy - 78 * s), (cx - 24 * s, cy + 6 * s)], (150, 50, 50, 255), 9)
    if "helm" in acc:
        poly(c, [(cx - 126 * s, cy - 14 * s), (cx - 118 * s, cy - 124 * s), (cx, cy - 170 * s), (cx + 118 * s, cy - 124 * s),
                 (cx + 126 * s, cy - 14 * s), (cx + 96 * s, cy - 50 * s), (cx - 96 * s, cy - 50 * s)], rgba(STEEL))
        line(c, [(cx, cy - 170 * s), (cx, cy - 50 * s)], OL, 6)
    if "bone" in acc:
        horns(c, cx, cy - 130, 100, 110)
        for k in range(-2, 3):
            poly(c, [(cx + k * 26 - 10, cy - 150 - abs(k) * 12), (cx + k * 26 + 10, cy - 150 - abs(k) * 12), (cx + k * 26, cy - 215 - abs(k) * 12)],
                 (200, 70, 50, 255), w=4)
    if "warpaint" in acc:
        for sx in (-1, 1):
            for k in range(3):
                line(c, [(cx + sx * (60 + k * 16) * s, cy - 6 * s), (cx + sx * (100 + k * 16) * s, cy + 46 * s)], (190, 40, 40, 255), 8)
    if "crown" in acc:
        crown(c, cx, cy - 130 * s, 170, tall=1.15)
    if "axe" in acc:
        line(c, [(430, 480), (380, 200)], OL, 20)
        line(c, [(430, 480), (380, 200)], rgba(WOOD), 12)
        poly(c, [(380, 150), (456, 190), (448, 270), (380, 240)], rgba(STEEL), w=6)
    if "spikes" in acc:
        for sx in (-1, 1):
            for k in range(3):
                poly(c, [(cx + sx * (140 + k * 20), 340 + k * 28), (cx + sx * (176 + k * 22), 300 + k * 28), (cx + sx * (160 + k * 18), 360 + k * 28)],
                     rgba(STEEL), w=4)


def construct(c, p):
    cx, cy = 256, 250
    metal = p.get("metal", (130, 148, 172))
    eyec = p.get("eye", (255, 200, 60))
    s = p.get("scale", 1.0)
    if p.get("gears", True):
        gear(c, 100, 120, 70, rgba(shade(metal, 0.7)), 9)
        gear(c, 420, 140, 56, rgba(shade(metal, 0.62)), 8)
    if "antenna" in p.get("acc", []):
        line(c, [(cx, cy - 120 * s), (cx + 10, cy - 200 * s)], OL, 14)
        c.glow(cx + 10, cy - 206 * s, 40, eyec, 0.9)
        ell(c, cx + 10, cy - 206 * s, 18, 18, rgba(eyec), w=5)
    rrect(c, cx - 150 * s, cy - 120 * s, cx + 150 * s, cy + 120 * s, 46, rgba(metal))
    rrect(c, cx - 130 * s, cy - 100 * s, cx + 130 * s, cy + 100 * s, 36, rgba(shade(metal, 1.15)), ol=False)
    for (x, y) in ((-124, -92), (124, -92), (-124, 92), (124, 92)):
        ell(c, cx + x * s, cy + y * s, 9 * s, 9 * s, rgba(shade(metal, 0.6)), w=3)
    # visor
    rrect(c, cx - 104 * s, cy - 62 * s, cx + 104 * s, cy + 8 * s, 20, (28, 26, 36, 255))
    if p.get("cyclops"):
        c.glow(cx, cy - 26 * s, 90, eyec, 0.7)
        ell(c, cx, cy - 26 * s, 36 * s, 36 * s, rgba(eyec), w=5)
        ell(c, cx, cy - 26 * s, 14 * s, 14 * s, OL, ol=False)
    else:
        for sx in (-1, 1):
            c.glow(cx + sx * 52 * s, cy - 26 * s, 62, eyec, 0.7)
            ell(c, cx + sx * 52 * s, cy - 26 * s, 26 * s, 20 * s, rgba(eyec), w=4)
            ell(c, cx + sx * 52 * s, cy - 26 * s, 9 * s, 9 * s, OL, ol=False)
    # grille mouth
    rrect(c, cx - 76 * s, cy + 36 * s, cx + 76 * s, cy + 88 * s, 12, (38, 34, 46, 255), w=5)
    for k in range(-3, 4):
        line(c, [(cx + k * 20 * s, cy + 40 * s), (cx + k * 20 * s, cy + 84 * s)], rgba(shade(metal, 0.8)), 6)
    for (dx, dy, x2, y2) in p.get("cracks", []):
        line(c, [(cx + dx, cy + dy), (cx + x2, cy + y2)], p.get("crackcol", (255, 140, 40, 255)), 8)
    acc = p.get("acc", [])
    if "horns" in acc:
        horns(c, cx, cy - 112 * s, 90 * s, 90 * s, col=p.get("horncol", (60, 70, 60)))
    if "hat" in acc:
        poly(c, [(cx - 110, cy - 112), (cx - 70, cy - 170), (cx + 70, cy - 170), (cx + 110, cy - 112)], (210, 170, 70, 255))
        c.d.rectangle([cx - 140, cy - 126, cx + 140, cy - 106], fill=(190, 150, 60, 255), outline=OL, width=5)
    if "goggles" in acc:
        goggles(c, cx, cy - 100, 150)
    if "wrench" in acc:
        line(c, [(400, 470), (420, 300)], OL, 22)
        line(c, [(400, 470), (420, 300)], rgba(STEEL), 14)
        ell(c, 420, 290, 34, 34, rgba(STEEL), w=6)
        c.d.rectangle([404, 250, 436, 285], fill=(0, 0, 0, 0))
    if "flames" in acc:
        flames(c, cx, cy - 110, 150, 120)
    if "straw" in acc:
        for k in range(-4, 5):
            line(c, [(cx + k * 26, cy - 118), (cx + k * 34, cy - 190 + abs(k) * 6)], (214, 180, 80, 255), 8)


def cannon(c, p):
    cx, cy = 256, 270
    metal = (96, 104, 124)
    gear(c, 90, 400, 80, rgba(shade(metal, 0.7)), 9)
    ell(c, cx, cy, 168, 168, rgba(metal))
    ell(c, cx, cy, 136, 136, rgba(shade(metal, 0.6)))
    ell(c, cx, cy, 104, 104, (20, 18, 26, 255), w=6)
    c.glow(cx, cy, 90, p.get("glow", (120, 255, 90)), 0.9)
    ell(c, cx, cy, 52, 52, rgba(shade(p.get("glow", (120, 255, 90)), 1.2)), ol=False)
    for k in range(8):
        a = k * math.pi / 4
        ell(c, cx + 152 * math.cos(a), cy + 152 * math.sin(a), 9, 9, rgba(shade(metal, 1.3)), w=3)
    rrect(c, 330, 380, 470, 470, 10, rgba(WOOD))
    bomb(c, 120, 130, 36)


def tank(c, p):
    cx, cy = 256, 260
    metal = p.get("metal", (110, 128, 112))
    for sx in (-1, 1):
        rrect(c, cx + sx * 150 - 38, cy - 20, cx + sx * 150 + 38, cy + 190, 24, (50, 52, 60, 255))
        for k in range(4):
            line(c, [(cx + sx * 150 - 32, cy + k * 50), (cx + sx * 150 + 32, cy + k * 50)], (90, 92, 100, 255), 8)
    rrect(c, cx - 140, cy - 10, cx + 140, cy + 170, 28, rgba(metal))
    rrect(c, cx - 96, cy - 100, cx + 96, cy + 10, 30, rgba(shade(metal, 1.15)))
    c.d.rectangle([cx - 24, cy - 200, cx + 24, cy - 70], fill=rgba(shade(metal, 0.8)), outline=OL, width=7)
    ell(c, cx, cy - 200, 28, 16, (24, 22, 30, 255), w=6)
    c.glow(cx, cy - 40, 60, (255, 200, 80), 0.5)
    ell(c, cx, cy - 46, 22, 22, (255, 210, 90, 255), w=5)
    for k in range(-3, 4):
        ell(c, cx + k * 36, cy + 130, 9, 9, rgba(shade(metal, 0.6)), w=3)
    gear(c, 110, 110, 56, (140, 150, 170, 255), 8)


def spider(c, p):
    cx, cy = 256, 264
    body = p.get("body", (60, 48, 70))
    s = p.get("scale", 1.0)
    for sx in (-1, 1):
        for k, (ang, ln) in enumerate(((-60, 210), (-20, 230), (20, 230), (60, 200))):
            a = math.radians(ang)
            kx, ky = cx + sx * 90 * s, cy - 10 * s + (k - 1.5) * 12
            jx, jy = kx + sx * ln * 0.55 * s, ky - 90 * s * (1 if ang < 0 else 0.4) - 20 * s
            ex, ey = kx + sx * ln * s, ky + 40 * s + k * 34 * s
            line(c, [(kx, ky), (jx, jy), (ex, ey)], OL, 22)
            line(c, [(kx, ky), (jx, jy), (ex, ey)], rgba(shade(body, 1.2)), 12)
    ell(c, cx, cy + 70 * s, 100 * s, 120 * s, rgba(body))
    ell(c, cx - 28 * s, cy + 20 * s, 26 * s, 36 * s, rgba(shade(body, 1.5)), ol=False)
    if p.get("hourglass"):
        poly(c, [(cx - 26, cy + 60), (cx + 26, cy + 60), (cx, cy + 108)], (220, 40, 40, 255), w=4)
        poly(c, [(cx - 26, cy + 156), (cx + 26, cy + 156), (cx, cy + 108)], (220, 40, 40, 255), w=4)
    ell(c, cx, cy - 40 * s, 80 * s, 66 * s, rgba(shade(body, 1.1)))
    for (dx, dy, r) in ((-30, -50, 16), (30, -50, 16), (-58, -30, 11), (58, -30, 11), (-12, -76, 9), (12, -76, 9)):
        c.glow(cx + dx * s, cy + dy * s, r * 2.4, (255, 60, 60), 0.5)
        ell(c, cx + dx * s, cy + dy * s, r * s, r * s, (255, 70, 70, 255), w=4)
        ell(c, cx + dx * s - 3, cy + dy * s - 3, r * 0.3 * s, r * 0.3 * s, (255, 255, 255, 255), ol=False)
    for sx in (-1, 1):
        poly(c, [(cx + sx * 20, cy - 4), (cx + sx * 44, cy + 40), (cx + sx * 10, cy + 20)], (240, 236, 220, 255), w=4)
    if p.get("drip"):
        for sx in (-1, 1):
            ell(c, cx + sx * 32, cy + 64, 8, 14, (110, 240, 80, 255), w=3)
    if p.get("eggs"):
        for (x, y) in ((90, 420), (150, 450), (370, 440), (430, 410)):
            ell(c, x, y, 28, 34, (240, 230, 200, 255), w=5)


def harpy(c, p):
    cx, cy = 256, 262
    feather = p.get("feather", (172, 70, 120))
    wing(c, cx - 70, cy + 40, 230, 260, -1, feather)
    wing(c, cx + 70, cy + 40, 230, 260, 1, feather)
    ell(c, cx, cy + 40, 112, 130, rgba(shade(feather, 1.15)))
    for k in range(6):
        for sx in (-1, 1):
            poly(c, [(cx + sx * (20 + k * 16), cy + 80 + k * 18), (cx + sx * (50 + k * 16), cy + 110 + k * 18), (cx + sx * (10 + k * 16), cy + 120 + k * 18)],
                 rgba(shade(feather, 0.85)), w=3)
    ell(c, cx, cy - 50, 98, 92, rgba((232, 196, 168)))
    for sx in (-1, 1):
        poly(c, [(cx + sx * 70, cy - 120), (cx + sx * 120, cy - 190), (cx + sx * 104, cy - 100)], rgba(feather), w=5)
        ell(c, cx + sx * 40, cy - 66, 22, 18, (250, 250, 240, 255), w=5)
        ell(c, cx + sx * 40, cy - 66, 9, 11, (220, 140, 20, 255), ol=False)
        ell(c, cx + sx * 40, cy - 66, 4, 8, OL, ol=False)
        line(c, [(cx + sx * 66, cy - 94), (cx + sx * 20, cy - 76)], OL, 8)
    poly(c, [(cx - 26, cy - 40), (cx + 26, cy - 40), (cx, cy + 40)], (250, 200, 50, 255), w=6)
    line(c, [(cx - 22, cy - 6), (cx + 22, cy - 6)], OL, 5)
    for sx in (-1, 1):
        poly(c, [(cx + sx * 40, cy + 150), (cx + sx * 80, cy + 190), (cx + sx * 30, cy + 186)], (250, 200, 50, 255), w=5)


def raptor(c, p):
    cx, cy = 256, 260
    skin = p.get("skin", (110, 170, 80))
    s = p.get("scale", 1.0)
    for k, sx in enumerate((-80, -40, 0, 40, 80)):
        poly(c, [(cx + sx - 22, cy - 100 * s), (cx + sx + 22, cy - 100 * s), (cx + sx * 1.4, cy - (210 - abs(sx) * 0.7) * s)],
             rgba(p.get("crest", (230, 90, 70))), w=5)
    poly(c, [(cx - 130 * s, cy - 70 * s), (cx + 130 * s, cy - 70 * s), (cx + 100 * s, cy + 40 * s), (cx + 60 * s, cy + 150 * s),
             (cx - 60 * s, cy + 150 * s), (cx - 100 * s, cy + 40 * s)], rgba(skin))
    for sx in (-1, 1):
        ex, ey = cx + sx * 72 * s, cy - 36 * s
        ell(c, ex, ey, 26 * s, 22 * s, (255, 220, 70, 255), w=5)
        ell(c, ex, ey, 7 * s, 18 * s, OL, ol=False)
        line(c, [(ex - sx * 36 * s, ey - 6 * s), (ex + sx * 28 * s, ey - 30 * s)], OL, 10)
        ell(c, cx + sx * 26 * s, cy + 40 * s, 7 * s, 9 * s, OL, ol=False)
    c.d.rectangle([cx - 66 * s, cy + 96 * s, cx + 66 * s, cy + 132 * s], fill=(120, 30, 44, 255), outline=OL, width=6)
    for k in range(-3, 4):
        tx = cx + k * 18 * s
        poly(c, [(tx - 7 * s, cy + 96 * s), (tx + 7 * s, cy + 96 * s), (tx, cy + 120 * s)], (250, 248, 235, 255), w=3)
    for k in range(5):
        ell(c, cx - 80 * s + k * 40 * s, cy - 10 * s + (k % 2) * 40 * s, 10 * s, 8 * s, rgba(shade(skin, 0.7)), ol=False)


def devilsaur(c, p):
    cx, cy = 256, 256
    skin = (176, 96, 60)
    poly(c, [(cx - 170, cy - 40), (cx - 120, cy - 130), (cx, cy - 150), (cx + 120, cy - 130), (cx + 170, cy - 40),
             (cx + 150, cy + 60), (cx + 100, cy + 170), (cx - 100, cy + 170), (cx - 150, cy + 60)], rgba(skin))
    for k in range(-3, 4):
        poly(c, [(cx + k * 38 - 14, cy - 140 + abs(k) * 8), (cx + k * 38 + 14, cy - 140 + abs(k) * 8), (cx + k * 38, cy - 190 + abs(k) * 12)],
             (70, 50, 54, 255), w=5)
    for sx in (-1, 1):
        ex, ey = cx + sx * 84, cy - 70
        ell(c, ex, ey, 24, 20, (255, 210, 60, 255), w=5)
        ell(c, ex, ey, 6, 16, OL, ol=False)
        line(c, [(ex - sx * 40, ey - 8), (ex + sx * 30, ey - 34)], OL, 11)
        ell(c, cx + sx * 28, cy + 6, 8, 11, OL, ol=False)
    c.d.rectangle([cx - 110, cy + 70, cx + 110, cy + 136], fill=(120, 30, 44, 255), outline=OL, width=7)
    for k in range(-5, 6):
        tx = cx + k * 20
        poly(c, [(tx - 8, cy + 70), (tx + 8, cy + 70), (tx, cy + 108)], (250, 248, 235, 255), w=3)
    for k in range(-4, 5):
        tx = cx + k * 24
        poly(c, [(tx - 8, cy + 136), (tx + 8, cy + 136), (tx, cy + 102)], (250, 248, 235, 255), w=3)
    for (dx, dy) in ((-100, -30), (100, -30), (0, -100), (-60, 10), (60, 10)):
        ell(c, cx + dx, cy + dy, 14, 11, rgba(shade(skin, 0.65)), ol=False)


def goblin(c, p):
    cx, cy = 256, 262
    skin = p.get("skin", (120, 190, 70))
    for sx in (-1, 1):
        poly(c, [(cx + sx * 92, cy - 50), (cx + sx * 226, cy - 126), (cx + sx * 190, cy - 20), (cx + sx * 110, cy + 24)], rgba(skin))
        poly(c, [(cx + sx * 112, cy - 40), (cx + sx * 196, cy - 98), (cx + sx * 172, cy - 22), (cx + sx * 124, cy + 6)], rgba((210, 150, 130)), w=4)
    ell(c, cx, cy, 124, 112, rgba(skin))
    poly(c, [(cx - 22, cy - 20), (cx + 22, cy - 20), (cx + 34, cy + 34), (cx, cy + 50), (cx - 34, cy + 34)], rgba(shade(skin, 1.2)))
    for sx in (-1, 1):
        ex, ey = cx + sx * 54, cy - 34
        ell(c, ex, ey, 28, 20, (250, 244, 210, 255), w=5)
        ell(c, ex + sx * -3, ey + 3, 11, 11, (200, 40, 40, 255) if p.get("redeye") else (40, 30, 24, 255), ol=False)
        c.d.rectangle([ex - 30, ey - 24, ex + 30, ey - 6], fill=rgba(shade(skin, 0.82)), outline=OL, width=5)
    c.d.chord([cx - 80, cy + 34, cx + 80, cy + 118], 0, 180, fill=(120, 30, 44, 255), outline=OL, width=7)
    for k in range(-3, 4):
        tx = cx + k * 20
        col = rgba(GOLD) if p.get("goldteeth") and abs(k) == 1 else (250, 248, 235, 255)
        poly(c, [(tx - 8, cy + 72), (tx + 8, cy + 72), (tx, cy + 92)], col, w=3)
    acc = p.get("acc", [])
    if "goggles" in acc:
        goggles(c, cx, cy - 96, 180)
    if "hat" in acc:
        poly(c, [(cx - 120, cy - 76), (cx - 80, cy - 170), (cx + 80, cy - 170), (cx + 120, cy - 76)], (150, 100, 70, 255))
        c.d.rectangle([cx - 150, cy - 90, cx + 150, cy - 70], fill=(120, 80, 54, 255), outline=OL, width=6)
    if "tophat" in acc:
        rrect(c, cx - 132, cy - 100, cx + 132, cy - 76, 8, (28, 26, 34, 255))
        rrect(c, cx - 84, cy - 236, cx + 84, cy - 88, 14, (36, 34, 44, 255))
        c.d.rectangle([cx - 84, cy - 122, cx + 84, cy - 98], fill=rgba(GOLD), outline=OL, width=5)
    if "monocle" in acc:
        ell(c, cx + 54, cy - 34, 36, 36, (0, 0, 0, 0), w=7)
        c.d.ellipse([cx + 54 - 36, cy - 34 - 36, cx + 54 + 36, cy - 34 + 36], outline=rgba(GOLD), width=6)
        line(c, [(cx + 54, cy + 2), (cx + 80, cy + 120)], rgba(GOLD), 4)
    if "crown" in acc:
        crown(c, cx, cy - 100, 170)
    if "bomb" in acc:
        bomb(c, 410, 400, 56)
    if "flask" in acc:
        flask(c, 410, 390, 150, p.get("flaskcol", (90, 220, 120)))
    if "sack" in acc:
        sack(c, 410, 410, 66)
    if "coins" in acc:
        coin_pile(c, 110, 430, 56)
    if "saw" in acc:
        gear(c, 410, 400, 76, (190, 196, 206, 255), 12)
    if "helm" in acc:
        poly(c, [(cx - 122, cy - 40), (cx - 100, cy - 140), (cx, cy - 168), (cx + 100, cy - 140), (cx + 122, cy - 40), (cx + 90, cy - 80), (cx - 90, cy - 80)], rgba(STEEL))
    if "shieldfx" in acc:
        c.glow(cx, cy, 220, (120, 200, 255), 0.3)
    if "apron" in acc:
        poly(c, [(cx - 160, 512), (cx - 120, 392), (cx + 120, 392), (cx + 160, 512)], (136, 96, 60, 255))
        rrect(c, cx - 50, 436, cx + 50, 486, 8, (112, 76, 46, 255))
        line(c, [(cx - 120, 392), (cx - 60, 350)], OL, 10)
        line(c, [(cx + 120, 392), (cx + 60, 350)], OL, 10)
    if "labcoat" in acc:
        poly(c, [(cx - 170, 512), (cx - 110, 372), (cx - 30, 360), (cx, 420), (cx + 30, 360), (cx + 110, 372), (cx + 170, 512)],
             (236, 238, 240, 255))
        ell(c, cx - 70, 450, 16, 12, (170, 90, 200, 200), ol=False)
        ell(c, cx + 80, 470, 12, 10, (90, 200, 120, 200), ol=False)
    if "mohawk" in acc:
        poly(c, [(cx - 70, cy - 98), (cx - 52, cy - 190), (cx - 24, cy - 128), (cx, cy - 214), (cx + 24, cy - 128),
                 (cx + 52, cy - 190), (cx + 70, cy - 98)], (210, 60, 50, 255))
    if "gscar" in acc:
        scar(c, cx - 78, cy - 60, cx - 36, cy + 24)
    if "warts" in acc:
        for (dx, dy, r) in ((-86, 18, 7), (-62, 52, 5), (80, 30, 8), (96, -4, 5), (0, -62, 5)):
            ell(c, cx + dx, cy + dy, r, r, rgba(shade(skin, 0.7)), w=3)
    if "gchain" in acc:
        chain(c, cx, 372, 90)
    if "gbandolier" in acc:
        bandolier(c, cx, 360)
    if "geyepatch" in acc:
        eyepatch(c, cx - 54, cy - 34, 28)


def undead(c, p):
    cx, cy = 256, 246
    bone = p.get("bone", (232, 226, 204))
    glowc = p.get("glow", (120, 255, 140))
    acc = p.get("acc", [])
    if "robe" in acc:
        poly(c, [(cx - 220, 480), (cx - 170, 340), (cx - 150, 200), (cx - 100, 90), (cx, 56), (cx + 100, 90), (cx + 150, 200),
                 (cx + 170, 340), (cx + 220, 480)], rgba(p.get("robecol", (84, 52, 120))))
    if "flames" in acc:
        flames(c, cx, cy - 90, 260, 170, outer=(90, 230, 220), inner=(220, 255, 255))
    ell(c, cx, cy - 10, 116, 110, rgba(bone))
    poly(c, [(cx - 82, cy + 60), (cx + 82, cy + 60), (cx + 66, cy + 138), (cx - 66, cy + 138)], rgba(shade(bone, 0.92)))
    for k in range(-3, 4):
        c.d.rectangle([cx + k * 20 - 8, cy + 60, cx + k * 20 + 8, cy + 104], fill=(250, 248, 235, 255), outline=OL, width=4)
    for sx in (-1, 1):
        ex, ey = cx + sx * 48, cy - 10
        ell(c, ex, ey, 30, 34, (18, 14, 24, 255), w=6)
        c.glow(ex, ey, 52, glowc, 0.8)
        ell(c, ex, ey, 11, 11, rgba(shade(glowc, 1.3)), ol=False)
        line(c, [(ex - sx * 36, ey - 30), (ex + sx * 28, ey - 48)], OL, 9)
    poly(c, [(cx, cy + 14), (cx + 20, cy + 50), (cx - 20, cy + 50)], (24, 18, 28, 255), w=4)
    for (a, b) in (((cx - 70, cy - 70), (cx - 50, cy - 40)),):
        line(c, [a, b], rgba(shade(bone, 0.7)), 5)
    if "helm" in acc:
        poly(c, [(cx - 126, cy + 10), (cx - 122, cy - 100), (cx, cy - 150), (cx + 122, cy - 100), (cx + 126, cy + 10),
                 (cx + 90, cy - 20), (cx + 24, cy - 50), (cx + 24, cy + 10), (cx - 24, cy + 10), (cx - 24, cy - 50), (cx - 90, cy - 20)],
             rgba(p.get("helmcol", (110, 100, 96))))
        if p.get("rust", True):
            for (x, y) in ((-80, -80), (60, -100), (90, -40)):
                ell(c, cx + x, cy + y, 14, 10, (150, 84, 50, 255), ol=False)
    if "darkhelm" in acc:
        poly(c, [(cx - 130, cy + 40), (cx - 130, cy - 110), (cx, cy - 160), (cx + 130, cy - 110), (cx + 130, cy + 40),
                 (cx + 80, cy + 20), (cx + 70, cy - 40), (cx - 70, cy - 40), (cx - 80, cy + 20)], (44, 46, 60, 255))
        line(c, [(cx, cy - 160), (cx, cy - 40)], (90, 200, 255, 255), 6)
        horns(c, cx, cy - 110, 100, 120, col=(70, 74, 92))
        for sx in (-1, 1):
            ex, ey = cx + sx * 46, cy - 10
            c.glow(ex, ey, 56, (90, 200, 255), 0.9)
            ell(c, ex, ey, 20, 12, (200, 245, 255, 255), w=4)
    if "hood" in acc:
        poly(c, [(cx - 140, cy + 100), (cx - 150, cy - 40), (cx - 90, cy - 150), (cx, cy - 190), (cx + 90, cy - 150), (cx + 150, cy - 40),
                 (cx + 140, cy + 100), (cx + 96, cy + 30), (cx + 90, cy - 60), (cx, cy - 100), (cx - 90, cy - 60), (cx - 96, cy + 30)],
             rgba(p.get("robecol", (84, 52, 120))))
    if "shield" in acc:
        shield(c, 120, 400, 90, (96, 90, 100), "skull")
    if "staff" in acc:
        line(c, [(420, 490), (400, 170)], OL, 18)
        line(c, [(420, 490), (400, 170)], rgba((86, 70, 80)), 10)
        c.glow(400, 150, 70, glowc, 0.95)
        skull_mark(c, 400, 150, 32)
    if "sword" in acc:
        sword(c, 440, 480, 400, 200, glow=(90, 200, 255), col=(170, 215, 240))
    if "bones" in acc:
        line(c, [(60, 470), (140, 400)], OL, 22)
        line(c, [(60, 470), (140, 400)], (235, 230, 210, 255), 12)
    if "wisps" in acc:
        for (x, y) in ((70, 140), (440, 160), (60, 360), (450, 380)):
            c.glow(x, y, 46, glowc, 0.8)
            ell(c, x, y, 10, 10, rgba(shade(glowc, 1.4)), ol=False)


def token(c, p):
    """small pieces for summoned tokens"""
    kind = p["kind"]
    if kind == "murloc":
        murloc(c, dict(p, scale=0.62, dy=40, eyes=1.25))
    elif kind == "golem":
        construct(c, dict(p, scale=0.8, gears=False, cracks=[(-60, -80, -20, -30), (50, 40, 90, 80), (-30, 60, -70, 100)]))
    elif kind == "fel":
        c.glow(256, 256, 190, (110, 255, 90), 0.9)
        poly(c, [(256, 60), (330, 180), (300, 360), (256, 450), (212, 360), (182, 180)], (80, 220, 70, 255))
        poly(c, [(256, 100), (300, 190), (280, 340), (256, 400), (232, 340), (212, 190)], (170, 255, 120, 255), ol=False)
        for sx in (-1, 1):
            poly(c, [(256 + sx * 60, 240), (256 + sx * 170, 200), (256 + sx * 120, 290)], (70, 200, 60, 255), w=5)
    elif kind == "parts":
        gear(c, 190, 280, 110, (150, 160, 180, 255), 10)
        gear(c, 330, 200, 80, (180, 150, 90, 255), 8)
        gear(c, 340, 350, 60, (120, 130, 150, 255), 7)
        line(c, [(80, 400), (200, 440)], OL, 20)
        line(c, [(80, 400), (200, 440)], (190, 196, 206, 255), 10)


def elemental(c, p):
    """living forces: flame sprite, stone servant, storm whirler, magma behemoth, rift walker"""
    kind = p["kind"]
    cx, cy = 256, 262
    if kind == "sprite":
        c.glow(cx, cy, 170, (255, 140, 50), 0.8)
        poly(c, [(cx, 70), (cx + 40, 150), (cx + 120, 230), (cx + 130, 340), (cx + 70, 440), (cx, 460), (cx - 70, 440),
                 (cx - 130, 340), (cx - 120, 230), (cx - 40, 150)], (240, 90, 40, 255))
        poly(c, [(cx, 150), (cx + 70, 250), (cx + 80, 350), (cx + 40, 430), (cx, 440), (cx - 40, 430), (cx - 80, 350), (cx - 70, 250)],
             (255, 170, 60, 255), ol=False)
        poly(c, [(cx, 260), (cx + 40, 340), (cx + 24, 420), (cx, 432), (cx - 24, 420), (cx - 40, 340)], (255, 236, 130, 255), ol=False)
        for sx in (-1, 1):
            eye(c, cx + sx * 42, 300, 24, iris=(60, 30, 20), look=(sx * -0.3, 0.2))
        line(c, [(cx - 36, 372), (cx, 392), (cx + 36, 372)], OL, 8)
    elif kind == "stone":
        pts = [(cx - 160, 440), (cx - 190, 300), (cx - 130, 150), (cx - 40, 90), (cx + 60, 100), (cx + 150, 170), (cx + 190, 310),
               (cx + 150, 440)]
        poly(c, pts, (130, 124, 118, 255))
        poly(c, [(cx - 110, 440), (cx - 130, 320), (cx - 70, 200), (cx, 150), (cx + 80, 180), (cx + 120, 320), (cx + 100, 440)],
             (156, 148, 138, 255), ol=False)
        for (x0, y0, x1, y1) in ((-120, 200, -60, 260), (80, 160, 130, 230), (-30, 380, 30, 430)):
            line(c, [(cx + x0, y0), (cx + x1, y1)], (92, 86, 80, 255), 8)
        for sx in (-1, 1):
            c.glow(cx + sx * 56, 290, 46, (255, 200, 90), 0.8)
            ell(c, cx + sx * 56, 290, 24, 18, (255, 226, 130, 255), w=5)
        poly(c, [(cx - 60, 372), (cx + 60, 372), (cx + 40, 400), (cx - 40, 400)], (60, 54, 52, 255), w=5)
        ell(c, cx - 100, 150, 40, 18, (90, 150, 70, 255), ol=False)
    elif kind == "storm":
        c.glow(cx, cy, 200, (150, 180, 255), 0.7)
        for (x, y, rx, ry, col) in ((cx - 100, 300, 120, 80, (120, 130, 170)), (cx + 100, 300, 120, 80, (120, 130, 170)),
                                    (cx, 220, 150, 100, (150, 160, 200)), (cx - 60, 360, 110, 70, (100, 110, 150)),
                                    (cx + 70, 360, 110, 70, (100, 110, 150))):
            ell(c, x, y, rx, ry, rgba(col))
        for sx in (-1, 1):
            eye(c, cx + sx * 56, 250, 26, iris=(40, 60, 140), glow=(160, 200, 255), look=(sx * -0.3, 0.1))
        line(c, [(cx - 40, 320), (cx, 334), (cx + 40, 320)], OL, 8)
        poly(c, [(cx + 20, 360), (cx + 70, 420), (cx + 40, 420), (cx + 90, 500), (cx - 10, 430), (cx + 20, 430)], (255, 238, 110, 255), w=5)
    elif kind == "magma":
        pts = [(cx - 190, 450), (cx - 200, 290), (cx - 120, 150), (cx - 40, 110), (cx + 60, 110), (cx + 140, 160), (cx + 200, 290),
               (cx + 190, 450)]
        poly(c, pts, (70, 56, 60, 255))
        for (a, b, d, e2) in ((-120, 200, -60, 330), (60, 160, 110, 290), (-20, 340, 30, 450), (130, 340, 70, 450), (-30, 150, 10, 230)):
            line(c, [(cx + a, b), (cx + d, e2)], (255, 120, 40, 255), 14)
            line(c, [(cx + a, b), (cx + d, e2)], (255, 220, 90, 255), 6)
        horns(c, cx, 150, 110, 120, col=(60, 50, 54))
        for sx in (-1, 1):
            c.glow(cx + sx * 66, 270, 50, (255, 130, 40), 0.9)
            ell(c, cx + sx * 66, 270, 28, 20, (255, 210, 80, 255), w=5)
        poly(c, [(cx - 70, 370), (cx + 70, 370), (cx + 50, 410), (cx - 50, 410)], (255, 120, 40, 255), w=5)
        flames(c, cx, 120, 150, 90)
    elif kind == "rift":
        c.glow(cx, cy, 210, (170, 90, 255), 0.9)
        ell(c, cx, cy, 170, 190, (96, 40, 150, 255), w=9)
        ell(c, cx, cy, 130, 150, (30, 10, 60, 255), ol=False)
        ell(c, cx, cy, 80, 96, (10, 0, 24, 255), ol=False)
        for k in range(8):
            a = k * math.pi / 4
            poly(c, [(cx + 160 * math.cos(a - .12), cy + 180 * math.sin(a - .12)), (cx + 230 * math.cos(a), cy + 250 * math.sin(a)),
                     (cx + 160 * math.cos(a + .12), cy + 180 * math.sin(a + .12))], (200, 150, 255, 255), w=4)
        for sx in (-1, 1):
            eye(c, cx + sx * 40, cy - 14, 22, iris=(240, 220, 255), white=(255, 255, 255), glow=(220, 170, 255))


def spellicon(c, p):
    """shop spells are drawn as objects, not creatures"""
    kind = p["kind"]
    cx, cy = 256, 262
    if kind == "whetstone":
        c.glow(cx, cy, 190, (255, 210, 90), 0.5)
        poly(c, [(110, 380), (350, 330), (400, 400), (160, 450)], (120, 116, 124, 255))
        poly(c, [(130, 380), (340, 338), (370, 380), (160, 424)], (150, 146, 154, 255), ol=False)
        sword(c, 270, 330, 400, 130, glow=(255, 220, 120))
        for (x, y) in ((330, 150), (400, 220), (200, 130), (140, 220)):
            star(c, x, y, 22, 7, 4, (255, 238, 150, 255), ol=False)
    elif kind == "meal":
        c.glow(cx, cy, 190, (255, 170, 80), 0.5)
        ell(c, 250, 240, 150, 120, (180, 98, 48, 255))
        ell(c, 230, 220, 100, 70, (216, 130, 64, 255), ol=False)
        poly(c, [(340, 320), (440, 420), (410, 450), (310, 360)], (240, 232, 214, 255))
        ell(c, 440, 440, 30, 30, (240, 232, 214, 255))
        ell(c, 410, 462, 26, 26, (240, 232, 214, 255))
        for (x, y) in ((140, 130), (330, 120)):
            star(c, x, y, 18, 6, 4, (120, 255, 150, 255), ol=False)
    elif kind == "blessing":
        c.glow(cx, cy, 220, (255, 230, 130), 0.9)
        for k in range(12):
            a = k * math.pi / 6
            line(c, [(cx + 120 * math.cos(a), cy + 120 * math.sin(a)), (cx + 220 * math.cos(a), cy + 220 * math.sin(a))],
                 (255, 238, 150, 255), 8)
        shield(c, cx, cy + 10, 128, (80, 130, 220), "cross")
    elif kind == "stock":
        c.glow(cx, cy, 180, (140, 220, 255), 0.5)
        rrect(c, 130, 250, 390, 440, 16, (150, 104, 60, 255))
        for x in (190, 256, 322):
            line(c, [(x, 250), (x, 440)], (112, 76, 44, 255), 8)
        line(c, [(130, 340), (390, 340)], (112, 76, 44, 255), 8)
        for (x, y, col) in ((170, 200, (255, 120, 120)), (256, 180, (120, 220, 255)), (340, 200, (255, 230, 100))):
            ell(c, x, y, 30, 30, rgba(col), w=5)
        for sgn in (1, -1):
            a0 = 0 if sgn == 1 else math.pi
            pts = [(cx + 150 * math.cos(a0 + k * 0.12), 140 + 90 * math.sin(a0 + k * 0.12)) for k in range(0, 18)]
            line(c, pts, (255, 255, 255, 255), 10)
        poly(c, [(cx + 160, 70), (cx + 210, 110), (cx + 140, 124)], (255, 255, 255, 255), w=4)
        poly(c, [(cx - 160, 210), (cx - 210, 170), (cx - 140, 156)], (255, 255, 255, 255), w=4)


SPECIES = {
    "elemental": elemental, "spellicon": spellicon,
    "murloc": murloc, "humanoid": humanoid, "kobold": kobold, "gnoll": gnoll, "construct": construct,
    "cannon": cannon, "tank": tank, "spider": spider, "harpy": harpy, "raptor": raptor, "devilsaur": devilsaur,
    "goblin": goblin, "undead": undead, "token": token,
}

# trait -> (background colour, pattern)
BACKDROPS = {
    "Murloc": ((40, 140, 170), "waves"),
    "Defias": ((170, 52, 52), "stripes"),
    "Kobold": ((160, 120, 60), "rocks"),
    "Gnoll": ((170, 98, 40), "claws"),
    "Construct": ((90, 110, 150), "gears"),
    "Beast": ((70, 150, 70), "leaves"),
    "Goblin": ((150, 170, 40), "coins"),
    "Undead": ((96, 70, 150), "mist"),
    "Token": ((100, 100, 110), "rocks"),
    "Elemental": ((200, 100, 50), "rocks"),
    "Spell": ((110, 70, 170), "mist"),
}

# ---------------------------------------------------------------------------
# the roster: name -> (trait, species, options)
# ---------------------------------------------------------------------------
RED = (176, 40, 44)
UNITS = {
    # Murloc
    "Murloc Hatchling": ("Murloc", "murloc", dict(scale=0.7, dy=42, eyes=1.35, sparkles=0, acc=[], bg=((70, 170, 190), "waves"))),
    "Murloc Tidehunter": ("Murloc", "murloc", dict(acc=["spear", "stripes"])),
    "Murloc Warleader": ("Murloc", "murloc", dict(skin=(60, 150, 190), acc=["helm", "spear", "warpaint", "mscar"], scale=1.05, bg=((30, 110, 140), "claws"))),
    "Murloc Tidecaller": ("Murloc", "murloc", dict(skin=(70, 130, 210), fin=(120, 90, 230), acc=["shellstaff", "sparkles", "pearls"], eyeglow=(120, 220, 255), bg=((60, 90, 170), "mist"))),
    "Murloc Tidal Lord": ("Murloc", "murloc", dict(skin=(54, 120, 190), fin=(60, 200, 230), acc=["crown", "trident", "pearls"], scale=1.08, bg=((30, 100, 160), "waves"))),
    "Murloc King Mrgl": ("Murloc", "murloc", dict(skin=(60, 170, 120), fin=(250, 190, 60), acc=["crown", "trident", "sparkles"], scale=1.1, eyeglow=(255, 230, 120))),
    # Defias
    "Defias Thug": ("Defias", "humanoid", dict(cloth=(120, 52, 44), mask=RED, hood=False, acc=["scar", "stubble", "dagger"])),
    "Defias Cutpurse": ("Defias", "humanoid", dict(cloth=(60, 52, 70), coat=(40, 36, 50), mask=RED, acc=["dagger", "bandana_top", "earring", "coins"], skin=(210, 166, 130), bg=((100, 54, 120), "stripes"))),
    "Defias Enforcer": ("Defias", "humanoid", dict(cloth=(110, 44, 40), mask=RED, acc=["helm", "sword", "pauldrons", "scar"], bg=((120, 76, 70), "rocks"))),
    "Defias Bombardier": ("Defias", "humanoid", dict(cloth=(96, 70, 44), mask=RED, acc=["goggles", "bomb", "bandolier"], bg=((196, 110, 40), "gears"))),
    "Defias Kingpin": ("Defias", "humanoid", dict(cloth=(54, 40, 44), coat=(100, 30, 36), mask=RED, acc=["tophat", "cigar", "chain"], band=(190, 40, 44), bg=((150, 112, 40), "coins"))),
    "Edwin VanCleef": ("Defias", "humanoid", dict(cloth=(50, 30, 36), coat=(150, 30, 40), mask=RED, acc=["tricorn", "eyepatch", "sword", "earring", "scar"], skin=(214, 170, 134), bg=((130, 28, 54), "stripes"))),
    "Defias Overlord": ("Defias", "humanoid", dict(cloth=(70, 30, 36), coat=(120, 30, 36), mask=RED, acc=["horns", "spikes", "sword", "skullmask"], hood=True, bg=((70, 24, 34), "claws"))),
    # Kobold
    "Kobold Miner": ("Kobold", "kobold", dict(acc=["candle", "pickaxe"])),
    "Kobold Geomancer": ("Kobold", "kobold", dict(fur=(150, 120, 100), acc=["candle", "crystal"], eyeglow=(120, 200, 255))),
    "Kobold Tunneler": ("Kobold", "kobold", dict(fur=(168, 118, 70), acc=["goggles", "drill"])),
    # Gnoll
    "Gnoll Pup": ("Gnoll", "gnoll", dict(scale=0.78, acc=[])),
    "Gnoll Brute": ("Gnoll", "gnoll", dict(acc=["scar", "axe"])),
    "Gnoll Warden": ("Gnoll", "gnoll", dict(fur=(176, 130, 80), acc=["helm", "spikes"])),
    "Gnoll Chieftain": ("Gnoll", "gnoll", dict(mane=(60, 40, 30), acc=["bone", "warpaint"])),
    "Gnoll Warlord": ("Gnoll", "gnoll", dict(fur=(150, 110, 70), mane=(50, 34, 28), acc=["crown", "warpaint", "spikes"])),
    # Construct
    "Harvest Golem": ("Construct", "construct", dict(metal=(190, 150, 80), eye=(255, 220, 90), acc=["straw", "hat"], cyclops=False)),
    "Gnomish Tinker": ("Construct", "construct", dict(metal=(120, 170, 200), eye=(120, 255, 200), acc=["goggles", "antenna", "wrench"], scale=0.9)),
    "Fel Golem": ("Construct", "construct", dict(metal=(70, 100, 70), eye=(120, 255, 70), acc=["horns"], horncol=(50, 60, 50), cyclops=True)),
    "Fel Cannon": ("Construct", "cannon", dict(glow=(120, 255, 90))),
    "Mechano-Tank": ("Construct", "tank", dict(metal=(110, 128, 112))),
    "Annihilator": ("Construct", "construct", dict(metal=(96, 84, 100), eye=(255, 70, 60), acc=["horns", "antenna"], cyclops=True, scale=1.05,
                                                   cracks=[(-90, -80, -50, -30), (80, -90, 100, -40)])),
    "Molten Colossus": ("Construct", "construct", dict(metal=(80, 70, 78), eye=(255, 150, 40), acc=["flames"], cyclops=True, scale=1.05,
                                                       cracks=[(-100, -60, -40, 10), (90, -70, 40, -10), (-60, 100, -30, 40), (70, 90, 100, 20)])),
    # Beast
    "Cave Spider": ("Beast", "spider", dict(body=(70, 56, 76), scale=0.9, drip=True)),
    "Black Widow": ("Beast", "spider", dict(body=(34, 30, 40), hourglass=True, scale=1.0, drip=True)),
    "Elder Broodmother": ("Beast", "spider", dict(body=(70, 46, 64), eggs=True, scale=1.0)),
    "Harpy Screecher": ("Beast", "harpy", dict()),
    "Venomhide Raptor": ("Beast", "raptor", dict(skin=(96, 170, 90))),
    "Devilsaur": ("Beast", "devilsaur", dict()),
    # Goblin
    "Goblin Merchant": ("Goblin", "goblin", dict(acc=["hat", "sack", "apron"], goldteeth=True, bg=((190, 150, 50), "coins"))),
    "Goblin Alchemist": ("Goblin", "goblin", dict(skin=(130, 190, 90), acc=["goggles", "flask", "labcoat", "warts"], flaskcol=(200, 90, 230), bg=((70, 150, 110), "mist"))),
    "Goblin Sapper": ("Goblin", "goblin", dict(acc=["helm", "bomb", "gscar", "gbandolier"], redeye=True, bg=((160, 92, 40), "rocks"))),
    "Goblin Shredder": ("Goblin", "goblin", dict(acc=["goggles", "saw", "mohawk", "geyepatch"], skin=(110, 180, 70), bg=((110, 126, 150), "gears"))),
    "Goblin Tycoon": ("Goblin", "goblin", dict(skin=(140, 196, 80), acc=["tophat", "monocle", "sack", "gchain"], goldteeth=True, bg=((130, 70, 150), "coins"))),
    "Trade Prince": ("Goblin", "goblin", dict(skin=(150, 200, 90), acc=["crown", "coins"], goldteeth=True)),
    # Undead
    "Risen Footman": ("Undead", "undead", dict(acc=["helm"])),
    "Bone Warden": ("Undead", "undead", dict(acc=["helm", "shield"], helmcol=(120, 120, 130), rust=False)),
    "Scourge Necromancer": ("Undead", "undead", dict(acc=["hood", "staff"], glow=(140, 255, 120))),
    "Kel'Thuzad's Revenant": ("Undead", "undead", dict(acc=["flames", "wisps"], glow=(120, 240, 255), bone=(215, 235, 240))),
    "Death Knight Champion": ("Undead", "undead", dict(acc=["darkhelm", "sword"], bone=(190, 200, 215))),
    # Elemental
    "Ember Sprite": ("Elemental", "elemental", dict(kind="sprite", bg=((190, 70, 40), "mist"))),
    "Stone Servant": ("Elemental", "elemental", dict(kind="stone", bg=((120, 110, 90), "rocks"))),
    "Storm Whirler": ("Elemental", "elemental", dict(kind="storm", bg=((70, 90, 170), "waves"))),
    "Magma Behemoth": ("Elemental", "elemental", dict(kind="magma", bg=((170, 60, 30), "rocks"))),
    "Rift Walker": ("Elemental", "elemental", dict(kind="rift", bg=((70, 30, 120), "mist"))),
    # aura, cleave, magnetic and rare additions to existing families
    "Howling Gnoll": ("Gnoll", "gnoll", dict(fur=(130, 104, 80), acc=["bone"], bg=((120, 80, 40), "claws"))),
    "Gnoll Rampager": ("Gnoll", "gnoll", dict(fur=(176, 120, 70), acc=["axe", "spikes", "scar"], bg=((150, 60, 30), "claws"))),
    "Pack Matriarch": ("Gnoll", "gnoll", dict(fur=(196, 152, 104), mane=(130, 50, 60), acc=["bone", "warpaint", "spikes"], bg=((140, 50, 70), "claws"))),
    "Bannerman Defias": ("Defias", "humanoid", dict(cloth=(70, 50, 100), coat=(60, 40, 80), mask=RED, acc=["helm", "banner"], bannercol=(110, 50, 170),
                                                    bg=((90, 60, 150), "stripes"))),
    "Clockwork Rivet": ("Construct", "construct", dict(metal=(200, 160, 90), eye=(120, 255, 200), acc=["goggles"], scale=0.75)),
    "Plating Drone": ("Construct", "construct", dict(metal=(120, 140, 170), eye=(255, 120, 60), acc=["antenna"], cyclops=True, scale=0.9)),
    "Overcharged Coil": ("Construct", "construct", dict(metal=(90, 60, 120), eye=(255, 240, 90), acc=["antenna", "flames"], cyclops=True,
                                                       bg=((120, 60, 160), "gears"))),
    "Gilded Magnate": ("Goblin", "goblin", dict(skin=(176, 200, 80), acc=["monocle", "coins", "gchain"], goldteeth=True, bg=((215, 175, 40), "coins"))),
    "Relic Seeker": ("Kobold", "kobold", dict(fur=(176, 136, 96), acc=["goggles", "crystal"], eyeglow=(255, 230, 120), bg=((190, 150, 50), "rocks"))),
    "Grave Colossus": ("Undead", "undead", dict(acc=["darkhelm", "shield", "flames"], glow=(120, 255, 130), bone=(170, 190, 170), bg=((60, 90, 70), "mist"))),
    # Tokens
    "Murloc Scout": ("Token", "token", dict(kind="murloc", skin=(80, 170, 170))),
    "Murloc Warrior": ("Token", "token", dict(kind="murloc", skin=(60, 140, 190), acc=["spear"])),
    "Murloc Brute": ("Token", "token", dict(kind="murloc", skin=(50, 130, 150), acc=["club"])),
    "Damaged Golem": ("Token", "token", dict(kind="golem", metal=(140, 130, 110), eye=(255, 200, 60))),
    "Fel Remnant": ("Token", "token", dict(kind="fel")),
    "Spare Parts": ("Token", "token", dict(kind="parts")),
}


SPELLS = {
    "Whetstone": ("Spell", "spellicon", dict(kind="whetstone")),
    "Hearty Meal": ("Spell", "spellicon", dict(kind="meal", bg=((170, 100, 50), "mist"))),
    "Blessing": ("Spell", "spellicon", dict(kind="blessing", bg=((200, 170, 60), "mist"))),
    "Fresh Stock": ("Spell", "spellicon", dict(kind="stock", bg=((60, 120, 170), "mist"))),
}


HEROES = {
    "Warlord Gor'zul": ("Hero", "humanoid", dict(bg=((150, 60, 40), "claws"), skin=(104, 160, 88), cloth=(90, 40, 36), coat=(110, 60, 40),
                                                 hood=False, acc=["helm", "horns", "tusks", "axe", "scar", "pauldrons", "warmarks"], angry=2, iris=(220, 150, 40))),
    "Tinker Sprocketwick": ("Hero", "humanoid", dict(bg=((80, 122, 176), "gears"), skin=(244, 206, 176), cloth=(60, 90, 150), coat=(70, 100, 140),
                                                     hood=False, hair=(70, 160, 220), mohawk=True, acc=["goggles", "wrench", "stubble", "earring"], angry=0)),
    "Baron Rivenbark": ("Hero", "humanoid", dict(bg=((126, 64, 126), "coins"), skin=(238, 200, 170), cloth=(80, 50, 100), coat=(110, 40, 90),
                                                 hood=False, beard=(110, 66, 40), acc=["tophat", "coins", "monocle", "chain", "cigar"], band=(240, 190, 40), angry=0)),
    "Venomancer Sssira": ("Hero", "humanoid", dict(bg=((50, 134, 72), "leaves"), skin=(156, 196, 112), cloth=(36, 112, 64), coat=(30, 80, 56),
                                                   hood=True, acc=["snake", "fangs", "earring"], iris=(255, 220, 60), angry=1)),
    "Stormcaller Rotok": ("Hero", "humanoid", dict(bg=((60, 100, 196), "waves"), skin=(104, 150, 206), cloth=(60, 80, 150), coat=(50, 70, 130),
                                                   hood=False, hair=(236, 240, 250), mohawk=True, acc=["lightning", "staff", "rune", "pauldrons"], staffglow=(255, 230, 110), angry=1)),
    "Shieldmaiden Brann": ("Hero", "humanoid", dict(bg=((132, 112, 92), "rocks"), skin=(232, 184, 152), cloth=(110, 100, 120), coat=(100, 100, 120),
                                                    hood=False, beard=(204, 98, 44), acc=["helm", "shield", "braids", "pauldrons"], shieldcol=(90, 120, 180), angry=1)),
    "Necromancer Vael": ("Hero", "humanoid", dict(bg=((92, 62, 142), "mist"), skin=(196, 206, 204), cloth=(66, 44, 98), coat=(50, 34, 80),
                                                  hood=True, acc=["skull", "staff", "scar", "rune"], staffglow=(140, 255, 140), iris=(140, 255, 140), angry=1)),
    "Smuggler Pip": ("Hero", "humanoid", dict(bg=((60, 104, 104), "stripes"), skin=(222, 172, 132), cloth=(50, 64, 56), coat=(44, 56, 60),
                                              hood=False, hair=(40, 30, 30), acc=["tricorn", "eyepatch", "dagger", "coins", "bandolier", "earring"], angry=1)),
}
UNITS.update(HEROES)
UNITS.update(SPELLS)


TIERS = {}   # name -> shop tier, filled from Core.lua in main()
AURA = {3: (120, 170, 255), 4: (200, 120, 255), 5: (255, 200, 70)}


def sparkles(c, n, col, seed):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.randint(40, S - 40), rnd.randint(40, S - 40)
        r = rnd.randint(7, 15)
        star(c, x, y, r, r * 0.28, 4, rgba(col, 230), ol=False)


def draw_unit(name):
    trait, species, opts = UNITS[name]
    base, pattern = opts.get("bg") or BACKDROPS[trait]
    seed = sum(ord(ch) for ch in name)
    c = Canvas()
    background(c, base, pattern, seed=seed)

    # figure on its own layer so it can get a drop shadow and a rim light
    fig = Canvas()
    SPECIES[species](fig, opts)
    alpha = fig.img.getchannel("A")

    tier = TIERS.get(name, 0)
    if tier in AURA:
        c.glow(256, 250, 250 if tier == 5 else 215, AURA[tier], 0.55 if tier == 5 else 0.38)

    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    shadow.putalpha(alpha.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.55)))
    c.img.alpha_composite(shadow, (8, 12))
    c.img.alpha_composite(fig.img)

    # light from the top left: brighten the upper-left, darken the lower-right, only where the figure is
    light = Image.linear_gradient("L").rotate(45).resize((S, S))      # white at the top-left after rotation
    hi = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    hi.putalpha(Image.composite(light, Image.new("L", (S, S), 0), alpha).point(lambda v: int(max(0, v - 150) * 0.55)))
    lo = Image.new("RGBA", (S, S), (10, 10, 30, 255))
    lo.putalpha(Image.composite(ImageOps.invert(light), Image.new("L", (S, S), 0), alpha).point(lambda v: int(max(0, v - 150) * 0.5)))
    c.img.alpha_composite(hi)
    c.img.alpha_composite(lo)

    if tier == 5:
        sparkles(c, 7, AURA[5], seed)
    elif tier == 4:
        sparkles(c, 3, AURA[4], seed)
    c.refresh()
    finish(c)
    return c.img.resize((CELL, CELL), Image.LANCZOS)


def core_names():
    """every unit and token name the Lua code can show"""
    src = open(os.path.join(ROOT, "Core.lua"), encoding="utf-8").read()
    units = re.findall(r'\{ name = "([^"]+)",\s+atk = ', src)
    tokens = re.findall(r'kind = "summon", name = "([^"]+)"', src)
    heroes = re.findall(r'\{ name = "([^"]+)", power = ', src)
    heroes += re.findall(r'\{ name = "([^"]+)",\s+cost = \d, needsTarget', src)   # shop spells
    for n, t in re.findall(r'\{ name = "([^"]+)",\s+atk = \d+, hp = \d+, tier = (\d)', src):
        TIERS[n] = int(t)
    return units, tokens, heroes


def main():
    units, tokens, heroes = core_names()
    missing = [n for n in units + tokens + heroes if n not in UNITS]
    extra = [n for n in UNITS if n not in units + tokens + heroes]
    if missing:
        sys.exit("missing art for: " + ", ".join(missing))
    if extra:
        print("note: art without a unit:", ", ".join(extra))

    names = units + [t for t in tokens if t not in units] + heroes
    per_page = COLS * COLS
    pages = []
    index = {}
    for i, name in enumerate(names):
        page, k = divmod(i, per_page)
        if page == len(pages):
            pages.append(Image.new("RGBA", (ATLAS, ATLAS), (0, 0, 0, 0)))
        col, row = k % COLS, k // COLS
        pages[page].paste(draw_unit(name), (col * CELL, row * CELL))
        index[name] = (col, row, page + 1)

    os.makedirs(os.path.join(ROOT, "Textures"), exist_ok=True)
    paths = []
    for n, img in enumerate(pages, 1):
        fname = "Units" if n == 1 else "Units%d" % n
        # top-left origin, 32-bit uncompressed TGA, like the other addons' textures
        img.save(os.path.join(ROOT, "Textures", fname + ".tga"))
        paths.append("Interface\\\\AddOns\\\\ForeverBoardBrawl\\\\Textures\\\\" + fname)
    for stale in os.listdir(os.path.join(ROOT, "Textures")):
        m = re.match(r"Units(\d+)\.tga$", stale)
        if m and int(m.group(1)) > len(pages):
            os.remove(os.path.join(ROOT, "Textures", stale))

    lines = ["-- Generated by scripts/make_art.py. Do not edit by hand.",
             "FBB = FBB or {}",
             "FBB.ART = {",
             "  atlases = {"]
    for pth in paths:
        lines.append('    "%s",' % pth)
    lines += ["  },", "  cell = %d," % CELL, "  size = %d," % ATLAS, "  index = {"]
    for name in names:
        col, row, page = index[name]
        lines.append('    ["%s"] = { %d, %d, %d },' % (name.replace('"', '\\"'), col, row, page))
    lines += ["  },", "}", ""]
    with open(os.path.join(ROOT, "Art.lua"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("wrote %d portraits on %d atlas page(s)" % (len(names), len(pages)))

    if "--sheet" in sys.argv:
        os.makedirs(os.path.join(ROOT, "preview"), exist_ok=True)
        cols = 8
        rows = (len(names) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 160, rows * 176), (14, 14, 20))
        d = ImageDraw.Draw(sheet)
        try:
            f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 11)
        except OSError:
            f = ImageFont.load_default()
        for i, name in enumerate(names):
            im = draw_unit(name).resize((144, 144), Image.LANCZOS)
            x, y = (i % cols) * 160 + 8, (i // cols) * 176 + 6
            sheet.paste(im, (x, y), im)
            d.text((x, y + 148), name[:24], fill=(220, 220, 230), font=f)
        sheet.save(os.path.join(ROOT, "preview", "units.png"))


if __name__ == "__main__":
    main()
