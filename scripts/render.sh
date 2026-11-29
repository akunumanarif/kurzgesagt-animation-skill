#!/bin/bash
# usage: PAR=3 PIECES="p01_core_hook ..." scripts/render.sh MODE [args...]
cd "$(dirname "$0")/.."
P=${PIECES:-$(grep -oE "\('p[0-9]+_[a-z_]+" scripts/lib/timeline.py | tr -d "('")}
N=0
for s in $P; do
  ( /Applications/Blender.app/Contents/MacOS/Blender -b project.blend -S $s -P scripts/02_render.py -- "$@" 2>&1 | grep -E "PIECE|Error|Traceback" ) &
  N=$((N+1))
  if [ $N -ge ${PAR:-1} ]; then wait; N=0; fi
done
wait
