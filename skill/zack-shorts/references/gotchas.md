# Gotchas already paid for (Blender 5.2, MPFB, Eevee, ffmpeg)

## Rendering / scenes
- Render each piece scene in its own Blender process with `-S <scene>` (render.sh). `render(scene=...)` from another
  context scene evaluates animation at the wrong frame.
- Per-piece placement keys: key only f0..f1-1 with CONSTANT interpolation. Keying f0-1 of the next piece overwrites
  this piece's last frame → black/wrong last frames.
- Animate as a function of GLOBAL time; rigs keyed once for the whole timeline and reused by every piece.
- Blender 5.x actions are layered: iterate fcurves with `iter_fcurves(act)` (layers→strips→channelbags).
- Compositor in 5.x: `sc.compositing_node_group` + node group with an Image output socket (see bu.compositor).
- Bulk keys: `fcurve_ensure_for_datablock` + `keyframe_points.foreach_set` (puppet.Baker): 10M keys in ~40 s.
  Non-ID owners (sockets, dof) → `path_from_id` + `id_data`.

## Materials / geometry
- Shared cached meshes: link materials per OBJECT (`slot.link = 'OBJECT'`), or materials overwrite each other.
- Metaball threshold 0.6 shrinks elements: scale radii ~1.5×. Convert with `bpy.data.meshes.new_from_object(evaluated)`.
- Curve bevel on a 2D heart shape spikes at cusps → bmesh fill + extrude + bevel + subsurf.
- Emissive under AgX goes white/pink: emission 0.2–0.4, base colour 90% toward glow colour.
- Skin-hugging anatomy (muscle rings, nerves): BVH raycast toward a head centre on the rest-pose evaluated body,
  bone-parent to 'head' with the rest inverse.

## Particle hair (cat fur)
- Set `hair_length` LAST (`normal_factor` overrides it); `roughness_*` are absolute units (0.25 = huge);
  don't use `use_advanced_hair`. Use `--fast` (no fur) for layout tests.

## MPFB humans
- Never zero ALL shape keys: phenotype keys live there → proxies (clothes, eyes) detach.
- Creating a human purges orphan materials → create shared materials AFTER `Human()`.
- Clothes with logos/prints: casualsuit01/02, female_sportsuit01 (crop top). Use elegantsuit01 recoloured.
- Hair: braid01/bob01/bob02 fringes cover an eye; long01 / ponytail01 / short02 keep the face clear for close-ups.
- Arm shoulder→wrist only ~0.41 m on a young female: lock_ik_x/z on upperarm02/lowerarm02/upperleg02/lowerleg02;
  hand-over-mouth IK is unreliable (elbow crosses midline) → avoid that pose.
- Camera framing on faces: use exact FK (`Puppet.fk()/eye_world()` or evaluated eye mesh centre), never estimates.
- School uniform putih-abu: elegantsuit + vertex-colour mask UPPER (rest z > hip+0.07) + two-tone shader (kamin).
- Run Blender WITHOUT `--factory-startup` so the MPFB extension loads.

## Audio / VO
- whisper word times drift ~0.3 s → silencedetect runs + syllable spread (00_vo.py supplied). ElevenLabs alignment is
  exact. Silencedetect -38 dB / 0.2 s; a soft dip inside a phrase may split a run → adjust naskah or --noise.
- Loop music: choose bpm so T = whole bars, render with a tail and wrap it onto the start; glide the duck envelope
  at the end into its start value (mixdown(loop=True) does this).
- Final loudness: alimiter + loudnorm I=-14 TP=-1 in 04_assemble.

## Shell / tooling
- zsh: `rm -rf renders/p*` with no match aborts the whole `&&` chain → use `rm -rf renders/p*(N)` or bash.
- Use the project `.venv/bin/python` for PIL/scipy scripts (system python lacks them).
- Contact sheets squash aspect: verify doubts with a full-res frame.
- 16:9 film (Kamin): render 1920x816 (2.35:1) and pad to 1080 in ffmpeg; cut on song onsets (audio/onsets.json).
- Render budget: ~2.5 h for 11.85k frames at PAR=2, 24 samples, volumes 40.
