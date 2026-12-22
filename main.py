import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
buf = bytearray(W * H * 3)
rng = random.Random(20261222)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i] = color[0]
            buf[i + 1] = color[1]
            buf[i + 2] = color[2]
        elif alpha > 0:
            inv = 1.0 - alpha
            buf[i] = clamp(buf[i] * inv + color[0] * alpha)
            buf[i + 1] = clamp(buf[i + 1] * inv + color[1] * alpha)
            buf[i + 2] = clamp(buf[i + 2] * inv + color[2] * alpha)


def span(y, x0, x1, color, alpha=1.0):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    for x in range(x0, x1 + 1):
        blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    y0 = int(cy - ry)
    y1 = int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        span(y, cx - dx, cx + dx, color, alpha)


def rellipse(cx, cy, rx, ry, ang, color, alpha=1.0):
    ca = math.cos(ang)
    sa = math.sin(ang)
    ext = int(math.sqrt(rx * rx + ry * ry)) + 2
    for y in range(int(cy - ext), int(cy + ext) + 1):
        for x in range(int(cx - ext), int(cx + ext) + 1):
            dx = x - cx
            dy = y - cy
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
    r = width / 2.0
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry)))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), width / 2.0, color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=1.0):
    for y in range(int(y0), int(y1) + 1):
        inset = 0
        if y < y0 + r:
            d = y0 + r - y
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        elif y > y1 - r:
            d = y - (y1 - r)
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        span(y, x0 + inset, x1 - inset, color, alpha)


def lerp_color(c1, c2, t):
    return tuple(clamp(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def background():
    for y in range(H):
        if y < 640:
            c = lerp_color((250, 231, 196), (238, 196, 152), y / 640)
        else:
            c = lerp_color((166, 106, 62), (110, 64, 34), (y - 640) / 384)
        span(y, 0, W - 1, c)
    for x in range(W):
        glow = max(0.0, 1.0 - abs(x - 240) / 520)
        for y in range(0, 640, 4):
            span(y, x, x, (255, 246, 214), 0.10 * glow)
    for y in range(430, 641, 52):
        line(0, y, W, y, 3, (214, 168, 124), 0.55)
    for row in range(4):
        off = 64 if row % 2 else 0
        for x in range(off, W, 128):
            line(x, 430 + row * 52, x, 482 + row * 52, 3, (214, 168, 124), 0.45)
    rrect(52, 58, 330, 392, 18, (255, 248, 224))
    rrect(70, 76, 312, 374, 12, (174, 216, 228))
    for y in range(76, 375):
        span(y, 70, 312, lerp_color((196, 231, 238), (240, 244, 214), (y - 76) / 298), 0.75)
    circle(262, 132, 34, (255, 224, 130))
    ellipse(150, 150, 74, 24, (255, 255, 255), 0.85)
    ellipse(205, 138, 52, 20, (255, 255, 255), 0.85)
    polygon([(70, 374), (150, 292), (225, 374)], (126, 176, 132))
    polygon([(170, 374), (255, 308), (312, 374)], (102, 156, 116))
    line(191, 58, 191, 392, 14, (255, 248, 224))
    line(52, 225, 330, 225, 14, (255, 248, 224))
    rrect(40, 386, 344, 408, 8, (196, 132, 80))
    ellipse(120, 382, 34, 22, (92, 148, 92))
    ellipse(150, 366, 26, 30, (108, 166, 102))
    ellipse(92, 362, 22, 28, (80, 136, 84))
    polygon([(96, 392), (146, 392), (136, 430), (106, 430)], (190, 92, 62))
    line(560, 148, 980, 148, 16, (150, 94, 54))
    line(560, 268, 980, 268, 16, (150, 94, 54))
    jars = [(596, 148, (214, 96, 72)), (668, 148, (96, 150, 160)), (742, 148, (232, 178, 84)),
            (828, 148, (150, 116, 176)), (910, 148, (110, 168, 110))]
    for x, shelf, c in jars:
        rrect(x - 30, shelf - 78, x + 30, shelf - 8, 10, c)
        rrect(x - 34, shelf - 92, x + 34, shelf - 74, 8, (92, 62, 40))
        span(shelf - 66, x - 22, x - 12, (255, 255, 255), 0.35)
        for yy in range(shelf - 60, shelf - 14, 6):
            span(yy, x - 22, x - 12, (255, 255, 255), 0.28)
    for i, x in enumerate((610, 700, 790, 880)):
        rrect(x - 34, 196, x + 34, 260, 8, (248, 240, 222))
        ellipse(x, 228, 20, 14, [(206, 84, 70), (84, 140, 150), (226, 170, 76), (140, 110, 170)][i])
    ellipse(950, 222, 40, 46, (196, 120, 70))
    arc(950, 206, 30, 26, math.pi, 2 * math.pi, 10, (160, 94, 54))
    for y in range(640, H, 64):
        line(0, y, W, y, 4, (84, 48, 26), 0.65)
    for i in range(260):
        y = rng.uniform(652, 1010)
        x = rng.uniform(0, 900)
        ln = rng.uniform(40, 150)
        line(x, y, x + ln, y + rng.uniform(-3, 3), rng.uniform(1.5, 3.5),
             rng.choice([(188, 128, 76), (128, 78, 42), (204, 146, 88)]), 0.35)
    polygon([(0, 640), (420, 640), (760, 1024), (0, 1024)], (255, 236, 190), 0.10)


def shadow(cx, cy, rx, ry, alpha=0.28):
    ellipse(cx, cy, rx, ry, (58, 32, 18), alpha)
    ellipse(cx, cy, rx * 0.72, ry * 0.72, (58, 32, 18), alpha * 0.7)


def fur(cx, cy, rx, ry, colors, count, length=16):
    for _ in range(count):
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0, 1))
        x = cx + rx * r * math.cos(a)
        y = cy + ry * r * math.sin(a)
        ang = a + math.pi / 2 + rng.uniform(-0.5, 0.5)
        ln = rng.uniform(length * 0.5, length)
        line(x, y, x + ln * math.cos(ang), y + ln * math.sin(ang),
             rng.uniform(2, 4), rng.choice(colors), rng.uniform(0.18, 0.4))


def cat():
    orange = (238, 148, 62)
    deep = (206, 104, 38)
    cream = (255, 238, 205)
    shadow(408, 928, 265, 52, 0.32)
    arc(408, 856, 248, 96, math.radians(8), math.radians(168), 58, orange)
    arc(408, 856, 248, 96, math.radians(8), math.radians(168), 58, deep, 0.25)
    for deg in (28, 55, 82, 110, 138):
        a = math.radians(deg)
        x = 408 + 248 * math.cos(a)
        y = 856 + 96 * math.sin(a)
        line(x - 12, y - 20, x + 12, y + 20, 13, deep, 0.75)
    ellipse(408, 716, 196, 228, orange)
    ellipse(408, 716, 196, 228, deep, 0.12)
    ellipse(340, 650, 120, 180, (250, 176, 92), 0.55)
    ellipse(408, 772, 112, 158, cream)
    ellipse(408, 772, 112, 158, (240, 206, 160), 0.25)
    for i, y in enumerate(range(560, 880, 52)):
        arc(252, y, 44, 20, -0.4, 1.9, 13, deep, 0.65)
        arc(564, y, 44, 20, math.pi - 1.9, math.pi + 0.4, 13, deep, 0.65)
    fur(408, 716, 188, 218, [(252, 182, 96), (214, 116, 44), (255, 205, 130)], 700)
    ellipse(300, 902, 92, 42, orange)
    ellipse(516, 902, 92, 42, orange)
    for x in (262, 300, 338, 478, 516, 554):
        line(x, 884, x, 916, 6, deep, 0.7)
    ellipse(356, 856, 46, 88, orange)
    ellipse(460, 856, 46, 88, orange)
    ellipse(356, 918, 52, 30, cream)
    ellipse(460, 918, 52, 30, cream)
    for x in (338, 356, 374, 442, 460, 478):
        line(x, 904, x, 930, 5, (196, 150, 104), 0.8)
    ellipse(474, 926, 34, 18, (92, 52, 26), 0.55)
    ellipse(488, 916, 16, 10, (74, 40, 20), 0.6)
    polygon([(272, 392), (300, 214), (404, 330)], orange)
    polygon([(544, 392), (516, 214), (412, 330)], orange)
    polygon([(296, 362), (312, 262), (374, 332)], (248, 170, 158))
    polygon([(520, 362), (504, 262), (442, 332)], (248, 170, 158))
    ellipse(408, 446, 196, 172, orange)
    ellipse(342, 400, 130, 118, (250, 178, 94), 0.5)
    fur(408, 446, 186, 162, [(252, 184, 98), (216, 118, 46), (255, 208, 134)], 650, 13)
    for x in (338, 382, 408, 434, 478):
        line(x, 292, x + (x - 408) * 0.18, 352, 15, deep, 0.8)
    ellipse(408, 536, 104, 72, cream)
    ellipse(356, 520, 52, 40, cream)
    ellipse(460, 520, 52, 40, cream)
    for side in (-1, 1):
        ex = 408 + side * 88
        ellipse(ex, 448, 47, 55, (255, 252, 240))
        ellipse(ex, 448, 47, 55, (210, 140, 80), 0.18)
        circle(ex - 17, 436, 30, (74, 158, 92))
        circle(ex - 17, 436, 30, (40, 110, 62), 0.35)
        ellipse(ex - 17, 436, 12, 24, (26, 30, 26))
        circle(ex - 27, 422, 10, (255, 255, 255))
        circle(ex - 6, 452, 5, (255, 255, 255), 0.9)
        arc(ex, 440, 50, 58, math.pi * 1.08, math.pi * 1.92, 9, (120, 66, 30))
        arc(ex - 6, 372, 46, 22, math.pi * 1.15, math.pi * 1.85, 11, deep)
    polygon([(388, 510), (428, 510), (408, 532)], (226, 106, 112))
    line(408, 532, 408, 546, 6, (150, 80, 60))
    arc(382, 540, 26, 16, 0.15, math.pi * 0.95, 7, (150, 80, 60))
    arc(434, 540, 26, 16, math.pi * 0.05, math.pi * 0.85, 7, (150, 80, 60))
    ellipse(286, 522, 34, 20, (248, 150, 128), 0.45)
    ellipse(530, 522, 34, 20, (248, 150, 128), 0.45)
    for side in (-1, 1):
        for i, dy in enumerate((-16, 2, 20)):
            x0 = 408 + side * 66
            line(x0, 522 + dy, 408 + side * 238, 500 + dy * 2.2, 5, (255, 250, 238), 0.9)
    ellipse(408, 252, 120, 26, (255, 246, 200), 0.30)
    arc(408, 262, 118, 30, math.pi * 1.12, math.pi * 1.88, 10, (255, 240, 170), 0.85)


def paw_print(x, y, s, ang, alpha=0.75):
    ca = math.cos(ang)
    sa = math.sin(ang)
    def rot(dx, dy):
        return x + dx * ca - dy * sa, y + dx * sa + dy * ca
    px, py = rot(0, 10 * s)
    rellipse(px, py, 20 * s, 16 * s, ang, (84, 46, 22), alpha)
    for dx, dy in ((-24, -12), (-8, -20), (8, -20), (24, -12)):
        px, py = rot(dx * s, dy * s)
        rellipse(px, py, 8 * s, 11 * s, ang, (84, 46, 22), alpha)


def mug_and_spill():
    shadow(786, 902, 240, 46, 0.30)
    rellipse(792, 884, 238, 66, -0.06, (84, 44, 20))
    rellipse(760, 872, 196, 52, -0.04, (104, 58, 26))
    rellipse(700, 858, 120, 34, 0.1, (126, 72, 32), 0.9)
    rellipse(892, 906, 118, 34, -0.12, (96, 52, 24), 0.95)
    for x, y, rx, ry in ((618, 902, 34, 12), (966, 862, 30, 11), (856, 946, 44, 14),
                         (668, 944, 28, 10), (946, 922, 22, 9)):
        ellipse(x, y, rx, ry, (96, 52, 24), 0.9)
    for x, y, r in ((592, 862, 9), (612, 826, 6), (982, 816, 8), (956, 782, 5),
                    (720, 962, 7), (830, 972, 5)):
        circle(x, y, r, (104, 58, 26), 0.9)
        circle(x - r * 0.3, y - r * 0.3, max(2, r * 0.35), (220, 170, 120), 0.8)
    arc(742, 862, 150, 30, math.pi * 1.05, math.pi * 1.75, 10, (232, 190, 140), 0.55)
    arc(846, 896, 96, 22, math.pi * 1.1, math.pi * 1.7, 8, (232, 190, 140), 0.45)
    paw_print(612, 928, 0.85, -0.5, 0.8)
    paw_print(548, 962, 0.8, -0.35, 0.75)
    paw_print(664, 884, 0.9, -0.65, 0.85)
    arc(856, 682, 82, 58, math.radians(185), math.radians(355), 34, (176, 42, 42))
    arc(856, 682, 82, 58, math.radians(195), math.radians(345), 15, (232, 110, 92), 0.8)
    rellipse(822, 786, 152, 108, math.radians(-8), (198, 52, 48))
    rellipse(800, 752, 132, 76, math.radians(-8), (228, 92, 78), 0.75)
    rellipse(846, 832, 126, 62, math.radians(-8), (148, 34, 36), 0.5)
    rellipse(956, 764, 36, 96, math.radians(-8), (172, 40, 40))
    rellipse(956, 764, 24, 82, math.radians(-8), (214, 84, 72))
    rellipse(690, 806, 44, 94, math.radians(-8), (238, 228, 212))
    rellipse(690, 806, 34, 82, math.radians(-8), (120, 28, 30))
    rellipse(688, 806, 26, 70, math.radians(-8), (64, 36, 20))
    rellipse(684, 780, 14, 38, math.radians(-8), (112, 66, 34), 0.9)
    arc(682, 800, 20, 58, math.pi * 0.55, math.pi * 1.45, 8, (240, 214, 180), 0.85)
    for x, y in ((772, 736), (842, 720), (906, 742), (806, 800), (876, 806), (764, 846)):
        circle(x, y, 16, (255, 240, 214), 0.92)
    line(716, 716, 924, 686, 12, (255, 208, 182), 0.5)
    line(706, 872, 930, 848, 10, (120, 26, 28), 0.55)
    for sx, phase in ((690, 0.0), (756, 1.6), (822, 3.1)):
        for i in range(46):
            t = i / 45
            x = sx + 26 * math.sin(t * 5.2 + phase) * (0.4 + t)
            y = 806 - t * 190
            circle(x, y, 7 + 13 * t, (255, 252, 244), 0.16 * (1 - t) + 0.04)
    line(618, 972, 742, 940, 13, (196, 200, 206))
    ellipse(772, 932, 36, 17, (214, 218, 224))
    ellipse(772, 930, 27, 11, (168, 174, 182))
    for x, y, a in ((640, 806, 0.6), (676, 782, -0.4), (958, 748, 0.9), (930, 966, 0.2)):
        rellipse(x, y, 17, 11, a, (92, 54, 30))
        arc(x, y, 15, 5, a, a + math.pi, 4, (58, 34, 20))


def finish():
    for _ in range(9000):
        x = rng.randrange(W)
        y = rng.randrange(H)
        c = (255, 246, 226) if rng.random() < 0.5 else (70, 44, 28)
        blend(x, y, c, rng.uniform(0.03, 0.09))
    for y in range(H):
        for x in range(0, W, 2):
            d = math.hypot(x - 512, y - 512) / 724
            if d > 0.72:
                a = min(0.30, (d - 0.72) * 0.85)
                blend(x, y, (52, 30, 20), a)
                blend(x + 1, y, (52, 30, 20), a)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(buf[y * W * 3:(y + 1) * W * 3])
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    background()
    cat()
    mug_and_spill()
    finish()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
