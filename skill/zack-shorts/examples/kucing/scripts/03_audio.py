"""Audio for 'Kucing Ngedip Pelan': VO + playful 'cat-walk' jazz backsound (instrumental, synthesized) + cute SFX
-> audio/mix.wav (stereo 48 kHz).   usage: 03_audio.py [music_db]
Jazz: Bb major, swing, tempo chosen so the video is exactly 24 bars -> the music loops seamlessly
(reverb tail wraps around to the start). Staccato walking bass, brushes, piano stabs, celesta/vibe hook.
"""
import sys, json, math, subprocess
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
from timeline import N, T, FPS, W, R, frames

SR = 48000
L = int(round(T * SR))
rng = np.random.default_rng(7)
MUSIC_DB = float(sys.argv[1]) if len(sys.argv) > 1 else -22.0
A = ROOT / 'audio'


def db(x):
    return 10 ** (x / 20)


def sos(kind, fc, order=2):
    return signal.butter(order, fc, kind, fs=SR, output='sos')


def filt(x, kind, fc, order=2):
    return signal.sosfilt(sos(kind, fc, order), x)


def put(buf, t0, x, gain=1.0):
    i0 = int(round(t0 * SR))
    if i0 >= len(buf) or len(x) == 0:
        return
    if i0 < 0:
        x = x[-i0:]
        i0 = 0
    n = min(len(x), len(buf) - i0)
    buf[i0:i0 + n] += x[:n] * gain


def pfr(name):
    a, b = frames(name)
    return a / FPS, b / FPS


def midi(m):
    return 440 * 2 ** ((m - 69) / 12)


def env_ad(n, a, d):
    tt = np.arange(n) / SR
    return np.minimum(1, tt / max(a, 1e-4)) * np.exp(-tt / d)


# ------------------------------------------------------------------ instruments
def bass(f, dur):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) + 0.45 * np.sin(4 * np.pi * f * tt) + 0.18 * np.sin(6 * np.pi * f * tt)
    x *= env_ad(n, 0.006, 0.5) * np.minimum(1, (dur - tt) / 0.03 + 0.0).clip(0, 1)
    thump = rng.standard_normal(n) * np.exp(-tt / 0.012) * 0.25
    return filt(x + filt(thump, 'low', 500), 'low', 1400)


def piano(f, dur, vel=1.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * m * tt + m) * np.exp(-tt * (2.2 + 1.3 * m)) for m, a in
            ((1, 1), (2, 0.5), (3, 0.22), (4, 0.1), (5, 0.05)))
    x *= np.minimum(1, tt / 0.003) * np.clip((dur - tt) / 0.04, 0, 1)
    return filt(x * vel, 'low', 5000)


def vibe(f, dur):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    trem = 1 + 0.25 * np.sin(2 * np.pi * 5.5 * tt)
    x = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * f * 4.0 * tt) * np.exp(-tt * 9)) * trem
    return x * np.minimum(1, tt / 0.002) * np.exp(-tt * 1.6)


def ride():
    n = int(0.9 * SR)
    tt = np.arange(n) / SR
    x = filt(rng.standard_normal(n), 'band', [4500, 12000]) * np.exp(-tt / 0.22)
    ping = sum(np.sin(2 * np.pi * f * tt) for f in (3170, 4410, 5230)) * np.exp(-tt / 0.15) * 0.08
    return (x * 0.6 + ping) * np.minimum(1, tt / 0.001)


def hat(dur=0.06):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return filt(rng.standard_normal(n), 'high', 7000) * np.exp(-tt / 0.018)


def brush(dur=0.22):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return filt(rng.standard_normal(n), 'band', [1200, 6000]) * np.sin(np.pi * tt / dur) ** 1.5


def kick():
    n = int(0.25 * SR)
    tt = np.arange(n) / SR
    f = 55 + 60 * np.exp(-tt / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.12)



def celesta(f, dur):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 6) + \
        0.12 * np.sin(2 * np.pi * f * 3.98 * tt) * np.exp(-tt * 12)
    return x * np.minimum(1, tt / 0.002) * np.exp(-tt * 3.2)


def pizz(f, dur):
    """short plucked bass: playful, tiptoe feel"""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(4 * np.pi * f * tt) + 0.2 * np.sin(6 * np.pi * f * tt)
    x *= np.minimum(1, tt / 0.004) * np.exp(-tt / 0.16)
    return filt(x, 'low', 1600)


# Bb: | Bbmaj7 G7 | Cm7 F7 | Dm7 G7 | Cm7 F7 |  (rhythm-changes-ish, cute)
PROG = [[(46, [57, 62, 65, 69]), (43, [53, 59, 62, 65])], [(48, [58, 62, 63, 67]), (41, [57, 60, 63, 67])],
        [(50, [57, 60, 62, 65]), (43, [53, 59, 62, 65])], [(48, [58, 62, 63, 67]), (41, [57, 60, 63, 67])]]
HOOKS = [[(0, 77, 0.3), (0.67, 79, 0.3), (1, 81, 0.3), (1.67, 77, 0.3), (2, 74, 0.6), (3, 72, 0.3), (3.5, 74, 0.6)],
         [(0, 82, 0.3), (0.67, 81, 0.3), (1, 79, 0.3), (2, 77, 0.3), (2.67, 74, 0.3), (3, 77, 0.8)],
         [(0, 74, 0.3), (0.5, 77, 0.3), (1, 81, 0.5), (2, 84, 0.3), (2.67, 82, 0.3), (3, 81, 0.9)],
         [(0, 79, 0.4), (1, 77, 0.3), (1.67, 74, 0.3), (2, 72, 0.3), (2.67, 70, 0.3), (3, 70, 1.0)]]
BARS = 24


def jazz():
    bt = T / (BARS * 4)
    sw = 0.64
    EXT = int(3 * SR)
    m = np.zeros((L + EXT, 2))
    for bar in range(BARS):
        t = bar * 4 * bt
        chords = PROG[bar % 4]
        for b in range(4):
            tb = t + b * bt
            root, voic = chords[b // 2]
            nxt = PROG[(bar + (1 if b >= 2 else 0)) % 4][(b // 2 + 1) % 2][0]
            line = [root, root + 7, root + 4 if b < 2 else root + 3, nxt + 1]
            x = pizz(midi(line[b] - 12), bt * 0.6)
            put(m[:, 0], tb, x, 0.5)
            put(m[:, 1], tb, x, 0.5)
            if b % 2 == 1:       # skip note on the swung 'and' sometimes: tiptoe
                if bar % 2:
                    put(m[:, 0], tb + sw * bt, pizz(midi(line[b] - 12 + 2), bt * 0.3), 0.3)
                bz = brush()
                put(m[:, 0], tb - 0.02, bz, 0.08)
                put(m[:, 1], tb - 0.02, bz, 0.06)
                put(m[:, 1], tb, hat(), 0.1)
            r = ride()
            put(m[:, 1], tb, r, 0.08)
            put(m[:, 1], tb + sw * bt, hat(0.04), 0.05)
        # piano: short stabs on the and-of-1 and 3
        for h, (root, voic) in ((sw, chords[0]), (2, chords[1])):
            for i, nt in enumerate(voic):
                x = piano(midi(nt), bt * 0.45, 0.2)
                put(m[:, i % 2], t + h * bt + 0.003 * i, x)
                put(m[:, 1 - i % 2], t + h * bt + 0.003 * i + 0.01, x, 0.5)
        # celesta hook every other bar, plus a vibe echo an octave down
        if bar % 2 == 0:
            ph = HOOKS[(bar // 2) % 4]
            for st, nt, d in ph:
                x = celesta(midi(nt), d * bt + 0.6)
                put(m[:, 0], t + st * bt, x, 0.13)
                put(m[:, 1], t + st * bt + 0.012, x, 0.11)
                y = vibe(midi(nt - 12), d * bt + 0.5)
                put(m[:, 1], t + st * bt + 0.02, y, 0.05)
    for c in range(2):
        y = m[:, c].copy()
        acc = np.zeros_like(y)
        for d, g in ((0.029, 0.4), (0.041, 0.37), (0.053, 0.33), (0.067, 0.3)):
            k = int(d * SR * (1.05 if c else 1.0))
            buf = y.copy()
            for i in range(1, 5):
                buf[k * i:] += y[:-k * i] * g ** i
            acc += buf - y
        m[:, c] += filt(acc, 'low', 5000) * 0.18
    out = m[:L].copy()
    out[:EXT] += m[L:L + EXT]            # wrap the tail -> seamless loop
    return out


# ------------------------------------------------------------------ SFX
def blip(f0=900, f1=1400, dur=0.07):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / dur)


def popf(f0=700, f1=180, dur=0.09):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt / 0.02)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.03)


def zap(dur=0.9, dens=90):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.zeros(n)
    k = 0
    while k < n:
        L_ = int(SR * rng.uniform(0.002, 0.012))
        seg = rng.standard_normal(min(L_, n - k)) * rng.uniform(0.3, 1.0)
        x[k:k + len(seg)] += seg
        k += int(SR / dens * rng.uniform(0.3, 1.7))
    buzz = np.sign(np.sin(2 * np.pi * 120 * tt)) * 0.25
    y = filt(x, 'band', [1500, 9000]) + filt(buzz, 'band', [200, 3000])
    return y * np.minimum(1, tt / 0.01) * np.clip((dur - tt) / 0.08, 0, 1)


def chime(f=1568, dur=1.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * m * tt) * np.exp(-tt * (2.5 + m)) for m, a in ((1, 1), (2.76, 0.3), (5.4, 0.1)))


def sparkle(dur=1.0, n_=8, base=2093):
    out = np.zeros(int(dur * SR) + SR)
    for i in range(n_):
        put(out, i * dur / n_, chime(base * 2 ** (rng.integers(0, 8) / 12), 0.8), 0.5)
    return out


def power_down(dur=0.9):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = 700 * np.exp(-tt / 0.45) + 90
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 - tt / dur) * 0.8


def squish(dur=0.35):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = 160 + 120 * np.exp(-tt / 0.05)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.1)
    w = filt(rng.standard_normal(n), 'band', [300, 1500]) * np.exp(-tt / 0.06) * 0.4
    return x + w


def whoosh(dur=0.5, lo=300, hi=2500):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    out = np.zeros(n)
    x = rng.standard_normal(n)
    ch = 1024
    for i in range(0, n, ch):
        k = i / n
        fc = lo * (hi / lo) ** (math.sin(math.pi * k))
        seg = x[max(0, i - 512):i + ch]
        y = signal.sosfilt(signal.butter(2, [max(60, fc * 0.6), min(SR / 2 - 100, fc * 1.5)], 'band', fs=SR,
                                         output='sos'), seg)
        out[i:i + ch] = y[-len(x[i:i + ch]):]
    return out * np.sin(np.pi * tt / dur) ** 2


def ring(dur=0.8):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    gate = (np.sin(2 * np.pi * 22 * tt) > 0).astype(float)
    x = (np.sin(2 * np.pi * 2350 * tt) + 0.6 * np.sin(2 * np.pi * 3110 * tt)) * gate
    return filt(x, 'band', [1500, 6000]) * np.clip((dur - tt) / 0.05, 0, 1)


def thunder(dur=1.4):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return filt(rng.standard_normal(n), 'low', 180, 4) * np.exp(-tt / 0.45) * np.minimum(1, tt / 0.02) * 3


def marker(dur=0.05):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return filt(rng.standard_normal(n), 'band', [2500, 7000]) * np.sin(np.pi * tt / dur)


def click(dur=0.02):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return filt(rng.standard_normal(n), 'high', 2000) * np.exp(-tt / 0.003)



def slide(f0, f1, dur):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (tt / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / dur) ** 0.6


def buzz(dur=0.3, f=110):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 + np.sign(np.sin(2 * np.pi * f * 1.5 * tt)) * 0.3
    return filt(x, 'low', 1800) * np.clip((dur - tt) / 0.04, 0, 1) * np.minimum(1, tt / 0.005)


def rustle(dur=0.35):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    am = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 18 * tt + rng.uniform(0, 3)))
    return filt(rng.standard_normal(n), 'band', [1500, 7000]) * am * np.sin(np.pi * tt / dur)


def thud(dur=0.3):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = 70 + 90 * np.exp(-tt / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.08) + rustle(dur) * 0.3


def hiss(dur=0.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return filt(rng.standard_normal(n), 'band', [2500, 9000]) * np.minimum(1, tt / 0.05) * np.exp(-tt / 0.35)


def purr(dur=1.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    am = (0.5 + 0.5 * np.sin(2 * np.pi * 24 * tt)) ** 2
    return filt(rng.standard_normal(n), 'low', 260, 4) * am * np.sin(np.pi * tt / dur) * 3


def drone(dur=1.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 58.3 * tt)
    return x * np.minimum(1, tt / 0.5) * np.clip((dur - tt) / 0.2, 0, 1)


def build_sfx():
    s = np.zeros(L)
    a = lambda nm: pfr(nm)[0]

    def blink(t0, g=-30):
        put(s, t0, slide(900, 450, 0.42), db(g))
        put(s, t0 + 0.8, slide(450, 900, 0.42), db(g - 2))

    BL = [W('ngedip') - 0.02, W('pesan') + 0.02, W('ternyata') - 0.1, W('ngedip', 3) + 0.05]
    for b in BL:
        blink(b)
    for i in range(3):
        put(s, a('p02_sleep') + 0.12 + 0.18 * i, popf(500 + 150 * i, 900 + 150 * i, 0.07), db(-27))
    put(s, W('ngantuk') + 0.05, buzz(0.28), db(-30))
    env = W('pesan') + 0.45
    put(s, env, popf(400, 1000, 0.09), db(-24))
    put(s, env - 0.1, whoosh(0.45, 500, 2500), db(-30))
    put(s, W('dalam') - 0.15, rustle(0.45), db(-30))
    put(s, W('dalam') + 0.2, sparkle(1.2), db(-30))
    put(s, a('p04_year') - 0.2, whoosh(0.45, 300, 2500), db(-27))
    put(s, a('p04_year') + 0.05, popf(300, 700, 0.12), db(-22))
    put(s, W('inggris') - 0.1, popf(500, 900, 0.08), db(-25))
    tj = W('terbit') - 0.15
    put(s, tj + 0.28, thud(), db(-22))
    put(s, tj + 0.7, whoosh(0.6, 400, 1500), db(-33))
    put(s, W('ngedip', 2) - 0.02, chime(1760, 1.4), db(-31))
    for b in BL[2:]:
        for j in range(3):
            put(s, b + 0.75 + 0.12 * j, popf(600 + 200 * j, 1200 + 200 * j, 0.07), db(-27))
    put(s, a('p08_stranger') + 1.0, slide(500, 1100, 0.25), db(-28))
    a9, b9 = pfr('p09_walk')
    k = 0
    tt = a9 + 0.3
    while tt < b9 - 0.3:
        put(s, tt, click(0.015), db(-36 + 2 * (k % 2)))
        tt += 0.29
        k += 1
    put(s, W('ngedip', 4) - 0.02, chime(1568, 1.4), db(-31))
    put(s, a('p12_stare'), drone(pfr('p12_stare')[1] - a('p12_stare') + 0.3), db(-24))
    put(s, a('p13_threat') + 0.02, hiss(0.6), db(-26))
    put(s, a('p13_threat') + 0.08, popf(300, 700, 0.1), db(-24))
    put(s, W('lengah') - 0.2, slide(700, 200, 0.7) * 0.7, db(-30))
    a15 = a('p15_trust')
    put(s, a15 + 0.1, purr(1.7), db(-22))
    for j in range(5):
        put(s, a15 + 0.35 + 0.22 * j, popf(700 + 120 * j, 1300 + 120 * j, 0.07), db(-28))
    return s


def duck_env(vo, depth=-8):
    hop = 480
    rms = np.sqrt(np.convolve(vo ** 2, np.ones(hop) / hop, 'same'))
    on = (rms > db(-42)).astype(float)
    g = np.ones(L)
    lvl = 1.0
    for i in range(0, L, hop):
        tgt = db(depth) if on[i] else 1.0
        tc = 0.15 if tgt < lvl else 0.45
        lvl += (tgt - lvl) * (1 - math.exp(-hop / SR / tc))
        g[i:i + hop] = lvl
    return np.convolve(g, np.ones(2400) / 2400, 'same')


def main():
    sr, vo = wavfile.read(A / 'vo_clean.wav')
    vo = vo.astype(np.float64)
    if vo.ndim > 1:
        vo = vo.mean(axis=1)
    vo /= 32768.0 if np.abs(vo).max() > 2 else 1.0
    v = np.zeros(L)
    v[:min(L, len(vo))] = vo[:L]
    mus = jazz()
    t = np.arange(L) / SR
    fade = np.ones(L)                       # loop: music wraps seamlessly
    mus *= db(MUSIC_DB) / (np.sqrt(np.mean(mus ** 2)) + 1e-9)
    g = duck_env(v)
    n = int(0.35 * SR)                       # the loop restarts ducked -> glide into that level
    g[-n:] = g[-n:] * np.linspace(1, 0, n) + g[0] * np.linspace(0, 1, n)
    mus *= (fade * g)[:, None]
    sfx = build_sfx()
    mix = mus + (v + sfx)[:, None]
    mix *= min(1.0, db(-1.5) / np.abs(mix).max())
    for name, x in (('music', mus), ('sfx', sfx), ('mix', mix)):
        wavfile.write(A / f'{name}.wav', SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))
    print('MIX', A / 'mix.wav', f'{T:.2f}s')


main()
