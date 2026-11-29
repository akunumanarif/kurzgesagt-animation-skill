#!/bin/bash
# Scaffold an episode folder from the template.   bash new_episode.sh <project_dir> <slug> "<Title>" [noloop]
set -e
SKILL="$(cd "$(dirname "$0")/../.." && pwd)"
PROJ="${1:?project dir}"; SLUG="${2:?slug (lowercase, no spaces)}"; TITLE="${3:-$2}"
[ -d "$PROJ/scripts/lib" ] || bash "$SKILL/kit/tools/init_project.sh" "$PROJ"
EP="$PROJ/$SLUG"
[ -e "$EP" ] && { echo "!! $EP already exists"; exit 1; }
mkdir -p "$EP"/{audio,assets,renders,final}
cp -R "$SKILL"/kit/template/* "$EP/"
chmod +x "$EP/render.sh"
sed -i '' -e "s/__SLUG__/$SLUG/" -e "s/__TITLE__/$TITLE/" "$EP/scripts/lib/timeline.py"
[ "$4" = "noloop" ] && sed -i '' "s/^LOOP = True /LOOP = False/" "$EP/scripts/lib/timeline.py"
cat > "$EP/audio/naskah.txt" <<'EOF'
# One line = one speech run (said in one breath). Lines starting with # are ignored.
EOF
echo "episode ready: $EP"
echo "next: write $EP/audio/naskah.txt, then .venv/bin/python $SLUG/scripts/00_vo.py tts|supplied"
