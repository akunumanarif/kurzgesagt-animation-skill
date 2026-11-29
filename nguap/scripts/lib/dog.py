"""Procedural sitting dog (metaballs) with a hinged lower jaw, squinting lids and ear flaps.
dog = Dog(coll, origin); dog.key(f, jaw=0..1, squint=0..1, head_up=0..1)"""
import bpy, math
from mathutils import Vector, Euler
from bu import *

FUR = '#c98a4b'
FUR_LIGHT = '#f0d2a6'
FUR_DARK = '#6b3f1f'


def fur_mat(name, col, col2, scale=60.0):
    m = new_mat(name)
    t = NT(m)
    bs = t.n('ShaderNodeBsdfPrincipled')
    tc = t.n('ShaderNodeTexCoord')
    nz = t.n('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 6.0
    t.l(tc.outputs['Object'], nz.inputs['Vector'])
    rp = t.n('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].color = hexc(col2)
    rp.color_ramp.elements[1].color = hexc(col)
    rp.color_ramp.elements[0].position = 0.2
    rp.color_ramp.elements[1].position = 0.75
    t.l(nz.outputs['Fac'], rp.inputs['Fac'])
    t.l(rp.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.85
    try:
        bs.inputs['Sheen Weight'].default_value = 0.6
        bs.inputs['Sheen Tint'].default_value = hexc(col2)
    except KeyError:
        pass
    bmp = t.n('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.25
    nz2 = t.n('ShaderNodeTexNoise')
    nz2.inputs['Scale'].default_value = scale * 6
    t.l(tc.outputs['Object'], nz2.inputs['Vector'])
    t.l(nz2.outputs['Fac'], bmp.inputs['Height'])
    t.l(bmp.outputs['Normal'], bs.inputs['Normal'])
    t.l(bs.outputs[0], t.out.inputs['Surface'])
    return m


def mo(name, mesh, coll, mat, loc=(0, 0, 0), scale=1.0, rot=None):
    ob = mesh_obj(name, mesh, coll, mat, loc=loc, scale=scale)
    if rot:
        ob.rotation_euler = rot
    return ob


def cone_mesh(name, r, h):
    return cyl_mesh(name, r=r, depth=h, seg=12, r2=0.0)


def plain_mat(name, col, rough=0.5, spec=0.5):
    m = new_mat(name)
    t = NT(m)
    bs = t.n('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = hexc(col)
    bs.inputs['Roughness'].default_value = rough
    t.l(bs.outputs[0], t.out.inputs['Surface'])
    return m


def mball(name, coll, mat, family, elems, res=0.02):
    mb = bpy.data.metaballs.new(family)
    mb.resolution = res
    mb.render_resolution = res * 0.6
    mb.threshold = 0.6
    for typ, co, r, size in elems:
        e = mb.elements.new()
        e.type = typ
        e.co = co
        e.radius = r
        if typ == 'ELLIPSOID':
            e.size_x, e.size_y, e.size_z = size
        elif typ == 'CAPSULE':
            e.size_x = size[0]
    ob = bpy.data.objects.new(name, mb)
    coll.objects.link(ob)
    mb.materials.append(mat)
    return ob


class Dog:
    def __init__(self, coll, origin=(0, 0, 0), yaw=0.0, s=1.0):
        self.coll = coll
        fur = fur_mat('M_dog_fur', FUR, '#b07440', 140)
        furl = fur_mat('M_dog_furl', FUR_LIGHT, '#e2bd8a', 140)
        dark = fur_mat('M_dog_dark', FUR_DARK, '#55301a', 140)
        black = plain_mat('M_dog_black', '#0b0806', 0.18)
        eyem = plain_mat('M_dog_eye', '#2a1408', 0.05)
        mouth = plain_mat('M_dog_mouth', '#5a1418', 0.6)
        tongue = plain_mat('M_dog_tongue', '#e0707a', 0.35)
        teeth = plain_mat('M_dog_teeth', '#f4efe2', 0.3)
        self.root = bpy.data.objects.new('dog_root', None)
        coll.objects.link(self.root)
        self.root.location = origin
        self.root.rotation_euler = (0, 0, yaw)
        self.root.scale = (s, s, s)
        S = 1.5  # metaball radius compensation (threshold 0.6)
        # body: sitting, facing -Y. hips at back (+Y), chest up front
        body = mball('dog_body', coll, fur, 'dogbody', [
            ('ELLIPSOID', (0, 0.10, 0.22), 0.20 * S, (0.95, 1.2, 0.85)),     # haunches
            ('ELLIPSOID', (0, -0.02, 0.40), 0.17 * S, (0.85, 0.95, 1.35)),   # chest/torso up
            ('ELLIPSOID', (0, -0.08, 0.58), 0.12 * S, (0.8, 0.85, 1.1)),     # neck base
            ('CAPSULE', (0.09, -0.12, 0.16), 0.045 * S, (0.13,)),           # front legs (vertical via rotation below)
            ('CAPSULE', (-0.09, -0.12, 0.16), 0.045 * S, (0.13,)),
            ('ELLIPSOID', (0.16, 0.10, 0.12), 0.10 * S, (0.7, 1.4, 0.9)),   # back thighs
            ('ELLIPSOID', (-0.16, 0.10, 0.12), 0.10 * S, (0.7, 1.4, 0.9)),
            ('ELLIPSOID', (0.10, -0.15, 0.02), 0.05 * S, (1.0, 1.6, 0.6)),  # paws
            ('ELLIPSOID', (-0.10, -0.15, 0.02), 0.05 * S, (1.0, 1.6, 0.6)),
            ('CAPSULE', (0, 0.32, 0.10), 0.035 * S, (0.12,)),               # tail
        ])
        for e in list(body.data.elements)[3:5]:
            e.rotation = Euler((0, math.radians(90), 0)).to_quaternion()
        list(body.data.elements)[-1].rotation = Euler((0, 0, math.radians(90))).to_quaternion()
        chest = mball('dog_chest', coll, furl, 'dogchest', [
            ('ELLIPSOID', (0, -0.13, 0.42), 0.11 * S, (0.75, 0.6, 1.3))])
        body.parent = self.root
        chest.parent = self.root
        # head pivot (neck), head, jaw pivot
        self.neck = bpy.data.objects.new('dog_neck', None)
        coll.objects.link(self.neck)
        self.neck.parent = self.root
        self.neck.location = (0, -0.10, 0.66)
        head = mball('dog_head', coll, fur, 'doghead', [
            ('ELLIPSOID', (0, -0.02, 0.10), 0.13 * S, (1.0, 1.05, 0.92)),    # skull
            ('ELLIPSOID', (0, -0.18, 0.06), 0.07 * S, (0.78, 1.6, 0.58)),   # upper muzzle
        ])
        head.parent = self.neck
        muz = mball('dog_muzzle', coll, furl, 'dogmuz', [
            ('ELLIPSOID', (0, -0.265, 0.055), 0.042 * S, (1.0, 1.0, 0.55))])
        muz.parent = self.neck
        self.head_center = Vector((0, -0.02, 0.10))
        nose = mo('dog_nose', uv_sphere_mesh('dog_nose_m', 24, 12, 1.0), coll, black,
                        loc=(0, -0.318, 0.08), scale=(0.024, 0.02, 0.018))
        nose.parent = self.neck
        self.eyes = []
        self.lids = []
        for sx in (1, -1):
            ey = mo(f'dog_eye{sx}', uv_sphere_mesh('dog_eye_m', 24, 12, 1.0), coll, eyem,
                          loc=(0.056 * sx, -0.122, 0.148), scale=0.017)
            ey.parent = self.neck
            self.eyes.append(ey)
            lid = mo(f'dog_lid{sx}', uv_sphere_mesh('dog_lid_m', 24, 12, 1.0), coll, fur,
                           loc=(0.056 * sx, -0.121, 0.148), scale=(1e-4, 1e-4, 1e-4))
            lid.parent = self.neck
            self.lids.append(lid)
            ear = mo(f'dog_ear{sx}', uv_sphere_mesh('dog_ear_m', 24, 12, 1.0), coll, dark,
                           loc=(0.112 * sx, 0.01, 0.08), scale=(0.02, 0.07, 0.13),
                           rot=(math.radians(-10), math.radians(-18 * sx), math.radians(10 * sx)))
            ear.parent = self.neck
        # mouth interior (visible when jaw drops)
        self.inner = inner = mo('dog_inner', uv_sphere_mesh('dog_inner_m', 24, 12, 1.0), coll, mouth,
                         loc=(0, -0.16, 0.028), scale=(0.034, 0.085, 0.026))
        inner.parent = self.neck
        self.jaw = bpy.data.objects.new('dog_jaw_pivot', None)
        coll.objects.link(self.jaw)
        self.jaw.parent = self.neck
        self.jaw.location = (0, -0.06, 0.03)
        jaw = mball('dog_jaw', coll, furl, 'dogjaw', [
            ('ELLIPSOID', (0, -0.11, -0.025), 0.05 * S, (0.85, 1.6, 0.45))])
        jaw.parent = self.jaw
        tg = mo('dog_tongue', uv_sphere_mesh('dog_tongue_m', 24, 12, 1.0), coll, tongue,
                      loc=(0, -0.12, 0.004), scale=(0.038, 0.085, 0.014))
        tg.parent = self.jaw
        for sx in (1, -1):
            fang = mo(f'dog_lfang{sx}', cone_mesh('dog_fang_m2', 0.007, 0.022), coll, teeth,
                            loc=(0.024 * sx, -0.17, 0.0), scale=0.7)
            fang.parent = self.jaw

    def world_head(self):
        return self.neck.matrix_world @ self.head_center

    def key(self, f, jaw=0.0, squint=0.0, head_up=0.0, tilt=0.0):
        self.jaw.rotation_euler = (math.radians(42 * jaw), 0, 0)
        self.jaw.keyframe_insert('rotation_euler', frame=f)
        self.neck.rotation_euler = (math.radians(-28 * head_up), math.radians(tilt), 0)
        self.neck.keyframe_insert('rotation_euler', frame=f)
        k = min(1.0, jaw * 3)
        self.inner.scale = (0.034 * k + 1e-4, 0.085 * k + 1e-4, 0.026 * k + 1e-4)
        self.inner.keyframe_insert('scale', frame=f)
        for lid in self.lids:
            q = min(1.0, squint * 3)
            lid.scale = (0.0195 * q + 1e-4, 0.0195 * q + 1e-4, 0.0185 * q + 1e-4)
            lid.location.z = 0.148 + 0.016 * (1 - squint)
            lid.keyframe_insert('scale', frame=f)
            lid.keyframe_insert('location', frame=f)
