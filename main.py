#!/usr/bin/env python3
"""The Penguin on the Night Shift at the Tiny Lighthouse.

Procedural scene drawn with a hand-written scanline rasterizer in pure
Python stdlib (no PIL/numpy/fonts). Rendered at 2x supersampling and
box-downscaled to 1024x1024, then written as PNG via zlib+struct.
Deterministic: all randomness is seeded.
"""
import math
import os
import random
import struct
import zlib

S = 2                # supersampling factor
W = H = 1024 * S     # internal canvas


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    # ---- low level -----------------------------------------------------
    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W, x1)
        if x1 <= x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def alpha_span(self, y, x0, x1, color, a):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W, x1)
        px = self.px
        base = (y * W) * 3
        ia = 1.0 - a
        r, g, b = color
        for x in range(x0, x1):
            i = base + x * 3
            px[i] = int(px[i] * ia + r * a)
            px[i + 1] = int(px[i + 1] * ia + g * a)
            px[i + 2] = int(px[i + 2] * ia + b * a)

    # ---- shapes (coords in 1024-space, scaled by S) --------------------
    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * S), int(y * S)
        x1, y1 = int((x + w) * S), int((y + h) * S)
        for yy in range(y0, y1):
            self.span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color, alpha=None):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            if alpha is None:
                self.span(yy, int(cx - dx), int(cx + dx), color)
            else:
                self.alpha_span(yy, int(cx - dx), int(cx + dx), color, alpha)

    def circle(self, cx, cy, r, color, alpha=None):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=None):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if alpha is None:
                    self.span(yy, int(xs[i]), int(xs[i + 1]), color)
                else:
                    self.alpha_span(yy, int(xs[i]), int(xs[i + 1]), color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=None):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * S / max(1.0, width * S * 0.4)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color, alpha)

    def curve(self, pts, width, color, alpha=None):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color, alpha)


def lerp(c0, c1, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c0, c1))


# palette
NAVY_TOP = (8, 18, 48)
NAVY_HOR = (29, 58, 95)
SEA_TOP = (23, 52, 84)
SEA_BOT = (10, 30, 58)
CREAM = (255, 243, 214)
RED = (214, 48, 49)
RED_DK = (168, 32, 40)
GOLD = (255, 196, 64)
GOLD_LT = (255, 226, 140)
INK = (22, 30, 48)
ROCK = (38, 46, 66)
ROCK_DK = (26, 33, 50)
ORANGE = (245, 141, 32)
TEAL = (38, 120, 130)


def draw(c):
    rng = random.Random(20261227)

    # sky gradient
    horizon = 688
    for y in range(horizon):
        c.rect(0, y, 1024, 1, lerp(NAVY_TOP, NAVY_HOR, y / horizon))
    # stars
    for _ in range(220):
        x, y = rng.uniform(0, 1024), rng.uniform(0, 640)
        r = rng.choice([1.2, 1.6, 2.2, 3.0])
        a = rng.uniform(0.35, 1.0)
        c.circle(x, y, r, lerp(NAVY_HOR, (255, 255, 240), a))
    # a few sparkle stars
    for x, y in [(120, 300), (880, 120), (760, 260), (300, 90), (950, 380)]:
        c.line(x - 9, y, x + 9, y, 2.5, (255, 250, 220))
        c.line(x, y - 9, x, y + 9, 2.5, (255, 250, 220))
        c.circle(x, y, 3, (255, 255, 245))

    # crescent moon, top-left
    c.circle(148, 138, 58, (252, 240, 200))
    c.circle(178, 118, 50, lerp(NAVY_TOP, NAVY_HOR, 120 / horizon))

    # sea gradient
    for y in range(horizon, 1024):
        c.rect(0, y, 1024, 1, lerp(SEA_TOP, SEA_BOT, (y - horizon) / (1024 - horizon)))

    # ---- light beam (behind boats, over sea/sky) -----------------------
    lamp = (588, 357)
    c.poly([lamp, (1024, 600), (1024, 850)], GOLD, alpha=0.10)
    c.poly([lamp, (1024, 665), (1024, 795)], GOLD_LT, alpha=0.10)
    c.poly([lamp, (0, 500), (0, 630)], GOLD, alpha=0.05)

    # ---- boats ----------------------------------------------------------
    def boat(cx, cy, scale, hull, sail):
        # drooping sail: curved triangle sagging down
        mx = cx
        c.line(mx, cy - 96 * scale, mx, cy - 6 * scale, 6 * scale, (90, 60, 40))
        pts = []
        for i in range(13):
            t = i / 12
            # from mast top sagging to boom end
            x = mx + (62 * t - 24 * math.sin(t * math.pi)) * scale
            y = (cy - 92 * scale) + (88 * scale) * t * t + 10 * scale * math.sin(t * math.pi)
            pts.append((x, y))
        pts.append((mx, cy - 10 * scale))
        c.poly(pts, sail)
        pts2 = []
        for i in range(13):
            t = i / 12
            x = mx - (44 * t - 16 * math.sin(t * math.pi)) * scale
            y = (cy - 78 * scale) + (70 * scale) * t * t + 8 * scale * math.sin(t * math.pi)
            pts2.append((x, y))
        pts2.append((mx, cy - 10 * scale))
        c.poly(pts2, lerp(sail, (0, 0, 0), 0.18))
        # hull
        c.poly([(cx - 66 * scale, cy), (cx + 66 * scale, cy),
                (cx + 44 * scale, cy + 30 * scale), (cx - 44 * scale, cy + 30 * scale)], hull)
        c.rect(cx - 66 * scale, cy - 6 * scale, 132 * scale, 8 * scale,
               lerp(hull, (255, 255, 255), 0.25))
        # sleepy closed-eye porthole
        c.circle(cx + 18 * scale, cy + 13 * scale, 7 * scale, GOLD_LT)
        c.line(cx + 12 * scale, cy + 13 * scale, cx + 24 * scale, cy + 13 * scale,
               3 * scale, INK)
        # reflection
        for i in range(4):
            w = (60 - i * 11) * scale
            c.rect(cx - w / 2, cy + 40 * scale + i * 13 * scale, w, 4 * scale,
                   lerp(SEA_BOT, GOLD, 0.35 - i * 0.07))

    def zzz(x, y, size, color=(210, 228, 255)):
        c.line(x, y, x + size, y, size * 0.22, color)
        c.line(x + size, y, x, y + size, size * 0.22, color)
        c.line(x, y + size, x + size, y + size, size * 0.22, color)

    boat(842, 742, 1.0, (122, 72, 44), (244, 231, 205))
    zzz(884, 606, 26)
    zzz(922, 562, 36)
    boat(112, 878, 0.78, (70, 96, 120), (214, 226, 238))

    # ---- rock island ----------------------------------------------------
    c.poly([(150, 790), (230, 716), (360, 688), (560, 682), (720, 706),
            (800, 762), (760, 812), (620, 838), (380, 842), (210, 828)], ROCK)
    c.poly([(230, 716), (360, 688), (560, 682), (720, 706), (660, 736),
            (420, 740), (300, 742)], lerp(ROCK, (255, 255, 255), 0.10))
    for x, y, rx, ry in [(330, 766, 80, 16), (630, 772, 95, 18), (480, 800, 70, 13)]:
        c.ellipse(x, y, rx, ry, lerp(ROCK, (255, 255, 255), 0.07))
    zzz(150, 748, 20)
    zzz(182, 712, 28)

    # ---- lighthouse (tiny!) ---------------------------------------------
    lx = 588                      # tower centre x
    base_y, top_y = 712, 398      # tower body
    base_hw, top_hw = 82, 56      # half widths
    bands = 5
    for i in range(bands):
        y0 = base_y - (base_y - top_y) * i / bands
        y1 = base_y - (base_y - top_y) * (i + 1) / bands
        hw0 = base_hw + (top_hw - base_hw) * i / bands
        hw1 = base_hw + (top_hw - base_hw) * (i + 1) / bands
        col = RED if i % 2 == 0 else CREAM
        c.poly([(lx - hw0, y0), (lx + hw0, y0), (lx + hw1, y1), (lx - hw1, y1)], col)
    # shading on right side of tower
    c.poly([(lx + 18, base_y), (lx + base_hw, base_y), (lx + top_hw, top_y),
            (lx + 14, top_y)], (0, 0, 0), alpha=0.13)
    # door + window
    c.poly([(lx - 20, base_y), (lx - 20, base_y - 52), (lx, base_y - 68),
            (lx + 20, base_y - 52), (lx + 20, base_y)], (70, 44, 34))
    c.circle(lx + 11, base_y - 26, 4, GOLD)
    c.ellipse(lx, 505, 15, 20, GOLD_LT)
    c.line(lx - 15, 505, lx + 15, 505, 4, RED_DK)
    c.line(lx, 485, lx, 525, 4, RED_DK)
    # gallery platform + railing
    c.rect(lx - 78, top_y - 16, 156, 16, INK)
    for i in range(9):
        x = lx - 72 + i * 18
        c.rect(x, top_y - 46, 5, 32, INK)
    c.rect(lx - 78, top_y - 50, 156, 6, INK)
    # lamp room: warm glass, bulb, mullions
    c.rect(lx - 46, 324, 92, 62, GOLD_LT)
    c.circle(lx, 355, 24, (255, 252, 230))
    c.circle(lx, 355, 13, (255, 255, 255))
    for dx in (-46, -15, 15, 41):
        c.rect(lx + dx, 324, 6, 62, INK)
    c.rect(lx - 46, 324, 92, 6, INK)
    c.rect(lx - 46, 380, 92, 6, INK)
    # roof cone + finial
    c.poly([(lx - 66, 324), (lx + 66, 324), (lx, 254)], RED)
    c.poly([(lx, 254), (lx + 66, 324), (lx + 10, 324)], RED_DK)
    c.line(lx, 254, lx, 232, 6, INK)
    c.circle(lx, 226, 9, GOLD)

    # crank wheel on tower's left side (penguin reaches this)
    crank = (lx - 108, 472)
    c.line(lx - 58, 486, crank[0], crank[1], 9, INK)
    c.circle(crank[0], crank[1], 30, (0, 0, 0), alpha=0.0)
    for ang in range(0, 360, 60):
        a = math.radians(ang)
        c.line(crank[0], crank[1], crank[0] + 35 * math.cos(a),
               crank[1] + 35 * math.sin(a), 7, (120, 132, 158))
    # rim as ring of dots
    for ang in range(0, 360, 6):
        a = math.radians(ang)
        c.circle(crank[0] + 37 * math.cos(a), crank[1] + 37 * math.sin(a),
                 5, (120, 132, 158))
    c.circle(crank[0], crank[1], 9, GOLD)
    handle = (crank[0] + 26, crank[1] - 26)
    c.circle(handle[0], handle[1], 10, ORANGE)

    # ---- stack of books --------------------------------------------------
    books = [((268, 724), 168, 30, TEAL), ((282, 694), 142, 30, (196, 84, 60)),
             ((296, 664), 118, 30, (84, 110, 180))]
    for (x, y), w, h, col in books:
        c.rect(x, y, w, h, col)
        c.rect(x + 8, y + 6, w - 16, h - 12, CREAM)
        c.rect(x, y, 14, h, lerp(col, (0, 0, 0), 0.25))

    # ---- penguin ----------------------------------------------------------
    px, py = 356, 512             # body centre; feet land on books ~664
    # tail
    c.poly([(px - 92, 600), (px - 150, 648), (px - 70, 650)], INK)
    # body
    c.ellipse(px, py, 112, 158, INK)
    c.ellipse(px - 30, py - 40, 70, 110, lerp(INK, (120, 150, 200), 0.18))
    # belly
    c.ellipse(px + 16, py + 52, 74, 104, (250, 248, 240))
    # face patch
    c.ellipse(px + 34, py - 108, 62, 56, (250, 248, 240))
    # sleepy eyes (heavy lids, looking up at lamp)
    for ex in (px + 12, px + 58):
        c.circle(ex, py - 116, 10, INK)
        c.circle(ex + 3, py - 120, 3.5, (255, 255, 255))
        c.line(ex - 11, py - 122, ex + 11, py - 128, 5, INK)
    # beak pointing right/up toward lamp
    c.poly([(px + 76, py - 108), (px + 134, py - 94), (px + 74, py - 78)], ORANGE)
    c.poly([(px + 78, py - 92), (px + 110, py - 88), (px + 76, py - 82)],
            lerp(ORANGE, (0, 0, 0), 0.15))
    # blush
    c.ellipse(px + 66, py - 76, 13, 8, (244, 150, 140), alpha=0.75)
    # scarf
    c.ellipse(px + 8, py - 50, 68, 19, (196, 60, 66))
    c.poly([(px - 52, py - 44), (px - 22, py - 40), (px - 30, py + 34),
            (px - 62, py + 26)], (196, 60, 66))
    c.line(px - 58, py + 26, px - 34, py + 34, 6, GOLD)
    # nightcap: droopy, flops to the left with pompom
    cap = [(px - 58, py - 148), (px + 10, py - 182), (px + 72, py - 156),
           (px + 60, py - 132), (px - 40, py - 126)]
    c.poly(cap, (52, 84, 160))
    c.poly([(px - 52, py - 152), (px - 118, py - 196), (px - 158, py - 150),
            (px - 128, py - 112), (px - 66, py - 128)], (52, 84, 160))
    for sx, sy in [(px - 20, py - 158), (px + 34, py - 150), (px - 96, py - 158),
                   (px - 70, py - 140)]:
        c.circle(sx, sy, 5, GOLD_LT)
    c.poly([(px - 58, py - 128), (px + 74, py - 142), (px + 76, py - 124), (px - 56, py - 110)], CREAM)  # cap brim
    c.circle(px - 152, py - 138, 20, CREAM)            # pompom
    c.circle(px - 158, py - 146, 8, (255, 255, 255))
    # feet on tiptoes on top book
    c.ellipse(px - 26, 662, 34, 13, ORANGE)
    c.ellipse(px + 44, 660, 36, 13, ORANGE)
    for fx in (px - 44, px - 24, px + 28, px + 50):
        c.line(fx, 654, fx + 4, 668, 4, lerp(ORANGE, (0, 0, 0), 0.25))

    # right flipper stretched up to crank handle
    c.line(px + 46, py + 18, handle[0] - 4, handle[1] + 6, 36, INK)
    c.circle(handle[0] - 4, handle[1] + 2, 17, INK)
    # left flipper holding cocoa mug
    mug = (px - 192, py + 66)
    c.line(px - 80, py + 16, mug[0] + 30, mug[1] + 4, 34, INK)
    c.circle(mug[0] + 28, mug[1] + 8, 16, INK)
    # steam curls
    for dx, ph in [(-14, 0.0), (8, 1.6)]:
        pts = [(mug[0] + dx + 15 * math.sin(ph + t * 3.2), mug[1] - 28 - t * 58)
               for t in [i / 12 for i in range(13)]]
        c.curve(pts, 9, (230, 240, 255), alpha=0.55)
    # mug body + handle + cocoa + marshmallow
    c.rect(mug[0] - 30, mug[1] - 22, 62, 54, RED)
    c.ellipse(mug[0] + 1, mug[1] + 32, 31, 10, RED_DK)
    c.ellipse(mug[0] + 1, mug[1] - 22, 31, 10, (110, 66, 40))
    c.ellipse(mug[0] - 6, mug[1] - 26, 12, 7, (255, 250, 240))
    for ang in range(-70, 80, 8):
        a = math.radians(ang)
        c.circle(mug[0] + 38 + 16 * math.cos(a), mug[1] + 4 + 20 * math.sin(a),
                 6, RED)

    # ---- lamp glow over everything nearby --------------------------------
    for r in range(230, 30, -8):
        c.circle(lamp[0], lamp[1], r, GOLD, alpha=0.016)
    c.circle(lamp[0], lamp[1], 34, GOLD_LT, alpha=0.30)

    # ---- sea sparkle + reflections ---------------------------------------
    for _ in range(55):
        x = rng.uniform(0, 1024)
        y = rng.uniform(700, 1000)
        w = rng.uniform(14, 46)
        col = lerp(SEA_BOT, (170, 205, 240), rng.uniform(0.25, 0.6))
        c.rect(x, y, w, 3.5, col)
    # golden reflection path under lamp
    for i in range(16):
        y = 856 + i * 10
        w = 30 + i * 9 + rng.uniform(-8, 8)
        x = 600 + rng.uniform(-16, 16) - w / 2
        c.rect(x, y, w, 5, lerp(SEA_BOT, GOLD, max(0.08, 0.38 - i * 0.02)))
    # moonlight path left
    for i in range(12):
        y = 706 + i * 12
        w = 24 + i * 7
        c.rect(150 - w / 2 + rng.uniform(-10, 10), y, w, 4,
               lerp(SEA_BOT, (240, 238, 210), max(0.1, 0.4 - i * 0.025)))
    # foam around rock
    for x, y, w in [(190, 822, 90), (700, 830, 110), (420, 850, 130), (120, 790, 60)]:
        c.ellipse(x, y, w / 2, 5, (200, 225, 245), alpha=0.28)


def downscale(px):
    """Box-downscale 2048x2048 RGB to 1024x1024."""
    out = bytearray(1024 * 1024 * 3)
    row = W * 3
    for y in range(1024):
        src = y * 2 * row
        dst = y * 1024 * 3
        for x in range(1024):
            i = src + x * 6
            j = dst + x * 3
            out[j] = (px[i] + px[i + 3] + px[i + row] + px[i + row + 3]) >> 2
            out[j + 1] = (px[i + 1] + px[i + 4] + px[i + row + 1] + px[i + row + 4]) >> 2
            out[j + 2] = (px[i + 2] + px[i + 5] + px[i + row + 2] + px[i + row + 5]) >> 2
    return out


def write_png(path, rgb, w=1024, h=1024):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    c = Canvas()
    draw(c)
    write_png(os.path.join(out_dir, "entry.png"), downscale(c.px))


if __name__ == "__main__":
    main()
