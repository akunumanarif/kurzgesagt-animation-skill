#!/usr/bin/env python3
"""VO prep for 'Kedutan': keep the take as is, loudnorm -> audio/vo_clean.wav,
and word times -> audio/words.json. Each speech run between silences (silencedetect) gets its phrase from the
whisper transcript; words inside a run are spread by syllable weight (whisper -ml 1 times drift by ~0.3 s)."""
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / 'audio'
RAW = A / 'vo_raw.mp3'
PHRASES = [
    'Mata kamu kedutan, itu bukan pertanda kalau lagi ada yang kangen,', 'tapi otot kecil ini yang lagi korsleting.',
    'Namanya orbicularis oculi, otot yang tugasnya menutup mata kamu.', 'Otot ini digerakkan oleh saraf.',
    'Kalau sarafnya kecapean,', 'dia mulai ngirim sinyal sendiri padahal kamu nggak lagi nyuruh apa-apa.',
    'Hasilnya,', 'otot kontraksi sebentar, lepas,', 'terus kontraksi lagi.', 'Itu yang kamu rasain sebagai kedutan.',
    'Pemicunya biasanya sepele,', 'kurang tidur, kebanyakan kafein,', 'mata kelamaan natap layar,', 'sama stres.',
    'Kabar baiknya, kedutan begini hampir selalu nggak berbahaya dan bakal hilang sendiri.',
    'Kecuali kalau udah berminggu-minggu nggak berhenti', 'atau mulai merembet ke bagian wajah lain.',
    'Kalau begitu, periksain ke dokter.', 'Jadi,',
]


def silences(path, noise='-38dB', d=0.2):
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(path), '-af', f'silencedetect=noise={noise}:d={d}',
                          '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    return list(zip(st, en))


def syl(w):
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
    words = []
    for (a, b), ph in zip(runs, PHRASES):
        ws = ph.split()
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
