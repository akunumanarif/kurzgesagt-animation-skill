"""Build 'Kenapa Nguap Menular' (needs the MPFB extension -> run WITHOUT --factory-startup):
  blender -b -P nguap/scripts/01_build.py
All character animation is a function of GLOBAL time (expressions, yawns, placement), so the same humans can be
reused by every piece; each piece is one Blender scene with its own camera / lights / collections.
"""
import sys, math, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts' / 'lib'))
sys.path.insert(0, str(HERE / 'lib'))                 # nguap timeline shadows vid1 timeline
import bpy
from mathutils import Vector, Matrix, Euler
from bu import *
import sets_b as SB
from sets import Photon
from humans import Human, xray_mat, xray_copy, recolor_material
from dog import Dog
from timeline import PIECES, N, T, FPS, W, S, frames, piece_list, ROOT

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

HEAD_TILT = 1.0          # sign of a "head back" rotation on the MPFB head bone (X axis)

# ------------------------------------------------------------------ characters (all built at the origin)
C_main = new_coll('CH_main', L)
main = Human('main', C_main, dict(asian=0.85, caucasian=0.1, african=0.05), 'young_asian_male', 'short02',
             ['male_casualsuit03'], hair_tint=(0.12, 0.09, 0.07, 1))
C_friend = new_coll('CH_friend', L)
friend = Human('fr', C_friend, dict(asian=0.85, caucasian=0.1, african=0.05), 'young_asian_female', 'bob02',
               ['female_elegantsuit01'], eyebrows='eyebrow010', gender=0.0, weight=0.5, muscle=0.45,
               hair_tint=(0.05, 0.035, 0.03, 1))
for _o in friend.objs:
    if _o.type == 'MESH' and 'elegantsuit' in _o.name:
        for _m in _o.data.materials:
            recolor_material(_m, (0.78, 0.52, 0.16, 1), sat=0.0, val=1.0)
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
C_stranger = new_coll('CH_stranger', L)
stranger = Human('st', C_stranger, dict(asian=0.0, caucasian=0.95, african=0.05), 'young_caucasian_male', 'short01',
                 ['male_casualsuit05'], eyebrows='eyebrow002')
C_owner = new_coll('CH_owner', L)
owner = Human('ow', C_owner, dict(asian=0.8, caucasian=0.1, african=0.1), 'middleage_asian_male', 'short03',
              ['male_casualsuit01'], eyebrows='eyebrow005', age=0.62, weight=0.62)
HUMANS = dict(main=main, friend=friend, stranger=stranger, owner=owner)
for h in HUMANS.values():
    h.relax_arms()
    h.eyes0 = h.eyes.copy()
    h.M0 = h.rig.matrix_world.copy()

# ------------------------------------------------------------------ layouts (rig placement per set)
COUCH = Vector((30, 0, 0))
LAYOUT = {
    'solo': dict(main=((0, 0, 0), 0)),
    'row': dict(friend=((-1.9, 0.15, 0), 0), owner=((-1.27, 0.08, 0), 0), stranger=((-0.64, 0.04, 0), 0),
                main=((0, 0, 0), 0)),
    'xray': dict(main=((0, 0, 0), 0)),
    'xray2': dict(friend=((-0.56, 0, 0.06), 90), main=((0, 0, 0), -90)),
    'bond': dict(friend=((-0.44, 0.02, 0.0), 14), main=((0, 0, 0), -12), stranger=((0.95, 0.75, 0), -10)),
    'couch': dict(owner=(tuple(COUCH + Vector((-0.1, 0.08, -0.40))), 0)),
}
SET_OF = {p['name']: p['set'] for p in piece_list()}


def placement(h_name, set_name):
    loc, rz = LAYOUT[set_name].get(h_name, ((0, -40, -40), 0))      # parked far away when not used
    return Matrix.Translation(Vector(loc)) @ Euler((0, 0, math.radians(rz))).to_matrix().to_4x4()


def eyes_in(h_name, set_name):
    return placement(h_name, set_name) @ HUMANS[h_name].eyes0


def present(h_name):
    return [p for p in piece_list() if h_name in LAYOUT[p['set']]]


def key_placements():
    for hn, h in HUMANS.items():
        for p in piece_list():
            M = placement(hn, p['set'])
            h.rig.matrix_world = M @ h.M0
            for f in (p['f0'], p['f1'] - 1):
                h.rig.keyframe_insert('location', frame=f)
                h.rig.keyframe_insert('rotation_euler', frame=f)


# ------------------------------------------------------------------ expressions (functions of global time)
FACE_KEYS = ['jawOpen', 'mouthFunnel', 'eyeSquintLeft', 'eyeSquintRight', 'eyeBlinkLeft', 'eyeBlinkRight',
             'browInnerUp', 'browOuterUpLeft', 'browOuterUpRight', 'noseSneerLeft', 'noseSneerRight',
             'cheekSquintLeft', 'cheekSquintRight', 'mouthLowerDownLeft', 'mouthLowerDownRight', 'mouthUpperUpLeft',
             'mouthUpperUpRight', 'mouthSmileLeft', 'mouthSmileRight', 'eyeLookDownLeft', 'eyeLookDownRight',
             'mouthStretchLeft', 'mouthStretchRight', 'browDownLeft', 'browDownRight', 'mouthClose',
             'eyeWideLeft', 'eyeWideRight', 'mouthLeft', 'mouthRight']
YAWN = dict(jawOpen=1.5, mouthFunnel=0.2, eyeSquintLeft=1.0, eyeSquintRight=1.0, eyeBlinkLeft=1.0, eyeBlinkRight=1.0,
            browInnerUp=1.0, browOuterUpLeft=0.4, browOuterUpRight=0.4, noseSneerLeft=0.5, noseSneerRight=0.5,
            cheekSquintLeft=0.7, cheekSquintRight=0.7, mouthLowerDownLeft=0.3, mouthLowerDownRight=0.3,
            mouthUpperUpLeft=0.2, mouthUpperUpRight=0.2)
SLEEPY = dict(eyeBlinkLeft=0.34, eyeBlinkRight=0.36, browInnerUp=0.15, eyeSquintLeft=0.1, eyeSquintRight=0.1)
SMIRK = dict(mouthSmileLeft=0.55, mouthSmileRight=0.15, browOuterUpLeft=0.35, eyeSquintLeft=0.25,
             eyeSquintRight=0.15, mouthLeft=0.12, eyeBlinkLeft=0.2, eyeBlinkRight=0.25)
SOFT_SMILE = dict(mouthSmileLeft=0.45, mouthSmileRight=0.45, cheekSquintLeft=0.25, cheekSquintRight=0.25,
                  eyeSquintLeft=0.2, eyeSquintRight=0.2)


def blend(a, b, k):
    keys = set(a) | set(b)
    return {x: lerp(a.get(x, 0.0), b.get(x, 0.0), k) for x in keys}


def full(d):
    return {k: d.get(k, 0.0) for k in FACE_KEYS}


def yawn_k(t, t0, dur):
    """0 -> 1 (open 45%) -> hold -> 0 (close)"""
    x = (t - t0) / dur
    if x <= 0 or x >= 1:
        return 0.0
    if x < 0.45:
        return ease_io(x / 0.45, 2)
    if x < 0.68:
        return 1.0 + 0.04 * math.sin((x - 0.45) / 0.23 * math.pi)
    return 1.0 - ease_io((x - 0.68) / 0.32, 2)


def blink_k(t, times, d=0.16):
    v = 0.0
    for tb in times:
        x = (t - tb) / d
        if 0 < x < 1:
            v = max(v, math.sin(x * math.pi))
    return v


# yawn events: (start, duration, amplitude)
YAWNS = dict(
    friend=[(2.22, 1.9, 1.0), (10.55, 1.7, 0.95), (15.95, 1.8, 1.0)],
    owner=[(3.25, 1.7, 0.95), (22.25, 1.9, 1.0)],
    stranger=[(3.5, 1.6, 0.9)],
    main=[(3.80, 1.75, 1.0), (7.95, 1.55, 1.05), (13.55, 2.15, 1.1), (17.30, 1.85, 1.0)],
)
BLINKS = dict(main=[5.2, 10.2, 15.95, 19.8, 23.0, 27.3], friend=[4.6, 9.2, 13.9, 19.4, 21.2],
              owner=[5.0, 24.6, 25.9], stranger=[2.5, 5.6, 17.2, 20.6])

LOOP_A = S(6)['start']           # p17 starts (camera return)
LOOP_B = S(1)['end']             # p01 ends


def loop_u(t):
    """continuous time across the seam: p17 -> [-(T-LOOP_A), 0), p01 -> [0, LOOP_B)"""
    return t - T if t > T / 2 else t


def seam_damp(u, w=0.4):
    return smooth(abs(u) / w)


def main_loop_expr(u):
    """sleepy, with a knowing smirk that builds on 'Aku udah kasih tahu' and holds through the hook"""
    t_smirk = W('aku') - T          # ~ -1.9
    k = smooth(ramp(u, t_smirk - 0.1, t_smirk + 0.6)) * (1 - smooth(ramp(u, 1.2, LOOP_B)))
    d = blend(SLEEPY, blend(SLEEPY, SMIRK, 0.85), k)
    # a slow, heavy blink in the middle of the return (far from the seam)
    b = blink_k(u, [-3.4], 0.35)
    d['eyeBlinkLeft'] = max(d['eyeBlinkLeft'], b)
    d['eyeBlinkRight'] = max(d['eyeBlinkRight'], b)
    return d


def expr_of(hn, t):
    in_loop = hn == 'main' and (t >= LOOP_A or t < LOOP_B)
    if in_loop:
        base = main_loop_expr(loop_u(t))
    else:
        base = {}
        if hn == 'main':
            # gets sleepier after every yawn it sees
            base = blend({}, SLEEPY, 0.6 * smooth(ramp(t, 4.6, 6.2)))
            base['eyeLookDownLeft'] = base['eyeLookDownRight'] = 0.55 * smooth(ramp(t, 6.0, 6.5)) * (t < 8.1)
            if 12.6 < t < 13.3:                    # 'latihan': the jaw rehearses
                tw = math.sin((t - 12.6) / 0.7 * math.pi)
                base['jawOpen'] = 0.22 * tw
                base['eyeSquintLeft'] = base['eyeSquintRight'] = 0.3 * tw
        if hn in ('main', 'friend') and 19.0 < t < LOOP_A:
            base = blend(base, SOFT_SMILE, smooth(ramp(t, 19.1, 19.8)) * (1 - smooth(ramp(t, 21.9, 22.1))))
        if hn == 'owner' and t > 23.6:
            base = blend(base, SOFT_SMILE, smooth(ramp(t, 24.2, 24.9)))
        if hn == 'stranger' and 15.0 < t < 22:
            base = dict(base, eyeLookDownLeft=0.35, eyeLookDownRight=0.35)
    k = 0.0
    for t0, dur, amp in YAWNS.get(hn, []):
        k = max(k, yawn_k(t, t0, dur) * amp)
    d = blend(base, YAWN, min(k, 1.0))
    if k > 1:
        d['jawOpen'] *= k
    bl = blink_k(t, BLINKS.get(hn, []))
    d['eyeBlinkLeft'] = max(d.get('eyeBlinkLeft', 0), bl)
    d['eyeBlinkRight'] = max(d.get('eyeBlinkRight', 0), bl)
    return full(d), k


def key_humans():
    for hn, h in HUMANS.items():
        hb = h.pb('head')
        hb.rotation_mode = 'XYZ'
        nb = h.pb('neck02') if 'neck02' in h.rig.pose.bones else h.pb('neck01')
        nb.rotation_mode = 'XYZ'
        frs = set()
        for p in present(hn):
            frs.update(range(p['f0'] - 1, p['f1'] + 1))
        for f in sorted(frs):
            t = (f % N) / FPS
            d, k = expr_of(hn, t)
            h.key_expr(f, d)
            tilt = math.radians(14) * min(k, 1.1) * HEAD_TILT
            hb.rotation_euler = (-tilt * 0.6, 0, 0)
            nb.rotation_euler = (-tilt * 0.4, 0, 0)
            hb.keyframe_insert('rotation_euler', frame=f)
            nb.keyframe_insert('rotation_euler', frame=f)


# ------------------------------------------------------------------ sets
def lights(name, center, **kw):
    c = new_coll('L_' + name, L)
    SB.studio_lights(c, center, tag=name, **kw)
    return c


W_studio = SB.studio_world('W_studio')
W_warm = SB.gradient_world('W_warm', [(0.0, hexc('#5a3a28')), (0.5, hexc('#c48a5a')), (1.0, hexc('#e8c49a'))], 0.9)
W_xray = SB.gradient_world('W_xray', [(0.0, hexc('#02060f')), (0.5, hexc('#0a2242')), (1.0, hexc('#04101f'))], 1.0)

E_solo = eyes_in('main', 'solo')
L_solo = lights('solo', E_solo)
row_c = sum((eyes_in(h, 'row') for h in LAYOUT['row']), Vector()) / 4
L_row = lights('row', row_c, key=160, rim=200, fill=40)
E_bm, E_bf, E_bs = eyes_in('main', 'bond'), eyes_in('friend', 'bond'), eyes_in('stranger', 'bond')
L_bond = lights('bond', (E_bm + E_bf) / 2, key=110, rim=140, fill=30)

# ---- x-ray: see-through skin + glowing brains
XR = xray_mat('M_xray_skin')
skip = ('eyelash', 'eyebrow', 'teeth', 'tongue', 'short', 'bob0', 'high-poly', 'casualsuit', 'elegantsuit')
C_xr = new_coll('SET_xray', L)
xray_copy(main, C_xr, XR, 'xm', skip)
C_xr.objects.link(main.rig)
C_xr2 = new_coll('SET_xray_friend', L)
xray_copy(friend, C_xr2, XR, 'xf', skip)
C_xr2.objects.link(friend.rig)


def brain_mat(name, col='#ff9fb8', glow='#ff6f9a'):
    m = new_mat(name)
    t = NT(m)
    bs = t.n('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = hexc(col)
    bs.inputs['Roughness'].default_value = 0.4
    lw = t.n('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.2
    inv = t.n('ShaderNodeMath', operation='SUBTRACT')
    inv.inputs[0].default_value = 1.0
    t.l(lw.outputs['Facing'], inv.inputs[1])
    val = t.n('ShaderNodeValue')
    val.name = 'GLOW'
    val.outputs[0].default_value = 1.0
    mul = t.n('ShaderNodeMath', operation='MULTIPLY_ADD')
    t.l(inv.outputs[0], mul.inputs[0])
    t.l(val.outputs[0], mul.inputs[1])
    t.l(val.outputs[0], mul.inputs[2])
    mul2 = t.n('ShaderNodeMath', operation='MULTIPLY')
    mul2.inputs[1].default_value = 0.7
    t.l(mul.outputs[0], mul2.inputs[0])
    em = t.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexc(glow)
    t.l(mul2.outputs[0], em.inputs['Strength'])
    add = t.n('ShaderNodeAddShader')
    t.l(bs.outputs[0], add.inputs[0])
    t.l(em.outputs[0], add.inputs[1])
    t.l(add.outputs[0], t.out.inputs['Surface'])
    return m, val.outputs[0]


def build_brain(coll, tag, center, yaw=0.0):
    m, glow = brain_mat('M_brain_' + tag)
    tex = bpy.data.textures.new('T_gyri_' + tag, 'CLOUDS')
    tex.noise_basis = 'VORONOI_CRACKLE'
    tex.noise_scale = 0.07
    root = bpy.data.objects.new('brain_' + tag, None)
    coll.objects.link(root)
    root.location = center
    root.rotation_euler = (0, 0, math.radians(yaw))
    for sx in (1, -1):
        me = ico_mesh('brain_hemi', 5, 1.0)
        ob = mesh_obj(f'brain_{tag}_{sx}', me, coll, m, loc=(0.0215 * sx, 0, 0), scale=(0.021, 0.056, 0.036))
        add_mod(ob, 'DISPLACE', texture=tex, strength=0.22, mid_level=0.6)
        ob.parent = root
    stem = mesh_obj('brain_stem_' + tag, uv_sphere_mesh('stem_m', 24, 12, 1.0), coll, m, loc=(0, 0.018, -0.036),
                    scale=(0.011, 0.013, 0.026))
    stem.parent = root
    spot = mesh_obj('brain_spot_' + tag, uv_sphere_mesh('spot_m', 24, 12, 1.0), coll,
                    SB.rim_glow_mat('M_spot_' + tag, hexc('#ffe27a'), 6.0, 1.2, 2.0), loc=(0.0, -0.01, 0.032),
                    scale=0.0)
    spot.parent = root
    return dict(root=root, glow=glow, spot=spot)


def brain_center(hn, set_name):
    M = placement(hn, set_name)
    return M @ (HUMANS[hn].eyes0 + Vector((0, 0.06, 0.058)))


C_brain = new_coll('SET_brain', L)
brain_m = build_brain(C_brain, 'main', brain_center('main', 'xray'))
C_brain2 = new_coll('SET_brain2', L)
brain_m2 = build_brain(C_brain2, 'main2', brain_center('main', 'xray2'), -90)
brain_f = build_brain(C_brain2, 'fr', brain_center('friend', 'xray2'), 90)
C_sig = new_coll('SET_signal', L)
signal = Photon(C_sig, 0.010, name='signal')
C_xrl = new_coll('L_xray', L)
new_light('xr_key', C_xrl, 'AREA', 30, hexc('#ffe8e8'), E_solo + Vector((0.4, -0.8, 0.2)), 1.0, target=E_solo)
new_light('xr_rim', C_xrl, 'AREA', 60, hexc('#9fd8ff'), E_solo + Vector((-0.5, 0.6, 0.4)), 0.8, target=E_solo)

# ---- sound rings
C_rings = new_coll('SET_rings', L)


def ring_mat():
    m = new_mat('M_ring')
    t = NT(m)
    oi = t.n('ShaderNodeObjectInfo')
    mul = t.n('ShaderNodeMath', operation='MULTIPLY')
    mul.inputs[1].default_value = 9.0
    t.l(oi.outputs['Alpha'], mul.inputs[0])
    em = t.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexc('#dff6ff')
    t.l(mul.outputs[0], em.inputs['Strength'])
    t.l(em.outputs[0], t.out.inputs['Surface'])
    return m


RM = ring_mat()
RINGS = []
for i in range(6):
    cu = bpy.data.curves.new(f'ring{i}', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.0035
    cu.bevel_resolution = 2
    sp = cu.splines.new('POLY')
    sp.points.add(47)
    for j, pt in enumerate(sp.points):
        a = j / 48 * math.tau
        pt.co = (0, math.cos(a), math.sin(a), 1)
    sp.use_cyclic_u = True
    ob = bpy.data.objects.new(f'ring{i}', cu)
    cu.materials.append(RM)
    C_rings.objects.link(ob)
    RINGS.append(ob)

# ---- the word "nguap"
C_word = new_coll('SET_word', L)
WM = mat_principled('M_word', hexc('#ffffff'), 0.3, emit=hexc('#ffffff'), emit_str=1.2)
word = SB.text_obj('word', C_word, 'nguap', 0.04, WM, E_solo + Vector((0, -0.34, -0.03)),
                   rot=(math.radians(90), 0, 0), weight='Bold', align='CENTER', extrude=0.008)
word.data.align_y = 'CENTER'

# ---- connection lines (bond)
C_lines = new_coll('SET_lines', L)
warm_m = SB.rim_glow_mat('M_warm', hexc('#ffb35c'), 5.0, 0.8, 2.5)
cold_m = SB.rim_glow_mat('M_cold', hexc('#8aa6b8'), 1.2, 0.8, 0.6)
hf, hm, hs = E_bf + Vector((0, 0.04, 0.12)), E_bm + Vector((0, 0.04, 0.12)), E_bs + Vector((0, 0.04, 0.12))
warm_pts = [hf, hf.lerp(hm, 0.5) + Vector((0, -0.02, 0.16)), hm]
warm = SB.tube_curve('warm_line', C_lines, warm_pts, 0.006, warm_m)
cold_pts = [hm, hm.lerp(hs, 0.5) + Vector((0, 0, 0.22)), hs]
cold = SB.tube_curve('cold_line', C_lines, cold_pts, 0.0025, cold_m)
pulse = Photon(C_lines, 0.014, name='pulse')

# ---- couch + dog
C_couch = new_coll('SET_couch', L)
fab = mat_principled('M_couch', hexc('#3d5f73'), 0.85)
wall = mat_principled('M_wall', hexc('#e3c7a0'), 0.9)
for nm, loc, sc in (('seat', (0, 0.05, 0.22), (1.5, 0.62, 0.22)), ('back', (0, 0.42, 0.62), (1.5, 0.2, 0.42)),
                    ('armL', (-0.82, 0.08, 0.42), (0.16, 0.66, 0.24)), ('armR', (0.82, 0.08, 0.42), (0.16, 0.66, 0.24))):
    ob = mesh_obj('couch_' + nm, cube_mesh('couch_' + nm, 2.0), C_couch, fab, loc=COUCH + Vector(loc), scale=sc)
    add_mod(ob, 'BEVEL', width=0.06, segments=5)
mesh_obj('room_floor', plane_mesh('room_floor', 12), C_couch, mat_principled('M_rfloor', hexc('#6b4a33'), 0.6),
         loc=COUCH)
bw = mesh_obj('room_wall', plane_mesh('room_wall', 12), C_couch, wall, loc=COUCH + Vector((0, 1.6, 2)))
bw.rotation_euler = (math.radians(90), 0, 0)
dog = Dog(C_couch, origin=COUCH + Vector((0.42, -0.02, 0.44)), yaw=math.radians(-40), s=0.62)
E_ow = eyes_in('owner', 'couch')
C_lc = new_coll('L_couch', L)
new_light('cz_key', C_lc, 'AREA', 140, hexc('#ffe2c0'), COUCH + Vector((1.2, -1.6, 1.9)), 1.5, target=COUCH + Vector((0.2, 0, 0.9)))
new_light('cz_rim', C_lc, 'AREA', 120, hexc('#ffd6a0'), COUCH + Vector((-1.0, 1.2, 1.8)), 1.0, target=E_ow)
new_light('cz_fill', C_lc, 'AREA', 40, hexc('#cfe0ff'), COUCH + Vector((-1.4, -1.4, 1.0)), 1.5, target=E_ow)


# ------------------------------------------------------------------ helpers
def t_of(f, f0):
    return (f - f0) / FPS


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


def piece(name, colls, world, lens=50, fstop=4.0, **kw):
    cam = new_camera('CAM_' + name, cams, lens=lens, fstop=fstop)
    make_scene(name, colls, world, cam, **kw)
    f0, f1 = frames(name)
    return cam, f0, f1, (f1 - f0) / FPS


E = E_solo


# ================================================================== loop: p17 return -> p01 hook
def main_cam_loop(u):
    U0 = -(T - LOOP_A)
    KS = 0.85                      # camera progress at the seam (zero velocity there)
    if u < 0:
        k = lerp(0.0, KS, ease_io((u - U0) / (0 - U0), 2.4))
    else:
        k = lerp(KS, 1.0, ease_io(u / LOOP_B))
    loc = E + Vector((lerp(0.55, 0.10, k), lerp(-1.6, -0.62, k), lerp(0.05, 0.0, k)))
    tgt = E + Vector((0, 0, lerp(-0.10, -0.04, k)))
    return loc, tgt, lerp(0.03, 0.0, k), (loc - E).length


def build_loop():
    for name in ('p01_hook', 'p17_return'):
        cam, f0, f1, D = piece(name, [C_main, L_solo], W_studio, lens=70)
        cam_bake(cam, f0, f1, lambda t, f: main_cam_loop(loop_u(f / FPS)))


# ================================================================== shot 2: yawns spread
def build_spread():
    Ef = eyes_in('friend', 'row')
    cam, f0, f1, D = piece('p02_friend', [C_main, C_friend, C_owner, C_stranger, L_row], W_studio, lens=60)

    def cf(t, f):
        k = ease_io(t / D)
        loc = Ef + Vector((lerp(0.22, 0.12, k), lerp(-0.95, -0.72, k), lerp(-0.02, 0.0, k)))
        return loc, Ef + Vector((0, 0, -0.05)), 0.0, (loc - Ef).length

    cam_bake(cam, f0, f1, cf)

    # domino: camera at the main end of the row looking back along it, then settles on main
    cam, f0, f1, D = piece('p03_domino', [C_main, C_friend, C_owner, C_stranger, L_row], W_studio, lens=40,
                           fstop=5.6)
    Em = eyes_in('main', 'row')

    def cf(t, f):
        k = ease_io(t / D)
        tgt = row_c.lerp(Em, 0.35 + 0.5 * ease_io(ramp(t, 0.5, D), 2)) + Vector((0, 0, -0.08))
        loc = Em + Vector((lerp(0.55, 0.42, k), lerp(-1.05, -0.8, k), lerp(0.06, 0.02, k)))
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p04 sound rings -> ear
def build_sound():
    cam, f0, f1, D = piece('p04_sound', [C_main, L_solo, C_rings], W_studio, lens=60, bloom=0.5, threshold=1.2)
    ear = E + Vector((0.075, 0.07, -0.02))
    src = E + Vector((0.6, -0.15, -0.05))
    for i, r in enumerate(RINGS):
        ts = i * 0.16
        for f in range(f0 - 1, f1 + 1):
            t = t_of(f, f0)
            a = (t - ts) / 0.65
            if a < 0 or a > 1:
                r.scale = (1e-4,) * 3
                r.color = (1, 1, 1, 0)
            else:
                p = src.lerp(ear, ease_out(a, 1.6))
                r.location = p
                s = lerp(0.03, 0.075, a)
                r.scale = (s, s, s)
                r.color = (1, 1, 1, math.sin(a * math.pi) ** 0.7)
            r.keyframe_insert('location', frame=f)
            r.keyframe_insert('scale', frame=f)
            r.keyframe_insert('color', frame=f)
        r.rotation_euler = (0, 0, math.radians(-14))

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.78, 0.62, k), lerp(-0.42, -0.30, k), lerp(0.03, 0.01, k)))
        tgt = E + Vector((0.1, 0.0, -0.04))
        return loc, tgt, 0.0, (loc - ear).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== p05 the word -> p06 the yawn
def build_word():
    cam, f0, f1, D = piece('p05_word', [C_main, L_solo, C_word], W_studio, lens=50, fstop=2.0)
    t_pop = W('nguap', 3) - (f0 / FPS)
    wp = word.location.copy()
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        s = ease_out_back(ramp(t, t_pop - 0.08, t_pop + 0.22), 2.2)
        word.scale = (max(s, 1e-4),) * 3
        word.location = wp + Vector((0, 0, 0.004 * math.sin(t * 3)))
        word.keyframe_insert('scale', frame=f)
        word.keyframe_insert('location', frame=f)

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.10, 0.04, k), lerp(-0.80, -0.68, k), lerp(-0.08, -0.05, k)))
        # rack focus: word -> face during the "aja..." pause
        rf = smooth(ramp(t, t_pop + 0.6, t_pop + 1.3))
        foc = lerp((loc - wp).length, (loc - E).length, rf)
        return loc, E + Vector((0, 0, -0.09)), 0.0, foc

    cam_bake(cam, f0, f1, cf)

    cam, f0, f1, D = piece('p06_yawn', [C_main, L_solo], W_studio, lens=70)

    def cf(t, f):
        k = ease_out(t / D, 2)
        loc = E + Vector((lerp(-0.16, -0.10, k), lerp(-0.66, -0.55, k), lerp(-0.06, -0.08, k)))
        return loc, E + Vector((0, 0, -0.06)), 0.0, (loc - E).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== shot 3: the brain
def key_glow(sock, f, v):
    sock.default_value = v
    sock.keyframe_insert('default_value', frame=f)


def build_brain_pieces():
    Bc = brain_center('main', 'xray')
    cam, f0, f1, D = piece('p07_brain', [C_xr, C_brain, C_xrl], W_xray, lens=45, fstop=5.6, bloom=0.7,
                           threshold=0.8)
    t_mimic = W('meniru') - f0 / FPS
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        key_glow(brain_m['glow'], f, 0.35 + 0.9 * smooth(ramp(t, 0.15, 0.6)) + 0.6 * math.exp(-((t - t_mimic) * 5) ** 2))

    def cf(t, f):
        k = ease_out(t / D, 2)
        a = lerp(0.65, 0.25, ease_io(t / D))
        d = lerp(0.85, 0.5, k)
        loc = Bc + Vector((math.sin(a) * d, -math.cos(a) * d, lerp(0.16, 0.08, k)))
        return loc, Bc + Vector((0, 0, -0.04)), 0.0, (loc - Bc).length

    cam_bake(cam, f0, f1, cf)

    # p08: two heads in profile, a signal jumps from her brain to his
    Bf, Bm = brain_center('friend', 'xray2'), brain_center('main', 'xray2')
    cam, f0, f1, D = piece('p08_signal', [C_xr, C_xr2, C_brain2, C_sig, C_xrl], W_xray, lens=35, fstop=8,
                           bloom=0.8, threshold=0.8)
    mid = (Bf + Bm) / 2
    t_go, t_hit = W('nguap', 4) - f0 / FPS - 0.1, W('otakmu') - f0 / FPS + 0.15
    arc = [Bf + Vector((0.02, 0, 0.04)), mid + Vector((0, -0.02, 0.22)), Bm + Vector((-0.02, 0, 0.04))]

    def sp(f):
        t = t_of(f, f0)
        k = ease_io(ramp(t, t_go, t_hit), 2)
        return SB.path_points(arc, k)

    signal.bake(f0, f1, sp, size=lambda f: 1.0 if t_go - 0.05 < t_of(f, f0) < t_hit + 0.12 else 0.0, trail_len=1.4)
    signal.ob.scale = (0,) * 3
    signal.ob.keyframe_insert('scale', frame=f0 - 1)
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        key_glow(brain_f['glow'], f, 1.0 + 1.2 * math.exp(-((t - t_go) * 4) ** 2))
        key_glow(brain_m2['glow'], f, 0.9 + 1.4 * smooth(ramp(t, t_hit - 0.05, t_hit + 0.3)))
        key_scale(brain_m2['spot'], f, 0.022 * ease_out_back(ramp(t, t_hit, t_hit + 0.3), 2)
                  * (1 + 0.15 * math.sin(t * 12)))
    key_scale(brain_m2['spot'], f0 - 2, 0.0)

    def cf(t, f):
        k = ease_io(t / D)
        loc = mid + Vector((lerp(-0.04, 0.04, k), lerp(-0.95, -0.8, k), lerp(0.08, 0.05, k)))
        return loc, mid + Vector((0, 0, 0.05)), 0.0, (loc - mid).length

    cam_bake(cam, f0, f1, cf)

    # p09: the rehearsal runs from the brain down to the jaw
    cam, f0, f1, D = piece('p09_practice', [C_xr, C_brain, C_sig, C_xrl], W_xray, lens=50, fstop=5.6,
                           bloom=0.8, threshold=0.8)
    jaw = E + Vector((0, -0.045, -0.105))
    path = [Bc + Vector((0, -0.01, 0.05)), Bc + Vector((0, -0.09, -0.02)), jaw]

    def sp2(f):
        return SB.path_points(path, ease_in(ramp(t_of(f, f0), 0.0, 0.45), 1.5))

    signal.bake(f0, f1, sp2, size=lambda f: 1.0 if t_of(f, f0) < 0.55 else 0.0, trail_len=1.2)
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        key_glow(brain_m['glow'], f, 1.6)
        key_scale(brain_m['spot'], f, 0.022 * (1 - smooth(ramp(t, 0.3, D))))

    def cf(t, f):
        k = ease_io(t / D)
        tgt = Bc.lerp(jaw, 0.55)
        loc = tgt + Vector((lerp(0.42, 0.36, k), lerp(-0.42, -0.36, k), 0.02))
        return loc, tgt, 0.0, (loc - tgt).length

    cam_bake(cam, f0, f1, cf)
    # the main brain glow outside these pieces
    key_glow(brain_m['glow'], 0, 0.35)

    # p10: and the body really does it - big yawn, camera eases in
    cam, f0, f1, D = piece('p10_do', [C_main, L_solo], W_studio, lens=60)

    def cf(t, f):
        k = ease_io(t / D)
        loc = E + Vector((lerp(0.42, 0.22, k), lerp(-1.25, -0.82, k), lerp(-0.12, -0.05, k)))
        return loc, E + Vector((0, 0, lerp(-0.14, -0.06, k))), 0.0, (loc - E).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== shot 4: closeness / empathy
def grow(cu_ob, f0, f1, t0, t1, a=0.0, b=1.0):
    cu = cu_ob.data
    for f in range(f0 - 1, f1 + 1):
        cu.bevel_factor_end = lerp(a, b, ease_io(ramp(t_of(f, f0), t0, t1)))
        cu.keyframe_insert('bevel_factor_end', frame=f)


def build_bond():
    cols = [C_main, C_friend, C_stranger, L_bond, C_lines]
    mid = (E_bm + E_bf) / 2
    cam, f0, f1, D = piece('p11_bond', cols, W_studio, lens=35, fstop=4.0, bloom=0.6, threshold=1.0)
    grow(warm, f0, f1, 0.1, 0.8)
    grow(cold, f0, f1, 0.4, 1.0)
    pulse.bake(f0, f1, lambda f: hf, size=lambda f: 0.0)

    def cf(t, f):
        k = ease_io(t / D)
        tgt = mid.lerp(E_bs, 0.22) + Vector((0, 0, -0.04))
        loc = tgt + Vector((lerp(-0.15, 0.0, k), lerp(-2.5, -2.2, k), 0.04))
        return loc, tgt, 0.0, (loc - mid).length

    cam_bake(cam, f0, f1, cf)

    cam, f0, f1, D = piece('p12_catch', cols, W_studio, lens=50, fstop=2.8, bloom=0.6, threshold=1.0)

    def cf(t, f):
        k = ease_io(t / D)
        loc = mid + Vector((lerp(0.06, 0.0, k), lerp(-1.45, -1.25, k), lerp(-0.02, 0.0, k)))
        return loc, mid + Vector((0, 0, -0.07)), 0.0, (loc - mid).length

    cam_bake(cam, f0, f1, cf)

    # p13: ride along the warm line, pulses travel between them
    cam, f0, f1, D = piece('p13_line', cols, W_studio, lens=40, fstop=2.8, bloom=0.7, threshold=1.0)

    def pp(f):
        t = t_of(f, f0)
        x = (t * 0.9) % 2.0
        k = ease_io(x if x < 1 else 2 - x)
        return SB.path_points(warm_pts, k)

    pulse.bake(f0, f1, pp, trail_len=1.0)
    top = warm_pts[1]

    def cf(t, f):
        k = ease_io(t / D)
        loc = top + Vector((lerp(-0.18, 0.14, k), lerp(-0.95, -0.9, k), lerp(-0.08, -0.05, k)))
        return loc, top + Vector((0, 0, -0.14)), 0.0, (loc - top).length

    cam_bake(cam, f0, f1, cf)

    # p14: "empati" - the warm line flares, both smile
    cam, f0, f1, D = piece('p14_empathy', cols, W_studio, lens=45, fstop=3.2, bloom=0.8, threshold=0.9)
    t_emp = W('empati') - f0 / FPS
    pulse.bake(f0, f1, lambda f: SB.path_points(warm_pts, 0.5 + 0.5 * math.sin(t_of(f, f0) * 2.2)),
               size=lambda f: 1.0 + 0.8 * math.exp(-((t_of(f, f0) - t_emp) * 3) ** 2), trail_len=1.0)
    for f in range(f0 - 1, f1 + 1):
        t = t_of(f, f0)
        s = 1.0 + 1.3 * math.exp(-((t - t_emp) * 2.5) ** 2)
        warm.data.bevel_depth = 0.006 * s
        warm.data.keyframe_insert('bevel_depth', frame=f)
    warm.data.bevel_depth = 0.006
    warm.data.keyframe_insert('bevel_depth', frame=f0 - 2)

    def cf(t, f):
        k = ease_io(t / D)
        loc = mid + Vector((lerp(0.08, -0.06, k), lerp(-1.3, -1.05, k), lerp(0.05, 0.02, k)))
        return loc, mid + Vector((0, 0, 0.0)), 0.0, (loc - mid).length

    cam_bake(cam, f0, f1, cf)


# ================================================================== shot 5: the dog
def build_dog():
    cam, f0, f1, D = piece('p15_owner', [C_owner, C_couch, C_lc], W_warm, lens=35, fstop=4.0)
    Dh = None
    t_y0, t_y1 = YAWNS['dog'][0][0], YAWNS['dog'][0][0] + YAWNS['dog'][0][1]
    fa, fb = frames('p15_owner')[0], frames('p16_dog')[1]
    for f in range(fa - 1, fb + 1):
        t = f / FPS
        k = yawn_k(t, YAWNS['dog'][0][0], YAWNS['dog'][0][1])
        # dog looks at the owner (head tilt) until it yawns
        look = smooth(ramp(t, 22.4, 22.9)) * (1 - k)
        dog.key(f, jaw=k, squint=k, head_up=0.25 * look + 0.75 * k, tilt=10 * look * math.sin(t * 1.3))
        dog.root.rotation_euler = (0, 0, math.radians(-40 - 20 * look))
        dog.root.keyframe_insert('rotation_euler', frame=f)
    bpy.context.view_layer.update()
    mid = (E_ow + dog.world_head()) / 2

    def cf(t, f):
        k = ease_io(t / D)
        loc = mid + Vector((lerp(0.45, 0.3, k), lerp(-2.0, -1.7, k), lerp(-0.05, -0.1, k)))
        return loc, mid + Vector((0, 0, -0.08)), 0.0, (loc - mid).length

    cam_bake(cam, f0, f1, cf)

    cam, f0, f1, D = piece('p16_dog', [C_owner, C_couch, C_lc], W_warm, lens=55, fstop=2.8)
    Dh = dog.world_head()

    def cf(t, f):
        k = ease_out(t / D, 2)
        loc = Dh + Vector((lerp(0.05, 0.12, k), lerp(-1.0, -0.8, k), lerp(-0.02, -0.06, k)))
        return loc, Dh + Vector((0, 0, 0.02)), 0.0, (loc - Dh).length

    cam_bake(cam, f0, f1, cf)


YAWNS['dog'] = [(W('ketularan', 2) - 0.25, 1.6, 1.0)]

# ================================================================== build all
key_placements()
key_humans()
build_loop()
build_spread()
build_sound()
build_word()
build_brain_pieces()
build_bond()
build_dog()
linearize_all()
# rig placement must jump at cuts (no interpolation between pieces)
for h in HUMANS.values():
    ad = h.rig.animation_data
    if ad and ad.action:
        for fc in iter_fcurves(ad.action):
            if fc.data_path in ('location', 'rotation_euler'):
                for kp in fc.keyframe_points:
                    kp.interpolation = 'CONSTANT'
out = ROOT / 'project.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False)
print('SAVED', out, [s.name for s in bpy.data.scenes])
