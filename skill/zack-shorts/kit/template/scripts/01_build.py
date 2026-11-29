"""Build the episode -> <ep>/project.blend (one LIBRARY scene holding all sets + one scene per piece).
  "$BLENDER" -b -P <ep>/scripts/01_build.py [-- --fast]
(MPFB humans need the user's extensions -> do NOT pass --factory-startup.)

Architecture (keep it; it is what made 7 episodes work):
- LIBRARY scene owns every collection (sets, characters). Each piece scene links the collections it needs and has
  its OWN camera, so pieces render independently (render.sh runs one Blender process per piece).
- Animation is a function of GLOBAL time t (seconds). Characters are keyed once over the whole timeline, so the same
  rig is reused across pieces; per-piece placement is keyed only on f0..f1-1 with CONSTANT interpolation.
- Cameras are baked per frame by cam_bake(cam, piece, fn) with fn(t_local, D, t_global) -> loc, target, roll, focus.
  Never a static camera: push-in, orbit, track, or a slow drift + tiny shake. Close-ups/macro with shallow DOF.
EDIT PER EPISODE: sets (build_*), characters, the piece camera functions, and the per-piece set dressing.
"""
import sys, math, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts' / 'lib'))     # shared kit (bu, sets2, humans, cat, dog, kin...)
sys.path.insert(0, str(HERE / 'lib'))                            # this episode's timeline (shadows others)
import bpy
from mathutils import Vector, Matrix, Euler
from bu import *
from sets2 import gradient_world, rim_glow_mat
from timeline import PIECES, N, T, FPS, W, R, frames, piece_list, ROOT, RES

bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
for sc in list(bpy.data.scenes)[1:]:
    bpy.data.scenes.remove(sc)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
LIB = bpy.data.scenes[0]
LIB.name = 'LIBRARY'
LIB.frame_start, LIB.frame_end = 0, N - 1
L = LIB.collection
cams = new_coll('CAMERAS', L)
PL = piece_list()
FAST = '--fast' in sys.argv          # skip heavy stuff (fur, high subdiv) for layout tests


# ================================================================== helpers
def pfr(name):
    a, b = frames(name)
    return a / FPS, b / FPS


def make_scene(name, colls, world, cam, bloom=0.3, threshold=1.6, samples=32, exposure=0.0):
    sc = bpy.data.scenes.new(name)
    setup_scene(sc, samples, motion_blur=False)
    sc.render.resolution_x, sc.render.resolution_y = RES
    for c in colls:
        sc.collection.children.link(c)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.world = world
    sc.view_settings.exposure = exposure
    compositor(sc, bloom=bloom, threshold=threshold)
    f0, f1 = frames(name)
    sc.frame_start, sc.frame_end = f0, f1 - 1
    sc.render.filepath = str(ROOT / 'renders' / name / '')
    return sc


def piece(name, colls, world, lens=50, fstop=4.0, clip=(0.005, 200), **kw):
    cam = new_camera('CAM_' + name, cams, lens=lens, fstop=fstop, clip=clip)
    sc = make_scene(name, colls, world, cam, **kw)
    f0, f1 = frames(name)
    return cam, f0, f1, (f1 - f0) / FPS, sc


def cam_bake(cam, name, fn):
    """fn(t_local, D, t_global) -> loc, target, roll, focus (None = distance to target)"""
    f0, f1 = frames(name)
    D = (f1 - f0) / FPS
    for f in range(f0, f1 + 1):
        loc, tgt, roll, foc = fn((f - f0) / FPS, D, f / FPS)
        key_cam(cam, f, loc, tgt, roll, foc if foc is not None else (Vector(tgt) - Vector(loc)).length)


def pop(t, t0, d=0.35):
    """0 -> overshoot -> 1 (ease-out-back): things appear with a bounce"""
    return 0.0 if t < t0 else ease_out_back(min(1.0, (t - t0) / d), 1.8)


def unpop(t, t0, d=0.25):
    return 1.0 - smooth(ramp(t, t0, t0 + d))


def key_place(ob, f, M):
    ob.matrix_world = M
    for p in ('location', 'rotation_euler', 'scale'):
        ob.keyframe_insert(p, frame=f)


def constant_keys(ob, paths=('location', 'rotation_euler', 'scale')):
    if ob.animation_data and ob.animation_data.action:
        for fc in iter_fcurves(ob.animation_data.action):
            if fc.data_path in paths:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'CONSTANT'


def place_per_piece(ob, where):
    """where(piece_dict) -> Matrix (or None = park away). Keys only f0..f1-1 (+CONSTANT) so the next piece's
    f0-1 key never overwrites this piece's last frame (that bug gave black last frames)."""
    AWAY = Matrix.Translation((0, 0, -60))
    for p in PL:
        M = where(p) or AWAY
        key_place(ob, p['f0'], M)
        key_place(ob, p['f1'] - 1, M)
    constant_keys(ob)


def bake_fn(ob, fn, f0=0, f1=N):
    """fn(t_global) -> (loc, rot_euler, scale) for every frame (animation as a function of global time)"""
    for f in range(f0, f1):
        loc, rot, s = fn(f / FPS)
        ob.location, ob.rotation_euler = loc, rot
        ob.scale = (s,) * 3 if isinstance(s, (int, float)) else s
        for p in ('location', 'rotation_euler', 'scale'):
            ob.keyframe_insert(p, frame=f)


# ================================================================== world + sets
W_main = gradient_world('W_main', [(0.0, hexc('#1b2a3a')), (0.5, hexc('#3c6e8f')), (1.0, hexc('#a9d3e8'))], 0.8)

C_main = new_coll('SET_main', L)


def build_main_set():
    floor = mat_principled('M_floor', hexc('#d9c7a8'), 0.6)
    mesh_obj('floor', plane_mesh('floor_me', 40), C_main, floor)
    new_light('key', C_main, 'AREA', 600, hexc('#fff1dc'), (2.5, -3, 4), 3.0, target=(0, 0, 0.6))
    new_light('rim', C_main, 'AREA', 900, hexc('#9fd0ff'), (-2.5, 3, 3), 2.0, target=(0, 0, 0.8))
    new_light('fill', C_main, 'AREA', 120, hexc('#ffffff'), (-3, -3, 1.5), 4.0, target=(0, 0, 0.6))
    hero = mesh_obj('hero', uv_sphere_mesh('hero_me', 64, 32, 0.5), C_main,
                    mat_principled('M_hero', hexc('#ff6a3d'), 0.35, coat=0.5), loc=(0, 0, 0.5))
    # hero breathes for the whole timeline (function of global time)
    bake_fn(hero, lambda t: ((0, 0, 0.5 + 0.03 * math.sin(t * 2.0)), (0, 0, t * 0.4), 1.0 + 0.02 * math.sin(t * 4.0)))


build_main_set()


# ================================================================== pieces (one camera move each)
def p01(t, D, tg):
    k = ease_io(t / D)
    loc = Vector((0.0, -3.2 + 1.6 * k, 1.1 - 0.3 * k))           # push-in on the hook
    return loc + shake(t, 0.003, 14), Vector((0, 0, 0.55)), 0.0, None


def p02(t, D, tg):
    a = math.radians(-30 + 50 * ease_io(t / D))                   # slow orbit
    loc = Vector((2.2 * math.sin(a), -2.2 * math.cos(a), 0.9))
    return loc, Vector((0, 0, 0.5)), 0.0, None


SHOTS = {'p01_hook': (35, 2.8, p01), 'p02_example': (50, 2.4, p02)}
for name, (lens, fs, fn) in SHOTS.items():
    cam, f0, f1, D, sc = piece(name, [C_main], W_main, lens=lens, fstop=fs)
    cam_bake(cam, name, fn)

bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'project.blend'))
print('BUILD OK', [s.name for s in bpy.data.scenes])
