"""Karaoke captions: big words, 1-3 per card, the spoken word highlighted yellow; hook text from frame 0.
Writes renders/captions/c_0000.png ... + captions.json."""
import json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
from timeline import N, T, FPS

W, H = 1080, 1920
CY = 1300
SIZE = 92
YEL = (255, 216, 77, 255)
WHITE = (255, 255, 255, 255)
FIX = {'bersihin.': 'bersin.', 'pembulu': 'pembuluh'}
# card breaks (word index where a new card starts) are derived from punctuation + max 3 words


def words():
    d = json.load(open(ROOT / 'audio' / 'words_whisper.json'))
    out = []
    for s in d['transcription']:
        w = s['text'].strip()
        if not w:
            continue
        out.append([s['offsets']['from'] / 1000, FIX.get(w, w)])
    return out


def pauses():
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(ROOT / 'audio' / 'vo_clean.wav'), '-af',
                          'silencedetect=noise=-38dB:d=0.1', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return list(zip([float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)],
                    [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]))


def main():
    ws = words()
    ps = pauses()
    for w in ws:
        for a, b in ps:
            if a - 0.02 <= w[0] < b:
                w[0] = b - 0.03
    ws[0][0] = 0.0
    # group into cards
    cards, cur = [], []
    for i, (t, w) in enumerate(ws):
        cur.append(i)
        end_punct = w[-1] in '.,?!'
        if end_punct or len(cur) == 2:
            cards.append(cur)
            cur = []
    if cur:
        cards.append(cur)
    starts = [w[0] for w in ws]
    ends = starts[1:] + [T]
    font = ImageFont.truetype(str(ROOT.parent / 'assets' / 'fonts' / 'Montserrat.ttf'), SIZE)
    font.set_variation_by_name('Black')
    clean = lambda s: s.strip('.,?!').upper()
    caps = []
    for c in cards:
        caps.append(dict(start=starts[c[0]], end=ends[c[-1]] if c[-1] + 1 < len(ws) else T,
                         words=[dict(text=clean(ws[i][1]), start=starts[i], end=ends[i]) for i in c]))
    for i in range(len(caps) - 1):
        caps[i]['end'] = caps[i + 1]['start']
    (ROOT / 'captions.json').write_text(json.dumps(caps, indent=1, ensure_ascii=False))
    out = ROOT / 'renders' / 'captions'
    out.mkdir(parents=True, exist_ok=True)
    space = font.getlength(' ')

    def card_img(cap, active):
        texts = [w['text'] for w in cap['words']]
        widths = [font.getlength(t) for t in texts]
        total = sum(widths) + space * (len(texts) - 1)
        lines = [list(range(len(texts)))]
        if total > W - 140 and len(texts) > 1:            # wrap into two lines
            lines = [list(range(len(texts) - 1)), [len(texts) - 1]] if len(texts) == 2 else [[0, 1], [2]]
        lh = SIZE * 1.12
        img = Image.new('RGBA', (W, int(lh * len(lines) + 80)), (0, 0, 0, 0))
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        d, ds = ImageDraw.Draw(img), ImageDraw.Draw(sh)
        for li, line in enumerate(lines):
            lw = sum(widths[j] for j in line) + space * (len(line) - 1)
            x = (W - lw) / 2
            y = 40 + li * lh
            for j in line:
                col = YEL if j == active else WHITE
                ds.text((x + 3, y + 8), texts[j], font=font, fill=(0, 0, 0, 230), stroke_width=9, stroke_fill=(0, 0, 0, 230))
                d.text((x, y), texts[j], font=font, fill=col, stroke_width=7, stroke_fill=(0, 0, 0, 255))
                x += widths[j] + space
        sh = sh.filter(ImageFilter.GaussianBlur(8))
        return Image.alpha_composite(sh, img)

    cache = {}
    for fr in range(N):
        t = fr / FPS
        frame = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for ci, cap in enumerate(caps):
            if cap['start'] <= t < cap['end']:
                act = 0
                for j, w in enumerate(cap['words']):
                    if t >= w['start']:
                        act = j
                key = (ci, act)
                if key not in cache:
                    cache[key] = card_img(cap, act)
                im = cache[key]
                k = (t - cap['start']) * FPS
                s = 0.82 + 0.26 * (k / 3) if k < 3 else (1.08 - 0.08 * (k - 3) / 3 if k < 6 else 1.0)
                if fr == 0:
                    s = 1.0                                   # hook text fully on screen at frame 1
                im2 = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)
                frame.alpha_composite(im2, (W // 2 - im2.size[0] // 2, CY - im2.size[1] // 2))
        frame.save(out / f'c_{fr:04d}.png', compress_level=1)
    for c in caps:
        print(f"{c['start']:6.2f}-{c['end']:6.2f} " + ' '.join(w['text'] for w in c['words']))


if __name__ == '__main__':
    main()
