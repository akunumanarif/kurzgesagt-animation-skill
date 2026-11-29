"""Build 'Kedutan' (needs the MPFB extension -> run WITHOUT --factory-startup):
  blender -b -P kedutan/scripts/01_build.py
Sets: face (her, bright room) | xray (orbicularis oculi + facial nerve) | fiber (muscle fibres contracting)
      desk (night desk: triggers) | cal (calendar weeks) | clinic (doctor checks her eye)
Each piece = one scene. Character animation is a function of GLOBAL time; rig placement keyed per frame.
"""
import sys, math, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE.parents[1] / 'nguap' / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE.parents[1] / 'kinesin' / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE / 'lib'))                 # kedutan timeline shadows the others
import bpy
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
from bu import *
from sets2 import gradient_world, rim_glow_mat
from sets_b import text_obj
from humans import Human, xray_mat, xray_copy, recolor_material
import kin as K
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


def t_of(f, f0):
    return (f - f0) / FPS


def set_at(f):
    for p in PL:
        if p['f0'] <= f < p['f1']:
            return p['set']
    return PL[-1]['set']


def make_scene(name, colls, world, cam, bloom=0.35, threshold=1.6, mb=0.0, samples=32, exposure=0.0):
    sc = bpy.data.scenes.new(name)
    setup_scene(sc, samples, motion_blur=mb > 0, mb_shutter=max(mb, 0.01))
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


def cam_bake(cam, f0, f1, fn):
    for f in range(f0, f1 + 1):
        loc, tgt, roll, foc = fn(t_of(f, f0), f)
        key_cam(cam, f, loc, tgt, roll, foc)


def piece(name, colls, world, lens=50, fstop=4.0, clip=(0.01, 1000), **kw):
    cam = new_camera('CAM_' + name, cams, lens=lens, fstop=fstop, clip=clip)
    sc = make_scene(name, colls, world, cam, **kw)
    f0, f1 = frames(name)
    return cam, f0, f1, (f1 - f0) / FPS, sc


def pfr(name):
    a, b = frames(name)
    return a / FPS, b / FPS


def emit_node(m):
    return next(n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeEmission')


def mo(name, me, coll, mat, loc=(0, 0, 0), scale=1.0, rot=(0, 0, 0)):
    o = mesh_obj(name, me, coll, mat, loc=loc, scale=scale)
    o.rotation_euler = rot
    return o


_CUBE = None


def box(name, coll, mat, center, size, rot=(0, 0, 0)):
    global _CUBE
    _CUBE = _CUBE or cube_mesh('unit_cube', 1.0)
    o = mesh_obj(name, _CUBE, coll, mat, loc=center)
    o.scale = Vector(size)
    o.rotation_euler = rot
    return o


def catmull(pts, per=8):
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(per):
            t = j / per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def along(pts, k):
    """point at fraction k of a polyline (by length)"""
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    tot = sum(seg)
    d = clamp(k) * tot
    for i, s in enumerate(seg):
        if d <= s or i == len(seg) - 1:
            return pts[i].lerp(pts[i + 1], d / s if s > 0 else 0)
        d -= s
    return pts[-1]


def pop(t, t0, d=0.35):
    """0 -> overshoot -> 1 scale for items appearing at t0"""
    if t < t0:
        return 0.0
    return ease_out_back(min(1.0, (t - t0) / d), 1.8)


def img_mat(name, path, emit=0.0, rough=0.7):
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
    t.l(b.outputs[0], t.out.inputs['Surface'])
    return m


def plane_obj(name, coll, mat, w, h, loc, rot=(math.pi / 2, 0, 0), pivot_top=False):
    me = bpy.data.meshes.new(name + '_me')
    y0, y1 = (-h, 0.0) if pivot_top else (-h / 2, h / 2)
    me.from_pydata([(-w / 2, y0, 0), (w / 2, y0, 0), (w / 2, y1, 0), (-w / 2, y1, 0)], [], [(0, 1, 2, 3)])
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
    """puffy heart: filled outline -> extrude -> bevel + subdivision (no curve-bevel spikes at the cusps)"""
    import bmesh
    bm = bmesh.new()
    n = 96
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n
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


# ================================================================== HER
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
HEART_ME = heart_mesh()
HEART_M = mat_principled('M_heart', hexc('#ff4f8b'), 0.25, emit=hexc('#ff3f7f'), emit_str=0.35, coat=0.6)
SPARK_M = mat_emission('M_sparkle', hexc('#fff0b0'), 9.0)
ICO = ico_mesh('ico_me', 2, 1.0)
E0 = her.eyes.copy()
M0 = her.rig.matrix_world.copy()
_eo = next(o for o in her.objs if o.name.endswith('high-poly'))
_ec = [_eo.matrix_world @ v.co for v in _eo.data.vertices if (_eo.matrix_world @ v.co).x > 0]
EL = sum(_ec, Vector()) / len(_ec)                    # her LEFT eye (+x), the twitching one
HC = Vector((0, -0.05, 1.43))                         # head centre (rest)
DESK = Vector((60, 0, 0))
DESK_DROP = 0.30
CLIN = Vector((-60, 0, 0))

# ---- skin raycast (rest pose, before any keying)
_dg = bpy.context.evaluated_depsgraph_get()
_bev = her.body.evaluated_get(_dg)
_me = _bev.to_mesh()
BVH = BVHTree.FromPolygons([her.body.matrix_world @ v.co for v in _me.vertices], [p.vertices[:] for p in _me.polygons])
_bev.to_mesh_clear()


def skin(p, inset=0.0015, center=HC):
    """project p radially (from the head centre) onto the outer skin, then push 'inset' inward"""
    d = (p - center).normalized()
    o = center + d * 0.35
    hit = BVH.ray_cast(o, -d, 0.6)
    if hit[0] is None:
        return p
    return hit[0] - d * inset


FACE_KEYS = ['browInnerUp', 'browDownLeft', 'browDownRight', 'browOuterUpLeft', 'browOuterUpRight',
             'eyeSquintLeft', 'eyeSquintRight', 'eyeBlinkLeft', 'eyeBlinkRight', 'eyeWideLeft', 'eyeWideRight',
             'cheekSquintLeft', 'cheekSquintRight', 'mouthSmileLeft', 'mouthSmileRight', 'mouthFrownLeft',
             'mouthFrownRight', 'mouthPressLeft', 'mouthPressRight', 'jawOpen', 'noseSneerLeft', 'mouthLeft',
             'eyeLookDownLeft', 'eyeLookDownRight', 'mouthShrugLower']
NEUTRAL = {}
CURIOUS = dict(browInnerUp=0.25, browDownLeft=0.35, mouthPressLeft=0.25, mouthPressRight=0.1, mouthLeft=0.15)
ANNOYED = dict(browDownLeft=0.55, browDownRight=0.3, mouthFrownLeft=0.3, mouthFrownRight=0.15, mouthPressLeft=0.35,
               mouthPressRight=0.2)
TIRED = dict(eyeBlinkLeft=0.38, eyeBlinkRight=0.38, browInnerUp=0.35, mouthFrownLeft=0.2, mouthFrownRight=0.2,
             eyeLookDownLeft=0.25, eyeLookDownRight=0.25)
YAWN = dict(TIRED, jawOpen=0.75, eyeBlinkLeft=0.75, eyeBlinkRight=0.75, browInnerUp=0.6, eyeSquintLeft=0.4,
            eyeSquintRight=0.4)
WIRED = dict(eyeWideLeft=0.75, eyeWideRight=0.75, browInnerUp=0.45, browOuterUpLeft=0.55, browOuterUpRight=0.55,
             mouthSmileLeft=0.3, mouthSmileRight=0.3)
SCREEN = dict(eyeSquintLeft=0.35, eyeSquintRight=0.35, eyeBlinkLeft=0.2, eyeBlinkRight=0.2, browDownLeft=0.2,
              browDownRight=0.2, mouthPressLeft=0.2, mouthPressRight=0.2)
STRESS = dict(browDownLeft=0.6, browDownRight=0.6, browInnerUp=0.45, mouthFrownLeft=0.55, mouthFrownRight=0.55,
              mouthPressLeft=0.4, mouthPressRight=0.4, mouthShrugLower=0.3)
SMILE = dict(mouthSmileLeft=0.6, mouthSmileRight=0.6, cheekSquintLeft=0.35, cheekSquintRight=0.35,
             eyeSquintLeft=0.2, eyeSquintRight=0.2, browInnerUp=0.15)
CONCERN = dict(browInnerUp=0.55, mouthPressLeft=0.25, mouthPressRight=0.25)
OPEN_EYES = dict(eyeWideLeft=0.3, eyeWideRight=0.3, browOuterUpLeft=0.2, browOuterUpRight=0.2)


def blend(a, b, k):
    return {x: lerp(a.get(x, 0.0), b.get(x, 0.0), k) for x in set(a) | set(b)}


# ---- twitch schedule: (start, duration, amplitude, zone)
p06a, p06b = pfr('p06_rogue')
ROGUE = [p06a + 0.45 + i * 0.72 + (0.12 if i % 2 else 0) for i in range(6)]     # spontaneous pulses spawn
ROGUE_TRAVEL = 0.38
TW = [(0.35, 0.75, 1.0, 'eye'), (1.45, 0.55, 0.9, 'eye'), (2.35, 0.8, 1.0, 'eye'), (3.55, 0.6, 0.9, 'eye'),
      (W('korsleting') - 0.05, 0.9, 1.0, 'eye'), (4.9, 0.4, 0.6, 'eye'),
      (pfr('p05_tired')[0] + 1.25, 0.3, 0.35, 'eye')]
TW += [(r + ROGUE_TRAVEL, 0.36, 0.9, 'eye') for r in ROGUE]
_a8 = pfr('p08_twitch')[0]
TW += [(_a8 + 0.2, 0.6, 1.0, 'eye'), (_a8 + 1.05, 0.9, 1.0, 'eye'), (_a8 + 2.15, 0.45, 0.8, 'eye')]
TW += [(pfr('p09_desk')[0] + 1.1, 0.4, 0.6, 'eye'), (pfr('p11_coffee')[0] + 0.7, 0.5, 0.8, 'eye'),
       (pfr('p12_screen')[0] + 0.9, 0.5, 0.7, 'eye'), (pfr('p13_stress')[0] + 0.6, 0.45, 0.8, 'eye')]
_a14 = pfr('p14_good')[0]
TW += [(_a14 + 0.3, 0.55, 0.85, 'eye'), (_a14 + 1.5, 0.45, 0.5, 'eye'), (_a14 + 2.7, 0.3, 0.22, 'eye')]
_a16 = pfr('p16_spread')[0]
TW += [(_a16 + 0.1, 0.7, 1.0, 'eye'), (_a16 + 0.9, 0.6, 0.9, 'eye')]
TW += [(W('merembet') + 0.05 + i * 0.55, 0.42, 1.0, 'spread') for i in range(4)]
TW += [(_a16 + 1.7 + i * 0.5, 0.35, 0.8, 'eye') for i in range(3)]
TW += [(pfr('p17_doctor')[0] + 1.3, 0.35, 0.45, 'eye')]
BLINKS = [5.6, 9.0, 14.2, 27.9, 29.9, 37.3, 40.2, 42.9, 48.9]
MENUTUP = W('menutup')
P04_PULSES = [pfr('p04_nerve')[0] + 0.35, pfr('p04_nerve')[0] + 1.35]
P04_TRAVEL = 0.55
WINK = R(19)['s'] + 0.25


def tw_v(t, zone='eye'):
    v = 0.0
    for t0, d, a, z in TW:
        if z == zone and t0 <= t <= t0 + d:
            u = (t - t0) / d
            env = max(0.0, math.sin(math.pi * u)) ** 0.6
            fl = 0.5 - 0.5 * math.cos(2 * math.pi * 11.0 * (t - t0))
            v = max(v, a * env * fl)
    return v


def blink_k(t, d=0.17):
    v = 0.0
    for b in BLINKS + [p + P04_TRAVEL for p in P04_PULSES]:
        x = (t - b) / d
        if 0 <= x <= 1:
            v = max(v, math.sin(math.pi * x))
    return v


def her_state(t):
    """(expression dict, head (pitch, yaw, roll) degrees)"""
    s = set_at(int(t * FPS))
    a = lambda n: pfr(n)[0]
    head = (0.0, 2.0 * math.sin(t * 0.6), 1.5 * math.sin(t * 0.45))
    if t < a('p02_zap'):
        e = CURIOUS
    elif t < a('p07_fiber'):
        e = blend(NEUTRAL, CURIOUS, 0.3)
    elif t < a('p09_desk'):
        e = ANNOYED
    elif t < a('p10_sleep'):
        e = TIRED
        head = (6.0, 0, 2.0)
    elif t < a('p11_coffee'):
        k = math.sin(math.pi * clamp((t - a('p10_sleep') + 0.15) / 1.0))
        e = blend(TIRED, YAWN, k)
        head = (-10.0 * k, 0, 4 * k)
    elif t < a('p12_screen'):
        e = WIRED
        head = (shake(t, 1.0, 14.0, 3)[0] * 2.5, shake(t, 1.0, 13.0, 4)[1] * 2.5, 0)
    elif t < a('p13_stress'):
        e = SCREEN
        head = (4.0, 0, 0)
    elif t < a('p14_good'):
        e = STRESS
        head = (8.0, 0, 3 * math.sin(t * 9))
    elif t < a('p15_weeks'):
        e = blend(NEUTRAL, SMILE, smooth(ramp(t, a('p14_good') + 1.2, a('p14_good') + 3.2)))
    elif t < a('p17_doctor'):
        e = CONCERN
    elif t < a('p18_end'):
        e = OPEN_EYES
        head = (0, 0, 0)
    else:
        e = SMILE
    e = dict(e)
    # twitch layers
    v = tw_v(t, 'eye')
    e['eyeSquintLeft'] = max(e.get('eyeSquintLeft', 0), 0.55 * v)
    e['eyeBlinkLeft'] = e.get('eyeBlinkLeft', 0) + 0.2 * v
    e['cheekSquintLeft'] = max(e.get('cheekSquintLeft', 0), 0.22 * v)
    sv = tw_v(t, 'spread')
    e['cheekSquintLeft'] = max(e['cheekSquintLeft'], 0.7 * sv)
    e['mouthSmileLeft'] = max(e.get('mouthSmileLeft', 0), 0.4 * sv)
    e['noseSneerLeft'] = max(e.get('noseSneerLeft', 0), 0.45 * sv)
    # 'menutup mata kamu': both eyes close slowly
    c = smooth(ramp(t, MENUTUP + 0.05, MENUTUP + 0.4)) * (1 - smooth(ramp(t, MENUTUP + 1.0, MENUTUP + 1.35)))
    b = max(blink_k(t), c)
    for side in ('Left', 'Right'):
        e['eyeBlink' + side] = lerp(e.get('eyeBlink' + side, 0.0), 1.0, b)
    # final wink
    w = math.sin(math.pi * clamp((t - WINK) / 0.55))
    e['eyeBlinkLeft'] = lerp(e.get('eyeBlinkLeft', 0.0), 1.0, w)
    e['cheekSquintLeft'] = max(e['cheekSquintLeft'], 0.5 * w)
    e = {k: clamp(e.get(k, 0.0), 0, 1) for k in FACE_KEYS}
    return e, head


def her_matrix(s):
    if s == 'desk':
        return Matrix.Translation(DESK + Vector((0, 0, -DESK_DROP))) @ M0
    if s == 'clinic':
        return Matrix.Translation(CLIN) @ Euler((0, 0, -math.pi / 2)).to_matrix().to_4x4() @ M0
    return M0.copy()


HUMAN_SETS = ('face', 'xray', 'desk', 'clinic')


def key_her():
    hb = her.pb('head')
    nb = her.pb('neck02')
    for b in (hb, nb):
        b.rotation_mode = 'XYZ'
    for p in PL:
        if p['set'] not in HUMAN_SETS:
            continue
        for f in range(p['f0'], p['f1']):
            t = f / FPS
            e, (pi_, ya, ro) = her_state(t)
            her.key_expr(f, e)
            hb.rotation_euler = (math.radians(pi_) * 0.6, math.radians(ro) * 0.6, math.radians(ya) * 0.6)
            nb.rotation_euler = (math.radians(pi_) * 0.4, math.radians(ro) * 0.4, math.radians(ya) * 0.4)
            hb.keyframe_insert('rotation_euler', frame=f)
            nb.keyframe_insert('rotation_euler', frame=f)
            her.rig.matrix_world = her_matrix(p['set'])
            her.rig.keyframe_insert('location', frame=f)
            her.rig.keyframe_insert('rotation_euler', frame=f)
    for fc in iter_fcurves(her.rig.animation_data.action):
        if fc.data_path in ('location', 'rotation_euler'):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def bone_parent(ob, b, rig=None, Mrig=None):
    rig = rig or her.rig
    Mrig = Mrig if Mrig is not None else M0
    bn = rig.data.bones[b]
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = b
    ob.matrix_parent_inverse = (Mrig @ bn.matrix_local @ Matrix.Translation((0, bn.length, 0))).inverted()


# ================================================================== XRAY geometry (rest coords, built before keying)
C_xr = new_coll('SET_xray', L)
XR = xray_mat('M_xray_skin', color='#8fd0ff', strength=1.25)
xray_copy(her, C_xr, XR, 'xh', ('eyelash', 'eyebrow', 'teeth', 'tongue', 'ponytail'), keep_masks=True)
C_xr.objects.link(her.rig)


def add_spread(m):
    """red 'twitch spreading' glow on the x-ray skin: radius keyed on node 'SPREAD_R'"""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial')
    prev = out.inputs['Surface'].links[0].from_socket
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    dist = nt.nodes.new('ShaderNodeVectorMath')
    dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = EL + Vector((0.01, -0.01, -0.02))
    nt.links.new(geo.outputs['Position'], dist.inputs[0])
    rad = nt.nodes.new('ShaderNodeValue')
    rad.name = 'SPREAD_R'
    rad.outputs[0].default_value = 0.0
    div = nt.nodes.new('ShaderNodeMath')
    div.operation = 'DIVIDE'
    nt.links.new(dist.outputs['Value'], div.inputs[0])
    mx = nt.nodes.new('ShaderNodeMath')
    mx.operation = 'MAXIMUM'
    mx.inputs[1].default_value = 1e-4
    nt.links.new(rad.outputs[0], mx.inputs[0])
    nt.links.new(mx.outputs[0], div.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 1.0
    mr.inputs['From Max'].default_value = 0.55
    nt.links.new(div.outputs[0], mr.inputs['Value'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 160.0
    nt.links.new(geo.outputs['Position'], nz.inputs['Vector'])
    nm = nt.nodes.new('ShaderNodeMapRange')
    nm.inputs['From Min'].default_value = 0.35
    nm.inputs['From Max'].default_value = 0.65
    nm.inputs['To Min'].default_value = 0.35
    nt.links.new(nz.outputs['Fac'], nm.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(mr.outputs[0], mul.inputs[0])
    nt.links.new(nm.outputs[0], mul.inputs[1])
    mul2 = nt.nodes.new('ShaderNodeMath')
    mul2.operation = 'MULTIPLY'
    mul2.inputs[1].default_value = 3.2
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexc('#ff3a3a')
    nt.links.new(mul2.outputs[0], em.inputs['Strength'])
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(prev, add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])
    return rad


SPREAD_R = add_spread(XR)
MUSCLE_M = mat_principled('M_muscle', hexc('#c42a3c'), 0.45, emit=hexc('#ff3348'), emit_str=0.8)
MUSCLE_E = MUSCLE_M.node_tree.nodes[MUSCLE_M['bsdf']].inputs['Emission Strength']
NERVE_M = mat_emission('M_fnerve', hexc('#ffd23f'), 4.0)
NERVE_E = emit_node(NERVE_M).inputs['Strength']
PULSE_M = mat_emission('M_pulse', hexc('#fff6c8'), 14.0)
ARC_M = mat_emission('M_arc', hexc('#bff4ff'), 12.0)
BRAIN_M = rim_glow_mat('M_brain', hexc('#8f7cff'), strength=2.4, power=1.6, inner=0.35)

# orbicularis oculi: concentric fibre rings around her left eye, laid on the skin
RINGS = []
for i in range(11):
    k = i / 10
    rx, rz = lerp(0.0175, 0.040, k), lerp(0.0105, 0.034, k)
    pts = []
    for j in range(72):
        a = 2 * math.pi * j / 72
        p = EL + Vector((rx * math.cos(a) + 0.003 * k, 0, rz * math.sin(a) - 0.002 * k))
        pts.append(skin(p, 0.0012 + 0.0008 * k))
    ob, sp = K.poly_curve(f'oo_ring{i}', C_xr, len(pts), 0.0010 - 0.0002 * k, MUSCLE_M)
    sp.use_cyclic_u = True
    K.set_pts(sp, pts)
    bone_parent(ob, 'head')
    RINGS.append(pts)

# facial nerve (VII): brainstem -> under the ear -> fans out over the face
NV_IN = [Vector((0.012, -0.005, 1.385)), Vector((0.04, -0.01, 1.378))]
NV_TRUNK = NV_IN + [skin(Vector((0.07, -0.035, 1.37)), 0.004), skin(Vector((0.07, -0.05, 1.372)), 0.004)]
BR = {
    'temporal': [skin(Vector((0.072, -0.065, 1.395)), 0.004), skin(Vector((0.066, -0.085, 1.43)), 0.003),
                 skin(EL + Vector((0.03, 0, 0.026)), 0.003), skin(EL + Vector((0.006, 0, 0.034)), 0.002)],
    'zygomatic': [skin(Vector((0.07, -0.07, 1.382)), 0.004), skin(Vector((0.058, -0.095, 1.39)), 0.003),
                  skin(EL + Vector((0.022, 0, -0.024)), 0.003), skin(EL + Vector((0.0, 0, -0.03)), 0.002)],
    'buccal': [skin(Vector((0.066, -0.07, 1.36)), 0.004), skin(Vector((0.05, -0.105, 1.35)), 0.003),
               skin(Vector((0.03, -0.125, 1.345)), 0.003)],
    'mandibular': [skin(Vector((0.064, -0.06, 1.335)), 0.004), skin(Vector((0.05, -0.09, 1.31)), 0.003),
                   skin(Vector((0.028, -0.115, 1.305)), 0.003)],
}
NERVE_PATHS = {}
for name, b in BR.items():
    pts = catmull(NV_TRUNK + b, 8)
    NERVE_PATHS[name] = pts
    ob, sp = K.poly_curve(f'fnerve_{name}', C_xr, len(pts), 0.0016, NERVE_M)
    K.set_pts(sp, pts, [lerp(1.3, 0.5, j / (len(pts) - 1)) for j in range(len(pts))])
    bone_parent(ob, 'head')
EYE_PATHS = [NERVE_PATHS['temporal'], NERVE_PATHS['zygomatic']]
BRAIN = mesh_obj('brain', uv_sphere_mesh('brain_me', 48, 24, 1.0), C_xr, BRAIN_M, loc=Vector((0, -0.045, 1.455)))
BRAIN.scale = (0.058, 0.07, 0.048)
bone_parent(BRAIN, 'head')
# pulses (small glowing beads that travel along the nerve) and arcs ('korsleting')
PULSES = []
for i in range(8):
    o = mesh_obj(f'pulse{i}', ICO, C_xr, PULSE_M, scale=0.0035)
    bone_parent(o, 'head')
    PULSES.append(o)
ARCS = []
for i in range(6):
    ob, sp = K.poly_curve(f'arc{i}', C_xr, 14, 0.0006, ARC_M)
    bone_parent(ob, 'head')
    ARCS.append(sp)

key_her()

# ================================================================== FACE set (bright cosy room behind her)
C_face = new_coll('SET_face', L)
wall_m = mat_principled('M_wall_face', hexc('#f2b994'), 0.85)
plane_obj('face_wall', C_face, wall_m, 9, 6, (0, 2.6, 1.6))
win_m = mat_emission('M_window_day', hexc('#fff3d6'), 3.2)
plane_obj('face_window', C_face, win_m, 1.3, 1.6, (-1.25, 2.55, 1.75))
frame_m = mat_principled('M_frame', hexc('#fffaf2'), 0.5)
for i, (c, s) in enumerate([((-1.25, 2.5, 1.75), (0.05, 0.05, 1.7)), ((-1.25, 2.5, 1.75), (1.4, 0.05, 0.05)),
                            ((-1.92, 2.5, 1.75), (0.06, 0.06, 1.7)), ((-0.58, 2.5, 1.75), (0.06, 0.06, 1.7))]):
    box(f'face_mull{i}', C_face, frame_m, c, s)
shelf_m = mat_principled('M_shelf', hexc('#fff4e6'), 0.6)
box('face_shelf', C_face, shelf_m, (1.05, 2.45, 1.35), (1.1, 0.25, 0.04))
for i, (x, h, col) in enumerate([(0.65, 0.26, '#2bb3a3'), (0.78, 0.22, '#ffcf4a'), (0.9, 0.3, '#ff6f61'),
                                 (1.02, 0.2, '#6c7cff'), (1.3, 0.14, '#f7f7f7')]):
    box(f'face_book{i}', C_face, mat_principled(f'M_book{i}', hexc(col), 0.5), (x, 2.42, 1.37 + h / 2),
        (0.08, 0.18, h))
pot_m = mat_principled('M_pot', hexc('#e9e2d6'), 0.4)
leaf_m = mat_principled('M_leaf', hexc('#3fa34d'), 0.5)
mo('face_pot', cyl_mesh('pot_me', 0.16, 0.34, 32, 0.12), C_face, pot_m, (1.45, 2.1, 0.75))
mo('face_plant', K.blob_mesh('plant_me', 14, (0.28, 0.2, 0.32), 0.12, 0.2, 5, res=0.03), C_face, leaf_m,
   (1.45, 2.1, 1.12))
bulb_m = mat_emission('M_bulb', hexc('#ffd08a'), 9.0)
for i in range(24):
    x = lerp(-2.3, 2.3, i / 23)
    z = 2.35 - 0.25 * math.sin(math.pi * ((x + 2.3) / 2.3 % 1.0))
    mesh_obj(f'face_bulb{i}', ICO, C_face, bulb_m, loc=(x, 2.45, z), scale=0.025)
new_light('face_key', C_face, 'AREA', 55, hexc('#fff1e0'), E0 + Vector((-0.8, -1.2, 0.6)), 1.0, target=E0)
new_light('face_rim', C_face, 'AREA', 90, hexc('#bfe0ff'), E0 + Vector((0.9, 0.8, 0.4)), 0.8, target=E0)
new_light('face_fill', C_face, 'AREA', 20, hexc('#ffe0c0'), E0 + Vector((0.6, -1.2, -0.3)), 1.2, target=E0)
new_light('face_win', C_face, 'AREA', 140, hexc('#fff3d6'), (-1.25, 2.3, 1.75), 1.4, target=(0, 0, 1.4))
W_face = gradient_world('W_face', [(0.0, hexc('#f3c9a8')), (0.5, hexc('#ffe7cf')), (1.0, hexc('#bfe3f0'))], 0.6)

# hearts ('ada yang kangen') + sparkle bursts
HEARTS = []
for i in range(6):
    o = mesh_obj(f'heart{i}', HEART_ME, C_face, HEART_M, scale=0.0)
    HEARTS.append(o)
SPARKS = [mesh_obj(f'fspark{i}', ICO, C_face, SPARK_M, scale=0.0) for i in range(36)]


def key_hearts():
    t_pop = W('kangen') + 0.3
    a1, b1 = pfr('p01_hook')
    random.seed(4)
    H = []
    for i, o in enumerate(HEARTS):
        a = 2 * math.pi * i / len(HEARTS) + 0.4
        H.append((a, random.uniform(0.17, 0.24), random.uniform(-0.08, 0.14), W('pertanda') - 0.1 + 0.12 * i,
                  t_pop + 0.06 * i))
    burst = []
    for i, o in enumerate(SPARKS):
        burst.append((i % len(HEARTS), Vector((random.uniform(-1, 1), random.uniform(-0.6, 0.6),
                                                random.uniform(-1, 1))).normalized() * random.uniform(0.06, 0.13)))
    end_heart = (WINK + 0.15)
    for f in list(range(0, frames('p01_hook')[1] + 1)) + list(range(*frames('p18_end'))) + [frames('p18_end')[1]]:
        t = f / FPS
        for i, o in enumerate(HEARTS):
            a, r, dz, ta, tp = H[i]
            ang = a + t * 0.7
            pos = E0 + Vector((1.15 * r * math.cos(ang), 0.05, 0.06 + 0.17 * math.sin(ang) + 0.015 * math.sin(t * 3 + i)))
            if t > b1:                                       # ending: one heart rises next to her winking eye
                s = 0.0
                if i == 0:
                    s = 0.032 * pop(t, end_heart, 0.4)
                    pos = EL + Vector((0.07, -0.06, 0.02 + 0.03 * clamp((t - end_heart) / 1.5)))
            else:
                s = 0.03 * pop(t, ta, 0.4)
                if t >= tp:
                    u = (t - tp) / 0.16
                    s = 0.03 * (1 + 0.5 * u) if u < 1 else 0.0
            o.location = pos
            o.rotation_euler = (math.pi / 2, 0, 0.25 * math.sin(t * 2 + i))
            o.scale = (s, s, s)
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('rotation_euler', frame=f)
            o.keyframe_insert('scale', frame=f)
        for j, o in enumerate(SPARKS):
            hi, v = burst[j]
            a, r, dz, ta, tp = H[hi]
            ang = a + tp * 0.7
            c = E0 + Vector((r * math.cos(ang), 0.05 + 0.12 * math.sin(ang), dz))
            u = (t - tp) / 0.5
            if 0 <= u <= 1 and t <= b1:
                o.location = c + v * ease_out(u, 2)
                s = 0.004 * (1 - u)
            else:
                o.location = c
                s = 0.0
            o.scale = (s, s, s)
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('scale', frame=f)


key_hearts()


def face_piece(name, cf, lens=60, fstop=2.8, exposure=0.0):
    cam, f0, f1, D, sc = piece(name, [C_her, C_face], W_face, lens=lens, fstop=fstop, exposure=exposure,
                               bloom=0.35, threshold=1.4)
    cam_bake(cam, f0, f1, lambda t, f: cf(t, f, D))
    return cam


def cf_hook(t, f, D):
    k = smooth(ramp(t, 0.9, 2.3))
    near = EL + Vector((0.035, -0.26, 0.0))
    far = E0 + Vector((0.2, -0.78, -0.02))
    loc = near.lerp(far, k) + Vector((0, -0.04 * t / D, 0))
    tgt = EL.lerp(E0 + Vector((0, 0, -0.01)), k)
    return loc, tgt, 0.0, (loc - tgt).length


def cf_twitch(t, f, D):
    k = ease_io(t / D)
    loc = EL + Vector((lerp(0.12, 0.07, k), lerp(-0.30, -0.22, k), lerp(0.02, 0.01, k)))
    return loc, EL + Vector((0.004, 0, -0.004)), 0.0, (loc - EL).length


def cf_good(t, f, D):
    k = ease_io(t / D)
    loc = E0 + Vector((lerp(-0.32, 0.12, k), lerp(-0.85, -0.68, k), lerp(-0.05, 0.0, k)))
    tgt = E0 + Vector((0, 0, -0.06))
    return loc, tgt, 0.0, (loc - E0).length


def cf_end(t, f, D):
    k = ease_io(t / D)
    loc = E0 + Vector((lerp(0.06, 0.1, k), lerp(-0.72, -0.55, k), 0.0))
    tgt = E0 + Vector((0.02, 0, -0.03))
    return loc, tgt, 0.0, (loc - E0).length


def build_face():
    face_piece('p01_hook', cf_hook, lens=60, fstop=2.8)
    face_piece('p08_twitch', cf_twitch, lens=70, fstop=3.2)
    face_piece('p14_good', cf_good, lens=50, fstop=2.8, exposure=0.15)
    face_piece('p18_end', cf_end, lens=55, fstop=2.8, exposure=0.1)


# ================================================================== XRAY pieces
W_xray = gradient_world('W_xray', [(0.0, hexc('#02060f')), (0.5, hexc('#0a1f40')), (1.0, hexc('#04101f'))], 1.0)


def nerve_level(t):
    """nerve glow: normal 4 -> tired: dim + flicker -> rogue: flicker -> spread: hot"""
    a5, b5 = pfr('p05_tired')
    a6, b6 = pfr('p06_rogue')
    a16, b16 = pfr('p16_spread')
    if a5 <= t < b6:
        k = smooth(ramp(t, a5 + 0.2, a5 + 1.1))
        fl = 0.5 + 0.5 * math.sin(t * 37) * math.sin(t * 13.3)
        return lerp(4.0, 1.1 + 1.6 * fl, k)
    if a16 <= t < b16:
        return 4.0 + 3.0 * tw_v(t, 'spread') + 1.5 * tw_v(t, 'eye')
    return 4.0


def pulse_list(t):
    """active pulses: list of (path, k)"""
    out = []
    a2, b2 = pfr('p02_zap')
    a3, b3 = pfr('p03_name')
    if a3 <= t < b3:                                         # command to close the eye
        t0 = MENUTUP - 0.45
        for j in range(2):
            u = (t - t0 - j * 0.06) / 0.45
            if 0 <= u <= 1:
                out.append((EYE_PATHS[j], u))
    for t0 in P04_PULSES:                                     # normal commands -> blinks
        for j in range(2):
            u = (t - t0 - 0.05 * j) / P04_TRAVEL
            if 0 <= u <= 1:
                out.append((EYE_PATHS[j], u))
    for i, r in enumerate(ROGUE):                             # spontaneous: born mid-nerve, no brain command
        u = (t - r) / ROGUE_TRAVEL
        if 0 <= u <= 1:
            out.append((EYE_PATHS[i % 2], lerp(0.45 + 0.08 * (i % 3), 1.0, u)))
    if a2 <= t < b2:
        u = ((t - a2) * 1.3) % 1.0
        out.append((EYE_PATHS[0], u))
    return out


def arc_on(t):
    a2, b2 = pfr('p02_zap')
    if W('korsleting') - 0.15 <= t < b2:
        return 1.0
    for r in ROGUE:
        if r + ROGUE_TRAVEL - 0.02 <= t <= r + ROGUE_TRAVEL + 0.16:
            return 0.7
    return 0.0


def key_xray():
    xr_frames = sorted({f for p in PL if p['set'] == 'xray' for f in range(p['f0'] - 1, p['f1'] + 1)})
    a16, b16 = pfr('p16_spread')
    rng = random.Random(9)
    for f in xr_frames:
        t = f / FPS
        key_socket(NERVE_E, f, nerve_level(t))
        glow = 0.8 + 5.0 * tw_v(t, 'eye') + 2.5 * tw_v(t, 'spread')
        c = smooth(ramp(t, MENUTUP + 0.05, MENUTUP + 0.4)) * (1 - smooth(ramp(t, MENUTUP + 1.0, MENUTUP + 1.35)))
        glow += 3.0 * c + 2.5 * max(blink_k(t) if pfr('p04_nerve')[0] <= t < pfr('p04_nerve')[1] else 0, 0)
        if arc_on(t):
            glow += 2.0 + 2.0 * rng.random()
        key_socket(MUSCLE_E, f, glow)
        r = 0.0
        if a16 <= t < b16:
            r = lerp(0.03, 0.04, clamp((t - a16) / 0.8)) + 0.025 * smooth(ramp(t, W('merembet'), b16 - 0.2))
        key_socket(SPREAD_R.outputs[0], f, r)
        # brain: bright on commands (p03 menutup, p04), dark while the nerve fires on its own (p06)
        bs = 0.0
        for t0 in P04_PULSES + [MENUTUP - 0.45]:
            bs = max(bs, math.exp(-((t - t0) / 0.18) ** 2))
        BRAIN.scale = Vector((0.058, 0.07, 0.048)) * (1 + 0.06 * bs)
        BRAIN.keyframe_insert('scale', frame=f)
        act = pulse_list(t)
        for i, o in enumerate(PULSES):
            if i < len(act):
                path, k = act[i]
                o.location = along(path, k)
                s = 0.0035
            else:
                o.location = NV_IN[0]
                s = 0.0
            o.scale = (s, s, s)
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('scale', frame=f)
        on = arc_on(t)
        for i, sp in enumerate(ARCS):
            ring = RINGS[rng.randrange(3, 11)]
            j0 = rng.randrange(72)
            span = rng.randint(6, 16)
            pts = []
            for j in range(14):
                p = ring[(j0 + int(span * j / 13)) % 72]
                n = (p - HC).normalized()
                jit = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.003
                pts.append(p + n * 0.002 + jit)
            vis = on > 0 and rng.random() < 0.8 * on + 0.2
            K.set_pts(sp, pts, [1.0 if vis else 0.0] * 14, f)


def xray_piece(name, cf, lens=60, fstop=3.5):
    cam, f0, f1, D, sc = piece(name, [C_xr], W_xray, lens=lens, fstop=fstop, bloom=0.8, threshold=0.75)
    cam_bake(cam, f0, f1, lambda t, f: cf(t, f, D))


NERVE_MID = along(NERVE_PATHS['zygomatic'], 0.5)


def cf_zap(t, f, D):
    k = ease_io(t / D)
    loc = E0 + Vector((lerp(0.25, 0.14, k), lerp(-0.62, -0.34, k), lerp(0.03, 0.01, k)))
    tgt = E0.lerp(EL, k)
    return loc, tgt, 0.0, (loc - EL).length


def cf_name(t, f, D):
    k = ease_io(t / D)
    a = lerp(0.35, -0.15, k)
    loc = EL + Vector((math.sin(a) * 0.2, -math.cos(a) * 0.2, 0.02))
    return loc, EL + Vector((0.004, 0, 0)), 0.0, (loc - EL).length


def cf_nerve(t, f, D):
    k = ease_io(t / D)
    c = Vector((0.05, -0.07, 1.39))
    loc = c + Vector((lerp(0.42, 0.34, k), lerp(-0.25, -0.3, k), lerp(0.08, 0.05, k)))
    return loc, c, 0.0, (loc - c).length


def cf_tired(t, f, D):
    k = ease_io(t / D)
    c = along(NERVE_PATHS['zygomatic'], 0.42)
    loc = c + Vector((lerp(0.26, 0.2, k), lerp(-0.14, -0.16, k), lerp(0.06, 0.04, k)))
    return loc, c, 0.0, (loc - c).length


def cf_rogue(t, f, D):
    k = ease_io(t / D)
    c0 = along(NERVE_PATHS['zygomatic'], 0.55)
    c = c0.lerp(EL + Vector((0.012, 0, -0.005)), smooth(ramp(t, 1.2, 3.4)))
    loc = c + Vector((lerp(0.21, 0.08, k), lerp(-0.14, -0.2, k), lerp(0.04, 0.02, k)))
    return loc, c, 0.0, (loc - c).length


def cf_spread(t, f, D):
    k = ease_io(t / D)
    c = E0 + Vector((0.02, 0, -0.04))
    loc = c + Vector((lerp(0.16, 0.2, k), lerp(-0.42, -0.5, k), lerp(0.01, 0.02, k)))
    return loc, c, 0.0, (loc - c).length


def build_xray():
    key_xray()
    xray_piece('p02_zap', cf_zap, 55, 3.2)
    xray_piece('p03_name', cf_name, 60, 3.5)
    xray_piece('p04_nerve', cf_nerve, 50, 5.0)
    xray_piece('p05_tired', cf_tired, 55, 3.5)
    xray_piece('p06_rogue', cf_rogue, 55, 3.5)
    xray_piece('p16_spread', cf_spread, 50, 4.0)


# ================================================================== FIBER (muscle fibres contracting)
FIB = Vector((0, 0, -300))
C_fib = new_coll('SET_fiber', L)


def fiber_mat():
    m = new_mat('M_fiber')
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = 0.4
    b.inputs['Subsurface Weight'].default_value = 0.3
    b.inputs['Subsurface Radius'].default_value = (0.4, 0.1, 0.1)
    tc = t.n('ShaderNodeTexCoord')
    wv = t.n('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 18.0
    wv.inputs['Distortion'].default_value = 1.2
    wv.inputs['Detail'].default_value = 1.0
    t.l(tc.outputs['Object'], wv.inputs['Vector'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, [(0.0, hexc('#5a0a18')), (0.45, hexc('#b42638')), (0.75, hexc('#ff7b88')), (1.0, hexc('#ffc2c8'))])
    t.l(wv.outputs['Fac'], cr.inputs['Fac'])
    t.l(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Emission Color'].default_value = hexc('#ff4258')
    b.inputs['Emission Strength'].default_value = 0.1
    t.l(b.outputs[0], t.out.inputs['Surface'])
    m['bsdf'] = b.name
    return m


FIBER_M = fiber_mat()
FIBER_E = FIBER_M.node_tree.nodes[FIBER_M['bsdf']].inputs['Emission Strength']
TENDON_M = mat_principled('M_tendon', hexc('#efe6da'), 0.35, coat=0.3)
FNERVE_M = mat_emission('M_fib_nerve', hexc('#ffd23f'), 5.0)
FLEN = 8.0


def build_fiber_set():
    random.seed(21)
    bundle = bpy.data.objects.new('fib_bundle', None)
    C_fib.objects.link(bundle)
    bundle.location = FIB
    fib_me = cyl_mesh('fiber_me', 1.0, 2.0, 40)
    k = 0
    for q in range(-2, 3):
        for r in range(-2, 3):
            s = -q - r
            if max(abs(q), abs(r), abs(s)) > 2:
                continue
            x = 0.95 * (q + r / 2)
            y = 0.95 * (r * math.sqrt(3) / 2)
            rad = random.uniform(0.4, 0.47)
            o = mesh_obj(f'fiber{k}', fib_me, C_fib, FIBER_M, loc=(x, y, random.uniform(-0.15, 0.15)))
            o.scale = (rad, rad, FLEN / 2 * random.uniform(0.95, 1.0))
            o.rotation_euler = (0, 0, random.uniform(0, 6))
            add_mod(o, 'BEVEL', width=0.25, segments=4, limit_method='NONE')
            o.parent = bundle
            k += 1
    ten = []
    tme = K.blob_mesh('tendon_me', 18, (2.1, 2.1, 0.55), 0.55, 0.8, 3, res=0.1)
    for sgn in (1, -1):
        o = mesh_obj(f'tendon{sgn}', tme, C_fib, TENDON_M, loc=FIB + Vector((0, 0, sgn * (FLEN / 2 + 0.5))))
        ten.append((o, sgn, 0.5))
    # motor nerve + end plate on the front fibre
    plate = FIB + Vector((0.0, -1.35, 0.4))
    npts = catmull([FIB + Vector((4.5, -3.0, 4.2)), FIB + Vector((2.8, -2.2, 2.4)), FIB + Vector((1.2, -1.8, 1.2)),
                    plate + Vector((0.2, -0.25, 0.1)), plate], 10)
    ob, sp = K.poly_curve('fib_nerve', C_fib, len(npts), 0.11, FNERVE_M)
    K.set_pts(sp, npts, [lerp(1.0, 0.6, j / (len(npts) - 1)) for j in range(len(npts))])
    for i in range(4):
        a = i * 1.6
        tw = [plate, plate + Vector((0.35 * math.cos(a), -0.05, 0.35 * math.sin(a) - 0.1))]
        ob2, sp2 = K.poly_curve(f'fib_twig{i}', C_fib, 2, 0.06, FNERVE_M)
        K.set_pts(sp2, tw)
    plate_o = mesh_obj('fib_plate', ICO, C_fib, FNERVE_M, loc=plate, scale=0.16)
    pulse = mesh_obj('fib_pulse', ICO, C_fib, PULSE_M, scale=0.0)
    flash = mesh_obj('fib_flash', ICO, C_fib, mat_emission('M_fib_flash', hexc('#fff3b0'), 20.0), loc=plate, scale=0.0)
    lamp = new_light('fib_lamp', C_fib, 'POINT', 0.0, hexc('#ffd88a'), plate + Vector((0, -0.6, 0)), 0.3)
    K.debris(C_fib, 160, FIB, (14, 14, 14), 8, (0.04, 0.12), K.protein_mat('M_fdeb', hexc('#c86a7a'), hexc('#5a1a2a')),
             'fdeb')
    K.glow_specks(C_fib, 90, FIB, (12, 12, 12), 9, '#ffb0b8', 5.0, (0.02, 0.05), 'fspk')
    new_light('fib_key', C_fib, 'AREA', 2500, hexc('#ffe2dc'), FIB + Vector((-6, -8, 6)), 6, target=FIB)
    new_light('fib_rim', C_fib, 'AREA', 3500, hexc('#8fb8ff'), FIB + Vector((7, 6, 3)), 6, target=FIB)
    new_light('fib_fill', C_fib, 'AREA', 600, hexc('#ff9aa8'), FIB + Vector((4, -9, -5)), 6, target=FIB)
    a7, b7 = pfr('p07_fiber')
    k1, k2, lp = W('kontraksi', 1), W('kontraksi', 2), W('lepas')
    arrive = [k1 - 0.06, k2 - 0.06]
    for f in range(frames('p07_fiber')[0] - 1, frames('p07_fiber')[1] + 1):
        t = f / FPS
        c = smooth(ramp(t, k1, k1 + 0.16)) * (1 - smooth(ramp(t, lp, lp + 0.3))) + \
            smooth(ramp(t, k2, k2 + 0.16)) * (1 - smooth(ramp(t, R(9)['e'] - 0.1, R(9)['e'] + 0.35)))
        bundle.scale = (1 + 0.1 * c, 1 + 0.1 * c, 1 - 0.2 * c)
        bundle.keyframe_insert('scale', frame=f)
        for o, sgn, off in ten:
            o.location.z = FIB.z + sgn * (FLEN / 2 * (1 - 0.2 * c) + off)
            o.keyframe_insert('location', frame=f)
        key_socket(FIBER_E, f, 0.1 + 0.55 * c)
        # nerve pulse travel: leaves the top 0.55 s before each contraction
        s, loc = 0.0, npts[0]
        for ar in arrive:
            u = (t - (ar - 0.55)) / 0.55
            if 0 <= u <= 1:
                s, loc = 0.14, along(npts, u)
        pulse.location = loc
        pulse.scale = (s, s, s)
        pulse.keyframe_insert('location', frame=f)
        pulse.keyframe_insert('scale', frame=f)
        fl = max(math.exp(-((t - ar) / 0.08) ** 2) for ar in arrive)
        flash.scale = Vector((1, 1, 1)) * 0.45 * fl
        flash.keyframe_insert('scale', frame=f)
        lamp.data.energy = 400 * fl + 20
        lamp.data.keyframe_insert('energy', frame=f)
    return bundle


def build_fiber():
    build_fiber_set()
    W_fib = K.haze_world('W_fiber', col='#2a0c1c', top='#3a1236', density=0.012, vol_col='#ff9fb0')
    cam, f0, f1, D, sc = piece('p07_fiber', [C_fib], W_fib, lens=32, fstop=5.6, clip=(0.05, 400), bloom=0.6,
                               threshold=1.0)
    plate = FIB + Vector((0.0, -1.35, 0.4))
    k1 = W('kontraksi', 1) - pfr('p07_fiber')[0]

    def cf(t, f):
        k = smooth(ramp(t, 0.1, k1 - 0.05))
        near_loc = plate + Vector((1.6, -2.4, 0.9))
        far_loc = FIB + Vector((4.2, -9.0, 0.8))
        loc = near_loc.lerp(far_loc, k) + Vector((lerp(0, -1.5, ease_io(t / D)), 0, 0))
        tgt = plate.lerp(FIB, k)
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== DESK (night: the triggers)
C_desk = new_coll('SET_desk', L)
wood_m = mat_principled('M_wood', hexc('#9a6a43'), 0.45)
dark_m = mat_principled('M_desk_dark', hexc('#2b2f3a'), 0.6)
alu_m = mat_principled('M_alu', hexc('#b9bec6'), 0.3, metal=0.9)
paper_m = mat_principled('M_paper', hexc('#f6f3ea'), 0.8)
mug_m = mat_principled('M_mug', hexc('#ffffff'), 0.25, coat=0.5)
mug_cols = ['#ff6f61', '#2bb3a3', '#ffcf4a', '#6c7cff']
coffee_m = mat_principled('M_coffee', hexc('#3a1f12'), 0.15)
cloud_m = mat_principled('M_cloud', hexc('#4a4f63'), 0.9)
bolt_m = mat_emission('M_bolt', hexc('#fff59a'), 18.0)
screen_m = mat_emission('M_screen', hexc('#cfe6ff'), 2.2)
SCREEN_E = emit_node(screen_m).inputs['Strength']
DT = DESK + Vector((0, 0, 0.74))                       # desk top centre (her side at y ~ -0.2)
DC = DT + Vector((0, -0.5, 0))


def build_desk_set():
    box('desk_top', C_desk, wood_m, DC + Vector((0, 0, -0.02)), (1.5, 0.7, 0.04))
    box('desk_front', C_desk, wood_m, DC + Vector((0, -0.33, -0.38)), (1.5, 0.03, 0.72))
    for sx in (-1, 1):
        box(f'desk_side{sx}', C_desk, wood_m, DC + Vector((sx * 0.73, 0, -0.38)), (0.04, 0.7, 0.72))
    box('chair_back', C_desk, dark_m, DESK + Vector((0, 0.28, 0.85)), (0.48, 0.05, 0.6))
    box('wall_back', C_desk, mat_principled('M_wall_night', hexc('#26305a'), 0.85), DESK + Vector((0, 1.6, 1.5)),
        (6, 0.05, 4))
    # window with the moon
    plane_obj('desk_sky', C_desk, mat_emission('M_nightsky', hexc('#1b2d6b'), 0.9), 1.1, 1.2,
              DESK + Vector((-1.15, 1.56, 1.75)))
    mesh_obj('desk_moon', ICO, C_desk, mat_emission('M_moon', hexc('#fff2c4'), 6.0),
             loc=DESK + Vector((-0.95, 1.5, 2.0)), scale=0.12)
    for i, (c, s) in enumerate([((-1.15, 1.54, 1.75), (1.2, 0.04, 0.05)), ((-1.15, 1.54, 1.75), (0.05, 0.04, 1.3)),
                                ((-1.15, 1.54, 2.37), (1.2, 0.05, 0.06)), ((-1.15, 1.54, 1.13), (1.2, 0.05, 0.06))]):
        box(f'desk_mull{i}', C_desk, mat_principled('M_wframe', hexc('#e8e4dc'), 0.5), DESK + Vector(c), s)
    # laptop (screen faces her)
    lap = DC + Vector((0, 0.08, 0))
    box('lap_base', C_desk, alu_m, lap + Vector((0, 0, 0.01)), (0.36, 0.25, 0.018))
    hinge = lap + Vector((0, -0.125, 0.02))
    box('lap_lid', C_desk, alu_m, hinge + Vector((0, -0.026, 0.115)), (0.36, 0.012, 0.235),
        rot=(math.radians(12), 0, 0))
    plane_obj('lap_screen', C_desk, screen_m, 0.33, 0.205, hinge + Vector((0, -0.012, 0.117)),
              rot=(math.radians(90 - 12), 0, math.pi))
    sl = new_light('lap_light', C_desk, 'AREA', 6.0, hexc('#bcd8ff'), hinge + Vector((0, 0.02, 0.13)), 0.3,
                   target=DESK + Vector((0, -0.12, 1.12)))
    # desk lamp
    lamp_m = mat_principled('M_lamp', hexc('#ffcf4a'), 0.35)
    mo('lamp_base', cyl_mesh('lb_me', 0.07, 0.02, 32), C_desk, lamp_m, DC + Vector((-0.6, 0.22, 0.01)))
    K.set_pts(K.poly_curve('lamp_arm', C_desk, 3, 0.012, lamp_m)[1],
              [DC + Vector((-0.6, 0.22, 0.02)), DC + Vector((-0.58, 0.2, 0.42)), DC + Vector((-0.46, 0.12, 0.5))])
    mo('lamp_head', cyl_mesh('lh_me', 0.025, 0.12, 32, 0.08), C_desk, lamp_m, DC + Vector((-0.44, 0.1, 0.47)),
       rot=(0, math.radians(35), 0))
    new_light('lamp_light', C_desk, 'SPOT', 25, hexc('#ffcf8a'), DC + Vector((-0.42, 0.09, 0.43)), 0.05,
              target=DC + Vector((-0.15, 0.0, 0)))
    new_light('desk_moonlight', C_desk, 'AREA', 30, hexc('#7f9cff'), DESK + Vector((-1.1, 1.2, 1.8)), 1.0,
              target=DESK + Vector((0, 0, 1.1)))
    new_light('desk_rim', C_desk, 'AREA', 35, hexc('#9a7cff'), DESK + Vector((0.9, 1.0, 1.6)), 0.8,
              target=DESK + Vector((0, -0.1, 1.1)))
    new_light('desk_fill', C_desk, 'AREA', 12, hexc('#ffd7b0'), DESK + Vector((0.4, -1.6, 1.3)), 1.5,
              target=DESK + Vector((0, 0, 1.0)))
    # ---- trigger props (all start at scale 0, pop in on their word)
    items = []
    clock = bpy.data.objects.new('clock', None)
    C_desk.objects.link(clock)
    clock.location = DC + Vector((-0.38, -0.2, 0.0))
    clock.rotation_euler = (0, 0, math.radians(20))
    cm = mat_principled('M_clock', hexc('#ff6f61'), 0.3, coat=0.5)
    for o in [mo('clock_body', cyl_mesh('cb_me', 0.075, 0.05, 40), C_desk, cm, (0, 0, 0.1), rot=(math.pi / 2, 0, 0)),
              mo('clock_face', cyl_mesh('cf_me', 0.062, 0.052, 40), C_desk, mat_principled('M_clockface', hexc('#111318'), 0.3),
                 (0, -0.001, 0.1), rot=(math.pi / 2, 0, 0)),
              mo('bell_l', ICO, C_desk, mat_principled('M_bell', hexc('#e8c25a'), 0.25, metal=0.9), (-0.05, 0, 0.18), 0.03),
              mo('bell_r', ICO, C_desk, mat_principled('M_bell', hexc('#e8c25a'), 0.25, metal=0.9), (0.05, 0, 0.18), 0.03)]:
        o.parent = clock
    dig = text_obj('clock_digits', C_desk, '03:00', 0.034, mat_emission('M_digits', hexc('#ff3b3b'), 6.0),
                   (0, -0.03, 0.088), rot=(math.pi / 2, 0, 0), align='CENTER')
    dig.parent = clock
    items.append((clock, 'clock'))
    mugs = []
    for i in range(4):
        g = bpy.data.objects.new(f'mug{i}', None)
        C_desk.objects.link(g)
        g.location = DC + Vector((0.18 + 0.12 * (i % 2) + 0.03 * i, -0.05 - 0.11 * (i // 2) + 0.02 * i, 0.0))
        mm = mat_principled(f'M_mug{i}', hexc(mug_cols[i]), 0.25, coat=0.5)
        b = mo(f'mug_body{i}', cyl_mesh(f'mb_me{i}', 0.04, 0.09, 32), C_desk, mm, (0, 0, 0.045))
        c = mo(f'mug_coffee{i}', cyl_mesh(f'mc_me{i}', 0.036, 0.002, 32), C_desk, coffee_m, (0, 0, 0.082))
        handle = K.poly_curve(f'mug_handle{i}', C_desk, 7, 0.006, mm)
        K.set_pts(handle[1], [Vector((0.038 + 0.028 * math.sin(math.pi * j / 6), 0, 0.075 - 0.05 * j / 6))
                              for j in range(7)])
        for o in (b, c, handle[0]):
            o.parent = g
        g.rotation_euler = (0, 0, random.uniform(-0.6, 0.6) + i)
        items.append((g, f'mug{i}'))
        mugs.append(g)
    stacks = []
    for si, sx in enumerate((-0.52, -0.25)):
        g = bpy.data.objects.new(f'papers{si}', None)
        C_desk.objects.link(g)
        g.location = DC + Vector((sx, -0.18 + 0.05 * si, 0))
        for j in range(9):
            p = box(f'paper{si}_{j}', C_desk, paper_m, (random.uniform(-0.01, 0.01), random.uniform(-0.01, 0.01),
                                                         0.004 + j * 0.016), (0.21, 0.29, 0.012),
                    rot=(0, 0, random.uniform(-0.25, 0.25)))
            p.parent = g
        items.append((g, f'papers{si}'))
        stacks.append(g)
    cloud = mesh_obj('storm', K.blob_mesh('storm_me', 16, (0.26, 0.12, 0.08), 0.07, 0.12, 13, res=0.02), C_desk,
                     cloud_m, loc=DESK + Vector((0, -0.08, 1.52 - DESK_DROP + 0.3)))
    items.append((cloud, 'cloud'))
    bolt_pts = [Vector((0, 0, 0)), Vector((0.03, 0, -0.06)), Vector((-0.01, 0, -0.09)), Vector((0.035, 0, -0.17))]
    bolt, bsp = K.poly_curve('bolt', C_desk, 4, 0.006, bolt_m)
    K.set_pts(bsp, bolt_pts)
    bolt.location = cloud.location + Vector((0.04, -0.05, -0.05))
    flash = new_light('storm_flash', C_desk, 'POINT', 0.0, hexc('#e8f0ff'), cloud.location + Vector((0, -0.2, -0.1)), 0.1)
    # keys
    a10 = pfr('p10_sleep')[0]
    a11 = pfr('p11_coffee')[0]
    a13 = pfr('p13_stress')[0]
    times = dict(clock=a10 + 0.02, mug0=a11 + 0.02, mug1=a11 + 0.2, mug2=a11 + 0.38, mug3=a11 + 0.56,
                 papers0=a13 + 0.0, papers1=a13 + 0.12, cloud=a13 + 0.12)
    desk_frames = [f for p in PL if p['set'] == 'desk' for f in range(p['f0'] - 1, p['f1'] + 1)]
    for f in desk_frames:
        t = f / FPS
        for o, nm in items:
            s = pop(t, times[nm], 0.32)
            o.scale = (s, s, s)
            o.keyframe_insert('scale', frame=f)
        # alarm clock rings during p10
        r = 0.18 * math.sin(t * 70) * (1 if a10 <= t < a11 + 0.3 else 0)
        clock.rotation_euler = (0, r, math.radians(20))
        clock.keyframe_insert('rotation_euler', frame=f)
        on = 1.0 if any(a13 + d <= t < a13 + d + 0.09 for d in (0.42, 0.55, 0.85)) else 0.0
        bolt.scale = (on, on, on)
        bolt.keyframe_insert('scale', frame=f)
        flash.data.energy = 4 * on
        flash.data.keyframe_insert('energy', frame=f)
        key_socket(SCREEN_E, f, 2.2 + (1.6 * smooth(ramp(t, pfr('p12_screen')[0], pfr('p12_screen')[0] + 0.8))
                                       if pfr('p12_screen')[0] <= t < pfr('p13_stress')[0] else 0))
        sl.data.energy = 6.0 * (1 + 0.7 * smooth(ramp(t, pfr('p12_screen')[0], pfr('p12_screen')[0] + 0.8))
                                if pfr('p12_screen')[0] <= t < pfr('p13_stress')[0] else 1.0)
        sl.data.keyframe_insert('energy', frame=f)


EYE_D = DESK + Vector((0, -0.1175, 1.417 - DESK_DROP))


def desk_piece(name, cf, lens=40, fstop=2.8):
    W_desk = bpy.data.worlds.get('W_desk') or gradient_world('W_desk', [(0.0, hexc('#05070f')), (1.0, hexc('#101a3a'))],
                                                             0.5)
    cam, f0, f1, D, sc = piece(name, [C_her, C_desk], W_desk, lens=lens, fstop=fstop, bloom=0.5, threshold=1.2)
    cam_bake(cam, f0, f1, lambda t, f: cf(t, f, D))


def build_desk():
    build_desk_set()

    def cf9(t, f, D):
        k = ease_io(t / D)
        loc = DESK + Vector((lerp(1.25, 0.95, k), lerp(-2.0, -1.7, k), lerp(1.55, 1.45, k)))
        tgt = DESK + Vector((0, -0.25, 0.95))
        return loc, tgt, 0.0, (EYE_D - loc).length

    def cf10(t, f, D):
        k = ease_io(t / D)
        c = DC + Vector((-0.38, -0.2, 0.1))
        loc = c + Vector((lerp(-0.22, -0.17, k), lerp(-0.5, -0.42, k), lerp(0.14, 0.12, k)))
        tgt = c.lerp(EYE_D, 0.5)
        return loc, tgt, 0.0, (c - loc).length * 1.25

    def cf11(t, f, D):
        k = ease_io(t / D)
        c = DC + Vector((0.28, -0.1, 0.06))
        loc = c + Vector((lerp(0.42, 0.3, k), lerp(-0.7, -0.6, k), lerp(0.25, 0.22, k)))
        tgt = c.lerp(EYE_D, 0.35)
        return loc, tgt, 0.0, (c - loc).length * 1.15

    def cf12(t, f, D):
        k = ease_io(t / D)
        loc = DESK + Vector((lerp(0.03, 0.01, k), lerp(-0.68, -0.6, k), lerp(1.06, 1.05, k)))
        return loc, EYE_D + Vector((0, 0, -0.02)), 0.0, (EYE_D - loc).length

    def cf13(t, f, D):
        k = ease_io(t / D)
        loc = DESK + Vector((lerp(0.4, 0.3, k), lerp(-1.25, -1.1, k), lerp(1.3, 1.28, k)))
        tgt = DESK + Vector((0, -0.1, 1.26))
        return loc, tgt, 0.0, (EYE_D - loc).length

    desk_piece('p09_desk', cf9, 32, 4.0)
    desk_piece('p10_sleep', cf10, 40, 2.8)
    desk_piece('p11_coffee', cf11, 40, 3.2)
    desk_piece('p12_screen', cf12, 55, 2.8)
    desk_piece('p13_stress', cf13, 32, 4.0)


# ================================================================== CALENDAR (weeks)
CAL = Vector((0, 300, 0))
C_cal = new_coll('SET_cal', L)


def build_cal():
    plane_obj('cal_wall', C_cal, mat_principled('M_cal_wall', hexc('#a9d6cf'), 0.85), 6, 5, CAL + Vector((0, 0.03, 1.5)))
    PW, PH = 0.7, 0.8
    top = CAL + Vector((0, 0, 1.92))
    p2 = plane_obj('cal_p2', C_cal, img_mat('M_cal2', ASSETS / 'cal_2.png'), PW, PH, top + Vector((0, 0.012, 0)),
                   pivot_top=True)
    p1 = plane_obj('cal_p1', C_cal, img_mat('M_cal1', ASSETS / 'cal_1.png'), PW, PH, top, pivot_top=True)
    box('cal_bar', C_cal, mat_principled('M_cal_bar', hexc('#30343c'), 0.4, metal=0.6), top + Vector((0, -0.004, 0.005)),
        (0.72, 0.014, 0.02))
    mesh_obj('cal_nail', ICO, C_cal, alu_m, loc=top + Vector((0, -0.01, 0.05)), scale=0.012)
    xm = mat_principled('M_xmark', hexc('#e3262f'), 0.5)
    xme = cube_mesh('xbar_me', 1.0)

    def cell(c, r):
        u = (60 + 182.857 * (c + 0.5)) / 1400
        v = (440 + 200 * r + 100) / 1600
        return Vector(((u - 0.5) * PW, -v * PH, 0.004))      # in page local coords (pivot at top, y down)

    xs = []
    for page, first, days in ((p1, 3, 31), (p2, 6, 30)):
        lst = []
        for d in range(days):
            c, r = (first + d) % 7, (first + d) // 7
            g = bpy.data.objects.new(f'x_{page.name}_{d}', None)
            C_cal.objects.link(g)
            g.parent = page
            g.location = cell(c, r)
            for sgn in (1, -1):
                o = mesh_obj(f'xb_{page.name}_{d}_{sgn}', xme, C_cal, xm)
                o.scale = (0.085, 0.012, 0.004)
                o.rotation_euler = (0, 0, sgn * math.pi / 4)
                o.parent = g
            lst.append(g)
        xs.append(lst)
    new_light('cal_key', C_cal, 'AREA', 60, hexc('#fff2e0'), CAL + Vector((-0.8, -1.6, 2.4)), 1.5,
              target=CAL + Vector((0, 0, 1.5)))
    new_light('cal_fill', C_cal, 'AREA', 25, hexc('#d0e4ff'), CAL + Vector((1.2, -1.4, 1.2)), 1.5,
              target=CAL + Vector((0, 0, 1.5)))
    a, b = pfr('p15_weeks')
    flip0 = a + 1.75
    for f in range(frames('p15_weeks')[0] - 1, frames('p15_weeks')[1] + 1):
        t = f / FPS
        for d, g in enumerate(xs[0]):
            s = pop(t, a + 0.08 + d * 0.05, 0.18)
            g.scale = (s, s, s)
            g.keyframe_insert('scale', frame=f)
        for d, g in enumerate(xs[1]):
            s = pop(t, flip0 + 0.4 + d * 0.045, 0.18)
            g.scale = (s, s, s)
            g.keyframe_insert('scale', frame=f)
        k = ease_io(clamp((t - flip0) / 0.45), 2)
        p1.rotation_euler = (math.pi / 2 - math.radians(178) * k, 0, 0)
        p1.keyframe_insert('rotation_euler', frame=f)
    W_cal = gradient_world('W_cal', [(0.0, hexc('#cfe9e4')), (1.0, hexc('#eef7f5'))], 0.6)
    cam, f0, f1, D, sc = piece('p15_weeks', [C_cal], W_cal, lens=45, fstop=4.0, bloom=0.3)
    c = top + Vector((0, 0, -0.42))

    def cf(t, f):
        k = ease_io(t / D)
        loc = c + Vector((lerp(0.22, 0.05, k), lerp(-1.25, -1.05, k), lerp(-0.08, 0.02, k)))
        return loc, c + Vector((0, 0, -0.03 + 0.12 * smooth(ramp(t, 1.7, 2.3)))), 0.0, (loc - c).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== CLINIC (doctor)
C_clin = new_coll('SET_clinic', L)


def build_clinic():
    doc = Human('doc', C_clin, dict(asian=0.85, caucasian=0.1, african=0.05), 'middleage_asian_male', 'short02',
                ['male_elegantsuit01'], eyebrows='eyebrow001', gender=1.0, age=0.62, weight=0.55, muscle=0.5,
                hair_tint=(0.06, 0.05, 0.045, 1))
    for o in doc.objs:
        if o.type == 'MESH' and 'elegantsuit' in o.name:
            for m in o.data.materials:
                recolor_material(m, (0.93, 0.95, 0.96, 1), sat=0.0, val=1.0)
    doc.relax_arms(side_angle=48)
    Md = Matrix.Translation(CLIN + Vector((-0.66, 0.02, 0))) @ Euler((0, 0, math.pi / 2)).to_matrix().to_4x4()
    doc.rig.matrix_world = Md @ doc.rig.matrix_world
    Mdoc = doc.rig.matrix_world.copy()
    doc.key_expr(0, dict(mouthSmileLeft=0.35, mouthSmileRight=0.35, cheekSquintLeft=0.2, cheekSquintRight=0.2,
                         browInnerUp=0.15))
    # stethoscope around his neck (rest landmarks -> placed)
    lm = {k: Md @ v for k, v in doc.lm.items()}
    st_m = mat_principled('M_steth', hexc('#2c3440'), 0.35)
    neck = lm['neck01']
    fwd, side = Vector((1, 0, 0)), Vector((0, 1, 0))
    pts = []
    for j in range(13):
        a = math.pi * j / 12
        pts.append(neck + side * (0.075 * math.cos(a)) - fwd * (0.05 * math.sin(a)) + Vector((0, 0, 0.0)))
    lft = [neck + side * 0.075 + fwd * 0.04 + Vector((0, 0, -0.06)), neck + side * 0.06 + fwd * 0.09 + Vector((0, 0, -0.2))]
    rgt = [neck - side * 0.075 + fwd * 0.04 + Vector((0, 0, -0.06)), neck - side * 0.06 + fwd * 0.1 + Vector((0, 0, -0.26))]
    tube = catmull(list(reversed(lft)) + pts + rgt, 4)
    ob, sp = K.poly_curve('steth', C_clin, len(tube), 0.0045, st_m)
    K.set_pts(sp, tube)
    mo('steth_bell', cyl_mesh('sb_me', 0.022, 0.012, 32), C_clin, alu_m, rgt[-1] + Vector((0.006, 0, -0.01)),
       rot=(0, math.pi / 2, 0))
    # penlight in his right hand, aimed at her left eye
    eye_w = CLIN + Euler((0, 0, -math.pi / 2)).to_matrix() @ (EL)
    tgt = bpy.data.objects.new('doc_hand_tgt', None)
    C_clin.objects.link(tgt)
    pole = bpy.data.objects.new('doc_pole', None)
    C_clin.objects.link(pole)
    hand_p = eye_w + Vector((-0.125, -0.04, -0.02))
    tgt.location = hand_p
    pole.location = lm['upperarm01.R'] + Vector((-0.1, -0.35, -0.45))
    c = doc.pb('lowerarm02.R').constraints.new('IK')
    c.target, c.chain_count, c.pole_target, c.pole_angle = tgt, 4, pole, math.radians(-90)
    for fn in ('finger2', 'finger3', 'finger4', 'finger5'):
        for j, a in ((1, 40), (2, 60), (3, 40)):
            b = doc.rig.pose.bones.get(f'{fn}-{j}.R')
            if b:
                b.rotation_mode = 'XYZ'
                b.rotation_euler = (math.radians(a), 0, 0)
    pl_m = mat_principled('M_penlight', hexc('#c9ced6'), 0.25, metal=0.9)
    d = (eye_w - hand_p).normalized()
    pen = mo('penlight', cyl_mesh('pl_me', 0.0065, 0.13, 24), C_clin, pl_m, hand_p + d * 0.02)
    pen.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    tip = mesh_obj('pen_tip', ICO, C_clin, mat_emission('M_pentip', hexc('#fffbe8'), 25.0), loc=hand_p + d * 0.087,
                   scale=0.0055)
    sp_l = new_light('pen_spot', C_clin, 'SPOT', 1.2, hexc('#fff6e0'), hand_p + d * 0.09, 0.003, target=eye_w)
    sp_l.data.spot_size = math.radians(25)
    # room
    wall = mat_principled('M_clin_wall', hexc('#d7efe9'), 0.8)
    plane_obj('clin_wall', C_clin, wall, 6, 4, CLIN + Vector((0, 1.3, 1.6)))
    plane_obj('clin_chart', C_clin, img_mat('M_chart', ASSETS / 'eye_chart.png', emit=0.15), 0.45, 0.7,
              CLIN + Vector((-0.25, 1.27, 1.6)))
    plate = box('clin_cross_bg', C_clin, mat_principled('M_white', hexc('#ffffff'), 0.4), CLIN + Vector((0.55, 1.27, 1.85)),
                (0.3, 0.02, 0.3))
    red = mat_principled('M_red', hexc('#e3262f'), 0.4)
    box('clin_cross_a', C_clin, red, CLIN + Vector((0.55, 1.255, 1.85)), (0.22, 0.02, 0.07))
    box('clin_cross_b', C_clin, red, CLIN + Vector((0.55, 1.255, 1.85)), (0.07, 0.02, 0.22))
    box('clin_cab', C_clin, mat_principled('M_cab', hexc('#f4f6f7'), 0.4), CLIN + Vector((0.9, 1.05, 0.5)), (0.7, 0.45, 1.0))
    new_light('clin_key', C_clin, 'AREA', 70, hexc('#ffffff'), CLIN + Vector((-0.2, -1.6, 2.3)), 1.5,
              target=CLIN + Vector((-0.3, 0, 1.4)))
    new_light('clin_fill', C_clin, 'AREA', 25, hexc('#e0f0ff'), CLIN + Vector((0.9, -1.0, 1.2)), 1.2,
              target=CLIN + Vector((-0.3, 0, 1.4)))
    new_light('clin_rim', C_clin, 'AREA', 50, hexc('#fff0dc'), CLIN + Vector((-0.4, 1.0, 2.0)), 1.0,
              target=CLIN + Vector((-0.3, 0, 1.4)))
    W_clin = gradient_world('W_clin', [(0.0, hexc('#d7efe9')), (1.0, hexc('#ffffff'))], 0.5)
    cam, f0, f1, D, sc = piece('p17_doctor', [C_her, C_clin], W_clin, lens=40, fstop=3.2, bloom=0.3)
    c = CLIN + Vector((-0.27, 0, 1.42))

    def cf(t, f):
        k = ease_io(t / D)
        loc = c + Vector((lerp(0.1, 0.05, k), lerp(-1.3, -1.08, k), lerp(0.02, 0.0, k)))
        return loc, c, 0.0, (loc - c).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== build all
build_face()
build_xray()
build_fiber()
build_desk()
build_cal()
build_clinic()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'project.blend'))
print('BUILD OK', [s.name for s in bpy.data.scenes])
