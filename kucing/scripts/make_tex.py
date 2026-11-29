"""Textures for 'Kucing Ngedip Pelan': journal cover, UK flag, warning sign, framed cat photo."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
FONT = str(ROOT.parent / 'assets' / 'fonts' / 'Montserrat.ttf')
OUT = ROOT / 'assets'
OUT.mkdir(exist_ok=True)


def font(sz, w=800):
    f = ImageFont.truetype(FONT, sz)
    try:
        f.set_variation_by_axes([w])
    except Exception:
        pass
    return f


def cat_eye(d, cx, cy, r, open_k=1.0):
    """stylised almond cat eye with slit pupil"""
    pts_top, pts_bot = [], []
    for i in range(41):
        u = i / 40
        x = cx - r * 1.6 + 3.2 * r * u
        h = r * math.sin(math.pi * u) ** 0.8
        pts_top.append((x, cy - h * open_k))
        pts_bot.append((x, cy + h * 0.9))
    poly = pts_top + pts_bot[::-1]
    d.polygon(poly, fill='#d7c23a', outline='#1b1209', width=10)
    
    d.ellipse([cx - r * 0.13, cy - r * 0.5 * open_k - 10, cx + r * 0.13, cy + r * 0.8], fill='#120a04')
    d.ellipse([cx + r * 0.25, cy - r * 0.55, cx + r * 0.5, cy - r * 0.3], fill='white')


def journal():
    W, H = 1100, 1500
    im = Image.new('RGB', (W, H), '#f7f5ef')
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 230], fill='#14365d')
    d.text((70, 115), 'Scientific Reports', font=font(78, 800), fill='white', anchor='lm')
    d.text((W - 70, 115), '2020', font=font(56, 700), fill='#9cc6ff', anchor='rm')
    d.rectangle([70, 300, W - 70, 306], fill='#14365d')
    lines = ['The role of cat eye', 'narrowing movements', 'in cat-human', 'communication']
    for i, s in enumerate(lines):
        d.text((70, 360 + i * 92), s, font=font(70, 800), fill='#1d2430')
    # illustration panel
    d.rounded_rectangle([70, 760, W - 70, 1330], 30, fill='#ffe3c4')
    cat_eye(d, W / 2 - 220, 1045, 120, 0.45)
    cat_eye(d, W / 2 + 220, 1045, 120, 0.45)
    d.text((70, 1400), 'University of Sussex & Portsmouth', font=font(40, 600), fill='#4a5262', anchor='lm')
    im.save(OUT / 'journal.png')


def uk_flag():
    W, H = 1200, 600
    im = Image.new('RGB', (W, H), '#012169')
    d = ImageDraw.Draw(im)
    for a, b in (((0, 0), (W, H)), ((0, H), (W, 0))):
        d.line([a, b], fill='white', width=120)
    for a, b, off in (((0, 0), (W, H), 20), ((0, H), (W, 0), -20)):
        d.line([(a[0], a[1] + off), (b[0], b[1] + off)], fill='#C8102E', width=40)
    d.rectangle([W / 2 - 100, 0, W / 2 + 100, H], fill='white')
    d.rectangle([0, H / 2 - 100, W, H / 2 + 100], fill='white')
    d.rectangle([W / 2 - 60, 0, W / 2 + 60, H], fill='#C8102E')
    d.rectangle([0, H / 2 - 60, W, H / 2 + 60], fill='#C8102E')
    im.save(OUT / 'uk_flag.png')


def warning():
    S = 1024
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tri = [(S / 2, 60), (S - 50, S - 110), (50, S - 110)]
    d.polygon(tri, fill='#ffcc1a')
    inner = [(S / 2, 190), (S - 160, S - 170), (160, S - 170)]
    d.polygon(inner, fill='#e8262f')
    d.text((S / 2, S * 0.6), '!', font=font(480, 900), fill='white', anchor='mm')
    im.save(OUT / 'warning.png')


def photo():
    """framed photo on the sideboard: abstract warm 'cat + owner' doodle"""
    W, H = 600, 760
    im = Image.new('RGB', (W, H), '#f3d9b5')
    d = ImageDraw.Draw(im)
    d.ellipse([120, 330, 480, 760], fill='#e8953f')
    d.ellipse([170, 160, 430, 400], fill='#e8953f')
    d.polygon([(185, 220), (210, 110), (265, 185)], fill='#e8953f')
    d.polygon([(415, 220), (390, 110), (335, 185)], fill='#e8953f')
    for x in (245, 355):
        d.arc([x - 40, 255, x + 40, 300], 200, 340, fill='#3b2210', width=10)
    d.ellipse([285, 310, 315, 330], fill='#e07a80')
    im = im.filter(ImageFilter.GaussianBlur(2))
    im.save(OUT / 'photo.png')


journal()
uk_flag()
warning()
photo()
print('textures ok')
