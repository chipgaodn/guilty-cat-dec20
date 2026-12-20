#!/usr/bin/env python3
"""Caught red-handed: the guilty cat.

An orange tabby sits bolt-upright on a kitchen counter in exaggerated
innocence next to a freshly toppled mug: ears flattened sideways, huge
eyes darting away from the crime scene, worried brows, a tight wavy
mouth, sweat drops flying -- and one paw still raised mid-air, dripping
coffee. The spill spreads across the counter in a puddle that ends in
an arrowhead pointing straight at the cat, with coffee paw prints
leading back to it and beans scattered everywhere. A caption strip
below delivers the denial: IT WAS LIKE THAT WHEN I GOT HERE.

Pure-stdlib cartoon renderer: flat shapes rasterised at 2x,
box-downsampled for anti-aliasing, written as a 1024x1024 PNG with
zlib/struct. No dependencies.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

INK = (52, 36, 30)
WALL = (250, 226, 190)
WALL_D = (240, 206, 160)
TILE = (255, 240, 214)
COUNTER = (176, 116, 66)
COUNTER_D = (146, 90, 48)
COUNTER_L = (204, 144, 88)
CAT = (244, 146, 54)
CAT_D = (214, 104, 34)
CAT_L = (252, 186, 104)
CREAM = (255, 242, 220)
PINK = (248, 150, 150)
PINK_D = (232, 106, 118)
GREEN = (74, 160, 96)
WHITE = (252, 250, 246)
RED = (206, 54, 58)
RED_D = (164, 36, 44)
COFFEE = (92, 52, 30)
COFFEE_D = (66, 36, 20)
COFFEE_L = (140, 90, 52)
TEAL = (52, 140, 146)
BLUE = (120, 196, 240)
BAND = (52, 36, 30)


def _row(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def poly(pts, col):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = int(min(ys)), int(max(ys))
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
            _row(y, int(xs[i]), int(xs[i + 1]), col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    if rot == 0.0:
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((y + 0.5) / SS - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            _row(y, int((cx - dx) * SS), int((cx + dx) * SS), col)
    else:
        pts = []
        for i in range(72):
            a = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                        cy + ex * math.sin(rot) + ey * math.cos(rot)))
        poly(pts, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def rrect(x0, y0, x1, y1, r, col):
    poly([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
          (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def line(p1, p2, w, col):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly([(p1[0] + nx, p1[1] + ny), (p2[0] + nx, p2[1] + ny),
          (p2[0] - nx, p2[1] - ny), (p1[0] - nx, p1[1] - ny)], col)
    circle(p1[0], p1[1], w / 2, col)
    circle(p2[0], p2[1], w / 2, col)


def stroke(pts, w, col):
    for a, b in zip(pts, pts[1:]):
        line(a, b, w, col)


def arc(cx, cy, rx, ry, a0, a1, w, col, rot=0.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 6))
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                    cy + ex * math.sin(rot) + ey * math.cos(rot)))
    stroke(pts, w, col)


def oellipse(cx, cy, rx, ry, col, ow=7, rot=0.0):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, col, rot)


def opoly(pts, col, ow=7):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    big = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy) or 1
        big.append((x + dx / d * ow, y + dy / d * ow))
    poly(big, INK)
    poly(pts, col)


# 5x7 block-letter font, only the glyphs the caption needs.
FONT = {
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", ".##.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def draw_text(text, cx, y, scale, col):
    width = len(text) * 6 * scale - scale
    x = cx - width / 2
    for ch in text:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "#":
                    poly([(x + c * scale, y + r * scale),
                          (x + (c + 1) * scale, y + r * scale),
                          (x + (c + 1) * scale, y + (r + 1) * scale),
                          (x + c * scale, y + (r + 1) * scale)], col)
        x += 6 * scale


def paw_print(cx, cy, s, col, rot=0.0):
    c, sn = math.cos(rot), math.sin(rot)
    def tr(x, y):
        return (cx + x * c - y * sn, cy + x * sn + y * c)
    ellipse(*tr(0, s * 0.35), s * 0.62, s * 0.5, col, rot)
    for dx, dy in ((-s * 0.85, -s * 0.35), (-s * 0.3, -s * 0.75),
                   (s * 0.3, -s * 0.75), (s * 0.85, -s * 0.35)):
        ellipse(*tr(dx, dy), s * 0.26, s * 0.34, col, rot)


def bean(cx, cy, rot):
    ellipse(cx, cy, 17, 11, COFFEE_D, rot)
    dx, dy = 13 * math.cos(rot), 13 * math.sin(rot)
    line((cx - dx, cy - dy), (cx + dx, cy + dy), 4, COFFEE_L)


def draw():
    # ---- warm kitchen wall with a tile backsplash ----
    poly([(0, 0), (W, 0), (W, H), (0, H)], WALL)
    for i in range(5):
        poly([(i * 280 - 200, 0), (i * 280 - 60, 0),
              (i * 280 - 380, 700), (i * 280 - 520, 700)], WALL_D)
    for gx in range(0, W + 1, 128):
        line((gx, 470), (gx, 700), 5, WALL_D)
    for gy in (470, 547, 624, 700):
        line((0, gy), (W, gy), 5, WALL_D)
    for gx in range(64, W, 128):
        for gy in (508, 585, 662):
            rrect(gx - 52, gy - 28, gx + 52, gy + 28, 8, TILE)

    # shelf with jars, top right; pendant lamp top left
    line((150, 0), (150, 84), 8, INK)
    opoly([(96, 150), (204, 150), (176, 84), (124, 84)], TEAL, 6)
    circle(150, 162, 20, (255, 220, 130))
    arc(150, 162, 20, 20, 0, 2 * math.pi, 4, INK)
    rrect(688, 196, 986, 216, 6, INK)
    rrect(688, 188, 986, 208, 6, COUNTER_D)
    for cx, w, h, col in ((736, 62, 92, TEAL), (822, 74, 118, RED),
                          (914, 66, 84, (240, 180, 70))):
        rrect(cx - w / 2 - 5, 188 - h - 5, cx + w / 2 + 5, 193, 10, INK)
        rrect(cx - w / 2, 188 - h, cx + w / 2, 188, 9, col)
        rrect(cx - w / 2, 188 - h, cx + w / 2, 188 - h + 18, 8, CREAM)
        ellipse(cx - w * 0.2, 188 - h * 0.45, 9, h * 0.26, WHITE)

    # ---- wooden counter ----
    poly([(0, 700), (W, 700), (W, 902), (0, 902)], COUNTER)
    poly([(0, 700), (W, 700), (W, 736), (0, 736)], COUNTER_L)
    line((0, 700), (W, 700), 8, INK)
    for gy in (792, 852):
        line((0, gy), (W, gy), 5, COUNTER_D)
    for gx, gy in ((180, 764), (560, 764), (900, 764), (360, 824), (760, 824)):
        arc(gx, gy, 44, 12, 0, 2 * math.pi, 4, COUNTER_D)

    # soft shadows under cat and mug
    ellipse(385, 872, 265, 30, COUNTER_D)
    ellipse(812, 852, 165, 26, COUNTER_D)

    # ---- THE SPILL: puddle ending in an arrow pointing at the cat ----
    ellipse(742, 838, 190, 42, COFFEE)
    ellipse(640, 852, 130, 34, COFFEE)
    opoly([(566, 820), (566, 884), (472, 852)], COFFEE, 0)  # arrowhead
    ellipse(700, 826, 96, 16, COFFEE_L)
    ellipse(806, 852, 70, 12, COFFEE_L)
    for cx, cy, r in ((884, 800, 13), (618, 800, 10), (930, 852, 9),
                      (560, 892, 8)):
        circle(cx, cy, r, COFFEE)
    # coffee paw prints leading from the spill back to the cat
    paw_print(652, 748, 20, COFFEE_D, -0.6)
    paw_print(612, 792, 18, COFFEE_D, 0.5)
    paw_print(668, 700, 15, COFFEE_D, -1.0)

    # ---- puffed-up tail curling up the left side, bottle-brush thick ----
    tail_pts = [(248, 848), (148, 806), (112, 690), (128, 566), (178, 492)]
    stroke(tail_pts, 84, INK)
    stroke(tail_pts, 68, CAT_D)
    oellipse(186, 480, 40, 52, CAT_D, 7, 0.5)             # puffed tip
    for cx, cy, rot in ((128, 612, 0.15), (122, 716, -0.1), (168, 800, -0.5)):
        line((cx - 30 * math.cos(rot), cy - 30 * math.sin(rot)),
             (cx + 30 * math.cos(rot), cy + 30 * math.sin(rot)), 13, INK)

    # ---- body: sitting bolt-upright, chest puffed in innocence ----
    oellipse(385, 692, 196, 196, CAT, 9)
    ellipse(385, 722, 118, 142, CREAM)                    # belly
    oellipse(222, 812, 86, 62, CAT, 8, 0.25)              # haunches
    oellipse(548, 812, 86, 62, CAT, 8, -0.25)
    for cx in (222, 548):
        arc(cx, 792, 52, 30, math.pi * 1.15, math.pi * 1.85, 10, CAT_D)
    # planted front leg, paw flat and oh-so-casual
    stroke([(322, 716), (316, 828)], 74, INK)
    stroke([(322, 716), (316, 828)], 58, CAT)
    oellipse(314, 850, 52, 30, CAT_L, 7)
    for dx in (-26, 0, 26):
        line((314 + dx, 832), (314 + dx, 856), 6, INK)
    # chest stripes
    for dy in (0, 34):
        arc(385, 600 + dy, 62, 26, math.pi * 0.15, math.pi * 0.85, 10, CAT_D)

    # ---- ears flattened sideways in guilt (behind the head) ----
    opoly([(268, 252), (104, 318), (224, 402)], CAT, 8)
    opoly([(502, 252), (666, 318), (546, 402)], CAT, 8)
    poly([(248, 290), (152, 322), (232, 368)], PINK)
    poly([(522, 290), (618, 322), (538, 368)], PINK)

    # ---- THE FACE: huge, readable, vividly guilty ----
    oellipse(385, 382, 204, 182, CAT, 9)
    ellipse(385, 300, 150, 86, CAT_L)                     # forehead light
    # tabby forehead stripes
    for dx, tilt in ((-72, -0.25), (0, 0.0), (72, 0.25)):
        line((385 + dx, 216), (385 + dx + tilt * 60, 272), 15, CAT_D)
    # cheek stripes
    for sgn in (-1, 1):
        line((385 + sgn * 196, 420), (385 + sgn * 140, 436), 12, CAT_D)
        line((385 + sgn * 188, 472), (385 + sgn * 138, 478), 12, CAT_D)
    # cream muzzle
    ellipse(385, 492, 104, 66, CREAM)
    # worried brows: inner ends raised high, sloping down and out
    line((348, 282), (238, 322), 17, INK)
    line((422, 282), (532, 322), 17, INK)
    # enormous eyes, pupils darted hard AWAY from the mug (to the left)
    for cx in (298, 472):
        oellipse(cx, 382, 62, 72, WHITE, 7)
        circle(cx - 34, 368, 31, GREEN)
        arc(cx - 34, 368, 31, 31, 0, 2 * math.pi, 5, INK)
        ellipse(cx - 38, 368, 13, 22, INK)                # tall slit pupil
        circle(cx - 46, 352, 8, WHITE)
        arc(cx, 382, 62, 72, math.pi * 1.08, math.pi * 1.92, 11, CAT_D)
    # nose and a tight, wavy, definitely-not-me mouth
    opoly([(362, 458), (408, 458), (385, 486)], PINK_D, 5)
    pts = []
    for i in range(25):
        x = 332 + i * (106 / 24)
        pts.append((x, 512 + 7 * math.sin(i * math.pi / 3)))
    stroke(pts, 9, INK)
    # drooping whiskers
    for sgn in (-1, 1):
        for dy, droop in ((0, 26), (26, 44), (52, 62)):
            stroke([(385 + sgn * 78, 470 + dy),
                    (385 + sgn * 176, 478 + dy + droop * 0.4),
                    (385 + sgn * 252, 486 + dy + droop)], 6, INK)
    # blush and flying sweat drops
    ellipse(232, 486, 34, 20, PINK)
    ellipse(538, 486, 34, 20, PINK)
    for cx, cy, s, tilt in ((150, 250, 22, -0.5), (626, 238, 24, 0.5),
                            (664, 330, 17, 0.7)):
        opoly([(cx, cy - s * 1.5), (cx + s * 0.75, cy + s * 0.5),
               (cx, cy + s), (cx - s * 0.75, cy + s * 0.5)], BLUE, 5)
        ellipse(cx - s * 0.25, cy + s * 0.25, s * 0.2, s * 0.32, WHITE, tilt)

    # ---- the raised paw, still mid-air, dripping coffee ----
    stroke([(528, 640), (612, 566), (664, 512)], 76, INK)
    stroke([(528, 640), (612, 566), (664, 512)], 60, CAT)
    arc(566, 606, 30, 18, math.pi * 0.9, math.pi * 1.7, 11, CAT_D)
    oellipse(678, 498, 54, 48, CAT_L, 8, 0.4)             # the paw itself
    ellipse(682, 510, 24, 19, PINK, 0.4)                  # main pad
    for dx, dy in ((-34, -22), (-8, -36), (20, -30), (38, -8)):
        ellipse(678 + dx, 498 + dy, 11, 14, PINK, 0.4)    # toe beans
    # coffee dripping off it, caught in the act
    ellipse(656, 556, 13, 20, COFFEE)
    ellipse(700, 548, 11, 17, COFFEE)
    circle(664, 612, 10, COFFEE)
    circle(692, 646, 8, COFFEE)
    ellipse(676, 700, 26, 9, COFFEE)

    # ---- THE MUG: knocked on its side, mouth toward the cat ----
    # handle loop sticking up
    arc(852, 652, 58, 52, math.pi * 0.95, math.pi * 2.05, 30, INK)
    arc(852, 652, 58, 52, math.pi * 0.95, math.pi * 2.05, 18, RED_D)
    # body, lying horizontal
    opoly([(724, 668), (896, 652), (922, 700), (922, 796),
           (896, 838), (724, 826)], RED, 9)
    poly([(724, 700), (918, 686), (920, 722), (724, 734)], RED_D)
    ellipse(838, 690, 74, 14, (240, 120, 120))            # glossy top light
    paw_print(838, 776, 34, CREAM, 0.15)                  # paw decal: evidence
    # open mouth of the mug, coffee still inside
    oellipse(724, 747, 40, 82, CREAM, 8)
    ellipse(720, 747, 29, 68, COFFEE_D)
    ellipse(714, 712, 13, 30, COFFEE_L)
    # coffee streaming out of the mouth into the puddle
    opoly([(700, 776), (742, 790), (748, 844), (688, 848)], COFFEE, 0)
    # the puddle's arrowhead, in front, pointing straight at the culprit
    ellipse(716, 856, 120, 30, COFFEE)
    poly([(668, 826), (668, 888), (574, 857)], COFFEE)
    ellipse(716, 848, 62, 11, COFFEE_L)
    # scattered beans
    for cx, cy, rot in ((648, 884, 0.4), (946, 806, -0.6), (900, 880, 1.1),
                        (586, 884, -0.3), (966, 740, 0.8)):
        bean(cx, cy, rot)
    # steam curls rising off the fresh spill
    for cx, cy in ((742, 612), (826, 586)):
        pts = []
        for i in range(21):
            t = i / 20
            pts.append((cx + 20 * math.sin(t * math.pi * 2.2),
                        cy - t * 92))
        stroke(pts, 11, WHITE)
        stroke(pts, 5, (222, 200, 176))

    # ---- caption strip: the denial, in clean block letters ----
    poly([(0, 902), (W, 902), (W, H), (0, H)], BAND)
    line((0, 902), (W, 902), 7, INK)
    draw_text("IT WAS LIKE THAT", 512, 916, 6, CREAM)
    draw_text("WHEN I GOT HERE.", 512, 970, 6, CREAM)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            i00 = ((2 * y) * SW + 2 * x) * 3
            i01 = i00 + 3
            i10 = i00 + SW * 3
            i11 = i10 + 3
            for c in range(3):
                raw.append((buf[i00 + c] + buf[i01 + c] +
                            buf[i10 + c] + buf[i11 + c] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        out = os.path.join(out_dir, "entry.png")
    except OSError:
        out = "entry.png"
    write_png(out)
