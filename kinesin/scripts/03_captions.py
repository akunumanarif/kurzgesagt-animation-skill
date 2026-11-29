"""Captions for 'Kinesin': 1-3 words, white Montserrat ExtraBold, soft shadow, ~69% height.
Gentler than the Zack pop (emotional piece): 5-frame fade + 0.94 -> 1.0 settle.
Chunk starts = word starts from audio/words.json (speech runs from silencedetect, syllable-weighted)."""
import json, re, sys, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
from timeline import N, T, FPS, RUNS

W, H, CY, SIZE = 1080, 1920, 1330, 72
# (number of VO words, text shown)
CHUNKS = [(3, 'Kalau hari ini'), (3, 'kamu ngerasa sedih,'), (3, 'kamu harus kenalan'), (2, 'sama dia,'),
          (2, 'namanya Kinesin,'), (2, 'kurir kecil'), (4, 'di dalam saraf kamu.'), (2, 'Dia bawa'),
          (2, 'paket kecil,'), (1, 'bahan-bahan'), (3, 'yang bikin kamu'), (2, 'bisa ngerasa'), (1, 'bahagia.'),
          (2, 'Tiap langkah'), (2, 'butuh energi,'), (3, 'dan dia melangkah'), (2, '100 kali'), (2, 'tiap detik,'),
          (2, 'jalannya jauh.'), (2, 'Buat dia,'), (2, 'satu sentimeter'), (2, 'aja itu'), (3, 'kayak jalan kaki'),
          (2, 'ribuan kilometer,'), (2, 'dan dia'), (3, 'nggak pernah nanya,'), (2, '"Kamu pantas'),
          (2, 'atau nggak?"'), (2, 'Ada jutaan'), (2, 'kurir kecil'), (2, 'kayak dia'), (3, 'yang nggak pernah'),
          (2, 'berhenti berusaha'), (2, 'buat kamu.'), (1, 'Jadi?')]


def font():
    f = ImageFont.truetype(str(ROOT.parent / 'assets' / 'fonts' / 'Montserrat.ttf'), SIZE)
    f.set_variation_by_name('ExtraBold')
    return f


def render_card(text, f):
    pad = 40
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    img = Image.new('RGBA', (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    org = (pad - bb[0], pad - bb[1])
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((org[0] + 2, org[1] + 5), text, font=f, fill=(0, 0, 0, 210), stroke_width=5,
                            stroke_fill=(0, 0, 0, 210))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(img).text(org, text, font=f, fill=(255, 255, 255, 255), stroke_width=2,
                             stroke_fill=(20, 20, 20, 150))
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
                s = 0.94 + 0.06 * min(1.0, k / 6) if k < 6 else 1.0
                a = min(1.0, (k + 1) / 5) * min(1.0, (c['end'] - t) * FPS / 4 + 0.25)
                cw, ch = card.size
                im = card.resize((max(1, int(cw * s)), max(1, int(ch * s))), Image.LANCZOS)
                if a < 1:
                    im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
                frame.alpha_composite(im, (W // 2 - im.size[0] // 2, CY - im.size[1] // 2))
        frame.save(out / f'c_{fr:04d}.png', compress_level=1)
    for c in caps:
        print(f"{c['start']:6.2f}-{c['end']:6.2f}  {c['text']}")


main()
