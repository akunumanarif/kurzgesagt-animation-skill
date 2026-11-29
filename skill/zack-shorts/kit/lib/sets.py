"""Scene sets (environments). Each build_* returns a dict with the set's collection and key objects."""
import bpy, math, random, bmesh
from mathutils import Vector, Matrix, noise as mnoise
from bu import *
from timeline import N, T, FPS

PHOTON_CORE = hexc('#FFFFFF')
PHOTON_GLOW = hexc('#FFE9A8')
SUN_A, SUN_B, SUN_C = hexc('#FFF4D6'), hexc('#FFB347'), hexc('#FF6A00')
SPACE = hexc('#05060A')
ATMO = hexc('#4FA8FF')

_shared = {}


# ====================================================================== photon
def photon_materials():
    if 'ph' in _shared:
        return _shared['ph'], _shared['ph_trail']
    m = new_mat('M_photon')
    t = NT(m)
    # white-hot centre, warm edge (fresnel) -> reads as a glowing orb from any angle
    lw = t.n('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    mix = t.n('ShaderNodeMix', data_type='RGBA')
    mix.inputs['A'].default_value = PHOTON_CORE
    mix.inputs['B'].default_value = PHOTON_GLOW
    t.l(lw.outputs['Facing'], mix.inputs['Factor'])
    em = t.n('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 40.0
    t.l(mix.outputs['Result'], em.inputs['Color'])
    t.l(em.outputs[0], t.out.inputs['Surface'])
    m['em'] = em.name
    mt = mat_emission('M_photon_trail', PHOTON_GLOW, 12.0)
    _shared['ph'], _shared['ph_trail'] = m, mt
    return m, mt


def photon_strength_socket():
    m, _ = photon_materials()
    return m.node_tree.nodes[m['em']].inputs['Strength']


class Photon:
    TRAIL_PTS = 14

    def __init__(self, coll, radius, trail_width=None, name='photon'):
        m, mt = photon_materials()
        self.r = radius
        self.ob = mesh_obj(name, uv_sphere_mesh('photon_mesh', 32, 16, 1.0), coll, m, scale=radius)
        cu = bpy.data.curves.new(name + '_trail', 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = (trail_width or radius * 0.55)
        cu.bevel_resolution = 3
        cu.use_fill_caps = True
        sp = cu.splines.new('POLY')
        sp.points.add(self.TRAIL_PTS - 1)
        self.trail = bpy.data.objects.new(name + '_trail', cu)
        self.trail.data.materials.append(mt)
        coll.objects.link(self.trail)
        self.sp = sp

    def bake(self, f0, f1, pos, size=lambda f: 1.0, trail_len=1.0, trail_step=1.0, margin=1):
        """pos(f)->Vector in world space for global (float) frame f."""
        for f in range(f0, f1 + margin):
            p = Vector(pos(f))
            s = size(f)
            self.ob.location = p
            self.ob.scale = (self.r * max(s, 1e-4),) * 3
            self.ob.keyframe_insert('location', frame=f)
            self.ob.keyframe_insert('scale', frame=f)
            n = self.TRAIL_PTS
            for i, pt in enumerate(self.sp.points):
                k = i / (n - 1)
                q = Vector(pos(f - k * trail_step * (n - 1) / n * 6))
                pt.co = (q.x, q.y, q.z, 1.0)
                pt.radius = max(0.0, (1 - k) ** 1.4) * trail_len * min(1, s)
                pt.keyframe_insert('co', frame=f)
                pt.keyframe_insert('radius', frame=f)


def photon_halo_mat():
    if 'halo' in _shared:
        return _shared['halo']
    m = new_mat('M_photon_halo')
    t = NT(m)
    lw = t.n('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    pw = t.n('ShaderNodeMath', operation='POWER')
    pw.inputs[1].default_value = 3.0
    inv = t.n('ShaderNodeMath', operation='SUBTRACT')
    inv.inputs[0].default_value = 1.0
    t.l(lw.outputs['Facing'], inv.inputs[1])
    t.l(inv.outputs[0], pw.inputs[0])
    em = t.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = PHOTON_GLOW
    mul = t.n('ShaderNodeMath', operation='MULTIPLY')
    mul.inputs[1].default_value = 6.0
    t.l(pw.outputs[0], mul.inputs[0])
    t.l(mul.outputs[0], em.inputs['Strength'])
    tr = t.n('ShaderNodeBsdfTransparent')
    add = t.n('ShaderNodeAddShader')
    t.l(em.outputs[0], add.inputs[0])
    t.l(tr.outputs[0], add.inputs[1])
    t.l(add.outputs[0], t.out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m.use_transparency_overlap = False
    _shared['halo'] = m
    return m


# ====================================================================== plasma material (seamless loop)
def plasma_mat(name, scale=1.2, strength=2.0, dark=None, speed=0.25, coords='Object', distortion=1.5,
               ramp=None):
    m = new_mat(name)
    t = NT(m)
    tc = t.n('ShaderNodeTexCoord')
    nA = t.n('ShaderNodeTexNoise', noise_dimensions='4D')
    nB = t.n('ShaderNodeTexNoise', noise_dimensions='4D')
    for nd in (nA, nB):
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = 6.0
        nd.inputs['Roughness'].default_value = 0.62
        nd.inputs['Distortion'].default_value = distortion
        t.l(tc.outputs[coords], nd.inputs['Vector'])
    # loop: mix N(w=t) and N(w=t-T) by t/T  -> identical at frame 0 and frame N
    for nd, w0 in ((nA, 0.0), (nB, -T * speed)):
        nd.inputs['W'].default_value = w0
        nd.inputs['W'].keyframe_insert('default_value', frame=0)
        nd.inputs['W'].default_value = w0 + T * speed
        nd.inputs['W'].keyframe_insert('default_value', frame=N)
    mx = t.n('ShaderNodeMix', data_type='FLOAT')
    mx.inputs['Factor'].default_value = 0.0
    mx.inputs['Factor'].keyframe_insert('default_value', frame=0)
    mx.inputs['Factor'].default_value = 1.0
    mx.inputs['Factor'].keyframe_insert('default_value', frame=N)
    t.l(nA.outputs['Fac'], mx.inputs['A'])
    t.l(nB.outputs['Fac'], mx.inputs['B'])
    # restore contrast lost by averaging
    mr = t.n('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.22
    mr.inputs['From Max'].default_value = 0.78
    t.l(mx.outputs['Result'], mr.inputs['Value'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, ramp or [(0.0, hexc('#120100')), (0.35, hexc('#6a0f00')), (0.58, hexc('#e04800')), (0.78, SUN_C),
                          (0.92, SUN_B), (1.0, SUN_A)])
    t.l(mr.outputs['Result'], cr.inputs['Fac'])
    em = t.n('ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    t.l(cr.outputs['Color'], em.inputs['Color'])
    t.l(em.outputs[0], t.out.inputs['Surface'])
    m['em'] = em.name
    return m


# ====================================================================== CORE (inside the Sun)
def build_core(root):
    c = new_coll('SET_core', root)
    random.seed(7)
    # big inverted plasma sphere around everything
    me = uv_sphere_mesh('core_dome', 96, 48, 1.0)
    dome = mesh_obj('core_dome', me, c, plasma_mat('M_core_dome', scale=2.2, strength=0.75, speed=0.18), scale=40)
    # plasma "clouds": large soft emissive blobs at mid distance for depth
    blob_mat = plasma_mat('M_core_blob', scale=3.0, strength=1.1, speed=0.35, distortion=2.5,
                          ramp=[(0.0, hexc('#200300')), (0.4, hexc('#a02800')), (0.7, SUN_C), (1.0, SUN_B)])
    blobs = []
    for i in range(26):
        d = random.uniform(5, 16)
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized() * d
        b = mesh_obj(f'core_blob{i}', ico_mesh('blob_ico', 3, 1.0), c, blob_mat, loc=v,
                     scale=random.uniform(1.5, 4.0))
        blobs.append(b)
    # motes: small bright specks near the camera path -> parallax + bokeh
    mote_mats = [mat_emission(f'M_mote{k}', col, s) for k, (col, s) in
                 enumerate([(SUN_B, 1.6), (hexc('#FFC46B'), 2.2), (SUN_C, 1.8), (hexc('#FFD27A'), 2.0)])]
    motes = []
    for i in range(420):
        v = Vector((random.uniform(-6, 6), random.uniform(-6, 6), random.uniform(-6, 6)))
        if v.length < 0.35:
            continue
        mo = mesh_obj(f'mote{i}', ico_mesh('mote_ico', 1, 1.0), c, random.choice(mote_mats), loc=v,
                      scale=random.uniform(0.008, 0.03))
        mo['seed'] = random.random() * 100
        motes.append(mo)
    ph = Photon(c, 0.06, name='ph_core')
    return dict(coll=c, dome=dome, photon=ph, motes=motes, blobs=blobs)


def bake_motes(motes, f0, f1, drift=Vector((0, 0, 0.15)), swirl=0.12):
    """slow periodic drift (period = loop length) so the core loops seamlessly"""
    for mo in motes:
        if 'base' not in mo:
            mo['base'] = list(mo.location)
        base = Vector(mo['base'])
        sd = mo['seed']
        for f in (f0 - 1, (f0 + f1) // 2, f1):
            ph = 2 * math.pi * f / N
            off = Vector((math.sin(ph + sd) * swirl, math.cos(ph * 1 + sd * 1.3) * swirl,
                          math.sin(ph + sd * 0.7) * swirl))
            mo.location = base + off
            mo.keyframe_insert('location', frame=f)
        mo.location = base
