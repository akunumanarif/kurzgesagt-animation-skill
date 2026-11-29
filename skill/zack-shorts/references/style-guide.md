# Style guide (Zack D Films–style, our version)

Goal: retention > 70% on 25–45 s Indonesian Shorts. Style only is imitated; all assets are original.

## Look
- Stylized semi-realistic 3D: clean shapes, Principled BSDF + a bit of emission, coat on "toy" objects.
  Not low-poly, not photoreal-heavy. Realistic humans via MPFB (CC0) recoloured; animals/organs procedural.
- Lighting: one strong warm key + cool rim + weak fill (`studio_lights` / manual AREA lights); emissive objects
  as extra sources. Gradient world (`gradient_world`) instead of HDRIs.
- Colour management AgX Punchy. Emissive molecules/glows: emission 0.2–0.4 and base colour 90% toward the
  glow colour, or AgX turns them white/pink.
- Bloom via compositor Glare (bloom 0.3, threshold 1.6 for interiors; higher bloom for space/glow scenes).
- DOF on close-ups (f/2.4–2.8), 35–70 mm lenses; macro shots and cross-sections/x-ray (`xray_mat`, `xray_copy`)
  to show inside the body/object — the signature Zack move.

## Motion / editing
- Every piece is one angle 1.5–3 s; total 12–20 pieces for 30–40 s.
- Camera always moves: push-in on reveals, slow orbit on objects, tracking on movement, tiny shake on impacts
  (`shake(t, 0.003–0.006)`). Eases: `ease_io` for camera, `ease_out_back` pops for things appearing.
- Cut on the word: the picture shows what the VO says at that moment (hook visual = hook line).
- Characters reused across pieces (global-time animation), so continuity is automatic.
- Visual metaphors for numbers/claims: a calendar for a year, a journal page for a study, an icon popping.
- Loop: last piece returns to the first piece's set/framing; last VO line is the first half of a sentence
  finished by the first line.

## Captions
Montserrat ExtraBold 72–74 px, white, key words yellow (#FFD640), 2 px dark stroke + blurred drop shadow,
centre (540, 1330). 1–3 words per card; card starts 0.04 s before its first word; holds through short gaps,
clears 0.35 s after the words in long pauses. Numbers as digits ("2020", "15 juta"). Sentence case.
(The original brief's top-third numeric titles were dropped in favour of this.)

## Sound
- VO normalized (-16 LUFS stage), final mix -14 LUFS.
- Beds: cheerful explainers → synthesized swing jazz (`jazz_loop`), "backsound jazz ceria (bukan musik)" = an
  instrumental bed, not a song. Emotional → `piano_bed` or the user's song (`audio/backsound.*`).
- SFX vocabulary (audiokit): whoosh on cuts, popf/blip on pops and caption key words, chime/sparkle on
  "aha" moments, sub_swell/drone under the hook or tense lines, thud on impacts, slide for blinks/eyelids,
  purr/hiss/rustle for animals, zap for nerves/electric, ring for phones.

## Palettes used
- Space/sun: core #FFF4D6→#FFB347→#FF6A00, space #05060A, photon glow #FFE9A8, atmosphere #4FA8FF.
- Studio/body: teal studio world (#2f7f9c / #5db3c9), x-ray cyan #9fe4ff, organs warm reds/pinks.
- Cute home: warm wall #efe0c8, wood #8a5a34, floor #b98a5e, heart #ff4f8b.

## QA checklist (before telling the user it's done)
- [ ] Frame 0 dramatic, no intro · [ ] visual change ≤ 2–3 s, no frozen > 1.2 s, no black frames
- [ ] captions readable, not under Shorts UI, in sync · [ ] VO clear over music at every point
- [ ] loop: watch end→start 3×, sentence + music continue · [ ] ≤ 60 s (ideally 30–45 s)
- [ ] facts verified, no logos, no copied characters
