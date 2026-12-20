"""Regenerates the PNG images in assets/ from the COMSATS logo and the Sahiwal campus photo.

Needs Pillow (pip install pillow). The application itself does NOT need Pillow -
the finished PNG files are already included, this script is only for re-designing them.

    py build_assets.py
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")
SRC = os.path.join(OUT, "source")
os.makedirs(OUT, exist_ok=True)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


PURPLE_DARK, PURPLE, BLUE_DEEP, BLUE = (hexrgb(c) for c in ("#1E0F42", "#4B2A8C", "#173E8F", "#2B86E8"))

# --------------------------------------------------------------------------- logo
logo_src = Image.open(os.path.join(SRC, "comsats_logo.jpg")).convert("RGB")
# the seal is a circle: cut it out so its white lettering/globe stay white and the corners become transparent
S = 4
mask = Image.new("L", (logo_src.width * S, logo_src.height * S), 0)
cx, cy, r = 112.5 * S, 113.5 * S, 99.5 * S
ImageDraw.Draw(mask).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
mask = mask.resize(logo_src.size, Image.LANCZOS)
seal = logo_src.convert("RGBA")
seal.putalpha(mask)
seal = seal.crop((12, 14, 214, 214))
for name, px in (("logo_160", 160), ("logo_96", 96), ("logo_44", 44)):
    seal.resize((px, px), Image.LANCZOS).save(os.path.join(OUT, name + ".png"))


def watermark(size, opacity):
    """White silhouette of the seal (used faintly on dark backgrounds)."""
    big = seal.resize((size, size), Image.LANCZOS)
    lum = big.convert("L").filter(ImageFilter.GaussianBlur(1.0))
    a = lum.point(lambda v: int(v * opacity))
    a = ImageChops.multiply(a, big.getchannel("A"))
    wm = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    wm.putalpha(a)
    return wm


# --------------------------------------------------------------------------- campus
campus = Image.open(os.path.join(SRC, "sahiwal_campus.jpg")).convert("RGB")
W0, H0 = campus.size
alpha = Image.new("L", campus.size, 255)
cp, ap = campus.load(), alpha.load()
for x in range(W0):                      # remove the plain white sky, column by column
    for y in range(H0):
        if min(cp[x, y]) >= 247:
            ap[x, y] = 0
        else:
            break
alpha = alpha.filter(ImageFilter.GaussianBlur(1.3))
campus_rgba = campus.convert("RGBA")
campus_rgba.putalpha(alpha)
campus_rgba = campus_rgba.crop(campus_rgba.getbbox())


def tinted_campus(width, tint, strength, fade_top=0.35, fade_side=0.0, max_alpha=255):
    img = campus_rgba.resize((width, round(campus_rgba.height * width / campus_rgba.width)), Image.LANCZOS)
    rgb = Image.blend(img.convert("RGB"), Image.new("RGB", img.size, tint), strength)
    a = img.getchannel("A")
    fade = Image.new("L", img.size, 255)
    d = ImageDraw.Draw(fade)
    n = max(1, int(img.height * fade_top))
    for y in range(n):                    # fade the roofline into the background
        d.line((0, y, img.width, y), fill=int(255 * (y / n) ** 1.2))
    if fade_side:                         # soften the left and right edges of the photo
        m = int(img.width * fade_side)
        side = Image.new("L", img.size, 255)
        sd = ImageDraw.Draw(side)
        for x in range(m):
            v = int(255 * (x / m) ** 1.3)
            sd.line((x, 0, x, img.height), fill=v)
            sd.line((img.width - 1 - x, 0, img.width - 1 - x, img.height), fill=v)
        fade = ImageChops.multiply(fade, side)
    a = ImageChops.multiply(a, fade).point(lambda v: v * max_alpha // 255)
    out = rgb.convert("RGBA")
    out.putalpha(a)
    return out


def rings(img, cx, cy, radii, alpha_, width=2):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for rr in radii:
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(255, 255, 255, alpha_), width=width)
    for k in (-0.55, -0.28, 0, 0.28, 0.55):
        rx = max(6, int(radii[-1] * (1 - abs(k))))
        d.ellipse((cx - rx * 0.55, cy - radii[-1], cx + rx * 0.55, cy + radii[-1]),
                  outline=(255, 255, 255, alpha_ // 2), width=1)
    img.alpha_composite(layer)


# --------------------------------------------------------------------------- login background
W, H = 1920, 1200
bg = Image.new("RGB", (W, H))
px = bg.load()
for y in range(H):
    for x in range(W):
        t = min(1.0, max(0.0, (x / W) * 0.45 + (y / H) * 0.55))
        px[x, y] = lerp(PURPLE_DARK, PURPLE, t * 2) if t < 0.5 else lerp(PURPLE, BLUE_DEEP, (t - 0.5) * 2)
bg = bg.convert("RGBA")
# purple -> blue glow behind the cards
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(glow).ellipse((W * .60, -H * .20, W * 1.15, H * .50), fill=BLUE + (110,))
ImageDraw.Draw(glow).ellipse((-W * .15, H * .05, W * .35, H * .75), fill=(150, 90, 230, 70))
bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
rings(bg, int(W * .80), int(H * .30), [160, 270, 390, 520, 660, 810], 20)
bg.alpha_composite(watermark(620, 0.10), (int(W * .80) - 310, int(H * .30) - 310))
campus_band = tinted_campus(1900, (50, 30, 130), 0.45, fade_top=0.5, fade_side=0.22)
bg.alpha_composite(campus_band, ((W - campus_band.width) // 2, H - campus_band.height))
bg.convert("RGB").save(os.path.join(OUT, "login_bg.png"), optimize=True)

# --------------------------------------------------------------------------- page banner overlay (transparent)
BW, BH = 1500, 100
b = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
band = tinted_campus(620, (40, 30, 120), 0.35, fade_top=0.0, fade_side=0.55, max_alpha=170)
b.alpha_composite(band.crop((0, max(0, band.height - BH), band.width, band.height)), (BW - 640, BH - min(BH, band.height)))
rings(b, BW - 120, BH // 2, [34, 64, 98, 136], 30)
b.alpha_composite(watermark(120, 0.22), (BW - 120 - 60, BH // 2 - 60))
b.save(os.path.join(OUT, "banner.png"), optimize=True)

# --------------------------------------------------------------------------- sidebar watermark (transparent)
SW, SH = 250, 300
s = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
rings(s, SW // 2, SH - 70, [50, 90, 130, 175], 26)
s.alpha_composite(watermark(150, 0.22), (SW // 2 - 75, SH - 70 - 75))
s.save(os.path.join(OUT, "sidebar.png"), optimize=True)
print("assets written to", OUT)
