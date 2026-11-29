"""Edit list for 'Kinesin' (not a loop). VO kept as recorded; word times in audio/words.json."""
import json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # kinesin/
FPS = 30
RUNS = json.loads((ROOT / 'audio' / 'runs.json').read_text())
VO_LEN = RUNS[-1]['e']
TAIL = 1.75                                           # music/visual hold after the last word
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
    ('p01_sad', 'room', 0.0, R(2)['s'] - 0.1),
    ('p02_dive', 'xray', R(2)['s'] - 0.1, R(3)['s'] - 0.12),
    ('p03_name', 'mt', R(3)['s'] - 0.12, R(4)['s'] - 0.12),
    ('p04_courier', 'mt', R(4)['s'] - 0.12, R(5)['s'] - 0.12),
    ('p05_package', 'mt', R(5)['s'] - 0.12, R(6)['s'] - 0.12),
    ('p06_happy', 'mt', R(6)['s'] - 0.12, R(7)['s'] - 0.12),
    ('p07_energy', 'mt', R(7)['s'] - 0.12, R(8)['s'] - 0.12),
    ('p08_fast', 'mt', R(8)['s'] - 0.12, R(10)['s'] - 0.12),
    ('p09_far', 'mt', R(10)['s'] - 0.12, R(11)['s'] - 0.12),
    ('p10_ruler', 'ruler', R(11)['s'] - 0.12, R(13)['s'] - 0.12),
    ('p11_road', 'road', R(13)['s'] - 0.12, R(14)['s'] - 0.12),
    ('p12_steady', 'mt', R(14)['s'] - 0.12, R(15)['s'] - 0.12),
    ('p13_face', 'room', R(15)['s'] - 0.12, R(16)['s'] - 0.12),
    ('p14_million', 'net', R(16)['s'] - 0.12, R(17)['s'] - 0.12),
    ('p15_return', 'room', R(17)['s'] - 0.12, T),
]


def frames(name):
    for n, s, a, b in PIECES:
        if n == name:
            return int(round(a * FPS)), int(round(b * FPS))
    raise KeyError(name)


def piece_list():
    return [dict(name=n, set=s, f0=int(round(a * FPS)), f1=int(round(b * FPS))) for n, s, a, b in PIECES]
