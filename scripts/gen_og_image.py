#!/usr/bin/env python3
"""
Generate the Open Graph preview image at frontend/public/og-image.png.

The site declares https://pdfsheetly.vip/og-image.png in its Open Graph and
Twitter card metadata, but the file was never created - so every share
preview (Reddit, Product Hunt, Slack, LinkedIn, X) rendered without a
picture.  Googlebot also requested it and got a 404.

1200x630 is the size both Open Graph and Twitter's summary_large_image
card expect.  No third-party dependencies: the PNG is written by hand.
"""
import os
import struct
import zlib

W, H = 1200, 630

# Palette
BG_TOP = (12, 16, 26)        # near-black navy
BG_BOTTOM = (24, 34, 54)     # lighter navy at the bottom
ACCENT = (56, 189, 248)      # sky-400
ACCENT_DIM = (37, 99, 235)   # blue-600
GREEN = (52, 211, 153)       # emerald-400
WHITE = (248, 250, 252)
GREY = (148, 163, 184)

# 5x7 bitmap font for the few glyphs we need.
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "$": ["00100", "01111", "10100", "01110", "00101", "11110", "00100"],
    " ": ["00000"] * 7,
}

GW, GH = 5, 7


def new_canvas():
    return [[(0, 0, 0) for _ in range(W)] for _ in range(H)]


def fill_gradient(px):
    for y in range(H):
        t = y / (H - 1)
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t)
        for x in range(W):
            px[y][x] = (r, g, b)


def rect(px, x0, y0, x1, y1, color, alpha=1.0):
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W, int(x1)), min(H, int(y1))
    if alpha >= 1.0:
        for y in range(y0, y1):
            row = px[y]
            for x in range(x0, x1):
                row[x] = color
        return
    for y in range(y0, y1):
        row = px[y]
        for x in range(x0, x1):
            br, bg, bb = row[x]
            row[x] = (
                int(br + (color[0] - br) * alpha),
                int(bg + (color[1] - bg) * alpha),
                int(bb + (color[2] - bb) * alpha),
            )


def text_width(s, scale, tracking=1):
    return len(s) * (GW + tracking) * scale - tracking * scale


def draw_text(px, s, x, y, scale, color, tracking=1):
    """Draw uppercase text with the built-in bitmap font."""
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(
                        px,
                        cx + gx * scale,
                        y + gy * scale,
                        cx + (gx + 1) * scale,
                        y + (gy + 1) * scale,
                        color,
                    )
        cx += (GW + tracking) * scale
    return cx


def rounded_rect(px, x0, y0, x1, y1, radius, color, alpha=1.0):
    rect(px, x0 + radius, y0, x1 - radius, y1, color, alpha)
    rect(px, x0, y0 + radius, x1, y1 - radius, color, alpha)
    for cx, cy in (
        (x0 + radius, y0 + radius),
        (x1 - radius, y0 + radius),
        (x0 + radius, y1 - radius),
        (x1 - radius, y1 - radius),
    ):
        for dy in range(-radius, radius):
            for dx in range(-radius, radius):
                if dx * dx + dy * dy <= radius * radius:
                    rect(px, cx + dx, cy + dy, cx + dx + 1, cy + dy + 1, color, alpha)


def write_png(path, px):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter type 0
        for x in range(W):
            raw.extend(px[y][x])

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")

    with open(path, "wb") as f:
        f.write(png)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "..", "frontend", "public", "og-image.png")
    out = os.path.normpath(out)

    px = new_canvas()
    fill_gradient(px)

    # Accent glow behind the headline.
    for i in range(28):
        a = 0.028 * (1 - i / 28)
        rounded_rect(px, 60 - i, 70 - i, 1140 + i, 340 + i, 48 + i, ACCENT_DIM, a)

    # Accent bar next to the wordmark.
    rounded_rect(px, 80, 112, 90, 152, 5, ACCENT)

    # Wordmark.
    draw_text(px, "SHEETHUB", 116, 116, 5, ACCENT)

    # Headline, two lines.
    draw_text(px, "BANK STATEMENT", 112, 186, 7, WHITE)
    draw_text(px, "PDF TO EXCEL", 112, 186 + 7 * GH + 18, 7, WHITE)

    # Sub-line.
    draw_text(px, "WITH THE TOTALS VERIFIED", 114, 186 + 14 * GH + 46, 3, GREY)

    # Balance-verified badge.
    bx, by = 700, 470
    rounded_rect(px, bx, by, bx + 388, by + 84, 42, (12, 42, 34), 0.95)
    rounded_rect(px, bx, by, bx + 388, by + 84, 42, GREEN, 0.18)
    # Check mark.
    rect(px, bx + 30, by + 40, bx + 38, by + 56, GREEN)
    rect(px, bx + 38, by + 48, bx + 50, by + 58, GREEN)
    rect(px, bx + 48, by + 26, bx + 56, by + 40, GREEN)
    rect(px, bx + 56, by + 18, bx + 64, by + 32, GREEN)
    draw_text(px, "BALANCE VERIFIED", bx + 84, by + 32, 3, GREEN)

    # Mini table mock on the right - shows what the product does.
    tx, ty, tw = 720, 118, 380
    rounded_rect(px, tx, ty, tx + tw, ty + 232, 14, (16, 24, 40), 0.92)
    rounded_rect(px, tx, ty, tx + tw, ty + 232, 14, (52, 68, 98), 0.55)
    # Header row.
    rounded_rect(px, tx + 16, ty + 16, tx + tw - 16, ty + 52, 6, (34, 48, 76))
    draw_text(px, "DATE", tx + 30, ty + 27, 2, GREY)
    draw_text(px, "AMOUNT", tx + 250, ty + 27, 2, GREY)
    # Rows.
    rows = [
        ("11/05", "PAYROLL", 3600, GREEN),
        ("11/06", "ELECTRIC", 160, (251, 146, 60)),
        ("11/08", "GROCERY", 125, (251, 146, 60)),
        ("11/10", "ATM", 200, (251, 146, 60)),
    ]
    ry = ty + 66
    for date, desc, amount, color in rows:
        draw_text(px, date, tx + 30, ry + 4, 2, (148, 163, 184))
        draw_text(px, desc, tx + 110, ry + 4, 2, (203, 213, 225))
        # Right-aligned amount.
        aw = text_width(str(amount), 2)
        draw_text(px, str(amount), tx + tw - 30 - aw, ry + 4, 2, color)
        rect(px, tx + 20, ry + 30, tx + tw - 20, ry + 31, (30, 41, 59))
        ry += 42
    # Total row.
    rect(px, tx + 20, ry - 2, tx + tw - 20, ry + 1, (60, 78, 110))
    draw_text(px, "BALANCE", tx + 30, ry + 12, 2, WHITE)
    draw_text(px, "9458.76", tx + tw - 30 - text_width("9458.76", 2), ry + 12, 2, GREEN)

    # Footer.
    draw_text(px, "OPENING + CREDITS - DEBITS = CLOSING", 114, 528, 2, (100, 116, 139))
    draw_text(px, "PDFSHEETLY.VIP", 114, 562, 2, ACCENT_DIM)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    write_png(out, px)
    size = os.path.getsize(out)
    print(f"OK  {out}  {W}x{H}  {size:,} bytes")


if __name__ == "__main__":
    main()
