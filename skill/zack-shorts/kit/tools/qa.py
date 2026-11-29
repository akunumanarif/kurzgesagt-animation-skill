#!/usr/bin/env python3
"""QA for a finished Short.   .venv/bin/python scripts/qa.py final/short_x.mp4 [--loop]
- duration, resolution, fps, loudness (target -14 LUFS, TP <= -1)
- black/frozen frame scan (catches unrendered or 'black last frames' of a piece)
- --loop: SSIM first vs last frame (>= 0.95 is a seamless loop; lower = check the end matches the start)
- writes final/<name>_sheet.jpg: 12 evenly spaced frames for a quick visual check
"""
import json, re, subprocess, sys
from pathlib import Path

src = Path(sys.argv[1])
loop = '--loop' in sys.argv


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


info = json.loads(run(['ffprobe', '-v', '0', '-print_format', 'json', '-show_streams', '-show_format', str(src)]).stdout)
v = next(s for s in info['streams'] if s['codec_type'] == 'video')
dur = float(info['format']['duration'])
print(f"{src.name}: {v['width']}x{v['height']} {v['r_frame_rate']} fps, {dur:.2f}s")
if dur > 60:
    print('  !! longer than 60 s: not eligible as a Short')

err = run(['ffmpeg', '-hide_banner', '-i', str(src), '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
I = re.findall(r'I:\s+(-?[\d.]+) LUFS', err)
TP = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', err)
print(f"  loudness {I[-1] if I else '?'} LUFS, true peak {TP[-1] if TP else '?'} dBFS (target -14 / <= -1)")

err = run(['ffmpeg', '-hide_banner', '-i', str(src), '-vf', 'blackdetect=d=0.07:pix_th=0.06,freezedetect=n=0.001:d=1.2',
           '-an', '-f', 'null', '-']).stderr
for m in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', err):
    print(f'  !! black {m[0]}-{m[1]} s')
for m in re.findall(r'freeze_start: ([\d.]+)', err):
    print(f'  !! frozen picture from {m} s (static > 1.2 s breaks the Zack rule: always moving)')

if loop:
    a = src.with_name('_first.png')
    b = src.with_name('_last.png')
    run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-vf', 'select=eq(n\\,0)', '-frames:v', '1', str(a)])
    run(['ffmpeg', '-v', 'error', '-y', '-sseof', '-0.1', '-i', str(src), '-update', '1', '-frames:v', '1', str(b)])
    err = run(['ffmpeg', '-hide_banner', '-i', str(a), '-i', str(b), '-lavfi', 'ssim', '-f', 'null', '-']).stderr
    m = re.search(r'All:([\d.]+)', err)
    print(f"  loop SSIM first/last = {m.group(1) if m else '?'} (>= 0.95 seamless; for a narrative loop the LAST "
          f"line flows into the FIRST, so audio continuity matters more than pixels)")
    a.unlink(missing_ok=True)
    b.unlink(missing_ok=True)

sheet = src.with_name(src.stem + '_sheet.jpg')
n = 12
run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-vf',
     f"fps={n / dur:.5f},scale=270:-1,tile={n // 2}x2", '-frames:v', '1', str(sheet)])
print('  contact sheet:', sheet)
