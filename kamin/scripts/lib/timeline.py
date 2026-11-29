"""Shot list for 'Kamin' (music only, 60 fps, 16:9 letterboxed). Cuts are snapped to strong onsets of the song."""
import json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # kamin/
FPS = 60
W, H = 1920, 816                                    # 2.35:1 render, padded to 1920x1080 at assembly
SONG_LEN = 197.532
N = int(math.floor(SONG_LEN * FPS))
T = N / FPS
_ON = [o[0] for o in json.loads((ROOT / 'audio' / 'onsets.json').read_text())]


def snap(t, win=0.3):
    if t <= 0:
        return 0.0
    c = min(_ON, key=lambda o: abs(o - t))
    return c if abs(c - t) <= win else t


# (name, set, start-second)   end = next start. 'nosnap' starts are given exactly.
_RAW = [
    # ---- 1. intro: an ordinary morning
    ('s01_tie', 'home', 0.0), ('s02_face', 'home', 4.4), ('s03_mom', 'home', 8.2), ('s04_leave', 'home', 11.6),
    ('s05_walk', 'street', 15.0), ('s06_feet', 'street', 18.4), ('s07_sky', 'street', 21.0),
    ('s08_door', 'corridor', 24.0), ('s09_enter', 'class', 26.6), ('s10_stop', 'class', 28.2),
    ('s11_smile', 'class', 30.7), ('s12_stares', 'class', 32.6),
    # ---- 2. build + chorus 1: mocked
    ('s13_desk', 'class', 34.6), ('s14_react', 'class', 36.4), ('s15_rub', 'class', 38.2),
    ('s16_grab', 'class', 39.9), ('s17_throw', 'class', 41.6), ('s18_spill', 'class', 43.4),
    ('s19_laugh', 'class', 45.1), ('s20_pick', 'class', 46.9), ('s21_kick', 'class', 48.6),
    ('s22_circle', 'class', 50.4), ('s23_rec', 'class', 52.2), ('s24_phones', 'class', 53.9),
    ('s25_look', 'class', 55.7), ('s26_chat', 'phone', 57.5), ('s27_sticker', 'phone', 59.3),
    ('s28_girlphone', 'class', 61.0), ('s29_alone', 'class', 62.8), ('s30_push', 'class', 65.6),
    # ---- 3. verse: alone
    ('s31_canteen', 'canteen', 70.5), ('s32_spoon', 'canteen', 73.0), ('s33_toilet', 'toilet', 75.2),
    ('s34_tear', 'toilet', 77.8),
    # ---- 4. chorus 2: the worst day
    ('s35_corr', 'corridor', 80.0), ('s36_bump', 'corridor', 82.0), ('s37_fall', 'corridor', 83.8),
    ('s38_books', 'corridor', 86.0), ('s39_floor', 'corridor', 87.8), ('s40_crowd', 'corridor', 89.6),
    ('s41_scream', 'corridor', 91.6), ('s42_faces', 'corridor', 95.6), ('s43_friend', 'corridor', 97.6),
    ('s44_guilt', 'corridor', 99.8), ('s45_eyes', 'corridor', 102.0), ('s46_leave', 'corridor', 104.2),
    ('s47_high', 'corridor', 107.4),
    # ---- 5. breakdown: the darkest point
    ('s48_room', 'bedroom', 111.2), ('s49_sleeve', 'bedroom', 116.0), ('s50_dark', 'bedroom', 119.8),
    ('s51_ibu', 'bedroom', 124.6), ('s52_type', 'bedroom', 128.6), ('s53_face', 'bedroom', 132.6),
    ('s54_down', 'bedroom', 135.6), ('s55_buzz', 'bedroom', 139.0), ('s56_lift', 'bedroom', 142.4),
    # ---- 6. final chorus: walking into the light
    ('s57_open', 'bedroom', 146.4), ('s58_friend', 'bedroom', 149.0), ('s59_hug', 'bedroom', 152.0),
    ('s60_mom', 'bedroom', 155.4), ('s61_bright', 'light', 158.6), ('s62_side', 'light', 162.0),
    ('s63_turn', 'light', 165.2), ('s64_family', 'light', 168.0), ('s65_hands', 'light', 171.2),
    ('s66_smile', 'light', 173.8), ('s67_together', 'light', 176.6), ('s68_feet', 'light', 181.0),
    ('s69_crane', 'light', 183.6),
    # ---- 7. outro: back to the first frame (loop)
    ('s70_loop', 'home', 190.0),
]
EXACT = {'s01_tie', 's70_loop', 's57_open'}

PIECES = []
for i, (n, s, a) in enumerate(_RAW):
    a = a if n in EXACT else snap(a)
    PIECES.append([n, s, a, None])
for i in range(len(PIECES) - 1):
    PIECES[i][3] = PIECES[i + 1][2]
PIECES[-1][3] = T
PIECES = [tuple(p) for p in PIECES]


def frames(name):
    for n, s, a, b in PIECES:
        if n == name:
            return int(round(a * FPS)), int(round(b * FPS))
    raise KeyError(name)


def piece_list():
    return [dict(name=n, set=s, f0=int(round(a * FPS)), f1=int(round(b * FPS))) for n, s, a, b in PIECES]


if __name__ == '__main__':
    for p in piece_list():
        print(f"{p['name']:16s} {p['set']:9s} {p['f0'] / FPS:7.2f} {(p['f1'] - p['f0']) / FPS:5.2f}s")
    print('N', N, 'T', T)
