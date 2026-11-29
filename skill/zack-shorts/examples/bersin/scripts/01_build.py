"""Build 'Jangan Nahan Bersin' (needs the MPFB extension -> run WITHOUT --factory-startup):
  blender -b -P bersin/scripts/01_build.py
"""
import sys, math, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE / 'lib'))                 # bersin timeline shadows vid1 timeline
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
from bu import *
import sets_b as SB
from sets2 import Sparks, rim_glow_mat
from humans import Human, xray_mat, xray_copy
from timeline import PIECES, N, T, FPS, BEAT, frames, ROOT

bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
for sc in list(bpy.data.scenes)[1:]:
    bpy.data.scenes.remove(sc)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
LIB = bpy.data.scenes[0]
LIB.name = 'LIBRARY'
L = LIB.collection
cams = new_coll('CAMERAS', L)

# ------------------------------------------------------------------ characters
C_main = new_coll('CH_main', L)
main = Human('main', C_main, dict(asian=0.85, caucasian=0.1, african=0.05), 'young_asian_male', 'short02',
             ['male_casualsuit03'], hair_tint=(0.12, 0.09, 0.07, 1))
main.relax_arms()
C_ukA = new_coll('CH_ukA', L)
ukA = Human('ukA', C_ukA, dict(asian=0.0, caucasian=0.95, african=0.05), 'middleage_caucasian_male', 'short01',
            ['male_casualsuit05'], eyebrows='eyebrow002', age=0.62, weight=0.6)
C_ukB = new_coll('CH_ukB', L)
ukB = Human('ukB', C_ukB, dict(asian=0.0, caucasian=0.95, african=0.05), 'middleage_caucasian_male', 'short01',
            ['male_casualsuit05'], eyebrows='eyebrow002', age=0.62, weight=0.6)
ukB.relax_arms()
for _s in ('L', 'R'):
    ukB.pb(f'wrist.{_s}').scale = (0.001, 0.001, 0.001)


def move_human(h, loc, rot=(0, 0, 0)):
    M = Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()
    h.rig.matrix_world = M @ h.rig.matrix_world
    h.eyes = M @ h.eyes
    h.lm = {k: M @ v for k, v in h.lm.items()}
    return M


UK_POS = Vector((10, 0, 0))
move_human(ukA, UK_POS)
ukA.relax_arms()
HOSP = Vector((20, 0, 0))
move_human(ukB, HOSP + Vector((0, -0.98, 0.70)), (math.radians(-90), 0, 0))

# ------------------------------------------------------------------ sets
C_studio = new_coll('SET_studio', L)
SB.studio_lights(C_studio, main.eyes, tag='st')
W_studio = SB.studio_world('W_studio')
W_dark = SB.studio_world('W_dark', '#06131a', '#0e2a36', '#040b10', 0.6)
C_dark = new_coll('SET_dark', L)
new_light('dk_rim', C_dark, 'AREA', 140, hexc('#9fd8ff'), main.eyes + Vector((-0.6, 0.5, 0.3)), 0.5, target=main.eyes)
new_light('dk_key', C_dark, 'AREA', 18, hexc('#ffe2c4'), main.eyes + Vector((0.5, -0.6, 0.6)), 0.4, target=main.eyes)

C_xr = new_coll('SET_xray', L)
XR = xray_mat('M_xray_skin')
skip = ('eyelash', 'eyebrow', 'teeth', 'tongue', 'short', 'high-poly', 'casualsuit')
xr_main = xray_copy(main, C_xr, XR, 'xm', skip)
C_xr.objects.link(main.rig)
C_lungs = new_coll('SET_lungs', L)
organs = SB.build_main_organs(C_lungs, main)
C_lungs.objects.unlink(organs['cavity'])
C_xr.objects.link(organs['cavity'])
routes = SB.build_paths(C_xr, main)
air = SB.Motes(C_xr, 90, 'air', '#c8f4ff', 9.0, 0.0035)
W_xray = SB.gradient_world('W_xray', [(0.0, hexc('#02060f')), (0.5, hexc('#0a2242')), (1.0, hexc('#04101f'))], 1.0)
xr_light = new_light('xr_light', C_xr, 'AREA', 40, hexc('#ffe8e8'), main.eyes + Vector((0.4, -0.8, 0.2)), 1.0,
                     target=organs['chest'])

C_ukX = new_coll('SET_ukxray', L)
xr_uk = xray_copy(ukA, C_ukX, XR, 'xu', skip)
C_ukX.objects.link(ukA.rig)
throat = SB.build_throat(C_ukX, ukA)

ear = SB.build_ear(L)
eye = SB.build_eye_b(L)
case = SB.build_case(L)
C_ukset = new_coll('SET_uklights', L)
SB.studio_lights(C_ukset, ukA.eyes, key=80, rim=110, fill=20, tag='uk')
uk = SB.build_uk_set(L, UK_POS)
hosp = SB.build_hospital(L, HOSP)



# ------------------------------------------------------------------ helpers
def fr(name):
    return frames(name)


def t_of(f, f0):
    return (f - f0) / FPS


def make_scene(name, colls, world, cam, bloom=0.35, threshold=1.6, mb=0.5, samples=32, exposure=0.0):
    sc = bpy.data.scenes.new(name)
    setup_scene(sc, samples, motion_blur=mb > 0, mb_shutter=max(mb, 0.01))
    for c in colls:
        sc.collection.children.link(c)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.world = world
    sc.view_settings.exposure = exposure
    compositor(sc, bloom=bloom, threshold=threshold)
    f0, f1 = fr(name)
    sc.frame_start, sc.frame_end = f0, f1 - 1
    sc.render.filepath = str(ROOT / 'renders' / name / '')
    return sc


def cam_bake(cam, f0, f1, fn):
    for f in range(f0, f1 + 1):
        loc, tgt, roll, foc = fn(t_of(f, f0), f)
        key_cam(cam, f, loc, tgt, roll, foc)


E = main.eyes
FACE_KEYS = ['cheekPuff', 'mouthPressLeft', 'mouthPressRight', 'mouthRollUpper', 'mouthRollLower', 'eyeSquintLeft',
             'eyeSquintRight', 'eyeBlinkLeft', 'eyeBlinkRight', 'noseSneerLeft', 'noseSneerRight', 'browInnerUp',
             'browDownLeft', 'browDownRight', 'cheekSquintLeft', 'cheekSquintRight', 'eyeWideLeft', 'eyeWideRight',
             'mouthFrownLeft', 'mouthFrownRight', 'mouthSmileLeft', 'mouthSmileRight', 'jawOpen', 'mouthClose',
             'browOuterUpLeft', 'browOuterUpRight', 'eyeLookUpLeft', 'eyeLookUpRight']
HOLD = dict(cheekPuff=1.3, mouthPressLeft=0.9, mouthPressRight=0.9, mouthRollUpper=0.4, mouthRollLower=0.4,
            eyeSquintLeft=0.9, eyeSquintRight=0.9, eyeBlinkLeft=0.75, eyeBlinkRight=0.75, noseSneerLeft=1.3,
            noseSneerRight=1.3, browInnerUp=0.7, browDownLeft=0.2, browDownRight=0.2, cheekSquintLeft=0.6,
            cheekSquintRight=0.6)


def blend(a, b, k):
    keys = set(a) | set(b)
    return {x: lerp(a.get(x, 0.0), b.get(x, 0.0), k) for x in keys}


def full(d):
    return {k: d.get(k, 0.0) for k in FACE_KEYS}


def tremble(d, t, amp=1.0):
    d = dict(d)
    d['cheekPuff'] = d.get('cheekPuff', 0) + 0.10 * amp * math.sin(t * 9) + 0.05 * amp * math.sin(t * 14)
    for s in ('Left', 'Right'):
        d['noseSneer' + s] = d.get('noseSneer' + s, 0) + 0.08 * amp * math.sin(t * 8 + 1)
        d['eyeSquint' + s] = d.get('eyeSquint' + s, 0) + 0.05 * amp * math.sin(t * 7)
    return d


# ================================================================== main character: loop CU (p17 -> p01)
U0 = -(T - 21.92)
U1 = 1.36


def loop_u(f):
    u = f / FPS
    return u - T if u > T / 2 else u


def main_expr_loop(u):
    if u < -1.69:
        d = dict(browInnerUp=0.25, mouthSmileLeft=0.12, mouthSmileRight=0.12)
    elif u < -1.2:
        k = (u + 1.69) / 0.49
        tw = max(0.0, math.sin(k * math.pi * 3)) * 0.8
        d = dict(browInnerUp=0.35, noseSneerLeft=tw, noseSneerRight=tw * 0.9, eyeSquintLeft=tw * 0.3, eyeSquintRight=tw * 0.3)
    elif u < 0:
        k = smooth((u + 1.2) / 1.2)
        d = blend(dict(browInnerUp=0.4, noseSneerLeft=0.3, noseSneerRight=0.3), HOLD, k)
        d = tremble(d, u, k * seam_damp(u))
    else:
        d = tremble(HOLD, u, (1.0 + 0.3 * u) * seam_damp(u))
    return full(d)


def seam_damp(u, w=0.45):
    """0 at the loop seam, 1 beyond +-w seconds: keeps the last/first frames nearly identical"""
    return smooth(abs(u) / w)


def main_flush_loop(u):
    return 0.0 if u < -1.0 else (lerp(0.0, 0.55, smooth((u + 1.0) / 1.0)) if u < 0 else 0.55 + 0.25 * smooth(u / U1))


def main_cam_loop(u):
    KS = 0.62                       # camera progress at the seam; velocity is zero there (ease into / out of it)
    if u < 0:
        k = lerp(0.07, KS, ease_io((u - U0) / (0 - U0)))
    else:
        k = lerp(KS, 0.93, ease_io(u / U1))
    loc = E + Vector((lerp(0.34, 0.12, k), lerp(-1.15, -0.56, k), lerp(-0.03, 0.0, k)))
    tgt = E + Vector((0, 0, lerp(-0.05, -0.035, k)))
    amp = 0.0 if u < -0.6 else 0.0018 * min(1.0, (u + 0.6) / 0.6) * seam_damp(u)
    sh = shake(u, amp, 11, 4)
    return loc + sh, tgt + sh * 0.5, 0.0, (loc - E).length


def build_loop():
    for name in ('p01_hook', 'p17_gatal'):
        cam = new_camera('CAM_' + name, cams, lens=70, fstop=4.0)
        make_scene(name, [C_main, C_studio], W_studio, cam)
        f0, f1 = fr(name)
        cam_bake(cam, f0, f1, lambda t, f: main_cam_loop(loop_u(f)))
        for f in range(f0, f1 + 1):
            u = loop_u(f)
            main.key_expr(f, main_expr_loop(u))
            main.key_flush(f, main_flush_loop(u))
    # p02: side profile, stronger tremble, redder
    name = 'p02_hook_side'
    cam = new_camera('CAM_' + name, cams, lens=70, fstop=4.0)
    make_scene(name, [C_main, C_studio], W_studio, cam)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS

    def cf(t, f):
        k = ease_out(t / D, 2)
        loc = E + Vector((lerp(-0.62, -0.5, k), lerp(-0.42, -0.34, k), lerp(0.02, 0.0, k)))
        sh = shake(t, 0.0025, 26, 7)
        return loc + sh, E + Vector((0.0, -0.06, -0.04)), 0.0, (loc - E).length - 0.05

    cam_bake(cam, f0, f1, cf)
    for f in range(f0, f1 + 1):
        t = t_of(f, f0)
        d = dict(HOLD)
        d['cheekPuff'] = 1.45
        d['eyeBlinkLeft'] = d['eyeBlinkRight'] = 0.9
        main.key_expr(f, full(tremble(d, 1.36 + t, 1.6)))
        main.key_flush(f, 0.8 + 0.1 * t / D)


# ================================================================== p04 cover (hand over nose+mouth)
def build_cover():
    name = 'p04_cover'
    cam = new_camera('CAM_' + name, cams, lens=55, fstop=4.0)
    make_scene(name, [C_main, C_studio], W_studio, cam)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    tgt, ik, cr = main.hand_ik(C_main)
    cov_loc, cov_rot = main.cover_pose()
    start = E + Vector((-0.17, -0.3, -0.5))
    t_up0, t_up1 = BEAT['tutup'] - 4.08 - 0.1, BEAT['hidung'] - 4.08 + 0.05
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        k = ease_io(ramp(t, t_up0, t_up1))
        p = SB.path_points([start, start.lerp(cov_loc, 0.5) + Vector((-0.08, -0.12, 0.0)), cov_loc], k)
        tgt.location = p
        tgt.rotation_euler = cov_rot
        tgt.keyframe_insert('location', frame=f)
        tgt.keyframe_insert('rotation_euler', frame=f)
    # IK influence: 0 everywhere, ramps in here, stays on through the x-ray head shots, off afterwards
    fe = frames('p07_to_ear')[1]
    for c in (ik, cr):
        for f, v in ((0, 0.0), (f0 + int(t_up0 * FPS) - 4, 0.0), (f0 + int(t_up0 * FPS) + 2, 1.0), (fe, 1.0), (fe + 1, 0.0)):
            c.influence = v
            c.keyframe_insert('influence', frame=f)
    t_puff = BEAT['mulut'] - 4.08
    for f in range(f0, f1 + 1):
        t = t_of(f, f0)
        k = smooth(ramp(t, t_puff - 0.3, D))
        d = blend(dict(browInnerUp=0.5, eyeWideLeft=0.2, eyeWideRight=0.2), HOLD, k)
        main.key_expr(f, full(tremble(d, t, k)))
        main.key_flush(f, 0.15 + 0.5 * k)

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.42, 0.26, k), lerp(-1.35, -0.92, k), lerp(-0.2, -0.08, k)))
        return loc, E + Vector((0, 0, lerp(-0.2, -0.1, k))), 0.0, (loc - E).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== x-ray pieces (main)
def xray_scene(name, lens=40, fstop=5.6):
    cam = new_camera('CAM_' + name, cams, lens=lens, fstop=fstop)
    make_scene(name, [C_xr] + ([C_lungs] if name == 'p03_lungs' else []), W_xray, cam, bloom=0.7, threshold=0.8)
    return cam, fr(name)


def build_lungs():
    name = 'p03_lungs'
    cam, (f0, f1) = xray_scene(name, 35)
    D = (f1 - f0) / FPS
    chest = organs['chest']
    t_blast = BEAT['ledakan'] - 2.17
    for lg in organs['lungs']:
        for f in range(f0 - 1, f1 + 1):
            t = t_of(f, f0)
            s = 1.0 + 0.14 * ease_in(ramp(t, 0.0, t_blast), 2) - 0.2 * ease_out(ramp(t, t_blast, t_blast + 0.25), 2) \
                + 0.06 * ease_io(ramp(t, t_blast + 0.4, D))
            lg.scale = (s, s, s)
            pivot = chest
            lg.location = pivot - pivot * s + Vector()  # scale around world origin -> compensate
            lg.location = pivot * (1 - s)
            lg.keyframe_insert('scale', frame=f)
            lg.keyframe_insert('location', frame=f)
    tp = organs['trachea_pts']
    rnd = random.Random(3)
    starts = [t_blast + rnd.uniform(0.0, 0.75) for _ in air.obs]
    jit = [Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) for _ in air.obs]
    out_dir = Vector((0, -1, 0.15)).normalized()

    def af(i, f):
        t = t_of(f, f0)
        a = (t - starts[i]) / 0.28
        if a < 0:
            return chest + jit[i] * 0.04, 0.0
        if a < 1:
            return SB.path_points(tp, ease_in(a, 1.4)) + jit[i] * 0.004, 1.0
        b = (t - starts[i] - 0.28)
        p = tp[-1] + out_dir * b * 1.6 + jit[i] * b * 0.5
        return p, max(0.0, 1 - b * 1.8) * 1.4

    air.bake(f0, f1, af)
    for f in range(f0, f1 + 1):
        main.key_expr(f, full({}))

    def cf(t, f):
        k = ease_io(t / D)
        tgt = chest.lerp(E + Vector((0, 0, -0.12)), ease_io(ramp(t, t_blast - 0.1, t_blast + 0.6)))
        loc = tgt + Vector((lerp(0.42, 0.34, k), lerp(-0.82, -0.66, k), lerp(-0.02, 0.04, k)))
        sh = shake(t, 0.006 * max(0, 1 - abs(t - t_blast - 0.1) * 4), 30, 2)
        return loc + sh, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)


def cavity_swirl(i, t, rnd_seed=1):
    c = routes['center']
    r = random.Random(i * 7 + rnd_seed)
    d0 = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
    ax = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
    w = r.uniform(4, 9) * (1 if r.random() < 0.5 else -1)
    rad = r.uniform(0.35, 1.0) * (1 + 0.15 * math.sin(t * 9 + i))
    d = Matrix.Rotation(w * t, 3, ax) @ d0
    return c + Vector((d.x * 0.026, d.y * 0.034, d.z * 0.026)) * rad


def build_pressure():
    name = 'p05_pressure'
    cam, (f0, f1) = xray_scene(name, 45)
    D = (f1 - f0) / FPS
    air.bake(f0, f1, lambda i, f: (cavity_swirl(i, t_of(f, f0) + 5.74), 1.0))
    cav = organs['cavity']
    base = Vector(cav.scale)
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        s = 1.0 + 0.25 * ease_in(t / D) + 0.12 * math.sin(t * 22) * (t / D)
        cav.scale = base * s
        cav.keyframe_insert('scale', frame=f)
    for f in range(f0, f1 + 1):
        t = t_of(f, f0)
        d = dict(HOLD)
        d['cheekPuff'] = 1.5 + 0.2 * t / D
        main.key_expr(f, full(tremble(d, t, 1.4)))

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.32, 0.22, k), lerp(-0.62, -0.42, k), lerp(0.0, -0.02, k)))
        return loc + shake(t, 0.0015 * k, 25, 3), routes['center'], 0.0, (loc - routes['center']).length

    cam_bake(cam, f0, f1, cf)


def build_paths_piece():
    name = 'p06_paths'
    cam, (f0, f1) = xray_scene(name, 40)
    D = (f1 - f0) / FPS
    sched = dict(ear=(0.06, 0.55), eye=(0.25, 0.7), throat=(0.42, 0.88))
    for k, (a, b) in sched.items():
        cu = routes['curves'][k].data
        hd = routes['heads'][k]
        pts = routes['routes'][k]
        for f in range(f0 - 1, f1 + 1):
            t = t_of(f, f0)
            e = ease_out(ramp(t, a, b), 2)
            cu.bevel_factor_end = e
            cu.keyframe_insert('bevel_factor_end', frame=f)
            p = SB.path_points(pts, e)
            d = (SB.path_points(pts, min(1, e + 0.02)) - SB.path_points(pts, max(0, e - 0.02)))
            hd.location = p
            hd.rotation_quaternion = (d if d.length > 1e-6 else Vector((0, 0, 1))).to_track_quat('Z', 'Y')
            s = 0.0 if e <= 0.01 else 0.009
            hd.scale = (s, s, s)
            for prop in ('location', 'rotation_quaternion', 'scale'):
                hd.keyframe_insert(prop, frame=f)
        for f in (0, f0 - 2):
            cu.bevel_factor_end = 0.0
            cu.keyframe_insert('bevel_factor_end', frame=f)
            hd.scale = (0, 0, 0)
            hd.keyframe_insert('scale', frame=f)
    air.bake(f0, f1, lambda i, f: (cavity_swirl(i, t_of(f, f0) + 6.9), 1.0))
    for f in range(f0, f1 + 1):
        d = dict(HOLD)
        d['cheekPuff'] = 1.7
        main.key_expr(f, full(tremble(d, t_of(f, f0), 1.5)))

    def cf(t, f):
        k = ease_io(t / D)
        a = lerp(0.55, 0.2, k)
        d = lerp(0.62, 0.52, k)
        c = routes['center'] + Vector((0, 0.02, -0.02))
        loc = c + Vector((math.sin(a) * d, -math.cos(a) * d, 0.05))
        return loc, c, 0.0, d

    cam_bake(cam, f0, f1, cf)


def build_to_ear():
    name = 'p07_to_ear'
    cam, (f0, f1) = xray_scene(name, 40)
    D = (f1 - f0) / FPS
    pts = routes['routes']['ear']
    # keep the routes visible (full), hide eye/throat arrows fade? keep all drawn
    for k in routes['curves']:
        cu = routes['curves'][k].data
        for f in (f0 - 1, f1 + 1):
            cu.bevel_factor_end = 1.0 if k == 'ear' else 0.0
            cu.keyframe_insert('bevel_factor_end', frame=f)
        hd = routes['heads'][k]
        for f in (f0 - 1, f1 + 1):
            hd.scale = (0.009,) * 3 if k == 'ear' else (0, 0, 0)
            hd.keyframe_insert('scale', frame=f)
    rnd = random.Random(9)
    offs = [rnd.uniform(0, 1) for _ in air.obs]
    jit = [Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.003 for _ in air.obs]

    def af(i, f):
        t = t_of(f, f0)
        k = (t * 1.3 + offs[i]) % 1.0
        return SB.path_points(pts, k) + jit[i], 1.0 if t * 1.3 + offs[i] > 0.0 else 0.0

    air.bake(f0, f1, af)
    for f in range(f0, f1 + 1):
        d = dict(HOLD)
        d['cheekPuff'] = 1.7
        main.key_expr(f, full(tremble(d, t_of(f, f0), 1.6)))
    ear_p = routes['ear']

    def cf(t, f):
        k = ease_in_out = ease_io(t / D)
        a = lerp(0.2, -1.45, ease_io(ramp(t, 0.0, 0.7)))
        d = lerp(0.5, 0.2, ease_in(ramp(t, 0.5, D), 2))
        c = routes['center'].lerp(ear_p, ease_io(ramp(t, 0.1, D)))
        loc = c + Vector((math.sin(a) * d, -math.cos(a) * d, 0.03))
        return loc, c, 0.0, d

    cam_bake(cam, f0, f1, cf)


# ================================================================== p08 eardrum
def build_eardrum():
    name = 'p08_eardrum'
    cam = new_camera('CAM_' + name, cams, lens=35, fstop=5.6)
    make_scene(name, [ear['coll']], ear['world'], cam, bloom=0.5, threshold=1.2, mb=0.15)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    t_pop = BEAT['robek1'] - 9.38
    O, dc = ear['origin'], ear['drum_c']
    for p in ear['petals']:
        ax = Vector(p['hinge_axis'])
        p.rotation_mode = 'QUATERNION'
        rnd = random.Random(hash(p.name) % 100)
        for f in range(f0 - 1, f1 + 1):
            t = t_of(f, f0)
            # pressure: the membrane bulges towards the camera (cone flips), trembling; then tears open
            bulge = ease_in(ramp(t, 0.0, t_pop), 2) * (1 + 0.12 * math.sin(t * 18))
            sy = 1.0 - 3.2 * bulge if t < t_pop else -2.2
            open_ = 1.05 * ease_out(ramp(t, t_pop, t_pop + 0.18), 3) + 0.08 * math.sin(t * 12) * ramp(t, t_pop + 0.1, D)
            ang = -open_ * (1.0 + 0.15 * rnd.random())
            p.rotation_quaternion = Quaternion(ax, ang)
            p.scale = (1.0, sy, 1.0)
            p.keyframe_insert('rotation_quaternion', frame=f)
            p.keyframe_insert('scale', frame=f)
    fp = f0 + int(t_pop * FPS)
    ear['burst'].burst(fp, dc + Vector((0, -0.05, 0)), (0, -1, 0), length=16, speed=0.9, seed=2)
    lamp = bpy.data.objects['otoscope']
    for f, v in ((f0 - 1, 40), (fp - 1, 40), (fp + 1, 400), (fp + 6, 60), (f1, 50)):
        lamp.data.energy = v
        lamp.data.keyframe_insert('energy', frame=f)

    def cf(t, f):
        y = lerp(1.0, 2.25, ease_io(ramp(t, 0.0, t_pop))) + 0.2 * ease_out(ramp(t, t_pop, D), 2)
        loc = O + Vector((0.02, y, 0.02))
        sh = shake(t, 0.03 * max(0, 1 - (t - t_pop) * 3) if t > t_pop else 0.004, 30, 9)
        return loc + sh, dc, 0.0, (dc - loc).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p09 eye bleeding
def build_eye_piece():
    name = 'p09_eye'
    cam = new_camera('CAM_' + name, cams, lens=50, fstop=2.8)
    make_scene(name, [eye['coll']], eye['world'], cam, bloom=0.4, threshold=1.5)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    t_v = BEAT['pembuluh'] - 10.58
    t_pop = BEAT['pecah'] - 10.58
    P = Vector((0, -1.06, 0))
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        key_socket(eye['red'], f, ease_io(ramp(t, t_v - 0.2, t_pop)))
        key_socket(eye['blot'], f, 0.15 * ease_in(ramp(t, t_v, t_pop)) + 0.75 * ease_out(ramp(t, t_pop, t_pop + 0.3), 3))
        key_socket(eye['pupil'].outputs[0], f, 0.2)

    def cf(t, f):
        k = ease_io(t / D)
        loc = Vector((lerp(1.6, 1.15, k), lerp(-5.2, -3.6, k), lerp(0.7, 0.35, k)))
        tgt = Vector((0.25, -1.0, 0.0))
        sh = shake(t, 0.05 * max(0, 1 - (t - t_pop) * 4), 30, 5) if t > t_pop else Vector()
        return loc + sh, tgt, 0.0, (loc - P).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p10 dramatic
def build_dramatic():
    name = 'p10_dramatic'
    cam = new_camera('CAM_' + name, cams, lens=70, fstop=2.8)
    make_scene(name, [C_main, C_dark], W_dark, cam, bloom=0.3)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    for f in range(f0, f1 + 1):
        t = t_of(f, f0)
        k = smooth(t / D)
        main.key_expr(f, full(dict(browInnerUp=0.75, eyeWideLeft=0.35 * k, eyeWideRight=0.35 * k, mouthFrownLeft=0.3,
                                   mouthFrownRight=0.3, mouthClose=0.1)))
        main.key_flush(f, 0.08)

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.1, 0.04, k), lerp(-0.85, -0.5, k), lerp(0.0, 0.01, k)))
        return loc, E + Vector((0, 0, -0.02)), 0.0, (loc - E).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p11 case file
def build_case_piece():
    name = 'p11_casefile'
    cam = new_camera('CAM_' + name, cams, lens=35, fstop=4.0)
    make_scene(name, [case['coll']], case['world'], cam, bloom=0.3)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    O = case['origin']
    st = case['stamp']
    base = st.location.copy()
    t_st = BEAT['beneran'] - 14.0 + 0.05
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        a = ramp(t, t_st - 0.12, t_st)
        st.location = base + Vector((0, 0, 0.12 * (1 - a)))
        s = lerp(1.15, 1.0, ease_in(a, 2)) if a < 1 else 1.0
        st.scale = (s, s, s)
        st.keyframe_insert('location', frame=f)
        st.keyframe_insert('scale', frame=f)

    def cf(t, f):
        k = ease_io(t / D)
        loc = O + Vector((lerp(0.04, 0.0, k), lerp(-0.2, -0.12, k), lerp(0.36, 0.27, k)))
        sh = shake(t, 0.004 * max(0, 1 - (t - t_st) * 5), 30, 3) if t > t_st else Vector()
        tgt = O + Vector((0.0, -0.01, 0.0))
        return loc + sh, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p12 UK man
def build_uk_piece():
    name = 'p12_ukman'
    cam = new_camera('CAM_' + name, cams, lens=55, fstop=3.2)
    make_scene(name, [C_ukA, C_ukset, uk['coll']], W_studio, cam)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    Eu = ukA.eyes
    tgt, ik, cr = ukA.hand_ik(C_ukA)
    cov_loc, cov_rot = ukA.cover_pose(-0.108)
    t_h0, t_h1 = BEAT['nahan2'] - 15.64 - 0.2, BEAT['bersin2'] - 15.64
    start = Eu + Vector((-0.17, -0.3, -0.5))
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        k = ease_io(ramp(t, t_h0, t_h1))
        tgt.location = SB.path_points([start, start.lerp(cov_loc, 0.5) + Vector((-0.08, -0.12, 0.0)), cov_loc], k)
        tgt.rotation_euler = cov_rot
        tgt.keyframe_insert('location', frame=f)
        tgt.keyframe_insert('rotation_euler', frame=f)
    for c in (ik, cr):
        for f, v in ((0, 0.0), (f0 + int(t_h0 * FPS) - 4, 0.0), (f0 + int(t_h0 * FPS) + 2, 1.0), (f1 - 1, 1.0), (f1, 0.0)):
            c.influence = v
            c.keyframe_insert('influence', frame=f)
    for f in range(f0, f1 + 1):
        t = t_of(f, f0)
        k = smooth(ramp(t, t_h0, t_h1 + 0.3))
        ukA.key_expr(f, full(tremble(blend(dict(browInnerUp=0.3), HOLD, k), t, k)))
        ukA.key_flush(f, 0.6 * k)

    def cf(t, f):
        k = ease_io(t / D)
        loc = Eu + Vector((lerp(0.55, 0.22, k), lerp(-2.0, -0.85, k), lerp(-0.25, -0.05, k)))
        return loc, Eu + Vector((lerp(0.15, 0.0, k), 0, lerp(-0.25, -0.06, k))), 0.0, (loc - Eu).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p13 throat x-ray
def build_throat_piece():
    name = 'p13_throat'
    cam = new_camera('CAM_' + name, cams, lens=45, fstop=8.0)
    make_scene(name, [C_ukX], W_xray, cam, bloom=0.8, threshold=0.8)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    t_r = BEAT['robek2'] - 17.40
    cu = throat['tear'].data
    gl = throat['glow']
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        e = ease_out(ramp(t, t_r - 0.05, t_r + 0.12), 2)
        cu.bevel_factor_end = e
        cu.keyframe_insert('bevel_factor_end', frame=f)
        s = 0.0 if t < t_r - 0.05 else 0.008 + 0.016 * ease_out(ramp(t, t_r, t_r + 0.1)) * (1 - 0.4 * ramp(t, t_r + 0.15, D))
        gl.scale = (s, s * 1.4, s * 1.4)
        gl.keyframe_insert('scale', frame=f)
    for f in (0, f0 - 2):
        cu.bevel_factor_end = 0
        cu.keyframe_insert('bevel_factor_end', frame=f)
    for f in range(f0, f1 + 1):
        ukA.key_expr(f, full(tremble(HOLD, t_of(f, f0), 1.5)))
    mid = throat['mid']

    def cf(t, f):
        k = ease_io(t / D)
        loc = mid + Vector((lerp(-0.75, -0.55, k), lerp(-0.25, -0.12, k), lerp(0.04, 0.02, k)))
        sh = shake(t, 0.012 * max(0, 1 - (t - t_r) * 4), 30, 4) if t > t_r else Vector()
        return loc + sh, mid + Vector((0, 0.02, 0.02)), 0.0, (loc - mid).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p14 / p15 hospital
def build_hospital_pieces():
    Eb = ukB.eyes
    name = 'p14_mute'
    cam = new_camera('CAM_' + name, cams, lens=55, fstop=2.8)
    make_scene(name, [C_ukB, hosp['coll']], hosp['world'], cam, bloom=0.3)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    for f in range(f0, f1 + 1):
        t = t_of(f, f0)
        jaw = 0.18 * max(0.0, math.sin(t * 9)) * ramp(t, 0.1, D)
        ukB.key_expr(f, full(dict(browInnerUp=0.8, jawOpen=jaw, mouthFrownLeft=0.4, mouthFrownRight=0.4,
                                  eyeLookUpLeft=0.2, eyeLookUpRight=0.2)))
        ukB.key_flush(f, 0.12)

    def cf(t, f):
        k = ease_io(t / D)
        loc = Eb + Vector((lerp(0.35, 0.25, k), lerp(-0.45, -0.33, k), lerp(0.55, 0.42, k)))
        return loc, Eb + Vector((0, -0.02, -0.03)), 0.0, (loc - Eb).length

    cam_bake(cam, f0, f1, cf)
    name = 'p15_hospital'
    cam = new_camera('CAM_' + name, cams, lens=28, fstop=5.6)
    make_scene(name, [C_ukB, hosp['coll']], hosp['world'], cam, bloom=0.3)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    for f in range(f0, f1 + 1):
        ukB.key_expr(f, full(dict(browInnerUp=0.6, mouthFrownLeft=0.3, mouthFrownRight=0.3)))
    O = hosp['origin']

    def cf(t, f):
        k = ease_io(t / D)
        loc = O + Vector((lerp(1.7, 1.45, k), lerp(-1.6, -1.2, k), lerp(2.05, 1.9, k)))
        tgt = O + Vector((0.0, 0.35, 0.8))
        return loc, tgt, 0.0, (loc - (O + Vector((0, 0.5, 0.7)))).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p16 jarang
def build_jarang():
    name = 'p16_jarang'
    cam = new_camera('CAM_' + name, cams, lens=50, fstop=4.0)
    make_scene(name, [C_main, C_studio], W_studio, cam)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    for f in range(f0, f1 + 1):
        t = t_of(f, f0)
        k = smooth(t / D)
        main.key_expr(f, full(dict(mouthSmileLeft=0.35 * k, mouthSmileRight=0.3 * k, browInnerUp=0.35,
                                   browOuterUpLeft=0.3 * k)))
        main.key_flush(f, 0.0)

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(-0.3, -0.2, k), lerp(-1.55, -1.4, k), lerp(-0.22, -0.18, k)))
        return loc, E + Vector((0, 0, -0.2)), 0.0, (loc - E).length

    cam_bake(cam, f0, f1, cf)


# ------------------------------------------------------------------ build
build_loop()
build_cover()
build_lungs()
build_pressure()
build_paths_piece()
build_to_ear()
build_eardrum()
build_eye_piece()
build_dramatic()
build_case_piece()
build_uk_piece()
build_throat_piece()
build_hospital_pieces()
build_jarang()
linearize_all()
out = ROOT / 'project.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False)
print('SAVED', out, [s.name for s in bpy.data.scenes])
