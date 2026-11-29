"""Edit list for 'Kedutan' (not a loop). VO kept as recorded; word times in audio/words.json."""
import json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # kedutan/
FPS = 30
RUNS = json.loads((ROOT / 'audio' / 'runs.json').read_text())
VO_LEN = RUNS[-1]['e']
TAIL = 0.5                                            # loop: 0.5 s after the last word
N = int(math.ceil((VO_LEN + TAIL) * FPS))
T = N / FPS
IGNITE_U = 0.0
_W = json.loads((ROOT / 'audio' / 'words.json').read_text())


def R(i):
    """speech run i (1-based): dict(s, e, text)"""
    return RUNS[i - 1]


def W(word, nth=1):
    k = 0
    for w in _W:
        if re.sub(r'[^\w]', '', w['w'].lower()) == word:
            k += 1
            if k == nth:
                return w['s']
    raise KeyError(word)


# (name, set, start, end)  -- cuts sit inside pauses, ~0.1 s before the next run starts
PIECES = [
    ('p01_hook', 'face', 0.0, R(2)['s'] - 0.1),
    ('p02_zap', 'xray', R(2)['s'] - 0.1, R(3)['s'] - 0.12),
    ('p03_name', 'xray', R(3)['s'] - 0.12, R(4)['s'] - 0.12),
    ('p04_nerve', 'xray', R(4)['s'] - 0.12, R(5)['s'] - 0.12),
    ('p05_tired', 'xray', R(5)['s'] - 0.12, R(6)['s'] - 0.12),
    ('p06_rogue', 'xray', R(6)['s'] - 0.12, R(7)['s'] - 0.12),
    ('p07_fiber', 'fiber', R(7)['s'] - 0.12, R(10)['s'] - 0.12),
    ('p08_twitch', 'face', R(10)['s'] - 0.12, R(11)['s'] - 0.12),
    ('p09_desk', 'desk', R(11)['s'] - 0.12, R(12)['s'] - 0.12),
    ('p10_sleep', 'desk', R(12)['s'] - 0.12, W('kebanyakan') - 0.06),
    ('p11_coffee', 'desk', W('kebanyakan') - 0.06, R(13)['s'] - 0.12),
    ('p12_screen', 'desk', R(13)['s'] - 0.12, R(14)['s'] - 0.12),
    ('p13_stress', 'desk', R(14)['s'] - 0.12, R(15)['s'] - 0.12),
    ('p14_good', 'face', R(15)['s'] - 0.12, R(16)['s'] - 0.12),
    ('p15_weeks', 'cal', R(16)['s'] - 0.12, R(17)['s'] - 0.12),
    ('p16_spread', 'xray', R(17)['s'] - 0.12, R(18)['s'] - 0.12),
    ('p17_doctor', 'clinic', R(18)['s'] - 0.12, R(19)['s'] - 0.12),
    ('p18_end', 'face', R(19)['s'] - 0.12, T),
]


def frames(name):
    for n, s, a, b in PIECES:
        if n == name:
            return int(round(a * FPS)), int(round(b * FPS))
    raise KeyError(name)


def piece_list():
    return [dict(name=n, set=s, f0=int(round(a * FPS)), f1=int(round(b * FPS))) for n, s, a, b in PIECES]
