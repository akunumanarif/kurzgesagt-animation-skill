"""Puppet layer over MPFB humans: IK hands/feet driven by empties in CHARACTER space, FK spine/neck/head,
ARKit face units, and a bulk keyframe baker (per-frame values, CONSTANT interpolation).

Character space = armature space: front is -Y, the character's LEFT is +X, up is +Z.
Angles (degrees) are rotations about character axes, applied at each bone in its rest frame:
  pitch (+) = bend forward, yaw (+) = turn to her left, roll (+) = tilt to her left.
"""
import bpy, math
from mathutils import Vector, Matrix, Euler, Quaternion

FACE_KEYS = ['browInnerUp', 'browDownLeft', 'browDownRight', 'browOuterUpLeft', 'browOuterUpRight',
             'eyeSquintLeft', 'eyeSquintRight', 'eyeBlinkLeft', 'eyeBlinkRight', 'eyeWideLeft', 'eyeWideRight',
             'cheekSquintLeft', 'cheekSquintRight', 'mouthSmileLeft', 'mouthSmileRight', 'mouthFrownLeft',
             'mouthFrownRight', 'mouthPressLeft', 'mouthPressRight', 'jawOpen', 'mouthShrugLower', 'mouthShrugUpper',
             'mouthStretchLeft', 'mouthStretchRight', 'mouthLowerDownLeft', 'mouthLowerDownRight',
             'mouthUpperUpLeft', 'mouthUpperUpRight', 'mouthFunnel', 'mouthPucker', 'mouthClose',
             'mouthRollLower', 'noseSneerLeft', 'noseSneerRight', 'cheekPuff',
             'eyeLookDownLeft', 'eyeLookDownRight', 'eyeLookUpLeft', 'eyeLookUpRight',
             'eyeLookInLeft', 'eyeLookInRight', 'eyeLookOutLeft', 'eyeLookOutRight']


# ------------------------------------------------------------------ baker
class Baker:
    """collect (owner, data_path, index) -> {frame: value}; flush writes fcurves in bulk"""

    def __init__(self):
        self.d = {}

    def put(self, owner, path, f, vals):
        if not isinstance(owner, bpy.types.ID):
            path = owner.path_from_id(path)
            owner = owner.id_data
        if isinstance(vals, (int, float)):
            vals = (vals,)
            idx0 = -1
        else:
            idx0 = 0
        for i, v in enumerate(vals):
            k = (owner.as_pointer(), path, i if idx0 == 0 else 0)
            e = self.d.get(k)
            if e is None:
                e = self.d[k] = (owner, path, i if idx0 == 0 else 0, {})
            e[3][f] = float(v)

    def flush(self):
        n = 0
        for owner, path, idx, fv in self.d.values():
            ad = owner.animation_data or owner.animation_data_create()
            if ad.action is None:
                ad.action = bpy.data.actions.new(f'A_{owner.name}')
            fc = ad.action.fcurve_ensure_for_datablock(owner, path, index=idx)
            old = {round(kp.co[0]): kp.co[1] for kp in fc.keyframe_points}
            old.update(fv)
            fs = sorted(old)
            fc.keyframe_points.clear()
            fc.keyframe_points.add(len(fs))
            co = []
            for f in fs:
                co += [f, old[f]]
            fc.keyframe_points.foreach_set('co', co)
            fc.keyframe_points.foreach_set('interpolation', [0] * len(fs))     # CONSTANT
            fc.update()
            n += len(fs)
        self.d.clear()
        return n


BK = Baker()


def bake_loc(ob, f, v):
    BK.put(ob, 'location', f, tuple(v))


def bake_rot(ob, f, v):
    BK.put(ob, 'rotation_euler', f, tuple(v))


def bake_scale(ob, f, v):
    v = (v, v, v) if isinstance(v, (int, float)) else v
    BK.put(ob, 'scale', f, tuple(v))


def bake_val(owner, path, f, v):
    BK.put(owner, path, f, v)


def look_euler(src, dst, roll=0.0):
    d = Vector(dst) - Vector(src)
    q = d.to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    return q.to_euler('XYZ')


def bake_cam(cam, f, loc, tgt, roll=0.0, lens=None, focus=None):
    bake_loc(cam, f, loc)
    bake_rot(cam, f, look_euler(loc, tgt, roll))
    if lens is not None:
        BK.put(cam.data, 'lens', f, lens)
    fd = focus if focus is not None else (Vector(tgt) - Vector(loc)).length
    BK.put(cam.data.dof, 'focus_distance', f, fd)


# ------------------------------------------------------------------ helpers
def R3(p=0.0, y=0.0, r=0.0):
    """rotation in character space from (pitch, yaw, roll) degrees; order: yaw * pitch * roll"""
    return (Matrix.Rotation(math.radians(y), 3, 'Z') @ Matrix.Rotation(math.radians(p), 3, 'X')
            @ Matrix.Rotation(math.radians(r), 3, 'Y'))


def lerpd(a, b, k):
    """blend two pose dicts (numbers, tuples, Vectors, nested dicts)"""
    out = {}
    for key in set(a) | set(b):
        va, vb = a.get(key), b.get(key)
        if va is None:
            out[key] = vb
        elif vb is None:
            out[key] = va
        elif isinstance(va, dict):
            out[key] = lerpd(va, vb, k)
        elif isinstance(va, (int, float)):
            out[key] = va + (vb - va) * k
        elif isinstance(va, Vector):
            out[key] = va.lerp(Vector(vb), k)
        elif isinstance(va, str):
            out[key] = vb if k > 0.5 else va
        else:
            out[key] = tuple(x + (y - x) * k for x, y in zip(va, vb))
    return out


APA = {'L': -135, 'R': -45}
KPA = {'L': -90, 'R': -90}
SPINE = ('spine05', 'spine04', 'spine03', 'spine02', 'spine01')
SPINE_W = (0.12, 0.2, 0.22, 0.24, 0.22)
NECK = ('neck01', 'neck02', 'neck03')
FINGERS = ('finger2', 'finger3', 'finger4', 'finger5')


class Puppet:
    def __init__(self, human):
        self.h = human
        self.rig = rig = human.rig
        self.tag = human.tag
        coll = rig.users_collection[0]
        bones = rig.data.bones
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        P = lambda n: self.rest[n].translation.copy()
        self.hip0 = P('root')
        self.sh = {s: P(f'upperarm01.{s}') for s in 'LR'}
        self.wr0 = {s: P(f'wrist.{s}') for s in 'LR'}
        self.ank0 = {s: P(f'foot.{s}') for s in 'LR'}
        self.head0 = P('head')
        self.eyes0 = human.eyes.copy()
        self.height = self.head0.z + 0.2
        self.arm = sum(bones[f'{n}.L'].length for n in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02'))
        self.leg = self.hip0.z
        self.ctl = {}
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}

        def empty(n, loc, parent=rig):
            e = bpy.data.objects.new(f'{self.tag}_{n}', None)
            coll.objects.link(e)
            e.empty_display_size = 0.05
            e.parent = parent
            e.location = loc
            self.ctl[n] = e
            return e

        for s, sg in (('L', 1), ('R', -1)):
            # arms
            hand = empty(f'hand_{s}', self.wr0[s] + Vector((0, 0, 0)))
            pole = empty(f'apole_{s}', self.sh[s] + Vector((0.15 * sg, 0.45, -0.25)))
            c = rig.pose.bones[f'lowerarm02.{s}'].constraints.new('IK')
            c.target, c.chain_count, c.pole_target = hand, 4, pole
            c.pole_angle = math.radians(APA[s])
            # legs
            foot = empty(f'foot_{s}', self.ank0[s].copy())
            foot.rotation_mode = 'QUATERNION'
            foot.rotation_quaternion = self.rest[f'foot.{s}'].to_quaternion()
            kpole = empty(f'kpole_{s}', self.ank0[s] + Vector((0.03 * sg, -0.6, 0.45)))
            c = rig.pose.bones[f'lowerleg02.{s}'].constraints.new('IK')
            c.target, c.chain_count, c.pole_target = foot, 4, kpole
            c.pole_angle = math.radians(KPA[s])
            cr = rig.pose.bones[f'foot.{s}'].constraints.new('COPY_ROTATION')
            cr.target = foot
        for pb in rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        for s in 'LR':                               # twist halves stay rigid -> clean elbow / knee hinge
            for n in (f'upperarm02.{s}', f'lowerarm02.{s}', f'upperleg02.{s}', f'lowerleg02.{s}'):
                pb = rig.pose.bones[n]
                pb.lock_ik_x = pb.lock_ik_z = True
            for n in (f'lowerarm01.{s}', f'lowerleg01.{s}'):
                rig.pose.bones[n].lock_ik_y = True
        self.meshes = human.meshes
        self.keys = {}
        for o in self.meshes:
            kbs = o.data.shape_keys.key_blocks
            self.keys[o] = [k for k in FACE_KEYS if kbs.get(k) is not None]

    # ---- low level
    def _bone_rot(self, f, name, Rc, loc=None):
        """apply a character-space rotation (3x3) at bone 'name' in its rest frame"""
        Rr = self.rest[name].to_3x3()
        Rb = Rr.inverted() @ Rc @ Rr
        q = Rb.to_quaternion()
        BK.put(self.rig, f'pose.bones["{name}"].rotation_quaternion', f, tuple(q))
        if loc is not None:
            BK.put(self.rig, f'pose.bones["{name}"].location', f, tuple(loc))

    # ---- forward kinematics of the FK chain (exact; IK limbs are not needed for head/shoulders)
    def _rotbasis(self, name, Rc):
        Rr = self.rest[name].to_3x3()
        return (Rr.inverted() @ Rc @ Rr).to_4x4()

    def fk(self, P, upto=('head', 'upperarm01.L', 'upperarm01.R')):
        rest = self.rest
        hip = self.hip0 + Vector(P.get('hip', (0, 0, 0)))
        Rh = R3(*P.get('hip_rot', (0, 0, 0)))
        B = {'root': rest['root'].inverted() @ (Matrix.Translation(hip) @ (Rh @ rest['root'].to_3x3()).to_4x4())}
        sp = P.get('spine', (0, 0, 0))
        for b, w in zip(SPINE, SPINE_W):
            B[b] = self._rotbasis(b, R3(sp[0] * w, sp[1] * w, sp[2] * w))
        nk = P.get('neck', (0, 0, 0))
        for b in NECK:
            B[b] = self._rotbasis(b, R3(nk[0] / 3, nk[1] / 3, nk[2] / 3))
        B['head'] = self._rotbasis('head', R3(*P.get('head', (0, 0, 0))))
        cl = P.get('cl', (0, 0, 0))
        for s, sg in (('L', 1), ('R', -1)):
            B[f'clavicle.{s}'] = self._rotbasis(f'clavicle.{s}', R3(cl[0], cl[1] * sg, cl[2] * sg))
        M = {}

        def pm(b):
            if b in M:
                return M[b]
            par = self.parent[b]
            bas = B.get(b, Matrix.Identity(4))
            if par is None:
                m = rest[b] @ bas
            else:
                m = pm(par) @ (rest[par].inverted() @ rest[b]) @ bas
            M[b] = m
            return m
        for u in upto:
            pm(u)
        return M

    def head_pt(self, P, rest_pt):
        """armature-space position of a REST-space point rigidly attached to the head"""
        M = self.fk(P, ('head',))
        return (M['head'] @ self.rest['head'].inverted()) @ Vector(rest_pt)

    def sh_pt(self, P, s):
        M = self.fk(P, (f'upperarm01.{s}',))
        return M[f'upperarm01.{s}'].translation.copy()

    def eye_world(self, P):
        e = self.head_pt(P, self.eyes0)
        return Vector(P.get('at', (0, 0, 0))) + Matrix.Rotation(math.radians(P.get('face', 0.0)), 3, 'Z') @ e

    # ---- full pose
    def pose(self, f, P):
        """P keys (all optional):
          at=(x,y,z) world, face=deg (0 -> character looks toward -Y world)
          hip=(dx,dy,dz) offset of pelvis in char space, hip_rot=(p,y,r)
          spine=(p,y,r) total over 5 bones, neck=(p,y,r), head=(p,y,r)
          hand_L/hand_R=(x,y,z) char space (absolute), wrist_L/R=(p,y,r) local tweak
          foot_L/foot_R=(x,y,z), fpitch_L/R=deg, apole_L/R, kpole_L/R=(x,y,z)
          grip_L/R=0..1 finger curl, expr={faceunit: value}, cl=(p,y,r) clavicle shrug (both)
        """
        rig = self.rig
        at = P.get('at', (0, 0, 0))
        bake_loc(rig, f, at)
        bake_rot(rig, f, (0, 0, math.radians(P.get('face', 0.0))))
        # pelvis (root bone, no parent): basis = rest^-1 @ desired
        hip = self.hip0 + Vector(P.get('hip', (0, 0, 0)))
        Rh = R3(*P.get('hip_rot', (0, 0, 0)))
        rest = self.rest['root']
        desired = Matrix.Translation(hip) @ (Rh @ rest.to_3x3()).to_4x4()
        basis = rest.inverted() @ desired
        BK.put(rig, 'pose.bones["root"].location', f, tuple(basis.translation))
        BK.put(rig, 'pose.bones["root"].rotation_quaternion', f, tuple(basis.to_quaternion()))
        sp = P.get('spine', (0, 0, 0))
        for b, w in zip(SPINE, SPINE_W):
            self._bone_rot(f, b, R3(sp[0] * w, sp[1] * w, sp[2] * w))
        nk = P.get('neck', (0, 0, 0))
        for b in NECK:
            self._bone_rot(f, b, R3(nk[0] / 3, nk[1] / 3, nk[2] / 3))
        self._bone_rot(f, 'head', R3(*P.get('head', (0, 0, 0))))
        cl = P.get('cl', (0, 0, 0))
        for s, sg in (('L', 1), ('R', -1)):
            self._bone_rot(f, f'clavicle.{s}', R3(cl[0], cl[1] * sg, cl[2] * sg))
            hd = P.get(f'hand_{s}')
            if hd is None:
                hd = self.hang(s)
            bake_loc(self.ctl[f'hand_{s}'], f, hd)
            bake_loc(self.ctl[f'apole_{s}'], f, P.get(f'apole_{s}', self.sh[s] + Vector((0.2 * sg, 0.5, -0.3))))
            ft = P.get(f'foot_{s}', self.ank0[s])
            bake_loc(self.ctl[f'foot_{s}'], f, ft)
            q0 = self.rest[f'foot.{s}'].to_quaternion()
            fp = P.get(f'fpitch_{s}', 0.0)
            fy = P.get(f'fyaw_{s}', 0.0)
            q = (Quaternion((0, 0, 1), math.radians(fy)) @ Quaternion((1, 0, 0), math.radians(-fp))) @ q0
            BK.put(self.ctl[f'foot_{s}'], 'rotation_quaternion', f, tuple(q))
            bake_loc(self.ctl[f'kpole_{s}'], f, P.get(f'kpole_{s}', Vector(ft) + Vector((0.05 * sg, -0.6, 0.5))))
            wr = P.get(f'wrist_{s}', (0, 0, 0))
            self._bone_rot(f, f'wrist.{s}', R3(wr[0], wr[1] * sg, wr[2] * sg))
            g = P.get(f'grip_{s}', 0.25)
            for fi in FINGERS:
                for j, a in ((1, 25), (2, 55), (3, 40)):
                    bn = f'{fi}-{j}.{s}'
                    if bn in rig.pose.bones:
                        q = Quaternion((1, 0, 0), math.radians(a * g))
                        BK.put(rig, f'pose.bones["{bn}"].rotation_quaternion', f, tuple(q))
        self.expr(f, P.get('expr', {}))

    def hang(self, s):
        sg = 1 if s == 'L' else -1
        return Vector((self.sh[s].x + 0.04 * sg, self.sh[s].y + 0.02, self.hip0.z - 0.05))

    def expr(self, f, e):
        for o, ks in self.keys.items():
            sk = o.data.shape_keys
            for k in ks:
                BK.put(sk, f'key_blocks["{k}"].value', f, e.get(k, 0.0))

    # ---- world helpers
    def world(self, at, face, p):
        """char-space point -> world for placement (at, face deg)"""
        return Vector(at) + Matrix.Rotation(math.radians(face), 3, 'Z') @ Vector(p)
