#!/usr/bin/env python3
"""Night Shift Operator: Retro-Futuristic Mission Patch.

Pure standard library. Renders a 1024x1024 PNG mission patch with a
hand-rolled rasteriser (2x supersampling) and PNG encoder.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS

# Limited retro palette
NAVY_DEEP = (7, 22, 43)
NAVY = (13, 36, 68)
NAVY_MID = (20, 54, 94)
CREAM = (246, 232, 196)
CREAM_DIM = (222, 203, 158)
ORANGE = (232, 106, 44)
ORANGE_DARK = (190, 74, 28)
TEAL = (31, 154, 138)
TEAL_LIGHT = (64, 196, 178)
AMBER = (255, 181, 46)
INK = (8, 26, 48)

buf = bytearray(SW * SH * 3)


def put(x, y, color):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(color)


def fill_all(color):
    row = bytes(color) * SW
    for y in range(SH):
        buf[y * SW * 3:(y + 1) * SW * 3] = row


def s(v):
    return int(round(v * SS))


def fill_rect(x0, y0, x1, y1, color, clip=None):
    for y in range(s(y0), s(y1)):
        for x in range(s(x0), s(x1)):
            if clip and not clip(x / SS, y / SS):
                continue
            put(x, y, color)


def fill_circle(cx, cy, r, color, clip=None):
    x0, x1 = s(cx - r), s(cx + r)
    y0, y1 = s(cy - r), s(cy + r)
    r2 = (r * SS) ** 2
    ccx, ccy = cx * SS, cy * SS
    for y in range(y0, y1 + 1):
        dy = y - ccy
        for x in range(x0, x1 + 1):
            dx = x - ccx
            if dx * dx + dy * dy <= r2:
                if clip and not clip(x / SS, y / SS):
                    continue
                put(x, y, color)


def ring(cx, cy, r_out, r_in, color, clip=None):
    x0, x1 = s(cx - r_out), s(cx + r_out)
    y0, y1 = s(cy - r_out), s(cy + r_out)
    ro2, ri2 = (r_out * SS) ** 2, (r_in * SS) ** 2
    ccx, ccy = cx * SS, cy * SS
    for y in range(y0, y1 + 1):
        dy = y - ccy
        for x in range(x0, x1 + 1):
            d2 = (x - ccx) ** 2 + dy * dy
            if ri2 <= d2 <= ro2:
                if clip and not clip(x / SS, y / SS):
                    continue
                put(x, y, color)


def fill_ellipse(cx, cy, rx, ry, color, clip=None):
    for y in range(s(cy - ry), s(cy + ry) + 1):
        for x in range(s(cx - rx), s(cx + rx) + 1):
            nx = (x / SS - cx) / rx
            ny = (y / SS - cy) / ry
            if nx * nx + ny * ny <= 1.0:
                if clip and not clip(x / SS, y / SS):
                    continue
                put(x, y, color)


def fill_polygon(points, color, clip=None):
    ys = [p[1] for p in points]
    y0, y1 = s(min(ys)), s(max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        fy = y / SS
        nodes = []
        for i in range(n):
            x_a, y_a = points[i]
            x_b, y_b = points[(i + 1) % n]
            if (y_a <= fy < y_b) or (y_b <= fy < y_a):
                nodes.append(x_a + (fy - y_a) / (y_b - y_a) * (x_b - x_a))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(s(nodes[i]), s(nodes[i + 1]) + 1):
                if clip and not clip(x / SS, fy):
                    continue
                put(x, y, color)


def thick_line(x0, y0, x1, y1, width, color, clip=None):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color, clip)


def sparkle(cx, cy, r, color, clip=None):
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.22
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    fill_polygon(pts, color, clip)


# ---- chunky 5x7 bitmap font (only the letters we need) ----
FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    ' ': ["00000"] * 7,
}


def text_width(text, cell, tracking):
    return len(text) * (5 * cell + tracking) - tracking


def draw_text(text, cx, top, cell, tracking, color, shadow=None):
    total = text_width(text, cell, tracking)
    x = cx - total / 2
    for ch in text:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == '1':
                    px = x + col_i * cell
                    py = top + row_i * cell
                    if shadow:
                        fill_rect(px + cell * 0.35, py + cell * 0.35,
                                  px + cell * 1.35, py + cell * 1.35, shadow)
                    # slightly inset blocks keep the screen-print grid feel
                    fill_rect(px, py, px + cell, py + cell, color)
        x += 5 * cell + tracking


def orbit_arc(cx, cy, rx, ry, rot_deg, t0, t1, width, color, clip=None):
    rot = math.radians(rot_deg)
    steps = 900
    for i in range(steps + 1):
        t = t0 + (t1 - t0) * i / steps
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        x = cx + ex * math.cos(rot) - ey * math.sin(rot)
        y = cy + ex * math.sin(rot) + ey * math.cos(rot)
        fill_circle(x, y, width / 2, color, clip)


def draw():
    fill_all(NAVY_DEEP)
    # faint background dot grid outside the patch (screen-print texture)
    for gy in range(28, 1024, 56):
        for gx in range(28, 1024, 56):
            if math.hypot(gx - 512, gy - 512) > 492:
                fill_circle(gx, gy, 3, NAVY_MID)

    cx = cy = 512
    # ---- patch body: cream rim, orange band, navy field ----
    fill_circle(cx, cy, 478, CREAM)
    fill_circle(cx, cy, 462, ORANGE)
    fill_circle(cx, cy, 428, CREAM)
    fill_circle(cx, cy, 414, NAVY)

    def inside(x, y):
        return math.hypot(x - cx, y - cy) <= 414

    # stitch dashes on the orange band
    for i in range(72):
        ang = 2 * math.pi * i / 72
        if i % 2 == 0:
            x = cx + 445 * math.cos(ang)
            y = cy + 445 * math.sin(ang)
            fill_circle(x, y, 6, CREAM)
    # small rivets on cream inner ring
    for i in range(4):
        ang = math.pi / 4 + i * math.pi / 2
        fill_circle(cx + 421 * math.cos(ang), cy + 421 * math.sin(ang), 5, ORANGE_DARK)

    # ---- stars in the field ----
    stars = [(250, 250, 16, CREAM), (760, 220, 20, AMBER), (830, 400, 13, CREAM),
             (205, 470, 12, TEAL_LIGHT), (690, 150, 11, CREAM), (330, 165, 11, AMBER),
             (845, 590, 11, AMBER), (180, 620, 10, CREAM)]
    for sx, sy, sr, sc in stars:
        sparkle(sx, sy, sr, sc, inside)
    for sx, sy in [(300, 330), (720, 320), (800, 500), (235, 560), (640, 205), (420, 140)]:
        fill_circle(sx, sy, 5, CREAM, inside)

    # ---- crescent moon, upper left behind the operator ----
    fill_circle(392, 372, 205, CREAM, inside)
    fill_circle(468, 330, 182, NAVY, inside)
    # crater dots on the crescent
    for mx, my, mr in [(268, 300, 14), (240, 400, 10), (292, 478, 12)]:
        fill_circle(mx, my, mr, CREAM_DIM, inside)

    # ---- orbit ring (back half) ----
    orbit_arc(512, 468, 348, 118, -16, math.pi, 2 * math.pi, 15, TEAL, inside)
    orbit_arc(512, 468, 348, 118, -16, math.pi, 2 * math.pi, 5, TEAL_LIGHT, inside)

    # ---- shoulders / torso ----
    fill_polygon([(352, 792), (388, 668), (636, 668), (672, 792)], TEAL, inside)
    fill_polygon([(352, 792), (388, 668), (440, 668), (428, 792)], TEAL_LIGHT, inside)
    # shoulder pads
    fill_circle(392, 684, 26, ORANGE, inside)
    fill_circle(632, 684, 26, ORANGE, inside)
    fill_circle(392, 684, 11, AMBER, inside)
    fill_circle(632, 684, 11, AMBER, inside)
    # chest console panel + lights
    fill_rect(452, 692, 572, 772, NAVY_DEEP, inside)
    fill_rect(452, 692, 572, 700, AMBER, inside)
    for i, lc in enumerate([AMBER, ORANGE, TEAL_LIGHT, CREAM]):
        fill_circle(478 + i * 24, 726, 8, lc, inside)
    for i in range(3):
        fill_rect(470, 744 + i * 9, 554 - i * 22, 748 + i * 9, TEAL_LIGHT, inside)

    # neck
    fill_rect(472, 618, 552, 682, ORANGE, inside)
    for i in range(3):
        fill_rect(472, 632 + i * 14, 552, 638 + i * 14, ORANGE_DARK, inside)

    # ---- robot operator head ----
    # dome: cream shell, navy face
    fill_circle(512, 452, 196, CREAM, inside)
    fill_rect(316, 452, 708, 636, CREAM, inside)
    fill_circle(512, 452, 172, NAVY_MID, inside)
    fill_rect(340, 452, 684, 612, NAVY_MID, inside)
    # face screen
    fill_circle(512, 466, 146, NAVY_DEEP, inside)
    fill_rect(366, 466, 658, 592, NAVY_DEEP, inside)
    # dome highlight stripe
    orbit_arc(512, 452, 184, 184, 0, math.pi * 1.12, math.pi * 1.52, 14, ORANGE, inside)

    # antenna with star
    thick_line(512, 268, 512, 196, 13, CREAM, inside)
    fill_circle(512, 262, 17, ORANGE, inside)
    sparkle(512, 168, 42, AMBER, inside)
    fill_circle(512, 168, 11, CREAM, inside)

    # glowing amber eyes (halo + core)
    for ex in (448, 576):
        fill_circle(ex, 472, 40, (120, 74, 16), inside)
        fill_circle(ex, 472, 29, AMBER, inside)
        fill_circle(ex, 472, 13, CREAM, inside)
    # brow bar
    fill_rect(404, 416, 620, 430, TEAL, inside)
    fill_circle(512, 423, 10, AMBER, inside)
    # mouth grille
    for i in range(5):
        fill_rect(452 + i * 26, 548, 466 + i * 26, 578, TEAL_LIGHT, inside)
    # cheek lights
    fill_circle(402, 540, 10, ORANGE, inside)
    fill_circle(622, 540, 10, ORANGE, inside)

    # ear discs, drawn over the shell edge like headset cups
    for ex in (318, 706):
        fill_circle(ex, 486, 40, ORANGE, inside)
        fill_circle(ex, 486, 19, AMBER, inside)
        fill_circle(ex, 486, 8, NAVY_DEEP, inside)

    # ---- orbit ring (front sweep) + little planet ----
    orbit_arc(512, 468, 348, 118, -16, 0, math.pi, 15, TEAL, inside)
    orbit_arc(512, 468, 348, 118, -16, 0, math.pi, 5, TEAL_LIGHT, inside)
    # planet sitting on the front-right of the ring
    rot = math.radians(-16)
    t = math.radians(38)
    ex, ey = 348 * math.cos(t), 118 * math.sin(t)
    px = 512 + ex * math.cos(rot) - ey * math.sin(rot)
    py = 468 + ex * math.sin(rot) + ey * math.cos(rot)
    fill_circle(px, py, 30, ORANGE, inside)
    fill_circle(px - 9, py - 9, 11, AMBER, inside)
    ring(px, py, 44, 37, CREAM, inside)

    # ---- horizon ticks above the banner ----
    for i in range(9):
        tx = 252 + i * 65
        fill_rect(tx, 806, tx + 34, 813, TEAL_LIGHT, inside)

    # ---- banner ribbon ----
    fill_polygon([(150, 838), (874, 838), (842, 922), (182, 922)], ORANGE, None)
    fill_polygon([(150, 838), (874, 838), (862, 868), (162, 868)], ORANGE_DARK, None)
    # ribbon fold tails
    fill_polygon([(150, 838), (196, 880), (182, 922), (118, 900), (140, 868)], ORANGE_DARK, None)
    fill_polygon([(874, 838), (828, 880), (842, 922), (906, 900), (884, 868)], ORANGE_DARK, None)
    # cream keylines on banner, clear of the lettering
    thick_line(186, 847, 838, 847, 4, CREAM)
    thick_line(210, 914, 814, 914, 4, CREAM)

    draw_text("NIGHT SHIFT", 512, 853, 8.0, 9, CREAM, shadow=INK)

    # ---- OPERATOR under the banner, inside the patch foot ----
    # (banner bottom is 922; patch field ends ~926 at centre, so this
    #  line sits on the orange/cream rim zone -- instead place it as a
    #  small tag overlapping the banner's lower edge centre)
    fill_rect(362, 918, 662, 966, NAVY_DEEP)
    fill_rect(362, 918, 662, 924, TEAL)
    draw_text("OPERATOR", 512, 928, 4.4, 8, CREAM)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * W + x) * 3
            n = SS * SS
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw()
    size = write_png(os.path.join(out_dir, "entry.png"), downsample())
    print(f"wrote {os.path.join(out_dir, 'entry.png')} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
