#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Procedural editorial cartoon, 100% standard library: a golden retriever
sits proudly in the middle of a sofa cushion that has exploded, white
fluff everywhere, wearing the calm of a dog who is certain nothing
happened. The picture is rasterised by hand into an RGB buffer
(scanline fills for rect / ellipse / rounded rect / polygon, capsule
strokes for thick lines and arcs), supersampled 2x and box-averaged
down for clean edges, then encoded as PNG with zlib + struct.
Deterministic: fixed seed, no external assets. Writes /output/entry.png
(falling back to ./output/entry.png), 1024x1024.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
S = 2  # supersample factor, box-averaged down at the end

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


class Canvas:
    """Tiny RGB rasteriser. All coordinates are in 1024-space and get
    scaled by S into the backing buffer."""

    def __init__(self):
        self.bw = W * S
        self.bh = H * S
        self.buf = bytearray(bytes(WALL) * (self.bw * self.bh))

    # -- primitive: one horizontal span, clipped, slice-filled -------
    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.bh:
            return
        if x0 < 0:
            x0 = 0
        if x1 > self.bw:
            x1 = self.bw
        if x1 <= x0:
            return
        i = (y * self.bw + x0) * 3
        self.buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, fill):
        ya, yb = int(round(y0 * S)), int(round(y1 * S))
        xa, xb = int(round(x0 * S)), int(round(x1 * S))
        for y in range(ya, yb):
            self._span(y, xa, xb, fill)

    def ellipse(self, cx, cy, rx, ry, fill, outline=None, width=5):
        if outline is not None:
            self._ellipse_fill(cx, cy, rx, ry, outline)
            self._ellipse_fill(cx, cy, rx - width, ry - width, fill)
        else:
            self._ellipse_fill(cx, cy, rx, ry, fill)

    def _ellipse_fill(self, cx, cy, rx, ry, fill):
        if rx <= 0 or ry <= 0:
            return
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        y0 = int(math.floor(cy - ry))
        y1 = int(math.ceil(cy + ry))
        for y in range(y0, y1):
            t = (y + 0.5 - cy) / ry
            if t <= -1.0 or t >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, int(math.floor(cx - dx)),
                       int(math.ceil(cx + dx)), fill)

    def circle(self, cx, cy, r, fill, outline=None, width=5):
        self.ellipse(cx, cy, r, r, fill, outline, width)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=None, width=6):
        if outline is not None:
            self._rrect_fill(x0, y0, x1, y1, r, outline)
            self._rrect_fill(x0 + width, y0 + width, x1 - width,
                             y1 - width, max(0.0, r - width), fill)
        else:
            self._rrect_fill(x0, y0, x1, y1, r, fill)

    def _rrect_fill(self, x0, y0, x1, y1, r, fill):
        r = min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
        ya, yb = int(math.floor(y0 * S)), int(math.ceil(y1 * S))
        for y in range(ya, yb):
            cy = (y + 0.5) / S
            # distance past the straight section, into a corner band
            d = max(y0 + r - cy, cy - (y1 - r), 0.0)
            if d >= r:
                continue
            inset = r - math.sqrt(max(0.0, r * r - d * d)) if d > 0 else 0.0
            self._span(y, int(math.floor((x0 + inset) * S)),
                       int(math.ceil((x1 - inset) * S)), fill)

    def poly(self, pts, fill, outline=None, width=5):
        # scanline even-odd fill
        sp = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in sp]
        y0, y1 = int(math.floor(min(ys))), int(math.ceil(max(ys)))
        n = len(sp)
        for y in range(y0, y1):
            cy = y + 0.5
            nodes = []
            for i in range(n):
                ax, ay = sp[i]
                bx, by = sp[(i + 1) % n]
                if (ay <= cy < by) or (by <= cy < ay):
                    nodes.append(ax + (cy - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(math.floor(nodes[i])),
                           int(math.ceil(nodes[i + 1])), fill)
        if outline is not None:
            self.line(list(pts) + [pts[0]], outline, width)

    def line(self, pts, fill, width):
        """Thick polyline: a quad plus a disc at every joint, per segment."""
        r = width / 2.0
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            length = math.hypot(dx, dy)
            if length == 0:
                self.circle(ax, ay, r, fill)
                continue
            nx, ny = -dy / length * r, dx / length * r
            self.poly([(ax + nx, ay + ny), (bx + nx, by + ny),
                       (bx - nx, by - ny), (ax - nx, ay - ny)], fill)
            self.circle(ax, ay, r, fill)
            self.circle(bx, by, r, fill)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width):
        """Elliptical arc, degrees clockwise from 3 o'clock (y is down),
        stamped as discs along the curve."""
        steps = max(8, int(abs(a1 - a0) / 3))
        r = width / 2.0
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        r, fill)

    def downscale(self):
        """Box-average the 2x buffer down to W x H RGB bytes."""
        src, bw = self.buf, self.bw
        out = bytearray(W * H * 3)
        o = 0
        for y in range(H):
            r0 = (2 * y) * bw * 3
            r1 = r0 + bw * 3
            for x in range(W):
                i = r0 + 6 * x
                j = r1 + 6 * x
                out[o] = (src[i] + src[i + 3] + src[j] + src[j + 3]) >> 2
                out[o + 1] = (src[i + 1] + src[i + 4] +
                              src[j + 1] + src[j + 4]) >> 2
                out[o + 2] = (src[i + 2] + src[i + 5] +
                              src[j + 2] + src[j + 5]) >> 2
                o += 3
        return bytes(out)


def write_png(path, rgb):
    """Minimal PNG encoder: 8-bit RGB, filter 0 rows, zlib IDAT."""
    stride = W * 3
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def puff(c, cx, cy, r, rng, shade=True):
    """One cloud of cushion fluff: overlapping white lobes. A slightly
    larger shadow pass first gives it an edge against the cream wall,
    so airborne fluff still reads at thumbnail size."""
    lobes = [(0, 0, 1.0), (-0.62, 0.18, 0.68), (0.62, 0.18, 0.68),
             (-0.34, -0.42, 0.62), (0.36, -0.4, 0.6), (0, 0.34, 0.72)]
    if shade:
        for dx, dy, k in lobes:
            c.circle(cx + dx * r, cy + dy * r + r * 0.14,
                     r * k + max(2.0, r * 0.07), FLUFF_SH)
    for dx, dy, k in lobes:
        c.circle(cx + dx * r, cy + dy * r, r * k, FLUFF)
    # one inner curl mark so it reads as stuffing, not snow
    a = rng.uniform(0, math.tau)
    px, py = cx + math.cos(a) * r * 0.4, cy + math.sin(a) * r * 0.3
    c.arc(px, py, r * 0.22, r * 0.16, rng.uniform(0, 180),
          rng.uniform(200, 340), FLUFF_SH, max(2, r * 0.07))


def draw_room(c):
    # wall with a soft vignette band + wainscot line
    c.rect(0, 0, W, 800, WALL)
    c.rect(0, 0, W, 26, WALL_D)
    c.rect(0, 786, W, 800, WALL_D)
    # floor boards
    c.rect(0, 800, W, H, FLOOR)
    for y in range(838, H, 44):
        c.rect(0, y, W, y + 5, FLOOR_D)
    for x in (150, 430, 700, 920):
        c.rect(x, 800, x + 5, H, FLOOR_D)
    # rug under the sofa
    c.ellipse(512, 946, 470, 86, RUG)
    c.ellipse(512, 946, 418, 66, RUG_D)
    c.ellipse(512, 946, 366, 48, RUG)
    # picture frame knocked crooked by the blast (storytelling)
    cx, cy, w, h, ang = 168, 168, 196, 150, math.radians(-11)
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    c.poly([rot(-w / 2, -h / 2), rot(w / 2, -h / 2),
            rot(w / 2, h / 2), rot(-w / 2, h / 2)],
           (120, 82, 50), outline=INK, width=5)
    c.poly([rot(-w / 2 + 16, -h / 2 + 16), rot(w / 2 - 16, -h / 2 + 16),
            rot(w / 2 - 16, h / 2 - 16), rot(-w / 2 + 16, h / 2 - 16)],
           (174, 205, 220))
    # tiny landscape in the frame: hill + sun
    c.poly([rot(-w / 2 + 16, h / 2 - 16), rot(-30, 6),
            rot(34, h / 2 - 16)], (110, 160, 100))
    sx, sy = rot(52, -34)
    c.circle(sx, sy, 17, (246, 201, 90))
    # second, smaller frame hanging straight on the right for balance
    c.rrect(806, 96, 950, 232, 6, (120, 82, 50), outline=INK, width=5)
    c.rrect(822, 112, 934, 216, 4, (240, 232, 214))
    # paw print portrait inside it
    c.ellipse(878, 178, 30, 24, GOLD_D)
    for dx, dy in ((-38, -22), (-14, -36), (14, -36), (38, -22)):
        c.ellipse(878 + dx, 178 + dy, 11, 15, GOLD_D)


def draw_sofa(c):
    # backrest
    c.rrect(118, 318, 906, 700, 64, SOFA, outline=SOFA_D, width=7)
    # back cushions (two, with a seam)
    c.rrect(168, 356, 498, 636, 46, SOFA_L, outline=SOFA_D, width=6)
    c.rrect(526, 356, 856, 636, 46, SOFA_L, outline=SOFA_D, width=6)
    # button tufts
    for bx in (258, 408, 616, 766):
        for by in (448, 548):
            c.circle(bx, by, 9, SOFA_D)
    # armrests
    c.rrect(74, 512, 238, 826, 58, SOFA, outline=SOFA_D, width=7)
    c.rrect(786, 512, 950, 826, 58, SOFA, outline=SOFA_D, width=7)
    c.ellipse(156, 540, 78, 40, SOFA_L)
    c.ellipse(868, 540, 78, 40, SOFA_L)
    # seat base front rail
    c.rrect(150, 700, 874, 846, 34, SOFA, outline=SOFA_D, width=7)
    # side seat cushions still intact
    c.rrect(196, 628, 392, 726, 34, SOFA_L, outline=SOFA_D, width=6)
    c.rrect(632, 628, 828, 726, 34, SOFA_L, outline=SOFA_D, width=6)
    # little wooden feet
    for fx in (196, 796):
        c.poly([(fx, 846), (fx + 44, 846), (fx + 36, 892), (fx + 8, 892)],
               (120, 82, 50), outline=INK, width=4)


def draw_explosion(c, rng):
    """The middle cushion: burst open, stuffing mound erupting."""
    # dark cavity where the cushion used to be
    c.ellipse(512, 690, 168, 74, (24, 58, 53))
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
    # tail thumping out to the right: tapering curved stroke
    tail = [(638, 742), (706, 716), (772, 666), (824, 602)]
    for (ax, ay), (bx, by), tw in zip(tail, tail[1:], (86, 74, 58)):
        c.line([(ax, ay), (bx, by)], GOLD, tw)
    c.line([(692, 734), (756, 688), (806, 630)], CREAM, 24)
    # haunches
    c.ellipse(cx - 128, 688, 92, 96, GOLD, outline=GOLD_XD, width=6)
    c.ellipse(cx + 128, 688, 92, 96, GOLD, outline=GOLD_XD, width=6)
    # hind paws poking forward, very neat
    for px in (cx - 150, cx + 150):
        c.ellipse(px, 772, 58, 30, GOLD, outline=GOLD_XD, width=6)
        for t in (-24, 0, 24):
            c.line([(px + t, 752), (px + t, 772)], GOLD_XD, 4)
    # torso: chest out, proud
    c.ellipse(cx, 600, 138, 168, GOLD, outline=GOLD_XD, width=6)
    c.ellipse(cx, 622, 88, 132, CREAM)
    # chest feathering zigzag
    pts = [(cx - 64 + i * 16, 716 + (26 if i % 2 else 0))
           for i in range(9)]
    c.poly([(cx - 70, 660)] + pts + [(cx + 70, 660)], CREAM)
    for fy in (560, 610, 660):
        c.arc(cx, fy, 52, 26, 25, 155, (232, 190, 120), 5)
    # front legs straight down, paws together like a good boy
    for lx in (cx - 62, cx + 62):
        c.rrect(lx - 34, 640, lx + 34, 782, 30, GOLD,
                outline=GOLD_XD, width=6)
        c.ellipse(lx, 786, 44, 26, GOLD, outline=GOLD_XD, width=6)
        for t in (-16, 16):
            c.line([(lx + t, 770), (lx + t, 790)], GOLD_XD, 4)

    # ---- head: big, for thumbnail readability ----
    hy = 368
    # ears first (behind head), long floppy retriever ears
    for sgn in (-1, 1):
        ear = [(cx + sgn * 108, hy - 96), (cx + sgn * 196, hy - 40),
               (cx + sgn * 188, hy + 108), (cx + sgn * 128, hy + 168),
               (cx + sgn * 92, hy + 60)]
        c.poly(ear, GOLD_D, outline=GOLD_XD, width=6)
        c.ellipse(cx + sgn * 148, hy + 138, 34, 30, GOLD_D,
                  outline=GOLD_XD, width=6)
        c.ellipse(cx + sgn * 148, hy + 130, 32, 28, GOLD_D)
        inner = [(cx + sgn * 122, hy - 52), (cx + sgn * 168, hy - 6),
                 (cx + sgn * 160, hy + 92), (cx + sgn * 122, hy + 118)]
        c.poly(inner, (222, 160, 92))
    # skull
    c.ellipse(cx, hy, 152, 140, GOLD, outline=GOLD_XD, width=7)
    # forehead blaze of cream
    c.ellipse(cx, hy - 66, 62, 66, (243, 197, 116))
    # cheeks / jowls
    c.ellipse(cx - 92, hy + 62, 62, 56, GOLD)
    c.ellipse(cx + 92, hy + 62, 62, 56, GOLD)
    # muzzle
    c.ellipse(cx, hy + 78, 84, 62, CREAM, outline=GOLD_XD, width=5)
    # nose: big, glossy, chin up
    c.ellipse(cx, hy + 44, 40, 30, INK)
    c.ellipse(cx - 14, hy + 34, 13, 8, (255, 255, 255))
    # mouth: one flat, unbothered line with the tiniest smug lift
    c.line([(cx, hy + 72), (cx, hy + 96)], INK, 6)
    c.arc(cx - 36, hy + 74, 36, 17, 12, 138, INK, 7)
    c.arc(cx + 36, hy + 74, 36, 17, 42, 168, INK, 7)
    # whisker dots
    for dx, dy in ((-52, 84), (-38, 96), (52, 84), (38, 96)):
        c.circle(cx + dx, hy + dy, 3.5, GOLD_XD)

    # ---- the denial: eyes slid hard to HIS left, whites showing ----
    for sgn in (-1, 1):
        ex, ey = cx + sgn * 72, hy - 28
        # eye white (almond)
        c.ellipse(ex, ey, 34, 27, (255, 255, 255),
                  outline=INK, width=5)
        # pupil pushed hard to the side = side-eye
        px = ex - 18
        c.circle(px, ey + 2, 15, (74, 44, 22))
        c.circle(px, ey + 2, 8, INK)
        c.circle(px - 5, ey - 4, 4, (255, 255, 255))
        # heavy calm eyelid line on top
        c.arc(ex, ey - 4, 36, 28, 195, 345, INK, 8)
        # raised innocent brow, tilted up toward the middle
        bx0, bx1 = ex - sgn * 42, ex + sgn * 40
        c.line([(bx0, ey - 74), ((bx0 + bx1) / 2, ey - 82),
                (bx1, ey - 70)], (120, 72, 28), 11)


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
        c.circle(x, y, r, FLUFF)
        c.circle(x + r * 0.7, y + r * 0.4, r * 0.7, FLUFF)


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
                (cx0 + sgn * 72, 738), (cx0 + sgn * 30, 722),
                (cx0 + sgn * 12, 776), (cx0 - sgn * 24, 734),
                (cx0 - sgn * 50, 782), (cx0 - sgn * 76, 746)]
        c.poly(flap, SOFA_L, outline=SOFA_D, width=6)
        # small folded-back corner showing the pale lining
        c.poly([(cx0 + sgn * 58, 680), (cx0 + sgn * 72, 738),
                (cx0 + sgn * 30, 710)], (214, 228, 220),
               outline=SOFA_D, width=4)
        # burst stitching along the top seam
        for t in range(5):
            sx = cx0 - sgn * 62 + sgn * t * 26
            c.line([(sx, 700 - t * 3), (sx + sgn * 13, 697 - t * 3)],
                   (214, 228, 220), 4)
    for cx, cy, r in ((366, 688, 30), (658, 688, 30)):
        puff(c, cx, cy, r, rng)
    # fluff drifted against the dog's base, burying the evidence
    for cx, cy, r in ((322, 798, 50), (702, 798, 50), (512, 838, 42)):
        puff(c, cx, cy, r, rng)
    draw_fluff_everywhere(c, rng)
    # torn cushion chunk in the foreground, stuffing spilling out of it
    c.poly([(66, 884), (248, 848), (328, 920), (168, 966), (62, 934)],
           SOFA_L, outline=SOFA_D, width=6)
    c.poly([(128, 890), (216, 874), (250, 908), (166, 930)],
           (214, 228, 220), outline=SOFA_D, width=4)
    for sx, sy in ((96, 884), (140, 874), (186, 864), (232, 862)):
        c.line([(sx, sy), (sx + 18, sy - 4)], (214, 228, 220), 4)
    puff(c, 198, 906, 38, rng)
    puff(c, 296, 944, 28, rng)
    # THE gag: one puff worn like a hat, one stuck on the nose
    puff(c, 512, 216, 46, rng)
    puff(c, 560, 404, 26, rng)

    rgb = c.downscale()
    out = "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        size = write_png(out, rgb)
    except OSError:
        out = os.path.join("output", "entry.png")
        os.makedirs("output", exist_ok=True)
        size = write_png(out, rgb)
    print(out, "%dx%d" % (W, H), size)


if __name__ == "__main__":
    main()
