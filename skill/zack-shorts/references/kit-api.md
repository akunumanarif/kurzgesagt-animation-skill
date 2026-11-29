# Kit API (`$PROJ/scripts/lib`, copied from `$SKILL/kit/lib`)

Read the source for exact params; this is the map. Look at an example episode that used a lib before using it.

## bu.py – Blender basics (import *)
`hexc('#rrggbb')` (sRGB hex → linear RGBA) · easing `smooth, ease_io, ease_in, ease_out, ease_out_back, ease_out_expo,
ramp(t,t0,t1), lerp, vlerp, bezier3, shake(t, amp, freq, seed)` · keys `key_loc/rot/scale/prop/socket, key_cam(cam,f,loc,
target,roll,focus), look_at, iter_fcurves, linearize_all` · objects `new_coll, link, mesh_obj (per-OBJECT material slot),
uv_sphere_mesh/ico_mesh (cached), cyl_mesh, cube_mesh, plane_mesh, add_mod` · materials `NT` node builder, `new_mat,
mat_emission, mat_principled(name,color,rough,metal,emit,emit_str,spec,coat,alpha,transmission,ior), ramp_set` ·
render `setup_scene(sc, samples)` (Eevee, AgX Punchy, 1080x1920, 30 fps), `world_color, compositor(sc, bloom, threshold,
streaks, lens)`, `new_camera(name, coll, lens, fstop)`, `new_light(name, coll, kind, energy, color, loc, size, target)`.

## sets2.py / sets.py – shader graph helper + cahaya sets
`G` (node graph helper: math, vmath, maprange, ramp, mixc, noise) · `gradient_world(name, [(pos, rgba)...], strength,
sun_dir…)` · `rim_glow_mat(name, color, strength, power)` (fresnel glow) · `star_world` · `Sparks` · `random_walk` ·
`capsule`, metaball person `build_person` · fire, pyramid, sun cutaway, planets, earth. sets.py: `Photon`, plasma.
Both import `timeline` (N, T, FPS) → only import inside an episode.

## sets_b.py – studio + body (Bersin/Nguap)
`studio_world, studio_lights(coll, center)`, `Motes` (floating particles), `tube_curve`, `text_obj` (3D text),
`organ_mat`, organs/airways/ear/eye/throat builders, `ecg_mat`, hospital set.

## humans.py – MPFB realistic humans
`Human(tag, coll, race_dict, skin, hair, [clothes], eyebrows, gender, age, weight, muscle, hair_tint)` →
`.rig .objs .eyes .lm`; `key_expr(f, {arkit_unit: v})` (e.g. eyeBlinkLeft, jawOpen, mouthSmileLeft), `key_flush`,
`pb(bone)`, `relax_arms()`, `hand_ik`, `cover_pose`. `recolor_material(mat, rgb)`, `tint_material`,
`xray_mat()` + `xray_copy(human, coll, mat)` for see-through body shots.

## puppet.py + poses.py – full-body acting (Kamin)
`Puppet` over a Human: IK hands/feet via empties in character space, FK spine/neck/head, `pose(f, P)`, `expr(f, e)`,
exact `fk()`/`eye_world()` for camera framing. `Baker` writes millions of keys fast (CONSTANT).
poses: stand, walk, sit_chair, desk_hands, crouch_pick, tie_shoe, phone_hold/up, point_at, laugh, hug, wave, push,
reach, blink, look…

## cat.py – procedural orange tabby
`Cat(tag, coll, 'sit'|'stand', fur=True)`; `cat.key(f, blink, relax, pupil, ears, head, t, puff, step)`;
`eye_world(i)`, `head_world()`. Slow blink helper lives in kucing/01_build.py (`slow_blink`).

## dog.py – cartoony metaball dog
`Dog(coll, origin)`; `dog.key(f, jaw, squint, head_up, tilt)`; `world_head()`.

## kin.py – molecular world (1 BU = 10 nm)
`microtubule`, `Kinesin` (hand-over-hand walker: `bake(f0, f1, steps)`), `membrane_mat` (vesicle), `blob_mesh`
(protein blobs), `molecule_mesh` + `serotonin_atoms/atp_atoms` (ball-and-stick), `haze_world`, `debris`,
`glow_specks`, `build_axon`.

## audiokit.py (numpy, run with .venv python)
helpers `db, filt, put(buf, t0, x, gain), midi, env_ad` · instruments `bass, pizz, piano, vibe, celesta, ride, hat,
brush, kick` · SFX `blip, popf, zap, chime, sparkle, power_down, squish, whoosh, ring, thunder, marker, click, slide,
buzz, rustle, thud, hiss, purr, drone, sub_swell` · beds `jazz_loop(T, bars, loop)`, `piano_bed(T)`,
`load_song(path, T)` · mix `read_vo, duck_env, mixdown(out_dir, vo, music, sfx, music_db, duck_db, loop, fade_out)`.

## tools ($PROJ/scripts)
`02_render.py` (all / stills / frames per piece scene), `qa.py`, `sheet.py` (contact sheet).
