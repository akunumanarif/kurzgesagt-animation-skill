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
from timeline import N, T, FPS, BEAT, IGNITE_U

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


def build_sfx():
    s = np.zeros(L)
    # core rumble bed: P17 + P1 (continuous across the loop seam), P4-P6, P9
    for a, b in ((26.40, T + 1.80), (4.30, 9.94), (12.58, 13.495)):
        put(s, a, fade(noise_bed(b - a, 90, 0.9), 0.25, 0.25), db(-6))
    # transitions
    for tt_, g in ((1.80, -8), (2.51, -6), (4.30, -10), (5.73, -10), (8.88, -4), (9.94, -9), (11.40, -10),
                   (12.58, -10), (13.495, -8), (16.15, -6), (19.25, -6), (21.45, -8), (22.95, -9), (24.42, -5),
                   (26.38, -6)):
        w = whoosh(0.55)
        put(s, tt_ - 0.55 * 0.55, w, db(g))
    # photon born (ignition) + eye flashes
    put(s, IGNITE_U + T, ting(2.4, 1568), db(-4))
    put(s, IGNITE_U + T, boom(1.2, 70, 35), db(-9))
    put(s, BEAT['mata'] + 0.42, ting(1.0, 2093, 0.6), db(-12))
    put(s, BEAT['sini'] + 0.10, ting(2.0, 1318, 1.0), db(-5))
    put(s, BEAT['sini'] + 0.10, boom(1.0, 60, 30), db(-12))
    # thermometer
    put(s, 4.35, riser(0.95, 200, 1600), db(-10))
    put(s, 5.27, hit(320, 0.3, 1.0), db(-6))
    put(s, 5.27, ting(0.8, 2637, 0.4), db(-16))
    # bounces
    for i, h in enumerate((5.98, BEAT['terjebak'] + 0.05, 6.62, BEAT['ditabrak'] + 0.05, 7.22,
                           BEAT['dipantulkan'] + 0.05, 7.98)):
        put(s, h, hit(160 + 40 * (i % 3), 0.25, 0.7), db(-6 if i in (1, 3, 5) else -10))
    put(s, BEAT['diserap'] + 0.06, hit(90, 0.5, 0.3), db(-5))
    put(s, BEAT['diserap'] + 0.38, ting(0.6, 2349, 0.5), db(-14))
    for h in (0.22, 0.5, 0.78, 1.05):
        put(s, 12.58 + h, hit(200, 0.2, 0.5), db(-14))
    # time passing: clock ticks accelerating
    tt_ = 9.94
    gap = 0.5
    while tt_ < 13.4:
        put(s, tt_, tick(), db(-12))
        tt_ += gap
        gap = max(0.11, gap * 0.88)
    put(s, 9.94, fade(crackle(1.5), 0.05, 0.3), db(-8))
    put(s, 11.40, fade(noise_bed(1.2, 600, 0.5), 0.2, 0.3), db(-12))
    # breakout: tension riser into boom
    put(s, 13.6, riser(BEAT['bebas'] - 13.6, 80, 900), db(-11))
    put(s, BEAT['bebas'] + 0.02, boom(1.8, 100, 30), db(-2))
    put(s, BEAT['bebas'] - 0.1, whoosh(0.9, 200, 5000, 0.3), db(-4))
    # speed: planets passing
    put(s, BEAT['km'] + 0.0, whoosh(0.7, 150, 2000, 0.6), db(-6))
    put(s, 18.25, whoosh(0.8, 120, 1800, 0.6), db(-6))
    put(s, 16.2, fade(noise_bed(3.0, 300, 0.6), 0.3, 0.4), db(-14))
    # earth entry
    put(s, 20.3, whoosh(1.2, 300, 6000, 0.85), db(-6))
    # sun return riser
    put(s, 24.65, riser(1.75, 60, 700), db(-9))
    return s


# ------------------------------------------------------------------ music (loop-perfect)
def pad_voice(f, n, det=0.006):
    tt = np.arange(n) / SR
    x = np.zeros(n)
    for d in (-det, 0, det):
        ph = 2 * np.pi * f * (1 + d) * tt + rng.uniform(0, 6.28)
        x += np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.18 * np.sin(3 * ph)
    return x / 3


def build_music():
    m = np.zeros(L)
    beats = 48
    bt = T / beats
    # Dm9 - Bbmaj7 - Fadd9 - C(sus)   (one chord per 12 beats)
    chords = [[50, 57, 62, 64, 65], [46, 53, 57, 62, 65], [41, 53, 57, 60, 67], [48, 55, 60, 62, 67]]
    clen = 12 * bt
    for ci, ch in enumerate(chords):
        n = int((clen + 1.5) * SR)
        x = sum(pad_voice(midi(p), n) for p in ch) / len(ch)
        x = lp(x, 1400)
        e = np.ones(n)
        a = int(0.8 * SR)
        e[:a] = np.linspace(0, 1, a) ** 2
        e[-int(1.5 * SR):] = np.linspace(1, 0, int(1.5 * SR))
        put(m, ci * clen - 0.4, x * e, 0.55)
        # bass
        bn = int(clen * SR)
        tb = np.arange(bn) / SR
        bass = np.sin(2 * np.pi * midi(ch[0] - 12) * tb) * (0.6 + 0.4 * np.exp(-((tb % (2 * bt)) * 3)))
        put(m, ci * clen, fade(bass, 0.05, 0.3), 0.35)
    # gentle plucked arpeggio (8ths); brighter after the breakout
    arp_pat = [0, 2, 3, 4, 3, 2, 1, 2]
    for k in range(beats * 2):
        tk = k * bt / 2
        ch = chords[int(tk // clen) % 4]
        note = ch[arp_pat[k % 8] % len(ch)] + 12
        n = int(0.6 * SR)
        tt = np.arange(n) / SR
        x = (np.sin(2 * np.pi * midi(note) * tt) + 0.3 * np.sin(4 * np.pi * midi(note) * tt)) * np.exp(-tt * 7)
        x *= np.minimum(1, tt / 0.004)
        energy = 1.0 if BEAT['bebas'] <= tk < 21.45 else 0.55
        if 21.45 <= tk < 24.6:
            energy = 0.0          # music drops: the eye moment
        put(m, tk, x, 0.16 * energy)
    # soft kick pulse after the breakout (driving)
    for k in range(beats):
        tk = k * bt
        if BEAT['bebas'] + 0.3 <= tk < 21.3:
            put(m, tk, boom(0.4, 110, 45), 0.22)
    # duck the whole music bed around the eye moment
    g = np.ones(L)
    for a, b, lv in ((21.45, 24.6, db(-12)),):
        i0, i1 = int(a * SR), int(b * SR)
        r = int(0.35 * SR)
        g[i0:i1] = lv
        g[i0 - r:i0] = np.linspace(1, lv, r)
        g[i1:i1 + r] = np.linspace(lv, 1, r)
    return m * g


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
    # music ~18 dB under the voice, sfx ~8 dB under
    mus *= rms(v) / rms(mus) * db(-18)
    sfx *= rms(v) / (np.sqrt(np.mean(sfx ** 2)) + 1e-9) * db(-10)
    mix = v + mus + sfx
    peak = np.max(np.abs(mix))
    mix = mix / peak * db(-1.5)
    write(ROOT / 'audio' / 'music.wav', mus / peak * db(-1.5))
    write(ROOT / 'audio' / 'sfx.wav', sfx / peak * db(-1.5))
    write(ROOT / 'audio' / 'mix.wav', mix)
    print('loop', L / SR, 's; peak', peak)


if __name__ == '__main__':
    main()
