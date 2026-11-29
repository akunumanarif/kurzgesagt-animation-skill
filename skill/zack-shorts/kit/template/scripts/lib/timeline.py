"""Edit list + episode config. EDIT PER EPISODE (SLUG, LOOP, PIECES).
Times come from audio/runs.json (speech runs) and audio/words.json (word starts) written by 00_vo.py.
Every other script imports from here, so this is the single source of truth for timing."""
import json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # <episode>/
PROJ = ROOT.parent                                    # project root (shared scripts/lib, assets/fonts)

# ------------------------------------------------------------------ config
SLUG = '__SLUG__'
TITLE = '__TITLE__'
LOOP = True            # infinite-loop Short: last frame flows into the first, no fade-out
FPS = 30
RES = (1080, 1920)     # 9:16 Shorts. (16:9 film: render 1920x816 and pad to 1080 in 04_assemble)
TAIL = 0.5 if LOOP else 1.2   # seconds after the last word

# ------------------------------------------------------------------ VO timing
RUNS = json.loads((ROOT / 'audio' / 'runs.json').read_text())
_W = json.loads((ROOT / 'audio' / 'words.json').read_text())
VO_LEN = RUNS[-1]['e']
N = int(math.ceil((VO_LEN + TAIL) * FPS))
T = N / FPS


def R(i):
    """speech run i (1-based): dict(s, e, text)"""
    return RUNS[i - 1]


def W(word, nth=1):
    """start time of the nth occurrence of `word` (lower case, no punctuation)"""
    k = 0
    for w in _W:
        if re.sub(r'[^\w]', '', w['w'].lower()) == word:
            k += 1
            if k == nth:
                return w['s']
    raise KeyError(word)

# NOTE: W is the word lookup (as in all example episodes); frame size is RES.

# ------------------------------------------------------------------ pieces
# (scene name, set, start s, end s). One piece = one Blender scene = one camera angle.
# Cuts sit INSIDE pauses: ~0.1 s before the next run starts (R(i)['s'] - 0.12) or just before a key word.
# Change shot/angle every 1.5-3 s; the hook piece must start dramatic on frame 0.
PIECES = [
    ('p01_hook', 'main', 0.0, R(2)['s'] - 0.12),
    ('p02_example', 'main', R(2)['s'] - 0.12, T),
]


def frames(name):
    for n, s, a, b in PIECES:
        if n == name:
            return int(round(a * FPS)), int(round(b * FPS))
    raise KeyError(name)


def piece_list():
    return [dict(name=n, set=s, f0=int(round(a * FPS)), f1=int(round(b * FPS))) for n, s, a, b in PIECES]


if __name__ == '__main__':
    print(f'{TITLE}: {T:.2f}s, {N} frames, loop={LOOP}')
    for p in piece_list():
        print(f"  {p['name']:18s} {p['set']:8s} {p['f0']:5d}-{p['f1']:5d}  {(p['f1'] - p['f0']) / FPS:5.2f}s")
