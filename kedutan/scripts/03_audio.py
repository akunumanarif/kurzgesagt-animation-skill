"""Audio for 'Kedutan': VO + cheerful swing-jazz backsound (instrumental, synthesized here) + cartoon SFX
-> audio/mix.wav (stereo 48 kHz).   usage: 03_audio.py [music_db]
Jazz: F major, ~152 bpm swing. Upright bass walking, ride + hats + brushes, piano 'Charleston' comping,
vibraphone hook in the gaps. Ducked under the voice.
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


# chords (root, voicing) in F: | Fmaj7 | Dm7 | Gm7 | C7 |  | Am7 D7 | Gm7 C7 | Fmaj7 | C7 |
PROG = [(53, [57, 60, 64, 67]), (50, [57, 60, 62, 65]), (55, [58, 62, 65, 69]), (48, [58, 62, 64, 69]),
        (57, [60, 64, 67, 71]), (50, [57, 60, 62, 66]), (55, [58, 62, 65, 69]), (48, [58, 62, 64, 67])]
VIBE_PHRASES = [[(0, 72, 0.5), (0.67, 74, 0.33), (1, 77, 0.5), (2, 81, 1.0), (3, 79, 0.9)],
                [(0, 81, 0.5), (0.67, 79, 0.33), (1, 77, 0.5), (1.67, 74, 0.33), (2, 72, 1.5)],
                [(0, 69, 0.5), (0.67, 72, 0.33), (1, 74, 0.5), (2, 77, 0.4), (2.67, 76, 0.33), (3, 77, 1.0)]]


def jazz():
    bpm = 152
    bt = 60 / bpm
    sw = 2 / 3                                   # swing 'and'
    m = np.zeros((L, 2))
    gaps = [(R(i)['e'], R(i + 1)['s']) for i in range(1, 19)]
    beat, t = 0, 0.15
    bar = 0
    while t < T + 1:
        root, voic = PROG[bar % len(PROG)]
        nroot = PROG[(bar + 1) % len(PROG)][0]
        walk = [root, root + 4 if (voic[1] - root) % 12 == 4 else root + 3, root + 7, nroot + (1 if bar % 2 else -1)]
        for b in range(4):
            tb = t + b * bt
            # bass
            x = bass(midi(walk[b] - 12), bt * 0.95)
            put(m[:, 0], tb, x, 0.55)
            put(m[:, 1], tb, x, 0.55)
            # ride: 1, 2, 2&, 3, 4, 4&
            r = ride()
            put(m[:, 1], tb, r, 0.16 if b % 2 == 0 else 0.13)
            put(m[:, 0], tb, r, 0.08)
            if b % 2 == 1:
                put(m[:, 1], tb + sw * bt, ride(), 0.09)
                put(m[:, 0], tb, hat(), 0.12)               # foot hat on 2 & 4
                bz = brush()
                put(m[:, 0], tb - 0.02, bz, 0.07)
                put(m[:, 1], tb - 0.02, bz, 0.05)
            if b == 0 and bar % 2 == 0:
                put(m[:, 0], tb, kick(), 0.18)
                put(m[:, 1], tb, kick(), 0.18)
        # piano: Charleston (1, and-of-2) with small variation
        hits = [0, 1 + sw] if bar % 4 != 3 else [0, 2 + sw, 3 + sw]
        for h in hits:
            for i, nt in enumerate(voic):
                x = piano(midi(nt), bt * 0.9, 0.22)
                put(m[:, i % 2], t + h * bt + 0.004 * i, x)
                put(m[:, 1 - i % 2], t + h * bt + 0.004 * i + 0.01, x, 0.5)
        # vibraphone hook mostly where the voice pauses
        if bar % 2 == 0:
            in_gap = any(a - 0.2 <= t and t + 2 * bt <= b + 0.6 for a, b in gaps) or t < 0.2 or t > R(19)['s'] - 0.5
            ph = VIBE_PHRASES[(bar // 2) % len(VIBE_PHRASES)]
            g = 0.22 if in_gap else 0.09
            for st, nt, d in ph:
                x = vibe(midi(nt), d * bt + 0.8)
                put(m[:, 0], t + st * bt, x, g)
                put(m[:, 1], t + st * bt + 0.012, x, g * 0.8)
        t += 4 * bt
        bar += 1
    # room: short stereo reverb (comb bank)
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
    return m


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


def build_sfx():
    s = np.zeros(L)
    a = lambda nm: pfr(nm)[0]
    # hook: twitch blips + hearts pop
    for t0 in (0.35, 1.45, 2.35, 3.55):
        for k in range(3):
            put(s, t0 + 0.09 * k, blip(1100, 1500, 0.05), db(-28))
    t_pop = W('kangen') + 0.3
    for i in range(6):
        put(s, W('pertanda') - 0.1 + 0.12 * i, popf(500, 900, 0.07), db(-30))
        put(s, t_pop + 0.06 * i, popf(900, 200, 0.09), db(-24))
    put(s, a('p02_zap') - 0.25, whoosh(0.5, 400, 3000), db(-26))
    put(s, W('korsleting') - 0.1, zap(1.1), db(-24))
    put(s, W('orbicularis'), chime(1568, 1.6), db(-28))
    put(s, W('menutup') + 0.05, blip(600, 300, 0.25), db(-30))
    p04 = [a('p04_nerve') + 0.35, a('p04_nerve') + 1.35]
    for p in p04:
        put(s, p, blip(400, 1200, 0.5) * 0.6, db(-30))
    put(s, a('p05_tired') + 0.25, power_down(1.0), db(-26))
    rog = [a('p06_rogue') + 0.45 + i * 0.72 + (0.12 if i % 2 else 0) for i in range(6)]
    for r in rog:
        put(s, r, blip(1800, 2600, 0.05), db(-30))
        put(s, r + 0.38, zap(0.18, 140), db(-28))
    put(s, a('p07_fiber') - 0.2, whoosh(0.6, 200, 1600), db(-25))
    for k in (W('kontraksi', 1), W('kontraksi', 2)):
        put(s, k - 0.62, blip(300, 900, 0.5) * 0.5, db(-30))
        put(s, k - 0.04, squish(0.4), db(-20))
    put(s, W('lepas'), whoosh(0.35, 500, 1200), db(-30))
    a8 = a('p08_twitch')
    for t0, d in ((a8 + 0.2, 0.6), (a8 + 1.05, 0.9), (a8 + 2.15, 0.45)):
        for k in range(int(d / 0.09)):
            put(s, t0 + 0.09 * k, blip(1200, 1600, 0.04), db(-31))
    put(s, a('p09_desk') - 0.2, whoosh(0.5, 250, 1800), db(-28))
    put(s, a('p10_sleep') + 0.02, popf(400, 900, 0.08), db(-24))
    put(s, a('p10_sleep') + 0.08, ring(0.85), db(-30))
    for i in range(4):
        put(s, a('p11_coffee') + 0.02 + 0.18 * i, popf(500 + 120 * i, 1000 + 150 * i, 0.08), db(-24))
    put(s, a('p12_screen') + 0.05, blip(200, 260, 1.2) * 0.4, db(-32))
    a13 = a('p13_stress')
    put(s, a13, popf(300, 600, 0.1), db(-24))
    for d in (0.42, 0.85):
        put(s, a13 + d, zap(0.12, 200), db(-26))
    put(s, a13 + 0.45, thunder(1.4), db(-20))
    put(s, a('p14_good') + 1.2, sparkle(1.2), db(-30))
    a15 = a('p15_weeks')
    for d in range(31):
        put(s, a15 + 0.08 + d * 0.05, marker(0.045), db(-31))
    put(s, a15 + 1.75, whoosh(0.45, 600, 3000), db(-27))
    for d in range(22):
        put(s, a15 + 2.15 + d * 0.045, marker(0.04), db(-31))
    for i in range(4):
        put(s, W('merembet') + 0.05 + i * 0.55, zap(0.35, 120), db(-28))
    put(s, a('p17_doctor') + 0.15, click(), db(-24))
    put(s, R(19)['s'] + 0.25, chime(2093, 1.2), db(-27))
    put(s, R(19)['s'] + 0.4, popf(500, 900, 0.07), db(-26))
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
    fade = np.minimum(1, t / 0.02) * np.clip((T - t) / 0.03, 0, 1)      # loop: music runs edge to edge
    mus *= db(MUSIC_DB) / (np.sqrt(np.mean(mus ** 2)) + 1e-9)
    mus *= (fade * duck_env(v))[:, None]
    sfx = build_sfx()
    mix = mus + (v + sfx)[:, None]
    mix *= min(1.0, db(-1.5) / np.abs(mix).max())
    for name, x in (('music', mus), ('sfx', sfx), ('mix', mix)):
        wavfile.write(A / f'{name}.wav', SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))
    print('MIX', A / 'mix.wav', f'{T:.2f}s')


main()
