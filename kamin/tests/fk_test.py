import sys, math, bpy
R='/Users/modinity/Documents/Personal/vidMasterExplainerClaude'
for p in (R+'/scripts/lib', R+'/nguap/scripts/lib', R+'/kamin/scripts/lib'): sys.path.insert(0,p)
from mathutils import Vector
import puppet as PU, poses as PO, cast
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
sc=bpy.context.scene
g = cast.person('g', sc.collection, 0.0, 'young_asian_female', 'ponytail01', ['female_elegantsuit01'])
Ps=[PO.tie_shoe(g), PO.all_fours(g), PO.sit_floor_hug(g), dict(PO.stand(g), spine=(20,30,10), neck=(10,-20,5), head=(15,25,-5), cl=(0,5,5))]
for i,P in enumerate(Ps):
    P['at']=Vector((1.0*i, 2, 0.1)); P['face']=37*i
    g.pose(i+1,P)
PU.BK.flush()
for i,P in enumerate(Ps):
    sc.frame_set(i+1)
    pb=g.rig.pose.bones['head']
    true=g.rig.matrix_world @ pb.matrix @ g.rest['head'].inverted() @ g.eyes0
    sh=g.rig.matrix_world @ g.rig.pose.bones['upperarm01.R'].head
    import mathutils
    shp = Vector(P['at']) + mathutils.Matrix.Rotation(math.radians(P['face']),3,'Z') @ g.sh_pt(P,'R')
    print('FK', i, (true-g.eye_world(P)).length, (sh-shp).length)
