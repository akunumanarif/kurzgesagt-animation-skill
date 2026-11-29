"""Audio for 'Kinesin': VO + backsound + a few soft SFX -> audio/mix.wav (stereo 48 kHz).

Backsound: put the song file in kinesin/audio/ named  sesi_potret.(mp3|m4a|wav|flac|aac|opus|webm)
  -> it is used from MUSIC_START seconds, faded in/out, and ducked under the voice.
  Without that file a soft synthesized piano placeholder is used so the video is still complete.
usage: 03_audio.py [music_start_seconds] [music_db]
"""
import sys, json, math, subprocess
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
from timeline import N, T, FPS, W, RUNS, frames

SR = 48000
L = int(round(T * SR))
rng = np.random.default_rng(11)
MUSIC_START = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
MUSIC_DB = float(sys.argv[2]) if len(sys.argv) > 2 else -25.0   # music bed RMS level (dBFS)
A = ROOT / 'audio'


def db(x):
    return 10 ** (x / 20)


def lp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, 'low', fs=SR, output='sos'), x)


def hp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


def put(buf, t0, x, gain=1.0):
    i0 = int(round(t0 * SR))
    if i0 >= len(buf):
        return
    n = min(len(x), len(buf) - i0)
    if i0 < 0:
        x, n, i0 = x[-i0:], n + i0, 0
    buf[i0:i0 + n] += x[:n] * gain


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


# ------------------------------------------------------------------ SFX
def whoosh(dur=0.9, lo=200, hi=2800, peak=0.7):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    tt = np.linspace(0, 1, n)
    out = np.zeros(n)
    ch = 1024
    for i in range(0, n, ch):
        k = i / n
        fc = lo * (hi / lo) ** (k / peak if k < peak else 1 - (k - peak) / (1 - peak) * 0.7)
        seg = x[max(0, i - 512):i + ch]
        y = bp(seg, max(60, fc * 0.5), min(SR / 2 - 100, fc * 1.6))
        out[i:i + ch] = y[-len(x[i:i + ch]):]
    e = np.where(tt < peak, (tt / peak) ** 2, np.exp(-5 * (tt - peak) / (1 - peak)))
    return out * e


def chime(f=1318.5, dur=2.5):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * m * tt) * np.exp(-tt * (2.2 + m)) for m, a in ((1, 1), (2.01, 0.35), (3.02, 0.15)))
    return x * np.minimum(1, tt / 0.004)


def click(f=2400, dur=0.03):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.4 * rng.standard_normal(n)) * np.exp(-tt * 180)


def sub_swell(dur=2.5, f=55):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt) * np.sin(np.pi * tt / dur) ** 2


def build_sfx():
    s = np.zeros(L)
    t = lambda name: frames(name)[0] / FPS
    put(s, t('p03_name') - 0.75, whoosh(0.9), db(-20))            # dive into the nerve
    put(s, t('p03_name') - 0.2, sub_swell(2.2), db(-18))
    put(s, W('kinesin') + 0.1, chime(1046.5, 3.0), db(-27))        # name reveal
    put(s, t('p06_happy') + 1.1, whoosh(0.7, 300, 3000), db(-24))  # through the membrane
    put(s, W('bahagia') + 0.05, chime(1568, 3.0), db(-28))
    put(s, W('energi') + 0.05, chime(2093, 1.4), db(-27))          # ATP docks
    # p08 steps: clicks that accelerate into a buzz (same rate curve as the build's hero_steps)
    a, b = frames('p08_fast')
    t8, U = a / FPS, (b - a) / FPS
    Lr = U - 0.8
    u, k = 0.0, 0
    while u < U:
        x = min(1.0, max(0.0, (u - 0.35) / Lr))
        r = 1.2 + 24.8 * (3 * x * x - 2 * x ** 3)
        put(s, t8 + u, click(2000 + 400 * (k % 2)), db(-30 + 6 * x))
        u += 1.0 / r
        k += 1
    put(s, t('p09_far') - 0.05, whoosh(1.2, 150, 1500, 0.3), db(-24))
    put(s, t('p14_million'), sub_swell(2.5, 49), db(-20))
    return s


# ------------------------------------------------------------------ placeholder music (soft sad piano)
def piano(f, dur, vel=1.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * m * tt + m) * np.exp(-tt * (0.9 + 0.7 * m)) for m, a in
            ((1, 1), (2, 0.42), (3, 0.18), (4, 0.09), (5, 0.04)))
    return lp(x * np.minimum(1, tt / 0.006) * vel, 3500)


def midi(m):
    return 440 * 2 ** ((m - 69) / 12)


def placeholder_music():
    m = np.zeros((L, 2))
    bpm = 66
    beat = 60 / bpm
    prog = [(57, [64, 69, 72]), (53, [65, 69, 72]), (48, [64, 67, 72]), (55, [62, 67, 71])]  # Am F C G
    mel = [76, 74, 72, 71, 72, 69, 67, 69]
    bar = 0
    tt = 0.4
    while tt < T:
        root, ch = prog[bar % 4]
        x = piano(midi(root - 12), 4.5, 0.5) + piano(midi(root), 4.5, 0.3)
        put(m[:, 0], tt, x, 0.9)
        put(m[:, 1], tt, x, 0.8)
        for i, nt in enumerate(ch):
            for j in (0, 2):
                y = piano(midi(nt), 2.6, 0.22)
                put(m[:, i % 2], tt + (j + i * 0.33) * beat, y)
                put(m[:, 1 - i % 2], tt + (j + i * 0.33) * beat + 0.012, y, 0.6)
        if bar >= 2:
            y = piano(midi(mel[bar % 8]), 3.0, 0.35)
            put(m[:, 0], tt + 1.0 * beat, y)
            put(m[:, 1], tt + 1.0 * beat + 0.01, y)
        tt += 4 * beat
        bar += 1
    # pad
    pad = np.zeros(L)
    t_all = np.arange(L) / SR
    for f in (midi(45), midi(52), midi(57)):
        pad += np.sin(2 * np.pi * f * t_all + np.sin(t_all * 0.3)) * 0.05
    m += pad[:, None] * np.minimum(1, t_all / 3)[:, None]
    # simple reverb: feedback comb on each channel
    for c in range(2):
        y = m[:, c].copy()
        for d, g in ((0.031, 0.5), (0.047, 0.45), (0.071, 0.4), (0.113, 0.35)):
            k = int(d * SR * (1.07 if c else 1.0))
            buf = y.copy()
            for i in range(4):
                buf[k * (i + 1):] += y[:-k * (i + 1)] * g ** (i + 1)
            m[:, c] += lp(buf - y, 4000) * 0.25
    return m / (np.abs(m).max() + 1e-9) * 0.5


def find_song():
    for ext in ('mp3', 'm4a', 'wav', 'flac', 'aac', 'opus', 'webm', 'ogg'):
        p = A / f'sesi_potret.{ext}'
        if p.exists():
            return p
    return None


def build_music():
    p = find_song()
    if p is None:
        print('MUSIC: sesi_potret.* not found in', A, '-> synthesized placeholder')
        return placeholder_music(), 'placeholder'
    x = load(p)
    i0 = int(MUSIC_START * SR)
    y = x[i0:i0 + L]
    if len(y) < L:
        # song clip runs out before the video ends -> 1.5 s crossfade back into the song's opening line
        xf = int(1.5 * SR)
        k = len(y) - xf
        tail = x[:L - k]
        r = np.linspace(0, 1, xf)[:, None]
        y = np.vstack([y[:k], y[k:] * np.cos(r * np.pi / 2) + tail[:xf] * np.sin(r * np.pi / 2), tail[xf:]])
        print(f'MUSIC: clip ends at video {k / SR + 1.5:.1f}s -> crossfade into the song start')
    x = y
    print('MUSIC:', p.name, 'from', MUSIC_START, 's')
    return x / (np.abs(x).max() + 1e-9) * 0.7, p.name


def duck_env(vo, depth=-5):
    """depth dB under speech, 0.25 s attack / 0.6 s release, smooth"""
    hop = 480
    rms = np.sqrt(np.convolve(vo ** 2, np.ones(hop) / hop, 'same'))
    on = (rms > db(-42)).astype(float)
    g = np.ones(L)
    lvl = 1.0
    for i in range(0, L, hop):
        tgt = db(depth) if on[i] else 1.0
        tc = 0.25 if tgt < lvl else 0.6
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
    mus, src = build_music()
    t = np.arange(L) / SR
    fade = np.minimum(1, t / 1.2) * np.clip((T - t) / 2.2, 0, 1)
    mus *= db(MUSIC_DB) / (np.sqrt(np.mean(mus ** 2)) + 1e-9)          # music bed ~10 dB under the voice
    mus *= (fade * duck_env(v, -5 if src == 'placeholder' else -8))[:, None]   # sung vocals -> duck deeper
    sfx = build_sfx()
    mix = mus + (v + sfx)[:, None] * np.array([1.0, 1.0])
    peak = np.abs(mix).max()
    mix *= min(1.0, db(-1.5) / peak)
    wavfile.write(A / 'music.wav', SR, (mus * 32767).astype(np.int16))
    wavfile.write(A / 'sfx.wav', SR, (sfx * 32767).astype(np.int16))
    wavfile.write(A / 'mix.wav', SR, (mix * 32767).astype(np.int16))
    print('MIX', A / 'mix.wav', f'{T:.2f}s', 'music =', src)


main()
