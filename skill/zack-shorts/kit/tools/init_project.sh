#!/bin/bash
# Set up (or refresh) a Shorts project folder on any Mac.   bash init_project.sh <project_dir>
# - copies the shared kit (scripts/lib, scripts/02_render.py, qa.py, sheet.py, assets/fonts/Montserrat.ttf)
# - creates .venv with numpy/scipy/pillow
# - writes .env.example (ElevenLabs) and checks the toolchain
set -e
SKILL="$(cd "$(dirname "$0")/../.." && pwd)"
PROJ="${1:?usage: init_project.sh <project_dir>}"
mkdir -p "$PROJ"/{scripts/lib,assets/fonts,referensi}
PROJ="$(cd "$PROJ" && pwd)"
cp "$SKILL"/kit/lib/*.py "$PROJ/scripts/lib/"
cp "$SKILL"/kit/tools/{02_render.py,qa.py,sheet.py} "$PROJ/scripts/"
cp -n "$SKILL"/assets/fonts/Montserrat.ttf "$PROJ/assets/fonts/" 2>/dev/null || true
[ -f "$PROJ/.env" ] || [ -f "$PROJ/.env.example" ] || cat > "$PROJ/.env.example" <<'EOF'
# copy to .env and fill in (never commit .env)
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
ELEVENLABS_MODEL_ID=eleven_multilingual_v2
ELEVENLABS_OUTPUT_FORMAT=mp3_44100_128
ELEVENLABS_LANGUAGE_CODE=id
EOF

PY=$(command -v python3.12 || command -v python3.13 || command -v python3)
[ -x "$PROJ/.venv/bin/python" ] || "$PY" -m venv "$PROJ/.venv"
"$PROJ/.venv/bin/pip" -q install --upgrade numpy scipy pillow

echo "== toolchain"
BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
if [ -x "$BL" ]; then "$BL" -b --version 2>/dev/null | head -1; else echo "!! Blender not found at $BL (install Blender 5.2+, or export BLENDER=/path)"; fi
command -v ffmpeg >/dev/null && ffmpeg -version | head -1 || echo "!! ffmpeg missing: brew install ffmpeg"
command -v whisper-cli >/dev/null && echo "whisper-cli ok" || echo "(optional) whisper-cli missing: brew install whisper-cpp"
M=~/.cache/hyperframes/whisper/models/ggml-medium.bin
[ -f "$M" ] && echo "whisper medium model ok" || echo "(optional) whisper model: mkdir -p ${M%/*} && curl -L -o $M https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-medium.bin"
MP=$(ls -d ~/Library/Application\ Support/Blender/*/extensions/user_default/mpfb 2>/dev/null | head -1)
[ -n "$MP" ] && echo "MPFB ok: $MP" || echo "(needed for realistic humans) MPFB: Blender > Edit > Preferences > Get Extensions > 'MPFB' > Install, then in the MPFB panel install the MakeHuman system asset pack"
echo "== project ready: $PROJ   (new episode: bash $SKILL/kit/tools/new_episode.sh $PROJ <slug> \"<Title>\")"
