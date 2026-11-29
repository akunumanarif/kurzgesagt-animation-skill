import sys, math, bpy
R='/Users/modinity/Documents/Personal/vidMasterExplainerClaude'
for p in (R+'/scripts/lib', R+'/nguap/scripts/lib', R+'/kamin/scripts/lib'): sys.path.insert(0,p)
from mathutils import Vector
import puppet as PU, poses as PO, cast
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
sc=bpy.context.scene
g = cast.person('g', sc.collection, 0.0, 'young_asian_female', 'ponytail01', ['female_elegantsuit01'])
rig=g.rig
tests={'mouth':lambda: PO.hand_mouth(PO.stand(g),g),'phone':lambda: PO.phone_hold(PO.stand(g),g,two=True),
 'rec':lambda: PO.phone_up(PO.stand(g),g),'point':lambda: PO.point_at(PO.stand(g),g),'tie':lambda: PO.tie_shoe(g),
 'fours':lambda: PO.all_fours(g),'hug':lambda: PO.sit_floor_hug(g),'stand':lambda: PO.stand(g),'chair':lambda: PO.sit_chair(g)}
for i,(n,fn) in enumerate(tests.items()): g.pose(i+1, fn())
PU.BK.flush()
def run(apa,kpa):
    for s in 'LR':
        rig.pose.bones[f'lowerarm02.{s}'].constraints['IK'].pole_angle=math.radians(apa[s])
        rig.pose.bones[f'lowerleg02.{s}'].constraints['IK'].pole_angle=math.radians(kpa)
    out=[]
    for i,n in enumerate(tests):
        sc.frame_set(i+1)
        line=n
        for s in 'LR':
            w=rig.matrix_world@rig.pose.bones[f'wrist.{s}'].head
            t=g.ctl[f'hand_{s}'].matrix_world.translation
            el=rig.matrix_world@rig.pose.bones[f'lowerarm01.{s}'].head
            sh=rig.matrix_world@rig.pose.bones[f'upperarm01.{s}'].head
            mid=(sh+w)/2; d=el-mid
            line+=f' {s}:err{(w-t).length:.3f} elb({d.x:+.2f},{d.y:+.2f},{d.z:+.2f})'
        for s in 'LR':
            a=rig.matrix_world@rig.pose.bones[f'foot.{s}'].head
            t=g.ctl[f'foot_{s}'].matrix_world.translation
            kn=rig.matrix_world@rig.pose.bones[f'lowerleg01.{s}'].head
            hp=rig.matrix_world@rig.pose.bones[f'upperleg02.{s}'].head
            d=kn-(hp+a)/2
            line+=f' F{s}:err{(a-t).length:.3f} kn({d.x:+.2f},{d.y:+.2f},{d.z:+.2f})'
        out.append(line)
    return out
for apa in (-90,90,0,180):
    for kpa in (-90,90):
        print('== APA',apa,'KPA',kpa)
        for l in run({'L':apa,'R':apa if apa in(-90,90) else 180-apa},kpa): print(l)
print('== DETAIL')
run({'L':-90,'R':-90},-90)
for i,n in enumerate(tests):
    sc.frame_set(i+1)
    if n not in ('phone','tie','stand'): continue
    for b in ('upperarm01.R','upperarm02.R','lowerarm01.R','lowerarm02.R','wrist.R','root','spine01','head'):
        pb=rig.pose.bones[b]; print(n,b,tuple(round(x,3) for x in rig.matrix_world@pb.head), tuple(round(x,3) for x in rig.matrix_world@pb.tail))
    print(n,'tgt',tuple(round(x,3) for x in g.ctl['hand_R'].matrix_world.translation), 'ctlparent', g.ctl['hand_R'].parent.name, tuple(g.ctl['hand_R'].location))
