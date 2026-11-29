#!/bin/bash
# Render every piece scene in its OWN Blender process (-S <scene>): rendering another scene from one context
# evaluates animation at the wrong frame.
# usage: PAR=2 PIECES="p01_hook p02_x" <ep>/render.sh MODE [args...]
#   MODE all [pct]                 -> renders/<piece>/f_####.png
#   MODE stills OUTDIR [pct]       -> first/middle/last frame of each piece (layout check, cheap)
#   MODE frames 120,180 OUTDIR [pct]
cd "$(dirname "$0")"
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
BLEND=${BLEND:-project.blend}
P=${PIECES:-$(grep -oE "\('p[0-9]+_[a-z0-9_]+" scripts/lib/timeline.py | tr -d "('")}
N=0
for s in $P; do
  ( "$BLENDER" -b "$BLEND" -S $s -P ../scripts/02_render.py -- "$@" 2>&1 | grep -E "PIECE|Error|Traceback" ) &
  N=$((N+1)); if [ $N -ge ${PAR:-1} ]; then wait; N=0; fi
done
wait
