"""Realistic humans via MPFB (MakeHuman for Blender, CC0 assets) + ARKit face units for expressions."""
import bpy, math, importlib
from mathutils import Vector, Matrix
from bu import *

_HS = importlib.import_module('bl_ext.user_default.mpfb.services.humanservice').HumanService
_FS = importlib.import_module('bl_ext.user_default.mpfb.services.faceservice').FaceService


class Human:
    def __init__(self, tag, coll, race, skin, hair, clothes, eyebrows='eyebrow001', age=0.5, weight=0.55,
                 muscle=0.55, hair_tint=None, gender=1.0):
        before = set(bpy.data.objects)
        hi = _HS._create_default_human_info_dict()
        hi['phenotype'].update(dict(gender=gender, age=age, muscle=muscle, weight=weight, height=0.5, proportions=0.6))
        hi['phenotype']['race'] = race
        hi.update(dict(eyes='high-poly/high-poly.mhclo', eyebrows=f'{eyebrows}/{eyebrows}.mhclo',
                       eyelashes='eyelashes01/eyelashes01.mhclo', teeth='teeth_base/teeth_base.mhclo',
                       tongue='tongue01/tongue01.mhclo', hair=f'{hair}/{hair}.mhclo',
                       skin_mhmat=f'{skin}/{skin}.mhmat', skin_material_type='ENHANCED_SSS',
                       eyes_material_type='MAKESKIN', clothes=[f'{c}/{c}.mhclo' for c in clothes],
                       alternative_materials={}))
        st = _HS.get_default_deserialization_settings()
        st['override_rig'] = 'default'
        st['subdiv_levels'] = 1
        self.body = _HS.deserialize_from_dict(hi, st)
        _FS.load_targets(self.body, load_microsoft_visemes=False, load_arkit_faceunits=True)
        _FS.interpolate_targets(self.body)
        self.objs = [o for o in bpy.data.objects if o not in before]
        self.rig = next(o for o in self.objs if o.type == 'ARMATURE')
        for o in self.objs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
            o.name = f'{tag}_{o.name}'
            if o.type == 'MESH' and o.data.shape_keys:
                for kb in o.data.shape_keys.key_blocks:
                    kb.slider_max = 2.0
        self.meshes = [o for o in self.objs if o.type == 'MESH' and o.data.shape_keys]
        self.tag = tag
        self.flush = self._add_flush()
        if hair_tint:
            for o in self.objs:
                if 'short' in o.name or hair in o.name or 'hair' in o.name.lower() or 'eyebrow' in o.name:
                    for m in o.data.materials:
                        tint_material(m, hair_tint, 0.85)
        eo = next(o for o in self.objs if o.name.endswith('high-poly'))
        ec = [eo.matrix_world @ v.co for v in eo.data.vertices]
        self.eyes = sum(ec, Vector()) / len(ec)
        self.eye_front_y = min(c.y for c in ec)
        bw = lambda b: self.rig.matrix_world @ self.rig.data.bones[b].head_local
        self.lm = {b: bw(b) for b in ('head', 'neck01', 'neck03', 'spine01', 'spine03', 'spine05', 'jaw', 'clavicle.R',
                                      'upperarm01.R', 'wrist.R')}
        self._ik = None

    # ---- expressions
    def key_expr(self, f, expr):
        """expr: dict name->value (missing names -> 0 for all faceunits we touch)"""
        for o in self.meshes:
            kbs = o.data.shape_keys.key_blocks
            for k, v in expr.items():
                kb = kbs.get(k)
                if kb is not None:
                    kb.value = v
                    kb.keyframe_insert('value', frame=f)

    def _add_flush(self):
        """insert a red 'flush' tint into the skin shader; returns the Value socket to animate (0..1)"""
        m = self.body.data.materials[0]
        grp = next(n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeGroup')
        nt = grp.node_tree
        bsdf = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
        lk = bsdf.inputs['Base Color'].links[0]
        src = lk.from_socket
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['B'].default_value = (1.0, 0.38, 0.34, 1)
        val = nt.nodes.new('ShaderNodeValue')
        val.name = 'FLUSH'
        val.outputs[0].default_value = 0.0
        nt.links.new(val.outputs[0], mix.inputs['Factor'])
        nt.links.new(src, mix.inputs['A'])
        nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
        return val.outputs[0]

    def key_flush(self, f, v):
        self.flush.default_value = v
        self.flush.keyframe_insert('default_value', frame=f)

    # ---- posing
    def pb(self, name):
        return self.rig.pose.bones[name]

    def relax_arms(self, side_angle=42):
        """bring the A-pose arms down by the sides"""
        for s, sg in (('L', -1), ('R', 1)):
            b = self.pb(f'upperarm01.{s}')
            b.rotation_mode = 'XYZ'
            b.rotation_euler = (0, 0, math.radians(side_angle) * sg)

    def hand_ik(self, coll):
        """IK for the right hand: returns (target empty, ik constraint)"""
        if self._ik:
            return self._ik
        tgt = bpy.data.objects.new(self.tag + '_hand_tgt', None)
        coll.objects.link(tgt)
        pole = bpy.data.objects.new(self.tag + '_pole', None)
        coll.objects.link(pole)
        pole.location = self.eyes + Vector((-0.45, 0.1, -0.5))
        c = self.pb('lowerarm02.R').constraints.new('IK')
        c.target, c.chain_count, c.pole_target, c.pole_angle = tgt, 4, pole, math.radians(-90)
        cr = self.pb('wrist.R').constraints.new('COPY_ROTATION')
        cr.target = tgt
        for f in ('finger2', 'finger3', 'finger4', 'finger5'):
            for j, a in ((1, 10), (2, 14), (3, 10)):
                b = self.rig.pose.bones.get(f'{f}-{j}.R')
                if b:
                    b.rotation_mode = 'XYZ'
                    b.rotation_euler = (math.radians(a), 0, 0)
        self._ik = (tgt, c, cr)
        return self._ik

    def cover_pose(self, dz=-0.10):
        """wrist location + rotation for 'hand over nose and mouth' (verified in tests: variant nx)"""
        Y = Vector((1, 0, 0.15)).normalized()
        X = Vector((0, -1, 0))
        X = (X - Y * X.dot(Y)).normalized()
        Z = X.cross(Y)
        M = Matrix((X, Y, Z)).transposed()
        return self.eyes + Vector((-0.085, -0.118, dz)), M.to_euler()


def tint_material(mat, rgb, fac):
    """multiply the base colour of every Principled BSDF (also inside groups) by rgb"""
    def walk(nt):
        for n in list(nt.nodes):
            if n.bl_idname == 'ShaderNodeGroup' and n.node_tree:
                walk(n.node_tree)
            if n.bl_idname == 'ShaderNodeBsdfPrincipled':
                inp = n.inputs['Base Color']
                mix = nt.nodes.new('ShaderNodeMix')
                mix.data_type = 'RGBA'
                mix.blend_type = 'MULTIPLY'
                mix.inputs['Factor'].default_value = fac
                mix.inputs['B'].default_value = rgb
                if inp.links:
                    nt.links.new(inp.links[0].from_socket, mix.inputs['A'])
                else:
                    mix.inputs['A'].default_value = inp.default_value
                nt.links.new(mix.outputs['Result'], inp)
    if mat and mat.node_tree:
        walk(mat.node_tree)


def xray_mat(name='M_xray', color='#9fe4ff', strength=1.6, power=2.2, base=0.03):
    m = new_mat(name)
    t = NT(m)
    lw = t.n('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.45
    pw = t.n('ShaderNodeMath', operation='POWER')
    pw.inputs[1].default_value = power
    t.l(lw.outputs['Facing'], pw.inputs[0])
    mul = t.n('ShaderNodeMath', operation='MULTIPLY_ADD')
    mul.inputs[1].default_value = strength
    mul.inputs[2].default_value = base
    t.l(pw.outputs[0], mul.inputs[0])
    em = t.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexc(color)
    t.l(mul.outputs[0], em.inputs['Strength'])
    tr = t.n('ShaderNodeBsdfTransparent')
    add = t.n('ShaderNodeAddShader')
    t.l(em.outputs[0], add.inputs[0])
    t.l(tr.outputs[0], add.inputs[1])
    t.l(add.outputs[0], t.out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m.use_transparency_overlap = False
    return m


def xray_copy(human, coll, mat, tag='xr', skip=('eyelash', 'eyebrow', 'teeth', 'tongue', 'short', 'hair', 'high-poly'),
              keep_masks=False):
    """linked duplicates of the human meshes (sharing shape keys + rig) with an x-ray material override"""
    out = []
    for o in human.objs:
        if o.type != 'MESH' or any(s in o.name for s in skip):
            continue
        d = o.copy()
        coll.objects.link(d)
        d.name = f'{tag}_{o.name}'
        for sl in d.material_slots:
            sl.link = 'OBJECT'
            sl.material = mat
        for md in list(d.modifiers):
            if not keep_masks and md.type == 'MASK' and md.name.startswith('Delete'):
                d.modifiers.remove(md)
        out.append(d)
    return out


def recolor_material(mat, rgb, sat=0.0, val=1.0):
    """desaturate every Principled base colour (also inside groups), then multiply by rgb"""
    def walk(nt):
        for n in list(nt.nodes):
            if n.bl_idname == 'ShaderNodeGroup' and n.node_tree:
                walk(n.node_tree)
            if n.bl_idname == 'ShaderNodeBsdfPrincipled':
                inp = n.inputs['Base Color']
                if not inp.links:
                    inp.default_value = rgb
                    continue
                src = inp.links[0].from_socket
                hs = nt.nodes.new('ShaderNodeHueSaturation')
                hs.inputs['Saturation'].default_value = sat
                hs.inputs['Value'].default_value = val
                mix = nt.nodes.new('ShaderNodeMix')
                mix.data_type = 'RGBA'
                mix.blend_type = 'MIX'
                mix.inputs['Factor'].default_value = 0.85
                mix.inputs['B'].default_value = rgb
                nt.links.new(src, hs.inputs['Color'])
                nt.links.new(hs.outputs['Color'], mix.inputs['A'])
                nt.links.new(mix.outputs['Result'], inp)
    if mat and mat.node_tree:
        walk(mat.node_tree)
