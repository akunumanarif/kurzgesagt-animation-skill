"""Build every set and one Blender scene per edit piece, bake all animation, save project.blend.
Run: blender -b --factory-startup -P scripts/01_build_scene.py
"""
import sys, os, math, random
from pathlib import Path

LIB = Path(__file__).resolve().parent / 'lib'
sys.path.insert(0, str(LIB))
import bpy
from mathutils import Vector, Matrix, Euler
from bu import *
import sets as S1
import sets2 as S2
from timeline import PIECES, N, T, FPS, BEAT, IGNITE_U, frames, ROOT

bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

# ------------------------------------------------------------------ clean file
for sc in list(bpy.data.scenes)[1:]:
    bpy.data.scenes.remove(sc)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
base_scene = bpy.data.scenes[0]
base_scene.name = 'LIBRARY'
LIBC = base_scene.collection

# ------------------------------------------------------------------ sets
core = S1.build_core(LIBC)
core_sparks_c = new_coll('X_core_sparks', LIBC)
core_sparks = S2.Sparks(core_sparks_c, 16, 'csp', 0.014)
ignite_sparks = S2.Sparks(core_sparks_c, 18, 'isp', 0.010)
pre_glow = mesh_obj('pre_glow', uv_sphere_mesh('photon_mesh', 32, 16, 1.0), core_sparks_c,
                    S2.rim_glow_mat('M_preglow', hexc('#fff1c0'), 3.0, 0.6, 1.5), scale=0.0)
thermo = S2.build_thermo(LIBC)
atoms = S2.build_atoms(LIBC)
tangle = S2.build_tangle(LIBC)
cut = S2.build_cutaway(LIBC)
fire = S2.build_fire(LIBC)
pyr = S2.build_pyramid(LIBC)
surf = S2.build_surface(LIBC)
space = S2.build_space(LIBC)
earth = S2.build_earth(LIBC)
pers = S2.build_person_set(LIBC)
eye = S2.build_eye(LIBC)
# replace pupil flash material with plain emission
eye['flash'].data = eye['flash'].data.copy()
eye['flash'].data.materials.clear()
eye['flash'].data.materials.append(mat_emission('M_pupil_flash2', S1.PHOTON_GLOW, 25.0))

core_world = world_color('W_core', hexc('#1a0500'))
cams_c = new_coll('CAMERAS', LIBC)
# hide library scene content from LIBRARY renders (not rendered anyway)

PH_STR = S1.photon_strength_socket()
PH_STR.default_value = 40.0
PH_STR.keyframe_insert('default_value', frame=0)


def fr(name):
    return frames(name)


def t_of(f, f0):
    return (f - f0) / FPS


def make_scene(name, colls, world, cam, bloom=0.7, threshold=1.0, mb=0.5, samples=24, exposure=0.0,
               streaks=False):
    sc = bpy.data.scenes.new(name)
    setup_scene(sc, samples, motion_blur=mb > 0, mb_shutter=max(mb, 0.01))
    for c in colls:
        sc.collection.children.link(c)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.world = world
    sc.view_settings.exposure = exposure
    compositor(sc, bloom=bloom, threshold=threshold, streaks=streaks)
    f0, f1 = fr(name)
    sc.frame_start, sc.frame_end = f0, f1 - 1
    return sc


def cam_bake(cam, f0, f1, fn, margin=1):
    """fn(t, f) -> (loc, target, roll, focus)"""
    for f in range(f0, f1 + margin):
        loc, tgt, roll, foc = fn(t_of(f, f0), f)
        key_cam(cam, f, loc, tgt, roll, foc)


# ================================================================== core loop (P1 + P17)
U0, U1 = -(T - 26.40), 1.80


def loop_u(f):
    """continuous loop time: P1 frames -> [0, 1.8), P17 frames -> [-(T-26.4), 0)"""
    u = f / FPS
    return u - T if u > T / 2 else u


def core_photon_pos(u):
    return Vector((0.03 * math.sin(2.1 * u), 0.02 * math.cos(1.7 * u), 0.03 * math.sin(1.3 * u + 1)))


def core_size(u):
    if u < IGNITE_U:
        return 0.0
    k = (u - IGNITE_U) * FPS
    return ease_out_back(k / 9.0, 2.2)


def core_cam(u):
    k = smooth((u - U0) / (U1 - U0))
    d = lerp(3.2, 0.95, k)
    a = 0.55 + 0.22 * u
    tgt = core_photon_pos(u) * 0.5
    loc = tgt + Vector((math.sin(a) * d, -math.cos(a) * d, 0.18 * d + 0.05))
    return loc, tgt, 0.04 * math.sin(u * 0.9), d


def build_core_loop():
    for name in ('p01_core_hook', 'p17_core_tail'):
        cam = new_camera('CAM_' + name, cams_c, lens=38, fstop=1.6)
        sc = make_scene(name, [core['coll'], core_sparks_c], core_world, cam, bloom=0.75, threshold=1.0)
        f0, f1 = fr(name)
        cam_bake(cam, f0, f1, lambda t, f: core_cam(loop_u(f)))
        core['photon'].bake(f0, f1, lambda f: core_photon_pos(loop_u(f)), size=lambda f: core_size(loop_u(f)),
                            trail_len=0.5)
        S1.bake_motes(core['motes'], f0, f1)
    # ignition: emission 0 -> 80 -> 40 in 8 frames, spark burst, pre-glow gathering
    fi = int(round((IGNITE_U + T) * FPS))
    for f, v in ((fi - 1, 40.0), (fi, 0.0), (fi + 3, 80.0), (fi + 8, 40.0)):
        key_socket(PH_STR, f, v)
    ignite_sparks.burst(fi, core_photon_pos(IGNITE_U), (0, 0, 1), length=14, speed=0.45, seed=9)
    f0, _ = fr('p17_core_tail')
    for f in range(f0 - 1, fi + 6):
        u = loop_u(f)
        k = ramp(u, U0 + 0.2, IGNITE_U)
        s = 0.0 if f >= fi + 3 else (0.05 + 0.12 * ease_in(k, 2)) * (1 + 0.25 * math.sin(f * 1.7)) * (k > 0)
        key_scale(pre_glow, f, s)
    key_scale(pre_glow, 0, 0.0)
    key_scale(pre_glow, fi + 6, 0.0)


# ================================================================== P2 / P15 eye
EYE_PUPIL = Vector((0, -1.06, 0))


def build_eye_hook():
    name = 'p02_eye_hook'
    cam = new_camera('CAM_' + name, cams_c, lens=50, fstop=2.0)
    sc = make_scene(name, [eye['coll']], eye['world'], cam, bloom=0.6, threshold=1.2)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS

    def cf(t, f):
        k = ease_out(t / D, 2)
        loc = Vector((0.35, -6.0, 0.4)).lerp(Vector((0.12, -4.0, 0.12)), k)
        return loc, EYE_PUPIL + Vector((0, 0, 0.02)), 0.0, (loc - EYE_PUPIL).length

    cam_bake(cam, f0, f1, cf)
    t_hit = BEAT['mata'] + 0.42 - 1.80

    def pp(f):
        t = t_of(f, f0)
        k = ease_in(ramp(t, 0.0, t_hit), 2)
        start = Vector((0.9, -4.2, 0.9))
        return start.lerp(EYE_PUPIL + Vector((0, 0.05, 0)), k)

    eye['photon'].bake(f0, f1, pp, size=lambda f: 1.0 if t_of(f, f0) < t_hit else max(0, 1 - (t_of(f, f0) - t_hit) * 8),
                       trail_len=1.4)
    fh = f0 + int(t_hit * FPS)
    for f, s in ((f0 - 1, 0.0), (fh, 0.0), (fh + 2, 0.22), (fh + 8, 0.0)):
        key_scale(eye['flash'], f, s)
    for f, v in ((f0 - 1, 0.19), (f1, 0.19)):
        key_socket(eye['pupil'].outputs[0], f, v)


def build_eye_end():
    name = 'p15_eye_end'
    cam = new_camera('CAM_' + name, cams_c, lens=50, fstop=2.0)
    sc = make_scene(name, [eye['coll']], eye['world'], cam, bloom=0.6, threshold=1.2)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    t_hit = BEAT['sini'] + 0.10 - 22.95
    t_dive = t_hit + 0.12

    def cf(t, f):
        if t < t_dive:
            k = ease_io(t / t_dive)
            loc = Vector((-1.2, -5.0, 0.9)).lerp(Vector((-0.25, -3.0, 0.25)), k)
        else:
            k = ease_in(ramp(t, t_dive, D), 3)
            loc = Vector((-0.25, -3.0, 0.25)).lerp(EYE_PUPIL + Vector((0, -0.02, 0)), k)
        sh = shake(t, 0.03 * max(0, 1 - abs(t - t_hit) * 5), 30, 3) if t > t_hit else Vector()
        return loc + sh, EYE_PUPIL, 0.0, (loc - EYE_PUPIL).length

    cam_bake(cam, f0, f1, cf)

    def pp(f):
        t = t_of(f, f0)
        k = ease_in(ramp(t, 0.15, t_hit), 2.2)
        return Vector((1.6, -4.0, 1.4)).lerp(EYE_PUPIL + Vector((0, 0.05, 0)), k)

    eye['photon'].bake(f0, f1, pp, size=lambda f: 1.0 if t_of(f, f0) < t_hit else max(0, 1 - (t_of(f, f0) - t_hit) * 10),
                       trail_len=1.6)
    fh = f0 + int(t_hit * FPS)
    for f, s in ((f0 - 1, 0.0), (fh, 0.0), (fh + 2, 0.3), (fh + 9, 0.0)):
        key_scale(eye['flash'], f, s)
    # pupil: constricts at the hit, then dilates as we dive in (fills frame black)
    for f, v in ((f0 - 1, 0.21), (fh, 0.21), (fh + 4, 0.15), (fh + 6, 0.18), (f1, 0.42)):
        key_socket(eye['pupil'].outputs[0], f, v)


# ================================================================== P3 / P10 / P16 cutaway
def build_cutaway_pieces():
    # P3: born in the core -> pull back to reveal the cross-section
    name = 'p03_cutaway'
    cam = new_camera('CAM_' + name, cams_c, lens=35, fstop=5.6)
    make_scene(name, [cut['coll']], cut['world'], cam, bloom=0.8, threshold=1.0)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    php = Vector((0.06, -0.06, 0.06))

    def cf(t, f):
        k = ease_out_expo(t / D * 1.05)
        d = lerp(0.3, 4.2, k)
        a = lerp(-0.25, 0.35, ease_io(t / D))
        dirv = Vector((math.cos(a) * 0.75, -0.75, 0.62)).normalized()
        tgt = php.lerp(Vector((0, 0, 0.05)), k)
        return tgt + dirv * d, tgt, 0.0, d

    cam_bake(cam, f0, f1, cf)
    cut['photon'].bake(f0, f1, lambda f: php + Vector((0.01 * math.sin(f * 0.9), 0.0, 0.01 * math.cos(f * 1.3))),
                       trail_len=0.4)

    # P10: photon climbing through the convective zone, camera riding along the cut face
    name = 'p10_surface'
    cam = new_camera('CAM_' + name, cams_c, lens=35, fstop=2.8)
    make_scene(name, [cut['coll']], cut['world'], cam, bloom=0.8, threshold=1.0)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    dirv = Vector((1, 0, 1)).normalized()
    side = Vector((-1, 0, 1)).normalized()

    def ppos(f):
        t = t_of(f, f0)
        k = ease_in(t / D, 1.6)
        r = lerp(0.62, 0.995, k)
        wob = 0.025 * math.sin(t * 13) * (1 - k)
        return dirv * r + side * wob + Vector((0, -0.012, 0))

    cut['photon'].bake(f0, f1, ppos, trail_len=0.9)

    def cf(t, f):
        p = ppos(f)
        k = t / D
        back = dirv * lerp(-0.22, -0.3, k)
        loc = p + back + Vector((0, -0.34, 0)) + side * 0.05
        return loc, p + dirv * 0.06, 0.15, (loc - p).length

    cam_bake(cam, f0, f1, cf)

    # P16: from black, the Sun rushes in, dive into the core
    name = 'p16_sun_return'
    cam = new_camera('CAM_' + name, cams_c, lens=35, fstop=8.0)
    make_scene(name, [cut['coll']], cut['world'], cam, bloom=0.8, threshold=1.0, mb=0.15)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    ddir = Vector((0.85, -1.0, 0.75)).normalized()

    def cf(t, f):
        k = t / D
        dist = 60 * (0.5 / 60) ** ease_io(k)   # exponential dolly 60 -> 0.5
        tgt = Vector((0, 0, 0))
        roll = lerp(0.5, 0.0, ease_out(k))
        return tgt + ddir * dist, tgt, roll, dist

    cam_bake(cam, f0, f1, cf)
    # the core photon is not born yet in P16 (hide)
    cut['photon'].bake(f0, f1, lambda f: Vector((0.06, -0.06, 0.06)), size=lambda f: 0.0)


# ================================================================== P4 thermometer
def build_thermo_piece():
    name = 'p04_thermo'
    cam = new_camera('CAM_' + name, cams_c, lens=40, fstop=2.0)
    make_scene(name, [core['coll'], thermo['coll'], core_sparks_c], core_world, cam, bloom=0.75)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    rig, liq = thermo['rig'], thermo['liq']
    rig.location = (0, 0, -0.4)
    t_top = BEAT['juta'] + 0.95 - 4.30
    core['photon'].bake(f0, f1, lambda f: Vector((0, 0, 0)), size=lambda f: 0.0)
    S1.bake_motes(core['motes'], f0, f1)
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        k = ease_out_back(ramp(t, 0.05, t_top), 1.3)
        h = lerp(0.12, 1.62, k)
        liq.scale = (1, 1, h)
        liq.keyframe_insert('scale', frame=f)
        sh = shake(t, 0.012 * (t > t_top) * max(0, 1 - (t - t_top) * 2.5), 40, 5)
        rig.location = Vector((0, 0, -0.4)) + sh
        rig.rotation_euler = (0, 0, 0.35 + 0.25 * t)
        rig.keyframe_insert('location', frame=f)
        rig.keyframe_insert('rotation_euler', frame=f)

    def cf(t, f):
        k = ease_io(t / D)
        h = lerp(-0.1, 1.05, ease_out(ramp(t, 0.0, t_top + 0.2), 2))
        loc = Vector((lerp(0.7, 0.45, k), lerp(-3.2, -2.6, k), h * 0.7 + 0.15))
        return loc, Vector((0, 0, h * 0.75)), 0.0, (loc - Vector((0, 0, h))).length

    cam_bake(cam, f0, f1, cf)
    core_sparks.burst(f0 + int(t_top * FPS), Vector((0, 0, -0.4 + 1.37)), (0, 0, 1), length=12, speed=0.5, seed=4)


# ================================================================== P5 bounce / P9 inside
def bounce_path(t_hits, start, seed=1, avoid=()):
    """choose atoms along a zig-zag; returns [(t, pos, atom, normal)]"""
    rnd = random.Random(seed)
    al = [a for a in atoms['atoms'] if a not in avoid]
    cur = Vector(start)
    out = []
    used = []
    last_dir = Vector((1, 0.2, 0.1)).normalized()
    for th in t_hits:
        cands = []
        for a in al:
            if a in used[-3:]:
                continue
            v = a.location - cur
            d = v.length
            if 0.45 < d < 1.25:
                turn = v.normalized().dot(last_dir)
                cands.append((abs(turn - 0.1) + rnd.random() * 0.6 + abs(a.location.length - 1.0) * 0.4, a))
        cands.sort(key=lambda x: x[0])
        a = cands[0][1] if cands else rnd.choice(al)
        n = (cur - a.location).normalized()
        hit = a.location + n * a['r']
        last_dir = (hit - cur).normalized()
        # reflect
        last_dir = last_dir - 2 * last_dir.dot(n) * n
        out.append((th, hit, a, n))
        used.append(a)
        cur = hit
    return out


def piecewise(path, t, start_t, start_p, end_v=None):
    pts = [(start_t, Vector(start_p))] + [(th, p) for th, p, *_ in path]
    if t <= pts[0][0]:
        return pts[0][1]
    for (ta, pa), (tb, pb) in zip(pts, pts[1:]):
        if t <= tb:
            return pa.lerp(pb, (t - ta) / (tb - ta))
    if end_v is not None:
        return pts[-1][1] + end_v * (t - pts[-1][0])
    return pts[-1][1]


def build_bounce():
    name = 'p05_bounce'
    cam = new_camera('CAM_' + name, cams_c, lens=32, fstop=4.0)
    make_scene(name, [core['coll'], atoms['coll'], core_sparks_c], core_world, cam, bloom=0.75)
    f0, f1 = fr(name)
    tb = 5.728
    hits_g = [5.98, BEAT['terjebak'] + 0.05, 6.62, BEAT['ditabrak'] + 0.05, 7.22, BEAT['dipantulkan'] + 0.05, 7.98,
              BEAT['diserap'] + 0.06]
    hits = [h - tb for h in hits_g]
    start = Vector((-0.25, -0.1, 0.05))
    path = bounce_path(hits, start, seed=2)
    absorb_atom = path[-1][2]
    t_abs = hits[-1]
    t_emit = t_abs + 0.32
    emit_dir = Vector((0.4, 0.2, 0.9)).normalized()

    def ppos(f):
        t = t_of(f, f0)
        if t <= t_abs:
            return piecewise(path, t, -0.3, start + (start - path[0][1]).normalized() * 0.25)
        if t <= t_emit:
            k = ramp(t, t_abs, t_abs + 0.08)
            return path[-1][1].lerp(absorb_atom.location, k)
        return absorb_atom.location + emit_dir * (absorb_atom['r'] + (t - t_emit) * 2.2)

    def psize(f):
        t = t_of(f, f0)
        if t_abs < t < t_emit:
            return max(0.0, 1 - (t - t_abs) / 0.07)
        if t >= t_emit:
            return ease_out_back(ramp(t, t_emit, t_emit + 0.12), 2)
        return 1.0

    core['photon'].bake(f0, f1, ppos, size=psize, trail_len=0.7)
    S1.bake_motes(core['motes'], f0, f1)
    # impacts: sparks + atom squash + nucleus flash
    for i, (th, hp, a, n) in enumerate(path):
        fh = f0 + int(round(th * FPS))
        core_sparks.burst(fh, hp, n, length=9, speed=0.22, seed=i + 10)
        r = a['r']
        for df, s in ((-2, 1.0), (0, 1.0), (2, 1.18 if i != len(path) - 1 else 1.35), (6, 1.0)):
            key_scale(a, fh + df, r * s)
        nu = a.children[0]
        for df, s in ((-2, 0.22), (0, 0.22), (2, 0.6), (8, 0.22)):
            key_scale(nu, fh + df, s)
    fa, fe = f0 + int(t_abs * FPS), f0 + int(t_emit * FPS)
    nu = absorb_atom.children[0]
    for f, s in ((fa, 0.22), (fa + 3, 0.75), (fe - 2, 0.9), (fe + 1, 0.3), (fe + 6, 0.22)):
        key_scale(nu, f, s)
    for f, s in ((fa + 3, absorb_atom['r'] * 1.3), (fe - 1, absorb_atom['r'] * 1.45), (fe + 3, absorb_atom['r'] * 0.95),
                 (fe + 8, absorb_atom['r'])):
        key_scale(absorb_atom, f, s)

    # camera: smoothed follow + impact shake
    def smooth_p(f, w=7):
        acc = Vector()
        tot = 0
        for k in range(-w, w + 1):
            wt = 1 - abs(k) / (w + 1)
            acc += ppos(f + k) * wt
            tot += wt
        return acc / tot

    def cf(t, f):
        tgt = smooth_p(f)
        a = 0.3 + 0.35 * t
        d = 1.05 + 0.08 * math.sin(t * 2)
        loc = tgt + Vector((math.sin(a) * d, -math.cos(a) * d, 0.25 * d))
        sh = Vector()
        for th, *_ in path:
            if 0 <= t - th < 0.25:
                sh += shake(t, 0.035 * (1 - (t - th) / 0.25), 35, int(th * 100))
        return loc + sh, tgt + sh * 0.5, 0.05 * math.sin(t * 1.3), (loc - ppos(f)).length

    cam_bake(cam, f0, f1, cf)
    return path


def build_inside():
    name = 'p09_inside'
    cam = new_camera('CAM_' + name, cams_c, lens=32, fstop=4.0)
    make_scene(name, [core['coll'], atoms['coll'], core_sparks_c], core_world, cam, bloom=0.75)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    start = Vector((0.9, 0.6, -0.8))
    hits = [0.22, 0.5, 0.78, 1.05]
    path = bounce_path(hits, start, seed=7)

    def ppos(f):
        return piecewise(path, t_of(f, f0), -0.1, start)

    core['photon'].bake(f0, f1, ppos, trail_len=0.7)
    S1.bake_motes(core['motes'], f0, f1)
    for i, (th, hp, a, n) in enumerate(path):
        fh = f0 + int(round(th * FPS))
        if fh < f1:
            core_sparks.burst(fh, hp, n, length=8, speed=0.2, seed=i + 50)

    def cf(t, f):
        tgt = (ppos(f - 4) + ppos(f + 4)) * 0.5
        a = 2.4 + 0.25 * t
        d = 1.25 - 0.15 * t
        loc = tgt + Vector((math.sin(a) * d, -math.cos(a) * d, -0.2))
        return loc, tgt, -0.08, (loc - ppos(f)).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== P6 tangle
def build_tangle_piece():
    name = 'p06_tangle'
    cam = new_camera('CAM_' + name, cams_c, lens=35, fstop=4.0)
    make_scene(name, [core['coll'], tangle['coll']], core_world, cam, bloom=0.9, threshold=0.9)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    cu = tangle['tangle'].data
    cu.bevel_factor_mapping_end = 'SPLINE'
    TS = 0.6
    tangle['tangle'].scale = (TS,) * 3
    cu.bevel_depth = 0.004
    pts = [p * TS for p in tangle['pts']]
    n = len(pts)
    a0, a1 = 0.04, 1.0

    def frac(f):
        return lerp(a0, a1, ease_in(t_of(f, f0) / D, 1.7))

    def ppos(f):
        x = frac(f) * (n - 1)
        i = int(min(n - 2, x))
        return pts[i].lerp(pts[i + 1], x - i)

    for f in range(f0 - 1, f1 + 1):
        cu.bevel_factor_end = frac(f)
        cu.keyframe_insert('bevel_factor_end', frame=f)
    core['photon'].bake(f0, f1, ppos, trail_len=0.5)
    S1.bake_motes(core['motes'], f0, f1)
    # dim the plasma so the glowing thread reads
    dome_em = core['dome'].active_material.node_tree.nodes[core['dome'].active_material['em']].inputs['Strength']
    for f, v in ((f0 - 1, 0.75), (f0, 0.75), (f0 + 10, 0.32), (f1, 0.32), (f1 + 1, 0.75)):
        key_socket(dome_em, f, v)

    def cf(t, f):
        k = ease_out(t / D, 2.5)
        p = ppos(f)
        tgt = p.lerp(Vector((0, 0, 0)), ease_io(t / D))
        d = lerp(0.9, 4.3, k)
        a = 0.4 + 0.6 * t
        loc = tgt + Vector((math.sin(a) * d, -math.cos(a) * d, 0.3 * d))
        return loc, tgt, 0.0, max(0.3, (loc - tgt).length)

    cam_bake(cam, f0, f1, cf)


# ================================================================== P7 campfire
def build_fire_piece():
    name = 'p07_campfire'
    cam = new_camera('CAM_' + name, cams_c, lens=35, fstop=2.2)
    make_scene(name, [fire['coll']], fire['world'], cam, bloom=0.8, threshold=1.0, exposure=0.0)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    rnd = random.Random(3)
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        for i, fl in enumerate(fire['flames']):
            s = 1.0 + 0.18 * math.sin(t * 17 + i * 2.1) + 0.1 * math.sin(t * 29 + i)
            fl.scale = (0.9 + 0.1 * math.sin(t * 11 + i), 0.9 + 0.1 * math.cos(t * 13 + i), s)
            fl.rotation_euler = (0.12 * math.sin(t * 7 + i), 0.12 * math.cos(t * 9 + i * 1.3), t * 2 + i)
            fl.keyframe_insert('scale', frame=f)
            fl.keyframe_insert('rotation_euler', frame=f)
        fire['light'].data.energy = 230 + 60 * math.sin(t * 23) + 40 * math.sin(t * 37 + 1)
        fire['light'].data.keyframe_insert('energy', frame=f)
    for i, fe in enumerate(range(f0, f1, 7)):
        fire['embers'].burst(fe, Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 0.5)), (0, 0, 1),
                             length=14, speed=1.2, seed=i)
    head = fire['person']['head_pos']

    def cf(t, f):
        k = ease_io(t / D)
        a = lerp(-2.55, -2.25, k)
        d = lerp(2.3, 1.75, k)
        tgt = Vector((-0.45, 0.0, 0.55))
        loc = tgt + Vector((math.cos(a) * d, math.sin(a) * d, lerp(0.35, 0.5, k)))
        return loc, tgt, 0.0, (loc - head).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== P8 pyramids
def build_pyramid_piece():
    name = 'p08_pyramid'
    cam = new_camera('CAM_' + name, cams_c, lens=30, fstop=11)
    make_scene(name, [pyr['coll']], pyr['world'], cam, bloom=0.4, threshold=1.5)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    for f in range(f0 - 1, f1 + 1):
        k = t_of(f, f0) / D
        elev = lerp(math.radians(55), math.radians(2), ease_io(k))
        az = lerp(math.radians(-60), math.radians(40), k)
        pyr['sun'].rotation_euler = Euler((math.pi / 2 - elev, 0, az), 'XYZ')
        pyr['sun'].keyframe_insert('rotation_euler', frame=f)
        col = Vector(hexc('#fff0d8')[:3]).lerp(Vector(hexc('#ff7a2a')[:3]), ease_in(k, 2))
        pyr['sun'].data.color = col
        pyr['sun'].data.energy = lerp(5.0, 2.5, k)
        pyr['sun'].data.keyframe_insert('color', frame=f)
        pyr['sun'].data.keyframe_insert('energy', frame=f)
        key_socket(pyr['tday'].outputs[0], f, ease_in(k, 1.5))

    def cf(t, f):
        k = ease_io(t / D)
        loc = Vector((lerp(-26, -20, k), lerp(-34, -27, k), lerp(2.0, 3.5, k)))
        return loc, Vector((0, 6, 4.5)), 0.02, 40

    cam_bake(cam, f0, f1, cf)


# ================================================================== P11 breakout
def build_breakout():
    name = 'p11_breakout'
    cam = new_camera('CAM_' + name, cams_c, lens=28, fstop=4.0)
    make_scene(name, [surf['coll']], surf['world'], cam, bloom=0.9, threshold=1.0, mb=0.9)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    t_out = BEAT['bebas'] - 15.30 + 0.02

    def ppos(f):
        t = t_of(f, f0)
        if t < t_out:
            return Vector((0, 0, -0.15 + 0.12 * ramp(t, 0, t_out)))
        k = t - t_out
        return Vector((0.0, 0.6 * k * k * 3, -0.03 + 2.5 * k + 9 * k * k))

    surf['photon'].bake(f0, f1, ppos, size=lambda f: 1.0 if t_of(f, f0) > t_out - 0.05 else 0.0, trail_len=0.8, trail_step=0.4)
    fo = f0 + int(t_out * FPS)
    surf['burst'].burst(fo, Vector((0, 0, 0.0)), (0, 0, 1), length=20, speed=1.6, seed=1)

    def cf(t, f):
        p = ppos(f)
        if t < t_out:
            loc = Vector((0.0, -2.6 + 0.4 * t, 0.55 + 0.1 * t))
            return loc + shake(t, 0.01, 20, 1), Vector((0, 0, 0.0)), 0.0, 2.5
        k = t - t_out
        loc = Vector((0.0, -2.6 + 0.4 * t, 0.55 + 0.1 * t)).lerp(p + Vector((0, -1.1, -0.35)), ease_out(k / 0.35, 2))
        sh = shake(t, 0.05 * max(0, 1 - k * 3), 30, 2)
        return loc + sh, p + Vector((0, 0.4, 0.2)), 0.1 * ease_out(k / 0.4), (loc - p).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== P12 speed
def build_speed():
    name = 'p12_speed'
    cam = new_camera('CAM_' + name, cams_c, lens=24, fstop=8.0, clip=(0.01, 2000))
    make_scene(name, [space['coll']], space['world'], cam, bloom=0.8, threshold=1.0, mb=1.0)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    for s in space['stars']:
        b = s['base_s']
        s.scale = (b, b * 30, b)
    t_merc = BEAT['km'] + 0.15 - 16.153
    t_ven = 18.45 - 16.153
    speed = 70.0

    def cy(t):
        return speed * (t - 0.35 * D * 0) + 0.0

    def campos(t):
        return Vector((0.0, -6 + speed * t, 0.0))

    space['merc'].location = campos(t_merc) + Vector((-2.4, 3.0 + 0, 0.6))
    space['venus'].location = campos(t_ven) + Vector((3.6, 4.0, -0.9))
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        for ob in (space['merc'], space['venus']):
            ob.rotation_euler = (0.3, 0, t * 0.6)
            ob.keyframe_insert('rotation_euler', frame=f)

    def ppos(f):
        t = t_of(f, f0)
        return campos(t) + Vector((0.04 * math.sin(t * 5), 1.4, -0.12 + 0.03 * math.cos(t * 4)))

    space['photon'].bake(f0, f1, ppos, trail_len=0.6, trail_step=0.02)

    def cf(t, f):
        loc = campos(t)
        p = ppos(f)
        return loc + shake(t, 0.006, 25, 8), p + Vector((0, 4.0, 0.25)), 0.03 * math.sin(t * 1.5), 1.4

    cam_bake(cam, f0, f1, cf)


# ================================================================== P13 earth
def build_earth_piece():
    name = 'p13_earth'
    cam = new_camera('CAM_' + name, cams_c, lens=35, fstop=11, clip=(0.005, 500))
    make_scene(name, [earth['coll']], earth['world'], cam, bloom=0.7, threshold=1.0, mb=0.6)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    target = Vector((0.2, -0.75, 0.55)).normalized() * 1.0
    approach = Vector((0.35, -1.0, 0.25)).normalized()
    earth['sun'].rotation_euler = approach.to_track_quat('Z', 'Y').to_euler()
    earth['sun'].rotation_euler.rotate_axis('Y', math.radians(-25))
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        earth['earth'].rotation_euler = (0.4, 0, -0.6 + 0.05 * t)
        earth['clouds'].rotation_euler = (0.4, 0, -0.6 + 0.08 * t)
        earth['earth'].keyframe_insert('rotation_euler', frame=f)
        earth['clouds'].keyframe_insert('rotation_euler', frame=f)

    def dist(t):
        k = ease_in(t / D, 1.8)
        return 9.0 * (0.28 / 9.0) ** k

    def ppos(f):
        t = t_of(f, f0)
        d = dist(t)
        return target + approach * max(0.0, d - lerp(0.9, 0.5, t / D))

    earth['photon'].bake(f0, f1, ppos, trail_len=0.8, trail_step=0.3)

    def cf(t, f):
        d = dist(t)
        loc = target + approach * d + Vector((0, 0, 0.08 * d))
        tg = Vector((0, 0, 0)).lerp(target, ease_in(t / D, 2))
        return loc, tg, 0.15 * t / D, max(0.2, (loc - ppos(f)).length)

    cam_bake(cam, f0, f1, cf)


# ================================================================== P14 person
def build_person_piece():
    name = 'p14_person'
    cam = new_camera('CAM_' + name, cams_c, lens=45, fstop=4.0)
    make_scene(name, [pers['coll']], pers['world'], cam, bloom=0.8, threshold=1.0)
    f0, f1 = fr(name)
    D = (f1 - f0) / FPS
    head = pers['person']['head_pos']
    sd = pers['sun_dir']
    eye_pt = head + Vector((0.12, 0.0, 0.03))
    # the figure faces +X in its local build; rotate it to face the sun (+Y)
    for ob in pers['coll'].objects:
        pass
    # head tilted toward the sky: implemented by camera framing (figure is static)

    def ppos(f):
        t = t_of(f, f0)
        k = ease_in(t / D, 1.6)
        far = eye_pt + sd * 30
        return far.lerp(eye_pt + sd * 1.2 + Vector((0, 0.1, 0.1)), k)

    pers['photon'].bake(f0, f1, ppos, trail_len=1.6)

    def cf(t, f):
        k = ease_io(t / D)
        loc = Vector((lerp(-6.5, -4.2, k), lerp(-3.4, -2.1, k), lerp(1.0, 1.3, k)))
        tgt = head + Vector((lerp(2.5, 1.2, k), 0.6, lerp(0.6, 0.2, k)))
        return loc, tgt, 0.0, (loc - head).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== build all
build_core_loop()
build_eye_hook()
build_cutaway_pieces()
build_thermo_piece()
build_bounce()
build_tangle_piece()
build_fire_piece()
build_pyramid_piece()
build_inside()
build_breakout()
build_speed()
build_earth_piece()
build_person_piece()
build_eye_end()

# photon: keep identical emission in all pieces except the ignition burst (already keyed)
linearize_all()
for sc in bpy.data.scenes:
    if sc.name != 'LIBRARY':
        sc.render.filepath = str(ROOT / 'renders' / sc.name / '')

out = ROOT / 'project.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False)
print('SAVED', out, [s.name for s in bpy.data.scenes])
