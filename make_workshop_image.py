#!/usr/bin/env python3
"""Generate the 512x512 Steam Workshop cover from the supplied Splash card art."""

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
CARD = Path(r"C:\Users\xlium\.workbuddy-ai\clipboard-images\clipboard-2026-12-30T19-56-10-785Z-9ffa48d8.webp")
OUT = ROOT / "workshop-cover.png"
S = 2  # draw at 2x for anti-aliasing
W = H = 512 * S

FONT_TITLE = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_CJK = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_BODY = r"C:\Windows\Fonts\arialbd.ttf"


def font(path, size):
    return ImageFont.truetype(path, size * S)


def fit_font(path, text, max_size, max_width):
    for size in range(max_size, 10, -1):
        f = font(path, size)
        box = ImageDraw.Draw(Image.new("RGB", (1, 1))).textbbox((0, 0), text, font=f)
        if box[2] - box[0] <= max_width * S:
            return f
    return font(path, 10)


def centered(draw, text, y_logical, fnt, fill, stroke_width=0, stroke_fill=None):
    box = draw.textbbox((0, 0), text, font=fnt, stroke_width=stroke_width)
    x = (W - (box[2] - box[0])) // 2 - box[0]
    draw.text((x, y_logical * S), text, font=fnt, fill=fill,
              stroke_width=stroke_width, stroke_fill=stroke_fill)
    return box[3] - box[1]


def main():
    # Radial purple background echoing Splash's card art
    img = Image.new("RGB", (W, H))
    px = img.load()
    cx, cy = W * 0.5, H * 0.47
    max_r = math.hypot(W * 0.62, H * 0.62)
    for y in range(H):
        for x in range(W):
            t = min(1.0, math.hypot(x - cx, y - cy) / max_r) ** 0.85
            px[x, y] = (int(58 * (1 - t) + 15 * t),
                        int(22 * (1 - t) + 8 * t),
                        int(106 * (1 - t) + 34 * t))

    # Splash swirl rings behind the card
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    colors = [(62, 231, 240, 140), (224, 64, 251, 120), (138, 79, 255, 140)]
    for i in range(9):
        rx = (180 + i * 34) * S
        ry = (68 + i * 15) * S
        box = (cx - rx, cy + 30 * S - ry, cx + rx, cy + 30 * S + ry)
        col = colors[i % len(colors)]
        od.arc(box, start=195 + i * 11, end=345 + i * 11, fill=col, width=5 * S)
        od.arc(box, start=15 + i * 11, end=165 + i * 11,
               fill=(col[0], col[1], col[2], col[3] // 2), width=3 * S)
    for dx, dy, rr, col in [
        (-340, 250, 9, (62, 231, 240, 190)), (330, 270, 7, (224, 64, 251, 180)),
        (-300, 620, 6, (224, 64, 251, 160)), (310, 640, 10, (62, 231, 240, 170)),
        (-380, 480, 5, (255, 200, 90, 180)), (370, 460, 6, (255, 200, 90, 180)),
    ]:
        od.ellipse((cx + dx * S - rr * S, cy + dy * S - rr * S,
                    cx + dx * S + rr * S, cy + dy * S + rr * S), fill=col)
    overlay = overlay.filter(ImageFilter.GaussianBlur(1.2 * S))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)
    d = ImageDraw.Draw(img)

    # Header: auto-fitted so nothing clips
    title = "SPLASH NO OSTY"
    centered(d, title, 16, fit_font(FONT_TITLE, title, 48, 472), (255, 214, 110),
             stroke_width=3 * S, stroke_fill=(45, 16, 66))
    centered(d, "飞溅去除奥提斯卡 · 预测兼容", 72,
             fit_font(FONT_CJK, "飞溅去除奥提斯卡 · 预测兼容", 23, 472),
             (235, 226, 255), stroke_width=1 * S, stroke_fill=(30, 12, 50))

    # Card with soft shadow and gold rim
    card = Image.open(CARD).convert("RGBA")
    card_h = 294 * S
    card_w = int(card_h * card.width / card.height)
    card = card.resize((card_w, card_h), Image.Resampling.LANCZOS)
    card_x = (W - card_w) // 2
    card_y = 114 * S

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (card_x + 6 * S, card_y + 10 * S, card_x + card_w + 6 * S, card_y + card_h + 10 * S),
        radius=18 * S, fill=(0, 0, 0, 170))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12 * S))
    img = Image.alpha_composite(img, shadow)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((card_x - 4 * S, card_y - 4 * S,
                         card_x + card_w + 4 * S, card_y + card_h + 4 * S),
                        radius=16 * S, outline=(255, 199, 92, 215), width=3 * S)
    img.alpha_composite(card, (card_x, card_y))

    # "100% RNG" badge at card top-right
    bx, by, br = card_x + card_w - 2 * S, card_y + 14 * S, 38 * S
    d.ellipse((bx - br, by - br, bx + br, by + br), fill=(24, 150, 120, 255),
              outline=(210, 255, 235, 255), width=3 * S)
    for text, dy_off, f in [("100%", -20, font(FONT_BODY, 20)), ("RNG", 4, font(FONT_BODY, 14))]:
        bb = d.textbbox((0, 0), text, font=f)
        d.text((bx - (bb[2] - bb[0]) / 2, by + dy_off * S), text, font=f, fill=(255, 255, 255))

    # Bottom parity banner (clear of the card)
    pill = (34 * S, 422 * S, 478 * S, 496 * S)
    d.rounded_rectangle(pill, radius=18 * S, fill=(16, 11, 34, 232),
                        outline=(62, 231, 240, 225), width=3 * S)
    # Vector checkmark (no font dependency)
    cx0, cy0 = 68 * S, 459 * S
    d.line([(cx0 - 11 * S, cy0), (cx0 - 3 * S, cy0 + 8 * S),
            (cx0 + 12 * S, cy0 - 10 * S)], fill=(125, 248, 225, 255), width=5 * S, joint="curve")
    line1 = "RandomForeseer RNG Parity"
    f1 = fit_font(FONT_BODY, line1, 26, 358)
    bb = d.textbbox((0, 0), line1, font=f1)
    d.text((88 * S, 436 * S + (24 * S - (bb[3] - bb[1])) // 2), line1,
           font=f1, fill=(125, 248, 225))
    line2 = "12 Osty-only attacks excluded · Same shuffle"
    centered(d, line2, 468, fit_font(FONT_BODY, line2, 16, 424), (222, 215, 245))

    final = img.convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    final.save(OUT, "PNG", optimize=True)
    print(f"+ wrote {OUT} ({final.size[0]}x{final.size[1]})")


if __name__ == "__main__":
    main()
