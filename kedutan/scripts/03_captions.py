"""Captions for 'Kedutan': 1-3 words, white Montserrat ExtraBold (key words *yellow*), soft shadow, ~69% height.
Cheerful pop: 0.75 -> 1.06 -> 1.0 in ~6 frames.
Chunk starts = word starts from audio/words.json (speech runs from silencedetect, syllable-weighted)."""
import json, re, sys, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
from timeline import N, T, FPS, RUNS

W, H, CY, SIZE = 1080, 1920, 1330, 72
# (number of VO words, text shown)
CHUNKS = [(3, 'Mata kamu *kedutan?*'), (3, 'Itu bukan pertanda'), (3, 'kalo lagi ada'), (2, 'yang *kangen,*'),
          (3, 'tapi otot kecil'), (3, 'ini yang lagi'), (1, '*korsleting.*'), (1, 'Namanya'),
          (2, '*orbicularis oculi,*'), (3, 'otot yang tugasnya'), (3, '*menutup* mata kamu.'), (2, 'Otot ini'),
          (3, 'digerakkan oleh *saraf.*'), (2, 'Kalau sarafnya'), (1, '*kecapean,*'), (2, 'dia mulai'),
          (3, 'ngirim *sinyal sendiri*'), (2, 'padahal kamu'), (2, 'nggak lagi'), (2, 'nyuruh apa-apa.'),
          (1, 'Hasilnya,'), (2, 'otot *kontraksi*'), (1, 'sebentar,'), (1, '*lepas,*'), (3, 'terus *kontraksi* lagi.'),
          (3, 'Itu yang kamu'), (3, 'rasain sebagai *kedutan.*'), (1, 'Pemicunya'), (2, 'biasanya sepele,'),
          (2, '*kurang tidur,*'), (2, '*kebanyakan kafein,*'), (2, 'mata kelamaan'), (2, '*natap layar,*'),
          (2, 'sama *stres.*'), (2, 'Kabar baiknya,'), (2, 'kedutan begini'), (2, 'hampir selalu'),
          (2, '*nggak berbahaya*'), (2, 'dan bakal'), (2, '*hilang sendiri.*'), (2, 'Kecuali kalau'),
          (2, 'udah *berminggu-minggu*'), (2, 'nggak berhenti'), (3, 'atau mulai *merembet*'), (4, 'ke bagian wajah lain.'),
          (2, 'Kalau begitu,'), (3, 'periksain ke *dokter.*'), (1, 'Jadi,')]


def font():
    f = ImageFont.truetype(str(ROOT.parent / 'assets' / 'fonts' / 'Montserrat.ttf'), SIZE)
    f.set_variation_by_name('ExtraBold')
    return f


YEL = (255, 214, 64, 255)


def render_card(text, f):
    pad = 40
    segs, hl = [], False                       # split on '*' -> (text, highlighted)
    for i, part in enumerate(text.split('*')):
        if part:
            segs.append((part, i % 2 == 1))
    text = text.replace('*', '')
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    img = Image.new('RGBA', (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    org = (pad - bb[0], pad - bb[1])
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((org[0] + 2, org[1] + 5), text, font=f, fill=(0, 0, 0, 210), stroke_width=5,
                            stroke_fill=(0, 0, 0, 210))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(7)))
    x = org[0]
    d = ImageDraw.Draw(img)
    for part, h in segs:
        d.text((x, org[1]), part, font=f, fill=YEL if h else (255, 255, 255, 255), stroke_width=2,
               stroke_fill=(20, 20, 20, 150))
        x += f.getlength(part)
    return img


def main():
    words = json.loads((ROOT / 'audio' / 'words.json').read_text())
    assert sum(n for n, _ in CHUNKS) == len(words), (sum(n for n, _ in CHUNKS), len(words))
    run_end = {}
    for r in RUNS:
        run_end[round(r['s'], 3)] = r['e']
    caps, i = [], 0
    for n, text in CHUNKS:
        ws = words[i:i + n]
        caps.append(dict(start=max(0.0, ws[0]['s'] - 0.04), wend=ws[-1]['e'], text=text))
        i += n
    caps[0]['start'] = 0.0
    for j, c in enumerate(caps):
        nxt = caps[j + 1]['start'] if j + 1 < len(caps) else T
        # hold through short gaps; in long pauses leave the screen clean 0.35 s after the words end
        c['end'] = nxt if nxt - c['wend'] < 0.45 else min(nxt, c['wend'] + 0.35)
        if j + 1 == len(caps):
            c['end'] = min(T, c['wend'] + 0.9)
    (ROOT / 'audio' / 'captions.json').write_text(json.dumps(caps, indent=1, ensure_ascii=False))
    f = font()
    cards = [render_card(c['text'], f) for c in caps]
    out = ROOT / 'renders' / 'captions'
    out.mkdir(parents=True, exist_ok=True)
    for fr in range(N):
        t = fr / FPS
        frame = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for c, card in zip(caps, cards):
            if c['start'] <= t < c['end']:
                k = (t - c['start']) * FPS
                u = min(1.0, k / 6)
                s = 0.75 + 0.25 * (1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2)
                a = min(1.0, (k + 1) / 3) * min(1.0, (c['end'] - t) * FPS / 3 + 0.25)
                cw, ch = card.size
                im = card.resize((max(1, int(cw * s)), max(1, int(ch * s))), Image.LANCZOS)
                if a < 1:
                    im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
                frame.alpha_composite(im, (W // 2 - im.size[0] // 2, CY - im.size[1] // 2))
        frame.save(out / f'c_{fr:04d}.png', compress_level=1)
    for c in caps:
        print(f"{c['start']:6.2f}-{c['end']:6.2f}  {c['text']}")


main()
