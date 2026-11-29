"""Pose library (character space, see puppet.py). Each function returns a pose dict for Puppet.pose().
Distances scale with the puppet's leg length so the same pose works for girls and boys."""
import math
from mathutils import Vector
from puppet import lerpd

V = Vector


def _s(pp):
    return pp.leg / 0.769


def stand(pp, sway=0.0, t=0.0, arms=None):
    k = _s(pp)
    b = math.sin(t * 1.3) * sway
    P = dict(hip=(0.01 * b, 0, -0.012 * k), spine=(2 + b, 0, 0), neck=(2, 0, 0), head=(0, 0, 0),
             foot_L=V((0.095 * k, -0.02 * k, pp.ank0['L'].z)), foot_R=V((-0.095 * k, -0.0, pp.ank0['R'].z)),
             fyaw_L=8, fyaw_R=-8)
    P['hand_L'] = pp.hang('L') + V((-0.02, -0.02, 0.01 * b))
    P['hand_R'] = pp.hang('R') + V((0.02, -0.02, -0.01 * b))
    return P


def walk(pp, t, speed=1.0, stride=0.30, arms=1.0, bob=1.0):
    """in-place walk cycle; t seconds; root travel is handled by the caller (dist = walk_dist)"""
    k = _s(pp)
    cad = 0.95 * speed                           # cycles per second (2 steps)
    ph = t * cad * 2 * math.pi
    st = stride * k
    P = stand(pp)
    for s, sg, o in (('L', 1, 0.0), ('R', -1, math.pi)):
        a = ph + o
        # foot moves back during stance, forward during swing (char front = -Y)
        u = (a / (2 * math.pi)) % 1.0
        if u < 0.6:                              # stance: foot slides back relative to body
            y = -st / 2 + st * (u / 0.6)
            lift = 0.0
            pitch = 0.0
        else:                                    # swing
            w = (u - 0.6) / 0.4
            y = st / 2 - st * (0.5 - 0.5 * math.cos(math.pi * w))
            lift = 0.07 * k * math.sin(math.pi * w)
            pitch = 18 * math.sin(math.pi * w) - 8 * math.sin(2 * math.pi * w)
        P[f'foot_{s}'] = V((0.09 * sg * k, y, pp.ank0[s].z + lift))
        P[f'fpitch_{s}'] = pitch
        P[f'fyaw_{s}'] = 6 * sg
        sw = math.sin(a) * 0.16 * arms * speed
        P[f'hand_{s}'] = pp.hang(s) + V((-0.03 * sg, sw - 0.02, 0.02 + abs(sw) * 0.25))
    P['hip'] = (0.012 * math.sin(ph), 0, -0.02 * k + 0.012 * bob * math.cos(2 * ph))
    P['hip_rot'] = (0, 4 * math.sin(ph), 2 * math.sin(ph))
    P['spine'] = (4, -5 * math.sin(ph), 0)
    P['head'] = (0, 1.5 * math.sin(ph), 0)
    return P


def walk_dist(pp, t, speed=1.0, stride=0.30):
    """ground distance covered after t seconds (no foot sliding)"""
    return t * stride * _s(pp) * 0.95 * speed / 0.6


def sit_chair(pp, seat_h=0.46, seat_y=0.05, lean=6):
    k = _s(pp)
    P = stand(pp)
    hz = seat_h + 0.10 * k
    P['hip'] = (0, seat_y + 0.02, hz - pp.hip0.z)
    P['hip_rot'] = (-8, 0, 0)
    P['spine'] = (lean + 8, 0, 0)
    for s, sg in (('L', 1), ('R', -1)):
        P[f'foot_{s}'] = V((0.11 * sg * k, -0.40 * k, pp.ank0[s].z))
        P[f'kpole_{s}'] = V((0.15 * sg, -1.0, 0.9))
        P[f'hand_{s}'] = V((0.13 * sg * k, -0.32 * k, hz + 0.18 * k))
        P[f'apole_{s}'] = V((0.5 * sg, 0.4, 0.6))
    return P


def desk_hands(pp, desk_z, y=-0.38, spread=0.15):
    return {f'hand_{s}': V((spread * sg, y, desk_z + 0.03)) for s, sg in (('L', 1), ('R', -1))}


def sit_floor_hug(pp, curl=1.0):
    """sitting on the floor, back against something, knees up, arms around the knees"""
    k = _s(pp)
    P = stand(pp)
    P['hip'] = (0, 0.06, 0.12 * k - pp.hip0.z)
    P['hip_rot'] = (-18, 0, 0)
    P['spine'] = (18 + 22 * curl, 0, 0)
    P['neck'] = (10 + 15 * curl, 0, 0)
    P['head'] = (8 + 18 * curl, 0, 0)
    for s, sg in (('L', 1), ('R', -1)):
        P[f'foot_{s}'] = V((0.10 * sg * k, -0.34 * k, pp.ank0[s].z))
        P[f'kpole_{s}'] = V((0.1 * sg, -0.6, 1.4))
        P[f'hand_{s}'] = V((-0.02 * sg * k, -0.36 * k, 0.40 * k))
        P[f'apole_{s}'] = V((0.6 * sg, 0.0, 0.5))
        P[f'grip_{s}'] = 0.6
    P['cl'] = (0, 6, 4)
    return P


def crouch_pick(pp, reach=(0.12, -0.45), side='R'):
    """squat down, one hand to the floor"""
    k = _s(pp)
    P = stand(pp)
    P['hip'] = (0, 0.05, 0.36 * k - pp.hip0.z)
    P['hip_rot'] = (-10, 0, 0)
    P['spine'] = (42, 0, 0)
    P['neck'] = (8, 0, 0)
    P['head'] = (10, 0, 0)
    for s, sg in (('L', 1), ('R', -1)):
        P[f'foot_{s}'] = V((0.13 * sg * k, -0.12 * k, pp.ank0[s].z))
        P[f'fpitch_{s}'] = 0
        P[f'kpole_{s}'] = V((0.35 * sg, -1.0, 0.7))
    sg = 1 if side == 'L' else -1
    P[f'hand_{side}'] = V((reach[0] * sg * k, reach[1] * k, 0.04))
    o = 'L' if side == 'R' else 'R'
    P[f'hand_{o}'] = V((0.15 * -sg * k, -0.36 * k, 0.40 * k))
    return P


def tie_shoe(pp, t=0.0, step_h=0.24):
    """sitting on a low doorstep (seat at step_h), right foot forward, both hands at the right shoe"""
    k = _s(pp)
    P = stand(pp)
    P['hip'] = (0, 0.04, step_h + 0.09 * k - pp.hip0.z)
    P['hip_rot'] = (8, 0, 0)
    P['spine'] = (62, -6, 0)
    P['neck'] = (8, 0, 0)
    P['head'] = (10, -6, 0)
    P['foot_L'] = V((0.17 * k, -0.24 * k, pp.ank0['L'].z))
    P['foot_R'] = V((-0.07 * k, -0.40 * k, pp.ank0['R'].z))
    P['fyaw_L'] = 14
    P['kpole_L'] = V((0.5, -1.0, 1.2))
    P['kpole_R'] = V((-0.2, -1.0, 1.3))
    w = math.sin(t * 7.0)
    P['hand_R'] = V((-0.12 * k, -0.43 * k + 0.012 * w, 0.17 + 0.02 * w))
    P['hand_L'] = V((-0.01 * k, -0.45 * k - 0.012 * w, 0.18 - 0.02 * w))
    P['apole_L'] = V((0.6, 0.0, 0.6))
    P['apole_R'] = V((-0.6, 0.0, 0.6))
    P['grip_L'] = P['grip_R'] = 0.55
    return P

def all_fours(pp, push=0.0):
    """fallen forward onto hands and knees"""
    k = _s(pp)
    P = stand(pp)
    P['hip'] = (0, 0.10 * k, 0.44 * k - pp.hip0.z)
    P['hip_rot'] = (45, 0, 0)
    P['spine'] = (35 - 10 * push, 0, 0)
    P['neck'] = (-25, 0, 0)
    P['head'] = (-15, 0, 0)
    for s, sg in (('L', 1), ('R', -1)):
        P[f'foot_{s}'] = V((0.12 * sg * k, 0.40 * k, 0.07))
        P[f'fpitch_{s}'] = -70
        P[f'kpole_{s}'] = V((0.1 * sg, -1.2, -0.4))
        P[f'hand_{s}'] = V((0.17 * sg * k, -0.36 * k, 0.04))
        P[f'apole_{s}'] = V((0.6 * sg, 0.3, 0.9))
        P[f'grip_{s}'] = 0.1
    return P

def sit_fallen(pp):
    """sitting on the floor after a fall, legs to the side, propped on one hand"""
    k = _s(pp)
    P = stand(pp)
    P['hip'] = (0, 0.0, 0.11 * k - pp.hip0.z)
    P['hip_rot'] = (-12, 0, 8)
    P['spine'] = (14, 0, -10)
    P['neck'] = (4, 0, 0)
    P['foot_L'] = V((0.32 * k, -0.40 * k, 0.07))
    P['foot_R'] = V((0.05 * k, -0.52 * k, 0.07))
    P['fpitch_L'] = P['fpitch_R'] = -40
    P['kpole_L'] = V((0.8, -0.6, 0.6))
    P['kpole_R'] = V((0.5, -1.0, 0.8))
    P['hand_R'] = V((-0.28 * k, 0.05 * k, 0.04))
    P['apole_R'] = V((-0.6, 0.6, 0.8))
    P['hand_L'] = V((0.12 * k, -0.30 * k, 0.12))
    return P


def hand_mouth(P, pp, side='R', amt=1.0):
    """cover the mouth with one hand (blend amount)"""
    sg = 1 if side == 'L' else -1
    m = pp.head_pt(P, pp.eyes0 + V((0.005 * sg, -0.15, -0.16)))
    h = P.get(f'hand_{side}', pp.hang(side))
    P[f'hand_{side}'] = V(h).lerp(m, amt)
    P[f'apole_{side}'] = V((0.4 * sg, 0.2, -0.5))
    P[f'wrist_{side}'] = (-25, 0, 0)
    P[f'grip_{side}'] = 0.2
    return P


def phone_hold(P, pp, two=False, z=0.0, y=0.0):
    """right hand holds a phone in front of the chest (left hand assists if two)"""
    sh = (pp.sh_pt(P, 'L') + pp.sh_pt(P, 'R')) / 2
    c = V((0.0, sh.y - 0.27 + y, sh.z - 0.17 + z))
    P['hand_R'] = c + V((-0.05, 0.0, 0.0))
    P['apole_R'] = V((-0.6, 0.4, 0.4))
    P['grip_R'] = 0.55
    P['wrist_R'] = (-20, 0, 0)
    if two:
        P['hand_L'] = c + V((0.05, 0.0, -0.01))
        P['apole_L'] = V((0.6, 0.4, 0.4))
        P['grip_L'] = 0.5
        P['wrist_L'] = (-20, 0, 0)
    P['head'] = (P.get('head', (0, 0, 0))[0] + 18, 0, 0)
    return P

def phone_up(P, pp, side='R', up=1.0):
    """hold a phone up at eye level to record"""
    sg = 1 if side == 'L' else -1
    sh = pp.sh_pt(P, side)
    c = V((sh.x * 0.5, sh.y - 0.33, sh.z + 0.10 * up))
    P[f'hand_{side}'] = c
    P[f'apole_{side}'] = V((0.6 * sg, 0.2, 0.3))
    P[f'grip_{side}'] = 0.5
    return P

def point_at(P, pp, side='R', target=(0, -1.5, 1.2)):
    sg = 1 if side == 'L' else -1
    sh = pp.sh[side]
    d = (V(target) - sh).normalized()
    P[f'hand_{side}'] = sh + d * (pp.arm * 0.93)
    P[f'apole_{side}'] = sh + V((0.3 * sg, 0.3, -0.4))
    P[f'grip_{side}'] = 0.75
    return P

def laugh(pp, t, amt=1.0, ph=0.0):
    """belly laugh: shoulders bounce, head back, hand to belly"""
    P = stand(pp)
    b = math.sin(t * 13 + ph)
    P['spine'] = (-4 * amt + 3 * b * amt, 0, 0)
    P['head'] = (-10 * amt + 4 * b * amt, 0, 0)
    P['cl'] = (0, 0, 3 * b * amt)
    P['hip'] = (0, 0, -0.012 + 0.004 * b)
    P['hand_L'] = V((0.07, -0.13, pp.hip0.z + 0.14)) + V((0, 0, 0.01 * b))
    P['apole_L'] = V((0.6, 0.3, 0.6))
    P['expr'] = LAUGH(amt, b)
    return P


# ------------------------------------------------------------------ expressions
def LAUGH(a=1.0, b=0.0):
    return dict(mouthSmileLeft=0.8 * a, mouthSmileRight=0.8 * a, jawOpen=(0.35 + 0.12 * b) * a,
                cheekSquintLeft=0.6 * a, cheekSquintRight=0.6 * a, eyeSquintLeft=0.5 * a, eyeSquintRight=0.5 * a,
                mouthUpperUpLeft=0.3 * a, mouthUpperUpRight=0.3 * a, browOuterUpLeft=0.2 * a,
                browOuterUpRight=0.2 * a)


SMIRK = dict(mouthSmileLeft=0.55, mouthSmileRight=0.2, cheekSquintLeft=0.3, eyeSquintLeft=0.25, eyeSquintRight=0.2,
             browDownRight=0.25, mouthLeft=0.1)
SMILE_SOFT = dict(mouthSmileLeft=0.38, mouthSmileRight=0.38, cheekSquintLeft=0.18, cheekSquintRight=0.18,
                  eyeSquintLeft=0.12, eyeSquintRight=0.12)
SMILE = dict(mouthSmileLeft=0.65, mouthSmileRight=0.65, cheekSquintLeft=0.4, cheekSquintRight=0.4,
             eyeSquintLeft=0.3, eyeSquintRight=0.3, browInnerUp=0.1)
NEUTRAL = {}
UNEASY = dict(browInnerUp=0.45, mouthPressLeft=0.3, mouthPressRight=0.3, mouthFrownLeft=0.15, mouthFrownRight=0.15,
              eyeLookDownLeft=0.2, eyeLookDownRight=0.2)
HURT = dict(browInnerUp=0.8, browDownLeft=0.2, browDownRight=0.2, mouthFrownLeft=0.55, mouthFrownRight=0.55,
            mouthPressLeft=0.4, mouthPressRight=0.4, mouthShrugLower=0.4, eyeSquintLeft=0.25, eyeSquintRight=0.25)
CRY = dict(browInnerUp=1.0, browDownLeft=0.35, browDownRight=0.35, mouthFrownLeft=0.9, mouthFrownRight=0.9,
           mouthStretchLeft=0.4, mouthStretchRight=0.4, mouthShrugLower=0.5, eyeSquintLeft=0.55,
           eyeSquintRight=0.55, cheekSquintLeft=0.3, cheekSquintRight=0.3, mouthLowerDownLeft=0.2,
           mouthLowerDownRight=0.2, jawOpen=0.08)
SCREAM = dict(browInnerUp=1.0, browDownLeft=0.5, browDownRight=0.5, jawOpen=0.75, mouthStretchLeft=0.6,
              mouthStretchRight=0.6, mouthFrownLeft=0.5, mouthFrownRight=0.5, eyeSquintLeft=0.6, eyeSquintRight=0.6,
              mouthLowerDownLeft=0.5, mouthLowerDownRight=0.5, noseSneerLeft=0.3, noseSneerRight=0.3,
              cheekSquintLeft=0.4, cheekSquintRight=0.4)
EMPTY = dict(eyeBlinkLeft=0.22, eyeBlinkRight=0.22, browInnerUp=0.3, mouthFrownLeft=0.2, mouthFrownRight=0.2,
             eyeLookDownLeft=0.35, eyeLookDownRight=0.35)
SHOCK = dict(eyeWideLeft=0.7, eyeWideRight=0.7, browInnerUp=0.6, browOuterUpLeft=0.4, browOuterUpRight=0.4,
             jawOpen=0.12, mouthFunnel=0.1)
GUILT = dict(browInnerUp=0.7, mouthPressLeft=0.5, mouthPressRight=0.5, mouthFrownLeft=0.35, mouthFrownRight=0.35,
             eyeLookDownLeft=0.45, eyeLookDownRight=0.45, mouthRollLower=0.2)
TEARY_SMILE = dict(browInnerUp=0.75, mouthSmileLeft=0.45, mouthSmileRight=0.45, cheekSquintLeft=0.35,
                   cheekSquintRight=0.35, eyeSquintLeft=0.35, eyeSquintRight=0.35, mouthPressLeft=0.15,
                   mouthPressRight=0.15)
WARM = dict(mouthSmileLeft=0.45, mouthSmileRight=0.45, cheekSquintLeft=0.3, cheekSquintRight=0.3,
            eyeSquintLeft=0.2, eyeSquintRight=0.2, browInnerUp=0.25)
SNEER = dict(noseSneerLeft=0.4, noseSneerRight=0.3, mouthSmileLeft=0.45, mouthSmileRight=0.15, browDownLeft=0.4,
             browDownRight=0.4, eyeSquintLeft=0.35, eyeSquintRight=0.3, mouthUpperUpLeft=0.25)


def eblend(a, b, k):
    return {x: a.get(x, 0.0) + (b.get(x, 0.0) - a.get(x, 0.0)) * k for x in set(a) | set(b)}


def eadd(e, **kw):
    out = dict(e)
    for k, v in kw.items():
        out[k] = out.get(k, 0.0) + v
    return out


def blink(e, t, times, d=0.16):
    v = 0.0
    for b in times:
        x = (t - b) / d
        if 0 <= x <= 1:
            v = max(v, math.sin(math.pi * x))
    if v:
        e = dict(e)
        e['eyeBlinkLeft'] = max(e.get('eyeBlinkLeft', 0.0), v)
        e['eyeBlinkRight'] = max(e.get('eyeBlinkRight', 0.0), v)
    return e


def look(e, dx=0.0, dy=0.0):
    """eye direction: dx>0 = her left, dy>0 = up (0..1)"""
    e = dict(e)
    if dx > 0:
        e['eyeLookOutLeft'] = dx
        e['eyeLookInRight'] = dx
    elif dx < 0:
        e['eyeLookInLeft'] = -dx
        e['eyeLookOutRight'] = -dx
    if dy > 0:
        e['eyeLookUpLeft'] = e['eyeLookUpRight'] = dy
    elif dy < 0:
        e['eyeLookDownLeft'] = e['eyeLookDownRight'] = -dy
    return e


# ------------------------------------------------------------------ more poses
def kneel_up(pp, lean=0.0):
    """kneeling upright (knees on the floor, sitting slightly back)"""
    k = _s(pp)
    P = stand(pp)
    P['hip'] = (0, 0.06 * k, 0.40 * k - pp.hip0.z)
    P['hip_rot'] = (-5 + lean * 0.4, 0, 0)
    P['spine'] = (4 + lean, 0, 0)
    for s, sg in (('L', 1), ('R', -1)):
        P[f'foot_{s}'] = V((0.11 * sg * k, 0.36 * k, 0.07))
        P[f'fpitch_{s}'] = -75
        P[f'kpole_{s}'] = V((0.1 * sg, -1.2, -0.3))
        P[f'hand_{s}'] = V((0.17 * sg * k, -0.16 * k, 0.36 * k))
        P[f'apole_{s}'] = V((0.6 * sg, 0.4, 0.5))
    return P


def hold_books(P, pp, amt=1.0):
    for s, sg in (('L', 1), ('R', -1)):
        sh = pp.sh_pt(P, s)
        tgt = V((0.07 * sg, sh.y - 0.17, sh.z - 0.24))
        P[f'hand_{s}'] = V(P.get(f'hand_{s}', pp.hang(s))).lerp(tgt, amt)
        P[f'apole_{s}'] = V((0.5 * sg, 0.3, 0.6))
        P[f'grip_{s}'] = 0.6
    return P


def hug(P, pp, amt=1.0, lowR=False):
    """arms around a partner standing ~0.32 m in front"""
    for s, sg in (('L', 1), ('R', -1)):
        dz = -0.12 if (lowR and s == 'R') else 0.0
        tgt = V((0.10 * sg, pp.sh[s].y - 0.30, pp.sh[s].z - 0.12 + dz))
        P[f'hand_{s}'] = V(P.get(f'hand_{s}', pp.hang(s))).lerp(tgt, amt)
        P[f'apole_{s}'] = V((0.7 * sg, 0.2, 0.9))
        P[f'grip_{s}'] = 0.4
    return P


def wave(P, pp, t, amt=1.0, side='R'):
    sg = 1 if side == 'L' else -1
    sh = pp.sh[side]
    tgt = V((sh.x + 0.10 * sg + 0.06 * math.sin(t * 9) * sg, sh.y - 0.12, sh.z + 0.18))
    P[f'hand_{side}'] = V(P.get(f'hand_{side}', pp.hang(side))).lerp(tgt, amt)
    P[f'apole_{side}'] = V((0.7 * sg, 0.3, -0.2))
    P[f'grip_{side}'] = 0.1
    return P


def push(P, pp, amt=1.0):
    for s, sg in (('L', 1), ('R', -1)):
        sh = pp.sh[s]
        tgt = V((sh.x * 0.8, sh.y - pp.arm * 0.92, sh.z - 0.05))
        P[f'hand_{s}'] = V(P.get(f'hand_{s}', pp.hang(s))).lerp(tgt, amt)
        P[f'apole_{s}'] = V((0.6 * sg, 0.4, -0.2))
        P[f'grip_{s}'] = 0.1
    return P


def reach(P, pp, side='R', amt=1.0, h=-0.15, out=0.0):
    sg = 1 if side == 'L' else -1
    sh = pp.sh[side]
    tgt = V((sh.x * 0.6 + out * sg, sh.y - pp.arm * 0.88, sh.z + h))
    P[f'hand_{side}'] = V(P.get(f'hand_{side}', pp.hang(side))).lerp(tgt, amt)
    P[f'apole_{side}'] = V((0.6 * sg, 0.3, -0.3))
    P[f'grip_{side}'] = 0.15
    return P


def to_ear(P, pp, side='R', amt=1.0):
    sg = 1 if side == 'L' else -1
    tgt = pp.head_pt(P, pp.eyes0 + V((0.10 * sg, 0.02, -0.10)))
    P[f'hand_{side}'] = V(P.get(f'hand_{side}', pp.hang(side))).lerp(tgt, amt)
    P[f'apole_{side}'] = V((0.6 * sg, 0.3, -0.5))
    P[f'grip_{side}'] = 0.5
    return P


def head_on(P, pp, side='R', amt=1.0):
    """hand resting on top of someone's head ~0.35 m in front and 0.1 lower"""
    sg = 1 if side == 'L' else -1
    sh = pp.sh[side]
    tgt = V((sh.x * 0.3, sh.y - 0.33, sh.z + 0.05))
    P[f'hand_{side}'] = V(P.get(f'hand_{side}', pp.hang(side))).lerp(tgt, amt)
    P[f'apole_{side}'] = V((0.6 * sg, 0.2, -0.2))
    P[f'grip_{side}'] = 0.35
    return P


def add(P, key, d):
    v = P.get(key, (0, 0, 0))
    P[key] = tuple(a + b for a, b in zip(v, d))
    return P
