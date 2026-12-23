"""The Cat Clearly Did Not Knock Over That Mug.

Draws one original square 1024x1024 picture programmatically with PIL
(deterministic, no network, no external assets) and writes it to
/output/entry.png in the judging sandbox, or ./preview.png locally.
Rendered at 2x and downscaled for smooth edges.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

S = 2
W = H = 1024 * S


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(coords):
    return [(sc(x), sc(y)) for x, y in coords]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_room(img):
    d = ImageDraw.Draw(img, "RGBA")
    # warm wall gradient
    for y in range(H):
        d.line([(0, y), (W, y)],
               fill=lerp((250, 232, 205), (238, 205, 168), y / H))
    # subtle wallpaper dots
    for gx in range(48, 1024, 96):
        for gy in range(48, 700, 96):
            d.ellipse(box(gx - 5, gy - 5, gx + 5, gy + 5),
                      fill=(226, 192, 150, 120))
    # window with morning light, left
    d.rounded_rectangle(box(70, 84, 330, 430), radius=sc(18),
                        fill=(255, 250, 238), outline=(168, 124, 84), width=sc(10))
    d.rectangle(box(90, 104, 310, 410), fill=(186, 226, 248))
    d.ellipse(box(222, 128, 292, 198), fill=(255, 224, 110))
    for cx, cy, r in [(150, 180, 34), (196, 168, 42), (150, 330, 30),
                       (205, 342, 38)]:
        d.ellipse(box(cx - r, cy - r // 2, cx + r, cy + r // 2),
                  fill=(255, 255, 255, 220))
    d.line(pts([(200, 104), (200, 410)]), fill=(255, 250, 238), width=sc(12))
    d.line(pts([(90, 258), (310, 258)]), fill=(255, 250, 238), width=sc(12))
    # curtains
    for x0, flip in [(70, 1), (330, -1)]:
        wave = [(x0 + flip * (26 + 14 * math.sin(y / 46)), y)
                for y in range(84, 446, 14)]
        d.polygon(pts([(x0, 84)] + wave + [(x0, 446)]), fill=(214, 110, 96))
        d.line(pts(wave), fill=(178, 82, 70), width=sc(5))
    # crooked picture frame (also "not the cat's fault"), right wall
    frame = Image.new("RGBA", (sc(240), sc(300)), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    fd.rounded_rectangle([0, 0, sc(236), sc(296)], radius=sc(10),
                         fill=(120, 84, 52))
    fd.rectangle(box(18, 18, 218, 278), fill=(250, 244, 226))
    # portrait of a very dignified fish
    fd.ellipse(box(48, 118, 176, 196), fill=(110, 178, 220))
    fd.polygon(pts([(170, 122), (208, 96), (208, 218), (170, 192)]),
               fill=(84, 150, 196))
    fd.ellipse(box(74, 140, 92, 158), fill=(30, 44, 60))
    fd.arc(box(52, 146, 96, 186), 300, 60, fill=(30, 44, 60), width=sc(5))
    for bx, by, r in [(70, 92, 10), (104, 72, 13), (146, 88, 9)]:
        fd.ellipse(box(bx - r, by - r, bx + r, by + r),
                   outline=(150, 196, 228), width=sc(4))
    frame = frame.rotate(-7, expand=True, resample=Image.BICUBIC)
    img.paste(frame, (sc(716), sc(96)), frame)
    d = ImageDraw.Draw(img, "RGBA")
    # wall clock stopped at coffee o'clock
    d.ellipse(box(470, 104, 590, 224), fill=(255, 252, 244),
              outline=(120, 84, 52), width=sc(9))
    for i in range(12):
        a = math.radians(i * 30)
        x0, y0 = 530 + 44 * math.cos(a), 164 + 44 * math.sin(a)
        x1, y1 = 530 + 52 * math.cos(a), 164 + 52 * math.sin(a)
        d.line(pts([(x0, y0), (x1, y1)]), fill=(120, 84, 52), width=sc(5))
    d.line(pts([(530, 164), (530, 126)]), fill=(60, 44, 32), width=sc(8))
    d.line(pts([(530, 164), (566, 182)]), fill=(60, 44, 32), width=sc(8))
    d.ellipse(box(522, 156, 538, 172), fill=(214, 110, 96))
    # hanging plant, one leaf suspiciously on the floor later
    d.line(pts([(650, 0), (650, 92)]), fill=(140, 104, 70), width=sc(5))
    d.polygon(pts([(606, 92), (694, 92), (678, 158), (622, 158)]),
              fill=(196, 116, 84), outline=(150, 82, 56))
    for a_deg, ln in [(-150, 74), (-115, 92), (-80, 100), (-45, 92),
                      (-15, 74)]:
        a = math.radians(a_deg)
        ex, ey = 650 + ln * math.cos(a), 100 + ln * math.sin(a) * 0.72
        d.line(pts([(650, 100), (ex, ey)]), fill=(84, 150, 88), width=sc(7))
        d.ellipse(box(ex - 20, ey - 13, ex + 20, ey + 13), fill=(104, 178, 104),
                  outline=(70, 132, 76), width=sc(3))


def draw_table(img):
    d = ImageDraw.Draw(img, "RGBA")
    # tabletop with wood grain
    d.polygon(pts([(0, 700), (1024, 700), (1024, 1024), (0, 1024)]),
              fill=(172, 118, 74))
    for i, y in enumerate(range(724, 1024, 44)):
        d.line(pts([(0, y), (1024, y + (10 if i % 2 else -6))]),
               fill=(146, 96, 56), width=sc(5))
    for gx, gy in [(140, 800), (520, 900), (880, 780), (300, 960)]:
        d.arc(box(gx - 46, gy - 14, gx + 46, gy + 14), 0, 180,
              fill=(146, 96, 56), width=sc(4))
    d.rectangle(box(0, 688, 1024, 712), fill=(196, 140, 92))
    d.line(pts([(0, 700), (1024, 700)]), fill=(220, 168, 116), width=sc(5))
    # tablecloth runner under the scene
    d.polygon(pts([(150, 1024), (330, 706), (800, 706), (940, 1024)]),
              fill=(250, 244, 230))
    d.polygon(pts([(196, 1024), (356, 706), (398, 706), (262, 1024)]),
              fill=(232, 150, 138))
    d.polygon(pts([(700, 706), (742, 706), (868, 1024), (802, 1024)]),
              fill=(232, 150, 138))
    # placemat the mug used to sit on (now empty, incriminating)
    d.ellipse(box(596, 716, 816, 792), fill=(214, 226, 238),
              outline=(160, 182, 206), width=sc(5))
    d.ellipse(box(640, 730, 730, 776), outline=(170, 140, 110), width=sc(6))
    # scattered breakfast props: toast plate + jam jar, far left
    d.ellipse(box(52, 812, 262, 896), fill=(255, 252, 246),
              outline=(200, 188, 172), width=sc(5))
    d.rounded_rectangle(box(96, 782, 196, 866), radius=sc(26),
                        fill=(244, 196, 124), outline=(196, 140, 72), width=sc(7))
    d.ellipse(box(122, 806, 172, 842), fill=(255, 226, 120))
    d.rounded_rectangle(box(216, 760, 282, 850), radius=sc(14),
                        fill=(214, 70, 80), outline=(160, 44, 56), width=sc(5))
    d.rectangle(box(210, 740, 288, 766), fill=(255, 244, 220),
                outline=(190, 160, 120), width=sc(4))
    d.ellipse(box(234, 788, 264, 824), fill=(255, 150, 150, 160))
    # newspaper corner, bottom right
    d.polygon(pts([(806, 1024), (880, 884), (1024, 920), (1024, 1024)]),
              fill=(246, 242, 234), outline=(196, 188, 172))
    for i in range(4):
        y = 946 + i * 20
        d.line(pts([(900 - i * 8, y), (1006, y + 12)]),
               fill=(170, 164, 152), width=sc(6))


def draw_spill_and_mug(d):
    coffee = (92, 52, 30)
    coffee_light = (140, 88, 48)
    # big glossy puddle spreading from the mug mouth toward viewer
    for bx, by, brx, bry in [(800, 848, 150, 62), (716, 832, 76, 44),
                             (902, 856, 74, 46), (812, 892, 110, 40)]:
        d.ellipse(box(bx - brx, by - bry, bx + brx, by + bry), fill=coffee)
    d.ellipse(box(720, 800, 896, 876), fill=coffee_light)
    d.ellipse(box(756, 812, 856, 856), fill=coffee)
    d.arc(box(700, 792, 900, 886), 200, 320, fill=(255, 226, 190), width=sc(7))
    # splash droplets + one dramatic drip off the table edge
    for dx, dy, r in [(640, 846, 13), (962, 820, 11), (918, 928, 14),
                      (760, 946, 10), (620, 902, 9)]:
        d.ellipse(box(dx - r, dy - r * 0.7, dx + r, dy + r * 0.7), fill=coffee)
    d.polygon(pts([(884, 884), (908, 884), (900, 972), (892, 972)]), fill=coffee)
    d.ellipse(box(884, 962, 910, 1000), fill=coffee)
    d.ellipse(box(890, 968, 900, 984), fill=coffee_light)
    # coffee paw prints walking away from the scene (toward the cat)
    def paw_print(cx, cy, scale, alpha=255):
        col = coffee + (alpha,) if alpha < 255 else coffee
        d.ellipse(box(cx - 16 * scale, cy - 10 * scale,
                      cx + 16 * scale, cy + 14 * scale), fill=col)
        for tx, ty in [(-22, -16), (-8, -24), (8, -24), (22, -16)]:
            d.ellipse(box(cx + tx * scale - 7 * scale, cy + ty * scale - 9 * scale,
                          cx + tx * scale + 7 * scale, cy + ty * scale + 9 * scale),
                      fill=col)
    paw_print(612, 884, 0.9)
    paw_print(548, 922, 0.95)
    paw_print(470, 896, 1.0)

    # tipped mug on its side, mouth facing the puddle (right)
    # body as a rotated rounded shape drawn via polygon + ellipses
    mug = (238, 116, 96)
    mug_dark = (196, 84, 68)
    # handle sticking up
    d.arc(box(668, 700, 756, 792), 180, 360, fill=mug_dark, width=sc(20))
    # body
    d.polygon(pts([(640, 742), (806, 726), (818, 830), (652, 850)]), fill=mug)
    d.polygon(pts([(640, 742), (806, 726), (810, 766), (646, 782)]),
              fill=(250, 150, 124))
    # base (left end)
    d.ellipse(box(618, 736, 672, 856), fill=mug_dark)
    d.ellipse(box(630, 756, 660, 836), fill=(214, 100, 82))
    # mouth (right end) with coffee still inside
    d.ellipse(box(778, 720, 844, 838), fill=(255, 250, 240),
              outline=mug_dark, width=sc(6))
    d.ellipse(box(792, 738, 832, 820), fill=coffee)
    d.ellipse(box(800, 756, 820, 792), fill=coffee_light)
    # fish logo on the mug side
    d.ellipse(box(692, 776, 756, 816), fill=(255, 244, 220))
    d.polygon(pts([(750, 782), (776, 768), (776, 824), (750, 810)]),
              fill=(255, 244, 220))
    d.ellipse(box(704, 790, 716, 802), fill=mug_dark)
    # last drip leaving the lip
    d.ellipse(box(826, 824, 846, 858), fill=coffee)
    # motion swirls: it "just happened"
    for (x0, y0, x1, y1, a0, a1) in [(610, 680, 880, 900, 205, 255),
                                      (640, 660, 910, 920, 285, 330)]:
        d.arc(box(x0, y0, x1, y1), a0, a1, fill=(150, 120, 96, 170), width=sc(7))


def draw_cat(img):
    d = ImageDraw.Draw(img, "RGBA")
    fur = (246, 168, 88)       # orange tabby
    fur_dark = (208, 124, 52)
    cream = (255, 242, 224)
    ink = (58, 40, 30)

    # soft shadow under cat
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(box(196, 856, 640, 980), fill=(60, 34, 16, 90))
    img.paste(Image.alpha_composite(
        img.convert("RGBA"),
        shadow.filter(ImageFilter.GaussianBlur(sc(26)))).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    cx = 420  # cat centre x
    # tail curled neatly around the LEFT side, away from the crime scene
    tail = [(292, 900), (196, 918), (140, 872), (152, 800), (206, 778)]
    d.line(pts(tail), fill=fur_dark, width=sc(52), joint="curve")
    d.line(pts(tail), fill=fur, width=sc(40), joint="curve")
    for tx, ty in [(176, 902), (150, 850), (176, 800)]:
        d.line(pts([(tx - 14, ty - 14), (tx + 16, ty + 12)]),
               fill=fur_dark, width=sc(11))
    d.ellipse(box(180, 750, 236, 802), fill=cream, outline=fur_dark, width=sc(4))

    # sitting body: pear shape
    d.ellipse(box(cx - 168, 540, cx + 168, 936), fill=fur,
              outline=fur_dark, width=sc(6))
    # haunches
    d.ellipse(box(cx - 196, 756, cx - 40, 936), fill=fur, outline=fur_dark,
              width=sc(5))
    d.ellipse(box(cx + 40, 756, cx + 196, 936), fill=fur, outline=fur_dark,
              width=sc(5))
    # cream belly
    d.ellipse(box(cx - 92, 640, cx + 92, 924), fill=cream)
    # tabby stripes on flanks
    for sx, sy, flip in [(cx - 150, 640, 1), (cx - 158, 716, 1),
                         (cx + 150, 640, -1), (cx + 158, 716, -1)]:
        d.arc(box(sx - 34, sy - 26, sx + 34, sy + 40),
              300 if flip > 0 else 160, 60 if flip > 0 else 240,
              fill=fur_dark, width=sc(11))
    # front legs straight down, paws together = maximum innocence
    for lx in (cx - 58, cx + 58):
        d.rounded_rectangle(box(lx - 34, 724, lx + 34, 918), radius=sc(32),
                            fill=fur, outline=fur_dark, width=sc(5))
        d.ellipse(box(lx - 44, 884, lx + 44, 942), fill=cream,
                  outline=fur_dark, width=sc(5))
        for tx in (lx - 16, lx + 16):
            d.line(pts([(tx, 902), (tx, 928)]), fill=fur_dark, width=sc(5))
    # ONE paw has a coffee stain on it (the evidence)
    d.ellipse(box(cx + 26, 900, cx + 96, 940), fill=(120, 72, 40, 200))
    d.ellipse(box(cx + 44, 908, cx + 78, 930), fill=(92, 52, 30, 220))

    # head
    hy = 452
    # ears
    for ex, flip in [(cx - 118, -1), (cx + 118, 1)]:
        d.polygon(pts([(ex - 58, hy - 74), (ex + flip * 10, hy - 208),
                       (ex + 62, hy - 58)]), fill=fur, outline=fur_dark)
        d.polygon(pts([(ex - 30, hy - 88), (ex + flip * 6, hy - 168),
                       (ex + 34, hy - 76)]), fill=(250, 190, 172))
        # ear tuft
        d.line(pts([(ex + flip * 10, hy - 208), (ex + flip * 26, hy - 238)]),
               fill=fur_dark, width=sc(7))
    d.ellipse(box(cx - 162, hy - 140, cx + 162, hy + 152), fill=fur,
              outline=fur_dark, width=sc(6))
    # forehead tabby M stripes
    for dx in (-52, 0, 52):
        d.line(pts([(cx + dx, hy - 138), (cx + dx, hy - 92)]),
               fill=fur_dark, width=sc(11))
    # cream muzzle + chin
    d.ellipse(box(cx - 104, hy + 34, cx + 104, hy + 152), fill=cream)
    # HUGE innocent eyes looking up-and-away (toward the ceiling, whistling)
    for ex in (cx - 78, cx + 78):
        d.ellipse(box(ex - 44, hy - 66, ex + 44, hy + 40), fill=(255, 255, 255),
                  outline=ink, width=sc(5))
        # iris pushed up-left: "I see nothing, I was looking at the ceiling"
        d.ellipse(box(ex - 40, hy - 64, ex + 16, hy - 8), fill=(86, 168, 96))
        d.ellipse(box(ex - 30, hy - 58, ex + 4, hy - 16), fill=ink)
        d.ellipse(box(ex - 26, hy - 56, ex - 10, hy - 40), fill=(255, 255, 255))
        d.ellipse(box(ex - 6, hy - 30, ex + 4, hy - 20), fill=(255, 255, 255))
        # raised innocent brows
        d.arc(box(ex - 48, hy - 108, ex + 48, hy - 62), 205, 335,
              fill=fur_dark, width=sc(9))
    # tiny nose + polite closed smile (whistle-ready)
    d.polygon(pts([(cx - 17, hy + 58), (cx + 17, hy + 58), (cx, hy + 78)]),
              fill=(240, 130, 140), outline=(200, 96, 108))
    d.arc(box(cx - 44, hy + 66, cx, hy + 106), 20, 150, fill=ink, width=sc(7))
    d.arc(box(cx, hy + 66, cx + 44, hy + 106), 30, 160, fill=ink, width=sc(7))
    # blush of pure innocence
    for bx in (cx - 128, cx + 128):
        d.ellipse(box(bx - 32, hy + 52, bx + 32, hy + 88),
                  fill=(250, 166, 146, 150))
    # whiskers, perfectly still
    for side in (-1, 1):
        for i, dy in enumerate((-8, 12, 32)):
            x0 = cx + side * 92
            x1 = cx + side * (196 + (10 if i == 1 else 0))
            d.line(pts([(x0, hy + 66 + dy), (x1, hy + 52 + dy * 2)]),
                   fill=(255, 252, 246), width=sc(6))
    # halo of innocence (small, smug)
    d.ellipse(box(cx - 74, hy - 292, cx + 74, hy - 248),
              outline=(255, 214, 90), width=sc(13))
    d.ellipse(box(cx - 74, hy - 292, cx + 74, hy - 248),
              outline=(255, 240, 180), width=sc(5))
    # collar with bell
    d.arc(box(cx - 104, hy + 104, cx + 104, hy + 196), 15, 165,
          fill=(214, 84, 96), width=sc(20))
    d.ellipse(box(cx - 20, hy + 168, cx + 20, hy + 208), fill=(255, 205, 80),
              outline=(196, 150, 44), width=sc(5))
    d.line(pts([(cx - 14, hy + 192), (cx + 14, hy + 192)]),
           fill=(196, 150, 44), width=sc(5))


def main() -> None:
    img = Image.new("RGB", (W, H), (250, 232, 205))
    draw_room(img)
    draw_table(img)
    d = ImageDraw.Draw(img, "RGBA")
    draw_spill_and_mug(d)
    draw_cat(img)
    img = img.resize((1024, 1024), Image.LANCZOS)
    out_dir = "/output" if os.path.isdir("/output") else "."
    name = "entry.png" if out_dir == "/output" else "preview.png"
    img.save(os.path.join(out_dir, name), optimize=True)
    print(f"wrote {name}: {img.size[0]}x{img.size[1]}")


if __name__ == "__main__":
    main()
