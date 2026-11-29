"""ruler face texture: 20 cm, 200 px per cm, mm ticks, numbers each cm (Montserrat)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
PX, CM, HGT = 200, 20, 700
im = Image.new('RGB', (PX * CM + 200, HGT), (238, 236, 228))
d = ImageDraw.Draw(im)
f = ImageFont.truetype(str(ROOT / 'assets' / 'fonts' / 'Montserrat.ttf'), 70)
f.set_variation_by_name('SemiBold')
x0 = 100
for mm in range(CM * 10 + 1):
    x = x0 + mm * PX / 10
    L = 230 if mm % 10 == 0 else (150 if mm % 5 == 0 else 95)
    w = 7 if mm % 10 == 0 else 5
    d.rectangle([x - w / 2, 0, x + w / 2, L], fill=(25, 25, 28))
    if mm % 10 == 0:
        s = str(mm // 10)
        bb = d.textbbox((0, 0), s, font=f)
        d.text((x - (bb[2] - bb[0]) / 2 - bb[0], 260), s, font=f, fill=(25, 25, 28))
d.text((x0 + 30, HGT - 120), 'cm', font=f, fill=(60, 60, 66))
im.save(ROOT / 'kinesin' / 'assets' / 'ruler.png')
print(im.size)
