"""The Cat Clearly Did Not Knock Over That Mug.

Draws one original square 1024x1024 picture using ONLY the Python
standard library (the judging sandbox has no PIL): a tiny scanline
raster canvas rendered at 2x and box-downscaled for smooth edges,
plus a pure-Python PNG encoder (zlib + struct). Deterministic, no
network, no assets. Writes /output/entry.png in the sandbox,
./preview.png locally. MAKEFUN_OUTPUT_DIR overrides the output
directory (used for testing).
"""
import math
import os
import struct
import zlib

S = 2  # supersample factor; final image is 1024x1024
SIZE = 1024
PX = SIZE * S


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """Minimal RGB raster canvas; coordinates are in 1024-space."""

    def __init__(self):
        self.buf = bytearray(PX * PX * 3)

    def _span(self, py, x0, x1, color):
        """Fill pixel row py from pixel x0 to x1 inclusive."""
        if py < 0 or py >= PX:
            return
        x0 = max(0, x0)
        x1 = min(PX - 1, x1)
        if x1 < x0:
            return
        base = (py * PX + x0) * 3
        n = x1 - x0 + 1
        if len(color) == 3 or color[3] >= 255:
            self.buf[base:base + n * 3] = bytes(color[:3]) * n
        else:
            a = color[3] / 255.0
            buf = self.buf
            for i in range(base, base + n * 3, 3):
                buf[i] = int(color[0] * a + buf[i] * (1 - a))
                buf[i + 1] = int(color[1] * a + buf[i + 1] * (1 - a))
                buf[i + 2] = int(color[2] * a + buf[i + 2] * (1 - a))

    def gradient(self, top, bottom):
        for py in range(PX):
            self._span(py, 0, PX - 1, lerp(top, bottom, py / PX))

    def rect(self, x0, y0, x1, y1, color):
        for py in range(int(y0 * S), int(y1 * S)):
            self._span(py, int(x0 * S), int(x1 * S) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for py in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            dy = ((py + 0.5) / S - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self._span(py, int((cx - dx) * S), int((cx + dx) * S), color)

    def ellipse_box(self, box, color):
        x0, y0, x1, y1 = box
        self.ellipse((x0 + x1) / 2, (y0 + y1) / 2,
                     (x1 - x0) / 2, (y1 - y0) / 2, color)

    def ellipse_ring(self, cx, cy, rx, ry, width, color):
        irx, iry = max(1, rx - width), max(1, ry - width)
        for py in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            y = (py + 0.5) / S
            dy = (y - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            idy = (y - cy) / iry
            if abs(idy) < 1:
                idx = irx * math.sqrt(1 - idy * idy)
                self._span(py, int((cx - dx) * S), int((cx - idx) * S), color)
                self._span(py, int((cx + idx) * S), int((cx + dx) * S), color)
            else:
                self._span(py, int((cx - dx) * S), int((cx + dx) * S), color)

    def ellipse_outline_box(self, box, width, color):
        x0, y0, x1, y1 = box
        self.ellipse_ring((x0 + x1) / 2, (y0 + y1) / 2,
                          (x1 - x0) / 2, (y1 - y0) / 2, width, color)

    def polygon(self, points, color):
        ys = [p[1] for p in points]
        n = len(points)
        for py in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = (py + 0.5) / S
            nodes = []
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) / (y1 - y0) * (x1 - x0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(py, int(nodes[i] * S), int(nodes[i + 1] * S), color)

    def line(self, points, width, color):
        r = width / 2
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, int(dist / max(1.0, r * 0.6)))
            for i in range(steps + 1):
                t = i / steps
                self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                             r, r, color)

    def arc(self, box, a0, a1, width, color):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        if a1 < a0:
            a1 += 360
        steps = max(8, int((a1 - a0) * max(rx, ry) / 90))
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, width, color)

    def rounded_rect(self, box, radius, color, outline=None, width=0):
        if outline is not None:
            self.rounded_rect(box, radius, outline)
            x0, y0, x1, y1 = box
            self.rounded_rect((x0 + width, y0 + width, x1 - width, y1 - width),
                              max(1, radius - width), color)
            return
        x0, y0, x1, y1 = box
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
        for py in range(int(y0 * S), int(y1 * S) + 1):
            y = (py + 0.5) / S
            inset = 0.0
            if y < y0 + r:
                dy = y - (y0 + r)
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            elif y > y1 - r:
                dy = y - (y1 - r)
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            self._span(py, int((x0 + inset) * S), int((x1 - inset) * S), color)

    def save_png(self, path):
        """Box-downscale 2x and write a PNG with only zlib/struct."""
        buf, raw = self.buf, bytearray()
        stride = PX * 3
        for y in range(SIZE):
            raw.append(0)  # filter: none
            r0 = (2 * y) * stride
            r1 = r0 + stride
            row = bytearray(SIZE * 3)
            for x in range(SIZE):
                i = r0 + x * 6
                j = r1 + x * 6
                o = x * 3
                row[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2
                row[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2
                row[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2
            raw += row

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)
        return len(png)


def rot(x, y, cx, cy, deg):
    a = math.radians(deg)
    dx, dy = x - cx, y - cy
    return (cx + dx * math.cos(a) - dy * math.sin(a),
            cy + dx * math.sin(a) + dy * math.cos(a))


def draw_room(c):
    c.gradient((250, 232, 205), (238, 205, 168))
    # subtle wallpaper dots
    for gx in range(48, 1024, 96):
        for gy in range(48, 700, 96):
            c.ellipse(gx, gy, 5, 5, (226, 192, 150, 120))
    # window with morning light, left
    c.rounded_rect((70, 84, 330, 430), 18, (255, 250, 238),
                   outline=(168, 124, 84), width=10)
    c.rect(90, 104, 310, 410, (186, 226, 248))
    c.ellipse(257, 163, 35, 35, (255, 224, 110))
    for cx, cy, r in [(150, 180, 34), (196, 168, 42), (150, 330, 30),
                      (205, 342, 38)]:
        c.ellipse(cx, cy, r, r // 2, (255, 255, 255))
    c.line([(200, 104), (200, 410)], 12, (255, 250, 238))
    c.line([(90, 258), (310, 258)], 12, (255, 250, 238))
    # curtains
    for x0, flip in [(70, 1), (330, -1)]:
        wave = [(x0 + flip * (26 + 14 * math.sin(y / 46)), y)
                for y in range(84, 446, 14)]
        c.polygon([(x0, 84)] + wave + [(x0, 446)], (214, 110, 96))
        c.line(wave, 5, (178, 82, 70))
    # crooked picture frame (also "not the cat's fault"), right wall:
    # a 240x300 frame tilted 7 degrees clockwise, dignified fish inside
    fcx, fcy, tilt = 838, 248, 7

    def fp(x, y):
        return rot(fcx + x, fcy + y, fcx, fcy, tilt)

    c.polygon([fp(-118, -148), fp(118, -148), fp(118, 148), fp(-118, 148)],
              (120, 84, 52))
    c.polygon([fp(-100, -130), fp(100, -130), fp(100, 130), fp(-100, 130)],
              (250, 244, 226))
    fish = []
    for i in range(40):
        a = math.radians(i * 9)
        fish.append(fp(-6 + 64 * math.cos(a), 9 + 39 * math.sin(a)))
    c.polygon(fish, (110, 178, 220))
    c.polygon([fp(52, -26), fp(90, -52), fp(90, 70), fp(52, 44)],
              (84, 150, 196))
    ex, ey = fp(-35, 1)
    c.ellipse(ex, ey, 9, 9, (30, 44, 60))
    mouth = [fp(-66 + 22 * math.cos(math.radians(a)),
                18 + 20 * math.sin(math.radians(a)))
             for a in range(300, 421, 15)]
    c.line(mouth, 5, (30, 44, 60))
    for bx, by, r in [(-48, -56, 10), (-14, -76, 13), (28, -60, 9)]:
        px, py = fp(bx, by)
        c.ellipse_ring(px, py, r, r, 4, (150, 196, 228))
    # wall clock stopped at coffee o'clock
    c.ellipse(530, 164, 60, 60, (255, 252, 244))
    c.ellipse_ring(530, 164, 60, 60, 9, (120, 84, 52))
    for i in range(12):
        a = math.radians(i * 30)
        c.line([(530 + 44 * math.cos(a), 164 + 44 * math.sin(a)),
                (530 + 52 * math.cos(a), 164 + 52 * math.sin(a))],
               5, (120, 84, 52))
    c.line([(530, 164), (530, 126)], 8, (60, 44, 32))
    c.line([(530, 164), (566, 182)], 8, (60, 44, 32))
    c.ellipse(530, 164, 8, 8, (214, 110, 96))
    # hanging plant
    c.line([(650, 0), (650, 92)], 5, (140, 104, 70))
    pot = [(606, 92), (694, 92), (678, 158), (622, 158)]
    c.polygon(pot, (196, 116, 84))
    c.line(pot + [pot[0]], 4, (150, 82, 56))
    for a_deg, ln in [(-150, 74), (-115, 92), (-80, 100), (-45, 92),
                      (-15, 74)]:
        a = math.radians(a_deg)
        ex, ey = 650 + ln * math.cos(a), 100 + ln * math.sin(a) * 0.72
        c.line([(650, 100), (ex, ey)], 7, (84, 150, 88))
        c.ellipse(ex, ey, 20, 13, (104, 178, 104))
        c.ellipse_ring(ex, ey, 20, 13, 3, (70, 132, 76))


def draw_table(c):
    c.polygon([(0, 700), (1024, 700), (1024, 1024), (0, 1024)],
              (172, 118, 74))
    for i, y in enumerate(range(724, 1024, 44)):
        c.line([(0, y), (1024, y + (10 if i % 2 else -6))], 5, (146, 96, 56))
    for gx, gy in [(140, 800), (520, 900), (880, 780), (300, 960)]:
        c.arc((gx - 46, gy - 14, gx + 46, gy + 14), 0, 180, 4, (146, 96, 56))
    c.rect(0, 688, 1024, 712, (196, 140, 92))
    c.line([(0, 700), (1024, 700)], 5, (220, 168, 116))
    # tablecloth runner under the scene
    c.polygon([(150, 1024), (330, 706), (800, 706), (940, 1024)],
              (250, 244, 230))
    c.polygon([(196, 1024), (356, 706), (398, 706), (262, 1024)],
              (232, 150, 138))
    c.polygon([(700, 706), (742, 706), (868, 1024), (802, 1024)],
              (232, 150, 138))
    # placemat the mug used to sit on (now empty, incriminating)
    c.ellipse_box((596, 716, 816, 792), (214, 226, 238))
    c.ellipse_outline_box((596, 716, 816, 792), 5, (160, 182, 206))
    c.ellipse_outline_box((640, 730, 730, 776), 6, (170, 140, 110))
    # scattered breakfast props: toast plate + jam jar, far left
    c.ellipse_box((52, 812, 262, 896), (255, 252, 246))
    c.ellipse_outline_box((52, 812, 262, 896), 5, (200, 188, 172))
    c.rounded_rect((96, 782, 196, 866), 26, (244, 196, 124),
                   outline=(196, 140, 72), width=7)
    c.ellipse_box((122, 806, 172, 842), (255, 226, 120))
    c.rounded_rect((216, 760, 282, 850), 14, (214, 70, 80),
                   outline=(160, 44, 56), width=5)
    c.rect(210, 740, 288, 766, (255, 244, 220))
    c.line([(210, 740), (288, 740), (288, 766), (210, 766), (210, 740)],
           4, (190, 160, 120))
    c.ellipse_box((234, 788, 264, 824), (255, 150, 150, 160))
    # newspaper corner, bottom right
    paper = [(806, 1024), (880, 884), (1024, 920), (1024, 1024)]
    c.polygon(paper, (246, 242, 234))
    c.line(paper + [paper[0]], 4, (196, 188, 172))
    for i in range(4):
        y = 946 + i * 20
        c.line([(900 - i * 8, y), (1006, y + 12)], 6, (170, 164, 152))


def draw_spill_and_mug(c):
    coffee = (92, 52, 30)
    coffee_light = (140, 88, 48)
    # big glossy puddle spreading from the mug mouth toward viewer
    for bx, by, brx, bry in [(800, 848, 150, 62), (716, 832, 76, 44),
                             (902, 856, 74, 46), (812, 892, 110, 40)]:
        c.ellipse(bx, by, brx, bry, coffee)
    c.ellipse_box((720, 800, 896, 876), coffee_light)
    c.ellipse_box((756, 812, 856, 856), coffee)
    c.arc((700, 792, 900, 886), 200, 320, 7, (255, 226, 190))
    # splash droplets + one dramatic drip off the table edge
    for dx, dy, r in [(640, 846, 13), (962, 820, 11), (918, 928, 14),
                      (760, 946, 10), (620, 902, 9)]:
        c.ellipse(dx, dy, r, r * 0.7, coffee)
    c.polygon([(884, 884), (908, 884), (900, 972), (892, 972)], coffee)
    c.ellipse_box((884, 962, 910, 1000), coffee)
    c.ellipse_box((890, 968, 900, 984), coffee_light)
    # coffee paw prints walking away from the scene (toward the cat)
    def paw_print(cx, cy, scale):
        c.ellipse(cx, cy + 2 * scale, 16 * scale, 12 * scale, coffee)
        for tx, ty in [(-22, -16), (-8, -24), (8, -24), (22, -16)]:
            c.ellipse(cx + tx * scale, cy + ty * scale,
                      7 * scale, 9 * scale, coffee)
    paw_print(612, 884, 0.9)
    paw_print(548, 922, 0.95)
    paw_print(470, 896, 1.0)

    # tipped mug on its side, mouth facing the puddle (right)
    mug = (238, 116, 96)
    mug_dark = (196, 84, 68)
    c.arc((668, 700, 756, 792), 180, 360, 20, mug_dark)  # handle up
    c.polygon([(640, 742), (806, 726), (818, 830), (652, 850)], mug)
    c.polygon([(640, 742), (806, 726), (810, 766), (646, 782)],
              (250, 150, 124))
    c.ellipse_box((618, 736, 672, 856), mug_dark)          # base (left)
    c.ellipse_box((630, 756, 660, 836), (214, 100, 82))
    c.ellipse_box((778, 720, 844, 838), (255, 250, 240))  # mouth (right)
    c.ellipse_outline_box((778, 720, 844, 838), 6, mug_dark)
    c.ellipse_box((792, 738, 832, 820), coffee)
    c.ellipse_box((800, 756, 820, 792), coffee_light)
    # fish logo on the mug side
    c.ellipse_box((692, 776, 756, 816), (255, 244, 220))
    c.polygon([(750, 782), (776, 768), (776, 824), (750, 810)],
              (255, 244, 220))
    c.ellipse(710, 796, 6, 6, mug_dark)
    c.ellipse_box((826, 824, 846, 858), coffee)  # last drip leaving the lip
    # motion swirls: it "just happened" (pre-blended solid colour)
    for (x0, y0, x1, y1, a0, a1) in [(610, 680, 880, 900, 205, 255),
                                      (640, 660, 910, 920, 285, 330)]:
        c.arc((x0, y0, x1, y1), a0, a1, 7, (176, 152, 128))


def draw_cat(c):
    fur = (246, 168, 88)       # orange tabby
    fur_dark = (208, 124, 52)
    cream = (255, 242, 224)
    ink = (58, 40, 30)

    # soft shadow under cat (layered translucent ellipses)
    for grow, alpha in [(48, 8), (32, 10), (16, 12), (2, 14)]:
        c.ellipse_box((196 - grow, 856 - grow, 640 + grow, 980 + grow),
                      (60, 34, 16, alpha))

    cx = 420  # cat centre x
    # tail curled neatly around the LEFT side, away from the crime scene
    tail = [(292, 900), (196, 918), (140, 872), (152, 800), (206, 778)]
    c.line(tail, 52, fur_dark)
    c.line(tail, 40, fur)
    for tx, ty in [(176, 902), (150, 850), (176, 800)]:
        c.line([(tx - 14, ty - 14), (tx + 16, ty + 12)], 11, fur_dark)
    c.ellipse_box((180, 750, 236, 802), cream)
    c.ellipse_outline_box((180, 750, 236, 802), 4, fur_dark)

    # sitting body: pear shape + haunches + cream belly
    c.ellipse_box((cx - 168, 540, cx + 168, 936), fur)
    c.ellipse_outline_box((cx - 168, 540, cx + 168, 936), 6, fur_dark)
    for box in [(cx - 196, 756, cx - 40, 936), (cx + 40, 756, cx + 196, 936)]:
        c.ellipse_box(box, fur)
        c.ellipse_outline_box(box, 5, fur_dark)
    c.ellipse_box((cx - 92, 640, cx + 92, 924), cream)
    # tabby stripes on flanks
    for sx, sy, flip in [(cx - 150, 640, 1), (cx - 158, 716, 1),
                         (cx + 150, 640, -1), (cx + 158, 716, -1)]:
        c.arc((sx - 34, sy - 26, sx + 34, sy + 40),
              300 if flip > 0 else 160, 60 if flip > 0 else 240, 11, fur_dark)
    # front legs straight down, paws together = maximum innocence
    for lx in (cx - 58, cx + 58):
        c.rounded_rect((lx - 34, 724, lx + 34, 918), 32, fur,
                       outline=fur_dark, width=5)
        c.ellipse_box((lx - 44, 884, lx + 44, 942), cream)
        c.ellipse_outline_box((lx - 44, 884, lx + 44, 942), 5, fur_dark)
        for tx in (lx - 16, lx + 16):
            c.line([(tx, 902), (tx, 928)], 5, fur_dark)
    # ONE paw has a coffee stain on it (the evidence)
    c.ellipse_box((cx + 26, 900, cx + 96, 940), (120, 72, 40, 200))
    c.ellipse_box((cx + 44, 908, cx + 78, 930), (92, 52, 30, 220))

    # head
    hy = 452
    for ex, flip in [(cx - 118, -1), (cx + 118, 1)]:
        ear = [(ex - 58, hy - 74), (ex + flip * 10, hy - 208),
               (ex + 62, hy - 58)]
        c.polygon(ear, fur)
        c.line(ear + [ear[0]], 5, fur_dark)
        c.polygon([(ex - 30, hy - 88), (ex + flip * 6, hy - 168),
                   (ex + 34, hy - 76)], (250, 190, 172))
        c.line([(ex + flip * 10, hy - 208), (ex + flip * 26, hy - 238)],
               7, fur_dark)  # ear tuft
    c.ellipse_box((cx - 162, hy - 140, cx + 162, hy + 152), fur)
    c.ellipse_outline_box((cx - 162, hy - 140, cx + 162, hy + 152), 6, fur_dark)
    for dx in (-52, 0, 52):  # forehead tabby M stripes
        c.line([(cx + dx, hy - 138), (cx + dx, hy - 92)], 11, fur_dark)
    c.ellipse_box((cx - 104, hy + 34, cx + 104, hy + 152), cream)
    # HUGE innocent eyes looking up-and-away (toward the ceiling, whistling)
    for ex in (cx - 78, cx + 78):
        c.ellipse_box((ex - 44, hy - 66, ex + 44, hy + 40), (255, 255, 255))
        c.ellipse_outline_box((ex - 44, hy - 66, ex + 44, hy + 40), 5, ink)
        # iris pushed up-left: "I see nothing, I was looking at the ceiling"
        c.ellipse_box((ex - 40, hy - 64, ex + 16, hy - 8), (86, 168, 96))
        c.ellipse_box((ex - 30, hy - 58, ex + 4, hy - 16), ink)
        c.ellipse_box((ex - 26, hy - 56, ex - 10, hy - 40), (255, 255, 255))
        c.ellipse_box((ex - 6, hy - 30, ex + 4, hy - 20), (255, 255, 255))
        c.arc((ex - 48, hy - 108, ex + 48, hy - 62), 205, 335, 9, fur_dark)
    # tiny nose + polite closed smile (whistle-ready)
    nose = [(cx - 17, hy + 58), (cx + 17, hy + 58), (cx, hy + 78)]
    c.polygon(nose, (240, 130, 140))
    c.line(nose + [nose[0]], 4, (200, 96, 108))
    c.arc((cx - 44, hy + 66, cx, hy + 106), 20, 150, 7, ink)
    c.arc((cx, hy + 66, cx + 44, hy + 106), 30, 160, 7, ink)
    for bx in (cx - 128, cx + 128):  # blush of pure innocence
        c.ellipse(bx, hy + 70, 32, 18, (250, 166, 146, 150))
    # whiskers, perfectly still
    for side in (-1, 1):
        for i, dy in enumerate((-8, 12, 32)):
            c.line([(cx + side * 92, hy + 66 + dy),
                    (cx + side * (196 + (10 if i == 1 else 0)),
                     hy + 52 + dy * 2)], 6, (255, 252, 246))
    # halo of innocence (small, smug)
    c.ellipse_ring(cx, hy - 270, 74, 22, 13, (255, 214, 90))
    c.ellipse_ring(cx, hy - 270, 74, 22, 5, (255, 240, 180))
    # collar with bell
    c.arc((cx - 104, hy + 104, cx + 104, hy + 196), 15, 165, 20,
          (214, 84, 96))
    c.ellipse(cx, hy + 188, 20, 20, (255, 205, 80))
    c.ellipse_ring(cx, hy + 188, 20, 20, 5, (196, 150, 44))
    c.line([(cx - 14, hy + 192), (cx + 14, hy + 192)], 5, (196, 150, 44))


def main() -> None:
    c = Canvas()
    draw_room(c)
    draw_table(c)
    draw_spill_and_mug(c)
    draw_cat(c)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.path.isdir("/output") else ".")
    name = "preview.png" if out_dir == "." else "entry.png"
    size = c.save_png(os.path.join(out_dir, name))
    print(f"wrote {name}: {SIZE}x{SIZE} ({size} bytes)")


if __name__ == "__main__":
    main()
