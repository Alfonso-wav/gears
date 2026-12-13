"""
GEARS — composes the social preview web/public/og.png (1200 x 630) from the chip render.

python blender/compose_og.py <chip.png>     (chip.png from render_og.py; needs Pillow)
Same look as the site: light radial background, faint blue drafting grid, the wordmark with the blue A.
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1200, 630
ACCENT, INK, INK2, MUTED = (47, 107, 255), (15, 28, 46), (60, 74, 93), (123, 135, 150)
FONTS = r"C:\Windows\Fonts"
font = lambda name, size: ImageFont.truetype(os.path.join(FONTS, name), size)

# background: white centre fading to the site's cool grey, plus the 48 px grid
bg = Image.new("RGB", (W, H), (232, 237, 244))
glow = Image.new("L", (W, H), 0)
ImageDraw.Draw(glow).ellipse((W * 0.25, -H * 0.35, W * 1.25, H * 1.25), fill=255)
glow = glow.filter(ImageFilter.GaussianBlur(170))
bg = Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), bg, glow)
grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
g = ImageDraw.Draw(grid)
for x in range(0, W, 48):
    g.line([(x, 0), (x, H)], fill=(*ACCENT, 14))
for y in range(0, H, 48):
    g.line([(0, y), (W, y)], fill=(*ACCENT, 14))
img = Image.alpha_composite(bg.convert("RGBA"), grid)

# the exploded chip on the right
chip = Image.open(sys.argv[1]).convert("RGBA")
ch = 600
chip = chip.resize((round(chip.width * ch / chip.height), ch), Image.LANCZOS)
cx, cy = W - chip.width - 10, (H - ch) // 2 + 6
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(shadow).ellipse((cx + chip.width * 0.2, cy + ch * 0.86, cx + chip.width * 0.86, cy + ch * 0.99),
                               fill=(27, 42, 68, 70))
img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(22)))
img.alpha_composite(chip, (cx, cy))

# text on the left
d = ImageDraw.Draw(img)
x0 = 72
d.text((x0, 168), "ORDENADOR  ›  PROCESADOR  ›  CHIPLET  ›  TRANSISTOR", font=font("consola.ttf", 15), fill=ACCENT)
big = font("segoeuib.ttf", 112)
x = x0
for ch_ in "GEARS":
    d.text((x, 200), ch_, font=big, fill=ACCENT if ch_ == "A" else INK)
    x += d.textlength(ch_, font=big) + 14  # wide tracking, like the hero
sub = font("seguisb.ttf", 30)
d.text((x0, 352), "Cómo funciona un ordenador,", font=sub, fill=INK2)
d.text((x0, 392), "pieza a pieza.", font=sub, fill=INK2)
d.text((x0, 456), "Vista explosionada 3D · cuatro niveles de zoom", font=font("segoeui.ttf", 20), fill=MUTED)
d.line([(x0, 520), (x0, 548)], fill=ACCENT, width=2)
d.text((x0 + 14, 524), "alfonso-wav.github.io/gears", font=font("consola.ttf", 16), fill=MUTED)

out = os.path.join(ROOT, "web", "public", "og.png")
img.convert("RGB").save(out, optimize=True)
print("OG_OK", out, os.path.getsize(out) // 1024, "KB")
