"""Sets for 'Jangan Nahan Bersin'."""
import bpy, math, random, bmesh
from mathutils import Vector, Matrix, Euler
from bu import *
import sets2
from sets2 import G, rim_glow_mat, Sparks, gradient_world, star_world
from timeline import N, T, FPS, ROOT

FONT = str(ROOT.parent / 'assets' / 'fonts' / 'Montserrat.ttf')


def studio_world(name, top='#2f7f9c', mid='#5db3c9', bottom='#2a6e88', strength=1.0):
    return gradient_world(name, [(0.0, hexc(bottom)), (0.45, hexc(mid)), (1.0, hexc(top))], strength)


def studio_lights(coll, center, key=70, rim=90, fill=18, tag='st'):
    c = Vector(center)
    k = new_light(tag + '_key', coll, 'AREA', key, hexc('#fff1e0'), c + Vector((0.8, -0.9, 0.55)), 0.9, target=c)
    r = new_light(tag + '_rim', coll, 'AREA', rim, hexc('#d8f2ff'), c + Vector((-0.7, 0.7, 0.45)), 0.6, target=c)
    f = new_light(tag + '_fill', coll, 'AREA', fill, hexc('#cfe8ff'), c + Vector((-0.9, -0.7, -0.1)), 1.2, target=c)
    return k, r, f


# ---------------------------------------------------------------- particles helper
class Motes:
    """n small emissive spheres whose position is a python function of (i, t)"""

    def __init__(self, coll, n, name, color, strength, size):
        self.mat = mat_emission('M_' + name, hexc(color), strength)
        me = ico_mesh(name + '_me', 2, 1.0)
        self.obs = [mesh_obj(f'{name}{i}', me, coll, self.mat, scale=0.0) for i in range(n)]
        self.size = size
        for o in self.obs:
            o.keyframe_insert('scale', frame=0)

    def bake(self, f0, f1, fn):
        """fn(i, f) -> (pos, scale_factor)"""
        for f in range(f0 - 1, f1 + 1):
            for i, o in enumerate(self.obs):
                p, s = fn(i, f)
                o.location = p
                o.scale = (self.size * s,) * 3
                o.keyframe_insert('location', frame=f)
                o.keyframe_insert('scale', frame=f)
        for o in self.obs:
            o.scale = (0, 0, 0)
            o.keyframe_insert('scale', frame=f0 - 2)
            o.keyframe_insert('scale', frame=f1 + 1)


def tube_curve(name, coll, pts, depth, mat, res=4):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = depth
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    coll.objects.link(ob)
    return ob


def text_obj(name, coll, body, size, mat, loc, rot=(0, 0, 0), weight='Bold', align='LEFT', extrude=0.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    try:
        f = bpy.data.fonts.load(FONT, check_existing=True)
        cu.font = f
    except Exception:
        pass
    cu.size = size
    cu.align_x = align
    cu.extrude = extrude
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


# ---------------------------------------------------------------- X-RAY organs for the main character
def organ_mat(name, col, emit, es=0.6):
    m = new_mat(name)
    g = G(m)
    f = g.math('SUBTRACT', 1.0, g.facing(0.4))
    rim = g.math('POWER', f, 1.6)
    em = g.emission(hexc(emit), g.math('ADD', g.math('MULTIPLY', rim, es * 3), es * 0.4))
    b = g.principled(hexc(col), 0.35)
    g.surface(g.adds(b, em))
    return m


def build_main_organs(coll, h):
    """lungs + trachea + nasal cavity glow for the main human h (uses rig landmarks)"""
    lm = h.lm
    chest = lm['spine01'] + Vector((0, 0.0, -0.06))
    lung_m = organ_mat('M_lung', '#d8606a', '#ff8a96', 0.55)
    lungs = []
    for s in (1, -1):
        mb = bpy.data.metaballs.new(f'lung{s}')
        mb.resolution = 0.02
        mb.render_resolution = 0.008
        ob = bpy.data.objects.new(f'lung{s}', mb)
        coll.objects.link(ob)
        mb.materials.append(lung_m)
        base = chest + Vector((0.075 * s, 0.01, 0.0))
        for k, (dz, r, sx) in enumerate(((0.06, 0.07, 0.9), (0.0, 0.085, 1.0), (-0.07, 0.085, 1.1))):
            e = mb.elements.new(type='ELLIPSOID')
            e.co = base + Vector((0.01 * s * k, 0, dz))
            e.radius = r
            e.size_x, e.size_y, e.size_z = sx * 0.8, 0.9, 1.25
        lungs.append(ob)
    neck = lm['neck01']
    mouth = h.eyes + Vector((0, -0.08, -0.085))
    nose = h.eyes + Vector((0, -0.09, -0.035))
    tr_m = organ_mat('M_trachea', '#e88f9a', '#ffb0b8', 0.7)
    trachea_pts = [chest + Vector((0, 0.0, 0.05)), chest + Vector((0, -0.01, 0.12)), neck + Vector((0, -0.03, 0.0)),
                   h.lm['neck03'] + Vector((0, -0.04, 0.02)), h.eyes + Vector((0, -0.03, -0.09)), mouth + Vector((0, 0.03, 0))]
    trachea = tube_curve('trachea', coll, trachea_pts, 0.008, tr_m)
    # bronchi
    for s in (1, -1):
        tube_curve(f'bronchus{s}', coll, [chest + Vector((0, 0, 0.05)), chest + Vector((0.05 * s, 0.0, 0.0)),
                                          chest + Vector((0.08 * s, 0.01, -0.06))], 0.008, tr_m)
    # nasal cavity / sinus glow (inside the head)
    cav_m = rim_glow_mat('M_cavity', hexc('#ffb36b'), 2.0, 1.5, 0.15)
    cavity = mesh_obj('cavity', uv_sphere_mesh('cav_me', 48, 24, 1.0), coll, cav_m,
                      loc=h.eyes + Vector((0, 0.035, -0.045)), scale=(0.025, 0.04, 0.03))
    return dict(lungs=lungs, trachea=trachea, trachea_pts=trachea_pts, mouth=mouth, nose=nose, cavity=cavity,
                chest=chest)


def path_points(pts, k):
    """polyline interpolation along pts by fraction k (by length)"""
    pts = [Vector(p) for p in pts]
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)
    s = max(0.0, min(1.0, k)) * L[-1]
    for i in range(len(pts) - 1):
        if s <= L[i + 1]:
            u = (s - L[i]) / max(1e-9, L[i + 1] - L[i])
            return pts[i].lerp(pts[i + 1], u)
    return pts[-1]


def build_paths(coll, h):
    """three escape routes from the nasal cavity: ear (eustachian), eye, throat"""
    c = h.eyes + Vector((0, 0.035, -0.045))
    ear = h.eyes + Vector((-0.072, 0.085, -0.03))
    eye = h.eyes + Vector((-0.032, -0.03, 0.0))
    throat = h.lm['neck01'] + Vector((0, -0.035, 0.0))
    routes = dict(
        ear=[c, c + Vector((-0.02, 0.04, -0.01)), ear + Vector((0.03, -0.01, -0.005)), ear],
        eye=[c, c + Vector((-0.012, -0.01, 0.03)), eye],
        throat=[c, c + Vector((0, 0.03, -0.05)), h.lm['neck03'] + Vector((0, -0.03, 0)), throat],
    )
    m = new_mat('M_route')
    g = G(m)
    g.surface(g.emission(hexc('#ff3b30'), 6.0))
    curves, heads = {}, {}
    cone = cyl_mesh('arrow_me', 1.0, 2.0, 24, r2=0.0)
    for k, pts in routes.items():
        ob = tube_curve('route_' + k, coll, pts, 0.0045, m, res=3)
        ob.data.bevel_factor_mapping_end = 'SPLINE'
        ob.data.bevel_factor_end = 0.0
        curves[k] = ob
        hd = mesh_obj('arrow_' + k, cone, coll, m, scale=0.0)
        hd.rotation_mode = 'QUATERNION'
        heads[k] = hd
    return dict(routes=routes, curves=curves, heads=heads, ear=ear, eye=eye, throat=throat, center=c)


# ---------------------------------------------------------------- EAR CANAL + EARDRUM
def build_ear(root, origin=(-30, 0, 0)):
    c = new_coll('SET_ear', root)
    O = Vector(origin)
    flesh = new_mat('M_canal')
    g = G(flesh)
    oc = g.coords('Object')
    nz = g.noise(oc, 3.0, 6, 0.6, dist=0.5)
    col = g.mixc(nz.outputs['Fac'], hexc('#b8505a'), hexc('#f0a08e'))
    bmp = g.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.35
    g.link(g.noise(oc, 14, 6, 0.6).outputs['Fac'], bmp.inputs['Height'])
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.28
    b.inputs['Subsurface Weight'].default_value = 0.4
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.3, 0.2)
    b.inputs['Subsurface Scale'].default_value = 0.05
    g.link(bmp.outputs[0], b.inputs['Normal'])
    g.surface(b.outputs[0])
    tube = mesh_obj('canal', uv_sphere_mesh('canal_me', 128, 96, 1.0), c, flesh, loc=O + Vector((0, 1.6, 0)),
                    scale=(0.46, 2.0, 0.46))
    tex = bpy.data.textures.new('canal_tex', 'CLOUDS')
    tex.noise_scale = 0.35
    add_mod(tube, 'DISPLACE', texture=tex, strength=0.06)
    # eardrum: 4 petals (so it can tear open), pearly translucent
    drum_m = new_mat('M_drum')
    g = G(drum_m)
    oc = g.coords('Object')
    sep = g.n('ShaderNodeSeparateXYZ')
    g.link(oc, sep.inputs[0])
    ang = g.math('ARCTAN2', sep.outputs['Z'], sep.outputs['X'])
    pol = g.n('ShaderNodeCombineXYZ')
    g.link(g.math('MULTIPLY', ang, 5.0), pol.inputs['X'])
    g.link(g.math('MULTIPLY', g.vmath('LENGTH', oc), 8.0), pol.inputs['Y'])
    vein = g.noise(pol.outputs['Vector'], 4.0, 6, 0.7, dist=0.8)
    vmask = g.maprange(vein.outputs['Fac'], 0.6, 0.66, 0.0, 1.0)
    base = g.mixc(g.maprange(g.vmath('LENGTH', oc), 0.0, 0.35, 0.0, 1.0), hexc('#e8dcd6'), hexc('#c99a92'))
    col = g.mixc(g.math('MULTIPLY', vmask, 0.7), base, hexc('#b02a2a'))
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.18
    b.inputs['Subsurface Weight'].default_value = 0.6
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.5, 0.4)
    b.inputs['Subsurface Scale'].default_value = 0.08
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 0.6
    g.surface(b.outputs[0])
    drum_c = O + Vector((0, 2.9, 0))
    petals = []
    R = 0.335
    for q in range(4):
        me = bpy.data.meshes.new(f'petal{q}')
        bm = bmesh.new()
        a0, a1 = q * math.pi / 2, (q + 1) * math.pi / 2
        # hinge at rim midpoint: build in local coords where origin = hinge point
        am = (a0 + a1) / 2
        hinge = Vector((math.cos(am) * R, 0, math.sin(am) * R))
        verts = [bm.verts.new(Vector((0, 0.06, 0)) - hinge)]   # apex (slightly concave, cone towards +y)
        K = 24
        for k in range(K + 1):
            a = a0 + (a1 - a0) * k / K
            verts.append(bm.verts.new(Vector((math.cos(a) * R, 0, math.sin(a) * R)) - hinge))
        for k in range(1, K + 1):
            bm.faces.new((verts[0], verts[k], verts[k + 1]))
        bm.to_mesh(me)
        bm.free()
        ob = mesh_obj(f'petal{q}', me, c, drum_m, loc=drum_c + hinge)
        add_mod(ob, 'SOLIDIFY', thickness=0.003)
        ob['hinge_axis'] = list(Vector((-math.sin(am), 0, math.cos(am))))
        petals.append(ob)
    # malleus handle (bone shadow line on the drum)
    mal = None
    lamp = new_light('otoscope', c, 'SPOT', 40, hexc('#fff3e0'), O + Vector((0.05, 0.3, 0.05)), 0.05)
    lamp.data.spot_size = math.radians(70)
    look_at(lamp, drum_c)
    fill = new_light('canal_fill', c, 'POINT', 8, hexc('#ff9f8a'), O + Vector((0, 1.5, 0)), 0.3)
    fill2 = new_light('drum_fill', c, 'POINT', 6, hexc('#fff0e8'), O + Vector((0.1, 2.45, 0.12)), 0.2)
    burst = Sparks(c, 50, 'drumburst', 0.005, '#ff9a8a', 5.0)
    return dict(coll=c, petals=petals, drum_c=drum_c, origin=O, burst=burst, mal=mal,
                world=world_color('W_ear', hexc('#140405'), 1.0))


# ---------------------------------------------------------------- EYE (reuse vid1 eye, add bleeding)
def eye_mat_red():
    m = new_mat('M_eyeball_red')
    g = G(m)
    oc = g.coords('Object')
    v = g.vmath('NORMALIZE', oc)
    sep = g.n('ShaderNodeSeparateXYZ')
    g.link(v, sep.inputs[0])
    ang = g.math('ARCCOSINE', g.math('MULTIPLY', sep.outputs['Y'], -1.0))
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
    iris_r = 0.50
    pupil = g.n('ShaderNodeValue')
    pupil.outputs[0].default_value = 0.2
    red = g.n('ShaderNodeValue')
    red.name = 'RED'
    red.outputs[0].default_value = 0.0
    blot = g.n('ShaderNodeValue')
    blot.name = 'BLOT'
    blot.outputs[0].default_value = 0.0
    t_in = g.math('DIVIDE', ang, iris_r)
    iris_col = g.ramp(fibers, [(0.15, hexc('#1a0e05')), (0.45, hexc('#4a2a10')), (0.7, hexc('#7a4a1c')), (0.9, hexc('#a8743a'))])
    limbal = g.maprange(t_in, 0.82, 1.0, 0.0, 1.0)
    iris_col = g.mixc(g.math('MULTIPLY', limbal, 0.85), iris_col, hexc('#0a0502'))
    sclera_n = g.noise(oc, 3.0, 4, 0.5)
    veins = g.noise(oc, 14.0, 8, 0.7, dist=1.2)
    # vein visibility grows with RED: threshold drops, reaches closer to the iris
    thr = g.math('SUBTRACT', 0.66, g.math('MULTIPLY', red.outputs[0], 0.1))
    vmask = g.math('MULTIPLY', g.maprange(veins.outputs['Fac'], 0.0, 1.0, 0.0, 1.0), 1.0)
    vline = g.maprange(g.math('SUBTRACT', veins.outputs['Fac'], thr), -0.01, 0.03, 0.0, 1.0)
    reach = g.maprange(ang, g.math('SUBTRACT', 0.95, g.math('MULTIPLY', red.outputs[0], 0.35)), 1.8, 0.0, 1.0)
    vein = g.math('MULTIPLY', vline, g.math('MULTIPLY', reach, g.math('ADD', 0.35, red.outputs[0])))
    pinkish = g.mixc(g.math('MULTIPLY', red.outputs[0], 0.35), g.mixc(sclera_n.outputs['Fac'], hexc('#f3ebe4'), hexc('#ead8ce')),
                     hexc('#e8a49a'))
    sclera = g.mixc(g.math('MINIMUM', vein, 1.0), pinkish, hexc('#b3241f'))
    # hemorrhage blot (subconjunctival): a noisy patch on the outer sclera that spreads with BLOT
    bn = g.noise(oc, 2.2, 4, 0.6, dist=0.6)
    dpos = g.vmath('DISTANCE', v, (0.72, -0.62, 0.1))
    field = g.math('ADD', dpos, g.math('MULTIPLY', bn.outputs['Fac'], 0.35))
    radius = g.math('MULTIPLY', blot.outputs[0], 0.75)
    bm_ = g.maprange(g.math('SUBTRACT', field, radius), 0.18, 0.12, 0.0, 1.0)
    bm_ = g.math('MULTIPLY', bm_, g.maprange(ang, iris_r + 0.02, iris_r + 0.12, 0.0, 1.0))
    sclera = g.mixc(bm_, sclera, hexc('#8e0f0c'))
    is_iris = g.maprange(ang, iris_r - 0.015, iris_r + 0.02, 1.0, 0.0)
    is_pupil = g.math('LESS_THAN', ang, pupil.outputs[0])
    col = g.mixc(is_iris, sclera, iris_col)
    col = g.mixc(is_pupil, col, (0.0, 0.0, 0.0, 1))
    b = g.n('ShaderNodeBsdfPrincipled')
    g.link(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.3
    b.inputs['Subsurface Weight'].default_value = 0.1
    bmp = g.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.4
    g.link(g.math('MULTIPLY', fibers, is_iris), bmp.inputs['Height'])
    g.link(bmp.outputs[0], b.inputs['Normal'])
    g.surface(b.outputs[0])
    m['red'] = red.name
    m['blot'] = blot.name
    return m, pupil


def build_eye_b(root):
    sets2.eye_mat = eye_mat_red
    d = sets2.build_eye(root)
    d['photon'].ob.hide_render = True
    d['photon'].trail.hide_render = True
    d['flash'].hide_render = True
    m = bpy.data.materials['M_eyeball_red']
    d['red'] = m.node_tree.nodes[m['red']].outputs[0]
    d['blot'] = m.node_tree.nodes[m['blot']].outputs[0]
    # skin to the main character's tone; world -> teal studio reflections
    sk = bpy.data.materials.get('M_skin_eye')
    d['world'] = gradient_world('W_eye_b', [(0.0, hexc('#203a44')), (0.45, hexc('#6fc0d4')), (1.0, hexc('#e8f6ff'))], 0.7,
                                sun_dir=(0.35, -1.0, 0.45), sun_col=hexc('#ffffff'), sun_size=0.02, sun_str=30)
    return d


# ---------------------------------------------------------------- CASE FILE
def build_case(root, origin=(0, -40, 0)):
    c = new_coll('SET_case', root)
    O = Vector(origin)
    wood = new_mat('M_desk')
    g = G(wood)
    oc = g.coords('Object')
    w = g.n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    g.link(oc, w.inputs['Vector'])
    w.inputs['Scale'].default_value = 1.2
    w.inputs['Distortion'].default_value = 9.0
    w.inputs['Detail'].default_value = 4.0
    col = g.mixc(w.outputs['Factor'], hexc('#2a160c'), hexc('#5a341c'))
    g.surface(g.principled(col, 0.45))
    desk = mesh_obj('desk', plane_mesh('desk_me', 3.0), c, wood, loc=O)
    folder_m = mat_principled('M_folder', hexc('#d9b27a'), 0.7)
    folder = mesh_obj('folder', cube_mesh('folder_me', 1.0), c, folder_m, loc=O + Vector((0, 0, 0.004)),
                      scale=(0.25, 0.33, 0.004))
    folder.rotation_euler = (0, 0, math.radians(-8))
    paper_m = mat_principled('M_paper', hexc('#f3efe6'), 0.8)
    paper = mesh_obj('paper', cube_mesh('paper_me', 1.0), c, paper_m, loc=O + Vector((0.01, 0.0, 0.0105)),
                     scale=(0.205, 0.29, 0.0015))
    paper.rotation_euler = (0, 0, math.radians(-5))
    ink = mat_principled('M_ink', hexc('#1c1c22'), 0.6)
    redink = mat_principled('M_redink', hexc('#b3171b'), 0.5)
    rot = (0, 0, math.radians(-5))
    P = lambda x, y: O + Matrix.Rotation(math.radians(-5), 3, 'Z') @ Vector((x, y, 0.0125))
    texts = [text_obj('t_title', c, 'LAPORAN KASUS', 0.029, ink, P(-0.088, 0.112), rot),
             text_obj('t_l1', c, 'Pria, 34 tahun  -  Inggris', 0.0105, ink, P(-0.085, 0.085), rot),
             text_obj('t_l2', c, 'Diagnosis:', 0.0105, ink, P(-0.085, 0.055), rot),
             text_obj('t_l3', c, 'Robekan pada tenggorokan', 0.0125, ink, P(-0.085, 0.035), rot),
             text_obj('t_l4', c, 'setelah menahan bersin', 0.0125, ink, P(-0.085, 0.017), rot)]
    for t in texts:
        t.data.offset_y = 0
    # body text lines
    line_m = mat_principled('M_lines', hexc('#8a8a90'), 0.8)
    for i in range(9):
        L = 0.17 if i % 3 != 2 else 0.11
        ln = mesh_obj(f'line{i}', cube_mesh('ln_me', 1.0), c, line_m, loc=P(-0.085 + L / 2, -0.012 - i * 0.0135),
                      scale=(L, 0.0028, 0.0004))
        ln.rotation_euler = rot
    stamp = text_obj('t_stamp', c, 'KASUS NYATA', 0.023, redink, P(0.0, -0.06) + Vector((0, 0, 0.001)),
                     (0, 0, math.radians(12)), extrude=0.0006)
    stamp.data.align_x = 'CENTER'
    # stamp frame
    fr_m = redink
    spot = new_light('case_spot', c, 'SPOT', 25, hexc('#ffe6c4'), O + Vector((0.15, -0.2, 0.75)), 0.08)
    spot.data.spot_size = math.radians(48)
    spot.data.spot_blend = 0.6
    look_at(spot, O)
    return dict(coll=c, origin=O, stamp=stamp, world=world_color('W_case', hexc('#030405'), 1.0))


# ---------------------------------------------------------------- UK backdrop (flag drawn with PIL)
def union_flag_image(path, W=1200, H=600):
    from PIL import Image, ImageDraw
    navy, red, white = (1, 33, 105), (200, 16, 46), (255, 255, 255)
    im = Image.new('RGB', (W, H), navy)
    d = ImageDraw.Draw(im)
    s = H / 30.0
    d.line([(0, 0), (W, H)], fill=white, width=int(6 * s))
    d.line([(0, H), (W, 0)], fill=white, width=int(6 * s))
    d.line([(0, 0), (W, H)], fill=red, width=int(2 * s))
    d.line([(0, H), (W, 0)], fill=red, width=int(2 * s))
    d.rectangle([W / 2 - 5 * s, 0, W / 2 + 5 * s, H], fill=white)
    d.rectangle([0, H / 2 - 5 * s, W, H / 2 + 5 * s], fill=white)
    d.rectangle([W / 2 - 3 * s, 0, W / 2 + 3 * s, H], fill=red)
    d.rectangle([0, H / 2 - 3 * s, W, H / 2 + 3 * s], fill=red)
    im.save(path)


def build_uk_set(root, center):
    c = new_coll('SET_uk', root)
    C = Vector(center)
    p = str(ROOT / 'assets_union_flag.png')
    try:
        union_flag_image(p)
    except ImportError:
        pass
    img = bpy.data.images.load(p, check_existing=True)
    m = new_mat('M_flag')
    g = G(m)
    tex = g.n('ShaderNodeTexImage')
    tex.image = img
    g.link(g.coords('UV'), tex.inputs['Vector'])
    nz = g.noise(g.coords('Object'), 1.5, 3, 0.5)
    shade = g.maprange(nz.outputs['Fac'], 0.3, 0.7, 0.7, 1.05)
    col = g.mixc(1.0, tex.outputs['Color'], g.n('ShaderNodeCombineColor').outputs[0], blend='MULTIPLY')
    cc = g.n('ShaderNodeCombineColor')
    g.link(shade, cc.inputs[0]); g.link(shade, cc.inputs[1]); g.link(shade, cc.inputs[2])
    col = g.mixc(1.0, tex.outputs['Color'], cc.outputs[0], blend='MULTIPLY')
    g.surface(g.principled(col, 0.7))
    me = plane_mesh('flag_me', 1.0, 40)
    flag = mesh_obj('flag', me, c, m, loc=C + Vector((0.0, 1.4, 1.45)), scale=(3.2, 1.6, 1))
    flag.rotation_euler = (math.radians(90), 0, 0)
    tex2 = bpy.data.textures.new('flag_wave', 'CLOUDS')
    tex2.noise_scale = 0.6
    add_mod(flag, 'DISPLACE', texture=tex2, strength=0.08, direction='Z')
    return dict(coll=c, flag=flag)


# ---------------------------------------------------------------- THROAT x-ray extras
def neck_section(h, z, cx):
    bpy.context.view_layer.update()
    M = h.body.matrix_world
    ys = [(M @ v.co).y for v in h.body.data.vertices
          if abs((M @ v.co).z - z) < 0.008 and abs((M @ v.co).x - cx) < 0.012]
    return min(ys), max(ys)


def build_throat(coll, h):
    lm = h.lm
    cx = h.eyes.x
    n3, n1 = lm['neck03'].z, lm['neck01'].z
    zs = [n3, (n3 + n1) / 2, n1, n1 - 0.04, n1 - 0.08]
    sect = [neck_section(h, z, cx) for z in zs]
    front = lambda i, a: Vector((cx, sect[i][0] + (sect[i][1] - sect[i][0]) * a, zs[i]))
    bone = new_mat('M_xbone')
    g = G(bone)
    f = g.facing(0.4)
    em = g.emission(hexc('#e8f6ff'), g.math('ADD', g.math('MULTIPLY', g.math('POWER', f, 1.2), 2.2), 0.35))
    g.surface(g.adds(em, g.n('ShaderNodeBsdfTransparent').outputs[0]))
    bone.surface_render_method = 'BLENDED'
    verts = []
    for i in range(0):
        k = i / 6
        zi = lerp(zs[0] + 0.01, zs[4], k)
        y0, y1 = neck_section(h, zi, cx)
        p = Vector((cx, y0 + (y1 - y0) * 0.68, zi))
        v = mesh_obj(f'vert{i}', cube_mesh('vert_me', 1.0), coll, bone, loc=p, scale=(0.04, 0.03, 0.013))
        add_mod(v, 'BEVEL', width=0.004, segments=3)
        verts.append(v)
    air_m = new_mat('M_airway')
    g = G(air_m)
    f = g.facing(0.4)
    em = g.emission(hexc('#ffd0c8'), g.math('ADD', g.math('MULTIPLY', f, 2.0), 0.2))
    g.surface(g.adds(em, g.n('ShaderNodeBsdfTransparent').outputs[0]))
    air_m.surface_render_method = 'BLENDED'
    airway_pts = [h.eyes + Vector((0, 0.03, -0.065))] + [front(i, 0.33) for i in range(1, 5)]
    airway = tube_curve('airway', coll, airway_pts, 0.009, air_m)
    tear_m = mat_emission('M_tear', hexc('#ff2a1a'), 12.0)
    mid = front(1, 0.25)
    rnd = random.Random(5)
    pts = [mid + Vector((-0.012, rnd.uniform(-0.003, 0.003), 0.028 - k * 0.0056)) for k in range(11)]
    tear = tube_curve('tear', coll, pts, 0.0022, tear_m, res=2)
    tear.data.bevel_factor_mapping_end = 'SPLINE'
    tear.data.bevel_factor_end = 0.0
    glow = mesh_obj('tear_glow', uv_sphere_mesh('sun_mid', 96, 48, 1.0), coll,
                    rim_glow_mat('M_tear_glow', hexc('#ff2a1a'), 0.0, 1.0, 3.0), loc=mid, scale=0.0)
    return dict(tear=tear, glow=glow, mid=mid)


# ---------------------------------------------------------------- HOSPITAL
def ecg_mat(name='M_ecg'):
    m = new_mat(name)
    g = G(m)
    uv = g.coords('UV')
    sep = g.n('ShaderNodeSeparateXYZ')
    g.link(uv, sep.inputs[0])
    tval = g.n('ShaderNodeValue')
    tval.name = 'TIME'
    for f, v in ((0, 0.0), (N, N / FPS)):
        tval.outputs[0].default_value = v
        tval.outputs[0].keyframe_insert('default_value', frame=f)
    ph = g.math('FRACT', g.math('SUBTRACT', g.math('MULTIPLY', sep.outputs['X'], 2.0), g.math('MULTIPLY', tval.outputs[0], 1.3)))

    def bump(c, w, a):
        d = g.math('MULTIPLY', g.math('SUBTRACT', ph, c), 1.0 / w)
        return g.math('MULTIPLY', g.math('EXPONENT', g.math('MULTIPLY', g.math('MULTIPLY', d, d), -1.0)), a)

    y = g.math('ADD', 0.45, bump(0.30, 0.012, 0.38))
    y = g.math('ADD', y, bump(0.335, 0.012, -0.16))
    y = g.math('ADD', y, bump(0.55, 0.04, 0.08))
    dist = g.math('ABSOLUTE', g.math('SUBTRACT', sep.outputs['Y'], y))
    line = g.maprange(dist, 0.0, 0.025, 1.0, 0.0)
    grid = g.math('MULTIPLY', g.math('LESS_THAN', g.math('FRACT', g.math('MULTIPLY', sep.outputs['X'], 12)), 0.04), 0.06)
    col = g.mixc(line, (0.0, 0.06 + 0.0, 0.03, 1), hexc('#39ff7a'))
    g.surface(g.emission(col, g.math('ADD', g.math('MULTIPLY', line, 5.0), g.math('ADD', 0.4, grid))))
    return m


def build_hospital(root, origin=(20, 0, 0)):
    c = new_coll('SET_hospital', root)
    O = Vector(origin)
    wall = mat_principled('M_hwall', hexc('#b9d8d2'), 0.85)
    floor = mat_principled('M_hfloor', hexc('#9aa6a8'), 0.4)
    mesh_obj('h_floor', plane_mesh('hf_me', 8.0), c, floor, loc=O)
    bw = mesh_obj('h_back', plane_mesh('hw_me', 8.0), c, wall, loc=O + Vector((0, 1.4, 2.0)))
    bw.rotation_euler = (math.radians(90), 0, 0)
    sw = mesh_obj('h_side', plane_mesh('hw_me', 8.0), c, wall, loc=O + Vector((-1.6, 0, 2.0)))
    sw.rotation_euler = (0, math.radians(90), 0)
    win = mesh_obj('h_window', plane_mesh('win_me', 1.0), c, mat_emission('M_window', hexc('#eaf6ff'), 3.0),
                   loc=O + Vector((-1.59, 0.2, 1.6)), scale=(1.0, 1.2, 1))
    win.rotation_euler = (0, math.radians(90), 0)
    white = mat_principled('M_sheet', hexc('#eef2f4'), 0.75)
    blue = mat_principled('M_blanket', hexc('#7fa7c9'), 0.8)
    metal = mat_principled('M_metal', hexc('#c9ced3'), 0.3, metal=1.0)
    frame = mesh_obj('bed_frame', cube_mesh('bf_me', 1.0), c, metal, loc=O + Vector((0, 0, 0.35)), scale=(1.0, 2.1, 0.12))
    matt = mesh_obj('mattress', cube_mesh('mt_me', 1.0), c, white, loc=O + Vector((0, 0, 0.5)), scale=(0.95, 2.0, 0.2))
    add_mod(matt, 'BEVEL', width=0.05, segments=4)
    pillow = mesh_obj('pillow', uv_sphere_mesh('pil_me', 48, 24, 1.0), c, white, loc=O + Vector((0, 0.8, 0.66)),
                      scale=(0.33, 0.2, 0.08))
    blanket = mesh_obj('blanket', cube_mesh('bl_me', 1.0), c, blue, loc=O + Vector((0, -0.5, 0.81)), scale=(1.06, 1.3, 0.22))
    add_mod(blanket, 'BEVEL', width=0.05, segments=5)
    for s in (1, -1):
        rail = mesh_obj(f'rail{s}', cyl_mesh('rail_me', 0.015, 1.4, 16), c, metal, loc=O + Vector((0.5 * s, 0.0, 0.8)))
        rail.rotation_euler = (math.radians(90), 0, 0)
    # monitor
    mon = mesh_obj('monitor', cube_mesh('mon_me', 1.0), c, mat_principled('M_mon', hexc('#2a2e33'), 0.4),
                   loc=O + Vector((0.95, 0.9, 1.5)), scale=(0.45, 0.08, 0.32))
    mon.rotation_euler = (0, 0, math.radians(-25))
    scr_me = plane_mesh('scr_me', 1.0)
    scr = mesh_obj('screen', scr_me, c, ecg_mat(), loc=O + Vector((0.95, 0.9, 1.5)) + Matrix.Rotation(math.radians(-25), 3, 'Z') @ Vector((0, -0.041, 0)),
                   scale=(0.4, 0.27, 1))
    scr.rotation_euler = (math.radians(90), 0, math.radians(-25))
    pole = mesh_obj('iv_pole', cyl_mesh('iv_me', 0.012, 2.0, 16), c, metal, loc=O + Vector((-0.75, 0.6, 1.0)))
    bag = mesh_obj('iv_bag', uv_sphere_mesh('bag_me', 32, 16, 1.0), c,
                   mat_principled('M_bag', hexc('#e8f4ff'), 0.1, alpha=0.6), loc=O + Vector((-0.75, 0.6, 1.85)),
                   scale=(0.09, 0.03, 0.14))
    collar_m = mat_principled('M_collar', hexc('#f2efe8'), 0.8)
    sun = new_light('h_window_light', c, 'AREA', 220, hexc('#eef6ff'), O + Vector((-1.4, 0.2, 1.7)), 1.2, target=O + Vector((0, 0.5, 0.7)))
    ceil = new_light('h_ceiling', c, 'AREA', 120, hexc('#fff6ea'), O + Vector((0.3, 0.0, 2.8)), 1.5, target=O + Vector((0, 0.3, 0.6)))
    return dict(coll=c, origin=O, collar_m=collar_m, world=world_color('W_hosp', hexc('#9fb8bb'), 0.6))
