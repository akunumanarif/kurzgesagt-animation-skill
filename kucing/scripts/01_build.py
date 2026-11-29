"""Build 'Kucing Ngedip Pelan' (needs the MPFB extension -> run WITHOUT --factory-startup):
  blender -b -P kucing/scripts/01_build.py
Sets: room (orange tabby on a sideboard + her) | lab (2020 study) | garden (cat on a wall + a stranger)
Each piece = one scene. Animation is a function of GLOBAL time; placements are keyed per piece (CONSTANT).
"""
import sys, math, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE.parents[1] / 'nguap' / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE / 'lib'))
import bpy
from mathutils import Vector, Matrix, Euler
from bu import *
from sets2 import gradient_world
from sets_b import text_obj
from humans import Human, recolor_material
from cat import Cat
from timeline import PIECES, N, T, FPS, W, R, frames, piece_list, ROOT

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
PL = piece_list()
ASSETS = ROOT / 'assets'
FAST = '--fast' in sys.argv          # no fur (layout tests)


def pfr(name):
    a, b = frames(name)
    return a / FPS, b / FPS


def set_at(f):
    for p in PL:
        if p['f0'] <= f < p['f1']:
            return p
    return PL[-1]


def make_scene(name, colls, world, cam, bloom=0.3, threshold=1.6, samples=32, exposure=0.0):
    sc = bpy.data.scenes.new(name)
    setup_scene(sc, samples, motion_blur=False)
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
    """fn(t_local, D, t_global) -> loc, target, roll, focus(None = target distance)"""
    f0, f1 = frames(name)
    D = (f1 - f0) / FPS
    for f in range(f0, f1 + 1):
        loc, tgt, roll, foc = fn((f - f0) / FPS, D, f / FPS)
        key_cam(cam, f, loc, tgt, roll, foc if foc is not None else (Vector(tgt) - Vector(loc)).length)


def pop(t, t0, d=0.35):
    if t < t0:
        return 0.0
    return ease_out_back(min(1.0, (t - t0) / d), 1.8)


def unpop(t, t0, d=0.25):
    return 1.0 - smooth(ramp(t, t0, t0 + d))


def mo(name, me, coll, mat, loc=(0, 0, 0), scale=1.0, rot=(0, 0, 0)):
    o = mesh_obj(name, me, coll, mat, loc=loc, scale=scale)
    o.rotation_euler = rot
    return o


_CUBE = None


def box(name, coll, mat, center, size, rot=(0, 0, 0), bevel=0.0):
    global _CUBE
    _CUBE = _CUBE or cube_mesh('unit_cube', 1.0)
    o = mesh_obj(name, _CUBE, coll, mat, loc=center)
    o.scale = Vector(size)
    o.rotation_euler = rot
    if bevel:
        o.data = o.data.copy()
        add_mod(o, 'BEVEL', width=bevel, segments=3, limit_method='NONE')
    return o


def img_mat(name, path, emit=0.0, rough=0.7, alpha=False):
    m = new_mat(name)
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = rough
    tx = t.n('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(str(path), check_existing=True)
    t.l(tx.outputs['Color'], b.inputs['Base Color'])
    if emit:
        t.l(tx.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
    if alpha:
        t.l(tx.outputs['Alpha'], b.inputs['Alpha'])
        m.surface_render_method = 'BLENDED'
    t.l(b.outputs[0], t.out.inputs['Surface'])
    return m


def plane_obj(name, coll, mat, w, h, loc, rot=(math.pi / 2, 0, 0)):
    me = bpy.data.meshes.new(name + '_me')
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    coll.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o


def heart_mesh():
    import bmesh
    bm = bmesh.new()
    vs = []
    for i in range(96):
        a = 2 * math.pi * i / 96
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        vs.append(bm.verts.new((x / 16, y / 16 + 0.2, -0.12)))
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += 0.24
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new('heart_raw')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('heart_tmp', me)
    LIB.collection.objects.link(ob)
    add_mod(ob, 'BEVEL', width=0.1, segments=5, limit_method='NONE')
    add_mod(ob, 'SUBSURF', levels=2, render_levels=2)
    bpy.context.view_layer.update()
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out.name = 'heart_me'
    bpy.data.objects.remove(ob)
    for p in out.polygons:
        p.use_smooth = True
    return out


def key_place(ob, f, M):
    ob.matrix_world = M
    ob.keyframe_insert('location', frame=f)
    ob.keyframe_insert('rotation_euler', frame=f)
    ob.keyframe_insert('scale', frame=f)


def constant_keys(ob, paths=('location', 'rotation_euler', 'scale')):
    if not ob.animation_data or not ob.animation_data.action:
        return
    for fc in iter_fcurves(ob.animation_data.action):
        if fc.data_path in paths:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def TRz(loc, yaw_deg):
    return Matrix.Translation(Vector(loc)) @ Euler((0, 0, math.radians(yaw_deg))).to_matrix().to_4x4()


AWAY = Matrix.Translation((0, 0, -60))


def slow_blink(t, t0, close=0.45, hold=0.35, opn=0.5):
    """0 -> 1 (closed) -> 0, eased: a cat's slow blink"""
    if t < t0:
        return 0.0
    if t < t0 + close:
        return smooth((t - t0) / close)
    if t < t0 + close + hold:
        return 1.0
    return 1.0 - smooth(clamp((t - t0 - close - hold) / opn))


# ================================================================== shared materials / characters
C_her = new_coll('CH_her', L)
her = Human('her', C_her, dict(asian=0.85, caucasian=0.1, african=0.05), 'young_asian_female', 'ponytail01',
            ['female_elegantsuit01'], eyebrows='eyebrow010', gender=0.0, weight=0.5, muscle=0.45,
            hair_tint=(0.05, 0.035, 0.03, 1))
for _o in her.objs:
    if _o.type == 'MESH' and 'elegantsuit' in _o.name:
        for _m in _o.data.materials:
            recolor_material(_m, (0.10, 0.50, 0.52, 1), sat=0.0, val=0.95)
    if _o.type == 'MESH' and 'ponytail' in _o.name:
        for _m in _o.data.materials:
            for _n in _m.node_tree.nodes:
                if _n.bl_idname == 'ShaderNodeBsdfPrincipled':
                    _n.inputs['Specular IOR Level'].default_value = 0.15
                    _n.inputs['Roughness'].default_value = 0.6
her.relax_arms()
M0h = her.rig.matrix_world.copy()
EYE_H = her.eyes.copy()

C_guy = new_coll('CH_guy', L)
guy = Human('guy', C_guy, dict(asian=0.7, caucasian=0.2, african=0.1), 'young_asian_male', 'short02',
            ['male_elegantsuit01'], eyebrows='eyebrow001', gender=1.0, age=0.45, weight=0.5, muscle=0.6,
            hair_tint=(0.05, 0.04, 0.035, 1))
for _o in guy.objs:
    if _o.type == 'MESH' and 'elegantsuit' in _o.name:
        for _m in _o.data.materials:
            recolor_material(_m, (0.62, 0.42, 0.16, 1), sat=0.0, val=0.9)
guy.relax_arms(side_angle=46)
M0g = guy.rig.matrix_world.copy()
EYE_G = guy.eyes.copy()

HEART_ME = heart_mesh()
HEART_M = mat_principled('M_heart', hexc('#ff4f8b'), 0.25, emit=hexc('#ff3f7f'), emit_str=0.35, coat=0.6)
SPARK_M = mat_emission('M_sparkle', hexc('#fff0b0'), 9.0)
ICO = ico_mesh('ico_me', 2, 1.0)
RED_M = mat_principled('M_red', hexc('#e8262f'), 0.4, emit=hexc('#ff2030'), emit_str=0.3)
WOOD_M = mat_principled('M_wood', hexc('#8a5a34'), 0.45)
SUBS = []          # (object, [(t0, t1)]) spans when an object is visible (scale popped per frame)

# ================================================================== ROOM
C_room = new_coll('SET_room', L)
TOP = 0.9                                     # sideboard top
CAT_A = Vector((0.0, -0.02, TOP))
catA = Cat('cA', C_room, 'sit', fur=not FAST)


def build_room_set():
    floor = mat_principled('M_floor', hexc('#b98a5e'), 0.5)
    plane_obj('room_floor', C_room, floor, 12, 12, (0, 0, 0), rot=(0, 0, 0))
    wall = mat_principled('M_rwall', hexc('#efe0c8'), 0.85)
    plane_obj('room_wall', C_room, wall, 12, 5, (0, 0.85, 2.0))
    plane_obj('room_wall_side', C_room, wall, 8, 5, (-2.2, -2, 2.0), rot=(math.pi / 2, 0, math.pi / 2))
    # window (bright) on the back wall, right of the cat
    win = mat_emission('M_window', hexc('#fff3d6'), 3.2)
    plane_obj('room_window', C_room, win, 0.95, 1.25, (0.95, 0.84, 1.55))
    fr = mat_principled('M_winframe', hexc('#f8f4ee'), 0.5)
    for dx in (-0.5, 0.5):
        box(f'winf_v{dx}', C_room, fr, (0.95 + dx, 0.82, 1.55), (0.05, 0.04, 1.3))
    for dz in (-0.65, 0.0, 0.65):
        box(f'winf_h{dz}', C_room, fr, (0.95, 0.82, 1.55 + dz), (1.05, 0.04, 0.05))
    box('winf_c', C_room, fr, (0.95, 0.82, 1.55), (0.04, 0.04, 1.3))
    # sideboard
    box('sideboard', C_room, WOOD_M, (0, 0.2, TOP / 2 - 0.02), (1.4, 0.5, TOP - 0.04), bevel=0.012)
    box('sideboard_top', C_room, mat_principled('M_wtop', hexc('#6e4426'), 0.35), (0, 0.2, TOP - 0.02),
        (1.46, 0.54, 0.04), bevel=0.008)
    knob = mat_principled('M_knob', hexc('#d9b26a'), 0.25, metal=0.9)
    for x in (-0.35, 0.35):
        box(f'drawer_{x}', C_room, mat_principled('M_drawer', hexc('#9a6840'), 0.5), (x, -0.052, 0.62),
            (0.62, 0.01, 0.28), bevel=0.006)
        mesh_obj(f'knob_{x}', ICO, C_room, knob, loc=(x, -0.062, 0.62), scale=0.015)
    # props on the sideboard: lamp, plant, framed photo, books
    lampb = mat_principled('M_lampb', hexc('#2f6f73'), 0.35)
    mo('lamp_base', cyl_mesh('lb_me', 0.06, 0.32, 32, r2=0.03), C_room, lampb, (-0.52, 0.3, TOP + 0.16))
    shade = mat_principled('M_shade', hexc('#fff1d6'), 0.6, emit=hexc('#ffd79a'), emit_str=1.2)
    mo('lamp_shade', cyl_mesh('ls_me', 0.15, 0.2, 40, r2=0.1), C_room, shade, (-0.52, 0.3, TOP + 0.42))
    new_light('lamp_glow', C_room, 'POINT', 18, hexc('#ffc77a'), (-0.52, 0.3, TOP + 0.38), 0.08)
    pot = mat_principled('M_pot', hexc('#d36b4e'), 0.5)
    mo('pot', cyl_mesh('pot_me', 0.07, 0.13, 32, r2=0.055), C_room, pot, (0.5, 0.32, TOP + 0.065))
    leaf = mat_principled('M_leaf', hexc('#3f8f4f'), 0.5)
    rnd = random.Random(4)
    for i in range(14):
        a = i / 14 * 2 * math.pi
        o = mo(f'leaf{i}', uv_sphere_mesh('leaf_me', 16, 8, 1.0), C_room, leaf,
               (0.5 + 0.06 * math.cos(a), 0.32 + 0.06 * math.sin(a), TOP + 0.2 + rnd.uniform(0, 0.12)))
        o.scale = (0.025, 0.07, 0.006)
        o.rotation_euler = (rnd.uniform(-0.8, 0.8), rnd.uniform(-0.5, 0.5), a + math.pi / 2)
    frame = box('photo_frame', C_room, mat_principled('M_pframe', hexc('#f5efe6'), 0.4), (0.27, 0.38, TOP + 0.12),
                (0.17, 0.02, 0.21), rot=(math.radians(-10), 0, math.radians(-8)))
    ph = plane_obj('photo', C_room, img_mat('M_photo', ASSETS / 'photo.png', emit=0.1), 0.14, 0.18,
                   (0.27, 0.368, TOP + 0.12), rot=(math.radians(80), 0, math.radians(-8)))
    for i, c in enumerate(('#c0392b', '#2e86c1', '#f1c40f')):
        box(f'book{i}', C_room, mat_principled(f'M_book{i}', hexc(c), 0.5), (-0.25 + i * 0.045, 0.36, TOP + 0.11),
            (0.04, 0.16, 0.22 - 0.02 * i))
    # sofa (soft, out of focus behind her shots)
    sofa = mat_principled('M_sofa', hexc('#5d7fa3'), 0.8)
    box('sofa_seat', C_room, sofa, (0.2, -2.6, 0.25), (2.0, 0.85, 0.42), bevel=0.08)
    box('sofa_back', C_room, sofa, (0.2, -3.0, 0.65), (2.0, 0.25, 0.8), bevel=0.08)
    rug = mat_principled('M_rug', hexc('#d98f6b'), 0.9)
    mo('rug', cyl_mesh('rug_me', 1.0, 0.01, 64), C_room, rug, (0, -1.0, 0.005), scale=(1.4, 1.0, 1.0))
    # light: warm sun through the window + soft fills
    sun = new_light('room_sun', C_room, 'SUN', 3.5, hexc('#ffd9a8'), (2, 3, 4), 0.05)
    sun.rotation_euler = Euler((math.radians(52), 0, math.radians(150)))
    new_light('room_key', C_room, 'AREA', 45, hexc('#fff1de'), (0.9, -0.9, 1.9), 1.2, target=CAT_A + Vector((0, 0, 0.25)))
    new_light('room_fill', C_room, 'AREA', 22, hexc('#e2ecff'), (-1.2, -1.2, 1.3), 1.5, target=(0, 0, 1.1))
    new_light('room_rim', C_room, 'AREA', 30, hexc('#ffe1b0'), (0.6, 0.7, 1.6), 0.8, target=CAT_A + Vector((0, 0, 0.25)))
    new_light('room_herkey', C_room, 'AREA', 30, hexc('#fff1de'), (-0.7, 0.3, 1.8), 1.0, target=(0, -0.55, 1.35))


build_room_set()
C_fx = new_coll('FX_room', L)


def heart_obj(name, coll, loc, s=0.04):
    o = mesh_obj(name, HEART_ME, coll, HEART_M, loc=loc, scale=s)
    o.rotation_euler = (math.pi / 2, 0, 0)
    return o


def text3d(name, coll, body, size, mat, loc, rot=(math.pi / 2, 0, 0), extrude=0.0, bevel=0.0):
    o = text_obj(name, coll, body, size, mat, loc, rot=rot, align='CENTER', extrude=extrude)
    o.data.align_y = 'CENTER'
    o.data.bevel_depth = bevel
    o.data.bevel_resolution = 3
    return o


# ================================================================== LAB
LB = Vector((-40, 0, 0))
C_lab = new_coll('SET_lab', L)
# ================================================================== GARDEN
G = Vector((40, 0, 0))
C_gar = new_coll('SET_garden', L)
WALL_TOP = 1.05
catG = Cat('cG', C_gar, 'sit', fur=not FAST)
catW = Cat('cW', C_gar, 'stand', fur=not FAST)


# ================================================================== timing anchors
a01, b01 = pfr('p01_hook')
a02, b02 = pfr('p02_sleep')
a03, b03 = pfr('p03_msg')
a06, b06 = pfr('p06_owner')
a07, b07 = pfr('p07_back')
a08, b08 = pfr('p08_stranger')
a09, b09 = pfr('p09_walk')
a10, b10 = pfr('p10_sblink')
a11, b11 = pfr('p11_catpov')
a12, b12 = pfr('p12_stare')
a13, b13 = pfr('p13_threat')
a14, b14 = pfr('p14_guard')
a15, b15 = pfr('p15_trust')
a16, b16 = pfr('p16_end')

BLINK_A = [W('ngedip') - 0.02, W('pesan') + 0.02, W('ternyata') - 0.1, W('ngedip', 3) + 0.05]
HER_BLINK = W('ngedip', 2) - 0.02
GUY_BLINK = W('ngedip', 4) - 0.02
CLOSE14 = W('nutup')
X_T = W('ngantuk') + 0.05
ENV_T = W('pesan') + 0.45


def catA_state(t):
    """dict for catA.key()"""
    s = dict(blink=0.0, relax=0.1, pupil=0.15, ears=0.0, head=(0, 0, 0), t=t)
    # idle head motion
    s['head'] = (1.5 * math.sin(t * 0.9), 3.0 * math.sin(t * 0.55), 2.5 * math.sin(t * 0.7 + 1))
    b = max(slow_blink(t, x) for x in BLINK_A)
    if a02 <= t < b02:            # 'bukan ngantuk': drowsy look
        k = smooth(ramp(t, a02, a02 + 0.3)) * (1 - smooth(ramp(t, X_T + 0.05, X_T + 0.3)))
        s['relax'] = lerp(0.1, 0.9, k)
        s['head'] = (lerp(0, 10, k), 0, lerp(0, 12, k))
    if a06 <= t < b07:            # looking up at her (camera behind / her POV)
        s['head'] = (-14 + 1.5 * math.sin(t), 2 * math.sin(t * 0.5), 6 * smooth(ramp(t, a07 + 0.2, a07 + 1.2)))
        s['relax'] = 0.25
    if a14 <= t < b14:            # guard down: slow close and stay closed
        k = smooth(ramp(t, CLOSE14, CLOSE14 + 0.7))
        b = max(b, k * (1 - 0.25 * smooth(ramp(t, W('lengah') + 0.1, W('lengah') + 0.8))))
        s['relax'] = 0.5
        s['head'] = (lerp(0, 6, k), 0, lerp(0, 8, k))
    if a15 <= t < b15:            # leaning into her hand
        k = smooth(ramp(t, a15, a15 + 0.6))
        b = 0.92
        s['head'] = (lerp(6, -14, k), lerp(0, -10, k), lerp(8, -18, k) + 3 * math.sin(t * 5) * k)
    if a16 <= t:                  # back to the hook framing (loop)
        k = 1 - smooth(ramp(t, a16, a16 + 0.6))
        b = max(b, 0.92 * k)
        s['head'] = (1.5 * math.sin(t * 0.9) * (1 - k), 3.0 * math.sin(t * 0.55) * (1 - k),
                     2.5 * math.sin(t * 0.7 + 1) * (1 - k) - 18 * k)
    s['blink'] = b
    return s


def her_expr(t):
    SMILE = dict(mouthSmileLeft=0.45, mouthSmileRight=0.45, cheekSquintLeft=0.25, cheekSquintRight=0.25,
                 browInnerUp=0.15)
    e = dict(SMILE)
    b = slow_blink(t, HER_BLINK, 0.5, 0.35, 0.5)
    if a15 <= t < b15:
        b = max(b, 0.45)
        e.update(mouthSmileLeft=0.7, mouthSmileRight=0.7)
    for side in ('Left', 'Right'):
        e['eyeBlink' + side] = b
        e['eyeLookDown' + side] = 0.45
    return e


def guy_expr(t):
    if t < a10:
        e = dict(browInnerUp=0.3, mouthPressLeft=0.2, mouthPressRight=0.2)
    elif t < a12:
        e = dict(mouthSmileLeft=0.4, mouthSmileRight=0.4, cheekSquintLeft=0.2, cheekSquintRight=0.2)
        b = slow_blink(t, GUY_BLINK, 0.5, 0.35, 0.5)
        e['eyeBlinkLeft'] = e['eyeBlinkRight'] = b
    else:
        k = smooth(ramp(t, a12, a12 + 0.35))
        e = dict(eyeWideLeft=0.9 * k, eyeWideRight=0.9 * k, browDownLeft=0.55 * k, browDownRight=0.55 * k,
                 mouthPressLeft=0.4 * k, mouthPressRight=0.4 * k, noseSneerLeft=0.15 * k)
    e['eyeLookDownLeft'] = e['eyeLookDownRight'] = 0.3
    return e


ALL_FACE = ['mouthSmileLeft', 'mouthSmileRight', 'cheekSquintLeft', 'cheekSquintRight', 'browInnerUp',
            'eyeBlinkLeft', 'eyeBlinkRight', 'eyeLookDownLeft', 'eyeLookDownRight', 'eyeWideLeft', 'eyeWideRight',
            'browDownLeft', 'browDownRight', 'mouthPressLeft', 'mouthPressRight', 'noseSneerLeft']


def full(e):
    return {k: clamp(e.get(k, 0.0)) for k in ALL_FACE}


# her placement: facing +Y (toward the cat), in front of the sideboard
HER_POS = Vector((0.02, -0.5, 0.0))
M_HER = Matrix.Translation(HER_POS) @ Euler((0, 0, math.pi)).to_matrix().to_4x4() @ M0h
HER_EYE_W = M_HER @ (M0h.inverted() @ EYE_H)
M_HER15 = Matrix.Translation((0, 0.12, 0)) @ M_HER
HER_PIECES = ('p06_owner', 'p07_back', 'p15_trust')
# stranger: in front of the garden wall, facing +Y
GUY_POS = G + Vector((-0.05, -0.5, 0.0))
M_GUY = Matrix.Translation(GUY_POS) @ Euler((0, 0, math.pi)).to_matrix().to_4x4() @ M0g
GUY_EYE_W = M_GUY @ (M0g.inverted() @ EYE_G)
CATG_SPOT = G + Vector((0.16, 0.0, WALL_TOP))
CATG_FAR = G + Vector((0.85, 0.0, WALL_TOP))


def yaw_to(src, dst):
    d = (dst - src)
    return math.degrees(math.atan2(d.x, -d.y))     # cat faces -Y at yaw 0


# ---- her hand IK for p15 (pets the cat's head)
h_tgt, h_ik, h_cr = her.hand_ik(C_her)
h_pole = h_ik.pole_target


def key_humans():
    hb, nb = her.pb('head'), her.pb('neck02')
    gb, gn = guy.pb('head'), guy.pb('neck02')
    for b in (hb, nb, gb, gn):
        b.rotation_mode = 'XYZ'
    pet = CAT_A + Vector((0.0, -0.0, 0.3))
    for p in PL:
        for f in range(p['f0'], p['f1']):
            t = f / FPS
            if p['set'] == 'room':
                on = p['name'] in HER_PIECES
                Mh = M_HER15 if p['name'] == 'p15_trust' else M_HER
                her.rig.matrix_world = Mh if on else AWAY @ Mh
                her.rig.keyframe_insert('location', frame=f)
                her.rig.keyframe_insert('rotation_euler', frame=f)
                her.key_expr(f, full(her_expr(t)))
                pi_ = 16 + 2 * math.sin(t * 0.8)
                ro = 6 * math.sin(t * 0.5) + (8 if a15 <= t < b15 else 0)
                for b, w in ((hb, 0.6), (nb, 0.4)):
                    b.rotation_euler = (math.radians(pi_) * w, math.radians(ro) * w, 0)
                    b.keyframe_insert('rotation_euler', frame=f)
                k = smooth(ramp(t, a15 - 0.05, a15 + 0.45)) if a15 <= t < b15 else 0.0
                for c in (h_ik, h_cr):
                    c.influence = k
                    c.keyframe_insert('influence', frame=f)
                stroke = 0.02 * math.sin((t - a15) * 7) if k else 0
                h_tgt.location = pet + Vector((stroke, 0.03 * math.cos((t - a15) * 7) if k else 0, 0))
                h_tgt.rotation_euler = (math.radians(180), 0, math.radians(-90))
                h_tgt.keyframe_insert('location', frame=f)
                h_tgt.keyframe_insert('rotation_euler', frame=f)
            elif p['set'] == 'garden':
                guy.rig.matrix_world = M_GUY
                guy.rig.keyframe_insert('location', frame=f)
                guy.rig.keyframe_insert('rotation_euler', frame=f)
                guy.key_expr(f, full(guy_expr(t)))
                lean = 6 * smooth(ramp(t, a12, a12 + 0.5)) if a12 <= t < b13 else 0
                pi_ = 12 + lean + 1.5 * math.sin(t * 0.7)
                ya = 8 if t < a10 else 0
                for b, w in ((gb, 0.6), (gn, 0.4)):
                    b.rotation_euler = (math.radians(pi_) * w, 0, math.radians(ya) * w)
                    b.keyframe_insert('rotation_euler', frame=f)
    h_pole.location = HER_POS + Vector((-0.55, 0.25, 0.55))
    constant_keys(her.rig)
    constant_keys(guy.rig)


def key_cats():
    for p in PL:
        for f in range(p['f0'], p['f1']):
            t = f / FPS
            if p['set'] == 'room':
                key_place(catA.root, f, Matrix.Translation(CAT_A))
                catA.key(f, **catA_state(t))
            elif p['set'] == 'garden':
                walking = p['name'] == 'p09_walk'
                if walking:
                    u = (t - a09)
                    D = b09 - a09
                    k = smooth(clamp((u - 0.15) / (D - 0.35)))
                    x = lerp(CATG_FAR.x, CATG_SPOT.x - 0.04, k)
                    key_place(catW.root, f, TRz((x, CATG_SPOT.y, WALL_TOP), -90))
                    speed = 1 - abs(2 * k - 1) ** 4
                    step = (x - CATG_FAR.x) / -0.33            # gait phase follows the distance
                    catW.key(f, head=(-8, 10 + 8 * math.sin(u * 1.3), 0), t=t, step=step, relax=0.15)
                    key_place(catG.root, f, AWAY)
                    catG.key(f, t=t)
                else:
                    key_place(catW.root, f, AWAY)
                    catW.key(f, t=t)
                    spot = CATG_FAR if p['name'] == 'p08_stranger' else CATG_SPOT
                    yaw = yaw_to(spot, GUY_EYE_W)
                    key_place(catG.root, f, TRz(spot, yaw))
                    st = dict(t=t, relax=0.0, ears=0.35, head=(-22, 0, 0), pupil=0.25)
                    if p['name'] == 'p08_stranger':
                        st['head'] = (-20, 6 * math.sin(t * 1.4), 10 * smooth(ramp(t, a08 + 1.4, a08 + 1.9)))
                    elif p['name'] == 'p11_catpov':
                        st.update(ears=0.1, relax=0.2, head=(-24, 0, 12 * smooth(ramp(t, a11 + 0.2, a11 + 0.8))))
                    elif p['name'] in ('p12_stare', 'p13_threat'):
                        k = smooth(ramp(t, a13 - 0.05, a13 + 0.3))
                        st.update(ears=lerp(0.2, 1.0, k), pupil=lerp(0.2, 1.0, k), puff=0.7 * k,
                                  head=(-22 + 8 * k, 0, 0), relax=0.0)
                    elif p['name'] == 'p10_sblink':
                        st.update(ears=0.1)
                    catG.key(f, **st)
    for c in (catA, catG, catW):
        constant_keys(c.root)


# ================================================================== FX objects (room)
def build_room_fx():
    # Zzz + red X (p02)
    zm = mat_principled('M_z', hexc('#9fc6ff'), 0.3, emit=hexc('#9fc6ff'), emit_str=0.6)
    hw = catA_state(a02)
    zs = []
    for i in range(3):
        z = text3d(f'zz{i}', C_fx, 'Z', 0.05 + 0.02 * i, zm, (0, 0, 0), extrude=0.006, bevel=0.002)
        zs.append(z)
    xo = bpy.data.objects.new('redX', None)
    C_fx.objects.link(xo)
    for sgn in (1, -1):
        bar = box(f'xbar{sgn}', C_fx, RED_M, (0, 0, 0), (0.2, 0.012, 0.03), rot=(0, sgn * math.pi / 4, 0), bevel=0.006)
        bar.parent = xo
    xo.location = CAT_A + Vector((0.11, -0.12, 0.42))
    # envelope (p03)
    env = bpy.data.objects.new('envelope', None)
    C_fx.objects.link(env)
    paper = mat_principled('M_env', hexc('#fff6ea'), 0.6)
    body = box('env_body', C_fx, paper, (0, 0, 0), (0.16, 0.006, 0.105), bevel=0.003)
    body.parent = env
    flap_piv = bpy.data.objects.new('env_flap_piv', None)
    C_fx.objects.link(flap_piv)
    flap_piv.parent = env
    flap_piv.location = (0, -0.004, 0.0525)
    me = bpy.data.meshes.new('flap_me')
    me.from_pydata([(-0.08, 0, 0), (0.08, 0, 0), (0, 0, -0.07)], [], [(0, 1, 2)])
    flap = bpy.data.objects.new('env_flap', me)
    flap.data.materials.append(mat_principled('M_flap', hexc('#f4e6d2'), 0.6))
    C_fx.objects.link(flap)
    flap.parent = flap_piv
    seal = mesh_obj('env_seal', HEART_ME, C_fx, HEART_M, loc=(0, -0.012, 0.0), scale=0.018)
    seal.rotation_euler = (math.pi / 2, 0, 0)
    seal.parent = flap_piv
    seal.location = (0, -0.002, -0.05)
    letter_heart = heart_obj('env_heart', C_fx, (0, 0, 0), 0.05)
    glow = mesh_obj('env_glow', ICO, C_fx, mat_emission('M_envglow', hexc('#ffd0e0'), 3.0), loc=(0, 0, 0), scale=0.01)
    # hearts over the cat (p07 blinks back, p15 trust)
    hearts = [heart_obj(f'hrt{i}', C_fx, (0, 0, 0), 0.03) for i in range(8)]
    # shield (p14)
    sh_m = new_mat('M_shield')
    tt = NT(sh_m)
    tr = tt.n('ShaderNodeBsdfTransparent')
    em = tt.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexc('#7fd0ff')
    em.inputs['Strength'].default_value = 1.6
    lw = tt.n('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    mx = tt.n('ShaderNodeMixShader')
    alpha_v = tt.n('ShaderNodeValue')
    alpha_v.name = 'SH_A'
    alpha_v.outputs[0].default_value = 1.0
    mul = tt.n('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    add = tt.n('ShaderNodeMath')
    add.operation = 'ADD'
    add.inputs[1].default_value = 0.25
    tt.l(lw.outputs['Facing'], add.inputs[0])
    tt.l(add.outputs[0], mul.inputs[0])
    tt.l(alpha_v.outputs[0], mul.inputs[1])
    tt.l(mul.outputs[0], mx.inputs['Fac'])
    tt.l(tr.outputs[0], mx.inputs[1])
    tt.l(em.outputs[0], mx.inputs[2])
    tt.l(mx.outputs[0], tt.out.inputs['Surface'])
    sh_m.surface_render_method = 'BLENDED'
    shield_alpha = alpha_v.outputs[0]
    import bmesh
    bm = bmesh.new()
    pts = []
    for i in range(40):
        a = math.pi * i / 39
        pts.append((0.5 * math.cos(a) * 0.9, 0, 0.25 + 0.35 * math.sin(a) * 0.6))
    pts += [(-0.45 + 0.9 * i / 20, 0, 0.25 - 0.55 * math.sin(math.pi * i / 20) ** 0.7 - 0.0) for i in range(1, 20)][::-1] if False else []
    for i in range(1, 30):
        u = i / 30
        x = -0.45 + 0.9 * u
        pts.append((-x, 0, 0.25 - 0.62 * (1 - abs(2 * u - 1) ** 1.6)))
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y += 0.04
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    sme = bpy.data.meshes.new('shield_me')
    bm.to_mesh(sme)
    bm.free()
    shield = bpy.data.objects.new('shield', sme)
    shield.data.materials.append(sh_m)
    C_fx.objects.link(shield)
    add_mod(shield, 'BEVEL', width=0.03, segments=4, limit_method='NONE')
    add_mod(shield, 'SUBSURF', levels=2, render_levels=2)
    shield.scale = (0.4, 0.4, 0.4)
    # sparkles
    sparks = [mesh_obj(f'spk{i}', ICO, C_fx, SPARK_M, loc=(0, 0, 0), scale=0.004) for i in range(10)]
    rnd = random.Random(7)
    sp_off = [Vector((rnd.uniform(-0.18, 0.18), rnd.uniform(-0.1, 0.0), rnd.uniform(0.2, 0.5))) for _ in sparks]

    ZPOS = [CAT_A + Vector((0.07 + 0.04 * i, -0.1, 0.36 + 0.07 * i)) for i in range(3)]
    room_frames = [f for p in PL if p['set'] == 'room' for f in range(p['f0'], p['f1'])]
    for f in room_frames:
        t = f / FPS
        # Zzz
        for i, z in enumerate(zs):
            s = pop(t, a02 + 0.12 + 0.18 * i, 0.3) * unpop(t, X_T + 0.25, 0.2) if a02 <= t < b02 else 0
            z.location = ZPOS[i] + Vector((0.01 * math.sin(t * 3 + i), 0, 0.02 * (t - a02)))
            z.scale = (s, s, s)
            z.rotation_euler = (math.pi / 2, 0, math.radians(-15 + 8 * math.sin(t * 2 + i)))
            z.keyframe_insert('location', frame=f)
            z.keyframe_insert('scale', frame=f)
            z.keyframe_insert('rotation_euler', frame=f)
        s = pop(t, X_T, 0.22) if a02 <= t < b02 else 0
        xo.scale = (s * 0.45, s * 0.45, s * 0.45)
        xo.location = CAT_A + Vector((0.13, -0.1, 0.43))
        xo.keyframe_insert('scale', frame=f)
        xo.keyframe_insert('location', frame=f)
        # envelope: pops out at the blink, drifts toward camera, opens, heart rises + glows
        if a03 <= t < b03:
            u = t - ENV_T
            s = pop(t, ENV_T, 0.4)
            path = smooth(clamp(u / 1.0))
            env.location = CAT_A + Vector((0.05 * path, -0.13 - 0.03 * path, 0.3 + 0.07 * path + 0.006 * math.sin(t * 3)))
            env.rotation_euler = (0, math.radians(6 * math.sin(t * 2.2)), math.radians(4 * math.sin(t * 1.7)))
            env.scale = (s, s, s)
            fo = smooth(ramp(t, W('dalam') - 0.15, W('dalam') + 0.35))
            flap_piv.rotation_euler = (math.radians(-185 * fo), 0, 0)
            hk = smooth(ramp(t, W('dalam') + 0.15, W('dalam') + 0.9))
            letter_heart.location = env.location + Vector((0, -0.01, 0.01 + 0.06 * hk))
            hs = 0.03 * ease_out_back(hk, 1.6) * (1 + 0.08 * math.sin(t * 9) * hk)
            letter_heart.scale = (hs, hs, hs)
            glow.location = letter_heart.location
            g = 0.004 + 0.012 * hk
            glow.scale = (g, g, g)
        else:
            env.scale = (0, 0, 0)
            letter_heart.scale = (0, 0, 0)
            glow.scale = (0, 0, 0)
        for o in (env, flap_piv, letter_heart, glow):
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('rotation_euler', frame=f)
            o.keyframe_insert('scale', frame=f)
        # hearts: after each blink-back (p07) and during p15
        starts = []
        if a07 <= t < b07:
            for x in BLINK_A[2:]:
                starts += [x + 0.75 + 0.12 * j for j in range(3)]
        if a15 <= t < b15:
            starts += [a15 + 0.35 + 0.22 * j for j in range(5)]
        for i, h in enumerate(hearts):
            if i < len(starts):
                t0 = starts[i]
                u = t - t0
                s = pop(t, t0, 0.3) * (1 - smooth(ramp(u, 1.1, 1.5)))
                side = 1 if i % 2 else -1
                h.location = CAT_A + Vector((side * (0.07 + 0.03 * (i % 3)), -0.12, 0.33 + 0.12 * max(0, u)))
                h.scale = (0.025 * s,) * 3
                h.rotation_euler = (math.pi / 2, 0, math.radians(side * 12 + 10 * math.sin(t * 4 + i)) + (math.pi / 2 if t >= a15 else 0))
            else:
                h.scale = (0, 0, 0)
            h.keyframe_insert('location', frame=f)
            h.keyframe_insert('scale', frame=f)
            h.keyframe_insert('rotation_euler', frame=f)
        # shield (p14): in front of the cat, sinks + fades at 'lengah'
        if a14 <= t < b14:
            s = pop(t, a14 + 0.05, 0.35)
            dn = smooth(ramp(t, W('lengah') - 0.2, W('lengah') + 0.5))
            shield.location = CAT_A + Vector((0, -0.2, 0.2 - 0.25 * dn))
            shield.scale = (0.3 * s, 0.3 * s, 0.3 * s)
            shield.rotation_euler = (math.radians(-10 + 50 * dn), 0, 0)
            shield_alpha.default_value = 0.6 * (1 - dn)
        else:
            shield.scale = (0, 0, 0)
            shield_alpha.default_value = 0
        shield_alpha.keyframe_insert('default_value', frame=f) if hasattr(shield_alpha, 'keyframe_insert') else None
        for pth in ('location', 'scale', 'rotation_euler'):
            shield.keyframe_insert(pth, frame=f)
        # sparkles around the glowing heart (p03) and the end
        for i, sp in enumerate(sparks):
            on = (a03 <= t < b03 and t > W('dalam') + 0.3) or (a15 <= t < b15)
            ph = (t * 1.3 + i * 0.37) % 1.0
            s = math.sin(math.pi * ph) if on else 0
            sp.location = CAT_A + sp_off[i] + Vector((0, 0, 0.05 * ph))
            sp.scale = (0.004 * s,) * 3
            sp.keyframe_insert('location', frame=f)
            sp.keyframe_insert('scale', frame=f)


# ================================================================== room pieces (cameras)
W_room = gradient_world('W_room', [(0.0, hexc('#d8c3a6')), (1.0, hexc('#f4e7d4'))], 0.45)
CAT_HEAD = CAT_A + Vector((0, -0.045, 0.27))       # approx head centre (sitting cat, neutral)
CAT_EYES = CAT_A + Vector((0, -0.095, 0.27))


def room_piece(name, lens, fstop, fn, extra=()):
    cam, f0, f1, D, sc = piece(name, [C_room, C_fx, C_her] + list(extra), W_room, lens=lens, fstop=fstop)
    cam_bake(cam, name, fn)


HOOK_LOC = CAT_HEAD + Vector((0.035, -0.5, 0.03))
HOOK_TGT = CAT_HEAD + Vector((0, 0, -0.025))


def cam_hook(t, D, tg):
    k = ease_io(t / D)
    loc = HOOK_LOC + Vector((0, 0.12 * k, 0))
    return loc, HOOK_TGT + Vector((0, 0, 0.005 * k)), 0.0, (CAT_EYES - loc).length


def cam_sleep(t, D, tg):
    k = ease_io(t / D)
    loc = CAT_HEAD + Vector((0.08, -0.55 + 0.06 * k, 0.06))
    return loc, CAT_HEAD + Vector((0.04, 0, 0.05)), math.radians(-3), (CAT_EYES - loc).length


def cam_msg(t, D, tg):
    k = ease_io(t / D)
    loc = CAT_HEAD + Vector((-0.03 + 0.04 * k, -0.62 + 0.08 * k, 0.03 + 0.04 * k))
    tgt = CAT_HEAD + Vector((0.025 * k, -0.1, 0.04 * k))
    foc = (CAT_EYES - loc).length
    return loc, tgt, 0.0, foc


def cam_owner(t, D, tg):
    """behind the cat, looking up at her face"""
    k = ease_io(t / D)
    tgt = HER_EYE_W + Vector((0, 0.03, -0.04))
    loc = CAT_A + Vector((0.16 - 0.03 * k, 0.32, 0.36 + 0.02 * k))
    return loc, tgt, 0.0, (HER_EYE_W - loc).length


def cam_back(t, D, tg):
    """her point of view (just beside her cheek), cat blinks back"""
    k = ease_io(t / D)
    loc = HER_EYE_W + Vector((0.2 - 0.03 * k, -0.06 + 0.06 * k, -0.05))
    return loc, CAT_HEAD + Vector((0, 0, 0.0)), 0.0, (CAT_EYES - loc).length


def cam_guard(t, D, tg):
    k = ease_io(t / D)
    loc = CAT_HEAD + Vector((-0.05 + 0.03 * k, -0.62 + 0.12 * k, 0.0))
    return loc, CAT_HEAD + Vector((0, 0, -0.04)), 0.0, (CAT_EYES - loc).length


def cam_trust(t, D, tg):
    k = ease_io(t / D)
    tgt = CAT_HEAD.lerp(HER_EYE_W, 0.3) + Vector((0, 0.06, -0.05))
    loc = tgt + Vector((1.0 - 0.08 * k, 0.1, 0.04))
    return loc, tgt, 0.0, (CAT_HEAD - loc).length


def cam_end(t, D, tg):
    """eases into the exact p01 start framing for the loop"""
    k = ease_io(t / D)
    a = cam_hook(0, 1, 0)
    loc0 = HOOK_LOC + Vector((-0.05, -0.12, 0.0))
    loc = loc0.lerp(a[0], k)
    return loc, a[1], 0.0, (CAT_EYES - loc).length


def build_room_pieces():
    room_piece('p01_hook', 50, 2.4, cam_hook)
    room_piece('p02_sleep', 50, 2.4, cam_sleep)
    room_piece('p03_msg', 45, 2.8, cam_msg)
    room_piece('p06_owner', 50, 2.0, cam_owner)
    room_piece('p07_back', 45, 2.8, cam_back)
    room_piece('p14_guard', 45, 2.4, cam_guard)
    room_piece('p15_trust', 40, 3.2, cam_trust)
    room_piece('p16_end', 50, 2.4, cam_end)


# ================================================================== LAB (p04, p05)
def build_lab():
    W_lab = gradient_world('W_lab', [(0.0, hexc('#bfe6ea')), (1.0, hexc('#eefafa'))], 0.7)
    tab = mat_principled('M_labtab', hexc('#f5f1ea'), 0.5)
    plane_obj('lab_floor', C_lab, tab, 10, 10, LB, rot=(0, 0, 0))
    plane_obj('lab_back', C_lab, mat_principled('M_labback', hexc('#a8dcd9'), 0.9), 10, 6, LB + Vector((0, 1.2, 2)))
    txm = mat_principled('M_2020', hexc('#ff8a3d'), 0.35, emit=hexc('#ff7a2a'), emit_str=0.25, coat=0.5)
    yr = text3d('t2020', C_lab, '2020', 0.42, txm, LB + Vector((0, 0.1, 0.5)), extrude=0.06, bevel=0.012)
    # p05: journal, UK flag on a stand, magnifier, cat paw prints
    jr = box('journal', C_lab, img_mat('M_journal', ASSETS / 'journal.png', rough=0.5), LB + Vector((0.12, -0.05, 0.012)),
             (0.22, 0.3, 0.02), rot=(0, 0, math.radians(-8)))
    jr.data = jr.data.copy()
    # UV: map top face to the full image
    me = jr.data
    uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (v.x / 1.0 + 0.5, v.y / 1.0 + 0.5) if poly.normal.z > 0.5 else (0.02, 0.98)
    pole = mat_principled('M_pole', hexc('#d8d8d8'), 0.3, metal=0.9)
    flag_root = bpy.data.objects.new('flag_root', None)
    C_lab.objects.link(flag_root)
    flag_root.location = LB + Vector((-0.2, 0.08, 0.0))
    mo('flag_base', cyl_mesh('fb_me', 0.04, 0.02, 32), C_lab, pole, (0, 0, 0.01)).parent = flag_root
    mo('flag_pole', cyl_mesh('fp_me', 0.005, 0.36, 16), C_lab, pole, (0, 0, 0.19)).parent = flag_root
    fl = plane_obj('flag', C_lab, img_mat('M_uk', ASSETS / 'uk_flag.png', rough=0.8), 0.2, 0.1, (0.103, 0, 0.31))
    fl.parent = flag_root
    fl.data = fl.data.copy()
    add_mod(fl, 'SUBSURF', levels=3, render_levels=3, subdivision_type='SIMPLE')
    wv = add_mod(fl, 'WAVE', height=0.008, width=0.08, speed=0.04, use_x=True, use_y=False, start_position_x=-0.1)
    # magnifier
    mg = bpy.data.objects.new('magnifier', None)
    C_lab.objects.link(mg)
    ring = mo('mag_ring', bpy.data.meshes.new('mr'), C_lab, mat_principled('M_magr', hexc('#30343c'), 0.3, metal=0.5))
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, segments=48, radius=0.06)
    bm.to_mesh(ring.data)
    bm.free()
    ring.modifiers.new('sk', 'SKIN')
    ring.data.skin_vertices[0].data.foreach_set('radius', [0.006, 0.006] * len(ring.data.vertices))
    add_mod(ring, 'SUBSURF', levels=1, render_levels=2)
    ring.parent = mg
    lens_m = mat_principled('M_lens', hexc('#e8f6ff'), 0.02, transmission=1.0, ior=1.5)
    lens = mo('mag_lens', cyl_mesh('ml_me', 0.058, 0.006, 48), C_lab, lens_m)
    lens.parent = mg
    hd = box('mag_handle', C_lab, mat_principled('M_magh', hexc('#7a4a2a'), 0.5), (0.11, 0, 0), (0.1, 0.018, 0.012),
             bevel=0.004)
    hd.parent = mg
    # little 'cat + human' figures (blink study diorama): two capsule people + paw sign
    new_light('lab_key', C_lab, 'AREA', 60, hexc('#fff4e6'), LB + Vector((-0.6, -1.0, 1.4)), 1.4, target=LB + Vector((0, 0, 0.2)))
    new_light('lab_fill', C_lab, 'AREA', 25, hexc('#dff1ff'), LB + Vector((0.8, -0.6, 0.7)), 1.2, target=LB + Vector((0, 0, 0.2)))
    new_light('lab_rim', C_lab, 'AREA', 40, hexc('#ffffff'), LB + Vector((0.3, 0.8, 1.0)), 1.0, target=LB + Vector((0, 0, 0.3)))
    a4, b4 = pfr('p04_year')
    a5, b5 = pfr('p05_study')
    t_flag = W('inggris') - 0.1
    t_jr = W('terbit') - 0.15
    for f in range(frames('p04_year')[0], frames('p05_study')[1]):
        t = f / FPS
        s = pop(t, a4 + 0.05, 0.45) if t < b4 else 0
        yr.scale = (s, s, s)
        yr.rotation_euler = (math.pi / 2, 0, math.radians(8 * math.sin(t * 2.0)))
        yr.keyframe_insert('scale', frame=f)
        yr.keyframe_insert('rotation_euler', frame=f)
        s = pop(t, t_flag, 0.4) if t >= a5 else 0
        flag_root.scale = (s, s, s)
        flag_root.keyframe_insert('scale', frame=f)
        # journal drops in
        k = clamp((t - t_jr) / 0.45)
        drop = 0.5 * (1 - ease_out_back(k, 1.2)) if t >= t_jr else 2.0
        jr.location = LB + Vector((0.12, -0.05, 0.012 + max(0, drop)))
        jr.rotation_euler = (0, 0, math.radians(-8 - 30 * (1 - min(1, k * 1.2))))
        jr.keyframe_insert('location', frame=f)
        jr.keyframe_insert('rotation_euler', frame=f)
        # magnifier glides over the journal after it lands
        mk = smooth(ramp(t, t_jr + 0.6, b5 - 0.2))
        mg.location = LB + Vector((lerp(0.35, 0.14, mk), lerp(-0.25, -0.02, mk), 0.07))
        mg.rotation_euler = (0, 0, math.radians(-30))
        mg.keyframe_insert('location', frame=f)
        mg.keyframe_insert('rotation_euler', frame=f)
        s = pop(t, a5 + 0.1, 0.3)
        mg.scale = (s, s, s)
        mg.keyframe_insert('scale', frame=f)
    cam, f0, f1, D, sc = piece('p04_year', [C_lab], W_lab, lens=40, fstop=5.6, bloom=0.3)
    c = LB + Vector((0, 0.1, 0.5))
    cam_bake(cam, 'p04_year', lambda t, D, tg: (c + Vector((0.08 - 0.08 * ease_io(t / D), -1.95 + 0.2 * ease_io(t / D), 0.05)),
                                                c, 0.0, None))
    cam, f0, f1, D, sc = piece('p05_study', [C_lab], W_lab, lens=40, fstop=4.0, bloom=0.3)

    def cf(t, D, tg):
        k = ease_io(t / D)
        tgt = LB + Vector((lerp(-0.18, 0.1, smooth(ramp(tg, t_jr - 0.3, t_jr + 0.4))), lerp(0.08, -0.04, k), lerp(0.24, 0.04, smooth(ramp(tg, t_jr - 0.3, t_jr + 0.4)))))
        loc = LB + Vector((lerp(-0.05, 0.15, k), lerp(-0.95, -0.62, k), lerp(0.42, 0.66, k)))
        return loc, tgt, 0.0, None

    cam_bake(cam, 'p05_study', cf)


# ================================================================== GARDEN (p08 - p13)
C_gfx = new_coll('FX_garden', L)


def build_garden():
    W_gar = gradient_world('W_gar', [(0.0, hexc('#bfe3ff')), (0.5, hexc('#8ec9ff')), (1.0, hexc('#5aa8f0'))], 0.9)
    grass = mat_principled('M_grass', hexc('#6fae4a'), 0.85)
    plane_obj('gar_ground', C_gar, grass, 30, 30, G, rot=(0, 0, 0))
    # wall: brick-ish procedural
    bw = new_mat('M_brick')
    tt = NT(bw)
    bs = tt.n('ShaderNodeBsdfPrincipled')
    br = tt.n('ShaderNodeTexBrick')
    br.inputs['Color1'].default_value = hexc('#c9714f')
    br.inputs['Color2'].default_value = hexc('#b65f42')
    br.inputs['Mortar'].default_value = hexc('#e8dccb')
    br.inputs['Scale'].default_value = 6.0
    br.inputs['Mortar Size'].default_value = 0.015
    tc = tt.n('ShaderNodeTexCoord')
    tt.l(tc.outputs['Object'], br.inputs['Vector'])
    tt.l(br.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.85
    tt.l(bs.outputs[0], tt.out.inputs['Surface'])
    bw = mat_principled('M_gwall', hexc('#e2c39c'), 0.85)
    wall = box('gar_wall', C_gar, bw, G + Vector((0.3, 0.12, WALL_TOP / 2 - 0.02)), (4.0, 0.25, WALL_TOP - 0.04))
    wall.data = wall.data.copy()
    cap = box('gar_wallcap', C_gar, mat_principled('M_cap', hexc('#d9d2c5'), 0.7), G + Vector((0.3, 0.12, WALL_TOP - 0.02)),
              (4.1, 0.3, 0.04), bevel=0.01)
    # hedge + tree behind the wall
    hedge = mat_principled('M_hedge', hexc('#3f7f3a'), 0.8)
    rnd = random.Random(11)
    for i in range(22):
        x = -2 + 4.5 * i / 21
        o = mo(f'hedge{i}', ICO, C_gar, hedge, G + Vector((x, 1.5 + rnd.uniform(-0.1, 0.1), 0.9 + rnd.uniform(-0.1, 0.2))),
               scale=0.45 + rnd.uniform(0, 0.15))
    trunk = mat_principled('M_trunk', hexc('#6b4a33'), 0.8)
    mo('tree_trunk', cyl_mesh('tt_me', 0.12, 3.0, 24, r2=0.08), C_gar, trunk, G + Vector((-1.4, 2.2, 1.5)))
    for i in range(9):
        a = i / 9 * 2 * math.pi
        mo(f'crown{i}', ICO, C_gar, mat_principled(f'M_crown{i % 2}', hexc('#4d9a45' if i % 2 else '#5fae52'), 0.8),
           G + Vector((-1.4 + 0.7 * math.cos(a), 2.2 + 0.4 * math.sin(a), 3.2 + rnd.uniform(-0.3, 0.4))),
           scale=0.8 + rnd.uniform(0, 0.3))
    for i in range(16):
        c = ('#ff7aa2', '#ffd34d', '#ffffff', '#c38bff')[i % 4]
        mo(f'flower{i}', ICO, C_gar, mat_principled(f'M_fl{i % 4}', hexc(c), 0.6),
           G + Vector((-1.6 + 3.8 * rnd.random(), -0.15 - 0.1 * rnd.random(), 0.04 + 0.08 * rnd.random())), scale=0.025)
    sun = new_light('gar_sun', C_gar, 'SUN', 4.0, hexc('#fff0d8'), G + Vector((0, 0, 5)), 0.03)
    sun.rotation_euler = Euler((math.radians(45), 0, math.radians(-35)))
    new_light('gar_fill', C_gar, 'AREA', 60, hexc('#dbeaff'), G + Vector((0.6, -1.6, 1.8)), 2.0, target=G + Vector((0.2, 0, 1.2)))
    new_light('gar_catkey', C_gar, 'AREA', 25, hexc('#fff3e0'), G + Vector((0.6, -0.6, 1.7)), 0.6, target=CATG_SPOT + Vector((0, 0, 0.25)))
    new_light('gar_guykey', C_gar, 'AREA', 30, hexc('#fff1e0'), GUY_EYE_W + Vector((0.35, 0.7, 0.25)), 0.8, target=GUY_EYE_W)
    # red 'threat' light for the stare + warning sign
    red = new_light('gar_red', C_gar, 'AREA', 0.0, hexc('#ff2a2a'), GUY_EYE_W + Vector((0.3, 0.6, 0.2)), 0.6, target=GUY_EYE_W)
    warn = plane_obj('warn', C_gfx, img_mat('M_warn', ASSETS / 'warning.png', emit=0.6, alpha=True), 0.12, 0.12, (0, 0, 0))
    qm = text3d('qmark', C_gfx, '?', 0.09, mat_principled('M_q', hexc('#ffffff'), 0.4, emit=hexc('#ffffff'), emit_str=0.4),
                (0, 0, 0), extrude=0.008, bevel=0.003)
    for f in range(frames('p08_stranger')[0], frames('p13_threat')[1]):
        t = f / FPS
        red.data.energy = 35 * smooth(ramp(t, a12, a12 + 0.6)) if t >= a12 else 0.0
        red.data.keyframe_insert('energy', frame=f)
        s = pop(t, a13 + 0.08, 0.25) if t >= a13 else 0
        warn.scale = (s, s, s)
        warn.location = CATG_SPOT + Vector((0.0, -0.06, 0.45 + 0.01 * math.sin(t * 12)))
        warn.rotation_euler = (math.pi / 2, 0, math.radians(yaw_to(CATG_SPOT, GUY_EYE_W) * 0.6 + 6 * math.sin(t * 20)))
        for p_ in ('scale', 'location', 'rotation_euler'):
            warn.keyframe_insert(p_, frame=f)
        s = pop(t, a08 + 1.0, 0.3) if a08 <= t < b08 else 0
        qm.scale = (s, s, s)
        qm.location = CATG_FAR + Vector((0.05, -0.05, 0.44 + 0.01 * math.sin(t * 4)))
        qm.rotation_euler = (math.pi / 2, 0, math.radians(-20 + 10 * math.sin(t * 3)))
        for p_ in ('scale', 'location', 'rotation_euler'):
            qm.keyframe_insert(p_, frame=f)
    return W_gar


def build_garden_pieces(W_gar):
    colls = [C_gar, C_gfx, C_guy]
    CG_HEAD_FAR = CATG_FAR + Vector((0, 0, 0.27))
    CG_HEAD = CATG_SPOT + Vector((0, 0, 0.27))

    def p08(t, D, tg):
        k = ease_io(t / D)
        tgt = Vector((G.x + 0.4, -0.15, 1.3))
        loc = Vector((G.x + lerp(1.55, 1.4, k), 0.62, 1.5))
        return loc, tgt, 0.0, (CG_HEAD_FAR - loc).length

    def p09(t, D, tg):
        k = ease_io(t / D)
        x = lerp(CATG_FAR.x - 0.05, CATG_SPOT.x + 0.1, k)
        tgt = Vector((x - 0.15, -0.1, WALL_TOP + 0.2))
        loc = Vector((x + 0.6, 0.75, WALL_TOP + 0.45))
        return loc, tgt, 0.0, (Vector((x, 0, WALL_TOP + 0.2)) - loc).length

    def p10(t, D, tg):
        k = ease_io(t / D)
        loc = GUY_EYE_W + Vector((0.18 - 0.04 * k, 0.5 - 0.08 * k, -0.2))
        return loc, GUY_EYE_W + Vector((0, 0, -0.05)), 0.0, (GUY_EYE_W - loc).length

    def p11(t, D, tg):
        k = ease_io(t / D)
        d = (GUY_EYE_W - CG_HEAD).normalized()
        loc = CG_HEAD + d * (0.5 - 0.1 * k) + Vector((0.04, 0, -0.06))
        return loc, CG_HEAD + Vector((0, 0, -0.01)), 0.0, (CG_HEAD - loc).length - 0.06

    E12 = eye_at(guy, frames('p12_stare')[0] + 10)

    def p12(t, D, tg):
        k = ease_io(t / D)
        loc = E12 + Vector((0.0, 0.42 - 0.12 * k, -0.02))
        return loc, E12, 0.0, (E12 - loc).length - 0.01

    def p13(t, D, tg):
        k = ease_out(clamp(t / 0.4), 3)
        d = (GUY_EYE_W - CG_HEAD).normalized()
        loc = CG_HEAD + d * (0.45 - 0.06 * k) + Vector((0.08, 0, -0.04))
        return loc + shake(t, 0.004 * k, 25), CG_HEAD + Vector((0.0, 0, 0.03)), 0.0, (CG_HEAD - loc).length - 0.06

    for name, lens, fs, fn in (('p08_stranger', 35, 4.0, p08), ('p09_walk', 40, 4.0, p09), ('p10_sblink', 60, 2.4, p10),
                               ('p11_catpov', 50, 2.4, p11), ('p12_stare', 70, 2.4, p12), ('p13_threat', 35, 2.8, p13)):
        cam, f0, f1, D, sc = piece(name, colls, W_gar, lens=lens, fstop=fs)
        cam_bake(cam, name, fn)


def eye_at(h, f):
    bpy.context.window_manager  # noqa
    LIB.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    eo = next(o for o in h.objs if o.name.endswith('high-poly'))
    ev = eo.evaluated_get(dg)
    me = ev.to_mesh()
    c = sum((ev.matrix_world @ v.co for v in me.vertices), Vector()) / len(me.vertices)
    ev.to_mesh_clear()
    return c


# ================================================================== build all
key_cats()
key_humans()
build_room_fx()
build_room_pieces()
build_lab()
_wg = build_garden()
build_garden_pieces(_wg)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'project.blend'))
print('BUILD OK', [s.name for s in bpy.data.scenes])
