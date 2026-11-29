"""Join piece renders into one frame sequence, overlay captions, add the mix, encode final MP4,
then verify the loop (SSIM last frame vs first frame).
"""
import sys, os, json, subprocess, shutil, re
from pathlib import Path
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
from timeline import piece_list, N, T, FPS

ALL = ROOT / 'renders' / 'all'
OUT = ROOT / 'final' / 'short_cahaya.mp4'


def build_sequence():
    if ALL.exists():
        shutil.rmtree(ALL)
    ALL.mkdir(parents=True)
    missing = []
    for p in piece_list():
        for f in range(p['f0'], p['f1']):
            src = ROOT / 'renders' / p['name'] / f'f_{f:04d}.png'
            if not src.exists():
                missing.append(str(src))
                continue
            dst = ALL / f'{f:04d}.png'
            # dip into the pupil: last 4 frames of the eye shot fade to black
            if p['name'] == 'p15_eye_end' and f >= p['f1'] - 4:
                k = (p['f1'] - f) / 5
                ImageEnhance.Brightness(Image.open(src)).enhance(k).save(dst)
            else:
                os.symlink(src, dst)
    if missing:
        raise SystemExit(f'missing {len(missing)} frames, e.g. {missing[:3]}')


def encode():
    OUT.parent.mkdir(exist_ok=True)
    cmd = ['ffmpeg', '-v', 'error', '-y',
           '-framerate', str(FPS), '-i', str(ALL / '%04d.png'),
           '-framerate', str(FPS), '-i', str(ROOT / 'renders' / 'captions' / 'c_%04d.png'),
           '-i', str(ROOT / 'audio' / 'mix.wav'),
           '-filter_complex',
           '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v];'
           '[2:a]alimiter=limit=0.89:level=false,loudnorm=I=-14:TP=-1:LRA=11,aresample=48000[a]',
           '-map', '[v]', '-map', '[a]',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-profile:v', 'high',
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
           '-t', f'{T:.4f}', '-movflags', '+faststart', str(OUT)]
    subprocess.run(cmd, check=True)


def check_loop():
    tmp = ROOT / 'renders' / '_loopcheck'
    tmp.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(OUT), '-vf', 'select=eq(n\\,0)', '-frames:v', '1',
                    str(tmp / 'first.png')], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-sseof', '-0.2', '-i', str(OUT), '-update', '1',
                    str(tmp / 'last.png')], check=True)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(tmp / 'first.png'), '-i', str(tmp / 'last.png'),
                        '-lavfi', 'ssim', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.search(r'All:([\d.]+)', r)
    ssim = float(m.group(1)) if m else None
    # same check on the clean renders (no captions) for reference
    r2 = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(ALL / '0000.png'), '-i', str(ALL / f'{N - 1:04d}.png'),
                         '-lavfi', 'ssim', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m2 = re.search(r'All:([\d.]+)', r2)
    print(f'LOOP SSIM final(first vs last) = {ssim}   clean renders = {m2.group(1) if m2 else None}  (target >= 0.95)')
    return ssim


if __name__ == '__main__':
    build_sequence()
    encode()
    check_loop()
    d = subprocess.check_output(['ffprobe', '-v', '0', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(OUT)])
    print('OUT', OUT, 'duration', d.decode().strip())
