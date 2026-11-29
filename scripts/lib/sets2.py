"""Remaining sets: cutaway sun, thermometer, atoms/sparks/tangle, campfire, pyramids, surface,
space, earth, person, eye."""
import bpy, math, random, bmesh
from mathutils import Vector, Matrix, Euler
from bu import *
from sets import Photon, plasma_mat, SUN_A, SUN_B, SUN_C, SPACE, ATMO, PHOTON_GLOW
from timeline import N, T, FPS


# ---------------------------------------------------------------------- shader helpers
class G:
    """shader graph helper with math shortcuts"""

    def __init__(self, mat=None, nt=None):
        if mat is not None:
            self.t = NT(mat)
            self.nt = self.t.nt
            self.out = self.t.out
        else:
            self.nt = nt

    def n(self, typ, **kw):
        nd = self.nt.nodes.new(typ)
        for k, v in kw.items():
            if hasattr(nd, k) and k not in nd.inputs.keys():
                setattr(nd, k, v)
            else:
                nd.inputs[k].default_value = v
        return nd

    def link(self, a, b):
        self.nt.links.new(a, b)

    def _in(self, sock, val):
        if isinstance(val, (int, float)):
            sock.default_value = val
        elif isinstance(val, tuple) and len(val) in (3, 4) and not hasattr(val[0], 'node'):
            sock.default_value = val
        else:
            self.link(val, sock)

    def math(self, op, a, b=None, clamp=False):
        nd = self.n('ShaderNodeMath', operation=op)
        nd.use_clamp = clamp
        self._in(nd.inputs[0], a)
        if b is not None:
            self._in(nd.inputs[1], b)
        return nd.outputs[0]

    def vmath(self, op, a, b=None):
        nd = self.n('ShaderNodeVectorMath', operation=op)
        self._in(nd.inputs[0], a)
        if b is not None:
            self._in(nd.inputs[1], b)
        return nd.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else nd.outputs['Vector']

    def maprange(self, v, a, b, c=0.0, d=1.0, clamp=True):
        nd = self.n('ShaderNodeMapRange')
        nd.clamp = clamp
        self._in(nd.inputs['Value'], v)
        self._in(nd.inputs['From Min'], a)
        self._in(nd.inputs['From Max'], b)
        self._in(nd.inputs['To Min'], c)
        self._in(nd.inputs['To Max'], d)
        return nd.outputs['Result']

    def ramp(self, fac, stops):
        cr = self.n('ShaderNodeValToRGB')
        ramp_set(cr, stops)
        self._in(cr.inputs['Fac'], fac)
        return cr.outputs['Color']

    def mixc(self, fac, a, b, blend='MIX'):
        nd = self.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        self._in(nd.inputs['Factor'], fac)
        self._in(nd.inputs['A'], a)
        self._in(nd.inputs['B'], b)
        return nd.outputs['Result']

    def noise(self, vec, scale, detail=4.0, rough=0.5, dist=0.0, dims='3D', w=0.0):
        nd = self.n('ShaderNodeTexNoise', noise_dimensions=dims)
        if vec is not None:
            self.link(vec, nd.inputs['Vector'])
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough
        nd.inputs['Distortion'].default_value = dist
        if dims == '4D':
            nd.inputs['W'].default_value = w
        return nd

    def voronoi(self, vec, scale, feature='F1', rand=1.0, dims='3D'):
        nd = self.n('ShaderNodeTexVoronoi', feature=feature, voronoi_dimensions=dims)
        if vec is not None:
            self.link(vec, nd.inputs['Vector'])
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Randomness'].default_value = rand
        return nd

    def coords(self, kind='Object'):
        return self.n('ShaderNodeTexCoord').outputs[kind]

    def emission(self, color, strength):
        e = self.n('ShaderNodeEmission')
        self._in(e.inputs['Color'], color)
        self._in(e.inputs['Strength'], strength)
        return e.outputs[0]

    def principled(self, color, rough=0.5, **kw):
        b = self.n('ShaderNodeBsdfPrincipled')
        self._in(b.inputs['Base Color'], color)
        self._in(b.inputs['Roughness'], rough)
        for k, v in kw.items():
            self._in(b.inputs[k], v)
        return b.outputs[0]

    def mixs(self, fac, a, b):
        nd = self.n('ShaderNodeMixShader')
        self._in(nd.inputs[0], fac)
        self.link(a, nd.inputs[1])
        self.link(b, nd.inputs[2])
        return nd.outputs[0]

    def adds(self, a, b):
        nd = self.n('ShaderNodeAddShader')
        self.link(a, nd.inputs[0])
        self.link(b, nd.inputs[1])
        return nd.outputs[0]

    def surface(self, sh):
        self.link(sh, self.out.inputs['Surface'])

    def facing(self, blend=0.5):
        lw = self.n('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = blend
        return lw.outputs['Facing']

    def fresnel(self, blend=0.5):
        lw = self.n('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = blend
        return lw.outputs['Fresnel']


def rim_glow_mat(name, color, strength=4.0, power=3.0, inner=0.0):
    """additive fresnel shell (atmospheres, corona)"""
    m = new_mat(name)
    g = G(m)
    f = g.math('SUBTRACT', 1.0, g.facing(0.5))
    p = g.math('POWER', f, power)
    s = g.math('ADD', g.math('MULTIPLY', p, strength), inner)
    sh = g.adds(g.emission(color, s), g.n('ShaderNodeBsdfTransparent').outputs[0])
    g.surface(sh)
    m.surface_render_method = 'BLENDED'
    m.use_backface_culling = True
    return m


def star_world(name, bg=SPACE, density=0.85, strength=1.0, scale=420, extra=None):
    w = bpy.data.worlds.new(name)
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    g = G(nt=nt)
    out = g.n('ShaderNodeOutputWorld')
    vec = g.n('ShaderNodeTexCoord').outputs['Generated']
    # world 'Generated' is the view direction
    vor = g.voronoi(vec, scale)
    rnd = g.n('ShaderNodeSeparateColor')
    g.link(vor.outputs['Color'], rnd.inputs[0])
    keep = g.math('GREATER_THAN', rnd.outputs[0], density)
    core = g.math('POWER', g.maprange(vor.outputs['Distance'], 0.0, 0.11, 1.0, 0.0), 3.0)
    br = g.math('MULTIPLY', g.math('MULTIPLY', core, keep), g.maprange(rnd.outputs[1], 0, 1, 0.4, 6.0))
    vor2 = g.voronoi(vec, scale * 0.35)
    rnd2 = g.n('ShaderNodeSeparateColor')
    g.link(vor2.outputs['Color'], rnd2.inputs[0])
    keep2 = g.math('GREATER_THAN', rnd2.outputs[0], 0.93)
    core2 = g.math('POWER', g.maprange(vor2.outputs['Distance'], 0.0, 0.07, 1.0, 0.0), 3.0)
    br = g.math('ADD', br, g.math('MULTIPLY', g.math('MULTIPLY', core2, keep2), 12.0))
    # faint nebula tint
    nz = g.noise(vec, 2.5, 6, 0.6)
    neb = g.mixc(g.maprange(nz.outputs['Fac'], 0.45, 0.8, 0, 0.6), bg, hexc('#0d1a3a'))
    col = g.mixc(g.math('MINIMUM', br, 1.0), neb, (1, 0.97, 0.92, 1))
    bgn = g.n('ShaderNodeBackground')
    g.link(col, bgn.inputs['Color'])
    bgn.inputs['Strength'].default_value = strength
    g.link(bgn.outputs[0], out.inputs[0])
    w['bg'] = bgn.name
    return w


def gradient_world(name, stops, strength=1.0, sun_dir=None, sun_col=None, sun_size=0.03, sun_str=30.0):
    """vertical gradient sky by elevation (z of view direction), optional sun disc"""
    w = bpy.data.worlds.new(name)
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    g = G(nt=nt)
    out = g.n('ShaderNodeOutputWorld')
    vec = g.n('ShaderNodeTexCoord').outputs['Generated']
    sep = g.n('ShaderNodeSeparateXYZ')
    g.link(vec, sep.inputs[0])
    col = g.ramp(g.maprange(sep.outputs['Z'], -0.2, 1.0), stops)
    strength_s = strength
    if sun_dir is not None:
        d = Vector(sun_dir).normalized()
        dot = g.vmath('DOT_PRODUCT', vec, tuple(d))
        disc = g.maprange(dot, 1 - sun_size * 1.0, 1 - sun_size * 0.6, 0.0, 1.0)
        glow = g.math('POWER', g.maprange(dot, 0.6, 1.0, 0, 1), 8.0)
        col = g.mixc(g.math('MINIMUM', g.math('ADD', disc, g.math('MULTIPLY', glow, 0.6)), 1.0), col,
                     sun_col or (1, 0.8, 0.5, 1))
        strength_s = g.math('ADD', strength, g.math('MULTIPLY', disc, sun_str))
    bgn = g.n('ShaderNodeBackground')
    g.link(col, bgn.inputs['Color'])
    g._in(bgn.inputs['Strength'], strength_s)
    g.link(bgn.outputs[0], out.inputs[0])
    return w


# ====================================================================== CUTAWAY SUN
def sun_layer_mat(name='M_sun_layers', surf_strength=2.2, gran_scale=38.0):
    m = new_mat(name)
    g = G(m)
    oc = g.coords('Object')
    r = g.vmath('LENGTH', oc)
    # radiative zone texture: fine noise + concentric shimmer
    nz = g.noise(oc, 9.0, 6, 0.6, dist=0.6, dims='4D')
    for f, w in ((0, 0.0), (N, 4.0)):
        nz.inputs['W'].default_value = w
        nz.inputs['W'].keyframe_insert('default_value', frame=f)
    rad_col = g.mixc(nz.outputs['Fac'], hexc('#ff7a12'), hexc('#ffc062'))
    # convective cells: voronoi (animated slightly)
    vor = g.voronoi(oc, 7.0, feature='SMOOTH_F1', dims='4D')
    for f, w in ((0, 0.0), (N, 2.0)):
        vor.inputs['W'].default_value = w
        vor.inputs['W'].keyframe_insert('default_value', frame=f)
    cells = g.maprange(vor.outputs['Distance'], 0.0, 0.55, 1.0, 0.0)
    conv_col = g.mixc(cells, hexc('#a81e00'), hexc('#ff5a0a'))
    core_col = g.mixc(g.maprange(r, 0.0, 0.24), hexc('#fff4d6'), hexc('#ffc35a'))
    # zone weights
    c = g.maprange(r, 0.235, 0.255)          # 0 inside core
    v = g.maprange(r, 0.69, 0.71)            # 0 inside radiative
    col = g.mixc(c, core_col, rad_col)
    col = g.mixc(v, col, conv_col)
    # thin dark separation lines between zones
    line1 = g.maprange(g.math('ABSOLUTE', g.math('SUBTRACT', r, 0.247)), 0.0, 0.006, 1.0, 0.0)
    line2 = g.maprange(g.math('ABSOLUTE', g.math('SUBTRACT', r, 0.70)), 0.0, 0.006, 1.0, 0.0)
    lines = g.math('MAXIMUM', line1, line2)
    col = g.mixc(g.math('MULTIPLY', lines, 0.7), col, hexc('#3a0800'))
    strength = g.math('ADD', g.math('MULTIPLY', g.maprange(r, 0.0, 0.25, 1.0, 0.0), 2.2), 1.0)
    inner = g.emission(col, strength)
    # outer surface: granulation + limb darkening
    gran = g.voronoi(oc, gran_scale, feature='SMOOTH_F1', dims='4D')
    for f, w in ((0, 0.0), (N, 3.0)):
        gran.inputs['W'].default_value = w
        gran.inputs['W'].keyframe_insert('default_value', frame=f)
    gcol = g.ramp(gran.outputs['Distance'], [(0.0, hexc('#fff1b8')), (0.35, SUN_B), (0.6, hexc('#e65100')),
                                             (0.9, hexc('#7a1800'))])
    big = g.noise(oc, gran_scale / 12.0, 4, 0.55)
    gcol = g.mixc(g.maprange(big.outputs['Fac'], 0.35, 0.75, 0.0, 0.35), gcol, hexc('#ff3d00'))
    limb = g.math('POWER', g.facing(0.5), 1.0)
    sstr = g.math('MULTIPLY', g.maprange(limb, 0.0, 1.0, 1.0, 0.45), surf_strength)
    outer = g.emission(gcol, sstr)
    is_surf = g.maprange(r, 0.982, 0.992)
    g.surface(g.mixs(is_surf, inner, outer))
    return m


def build_cutaway(root):
    c = new_coll('SET_cutaway', root)
    me = uv_sphere_mesh('sun_hi', 192, 96, 1.0)
    sun = mesh_obj('sun_cut', me, c, sun_layer_mat())
    cutter = mesh_obj('cutter', cube_mesh('cutter_me', 2.0), c, None, loc=(1.0, -1.0, 1.0))
    cutter.hide_render = True
    cutter.hide_viewport = True
    bo = sun.modifiers.new('cut', 'BOOLEAN')
    bo.operation = 'DIFFERENCE'
    bo.object = cutter
    bo.solver = 'EXACT'
    corona = mesh_obj('corona', uv_sphere_mesh('sun_mid', 96, 48, 1.0), c,
                      rim_glow_mat('M_corona', hexc('#ff9a2e'), 3.0, 3.0), scale=1.08)
    bo2 = corona.modifiers.new('cut', 'BOOLEAN')
    bo2.operation = 'DIFFERENCE'
    bo2.object = cutter
    bo2.solver = 'EXACT'
    # outer soft glow (billboard-ish big shell)
    glow = mesh_obj('sun_glow', uv_sphere_mesh('sun_mid', 96, 48, 1.0), c,
                    rim_glow_mat('M_sunglow', hexc('#ff7b1c'), 0.45, 2.0), scale=1.45)
    ph = Photon(c, 0.012, name='ph_cut')
    return dict(coll=c, sun=sun, photon=ph, world=star_world('W_cut', density=0.9))


# ====================================================================== THERMOMETER (inside core)
def build_thermo(root):
    c = new_coll('X_thermo', root)
    glass = new_mat('M_glass')
    g = G(glass)
    gl = g.n('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.05
    tr = g.n('ShaderNodeBsdfTransparent')
    fr = g.math('ADD', g.math('MULTIPLY', g.fresnel(0.35), 0.9), 0.08)
    g.surface(g.mixs(fr, tr.outputs[0], gl.outputs[0]))
    glass.surface_render_method = 'BLENDED'
    tube = mesh_obj('th_tube', cyl_mesh('th_tube_me', 0.07, 1.6, 48), c, glass, loc=(0, 0, 0.55))
    add_mod(tube, 'BEVEL', width=0.03, segments=4)
    bulb = mesh_obj('th_bulb', uv_sphere_mesh('th_bulb_me', 48, 24, 0.15), c, glass, loc=(0, 0, -0.3))
    red = mat_principled('M_mercury', hexc('#d40d0d'), rough=0.2, emit=hexc('#ff1a00'), emit_str=1.5)
    bulb_in = mesh_obj('th_bulb_in', uv_sphere_mesh('th_bulbin_me', 48, 24, 0.12), c, red, loc=(0, 0, -0.3))
    liq = mesh_obj('th_liq', cyl_mesh('th_liq_me', 0.04, 1.0, 32), c, red, loc=(0, 0, -0.25))
    # pivot liquid at its bottom
    liq.data.transform(Matrix.Translation((0, 0, 0.5)))
    # scale ticks
    tick_mat = mat_principled('M_tick', hexc('#1a1a1a'), 0.6)
    ticks = []
    for i in range(14):
        z = -0.05 + i * 0.1
        tk = mesh_obj(f'th_tick{i}', cube_mesh('tick_me', 1.0), c, tick_mat, loc=(0.0, -0.072, z),
                      scale=(0.05 if i % 2 == 0 else 0.03, 0.004, 0.008))
        ticks.append(tk)
    rig = bpy.data.objects.new('th_rig', None)
    c.objects.link(rig)
    for o in [tube, bulb, bulb_in, liq] + ticks:
        o.parent = rig
    lamp = new_light('th_key', c, 'POINT', 60, hexc('#ffd9a0'), (-0.6, -1.2, 1.0), 0.4)
    lamp2 = new_light('th_rim', c, 'POINT', 80, hexc('#ff8a3a'), (0.8, 0.8, 0.6), 0.3)
    return dict(coll=c, rig=rig, liq=liq)


# ====================================================================== ATOMS + SPARKS + TANGLE (inside core)
def atom_mat():
    m = new_mat('M_atom')
    g = G(m)
    f = g.math('SUBTRACT', 1.0, g.facing(0.45))
    rim = g.math('POWER', f, 2.2)
    em = g.emission(hexc('#5fd8ff'), g.math('ADD', g.math('MULTIPLY', rim, 2.5), 0.02))
    gl = g.n('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.15
    gl.inputs['Color'].default_value = hexc('#bff6ff')
    tr = g.n('ShaderNodeBsdfTransparent')
    body = g.mixs(g.math('ADD', g.math('MULTIPLY', rim, 0.6), 0.04), tr.outputs[0], gl.outputs[0])
    g.surface(g.adds(body, em))
    m.surface_render_method = 'BLENDED'
    m['em'] = em.node.name
    return m


def atom_nucleus_mat():
    return mat_emission('M_nucleus', hexc('#c9f7ff'), 3.0)


def build_atoms(root, n=46, seed=3, spread=(2.2, 1.6, 2.2)):
    c = new_coll('X_atoms', root)
    random.seed(seed)
    m = atom_mat()
    nm = atom_nucleus_mat()
    atoms = []
    tries = 0
    while len(atoms) < n and tries < 5000:
        tries += 1
        p = Vector((random.uniform(-spread[0], spread[0]), random.uniform(-spread[1], spread[1]),
                    random.uniform(-spread[2], spread[2])))
        r = random.uniform(0.11, 0.17)
        if any((p - a.location).length < (r + a['r']) * 1.6 for a in atoms):
            continue
        if p.length < 0.25:
            continue
        a = mesh_obj(f'atom{len(atoms)}', uv_sphere_mesh('atom_me', 48, 24, 1.0), c, m, loc=p, scale=r)
        a['r'] = r
        nu = mesh_obj(f'nuc{len(atoms)}', ico_mesh('nuc_me', 2, 1.0), c, nm, scale=0.22)
        nu.parent = a
        atoms.append(a)
    return dict(coll=c, atoms=atoms)


class Sparks:
    def __init__(self, coll, n=14, name='sparks', size=0.012, color='#fff0c0', strength=18.0):
        self.mat = mat_emission('M_spark_' + name, hexc(color), strength)
        self.obs = [mesh_obj(f'{name}{i}', ico_mesh('spark_me', 1, 1.0), coll, self.mat, scale=0.0) for i in range(n)]
        self.size = size
        for o in self.obs:
            o.keyframe_insert('scale', frame=0)

    def burst(self, f_hit, pos, normal, length=10, speed=0.5, seed=0):
        rnd = random.Random(seed)
        nrm = Vector(normal).normalized()
        for o in self.obs:
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            d = (d + nrm * 1.2).normalized()
            sp = speed * rnd.uniform(0.5, 1.2)
            sz = self.size * rnd.uniform(0.6, 1.4)
            o.location = pos
            o.scale = (0, 0, 0)
            o.keyframe_insert('location', frame=f_hit - 1)
            o.keyframe_insert('scale', frame=f_hit - 1)
            for k in range(length + 1):
                t = k / length
                o.location = Vector(pos) + d * sp * ease_out(t, 2)
                s = sz * (1 - t) ** 1.5
                o.scale = (s * 2.2, s, s)
                o.rotation_mode = 'QUATERNION'
                o.rotation_quaternion = d.to_track_quat('X', 'Z')
                o.keyframe_insert('location', frame=f_hit + k)
                o.keyframe_insert('scale', frame=f_hit + k)
                o.keyframe_insert('rotation_quaternion', frame=f_hit + k)


def random_walk(n=2200, step=0.075, bound=2.6, seed=11):
    rnd = random.Random(seed)
    p = Vector((0, 0, 0))
    pts = [p.copy()]
    for i in range(n):
        for _ in range(20):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            q = p + d * step * rnd.uniform(0.6, 1.6)
            if q.length < bound:
                break
        p = q
        pts.append(p.copy())
    return pts


def build_tangle(root):
    c = new_coll('X_tangle', root)
    pts = random_walk()
    cu = bpy.data.curves.new('tangle', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.006
    cu.bevel_resolution = 1
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q.x, q.y, q.z, 1)
    m = new_mat('M_tangle')
    g = G(m)
    g.surface(g.emission(hexc('#fff2c4'), 6.0))
    ob = bpy.data.objects.new('tangle', cu)
    ob.data.materials.append(m)
    c.objects.link(ob)
    return dict(coll=c, tangle=ob, pts=pts)


# ====================================================================== CAMPFIRE (night)
def skin_mat(name='M_skin', col='#b5734f'):
    m = new_mat(name)
    g = G(m)
    nz = g.noise(g.coords('Object'), 40.0, 3, 0.5)
    c = g.mixc(g.math('MULTIPLY', nz.outputs['Fac'], 0.25), hexc(col), hexc('#8a4a30'))
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(c, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    b.inputs['Subsurface Weight'].default_value = 0.25
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
    b.inputs['Subsurface Scale'].default_value = 0.03
    g.surface(b.outputs[0])
    return m


def capsule(name, coll, mat, p0, p1, r0, r1=None, seg=24):
    """tapered limb between two points"""
    p0, p1 = Vector(p0), Vector(p1)
    r1 = r0 if r1 is None else r1
    L = (p1 - p0).length
    me = cyl_mesh(name + '_me', r0, L, seg, r2=r1)
    ob = mesh_obj(name, me, coll, mat)
    ob.location = (p0 + p1) / 2
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = (p1 - p0).to_track_quat('Z', 'Y')
    add_mod(ob, 'BEVEL', width=min(r0, r1) * 0.9, segments=4)
    for p, r in ((p0, r0), (p1, r1)):
        mesh_obj(name + '_j', uv_sphere_mesh(f'j_{round(r, 3)}', 24, 12, r), coll, mat, loc=p)
    return ob


def _mb_capsule(mb, p0, p1, r, stiff=2.0):
    p0, p1 = Vector(p0), Vector(p1)
    v = p1 - p0
    e = mb.elements.new(type='CAPSULE')
    e.co = (p0 + p1) / 2
    e.radius = r * 1.55
    e.size_x = max(v.length / 2, 1e-3)
    e.rotation = Vector((1, 0, 0)).rotation_difference(v.normalized()) if v.length > 1e-6 else (1, 0, 0, 0)
    e.stiffness = stiff
    return e


def _mb_ball(mb, p, r, scale=(1, 1, 1), stiff=2.0):
    e = mb.elements.new(type='ELLIPSOID')
    e.co = p
    e.radius = r * 1.5
    e.size_x, e.size_y, e.size_z = scale
    e.stiffness = stiff
    return e


def _mb_obj(name, coll, mat):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = 0.04
    mb.render_resolution = 0.012
    mb.threshold = 0.6
    ob = bpy.data.objects.new(name, mb)
    coll.objects.link(ob)
    mb.materials.append(mat)
    return ob, mb


def build_person(coll, mat_skin, mat_cloth, mat_hair, pose='sit', base=(0, 0, 0), tag='p'):
    """original stylized figure from metaballs (smooth organic silhouette). Faces +X."""
    B = Vector(base)
    _, sk = _mb_obj(tag + '_skin', coll, mat_skin)
    _, cl = _mb_obj(tag + '_cloth', coll, mat_cloth)
    _, hr = _mb_obj(tag + '_hair', coll, mat_hair)
    if pose == 'sit':
        hip = B + Vector((0, 0, 0.42))
        chest = hip + Vector((0.16, 0, 0.42))
        neck = chest + Vector((0.06, 0, 0.16))
        head = neck + Vector((0.08, 0, 0.17))
        _mb_capsule(cl, hip, chest, 0.2)
        _mb_ball(cl, chest + Vector((0, 0, -0.02)), 0.24, (1.0, 1.25, 0.9))
        _mb_ball(cl, hip, 0.22, (1.0, 1.2, 0.8))
        for s, kn, ft in ((1, Vector((0.48, 0.17, 0.14)), Vector((0.58, 0.2, 0.06))),
                          (-1, Vector((0.5, -0.17, 0.2)), Vector((0.62, -0.2, 0.06)))):
            _mb_capsule(sk, hip + Vector((0.02, 0.12 * s, 0)), hip + kn, 0.095)
            _mb_capsule(sk, hip + kn, B + ft, 0.075)
            _mb_ball(sk, B + ft + Vector((0.07, 0, -0.02)), 0.07, (1.6, 0.8, 0.6))
            sh = chest + Vector((0.0, 0.25 * s, 0.02))
            el = sh + Vector((0.22, 0.06 * s, -0.24))
            wr = el + Vector((0.3, -0.06 * s, 0.03))
            _mb_ball(cl, sh, 0.11)
            _mb_capsule(sk, sh, el, 0.07)
            _mb_capsule(sk, el, wr, 0.06)
            _mb_ball(sk, wr + Vector((0.05, 0, 0)), 0.06, (1.3, 0.8, 1.0))
            if s == -1:
                capsule('stick', coll, mat_principled('M_stick', hexc('#3b2416'), 0.8), wr,
                        wr + Vector((0.75, 0.2, -0.32)), 0.018, 0.012)
        # shaggy hair + beard
        _mb_ball(hr, head + Vector((-0.05, 0, 0.05)), 0.17, (1.1, 1.05, 1.0))
        _mb_ball(hr, head + Vector((-0.1, 0, -0.1)), 0.15, (1.0, 1.1, 1.2))
        _mb_ball(hr, head + Vector((0.06, 0, -0.12)), 0.1, (0.9, 1.1, 1.1))
    else:
        hip = B + Vector((0, 0, 0.98))
        chest = hip + Vector((0, 0, 0.5))
        neck = chest + Vector((0.02, 0, 0.17))
        head = neck + Vector((0.05, 0, 0.17))
        _mb_capsule(cl, hip, chest, 0.17)
        _mb_ball(cl, chest + Vector((0, 0, -0.04)), 0.22, (0.8, 1.3, 0.9))
        _mb_ball(cl, hip, 0.19, (0.85, 1.15, 0.8))
        for s in (1, -1):
            kn = B + Vector((0.03, 0.12 * s, 0.52))
            _mb_capsule(cl, hip + Vector((0, 0.1 * s, -0.02)), kn, 0.09)
            _mb_capsule(cl, kn, B + Vector((0, 0.13 * s, 0.1)), 0.07)
            _mb_ball(cl, B + Vector((0.06, 0.13 * s, 0.05)), 0.07, (1.7, 0.85, 0.7))
            sh = chest + Vector((0, 0.24 * s, -0.02))
            el = sh + Vector((-0.02, 0.06 * s, -0.3))
            wr = el + Vector((0.06, 0.0, -0.27))
            _mb_ball(cl, sh, 0.1)
            _mb_capsule(cl, sh, el, 0.07)
            _mb_capsule(cl, el, wr, 0.06)
            _mb_ball(sk, wr + Vector((0, 0, -0.06)), 0.055, (0.9, 0.7, 1.3))
        _mb_ball(hr, head + Vector((-0.04, 0, 0.06)), 0.15, (1.05, 1.0, 0.85))
        _mb_ball(hr, head + Vector((-0.09, 0, -0.02)), 0.12, (0.9, 1.0, 1.1))
    _mb_capsule(sk, chest + Vector((0, 0, 0.05)), neck, 0.065)
    _mb_ball(sk, head, 0.14, (0.95, 0.85, 1.12))
    _mb_ball(sk, head + Vector((0.07, 0, -0.1)), 0.08, (1.1, 1.0, 0.8))      # jaw
    _mb_ball(sk, head + Vector((0.14, 0, 0.0)), 0.03, (1.2, 0.8, 1.3), stiff=3)  # nose
    for s in (1, -1):
        _mb_ball(sk, head + Vector((-0.01, 0.125 * s, 0.0)), 0.035, (0.6, 0.5, 1.0), stiff=3)  # ears
    return dict(head_pos=Vector(head))


def flame_mat(name='M_flame'):
    m = new_mat(name)
    g = G(m)
    gen = g.coords('Generated')
    sep = g.n('ShaderNodeSeparateXYZ')
    g.link(gen, sep.inputs[0])
    nz = g.noise(g.coords('Object'), 4.0, 4, 0.6, dims='4D')
    for f, w in ((0, 0.0), (N, 60.0)):
        nz.inputs['W'].default_value = w
        nz.inputs['W'].keyframe_insert('default_value', frame=f)
    h = sep.outputs['Z']
    col = g.ramp(h, [(0.0, hexc('#fff3c0')), (0.35, hexc('#ffb020')), (0.75, hexc('#ff4800')), (1.0, hexc('#7a1000'))])
    alpha = g.math('MULTIPLY', g.maprange(h, 0.55, 1.0, 1.0, 0.0), g.maprange(nz.outputs['Fac'], 0.3, 0.6, 0.2, 1.0))
    em = g.emission(col, 9.0)
    tr = g.n('ShaderNodeBsdfTransparent')
    g.surface(g.mixs(alpha, tr.outputs[0], em))
    m.surface_render_method = 'BLENDED'
    return m


def build_fire(root):
    c = new_coll('SET_fire', root)
    random.seed(5)
    gm = new_mat('M_ground_night')
    g = G(gm)
    nz = g.noise(g.coords('Object'), 3.0, 8, 0.6)
    col = g.mixc(nz.outputs['Fac'], hexc('#2b1d12'), hexc('#5a4130'))
    bump = g.n('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.5
    g.link(g.noise(g.coords('Object'), 25.0, 6, 0.6).outputs['Fac'], bump.inputs['Height'])
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    g.link(bump.outputs[0], b.inputs['Normal'])
    g.surface(b.outputs[0])
    ground = mesh_obj('ground', plane_mesh('ground_me', 40, 1), c, gm)
    # stones ring
    stone = mat_principled('M_stone', hexc('#4a4642'), 0.85)
    for i in range(11):
        a = i / 11 * 2 * math.pi
        mesh_obj(f'stone{i}', ico_mesh('stone_me', 2, 1.0), c, stone, loc=(math.cos(a) * 0.45, math.sin(a) * 0.45, 0.04),
                 scale=(random.uniform(0.08, 0.12), random.uniform(0.07, 0.1), random.uniform(0.05, 0.08)))
    wood = mat_principled('M_log', hexc('#3b2416'), 0.85, emit=hexc('#ff3a00'), emit_str=0.3)
    for i in range(5):
        a = i / 5 * 2 * math.pi
        p0 = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 0.03))
        capsule(f'log{i}', c, wood, p0, Vector((0, 0, 0.25)), 0.035, 0.03)
    fm = flame_mat()
    flames = []
    for i in range(7):
        a = random.uniform(0, 2 * math.pi)
        rr = random.uniform(0, 0.12)
        fl = mesh_obj(f'flame{i}', cyl_mesh(f'flame_me{i}', 0.13, 0.7, 24, r2=0.0), c, fm,
                      loc=(math.cos(a) * rr, math.sin(a) * rr, 0.38), scale=(random.uniform(0.7, 1.1),) * 3)
        add_mod(fl, 'SUBSURF', levels=2, render_levels=2)
        flames.append(fl)
    fire_light = new_light('fire_light', c, 'POINT', 260, hexc('#ff8a2a'), (0, 0, 0.5), 0.25)
    fill = new_light('moon', c, 'SUN', 0.25, hexc('#6f8cff'), (0, 0, 10), 0.05)
    fill.rotation_euler = (math.radians(50), 0, math.radians(200))
    skin = skin_mat('M_skin_cave', '#5e3a26')
    fur = new_mat('M_fur')
    g2 = G(fur)
    nzf = g2.noise(g2.coords('Object'), 60.0, 4, 0.7)
    fcol = g2.mixc(nzf.outputs['Fac'], hexc('#24180e'), hexc('#4a3422'))
    bmp = g2.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.8
    g2.link(nzf.outputs['Fac'], bmp.inputs['Height'])
    bf = g2.n('ShaderNodeBsdfPrincipled')
    g2.link(fcol, bf.inputs['Base Color'])
    bf.inputs['Roughness'].default_value = 0.95
    g2.link(bmp.outputs[0], bf.inputs['Normal'])
    g2.surface(bf.outputs[0])
    hair = mat_principled('M_hair_dark', hexc('#1a120c'), 0.7)
    person = build_person(c, skin, fur, hair, 'sit', base=(-1.35, 0.1, 0), tag='cave')
    embers = Sparks(c, 22, 'embers', 0.012)
    world = gradient_world('W_night', [(0.0, hexc('#05070f')), (0.25, hexc('#0b1430')), (1.0, hexc('#02030a'))], 1.0)
    return dict(coll=c, flames=flames, light=fire_light, embers=embers, world=world, person=person)


# ====================================================================== PYRAMIDS
def build_pyramid(root):
    c = new_coll('SET_pyramid', root)
    sand = new_mat('M_sand')
    g = G(sand)
    nz = g.noise(g.coords('Object'), 0.4, 6, 0.55)
    col = g.mixc(nz.outputs['Fac'], hexc('#c8995a'), hexc('#e8c07a'))
    bmp = g.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.25
    g.link(g.noise(g.coords('Object'), 30, 4, 0.5).outputs['Fac'], bmp.inputs['Height'])
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.95
    g.link(bmp.outputs[0], b.inputs['Normal'])
    g.surface(b.outputs[0])
    dunes = mesh_obj('dunes', plane_mesh('dunes_me', 400, 200), c, sand)
    tex = bpy.data.textures.new('dune_tex', 'CLOUDS')
    tex.noise_scale = 22
    add_mod(dunes, 'DISPLACE', texture=tex, strength=3.0, mid_level=0.5)
    stone = new_mat('M_pyr')
    g = G(stone)
    nz = g.noise(g.coords('Object'), 6.0, 6, 0.6)
    col = g.mixc(nz.outputs['Fac'], hexc('#b98b52'), hexc('#d9b27a'))
    # horizontal block courses
    sep = g.n('ShaderNodeSeparateXYZ')
    g.link(g.coords('Object'), sep.inputs[0])
    rows = g.math('FRACT', g.math('MULTIPLY', sep.outputs['Z'], 1.6))
    bump_h = g.maprange(rows, 0.0, 0.08, 0.0, 1.0)
    bmp = g.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.6
    g.link(bump_h, bmp.inputs['Height'])
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    g.link(bmp.outputs[0], b.inputs['Normal'])
    g.surface(b.outputs[0])
    pyrs = []
    for (x, y, s) in ((0, 0, 1.0), (-14, 16, 0.8), (13, 30, 0.6)):
        p = mesh_obj(f'pyr{len(pyrs)}', cyl_mesh(f'pyr_me{len(pyrs)}', 10.0 * s, 9.0 * s, 4, r2=0.0), c, stone,
                     loc=(x, y, 4.2 * s), smooth_shade=False)
        p.rotation_euler = (0, 0, math.radians(45))
        pyrs.append(p)
    sun = new_light('desert_sun', c, 'SUN', 5.0, hexc('#fff0d8'), (0, 0, 50), 0.02)
    sky_w = bpy.data.worlds.new('W_desert')
    try:
        sky_w.use_nodes = True
    except Exception:
        pass
    nt = sky_w.node_tree
    nt.nodes.clear()
    gg = G(nt=nt)
    out = gg.n('ShaderNodeOutputWorld')
    vec = gg.n('ShaderNodeTexCoord').outputs['Generated']
    sep = gg.n('ShaderNodeSeparateXYZ')
    gg.link(vec, sep.inputs[0])
    t_day = gg.n('ShaderNodeValue')
    t_day.outputs[0].default_value = 0.0
    day = gg.ramp(gg.maprange(sep.outputs['Z'], -0.05, 0.8), [(0, hexc('#f6d7a8')), (0.3, hexc('#8cc4ef')), (1, hexc('#2f74c9'))])
    dusk = gg.ramp(gg.maprange(sep.outputs['Z'], -0.05, 0.8), [(0, hexc('#ff8a3d')), (0.25, hexc('#c75a7a')), (1, hexc('#1e1c4a'))])
    col = gg.mixc(t_day.outputs[0], day, dusk)
    bgn = gg.n('ShaderNodeBackground')
    gg.link(col, bgn.inputs['Color'])
    bgn.inputs['Strength'].default_value = 1.0
    gg.link(bgn.outputs[0], out.inputs[0])
    return dict(coll=c, sun=sun, world=sky_w, tday=t_day, pyrs=pyrs)


# ====================================================================== SURFACE (outside, breakout)
def build_surface(root):
    c = new_coll('SET_surface', root)
    R = 30.0
    sun = mesh_obj('sun_big', uv_sphere_mesh('sun_big_me', 256, 128, 1.0), c, sun_layer_mat('M_sun_surface', 1.6, gran_scale=520.0),
                   loc=(0, 0, -R), scale=R)
    corona = mesh_obj('corona_big', uv_sphere_mesh('sun_mid', 96, 48, 1.0), c,
                      rim_glow_mat('M_corona_big', hexc('#ff9a2e'), 5.0, 3.0), loc=(0, 0, -R), scale=R * 1.04)
    # prominences: glowing arcs
    pm = new_mat('M_prom')
    g = G(pm)
    nz = g.noise(g.coords('Object'), 6.0, 5, 0.6, dims='4D')
    for f, w in ((0, 0.0), (N, 5.0)):
        nz.inputs['W'].default_value = w
        nz.inputs['W'].keyframe_insert('default_value', frame=f)
    col = g.mixc(nz.outputs['Fac'], hexc('#ff3a00'), hexc('#ffc24a'))
    a = g.maprange(nz.outputs['Fac'], 0.35, 0.65, 0.2, 1.0)
    g.surface(g.mixs(a, g.n('ShaderNodeBsdfTransparent').outputs[0], g.emission(col, 4.0)))
    pm.surface_render_method = 'BLENDED'
    proms = []
    for i, (x, y, rad, rot) in enumerate(((-2.5, 3.0, 1.6, 20), (3.5, 6.0, 2.4, -35), (-6, 12, 3.0, 60))):
        cu = bpy.data.curves.new(f'prom{i}', 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = 0.18 * rad / 2
        cu.bevel_resolution = 4
        sp = cu.splines.new('POLY')
        K = 40
        sp.points.add(K - 1)
        for k in range(K):
            t = k / (K - 1) * math.pi
            sp.points[k].co = (math.cos(t) * rad, 0, math.sin(t) * rad * 1.1 - 0.3, 1)
            sp.points[k].radius = 0.6 + 0.6 * math.sin(t) + 0.3 * math.sin(t * 5)
        ob = bpy.data.objects.new(f'prom{i}', cu)
        ob.data.materials.append(pm)
        c.objects.link(ob)
        ob.location = (x, y, 0)
        ob.rotation_euler = (0, 0, math.radians(rot))
        proms.append(ob)
    ph = Photon(c, 0.06, name='ph_surf')
    burst = Sparks(c, 70, 'burst', 0.014, '#ffa040', 8.0)
    return dict(coll=c, photon=ph, burst=burst, world=star_world('W_surf', density=0.88), R=R)


# ====================================================================== SPACE (speed)
def planet_mat(name, c1, c2, c3=None, scale=4.0, bump=0.3, crater=False):
    m = new_mat(name)
    g = G(m)
    oc = g.coords('Object')
    nz = g.noise(oc, scale, 8, 0.6, dist=0.4)
    col = g.mixc(nz.outputs['Fac'], hexc(c1), hexc(c2))
    if c3:
        col = g.mixc(g.maprange(g.noise(oc, scale * 0.4, 4, 0.5).outputs['Fac'], 0.45, 0.7, 0, 0.6), col, hexc(c3))
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    bmp = g.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = bump
    h = nz.outputs['Fac']
    if crater:
        v = g.voronoi(oc, 9.0)
        h = g.math('ADD', h, g.math('MULTIPLY', g.maprange(v.outputs['Distance'], 0.0, 0.25, -0.6, 0.0), 1.0))
        col2 = g.mixc(g.maprange(v.outputs['Distance'], 0.0, 0.2, 0.5, 0.0), col, hexc('#4a4744'))
        g.link(col2, b.inputs['Base Color'])
    g.link(h, bmp.inputs['Height'])
    g.link(bmp.outputs[0], b.inputs['Normal'])
    g.surface(b.outputs[0])
    return m


def build_space(root):
    c = new_coll('SET_space', root)
    random.seed(21)
    star_m = mat_emission('M_star', (1, 0.97, 0.9, 1), 8.0)
    star_b = mat_emission('M_star_b', hexc('#bcd4ff'), 8.0)
    stars = []
    L = 320
    for i in range(1500):
        y = random.uniform(-20, L)
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(2.6, 16)
        s = mesh_obj(f'star{i}', ico_mesh('star_me', 2, 1.0), c, star_m if random.random() < 0.7 else star_b,
                     loc=(math.cos(a) * r, y, math.sin(a) * r * 1.6))
        s['base_s'] = random.uniform(0.008, 0.03)
        s.scale = (s['base_s'],) * 3
        stars.append(s)
    merc = mesh_obj('mercury', uv_sphere_mesh('planet_me', 128, 64, 1.0), c,
                    planet_mat('M_mercury_p', '#6e6a66', '#a9a39c', scale=5, bump=0.6, crater=True), scale=1.0)
    venus = mesh_obj('venus', uv_sphere_mesh('planet_me', 128, 64, 1.0), c,
                     planet_mat('M_venus_p', '#c9a25a', '#f3dca6', '#e8c27a', scale=2.5, bump=0.1), scale=1.6)
    ven_atm = mesh_obj('venus_atm', uv_sphere_mesh('sun_mid', 96, 48, 1.0), c,
                       rim_glow_mat('M_venus_atm', hexc('#ffe2a0'), 2.5, 3.0))
    ven_atm.parent = venus
    ven_atm.scale = (1.04,) * 3
    sunl = new_light('space_sun', c, 'POINT', 1.0e5, hexc('#fff1dc'), (0, -60, 0), 2.0)
    sunl.data.use_soft_falloff = False
    sun_ball = mesh_obj('space_sunball', uv_sphere_mesh('sun_mid', 96, 48, 1.0), c, sun_layer_mat('M_sun_far', 4.0),
                        loc=(0, -60, 0), scale=9.0)
    sun_glow = mesh_obj('space_sunglow', uv_sphere_mesh('sun_mid', 96, 48, 1.0), c,
                        rim_glow_mat('M_space_sunglow', hexc('#ff9a3a'), 3.0, 1.2, 0.0), loc=(0, -60, 0), scale=13.0)
    ph = Photon(c, 0.06, name='ph_space')
    return dict(coll=c, stars=stars, merc=merc, venus=venus, photon=ph, world=star_world('W_space', density=0.86))


# ====================================================================== EARTH
def earth_mat():
    m = new_mat('M_earth')
    g = G(m)
    oc = g.coords('Object')
    nz = g.noise(oc, 1.6, 10, 0.62, dist=0.25)
    land = g.maprange(nz.outputs['Fac'], 0.52, 0.54)
    sep = g.n('ShaderNodeSeparateXYZ')
    g.link(oc, sep.inputs[0])
    lat = g.math('ABSOLUTE', sep.outputs['Z'])
    ocean = g.mixc(g.maprange(nz.outputs['Fac'], 0.35, 0.53), hexc('#05205a'), hexc('#1167a8'))
    det = g.noise(oc, 9.0, 6, 0.6)
    landc = g.ramp(det.outputs['Fac'], [(0.3, hexc('#2f6b2a')), (0.55, hexc('#7a8a3a')), (0.75, hexc('#a68352'))])
    desert = g.maprange(lat, 0.15, 0.4, 0.0, 1.0)
    landc = g.mixc(g.math('MULTIPLY', desert, g.maprange(det.outputs['Fac'], 0.5, 0.6)), landc, hexc('#c9a66b'))
    col = g.mixc(land, ocean, landc)
    ice = g.maprange(lat, 0.93, 0.95)
    col = g.mixc(ice, col, hexc('#f2f6fa'))
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    rough = g.mixc(land, (0.25, 0.25, 0.25, 1), (0.9, 0.9, 0.9, 1))
    g.link(rough, b.inputs['Roughness'])
    g.surface(b.outputs[0])
    return m


def cloud_mat():
    m = new_mat('M_clouds')
    g = G(m)
    oc = g.coords('Object')
    nz = g.noise(oc, 3.5, 10, 0.6, dist=0.6)
    a = g.maprange(nz.outputs['Fac'], 0.56, 0.72, 0.0, 0.75)
    b = g.n('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (1, 1, 1, 1)
    b.inputs['Roughness'].default_value = 0.9
    g.surface(g.mixs(a, g.n('ShaderNodeBsdfTransparent').outputs[0], b.outputs[0]))
    m.surface_render_method = 'BLENDED'
    return m


def build_earth(root):
    c = new_coll('SET_earth', root)
    earth = mesh_obj('earth', uv_sphere_mesh('earth_me', 256, 128, 1.0), c, earth_mat())
    clouds = mesh_obj('clouds', uv_sphere_mesh('earth_me', 256, 128, 1.0), c, cloud_mat(), scale=1.008)
    atm = mesh_obj('atmo', uv_sphere_mesh('sun_mid', 96, 48, 1.0), c, rim_glow_mat('M_atmo', ATMO, 2.2, 4.0, 0.0),
                   scale=1.035)
    sun = new_light('earth_sun', c, 'SUN', 4.5, hexc('#fff4e6'), (0, 0, 0), 0.01)
    moonl = mesh_obj('moon', uv_sphere_mesh('planet_me', 128, 64, 1.0), c,
                     planet_mat('M_moon', '#77736f', '#b3aea8', scale=5, bump=0.5, crater=True), loc=(3.2, 4.5, 1.4),
                     scale=0.27)
    ph = Photon(c, 0.012, name='ph_earth')
    return dict(coll=c, earth=earth, clouds=clouds, sun=sun, photon=ph, world=star_world('W_earth', density=0.88))


# ====================================================================== PERSON (sunset hill)
def build_person_set(root):
    c = new_coll('SET_person', root)
    grass = new_mat('M_grass')
    g = G(grass)
    nz = g.noise(g.coords('Object'), 2.0, 6, 0.6)
    col = g.mixc(nz.outputs['Fac'], hexc('#2b4a1a'), hexc('#6b7f2a'))
    bmp = g.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.6
    g.link(g.noise(g.coords('Object'), 80, 4, 0.7).outputs['Fac'], bmp.inputs['Height'])
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    g.link(bmp.outputs[0], b.inputs['Normal'])
    g.surface(b.outputs[0])
    hill = mesh_obj('hill', uv_sphere_mesh('hill_me', 128, 64, 1.0), c, grass, loc=(0, 0, -40), scale=(60, 60, 40.05))
    # distant hills silhouettes
    far = mat_principled('M_farhill', hexc('#3a2a4a'), 0.9)
    for i, (x, y, s) in enumerate(((120, 40, 30), (140, -35, 40), (160, -90, 35))):
        mesh_obj(f'farhill{i}', uv_sphere_mesh('hill_me', 128, 64, 1.0), c, far, loc=(x, y, -s * 0.8), scale=(s, s * 1.6, s))
    skin = skin_mat('M_skin_p', '#5a3a2a')
    cloth = mat_principled('M_hoodie', hexc('#141a26'), 0.7)
    hair = mat_principled('M_hair_p', hexc('#20140c'), 0.6)
    person = build_person(c, skin, cloth, hair, 'stand_up', base=(0, 0, 0.05), tag='viewer')
    sun_dir = Vector((1, 0.25, 0.16)).normalized()
    sunl = new_light('sunset_sun', c, 'SUN', 3.2, hexc('#ffb36b'), (0, 0, 10), 0.03)
    sunl.rotation_euler = (-sun_dir).to_track_quat('-Z', 'Y').to_euler()
    fill = new_light('sky_fill', c, 'SUN', 0.12, hexc('#7d8cff'), (0, 0, 10), 0.2)
    fill.rotation_euler = (math.radians(30), 0, math.radians(30))
    world = gradient_world('W_sunset', [(0.0, hexc('#ffb15a')), (0.12, hexc('#ff7a3d')), (0.35, hexc('#b8537a')),
                                        (1.0, hexc('#2a2a6a'))], 1.0, sun_dir=sun_dir, sun_col=hexc('#fff1c8'),
                           sun_size=0.0035, sun_str=18)
    ph = Photon(c, 0.02, name='ph_person')
    return dict(coll=c, person=person, photon=ph, world=world, sun_dir=sun_dir)


# ====================================================================== EYE (macro)
def eye_mat():
    m = new_mat('M_eyeball')
    g = G(m)
    oc = g.coords('Object')
    v = g.vmath('NORMALIZE', oc)
    sep = g.n('ShaderNodeSeparateXYZ')
    g.link(v, sep.inputs[0])
    # eye looks along -Y (towards camera at -Y)
    ang = g.math('ARCCOSINE', g.math('MULTIPLY', sep.outputs['Y'], -1.0))       # 0 at the pupil centre
    az = g.math('ARCTAN2', sep.outputs['Z'], sep.outputs['X'])
    pol = g.n('ShaderNodeCombineXYZ')
    g.link(g.math('MULTIPLY', az, 6.0), pol.inputs['X'])
    g.link(g.math('MULTIPLY', ang, 2.0), pol.inputs['Y'])
    fib = g.noise(pol.outputs['Vector'], 6.0, 8, 0.7, dist=0.2)
    fib2 = g.n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    g.link(pol.outputs['Vector'], fib2.inputs['Vector'])
    fib2.inputs['Scale'].default_value = 3.0
    fib2.inputs['Distortion'].default_value = 6.0
    fib2.inputs['Detail'].default_value = 6.0
    fibers = g.math('MULTIPLY', g.math('ADD', fib.outputs['Fac'], fib2.outputs['Factor']), 0.5)
    iris_r = 0.50          # radians: iris edge
    pupil = n_pupil = g.n('ShaderNodeValue')
    n_pupil.outputs[0].default_value = 0.17
    t_in = g.math('DIVIDE', ang, iris_r)
    iris_col = g.ramp(fibers, [(0.15, hexc('#2a1606')), (0.45, hexc('#6b3a12')), (0.7, hexc('#b8782c')),
                               (0.9, hexc('#d9a65a'))])
    # green-ish ring around pupil (collarette)
    collar = g.maprange(t_in, 0.35, 0.55, 1.0, 0.0)
    iris_col = g.mixc(g.math('MULTIPLY', collar, 0.55), iris_col, hexc('#c48a3a'))
    limbal = g.maprange(t_in, 0.82, 1.0, 0.0, 1.0)
    iris_col = g.mixc(g.math('MULTIPLY', limbal, 0.85), iris_col, hexc('#120a04'))
    sclera_n = g.noise(oc, 3.0, 4, 0.5)
    veins = g.noise(oc, 14.0, 8, 0.7, dist=1.2)
    vein = g.math('MULTIPLY', g.maprange(veins.outputs['Fac'], 0.62, 0.7, 0.0, 1.0), g.maprange(ang, 0.9, 1.8, 0.0, 0.6))
    sclera = g.mixc(vein, g.mixc(sclera_n.outputs['Fac'], hexc('#f1e9e2'), hexc('#e8d6cc')), hexc('#b0322a'))
    is_iris = g.maprange(ang, iris_r - 0.015, iris_r + 0.02, 1.0, 0.0)
    is_pupil = g.math('LESS_THAN', ang, pupil.outputs[0])
    col = g.mixc(is_iris, sclera, iris_col)
    col = g.mixc(is_pupil, col, (0.0, 0.0, 0.0, 1))
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.35
    b.inputs['Subsurface Weight'].default_value = 0.1
    bmp = g.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.4
    g.link(g.math('MULTIPLY', fibers, is_iris), bmp.inputs['Height'])
    g.link(bmp.outputs[0], b.inputs['Normal'])
    g.surface(b.outputs[0])
    return m, n_pupil


def cornea_mat():
    m = new_mat('M_cornea')
    g = G(m)
    gl = g.n('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.02
    tr = g.n('ShaderNodeBsdfTransparent')
    fr = g.math('ADD', g.math('MULTIPLY', g.fresnel(0.15), 1.0), 0.04)
    g.surface(g.mixs(g.math('MINIMUM', fr, 1.0), tr.outputs[0], gl.outputs[0]))
    m.surface_render_method = 'BLENDED'
    return m


def build_eye(root):
    c = new_coll('SET_eye', root)
    em, pupil = eye_mat()
    ball = mesh_obj('eyeball', uv_sphere_mesh('eye_me', 256, 128, 1.0), c, em)
    cornea = mesh_obj('cornea', uv_sphere_mesh('eye_me', 256, 128, 1.0), c, cornea_mat(), loc=(0, -0.38, 0),
                      scale=0.68)
    # skin shell with almond opening
    skin = skin_mat('M_skin_eye', '#c98a64')
    lid = mesh_obj('lids', uv_sphere_mesh('eye_me', 256, 128, 1.0), c, skin, scale=1.06)
    cut = mesh_obj('lid_cut', uv_sphere_mesh('cut_me', 64, 32, 1.0), c, None, loc=(0, -1.0, 0.05), scale=(1.05, 0.9, 0.5))
    cut.hide_render = True
    cut.hide_viewport = True
    bo = lid.modifiers.new('open', 'BOOLEAN')
    bo.operation = 'DIFFERENCE'
    bo.object = cut
    bo.solver = 'EXACT'
    add_mod(lid, 'SOLIDIFY', thickness=0.08, offset=1.0)
    # surrounding face skin: big squashed sphere behind
    face = mesh_obj('face', uv_sphere_mesh('eye_me', 256, 128, 1.0), c, skin, loc=(0, 1.2, 0), scale=(4.0, 1.6, 3.2))
    bo2 = face.modifiers.new('hole', 'BOOLEAN')
    bo2.operation = 'DIFFERENCE'
    bo2.object = cut
    bo2.solver = 'EXACT'
    # brow ridge fold
    # eyelashes (upper + lower)
    lash_m = mat_principled('M_lash', hexc('#0e0906'), 0.5)
    rnd = random.Random(4)
    for upper, cnt, ln in ((True, 60, 0.30), (False, 34, 0.13)):
        for i in range(cnt):
            t = (i / (cnt - 1)) * 2 - 1
            x = t * 0.98
            zc = 0.05 + (0.47 if upper else -0.47) * math.sqrt(max(0, 1 - t * t)) * 1.0
            p0 = Vector((x, -math.sqrt(max(0.01, 1.08 ** 2 - x * x - zc * zc)) - 0.05, zc))
            d = Vector((x * 0.3, -0.9, 0.9 if upper else -0.6)).normalized()
            d += Vector((rnd.gauss(0, 0.08), rnd.gauss(0, 0.08), rnd.gauss(0, 0.08)))
            L = ln * (0.6 + 0.4 * (1 - abs(t))) * rnd.uniform(0.8, 1.1)
            cu = bpy.data.curves.new(f'lash{i}', 'CURVE')
            cu.dimensions = '3D'
            cu.bevel_depth = 0.0045
            sp = cu.splines.new('BEZIER')
            sp.bezier_points.add(1)
            a, b2 = sp.bezier_points
            a.co = p0
            b2.co = p0 + d * L + Vector((0, 0, 0.12 * L if upper else -0.08 * L))
            a.handle_left_type = a.handle_right_type = 'AUTO'
            b2.handle_left_type = b2.handle_right_type = 'AUTO'
            a.radius, b2.radius = 1.0, 0.2
            ob = bpy.data.objects.new(f'lash{i}', cu)
            ob.data.materials.append(lash_m)
            c.objects.link(ob)
    key = new_light('eye_key', c, 'AREA', 220, hexc('#ffd2a0'), (1.6, -3.0, 2.2), 1.5, target=(0, 0, 0))
    rim = new_light('eye_rim', c, 'AREA', 140, hexc('#9ec4ff'), (-2.5, -1.2, -1.2), 2.0, target=(0, 0, 0))
    world = gradient_world('W_eye', [(0.0, hexc('#3a1f18')), (0.4, hexc('#ff9a5a')), (1.0, hexc('#5a6db0'))], 0.6,
                           sun_dir=(0.35, -1.0, 0.45), sun_col=hexc('#fff1d0'), sun_size=0.02, sun_str=40)
    ph = Photon(c, 0.03, name='ph_eye')
    flash = mesh_obj('pupil_flash', uv_sphere_mesh('sun_mid', 96, 48, 1.0), c,
                     rim_glow_mat('M_pupil_flash', PHOTON_GLOW, 0.0, 1.0, 0.0), loc=(0, -0.98, 0.0), scale=0.0)
    return dict(coll=c, pupil=pupil, photon=ph, world=world, ball=ball, flash=flash)
