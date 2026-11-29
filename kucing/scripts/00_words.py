#!/usr/bin/env python3
"""VO prep for 'Kucing Ngedip Pelan': keep the take as is, loudnorm -> audio/vo_clean.wav,
and word times -> audio/words.json. Each speech run between silences (silencedetect) gets its phrase from the
whisper transcript; words inside a run are spread by syllable weight (whisper -ml 1 times drift by ~0.3 s)."""
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / 'audio'
RAW = A / 'vo_raw.mp3'
PHRASES = [
    'Kalau kucing ngedip pelan ke kamu, itu bukan ngantuk,', 'tapi pesan.',
    'Dan pesannya lebih dalam dari yang kamu kira.', 'Tahun 2020,',
    'peneliti di Inggris nguji ini dan hasilnya terbit di jurnal Scientific Reports.',
    'Pemilik kucing diminta ngedip pelan ke kucingnya,',
    'dan kucingnya ternyata jauh lebih sering ngedip pelan balik.',
    'Yang lebih gila, ini juga berlaku ke orang asing.',
    'Kucing lebih mau mendekat ke orang yang belum pernah dia temui,', 'asal orang itu ngedip pelan duluan.',
    'Soalnya buat kucing,', 'tatapan tanpa kedip itu ancaman.', 'Nutup mata di depan kamu artinya dia lengah,',
    'dia percaya sama kamu.', 'Jadi, mulai sekarang ingat satu hal,',
]


def silences(path, noise='-38dB', d=0.2):
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(path), '-af', f'silencedetect=noise={noise}:d={d}',
                          '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    return list(zip(st, en))


def syl(w):
    if w.startswith('2020'):
        return 6
    return max(1, len(re.findall(r'[aiueo]+', w.lower())))


def main():
    dur = float(subprocess.check_output(['ffprobe', '-v', '0', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                         str(RAW)]))
    sil = silences(RAW)
    runs, t = [], 0.0
    for a, b in sil:
        if a - t > 0.05:
            runs.append((t, a))
        t = b
    if dur - t > 0.05:
        runs.append((t, dur))
    assert len(runs) == len(PHRASES), (len(runs), runs)
    # run 1 has a short dip (-40 dB, 1.75-2.0 s) between 'kamu,' and 'itu': spread the two halves separately
    sub = {0: [(0.1, 1.75, 6), (2.0, None, None)]}
    words = []
    def spread(a, b, ws):
        wt = [syl(w) for w in ws]
        tot = sum(wt)
        x = a
        for w, k in zip(ws, wt):
            d = (b - a) * k / tot
            words.append(dict(w=w, s=round(x, 3), e=round(x + d, 3)))
            x += d

    for i, ((a, b), ph) in enumerate(zip(runs, PHRASES)):
        ws = ph.split()
        if i in sub:
            (a0, b0, n0), (a1, _, _) = sub[i]
            spread(a0, b0, ws[:n0])
            spread(a1, b, ws[n0:])
            continue
        wt = [syl(w) for w in ws]
        tot = sum(wt)
        x = a
        for w, k in zip(ws, wt):
            d = (b - a) * k / tot
            words.append(dict(w=w, s=round(x, 3), e=round(x + d, 3)))
            x += d
    (A / 'words.json').write_text(json.dumps(words, indent=0, ensure_ascii=False))
    (A / 'runs.json').write_text(json.dumps([dict(s=a, e=b, text=p) for (a, b), p in zip(runs, PHRASES)], indent=1,
                                            ensure_ascii=False))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(RAW), '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                    '-ar', '48000', '-ac', '1', str(A / 'vo_clean.wav')], check=True)
    print(len(words), 'words, VO', dur, 's')


main()
