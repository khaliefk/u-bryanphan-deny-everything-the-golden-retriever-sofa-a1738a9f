#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Procedural editorial cartoon drawn with PIL: a golden retriever sits
proudly in the middle of a sofa cushion that has exploded, white fluff
everywhere, wearing the calm of a dog who is certain nothing happened.
Deterministic: fixed seed, no external assets. Writes /output/entry.png
(falling back to ./output/entry.png), 1024x1024.
"""
import math
import os
import random

from PIL import Image, ImageDraw

W = H = 1024
S = 2  # supersample factor, downscaled at the end for clean edges

# Limited punchy palette
WALL = (242, 227, 201)
WALL_D = (232, 211, 178)
FLOOR = (201, 139, 90)
FLOOR_D = (178, 118, 72)
RUG = (184, 74, 57)
RUG_D = (156, 58, 44)
SOFA = (46, 125, 116)
SOFA_L = (66, 150, 138)
SOFA_D = (30, 79, 73)
INK = (38, 34, 30)
GOLD = (232, 169, 76)
GOLD_D = (201, 127, 46)
GOLD_XD = (168, 100, 32)
CREAM = (247, 220, 172)
FLUFF = (255, 255, 255)
FLUFF_SH = (216, 210, 196)
PINK = (232, 150, 140)


def sc(v):
    return v * S


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), WALL)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def box(self, x0, y0, x1, y1):
        return [sc(x0), sc(y0), sc(x1), sc(y1)]

    def ellipse(self, cx, cy, rx, ry, **kw):
        self.d.ellipse(self.box(cx - rx, cy - ry, cx + rx, cy + ry), **kw)

    def circle(self, cx, cy, r, **kw):
        self.ellipse(cx, cy, r, r, **kw)

    def rrect(self, x0, y0, x1, y1, r, **kw):
        self.d.rounded_rectangle(self.box(x0, y0, x1, y1), radius=sc(r), **kw)

    def poly(self, pts, **kw):
        self.d.polygon([(sc(x), sc(y)) for x, y in pts], **kw)

    def line(self, pts, fill, width):
        self.d.line([(sc(x), sc(y)) for x, y in pts], fill=fill,
                    width=max(1, int(sc(width))), joint="curve")

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width):
        self.d.arc(self.box(cx - rx, cy - ry, cx + rx, cy + ry),
                   a0, a1, fill=fill, width=max(1, int(sc(width))))


def puff(c, cx, cy, r, rng, shade=True):
    """One cloud of cushion fluff: overlapping white lobes, soft shadow."""
    lobes = [(0, 0, 1.0), (-0.62, 0.18, 0.68), (0.62, 0.18, 0.68),
             (-0.34, -0.42, 0.62), (0.36, -0.4, 0.6), (0, 0.34, 0.72)]
    if shade:
        for dx, dy, k in lobes:
            c.circle(cx + dx * r, cy + dy * r + r * 0.16, r * k, fill=FLUFF_SH)
    for dx, dy, k in lobes:
        c.circle(cx + dx * r, cy + dy * r, r * k, fill=FLUFF)
    # a couple of inner curl marks so it reads as stuffing, not snow
    for _ in range(1):
        a = rng.uniform(0, math.tau)
        px, py = cx + math.cos(a) * r * 0.4, cy + math.sin(a) * r * 0.3
        c.arc(px, py, r * 0.22, r * 0.16, rng.uniform(0, 180),
              rng.uniform(200, 340), FLUFF_SH, max(2, r * 0.07))


def draw_room(c):
    d = c.d
    # wall with a soft vignette band + wainscot line
    d.rectangle(c.box(0, 0, W, 800), fill=WALL)
    d.rectangle(c.box(0, 0, W, 26), fill=WALL_D)
    d.rectangle(c.box(0, 786, W, 800), fill=WALL_D)
    # floor boards
    d.rectangle(c.box(0, 800, W, H), fill=FLOOR)
    for i, y in enumerate(range(838, H, 44)):
        d.rectangle(c.box(0, y, W, y + 5), fill=FLOOR_D)
    for x in (150, 430, 700, 920):
        d.rectangle(c.box(x, 800, x + 5, H), fill=FLOOR_D)
    # rug under the sofa
    c.ellipse(512, 946, 470, 86, fill=RUG)
    c.ellipse(512, 946, 418, 66, fill=RUG_D)
    c.ellipse(512, 946, 366, 48, fill=RUG)
    # picture frame knocked crooked by the blast (storytelling)
    cx, cy, w, h, ang = 168, 168, 196, 150, math.radians(-11)
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    c.poly([rot(-w/2, -h/2), rot(w/2, -h/2), rot(w/2, h/2), rot(-w/2, h/2)],
           fill=(120, 82, 50), outline=INK, width=int(sc(5)))
    c.poly([rot(-w/2+16, -h/2+16), rot(w/2-16, -h/2+16),
            rot(w/2-16, h/2-16), rot(-w/2+16, h/2-16)], fill=(174, 205, 220))
    # tiny landscape in the frame: hill + sun
    c.poly([rot(-w/2+16, h/2-16), rot(-30, 6), rot(34, h/2-16)], fill=(110, 160, 100))
    sx, sy = rot(52, -34)
    c.circle(sx, sy, 17, fill=(246, 201, 90))
    # second, smaller frame hanging straight on the right for balance
    c.rrect(806, 96, 950, 232, 6, fill=(120, 82, 50), outline=INK, width=int(sc(5)))
    c.rrect(822, 112, 934, 216, 4, fill=(240, 232, 214))
    # paw print portrait inside it
    c.ellipse(878, 178, 30, 24, fill=GOLD_D)
    for dx, dy in ((-38, -22), (-14, -36), (14, -36), (38, -22)):
        c.ellipse(878 + dx, 178 + dy, 11, 15, fill=GOLD_D)


def draw_sofa(c):
    # backrest
    c.rrect(118, 318, 906, 700, 64, fill=SOFA, outline=SOFA_D, width=int(sc(7)))
    # back cushions (two, with a seam) — left one slightly askew
    c.rrect(168, 356, 498, 636, 46, fill=SOFA_L, outline=SOFA_D, width=int(sc(6)))
    c.rrect(526, 356, 856, 636, 46, fill=SOFA_L, outline=SOFA_D, width=int(sc(6)))
    # button tufts
    for bx in (258, 408, 616, 766):
        for by in (448, 548):
            c.circle(bx, by, 9, fill=SOFA_D)
    # armrests
    c.rrect(74, 512, 238, 826, 58, fill=SOFA, outline=SOFA_D, width=int(sc(7)))
    c.rrect(786, 512, 950, 826, 58, fill=SOFA, outline=SOFA_D, width=int(sc(7)))
    c.ellipse(156, 540, 78, 40, fill=SOFA_L)
    c.ellipse(868, 540, 78, 40, fill=SOFA_L)
    # seat base front rail
    c.rrect(150, 700, 874, 846, 34, fill=SOFA, outline=SOFA_D, width=int(sc(7)))
    # side seat cushions still intact
    c.rrect(196, 628, 392, 726, 34, fill=SOFA_L, outline=SOFA_D, width=int(sc(6)))
    c.rrect(632, 628, 828, 726, 34, fill=SOFA_L, outline=SOFA_D, width=int(sc(6)))
    # little wooden feet
    for fx in (196, 796):
        c.poly([(fx, 846), (fx + 44, 846), (fx + 36, 892), (fx + 8, 892)],
               fill=(120, 82, 50), outline=INK, width=int(sc(4)))


def draw_explosion(c, rng):
    """The middle cushion: burst open, fabric flaps peeled, stuffing mound."""
    # dark cavity where the cushion used to be
    c.ellipse(512, 690, 168, 74, fill=(24, 58, 53))
    # stuffing mound erupting from the cavity (dog sits in this)
    for cx, cy, r in ((420, 668, 62), (512, 640, 78), (604, 668, 62),
                      (462, 700, 58), (562, 700, 58), (512, 706, 66)):
        puff(c, cx, cy, r, rng)
    # burst seam threads flying off the tear
    for x0, y0, x1, y1 in ((372, 622, 322, 566), (652, 622, 702, 566),
                           (410, 606, 388, 540), (614, 606, 636, 540)):
        c.line([(x0, y0), ((x0 + x1) / 2 + rng.uniform(-14, 14),
                           (y0 + y1) / 2), (x1, y1)], SOFA_D, 4)


def draw_dog(c, rng):
    cx = 512
    # tail thumping out to the right, feathered
    for tx, ty, trx, try_ in ((668, 716, 62, 40), (730, 680, 66, 42),
                              (788, 634, 60, 40), (830, 592, 44, 32)):
        c.ellipse(tx, ty, trx, try_, fill=GOLD)
    c.ellipse(828, 596, 40, 28, fill=CREAM)
    c.ellipse(756, 700, 58, 26, fill=CREAM)
    # haunches
    c.ellipse(cx - 128, 688, 92, 96, fill=GOLD, outline=GOLD_XD, width=int(sc(6)))
    c.ellipse(cx + 128, 688, 92, 96, fill=GOLD, outline=GOLD_XD, width=int(sc(6)))
    # hind paws poking forward, very neat
    for px in (cx - 150, cx + 150):
        c.ellipse(px, 772, 58, 30, fill=GOLD, outline=GOLD_XD, width=int(sc(6)))
        for t in (-24, 0, 24):
            c.line([(px + t, 752), (px + t, 772)], GOLD_XD, 4)
    # torso: chest out, proud
    c.ellipse(cx, 600, 138, 168, fill=GOLD, outline=GOLD_XD, width=int(sc(6)))
    c.ellipse(cx, 622, 88, 132, fill=CREAM)
    # chest feathering zigzag
    pts = []
    for i in range(9):
        x = cx - 64 + i * 16
        pts.append((x, 716 + (26 if i % 2 else 0)))
    c.poly([(cx - 70, 660)] + pts + [(cx + 70, 660)], fill=CREAM)
    # front legs straight down, paws together like a good boy
    for lx in (cx - 62, cx + 62):
        c.rrect(lx - 34, 640, lx + 34, 782, 30, fill=GOLD,
                outline=GOLD_XD, width=int(sc(6)))
        c.ellipse(lx, 786, 44, 26, fill=GOLD, outline=GOLD_XD, width=int(sc(6)))
        for t in (-16, 16):
            c.line([(lx + t, 770), (lx + t, 790)], GOLD_XD, 4)

    # ---- head: big, for thumbnail readability ----
    hy = 368
    # ears first (behind head), long floppy retriever ears
    for sgn in (-1, 1):
        ear = [(cx + sgn * 108, hy - 96), (cx + sgn * 196, hy - 40),
               (cx + sgn * 188, hy + 108), (cx + sgn * 128, hy + 168),
               (cx + sgn * 92, hy + 60)]
        c.poly(ear, fill=GOLD_D, outline=GOLD_XD, width=int(sc(6)))
        inner = [(cx + sgn * 122, hy - 52), (cx + sgn * 168, hy - 6),
                 (cx + sgn * 160, hy + 92), (cx + sgn * 122, hy + 118)]
        c.poly(inner, fill=(222, 160, 92))
    # skull
    c.ellipse(cx, hy, 152, 140, fill=GOLD, outline=GOLD_XD, width=int(sc(7)))
    # forehead blaze of cream
    c.ellipse(cx, hy - 66, 62, 66, fill=(243, 197, 116))
    # cheeks / jowls
    c.ellipse(cx - 92, hy + 62, 62, 56, fill=GOLD)
    c.ellipse(cx + 92, hy + 62, 62, 56, fill=GOLD)
    # muzzle
    c.ellipse(cx, hy + 78, 84, 62, fill=CREAM, outline=GOLD_XD, width=int(sc(5)))
    # nose: big, glossy, chin up
    c.ellipse(cx, hy + 44, 40, 30, fill=INK)
    c.ellipse(cx - 14, hy + 34, 13, 8, fill=(255, 255, 255))
    # mouth: one flat, unbothered line with the tiniest smug lift
    c.line([(cx, hy + 72), (cx, hy + 96)], INK, 6)
    c.arc(cx - 38, hy + 72, 38, 30, 15, 135, INK, 7)
    c.arc(cx + 38, hy + 72, 38, 30, 45, 165, INK, 7)
    # whisker dots
    for dx, dy in ((-52, 84), (-38, 96), (52, 84), (38, 96)):
        c.circle(cx + dx, hy + dy, 3.5, fill=GOLD_XD)

    # ---- the denial: eyes slid hard to HIS left, whites showing ----
    for sgn in (-1, 1):
        ex, ey = cx + sgn * 72, hy - 28
        # eye white (almond)
        c.ellipse(ex, ey, 34, 27, fill=(255, 255, 255),
                  outline=INK, width=int(sc(5)))
        # pupil pushed to the side = side-eye
        px = ex - 17
        c.circle(px, ey + 2, 15, fill=(74, 44, 22))
        c.circle(px, ey + 2, 8, fill=INK)
        c.circle(px - 5, ey - 4, 4, fill=(255, 255, 255))
        # heavy calm eyelid line on top
        c.arc(ex, ey - 4, 36, 28, 195, 345, INK, 8)
        # raised innocent brow, tilted up toward the middle
        bx0, bx1 = ex - sgn * 42, ex + sgn * 40
        c.line([(bx0, ey - 78), ((bx0 + bx1) / 2, ey - 84), (bx1, ey - 66)],
               GOLD_XD, 9)


def draw_fluff_everywhere(c, rng):
    # drifts piled on the floor and rug
    for cx, cy, r in ((196, 908, 66), (322, 944, 54), (700, 940, 60),
                      (842, 902, 64), (512, 962, 48), (120, 852, 40),
                      (908, 850, 42), (404, 902, 38), (626, 898, 40)):
        puff(c, cx, cy, r, rng)
    # puffs settled on armrests and back cushions
    for cx, cy, r in ((156, 516, 44), (868, 516, 44), (262, 392, 36),
                      (762, 392, 36), (330, 648, 34), (694, 648, 34)):
        puff(c, cx, cy, r, rng)
    # airborne fluff, still falling
    for cx, cy, r in ((150, 300, 30), (268, 196, 24), (392, 120, 28),
                      (640, 108, 24), (762, 188, 30), (884, 310, 26),
                      (512, 84, 22), (210, 452, 22), (822, 452, 22),
                      (330, 300, 18), (700, 296, 18)):
        puff(c, cx, cy, r, rng)
    # small stray bits
    for _ in range(46):
        x = rng.uniform(40, 984)
        y = rng.uniform(50, 980)
        r = rng.uniform(5, 13)
        c.circle(x, y, r, fill=FLUFF)
        c.circle(x + r * 0.7, y + r * 0.4, r * 0.7, fill=FLUFF)


def main():
    rng = random.Random(20261215)
    c = Canvas()
    draw_room(c)
    draw_sofa(c)
    draw_explosion(c, rng)
    draw_dog(c, rng)
    # ripped cushion cover hanging over the seat front, either side of him
    for sgn in (-1, 1):
        cx0 = 512 + sgn * 150
        flap = [(cx0 - sgn * 84, 700), (cx0 + sgn * 58, 680),
                (cx0 + sgn * 78, 744), (cx0 + sgn * 34, 726),
                (cx0 + sgn * 16, 792), (cx0 - sgn * 22, 738),
                (cx0 - sgn * 52, 800), (cx0 - sgn * 78, 752)]
        c.poly(flap, fill=SOFA_L, outline=SOFA_D, width=int(sc(6)))
        # small folded-back corner showing the pale lining
        c.poly([(cx0 + sgn * 58, 680), (cx0 + sgn * 78, 744),
                (cx0 + sgn * 22, 714)], fill=(214, 228, 220),
               outline=SOFA_D, width=int(sc(4)))
        # burst stitching along the top seam
        for t in range(5):
            sx = cx0 - sgn * 62 + sgn * t * 26
            c.line([(sx, 700 - t * 3), (sx + sgn * 13, 697 - t * 3)],
                   (214, 228, 220), 4)
    # fluff drifted against the dog's base, burying the evidence
    for cx, cy, r in ((322, 798, 50), (702, 798, 50), (512, 838, 42)):
        puff(c, cx, cy, r, rng)
    draw_fluff_everywhere(c, rng)
    # torn cushion chunk in the foreground, stuffing spilling out of it
    c.poly([(84, 896), (252, 862), (312, 928), (168, 968), (80, 940)],
           fill=SOFA_L, outline=SOFA_D, width=int(sc(6)))
    c.poly([(120, 900), (238, 880), (272, 922), (168, 944)],
           fill=(214, 228, 220), outline=SOFA_D, width=int(sc(4)))
    puff(c, 200, 908, 42, rng)
    puff(c, 292, 946, 30, rng)
    # THE gag: one puff worn like a hat, one stuck on the nose
    puff(c, 512, 216, 46, rng)
    puff(c, 560, 404, 26, rng)

    img = c.img.resize((W, H), Image.LANCZOS)
    out = "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, "PNG", optimize=True)
    except OSError:
        out = os.path.join("output", "entry.png")
        os.makedirs("output", exist_ok=True)
        img.save(out, "PNG", optimize=True)
    print(out, img.size, os.path.getsize(out))


if __name__ == "__main__":
    main()
