"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Pure Python standard library only (no PIL in the judge environment).
Hand-written scanline rasterizer at 2x supersampling, box-downsampled
to 1024x1024, PNG encoded with zlib + struct.
"""
import math
import os
import random
import struct
import zlib

SS = 2                     # supersample factor
W = H = 1024
SW, SH = W * SS, H * SS
random.seed(14)

INK = (91, 58, 41)         # warm brown outline
CREAM = (255, 244, 224)
TEAL = (42, 157, 143)
TEAL_D = (27, 110, 102)
RED = (228, 87, 46)
GOLD = (244, 183, 79)
WHITE = (255, 252, 244)


class Canvas:
    """RGB pixel buffer; all drawing coords are in logical 1024 space."""

    def __init__(self):
        self.buf = bytearray(SW * SH * 3)

    # ---- low level spans (supersampled pixel coords) ----
    def _span(self, y, x0, x1, color):
        if y < 0 or y >= SH:
            return
        x0 = max(0, x0)
        x1 = min(SW - 1, x1)
        if x1 < x0:
            return
        off = (y * SW + x0) * 3
        n = x1 - x0 + 1
        self.buf[off:off + n * 3] = bytes(color) * n

    def _span_alpha(self, y, x0, x1, color, alpha):
        if y < 0 or y >= SH:
            return
        x0 = max(0, x0)
        x1 = min(SW - 1, x1)
        if x1 < x0:
            return
        buf = self.buf
        inv = 255 - alpha
        r, g, b = color
        off = (y * SW + x0) * 3
        for _ in range(x0, x1 + 1):
            buf[off] = (r * alpha + buf[off] * inv) // 255
            buf[off + 1] = (g * alpha + buf[off + 1] * inv) // 255
            buf[off + 2] = (b * alpha + buf[off + 2] * inv) // 255
            off += 3

    def _put_span(self, y, x0, x1, color, alpha):
        if alpha is None or alpha >= 255:
            self._span(y, x0, x1, color)
        elif alpha > 0:
            self._span_alpha(y, x0, x1, color, alpha)

    # ---- shapes (logical coords) ----
    def gradient(self, top, bottom):
        for y in range(SH):
            t = y / (SH - 1)
            color = tuple(int(top[i] + (bottom[i] - top[i]) * t)
                          for i in range(3))
            self._span(y, 0, SW - 1, color)

    def rect(self, x0, y0, x1, y1, fill, alpha=None):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self._put_span(y, int(x0 * SS), int(x1 * SS), fill, alpha)

    def ellipse(self, cx, cy, rx, ry, fill, alpha=None,
                outline=None, ow=5):
        if outline is not None:
            self.ellipse(cx, cy, rx, ry, outline)
            rx, ry = rx - ow, ry - ow
            if rx <= 0 or ry <= 0:
                return
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._put_span(y, int(cx - dx), int(cx + dx), fill, alpha)

    def circle(self, cx, cy, r, fill, alpha=None, outline=None, ow=5):
        self.ellipse(cx, cy, r, r, fill, alpha, outline, ow)

    def rrect(self, x0, y0, x1, y1, radius, fill, alpha=None,
              outline=None, ow=5):
        if outline is not None:
            self.rrect(x0, y0, x1, y1, radius, outline)
            x0, y0, x1, y1 = x0 + ow, y0 + ow, x1 - ow, y1 - ow
            radius = max(0, radius - ow)
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
        for yy in range(int(y0 * SS), int(y1 * SS) + 1):
            y = yy / SS
            if y < y0 + r:
                dy = (y0 + r) - y
            elif y > y1 - r:
                dy = y - (y1 - r)
            else:
                dy = 0
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
            self._put_span(yy, int((x0 + inset) * SS),
                           int((x1 - inset) * SS), fill, alpha)

    def poly(self, pts, fill, alpha=None, outline=None, ow=5):
        ys = [p[1] for p in pts]
        y_lo, y_hi = int(min(ys) * SS), int(max(ys) * SS)
        edges = list(zip(pts, pts[1:] + pts[:1]))
        for yy in range(y_lo, y_hi + 1):
            y = yy / SS
            xs = []
            for (ax, ay), (bx, by) in edges:
                if ay == by:
                    continue
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._put_span(yy, int(xs[i] * SS), int(xs[i + 1] * SS),
                               fill, alpha)
        if outline is not None:
            self.line(pts + [pts[0]], outline, ow)

    def line(self, pts, color, width, alpha=None):
        half = width / 2
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            length = math.hypot(dx, dy)
            if length == 0:
                continue
            nx, ny = -dy / length * half, dx / length * half
            self.poly([(ax + nx, ay + ny), (bx + nx, by + ny),
                       (bx - nx, by - ny), (ax - nx, ay - ny)],
                      color, alpha)
            self.circle(ax, ay, half, color, alpha)
        self.circle(pts[-1][0], pts[-1][1], half, color, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, color, width,
            alpha=None):
        steps = max(8, int(abs(end_deg - start_deg) / 4))
        pts = []
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, color, width, alpha)

    def blob(self, cx, cy, r, fill, alpha=None, n=9, seed=1):
        """Irregular puffy blob (flour splotch / cloud / dough)."""
        rng = random.Random(seed)
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            dist = rng.uniform(0, r * 0.55)
            rr = r * rng.uniform(0.35, 0.62)
            self.circle(cx + math.cos(a) * dist,
                        cy + math.sin(a) * dist * 0.8, rr, fill, alpha)

    def star(self, cx, cy, r, fill):
        pts = []
        for i in range(8):
            ang = math.pi / 4 * i - math.pi / 2
            rad = r if i % 2 == 0 else r * 0.32
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        self.poly(pts, fill)


def draw_background(c):
    # arched window, right, with morning sun
    c.rrect(742, 92, 968, 470, 110, (255, 226, 170),
            outline=(176, 106, 59), ow=10)
    c.circle(872, 205, 74, (255, 214, 130), alpha=90)
    c.circle(872, 205, 52, (255, 196, 86))
    c.ellipse(862, 445, 90, 41, (233, 164, 96), alpha=110)
    c.line([(855, 100), (855, 462)], (176, 106, 59), 7)
    c.line([(750, 282), (960, 282)], (176, 106, 59), 7)
    # shelf with jars, left
    c.rrect(52, 300, 268, 322, 8, (150, 88, 48))
    for x, h, col in [(78, 74, (222, 160, 90)), (140, 96, (190, 96, 64)),
                      (205, 64, (120, 168, 140))]:
        c.rrect(x, 300 - h, x + 44, 302, 10, col, outline=INK, ow=4)
        c.rrect(x + 4, 292 - h, x + 40, 306 - h, 6, (120, 72, 40))
    # hanging plant, top-left
    c.line([(120, 0), (120, 84)], INK, 4)
    c.poly([(84, 84), (156, 84), (140, 138), (100, 138)],
           (196, 96, 64), outline=INK, ow=4)
    for a in range(9):
        ang = math.pi * (0.15 + 0.09 * a)
        ex, ey = 120 + math.cos(ang) * 62, 96 - math.sin(ang) * 44
        c.line([(120, 92), (ex, ey)], (74, 140, 92), 6)
        c.ellipse(ex, ey, 16, 10, (96, 172, 108))
    # string lights across the top
    pts = [(x, 16 + 28 * math.sin(x / W * math.pi))
           for x in range(0, W + 1, 32)]
    c.line(pts, (140, 92, 58), 3)
    for x in range(56, W, 96):
        y = 16 + 28 * math.sin(x / W * math.pi)
        c.circle(x, y + 16, 17, (255, 205, 110), alpha=90)
        c.circle(x, y + 16, 9, (255, 214, 130))
    # soft bokeh
    for _ in range(26):
        x, y = random.uniform(0, W), random.uniform(60, 760)
        c.circle(x, y, random.uniform(6, 18), (255, 240, 210), alpha=28)
    # wooden counter
    c.rect(0, 862, W, H, (176, 106, 59))
    c.rect(0, 862, W, 886, (205, 140, 84))
    for y in (922, 972):
        c.line([(0, y), (W, y)], (150, 88, 48), 4)
    for x in range(70, W, 180):
        c.line([(x, 892), (x + 60, 1010)], (160, 96, 54), 3, alpha=120)


def draw_flour_bag(c):
    # tipped-over flour bag spilling on the counter, left
    c.poly([(96, 862), (118, 742), (218, 716), (262, 862)],
           (240, 220, 186), outline=INK, ow=4)
    c.poly([(118, 742), (218, 716), (228, 756), (128, 780)],
           (222, 196, 152), outline=INK, ow=4)
    c.rrect(140, 792, 222, 842, 8, RED)
    # wheat mark on the label
    c.line([(181, 836), (181, 800)], CREAM, 4)
    for dy in (806, 818, 830):
        c.line([(181, dy), (166, dy - 10)], CREAM, 4)
        c.line([(181, dy), (196, dy - 10)], CREAM, 4)
    # spilled flour pile + footprints of the battle
    c.ellipse(282, 865, 86, 27, WHITE)
    c.blob(286, 856, 46, WHITE, seed=7)
    for x, y in [(352, 884), (404, 898), (330, 906)]:
        c.ellipse(x + 17, y + 7, 17, 7, WHITE, alpha=200)
    c.blob(250, 712, 30, WHITE, alpha=170, seed=8)   # flour puff


# Board + loaf are drawn in a local frame, rotated 7 degrees clockwise
# (right side low) so the loaf visibly slides toward the low edge.
_TILT = math.radians(7)
_COS, _SIN = math.cos(_TILT), math.sin(_TILT)


def _rot(x, y):
    dx, dy = x - 380, y - 320
    return (512 + dx * _COS - dy * _SIN,
            235 + dx * _SIN + dy * _COS)


def _rrect_pts(x0, y0, x1, y1, r, seg=6):
    pts = []
    for cx, cy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _ellipse_pts(cx, cy, rx, ry, n=40):
    return [(cx + rx * math.cos(math.tau * i / n),
             cy + ry * math.sin(math.tau * i / n)) for i in range(n)]


def draw_loaf_board(c):
    # wooden board with handle
    board = [_rot(x, y) for x, y in _rrect_pts(70, 300, 640, 340, 18)]
    c.poly(board, (196, 132, 76), outline=INK, ow=6)
    handle = [_rot(x, y) for x, y in _rrect_pts(628, 302, 716, 338, 16)]
    c.poly(handle, (180, 116, 64), outline=INK, ow=6)
    hole = [_rot(x, y) for x, y in _ellipse_pts(688, 320, 12, 10, 24)]
    c.line(hole + [hole[0]], INK, 5)
    for y in (312, 326):
        c.line([_rot(92, y), _rot(618, y)], (168, 104, 58), 3)
    # flour dusting on the board
    for x in (150, 300, 470, 580):
        dust = [_rot(px, py)
                for px, py in _ellipse_pts(x + 45, 303, 45, 11, 24)]
        c.poly(dust, WHITE, alpha=190)

    # the loaf: tall on the left, sagging and sliding to the right
    pts = []
    for i in range(73):
        t = i / 72 * math.tau
        rx = 205 + 20 * math.cos(t)          # fatter toward the slide
        ry = 114 - 20 * math.cos(t)          # lower on the right
        x = 368 + math.cos(t) * rx + 26 * math.sin(t)
        y = 222 + math.sin(t) * ry
        if y > 300:
            y = 300 - (y - 300) * 0.25       # flat-ish base on the board
        pts.append(_rot(x, y))
    c.poly(pts, (216, 138, 61), outline=INK, ow=5)
    # crust shading: golden crown highlights (clipped look via alpha)
    for cx, cy, rx, ry, col, al in [
            (363, 182, 137, 64, (240, 178, 94), 95),
            (346, 166, 84, 38, (250, 205, 130), 85)]:
        hi = [_rot(px, py) for px, py in _ellipse_pts(cx, cy, rx, ry)]
        c.poly(hi, col, alpha=al)
    # scoring slashes, cream and proud
    for cx, cy, ln in [(298, 182, 58), (396, 168, 64), (484, 188, 50)]:
        slash = []
        for i in range(17):
            a = math.radians(205 + 130 * i / 16)
            slash.append(_rot(cx + ln * math.cos(a),
                              cy + 26 * math.sin(a)))
        c.line(slash, (255, 240, 210), 13)
    # flour patches on the crust
    rng = random.Random(3)
    for _ in range(14):
        x, y = rng.uniform(230, 540), rng.uniform(120, 250)
        r = rng.uniform(7, 20)
        patch = [_rot(px, py)
                 for px, py in _ellipse_pts(x, y, r, r * 0.6, 20)]
        c.poly(patch, (255, 250, 238), alpha=150)
    # crumbs escaping off the low edge
    for x, y, r in [(612, 330, 9), (648, 362, 7), (596, 376, 6),
                    (668, 398, 5)]:
        gx, gy = _rot(x, y)
        c.circle(gx, gy, r, (216, 150, 80), outline=INK, ow=3)


def draw_robot(c):
    cx = 512
    # ground shadow
    c.ellipse(cx, 889, 230, 27, (90, 48, 24), alpha=90)

    # arms raised high, elbows out (drawn before body/head)
    for sx, ex, hx, hy in [(cx - 118, cx - 278, cx - 214, 252),
                           (cx + 118, cx + 278, cx + 216, 306)]:
        arm = [(sx, 648), (ex, 548), (hx, hy)]
        c.line(arm, INK, 52)
        c.line(arm, TEAL, 38)
        c.line(arm, (86, 190, 174), 14)
        c.circle(ex, 548, 28, TEAL_D, outline=INK, ow=4)   # elbow joint
        c.circle(hx, hy, 34, CREAM, outline=INK, ow=4)     # mitten hand

    # little legs and shoes on the counter
    for fx in (cx - 84, cx + 84):
        c.rrect(fx - 26, 796, fx + 26, 868, 20, TEAL_D, outline=INK, ow=4)
        c.ellipse(fx + 3, 873, 55, 21, RED, outline=INK, ow=4)
        c.ellipse(fx + 3, 862, 55, 10, (240, 120, 80))

    # round body
    c.ellipse(cx, 717, 168, 139, CREAM, outline=INK, ow=5)
    c.ellipse(cx - 54, 689, 114, 111, (255, 250, 238), alpha=160)

    # apron: cream with red gingham trim, pocket, flour battle scars
    c.poly([(cx - 104, 612), (cx + 104, 612), (cx + 138, 828),
            (cx - 138, 828)], (255, 251, 242), outline=INK, ow=4)
    c.line([(cx - 104, 612), (cx - 138, 828)], RED, 10)
    c.line([(cx + 104, 612), (cx + 138, 828)], RED, 10)
    c.line([(cx - 138, 828), (cx + 138, 828)], RED, 10)
    for gx in range(-96, 97, 32):                       # gingham checks
        c.line([(cx + gx, 640), (cx + gx * 1.25, 800)], RED, 12, alpha=46)
    c.rrect(cx - 118, 596, cx + 118, 632, 16, RED, outline=INK, ow=4)
    c.rrect(cx - 56, 726, cx + 56, 806, 14, CREAM, outline=RED, ow=4)
    # tiny whisk peeking from the pocket
    c.line([(cx + 28, 744), (cx + 56, 682)], (140, 140, 150), 8)
    c.ellipse(cx + 57, 664, 25, 32, (255, 251, 242))
    ring = _ellipse_pts(cx + 57, 664, 25, 32, 36)
    c.line(ring + [ring[0]], (140, 140, 150), 5)
    c.line([(cx + 57, 634), (cx + 57, 694)], (140, 140, 150), 4)
    c.line([(cx + 40, 648), (cx + 74, 648)], (140, 140, 150), 4)
    c.blob(cx - 72, 700, 44, (255, 255, 255), alpha=225, seed=11)
    c.blob(cx + 84, 772, 38, (255, 255, 255), alpha=225, seed=12)
    c.blob(cx + 8, 668, 30, (255, 255, 255), alpha=200, seed=13)
    c.circle(cx, 614, 13, GOLD, outline=INK, ow=3)      # apron button

    # head: big, round, earnest
    c.rrect(cx - 196, 318, cx + 196, 624, 150, CREAM, outline=INK, ow=5)
    c.ellipse(cx - 78, 429, 118, 111, (255, 252, 244), alpha=170)
    # ear caps
    for ex in (cx - 196, cx + 196):
        c.circle(ex, 486, 42, TEAL, outline=INK, ow=4)
        c.circle(ex, 486, 20, GOLD, outline=INK, ow=3)
    # squashed, flour-dusted chef hat, tilted with pride
    c.blob(cx - 118, 328, 68, (255, 255, 255), seed=21)
    c.blob(cx - 34, 310, 64, (255, 255, 255), seed=22)
    c.blob(cx + 44, 326, 54, (255, 255, 255), seed=23)
    c.rrect(cx - 172, 344, cx + 92, 396, 20, (255, 255, 255),
            outline=INK, ow=4)
    c.line([(cx - 160, 384), (cx + 80, 384)], (228, 210, 190), 6)

    # face screen
    c.rrect(cx - 146, 392, cx + 146, 592, 104, (35, 64, 74),
            outline=INK, ow=5)
    c.ellipse(cx - 58, 456, 88, 64, (70, 110, 118), alpha=120)

    # ONE glowing eye, squinting with pride (happy arc) + glow
    c.arc(cx, 490, 86, 70, 195, 345, (120, 84, 40), 38)
    c.arc(cx, 490, 86, 70, 195, 345, (190, 128, 52), 29)
    c.arc(cx, 490, 86, 70, 195, 345, (255, 205, 96), 21)
    c.circle(cx + 58, 452, 10, (255, 246, 214))   # eye sparkle
    # proud little smirk
    c.arc(cx + 9, 545, 43, 33, 15, 130, (255, 205, 96), 11)
    # rosy cheeks
    c.ellipse(cx - 104, 532, 28, 20, (255, 138, 128), alpha=190)
    c.ellipse(cx + 106, 532, 28, 20, (255, 138, 128), alpha=190)

    # flour all over the face and head: it lost the fight, won the loaf
    c.blob(cx + 128, 386, 52, (255, 255, 255), alpha=235, seed=31)
    c.blob(cx - 158, 452, 40, (255, 255, 255), alpha=220, seed=32)
    c.blob(cx + 96, 574, 34, (255, 255, 255), alpha=215, seed=33)
    c.blob(cx - 60, 352, 30, (255, 255, 255), alpha=200, seed=34)
    for _ in range(40):                                  # airborne flour
        x = random.uniform(cx - 330, cx + 330)
        y = random.uniform(180, 720)
        c.circle(x, y, random.uniform(2.5, 7), WHITE, alpha=190)


def downsample(buf):
    """2x2 box downsample of the supersampled RGB buffer."""
    out = bytearray(W * H * 3)
    row_bytes = SW * 3
    for y in range(H):
        r0 = buf[(2 * y) * row_bytes:(2 * y + 1) * row_bytes]
        r1 = buf[(2 * y + 1) * row_bytes:(2 * y + 2) * row_bytes]
        row = bytearray(W * 3)
        for ch in range(3):
            a = r0[ch::6]
            b = r0[ch + 3::6]
            d = r1[ch::6]
            e = r1[ch + 3::6]
            row[ch::3] = bytes((p + q + s + t) >> 2
                                for p, q, s, t in zip(a, b, d, e))
        out[y * W * 3:(y + 1) * W * 3] = row
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)                       # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    c = Canvas()
    c.gradient((250, 222, 178), (242, 178, 120))
    draw_background(c)
    draw_flour_bag(c)
    draw_robot(c)
    draw_loaf_board(c)      # hoisted overhead, hands grip its underside
    # triumph sparkles around the loaf
    for x, y, r in [(196, 150, 26), (836, 128, 30), (760, 268, 20),
                    (252, 300, 18), (884, 330, 16), (140, 420, 15)]:
        c.star(x, y, r, GOLD)
        c.circle(x, y, r * 0.22, (255, 240, 200))

    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", downsample(c.buf))


if __name__ == "__main__":
    main()
