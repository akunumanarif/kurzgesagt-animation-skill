"""Procedural orange tabby cat (metaballs -> meshes + particle fur) with real eyelids for slow blinks.
cat = Cat('cA', coll, pose='sit'|'stand');  cat.key(f, **state)   (all local, cat faces -Y, origin on the floor)
state: blink 0..1 (1 = closed), relax 0..1 (soft half-lids), pupil 0..1 (1 = round/dilated),
       ears 0..1 (1 = flattened), head=(pitch, yaw, roll) deg, tail=t (time for the sway), puff 0..1, step=t (walk)
"""
import bpy, math
from mathutils import Vector, Euler, Matrix
from bu import *

S = 1.5           # metaball radius compensation (threshold 0.6)
ORANGE = '#e8953f'
ORANGE_D = '#a9521b'
WHITE = '#f6efe6'


def _fur_mat(name, base, stripe=None, scale=55.0):
    m = new_mat(name)
    t = NT(m)
    bs = t.n('ShaderNodeBsdfPrincipled')
    tc = t.n('ShaderNodeTexCoord')
    nz = t.n('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale * 3
    nz.inputs['Detail'].default_value = 4.0
    t.l(tc.outputs['Object'], nz.inputs['Vector'])
    if stripe:
        wv = t.n('ShaderNodeTexWave')
        wv.wave_type = 'BANDS'
        wv.bands_direction = 'Z'
        wv.inputs['Scale'].default_value = scale * 0.32
        wv.inputs['Distortion'].default_value = 7.0
        wv.inputs['Detail'].default_value = 2.0
        wv.inputs['Detail Scale'].default_value = 1.2
        t.l(tc.outputs['Object'], wv.inputs['Vector'])
        rp = t.n('ShaderNodeValToRGB')
        ramp_set(rp, [(0.0, hexc(stripe)), (0.28, hexc(stripe)), (0.5, hexc(base)), (1.0, hexc(base))])
        t.l(wv.outputs['Fac'], rp.inputs['Fac'])
        col = rp.outputs['Color']
    else:
        rgb = t.n('ShaderNodeRGB')
        rgb.outputs[0].default_value = hexc(base)
        col = rgb.outputs[0]
    mx = t.n('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.blend_type = 'MULTIPLY'
    t.l(nz.outputs['Fac'], mx.inputs['Factor'])
    mx.inputs['Factor'].default_value = 0.35
    t.l(col, mx.inputs['A'])
    mx.inputs['B'].default_value = (0.82, 0.8, 0.78, 1)
    t.l(mx.outputs['Result'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.75
    bs.inputs['Sheen Weight'].default_value = 0.8
    bs.inputs['Sheen Roughness'].default_value = 0.4
    bs.inputs['Sheen Tint'].default_value = (1, 0.95, 0.9, 1)
    t.l(bs.outputs[0], t.out.inputs['Surface'])
    return m


def _plain(name, col, rough=0.5, coat=0.0):
    return mat_principled(name, hexc(col), rough, coat=coat)


def _eye_mat(name):
    """unit sphere looking down -Y: amber/green iris + vertical slit pupil (width on node PUPIL)"""
    m = new_mat(name)
    t = NT(m)
    tc = t.n('ShaderNodeTexCoord')
    sep = t.n('ShaderNodeSeparateXYZ')
    t.l(tc.outputs['Object'], sep.inputs[0])
    # radial distance from the view axis
    def mth(op, a, b):
        n = t.n('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                t.l(v, n.inputs[i])
        return n.outputs[0]
    pw = t.n('ShaderNodeValue')
    pw.name = 'PUPIL'
    pw.outputs[0].default_value = 0.12
    x2 = mth('POWER', mth('DIVIDE', sep.outputs['X'], pw.outputs[0]), 2.0)
    z2 = mth('POWER', mth('DIVIDE', sep.outputs['Z'], 0.62), 2.0)
    pup = mth('SQRT', mth('ADD', x2, z2), 0)
    r = mth('SQRT', mth('ADD', mth('POWER', sep.outputs['X'], 2.0), mth('POWER', sep.outputs['Z'], 2.0)), 0)
    front = mth('LESS_THAN', sep.outputs['Y'], 0.0)
    iris = t.n('ShaderNodeValToRGB')
    ramp_set(iris, [(0.0, hexc('#d9e86a')), (0.45, hexc('#c6c23a')), (0.78, hexc('#d9902a')), (0.93, hexc('#5a3510')),
                    (1.0, hexc('#2a1606'))])
    t.l(r, iris.inputs['Fac'])
    nz = t.n('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 9.0
    nz.inputs['Detail'].default_value = 8.0
    t.l(tc.outputs['Object'], nz.inputs['Vector'])
    mx = t.n('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.blend_type = 'OVERLAY'
    mx.inputs['Factor'].default_value = 0.45
    t.l(iris.outputs['Color'], mx.inputs['A'])
    t.l(nz.outputs['Color'], mx.inputs['B'])
    # pupil mask (soft edge), only on the front half
    pm = t.n('ShaderNodeMapRange')
    pm.inputs['From Min'].default_value = 0.92
    pm.inputs['From Max'].default_value = 1.05
    t.l(pup, pm.inputs['Value'])
    mask = mth('MULTIPLY', mth('SUBTRACT', 1.0, pm.outputs[0]), front)
    mx2 = t.n('ShaderNodeMix')
    mx2.data_type = 'RGBA'
    t.l(mask, mx2.inputs['Factor'])
    t.l(mx.outputs['Result'], mx2.inputs['A'])
    mx2.inputs['B'].default_value = hexc('#050302')
    bs = t.n('ShaderNodeBsdfPrincipled')
    t.l(mx2.outputs['Result'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.35
    bs.inputs['Coat Weight'].default_value = 1.0
    bs.inputs['Coat Roughness'].default_value = 0.02
    bs.inputs['Coat IOR'].default_value = 1.38
    # a touch of iris glow so the eyes read even in shade
    t.l(mx.outputs['Result'], bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = 0.06
    t.l(bs.outputs[0], t.out.inputs['Surface'])
    return m, pw.outputs[0]


def _lid_mat(name, base):
    """fur colour with a dark rim line at the lid edge (local z ~ 0)"""
    m = new_mat(name)
    t = NT(m)
    tc = t.n('ShaderNodeTexCoord')
    sep = t.n('ShaderNodeSeparateXYZ')
    t.l(tc.outputs['Object'], sep.inputs[0])
    ab = t.n('ShaderNodeMath')
    ab.operation = 'ABSOLUTE'
    t.l(sep.outputs['Z'], ab.inputs[0])
    mr = t.n('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.10
    mr.inputs['From Max'].default_value = 0.22
    t.l(ab.outputs[0], mr.inputs['Value'])
    mx = t.n('ShaderNodeMix')
    mx.data_type = 'RGBA'
    t.l(mr.outputs[0], mx.inputs['Factor'])
    mx.inputs['A'].default_value = hexc('#24140a')
    mx.inputs['B'].default_value = hexc(base)
    bs = t.n('ShaderNodeBsdfPrincipled')
    t.l(mx.outputs['Result'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.6
    bs.inputs['Sheen Weight'].default_value = 0.6
    t.l(bs.outputs[0], t.out.inputs['Surface'])
    return m


_MATS = {}


def mats():
    if not _MATS:
        _MATS.update(
            fur=_fur_mat('M_cat_fur', ORANGE, ORANGE_D),
            head=_fur_mat('M_cat_head', ORANGE, ORANGE_D, 90.0),
            white=_fur_mat('M_cat_white', WHITE),
            nose=_plain('M_cat_nose', '#e07a80', 0.35, 0.4),
            inner_ear=_plain('M_cat_iear', '#f0a39a', 0.6),
            dark=_plain('M_cat_dark', '#1c110a', 0.4),
            lid=_lid_mat('M_cat_lid', ORANGE),
            whisker=mat_principled('M_whisker', hexc('#fbf7f0'), 0.3),
        )
        # hair materials: same look, strand-friendly
        for k in ('fur', 'head', 'white'):
            _MATS[k + '_hair'] = _MATS[k]
    return _MATS


def _mball(name, coll, elems, res=0.004):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = 0.6
    for typ, co, r, size, *rot in elems:
        e = mb.elements.new()
        e.type = typ
        e.co = co
        e.radius = r * S
        if typ == 'ELLIPSOID':
            e.size_x, e.size_y, e.size_z = size
        elif typ == 'CAPSULE':
            e.size_x = size[0]
        if rot:
            e.rotation = Euler([math.radians(a) for a in rot[0]]).to_quaternion()
    ob = bpy.data.objects.new(name, mb)
    coll.objects.link(ob)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.name = name + '_me'
    bpy.data.objects.remove(ob)
    bpy.data.metaballs.remove(mb)
    for p in me.polygons:
        p.use_smooth = True
    return me


def _obj(name, me, coll, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, me)
    if not o.data.materials:
        o.data.materials.append(mat)
    o.material_slots[0].link = 'OBJECT'
    o.material_slots[0].material = mat
    coll.objects.link(o)
    o.parent = parent
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    return o


def _empty(name, coll, parent, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    coll.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


_SPH = None


def _sph():
    global _SPH
    _SPH = _SPH or uv_sphere_mesh('cat_sph', 48, 24, 1.0)
    return _SPH


def _hemi(name, upper):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1.0)
    kill = [v for v in bm.verts if (v.co.z < -1e-4 if upper else v.co.z > 1e-4)]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.06) if hasattr(bmesh.ops, 'solidify') else None
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _ear_mesh(name, w, h, d):
    """rounded triangular ear: a squashed cone"""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=1.0, radius2=0.0, depth=1.0)
    for v in bm.verts:
        v.co.z += 0.5                         # base at z=0, tip at z=1
        k = v.co.z
        v.co.x *= w * (1 - 0.15 * k)
        v.co.y *= d
        v.co.z *= h
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name + '_tmp', me)
    bpy.context.scene.collection.objects.link(ob)
    add_mod(ob, 'SUBSURF', levels=2, render_levels=2)
    bpy.context.view_layer.update()
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out.name = name
    bpy.data.objects.remove(ob)
    for p in out.polygons:
        p.use_smooth = True
    return out


def add_fur(ob, length, count, mat, avoid=(), density_fn=None, clump=0.25):
    """particle hair on a mesh; 'avoid' = list of (local point, radius) where no hair grows"""
    vg = ob.vertex_groups.new(name='fur')
    for v in ob.data.vertices:
        w = 1.0
        for c, r in avoid:
            d = (v.co - Vector(c)).length
            w = min(w, clamp((d - r) / (r * 0.6)))
        if density_fn:
            w *= density_fn(v.co)
        vg.add([v.index], w, 'REPLACE')
    if mat.name not in [m.name for m in ob.data.materials]:
        ob.data.materials.append(mat)
    m = ob.modifiers.new('fur', 'PARTICLE_SYSTEM')
    ps = ob.particle_systems[-1]
    ps.vertex_group_density = 'fur'
    ps.vertex_group_length = 'fur'
    st = ps.settings
    st.type = 'HAIR'
    st.count = count
    st.hair_length = length
    st.use_advanced_hair = False
    st.emit_from = 'FACE'
    st.use_emit_random = True
    st.tangent_factor = 0.0
    st.child_type = 'INTERPOLATED'
    st.child_percent = 6
    st.rendered_child_count = 6
    st.child_radius = length * 0.6
    st.clump_factor = clump
    st.roughness_1 = length * 0.08
    st.roughness_1_size = 1.0
    st.roughness_endpoint = length * 0.1
    st.length_random = 0.35
    st.material_slot = mat.name
    st.root_radius = 1.0
    st.tip_radius = 0.0
    st.radius_scale = 0.0012
    st.display_step = 3
    st.render_step = 3
    try:
        st.hair_shape_radius = 0.0012
        st.hair_shape_tip = 0.0
    except Exception:
        pass
    # comb: hairs lean backwards / down
    st.use_rotations = True
    st.rotation_mode = 'NOR_TAN'
    st.phase_factor = 0.0
    st.brownian_factor = 0.0
    st.effector_weights.gravity = 0.0
    st.hair_length = length
    return ps


class Cat:
    def __init__(self, tag, coll, pose='sit', fur=True):
        self.tag, self.coll, self.pose = tag, coll, pose
        M = mats()
        self.root = _empty(tag + '_root', coll, None)
        self.body = _empty(tag + '_body', coll, self.root)        # whole-body breathing / bob
        if pose == 'sit':
            body = _mball(tag + 'body', coll, [
                ('ELLIPSOID', (0, 0.035, 0.065), 0.085, (1.2, 1.1, 0.8)),          # haunches
                ('ELLIPSOID', (0, 0.0, 0.12), 0.065, (1.05, 0.95, 1.1), (-12, 0, 0)),   # torso up
                ('ELLIPSOID', (0, -0.018, 0.17), 0.052, (1.0, 0.9, 0.9)),        # shoulders / neck base
                ('ELLIPSOID', (0.058, 0.03, 0.05), 0.048, (0.7, 1.3, 0.9)),      # thighs
                ('ELLIPSOID', (-0.058, 0.03, 0.05), 0.048, (0.7, 1.3, 0.9)),
                ('ELLIPSOID', (0.05, -0.035, 0.01), 0.02, (0.85, 1.7, 0.5)),     # back feet
                ('ELLIPSOID', (-0.05, -0.035, 0.01), 0.02, (0.85, 1.7, 0.5)),
            ])
            white = _mball(tag + 'bib', coll, [
                ('ELLIPSOID', (0, -0.042, 0.135), 0.042, (0.85, 0.55, 1.25), (-12, 0, 0)),   # chest bib
                ('ELLIPSOID', (0.017, -0.058, 0.062), 0.016, (0.85, 0.85, 2.4)),             # front legs
                ('ELLIPSOID', (-0.017, -0.058, 0.062), 0.016, (0.85, 0.85, 2.4)),
                ('ELLIPSOID', (0.018, -0.064, 0.01), 0.0145, (1.0, 1.25, 0.55)),             # front paws
                ('ELLIPSOID', (-0.018, -0.064, 0.01), 0.0145, (1.0, 1.25, 0.55)),
            ])
            bo = _obj(tag + '_bodym', body, coll, M['fur'], self.body)
            wo = _obj(tag + '_bibm', white, coll, M['white'], self.body)
            self.neck_loc = Vector((0, -0.03, 0.2))
            self.tail_base = Vector((0, 0.12, 0.03))
        else:
            body = _mball(tag + 'body', coll, [
                ('ELLIPSOID', (0, 0.0, 0.135), 0.064, (0.9, 1.9, 0.85)),         # long torso
                ('ELLIPSOID', (0, -0.08, 0.145), 0.06, (0.95, 0.9, 1.0)),        # chest
                ('ELLIPSOID', (0, 0.085, 0.14), 0.062, (1.0, 1.0, 0.95)),        # hips
            ])
            white = _mball(tag + 'bib', coll, [
                ('ELLIPSOID', (0, -0.115, 0.135), 0.042, (0.8, 0.6, 1.1)),
                ('ELLIPSOID', (0, -0.02, 0.1), 0.04, (0.7, 1.8, 0.5)),           # belly
            ])
            bo = _obj(tag + '_bodym', body, coll, M['fur'], self.body)
            wo = _obj(tag + '_bibm', white, coll, M['white'], self.body)
            self.neck_loc = Vector((0, -0.115, 0.18))
            self.tail_base = Vector((0, 0.15, 0.155))
            leg_me = _mball(tag + 'leg', coll, [('CAPSULE', (0, 0, -0.05), 0.0195, (0.042,), (0, 90, 0))])
            paw_me = _mball(tag + 'paw', coll, [('ELLIPSOID', (0, -0.006, -0.103), 0.018, (0.95, 1.3, 0.6))])
            thigh_me = _mball(tag + 'thigh', coll, [('ELLIPSOID', (0, 0.0, -0.02), 0.04, (0.7, 1.1, 1.2))])
            self.legs = []
            for i, (x, y, z, front) in enumerate(((0.03, -0.09, 0.112, True), (-0.03, -0.09, 0.112, True),
                                                   (0.034, 0.095, 0.115, False), (-0.034, 0.095, 0.115, False))):
                piv = _empty(f'{tag}_leg{i}', coll, self.body, (x, y, z))
                lg = _obj(f'{tag}_legm{i}', leg_me, coll, M['white'] if front else M['fur'], piv)
                if fur:
                    add_fur(lg, 0.0055, 1500, M['white'] if front else M['fur'])
                _obj(f'{tag}_pawm{i}', paw_me, coll, M['white'], piv)
                if not front:
                    _obj(f'{tag}_thighm{i}', thigh_me, coll, M['fur'], piv)
                self.legs.append((piv, i in (0, 3)))          # diagonal pairs share a phase
        self.body_objs = [bo, wo]
        # ---------------- head
        self.neck = _empty(tag + '_neck', coll, self.body, self.neck_loc)
        self.head = _empty(tag + '_head', coll, self.neck, (0, 0, 0))
        self.head.scale = (1.2, 1.2, 1.2)
        hm = _mball(tag + 'head', coll, [
            ('ELLIPSOID', (0, -0.01, 0.05), 0.054, (1.15, 1.0, 0.92)),          # skull
            ('ELLIPSOID', (0.03, -0.04, 0.028), 0.03, (1.0, 0.9, 0.85)),        # cheeks
            ('ELLIPSOID', (-0.03, -0.04, 0.028), 0.03, (1.0, 0.9, 0.85)),
        ])
        mz = _mball(tag + 'muzzle', coll, [
            ('ELLIPSOID', (0.0095, -0.07, 0.027), 0.0125, (1.0, 0.85, 0.8)),
            ('ELLIPSOID', (-0.0095, -0.07, 0.027), 0.0125, (1.0, 0.85, 0.8)),
            ('ELLIPSOID', (0, -0.063, 0.013), 0.0105, (1.0, 0.9, 0.7)),           # chin
        ])
        self.head_m = _obj(tag + '_headm', hm, coll, M['head'], self.head)
        self.muz_m = _obj(tag + '_muzm', mz, coll, M['white'], self.head)
        _obj(tag + '_nose', _sph(), coll, M['nose'], self.head, (0, -0.0835, 0.037), (math.radians(-15), 0, 0),
             (0.0068, 0.0045, 0.0045))
        _obj(tag + '_mouth', _sph(), coll, M['dark'], self.head, (0, -0.0835, 0.029), (0, 0, 0),
             (0.0012, 0.0012, 0.0045))
        # eyes + lids
        self.eye_mat, self.pupil = _eye_mat(tag + '_M_eye')
        self.eyes, self.ulids, self.llids = [], [], []
        up_me = _hemi('cat_lid_up', True)
        lo_me = _hemi('cat_lid_lo', False)
        ER = 0.0135
        self.eye_r = ER
        for sx in (1, -1):
            c = Vector((0.0245 * sx, -0.056, 0.056))
            yaw = math.radians(-14 * sx)
            piv = _empty(f'{tag}_eyepiv{sx}', coll, self.head, c)
            piv.rotation_euler = (0, 0, yaw)
            e = _obj(f'{tag}_eye{sx}', _sph(), coll, self.eye_mat, piv, (0, 0, 0), (0, 0, 0), (ER, ER, ER))
            u = _obj(f'{tag}_ulid{sx}', up_me, coll, M['lid'], piv, (0, 0, 0), (0, 0, 0), (ER * 1.09,) * 3)
            lo = _obj(f'{tag}_llid{sx}', lo_me, coll, M['lid'], piv, (0, 0, 0), (0, 0, 0), (ER * 1.08,) * 3)
            self.eyes.append(e)
            self.ulids.append(u)
            self.llids.append(lo)
        self.eye_piv = [o.parent for o in self.eyes]
        # ears
        ear_me = _ear_mesh('cat_ear_me', 0.029, 0.05, 0.012)
        iear_me = _ear_mesh('cat_iear_me', 0.02, 0.038, 0.005)
        self.ears = []
        for sx in (1, -1):
            piv = _empty(f'{tag}_earpiv{sx}', coll, self.head, (0.036 * sx, -0.008, 0.066))
            _obj(f'{tag}_ear{sx}', ear_me, coll, M['head'], piv)
            _obj(f'{tag}_iear{sx}', iear_me, coll, M['inner_ear'], piv, (0, -0.0075, 0.003))
            self.ears.append((piv, sx))
        # whiskers
        wme = cyl_mesh('cat_whisk_me', 0.00035, 1.0, 6, r2=0.00008)
        for sx in (1, -1):
            for j in range(3):
                w = _obj(f'{tag}_whisk{sx}{j}', wme, coll, M['whisker'], self.head)
                p0 = Vector((0.015 * sx, -0.077, 0.026 - 0.003 * j))
                d = Vector((sx, -0.25, 0.12 - 0.12 * j)).normalized()
                L = 0.055
                w.location = p0 + d * L / 2
                w.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
                w.scale = (1, 1, L)
        # tail: bevelled poly curve keyed per frame
        self.tail_n = 14
        cu = bpy.data.curves.new(tag + '_tail', 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = 0.0105
        cu.bevel_resolution = 4
        cu.use_fill_caps = True
        sp = cu.splines.new('NURBS')
        sp.points.add(self.tail_n - 1)
        sp.use_endpoint_u = True
        sp.order_u = 4
        cu.resolution_u = 6
        self.tail = bpy.data.objects.new(tag + '_tail', cu)
        cu.materials.append(M['fur'])
        coll.objects.link(self.tail)
        self.tail.parent = self.body
        self.tail_sp = sp
        self._tail_pts(0.0, 0.0)
        # fur
        if fur:
            E = [(self.eye_piv[0].location, 0.017), (self.eye_piv[1].location, 0.017),
                 (Vector((0, -0.083, 0.035)), 0.008)]
            add_fur(self.head_m, 0.0045, 9000, M['head'], avoid=E)
            add_fur(self.muz_m, 0.0035, 2500, M['white'], avoid=E)
            add_fur(bo, 0.007, 14000, M['fur'])
            add_fur(wo, 0.0065, 6000, M['white'])
        self.fur = fur

    # ---------------- tail shape
    def _tail_pts(self, t, puff=0.0, f=None, up=None):
        n = self.tail_n
        b = self.tail_base
        pts, rad = [], []
        for i in range(n):
            u = i / (n - 1)
            if self.pose == 'sit':
                # wraps around the hip on the floor, tip flicks
                a = math.radians(-20 + 150 * u)
                R = 0.10
                p = b + Vector((R * math.sin(a) * 1.0, -R * (1 - math.cos(a)) * 0.9, 0.012 + 0.01 * u))
                flick = 0.025 * u ** 2.5 * math.sin(t * 2.4)
                p += Vector((0, flick * 0.6, flick * 0.9 + 0.03 * u ** 3 * (0.5 + 0.5 * math.sin(t * 1.3))))
                p = Vector((p.x + 0.02 * u, p.y, p.z))
            else:
                # held up in a relaxed question-mark, swaying
                upk = 1.0 if up is None else up
                p = b + Vector((0.018 * math.sin(t * 2.0 + u * 2.5) * u, 0.05 * u - 0.03 * u * u * upk,
                                0.24 * u * upk + 0.01 * u))
                hook = max(0.0, u - 0.75) / 0.25
                p += Vector((0.0, -0.03 * hook * hook * upk, -0.01 * hook))
            pts.append(p)
            rad.append(lerp(1.0, 0.55, u ** 1.4) * (1 + 1.4 * puff) * (1.25 if i == 0 else 1.0))
        for pt, p, r in zip(self.tail_sp.points, pts, rad):
            pt.co = (p.x, p.y, p.z, 1.0)
            pt.radius = r
            if f is not None:
                pt.keyframe_insert('co', frame=f)
                pt.keyframe_insert('radius', frame=f)

    # ---------------- state
    def key(self, f, blink=0.0, relax=0.0, pupil=0.0, ears=0.0, head=(0, 0, 0), t=0.0, puff=0.0, step=None,
            breathe=True, lean=0.0, tail_up=None):
        # lids: upper rotates down (open -50 deg -> relaxed -15 -> closed +22), lower rises (40 -> 30 -> 22)
        uo = lerp(-52, -12, relax)
        lo = lerp(42, 32, relax)
        ua = lerp(uo, 24, blink)
        la = lerp(lo, 20, blink)
        for u, l in zip(self.ulids, self.llids):
            u.rotation_euler = (math.radians(ua), 0, 0)
            l.rotation_euler = (math.radians(la), 0, 0)
            u.keyframe_insert('rotation_euler', frame=f)
            l.keyframe_insert('rotation_euler', frame=f)
        self.pupil.default_value = lerp(0.13, 0.62, pupil)
        self.pupil.keyframe_insert('default_value', frame=f) if hasattr(self.pupil, 'keyframe_insert') else None
        for piv, sx in self.ears:
            # flatten: rotate back + outwards
            piv.rotation_euler = (math.radians(-12 - 55 * ears), math.radians(-10 * sx - 45 * ears * sx),
                                  math.radians(18 * sx * ears))
            piv.keyframe_insert('rotation_euler', frame=f)
        p, y, r = head
        self.neck.rotation_euler = (math.radians(p) * 0.5, math.radians(r) * 0.5, math.radians(y) * 0.5)
        self.head.rotation_euler = (math.radians(p) * 0.5, math.radians(r) * 0.5, math.radians(y) * 0.5)
        self.neck.keyframe_insert('rotation_euler', frame=f)
        self.head.keyframe_insert('rotation_euler', frame=f)
        br = 1 + (0.012 * math.sin(t * 2 * math.pi / 2.6) if breathe else 0.0) + 0.25 * puff
        bz = 0.0
        if self.pose == 'stand' and step is not None:
            ph = step * 2 * math.pi * 1.7
            for piv, a in self.legs:
                s = math.sin(ph + (0 if a else math.pi))
                piv.rotation_euler = (math.radians(26 * s), 0, 0)
                piv.keyframe_insert('rotation_euler', frame=f)
            bz = 0.006 * abs(math.sin(ph))
        self.body.scale = (br, 1 + 0.15 * puff, br)
        self.body.location = (0, 0, bz)
        self.body.rotation_euler = (math.radians(lean), 0, 0)
        self.body.keyframe_insert('scale', frame=f)
        self.body.keyframe_insert('location', frame=f)
        self.body.keyframe_insert('rotation_euler', frame=f)
        self._tail_pts(t, puff, f, tail_up)

    def eye_world(self, i=0):
        return self.eye_piv[i].matrix_world.translation.copy()

    def head_world(self):
        return self.head.matrix_world @ Vector((0, -0.02, 0.045))
