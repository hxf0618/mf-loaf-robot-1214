# Revision: after viewing the render, removed the saucer-like shadow
# under the loaf and lifted the string lights clear of the bread.
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Drawn entirely with PIL shapes at 3x supersampling, then downscaled to
1024x1024 for smooth, warm, storybook edges.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 3                      # supersample factor
W = H = 1024
random.seed(14)

INK = (91, 58, 41)         # warm brown outline
CREAM = (255, 244, 224)
TEAL = (42, 157, 143)
TEAL_D = (27, 110, 102)
RED = (228, 87, 46)
GOLD = (244, 183, 79)


def sc(box):
    return [v * S for v in box]


def ellipse(d, box, **kw):
    d.ellipse(sc(box), **kw)


def rrect(d, box, radius, **kw):
    d.rounded_rectangle(sc(box), radius=radius * S, **kw)


def line(d, pts, fill, width):
    d.line([(x * S, y * S) for x, y in pts], fill=fill,
           width=int(width * S), joint="curve")


def poly(d, pts, **kw):
    d.polygon([(x * S, y * S) for x, y in pts], **kw)


def circle(d, cx, cy, r, **kw):
    ellipse(d, [cx - r, cy - r, cx + r, cy + r], **kw)


def blob(d, cx, cy, r, fill, n=9, seed=1):
    """Irregular puffy blob (flour splotch / cloud / dough)."""
    rng = random.Random(seed)
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        dist = rng.uniform(0, r * 0.55)
        rr = r * rng.uniform(0.35, 0.62)
        circle(d, cx + math.cos(a) * dist, cy + math.sin(a) * dist * 0.8,
               rr, fill=fill)


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    poly(d, pts, fill=fill)


def gradient(top, bottom):
    small = Image.new("RGB", (1, 256))
    for y in range(256):
        t = y / 255
        small.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t)
                                      for i in range(3)))
    return small.resize((W * S, H * S))


def draw_background(img):
    d = ImageDraw.Draw(img, "RGBA")
    # arched window, right, with morning sun
    rrect(d, [742, 92, 968, 470], 110, fill=(255, 226, 170),
          outline=(176, 106, 59), width=int(10 * S))
    circle(d, 872, 205, 52, fill=(255, 196, 86))
    circle(d, 872, 205, 74, fill=(255, 196, 86, 60))
    ellipse(d, [772, 404, 952, 486], fill=(233, 164, 96, 110))
    line(d, [(855, 100), (855, 462)], (176, 106, 59), 7)
    line(d, [(750, 282), (960, 282)], (176, 106, 59), 7)
    # shelf with jars, left
    rrect(d, [52, 300, 268, 322], 8, fill=(150, 88, 48))
    for x, h, col in [(78, 74, (222, 160, 90)), (140, 96, (190, 96, 64)),
                      (205, 64, (120, 168, 140))]:
        rrect(d, [x, 300 - h, x + 44, 302], 10, fill=col,
              outline=INK, width=int(4 * S))
        rrect(d, [x + 4, 292 - h, x + 40, 306 - h], 6, fill=(120, 72, 40))
    # hanging plant, top-left
    line(d, [(120, 0), (120, 84)], INK, 4)
    poly(d, [(84, 84), (156, 84), (140, 138), (100, 138)],
         fill=(196, 96, 64), outline=INK)
    for a in range(9):
        ang = math.pi * (0.15 + 0.09 * a)
        ex, ey = 120 + math.cos(ang) * 62, 96 - math.sin(ang) * 44
        line(d, [(120, 92), (ex, ey)], (74, 140, 92), 6)
        ellipse(d, [ex - 16, ey - 10, ex + 16, ey + 10], fill=(96, 172, 108))
    # string lights across the top
    pts = [(x, 16 + 28 * math.sin(x / W * math.pi)) for x in range(0, W + 1, 32)]
    line(d, pts, (140, 92, 58), 3)
    for i, x in enumerate(range(56, W, 96)):
        y = 16 + 28 * math.sin(x / W * math.pi)
        circle(d, x, y + 16, 17, fill=(255, 205, 110, 90))
        circle(d, x, y + 16, 9, fill=(255, 214, 130))
    # soft bokeh
    for _ in range(26):
        x, y = random.uniform(0, W), random.uniform(60, 760)
        r = random.uniform(6, 18)
        circle(d, x, y, r, fill=(255, 240, 210, 28))
    # wooden counter
    d.rectangle(sc([0, 862, W, H]), fill=(176, 106, 59))
    d.rectangle(sc([0, 862, W, 886]), fill=(205, 140, 84))
    for y in (922, 972):
        line(d, [(0, y), (W, y)], (150, 88, 48), 4)
    for x in range(70, W, 180):
        line(d, [(x, 892), (x + 60, 1010)], (160, 96, 54, 120), 3)
    return d


def draw_flour_bag(d):
    # tipped-over flour bag spilling on the counter, left
    poly(d, [(96, 862), (118, 742), (218, 716), (262, 862)],
         fill=(240, 220, 186), outline=INK)
    poly(d, [(118, 742), (218, 716), (228, 756), (128, 780)],
         fill=(222, 196, 152), outline=INK)
    rrect(d, [140, 792, 222, 842], 8, fill=(228, 87, 46))
    # wheat mark on the label
    line(d, [(181, 836), (181, 800)], CREAM, 4)
    for dy in (806, 818, 830):
        line(d, [(181, dy), (166, dy - 10)], CREAM, 4)
        line(d, [(181, dy), (196, dy - 10)], CREAM, 4)
    # spilled flour pile + footprints of the battle
    ellipse(d, [196, 838, 368, 892], fill=(255, 252, 244))
    blob(d, 286, 856, 46, (255, 252, 244), seed=7)
    for x, y in [(352, 884), (404, 898), (330, 906)]:
        ellipse(d, [x, y, x + 34, y + 14], fill=(255, 252, 244, 200))
    blob(d, 250, 712, 30, (255, 252, 244, 170), seed=8)   # flour puff


def draw_loaf_board():
    """Board + lopsided loaf on its own layer, tilted so the loaf slides."""
    layer = Image.new("RGBA", (760 * S, 420 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")

    def L(box):
        return [v * S for v in box]

    # wooden board with handle
    d.rounded_rectangle(L([70, 300, 640, 340]), radius=18 * S,
                        fill=(196, 132, 76), outline=INK, width=int(6 * S))
    d.rounded_rectangle(L([628, 302, 716, 338]), radius=16 * S,
                        fill=(180, 116, 64), outline=INK, width=int(6 * S))
    d.ellipse(L([676, 310, 700, 330]), outline=INK, width=int(5 * S))
    for y in (312, 326):
        d.line([(92 * S, y * S), (618 * S, y * S)],
               fill=(168, 104, 58), width=int(3 * S))
    # flour dusting on the board
    for x in (150, 300, 470, 580):
        d.ellipse(L([x, 292, x + 90, 314]), fill=(255, 252, 244, 190))

    # the loaf: tall on the left, sagging and sliding to the right
    pts = []
    for i in range(73):
        t = i / 72 * math.tau
        rx = 215 + 34 * math.cos(t)          # fatter toward the slide
        ry = 108 - 34 * math.cos(t)          # lower on the right
        x = 368 + math.cos(t) * rx + 26 * math.sin(t)
        y = 222 + math.sin(t) * ry
        if y > 300:
            y = 300 - (y - 300) * 0.25       # flat-ish base on the board
        pts.append((x * S, y * S))
    d.polygon(pts, fill=(216, 138, 61), outline=INK)
    # crust shading: darker base, golden crown
    d.ellipse(L([226, 118, 500, 246]), fill=(240, 178, 94, 95))
    d.ellipse(L([262, 128, 430, 204]), fill=(250, 205, 130, 85))
    # scoring slashes, cream and proud
    for cx, cy, ln in [(292, 150, 74), (392, 138, 84), (486, 160, 66)]:
        d.arc(L([cx - ln, cy - 30, cx + ln, cy + 44]), 200, 335,
              fill=(255, 240, 210), width=int(13 * S))
    # flour patches on the crust
    rng = random.Random(3)
    for _ in range(14):
        x, y = rng.uniform(230, 540), rng.uniform(120, 250)
        r = rng.uniform(7, 20)
        d.ellipse(L([x - r, y - r * 0.6, x + r, y + r * 0.6]),
                  fill=(255, 250, 238, 150))
    # crumbs escaping off the low edge
    for x, y, r in [(612, 330, 9), (648, 362, 7), (596, 376, 6),
                    (668, 398, 5)]:
        d.ellipse(L([x - r, y - r, x + r, y + r]), fill=(216, 150, 80),
                  outline=INK, width=int(3 * S))
    return layer.rotate(-7, resample=Image.BICUBIC, center=(380 * S, 320 * S))


def draw_robot(img):
    d = ImageDraw.Draw(img, "RGBA")
    cx = 512
    # ground shadow
    ellipse(d, [cx - 230, 862, cx + 230, 916], fill=(90, 48, 24, 90))

    # arms raised high, elbows out (drawn before body/head)
    for sx, ex, hx, hy in [(cx - 118, cx - 278, cx - 214, 252),
                           (cx + 118, cx + 278, cx + 216, 306)]:
        line(d, [(sx, 648), (ex, 548), (hx, hy)], INK, 52)
        line(d, [(sx, 648), (ex, 548), (hx, hy)], TEAL, 38)
        line(d, [(sx, 648), (ex, 548), (hx, hy)], (86, 190, 174), 14)
        circle(d, ex, 548, 28, fill=TEAL_D, outline=INK)      # elbow joint
        circle(d, hx, hy, 34, fill=CREAM, outline=INK)        # mitten hand

    # little legs and shoes on the counter
    for fx in (cx - 84, cx + 84):
        rrect(d, [fx - 26, 796, fx + 26, 868], 20, fill=TEAL_D, outline=INK)
        ellipse(d, [fx - 52, 852, fx + 58, 894], fill=RED, outline=INK)
        ellipse(d, [fx - 52, 852, fx + 58, 872], fill=(240, 120, 80))

    # round body
    ellipse(d, [cx - 168, 578, cx + 168, 856], fill=CREAM, outline=INK)
    ellipse(d, [cx - 168, 578, cx + 60, 800], fill=(255, 250, 238, 160))

    # apron: cream with red gingham trim, pocket, flour battle scars
    poly(d, [(cx - 104, 612), (cx + 104, 612), (cx + 138, 828),
             (cx - 138, 828)], fill=(255, 251, 242), outline=INK)
    line(d, [(cx - 104, 612), (cx - 138, 828)], RED, 10)
    line(d, [(cx + 104, 612), (cx + 138, 828)], RED, 10)
    line(d, [(cx - 138, 828), (cx + 138, 828)], RED, 10)
    for gx in range(-96, 97, 32):                       # gingham checks
        line(d, [(cx + gx, 640), (cx + gx * 1.25, 800)],
             (228, 87, 46, 46), 12)
    rrect(d, [cx - 118, 596, cx + 118, 632], 16, fill=RED, outline=INK)
    rrect(d, [cx - 56, 726, cx + 56, 806], 14, fill=(255, 244, 224),
          outline=RED)
    # tiny whisk peeking from the pocket
    line(d, [(cx + 28, 744), (cx + 56, 682)], (140, 140, 150), 8)
    ellipse(d, [cx + 32, 632, cx + 82, 696], outline=(140, 140, 150),
            width=int(5 * S))
    line(d, [(cx + 57, 634), (cx + 57, 694)], (140, 140, 150), 4)
    line(d, [(cx + 40, 648), (cx + 74, 648)], (140, 140, 150), 4)
    blob(d, cx - 72, 700, 44, (255, 255, 255, 225), seed=11)
    blob(d, cx + 84, 772, 38, (255, 255, 255, 225), seed=12)
    blob(d, cx + 8, 668, 30, (255, 255, 255, 200), seed=13)
    circle(d, cx, 614, 13, fill=GOLD, outline=INK)      # apron button

    # head: big, round, earnest
    rrect(d, [cx - 196, 318, cx + 196, 624], 150, fill=CREAM, outline=INK)
    ellipse(d, [cx - 196, 318, cx + 40, 540], fill=(255, 252, 244, 170))
    # ear caps
    for ex in (cx - 196, cx + 196):
        circle(d, ex, 486, 42, fill=TEAL, outline=INK)
        circle(d, ex, 486, 20, fill=GOLD, outline=INK)
    # squashed, flour-dusted chef hat, tilted with pride
    blob(d, cx - 108, 330, 74, (255, 255, 255), seed=21)
    blob(d, cx - 30, 312, 62, (255, 255, 255), seed=22)
    rrect(d, [cx - 172, 344, cx + 2, 396], 20, fill=(255, 255, 255),
          outline=INK)
    line(d, [(cx - 160, 384), (cx - 8, 384)], (228, 210, 190), 6)

    # face screen
    rrect(d, [cx - 146, 392, cx + 146, 592], 104, fill=(35, 64, 74),
          outline=INK)
    ellipse(d, [cx - 146, 392, cx + 30, 520], fill=(70, 110, 118, 120))

    # ONE glowing eye, squinting with pride (happy arc) + glow
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.arc(sc([cx - 86, 420, cx + 86, 560]), 195, 345,
           fill=(255, 190, 80, 255), width=int(30 * S))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(16 * S)))
    d = ImageDraw.Draw(img, "RGBA")
    d.arc(sc([cx - 86, 420, cx + 86, 560]), 195, 345,
          fill=(255, 205, 96), width=int(21 * S))
    circle(d, cx + 58, 452, 10, fill=(255, 246, 214))   # eye sparkle
    # proud little smirk
    d.arc(sc([cx - 34, 512, cx + 52, 578]), 15, 130,
          fill=(255, 205, 96), width=int(11 * S))
    # rosy cheeks
    ellipse(d, [cx - 132, 512, cx - 76, 552], fill=(255, 138, 128, 190))
    ellipse(d, [cx + 78, 512, cx + 134, 552], fill=(255, 138, 128, 190))

    # flour all over the face and head: it lost the fight, won the loaf
    blob(d, cx + 128, 386, 52, (255, 255, 255, 235), seed=31)
    blob(d, cx - 158, 452, 40, (255, 255, 255, 220), seed=32)
    blob(d, cx + 96, 574, 34, (255, 255, 255, 215), seed=33)
    blob(d, cx - 60, 352, 30, (255, 255, 255, 200), seed=34)
    for _ in range(40):                                  # airborne flour
        x = random.uniform(cx - 330, cx + 330)
        y = random.uniform(180, 720)
        r = random.uniform(2.5, 7)
        circle(d, x, y, r, fill=(255, 252, 244, 190))
    return d


def main():
    img = gradient((250, 222, 178), (242, 178, 120)).convert("RGBA")
    d = draw_background(img)
    draw_flour_bag(d)
    draw_robot(img)
    # board + loaf hoisted overhead (hands grip its underside)
    board = draw_loaf_board()
    img.alpha_composite(board, (int((512 - 380) * S), int((235 - 320) * S)))
    d = ImageDraw.Draw(img, "RGBA")
    # triumph sparkles around the loaf
    for x, y, r in [(196, 150, 26), (836, 128, 30), (760, 268, 20),
                    (252, 300, 18), (884, 330, 16), (140, 420, 15)]:
        star(d, x, y, r, GOLD)
        circle(d, x, y, r * 0.22, fill=(255, 240, 200))
    # warm vignette
    vig = Image.new("L", (W * S, H * S), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse(sc([-180, -140, W + 180, H + 180]), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120 * S))
    dark = Image.new("RGBA", img.size, (94, 48, 22, 110))
    img.paste(dark, (0, 0), Image.eval(vig, lambda v: 255 - v))

    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    os.makedirs("/output", exist_ok=True)
    out.save("/output/entry.png", optimize=True)


if __name__ == "__main__":
    main()
