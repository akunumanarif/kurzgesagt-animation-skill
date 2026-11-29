"""Join piece renders, overlay captions, add the mix, fade to black at the end, encode final MP4."""
import sys, os, subprocess, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'lib'))
from timeline import piece_list, N, T, FPS

ALL = ROOT / 'renders' / 'all'
OUT = ROOT / 'final' / 'short_kinesin.mp4'
FADE = 0.9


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
            os.symlink(src, ALL / f'{f:04d}.png')
    if missing:
        raise SystemExit(f'missing {len(missing)} frames, e.g. {missing[:3]}')


def encode():
    OUT.parent.mkdir(exist_ok=True)
    cmd = ['ffmpeg', '-v', 'error', '-y',
           '-framerate', str(FPS), '-i', str(ALL / '%04d.png'),
           '-framerate', str(FPS), '-i', str(ROOT / 'renders' / 'captions' / 'c_%04d.png'),
           '-i', str(ROOT / 'audio' / 'mix.wav'),
           '-filter_complex',
           f'[0:v][1:v]overlay=0:0:format=auto,fade=t=out:st={T - FADE:.3f}:d={FADE},format=yuv420p[v];'
           '[2:a]alimiter=limit=0.89:level=false,loudnorm=I=-14:TP=-1:LRA=11,aresample=48000[a]',
           '-map', '[v]', '-map', '[a]',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high',
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
           '-t', f'{T:.4f}', '-movflags', '+faststart', str(OUT)]
    subprocess.run(cmd, check=True)


if __name__ == '__main__':
    build_sequence()
    encode()
    d = subprocess.check_output(['ffprobe', '-v', '0', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(OUT)])
    print('OUT', OUT, 'duration', d.decode().strip())
