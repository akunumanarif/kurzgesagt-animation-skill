"""Molecular set pieces for 'Kinesin': microtubule (tubulin lattice), kinesin-1 walker, cargo vesicle,
ball-and-stick molecules.  Units: 1 BU = 10 nm.  Microtubule axis = +Y, kinesin walks on its top (+Z)."""
import bpy, math, random, bmesh
from mathutils import Vector, Matrix, Euler, noise as mnoise
from bu import *

S_STEP = 1.2          # 8 nm per step (exaggerated x1.5 so the gait reads)
MT_R = 1.2            # 25 nm diameter
BEAD = 0.25
HEAD_Z = MT_R + BEAD + 0.30


# ---------------------------------------------------------------- helpers
def blob_mesh(name, n, ext, rmin, rmax, seed, res=0.045, thresh=0.6):
    """lumpy 'protein surface' mesh: random metaball cluster inside an ellipsoid (ext = half sizes)"""
    random.seed(seed)
    mb = bpy.data.metaballs.new(name + '_mb')
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = thresh
    for i in range(n):
        while True:
            v = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
            if v.length <= 1:
                break
        e = mb.elements.new()
        e.co = Vector((v.x * ext[0], v.y * ext[1], v.z * ext[2]))
        e.radius = random.uniform(rmin, rmax) * 1.5
    ob = bpy.data.objects.new(name + '_tmp', mb)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.name = name
    bpy.data.objects.remove(ob)
    bpy.data.metaballs.remove(mb)
    for p in me.polygons:
        p.use_smooth = True
    return me


def protein_mat(name, col, col2=None, sss=0.0, rough=0.45, emit=None, es=0.0):
    """matte protein surface with cavity-darkening noise + soft rim"""
    m = new_mat(name)
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.35
    tc = t.n('ShaderNodeTexCoord')
    nz = t.n('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 9.0
    nz.inputs['Detail'].default_value = 3.0
    t.l(tc.outputs['Object'], nz.inputs['Vector'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, [(0.3, col2 or tuple(c * 0.6 for c in col[:3]) + (1,)), (0.7, col)])
    t.l(nz.outputs['Fac'], cr.inputs['Fac'])
    t.l(cr.outputs['Color'], b.inputs['Base Color'])
    bp = t.n('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.35
    bp.inputs['Distance'].default_value = 0.02
    t.l(nz.outputs['Fac'], bp.inputs['Height'])
    t.l(bp.outputs['Normal'], b.inputs['Normal'])
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.3, 0.15, 0.1)
        b.inputs['Subsurface Scale'].default_value = 0.05
    if emit is not None:
        b.inputs['Emission Color'].default_value = emit
        b.inputs['Emission Strength'].default_value = es
    b.inputs['Sheen Weight'].default_value = 0.6
    b.inputs['Sheen Tint'].default_value = (0.8, 0.9, 1.0, 1)
    t.l(b.outputs[0], t.out.inputs['Surface'])
    m['bsdf'] = b.name
    return m


def obj(name, me, coll, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    ob = mesh_obj(name, me, coll, mat, loc=loc, scale=scale)
    ob.rotation_euler = rot
    return ob


def poly_curve(name, coll, n, depth, mat, res=3):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = depth
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(n - 1)
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(mat)
    coll.objects.link(ob)
    return ob, sp


def set_pts(sp, pts, radii=None, f=None):
    for i, (pt, p) in enumerate(zip(sp.points, pts)):
        pt.co = (p.x, p.y, p.z, 1.0)
        if radii:
            pt.radius = radii[i]
        if f is not None:
            pt.keyframe_insert('co', frame=f)
            if radii:
                pt.keyframe_insert('radius', frame=f)


# ---------------------------------------------------------------- microtubule
_MT = {}


def tubulin_mats():
    if 'a' not in _MT:
        _MT['a'] = protein_mat('M_tubA', hexc('#a9dccf'), hexc('#4f8c86'), rough=0.5)
        _MT['b'] = protein_mat('M_tubB', hexc('#6fb3cf'), hexc('#2f6585'), rough=0.5)
        _MT['bead'] = blob_mesh('tubulin_bead', 7, (0.14, 0.12, 0.14), 0.12, 0.16, 3, res=0.04)
    return _MT['a'], _MT['b'], _MT['bead']


def microtubule(name, coll, y0, y1, origin=(0, 0, 0), yaw=0.0, low=False):
    """13-protofilament lattice (3-start helix), alpha/beta alternating along each protofilament.
    Built with vertex instancing: two point clouds (alpha, beta) each instancing one bead object."""
    ma, mb, bead = tubulin_mats()
    if low:
        bead = _MT.setdefault('bead_low', blob_mesh('tubulin_bead_low', 4, (0.14, 0.12, 0.14), 0.13, 0.17, 5, 0.07))
    M = Matrix.Translation(Vector(origin)) @ Euler((0, 0, yaw)).to_matrix().to_4x4()
    pts = {0: [], 1: []}
    for k in range(13):
        th = 2 * math.pi * k / 13 + math.pi / 2
        rise = k * 0.0923
        j0 = int(math.floor((y0 - rise) / 0.4))
        j1 = int(math.ceil((y1 - rise) / 0.4))
        for j in range(j0, j1):
            y = rise + j * 0.4
            pts[j % 2].append((MT_R * math.cos(th), y, MT_R * math.sin(th)))
    obs = []
    for key, mat in ((0, ma), (1, mb)):
        me = bpy.data.meshes.new(f'{name}_pts{key}')
        me.from_pydata(pts[key], [], [])
        holder = bpy.data.objects.new(f'{name}_{"ab"[key]}', me)
        coll.objects.link(holder)
        holder.matrix_world = M
        holder.instance_type = 'VERTS'
        b = mesh_obj(f'{name}_bead{"ab"[key]}', bead, coll, mat)
        b.parent = holder
        b.hide_render = False
        obs.append(holder)
    return obs


def mt_proxy(name, coll, length, mat, origin, yaw=0.0, pitch=0.0):
    """cheap far microtubule: grooved cylinder"""
    me = cyl_mesh(name + '_me', MT_R + 0.12, length, 26)
    ob = mesh_obj(name, me, coll, mat, loc=origin)
    ob.rotation_euler = (math.pi / 2 + pitch, 0, yaw)
    return ob


def mt_proxy_mat():
    if 'proxy' in _MT:
        return _MT['proxy']
    m = new_mat('M_mt_proxy')
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = 0.5
    tc = t.n('ShaderNodeTexCoord')
    wv = t.n('ShaderNodeTexWave', wave_type='RINGS')
    wv.inputs['Scale'].default_value = 1.0
    wv.inputs['Distortion'].default_value = 0.0
    mp = t.n('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (2.0, 2.0, 1.6)
    t.l(tc.outputs['Object'], mp.inputs['Vector'])
    t.l(mp.outputs['Vector'], wv.inputs['Vector'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, [(0.0, hexc('#2f6585')), (1.0, hexc('#9fd3cc'))])
    t.l(wv.outputs['Fac'], cr.inputs['Fac'])
    t.l(cr.outputs['Color'], b.inputs['Base Color'])
    bp = t.n('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.6
    t.l(wv.outputs['Fac'], bp.inputs['Height'])
    t.l(bp.outputs['Normal'], b.inputs['Normal'])
    t.l(b.outputs[0], t.out.inputs['Surface'])
    _MT['proxy'] = m
    return m


# ---------------------------------------------------------------- vesicle
def membrane_mat(name='M_vesicle', rim='#ffcf8a', body='#ffb066', alpha=0.10):
    """lipid bilayer bubble: glossy fresnel rim, see-through centre, fine bumpy lipid heads"""
    m = new_mat(name)
    t = NT(m)
    lw = t.n('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    tc = t.n('ShaderNodeTexCoord')
    vn = t.n('ShaderNodeTexVoronoi')
    vn.inputs['Scale'].default_value = 22.0
    t.l(tc.outputs['Object'], vn.inputs['Vector'])
    bp = t.n('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.15
    bp.inputs['Distance'].default_value = 0.01
    t.l(vn.outputs['Distance'], bp.inputs['Height'])
    gl = t.n('ShaderNodeBsdfPrincipled')
    gl.inputs['Base Color'].default_value = hexc(body)
    gl.inputs['Roughness'].default_value = 0.25
    gl.inputs['Emission Color'].default_value = hexc(rim)
    t.l(bp.outputs['Normal'], gl.inputs['Normal'])
    t.l(bp.outputs['Normal'], lw.inputs['Normal'])
    em_str = t.n('ShaderNodeMath', operation='MULTIPLY')
    em_str.inputs[1].default_value = 1.6
    t.l(lw.outputs['Facing'], em_str.inputs[0])
    t.l(em_str.outputs[0], gl.inputs['Emission Strength'])
    tr = t.n('ShaderNodeBsdfTransparent')
    fac = t.n('ShaderNodeMapRange')
    fac.inputs['From Min'].default_value = 0.0
    fac.inputs['From Max'].default_value = 1.0
    fac.inputs['To Min'].default_value = alpha
    fac.inputs['To Max'].default_value = 1.0
    pw = t.n('ShaderNodeMath', operation='POWER')
    pw.inputs[1].default_value = 2.0
    t.l(lw.outputs['Facing'], pw.inputs[0])
    t.l(pw.outputs[0], fac.inputs['Value'])
    mx = t.n('ShaderNodeMixShader')
    t.l(fac.outputs['Result'], mx.inputs['Fac'])
    t.l(tr.outputs[0], mx.inputs[1])
    t.l(gl.outputs[0], mx.inputs[2])
    t.l(mx.outputs[0], t.out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m.use_transparency_overlap = False
    m.use_backface_culling = True
    m['fac'] = fac.name
    return m


def glow_core_mat(name='M_core', col='#ff9d45', strength=1.2):
    """soft inner glow: emission that fades toward the silhouette (reads as light inside the bubble)"""
    m = new_mat(name)
    t = NT(m)
    lw = t.n('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    pw = t.n('ShaderNodeMath', operation='POWER')
    pw.inputs[1].default_value = 2.5
    t.l(lw.outputs['Facing'], pw.inputs[0])
    inv = t.n('ShaderNodeMath', operation='SUBTRACT')
    inv.inputs[0].default_value = 1.0
    t.l(pw.outputs[0], inv.inputs[1])
    em = t.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexc(col)
    mul = t.n('ShaderNodeMath', operation='MULTIPLY')
    mul.inputs[1].default_value = strength
    t.l(inv.outputs[0], mul.inputs[0])
    t.l(mul.outputs[0], em.inputs['Strength'])
    tr = t.n('ShaderNodeBsdfTransparent')
    mx = t.n('ShaderNodeMixShader')
    t.l(inv.outputs[0], mx.inputs['Fac'])
    t.l(tr.outputs[0], mx.inputs[1])
    t.l(em.outputs[0], mx.inputs[2])
    t.l(mx.outputs[0], t.out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m['mul'] = mul.name
    return m


# ---------------------------------------------------------------- ball-and-stick molecules
ATOM = {'C': ('#d9d2c5', 0.17), 'N': ('#7fb4ff', 0.17), 'O': ('#ff7b6b', 0.17), 'H': ('#ffffff', 0.10),
        'P': ('#ffb347', 0.2)}


def serotonin_atoms():
    """2D-ish serotonin skeleton (indole ring + ethylamine + OH), unit bond ~0.5"""
    b = 0.5
    hexa = [Vector((math.cos(math.radians(30 + 60 * i)), math.sin(math.radians(30 + 60 * i)), 0)) * b for i in range(6)]
    atoms = [('C', p) for p in hexa]
    # fused 5-ring on the side between hexa[0] and hexa[5]
    a0, a5 = hexa[0], hexa[5]
    d = (a0 - a5)
    out = Vector((1, 0, 0))
    p1 = a0 + out * b * 0.95 + Vector((0, 0.1, 0))
    p2 = a5 + out * b * 0.95 + Vector((0, -0.1, 0))
    p3 = (p1 + p2) / 2 + out * b * 0.55
    atoms += [('C', p1), ('N', p2), ('C', p3)]
    side1 = p1 + Vector((0.35, 0.4, 0))
    side2 = side1 + Vector((0.45, 0.1, 0))
    nh = side2 + Vector((0.3, 0.38, 0))
    oh = hexa[2] + Vector((-0.42, 0.25, 0))
    atoms += [('C', side1), ('C', side2), ('N', nh), ('O', oh)]
    bonds = [(i, (i + 1) % 6) for i in range(6)] + [(0, 6), (5, 7), (6, 8), (7, 8), (6, 9), (9, 10), (10, 11),
                                                     (2, 12)]
    c = sum((p for _, p in atoms), Vector()) / len(atoms)
    return [(e, p - c) for e, p in atoms], bonds


def atp_atoms():
    """ATP-ish: adenine (two rings) + ribose + 3 phosphates in a chain"""
    b = 0.5
    atoms, bonds = [], []
    ring = [Vector((math.cos(math.radians(90 + 60 * i)), math.sin(math.radians(90 + 60 * i)), 0)) * b for i in range(6)]
    atoms += [('N' if i in (1, 3) else 'C', p) for i, p in enumerate(ring)]
    bonds += [(i, (i + 1) % 6) for i in range(6)]
    p1, p2 = ring[4] + Vector((-0.45, -0.2, 0)), ring[5] + Vector((-0.45, 0.2, 0))
    p3 = (p1 + p2) / 2 + Vector((-0.3, 0, 0))
    atoms += [('N', p1), ('C', p2), ('N', p3)]
    bonds += [(4, 6), (5, 7), (6, 8), (7, 8)]
    rib = [p3 + Vector((-0.4, -0.35, 0.1)), p3 + Vector((-0.85, -0.2, 0.0)), p3 + Vector((-0.95, -0.65, -0.1)),
           p3 + Vector((-0.5, -0.85, -0.05)), p3 + Vector((-0.2, -0.7, 0.05))]
    k = len(atoms)
    atoms += [('C', p) for p in rib[:4]] + [('O', rib[4])]
    bonds += [(8, k)] + [(k + i, k + (i + 1) % 5) for i in range(5)]
    prev = k + 2
    pos = rib[2]
    for i in range(3):
        pos = pos + Vector((-0.55, -0.05 * (-1) ** i, 0.1))
        j = len(atoms)
        atoms.append(('P', pos))
        bonds.append((prev, j))
        for o in (Vector((0, 0.36, 0)), Vector((0, -0.36, 0)), Vector((0, 0, 0.36))):
            atoms.append(('O', pos + o))
            bonds.append((j, len(atoms) - 1))
        prev = j
    c = sum((p for _, p in atoms), Vector()) / len(atoms)
    return [(e, p - c) for e, p in atoms], bonds


def molecule_mesh(name, atoms, bonds, scale=1.0):
    bm = bmesh.new()
    for e, p in atoms:
        r = ATOM[e][1] * scale
        mat_i = list(ATOM).index(e)
        geo = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation(p * scale))
        for f in {f for v in geo['verts'] for f in v.link_faces}:
            f.material_index = mat_i
    for a, b in bonds:
        pa, pb = atoms[a][1] * scale, atoms[b][1] * scale
        d = pb - pa
        L = d.length
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        M = Matrix.Translation((pa + pb) / 2) @ q.to_matrix().to_4x4()
        geo = bmesh.ops.create_cone(bm, cap_ends=False, segments=10, radius1=0.04 * scale, radius2=0.04 * scale,
                                    depth=L, matrix=M)
        for f in {f for v in geo['verts'] for f in v.link_faces}:
            f.material_index = len(ATOM)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def molecule_mats(tag, glow, strength):
    """per-element materials, all tinted toward a glow colour (reads as 'warm happy chemistry')"""
    out = []
    for e, (col, _) in ATOM.items():
        c = Vector(hexc(col)[:3]).lerp(Vector(hexc(glow)[:3]), 0.9)
        out.append(mat_principled(f'M_{tag}_{e}', tuple(c) + (1,), rough=0.3, emit=tuple(c) + (1,),
                                  emit_str=strength))
    out.append(mat_principled(f'M_{tag}_bond', hexc('#ffffff'), rough=0.3, emit=hexc(glow), emit_str=strength * 0.6))
    return out


def molecule_obj(name, me, coll, mats, loc=(0, 0, 0), scale=1.0):
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    while len(ob.data.materials) < len(mats):
        ob.data.materials.append(None)
    for i, m in enumerate(mats):
        ob.material_slots[i].link = 'OBJECT'
        ob.material_slots[i].material = m
    ob.location = loc
    ob.scale = (scale,) * 3
    return ob


# ---------------------------------------------------------------- kinesin
_K = {}


def kinesin_assets():
    if 'head' not in _K:
        _K['head'] = blob_mesh('kin_head', 30, (0.36, 0.44, 0.28), 0.11, 0.18, 11)
        _K['tail'] = blob_mesh('kin_tail', 14, (0.22, 0.22, 0.18), 0.08, 0.13, 17)
        _K['m_head'] = protein_mat('M_kin_head', hexc('#ff8a5c'), hexc('#b8402a'), sss=0.3)
        _K['m_head2'] = protein_mat('M_kin_head2', hexc('#ffa16b'), hexc('#c04a2c'), sss=0.3)
        _K['m_stalk'] = protein_mat('M_kin_stalk', hexc('#ffc27a'), hexc('#c97836'), rough=0.4)
        _K['m_ves'] = membrane_mat()
        _K['m_core'] = glow_core_mat()
        _K['ves'] = uv_sphere_mesh('ves_me', 64, 32, 1.0)
    return _K


class Kinesin:
    """two motor heads + neck linkers + coiled-coil stalk + tail + cargo vesicle (with warm glowing contents)"""
    STALK = 3.6
    VES_R = 2.3

    def __init__(self, coll, tag, origin=(0, 0, 0), ves_r=None, light=True, cargo=True):
        A = kinesin_assets()
        self.tag, self.coll = tag, coll
        self.O = Vector(origin)
        self.vr = ves_r or self.VES_R
        self.heads = [obj(f'{tag}_head{i}', A['head'], coll, (A['m_head'], A['m_head2'])[i]) for i in range(2)]
        self.necks = [poly_curve(f'{tag}_neck{i}', coll, 6, 0.075, A['m_stalk']) for i in range(2)]
        self.coils = [poly_curve(f'{tag}_coil{i}', coll, 28, 0.06, A['m_stalk']) for i in range(2)]
        self.tail = obj(f'{tag}_tail', A['tail'], coll, A['m_stalk'])
        self.cargo = cargo
        if cargo:
            self.ves = obj(f'{tag}_ves', A['ves'], coll, A['m_ves'], scale=self.vr)
            self.ves.visible_shadow = False
            self.core = obj(f'{tag}_core', A['ves'], coll, A['m_core'], scale=self.vr * 0.82)
            self.core.visible_shadow = False
            self.lamp = None
            if light:
                ld = bpy.data.lights.new(f'{tag}_lamp', 'POINT')
                ld.energy = 2500 * (self.vr / 2.3) ** 2
                ld.color = (1.0, 0.68, 0.38)
                ld.shadow_soft_size = self.vr * 0.6
                self.lamp = bpy.data.objects.new(f'{tag}_lamp', ld)
                coll.objects.link(self.lamp)
            self.mols = []
        self.atp_flash = []

    # -- pose from a continuous step count s
    def pose(self, s, t, lag_hip=None):
        n = int(math.floor(s))
        p = s - n
        pm = smooth(clamp((p - 0.12) / 0.72))
        m = n % 2
        sign = 1 if (n // 2) % 2 == 0 else -1
        hp = [None, None]
        rot = [Vector((0, 0, 0)), Vector((0, 0, 0))]
        y_move = lerp(n * S_STEP, (n + 2) * S_STEP, pm)
        lift = math.sin(math.pi * pm)
        hp[m] = Vector((0.32 * lift * sign, y_move, HEAD_Z + 0.42 * lift))
        rot[m] = Vector((-0.5 * lift, 0.25 * lift * sign, 0.6 * lift * sign))
        hp[1 - m] = Vector((0, (n + 1) * S_STEP, HEAD_Z))
        rot[1 - m] = Vector((0.08 * math.sin(math.pi * pm), 0, 0))
        hip = (hp[0] + hp[1]) / 2
        hip = Vector((hip.x * 0.4, hip.y + 0.12, HEAD_Z + 0.62 + 0.08 * lift))
        return hp, rot, hip, lift, pm, m

    def bake(self, f0, f1, steps, sway=0.0, show=True):
        """steps(t_global) -> float step count; position = origin + lattice coords"""
        A = _K
        for f in range(f0, f1 + 1):
            t = f / 30.0
            hp, rot, hip, lift, pm, m = self.pose(steps(t), t)
            # cargo lags behind the hip (elastic stalk): average of past hip positions
            acc, wsum = Vector(), 0.0
            for i in range(8):
                tt = t - i * 0.05
                w = math.exp(-i * 0.35)
                acc += self.pose(steps(tt), tt)[2] * w
                wsum += w
            lag = acc / wsum
            O = self.O
            for i in range(2):
                h = self.heads[i]
                h.location = O + hp[i]
                h.rotation_euler = rot[i]
                h.keyframe_insert('location', frame=f)
                h.keyframe_insert('rotation_euler', frame=f)
                # neck linker: head top -> hip, slight bulge
                a = O + hp[i] + Vector((0, 0.05, 0.18))
                b = O + hip
                pts = [a.lerp(b, k) + Vector((0, -0.08 * math.sin(math.pi * k), 0.05 * math.sin(math.pi * k)))
                       for k in [j / 5 for j in range(6)]]
                set_pts(self.necks[i][1], pts, f=f)
            # stalk direction: up and back, leaning with lag + gentle sway
            hipw = O + hip
            back = (lag.y - hip.y) * 0.8
            top = hipw + Vector((0.25 * math.sin(t * 1.3) * (1 + sway), -1.35 + back, self.STALK))
            ctrl = hipw + Vector((0, 0.25, self.STALK * 0.45))
            for c in range(2):
                pts = []
                for j in range(28):
                    k = j / 27
                    base = bezier3(hipw, ctrl, top + Vector((0, 0.35, -0.9)), top, k)
                    ph = k * 9.0 * math.pi + c * math.pi
                    pts.append(base + Vector((math.cos(ph) * 0.075, 0, math.sin(ph) * 0.075)))
                set_pts(self.coils[c][1], pts, f=f)
            self.tail.location = top
            self.tail.rotation_euler = (0.3 * math.sin(t), 0, 0)
            self.tail.keyframe_insert('location', frame=f)
            self.tail.keyframe_insert('rotation_euler', frame=f)
            if self.cargo:
                vc = top + Vector((0, -0.35, self.vr * 0.93))
                for o in (self.ves, self.core):
                    o.location = vc
                    o.rotation_euler = (0.15 * math.sin(t * 0.7), 0.1 * math.sin(t * 0.5), t * 0.12)
                    o.keyframe_insert('location', frame=f)
                    o.keyframe_insert('rotation_euler', frame=f)
                if self.lamp:
                    self.lamp.location = vc
                    self.lamp.keyframe_insert('location', frame=f)
                for mo, off, ph in self.mols:
                    mo.location = vc + Vector(off) * self.vr + Vector((math.sin(t * 0.9 + ph), math.cos(t * 0.7 + ph),
                                                                       math.sin(t * 0.8 + ph * 2))) * 0.12 * self.vr
                    mo.rotation_euler = (t * 0.5 + ph, t * 0.3, t * 0.4 + ph)
                    mo.keyframe_insert('location', frame=f)
                    mo.keyframe_insert('rotation_euler', frame=f)

    def fill(self, me, mats, n=7, seed=1, scale=0.5):
        """happy-chemistry molecules floating inside the vesicle"""
        random.seed(seed)
        for i in range(n):
            while True:
                v = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
                if v.length < 1:
                    break
            off = v * 0.55
            mo = molecule_obj(f'{self.tag}_mol{i}', me, self.coll, mats, scale=scale * random.uniform(0.8, 1.15))
            mo.visible_shadow = False
            self.mols.append((mo, tuple(off), random.uniform(0, 6.28)))

    def world_heads(self, s):
        hp = self.pose(s, 0)[0]
        return [self.O + h for h in hp]

    def objects(self):
        out = self.heads + [n[0] for n in self.necks] + [c[0] for c in self.coils] + [self.tail]
        if self.cargo:
            out += [self.ves, self.core] + [m[0] for m in self.mols]
            if self.lamp:
                out.append(self.lamp)
        return out


# ---------------------------------------------------------------- axon interior
def haze_world(name, col='#0c1838', top='#1b1446', density=0.012, vol_col='#6f8fd8'):
    from sets2 import gradient_world
    w = gradient_world(name, [(0.0, hexc('#02030a')), (0.5, hexc(col)), (1.0, hexc(top))], 1.0)
    nt = w.node_tree
    out = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputWorld')
    v = nt.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value = density
    v.inputs['Color'].default_value = hexc(vol_col)
    v.inputs['Anisotropy'].default_value = 0.35
    nt.links.new(v.outputs[0], out.inputs['Volume'])
    w['vol'] = v.name
    return w


def debris(coll, n, center, ext, seed, size=(0.04, 0.16), mat=None, name='deb'):
    """floating protein specks (bokeh when out of focus)"""
    random.seed(seed)
    mat = mat or protein_mat('M_debris', hexc('#7f9fd6'), hexc('#2c3e6e'))
    me = blob_mesh('deb_me', 6, (1, 1, 1), 0.5, 0.8, 7, res=0.25)
    obs = []
    for i in range(n):
        p = Vector(center) + Vector((random.uniform(-1, 1) * ext[0], random.uniform(-1, 1) * ext[1],
                                     random.uniform(-1, 1) * ext[2]))
        o = mesh_obj(f'{name}{i}', me, coll, mat, loc=p, scale=random.uniform(*size))
        o.rotation_euler = (random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6))
        obs.append(o)
    return obs


def glow_specks(coll, n, center, ext, seed, col='#ffcf8a', strength=6.0, size=(0.02, 0.06), name='spk'):
    random.seed(seed)
    m = mat_emission('M_' + name, hexc(col), strength)
    me = ico_mesh(name + '_me', 2, 1.0)
    obs = []
    for i in range(n):
        p = Vector(center) + Vector((random.uniform(-1, 1) * ext[0], random.uniform(-1, 1) * ext[1],
                                     random.uniform(-1, 1) * ext[2]))
        obs.append(mesh_obj(f'{name}{i}', me, coll, m, loc=p, scale=random.uniform(*size)))
    return obs


def axon_wall_mat():
    m = new_mat('M_axon_wall')
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = 0.6
    tc = t.n('ShaderNodeTexCoord')
    vn = t.n('ShaderNodeTexVoronoi')
    vn.inputs['Scale'].default_value = 0.35
    t.l(tc.outputs['Object'], vn.inputs['Vector'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, [(0.0, hexc('#3b2a7a')), (0.6, hexc('#1a2350')), (1.0, hexc('#0b1028'))])
    t.l(vn.outputs['Distance'], cr.inputs['Fac'])
    t.l(cr.outputs['Color'], b.inputs['Base Color'])
    bp = t.n('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.8
    t.l(vn.outputs['Distance'], bp.inputs['Height'])
    t.l(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Emission Color'].default_value = hexc('#4a3aa8')
    b.inputs['Emission Strength'].default_value = 0.15
    t.l(b.outputs[0], t.out.inputs['Surface'])
    return m


def build_axon(coll, y0=-150, y1=400, wall_r=24.0):
    """the hero microtubule at the origin + a bundle of far ones + the axon membrane around everything"""
    microtubule('mt_hero', coll, -25, 60)
    pm = mt_proxy_mat()
    random.seed(4)
    far = []
    for i, (x, z) in enumerate([(-11, -3), (12, -6), (-14, 7), (15, 9), (-4, 15), (4, -11),
                                (19, 1), (-19, -6), (7, 17), (-8, -12)]):
        L = y1 - y0
        far.append(mt_proxy(f'mt_far{i}', coll, L, pm, (x, (y0 + y1) / 2, z), yaw=random.uniform(-0.03, 0.03),
                            pitch=random.uniform(-0.02, 0.02)))
    # hero MT continues as a proxy beyond the detailed part
    far.append(mt_proxy('mt_hero_far', coll, 400, pm, (0, 260, 0)))
    far.append(mt_proxy('mt_hero_back', coll, 200, pm, (0, -125, 0)))
    wall = mesh_obj('axon_wall', cyl_mesh('wall_me', wall_r, y1 - y0, 96), coll, axon_wall_mat(),
                    loc=(0, (y0 + y1) / 2, 2))
    wall.rotation_euler = (math.pi / 2, 0, 0)
    for p in wall.data.polygons:
        p.use_smooth = True
    return far, wall
