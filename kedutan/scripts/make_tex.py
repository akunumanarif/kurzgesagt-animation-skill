"""Textures for 'Kedutan': two calendar pages + an eye chart (Snellen-style)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = str(ROOT.parent / 'assets' / 'fonts' / 'Montserrat.ttf')
OUT = ROOT / 'assets'


def font(sz, w=800):
    f = ImageFont.truetype(FONT, sz)
    try:
        f.set_variation_by_axes([w])
    except Exception:
        pass
    return f


def calendar(month, first_dow, days, path, head='#e8464b'):
    W, H = 1400, 1600
    im = Image.new('RGB', (W, H), '#fbf7ef')
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 300], fill=head)
    d.text((W / 2, 160), month, font=font(150, 900), fill='white', anchor='mm')
    names = ['MIN', 'SEN', 'SEL', 'RAB', 'KAM', 'JUM', 'SAB']
    x0, y0, cw, ch = 60, 340, (W - 120) / 7, 200
    for i, n in enumerate(names):
        d.text((x0 + cw * (i + 0.5), y0 + 40), n, font=font(46, 800), fill='#e8464b' if i == 0 else '#555')
    for k in range(days):
        c = (first_dow + k) % 7
        r = (first_dow + k) // 7
        x, y = x0 + cw * c, y0 + 100 + ch * r
        d.rectangle([x + 6, y + 6, x + cw - 6, y + ch - 6], outline='#ddd3c4', width=4)
        d.text((x + cw / 2, y + ch / 2), str(k + 1), font=font(80, 700), fill='#e8464b' if c == 0 else '#333',
               anchor='mm')
    im.save(path)


def eye_chart(path):
    W, H = 900, 1400
    im = Image.new('RGB', (W, H), '#ffffff')
    d = ImageDraw.Draw(im)
    rows = ['E', 'F P', 'T O Z', 'L P E D', 'P E C F D', 'E D F C Z P', 'F E L O P Z D']
    y = 70
    for i, r in enumerate(rows):
        sz = int(260 / (1.45 ** i))
        d.text((W / 2, y + sz / 2), r, font=font(sz, 700), fill='#111', anchor='mm')
        y += sz + 40
    d.rectangle([10, 10, W - 10, H - 10], outline='#cfcfcf', width=8)
    im.save(path)


OUT.mkdir(exist_ok=True)
calendar('MARET', 3, 31, OUT / 'cal_1.png')
calendar('APRIL', 6, 30, OUT / 'cal_2.png', head='#3a86c8')
eye_chart(OUT / 'eye_chart.png')
print('ok')
