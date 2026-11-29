"""Music bed + SFX, synthesized, mixed into a CIRCULAR buffer of exactly the loop length
(anything that rings past the end wraps to the start -> seamless loop). Writes:
  audio/music.wav, audio/sfx.wav, audio/mix.wav (VO + music + sfx, -14 LUFS target applied in assembly)
"""
import sys, json, math, subprocess
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
from timeline import N, T, FPS, BEAT

SR = 48000
L = int(round(T * SR))
rng = np.random.default_rng(7)
t_all = np.arange(L) / SR


def db(x):
    return 10 ** (x / 20)


def lp(x, fc, order=2):
    sos = signal.butter(order, fc, 'low', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def hp(x, fc, order=2):
    sos = signal.butter(order, fc, 'high', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], 'band', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def put(buf, t0, x, gain=1.0):
    """add x at time t0 into circular buffer"""
    i0 = int(round(t0 * SR)) % L
    n = len(x)
    idx = (np.arange(n) + i0) % L
    np.add.at(buf, idx, x * gain)


def env_ad(n, a, d_curve=4.0):
    na = max(1, int(a * SR))
    e = np.ones(n)
    e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-d_curve * np.linspace(0, 1, n - na))
    return e


def midi(m):
    return 440 * 2 ** ((m - 69) / 12)


# ------------------------------------------------------------------ SFX
def whoosh(dur=0.6, lo=300, hi=3500, peak=0.55):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    tt = np.linspace(0, 1, n)
    # moving band-pass: process in chunks
    out = np.zeros(n)
    ch = 1024
    for i in range(0, n, ch):
        k = i / n
        fc = lo * (hi / lo) ** (math.sin(math.pi * min(1, k / peak / 2)) if k < peak else 1 - (k - peak) / (1 - peak) * 0.6)
        seg = x[max(0, i - 512):i + ch]
        y = bp(seg, max(60, fc * 0.5), min(SR / 2 - 100, fc * 1.6))
        out[i:i + ch] = y[-len(x[i:i + ch]):]
    e = np.where(tt < peak, (tt / peak) ** 2, np.exp(-5 * (tt - peak) / (1 - peak)))
    return out * e * 0.9


def boom(dur=1.6, f0=90, f1=32):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-tt * 2.2)
    x += lp(rng.standard_normal(n), 400) * np.exp(-tt * 9) * 0.6
    return np.tanh(x * 1.6) * 0.9


def ting(dur=1.8, f=1568, bright=1.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 2.5) +
         0.5 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 4) * bright +
         0.3 * np.sin(2 * np.pi * f * 3.98 * tt) * np.exp(-tt * 7) * bright +
         0.25 * np.sin(2 * np.pi * f * 1.5 * tt + 1) * np.exp(-tt * 3))
    x *= np.minimum(1, tt / 0.003)
    # shimmer
    x *= 1 + 0.15 * np.sin(2 * np.pi * 7 * tt)
    return x * 0.5


def hit(f=180, dur=0.25, noise=0.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 40))) * np.exp(-tt * 22)
    x += hp(rng.standard_normal(n), 1500) * np.exp(-tt * 60) * noise
    return x * 0.7


def tick(dur=0.05):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 2500, 6000) * np.exp(-tt * 140)
    x += np.sin(2 * np.pi * 1200 * tt) * np.exp(-tt * 90) * 0.5
    return x * 0.8


def riser(dur, f0=150, f1=1200):
    n = int(dur * SR)
    tt = np.linspace(0, 1, n)
    f = f0 * (f1 / f0) ** tt
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = 0.4 * np.sin(ph) + 0.25 * np.sin(ph * 1.5)
    nz = hp(rng.standard_normal(n), 2000) * tt ** 2 * 0.5
    return (x * tt ** 1.5 + nz) * 0.6


def noise_bed(dur, fc, gain):
    n = int(dur * SR)
    return lp(rng.standard_normal(n), fc, 4) * gain


def crackle(dur):
    n = int(dur * SR)
    x = lp(rng.standard_normal(n), 900) * 0.08
    for _ in range(int(dur * 35)):
        i = rng.integers(0, n - 800)
        k = rng.uniform(0.2, 1.0)
        x[i:i + 600] += hp(rng.standard_normal(600), 2500) * np.exp(-np.arange(600) / 60) * k
    return x * 0.5


def fade(x, fi=0.05, fo=0.2):
    n = len(x)
    a, b = int(fi * SR), int(fo * SR)
    e = np.ones(n)
    if a:
        e[:a] = np.linspace(0, 1, a)
    if b:
        e[-b:] = np.linspace(1, 0, b)
    return x * e


def heartbeat():
    return np.concatenate([boom(0.18, 70, 40) * 0.9, np.zeros(int(0.12 * SR)), boom(0.22, 60, 35) * 0.7])


def beep(f=1000, dur=0.09):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt) * np.minimum(1, tt / 0.004) * np.minimum(1, (dur - tt) / 0.01) * 0.6


def ring(dur=1.5, f=4200):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt) * np.exp(-tt * 1.8) * np.minimum(1, tt / 0.05) * 0.35


def crack():
    n = int(0.35 * SR)
    tt = np.arange(n) / SR
    x = hp(rng.standard_normal(n), 1200) * np.exp(-tt * 35)
    for k in range(5):
        i = int(rng.uniform(0, 0.05) * SR)
        x[i:i + 200] += rng.standard_normal(200) * np.exp(-np.arange(200) / 30) * 1.5
    return np.tanh(x * 1.5) * 0.7


def inhale(dur):
    n = int(dur * SR)
    tt = np.linspace(0, 1, n)
    x = bp(rng.standard_normal(n), 600, 3500) * (tt ** 1.5) * 0.5
    return x


def build_sfx():
    s = np.zeros(L)
    # tension bed under the hook (wraps across the loop seam)
    put(s, 22.9, fade(riser(T - 22.9 + 2.2, 90, 520), 0.2, 0.15), db(-12))
    put(s, 22.9, fade(noise_bed(T - 22.9 + 2.2, 120, 0.8), 0.4, 0.3), db(-10))
    # transitions
    for tt_, g in ((1.36, -12), (2.17, -8), (4.08, -10), (5.74, -10), (6.90, -12), (8.04, -7), (9.38, -9),
                   (10.58, -8), (12.85, -12), (14.0, -10), (15.64, -9), (17.40, -9), (18.66, -10), (19.95, -12),
                   (21.20, -10), (21.92, -12)):
        put(s, tt_ - 0.3, whoosh(0.55), db(g))
    # sneeze explanation
    put(s, 2.2, inhale(BEAT['ledakan'] - 2.2), db(-8))
    put(s, BEAT['ledakan'], boom(1.2, 120, 40), db(-4))
    put(s, BEAT['ledakan'] - 0.05, whoosh(0.8, 400, 7000, 0.25), db(-3))
    put(s, BEAT['hidung'] + 0.05, hit(140, 0.2, 0.9), db(-8))           # hand slaps over the face
    put(s, 5.74, fade(riser(2.2, 60, 260), 0.1, 0.3), db(-10))           # pressure building
    put(s, 5.74, fade(noise_bed(2.3, 160, 0.9), 0.2, 0.3), db(-9))
    for k, tt_ in enumerate((6.96, 7.15, 7.32)):
        put(s, tt_, ting(0.5, 1046 * 2 ** (k / 4), 0.5), db(-14))
    # ear: pressure, POP, then ringing (tinnitus)
    put(s, 9.38, fade(riser(BEAT['robek1'] - 9.38, 200, 1400), 0.05, 0.02), db(-10))
    put(s, BEAT['robek1'], boom(0.7, 180, 60), db(-2))
    put(s, BEAT['robek1'], crack(), db(-6))
    put(s, BEAT['robek1'] + 0.05, ring(1.6, 4300), db(-14))
    # eye: heartbeat throbs, then a wet burst
    for tt_ in (11.0, 11.55, 12.05):
        put(s, tt_, heartbeat(), db(-6))
    put(s, BEAT['pecah'], hit(90, 0.4, 0.4), db(-4))
    put(s, BEAT['pecah'], crack() * 0.5, db(-10))
    # the turn: deep hit on "parah", stamp on "beneran", then silence
    put(s, BEAT['parah'], boom(1.6, 70, 28), db(-6))
    put(s, BEAT['beneran'] + 0.05, hit(70, 0.35, 0.5), db(-3))
    # UK case
    put(s, BEAT['robek2'], crack(), db(-3))
    put(s, BEAT['robek2'], boom(0.9, 120, 40), db(-6))
    # hospital monitor beeps
    tt_ = 18.75
    while tt_ < 21.15:
        put(s, tt_, beep(988), db(-16))
        tt_ += 0.82
    put(s, BEAT['jarang'], ting(0.7, 1318, 0.3), db(-18))
    return s


def build_music():
    """one loopable beat: 48 beats over exactly the loop (12 bars of 4/4). Stops for the dramatic pause."""
    m = np.zeros(L)
    beats = 48
    bt = T / beats
    chords = [[45, 52, 57, 60, 64], [41, 48, 53, 57, 60], [43, 50, 55, 59, 62], [40, 47, 52, 56, 59]]  # Am F G E
    bars = 12
    for b in range(bars):
        ch = chords[b % 4]
        tb = b * 4 * bt
        # plucked stabs on 1, 2&, 3, 4&
        for off in (0, 1.5, 2, 3.5):
            n = int(0.35 * SR)
            tt = np.arange(n) / SR
            x = sum(np.sin(2 * np.pi * midi(p + 12) * tt) * (0.5 if i else 1) for i, p in enumerate(ch[1:4]))
            x = lp(x * np.exp(-tt * 10) * np.minimum(1, tt / 0.003), 2500)
            put(m, tb + off * bt, x, 0.10)
        # bass
        n = int(4 * bt * SR)
        tt = np.arange(n) / SR
        bass = np.sin(2 * np.pi * midi(ch[0] - 12) * tt) * (0.55 + 0.45 * np.exp(-((tt % bt) * 6)))
        put(m, tb, fade(bass, 0.01, 0.05), 0.30)
    for k in range(beats):
        tk = k * bt
        put(m, tk, boom(0.35, 120, 45), 0.35)                              # kick every beat
        n = int(0.06 * SR)
        hat = hp(rng.standard_normal(n), 7000) * np.exp(-np.arange(n) / SR * 70)
        put(m, tk + bt / 2, hat, 0.08)                                     # off-beat hat
        if k % 2 == 1:
            n = int(0.18 * SR)
            sn = bp(rng.standard_normal(n), 900, 5000) * np.exp(-np.arange(n) / SR * 22)
            put(m, tk, sn, 0.12)                                           # clap on 2 and 4
    # dramatic stop: silence from 'beneran' end to 'Seorang', darker (low-passed) for the UK story
    g = np.ones(L)
    a, b = int((BEAT['pause0'] - 0.05) * SR), int(BEAT['seorang'] * SR)
    g[a - int(0.03 * SR):a] = np.linspace(1, 0, int(0.03 * SR))
    g[a:b] = 0.0
    dark = lp(m, 600, 2)
    i0, i1 = int(BEAT['seorang'] * SR), int(18.66 * SR)
    m2 = m.copy()
    m2[i0:i1] = dark[i0:i1] * 1.4
    # duck under the eye/ear hits slightly
    return m2 * g


def write(path, x):
    wavfile.write(path, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))


def main():
    sfx = build_sfx()
    mus = build_music()
    sr0, vo = wavfile.read(ROOT / 'audio' / 'vo_clean.wav')
    vo = vo.astype(np.float64) / 32768
    if sr0 != SR:
        vo = signal.resample_poly(vo, SR, sr0)
    v = np.zeros(L)
    v[:min(L, len(vo))] = vo[:L]
    rms = lambda x: np.sqrt(np.mean(x[np.abs(x) > 1e-4] ** 2))
    mus *= rms(v) / rms(mus) * db(-15)
    sfx *= rms(v) / (np.sqrt(np.mean(sfx ** 2)) + 1e-9) * db(-9)
    mix = v + mus + sfx
    peak = np.max(np.abs(mix))
    mix = mix / peak * db(-1.5)
    write(ROOT / 'audio' / 'music.wav', mus / peak * db(-1.5))
    write(ROOT / 'audio' / 'sfx.wav', sfx / peak * db(-1.5))
    write(ROOT / 'audio' / 'mix.wav', mix)
    print('loop', L / SR, 's; peak', peak)


if __name__ == '__main__':
    main()
