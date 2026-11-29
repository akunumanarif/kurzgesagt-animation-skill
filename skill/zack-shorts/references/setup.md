# Setup on a new laptop (macOS)

1. Copy this skill folder to `~/.claude/skills/zack-shorts/` (zip it, git repo, or cloud drive).
2. Install:
   ```bash
   brew install ffmpeg whisper-cpp python@3.12
   ```
   Blender 5.2.x from blender.org into /Applications (other path: `export BLENDER=/path/to/Blender`).
   Linux/Vast.ai: same scripts work; `BLENDER=blender`, use `sed -i` without `''` in new_episode.sh.
3. MPFB (realistic humans): Blender → Edit → Preferences → Get Extensions → search "MPFB" → Install. Then in the
   3D view N-panel → MPFB → Apply assets → install the **MakeHuman system assets** pack (skins, hair, clothes,
   eyebrows used by examples: young_asian_female/male skins, ponytail01, long01, short02, bob01,
   female_elegantsuit01, male_elegantsuit01, male_casualsuit01). Scripts import
   `bl_ext.user_default.mpfb`, so install it in the default user repository.
4. Whisper model (only for supplied VO hints):
   `mkdir -p ~/.cache/hyperframes/whisper/models && curl -L -o ~/.cache/hyperframes/whisper/models/ggml-medium.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-medium.bin`
5. Project: `bash ~/.claude/skills/zack-shorts/kit/tools/init_project.sh ~/Videos/shorts` → copy `.env.example` to
   `.env`, fill the ElevenLabs key/voice. Never commit or share `.env`.
6. Smoke test: `bash .../new_episode.sh ~/Videos/shorts tes "Tes"`, write 2 naskah lines, `00_vo.py tts`,
   `01_build.py`, `render.sh stills /tmp/st 30`.

Render time reference (M-series Mac): ~0.5–1.5 s/frame at 1080x1920, 32 samples; a 40 s Short ≈ 20–40 min with
PAR=2. Kamin (11.85k frames 16:9) ≈ 2.5 h. GPU cloud (Vast.ai) only helps Blender; captions/audio/ffmpeg are CPU.
