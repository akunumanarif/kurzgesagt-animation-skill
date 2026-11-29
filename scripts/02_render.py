"""Render the CURRENT scene (pass -S <scene>). Use scripts/render.sh to loop over pieces.
  blender -b project.blend -S p05_bounce -P scripts/02_render.py -- all [pct]
  blender -b project.blend -S p05_bounce -P scripts/02_render.py -- stills OUTDIR [pct]
  blender -b project.blend -S p05_bounce -P scripts/02_render.py -- frames 200,210 OUTDIR [pct]
"""
import bpy, sys, time
from pathlib import Path

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
mode = argv[0]
ROOT = Path(bpy.data.filepath).parent
sc = bpy.context.scene
assert sc.name.startswith('p'), 'pass -S <piece scene>'


def still(f, path, pct):
    sc.render.resolution_percentage = pct
    sc.frame_set(f)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if mode == 'all':
    pct = int(argv[1]) if len(argv) > 1 else 100
    out = ROOT / 'renders' / sc.name
    out.mkdir(parents=True, exist_ok=True)
    sc.render.resolution_percentage = pct
    sc.render.filepath = str(out / 'f_')
    t = time.time()
    bpy.ops.render.render(animation=True)
    print(f'PIECE {sc.name} {sc.frame_end - sc.frame_start + 1} frames {time.time() - t:.1f}s', flush=True)
elif mode == 'stills':
    out = Path(argv[1]); pct = int(argv[2]) if len(argv) > 2 else 40
    out.mkdir(parents=True, exist_ok=True)
    a, b = sc.frame_start, sc.frame_end
    for tag, f in (('a', a), ('m', (a + b) // 2), ('z', b)):
        still(f, out / f'{sc.name}_{tag}_{f:04d}.png', pct)
elif mode == 'frames':
    out = Path(argv[2]); pct = int(argv[3]) if len(argv) > 3 else 40
    out.mkdir(parents=True, exist_ok=True)
    for f in [int(x) for x in argv[1].split(',')]:
        still(f, out / f'{sc.name}_{f:04d}.png', pct)
