"""audiokit: everything audio for the Shorts, numpy/scipy only (no samples, no licences needed).
  - helpers: db, filt, put, midi, env_ad
  - instruments: bass, pizz, piano, vibe, celesta, ride, hat, brush, kick
  - SFX: blip, popf, zap, chime, sparkle, power_down, squish, whoosh, ring, thunder, marker, click, slide,
         buzz, rustle, thud, hiss, purr, drone, sub_swell
  - music beds: jazz_loop (cute swing jazz, loops seamlessly), piano_bed (slow emotional), load_song (user file)
  - mixing: duck_env, mixdown
Run with the project .venv python (numpy, scipy, pillow).
"""
import math, subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
rng = np.random.default_rng(7)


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


def sub_swell(dur=2.5, f=55):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt) * np.sin(np.pi * tt / dur) ** 2


# ------------------------------------------------------------------ music beds
JAZZ_BB = dict(
    # Bb: | Bbmaj7 G7 | Cm7 F7 | Dm7 G7 | Cm7 F7 |  (rhythm-changes-ish, cute)
    prog=[[(46, [57, 62, 65, 69]), (43, [53, 59, 62, 65])], [(48, [58, 62, 63, 67]), (41, [57, 60, 63, 67])],
          [(50, [57, 60, 62, 65]), (43, [53, 59, 62, 65])], [(48, [58, 62, 63, 67]), (41, [57, 60, 63, 67])]],
    hooks=[[(0, 77, 0.3), (0.67, 79, 0.3), (1, 81, 0.3), (1.67, 77, 0.3), (2, 74, 0.6), (3, 72, 0.3), (3.5, 74, 0.6)],
           [(0, 82, 0.3), (0.67, 81, 0.3), (1, 79, 0.3), (2, 77, 0.3), (2.67, 74, 0.3), (3, 77, 0.8)],
           [(0, 74, 0.3), (0.5, 77, 0.3), (1, 81, 0.5), (2, 84, 0.3), (2.67, 82, 0.3), (3, 81, 0.9)],
           [(0, 79, 0.4), (1, 77, 0.3), (1.67, 74, 0.3), (2, 72, 0.3), (2.67, 70, 0.3), (3, 70, 1.0)]])


def bars_for(T, bpm_target=150):
    """whole number of 4/4 bars closest to bpm_target -> music length == video length (seamless loop)"""
    return max(4, int(round(T / (4 * 60 / bpm_target))))


def jazz_loop(T, bars=None, key=JAZZ_BB, loop=True, sw=0.64):
    """cute 'cat-walk' swing jazz: pizz walking bass, brushes/ride, piano stabs, celesta+vibe hook.
    Tempo = T / (bars*4) so the piece is exactly T long; with loop=True the reverb tail wraps to the start."""
    L = int(round(T * SR))
    bars = bars or bars_for(T)
    PROG, HOOKS = key['prog'], key['hooks']
    bt = T / (bars * 4)
    EXT = int(3 * SR)
    m = np.zeros((L + EXT, 2))
    for bar in range(bars):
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
            if b % 2 == 1:
                if bar % 2:
                    put(m[:, 0], tb + sw * bt, pizz(midi(line[b] - 12 + 2), bt * 0.3), 0.3)
                bz = brush()
                put(m[:, 0], tb - 0.02, bz, 0.08)
                put(m[:, 1], tb - 0.02, bz, 0.06)
                put(m[:, 1], tb, hat(), 0.1)
            put(m[:, 1], tb, ride(), 0.08)
            put(m[:, 1], tb + sw * bt, hat(0.04), 0.05)
        for h, (root, voic) in ((sw, chords[0]), (2, chords[1])):
            for i, nt in enumerate(voic):
                x = piano(midi(nt), bt * 0.45, 0.2)
                put(m[:, i % 2], t + h * bt + 0.003 * i, x)
                put(m[:, 1 - i % 2], t + h * bt + 0.003 * i + 0.01, x, 0.5)
        if bar % 2 == 0:
            for st, nt, d in HOOKS[(bar // 2) % 4]:
                x = celesta(midi(nt), d * bt + 0.6)
                put(m[:, 0], t + st * bt, x, 0.13)
                put(m[:, 1], t + st * bt + 0.012, x, 0.11)
                put(m[:, 1], t + st * bt + 0.02, vibe(midi(nt - 12), d * bt + 0.5), 0.05)
    m = _room(m)
    out = m[:L].copy()
    if loop:
        out[:EXT] += m[L:L + EXT]
    return out


def piano_bed(T, bpm=66, prog=((45, 52, 57, 60, 64), (41, 48, 53, 57, 60), (36, 43, 48, 52, 55), (43, 50, 55, 59, 62))):
    """slow emotional arpeggiated piano (Am F C G by default) for sad/heartfelt explainers"""
    L = int(round(T * SR))
    beat = 60 / bpm
    m = np.zeros((L + 4 * SR, 2))
    t, k = 0.0, 0
    while t < T:
        ch = prog[(k // 8) % len(prog)]
        nt = ch[[0, 2, 3, 4, 3, 2, 1, 2][k % 8]]
        x = piano(midi(nt), beat * 3, 0.5 if k % 8 == 0 else 0.3)
        put(m[:, k % 2], t, x)
        put(m[:, 1 - k % 2], t + 0.012, x, 0.6)
        if k % 8 == 0:
            put(m[:, 0], t, piano(midi(ch[0] - 12), beat * 8, 0.5))
            put(m[:, 1], t, piano(midi(ch[0] - 12), beat * 8, 0.5))
        t += beat / 2
        k += 1
    return _room(m)[:L]


def _room(m):
    """cheap stereo comb reverb"""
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


def load_audio(path, mono=False):
    """decode any file with ffmpeg -> float array at SR"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1' if mono else '2',
                          '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    return x if mono else x.reshape(-1, 2)


def load_song(path, T, start=0.0, fade_in=0.3, fade_out=1.5):
    """user-supplied backsound (they own the rights) trimmed/faded to T seconds"""
    x = load_audio(path)
    L = int(round(T * SR))
    x = x[int(start * SR):int(start * SR) + L]
    if len(x) < L:
        x = np.vstack([x, np.zeros((L - len(x), 2))])
    tt = np.arange(L) / SR
    g = np.minimum(1, tt / max(fade_in, 1e-3)) * np.clip((T - tt) / max(fade_out, 1e-3), 0, 1)
    return x * g[:, None]


# ------------------------------------------------------------------ mixing
def duck_env(vo, depth=-8, thresh_db=-42):
    """music gain envelope: dips `depth` dB under the voice (attack 0.15 s, release 0.45 s)"""
    L = len(vo)
    hop = 480
    rms = np.sqrt(np.convolve(vo ** 2, np.ones(hop) / hop, 'same'))
    on = (rms > db(thresh_db)).astype(float)
    g = np.ones(L)
    lvl = 1.0
    for i in range(0, L, hop):
        tgt = db(depth) if on[i] else 1.0
        tc = 0.15 if tgt < lvl else 0.45
        lvl += (tgt - lvl) * (1 - math.exp(-hop / SR / tc))
        g[i:i + hop] = lvl
    return np.convolve(g, np.ones(2400) / 2400, 'same')


def read_vo(path, L):
    sr, vo = wavfile.read(path)
    assert sr == SR, f'{path}: expected {SR} Hz, got {sr}'
    vo = vo.astype(np.float64)
    if vo.ndim > 1:
        vo = vo.mean(axis=1)
    if np.abs(vo).max() > 2:
        vo /= 32768.0
    v = np.zeros(L)
    v[:min(L, len(vo))] = vo[:L]
    return v


def mixdown(out_dir, vo, music, sfx, music_db=-22.0, duck_db=-8, loop=False, fade_out=0.0):
    """music RMS -> music_db, ducked under VO; loop=True glides the end of the duck envelope into its start value.
    Writes music.wav, sfx.wav, mix.wav (stereo 16-bit 48 kHz) into out_dir."""
    L = len(vo)
    music = music * (db(music_db) / (np.sqrt(np.mean(music ** 2)) + 1e-9))
    g = duck_env(vo, duck_db)
    if loop:
        n = int(0.35 * SR)
        g[-n:] = g[-n:] * np.linspace(1, 0, n) + g[0] * np.linspace(0, 1, n)
    if fade_out:
        n = int(fade_out * SR)
        g[-n:] *= np.linspace(1, 0, n)
    music = music * g[:, None]
    mix = music + (vo + sfx)[:, None]
    mix *= min(1.0, db(-1.5) / np.abs(mix).max())
    for name, x in (('music', music), ('sfx', sfx), ('mix', mix)):
        wavfile.write(f'{out_dir}/{name}.wav', SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))
    return mix
