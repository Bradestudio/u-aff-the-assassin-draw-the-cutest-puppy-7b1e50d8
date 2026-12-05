#!/usr/bin/env python3
"""Draw the Cutest Puppy -- entry for make.fun bounty
u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.

Pure stdlib (zlib, struct, math, os). No network, no file reads.
Draws a front-facing golden puppy portrait with big glossy eyes,
floppy ears, a red bow and its tongue out, on a soft warm background.
Writes only /output/entry.png (1024x1024 RGB PNG).
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        # rows of bytearray, RGB
        self.px = [bytearray(w * 3) for _ in range(h)]

    def blend(self, x, y, r, g, b, a):
        """Blend one pixel with coverage/alpha a in [0,1]."""
        if x < 0 or y < 0 or x >= self.w or y >= self.h or a <= 0.0:
            return
        if a > 1.0:
            a = 1.0
        row = self.px[y]
        i = x * 3
        ia = 1.0 - a
        row[i] = int(row[i] * ia + r * a + 0.5)
        row[i + 1] = int(row[i + 1] * ia + g * a + 0.5)
        row[i + 2] = int(row[i + 2] * ia + b * a + 0.5)

    def vgrad(self, top, bottom):
        """Vertical gradient background, per row (fast)."""
        for y in range(self.h):
            t = y / (self.h - 1)
            r = int(top[0] + (bottom[0] - top[0]) * t + 0.5)
            g = int(top[1] + (bottom[1] - top[1]) * t + 0.5)
            b = int(top[2] + (bottom[2] - top[2]) * t + 0.5)
            row = self.px[y]
            row[0::3] = bytes([r]) * self.w
            row[1::3] = bytes([g]) * self.w
            row[2::3] = bytes([b]) * self.w

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
        """Filled ellipse with ~1.5px analytic anti-aliased edge.
        rot in degrees (clockwise positive)."""
        th = math.radians(rot)
        co, si = math.cos(th), math.sin(th)
        # bounding box of rotated ellipse
        bx = math.sqrt((rx * co) ** 2 + (ry * si) ** 2)
        by = math.sqrt((rx * si) ** 2 + (ry * co) ** 2)
        x0 = max(0, int(cx - bx - 2))
        x1 = min(self.w - 1, int(cx + bx + 2))
        y0 = max(0, int(cy - by - 2))
        y1 = min(self.h - 1, int(cy + by + 2))
        r, g, b = color
        # edge softness in pixels, scaled by local radius
        scale = min(rx, ry)
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                # rotate point back into ellipse frame
                lx = dx * co + dy * si
                ly = -dx * si + dy * co
                d = math.sqrt((lx / rx) ** 2 + (ly / ry) ** 2)
                if d >= 1.06:
                    continue
                # distance to edge in pixels (approx)
                edge = (1.0 - d) * scale
                if edge >= 0.75:
                    cov = 1.0
                elif edge <= -0.75:
                    cov = 0.0
                else:
                    cov = (edge + 0.75) / 1.5
                if cov > 0.0:
                    self.blend(x, y, r, g, b, alpha * cov)

    def circle(self, cx, cy, rad, color, alpha=1.0):
        self.ellipse(cx, cy, rad, rad, color, alpha)

    def polyline(self, pts, width, color, alpha=1.0):
        """Thick smooth polyline: stamp circles along segments."""
        if len(pts) < 2:
            return
        rad = width / 2.0
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(2, int(dist / (rad * 0.6)) + 1)
            for s in range(steps + 1):
                t = s / steps
                self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                            rad, color, alpha)

    def arc(self, cx, cy, rad, a0, a1, width, color, alpha=1.0):
        """Arc polyline, angles in degrees."""
        pts = []
        n = max(6, int(abs(a1 - a0) / 4))
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.polyline(pts, width, color, alpha)


def bez(p0, p1, p2, p3, n=24):
    """Cubic bezier points."""
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
             + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
        y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
             + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 243, 224)
CREAM_BOT = (255, 224, 196)
GOLD = (232, 176, 106)        # main fur
GOLD_DARK = (214, 150, 76)
GOLD_LIGHT = (245, 203, 140)
EAR_BROWN = (146, 94, 46)
EAR_INNER = (178, 124, 74)
MUZZLE = (250, 226, 188)
CHEST = (252, 240, 216)
DARK = (58, 36, 21)           # eyes / nose
PINK = (244, 143, 160)        # tongue / blush
BLUSH = (248, 158, 148)
RED = (233, 79, 100)          # bow
RED_DARK = (198, 52, 74)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- drawing
def draw():
    c = Canvas(W, H)
    c.vgrad(CREAM_TOP, CREAM_BOT)

    # soft sun glow behind the puppy
    c.ellipse(512, 470, 430, 420, (255, 236, 190), alpha=0.55)
    c.ellipse(512, 470, 340, 330, (255, 244, 214), alpha=0.45)

    # pastel bokeh dots, kept near the edges so the face stays clean
    bokeh = [
        (120, 130, 46, (255, 183, 197)), (905, 110, 38, (255, 214, 140)),
        (90, 700, 34, (255, 214, 140)), (930, 760, 44, (255, 183, 197)),
        (180, 880, 28, (255, 183, 197)), (850, 900, 30, (255, 214, 140)),
        (60, 380, 24, (255, 214, 140)), (970, 420, 26, (255, 183, 197)),
    ]
    for x, y, r, col in bokeh:
        c.circle(x, y, r, col, alpha=0.30)
        c.circle(x, y, r * 0.55, col, alpha=0.25)

    # (no hearts: an earlier heart attempt read as pink blobs, so the
    # background stays clean bokeh only)

    # ground shadow
    c.ellipse(512, 968, 330, 42, (190, 130, 80), alpha=0.28)

    # ---- body (bottom, mostly out of frame) ----
    c.ellipse(512, 920, 310, 230, GOLD)
    # chest patch
    c.ellipse(512, 900, 185, 165, CHEST)

    # ---- ears (behind head, drawn before it) ----
    # left floppy ear
    c.ellipse(252, 560, 92, 210, EAR_BROWN, rot=18)
    c.ellipse(268, 570, 58, 165, EAR_INNER, rot=18)
    # right floppy ear
    c.ellipse(772, 560, 92, 210, EAR_BROWN, rot=-18)
    c.ellipse(756, 570, 58, 165, EAR_INNER, rot=-18)

    # ---- head ----
    c.ellipse(512, 470, 300, 272, GOLD)
    # top fur tuft
    c.ellipse(470, 210, 34, 46, GOLD, rot=-18)
    c.ellipse(512, 198, 36, 52, GOLD_LIGHT, rot=0)
    c.ellipse(554, 210, 34, 46, GOLD, rot=18)

    # ---- eye patch (one darker patch for character) ----
    c.ellipse(398, 452, 96, 92, GOLD_DARK, alpha=0.55)

    # ---- muzzle ----
    c.ellipse(512, 566, 172, 112, MUZZLE)
    # muzzle shading under nose
    c.ellipse(512, 600, 120, 62, (244, 214, 168), alpha=0.7)

    # ---- eyes: huge, glossy ----
    for ex in (398, 626):
        # eye white rim (soft)
        c.circle(ex, 448, 66, (255, 248, 238))
        # iris / pupil
        c.circle(ex, 448, 58, DARK)
        # big sparkle highlight
        c.circle(ex - 20, 426, 20, WHITE)
        # small secondary sparkle
        c.circle(ex + 22, 470, 9, WHITE, alpha=0.9)
        # tiny bottom catchlight
        c.circle(ex - 6, 492, 5, WHITE, alpha=0.7)

    # eyebrows: gentle raised arcs
    c.arc(398, 372, 62, 200, 340, 9, GOLD_DARK, alpha=0.85)
    c.arc(626, 372, 62, 200, 340, 9, GOLD_DARK, alpha=0.85)

    # ---- blush ----
    c.ellipse(322, 566, 58, 32, BLUSH, alpha=0.42)
    c.ellipse(702, 566, 58, 32, BLUSH, alpha=0.42)

    # ---- nose: soft rounded triangle ----
    nose = bez((512, 512), (472, 512), (466, 536), (478, 556), 16) \
        + bez((478, 556), (492, 574), (532, 574), (546, 556), 16) \
        + bez((546, 556), (558, 536), (552, 512), (512, 512), 16)
    # fill nose by stamping circles along its outline inward: draw as
    # stacked ellipses approximating the shape
    c.ellipse(512, 540, 40, 30, DARK)
    c.ellipse(512, 528, 30, 20, DARK)
    # nose shine
    c.ellipse(498, 530, 11, 7, WHITE, alpha=0.9, rot=-20)

    # ---- mouth: little "w" smile ----
    c.arc(486, 566, 26, 10, 170, 7, DARK)
    c.arc(538, 566, 26, 10, 170, 7, DARK)

    # ---- tongue sticking out, happy ----
    c.ellipse(512, 622, 30, 36, PINK)
    c.ellipse(512, 606, 30, 22, PINK)
    # tongue centre line
    c.polyline([(512, 606), (512, 648)], 5, (214, 110, 128), alpha=0.8)

    # ---- front paws ----
    c.ellipse(398, 962, 100, 74, GOLD_LIGHT)
    c.ellipse(626, 962, 100, 74, GOLD_LIGHT)
    # toe lines
    for px in (398, 626):
        c.polyline([(px - 32, 930), (px - 30, 972)], 5, GOLD_DARK, alpha=0.6)
        c.polyline([(px + 32, 930), (px + 30, 972)], 5, GOLD_DARK, alpha=0.6)

    # ---- red bow on the right ear ----
    # left wing
    c.ellipse(742, 330, 46, 30, RED, rot=-28)
    # right wing
    c.ellipse(822, 330, 46, 30, RED, rot=28)
    # knot
    c.circle(782, 330, 20, RED_DARK)
    c.circle(782, 330, 13, RED)
    # bow tails
    c.ellipse(758, 372, 16, 26, RED, rot=12)
    c.ellipse(806, 372, 16, 26, RED, rot=-12)

    return c


# ---------------------------------------------------------------- PNG out
def write_png(canvas, path):
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(ctype, data):
        out = struct.pack(">I", len(data)) + ctype + data
        out += struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    canvas = draw()
    size = write_png(canvas, "/output/entry.png")
    print("wrote /output/entry.png %dx%d %d bytes" % (W, H, size))


if __name__ == "__main__":
    main()
