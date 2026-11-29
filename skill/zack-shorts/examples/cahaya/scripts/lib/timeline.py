"""Edit decision list. Global time in seconds, 30 fps. Total = N frames (loop length).

Each sentence of timing.json is one "shot"; shots are split into short pieces
(Zack D Films style: a new picture every 0.7-2 s, cutting on word beats).
"""
import json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FPS = 30
TIMING = json.loads((ROOT / 'timing.json').read_text())
VO_LEN = TIMING[-1]['end']
N = int(math.ceil(VO_LEN * FPS))          # loop length in frames
T = N / FPS


def S(i):
    return TIMING[i - 1]


# word beats (clean VO, from whisper; see audio/words.json)
BEAT = dict(
    mata=1.93, lahir1=2.80, juta=4.32, terjebak=6.29, ditabrak=6.88, dipantulkan=7.56, diserap=8.44,
    triliunan=8.92, api=12.12, masih=12.62, akhirnya=14.25, bebas=15.47, ngebut=16.82, km=17.2,
    menit=19.73, bumi=20.76, berakhir=23.12, sini=24.14, matahari2=25.92, satu=26.48, lahir2=27.38,
    cahaya=27.88,
)

# (name, set, start, end)
PIECES = [
    ('p01_core_hook', 'core', 0.0, 1.80),
    ('p02_eye_hook', 'eye', 1.80, S(1)['end']),
    ('p03_cutaway', 'cutaway', S(2)['start'], 4.30),
    ('p04_thermo', 'core', 4.30, S(2)['end']),
    ('p05_bounce', 'core', S(3)['start'], 8.88),
    ('p06_tangle', 'core', 8.88, S(3)['end']),
    ('p07_campfire', 'fire', S(4)['start'], 11.40),
    ('p08_pyramid', 'pyramid', 11.40, 12.58),
    ('p09_inside', 'core', 12.58, S(4)['end']),
    ('p10_surface', 'surface', S(5)['start'], 15.30),
    ('p11_breakout', 'surface', 15.30, S(5)['end']),
    ('p12_speed', 'space', S(6)['start'], S(6)['end']),
    ('p13_earth', 'earth', S(7)['start'], S(7)['end']),
    ('p14_person', 'person', S(8)['start'], 22.95),
    ('p15_eye_end', 'eye', 22.95, 24.55),
    ('p16_sun_return', 'cutaway', 24.55, 26.40),
    ('p17_core_tail', 'core', 26.40, T),
]


def frames(name):
    for n, s, a, b in PIECES:
        if n == name:
            return int(round(a * FPS)), int(round(b * FPS))
    raise KeyError(name)


def piece_list():
    out = []
    for n, s, a, b in PIECES:
        f0, f1 = int(round(a * FPS)), int(round(b * FPS))
        out.append(dict(name=n, set=s, f0=f0, f1=f1))
    return out


IGNITE_U = BEAT['lahir2'] + 0.07 - T     # loop-time (negative) at which the new photon ignites
