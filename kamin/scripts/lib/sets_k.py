"""Sets + props for 'Kamin'. Every set lives at its own origin; scenes link only what they show.
Conventions: z up, metres. Sets are built in LOCAL coords and offset by their origin."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from bu import *
from sets2 import gradient_world

ORIG = dict(home=Vector((0, 0, 0)), street=Vector((100, 0, 0)), corridor=Vector((200, 0, 0)),
            klass=Vector((300, 0, 0)), canteen=Vector((400, 0, 0)), toilet=Vector((500, 0, 0)),
            bedroom=Vector((600, 0, 0)))
_CUBE = None


def box(name, coll, mat, center, size, rot=(0, 0, 0), bevel=0.0):
    global _CUBE
    _CUBE = _CUBE or cube_mesh('unit_cube', 1.0)
    o = mesh_obj(name, _CUBE, coll, mat, loc=center, smooth_shade=False)
    o.scale = Vector(size)
    o.rotation_euler = rot
    if bevel:
        m = add_mod(o, 'BEVEL', width=bevel, segments=2)
        m.affect = 'EDGES'
    return o


def rbox(name, coll, mat, center, size, r=0.01, seg=3, rot=(0, 0, 0)):
    """real-size box mesh with bevelled edges (bevel needs unscaled geometry)"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me)
    bm.free()
    o = mesh_obj(name, me, coll, mat, loc=center, smooth_shade=True)
    o.rotation_euler = rot
    if r:
        m = add_mod(o, 'BEVEL', width=r, segments=seg)
        m.limit_method = 'NONE'
    return o


def cyl(name, coll, mat, p0, p1, r, seg=16):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    me = cyl_mesh(name + '_me', r=r, depth=d.length, seg=seg)
    o = mesh_obj(name, me, coll, mat, loc=(p0 + p1) / 2)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o


def plane(name, coll, mat, center, w, h, rot=(0, 0, 0)):
    me = plane_mesh(name + '_me', 1.0)
    o = mesh_obj(name, me, coll, mat, loc=center, smooth_shade=False)
    o.scale = (w, h, 1)
    o.rotation_euler = rot
    return o


# ------------------------------------------------------------------ materials
def pmat(name, col, rough=0.6, **kw):
    return mat_principled(name, hexc(col) if isinstance(col, str) else col, rough, **kw)


def noise_mat(name, c1, c2, scale=8.0, rough=0.7, detail=6.0, bump=0.15, coords='Object'):
    m = new_mat(name)
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = rough
    tc = t.n('ShaderNodeTexCoord')
    nz = t.n('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    t.l(tc.outputs[coords], nz.inputs['Vector'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, [(0.3, hexc(c1)), (0.7, hexc(c2))])
    t.l(nz.outputs['Fac'], cr.inputs['Fac'])
    t.l(cr.outputs['Color'], b.inputs['Base Color'])
    if bump:
        bp = t.n('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        t.l(nz.outputs['Fac'], bp.inputs['Height'])
        t.l(bp.outputs['Normal'], b.inputs['Normal'])
    t.l(b.outputs[0], t.out.inputs['Surface'])
    return m


def tile_mat(name, c1, c2, grout, scale=2.0, rough=0.35, mortar=0.02, bump=0.3, ratio=1.0):
    m = new_mat(name)
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = rough
    tc = t.n('ShaderNodeTexCoord')
    br = t.n('ShaderNodeTexBrick')
    br.offset = 0.0
    br.inputs['Color1'].default_value = hexc(c1)
    br.inputs['Color2'].default_value = hexc(c2)
    br.inputs['Mortar'].default_value = hexc(grout)
    br.inputs['Scale'].default_value = scale
    br.inputs['Mortar Size'].default_value = mortar
    br.inputs['Brick Width'].default_value = 1.0
    br.inputs['Row Height'].default_value = 1.0 * ratio
    t.l(tc.outputs['Object'], br.inputs['Vector'])
    t.l(br.outputs['Color'], b.inputs['Base Color'])
    bp = t.n('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    t.l(br.outputs['Fac'], bp.inputs['Height'])
    t.l(bp.outputs['Normal'], b.inputs['Normal'])
    t.l(b.outputs[0], t.out.inputs['Surface'])
    return m


def wood_mat(name, c1='#6b4527', c2='#9a6a3e', scale=3.0, rough=0.45):
    m = new_mat(name)
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = rough
    tc = t.n('ShaderNodeTexCoord')
    mp = t.n('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 12.0, 1.0)
    t.l(tc.outputs['Object'], mp.inputs['Vector'])
    wv = t.n('ShaderNodeTexWave')
    wv.inputs['Scale'].default_value = scale
    wv.inputs['Distortion'].default_value = 6.0
    wv.inputs['Detail'].default_value = 3.0
    t.l(mp.outputs['Vector'], wv.inputs['Vector'])
    cr = t.n('ShaderNodeValToRGB')
    ramp_set(cr, [(0.0, hexc(c1)), (1.0, hexc(c2))])
    t.l(wv.outputs['Fac'], cr.inputs['Fac'])
    t.l(cr.outputs['Color'], b.inputs['Base Color'])
    t.l(b.outputs[0], t.out.inputs['Surface'])
    return m


def img_mat(name, path, emit=0.0, rough=0.6, alpha=False):
    m = new_mat(name)
    t = NT(m)
    b = t.n('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = rough
    tx = t.n('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(str(path), check_existing=True)
    tx.interpolation = 'Cubic'
    t.l(tx.outputs['Color'], b.inputs['Base Color'])
    if emit:
        t.l(tx.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
    if alpha:
        t.l(tx.outputs['Alpha'], b.inputs['Alpha'])
        m.surface_render_method = 'DITHERED'
    t.l(b.outputs[0], t.out.inputs['Surface'])
    return m


def screen_mat(name, path, strength=1.6):
    """phone screen: emissive image + glossy glass"""
    m = new_mat(name)
    t = NT(m)
    tx = t.n('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(str(path), check_existing=True)
    tx.interpolation = 'Cubic'
    tx.extension = 'CLIP'
    em = t.n('ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    t.l(tx.outputs['Color'], em.inputs['Color'])
    gl = t.n('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.08
    gl.inputs['Color'].default_value = (0.25, 0.25, 0.25, 1)
    fr = t.n('ShaderNodeFresnel')
    fr.inputs['IOR'].default_value = 1.5
    mx = t.n('ShaderNodeAddShader')
    t.l(em.outputs[0], mx.inputs[0])
    mix = t.n('ShaderNodeMixShader')
    t.l(fr.outputs[0], mix.inputs[0])
    bl = t.n('ShaderNodeEmission')
    bl.inputs['Strength'].default_value = 0.0
    t.l(em.outputs[0], mix.inputs[1])
    t.l(gl.outputs[0], mix.inputs[2])
    t.l(mix.outputs[0], t.out.inputs['Surface'])
    m['emit'] = em.name
    return m


def glow_mat(name, col, strength):
    return mat_emission(name, hexc(col) if isinstance(col, str) else col, strength)


def sky_world(name, top, mid, bot, strength=1.0, sun_dir=None, sun_col=None, sun_str=20.0):
    return gradient_world(name, [(0.0, hexc(bot)), (0.25, hexc(mid)), (1.0, hexc(top))], strength=strength,
                          sun_dir=sun_dir, sun_col=hexc(sun_col) if sun_col else None, sun_str=sun_str)


# ------------------------------------------------------------------ shared materials (created lazily)
M = {}


def mats():
    if M:
        return M
    M['wall_cream'] = noise_mat('M_wall_cream', '#e8dcc3', '#efe5cf', scale=3, rough=0.85, bump=0.05)
    M['wall_green'] = noise_mat('M_wall_green', '#b9cdb6', '#c6d8c1', scale=3, rough=0.85, bump=0.05)
    M['wall_white'] = noise_mat('M_wall_white', '#dedbd2', '#e9e6de', scale=3, rough=0.85, bump=0.05)
    M['wall_room'] = noise_mat('M_wall_room', '#a9b7c9', '#b8c4d4', scale=3, rough=0.9, bump=0.04)
    M['floor_tile'] = tile_mat('M_floor_tile', '#d9d4c8', '#d2ccbf', '#a8a296', scale=1.67, rough=0.3)
    M['floor_terr'] = tile_mat('M_floor_terr', '#b6544a', '#ad4f45', '#7d3a33', scale=2.5, rough=0.45)
    M['wc_tile'] = tile_mat('M_wc_tile', '#cfe3e0', '#c6dcd9', '#93a8a5', scale=5, rough=0.15)
    M['wc_floor'] = tile_mat('M_wc_floor', '#8c9693', '#87918e', '#5e6664', scale=4, rough=0.3)
    M['wood'] = wood_mat('M_wood')
    M['wood_light'] = wood_mat('M_wood_light', '#a4794c', '#c59a63')
    M['desk_top'] = wood_mat('M_desk_top', '#9b7348', '#b8895a', scale=2.0, rough=0.5)
    M['metal'] = pmat('M_metal', '#2b2d30', 0.4, metal=0.8)
    M['metal_light'] = pmat('M_metal_light', '#9aa0a6', 0.35, metal=0.9)
    M['door'] = wood_mat('M_door', '#5a3a22', '#7a5233', scale=2.5)
    M['board'] = pmat('M_board', '#f2f4f3', 0.25)
    M['board_frame'] = pmat('M_board_frame', '#8e9499', 0.4, metal=0.6)
    M['glass'] = mat_principled('M_glass', (0.85, 0.92, 0.95, 1), 0.02, transmission=1.0, ior=1.45, alpha=0.25)
    M['grass'] = noise_mat('M_grass', '#4d7a2d', '#6b9a3a', scale=40, rough=0.9, bump=0.4)
    M['leaf'] = noise_mat('M_leaf', '#2f5d22', '#4f8a32', scale=6, rough=0.8, bump=0.3)
    M['bark'] = noise_mat('M_bark', '#4a3626', '#6a4f38', scale=20, rough=0.9, bump=0.5)
    M['asphalt'] = noise_mat('M_asphalt', '#3d3f42', '#4a4c50', scale=60, rough=0.85, bump=0.2)
    M['concrete'] = noise_mat('M_concrete', '#a9a59c', '#bdb8ae', scale=12, rough=0.9, bump=0.2)
    M['pole'] = pmat('M_pole', '#6f6f6a', 0.7)
    M['wire'] = pmat('M_wire', '#141414', 0.5)
    M['roof'] = noise_mat('M_roof', '#8d3b2a', '#a14732', scale=10, rough=0.7, bump=0.3)
    M['plastic_blue'] = pmat('M_plastic_blue', '#2e5c9a', 0.4)
    M['plastic_red'] = pmat('M_plastic_red', '#b03a2e', 0.4)
    M['plastic_white'] = pmat('M_plastic_white', '#e9e9e4', 0.35)
    M['fabric_blue'] = noise_mat('M_fabric_blue', '#24365a', '#2c4169', scale=80, rough=0.95, bump=0.1)
    M['fabric_bed'] = noise_mat('M_fabric_bed', '#7f8fa6', '#8c9bb0', scale=60, rough=0.95, bump=0.1)
    M['curtain'] = noise_mat('M_curtain', '#c9b38e', '#d6c29e', scale=30, rough=0.95, bump=0.1)
    M['bag'] = noise_mat('M_bag', '#1f2c46', '#27375a', scale=90, rough=0.85, bump=0.15)
    M['phone'] = pmat('M_phone', '#121316', 0.25, metal=0.4)
    M['earbud'] = pmat('M_earbud', '#f4f4f2', 0.2)
    M['paper'] = pmat('M_paper', '#f3f1ea', 0.8)
    M['book_r'] = pmat('M_book_r', '#a8322d', 0.6)
    M['book_b'] = pmat('M_book_b', '#2d5a8f', 0.6)
    M['book_g'] = pmat('M_book_g', '#3b7a4a', 0.6)
    M['book_y'] = pmat('M_book_y', '#d8a63a', 0.6)
    M['pot'] = pmat('M_pot', '#8b4a2b', 0.7)
    M['tray'] = pmat('M_tray', '#b9bdc0', 0.25, metal=0.9)
    M['rice'] = noise_mat('M_rice', '#f2efe6', '#e2ddd0', scale=200, rough=0.6, bump=0.6)
    M['food'] = noise_mat('M_food', '#9c5a2a', '#c27a3a', scale=40, rough=0.5, bump=0.5)
    M['veg'] = noise_mat('M_veg', '#3f7f2f', '#5d9e3b', scale=40, rough=0.5, bump=0.5)
    M['ceramic'] = pmat('M_ceramic', '#f1f2ef', 0.15)
    M['fl_tube'] = glow_mat('M_fl_tube', '#eef6ff', 6.0)
    M['warm_glow'] = glow_mat('M_warm_glow', '#ffcf8a', 8.0)
    M['black'] = pmat('M_black', '#0a0a0a', 0.6)
    M['shade'] = pmat('M_shade', '#f2e6cf', 0.8)
    M['shirt_rack'] = pmat('M_hang', '#d9d6cf', 0.8)
    M['rug'] = noise_mat('M_rug', '#6b3f3f', '#7a4a48', scale=50, rough=0.95, bump=0.1)
    M['fence'] = pmat('M_fence', '#2d3b35', 0.5, metal=0.6)
    M['flag_red'] = pmat('M_flag_red', '#c8262c', 0.6)
    return M


# ------------------------------------------------------------------ props
def desk(name, coll, at, rot=0.0, w=0.62, d=0.45, h=0.72):
    m = mats()
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    root.location = at
    root.rotation_euler = (0, 0, rot)
    parts = [rbox(name + '_top', coll, m['desk_top'], (0, 0, h - 0.015), (w, d, 0.03), r=0.006)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(name + '_leg', coll, m['metal'], (sx * (w / 2 - 0.03), sy * (d / 2 - 0.03), (h - 0.03) / 2),
                             (0.025, 0.025, h - 0.03)))
    parts.append(box(name + '_shelf', coll, m['metal'], (0, 0.02, h - 0.16), (w - 0.06, d - 0.1, 0.01)))
    for p in parts:
        p.parent = root
    return root


def chair(name, coll, at, rot=0.0, h=0.45):
    m = mats()
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    root.location = at
    root.rotation_euler = (0, 0, rot)
    parts = [rbox(name + '_seat', coll, m['wood_light'], (0, 0, h - 0.012), (0.40, 0.38, 0.024), r=0.006),
             rbox(name + '_back', coll, m['wood_light'], (0, 0.18, h + 0.30), (0.38, 0.02, 0.2), r=0.006)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(name + '_leg', coll, m['metal'], (sx * 0.17, sy * 0.16, (h - 0.02) / 2), (0.02, 0.02, h - 0.02)))
        parts.append(box(name + '_bpost', coll, m['metal'], (sx * 0.17, 0.18, h + 0.18), (0.02, 0.02, 0.38)))
    for p in parts:
        p.parent = root
    return root


def backpack(name, coll, mat=None):
    """origin at the bottom centre; front faces -Y"""
    m = mats()
    mat = mat or m['bag']
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    parts = [rbox(name + '_body', coll, mat, (0, 0, 0.21), (0.30, 0.15, 0.42), r=0.05, seg=4),
             rbox(name + '_pocket', coll, mat, (0, -0.085, 0.13), (0.24, 0.05, 0.2), r=0.03, seg=3),
             rbox(name + '_zip', coll, m['metal_light'], (0, -0.112, 0.2), (0.16, 0.006, 0.008), r=0.002, seg=1)]
    for sx in (-1, 1):
        parts.append(rbox(name + '_strap', coll, m['black'], (sx * 0.09, 0.085, 0.22), (0.05, 0.02, 0.36), r=0.008, seg=2))
    for p in parts:
        p.parent = root
    return root


def book(name, coll, mat, size=(0.17, 0.24, 0.02)):
    m = mats()
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    cov = rbox(name + '_cov', coll, mat, (0, 0, 0), size, r=0.002, seg=1)
    pg = box(name + '_pg', coll, m['paper'], (0.004, 0, 0), (size[0] - 0.006, size[1] - 0.008, size[2] * 0.8))
    cov.parent = pg.parent = root
    return root


def phone(name, coll, screen_mats, w=0.072, h=0.152):
    """phone lying in its local XY plane, screen facing +Z; returns (root, [screen planes])"""
    m = mats()
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    body = rbox(name + '_body', coll, m['phone'], (0, 0, 0), (w, h, 0.008), r=0.004, seg=3)
    body.parent = root
    scr = []
    for i, sm in enumerate(screen_mats):
        p = plane(f'{name}_scr{i}', coll, sm, (0, 0, 0.0042 + 0.00005 * i), w - 0.005, h - 0.006)
        p.parent = root
        scr.append(p)
    cam = cyl(name + '_cam', coll, m['black'], (w / 2 - 0.012, h / 2 - 0.014, -0.0045), (w / 2 - 0.012, h / 2 - 0.014, -0.006), 0.005)
    cam.parent = root
    return root, scr


def tree(name, coll, at, h=4.5, r=1.6, seed=0):
    m = mats()
    rnd = random.Random(seed)
    at = Vector(at)
    cyl(name + '_trunk', coll, m['bark'], at, at + Vector((0, 0, h * 0.6)), 0.12 + 0.02 * h / 4, seg=10)
    for i in range(7):
        c = at + Vector((rnd.uniform(-0.6, 0.6) * r, rnd.uniform(-0.6, 0.6) * r, h * 0.62 + rnd.uniform(0, 0.5) * r))
        o = mesh_obj(name + f'_leaf{i}', ico_mesh('leaf_ico', 2, 1.0), coll, m['leaf'], loc=c)
        o.scale = Vector((1, 1, 0.8)) * r * rnd.uniform(0.5, 0.8)
        o.rotation_euler = (rnd.random(), rnd.random(), rnd.random())
        dm = add_mod(o, 'DISPLACE', strength=0.25)
        tx = bpy.data.textures.get('T_leafnoise') or bpy.data.textures.new('T_leafnoise', 'CLOUDS')
        tx.noise_scale = 0.35
        dm.texture = tx


def plant_pot(name, coll, at, h=0.6, seed=0):
    m = mats()
    at = Vector(at)
    cyl(name + '_pot', coll, m['pot'], at, at + Vector((0, 0, 0.3)), 0.16, seg=16)
    rnd = random.Random(seed)
    for i in range(4):
        o = mesh_obj(name + f'_lf{i}', ico_mesh('leaf_ico', 2, 1.0), coll, m['leaf'],
                     loc=at + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 0.3 + h * rnd.uniform(0.3, 0.7))))
        o.scale = (0.2, 0.2, 0.25 + h * 0.3)


# ------------------------------------------------------------------ SETS
class SetInfo:
    pass


def _coll(name, root):
    return new_coll('SET_' + name, root)


def build_home(root, A):
    """front porch: terrace (h 0.24) along y in [-2, 0], house wall at y=0 with a door, yard to -y, gate at y=-7"""
    m = mats()
    O = ORIG['home']
    c = _coll('home', root)
    S = SetInfo()
    S.coll = c
    S.O = O
    S.step = O + Vector((0, -2.0, 0))
    ter_h = 0.24
    box('h_terrace', c, m['floor_terr'], O + Vector((0, -1.0, ter_h / 2)), (7, 2.0, ter_h))
    box('h_yard', c, m['concrete'], O + Vector((0, -5.0, -0.01)), (14, 6, 0.02))
    box('h_grassL', c, m['grass'], O + Vector((-4.5, -4.5, 0.005)), (5, 5, 0.02))
    box('h_grassR', c, m['grass'], O + Vector((4.8, -4.5, 0.005)), (4.4, 5, 0.02))
    box('h_road', c, m['asphalt'], O + Vector((0, -12, -0.02)), (60, 8, 0.02))
    # facade with door hole (x in [-0.45,0.45], z<2.1) and a window at x in [1.4,2.6]
    for nm, cx, w, z0, z1 in (('L', -2.225, 2.55, 0, 3.2), ('R', 2.95, 1.1, 0, 3.2), ('M', 0.95, 0.9, 0, 3.2),
                               ('top', 0, 0.9, 2.1, 3.2), ('wbot', 2.0, 1.2, 0, 1.0), ('wtop', 2.0, 1.2, 2.2, 3.2)):
        box('h_wall' + nm, c, m['wall_cream'], O + Vector((cx, 0.1, (z0 + z1) / 2)), (w, 0.2, z1 - z0))
    box('h_win', c, m['glass'], O + Vector((2.0, 0.1, 1.6)), (1.2, 0.02, 1.2))
    box('h_winframe', c, m['wood'], O + Vector((2.0, 0.0, 1.6)), (1.26, 0.05, 0.05))
    box('h_roofslab', c, m['wall_white'], O + Vector((0, -1.1, 3.25)), (7.2, 2.6, 0.1))
    box('h_roof', c, m['roof'], O + Vector((0, 1.5, 3.6)), (7.4, 3.4, 0.12), rot=(math.radians(-18), 0, 0))
    for x in (-3.3, 3.3):
        box('h_post', c, m['wall_white'], O + Vector((x, -2.15, 1.7)), (0.18, 0.18, 3.2))
    # door (hinged at x=-0.45), opened inward
    S.door = bpy.data.objects.new('h_door_hinge', None)
    c.objects.link(S.door)
    S.door.location = O + Vector((-0.45, 0.15, 0))
    d = rbox('h_door', c, m['door'], (0.45, 0, 1.05), (0.88, 0.04, 2.08), r=0.004)
    d.parent = S.door
    S.door.rotation_euler = (0, 0, math.radians(75))
    # hallway behind
    box('h_hall_floor', c, m['floor_tile'], O + Vector((0, 2.0, 0.0)), (3, 3.6, 0.02))
    box('h_hall_back', c, m['wall_cream'], O + Vector((0, 3.8, 1.6)), (3, 0.1, 3.2))
    box('h_hall_L', c, m['wall_cream'], O + Vector((-1.5, 2.0, 1.6)), (0.1, 3.6, 3.2))
    box('h_hall_R', c, m['wall_cream'], O + Vector((1.5, 2.0, 1.6)), (0.1, 3.6, 3.2))
    box('h_hall_ceil', c, m['wall_white'], O + Vector((0, 2.0, 3.0)), (3, 3.6, 0.05))
    # shoe rack + pots
    for i, x in enumerate((-2.4, -1.4, 1.5, 2.8)):
        plant_pot(f'h_pot{i}', c, O + Vector((x, -1.75, ter_h)), h=0.5 + 0.2 * (i % 2), seed=i)
    rbox('h_rack', c, m['wood'], O + Vector((-0.95, -0.25, ter_h + 0.25)), (0.6, 0.3, 0.5), r=0.01)
    # fence + gate + neighbours + trees
    for x in [i * 0.25 - 7 for i in range(57)]:
        if abs(x) < 1.3:
            continue
        box('h_fbar', c, m['fence'], O + Vector((x, -7.0, 0.65)), (0.03, 0.03, 1.3))
    box('h_frail', c, m['fence'], O + Vector((0, -7.0, 1.28)), (14, 0.05, 0.05))
    box('h_frail2', c, m['fence'], O + Vector((0, -7.0, 0.15)), (14, 0.05, 0.05))
    for i, x in enumerate((-6, -2.5, 3, 7)):
        tree(f'h_tree{i}', c, O + Vector((x, -16 - (i % 2) * 3, 0)), h=5 + i % 2, r=1.8, seed=i + 3)
    for i, x in enumerate((-12, -6, 6, 12)):
        box(f'h_nb{i}', c, m['wall_cream' if i % 2 else 'wall_green'], O + Vector((x, -20, 1.8)), (5, 4, 3.6))
        box(f'h_nbr{i}', c, m['roof'], O + Vector((x, -20, 3.75)), (5.4, 4.4, 0.3))
    S.key_light = new_light('h_sun', c, 'SUN', 4.2, (1.0, 0.86, 0.68, 1), loc=O + Vector((0, -5, 5)), size=0.02)
    S.key_light.rotation_euler = (math.radians(62), 0, math.radians(-35))
    S.fill = new_light('h_fill', c, 'AREA', 80, (1.0, 0.92, 0.82, 1), loc=O + Vector((0, -4, 2.5)), size=4,
                       target=O + Vector((0, -1.5, 0.8)))
    S.hall = new_light('h_hall_lamp', c, 'POINT', 60, (1.0, 0.8, 0.55, 1), loc=O + Vector((0, 2.2, 2.6)), size=0.2)
    S.world = sky_world('W_home', '#6fa6dd', '#bfd8ec', '#f3dcc0', strength=1.0)
    return S


def build_street(root, A):
    """sidewalk along +X at y in [0, 1.6], wall at y=2, road at y<0. She walks toward +X."""
    m = mats()
    O = ORIG['street']
    c = _coll('street', root)
    S = SetInfo()
    S.coll = c
    S.O = O
    L = 80
    box('st_walk', c, tile_mat('M_paver', '#a5a29b', '#9c9991', '#77746d', scale=2.5, rough=0.8), O + Vector((0, 0.8, 0.08)), (L, 1.6, 0.16))
    box('st_curb', c, m['concrete'], O + Vector((0, -0.05, 0.09)), (L, 0.15, 0.18))
    box('st_road', c, m['asphalt'], O + Vector((0, -4.0, 0.0)), (L, 8, 0.02))
    for x in range(-40, 40, 3):
        box('st_lane', c, m['plastic_white'], O + Vector((x, -4.0, 0.011)), (1.5, 0.12, 0.002))
    box('st_wall', c, m['wall_cream'], O + Vector((0, 2.1, 1.1)), (L, 0.2, 2.2))
    box('st_wallcap', c, m['concrete'], O + Vector((0, 2.1, 2.25)), (L, 0.3, 0.1))
    for x in range(-40, 40, 4):
        box('st_pil', c, m['concrete'], O + Vector((x, 2.0, 1.15)), (0.3, 0.3, 2.3))
    box('st_far', c, m['grass'], O + Vector((0, -12, 0.0)), (L, 8, 0.02))
    for i, x in enumerate(range(-36, 40, 7)):
        tree(f'st_tree{i}', c, O + Vector((x + 2, 3.4, 0)), h=5.5, r=2.0, seed=i + 20)
        tree(f'st_treeb{i}', c, O + Vector((x + 4.5, -10, 0)), h=6, r=2.2, seed=i + 40)
    for i, x in enumerate(range(-36, 40, 12)):
        p0 = O + Vector((x, -0.4, 0))
        cyl(f'st_pole{i}', c, m['pole'], p0, p0 + Vector((0, 0, 7.5)), 0.11, seg=10)
        box(f'st_arm{i}', c, m['pole'], p0 + Vector((0, 0, 7.1)), (0.08, 1.2, 0.08))
    for k, (dy, dz) in enumerate(((-0.5, 7.15), (0.5, 7.15), (0.0, 6.6))):
        box(f'st_wire{k}', c, m['wire'], O + Vector((0, -0.4 + dy, dz)), (L, 0.012, 0.012))
    S.key_light = new_light('st_sun', c, 'SUN', 4.5, (1.0, 0.88, 0.72, 1), loc=O + Vector((0, 0, 8)), size=0.02)
    S.key_light.rotation_euler = (math.radians(58), 0, math.radians(-60))
    S.world = sky_world('W_street', '#4f8fd6', '#a9cdee', '#f2e2c8', strength=1.1)
    return S


def build_corridor(root, A):
    """open school corridor along X: classrooms on +Y (wall y=2), pillars + garden at y=-1.2. Floor z=0.15."""
    m = mats()
    O = ORIG['corridor']
    c = _coll('corridor', root)
    S = SetInfo()
    S.coll = c
    S.O = O
    L = 60
    fz = 0.15
    S.fz = fz
    box('co_floor', c, tile_mat('M_co_floor', '#d6d0c2', '#cdc6b6', '#9d978a', scale=1.67, rough=0.25),
        O + Vector((0, 0.4, fz / 2)), (L, 3.2, fz))
    box('co_garden', c, m['grass'], O + Vector((0, -6, 0)), (L, 9, 0.02))
    box('co_ceil', c, m['wall_white'], O + Vector((0, 0.4, 3.3)), (L, 3.4, 0.12))
    box('co_beam', c, m['wall_green'], O + Vector((0, -1.15, 3.1)), (L, 0.25, 0.35))
    # classroom wall with doors every 9 m and windows
    S.doors = []
    for i in range(-3, 4):
        x0 = i * 9.0
        box(f'co_wl{i}', c, m['wall_green'], O + Vector((x0 - 2.6, 2.1, 1.0 + fz)), (3.8, 0.2, 2.0))
        box(f'co_wr{i}', c, m['wall_green'], O + Vector((x0 + 2.85, 2.1, 1.0 + fz)), (3.3, 0.2, 2.0))
        box(f'co_wt{i}', c, m['wall_green'], O + Vector((x0, 2.1, 2.65 + fz)), (9.0, 0.2, 1.3))
        box(f'co_win{i}', c, m['glass'], O + Vector((x0 - 2.6, 2.1, 1.55 + fz)), (3.2, 0.03, 0.9))
        box(f'co_win2{i}', c, m['glass'], O + Vector((x0 + 2.85, 2.1, 1.55 + fz)), (2.8, 0.03, 0.9))
        for wx in (x0 - 2.6, x0 + 2.85):
            box(f'co_wsill{i}', c, m['wood'], O + Vector((wx, 2.0, 1.08 + fz)), (3.2, 0.08, 0.05))
        # door opening x0+0.3..x0+1.2 (h 2.0), door leaf opened inward
        box(f'co_dtop{i}', c, m['wall_green'], O + Vector((x0 + 0.75, 2.1, 2.1 + fz)), (0.9, 0.2, 0.2))
        hinge = bpy.data.objects.new(f'co_door{i}', None)
        c.objects.link(hinge)
        hinge.location = O + Vector((x0 + 0.3, 2.15, fz))
        d = rbox(f'co_dleaf{i}', c, m['door'], (0.45, 0, 1.0), (0.88, 0.04, 1.98), r=0.004)
        d.parent = hinge
        hinge.rotation_euler = (0, 0, math.radians(80))
        S.doors.append(hinge)
        box(f'co_plate{i}', c, m['plastic_white'], O + Vector((x0 + 0.75, 1.99, 2.35 + fz)), (0.5, 0.01, 0.16))
        # dark classroom interior behind
        box(f'co_in{i}', c, m['wall_white'], O + Vector((x0, 5.0, 1.6)), (9, 0.1, 3.2))
    box('co_inf', c, m['floor_tile'], O + Vector((0, 3.6, fz - 0.01)), (L, 3, 0.02))
    for i in range(-10, 11):
        x = i * 3.0 + 1.5
        box(f'co_pil{i}', c, m['wall_white'], O + Vector((x, -1.15, 1.65)), (0.3, 0.3, 3.3))
        box(f'co_rail{i}', c, m['wall_green'], O + Vector((x + 1.5, -1.15, 0.45 + fz)), (2.7, 0.15, 0.9 - fz))
    for i, x in enumerate(range(-27, 30, 6)):
        tree(f'co_tree{i}', c, O + Vector((x, -5 - (i % 2) * 2.5, 0)), h=5.0, r=1.8, seed=60 + i)
    # far building across the garden
    box('co_far', c, m['wall_cream'], O + Vector((0, -13, 3)), (L, 3, 6))
    box('co_farroof', c, m['roof'], O + Vector((0, -13, 6.2)), (L, 3.6, 0.3))
    # notice board + poster on the wall
    box('co_nb', c, m['wood'], O + Vector((-4.5, 1.98, 1.6 + fz)), (1.2, 0.03, 0.8))
    S.world_cold = sky_world('W_corr_cold', '#7e93a6', '#b8c6cf', '#d8dcd8', strength=0.9)
    S.world_gold = sky_world('W_corr_gold', '#ffd9a0', '#ffe9c7', '#fff4e2', strength=1.0)
    # light rigs (separate collections so the same corridor serves two moods)
    S.l_cold = new_coll('L_corr_cold', root)
    sun = new_light('co_sun_cold', S.l_cold, 'SUN', 2.2, (0.86, 0.92, 1.0, 1), size=0.05)
    sun.rotation_euler = (math.radians(55), 0, math.radians(30))
    new_light('co_fill_cold', S.l_cold, 'AREA', 400, (0.85, 0.92, 1.0, 1), loc=O + Vector((0, -3, 2.5)), size=8,
              target=O + Vector((0, 1, 1)))
    S.l_gold = new_coll('L_corr_gold', root)
    sun = new_light('co_sun_gold', S.l_gold, 'SUN', 3.2, (1.0, 0.78, 0.5, 1), size=0.03)
    sun.rotation_euler = (math.radians(70), 0, math.radians(-110))
    new_light('co_fill_gold', S.l_gold, 'AREA', 250, (1.0, 0.85, 0.65, 1), loc=O + Vector((0, -3, 2.5)), size=8,
              target=O + Vector((0, 1, 1)))
    # the light at the end of the corridor (+X end)
    S.end_glow = plane('co_endglow', S.l_gold, glow_mat('M_endglow', '#fff1d6', 7.0), O + Vector((24, 0.4, 1.7)), 3.4, 3.4,
                       rot=(math.radians(90), 0, math.radians(90)))
    new_light('co_endlight', S.l_gold, 'AREA', 700, (1.0, 0.86, 0.62, 1), loc=O + Vector((22, 0.4, 1.7)), size=3,
              target=O + Vector((0, 0.4, 1.0)))
    return S


def build_class(root, A):
    """classroom 9 x 8 m: whiteboard on +Y wall (y=4), back wall y=-4, windows on x=+4.5, door at x=-4.5,y=3.
    Students face +Y. Desk grid: columns x in (-2.7,-0.9,0.9,2.7), rows y in (1.6, 0.4, -0.8, -2.0)."""
    m = mats()
    O = ORIG['klass']
    c = _coll('class', root)
    S = SetInfo()
    S.coll = c
    S.O = O
    box('cl_floor', c, M['floor_tile'], O + Vector((0, 0, -0.01)), (9, 8, 0.02))
    box('cl_ceil', c, M['wall_white'], O + Vector((0, 0, 3.2)), (9, 8, 0.05))
    box('cl_front', c, M['wall_cream'], O + Vector((0, 4.05, 1.6)), (9, 0.1, 3.2))
    box('cl_back', c, M['wall_cream'], O + Vector((0, -4.05, 1.6)), (9, 0.1, 3.2))
    # left wall (x=-4.5) with door hole y in [2.4, 3.3]
    box('cl_left1', c, M['wall_cream'], O + Vector((-4.55, -0.85, 1.6)), (0.1, 6.3, 3.2))
    box('cl_left2', c, M['wall_cream'], O + Vector((-4.55, 3.68, 1.6)), (0.1, 0.75, 3.2))
    box('cl_left3', c, M['wall_cream'], O + Vector((-4.55, 2.85, 2.6)), (0.1, 0.9, 1.2))
    S.door = bpy.data.objects.new('cl_door_hinge', None)
    c.objects.link(S.door)
    S.door.location = O + Vector((-4.6, 2.4, 0))
    d = rbox('cl_door', c, M['door'], (0, 0.45, 1.0), (0.04, 0.88, 1.98), r=0.004)
    d.parent = S.door
    # corridor beyond the door (bright)
    box('cl_outfloor', c, M['floor_tile'], O + Vector((-6.5, 2.0, -0.01)), (4, 6, 0.02))
    box('cl_outwall', c, M['wall_green'], O + Vector((-8.0, 2.0, 1.6)), (0.1, 6, 3.2))
    # right wall: windows (x=+4.5) between z 0.9 and 2.6
    box('cl_rlow', c, M['wall_cream'], O + Vector((4.55, 0, 0.45)), (0.1, 8, 0.9))
    box('cl_rtop', c, M['wall_cream'], O + Vector((4.55, 0, 2.9)), (0.1, 8, 0.6))
    for y in (-3.95, -1.3, 1.3, 3.95):
        box('cl_rpost', c, M['wall_cream'], O + Vector((4.55, y, 1.75)), (0.1, 0.25, 1.7))
    box('cl_rglass', c, M['glass'], O + Vector((4.55, 0, 1.75)), (0.02, 8, 1.7))
    for y in (-2.6, 0, 2.6):
        box('cl_mull', c, M['wood'], O + Vector((4.52, y, 1.75)), (0.04, 0.04, 1.7))
    box('cl_outside', c, M['grass'], O + Vector((12, 0, -0.3)), (14, 30, 0.02))
    for i, y in enumerate((-8, -2, 4, 9)):
        tree(f'cl_tree{i}', c, O + Vector((9 + (i % 2) * 3, y, -0.3)), h=6, r=2.2, seed=80 + i)
    # whiteboard + teacher desk + flag + clock
    box('cl_board', c, M['board'], O + Vector((0, 3.99, 1.6)), (3.6, 0.02, 1.2))
    box('cl_bframe', c, M['board_frame'], O + Vector((0, 3.98, 0.98)), (3.7, 0.08, 0.04))
    S.board = plane('cl_boardtxt', c, M['board'], O + Vector((0, 3.975, 1.6)), 3.5, 1.1, rot=(math.radians(90), 0, math.radians(180)))
    desk('cl_tdesk', c, O + Vector((-2.6, 2.9, 0)), w=1.2, d=0.6, h=0.76)
    cyl('cl_clock', c, M['plastic_white'], O + Vector((2.8, 3.99, 2.5)), O + Vector((2.8, 3.95, 2.5)), 0.16, seg=32)
    S.desks = {}
    S.chairs = {}
    S.cols = (-2.7, -0.9, 0.9, 2.7)
    S.rows = (1.8, 0.6, -0.6)
    for ci, x in enumerate(S.cols):
        for ri, y in enumerate(S.rows):
            for k, dx in enumerate((-0.33, 0.33)):
                p = O + Vector((x + dx, y, 0))
                S.desks[(ci, ri, k)] = desk(f'cl_desk_{ci}{ri}{k}', c, p, rot=0)
                S.chairs[(ci, ri, k)] = chair(f'cl_chair_{ci}{ri}{k}', c, p + Vector((0, -0.42, 0)), rot=math.pi)
    # wall posters
    for i, (x, col) in enumerate(((-3.6, 'book_b'), (3.2, 'book_g'), (-1.6, 'book_y'))):
        box(f'cl_poster{i}', c, M[col], O + Vector((x, -3.99, 1.8)), (0.6, 0.02, 0.8))
    for i in range(3):
        box(f'cl_fl{i}', c, M['fl_tube'], O + Vector((-2.5 + i * 2.5, 0, 3.15)), (0.08, 1.2, 0.03))
    S.l_day = new_coll('L_class_day', root)
    sun = new_light('cl_sun', S.l_day, 'SUN', 3.2, (1.0, 0.92, 0.8, 1), size=0.03)
    sun.rotation_euler = (math.radians(55), 0, math.radians(70))
    new_light('cl_win', S.l_day, 'AREA', 900, (0.92, 0.96, 1.0, 1), loc=O + Vector((5.5, 0, 1.8)), size=7,
              target=O + Vector((0, 0, 1.0)))
    new_light('cl_ceilfill', S.l_day, 'AREA', 350, (1, 1, 1, 1), loc=O + Vector((0, 0, 3.1)), size=6,
              target=O + Vector((0, 0, 0)))
    S.l_cold = new_coll('L_class_cold', root)
    sun = new_light('cl_sun_c', S.l_cold, 'SUN', 1.8, (0.85, 0.9, 1.0, 1), size=0.05)
    sun.rotation_euler = (math.radians(60), 0, math.radians(70))
    new_light('cl_win_c', S.l_cold, 'AREA', 700, (0.8, 0.9, 1.0, 1), loc=O + Vector((5.5, 0, 1.8)), size=7,
              target=O + Vector((0, 0, 1.0)))
    new_light('cl_ceil_c', S.l_cold, 'AREA', 250, (0.9, 0.95, 1.0, 1), loc=O + Vector((0, 0, 3.1)), size=6,
              target=O + Vector((0, 0, 0)))
    S.world = sky_world('W_class', '#a9c6e0', '#d9e6ee', '#eef0ea', strength=1.0)
    S.world_cold = sky_world('W_class_cold', '#8a9bab', '#bcc6cd', '#d6dad6', strength=0.8)
    return S


def build_canteen(root, A):
    """canteen: tables along X, open side to -Y. Her table in the corner (x=-3.2, y=2.2)."""
    m = mats()
    O = ORIG['canteen']
    c = _coll('canteen', root)
    S = SetInfo()
    S.coll = c
    S.O = O
    box('ca_floor', c, tile_mat('M_ca_floor', '#b9b2a2', '#b1aa99', '#867f70', scale=2.5, rough=0.35), O + Vector((0, 0, -0.01)), (12, 9, 0.02))
    box('ca_back', c, M['wall_cream'], O + Vector((0, 3.6, 1.6)), (12, 0.1, 3.2))
    box('ca_left', c, M['wall_cream'], O + Vector((-4.6, 0, 1.6)), (0.1, 9, 3.2))
    box('ca_roof', c, M['wall_white'], O + Vector((0, 0, 3.2)), (12, 9, 0.08))
    box('ca_counter', c, M['wall_green'], O + Vector((2.6, 3.0, 0.5)), (4, 0.8, 1.0))
    box('ca_ctop', c, M['metal_light'], O + Vector((2.6, 3.0, 1.02)), (4.1, 0.85, 0.04))
    for i in range(5):
        box(f'ca_pan{i}', c, M['tray'], O + Vector((1.0 + i * 0.8, 3.0, 1.1)), (0.5, 0.35, 0.12))
    S.tables = []
    for i, (x, y) in enumerate(((-3.2, 2.2), (0.0, 1.0), (2.8, 1.0), (0.0, -1.4), (2.8, -1.4), (-3.2, -1.2))):
        p = O + Vector((x, y, 0))
        rbox(f'ca_tab{i}', c, M['wood_light'], p + Vector((0, 0, 0.74)), (1.6, 0.75, 0.04), r=0.01)
        for sx in (-0.7, 0.7):
            box(f'ca_tl{i}', c, M['metal'], p + Vector((sx, 0, 0.37)), (0.04, 0.6, 0.74))
        for sy in (-0.62, 0.62):
            rbox(f'ca_ben{i}', c, M['wood'], p + Vector((0, sy, 0.44)), (1.6, 0.3, 0.04), r=0.008)
            for sx in (-0.7, 0.7):
                box(f'ca_bl{i}', c, M['metal'], p + Vector((sx, sy, 0.22)), (0.04, 0.04, 0.44))
        S.tables.append(p)
    for i in range(4):
        box(f'ca_fl{i}', c, M['fl_tube'], O + Vector((-3 + i * 2.2, 0.5, 3.14)), (0.08, 1.2, 0.03))
    box('ca_yard', c, M['grass'], O + Vector((0, -10, -0.02)), (30, 10, 0.02))
    for i, x in enumerate((-8, -2, 5, 10)):
        tree(f'ca_tree{i}', c, O + Vector((x, -9, 0)), h=5, r=2, seed=100 + i)
    sun = new_light('ca_sun', c, 'SUN', 1.6, (0.9, 0.93, 1.0, 1), size=0.06)
    sun.rotation_euler = (math.radians(50), 0, math.radians(200))
    new_light('ca_fill', c, 'AREA', 500, (0.92, 0.97, 1.0, 1), loc=O + Vector((0, 0, 3.0)), size=8, target=O)
    new_light('ca_front', c, 'AREA', 400, (0.85, 0.9, 1.0, 1), loc=O + Vector((0, -5, 2.0)), size=8,
              target=O + Vector((0, 1, 1)))
    S.world = sky_world('W_canteen', '#9aaab8', '#c5ced3', '#dadcd6', strength=0.9)
    return S


def build_toilet(root, A):
    """school toilet: tiled room 3 x 4; she leans on the back wall (y=+1.5) near x=0"""
    m = mats()
    O = ORIG['toilet']
    c = _coll('toilet', root)
    S = SetInfo()
    S.coll = c
    S.O = O
    box('wc_floor', c, M['wc_floor'], O + Vector((0, 0, -0.01)), (4, 4, 0.02))
    box('wc_back', c, M['wc_tile'], O + Vector((0, 1.55, 1.4)), (4, 0.1, 2.8))
    box('wc_left', c, M['wc_tile'], O + Vector((-1.55, 0, 1.4)), (0.1, 4, 2.8))
    box('wc_right', c, M['wc_tile'], O + Vector((2.05, 0, 1.4)), (0.1, 4, 2.8))
    box('wc_front', c, M['wc_tile'], O + Vector((0, -2.0, 1.4)), (4, 0.1, 2.8))
    box('wc_ceil', c, M['wall_white'], O + Vector((0, 0, 2.8)), (4, 4, 0.05))
    # stalls along the right
    for i, y in enumerate((-1.0, 0.3)):
        box(f'wc_stw{i}', c, M['plastic_blue'], O + Vector((1.05, y - 0.65, 1.0)), (1.9, 0.03, 1.9))
        box(f'wc_std{i}', c, M['plastic_blue'], O + Vector((0.12, y, 1.0)), (0.03, 1.2, 1.9))
    box('wc_sink', c, M['ceramic'], O + Vector((-1.25, -0.6, 0.85)), (0.45, 0.55, 0.18))
    box('wc_mirror', c, pmat('M_mirror', '#cfd6d8', 0.03, metal=1.0), O + Vector((-1.49, -0.6, 1.55)), (0.02, 0.6, 0.8))
    box('wc_vent', c, M['black'], O + Vector((-0.5, 1.49, 2.4)), (0.6, 0.02, 0.25))
    box('wc_fl', c, glow_mat('M_wc_fl', '#d8fff0', 5.0), O + Vector((0, 0, 2.76)), (0.08, 1.2, 0.03))
    new_light('wc_top', c, 'AREA', 220, (0.82, 1.0, 0.92, 1), loc=O + Vector((0, 0, 2.7)), size=1.2, target=O)
    new_light('wc_vent_l', c, 'AREA', 60, (0.75, 0.85, 1.0, 1), loc=O + Vector((-0.5, 1.4, 2.4)), size=0.5,
              target=O + Vector((0, 0, 0.5)))
    S.world = world_color('W_toilet', (0.05, 0.06, 0.06, 1), 1.0)
    return S


def build_bedroom(root, A):
    """bedroom 3.6 x 3.6; bed along +X wall, window on -Y wall, door on +Y wall at x=-1 opening to a warm hallway.
    She sits on the floor at (0.55, 0.0) leaning on the bed side, facing -X."""
    m = mats()
    O = ORIG['bedroom']
    c = _coll('bedroom', root)
    S = SetInfo()
    S.coll = c
    S.O = O
    box('br_floor', c, wood_mat('M_br_floor', '#5d4632', '#6e5540', scale=1.5), O + Vector((0, 0, -0.01)), (3.6, 3.6, 0.02))
    box('br_rug', c, M['rug'], O + Vector((-0.2, 0.0, 0.003)), (1.6, 1.2, 0.006))
    box('br_ceil', c, M['wall_room'], O + Vector((0, 0, 2.8)), (3.6, 3.6, 0.05))
    box('br_wE', c, M['wall_room'], O + Vector((1.85, 0, 1.4)), (0.1, 3.6, 2.8))
    box('br_wW', c, M['wall_room'], O + Vector((-1.85, 0, 1.4)), (0.1, 3.6, 2.8))
    # -Y wall with a window (x in [-0.6, 0.6], z in [1.0, 2.2])
    box('br_wS1', c, M['wall_room'], O + Vector((-1.225, -1.85, 1.4)), (1.25, 0.1, 2.8))
    box('br_wS2', c, M['wall_room'], O + Vector((1.225, -1.85, 1.4)), (1.25, 0.1, 2.8))
    box('br_wS3', c, M['wall_room'], O + Vector((0, -1.85, 0.5)), (1.2, 0.1, 1.0))
    box('br_wS4', c, M['wall_room'], O + Vector((0, -1.85, 2.5)), (1.2, 0.1, 0.6))
    box('br_wglass', c, M['glass'], O + Vector((0, -1.85, 1.6)), (1.2, 0.02, 1.2))
    box('br_wbar', c, M['wood'], O + Vector((0, -1.82, 1.6)), (0.04, 0.04, 1.2))
    for x in (-0.75, 0.75):
        o = box('br_curt', c, M['curtain'], O + Vector((x, -1.72, 1.5)), (0.35, 0.04, 2.0))
    # +Y wall with door hole x in [-1.45, -0.55], z < 2.05
    box('br_wN1', c, M['wall_room'], O + Vector((0.675, 1.85, 1.4)), (2.45, 0.1, 2.8))
    box('br_wN2', c, M['wall_room'], O + Vector((-1.65, 1.85, 1.4)), (0.3, 0.1, 2.8))
    box('br_wN3', c, M['wall_room'], O + Vector((-1.0, 1.85, 2.425)), (0.9, 0.1, 0.75))
    S.door = bpy.data.objects.new('br_door_hinge', None)
    c.objects.link(S.door)
    S.door.location = O + Vector((-1.45, 1.83, 0.012))
    d = rbox('br_door', c, M['door'], (0.45, 0, 1.015), (0.89, 0.04, 2.02), r=0.004)
    d.parent = S.door
    knob = cyl('br_knob', c, M['metal_light'], (0.8, -0.03, 1.0), (0.8, -0.07, 1.0), 0.025, seg=12)
    knob.parent = S.door
    # warm hallway behind the door
    box('br_hall_floor', c, M['floor_tile'], O + Vector((-1.0, 3.2, -0.01)), (3, 2.6, 0.02))
    box('br_hall_wall', c, M['wall_cream'], O + Vector((-1.0, 4.5, 1.4)), (3, 0.1, 2.8))
    box('br_hall_side', c, M['wall_cream'], O + Vector((-2.5, 3.2, 1.4)), (0.1, 2.6, 2.8))
    box('br_hall_side2', c, M['wall_cream'], O + Vector((0.5, 3.2, 1.4)), (0.1, 2.6, 2.8))
    box('br_hall_ceil', c, M['wall_white'], O + Vector((-1.0, 3.2, 2.8)), (3, 2.6, 0.05))
    S.hall_light = new_light('br_hall_light', c, 'AREA', 220, (1.0, 0.72, 0.42, 1), loc=O + Vector((-1.0, 3.3, 2.6)),
                             size=1.2, target=O + Vector((-1.0, 3.0, 0)))
    S.gap_light = new_light('br_gap', c, 'AREA', 0.0, (1.0, 0.7, 0.4, 1), loc=O + Vector((-1.0, 1.95, 0.02)), size=0.9,
                            target=O + Vector((-1.0, 0.5, 0.0)))
    S.gap_light.data.shape = 'RECTANGLE'
    S.gap_light.data.size_y = 0.03
    # bed along +X wall: x in [0.85, 1.8], y in [-1.0, 1.0]
    rbox('br_bedframe', c, M['wood'], O + Vector((1.32, 0.0, 0.2)), (0.95, 2.0, 0.4), r=0.01)
    rbox('br_mattress', c, M['fabric_bed'], O + Vector((1.32, 0.0, 0.5)), (0.92, 1.95, 0.2), r=0.06, seg=4)
    rbox('br_blanket', c, M['fabric_blue'], O + Vector((1.30, -0.3, 0.62)), (0.96, 1.3, 0.06), r=0.03, seg=3)
    rbox('br_pillow', c, M['plastic_white'], O + Vector((1.32, 0.78, 0.66)), (0.6, 0.35, 0.12), r=0.05, seg=4)
    # desk + lamp + shelf on the W wall
    desk('br_desk', c, O + Vector((-1.45, -0.5, 0)), rot=math.radians(90), w=1.1, d=0.55, h=0.74)
    cyl('br_lamp_base', c, M['metal'], O + Vector((-1.6, -0.9, 0.74)), O + Vector((-1.6, -0.9, 0.76)), 0.07)
    cyl('br_lamp_arm', c, M['metal'], O + Vector((-1.6, -0.9, 0.76)), O + Vector((-1.5, -0.85, 1.12)), 0.01)
    for i in range(6):
        box(f'br_book{i}', c, M[('book_r', 'book_b', 'book_g', 'book_y')[i % 4]],
            O + Vector((-1.62, -0.2 + i * 0.05, 0.86)), (0.2, 0.04, 0.24 - (i % 3) * 0.03))
    rbox('br_wardrobe', c, M['wood_light'], O + Vector((-1.5, 1.0, 1.0)), (0.6, 1.0, 2.0), r=0.01)
    box('br_frame1', c, M['wood'], O + Vector((1.79, 0.2, 1.45)), (0.02, 0.4, 0.3))
    S.moon = new_light('br_moon', c, 'AREA', 180, (0.55, 0.68, 1.0, 1), loc=O + Vector((0, -2.6, 2.0)), size=1.2,
                       target=O + Vector((0.4, 0.2, 0.3)))
    sun = new_light('br_moonsun', c, 'SUN', 0.35, (0.5, 0.62, 1.0, 1), size=0.05)
    sun.rotation_euler = (math.radians(60), 0, math.radians(15))
    S.amb = new_light('br_amb', c, 'AREA', 12, (0.45, 0.55, 0.85, 1), loc=O + Vector((0, 0, 2.7)), size=3, target=O)
    S.phone_light = new_light('br_phone_light', c, 'POINT', 0.0, (0.75, 0.85, 1.0, 1), loc=O, size=0.05)
    S.door_light = new_light('br_door_light', c, 'AREA', 0.0, (1.0, 0.74, 0.45, 1), loc=O + Vector((-1.0, 2.3, 1.1)),
                             size=1.0, target=O + Vector((0.2, 0.0, 0.6)))
    S.world = sky_world('W_night', '#0b1530', '#16244a', '#1c2a4f', strength=0.4)
    return S
