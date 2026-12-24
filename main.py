#!/usr/bin/env python3
"""Original stdlib-only illustration: innocent cat beside a toppled mug.

Scene plan: warm morning kitchen, a big orange tabby sits bolt upright on
the table wearing an exaggerated wide-eyed "who, me?" stare aimed away from
the crime, one front paw still hovering mid-air. To its right a red mug
lies on its side, coffee pooling and splashing across the tabletop, with a
trail of coffee paw prints leading straight back to the cat. No lettering.

Revision note: after the first render the mug read as a red blob and the
spill hid behind the cat's tail, so the mug was enlarged, given a clear
rim ellipse and handle ring, the spill was stretched toward the viewer
with splash droplets, and the cat's pupils were pushed further up-left to
sell the glance away. A coffee paw-print trail was added as the evidence.
"""
import math, os, struct, zlib

S = 2
W = H = 1024
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)
_TABLES = {}

def C(h):
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

INK = C("2b2118"); WHITE = C("ffffff"); CREAM = C("fff6e8")

def blend(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))

def span(x0, x1, y, col, alpha=1.0):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    o = (y * SW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 1.0:
        buf[o:o + n * 3] = bytes(col) * n
    else:
        seg = bytes(buf[o:o + n * 3])
        out = bytearray(n * 3)
        key = (col, alpha)
        tables = _TABLES.get(key)
        if tables is None:
            tables = [bytes(int(v * (1 - alpha) + col[ch] * alpha)
                            for v in range(256)) for ch in range(3)]
            _TABLES[key] = tables
        for ch in range(3):
            out[ch::3] = seg[ch::3].translate(tables[ch])
        buf[o:o + n * 3] = out

def rect(x, y, w, h, col, alpha=1.0):
    for yy in range(int(y * S), int((y + h) * S)):
        span(x * S, (x + w) * S - 1, yy, col, alpha)

def grad(y0, y1, top, bot):
    for y in range(int(y0), int(y1)):
        rect(0, y, W, 1, blend(top, bot, (y - y0) / max(1, y1 - y0)))

def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        dy = (yy / S - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - dy * dy))
        span((cx - dx) * S, (cx + dx) * S, yy, col, alpha)

def rellipse(cx, cy, rx, ry, deg, col, alpha=1.0):
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    R = max(rx, ry)
    A = (ca / rx) ** 2 + (sa / ry) ** 2
    for yy in range(int((cy - R) * S), int((cy + R) * S) + 1):
        py = yy / S - cy
        B = 2 * py * ca * sa * (1 / rx**2 - 1 / ry**2)
        Cc = (py * sa / rx) ** 2 + (py * ca / ry) ** 2 - 1
        disc = B * B - 4 * A * Cc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        span((cx + (-B - root) / (2 * A)) * S,
             (cx + (-B + root) / (2 * A)) * S, yy, col, alpha)

def poly(pts, col, alpha=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S; xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(xs[i] * S, xs[i + 1] * S, yy, col, alpha)

def line(x1, y1, x2, y2, w, col, alpha=1.0):
    d = math.hypot(x2 - x1, y2 - y1) or 1.0
    nx, ny = -(y2 - y1) / d * w / 2, (x2 - x1) / d * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, alpha)
    ellipse(x1, y1, w / 2, w / 2, col, alpha)
    ellipse(x2, y2, w / 2, w / 2, col, alpha)

def curve(pts, w, col, alpha=1.0):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], w, col, alpha)

def ring(cx, cy, r, w, col, alpha=1.0):
    for yy in range(int((cy - r - w) * S), int((cy + r + w) * S) + 1):
        dy = yy / S - cy
        if abs(dy) > r + w / 2:
            continue
        outer = math.sqrt(max(0.0, (r + w / 2) ** 2 - dy * dy))
        inner = math.sqrt(max(0.0, (r - w / 2) ** 2 - dy * dy)) \
            if abs(dy) < r - w / 2 else 0
        if inner:
            span((cx - outer) * S, (cx - inner) * S, yy, col, alpha)
            span((cx + inner) * S, (cx + outer) * S, yy, col, alpha)
        else:
            span((cx - outer) * S, (cx + outer) * S, yy, col, alpha)

def arc(cx, cy, r, a0, a1, w, col, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
            cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
           for i in range(steps + 1)]
    curve(pts, w, col, alpha)

def paw(x, y, s, col, alpha=1.0, deg=0):
    rellipse(x, y, 16 * s, 13 * s, deg, col, alpha)
    for dx, dy in [(-17, -11), (-6, -17), (6, -17), (17, -11)]:
        a = math.radians(deg)
        px = x + (dx * math.cos(a) - dy * math.sin(a)) * s
        py = y + (dx * math.sin(a) + dy * math.cos(a)) * s
        ellipse(px, py, 6.5 * s, 8 * s, col, alpha)

def draw():
    # morning kitchen wall + window light
    grad(0, 700, C("f7dfba"), C("eecfa3"))
    rect(660, 60, 300, 380, INK)
    rect(676, 76, 268, 348, C("bfe3f2"))
    ellipse(860, 150, 52, 52, C("ffd94d"))
    ellipse(760, 180, 70, 30, WHITE, 0.9); ellipse(820, 165, 55, 26, WHITE, 0.9)
    ellipse(730, 330, 90, 40, C("8fce7a")); ellipse(900, 350, 80, 42, C("7cc465"))
    rect(800, 76, 12, 348, INK); rect(676, 238, 268, 12, INK)
    poly([(660, 440), (960, 440), (1024, 700), (520, 700)], C("fff3cf"), 0.35)
    # hanging plant + picture frame (abstract, no lettering)
    line(120, 0, 120, 90, 6, INK)
    poly([(70, 90), (170, 90), (150, 165), (90, 165)], C("c65b3a"))
    for dx, dy, r in [(-38, -18, 30), (0, -38, 36), (40, -16, 30), (-14, -8, 26), (20, -6, 24)]:
        ellipse(120 + dx, 92 + dy, r, r * 0.8, C("4d9e57"))
    ellipse(520, 150, 46, 46, INK); ellipse(520, 150, 38, 38, CREAM)
    line(520, 150, 520, 122, 7, INK); line(520, 150, 542, 160, 7, INK)

    # tabletop
    grad(700, 1024, C("b5793f"), C("8a5527"))
    rect(0, 700, W, 10, C("d29a5b"))
    for y in (790, 880, 965):
        rect(0, y, W, 5, C("7c4a20"), 0.55)
    ellipse(400, 880, 300, 62, C("6e421c"), 0.35)   # cat shadow
    ellipse(800, 870, 210, 48, C("6e421c"), 0.35)   # mug shadow

    # coffee spill first (under mug, over table)
    coffee = C("4a2a14"); coffee2 = C("6b3d1c")
    ellipse(790, 862, 215, 58, coffee)
    ellipse(700, 838, 130, 40, coffee)
    ellipse(880, 892, 140, 42, coffee2)
    ellipse(640, 878, 80, 26, coffee2)
    ellipse(770, 850, 150, 34, coffee2, 0.8)
    for x, y, r in [(585, 820, 13), (620, 905, 10), (960, 820, 12),
                    (985, 900, 9), (720, 925, 11), (905, 790, 8), (655, 790, 7)]:
        ellipse(x, y, r, r * 0.55, coffee)
    ellipse(760, 845, 90, 16, C("a9743f"), 0.7)     # glossy sheen
    arc(790, 862, 205, 18, 162, 7, C("2e180a"), 0.75)  # dark spill rim
    # paw-print trail from spill back to the cat: the evidence
    paw(600, 918, 0.9, coffee, 0.95, -25)
    paw(522, 945, 0.9, coffee, 0.95, 15)
    paw(452, 918, 0.85, coffee, 0.9, -20)

    # ---- the cat, sitting bolt upright, deeply innocent ----
    fur = C("f0a04b"); fur_d = C("d97f2e"); stripe = C("b45f1d")
    # tail curled around the base, tip twitching up
    curve([(250, 850), (160, 880), (110, 830), (130, 760), (185, 720)], 52, INK)
    curve([(250, 850), (160, 880), (110, 830), (130, 760), (185, 720)], 40, fur)
    for x, y in [(128, 812), (140, 765)]:
        ellipse(x, y, 24, 13, stripe)
    ellipse(192, 714, 30, 24, CREAM)
    # haunches + body
    ellipse(300, 800, 150, 105, INK); ellipse(300, 800, 140, 96, fur)
    ellipse(470, 800, 120, 100, INK); ellipse(470, 800, 111, 91, fur)
    rellipse(385, 660, 155, 215, 0, INK)
    rellipse(385, 660, 145, 205, 0, fur)
    rellipse(385, 700, 92, 150, 0, CREAM)           # chest bib
    for i, y in enumerate((560, 615, 670)):
        arc(268, y, 42, -55, 55, 13, stripe)
        arc(502, y, 42, 125, 235, 13, stripe)
    # front legs planted primly together
    line(345, 760, 340, 872, 62, INK); line(345, 760, 340, 872, 50, fur)
    line(428, 760, 433, 872, 62, INK); line(428, 760, 433, 872, 50, fur)
    ellipse(338, 882, 42, 24, INK); ellipse(338, 880, 36, 19, CREAM)
    ellipse(436, 882, 42, 24, INK); ellipse(436, 880, 36, 19, CREAM)
    for x in (326, 350, 424, 448):
        line(x, 868, x, 888, 5, INK)
    # raised paw, still hovering where the mug used to be
    line(490, 640, 585, 585, 58, INK); line(490, 640, 585, 585, 46, fur)
    ellipse(600, 578, 40, 36, INK); ellipse(600, 578, 33, 29, CREAM)
    for dx, dy in [(-20, -22), (0, -28), (20, -22)]:
        ellipse(600 + dx, 578 + dy, 11, 14, INK)
        ellipse(600 + dx, 578 + dy, 8, 11, C("ffb3c1"))
    ellipse(600, 586, 15, 12, C("ffb3c1"))
    ellipse(612, 560, 11, 8, coffee)                 # coffee on the paw!
    ellipse(590, 548, 6, 5, coffee)                  # second incriminating drop
    # ears, tall and alert
    poly([(272, 380), (248, 215), (300, 195), (392, 300)], INK)
    poly([(282, 362), (266, 235), (302, 218), (372, 300)], fur)
    poly([(292, 330), (284, 258), (306, 248), (348, 300)], C("ffb3c1"))
    poly([(498, 380), (522, 215), (470, 195), (378, 300)], INK)
    poly([(488, 362), (504, 235), (468, 218), (398, 300)], fur)
    poly([(478, 330), (486, 258), (464, 248), (422, 300)], C("ffb3c1"))
    # head
    ellipse(385, 415, 158, 140, INK)
    ellipse(385, 415, 148, 130, fur)
    for dx in (-46, 0, 46):
        line(385 + dx, 292, 385 + dx, 332, 12, stripe)
    ellipse(385, 478, 88, 58, CREAM)                 # muzzle
    ellipse(278, 468, 36, 24, C("ffb3c1"), 0.8)
    ellipse(492, 468, 36, 24, C("ffb3c1"), 0.8)
    # huge innocent eyes, pupils slid up-left, away from the mug
    for cx in (318, 452):
        ellipse(cx, 408, 42, 48, INK)
        ellipse(cx, 408, 36, 42, WHITE)
        ellipse(cx - 14, 390, 19, 23, C("3a7d44"))
        ellipse(cx - 14, 390, 10, 14, INK)
        ellipse(cx - 20, 380, 6, 6, WHITE)
        ellipse(cx - 6, 402, 3.5, 3.5, WHITE)
    arc(318, 348, 34, 205, 335, 9, stripe)           # raised brows
    arc(452, 348, 34, 205, 335, 9, stripe)
    # tiny nose + prim little mouth, whistling-innocent
    poly([(368, 462), (402, 462), (385, 480)], C("e56b8c"))
    arc(368, 482, 17, 15, 160, 6, INK)
    arc(402, 482, 17, 20, 165, 6, INK)
    for sx in (-1, 1):
        for dy, tilt in [(-8, -14), (6, 0), (20, 14)]:
            line(385 + sx * 70, 468 + dy, 385 + sx * 165, 468 + dy + tilt,
                 5, C("8a6a4a"), 0.8)

    # ---- toppled mug on its side, mouth toward viewer-right ----
    mug = C("d63c30"); mug_d = C("a82a20")
    # handle ring behind body
    ring(815, 668, 48, 26, INK)
    ring(815, 668, 48, 16, mug)
    # body: rotated rounded rectangle via rellipse + end cap
    rellipse(790, 768, 128, 88, -12, INK)
    rellipse(790, 768, 118, 79, -12, mug)
    rellipse(762, 740, 92, 46, -12, C("e85a4c"))     # highlight band
    # white paw emblem on the mug side
    paw(745, 782, 1.15, WHITE, 0.95, -12)
    # open rim facing right-down, dark coffee inside, dripping out
    rellipse(895, 795, 40, 78, -12, INK)
    rellipse(895, 795, 32, 69, -12, CREAM)
    rellipse(900, 800, 24, 58, -12, coffee)
    ellipse(908, 778, 10, 22, coffee2)
    curve([(918, 845), (928, 880), (922, 905)], 13, coffee)   # drip stream
    ellipse(922, 912, 13, 8, coffee)
    # base ring on the left end
    rellipse(688, 745, 16, 66, -12, mug_d)
    # steam curls still rising from the spill
    for x, y in [(730, 700), (800, 685)]:
        pts = [(x + 16 * math.sin(i / 5.0), y - i * 9) for i in range(9)]
        curve(pts, 9, WHITE, 0.75)

    # sparkle of innocence above the cat
    for cx, cy, r in [(180, 300, 24), (590, 250, 18)]:
        line(cx - r, cy, cx + r, cy, 7, C("ffd166"))
        line(cx, cy - r, cx, cy + r, 7, C("ffd166"))
        ellipse(cx, cy, 7, 7, WHITE)

def save(path):
    raw = bytearray()
    stride = SW * 3
    for y in range(H):
        raw.append(0)
        r0 = (y * S) * stride
        row0 = bytes(buf[r0:r0 + stride])
        row1 = bytes(buf[r0 + stride:r0 + 2 * stride])
        out = bytearray(W * 3)
        for ch in range(3):
            a = row0[ch::6]; b = row0[ch+3::6]
            c = row1[ch::6]; d = row1[ch+3::6]
            out[ch::3] = bytes((p + q + r + s) >> 2
                               for p, q, r, s in zip(a, b, c, d))
        raw += out
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    print(f"Wrote {path} {W}x{H} {len(png)} bytes")

def main():
    draw()
    out = os.environ.get("ENTRY_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    save(os.path.join(out, "entry.png"))

if __name__ == "__main__":
    main()
