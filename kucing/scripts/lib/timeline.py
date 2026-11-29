"""Edit list for 'Kucing Ngedip Pelan' (infinite loop). VO kept as recorded; word times in audio/words.json."""
import json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # kucing/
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


# (name, set, start, end)  -- cuts sit inside pauses
PIECES = [
    ('p01_hook', 'room', 0.0, W('itu') - 0.08),
    ('p02_sleep', 'room', W('itu') - 0.08, R(2)['s'] - 0.1),
    ('p03_msg', 'room', R(2)['s'] - 0.1, R(4)['s'] - 0.12),
    ('p04_year', 'lab', R(4)['s'] - 0.12, R(5)['s'] - 0.12),
    ('p05_study', 'lab', R(5)['s'] - 0.12, R(6)['s'] - 0.12),
    ('p06_owner', 'room', R(6)['s'] - 0.12, R(7)['s'] - 0.12),
    ('p07_back', 'room', R(7)['s'] - 0.12, R(8)['s'] - 0.12),
    ('p08_stranger', 'garden', R(8)['s'] - 0.12, R(9)['s'] - 0.12),
    ('p09_walk', 'garden', R(9)['s'] - 0.12, R(10)['s'] - 0.12),
    ('p10_sblink', 'garden', R(10)['s'] - 0.12, R(11)['s'] - 0.12),
    ('p11_catpov', 'garden', R(11)['s'] - 0.12, R(12)['s'] - 0.12),
    ('p12_stare', 'garden', R(12)['s'] - 0.12, W('ancaman') - 0.05),
    ('p13_threat', 'garden', W('ancaman') - 0.05, R(13)['s'] - 0.12),
    ('p14_guard', 'room', R(13)['s'] - 0.12, R(14)['s'] - 0.12),
    ('p15_trust', 'room', R(14)['s'] - 0.12, R(15)['s'] - 0.12),
    ('p16_end', 'room', R(15)['s'] - 0.12, T),
]


def frames(name):
    for n, s, a, b in PIECES:
        if n == name:
            return int(round(a * FPS)), int(round(b * FPS))
    raise KeyError(name)


def piece_list():
    return [dict(name=n, set=s, f0=int(round(a * FPS)), f1=int(round(b * FPS))) for n, s, a, b in PIECES]
