"""Zack D Films style captions: 1-3 words, white bold sentence case, soft shadow, lower-middle.
Writes renders/captions/c_0000.png ... (RGBA, one per video frame) + captions.json.
Chunk starts come from word times on the clean VO, snapped out of pauses (silencedetect):
  cahaya: hand-entered whisper times;  nguap: ElevenLabs alignment mapped raw->clean via cutmap.json.
usage: 03_captions.py [episode]   (default: cahaya)
"""
import json, re, subprocess, sys, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
EP = sys.argv[1] if len(sys.argv) > 1 else 'cahaya'
FPS = 30

W, H = 1080, 1920
CY = 1330                     # caption centre (69% height): above the Shorts UI band
SIZE = 74

CHUNKS = [  # (whisper start, text)
    (0.08, 'Butuh 100.000 tahun'), (1.10, 'buat sampai'), (1.79, 'ke mata kamu'),
    (2.56, 'Dia lahir'), (3.19, 'di inti Matahari'), (4.32, '15 juta'), (5.22, 'derajat'),
    (5.80, 'Tapi dia'), (6.29, 'terjebak'), (6.88, 'Ditabrak'), (7.56, 'dipantulkan'), (8.44, 'diserap'),
    (8.92, 'Triliunan kali'), (10.00, 'Waktu manusia'), (10.90, 'pertama kali'), (11.74, 'bikin api'),
    (12.62, 'dia masih'), (13.14, 'di dalam'), (13.56, 'Sampai akhirnya'), (15.20, 'dia bebas'),
    (16.20, 'Sekarang dia'), (16.82, 'ngebut'), (17.20, '300.000 km'), (18.71, 'per detik'),
    (19.32, 'Cuma 8 menit'), (20.55, 'ke Bumi'), (21.52, 'Perjalanan'), (21.94, '100.000 tahun'),
    (23.12, 'berakhir'), (23.76, 'di sini'), (24.52, 'Dan sekarang'), (25.45, 'di dalam Matahari'),
    (26.48, 'satu cahaya'), (27.08, 'baru lahir'), (27.88, 'Cahaya ini'),
]


# nguap: text only (1-3 words each); start times come from the ElevenLabs alignment
CHUNKS_NGUAP = [
    'Kamu bakal nguap', 'sebelum video ini', 'selesai',
    'Lihat orang lain', 'menguap', 'kamu jadi ikutan', 'nguap', 'Dengar suara', 'bahkan baca kata',
    '"nguap" aja…', 'bisa ikutan',
    'Soalnya otak kita', 'suka meniru', 'Begitu lihat', 'orang nguap', 'otakmu ikut', '"latihan"',
    'gerakannya', 'dan akhirnya', 'tubuhmu beneran', 'ngelakuin',
    'Yang lucu', 'kita lebih gampang', 'ketularan', 'dari orang terdekat', 'Banyak peneliti', 'menduga',
    'ini ada hubungannya', 'sama empati',
    'Bahkan ada studi', 'yang nemuin', 'anjing', 'bisa ketularan', 'nguap', 'dari pemiliknya',
    'Jadi kalau kamu', 'belum nguap juga', 'tenang aja', 'Aku udah', 'kasih tahu', 'dari awal…',
]

EPISODES = {
    'cahaya': dict(dir=ROOT / 'audio', timing=ROOT / 'timing.json',
                   captions=ROOT / 'captions.json', frames=ROOT / 'renders' / 'captions'),
    'nguap': dict(dir=ROOT / 'audio' / 'vo_nguap', timing=ROOT / 'audio' / 'vo_nguap' / 'timing.json',
                  captions=ROOT / 'audio' / 'vo_nguap' / 'captions.json',
                  frames=ROOT / 'renders' / 'nguap' / 'captions',
                  alignment=ROOT / 'audio' / 'vo_nguap' / 'vo_pratama_alignment.json'),
}
CFG = EPISODES[EP]
N = int(math.ceil(json.loads(CFG['timing'].read_text())[-1]['end'] * FPS))   # loop length in frames
T = N / FPS


def norm(w):
    return re.sub(r'[^\w]', '', w.lower())


def chunks_from_alignment():
    """(clean start, text) per chunk: word starts from ElevenLabs alignment, raw -> clean via cutmap."""
    a = json.loads(CFG['alignment'].read_text())
    words, cur, t0 = [], '', None
    for ch, st in zip(a['characters'], a['character_start_times_seconds']):
        if ch.isspace():
            if cur:
                words.append((norm(cur), t0))
            cur, t0 = '', None
        else:
            if not cur:
                t0 = st
            cur += ch
    if cur:
        words.append((norm(cur), t0))
    words = [w for w in words if w[0]]
    segs = json.loads((CFG['dir'] / 'cutmap.json').read_text())['segments_raw']

    def to_clean(t):
        acc = 0.0
        for x, y in segs:
            if t <= y:
                return acc + max(0.0, t - x)
            acc += y - x
        return acc

    out, i = [], 0
    for text in CHUNKS_NGUAP:
        toks = [norm(w) for w in text.split() if norm(w)]
        got = [w for w, _ in words[i:i + len(toks)]]
        assert got == toks, f'chunk {text!r} does not match VO words {got}'
        out.append((round(to_clean(words[i][1]), 3), text))
        i += len(toks)
    assert i == len(words), f'{len(words) - i} VO words not covered by chunks'
    return out


def pauses():
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(CFG['dir'] / 'vo_clean.wav'), '-af',
                          'silencedetect=noise=-38dB:d=0.12', '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    return list(zip(st, en))


def snap(t, ps):
    for a, b in ps:
        if a - 0.02 <= t < b:
            return b - 0.03
    return t


def font():
    f = ImageFont.truetype(str(ROOT / 'assets' / 'fonts' / 'Montserrat.ttf'), SIZE)
    f.set_variation_by_name('ExtraBold')
    return f


def render_card(text, f):
    """returns RGBA image of the caption (tight, with padding for shadow)"""
    pad = 40
    bbox = f.getbbox(text)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    img = Image.new('RGBA', (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    org = (pad - bbox[0], pad - bbox[1])
    # soft drop shadow
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((org[0] + 2, org[1] + 5), text, font=f, fill=(0, 0, 0, 200), stroke_width=5,
                            stroke_fill=(0, 0, 0, 200))
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)
    d.text(org, text, font=f, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(20, 20, 20, 150))
    return img


def main():
    ps = pauses()
    chunks = chunks_from_alignment() if EP == 'nguap' else CHUNKS
    starts = [round(snap(t, ps), 3) for t, _ in chunks]
    starts[0] = 0.0
    caps = [dict(start=s, end=(starts[i + 1] if i + 1 < len(starts) else T), text=c[1])
            for i, (s, c) in enumerate(zip(starts, chunks))]
    CFG['captions'].write_text(json.dumps(caps, indent=1, ensure_ascii=False))
    f = font()
    cards = [render_card(c['text'], f) for c in caps]
    out = CFG['frames']
    out.mkdir(parents=True, exist_ok=True)
    for fr in range(N):
        t = fr / FPS
        frame = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for c, card in zip(caps, cards):
            if c['start'] <= t < c['end']:
                k = (t - c['start']) * FPS            # frames since start
                # pop: 0.8 -> 1.05 -> 1.0 over 6 frames, fade in over 3
                if k < 3:
                    s = 0.8 + (1.05 - 0.8) * (k / 3)
                elif k < 6:
                    s = 1.05 - 0.05 * ((k - 3) / 3)
                else:
                    s = 1.0
                a = min(1.0, (k + 1) / 3)
                cw, ch = card.size
                im = card.resize((max(1, int(cw * s)), max(1, int(ch * s))), Image.LANCZOS)
                if a < 1:
                    al = im.getchannel('A').point(lambda v: int(v * a))
                    im.putalpha(al)
                frame.alpha_composite(im, (W // 2 - im.size[0] // 2, CY - im.size[1] // 2))
        frame.save(out / f'c_{fr:04d}.png', optimize=False, compress_level=1)
    print(len(caps), 'captions,', N, 'frames')
    for c in caps:
        print(f"{c['start']:6.2f}-{c['end']:6.2f}  {c['text']}")


if __name__ == '__main__':
    main()
