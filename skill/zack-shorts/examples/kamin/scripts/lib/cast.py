"""Cast for 'Kamin': generic Indonesian high-school students (white shirt / grey skirt or trousers), mum, dad."""
import bpy
from mathutils import Vector
from bu import new_coll, hexc
from humans import Human, recolor_material
from puppet import Puppet

ASIAN = dict(asian=0.85, caucasian=0.1, african=0.05)
WHITE = (0.80, 0.81, 0.80, 1)
GREY = (0.16, 0.165, 0.17, 1)


def split_mask(ob, z_split):
    """colour attribute UPPER = 1 above z_split (rest pose), so one cloth mesh can take two colours"""
    me = ob.data
    if 'UPPER' in me.color_attributes:
        return
    a = me.color_attributes.new('UPPER', 'FLOAT_COLOR', 'POINT')
    mw = ob.matrix_world
    for v, d in zip(me.vertices, a.data):
        z = (mw @ v.co).z
        u = 1.0 if z > z_split else 0.0
        d.color = (u, u, u, 1)


def two_tone(mat, top, bottom, keep_top=0.0, keep_bottom=0.35):
    """replace base colour by top/bottom colour chosen by the UPPER attribute; keep some texture detail"""
    def walk(nt):
        for n in list(nt.nodes):
            if n.bl_idname == 'ShaderNodeGroup' and n.node_tree:
                walk(n.node_tree)
            if n.bl_idname != 'ShaderNodeBsdfPrincipled':
                continue
            inp = n.inputs['Base Color']
            src = inp.links[0].from_socket if inp.links else None
            at = nt.nodes.new('ShaderNodeAttribute')
            at.attribute_name = 'UPPER'
            col = nt.nodes.new('ShaderNodeMix')
            col.data_type = 'RGBA'
            col.inputs['A'].default_value = bottom
            col.inputs['B'].default_value = top
            nt.links.new(at.outputs['Fac'], col.inputs['Factor'])
            keep = nt.nodes.new('ShaderNodeMix')                     # how much texture to keep
            keep.data_type = 'FLOAT'
            keep.inputs['A'].default_value = keep_bottom
            keep.inputs['B'].default_value = keep_top
            nt.links.new(at.outputs['Fac'], keep.inputs['Factor'])
            out = col.outputs['Result']
            if src is not None:
                hs = nt.nodes.new('ShaderNodeHueSaturation')
                hs.inputs['Saturation'].default_value = 0.0
                nt.links.new(src, hs.inputs['Color'])
                mul = nt.nodes.new('ShaderNodeMix')
                mul.data_type = 'RGBA'
                mul.blend_type = 'MULTIPLY'
                nt.links.new(keep.outputs[0], mul.inputs['Factor'])
                nt.links.new(col.outputs['Result'], mul.inputs['A'])
                nt.links.new(hs.outputs['Color'], mul.inputs['B'])
                out = mul.outputs['Result']
            nt.links.new(out, inp)
            if 'Roughness' in n.inputs and not n.inputs['Roughness'].links:
                n.inputs['Roughness'].default_value = 0.75
    if mat and mat.node_tree:
        walk(mat.node_tree)


def flat_tint(mat, rgb, keep=0.3):
    recolor_material(mat, rgb, sat=0.0, val=1.0)


def person(tag, parent, gender, skin, hair, clothes, eyebrows='eyebrow001', hair_tint=(0.035, 0.026, 0.022, 1),
           age=0.42, weight=0.5, muscle=0.5, race=ASIAN, uniform=True, top=WHITE, bottom=GREY, outfit_tint=None,
           waist=None):
    coll = new_coll('CH_' + tag, parent)
    h = Human(tag, coll, race, skin, hair, clothes + ['shoes01'], eyebrows=eyebrows, age=age, weight=weight,
              muscle=muscle, hair_tint=hair_tint, gender=gender)
    pp = Puppet(h)
    for o in h.objs:
        if o.type != 'MESH':
            continue
        if any(c in o.name for c in clothes):
            if uniform or outfit_tint:
                z = waist if waist is not None else pp.hip0.z + 0.07
                split_mask(o, z)
                for m in o.data.materials:
                    two_tone(m, top, bottom, keep_top=0.12 if not uniform else 0.0)
        if 'shoes01' in o.name:
            for m in o.data.materials:
                recolor_material(m, (0.02, 0.02, 0.022, 1), sat=0.0, val=0.5)
        if hair in o.name:
            for m in o.data.materials:
                for n in m.node_tree.nodes:
                    if n.bl_idname == 'ShaderNodeBsdfPrincipled':
                        n.inputs['Specular IOR Level'].default_value = 0.2
                        n.inputs['Roughness'].default_value = 0.55
    pp.coll = coll
    return pp
