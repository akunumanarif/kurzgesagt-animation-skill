"""Assemble 'Kamin': per-frame post (on-screen text, white bloom into the loop), act grading, letterbox, grain, song.
  .venv/bin/python kamin/scripts/04_assemble.py [--check]"""
import sys, os, json, math, subprocess, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'lib'))
from timeline import PIECES, FPS, N, T, W, H, frames, piece_list, ROOT

R = ROOT / 'renders'
POST = R / 'post'
ALL = R / 'all'
OUT = ROOT / 'final'
OUT.mkdir(exist_ok=True)
SERIF = '/System/Library/Fonts/Supplemental/Georgia.ttf'
SERIF_I = '/System/Library/Fonts/Supplemental/Georgia Italic.ttf'
HAND = '/System/Library/Fonts/MarkerFelt.ttc'


def font(path, size, idx=0):
    return ImageFont.truetype(path, size, index=idx)


def ss(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ on-screen text
def text_layer(lines, fnt, alpha, y_frac=0.80, glow=True, color=(255, 255, 255), spacing=14, shake=(0, 0)):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    hs = [d.textbbox((0, 0), s, font=fnt) for s in lines]
    th = sum(b[3] - b[1] for b in hs) + spacing * (len(lines) - 1)
    y = H * y_frac - th / 2
    for s, b in zip(lines, hs):
        w = b[2] - b[0]
        x = (W - w) / 2 - b[0] + shake[0]
        d.text((x, y - b[1] + shake[1]), s, font=fnt, fill=color + (int(255 * alpha),))
        y += (b[3] - b[1]) + spacing
    if glow:
        sh = Image.new('RGBA', (W, H), (10, 8, 6, 0))
        a = lay.split()[3].filter(ImageFilter.GaussianBlur(9))
        sh.putalpha(a.point(lambda v: min(255, int(v * 1.1))))
        base = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        base = Image.alpha_composite(base, sh)
        lay = Image.alpha_composite(base, lay)
    return lay


TAUNT = (28.05, 30.55)
QUOTE = (177.4, 183.2)
HELP = (191.0, 196.9)
WHITE_OUT = (188.7, 190.0)
WHITE_IN = (190.0, 192.6)


def post_frame(f, src):
    t = f / FPS
    im = None

    def get():
        nonlocal im
        if im is None:
            im = Image.open(src).convert('RGBA')
        return im
    # white bloom: out of the light, into the first frame again
    w = 0.0
    if WHITE_OUT[0] <= t < WHITE_OUT[1]:
        w = ss((t - WHITE_OUT[0]) / (WHITE_OUT[1] - WHITE_OUT[0]))
    elif WHITE_IN[0] <= t < WHITE_IN[1]:
        w = 1.0 - ss((t - WHITE_IN[0]) / (WHITE_IN[1] - WHITE_IN[0]))
    if w > 0:
        wh = Image.new('RGBA', (W, H), (255, 252, 246, int(255 * w)))
        im = Image.alpha_composite(get(), wh)
    if TAUNT[0] <= t < TAUNT[1]:
        words = 'Ciee marahh, gitu aja baper!!'.split(' ')
        u = (t - TAUNT[0])
        n = min(len(words), 1 + int(u / 0.22))
        a = ss(u / 0.12) * (1 - ss((t - (TAUNT[1] - 0.35)) / 0.35))
        jit = (int(3 * math.sin(f * 1.7)), int(2 * math.cos(f * 2.3)))
        lay = text_layer([' '.join(words[:n])], font(HAND, 58, 1), a, y_frac=0.17, color=(255, 255, 255), shake=jit)
        im = Image.alpha_composite(get(), lay)
    if QUOTE[0] <= t < QUOTE[1]:
        a = ss((t - QUOTE[0]) / 0.9) * (1 - ss((t - (QUOTE[1] - 1.0)) / 1.0))
        lay = text_layer(['Bercanda itu kalau dua-duanya ketawa.'], font(SERIF_I, 48), a, y_frac=0.84)
        im = Image.alpha_composite(get(), lay)
    if HELP[0] <= t < HELP[1]:
        a = ss((t - HELP[0]) / 0.9) * (1 - ss((t - (HELP[1] - 1.1)) / 1.1))
        lay = text_layer(['Kalau kamu ngalamin ini,', 'cerita ke orang yang kamu percaya.'], font(SERIF, 42), a,
                         y_frac=0.80)
        im = Image.alpha_composite(get(), lay)
    if im is None:
        return src
    out = POST / f'{f:05d}.png'
    im.convert('RGB').save(out)
    return out


def collect():
    srcs = {}
    for p in piece_list():
        d = R / p['name']
        for f in range(p['f0'], p['f1']):
            fp = d / f'f_{f:04d}.png'
            if not fp.exists():
                fp = d / f'f_{f:05d}.png'
            srcs[f] = fp
    missing = [f for f in range(N) if not srcs.get(f) or not srcs[f].exists()]
    return srcs, missing


def main():
    srcs, missing = collect()
    if missing:
        print('MISSING', len(missing), 'first', missing[:10])
        if '--force' not in sys.argv:
            return
    if '--check' in sys.argv:
        print('all frames present', N)
        return
    shutil.rmtree(POST, ignore_errors=True)
    shutil.rmtree(ALL, ignore_errors=True)
    POST.mkdir(parents=True)
    ALL.mkdir(parents=True)
    for f in range(N):
        src = srcs.get(f)
        if src is None or not src.exists():
            src = srcs[max(k for k in srcs if k < f and srcs[k].exists())]
        p = post_frame(f, src)
        os.symlink(p, ALL / f'{f:05d}.png')
    print('frames linked', N)

    # act grading (time ranges in seconds)
    acts = [(0, 34.58, 'warm'), (34.58, 111.2, 'cold'), (111.2, 146.4, 'night'), (146.4, 190.0, 'gold'),
            (190.0, T + 1, 'warm')]
    look = dict(
        warm="colorbalance=rs=0.03:gs=0.01:bs=-0.04:rm=0.02:bm=-0.02,eq=saturation=1.06:contrast=1.03",
        cold="colorbalance=rs=-0.03:bs=0.04:rm=-0.02:bm=0.03,eq=saturation=0.78:contrast=1.06:gamma=0.97",
        night="colorbalance=rs=-0.02:bs=0.03,eq=saturation=0.9:contrast=1.04",
        gold="colorbalance=rs=0.05:gs=0.015:bs=-0.05:rh=0.03:bh=-0.03,eq=saturation=1.05:contrast=1.02")
    chains = []
    for a, b, k in acts:
        parts = [f"{flt}:enable='between(t,{a},{b})'" if '=' in flt else flt for flt in look[k].split(',')]
        chains.append(','.join(parts))
    vf = (','.join(chains) +
          ",vignette=angle=PI/5.2:mode=forward,noise=alls=5:allf=t,"
          f"pad=1920:1080:0:{(1080 - H) // 2}:black,format=yuv420p")
    out = OUT / 'kamin.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', str(ALL / '%05d.png'),
           '-i', str(ROOT / 'audio' / 'song.wav'),
           '-vf', vf, '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high',
           '-af', 'loudnorm=I=-14:TP=-1.0:LRA=11', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
           '-t', f'{T:.4f}', '-movflags', '+faststart', str(out)]
    print(' '.join(cmd))
    subprocess.run(cmd, check=True)
    print('wrote', out)


if __name__ == '__main__':
    main()
