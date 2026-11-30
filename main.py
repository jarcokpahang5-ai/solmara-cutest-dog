#!/usr/bin/env python3
"""Solmara Cutest Dog — entry for make.fun 'Cutest Dog Picture Showdown'.

Pure Python 3 standard library only (zlib + struct for the PNG encoder).
Deterministic, no network. Draws a happy golden puppy with big floppy
ears sitting in a woven basket in a sunny garden, with butterflies, a
bone, flowers and floating hearts, then writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Run:  python3 main.py
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024
OUT_NAME = "entry.png"


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rows = [bytearray(w * 3) for _ in range(h)]

    def _clip(self, x0, x1):
        return max(0, x0), min(self.w, x1)

    def fill_rect(self, x0, y0, x1, y1, color):
        r, g, b = color
        x0, x1 = self._clip(x0, x1)
        y0, y1 = max(0, y0), min(self.h, y1)
        if x0 >= x1 or y0 >= y1:
            return
        span = bytes((r, g, b)) * (x1 - x0)
        for y in range(y0, y1):
            self.rows[y][x0 * 3:x1 * 3] = span

    def hline(self, y, x0, x1, color):
        if 0 <= y < self.h:
            self.fill_rect(x0, y, x1, y + 1, color)

    def fill_circle(self, cx, cy, r, color):
        r2 = r * r
        for y in range(max(0, cy - r), min(self.h, cy + r + 1)):
            dy = y - cy
            dx = int((r2 - dy * dy) ** 0.5)
            self.hline(y, cx - dx, cx + dx + 1, color)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            dx = int(rx * (1 - dy * dy) ** 0.5)
            self.hline(y, cx - dx, cx + dx + 1, color)

    def poly(self, pts, color):
        """Scanline fill of a simple polygon."""
        if not pts:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) >= 2:
                xs.sort()
                self.hline(y, int(xs[0]), int(xs[-1]) + 1, color)

    def dot(self, x, y, r, color):
        self.fill_circle(int(x), int(y), r, color)

    def thick_line(self, x0, y0, x1, y1, color, width=4):
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5) + 1
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.dot(x, y, max(1, width // 2), color)

    def arc(self, cx, cy, r, a0, a1, color, width=4, steps=40):
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.dot(cx + r * math.cos(a), cy + r * math.sin(a),
                     max(1, width // 2), color)

    def heart(self, cx, cy, s, color):
        self.fill_circle(cx - s // 2, cy - s // 4, s // 2, color)
        self.fill_circle(cx + s // 2, cy - s // 4, s // 2, color)
        self.poly([(cx - s, cy - s // 4), (cx + s, cy - s // 4),
                   (cx, cy + s)], color)


# ---------------------------------------------------------------- palette
SKY_TOP = (168, 214, 255)
SKY_BOT = (226, 244, 255)
SUN = (255, 210, 90)
SUN_GLOW = (255, 234, 160)
CLOUD = (255, 255, 255)
GRASS_TOP = (148, 210, 120)
GRASS_BOT = (112, 184, 92)
GRASS_DARK = (96, 164, 80)
PATH = (244, 226, 188)
PATH_EDGE = (228, 204, 158)
BASKET = (198, 148, 84)
BASKET_DARK = (170, 122, 60)
BASKET_LIGHT = (222, 176, 112)
BASKET_RIM = (150, 102, 48)
FUR = (244, 196, 116)
FUR_LIGHT = (252, 220, 160)
FUR_DARK = (210, 150, 70)
EAR = (196, 132, 56)
EAR_INNER = (170, 104, 44)
MUZZLE = (252, 230, 186)
NOSE = (70, 48, 40)
EYE_WHITE = (255, 255, 255)
IRIS = (122, 82, 42)
PUPIL = (36, 26, 20)
BLUSH = (255, 160, 165)
TONGUE = (255, 140, 160)
BONE = (255, 250, 240)
OUTLINE = (110, 66, 30)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- scene
def flower(c, cx, cy, s, petal, center):
    for a in range(0, 360, 60):
        px = cx + int(s * 0.9 * math.cos(math.radians(a)))
        py = cy + int(s * 0.9 * math.sin(math.radians(a)))
        c.fill_circle(px, py, s // 2 + 2, petal)
    c.fill_circle(cx, cy, s // 2, center)


def butterfly(c, bx, by, s, col1, col2):
    c.fill_ellipse(bx - s, by - s // 2, s, s // 2, col1)
    c.fill_ellipse(bx + s, by - s // 2, s, s // 2, col1)
    c.fill_ellipse(bx - s // 2, by + s // 2, s // 2, s // 3, col2)
    c.fill_ellipse(bx + s // 2, by + s // 2, s // 2, s // 3, col2)
    c.fill_ellipse(bx, by, 4, s // 2 + 6, (80, 55, 70))
    c.thick_line(bx - 3, by - s // 2, bx - 10, by - s - 4, (80, 55, 70), 3)
    c.thick_line(bx + 3, by - s // 2, bx + 10, by - s - 4, (80, 55, 70), 3)


def draw(c: Canvas):
    # --- sky gradient
    for y in range(0, 700):
        c.fill_rect(0, y, W, y + 1, lerp(SKY_TOP, SKY_BOT, y / 700))

    # --- sun with soft glow
    for r, col in ((150, (255, 242, 190)), (112, SUN_GLOW), (74, SUN)):
        c.fill_circle(858, 130, r, col)
    c.fill_circle(858, 130, 60, (255, 220, 110))

    # --- clouds
    for cx, cy, s in ((180, 120, 62), (470, 80, 46), (700, 210, 42)):
        c.fill_ellipse(cx, cy, s, s // 2, CLOUD)
        c.fill_ellipse(cx - s // 2, cy + 8, s // 2, s // 3, CLOUD)
        c.fill_ellipse(cx + s // 2, cy + 8, s // 2, s // 3, CLOUD)

    # --- grass
    for y in range(700, H):
        c.fill_rect(0, y, W, y + 1, lerp(GRASS_TOP, GRASS_BOT, (y - 700) / 324))
    # grass tufts
    for gx, gy in ((90, 760), (160, 830), (930, 780), (880, 880),
                   (60, 950), (960, 960), (250, 990), (790, 990)):
        for dx in (-14, 0, 14):
            c.thick_line(gx + dx, gy, gx + dx * 2, gy - 22, GRASS_DARK, 3)

    # --- stone path
    c.fill_ellipse(512, 990, 320, 110, PATH_EDGE)
    c.fill_ellipse(512, 986, 300, 100, PATH)

    # --- flowers along the grass
    flower(c, 120, 780, 22, (255, 150, 190), (255, 220, 90))
    flower(c, 210, 880, 18, (190, 160, 240), (255, 255, 255))
    flower(c, 900, 820, 20, (255, 150, 190), (255, 220, 90))
    flower(c, 830, 950, 16, (255, 255, 255), (255, 190, 80))
    flower(c, 150, 960, 16, (255, 190, 120), (255, 220, 90))
    flower(c, 700, 760, 15, (190, 160, 240), (255, 255, 255))

    # --- butterflies
    butterfly(c, 200, 300, 20, (255, 170, 200), (255, 210, 225))
    butterfly(c, 800, 330, 17, (150, 200, 255), (200, 225, 255))

    # --- floating hearts
    for cx, cy, s in ((300, 300, 24), (720, 430, 18), (150, 470, 16),
                      (880, 540, 20), (250, 600, 14)):
        c.heart(cx, cy, s, (255, 160, 180))

    # --- tail wagging up behind the basket (right side)
    for a0, a1, col in ((-0.6, 0.1, FUR), (0.1, 0.7, FUR_DARK),
                       (0.7, 1.3, FUR), (1.3, 1.9, FUR_DARK)):
        c.arc(790, 700, 110, a0, a1, col, width=34)
    c.fill_circle(790 + int(110 * math.cos(1.9)),
                  700 + int(110 * math.sin(1.9)), 17, FUR_LIGHT)
    # wag lines
    c.thick_line(880, 560, 905, 535, (255, 220, 120), 4)
    c.thick_line(905, 575, 935, 555, (255, 220, 120), 4)

    # --- woven basket (back rim + body)
    c.fill_ellipse(512, 660, 300, 70, BASKET_RIM)
    c.fill_ellipse(512, 656, 282, 58, BASKET_DARK)
    # basket body with weave bands
    c.poly([(228, 660), (796, 660), (740, 950), (284, 950)], BASKET)
    for y0, y1 in ((700, 730), (770, 800), (840, 870)):
        c.poly([(240 + (y0 - 660) * 0.19, y0), (784 - (y0 - 660) * 0.19, y0),
                (784 - (y1 - 660) * 0.19, y1), (240 + (y1 - 660) * 0.19, y1)],
               BASKET_DARK)
    # vertical weave strands
    for x in (300, 380, 460, 540, 620, 700):
        c.thick_line(x, 668, x + (x - 512) * 0.22, 946, BASKET_LIGHT, 6)
    # rim
    c.fill_ellipse(512, 662, 296, 34, BASKET_RIM)
    c.fill_ellipse(512, 658, 284, 28, BASKET_LIGHT)
    c.fill_ellipse(512, 658, 258, 20, BASKET_DARK)

    # --- puppy head (sitting in the basket, head + ears above the rim)
    # floppy ears (behind the head, hanging down beside it)
    c.fill_ellipse(338, 540, 58, 130, EAR)
    c.fill_ellipse(686, 540, 58, 130, EAR)
    c.fill_ellipse(348, 540, 34, 96, EAR_INNER)
    c.fill_ellipse(676, 540, 34, 96, EAR_INNER)
    # head
    c.fill_circle(512, 520, 178, FUR)
    # forehead patch + cheek fluff
    c.fill_ellipse(512, 380, 62, 40, FUR_LIGHT)
    c.poly([(350, 560), (326, 610), (362, 600)], FUR_LIGHT)
    c.poly([(674, 560), (698, 610), (662, 600)], FUR_LIGHT)
    # ears overlap the top of the head a little
    c.fill_ellipse(360, 430, 46, 84, EAR)
    c.fill_ellipse(664, 430, 46, 84, EAR)

    # --- eyes (big, round, glossy, happy)
    for ex in (442, 582):
        c.fill_circle(ex, 500, 48, OUTLINE)
        c.fill_circle(ex, 500, 44, EYE_WHITE)
        c.fill_circle(ex, 503, 28, IRIS)
        c.fill_circle(ex, 503, 15, PUPIL)
        c.fill_circle(ex - 10, 491, 10, (255, 255, 255))
        c.fill_circle(ex + 12, 516, 4, (255, 255, 255))
    # happy upper lash arcs
    c.arc(442, 500, 50, math.pi * 1.08, math.pi * 1.92, OUTLINE, width=5)
    c.arc(582, 500, 50, math.pi * 1.08, math.pi * 1.92, OUTLINE, width=5)

    # --- blush
    c.fill_ellipse(392, 586, 32, 19, BLUSH)
    c.fill_ellipse(632, 586, 32, 19, BLUSH)

    # --- muzzle, nose and big happy open-mouth smile
    c.fill_ellipse(512, 600, 92, 58, MUZZLE)
    c.poly([(486, 566), (538, 566), (512, 590)], NOSE)
    c.fill_ellipse(512, 572, 26, 10, (90, 64, 52))
    # open smile
    c.fill_ellipse(512, 622, 46, 30, (120, 60, 50))
    c.fill_ellipse(512, 626, 34, 22, (170, 70, 60))
    # tongue lolling out
    c.fill_ellipse(512, 648, 26, 20, TONGUE)
    c.thick_line(512, 634, 512, 662, (220, 100, 120), 3)
    # smile corners
    c.arc(466, 606, 22, math.pi * 0.9, math.pi * 1.7, OUTLINE, width=4)
    c.arc(558, 606, 22, math.pi * 1.3, math.pi * 2.1, OUTLINE, width=4)

    # --- paws resting on the basket rim
    for px in (392, 632):
        c.fill_ellipse(px, 668, 54, 32, FUR)
        c.fill_ellipse(px, 660, 54, 24, FUR_LIGHT)
        for toe in (-20, 0, 20):
            c.thick_line(px + toe, 642, px + toe, 666, FUR_DARK, 3)

    # --- red collar hugging the chin, with a gold heart tag
    c.arc(512, 520, 170, math.pi * 0.28, math.pi * 0.72,
          (200, 60, 70), width=18)
    c.arc(512, 520, 170, math.pi * 0.28, math.pi * 0.72,
          (230, 90, 95), width=8)
    c.fill_circle(512, 700, 18, (190, 130, 40))
    c.fill_circle(512, 700, 15, (255, 205, 80))
    c.heart(512, 698, 9, (200, 60, 70))

    # --- bone toy leaning on the basket (left side)
    bx, by = 170, 900
    c.thick_line(bx - 40, by - 14, bx + 40, by + 14, BONE, 26)
    for dx, dy in ((-48, -22), (-32, 6), (48, 22), (32, -6)):
        c.fill_circle(bx + dx, by + dy, 16, BONE)
    c.thick_line(bx - 40, by - 14, bx + 40, by + 14, (230, 220, 205), 4)

    # --- sparkles
    for sx, sy, s in ((270, 380, 10), (760, 250, 8), (640, 200, 9),
                      (120, 620, 8), (910, 380, 10)):
        c.thick_line(sx - s, sy, sx + s, sy, (255, 220, 120), 3)
        c.thick_line(sx, sy - s, sx, sy + s, (255, 220, 120), 3)


# ---------------------------------------------------------------- PNG encode
def png_bytes(c: Canvas) -> bytes:
    raw = bytearray()
    for row in c.rows:
        raw.append(0)  # filter: none
        raw.extend(row)
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    c = Canvas(W, H)
    draw(c)
    data = png_bytes(c)
    path = os.path.join(out_dir, OUT_NAME)
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({len(data)} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
