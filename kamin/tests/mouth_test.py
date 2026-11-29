import sys, math, bpy
R='/Users/modinity/Documents/Personal/vidMasterExplainerClaude'
for p in (R+'/scripts/lib', R+'/nguap/scripts/lib', R+'/kamin/scripts/lib'): sys.path.insert(0,p)
from mathutils import Vector
import puppet as PU, poses as PO, cast
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
sc=bpy.context.scene
g = cast.person('g', sc.collection, 0.0, 'young_asian_female', 'ponytail01', ['female_elegantsuit01'])
variants=[(-0.5,0.2,-0.5),(-0.4,0.3,-0.3),(-0.5,0.0,-0.6),(-0.3,0.5,-0.2),(-0.6,-0.2,-0.4)]
for i,pole in enumerate(variants):
    P=PO.stand(g); PO.hand_mouth(P,g,'R',1.0); P['apole_R']=Vector(pole); P['at']=(0,0,0); P['face']=0
    g.pose(i+1,P)
PU.BK.flush()
for i,pole in enumerate(variants):
    sc.frame_set(i+1)
    P=PO.stand(g); PO.hand_mouth(P,g,'R',1.0)
    w=g.rig.matrix_world@g.rig.pose.bones['wrist.R'].head
    el=g.rig.matrix_world@g.rig.pose.bones['lowerarm01.R'].head
    print('MOUTH', pole, 'tgt', tuple(round(x,3) for x in P['hand_R']), 'wrist', tuple(round(x,3) for x in w), 'err', round((w-Vector(P['hand_R'])).length,3), 'elbow', tuple(round(x,2) for x in el))
print('arm', g.arm, 'sh', tuple(g.sh['R']))
