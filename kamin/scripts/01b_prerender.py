"""Render the face (for the mocking sticker) or the phone POV (for the REC screen) from the built project.
  blender -b kamin/project.blend -S s25_look -P kamin/scripts/01b_prerender.py -- face
  blender -b kamin/project.blend -S s23_rec  -P kamin/scripts/01b_prerender.py -- pov"""
import bpy, sys
from pathlib import Path
from mathutils import Vector

mode = sys.argv[sys.argv.index('--') + 1]
ROOT = Path(bpy.data.filepath).parent
OUT = ROOT / 'assets'
sc = bpy.context.scene


def eyes(tag):
    dg = bpy.context.evaluated_depsgraph_get()
    ob = bpy.data.objects[f'{tag}_Human.high-poly'].evaluated_get(dg)
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    return sum(vs, Vector()) / len(vs)


def front(tag):
    dg = bpy.context.evaluated_depsgraph_get()
    rig = bpy.data.objects[f'{tag}_Human.rig'].evaluated_get(dg)
    pb = rig.pose.bones['head']
    rest = rig.data.bones['head'].matrix_local
    return (rig.matrix_world.to_3x3() @ pb.matrix.to_3x3() @ rest.to_3x3().inverted() @ Vector((0, -1, 0))).normalized()


def shoot(frame, loc, tgt, lens, res, path, hide=()):
    sc.frame_set(frame)
    cd = bpy.data.cameras.new('tmpcam')
    cam = bpy.data.objects.new('tmpcam', cd)
    sc.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    cd.dof.use_dof = False
    sc.camera = cam
    for o in hide:
        o.hide_render = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if mode == 'face':
    f = sc.frame_start + 70
    sc.frame_set(f)
    e = eyes('N')
    d = front('N')
    shoot(f, e + d * 0.5 + Vector((0, 0, 0.02)), e + Vector((0, 0, -0.035)), 75, (600, 600), OUT / 'face_raw.png')
else:
    f = sc.frame_start + 40
    sc.frame_set(f)
    et, en = eyes('T'), eyes('N')
    loc = et + (en - et).normalized() * 0.3
    shoot(f, loc, en + Vector((0, 0, -0.3)), 24, (660, 1440), OUT / 'pov_raw.png',
          hide=[o for o in bpy.data.objects if o.name.startswith('cl_phone_T')])
print('prerender ok')
