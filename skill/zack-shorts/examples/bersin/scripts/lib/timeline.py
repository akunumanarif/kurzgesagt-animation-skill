"""Edit list for 'Jangan Nahan Bersin'. Clean VO = 24.56 s; loop length N frames."""
import json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # bersin/
FPS = 30
VO_LEN = 24.562
N = int(math.ceil(VO_LEN * FPS))                     # 737
T = N / FPS
IGNITE_U = 0.0                                       # (unused here; kept for shared libs)

# word beats on the clean VO (whisper + silencedetect)
BEAT = dict(
    jangan=0.04, ini=1.40, bersin=2.24, ledakan=2.69, paru=3.69, kalau=4.12, tutup=4.55, hidung=4.85, mulut=5.21,
    tekanan=5.80, hilang=6.56, dia_cari=6.96, jalan=7.38, pertama=8.12, telinga=8.90, gendang=9.44, robek1=10.23,
    kedua=10.64, pembuluh=11.28, mata=12.09, pecah=12.52, dan=12.88, parah=13.67, ini2=14.00, beneran=14.82,
    pause0=15.22, seorang=15.64, inggris=16.25, nahan2=16.64, bersin2=17.05, tenggorokan=17.59, robek2=18.29,
    dia2=18.72, ngomong=19.46, rumah=20.59, jarang=21.28, tapi=21.96, hidung2=22.88, mulai=23.35, gatal=23.63,
    sekarang=23.91,
)

# (name, set, start, end)
PIECES = [
    ('p01_hook', 'studio', 0.00, 1.36),
    ('p02_hook_side', 'studio', 1.36, 2.17),
    ('p03_lungs', 'xray', 2.17, 4.08),
    ('p04_cover', 'studio', 4.08, 5.74),
    ('p05_pressure', 'xray', 5.74, 6.90),
    ('p06_paths', 'xray', 6.90, 8.04),
    ('p07_to_ear', 'xray', 8.04, 9.38),
    ('p08_eardrum', 'ear', 9.38, 10.58),
    ('p09_eye', 'eye', 10.58, 12.85),
    ('p10_dramatic', 'studio', 12.85, 14.00),
    ('p11_casefile', 'case', 14.00, 15.64),
    ('p12_ukman', 'uk', 15.64, 17.40),
    ('p13_throat', 'xray', 17.40, 18.66),
    ('p14_mute', 'hospital', 18.66, 19.95),
    ('p15_hospital', 'hospital', 19.95, 21.20),
    ('p16_jarang', 'studio', 21.20, 21.92),
    ('p17_gatal', 'studio', 21.92, T),
]


def frames(name):
    for n, s, a, b in PIECES:
        if n == name:
            return int(round(a * FPS)), int(round(b * FPS))
    raise KeyError(name)


def piece_list():
    return [dict(name=n, set=s, f0=int(round(a * FPS)), f1=int(round(b * FPS))) for n, s, a, b in PIECES]
