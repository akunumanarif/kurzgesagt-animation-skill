"""2D textures for 'Kamin': desk scribbles, whiteboard, phone screens (group chat + sticker, mum, friend, REC UI).
Run after 01b_prerender.py to use the rendered face / POV stills (placeholders otherwise)."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets'
OUT.mkdir(exist_ok=True)
HN = '/System/Library/Fonts/HelveticaNeue.ttc'
MARK = '/System/Library/Fonts/MarkerFelt.ttc'
NOTE = '/System/Library/Fonts/Noteworthy.ttc'
MONT = str(ROOT.parent / 'assets' / 'fonts' / 'Montserrat.ttf')
SW, SH = 660, 1440          # phone screen texture


def F(sz, idx=0, path=HN):
    return ImageFont.truetype(path, sz, index=idx)


def FM(sz, w=800):
    f = ImageFont.truetype(MONT, sz)
    try:
        f.set_variation_by_axes([w])
    except Exception:
        pass
    return f


# ------------------------------------------------------------------ desk scribble (transparent)
def desk_scribble():
    W, H = 1240, 900
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rnd = random.Random(4)
    words = [('BAPERAN', 150, (330, 230), -8, (20, 20, 25)), ('CAPER', 120, (920, 300), 10, (160, 25, 30)),
             ('LEBAY!!', 110, (380, 640), 6, (25, 30, 90)), ('cengeng', 95, (900, 690), -12, (20, 20, 25)),
             ('wkwk', 70, (640, 470), 3, (160, 25, 30))]
    for w, sz, (x, y), ang, col in words:
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        f = ImageFont.truetype(MARK, sz, index=1)
        for k in range(3):
            ld.text((x + rnd.uniform(-2, 2), y + rnd.uniform(-2, 2)), w, font=f, fill=col + (235,), anchor='mm')
        layer = layer.rotate(ang, center=(x, y), resample=Image.BICUBIC)
        im = Image.alpha_composite(im, layer)
    d = ImageDraw.Draw(im)
    for i in range(14):                                 # angry scratches
        x0, y0 = rnd.uniform(60, W - 60), rnd.uniform(60, H - 60)
        pts = [(x0 + rnd.uniform(-90, 90), y0 + rnd.uniform(-40, 40)) for _ in range(4)]
        d.line(pts, fill=(20, 20, 25, 170), width=rnd.randint(3, 7), joint='curve')
    # a crude doodle face crying
    cx, cy = 660, 180
    d.ellipse([cx - 55, cy - 55, cx + 55, cy + 55], outline=(20, 20, 25, 230), width=7)
    d.arc([cx - 30, cy + 5, cx + 30, cy + 40], 200, 340, fill=(20, 20, 25, 230), width=7)
    for ex in (-22, 22):
        d.line([(cx + ex - 9, cy - 15), (cx + ex + 9, cy - 15)], fill=(20, 20, 25, 230), width=7)
        d.line([(cx + ex, cy - 8), (cx + ex - 4, cy + 25)], fill=(30, 60, 160, 230), width=6)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(OUT / 'desk_scribble.png')


def whiteboard():
    W, H = 1750, 550
    im = Image.new('RGB', (W, H), (242, 244, 243))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(NOTE, 70, index=0)
    d.text((70, 60), 'Bahasa Indonesia', font=f, fill=(30, 60, 140))
    f2 = ImageFont.truetype(NOTE, 52, index=0)
    for i, s in enumerate(['Teks Eksposisi:', '1. Tesis   2. Argumentasi   3. Penegasan ulang', 'PR: hal. 54 no. 1-5']):
        d.text((90, 170 + i * 95), s, font=f2, fill=(40, 40, 45) if i else (150, 30, 30))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(OUT / 'whiteboard.png')


# ------------------------------------------------------------------ phone UI
BG_CHAT = (236, 229, 221)
GREEN_B = (217, 253, 211)
HEADER = (32, 44, 51)


def status_bar(d, dark=True, time='07:12'):
    c = (255, 255, 255) if dark else (20, 20, 20)
    d.text((48, 34), time, font=F(34, 1), fill=c)
    for i in range(4):
        d.rectangle([520 + i * 14, 52 - i * 6, 529 + i * 14, 62], fill=c)
    d.rounded_rectangle([585, 40, 630, 62], 5, outline=c, width=3)
    d.rectangle([589, 44, 618, 58], fill=c)


def chat_frame(title, sub, avatar_col=(120, 140, 160), time='07:12', tall=1):
    im = Image.new('RGB', (SW, SH * tall), BG_CHAT)
    d = ImageDraw.Draw(im)
    rnd = random.Random(1)
    for i in range(160):                               # wallpaper doodles
        x, y = rnd.randint(0, SW), rnd.randint(180, SH)
        d.ellipse([x, y, x + 6, y + 6], fill=(226, 218, 209))
    if tall > 1:
        return im, d
    d.rectangle([0, 0, SW, 190], fill=HEADER)
    status_bar(d, time=time)
    d.text((40, 125), '<', font=F(48, 1), fill='white', anchor='lm')
    d.ellipse([80, 95, 140, 155], fill=avatar_col)
    d.text((160, 108), title, font=F(36, 1), fill='white')
    d.text((160, 150), sub, font=F(24), fill=(190, 200, 205))
    d.rectangle([0, SH - 120, SW, SH], fill=(240, 240, 240))
    d.rounded_rectangle([20, SH - 100, SW - 110, SH - 30], 35, fill='white')
    d.ellipse([SW - 95, SH - 105, SW - 20, SH - 30], fill=(0, 150, 136))
    return im, d


def emoji(ch, size):
    f = ImageFont.truetype('/System/Library/Fonts/Apple Color Emoji.ttc', 160)
    im = Image.new('RGBA', (180, 180), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
    return im.crop(im.getbbox()).resize((size, size), Image.LANCZOS)


def bubble(im, d, y, text, me=False, name=None, name_col=(200, 60, 60), time='07:15', w_max=440, font_sz=34, emo=None,
           n_emo=1):
    f = F(font_sz)
    lines = []
    for para in text.split('\n'):
        cur = ''
        for word in para.split(' '):
            t = (cur + ' ' + word).strip()
            if d.textlength(t, font=f) > w_max - 40:
                lines.append(cur)
                cur = word
            else:
                cur = t
        lines.append(cur)
    tw = max(d.textlength(s, font=f) for s in lines)
    if emo:
        tw = d.textlength(lines[-1], font=f) + (font_sz + 6) * n_emo + 10 if len(lines) == 1 else tw
    if name:
        tw = max(tw, d.textlength(name, font=F(26, 1)))
    bw = int(tw + 110)
    bh = 30 + len(lines) * (font_sz + 10) + (36 if name else 0) + 16
    x0 = SW - bw - 22 if me else 22
    d.rounded_rectangle([x0, y, x0 + bw, y + bh], 18, fill=GREEN_B if me else 'white')
    yy = y + 14
    if name:
        d.text((x0 + 22, yy), name, font=F(26, 1), fill=name_col)
        yy += 36
    for s in lines:
        d.text((x0 + 22, yy), s, font=f, fill=(25, 25, 25))
        yy += font_sz + 10
    if emo:
        ex = x0 + 22 + d.textlength(lines[-1], font=f) + 10
        e = emoji(emo, font_sz + 4)
        for k in range(n_emo):
            im.paste(e, (int(ex + k * (font_sz + 6)), int(yy - font_sz - 8)), e)
    d.text((x0 + bw - 16, y + bh - 12), time, font=F(20), fill=(130, 130, 130), anchor='rb')
    return y + bh + 14


def sticker_img(face, size=300, text='BAPER'):
    """WhatsApp-style sticker: cut-out face with white outline + bold caption"""
    s = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    fc = face.convert('RGBA').resize((int(size * 0.86), int(size * 0.86)))
    mask = Image.new('L', fc.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, fc.size[0], fc.size[1]], fill=255)
    out = Image.new('RGBA', fc.size, (0, 0, 0, 0))
    out.paste(fc, (0, 0), mask)
    border = Image.new('RGBA', (fc.size[0] + 16, fc.size[1] + 16), (0, 0, 0, 0))
    ImageDraw.Draw(border).ellipse([0, 0, border.size[0], border.size[1]], fill=(255, 255, 255, 255))
    s.alpha_composite(border, ((size - border.size[0]) // 2, 2))
    s.alpha_composite(out, ((size - fc.size[0]) // 2, 10))
    d = ImageDraw.Draw(s)
    f = FM(int(size * 0.17), 900)
    cap = text
    d.text((size / 2, size * 0.86), cap, font=f, fill=(255, 235, 60), anchor='mm', stroke_width=7,
           stroke_fill=(20, 20, 20))
    return s


def face_source():
    p = OUT / 'face_raw.png'
    if p.exists():
        im = Image.open(p).convert('RGB')
        im = ImageOps.posterize(im, 5)
        return im
    im = Image.new('RGB', (400, 400), (200, 160, 130))
    d = ImageDraw.Draw(im)
    d.ellipse([90, 60, 310, 340], fill=(222, 182, 150))
    d.arc([150, 220, 250, 280], 200, 340, fill=(90, 40, 30), width=8)
    return im


def group_chat(stage):
    """stage 0..3: more mocking messages + stickers"""
    body, d = chat_frame('', '', tall=3)
    im = body
    face = face_source()
    y = 30
    y = bubble(im, d, y, 'eh liat deh si N tadi wkwkwk', name='Tasya', name_col=(196, 60, 120), time='12:01')
    y = bubble(im, d, y, 'GW UDAH BIKIN STIKERNYA', name='Bimo', emo='🤣', n_emo=2, name_col=(40, 120, 200), time='12:01')
    st = sticker_img(face, 300, 'BAPER')
    im.paste(st, (40, y), st)
    y += 320
    if stage >= 1:
        y = bubble(im, d, y, 'WKWKWKWKWK', name='Dito', emo='😂', n_emo=3, name_col=(30, 150, 90), time='12:02')
        y = bubble(im, d, y, 'cengeng bgt sumpah', name='Kevin', name_col=(200, 120, 30), time='12:02')
    if stage >= 2:
        st2 = sticker_img(ImageOps.mirror(face), 260, 'CENGENG')
        im.paste(st2, (SW - 300, y), st2)
        y += 280
        y = bubble(im, d, y, 'sticker pack: "si baper"', name='Bimo', emo='🤣', n_emo=2, name_col=(40, 120, 200), time='12:03')
    if stage >= 3:
        st3 = sticker_img(face, 240, 'LEBAY')
        im.paste(st3, (40, y), st3)
        y += 260
    frame, fd = chat_frame('XI IPS 2  (34)', 'Rara, Bimo, Tasya, Dito, Kevin, ...', (70, 110, 160), time='12:03')
    view_h = SH - 120 - 190
    top = max(0, y + 10 - view_h)
    frame.paste(body.crop((0, top + 190 - 190 if top else 0, SW, (top if top else 0) + view_h)), (0, 190))
    return frame


def scroll_to_bottom(im, content_h):
    return im


def rec_screen():
    p = OUT / 'pov_raw.png'
    if p.exists():
        bg = Image.open(p).convert('RGB').resize((SW, SH))
    else:
        bg = Image.new('RGB', (SW, SH), (90, 90, 95))
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 0, SW, 120], fill=(0, 0, 0))
    d.rectangle([0, SH - 260, SW, SH], fill=(0, 0, 0))
    d.ellipse([SW / 2 - 70, 40, SW / 2 - 46, 64], fill=(255, 50, 50))
    d.text((SW / 2 - 30, 52), '00:00:07', font=F(34, 1), fill='white', anchor='lm')
    d.ellipse([SW / 2 - 70, SH - 200, SW / 2 + 70, SH - 60], outline='white', width=8)
    d.rounded_rectangle([SW / 2 - 30, SH - 160, SW / 2 + 30, SH - 100], 8, fill=(255, 50, 50))
    for gx in (SW / 3, 2 * SW / 3):
        d.line([(gx, 120), (gx, SH - 260)], fill=(255, 255, 255), width=1)
    for gy in (120 + (SH - 380) / 3, 120 + 2 * (SH - 380) / 3):
        d.line([(0, gy), (SW, gy)], fill=(255, 255, 255), width=1)
    d.text((SW / 2, SH - 235), 'VIDEO', font=F(28, 1), fill=(255, 200, 40), anchor='mm')
    bg.save(OUT / 'scr_rec.png')


def lock_screen(name, msgs, time='21:47', date='Selasa, 14 Oktober', avatar=(150, 110, 90)):
    im = Image.new('RGB', (SW, SH), (12, 18, 36))
    d = ImageDraw.Draw(im)
    for y in range(SH):
        k = y / SH
        d.line([(0, y), (SW, y)], fill=(int(14 + 30 * k), int(20 + 22 * k), int(42 + 40 * k)))
    im = im.filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(im)
    status_bar(d, True, '')
    d.text((SW / 2, 230), date, font=F(34), fill=(220, 225, 235), anchor='mm')
    d.text((SW / 2, 360), time, font=F(170, 10 if False else 0), fill='white', anchor='mm')
    y = 560
    for i, (nm, msg, ago) in enumerate(msgs):
        d.rounded_rectangle([28, y, SW - 28, y + 170], 34, fill=(70, 76, 92))
        d.ellipse([52, y + 30, 132, y + 110], fill=avatar)
        d.text((92, y + 70), nm[0], font=F(44, 1), fill='white', anchor='mm')
        d.text((156, y + 30), nm, font=F(32, 1), fill='white')
        d.text((SW - 52, y + 32), ago, font=F(24), fill=(200, 205, 215), anchor='ra')
        d.text((156, y + 80), msg, font=F(32), fill=(235, 238, 244))
        y += 190
    d.rounded_rectangle([SW / 2 - 110, SH - 40, SW / 2 + 110, SH - 30], 5, fill='white')
    return im


def mum_chat(typed):
    im, d = chat_frame('Ibu', 'online', (190, 120, 100), time='21:48')
    y = 240
    y = bubble(im, d, y, 'nak, pulang jam berapa?', time='15:20')
    y = bubble(im, d, y, 'iya bu, bentar lagi', me=True, time='15:41')
    y = bubble(im, d, y, 'udah makan nak?', time='21:46')
    f = F(34)
    d.rounded_rectangle([20, SH - 100, SW - 110, SH - 30], 35, fill='white')
    if typed:
        d.text((50, SH - 65), typed, font=f, fill=(20, 20, 20), anchor='lm')
        x = 50 + d.textlength(typed, font=f) + 3
    else:
        d.text((50, SH - 65), 'Ketik pesan', font=f, fill=(160, 160, 160), anchor='lm')
        x = 50
    d.line([(x, SH - 85), (x, SH - 45)], fill=(0, 150, 136), width=3)
    return im


def make_all():
    desk_scribble()
    whiteboard()
    for s in range(4):
        group_chat(s).save(OUT / f'scr_group{s}.png')
    rec_screen()
    lock_screen('Ibu', [('Ibu', 'udah makan nak?', 'sekarang')]).save(OUT / 'scr_lock_ibu.png')
    for i, t in enumerate(['', 'a', 'ak', 'aku', 'aku ', 'aku g', 'aku ga', 'aku ga', 'aku', 'ak', 'a', '']):
        mum_chat(t).save(OUT / f'scr_mum{i:02d}.png')
    lock_screen('Dinda', [('Dinda', 'maaf aku diem aja.', 'sekarang')], time='22:31',
                avatar=(110, 150, 120)).save(OUT / 'scr_friend1.png')
    lock_screen('Dinda', [('Dinda', 'aku di depan.', 'sekarang'), ('Dinda', 'maaf aku diem aja.', '1 mnt')],
                time='22:32', avatar=(110, 150, 120)).save(OUT / 'scr_friend2.png')
    # black (screen off)
    Image.new('RGB', (SW, SH), (2, 2, 3)).save(OUT / 'scr_off.png')
    print('textures ok')


if __name__ == '__main__':
    make_all()
