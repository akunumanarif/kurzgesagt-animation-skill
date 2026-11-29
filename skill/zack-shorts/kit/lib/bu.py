"""Blender utilities: materials, per-frame baking, easing, compositor, render settings."""
import bpy, math, random
from mathutils import Vector, Euler, Quaternion, Matrix

FPS = 30
W, H = 1080, 1920


def hexc(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_io(t, p=3):
    t = clamp(t)
    return 4 * t ** 3 if t < .5 and p == 3 else (1 - (-2 * t + 2) ** 3 / 2 if p == 3 else smooth(t))


def ease_in(t, p=3):
    return clamp(t) ** p


def ease_out(t, p=3):
    return 1 - (1 - clamp(t)) ** p


def ease_out_back(t, s=1.4):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def ease_out_expo(t):
    t = clamp(t)
    return 1 if t >= 1 else 1 - 2 ** (-10 * t)


def ramp(t, t0, t1):
    if t1 == t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))


def bezier3(p0, p1, p2, p3, t):
    p0, p1, p2, p3 = map(Vector, (p0, p1, p2, p3))
    u = 1 - t
    return u ** 3 * p0 + 3 * u * u * t * p1 + 3 * u * t * t * p2 + t ** 3 * p3


def shake(t, amp, freq=18.0, seed=0):
    """smooth pseudo-random 3D shake, deterministic in t"""
    out = []
    for k in range(3):
        v = 0
        for j, (f, w) in enumerate(((1, 1), (2.3, .5), (4.7, .25))):
            ph = (seed * 13.37 + k * 7.1 + j * 3.3)
            v += w * math.sin(t * freq * f + ph)
        out.append(v * amp / 1.75)
    return Vector(out)


# ---------------------------------------------------------------- keys
def key_loc(ob, f, loc):
    ob.location = loc
    ob.keyframe_insert('location', frame=f)


def key_rot(ob, f, rot):
    ob.rotation_euler = rot
    ob.keyframe_insert('rotation_euler', frame=f)


def key_scale(ob, f, s):
    ob.scale = (s, s, s) if isinstance(s, (int, float)) else s
    ob.keyframe_insert('scale', frame=f)


def key_prop(owner, path, f, val):
    if '.' in path or '[' in path:
        exec(f"owner.{path} = val")
    else:
        setattr(owner, path, val)
    owner.keyframe_insert(path, frame=f)


def key_socket(sock, f, val):
    sock.default_value = val
    sock.keyframe_insert('default_value', frame=f)


def look_at(cam, target, roll=0.0):
    d = Vector(target) - cam.location
    q = d.to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    cam.rotation_mode = 'XYZ'
    cam.rotation_euler = q.to_euler('XYZ', cam.rotation_euler)


def key_cam(cam, f, loc, target, roll=0.0, focus=None):
    cam.location = Vector(loc)
    look_at(cam, target, roll)
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_euler', frame=f)
    if focus is not None:
        cam.data.dof.focus_distance = focus
        cam.data.dof.keyframe_insert('focus_distance', frame=f)


def linearize_all():
    """make every keyframe linear (we bake per frame)"""
    for act in bpy.data.actions:
        for fc in iter_fcurves(act):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


def iter_fcurves(act):
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        yield fc
    except AttributeError:
        for fc in act.fcurves:
            yield fc


# ---------------------------------------------------------------- objects
def link(ob, coll):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)
    return ob


def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    if parent is not None:
        parent.children.link(c)
    return c


def mesh_obj(name, mesh, coll, mat=None, loc=(0, 0, 0), scale=1.0, smooth_shade=True):
    ob = bpy.data.objects.new(name, mesh)
    coll.objects.link(ob)
    ob.location = loc
    ob.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    if mat:
        if len(ob.data.materials) == 0:
            ob.data.materials.append(None)
        ob.material_slots[0].link = 'OBJECT'
        ob.material_slots[0].material = mat
    if smooth_shade and hasattr(mesh, 'polygons'):
        for p in mesh.polygons:
            p.use_smooth = True
    return ob


_mesh_cache = {}


def uv_sphere_mesh(name='sph', seg=48, ring=24, r=1.0):
    import bmesh
    key = (name, seg, ring, r)
    if key in _mesh_cache:
        return _mesh_cache[key]
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r, calc_uvs=True)
    bm.to_mesh(me)
    bm.free()
    _mesh_cache[key] = me
    return me


def ico_mesh(name='ico', sub=3, r=1.0):
    import bmesh
    key = (name, sub, r)
    if key in _mesh_cache:
        return _mesh_cache[key]
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bm.to_mesh(me)
    bm.free()
    _mesh_cache[key] = me
    return me


def cyl_mesh(name, r=1.0, depth=2.0, seg=32, r2=None):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    bm.to_mesh(me)
    bm.free()
    return me


def cube_mesh(name, size=1.0):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=size)
    bm.to_mesh(me)
    bm.free()
    return me


def plane_mesh(name, size=1.0, sub=0):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    bmesh.ops.create_grid(bm, x_segments=max(1, sub), y_segments=max(1, sub), size=size / 2, calc_uvs=True)
    bm.to_mesh(me)
    bm.free()
    return me


def add_mod(ob, kind, **kw):
    m = ob.modifiers.new(kind.lower(), kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


# ---------------------------------------------------------------- materials
class NT:
    """tiny node-tree builder"""

    def __init__(self, mat):
        self.mat = mat
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.out = self.n('ShaderNodeOutputMaterial')
        self.x = 0

    def n(self, t, **kw):
        nd = self.nt.nodes.new(t)
        for k, v in kw.items():
            if k in nd.inputs.keys() and not hasattr(nd, k):
                nd.inputs[k].default_value = v
            else:
                try:
                    setattr(nd, k, v)
                except Exception:
                    nd.inputs[k].default_value = v
        return nd

    def l(self, a, b):
        self.nt.links.new(a, b)
        return b


def new_mat(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    return m


def mat_emission(name, color, strength=1.0):
    m = new_mat(name)
    t = NT(m)
    e = t.n('ShaderNodeEmission')
    e.inputs['Color'].default_value = color
    e.inputs['Strength'].default_value = strength
    t.l(e.outputs[0], t.out.inputs['Surface'])
    return m


def mat_principled(name, color, rough=0.5, metal=0.0, emit=None, emit_str=0.0, spec=0.5, coat=0.0, alpha=1.0,
                   transmission=0.0, ior=1.45):
    m = new_mat(name)
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = color
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['IOR'].default_value = ior
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = spec
    if coat:
        b.inputs['Coat Weight'].default_value = coat
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    if emit is not None:
        b.inputs['Emission Color'].default_value = emit
        b.inputs['Emission Strength'].default_value = emit_str
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    t.l(b.outputs[0], t.out.inputs['Surface'])
    m['bsdf'] = b.name
    return m


def ramp_set(cr, stops):
    """stops: list of (pos, rgba)"""
    els = cr.color_ramp.elements
    while len(els) > 2:
        els.remove(els[-1])
    els[0].position, els[0].color = stops[0]
    els[1].position, els[1].color = stops[-1]
    for p, c in stops[1:-1]:
        e = els.new(p)
        e.color = c


# ---------------------------------------------------------------- world / render
def setup_scene(sc, engine_samples=24, motion_blur=True, mb_shutter=0.5):
    r = sc.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    r.fps = FPS
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.film_transparent = False
    r.use_motion_blur = motion_blur
    r.motion_blur_shutter = mb_shutter
    e = sc.eevee
    e.taa_render_samples = engine_samples
    e.use_shadows = True
    try:
        e.use_raytracing = False
        e.use_fast_gi = False
    except Exception:
        pass
    e.motion_blur_steps = 1
    vs = sc.view_settings
    vs.view_transform = 'AgX'
    try:
        vs.look = 'AgX - Punchy'
    except TypeError:
        try:
            vs.look = 'Punchy'
        except Exception:
            pass
    vs.exposure = 0.0
    sc.sequencer_colorspace_settings.name = 'sRGB' if False else sc.sequencer_colorspace_settings.name


def world_color(name, color, strength=1.0):
    w = bpy.data.worlds.new(name)
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = color
    bg.inputs['Strength'].default_value = strength
    out = nt.nodes.get('World Output') or nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


def compositor(sc, bloom=0.6, threshold=1.0, size=7, streaks=False, vignette=0.25, grain=0.0, lens=0.0):
    ng = bpy.data.node_groups.new(sc.name + '_comp', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers')
    rl.scene = sc
    out = ng.nodes.new('NodeGroupOutput')
    g = ng.nodes.new('CompositorNodeGlare')
    g.inputs['Type'].default_value = 'Bloom'
    g.inputs['Quality'].default_value = 'High'
    g.inputs['Threshold'].default_value = threshold
    g.inputs['Strength'].default_value = bloom
    try:
        g.inputs['Size'].default_value = size / 9.0
    except Exception:
        pass
    ng.links.new(rl.outputs['Image'], g.inputs['Image'])
    last = g.outputs['Image']
    if streaks:
        g2 = ng.nodes.new('CompositorNodeGlare')
        g2.inputs['Type'].default_value = 'Streaks'
        g2.inputs['Threshold'].default_value = threshold * 6
        g2.inputs['Strength'].default_value = 0.25
        g2.inputs['Streaks'].default_value = 4
        g2.inputs['Streaks Angle'].default_value = math.radians(45)
        ng.links.new(last, g2.inputs['Image'])
        last = g2.outputs['Image']
    if lens:
        ld = ng.nodes.new('CompositorNodeLensdist')
        ld.inputs['Dispersion'].default_value = lens
        ng.links.new(last, ld.inputs['Image'])
        last = ld.outputs['Image']
    ng.links.new(last, out.inputs[0])
    sc.compositing_node_group = ng
    try:
        sc.render.use_compositing = True
    except Exception:
        pass
    return ng


def new_camera(name, coll, lens=35, fstop=2.8, dof=True, clip=(0.01, 1000)):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.sensor_fit = 'VERTICAL' if False else 'AUTO'
    cd.clip_start, cd.clip_end = clip
    cd.dof.use_dof = dof
    cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cd)
    coll.objects.link(cam)
    return cam


def new_light(name, coll, kind='AREA', energy=100, color=(1, 1, 1, 1), loc=(0, 0, 0), size=1.0, target=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color[:3]
    if kind == 'AREA':
        ld.size = size
    elif kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = size
    elif kind == 'SUN':
        ld.angle = size
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    if target is not None:
        look_at(ob, target)
    return ob
