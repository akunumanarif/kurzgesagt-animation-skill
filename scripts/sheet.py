"""contact sheet: sheet.py OUT.jpg scale files..."""
import sys
from PIL import Image, ImageDraw
out, s, fs = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
w, h = Image.open(fs[0]).size
tw, th = int(w * s), int(h * s)
sheet = Image.new('RGB', (tw * len(fs), th + 22), 'black')
d = ImageDraw.Draw(sheet)
for i, f in enumerate(fs):
    sheet.paste(Image.open(f).convert('RGB').resize((tw, th)), (i * tw, 22))
    d.text((i * tw + 4, 4), f.split('/')[-1][:18], fill='white')
sheet.save(out, quality=85)
