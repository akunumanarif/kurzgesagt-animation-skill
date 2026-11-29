"""Build 'Kinesin' (needs the MPFB extension -> run WITHOUT --factory-startup):
  blender -b -P kinesin/scripts/01_build.py
Sets: room (her, night -> dawn) | xray (dive into her nerves) | mt (inside the axon: microtubule + kinesin)
      ruler (1 cm macro) | road (lone walker at sunset) | net (neuron network with millions of couriers)
Each piece = one scene. Character/kinesin animation is a function of GLOBAL time.
"""
import sys, math, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE.parents[1] / 'nguap' / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE / 'lib'))                 # kinesin timeline shadows the others
import bpy
from mathutils import Vector, Matrix, Euler
from bu import *
from sets2 import gradient_world, rim_glow_mat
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
SET_OF = {p['name']: p['set'] for p in piece_list()}


def t_of(f, f0):
    return (f - f0) / FPS


def make_scene(name, colls, world, cam, bloom=0.35, threshold=1.6, mb=0.0, samples=32, exposure=0.0,
               vignette=0.25):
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


def keyv(owner, path, f, v):
    setattr(owner, path, v)
    owner.keyframe_insert(path, frame=f)


# ================================================================== HER (all human sets use her)
C_her = new_coll('CH_her', L)
her = Human('her', C_her, dict(asian=0.85, caucasian=0.1, african=0.05), 'young_asian_female', 'bob02',
            ['female_elegantsuit01'], eyebrows='eyebrow010', gender=0.0, weight=0.5, muscle=0.45,
            hair_tint=(0.05, 0.035, 0.03, 1))
for _o in her.objs:
    if _o.type == 'MESH' and 'elegantsuit' in _o.name:
        for _m in _o.data.materials:
            recolor_material(_m, (0.24, 0.29, 0.40, 1), sat=0.0, val=0.9)
    if _o.type == 'MESH' and 'bob02' in _o.name:
        for _m in _o.data.materials:
            for _n in _m.node_tree.nodes:
                if _n.bl_idname == 'ShaderNodeBsdfPrincipled':
                    _n.inputs['Specular IOR Level'].default_value = 0.12
                    _n.inputs['Roughness'].default_value = 0.65
                    try:
                        _n.inputs['Sheen Weight'].default_value = 0.0
                        _n.inputs['Coat Weight'].default_value = 0.0
                    except KeyError:
                        pass
her.relax_arms()
E0 = her.eyes.copy()
M0 = her.rig.matrix_world.copy()
ROAD = Vector((1000, 0, 0))

FACE_KEYS = ['browInnerUp', 'browDownLeft', 'browDownRight', 'browOuterUpLeft', 'browOuterUpRight',
             'mouthFrownLeft', 'mouthFrownRight', 'mouthPressLeft', 'mouthPressRight', 'mouthSmileLeft',
             'mouthSmileRight', 'cheekSquintLeft', 'cheekSquintRight', 'eyeSquintLeft', 'eyeSquintRight',
             'eyeBlinkLeft', 'eyeBlinkRight', 'eyeLookDownLeft', 'eyeLookDownRight', 'eyeLookUpLeft',
             'eyeLookUpRight', 'mouthShrugLower', 'mouthRollLower', 'jawOpen', 'mouthClose', 'mouthPucker']
SAD = dict(browInnerUp=0.85, mouthFrownLeft=0.55, mouthFrownRight=0.55, mouthPressLeft=0.3, mouthPressRight=0.3,
           eyeLookDownLeft=0.55, eyeLookDownRight=0.55, eyeBlinkLeft=0.28, eyeBlinkRight=0.28, mouthShrugLower=0.25,
           eyeSquintLeft=0.15, eyeSquintRight=0.15)
SAD_UP = dict(SAD, eyeLookDownLeft=0.05, eyeLookDownRight=0.05, eyeBlinkLeft=0.12, eyeBlinkRight=0.12,
              browInnerUp=1.0, mouthPressLeft=0.45, mouthPressRight=0.45)
SMILE = dict(mouthSmileLeft=0.55, mouthSmileRight=0.55, cheekSquintLeft=0.35, cheekSquintRight=0.35,
             eyeSquintLeft=0.3, eyeSquintRight=0.3, browInnerUp=0.25, eyeLookUpLeft=0.1, eyeLookUpRight=0.1)
BLINKS = [0.9, 3.2, 28.4, 30.1, 33.6, 35.9, 37.3]


def blend(a, b, k):
    return {x: lerp(a.get(x, 0.0), b.get(x, 0.0), k) for x in set(a) | set(b)}


def blink_k(t, d=0.17):
    v = 0.0
    for b in BLINKS:
        x = (t - b) / d
        if 0 <= x <= 1:
            v = max(v, math.sin(math.pi * x))
    return v


def her_state(t):
    """(expression dict, head bow in degrees) as a function of global time"""
    if t < 25:
        e, bow = SAD, 16.0 + 1.5 * math.sin(t * 1.2)
    elif t < 32:
        k = smooth(ramp(t, W('pantas') - 0.5, W('pantas') + 0.6))
        e, bow = blend(SAD, SAD_UP, k), lerp(15.0, 7.0, k)
    else:
        k1 = smooth(ramp(t, 33.4, 35.2))           # head lifts toward the light
        k2 = smooth(ramp(t, 34.6, 36.4))           # smile
        e = blend(blend(SAD, SAD_UP, 0.5), SMILE, k2)
        bow = lerp(13.0, -4.0, k1)
    e = dict(e)
    b = blink_k(t)
    for s in ('Left', 'Right'):
        e['eyeBlink' + s] = lerp(e.get('eyeBlink' + s, 0.0), 1.0, b)
    return {k: e.get(k, 0.0) for k in FACE_KEYS}, bow


HUMAN_PIECES = [p for p in piece_list() if p['set'] in ('room', 'xray', 'road')]
LEG = {s: [her.pb(f'upperleg01.{s}'), her.pb(f'lowerleg01.{s}'), her.pb(f'foot.{s}')] for s in 'LR'}
ARM = {s: [her.pb(f'upperarm01.{s}'), her.pb(f'lowerarm01.{s}')] for s in 'LR'}
for bl in list(LEG.values()) + list(ARM.values()):
    for b in bl:
        b.rotation_mode = 'XYZ'
ARM_REST = {s: Vector(ARM[s][0].rotation_euler) for s in 'LR'}
WALK_SIGN = 1.0       # sign of 'leg swings forward' about the bone X axis (checked in a test still)


def key_her():
    hb = her.pb('head')
    hb.rotation_mode = 'XYZ'
    nb = her.pb('neck02') if 'neck02' in her.rig.pose.bones else her.pb('neck01')
    nb.rotation_mode = 'XYZ'
    for p in HUMAN_PIECES:
        road = p['set'] == 'road'
        for f in range(p['f0'] - 1, p['f1'] + 1):
            t = f / FPS
            d, bow = her_state(t)
            her.key_expr(f, d)
            if road:
                bow = 6.0
            hb.rotation_euler = (math.radians(bow) * 0.6, 0, math.radians(2.0 * math.sin(t * 0.7)))
            nb.rotation_euler = (math.radians(bow) * 0.4, 0, 0)
            hb.keyframe_insert('rotation_euler', frame=f)
            nb.keyframe_insert('rotation_euler', frame=f)
            # placement + walk
            ph = 2 * math.pi * t / 1.15
            if road:
                y = (t - p['f0'] / FPS) * 1.25
                M = Matrix.Translation(ROAD + Vector((0, y, 0.012 * abs(math.sin(ph))))) @ \
                    Euler((0, 0, math.pi)).to_matrix().to_4x4()
            else:
                M = Matrix()
            her.rig.matrix_world = M @ M0
            her.rig.keyframe_insert('location', frame=f)
            her.rig.keyframe_insert('rotation_euler', frame=f)
            for s, sg in (('L', 1), ('R', -1)):
                sw = math.sin(ph) * sg if road else 0.0
                knee = max(0.0, math.sin(ph + sg * 1.2 + 0.6)) if road else 0.0
                up, lo, ft = LEG[s]
                up.rotation_euler = (WALK_SIGN * math.radians(-24 * sw), 0, 0)
                lo.rotation_euler = (WALK_SIGN * math.radians(38 * knee), 0, 0)
                ft.rotation_euler = (WALK_SIGN * math.radians(-10 * knee), 0, 0)
                ua, la = ARM[s]
                r = ARM_REST[s]
                ua.rotation_euler = (r.x + (WALK_SIGN * math.radians(16 * sw) if road else 0.0), r.y, r.z)
                la.rotation_euler = (0, 0, 0)
                for b in (up, lo, ft, ua, la):
                    b.keyframe_insert('rotation_euler', frame=f)


# ================================================================== ROOM (night -> dawn)
C_room = new_coll('SET_room', L)
E = E0
wall_m = mat_principled('M_wall', hexc('#3b4152'), rough=0.85)
for nm, loc, sc_ in (('wl', (-2.15, 1.25, 1.4), (1.1, 0.05, 1.6)), ('wr', (1.325, 1.25, 1.4), (1.175, 0.05, 1.6)),
                     ('wt', (-0.45, 1.25, 2.55), (0.6, 0.05, 0.45)), ('wb', (-0.45, 1.25, 0.425), (0.6, 0.05, 0.625))):
    ob = mesh_obj('room_' + nm, cube_mesh('cube_me', 2.0), C_room, wall_m, loc=loc, scale=sc_)
frame_m = mat_principled('M_frame', hexc('#d9d4c8'), rough=0.5)
for nm, loc, sc_ in (('mv', (-0.45, 1.22, 1.575), (0.02, 0.03, 0.525)), ('mh', (-0.45, 1.22, 1.575), (0.6, 0.03, 0.02))):
    mesh_obj('room_' + nm, cube_mesh('cube_me2', 2.0), C_room, frame_m, loc=loc, scale=sc_)
# sky behind the window: gradient emission whose colours we animate night -> dawn
sky_m = new_mat('M_sky')
_t = NT(sky_m)
_tc = _t.n('ShaderNodeTexCoord')
_sep = _t.n('ShaderNodeSeparateXYZ')
_t.l(_tc.outputs['Generated'], _sep.inputs[0])
SKY_MIX = _t.n('ShaderNodeMix', data_type='RGBA')
SKY_LO, SKY_HI = SKY_MIX.inputs['A'], SKY_MIX.inputs['B']
_t.l(_sep.outputs['Y'], SKY_MIX.inputs['Factor'])
SKY_EM = _t.n('ShaderNodeEmission')
_t.l(SKY_MIX.outputs['Result'], SKY_EM.inputs['Color'])
_t.l(SKY_EM.outputs[0], _t.out.inputs['Surface'])
sky = mesh_obj('room_sky', plane_mesh('sky_me', 1.0), C_room, sky_m, loc=(-0.45, 6.0, 2.2), scale=(9, 1, 7))
sky.rotation_euler = (math.pi / 2, 0, 0)
random.seed(21)
city_m = mat_emission('M_city', hexc('#ffc98a'), 4.0)
for i in range(38):
    mesh_obj(f'city{i}', ico_mesh('city_me', 1, 1.0), C_room, city_m,
             loc=(random.uniform(-3.5, 2.8), random.uniform(4.0, 5.8), random.uniform(0.2, 1.4)),
             scale=random.uniform(0.005, 0.012))
MOON = new_light('room_moon', C_room, 'AREA', 220, hexc('#7fa6ff'), (-0.55, 2.3, 2.1), 1.0, target=E)
FILL = new_light('room_fill', C_room, 'AREA', 6, hexc('#8fa8d8'), E + Vector((-0.9, -1.0, 0.1)), 1.2, target=E)
WARM = new_light('room_warm', C_room, 'AREA', 4, hexc('#ffb070'), E + Vector((0.8, -0.7, -0.35)), 0.5, target=E)
W_room = gradient_world('W_room', [(0.0, hexc('#05070d')), (1.0, hexc('#0b1020'))], 1.0)


def key_room(f, dawn):
    MOON.data.color = Vector(hexc('#7fa6ff')[:3]).lerp(Vector(hexc('#ffad66')[:3]), dawn)
    MOON.data.energy = lerp(220, 900, dawn)
    MOON.data.keyframe_insert('color', frame=f)
    MOON.data.keyframe_insert('energy', frame=f)
    keyv(FILL.data, 'energy', f, lerp(6, 22, dawn))
    SKY_LO.default_value = tuple(Vector(hexc('#0a1230')).lerp(Vector(hexc('#ff9a52')), dawn))
    SKY_HI.default_value = tuple(Vector(hexc('#020410')).lerp(Vector(hexc('#ffd7a0')), dawn))
    SKY_EM.inputs['Strength'].default_value = lerp(1.0, 3.5, dawn)
    for s in (SKY_LO, SKY_HI, SKY_EM.inputs['Strength']):
        s.keyframe_insert('default_value', frame=f)


def build_room():
    # p01: sad, night. slow push in.
    cam, f0, f1, D, sc = piece('p01_sad', [C_her, C_room], W_room, lens=50, fstop=2.0, bloom=0.4, threshold=1.2)
    for f in range(f0 - 1, f1 + 1):
        key_room(f, 0.0)

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.42, 0.30, k), lerp(-1.25, -0.95, k), lerp(0.10, 0.06, k)))
        tgt = E + Vector((-0.02, 0, -0.10))
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)

    # p13: "kamu pantas atau nggak?" - tight on her face, eyes lift
    cam, f0, f1, D, sc = piece('p13_face', [C_her, C_room], W_room, lens=85, fstop=1.8, bloom=0.4, threshold=1.2)
    for f in range(f0 - 1, f1 + 1):
        key_room(f, 0.0)

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.16, 0.12, k), lerp(-0.72, -0.62, k), lerp(0.0, 0.0, k)))
        tgt = E + Vector((0, 0, -0.04))
        return loc, tgt, 0.0, (loc - E).length

    cam_bake(cam, f0, f1, cf)

    # p15: dawn - warm light rises, she lifts her head and smiles; slow pull out
    cam, f0, f1, D, sc = piece('p15_return', [C_her, C_room], W_room, lens=50, fstop=2.0, bloom=0.5, threshold=1.1)
    for f in range(f0 - 1, f1 + 1):
        key_room(f, smooth(ramp(f / FPS, 33.2, 36.0)))

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.22, 0.38, k), lerp(-0.78, -1.15, k), lerp(0.02, 0.06, k)))
        tgt = E + Vector((-0.05 * k, 0, lerp(-0.06, -0.04, k)))
        return loc, tgt, 0.0, (loc - E).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== XRAY dive (p02)
C_xr = new_coll('SET_xray', L)
XR = xray_mat('M_xray_skin', color='#8fd0ff', strength=1.3)
xray_copy(her, C_xr, XR, 'xh', ('eyelash', 'eyebrow', 'teeth', 'tongue', 'bob0', 'high-poly'), keep_masks=True)
C_xr.objects.link(her.rig)
C_nerve = new_coll('SET_nerves', L)
NERVE_M = mat_emission('M_nerve', hexc('#9fe8ff'), 6.0)
NERVE_BRAIN = mat_emission('M_nerve_brain', hexc('#9fe8ff'), 3.2)
NERVE_M2 = mat_emission('M_nerve_warm', hexc('#ffb86b'), 7.0)
W_xray = gradient_world('W_xray', [(0.0, hexc('#02060f')), (0.5, hexc('#0a1f40')), (1.0, hexc('#04101f'))], 1.0)


def bone_rest(b, end='head'):
    """rest-pose world position of a bone head/tail"""
    bn = her.rig.data.bones[b]
    return M0 @ (bn.head_local if end == 'head' else bn.tail_local)


def wiggle(anchors, per, amp):
    """densify a polyline through anchors, with a smooth sideways wobble (0 at the ends)"""
    pts = []
    for a, b in zip(anchors[:-1], anchors[1:]):
        for i in range(per):
            pts.append(a.lerp(b, i / per))
    pts.append(anchors[-1])
    off = [Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) for _ in pts]
    for _ in range(2):
        off = [off[0]] + [(off[i - 1] + off[i] * 2 + off[i + 1]) / 4 for i in range(1, len(off) - 1)] + [off[-1]]
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        o = off[i] - d * off[i].dot(d)
        out.append(p + o * amp * math.sin(math.pi * i / (n - 1)))
    return out


def twig(p0, d, n, step, jitter, stay=None):
    """short branch; 'stay' = (centre, radii) keeps it inside an ellipsoid"""
    pts = [p0]
    for i in range(n):
        d = (d + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * jitter).normalized()
        q = pts[-1] + d * step
        if stay:
            c, r = stay
            e = Vector(((q - c).x / r.x, (q - c).y / r.y, (q - c).z / r.z))
            if e.length > 0.92:
                d = (c - pts[-1]).normalized()
                q = pts[-1] + d * step
        pts.append(q)
    return pts


def nerve_tree():
    """glowing nervous system built on her REST skeleton: list of (points, thickness, bone or None, material)"""
    random.seed(5)
    out = []
    back = Vector((0, 0.022, 0))
    # brain: a dense web kept inside the skull (skull measured: centre ~(0,-0.055,1.45), half-size 0.067/0.077/0.065)
    BRAIN = E0 + Vector((0, 0.065, 0.038))
    BR = Vector((0.048, 0.058, 0.04))
    for i in range(48):
        u = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        while u.length > 1:
            u = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        p0 = BRAIN + Vector((u.x * BR.x, u.y * BR.y, u.z * BR.z)) * 0.85
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized()
        out.append((twig(p0, d, 5, 0.008, 0.9, (BRAIN, BR)), 0.0009, 'head', NERVE_BRAIN))
    # spinal cord: brain -> brain stem -> neck -> spine (top to bottom)
    hh = bone_rest('head')
    out.append((wiggle([BRAIN + Vector((0, 0.01, -0.01)), BRAIN.lerp(hh, 0.5) + Vector((0, 0.01, 0)), hh + back * 0.5], 3, 0.002),
                0.0055, 'head', NERVE_M))
    up_cord = [bone_rest('neck02') + back * 0.6, bone_rest('neck03') + back * 0.55, hh + back * 0.5]
    out.append((list(reversed(up_cord)), 0.0055, 'neck02', NERVE_M))
    low = [bone_rest(b) + back for b in ('neck02', 'neck01', 'spine01', 'spine02', 'spine03', 'spine04', 'spine05')]
    low[0] = bone_rest('neck02') + back * 0.6
    cord = wiggle(low, 3, 0.0015)
    out.append((cord, 0.0055, None, NERVE_M))
    # brachial plexus -> arm (shoulder segment static, upper arm + forearm follow their bones)
    for s in ('L', 'R'):
        sx = 1 if s == 'L' else -1
        for k in range(2):
            j = Vector((0, 0.008 * (k - 0.5), 0.006 * k))
            root = bone_rest('neck01').lerp(bone_rest('spine01'), 0.3 + 0.3 * k) + back
            sh = bone_rest(f'upperarm01.{s}') + j
            mid = root.lerp(bone_rest(f'clavicle.{s}', 'tail'), 0.55) + Vector((0, 0.012, -0.03)) + j
            out.append((wiggle([root, mid, bone_rest(f'clavicle.{s}', 'tail') + Vector((0, 0.01, -0.022)) + j, sh], 3, 0.006),
                        0.0026, None, NERVE_M))
            el = bone_rest(f'upperarm02.{s}', 'tail') + j
            out.append((wiggle([sh, bone_rest(f'upperarm02.{s}') + j, el], 4, 0.004), 0.0024, f'upperarm01.{s}', NERVE_M))
            wr = bone_rest(f'wrist.{s}', 'tail') + j
            out.append((wiggle([el, bone_rest(f'lowerarm02.{s}') + j, bone_rest(f'wrist.{s}') + j, wr], 3, 0.004),
                        0.0021, f'lowerarm01.{s}', NERVE_M))
        # small side twigs into the arm muscles
        for b0, b1, bone in ((f'upperarm01.{s}', f'upperarm02.{s}', f'upperarm01.{s}'),
                             (f'lowerarm01.{s}', f'wrist.{s}', f'lowerarm01.{s}')):
            A, B = bone_rest(b0), bone_rest(b1)
            ax = (B - A).normalized()
            for i in range(3):
                p0 = A.lerp(B, 0.25 + 0.25 * i)
                side = ax.cross(Vector((0, 1 if i % 2 else -1, 0))).normalized()
                out.append((twig(p0, (side + ax).normalized(), 3, 0.014, 0.3), 0.0012, bone, NERVE_M))
        # ribs: intercostal nerves running from the spine round the side of the chest wall (not across the front)
        for lv, (b, rx, ry) in enumerate((('spine01', 0.088, 0.068), ('spine02', 0.092, 0.07), ('spine03', 0.085, 0.066))):
            c = bone_rest(b)
            cy = c.y - 0.03
            a1 = random.uniform(80, 95)
            pts = []
            for i in range(8):
                a = math.radians(6 + (a1 - 6) * i / 7)
                pts.append(Vector((sx * rx * math.sin(a), cy + ry * math.cos(a), c.z - 0.03 * (i / 7) ** 1.3)))
            out.append((pts, 0.0012, None, NERVE_BRAIN))
        # legs: lumbar plexus -> thigh -> shin -> foot
        hip = bone_rest(f'upperleg01.{s}')
        sp5 = bone_rest('spine05') + back
        out.append((wiggle([sp5, sp5 + Vector((sx * 0.025, 0, -0.035)), sp5.lerp(hip, 0.65) + Vector((0, 0.005, -0.045)),
                            hip + Vector((0, 0, -0.03)), bone_rest(f'upperleg02.{s}')], 3, 0.004),
                    0.003, None, NERVE_M))
        kn = bone_rest(f'upperleg02.{s}', 'tail')
        out.append((wiggle([bone_rest(f'upperleg02.{s}'), kn], 8, 0.005), 0.0028, f'upperleg01.{s}', NERVE_M))
        an = bone_rest(f'lowerleg02.{s}', 'tail')
        out.append((wiggle([kn, bone_rest(f'lowerleg02.{s}'), an], 4, 0.005), 0.0024, f'lowerleg01.{s}', NERVE_M))
        out.append((wiggle([an, bone_rest(f'foot.{s}', 'tail')], 3, 0.003), 0.0018, f'foot.{s}', NERVE_M))
    return out, cord


def bone_parent(ob, b):
    bn = her.rig.data.bones[b]
    ob.parent = her.rig
    ob.parent_type = 'BONE'
    ob.parent_bone = b
    ob.matrix_parent_inverse = (M0 @ bn.matrix_local @ Matrix.Translation((0, bn.length, 0))).inverted()


def build_xray():
    cols = [C_xr, C_nerve]
    tree, cord = nerve_tree()
    for i, (pts, d, bone, mat) in enumerate(tree):
        ob = K.poly_curve(f'nerve{i}', C_nerve, len(pts), d, mat)
        K.set_pts(ob[1], pts, [lerp(1.0, 0.45, j / (len(pts) - 1)) for j in range(len(pts))])
        if bone:
            bone_parent(ob[0], bone)
    # traveling warm sparks down the cord (the 'deliveries')
    sparks = [mesh_obj(f'xspark{i}', ico_mesh('xs_me', 2, 1.0), C_nerve, NERVE_M2, scale=0.006) for i in range(10)]
    cam, f0, f1, D, sc = piece('p02_dive', cols, W_xray, lens=45, fstop=4.0, bloom=0.9, threshold=0.7)
    target = her.lm['neck01'] + Vector((0, 0.02, 0.01))
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        for i, s in enumerate(sparks):
            k = ((t * 0.6 + i / len(sparks)) % 1.0)
            idx = k * (len(cord) - 1)
            a = int(idx)
            p = cord[a].lerp(cord[min(a + 1, len(cord) - 1)], idx - a)
            s.location = p
            s.keyframe_insert('location', frame=f)

    def cf(t, f):
        k = ease_in(t / D, 2.6)
        start = E0 + Vector((0.55, -1.35, -0.05))
        end = target + Vector((0.01, -0.03, 0.0))
        loc = start.lerp(end, k)
        tgt = (E0 + Vector((0, 0, -0.12))).lerp(target, smooth(min(1, t / D * 1.4)))
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== MT world (inside the axon)
C_mt = new_coll('SET_mt', L)
far_mts, wall = K.build_axon(C_mt)
deb = K.debris(C_mt, 340, (0, 40, 3), (22, 90, 16), 3)
spk = K.glow_specks(C_mt, 160, (0, 40, 3), (20, 90, 14), 5)
W_mt = K.haze_world('W_mt')
C_mtl = new_coll('L_mt', L)
_key = new_light('mt_key', C_mtl, 'SUN', 2.2, hexc('#a8c4ff'), (0, 0, 10), 0.08)
_key.rotation_euler = (math.radians(50), math.radians(-25), math.radians(35))
_rim = new_light('mt_rim', C_mtl, 'SUN', 3.0, hexc('#b28cff'), (0, 0, 10), 0.06)
_rim.rotation_euler = (math.radians(-60), math.radians(30), math.radians(160))
C_kin = new_coll('CH_kin', L)
kin = K.Kinesin(C_kin, 'k0')
SERO = K.molecule_mesh('sero_me', *K.serotonin_atoms())
SERO_M = K.molecule_mats('sero', '#ff7a00', 0.22)
kin.fill(SERO, SERO_M, n=9, seed=2, scale=0.42)
ATP = K.molecule_mesh('atp_me', *K.atp_atoms())
ATP_M = K.molecule_mats('atp', '#5fd6ff', 0.8)
C_atp = new_coll('SET_atp', L)
atp = K.molecule_obj('atp', ATP, C_atp, ATP_M, scale=0.3)

# extra couriers on far microtubules (for the wide shots)
C_kx = new_coll('CH_kin_extra', L)
EXTRA = []
for i, (x, z, y0, rate) in enumerate([(-11, -3, 10, 1.5), (12, -6, 30, 1.3), (-14, 7, -5, 1.7), (4, -11, 20, 1.4),
                                      (15, 9, 5, 1.6)]):
    kx = K.Kinesin(C_kx, f'kx{i}', origin=(x, y0, z), ves_r=random.uniform(1.6, 2.4), light=(i < 3))
    kx.fill(SERO, SERO_M, n=4, seed=10 + i, scale=0.4)
    EXTRA.append((kx, rate, random.uniform(0, 5)))
# extra kinesins sit on proxy MTs whose top is a bit higher than the lattice top
for kx, _, _ in EXTRA:
    kx.O += Vector((0, 0, 0.12))


def hero_steps(t):
    """global step count of the hero: slow walk, a deliberate single step in p07, sprint in p08"""
    a7, b7 = frames('p07_energy')
    a8, b8 = frames('p08_fast')
    t7, t8, t8e = a7 / FPS, a8 / FPS, b8 / FPS
    base = 1.15
    if t < t7:
        return base * t
    s7 = base * t7
    if t < t8:
        # p07: hold still until the ATP docks, then one clear step
        u = t - t7
        dock = W('energi') - t7 + 0.05
        return s7 + smooth(ramp(u, dock, dock + 0.55)) * 1.0 + max(0.0, u - dock - 0.55) * 0.0
    s8 = s7 + 1.0
    if t < t8e:
        u = t - t8
        # rate ramps 1.2 -> 26 steps/s (cumulative integral of a smooth ramp)
        return s8 + sprint_integral(u, t8e - t8)
    return s8 + sprint_integral(t8e - t8, t8e - t8) + 1.0 * (t - t8e)


def sprint_integral(u, U, r0=1.2, r1=26.0):
    """steps taken after u seconds when the rate eases r0 -> r1 between u=0.35 and u=U-0.45"""
    L = U - 0.8
    x = clamp((u - 0.35) / L)
    return r0 * u + (r1 - r0) * (L * (x ** 3 - x ** 4 / 2) + max(0.0, u - 0.35 - L))


C_alls = [C_mt, C_mtl, C_kin, C_atp]


def mt_piece(name, extra_cols=(), y_start=0.0, **kw):
    cam, f0, f1, D, sc = piece(name, C_alls + list(extra_cols), W_mt, **kw)
    s0 = hero_steps(f0 / FPS)
    kin.O = Vector((0, y_start - math.floor(s0 / 2) * 2 * K.S_STEP, 0))
    kin.bake(f0, f1, hero_steps)
    return cam, f0, f1, D, sc


def hip_at(t):
    return kin.O + kin.pose(hero_steps(t), t)[2]


def ves_at(t):
    return hip_at(t) + Vector((0, -1.35, kin.STALK + kin.vr * 0.93))


def bake_extras(f0, f1):
    for kx, rate, ph in EXTRA:
        kx.bake(f0, f1, lambda t, r=rate, p=ph: r * t + p)


def build_mt():
    # p03: "namanya Kinesin" - hero reveal, low angle arc
    cam, f0, f1, D, sc = mt_piece('p03_name', lens=30, fstop=2.8, bloom=0.7, threshold=1.0)

    def cf(t, f):
        tt = f / FPS
        h = hip_at(tt)
        a = lerp(-0.9, -0.35, ease_io(t / D))
        d = lerp(5.2, 4.4, ease_io(t / D))
        tgt = h + Vector((0, 0.0, 1.25))
        loc = h + Vector((d * math.sin(a + 1.2), d * math.cos(a + 1.2), -0.5))     # in front, low
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)

    # p04: "kurir kecil di dalam saraf kamu" - pull way back: the axon full of couriers
    cam, f0, f1, D, sc = mt_piece('p04_courier', [C_kx], lens=28, fstop=5.6, bloom=0.8, threshold=0.9)
    bake_extras(f0, f1)

    def cf(t, f):
        tt = f / FPS
        h = hip_at(tt)
        k = ease_io(t / D)
        loc = h + Vector((lerp(4.5, 13.0, k), lerp(-5.5, -30.0, k), lerp(1.5, 10.0, k)))
        tgt = h + Vector((lerp(0, -1.0, k), lerp(0.5, 6.0, k), lerp(1.8, 1.0, k)))
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)

    # p05: "Dia bawa paket kecil" - side tracking on the cargo
    cam, f0, f1, D, sc = mt_piece('p05_package', [C_kx], lens=40, fstop=2.8, bloom=0.7, threshold=1.0)
    bake_extras(f0, f1)

    def cf(t, f):
        tt = f / FPS
        h = hip_at(tt)
        v = ves_at(tt)
        k = ease_io(t / D)
        mid = h.lerp(v, lerp(0.45, 0.62, k))
        loc = mid + Vector((lerp(9.5, 8.0, k), lerp(-2.0, 1.0, k), lerp(-1.2, -0.4, k)))
        return loc, mid, 0.0, (loc - mid).length

    cam_bake(cam, f0, f1, cf)

    # p06: "bahan-bahan yang bikin kamu bisa ngerasa bahagia" - push into the vesicle, warm molecules
    cam, f0, f1, D, sc = mt_piece('p06_happy', lens=35, fstop=2.2, bloom=0.8, threshold=0.9)
    t_in = 1.7

    def cf(t, f):
        tt = f / FPS
        v = ves_at(tt)
        k = ease_in(clamp(t / t_in), 2.0)
        r = kin.vr
        if t < t_in:
            loc = v + Vector((lerp(8.5, r * 0.9, k) * 0.75, lerp(-8.5, -r * 0.9, k) * 0.66, lerp(-0.5, 0.2, k)))
        else:
            u = ease_out(clamp((t - t_in) / (D - t_in)), 2)
            loc = v + Vector((lerp(r * 0.68, r * 0.45, u), lerp(-r * 0.6, -r * 0.42, u), lerp(0.15, 0.25, u)))
        tgt = v + Vector((0, 0.3, 0.1))
        foc = (loc - v).length if t < t_in else max(0.25, (loc - v).length - 0.4)
        return loc, tgt, 0.0, foc

    cam_bake(cam, f0, f1, cf)
    # hide the inner glow shell once we are inside (otherwise it fogs the lens)
    fin = f0 + int(t_in * FPS) - 2
    for o, v_in in ((kin.core, True),):
        o.hide_render = False
        o.keyframe_insert('hide_render', frame=f0)
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=fin)
        o.hide_render = False
        o.keyframe_insert('hide_render', frame=f1)

    # p07: "Tiap langkah butuh energi" - ATP docks into the bound head, flash, one step
    cam, f0, f1, D, sc = mt_piece('p07_energy', lens=50, fstop=2.4, bloom=0.9, threshold=0.9)
    t_dock = W('energi') + 0.05
    s_dock = hero_steps(t_dock)
    n = int(math.floor(s_dock))
    bound = 1 - (n % 2)
    hb = kin.O + kin.pose(s_dock, t_dock)[0][bound] + Vector((0, 0, 0.22))
    for f in range(f0 - 1, f1 + 1):
        tt = f / FPS
        k = ease_out(clamp((tt - (t_dock - 1.2)) / 1.2), 3)
        start = hb + Vector((-3.0, -1.5, 2.6))
        p = start.lerp(hb, k)
        atp.location = p + Vector((0, 0, 0.25 * math.sin(tt * 3) * (1 - k)))
        atp.rotation_euler = (tt * 1.4, tt * 0.8, tt)
        s = 0.3 if tt < t_dock + 0.25 else 0.3 * max(0.0, 1 - (tt - t_dock - 0.25) / 0.25)
        atp.scale = (s,) * 3
        for pth in ('location', 'rotation_euler', 'scale'):
            atp.keyframe_insert(pth, frame=f)
        # the bound head flashes on binding
        fl = math.exp(-((tt - t_dock) * 6) ** 2)
        hm = K._K[('m_head', 'm_head2')[bound]]
        bs = hm.node_tree.nodes[hm['bsdf']]
        bs.inputs['Emission Color'].default_value = hexc('#7fe0ff')
        bs.inputs['Emission Strength'].default_value = 1.4 * fl
        bs.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    atp.scale = (0, 0, 0)
    atp.keyframe_insert('scale', frame=f0 - 2)
    atp.keyframe_insert('scale', frame=f1 + 1)
    hb_mid = hb + Vector((0, 0.2, 0.2))

    def cf(t, f):
        k = ease_io(t / D)
        loc = hb_mid + Vector((lerp(4.4, 3.8, k), lerp(-3.0, -2.6, k), lerp(1.1, 0.9, k)))
        tgt = hb_mid + Vector((0, 0, lerp(0.7, 0.5, k)))
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)

    # p08: "dan dia melangkah seratus kali tiap detik" - sprint; tracking cam, motion blur
    cam, f0, f1, D, sc = mt_piece('p08_fast', [C_kx], y_start=-12.0, lens=35, fstop=3.5, bloom=0.8, threshold=1.0,
                                  mb=0.5)
    bake_extras(f0, f1)

    def cf(t, f):
        tt = f / FPS
        # follow a smoothed hip (no jitter from steps)
        h = sum((hip_at(tt - i / 60) for i in range(6)), Vector()) / 6
        k = ease_io(t / D)
        sp = clamp((t - 1.0) / (D - 1.0))
        loc = h + Vector((lerp(5.5, 4.2, k), lerp(-4.0, -6.5, sp), lerp(0.6, 1.4, k)))
        loc += shake(tt, 0.06 * sp, 14, 1)
        tgt = h + Vector((0, lerp(0.5, 3.0, sp), 1.0))
        return loc, tgt, 0.0, (loc - h).length

    cam_bake(cam, f0, f1, cf)

    # p09: "jalannya jauh" - crane up behind, the track runs into the haze
    cam, f0, f1, D, sc = mt_piece('p09_far', [C_kx], lens=32, fstop=8.0, bloom=0.7, threshold=1.0)
    bake_extras(f0, f1)
    h0 = hip_at(f0 / FPS)

    def cf(t, f):
        k = ease_io(t / D)
        loc = h0 + Vector((lerp(2.6, 3.5, k), lerp(-11.0, -16.0, k), lerp(4.0, 15.0, k)))
        tgt = h0 + Vector((0, lerp(25, 70, k), lerp(1.0, -2.0, k)))
        return loc, tgt, 0.0, 40.0

    cam_bake(cam, f0, f1, cf)

    # p12: "dan dia nggak pernah nanya" - slow, front low angle, warm
    cam, f0, f1, D, sc = mt_piece('p12_steady', [C_kx], lens=32, fstop=2.4, bloom=0.8, threshold=0.9)
    bake_extras(f0, f1)

    def cf(t, f):
        tt = f / FPS
        h = hip_at(tt)
        k = ease_io(t / D)
        loc = h + Vector((lerp(1.9, 1.4, k), lerp(4.8, 5.6, k), lerp(-0.3, 0.1, k)))
        tgt = h + Vector((0, 0, lerp(1.4, 2.4, k)))
        return loc, tgt, 0.0, (loc - h).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== RULER (p10)
RULER = Vector((-1000, 0, 0))
C_ru = new_coll('SET_ruler', L)


def build_ruler():
    desk = new_mat('M_desk')
    t = NT(desk)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = 0.45
    tc = t.n('ShaderNodeTexCoord')
    wv = t.n('ShaderNodeTexWave')
    wv.inputs['Scale'].default_value = 6.0
    wv.inputs['Distortion'].default_value = 6.0
    wv.inputs['Detail'].default_value = 4.0
    mp = t.n('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 8.0, 1.0)
    t.l(tc.outputs['Object'], mp.inputs['Vector'])
    t.l(mp.outputs['Vector'], wv.inputs['Vector'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, [(0.0, hexc('#1e120a')), (0.6, hexc('#3a2414')), (1.0, hexc('#4e301b'))])
    t.l(wv.outputs['Fac'], cr.inputs['Fac'])
    t.l(cr.outputs['Color'], b.inputs['Base Color'])
    t.l(b.outputs[0], t.out.inputs['Surface'])
    mesh_obj('desk', plane_mesh('desk_me', 1.0), C_ru, desk, loc=RULER, scale=(2.0, 2.0, 1))
    # ruler body (20 cm x 3.5 cm x 2.5 mm), face texture on top
    body = mat_principled('M_ruler_body', hexc('#e8e6dd'), rough=0.3, spec=0.6)
    mesh_obj('ruler', cube_mesh('ru_me', 1.0), C_ru, body, loc=RULER + Vector((0.10, 0, 0.00125)),
             scale=(0.21, 0.035, 0.0025))
    face = new_mat('M_ruler_face')
    t = NT(face)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = 0.28
    img = t.n('ShaderNodeTexImage')
    img.image = bpy.data.images.load(str(ROOT / 'assets' / 'ruler.png'))
    t.l(img.outputs['Color'], b.inputs['Base Color'])
    t.l(b.outputs[0], t.out.inputs['Surface'])
    fo = mesh_obj('ruler_face', plane_mesh('rf_me', 1.0), C_ru, face, loc=RULER + Vector((0.10, 0, 0.00251)),
                  scale=(0.21, 0.035, 1))
    # 1 cm highlight between the 4 and 5 marks (texture: 100 px margin, 200 px/cm over 4200 px = 0.21 m)
    x4 = RULER.x + 0.10 - 0.105 + (100 + 4 * 200) / 4200 * 0.21
    x5 = x4 + 0.01
    glow = mat_emission('M_cm_glow', hexc('#ffb347'), 12.0)
    bar = mesh_obj('cm_bar', cube_mesh('bar_me', 1.0), C_ru, glow, loc=(x4, -0.0105, 0.0029),
                   scale=(0.0, 0.0006, 0.0004))
    caps = [mesh_obj(f'cm_cap{i}', cube_mesh('cap_me', 1.0), C_ru, glow, loc=(x, -0.0105, 0.0029),
                     scale=(0.0004, 0.0, 0.0004)) for i, x in enumerate((x4, x5))]
    dot = mesh_obj('cm_dot', ico_mesh('dot_me', 2, 1.0), C_ru, mat_emission('M_cm_dot', hexc('#ffd08a'), 30.0),
                   loc=(x4, -0.0105, 0.0032), scale=0.0)
    lamp = new_light('ru_lamp', C_ru, 'AREA', 1.2, hexc('#ffd2a0'), RULER + Vector((0.12, -0.15, 0.28)), 0.25,
                     target=RULER + Vector((0.05, 0, 0)))
    new_light('ru_fill', C_ru, 'AREA', 0.25, hexc('#9db8ff'), RULER + Vector((-0.1, 0.2, 0.15)), 0.4,
              target=RULER + Vector((0.05, 0, 0)))
    W_ru = gradient_world('W_ruler', [(0.0, hexc('#0b0806')), (1.0, hexc('#1a1410'))], 1.0)
    cam, f0, f1, D, sc = piece('p10_ruler', [C_ru], W_ru, lens=60, fstop=7.0, clip=(0.001, 50), bloom=0.6,
                               threshold=1.0)
    t_cm = W('sentimeter') - 0.15
    for f in range(f0 - 1, f1 + 1):
        tt = f / FPS
        g = ease_out(clamp((tt - t_cm) / 0.5), 3)
        bar.location = (x4 + 0.005 * g, -0.0105, 0.0029)
        bar.scale = (0.01 * g, 0.0006, 0.0004)
        for c in caps:
            c.scale = (0.0004, 0.0035 * ease_out_back(clamp((tt - t_cm - 0.3) / 0.3)), 0.0004)
            c.keyframe_insert('scale', frame=f)
        bar.keyframe_insert('location', frame=f)
        bar.keyframe_insert('scale', frame=f)
        # tiny courier starts its journey along the centimetre
        u = clamp((tt - t_cm - 0.6) / 4.0)
        dot.location = (x4 + 0.0025 * ease_io(u), -0.0105, 0.0032)
        dot.scale = (0.00035 * smooth(clamp((tt - t_cm - 0.45) / 0.3)),) * 3
        dot.keyframe_insert('location', frame=f)
        dot.keyframe_insert('scale', frame=f)
    c = Vector((x4 + 0.005, -0.006, 0.0025))

    def cf(t, f):
        k = ease_io(t / D)
        tgt = Vector((lerp(RULER.x + 0.07, c.x, k), lerp(0.0, c.y, k), 0.0025))
        loc = tgt + Vector((lerp(0.05, 0.012, k), lerp(-0.22, -0.055, k), lerp(0.12, 0.032, k)))
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== ROAD (p11)
C_road = new_coll('SET_road', L)


def build_road():
    asphalt = new_mat('M_asphalt')
    t = NT(asphalt)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = 0.8
    tc = t.n('ShaderNodeTexCoord')
    sep = t.n('ShaderNodeSeparateXYZ')
    t.l(tc.outputs['Object'], sep.inputs[0])
    # centre dashes: |x| < 0.08 and fract(y/6) < 0.5
    ax = t.n('ShaderNodeMath', operation='ABSOLUTE')
    t.l(sep.outputs['X'], ax.inputs[0])
    lt = t.n('ShaderNodeMath', operation='LESS_THAN')
    lt.inputs[1].default_value = 0.008
    t.l(ax.outputs[0], lt.inputs[0])
    dv = t.n('ShaderNodeMath', operation='DIVIDE')
    dv.inputs[1].default_value = 0.0015
    t.l(sep.outputs['Y'], dv.inputs[0])
    fr = t.n('ShaderNodeMath', operation='FRACT')
    t.l(dv.outputs[0], fr.inputs[0])
    lt2 = t.n('ShaderNodeMath', operation='LESS_THAN')
    lt2.inputs[1].default_value = 0.5
    t.l(fr.outputs[0], lt2.inputs[0])
    mul = t.n('ShaderNodeMath', operation='MULTIPLY')
    t.l(lt.outputs[0], mul.inputs[0])
    t.l(lt2.outputs[0], mul.inputs[1])
    nz = t.n('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 3000.0
    mx = t.n('ShaderNodeMix', data_type='RGBA')
    mx.inputs['A'].default_value = hexc('#2a2a2e')
    mx.inputs['B'].default_value = hexc('#dcd6c4')
    t.l(mul.outputs[0], mx.inputs['Factor'])
    t.l(mx.outputs['Result'], b.inputs['Base Color'])
    bp = t.n('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.3
    t.l(nz.outputs['Fac'], bp.inputs['Height'])
    t.l(bp.outputs['Normal'], b.inputs['Normal'])
    t.l(b.outputs[0], t.out.inputs['Surface'])
    road = mesh_obj('road', plane_mesh('road_me', 1.0), C_road, asphalt, loc=ROAD + Vector((0, 1500, 0.002)),
                    scale=(7.0, 4000, 1))
    sand = new_mat('M_sand')
    t = NT(sand)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = 0.95
    nz = t.n('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.05
    tc = t.n('ShaderNodeTexCoord')
    t.l(tc.outputs['Object'], nz.inputs['Vector'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, [(0.3, hexc('#6e4a35')), (0.7, hexc('#a5744c'))])
    t.l(nz.outputs['Fac'], cr.inputs['Fac'])
    t.l(cr.outputs['Color'], b.inputs['Base Color'])
    t.l(b.outputs[0], t.out.inputs['Surface'])
    mesh_obj('ground', plane_mesh('ground_me', 1.0), C_road, sand, loc=ROAD, scale=(6000, 6000, 1))
    # far mountain silhouettes
    mtn = mat_principled('M_mtn', hexc('#3a2a3e'), rough=1.0)
    random.seed(8)
    for i in range(14):
        x = random.uniform(-2500, 2500)
        h = random.uniform(120, 380)
        o = mesh_obj(f'mtn{i}', cyl_mesh(f'mtn_me{i}', 1.0, 1.0, random.choice((5, 6, 9)), r2=0.0), C_road, mtn,
                     loc=ROAD + Vector((x, random.uniform(2600, 3200), h / 2 - 20)),
                     scale=(random.uniform(300, 700), random.uniform(200, 500), h))
        o.rotation_euler = (0, 0, random.uniform(0, 3))
    sun_dir = (0, 1, 0.045)
    W_road = gradient_world('W_road', [(0.0, hexc('#2a1a24')), (0.12, hexc('#ff8a4a')), (0.25, hexc('#e86a5a')),
                                       (0.55, hexc('#5a3a7a')), (1.0, hexc('#1a1a40'))], 1.0, sun_dir=sun_dir,
                            sun_col=hexc('#ffd59a'), sun_size=0.007, sun_str=12.0)
    sun = new_light('road_sun', C_road, 'SUN', 3.5, hexc('#ffb070'), ROAD, 0.03)
    sun.rotation_euler = Vector((0, 0, -1)).rotation_difference(-Vector(sun_dir).normalized()).to_euler()
    new_light('road_sky', C_road, 'SUN', 0.6, hexc('#8c7cff'), ROAD, 0.5).rotation_euler = (0.3, 0.2, 0)
    cam, f0, f1, D, sc = piece('p11_road', [C_her, C_road], W_road, lens=35, fstop=5.6, clip=(0.05, 6000),
                               bloom=0.6, threshold=1.0)
    y0 = 0.0

    def cf(t, f):
        k = ease_io(t / D)
        her_y = t * 1.25
        loc = ROAD + Vector((lerp(0.9, 1.6, k), lerp(-3.2, -4.0, k), lerp(0.9, 2.4, k)))
        tgt = ROAD + Vector((0, her_y + lerp(6, 40, k), lerp(1.2, 0.6, k)))
        return loc, tgt, 0.0, (ROAD + Vector((0, her_y, 1.0)) - loc).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== NETWORK (p14)
NET = Vector((0, 0, -2000))
C_net = new_coll('SET_net', L)


def build_net():
    random.seed(33)
    soma_me = K.blob_mesh('soma_me', 16, (1.0, 1.0, 0.85), 0.45, 0.65, 4, res=0.12)
    neuron_m = rim_glow_mat('M_neuron', hexc('#6f9bff'), strength=3.0, power=2.0, inner=0.25)
    soma_m = rim_glow_mat('M_soma', hexc('#a98bff'), strength=4.0, power=2.0, inner=0.6)
    mote_m = mat_emission('M_mote', hexc('#ffb556'), 14.0)
    paths = []
    somas = []
    for i in range(26):
        p = NET + Vector((random.uniform(-30, 30), random.uniform(-10, 70), random.uniform(-22, 22)))
        sc_ = random.uniform(0.7, 1.4)
        mesh_obj(f'soma{i}', soma_me, C_net, soma_m, loc=p, scale=sc_)
        somas.append(p)
    for i, p in enumerate(somas):
        for j in range(random.randint(4, 6)):                  # dendrites
            d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized()
            pts = [p]
            for s in range(7):
                d = (d + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * 0.4).normalized()
                pts.append(pts[-1] + d * random.uniform(0.8, 1.4))
            paths.append((pts, 0.09))
        q = somas[random.randrange(len(somas))]                  # one long axon to another neuron
        if (q - p).length < 5:
            continue
        mid = (p + q) / 2 + Vector((random.uniform(-6, 6), random.uniform(-6, 6), random.uniform(-6, 6)))
        pts = [bezier3(p, p.lerp(mid, 0.6), mid.lerp(q, 0.4), q, k / 30) for k in range(31)]
        paths.append((pts, 0.14))
    for i, (pts, d) in enumerate(paths):
        ob, sp = K.poly_curve(f'axn{i}', C_net, len(pts), d, neuron_m, res=2)
        K.set_pts(sp, pts, [lerp(1.0, 0.4, j / (len(pts) - 1)) for j in range(len(pts))])
    # far 'galaxy' of tiny lights = millions more
    far = K.glow_specks(C_net, 500, NET + Vector((0, 120, 0)), (160, 40, 110), 9, col='#ffb15c', strength=10,
                        size=(0.08, 0.25), name='farspk')
    # moving couriers
    me = ico_mesh('mote_me', 2, 1.0)
    long_paths = [p for p in paths if len(p[0]) > 10] + [p for p in paths if len(p[0]) <= 10][:60]
    motes = []
    for i in range(420):
        pth = long_paths[i % len(long_paths)][0]
        motes.append((mesh_obj(f'nm{i}', me, C_net, mote_m, scale=random.uniform(0.07, 0.13)), pth,
                      random.random(), random.uniform(0.12, 0.3)))
    W_net = gradient_world('W_net', [(0.0, hexc('#020208')), (0.5, hexc('#07082a')), (1.0, hexc('#0c0620'))], 1.0)
    cam, f0, f1, D, sc = piece('p14_million', [C_net], W_net, lens=30, fstop=4.0, clip=(0.05, 3000), bloom=1.0,
                               threshold=0.7)
    for f in range(f0 - 1, f1 + 1):
        tt = f / FPS
        for ob, pth, ph, spd in motes:
            k = (ph + tt * spd) % 1.0
            idx = k * (len(pth) - 1)
            a = int(idx)
            p = pth[a].lerp(pth[min(a + 1, len(pth) - 1)], idx - a)
            ob.location = p
            ob.keyframe_insert('location', frame=f)
    anchor = somas[0]
    near = min(somas, key=lambda s: (s - NET - Vector((0, 0, 0))).length)

    def cf(t, f):
        k = ease_in_out_sine(t / D)
        tgt = near.lerp(NET + Vector((0, 30, 0)), k)
        loc = near + Vector((lerp(4.0, 30, k), lerp(-10.0, -55, k), lerp(2.0, 14, k)))
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)


def ease_in_out_sine(x):
    x = clamp(x)
    return 0.5 - 0.5 * math.cos(math.pi * x)


# ================================================================== build all
key_her()
build_room()
build_xray()
build_mt()
build_ruler()
build_road()
build_net()
linearize_all()
ad = her.rig.animation_data
if ad and ad.action:
    for fc in iter_fcurves(ad.action):
        if fc.data_path in ('location', 'rotation_euler'):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'
out = ROOT / 'project.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False)
print('SAVED', out, [s.name for s in bpy.data.scenes])
