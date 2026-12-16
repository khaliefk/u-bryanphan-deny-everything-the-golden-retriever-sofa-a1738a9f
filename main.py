#!/usr/bin/env python3
"""Deny Everything: a golden retriever, a sofa, one exploded cushion.

Procedural editorial cartoon drawn with the standard library only.
Renders at 2x and box-downscales to 1024x1024 for clean edges.
Deterministic: fixed seed, no clocks, no files read.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor
RW, RH = W * SS, H * SS
rng = random.Random(20261216)

# palette: teal sofa against golden dog, coral rug, warm wall
INK    = (74, 44, 28)       # warm brown outline
WALL   = (246, 226, 196)
WALL_D = (238, 211, 172)
FLOOR  = (196, 132, 84)
FLOOR_D= (172, 110, 66)
RUG    = (196, 74, 62)
RUG_D  = (168, 56, 50)
SOFA   = (24, 116, 112)
SOFA_L = (38, 140, 134)
SOFA_D = (16, 88, 88)
SOFA_XD= (10, 58, 62)
CAVITY = (52, 34, 30)
GOLD   = (232, 164, 76)
GOLD_L = (246, 192, 106)
GOLD_D = (198, 124, 48)
GOLD_XD= (166, 96, 34)
CREAM  = (253, 238, 205)
FLUFF  = (255, 253, 248)
FLUFF_S= (226, 216, 198)
PINK   = (244, 138, 148)
WHITE  = (255, 255, 255)

buf = bytearray(RW * RH * 3)


def put(x, y, c):
    if 0 <= x < RW and 0 <= y < RH:
        i = (y * RW + x) * 3
        buf[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    if y < 0 or y >= RH:
        return
    x0 = max(0, x0); x1 = min(RW - 1, x1)
    if x1 < x0:
        return
    i = (y * RW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def poly(pts, c):
    """Scanline polygon fill. pts in 1024-space."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(RH - 1, int(max(ys)) + 1)
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]; x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), c)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry)
    y0, y1 = max(0, int(cy - ext)), min(RH - 1, int(cy + ext) + 1)
    for y in range(y0, y1 + 1):
        dy = y + 0.5 - cy
        # solve row extent for rotated ellipse
        # ((x cr + dy sr)/rx)^2 + ((-x sr + dy cr)/ry)^2 = 1
        a = (cr / rx) ** 2 + (sr / ry) ** 2
        b = 2 * dy * (cr * sr / rx ** 2 - sr * cr / ry ** 2)
        cc = (dy * sr / rx) ** 2 + (dy * cr / ry) ** 2 - 1
        disc = b * b - 4 * a * cc
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        span(y, int(math.ceil(cx + (-b - sq) / (2 * a))),
             int(math.floor(cx + (-b + sq) / (2 * a))), c)


def disc(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def capsule(x1, y1, x2, y2, w, c):
    """Thick segment with round caps, width w in 1024-space."""
    x1, y1, x2, y2, r = x1 * SS, y1 * SS, x2 * SS, y2 * SS, w * SS / 2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    steps = max(2, int(length / (r * 0.5)))
    for i in range(steps + 1):
        t = i / steps
        cx, cy = (x1 + dx * t) / SS, (y1 + dy * t) / SS
        ellipse(cx, cy, w / 2, w / 2, c)


def stroke(pts, w, c):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, c)


def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def arc(cx, cy, rx, ry, a0, a1, w, c, n=48):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
            cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    stroke(pts, w, c)


def scaled(pts, cx, cy, f):
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in pts]


def opoly(pts, c, ow=5):
    """Polygon with ink outline (drawn grown, then filled)."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    r = max(math.hypot(x - cx, y - cy) for x, y in pts) or 1
    poly(scaled(pts, cx, cy, (r + ow) / r), INK)
    poly(pts, c)


def oellipse(cx, cy, rx, ry, c, ow=5, rot=0.0):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, c, rot)


def rrect(x0, y0, x1, y1, r, c, ow=0):
    if ow:
        rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK)
    poly([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
          (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        disc(cx, cy, r, c)
    poly([(x0, y0 + r), (x1, y0 + r), (x1, y1 - r), (x0, y1 - r)], c)
    poly([(x0 + r, y0), (x1 - r, y0), (x1 - r, y1), (x0 + r, y1)], c)


def puff(cx, cy, r, outline=True):
    """One cluster of stuffing: scalloped white cloud, shaded base."""
    lobes = [(0, 0, 0.62), (-0.55, 0.18, 0.45), (0.55, 0.16, 0.48),
             (-0.28, -0.34, 0.44), (0.3, -0.36, 0.46), (0.02, 0.34, 0.5)]
    if outline:
        for dx, dy, f in lobes:
            disc(cx + dx * r, cy + dy * r + 3, r * f + 4.5, INK)
    for dx, dy, f in lobes:
        disc(cx + dx * r, cy + dy * r + 5, r * f, FLUFF_S)
    for dx, dy, f in lobes:
        disc(cx + dx * r, cy + dy * r - 2, r * f * 0.94, FLUFF)
    arc(cx - r * 0.18, cy + r * 0.05, r * 0.22, r * 0.16,
        0.3, 2.4, max(2.5, r * 0.055), FLUFF_S, 20)
    arc(cx + r * 0.34, cy - r * 0.22, r * 0.16, r * 0.12,
        2.8, 5.2, max(2.5, r * 0.05), FLUFF_S, 16)


def paw_print(cx, cy, s, rot, c=FLUFF):
    """Fluffy paw print stamped in stuffing dust."""
    cr, sr = math.cos(rot), math.sin(rot)
    def tr(dx, dy):
        return cx + (dx * cr - dy * sr) * s, cy + (dx * sr + dy * cr) * s
    x, y = tr(0, 6)
    ellipse(x, y, 17 * s, 13 * s, INK, rot)
    ellipse(x, y, 14 * s, 10 * s, c, rot)
    for dx, dy in ((-20, -10), (-7, -17), (7, -17), (20, -10)):
        x, y = tr(dx, dy)
        ellipse(x, y, 7.5 * s, 9.5 * s, INK, rot)
        ellipse(x, y, 5 * s, 7 * s, c, rot)


# ---------------------------------------------------------------- scene
def room():
    poly([(0, 0), (W, 0), (W, 788), (0, 788)], WALL)
    poly([(0, 760), (W, 760), (W, 788), (0, 788)], WALL_D)      # skirting shadow
    poly([(0, 788), (W, 788), (W, H), (0, H)], FLOOR)
    for y in (838, 892, 950):
        stroke([(0, y), (W, y)], 4, FLOOR_D)
    for x, y in ((180, 788), (560, 838), (860, 788), (330, 892),
                 (730, 892), (120, 950), (520, 950)):
        stroke([(x, y), (x, y + 52)], 4, FLOOR_D)
    ellipse(512, 928, 472, 92, INK)
    ellipse(512, 924, 472, 92, RUG)
    ellipse(512, 924, 398, 68, RUG_D)
    ellipse(512, 924, 384, 62, RUG)
    # crooked picture, knocked sideways by the blast
    cx, cy, a = 168, 168, -0.16
    def tr(dx, dy):
        return (cx + dx * math.cos(a) - dy * math.sin(a),
                cy + dx * math.sin(a) + dy * math.cos(a))
    opoly([tr(-104, -76), tr(104, -76), tr(104, 76), tr(-104, 76)],
          (146, 96, 58), 5)
    poly([tr(-86, -58), tr(86, -58), tr(86, 58), tr(-86, 58)],
         (168, 205, 220))
    sx, sy = tr(46, -30); disc(sx, sy, 19, (246, 196, 84))
    poly([tr(-86, 58), tr(-26, -6), tr(24, 58)], (96, 156, 96))
    poly([tr(6, 58), tr(52, 4), tr(86, 58)], (76, 134, 82))
    # paw portrait, also crooked the other way
    cx, cy, a = 862, 158, 0.10
    opoly([tr2(cx, cy, a, dx, dy) for dx, dy in
           ((-76, -76), (76, -76), (76, 76), (-76, 76))], (146, 96, 58), 5)
    poly([tr2(cx, cy, a, dx, dy) for dx, dy in
          ((-58, -58), (58, -58), (58, 58), (-58, 58))], CREAM)
    paw_print(cx, cy + 6, 1.5, a, GOLD_D)


def tr2(cx, cy, a, dx, dy):
    return (cx + dx * math.cos(a) - dy * math.sin(a),
            cy + dx * math.sin(a) + dy * math.cos(a))


def sofa_back():
    # legs
    for x in (150, 830):
        opoly([(x, 838), (x + 44, 838), (x + 38, 892), (x + 6, 892)],
              (110, 70, 44), 4)
    # backrest
    rrect(118, 322, 906, 712, 56, SOFA, ow=6)
    rrect(150, 350, 498, 668, 44, SOFA_L)
    rrect(526, 350, 874, 668, 44, SOFA_L)
    stroke([(512, 356), (512, 662)], 7, SOFA_D)
    for cx in (324, 700):
        for cy in (452, 566):
            disc(cx, cy, 11, SOFA_XD)
    # arms
    rrect(64, 516, 226, 852, 52, SOFA, ow=6)
    rrect(798, 516, 960, 852, 52, SOFA, ow=6)
    ellipse(145, 548, 72, 34, SOFA_L)
    ellipse(879, 548, 72, 34, SOFA_L)
    stroke(bez((96, 640), (92, 740), (96, 800), (104, 840)), 5, SOFA_D)
    stroke(bez((928, 640), (932, 740), (928, 800), (920, 840)), 5, SOFA_D)
    # base front
    rrect(196, 700, 828, 856, 30, SOFA_D, ow=6)


def crater():
    """The exploded seat cushion: dark cavity, peeled jagged flaps."""
    # surviving seat cushions either side of the blast zone
    rrect(204, 640, 404, 762, 34, SOFA_L, ow=6)
    rrect(620, 640, 820, 762, 34, SOFA_L, ow=6)
    stroke([(228, 676), (380, 676)], 5, SOFA_D)
    stroke([(644, 676), (796, 676)], 5, SOFA_D)
    # stuffing mound erupting behind / around where the dog sits
    for cx, cy, r in ((262, 692, 52), (762, 692, 52),
                      (416, 656, 54), (608, 656, 54)):
        puff(cx, cy, r)
    # broad fabric flaps peeled outward, cream underside showing
    # the burst cushion's front face, below the dog: one big torn hole
    rrect(232, 738, 792, 876, 38, SOFA_L, ow=6)
    stroke([(262, 766), (762, 766)], 5, SOFA_D)
    hole = []
    for i in range(14):
        a = i / 14 * 2 * math.pi
        rr = 1.0 if i % 2 == 0 else 0.68
        hole.append((512 + 196 * rr * math.cos(a),
                     822 + 60 * rr * math.sin(a)))
    opoly(hole, CAVITY, 7)
    poly(scaled(hole, 512, 822, 0.8), (74, 50, 42))
    for x in range(282, 760, 36):
        stroke([(x, 752), (x + 17, 752)], 5, CREAM)


def tail():
    pts = bez((668, 756), (812, 748), (902, 648), (884, 512), 48)
    stroke(pts, 74, INK)
    stroke(pts, 60, GOLD)
    pts2 = bez((690, 736), (806, 714), (866, 622), (856, 536), 40)
    stroke(pts2, 30, GOLD_L)
    # feathered underside ticks
    for t in (0.25, 0.45, 0.65, 0.85):
        i = int(t * 48)
        x, y = pts[i]
        stroke([(x - 6, y + 22), (x - 26, y + 52)], 9, GOLD_D)
    # wag arcs
    arc(856, 566, 72, 72, -1.15, -0.35, 8, INK, 28)
    arc(856, 566, 100, 100, -1.05, -0.45, 8, INK, 28)


def ear(side):
    """Long wavy retriever ear hanging beside the cheek."""
    cx = 512 + side * 198
    pts = []
    def halfw(t):
        return 54 * (0.62 + 0.38 * math.sin(math.pi * min(1.0, t * 1.15))) \
            * (1 - 0.55 * max(0.0, t - 0.78) / 0.22)
    for i in range(11):
        t = i / 10
        pts.append((cx + side * halfw(t)
                    + side * 11 * math.sin(t * 10.0), 252 + t * 322))
    for i in range(10, -1, -1):
        t = i / 10
        pts.append((cx - side * halfw(t) * 0.88
                    + side * 9 * math.sin(t * 10.0 + 1.2), 252 + t * 322))
    pts.append((cx + side * 2, 242))
    opoly(pts, GOLD_D, 6)
    for k in (-0.45, 0.0, 0.45):
        line = [(cx + side * k * 52 + 10 * math.sin(t * 9 + k * 4),
                 292 + t * 240) for t in (i / 18 for i in range(19))]
        stroke(line, 6, GOLD_XD)
    line = [(cx - side * 18 + 8 * math.sin(t * 9), 300 + t * 220)
            for t in (i / 18 for i in range(19))]
    stroke(line, 12, GOLD)


def dog_body():
    # haunches planted wide in the crater
    oellipse(348, 700, 108, 94, GOLD, 6, rot=0.35)
    oellipse(676, 700, 108, 94, GOLD, 6, rot=-0.35)
    arc(330, 686, 62, 56, 2.4, 4.4, 7, GOLD_D, 28)
    arc(694, 686, 62, 56, -1.3, 0.7, 7, GOLD_D, 28)
    # torso, chest out
    torso = [(384, 496), (640, 496), (688, 640), (652, 764),
             (372, 764), (336, 640)]
    opoly(torso, GOLD, 6)
    # cream chest with feathered zigzag edge
    chest = [(512, 498)]
    for i in range(13):
        t = i / 12
        chest.append((512 - 108 * math.sin(t * math.pi * 0.92 + 0.12)
                      + (16 if i % 2 else -4), 512 + t * 244))
    for i in range(12, -1, -1):
        t = i / 12
        chest.append((512 + 108 * math.sin(t * math.pi * 0.92 + 0.12)
                      - (16 if i % 2 else -4), 512 + t * 244))
    poly(chest, CREAM)
    for y in (592, 652, 712):
        arc(512, y - 26, 58, 34, 0.35, math.pi - 0.35, 6, GOLD_L, 28)
    # front legs ramrod straight, proud
    for cx in (442, 582):
        stroke([(cx, 636), (cx, 756)], 84, INK)
        stroke([(cx, 636), (cx, 756)], 70, GOLD_L)
        oellipse(cx, 782, 56, 32, GOLD_L, 6)
        for dx in (-22, 0, 22):
            stroke([(cx + dx, 770), (cx + dx, 796)], 6, GOLD_XD)
    # side paws peeking from haunches
    oellipse(300, 792, 56, 30, GOLD, 6, rot=0.25)
    oellipse(724, 792, 56, 30, GOLD, 6, rot=-0.25)


def dog_head():
    # skull: broad, cheeky
    oellipse(512, 372, 196, 172, GOLD, 7)
    ear(-1); ear(1)
    # cheek feathering zigzags
    for side in (-1, 1):
        pts = []
        for i in range(7):
            t = i / 6
            pts.append((512 + side * (168 - 44 * t) + side * (20 if i % 2 else 0),
                        408 + t * 128))
        pts += [(512 + side * 96, 520), (512 + side * 150, 420)]
        poly(pts, GOLD_L)
    # forehead highlight + centre parting tuft
    ellipse(512, 282, 118, 62, GOLD_L)
    stroke(bez((512, 214), (506, 246), (510, 268), (512, 292)), 7, GOLD_D)
    for dx in (-46, 46):
        stroke(bez((512 + dx, 226), (512 + dx * 1.2, 254),
                   (512 + dx * 1.15, 276), (512 + dx, 296)), 6, GOLD_D)
    # muzzle, held high
    oellipse(512, 452, 112, 80, CREAM, 6)
    ellipse(512, 428, 84, 52, (255, 246, 224))
    # nose
    oellipse(512, 414, 46, 34, (46, 32, 28), 5)
    ellipse(494, 402, 15, 9, WHITE, rot=-0.4)
    # smug asymmetric mouth: flat, then one corner curls up
    stroke(bez((512, 448), (512, 466), (512, 474), (508, 484)), 7, INK)
    stroke(bez((508, 484), (472, 492), (448, 486), (438, 470)), 8, INK)
    stroke(bez((508, 484), (548, 490), (580, 478), (590, 452)), 8, INK)
    # tongue tip escaping at the corner: he is not sorry
    opoly([(560, 482), (592, 468), (610, 486), (604, 520),
           (580, 534), (560, 514)], PINK, 5)
    stroke([(584, 486), (584, 516)], 5, (214, 96, 110))
    # whisker dots
    for dx, dy in ((-58, 452), (-70, 470), (-44, 472),
                   (58, 452), (70, 470), (44, 472)):
        disc(512 + dx, dy, 4, GOLD_XD)
    # eyes: half-lidded, pupils slid hard left, away from the evidence
    for cx in (428, 596):
        oellipse(cx, 348, 44, 38, WHITE, 6)
        disc(cx - 21, 346, 20, (122, 72, 34))
        disc(cx - 21, 346, 11, (46, 28, 20))
        disc(cx - 27, 338, 6, WHITE)
        # heavy upper lid, smug: gold cap with a curved ink edge
        ellipse(cx, 312, 47, 26, GOLD)
        arc(cx, 334, 45, 36, math.pi * 1.04, math.pi * 1.96, 9, INK, 32)
        # raised innocent brows, high and arched
        arc(cx, 300, 46, 30, math.pi * 1.08, math.pi * 1.92, 11, GOLD_XD, 32)
    # blush of innocence
    ellipse(392, 436, 30, 17, (244, 170, 120), rot=0.2)
    ellipse(632, 436, 30, 17, (244, 170, 120), rot=-0.2)


def evidence():
    # torn cushion fabric draped over the right ear like a bonnet
    # red collar with a gold tag: a pet, not a wild animal
    stroke(bez((414, 498), (460, 548), (564, 548), (610, 498)), 30, INK)
    stroke(bez((414, 498), (460, 548), (564, 548), (610, 498)), 20, RUG)
    oellipse(512, 560, 21, 21, (246, 196, 84), 5)
    paw_print(512, 562, 0.42, 0, GOLD_XD)
    # stuffing hat, worn with dignity
    puff(448, 202, 54)
    puff(532, 188, 40)
    # stuffing beard under the chin
    puff(404, 552, 36)
    puff(622, 552, 36)
    # one incriminating tuft stuck to the mouth corner
    puff(414, 516, 28)
    # fluff stuck to the nose and one ear
    puff(556, 396, 26)
    puff(332, 470, 34)
    puff(452, 830, 34)
    puff(572, 830, 34)
    puff(512, 852, 36)
    # drifts on the arms and floor
    puff(150, 536, 54); puff(876, 536, 50)
    puff(232, 862, 70); puff(796, 858, 76)
    puff(108, 908, 50); puff(924, 904, 54)
    puff(348, 926, 46); puff(684, 922, 50)
    # paw-print trail in stuffing dust, leading straight to him
    paw_print(196, 962, 1.05, 0.5)
    paw_print(292, 922, 1.05, 0.35)
    paw_print(392, 962, 1.05, 0.5)
    # a few pieces still falling
    for cx, cy, r in ((238, 300, 34), (800, 286, 38), (690, 150, 30),
                      (322, 138, 28), (884, 420, 32), (140, 430, 30),
                      (512, 92, 26)):
        puff(cx, cy, r)
    for _ in range(46):
        x = rng.uniform(40, 984); y = rng.uniform(50, 960)
        if 300 < x < 724 and 180 < y < 860:
            continue
        disc(x, y, rng.uniform(4, 10), FLUFF)


def main():
    room()
    sofa_back()
    tail()
    crater()
    dog_body()
    dog_head()
    evidence()
    # box downscale SSx -> 1024
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * RW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            o = (y * W + x) * 3
            n = SS * SS
            out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
    raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    for path in ("/output/entry.png", "output/entry.png"):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(png)
            print(path, len(png))
            return
        except OSError:
            continue
    raise SystemExit("no writable output path")


if __name__ == "__main__":
    main()
