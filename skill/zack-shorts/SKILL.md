---
name: zack-shorts
description: Make Indonesian 3D YouTube Shorts in the Zack D Films style (stylized-realistic 3D explainers, 1-3 word captions, infinite loops) with Blender 5.2 bpy + ffmpeg + numpy audio, from topic/naskah or a supplied voice-over to a finished final/short_<slug>.mp4. Use when the user asks to make, script, storyboard, render, caption, mix or fix a Short / video explainer 3D / "video kayak Zack D Films" / a new episode, or a music-only short film with the same pipeline.
---

# Zack-style 3D Shorts (Blender pipeline)

Proven on 7 episodes (Cahaya Matahari, Bersin, Nguap Menular, Kinesin, Kedutan, Kucing Ngedip Pelan, Kamin).
Everything is code: Blender scenes from Python, captions from PIL, music and SFX synthesized with numpy,
assembly with ffmpeg. Same inputs -> same video on any Mac.

Paths below: `$SKILL` = this skill's folder, `$PROJ` = the user's project folder, `<ep>` = episode slug.
Talk to the user in casual Indonesian (gua/lo is fine if they use it).

## 0. First time on a machine
```bash
bash $SKILL/kit/tools/init_project.sh $PROJ       # copies kit to $PROJ/scripts, .venv, checks toolchain
```
Needs Blender 5.2+ (`BLENDER=/path` if not in /Applications), ffmpeg; optional whisper-cpp + ggml-medium model
(supplied VO), MPFB extension (realistic humans), ElevenLabs key in `$PROJ/.env` (TTS). Details: `references/setup.md`.
Always use `$PROJ/.venv/bin/python` for non-Blender scripts.

## 1. Workflow (one episode)
1. **Brief + naskah** – read `references/style-guide.md` and `references/script-writing.md`. Agree on topic, tone
   (cheerful / emotional / music-only), loop or not, voice (ElevenLabs TTS or the user's recording). Write
   a shot list (one piece = one camera angle, 1.5–3 s). Ask only what changes the video; otherwise use defaults.
2. **Scaffold** – `bash $SKILL/kit/tools/new_episode.sh $PROJ <slug> "<Title>" [noloop]`
3. **VO** – put the script in `<ep>/audio/naskah.txt`, ONE LINE PER SPEECH RUN, then
   `.venv/bin/python <ep>/scripts/00_vo.py tts` (ElevenLabs, pauses tightened, exact word times) or
   `... 00_vo.py supplied` (user's `audio/vo_raw.mp3`, kept unedited). Output: vo_clean.wav, words.json, runs.json.
   On a run-count mismatch, re-split naskah lines (the script prints runs + whisper text) or tune `--noise/--d`.
4. **Timeline** – edit `PIECES` in `<ep>/scripts/lib/timeline.py`; cut inside pauses (`R(i)['s'] - 0.12`) or just
   before a key word (`W('kata') - 0.05`). Check with `.venv/bin/python <ep>/scripts/lib/timeline.py`.
5. **Build** – write sets, characters and one camera function per piece in `<ep>/scripts/01_build.py`
   (keep the architecture in its docstring). `"$BLENDER" -b -P <ep>/scripts/01_build.py`.
   Reuse kit libs before modelling: `references/kit-api.md`. Look at the closest example in `$SKILL/examples/`.
6. **Look before rendering everything** – `<ep>/render.sh stills /tmp/st 40`, view the PNGs (Read tool),
   fix framing/lighting. Contact sheet: `.venv/bin/python scripts/sheet.py out.jpg 0.25 files...`.
   Contact sheets squash aspect: confirm doubts on a full-res frame.
7. **Render** – `PAR=2 <ep>/render.sh all` (one Blender process per piece). Re-render single pieces with
   `PIECES="p05_x" <ep>/render.sh all`.
8. **Captions** – fill `CHUNKS` in `<ep>/scripts/03_captions.py` (word counts must sum to words.json), run it.
9. **Audio** – pick the bed and SFX cues in `<ep>/scripts/03_audio.py`, run it (`[music_db]` arg to rebalance).
10. **Assemble + QA** – `.venv/bin/python <ep>/scripts/04_assemble.py` -> `<ep>/final/short_<slug>.mp4`, runs
    `scripts/qa.py` (duration, -14 LUFS, black/frozen frames, loop SSIM, contact sheet). View the sheet, and spot
    check frames around every cut before telling the user it's done. Report honestly what QA flagged.

Order matters for iteration speed: VO and timeline first (they drive everything), stills before full renders,
captions/audio can be redone without re-rendering.

## 2. Non-negotiables (the "same quality" bar)
- 1080x1920, 30 fps, Eevee, AgX Punchy, bloom via compositor Glare, 24–32 samples; H.264 CRF 17 slow, AAC 192k,
  -14 LUFS / TP -1, `+faststart`.
- Frame 0 is already dramatic (no intro/logo). Picture changes every ≤ 2–3 s, camera never static > 1 s.
- Captions: 1–3 words, white Montserrat ExtraBold, key words yellow `*like this*`, soft shadow, centre y=1330
  (69% height), pop-in 0.75→1.06→1.0. Never in the bottom 20% or behind the right-side Shorts buttons.
- VO is king: music ducked −8 dB under it, music RMS −22 dB (cheerful) / −25 dB (emotional); SFX on cuts and key
  words, never masking speech. Never change pitch/speed of a voice; never edit a voice the user recorded.
- Loop episodes: the last line flows grammatically into the first ("...ingat satu hal," → "Kalau kucing ngedip...");
  end state ≈ start state; music bars fit the length exactly and the tail wraps to the start.
- Original designs only: imitate the STYLE, never copy characters, logos, or footage. No brand logos on clothes
  (MPFB casualsuit/sportsuit have prints → use elegantsuit recoloured).
- Facts must be right: verify claims (study, year, journal) and keep a short sources note for the description.
- Copyrighted songs: only if the user supplies the file and accepts the risk; otherwise synthesize.

## 3. Where things are
- `references/style-guide.md` – visual + caption + sound style, palettes, shot grammar, retention rules
- `references/script-writing.md` – naskah formula (hook, loop line, Indonesian casual voice), examples
- `references/gotchas.md` – Blender 5.2 / MPFB / Eevee / ffmpeg bugs already solved. READ before building.
- `references/kit-api.md` – what each lib provides (bu, sets2, sets_b, humans, cat, dog, kin, puppet, audiokit)
- `references/setup.md` – install on a new laptop
- `examples/<ep>/` – full scripts of every past episode (+ BRIEF_cahaya…, storyboard-kamin…). Their
  `sys.path` lines expect `$PROJ/scripts/lib` = kit lib, which init_project.sh provides.
  - cahaya: space/sun cutaway, photon, loop via shot 9 = shot 1 · bersin/nguap: humans + x-ray organs, dog
  - kinesin: molecular biology (proteins, microtubule, vesicle), emotional, user song
  - kedutan: anatomy on a human (muscle rings, nerves), cheerful jazz · kucing: procedural cat with fur, loop
  - kamin: music-only 16:9 short film, 70 shots cut on song onsets, IK puppet for MPFB humans
