#!/usr/bin/env python3
"""Tighten VO pauses (max GAP s) except the dramatic pause after 'ini kejadian beneran' (HOLD s),
trim head/tail so '...sekarang' flows straight into 'Jangan pernah...' on loop. No pitch/speed change.
Two-pass loudnorm -> audio/vo_clean.wav ; writes timing.json (sentence beats)."""
import json, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / 'audio' / 'vo_raw.mp3', ROOT / 'audio' / 'vo_clean.wav'
GAP, HOLD = 0.22, 0.55
HEAD, TAIL = 0.04, 0.06


def silences():
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(RAW), '-af', 'silencedetect=noise=-38dB:d=0.2', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return list(zip([float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)],
                    [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]))


sil = silences()
lead, *inner, tail = sil
assert lead[0] == 0 and len(inner) == 17, (lead, len(inner))
segs, cur = [], lead[1] - HEAD
for i, (s, e) in enumerate(inner, 1):
    tgt = HOLD if abs(s - 18.21) < 0.2 else GAP          # pause after "ini kejadian beneran"
    if e - s <= tgt:
        continue
    segs.append((cur, s + tgt / 2)); cur = e - tgt / 2
segs.append((cur, tail[0] + TAIL))
parts = [f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.006,afade=t=out:st={b-a-0.006:.4f}:d=0.006[s{k}]"
         for k, (a, b) in enumerate(segs)]
fc = ';'.join(parts) + ';' + ''.join(f'[s{k}]' for k in range(len(segs))) + f'concat=n={len(segs)}:v=0:a=1[c]'
tmp = OUT.with_name('_cut.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(RAW), '-filter_complex', fc, '-map', '[c]', '-ar', '44100', '-ac', '1', str(tmp)], check=True)
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(tmp), '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json', '-f', 'null', '-'],
                   capture_output=True, text=True).stderr
j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
ln = (f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(tmp), '-af', 'acompressor=threshold=-24dB:ratio=3:attack=5:release=80:makeup=4,' + ln + ',aresample=44100',
                '-ar', '44100', '-ac', '1', '-c:a', 'pcm_s16le', str(OUT)], check=True)
tmp.unlink()
json.dump({'segments_raw': segs}, open(ROOT / 'audio' / 'cutmap.json', 'w'), indent=1)
d = float(subprocess.check_output(['ffprobe', '-v', '0', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(OUT)]))
print('clean', round(d, 3), 's', len(segs), 'segments')
