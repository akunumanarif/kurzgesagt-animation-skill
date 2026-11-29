import sys, math, bpy
R='/Users/modinity/Documents/Personal/vidMasterExplainerClaude'
for p in (R+'/scripts/lib', R+'/nguap/scripts/lib', R+'/kamin/scripts/lib'): sys.path.insert(0,p)
import bu
from bu import *
from mathutils import Vector
import puppet as PU, poses as PO, cast
import os
if os.environ.get('APA'): PU.APA.update(L=float(os.environ['APA'].split(',')[0]), R=float(os.environ['APA'].split(',')[1]))
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
sc = bpy.context.scene
root = sc.collection
g = cast.person('g', root, 0.0, 'young_asian_female', 'ponytail01', ['female_elegantsuit01'], eyebrows='eyebrow010')
b = cast.person('b', root, 1.0, 'young_asian_male', 'short02', ['male_casualsuit01'])
POSES = [
 ('stand', lambda pp,t: PO.stand(pp)),
 ('walk0', lambda pp,t: PO.walk(pp,0.0)),
 ('walk1', lambda pp,t: PO.walk(pp,0.26)),
 ('sitchair', lambda pp,t: PO.sit_chair(pp)),
 ('hug', lambda pp,t: dict(PO.sit_floor_hug(pp), expr=PO.CRY)),
 ('crouch', lambda pp,t: PO.crouch_pick(pp)),
 ('tie', lambda pp,t: PO.tie_shoe(pp)),
 ('fours', lambda pp,t: dict(PO.all_fours(pp), expr=PO.SCREAM)),
 ('sitfall', lambda pp,t: PO.sit_fallen(pp)),
 ('mouth', lambda pp,t: dict(PO.hand_mouth(PO.stand(pp), pp), expr=PO.CRY)),
 ('phone', lambda pp,t: dict(PO.phone_hold(PO.stand(pp), pp, two=True), expr=PO.EMPTY)),
 ('rec', lambda pp,t: dict(PO.phone_up(PO.laugh(pp,0.3), pp))),
 ('point', lambda pp,t: PO.point_at(PO.laugh(pp,0.1), pp)),
 ('mouthL', lambda pp,t: dict(PO.hand_mouth(PO.stand(pp), pp, side='L'), expr=PO.SCREAM)),
]
for i,(n,fn) in enumerate(POSES):
    for pp, x in ((g, 0.0), (b, 5.0)):
        P = fn(pp, 0.0); P['at'] = (x, 0, 0); P['face'] = 0
        pp.pose(i+1, P)
print('keys', PU.BK.flush())
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); root.objects.link(cam); sc.camera=cam
cam.data.lens=35
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun','SUN')); root.objects.link(sun); sun.rotation_euler=(0.7,0.3,0.5); sun.data.energy=3.5
fl = bpy.data.objects.new('fl', bpy.data.meshes.new('fl')); root.objects.link(fl)
import bmesh; bm=bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1,y_segments=1,size=5); bm.to_mesh(fl.data)
w = bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.5,0.52,0.58,1)
sc.render.resolution_x=600; sc.render.resolution_y=800; sc.render.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=8
sc.view_settings.view_transform='AgX'
out=sys.argv[-1]
views = sys.argv[-2].split(',')
for i,(n,fn) in enumerate(POSES):
    sc.frame_set(i+1)
    for v in views:
        a = math.radians(float(v))
        cam.location = (3.2*math.sin(a), -3.2*math.cos(a), 0.9)
        look_at(cam, (0,-0.15,0.62))
        sc.render.filepath=f'{out}/{n}_{v}.png'; bpy.ops.render.render(write_still=True)
