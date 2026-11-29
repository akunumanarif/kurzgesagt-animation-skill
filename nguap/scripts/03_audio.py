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
from timeline import N, T, FPS, W, S, frames, piece_list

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


def pop(f=900, dur=0.12):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    fr_ = f * (1 + 1.5 * np.exp(-tt * 60))
    return np.sin(2 * np.pi * np.cumsum(fr_) / SR) * np.exp(-tt * 30) * 0.8


def wub(dur=0.5, f=220):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * tt)) * np.sin(np.pi * tt / dur)
    return lp(x, 1200) * 0.6


def shimmer(dur=1.4, base=1046):
    out = np.zeros(int(dur * SR))
    for k, m in enumerate((1, 1.25, 1.5, 2.0)):
        x = ting(dur - k * 0.08, base * m, 0.4)
        i = int(k * 0.08 * SR)
        out[i:i + len(x)] += x * 0.5
    return out


def build_sfx():
    s = np.zeros(L)
    # soft whooshes on the cuts
    for p in piece_list()[1:]:
        put(s, p['f0'] / FPS - 0.28, whoosh(0.5, 250, 2500), db(-16))
    # yawn spread: a little pop per person catching it
    for k, tt_ in enumerate((2.55, 3.55, 3.8, 4.1)):
        put(s, tt_, pop(500 + 120 * k), db(-15))
    # sound waves into the ear
    for i in range(6):
        put(s, frames('p04_sound')[0] / FPS + i * 0.16, wub(0.45, 200 + 15 * i), db(-14))
    # the word pops in
    put(s, W('nguap', 3) - 0.06, pop(1200, 0.15), db(-8))
    put(s, W('nguap', 3) - 0.02, ting(0.6, 1568, 0.4), db(-18))
    # brain lights up, the signal jumps across
    put(s, S(3)['start'] + 0.1, fade(riser(0.6, 200, 900), 0.02, 0.1), db(-14))
    t_go, t_hit = W('nguap', 4) - 0.1, W('otakmu') + 0.15
    put(s, t_go, fade(riser(t_hit - t_go, 300, 1800), 0.02, 0.02), db(-12))
    put(s, t_hit, ting(1.0, 1318, 0.8), db(-10))
    put(s, t_hit, hit(220, 0.2, 0.3), db(-12))
    put(s, frames('p09_practice')[0] / FPS + 0.45, tick(), db(-8))
    # warm connection, flare on 'empati'
    put(s, S(4)['start'] + 0.15, shimmer(1.2, 784), db(-16))
    put(s, W('empati') - 0.05, shimmer(1.6, 1046), db(-10))
    # dog yawn squeak-ish rise
    put(s, W('ketularan', 2) - 0.2, fade(wub(0.9, 520), 0.05, 0.3), db(-14))
    # the reveal: soft riser into the seam, wraps to the hook
    put(s, W('aku') - 0.2, fade(riser(T - W('aku') + 0.4, 120, 600), 0.3, 0.2), db(-16))
    return s


def build_music():
    """sleepy lo-fi loop: 48 beats over exactly the loop; Fmaj7 Em7 Dm7 Cmaj7, soft keys, brushed beat"""
    m = np.zeros(L)
    beats = 48
    bt = T / beats
    chords = [[41, 57, 60, 64, 69], [40, 55, 59, 62, 67], [38, 53, 57, 60, 65], [36, 55, 59, 60, 64]]
    for b in range(12):
        ch = chords[b % 4]
        tb = b * 4 * bt
        n = int(4 * bt * SR)
        tt = np.arange(n) / SR
        x = sum(np.sin(2 * np.pi * midi(p) * tt + 0.3 * np.sin(2 * np.pi * 5 * tt)) * (0.6 if i else 0.8)
                for i, p in enumerate(ch[1:]))
        x = lp(x * (np.exp(-tt * 1.2) * 0.8 + 0.2) * np.minimum(1, tt / 0.02), 1800)
        put(m, tb, fade(x, 0.01, 0.15), 0.07)
        bass = np.sin(2 * np.pi * midi(ch[0] - 12 + 12) * tt) * np.exp(-tt * 0.8)
        put(m, tb, fade(bass, 0.01, 0.1), 0.22)
    for k in range(beats):
        tk = k * bt
        if k % 4 in (0, 2) or k % 8 == 7:
            put(m, tk, boom(0.3, 95, 45), 0.22)
        if k % 4 in (1, 3):
            nn = int(0.22 * SR)
            sn = bp(rng.standard_normal(nn), 700, 4000) * np.exp(-np.arange(nn) / SR * 14)
            put(m, tk, sn, 0.07)
        nn = int(0.05 * SR)
        hat = hp(rng.standard_normal(nn), 6000) * np.exp(-np.arange(nn) / SR * 60)
        put(m, tk + bt / 2, hat, 0.04)
    # vinyl crackle bed
    m += crackle(T)[:L] * 0.05 if len(crackle(1.0)) else 0
    return m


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
