"""Edit list for 'Kenapa Nguap Menular' (loop). Clean VO from audio/timing.json; word times in audio/words.json."""
import json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # nguap/
FPS = 30
TIMING = json.loads((ROOT / 'audio' / 'timing.json').read_text())
VO_LEN = TIMING[-1]['end']
N = int(math.ceil(VO_LEN * FPS))                     # loop length in frames
T = N / FPS
IGNITE_U = 0.0                                       # unused (shared libs)


def S(i):
    return TIMING[i - 1]


_W = json.loads((ROOT / 'audio' / 'words.json').read_text())


def W(word, nth=1):
    """clean-VO start time of the nth occurrence of a word (punctuation ignored)"""
    import re
    k = 0
    for w in _W:
        if re.sub(r'[^\w]', '', w['w'].lower()) == word:
            k += 1
            if k == nth:
                return w['s']
    raise KeyError(word)


# (name, set, start, end)
PIECES = [
    ('p01_hook', 'solo', 0.0, S(1)['end']),
    ('p02_friend', 'row', S(2)['start'], W('kamu', 2) - 0.05),
    ('p03_domino', 'row', W('kamu', 2) - 0.05, W('dengar') - 0.03),
    ('p04_sound', 'solo', W('dengar') - 0.03, W('baca') - 0.05),
    ('p05_word', 'solo', W('baca') - 0.05, W('bisa') - 0.04),
    ('p06_yawn', 'solo', W('bisa') - 0.04, S(3)['start']),
    ('p07_brain', 'xray', S(3)['start'], W('begitu') - 0.05),
    ('p08_signal', 'xray2', W('begitu') - 0.05, W('gerakannya') - 0.03),
    ('p09_practice', 'xray', W('gerakannya') - 0.03, W('dan') - 0.05),
    ('p10_do', 'solo', W('dan') - 0.05, S(4)['start']),
    ('p11_bond', 'bond', S(4)['start'], W('ketularan') - 0.30),
    ('p12_catch', 'bond', W('ketularan') - 0.30, W('banyak') - 0.05),
    ('p13_line', 'bond', W('banyak') - 0.05, W('ini', 2) - 0.05),
    ('p14_empathy', 'bond', W('ini', 2) - 0.05, S(5)['start']),
    ('p15_owner', 'couch', S(5)['start'], W('bisa', 2) - 0.05),
    ('p16_dog', 'couch', W('bisa', 2) - 0.05, S(6)['start']),
    ('p17_return', 'solo', S(6)['start'], T),
]


def frames(name):
    for n, s, a, b in PIECES:
        if n == name:
            return int(round(a * FPS)), int(round(b * FPS))
    raise KeyError(name)


def piece_list():
    return [dict(name=n, set=s, f0=int(round(a * FPS)), f1=int(round(b * FPS))) for n, s, a, b in PIECES]


def piece_at(f):
    for p in piece_list():
        if p['f0'] <= f < p['f1']:
            return p
    return piece_list()[-1]
