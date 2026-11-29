"""Build 'Kamin' (music-only short film, 60 fps). Needs MPFB -> run WITHOUT --factory-startup:
  blender -b -P kamin/scripts/01_build.py [-- --only s01_tie,s02_face]
One scene per shot (see lib/timeline.py). Characters are posed by per-frame baking (CONSTANT keys).
Shot choreography lives in shots_1.py (acts 1-2), shots_2.py (acts 3-4), shots_3.py (acts 5-7).
"""
import sys, math, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = HERE.parents[1]
sys.path.insert(0, str(PROJ / 'scripts' / 'lib'))
sys.path.insert(0, str(PROJ / 'nguap' / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE / 'lib'))
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
from mathutils.bvhtree import BVHTree
import bu
from timeline import PIECES, N as NFRAMES, T, FPS, W, H, frames, piece_list, ROOT
bu.W, bu.H, bu.FPS = W, H, FPS
from bu import *
import puppet as PU
from puppet import BK, bake_loc, bake_rot, bake_scale, bake_val, bake_cam
import poses as PO
from poses import V
import cast as CA
import sets_k as SK

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ONLY = None
if '--only' in argv:
    ONLY = set(argv[argv.index('--only') + 1].split(','))
FAST = '--fast' in argv

bpy.context.preferences.edit.keyframe_new_interpolation_type = 'CONSTANT'
for sc in list(bpy.data.scenes)[1:]:
    bpy.data.scenes.remove(sc)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
LIB = bpy.data.scenes[0]
LIB.name = 'LIBRARY'
L = LIB.collection
CAMS = new_coll('CAMERAS', L)
ASSETS = ROOT / 'assets'
PL = piece_list()
PSET = {p['name']: p['set'] for p in PL}


def want(name):
    return ONLY is None or name in ONLY


# =================================================================== CAST (create humans BEFORE shared materials)
CH = new_coll('CHARACTERS', L)
FEM, MAL = ['female_elegantsuit01'], ['male_casualsuit01']
Nn = CA.person('N', CH, 0.0, 'young_asian_female', 'ponytail01', FEM, eyebrows='eyebrow010', weight=0.45, muscle=0.42)
Dd = CA.person('D', CH, 0.0, 'young_asian_female', 'long01', FEM, eyebrows='eyebrow002', weight=0.52, muscle=0.45,
               age=0.4)
Tt = CA.person('T', CH, 0.0, 'young_asian_female', 'braid01', FEM, eyebrows='eyebrow005', weight=0.5, muscle=0.5,
               age=0.44)
Rr = CA.person('R', CH, 0.0, 'young_asian_female', 'bob02', FEM, hair_tint=(0.09, 0.05, 0.03, 1), eyebrows='eyebrow003', weight=0.6, muscle=0.45,
               race=dict(asian=0.7, caucasian=0.2, african=0.1))
Bb = CA.person('B', CH, 1.0, 'young_asian_male', 'short02', MAL, eyebrows='eyebrow001', weight=0.55, muscle=0.6)
Kk = CA.person('K', CH, 1.0, 'young_asian_male', 'short04', MAL, eyebrows='eyebrow007', weight=0.45, muscle=0.5,
               age=0.4)
Oo = CA.person('O', CH, 1.0, 'young_asian_male', 'short01', MAL, eyebrows='eyebrow009', weight=0.6, muscle=0.55,
               race=dict(asian=0.6, caucasian=0.0, african=0.4))
Ee = CA.person('E', CH, 0.0, 'young_asian_female', 'bob01', FEM, eyebrows='eyebrow004', weight=0.55, muscle=0.45)
Ff = CA.person('F', CH, 1.0, 'young_asian_male', 'short03', MAL, eyebrows='eyebrow006', weight=0.5, muscle=0.5,
               age=0.38)
MOM = CA.person('MOM', CH, 0.0, 'middleage_asian_female', 'ponytail01', FEM, eyebrows='eyebrow002', age=0.72,
                weight=0.6, muscle=0.45, uniform=False, outfit_tint=True, top=(0.45, 0.16, 0.18, 1),
                bottom=(0.12, 0.09, 0.08, 1), hair_tint=(0.03, 0.022, 0.02, 1))
DAD = CA.person('DAD', CH, 1.0, 'middleage_asian_male', 'short03', ['male_casualsuit03'], eyebrows='eyebrow008',
                age=0.78, weight=0.62, muscle=0.55, uniform=False, outfit_tint=True, top=(0.32, 0.42, 0.55, 1),
                bottom=(0.10, 0.10, 0.12, 1))
CAST = [Nn, Dd, Tt, Rr, Bb, Kk, Oo, Ee, Ff, MOM, DAD]
BYTAG = {p.tag: p for p in CAST}
print('cast ok', flush=True)

# dirt on N's uniform (animated value)
def _add_dirt(pp):
    cl = next(o for o in pp.h.objs if o.type == 'MESH' and 'elegantsuit' in o.name)
    m = cl.data.materials[0]
    vals = []

    def walk(nt):
        for n in list(nt.nodes):
            if n.bl_idname == 'ShaderNodeGroup' and n.node_tree:
                walk(n.node_tree)
            if n.bl_idname == 'ShaderNodeBsdfPrincipled':
                inp = n.inputs['Base Color']
                src = inp.links[0].from_socket
                tc = nt.nodes.new('ShaderNodeTexCoord')
                nz = nt.nodes.new('ShaderNodeTexNoise')
                nz.inputs['Scale'].default_value = 9.0
                nz.inputs['Detail'].default_value = 8.0
                nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
                cr = nt.nodes.new('ShaderNodeValToRGB')
                ramp_set(cr, [(0.52, (0, 0, 0, 1)), (0.68, (1, 1, 1, 1))])
                nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
                val = nt.nodes.new('ShaderNodeValue')
                val.name = 'DIRT'
                val.outputs[0].default_value = 0.0
                mul = nt.nodes.new('ShaderNodeMath')
                mul.operation = 'MULTIPLY'
                nt.links.new(cr.outputs['Color'], mul.inputs[0])
                nt.links.new(val.outputs[0], mul.inputs[1])
                mix = nt.nodes.new('ShaderNodeMix')
                mix.data_type = 'RGBA'
                mix.inputs['B'].default_value = (0.20, 0.15, 0.10, 1)
                nt.links.new(mul.outputs[0], mix.inputs['Factor'])
                nt.links.new(src, mix.inputs['A'])
                nt.links.new(mix.outputs['Result'], inp)
                vals.append((nt, f'nodes["{val.name}"].outputs[0].default_value'))
    walk(m.node_tree)
    return vals


DIRT = _add_dirt(Nn)


def key_dirt(f, v):
    for nt, path in DIRT:
        BK.put(nt, path, f, v)


# skin raycast for tears / earbuds (N rest pose)
_dg = bpy.context.evaluated_depsgraph_get()
_bev = Nn.h.body.evaluated_get(_dg)
_me = _bev.to_mesh()
_VS = [Nn.h.body.matrix_world @ v.co for v in _me.vertices]
NBVH = BVHTree.FromPolygons(_VS, [p.vertices[:] for p in _me.polygons])
_bev.to_mesh_clear()
HC = Nn.head0 + Vector((0, -0.02, 0.07))


def skin(p, inset=-0.002, center=HC):
    d = (Vector(p) - center).normalized()
    hit = NBVH.ray_cast(center + d * 0.35, -d, 0.6)
    return p if hit[0] is None else hit[0] - d * inset


_ear = [v for v in _VS if 1.36 < v.z < 1.45 and -0.07 < v.y < 0.01]
EAR = {s: max(_ear, key=lambda v: v.x * sg) for s, sg in (('L', 1), ('R', -1))}

# =================================================================== SETS
SET = new_coll('SETS', L)
SM = SK.mats()
S_home = SK.build_home(SET, ASSETS)
S_street = SK.build_street(SET, ASSETS)
S_corr = SK.build_corridor(SET, ASSETS)
S_class = SK.build_class(SET, ASSETS)
S_cant = SK.build_canteen(SET, ASSETS)
S_wc = SK.build_toilet(SET, ASSETS)
S_bed = SK.build_bedroom(SET, ASSETS)
print('sets ok', flush=True)

# =================================================================== PROPS
PR = new_coll('PROPS', L)


def bone_child(ob, pp, bone, rest_loc):
    """parent ob to a bone; ob.location is then given in REST world coordinates of the character"""
    rig = pp.rig
    b = rig.data.bones[bone]
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = bone
    ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    ob.location = rest_loc
    return ob


# earbuds (N)
EB = {}
for s, sg in (('L', 1), ('R', -1)):
    e = mesh_obj(f'N_earbud_{s}', uv_sphere_mesh('eb_me', 16, 8, 1.0), Nn.coll, SM['earbud'])
    e.scale = (0.0075, 0.0075, 0.0085)
    bone_child(e, Nn, 'head', EAR[s] + Vector((-0.004 * sg, -0.004, -0.004)))
    EB[s] = e

# tears (N, D): small glossy drops sliding along a cheek path (rest coords)
M_TEAR = mat_principled('M_tear', (0.9, 0.95, 1.0, 1), 0.02, transmission=0.6, ior=1.33, coat=1.0, spec=1.0,
                        alpha=0.75)


def tear_path(pp, side, bvh_skin):
    sg = 1 if side == 'L' else -1
    e = pp.eyes0
    pts = [e + Vector((0.030 * sg, -0.025, -0.016)), e + Vector((0.034 * sg, -0.03, -0.035)),
           e + Vector((0.036 * sg, -0.028, -0.06)), e + Vector((0.033 * sg, -0.026, -0.085)),
           e + Vector((0.028 * sg, -0.03, -0.11))]
    return [bvh_skin(p) for p in pts]


TEARS = {}
for s in 'LR':
    path = tear_path(Nn, s, skin)
    drops = []
    for i in range(2):
        o = mesh_obj(f'N_tear_{s}{i}', uv_sphere_mesh('tear_me', 16, 10, 1.0), Nn.coll, M_TEAR)
        o.scale = (0, 0, 0)
        bone_child(o, Nn, 'head', path[0])
        drops.append(o)
    TEARS[s] = (path, drops)


def key_tears(f, amt_L, amt_R, t, speed=0.35, size=1.0):
    """amt 0..1: 0 = dry; tears roll down repeatedly when > 0"""
    for s, amt in (('L', amt_L), ('R', amt_R)):
        path, drops = TEARS[s]
        for i, o in enumerate(drops):
            if amt <= 0.01:
                bake_scale(o, f, 0.0)
                bake_loc(o, f, path[0])
                continue
            u = ((t * speed + i * 0.5 + (0.27 if s == 'R' else 0)) % 1.0)
            x = u * (len(path) - 1)
            j = min(int(x), len(path) - 2)
            p = path[j].lerp(path[j + 1], x - j)
            r = 0.0032 * size * amt * (0.6 + 0.4 * math.sin(math.pi * min(1, u * 1.3)))
            bake_loc(o, f, p)
            bake_scale(o, f, (r * 0.8, r * 0.7, r * 1.4))


# phone screens (materials)
def SCR(name, strength=1.4):
    return SK.screen_mat('M_' + name, ASSETS / f'{name}.png', strength)


SCR_GROUP = [SCR(f'scr_group{i}') for i in range(4)]
SCR_MUM = [SCR(f'scr_mum{i:02d}') for i in range(12)]
SCR_REC = SCR('scr_rec')
SCR_LOCK_IBU = SCR('scr_lock_ibu')
SCR_F1, SCR_F2 = SCR('scr_friend1'), SCR('scr_friend2')
SCR_OFF = SCR('scr_off', 0.0)


def make_phone(name, coll, mats):
    root, scr = SK.phone(name, coll, mats)
    root.rotation_mode = 'XYZ'
    return root, scr


def key_screen(scr, f, idx):
    for i, p in enumerate(scr):
        BK.put(p, 'hide_render', f, 0 if i == idx else 1)


def phone_pose(root, f, pos, face_dir, up_hint=(0, 0, 1), roll=0.0):
    """place a phone at pos with its screen facing face_dir (world)"""
    z = Vector(face_dir).normalized()
    y = (Vector(up_hint) - z * z.dot(Vector(up_hint))).normalized()
    x = y.cross(z)
    Mx = Matrix((x, y, z)).transposed()
    if roll:
        Mx = Mx @ Matrix.Rotation(roll, 3, 'Z')
    bake_loc(root, f, pos)
    bake_rot(root, f, Mx.to_euler('XYZ'))


# =================================================================== helpers
def RZ(face):
    return Matrix.Rotation(math.radians(face), 3, 'Z')


def W_(at, face, p):
    return Vector(at) + RZ(face) @ Vector(p)


def face_to(src, dst):
    d = Vector(dst) - Vector(src)
    return math.degrees(math.atan2(d.x, -d.y))


def est_eye(pp, P):
    """exact world position of the eyes for pose P (FK of root/spine/neck/head)"""
    return pp.eye_world(P)

def est_point(pp, P, local):
    return W_(P.get('at', (0, 0, 0)), P.get('face', 0), local)


def aim(P, pp, tgt, w=1.0, eye=None):
    """turn spine/neck/head toward a world target (adds to existing angles)"""
    eye = eye or est_eye(pp, P)
    d = RZ(-P.get('face', 0)) @ (Vector(tgt) - eye)
    yaw = max(-85, min(85, math.degrees(math.atan2(d.x, -d.y)))) * w
    pitch = max(-40, min(50, math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y))))) * w
    PO.add(P, 'spine', (0, yaw * 0.2, 0))
    PO.add(P, 'neck', (pitch * 0.4, yaw * 0.35, 0))
    PO.add(P, 'head', (pitch * 0.6, yaw * 0.45, 0))
    return P


def place(P, at, face):
    P['at'] = Vector(at)
    P['face'] = face
    return P


def ez(x):
    return smooth(clamp(x))


def kk(t, a, b):
    """eased 0..1 between seconds a and b"""
    return smooth(clamp((t - a) / (b - a))) if b > a else (1.0 if t >= b else 0.0)


_BL = {}


def blinks(tag, seed):
    rnd = random.Random(seed)
    out, t = [], rnd.uniform(0.5, 2.5)
    while t < T + 5:
        out.append(t)
        t += rnd.uniform(2.2, 4.8)
    _BL[tag] = out


for i, p in enumerate(CAST):
    blinks(p.tag, 100 + i)


def EX(pp, e, f, mult=1.0):
    """expression with natural blinks (global time)"""
    return PO.blink(dict(e), f / FPS, _BL[pp.tag])


def hand_w(pp, P, side):
    """world position of a hand target (wrist) for pose P"""
    hd = P.get(f'hand_{side}')
    hd = pp.hang(side) if hd is None else Vector(hd)
    return W_(P.get('at', (0, 0, 0)), P.get('face', 0), hd)


def walkP(pp, start, face, t, speed=1.0, stride=0.30, arms=1.0, t0=0.0):
    """walk cycle from 'start' along the facing direction; returns (P, position)"""
    tt = t - t0
    d = PO.walk_dist(pp, tt, speed, stride)
    P = PO.walk(pp, tt, speed, stride, arms)
    pos = Vector(start) + RZ(face) @ Vector((0, -d, 0))
    place(P, pos, face)
    return P, pos


def handheld(t, amp=0.004, seed=0, freq=1.3):
    return shake(t, amp, freq, seed)


# =================================================================== scene factory
SHOTS = {}


def shot(fn):
    SHOTS[fn.__name__] = fn
    return fn


SET_COLLS = dict(home=[S_home.coll], street=[S_street.coll], corridor=[S_corr.coll, S_corr.l_cold],
                 klass=[S_class.coll, S_class.l_day], class_cold=[S_class.coll, S_class.l_cold],
                 canteen=[S_cant.coll], toilet=[S_wc.coll], bedroom=[S_bed.coll],
                 light=[S_corr.coll, S_corr.l_gold])
SET_WORLD = dict(home=S_home.world, street=S_street.world, corridor=S_corr.world_cold, klass=S_class.world,
                 class_cold=S_class.world_cold, canteen=S_cant.world, toilet=S_wc.world, bedroom=S_bed.world,
                 light=S_corr.world_gold)
PARK = {}          # set -> list of (owner, path, value) defaults keyed at every shot start of that set


def park_add(setname, owner, path, value):
    PARK.setdefault(setname, []).append((owner, path, value))


class Ctx:
    pass


def scene(name, mood, chars, lens=50, fstop=2.8, samples=24, exposure=-0.3, bloom=0.25, threshold=1.2,
          extra=(), look='AgX - Medium High Contrast'):
    f0, f1 = frames(name)
    sc = bpy.data.scenes.new(name)
    setup_scene(sc, samples, motion_blur=False)
    try:
        sc.view_settings.look = look
    except Exception:
        pass
    sc.view_settings.exposure = exposure
    for c in SET_COLLS[mood] + list(extra):
        sc.collection.children.link(c)
    for pp in chars:
        sc.collection.children.link(pp.coll)
    cam = new_camera('CAM_' + name, CAMS, lens=lens, fstop=fstop, clip=(0.01, 300))
    cam.data.sensor_width = 36
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.world = SET_WORLD[mood]
    compositor(sc, bloom=bloom, threshold=threshold)
    sc.frame_start, sc.frame_end = f0, f1 - 1
    sc.render.filepath = str(ROOT / 'renders' / name / '')
    sc.eevee.use_shadows = True
    try:
        sc.eevee.shadow_resolution_scale = 1.0
    except Exception:
        pass
    for owner, path, v in PARK.get(mood, []):
        BK.put(owner, path, f0, v)
    c = Ctx()
    c.sc, c.cam, c.f0, c.f1, c.D, c.name = sc, cam, f0, f1, (f1 - f0) / FPS, name
    # N's accessories default: no earbuds, no tears, clean uniform
    if Nn in chars:
        for e in EB.values():
            bake_scale(e, f0, 0.0)
        key_tears(f0, 0, 0, 0)
        key_dirt(f0, 0.0)
    return c


def frames_of(c):
    for f in range(c.f0, c.f1):
        t = (f - c.f0) / FPS
        yield f, t, t / c.D


def earbuds(f, L=1.0, R=1.0):
    bake_scale(EB['L'], f, (0.0075 * L, 0.0075 * L, 0.0085 * L))
    bake_scale(EB['R'], f, (0.0075 * R, 0.0075 * R, 0.0085 * R))


# =================================================================== shot choreography
for part in ('shots_1.py', 'shots_2.py', 'shots_3.py'):
    p = HERE / part
    if p.exists():
        exec(compile(p.read_text(), str(p), 'exec'))

made = 0
for pc in PL:
    n = pc['name']
    if not want(n):
        continue
    fn = SHOTS.get(n)
    if fn is None:
        print('MISSING SHOT', n, flush=True)
        continue
    fn()
    made += 1
print('shots', made, flush=True)
print('keys', BK.flush(), flush=True)
LIB.frame_set(0)
out = ROOT / ('project_test.blend' if ONLY else 'project.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(out))
print('saved', out, flush=True)
