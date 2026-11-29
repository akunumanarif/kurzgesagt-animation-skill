"""Audio mix: VO + backsound + SFX -> audio/mix.wav (stereo 48 kHz).   usage: 03_audio.py [music_db]
EDIT PER EPISODE: MUSIC (bed choice) and build_sfx() cues (hit the cut points and the key words).
Levels that worked: music RMS -22 dB (cheerful) / -25 dB (emotional), ducked -8 dB under the VO;
SFX mostly -22..-33 dB. Never louder than the VO.
"""
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
sys.path.insert(0, str(ROOT.parent / 'scripts' / 'lib'))
from timeline import N, T, FPS, W, R, frames, LOOP
from audiokit import *

L = int(round(T * SR))
MUSIC_DB = float(sys.argv[1]) if len(sys.argv) > 1 else -22.0
A = ROOT / 'audio'


def pfr(name):
    a, b = frames(name)
    return a / FPS, b / FPS


def music():
    """pick ONE:
    - jazz_loop(T)          cheerful / cute explainer (loops seamlessly when LOOP)
    - piano_bed(T)          emotional / heartfelt
    - load_song(path, T)    a song the user supplied (they must own/licence it); put it in audio/
    """
    song = next(A.glob('backsound.*'), None)
    if song:
        return load_song(song, T)
    return jazz_loop(T, loop=LOOP)


def build_sfx():
    s = np.zeros(L)
    a = lambda nm: pfr(nm)[0]
    # whoosh on every hard cut, pop on caption key words, a signature sound on the hook.
    put(s, 0.0, sub_swell(1.2), db(-24))                       # hook: low swell under the first line
    for p in ('p02_example',):
        put(s, a(p) - 0.2, whoosh(0.45, 300, 2500), db(-28))   # cut whoosh
    # put(s, W('kata') - 0.02, popf(500, 900, 0.08), db(-25))  # key word pop
    return s


def main():
    vo = read_vo(A / 'vo_clean.wav', L)
    mixdown(A, vo, music(), build_sfx(), music_db=MUSIC_DB, duck_db=-8, loop=LOOP, fade_out=0.0 if LOOP else 0.9)
    print('MIX', A / 'mix.wav', f'{T:.2f}s')


main()
