# exec'd inside 01_build.py -- Acts 1-2 (s01..s30). Uses the build namespace.
# ====================================================================== HOME
HO = S_home.O
N_SEAT = HO + Vector((-0.35, -2.07, 0.0))
MOM_AT = HO + Vector((0.55, -2.45, 0.0))


def tie_P(tt):
    P = PO.tie_shoe(Nn, tt)
    P['expr'] = EX(Nn, PO.eadd(PO.SMILE_SOFT, eyeLookDownLeft=0.5, eyeLookDownRight=0.5, mouthSmileLeft=-0.15,
                               mouthSmileRight=-0.15), 0)
    return place(P, N_SEAT, 0)


def tie_cam(c, f, tt):
    hands = W_(N_SEAT, 0, (-0.07, -0.45, 0.16))
    drift = math.sin(tt * 0.5) * 0.03
    loc = hands + Vector((0.55 + drift, -0.62, 0.30 + 0.01 * math.sin(tt * 0.7)))
    bake_cam(c.cam, f, loc, hands + Vector((0.02, 0.04, -0.06)))


def upright_P(k):
    """sitting upright on the step, hands on knees (blend from tie pose by k)"""
    P0 = PO.tie_shoe(Nn, 0.0)
    P1 = dict(P0)
    P1.update(spine=(6, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), hip_rot=(-4, 0, 0),
              hand_L=V((0.13, -0.30, 0.45)), hand_R=V((-0.10, -0.33, 0.45)), grip_L=0.3, grip_R=0.3)
    return PO.lerpd(P0, P1, k)


@shot
def s01_tie():
    c = scene('s01_tie', 'home', [Nn], lens=50, fstop=2.0)
    for f, t, k in frames_of(c):
        tt = f / FPS
        Nn.pose(f, tie_P(tt))
        tie_cam(c, f, tt)


@shot
def s02_face():
    c = scene('s02_face', 'home', [Nn, MOM], lens=85, fstop=2.0)
    for f, t, k in frames_of(c):
        P = upright_P(kk(t, 0.0, 0.8))
        place(P, N_SEAT, 0)
        mom_eye = MOM_AT + Vector((0, 0, 1.47))
        aim(P, Nn, mom_eye, kk(t, 0.7, 1.6))
        e = PO.eblend(PO.NEUTRAL, PO.SMILE, kk(t, 1.5, 2.4))
        e = PO.look(e, 0.25 * kk(t, 0.7, 1.4), 0.2 * kk(t, 0.7, 1.4))
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        Pm = place(PO.stand(MOM), MOM_AT, face_to(MOM_AT, N_SEAT))
        Pm['expr'] = EX(MOM, PO.WARM, f)
        MOM.pose(f, Pm)
        eye = est_eye(Nn, P)
        g = (mom_eye - eye)
        g.z = 0
        g.normalize()
        side = g.cross(Vector((0, 0, 1)))
        cam = eye + g * (0.95 - 0.08 * k) - side * 0.25 + Vector((0, 0, 0.06)) + handheld(t, 0.003, 1)
        bake_cam(c.cam, f, cam, eye + Vector((0.0, 0.0, -0.02)))


@shot
def s03_mom():
    c = scene('s03_mom', 'home', [Nn, MOM], lens=50, fstop=2.2)
    for f, t, k in frames_of(c):
        P = upright_P(1.0)
        place(P, N_SEAT, 0)
        mom_eye = MOM_AT + Vector((0, 0, 1.47))
        aim(P, Nn, mom_eye)
        P['expr'] = EX(Nn, PO.SMILE, f)
        Nn.pose(f, P)
        Pm = place(PO.stand(MOM, 0.3, t), MOM_AT, face_to(MOM_AT, N_SEAT))
        PO.wave(Pm, MOM, t, kk(t, 0.5, 1.0) * (1 - kk(t, 2.6, 3.3)))
        aim(Pm, MOM, est_eye(Nn, P))
        Pm['expr'] = EX(MOM, PO.eadd(PO.WARM, mouthSmileLeft=0.15, mouthSmileRight=0.15), f)
        MOM.pose(f, Pm)
        neye = est_eye(Nn, P)
        g = (mom_eye - neye)
        g.z = 0
        g.normalize()
        side = g.cross(Vector((0, 0, 1)))
        cam = neye - g * 0.55 + side * 0.22 + Vector((0, 0, 0.12)) + handheld(t, 0.003, 2)
        bake_cam(c.cam, f, cam, mom_eye + Vector((0, 0, -0.08)), focus=(mom_eye - cam).length)


@shot
def s04_leave():
    c = scene('s04_leave', 'home', [Nn, MOM], lens=35, fstop=4.0)
    for f, t, k in frames_of(c):
        ku = kk(t, 0.0, 0.9)
        if t < 0.9:
            Pa = upright_P(1.0)
            Pb = PO.stand(Nn)
            P = PO.lerpd(Pa, Pb, ku)
            place(P, N_SEAT + Vector((0, -0.05 * ku, 0)), 0)
        else:
            P, pos = walkP(Nn, N_SEAT + Vector((0, -0.05, 0)), face_to(N_SEAT, HO + Vector((0.2, -7, 0))), t - 0.9,
                           speed=1.05, stride=0.55)
        P['expr'] = EX(Nn, PO.SMILE_SOFT, f)
        Nn.pose(f, P)
        Pm = place(PO.stand(MOM, 0.3, t), MOM_AT + Vector((0.15, 0.6, 0.24 if False else 0)),
                   face_to(MOM_AT, N_SEAT + Vector((0, -2.5, 0))))
        PO.wave(Pm, MOM, t, kk(t, 1.0, 1.5))
        Pm['expr'] = EX(MOM, PO.WARM, f)
        MOM.pose(f, Pm)
        cam = HO + Vector((0.9 - 0.25 * k, -6.4 + 0.5 * k, 1.35))
        tgt = est_eye(Nn, P) + Vector((0, 0, -0.35))
        bake_cam(c.cam, f, cam, tgt)


# ====================================================================== STREET
SO = S_street.O
SWZ = 0.16


def street_walk(t, x0, speed=1.0):
    P, pos = walkP(Nn, SO + Vector((x0, 0.8, SWZ)), 90, t, speed=speed, stride=0.55, arms=0.8)
    P['expr'] = EX(Nn, PO.SMILE_SOFT, int(t * FPS))
    return P, pos


@shot
def s05_walk():
    c = scene('s05_walk', 'street', [Nn], lens=45, fstop=2.8)
    for f, t, k in frames_of(c):
        P, pos = street_walk(t, -6.0)
        PO.add(P, 'head', (-3, 8 * math.sin(t * 0.8), 0))
        P['expr'] = EX(Nn, PO.SMILE_SOFT, f)
        Nn.pose(f, P)
        earbuds(f)
        cam = Vector((pos.x - 0.6 + 0.2 * k, SO.y - 2.1, 1.3)) + handheld(t, 0.006, 5)
        bake_cam(c.cam, f, cam, pos + Vector((0.15, 0, 1.15)))


@shot
def s06_feet():
    c = scene('s06_feet', 'street', [Nn], lens=40, fstop=2.8)
    for f, t, k in frames_of(c):
        P, pos = street_walk(t, -1.0)
        Nn.pose(f, P)
        earbuds(f)
        cam = Vector((pos.x + 0.65, SO.y + 0.1, SWZ + 0.16)) + handheld(t, 0.004, 6)
        bake_cam(c.cam, f, cam, pos + Vector((0.05, 0.0, 0.12)))


@shot
def s07_sky():
    c = scene('s07_sky', 'street', [Nn], lens=40, fstop=2.8, bloom=0.35)
    for f, t, k in frames_of(c):
        P, pos = street_walk(t, 4.0, speed=0.85)
        PO.add(P, 'head', (-8, 0, 0))
        e = PO.eadd(PO.SMILE_SOFT, eyeBlinkLeft=0.55 * kk(t, 0.6, 1.2), eyeBlinkRight=0.55 * kk(t, 0.6, 1.2))
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        earbuds(f)
        eye = est_eye(Nn, P)
        cam = Vector((pos.x + 0.95, SO.y + 0.55, SWZ + 0.95)) + handheld(t, 0.004, 7)
        bake_cam(c.cam, f, cam, eye + Vector((0, 0, 0.05)))


# ====================================================================== CORRIDOR (intro)
CO = S_corr.O
CFZ = S_corr.fz
for i, d in enumerate(S_corr.doors):
    park_add('corridor', d, 'rotation_euler', (0, 0, math.radians(80 if i == 3 else 0)))
    park_add('light', d, 'rotation_euler', (0, 0, 0))


def lean_rail(pp, at, face, t, other=None, e=None):
    P = place(PO.stand(pp, 0.4, t + hash(pp.tag) % 7), at, face)
    if other is not None:
        aim(P, pp, other, 0.8)
    P['expr'] = EX(pp, e or PO.SMILE_SOFT, int(t * FPS))
    return P


@shot
def s08_door():
    c = scene('s08_door', 'corridor', [Nn, Ee, Ff], lens=32, fstop=4.0)
    door_x = 0.75
    for f, t, k in frames_of(c):
        P, pos = walkP(Nn, CO + Vector((-5.8, 0.8, CFZ)), 90, t, speed=1.0, stride=0.55, arms=0.8)
        P['expr'] = EX(Nn, PO.SMILE_SOFT, f)
        Nn.pose(f, P)
        earbuds(f)
        ea, fa = CO + Vector((2.6, -0.75, CFZ)), CO + Vector((3.3, -0.55, CFZ))
        Pe = lean_rail(Ee, ea, face_to(ea, fa), t, fa + Vector((0, 0, 1.5)))
        Pe['expr'] = EX(Ee, PO.LAUGH(0.5, math.sin(t * 9)), f)
        Ee.pose(f, Pe)
        Ff.pose(f, lean_rail(Ff, fa, face_to(fa, ea), t, ea + Vector((0, 0, 1.4))))
        cam = pos + Vector((-1.75, -0.5, 1.55)) + handheld(t, 0.006, 8)
        bake_cam(c.cam, f, cam, pos + Vector((2.4, 0.5, 1.15)), focus=(pos - cam).length)


# ====================================================================== CLASSROOM
CL = S_class.O
DOOR_IN = CL + Vector((-5.3, 2.85, 0))
N_STOP = CL + Vector((-3.95, 2.75, 0))
POS = dict(T=CL + Vector((-2.3, 1.12, 0)), R=CL + Vector((-2.95, 0.82, 0)), B=CL + Vector((-1.75, 0.78, 0)),
           K=CL + Vector((2.2, 0.0, 0)), O=CL + Vector((2.85, 0.35, 0)))
G1C = CL + Vector((-2.35, 0.78, 0))
CHAIR = {k: v.location.copy() for k, v in S_class.chairs.items()}
N_CHAIR = CHAIR[(1, 1, 1)]
D_CHAIR = CHAIR[(1, 1, 0)]
E_CHAIR = CHAIR[(2, 2, 0)]
F_CHAIR = CHAIR[(3, 2, 1)]
N_DESK = S_class.desks[(1, 1, 1)].location.copy()
park_add('class', S_class.door, 'rotation_euler', (0, 0, math.radians(-95)))
park_add('class_cold', S_class.door, 'rotation_euler', (0, 0, math.radians(-95)))
SET_COLLS['class'] = SET_COLLS['klass']
SET_WORLD['class'] = SET_WORLD['klass']
PARK['klass'] = PARK.get('class', [])

# props for the classroom (parked under the floor when unused)
CP = new_coll('PROPS_class', L)
SET_COLLS['klass'] = SET_COLLS['klass'] + [CP]
SET_COLLS['class_cold'] = SET_COLLS['class_cold'] + [CP]
SCRIB = SK.plane('cl_scribble', CP, SK.img_mat('M_scribble', ASSETS / 'desk_scribble.png', rough=0.5, alpha=True),
                 N_DESK + Vector((0, 0, 0.7325)), 0.60, 0.43)
WB = SK.img_mat('M_wb', ASSETS / 'whiteboard.png', emit=0.15, rough=0.3)
S_class.board.material_slots[0].material = WB
BAG = SK.backpack('cl_bag', CP)
BAG.rotation_mode = 'XYZ'
BOOKS = [SK.book(f'cl_book{i}', CP, SM[m]) for i, m in enumerate(('book_r', 'book_b', 'book_g'))]
PENS = []
for i, col in enumerate(('#1b3f8f', '#c8262c')):
    pm = mat_principled(f'M_pen{i}', hexc(col), 0.35)
    PENS.append(SK.cyl(f'cl_pen{i}', CP, pm, (0, 0, -0.07), (0, 0, 0.07), 0.0055, seg=8))
    PENS[-1].rotation_mode = 'XYZ'
PAPERS = [SK.plane(f'cl_paper{i}', CP, SM['paper'], (0, 0, 0), 0.21, 0.297) for i in range(3)]
PH = {}
for tag in ('T', 'B', 'E', 'O', 'N'):
    mats_ = [SCR_REC, SCR_GROUP[0], SCR_GROUP[1], SCR_GROUP[2], SCR_GROUP[3], SCR_OFF]
    PH[tag] = make_phone(f'cl_phone_{tag}', CP, mats_)
FLASH = [new_light(f'cl_flash{i}', CP, 'POINT', 0.0, (0.95, 0.97, 1.0, 1), loc=(0, 0, 0), size=0.02) for i in range(3)]
GLOW = new_light('cl_phoneglow', CP, 'POINT', 0.0, (0.75, 0.85, 1.0, 1), loc=(0, 0, 0), size=0.03)
GLOW.data.use_soft_falloff = True
FAR = Vector((CL.x, 0, -50))
for mood in ('klass', 'class_cold'):
    for ob in [SCRIB, BAG] + BOOKS + PENS + PAPERS + [PH[k][0] for k in PH]:
        park_add(mood, ob, 'location', tuple(FAR))
        park_add(mood, ob, 'rotation_euler', (0, 0, 0))
    park_add(mood, SCRIB, 'location', tuple(N_DESK + Vector((0, 0, 0.7325))))
    for li in FLASH + [GLOW]:
        park_add(mood, li.data, 'energy', 0.0)
    for k in PH:
        for i, p in enumerate(PH[k][1]):
            park_add(mood, p, 'hide_render', 0 if i == 5 else 1)


def sitP(pp, chair_loc, face=180, lean=6):
    P = PO.sit_chair(pp, lean=lean)
    return place(P, Vector(chair_loc) - RZ(face) @ Vector((0, 0.07, 0)), face)


def sitting(pp, chair_loc, f, t, look_at=None, e=None, w=1.0):
    P = sitP(pp, chair_loc)
    for s, sg in (('L', 1), ('R', -1)):
        P[f'hand_{s}'] = V((0.16 * sg, -0.34, 0.74 - (pp.hip0.z - 0.10 - 0.46) * 0 + 0.0))
    P['hand_L'] = V((0.16, -0.30, 0.72))
    P['hand_R'] = V((-0.16, -0.30, 0.72))
    if look_at is not None:
        aim(P, pp, look_at, w)
    P['expr'] = EX(pp, e or PO.NEUTRAL, f)
    return P


def talk(e, t, amt=0.25, ph=0.0):
    e = dict(e)
    e['jawOpen'] = e.get('jawOpen', 0) + amt * max(0, math.sin(t * 11 + ph)) * (0.5 + 0.5 * math.sin(t * 2.3 + ph))
    return e


def group1(f, t, look=None, wlook=0.0, e_after=None, kx=0.0):
    """T, R, B chatting at the front-left; optionally turning to look at a point"""
    out = {}
    for pp, ph in ((Tt, 0.0), (Rr, 1.7), (Bb, 3.1)):
        at = POS[pp.tag]
        P = place(PO.stand(pp, 0.5, t + ph), at, face_to(at, G1C) + 0)
        if look is not None and wlook > 0:
            aim(P, pp, look, wlook)
        e = talk(PO.LAUGH(0.45, math.sin(t * 10 + ph)), t, 0.2, ph)
        if e_after is not None:
            e = PO.eblend(e, e_after, wlook)
        P['expr'] = EX(pp, e, f)
        pp.pose(f, P)
        out[pp.tag] = P
    return out


@shot
def s09_enter():
    c = scene('s09_enter', 'klass', [Nn, Tt, Rr, Bb, Kk, Oo, Ee, Ff, Dd], lens=40, fstop=2.8)
    for f, t, k in frames_of(c):
        P, pos = walkP(Nn, DOOR_IN, 90, t, speed=1.0, stride=0.5, arms=0.8)
        P['expr'] = EX(Nn, PO.SMILE_SOFT, f)
        Nn.pose(f, P)
        earbuds(f)
        group1(f, t)
        for pp, other in ((Kk, POS['O']), (Oo, POS['K'])):
            Pk = place(PO.stand(pp, 0.4, t), POS[pp.tag], face_to(POS[pp.tag], other))
            Pk['expr'] = EX(pp, talk(PO.SMILE_SOFT, t, 0.2, 2.0), f)
            pp.pose(f, Pk)
        Ee.pose(f, sitting(Ee, E_CHAIR, f, t, POS['T'] + Vector((0, 0, 1.4)), PO.SMILE_SOFT, 0.6))
        Ff.pose(f, sitting(Ff, F_CHAIR, f, t))
        Dd.pose(f, sitting(Dd, D_CHAIR, f, t, None, PO.NEUTRAL))
        cam = CL + Vector((-1.2 - 0.25 * k, 2.2, 1.45))
        bake_cam(c.cam, f, cam, est_eye(Nn, P) + Vector((0, 0, -0.25)), lens=50)


def n_walk_in(t, t_total=1.3):
    """N continues from the door to N_STOP"""
    d = (N_STOP - DOOR_IN).length
    P, pos = walkP(Nn, DOOR_IN, 90, t + 1.3, speed=1.0, stride=0.5, arms=0.8)
    if (pos - DOOR_IN).length >= d:
        P = place(PO.stand(Nn), N_STOP, 90)
        pos = N_STOP
    return P, pos


@shot
def s10_stop():
    c = scene('s10_stop', 'klass', [Nn, Tt, Rr, Bb, Kk, Oo, Ee, Dd], lens=45, fstop=2.4)
    for f, t, k in frames_of(c):
        P, pos = n_walk_in(t)
        P['expr'] = EX(Nn, PO.eblend(PO.SMILE_SOFT, PO.UNEASY, kk(t, 1.0, 2.2)), f)
        Nn.pose(f, P)
        earbuds(f)
        neye = est_eye(Nn, P)
        w = kk(t, 0.3, 0.9)
        group1(f, t, neye, w, PO.SMIRK)
        for pp, other, dl in ((Kk, POS['O'], 0.5), (Oo, POS['K'], 0.7)):
            Pk = place(PO.stand(pp, 0.4, t), POS[pp.tag], face_to(POS[pp.tag], other))
            aim(Pk, pp, neye, kk(t, dl, dl + 0.6))
            Pk['expr'] = EX(pp, PO.eblend(PO.SMILE_SOFT, PO.SNEER, kk(t, dl, dl + 0.6)), f)
            pp.pose(f, Pk)
        Ee.pose(f, sitting(Ee, E_CHAIR, f, t, neye, PO.SMIRK, kk(t, 0.6, 1.2)))
        Dd.pose(f, sitting(Dd, D_CHAIR, f, t, neye, PO.UNEASY, kk(t, 0.8, 1.5) * 0.7))
        cam = CL + Vector((-1.25, -0.55, 1.32)) + handheld(t, 0.004, 9)
        bake_cam(c.cam, f, cam, neye + Vector((0.4, -0.3, -0.15)), focus=(neye - cam).length)


@shot
def s11_smile():
    c = scene('s11_smile', 'klass', [Nn, Tt, Rr, Bb], lens=85, fstop=1.8)
    for f, t, k in frames_of(c):
        P = place(PO.stand(Nn), N_STOP, 90)
        ear = kk(t, 0.55, 1.0) * (1 - kk(t, 1.25, 1.75))
        PO.to_ear(P, Nn, 'R', ear)
        PO.add(P, 'head', (4 * kk(t, 0.8, 1.6), -6 * kk(t, 0.2, 0.9), 0))
        e = PO.eblend(PO.SMILE_SOFT, PO.UNEASY, kk(t, 0.25, 1.1))
        e = PO.look(e, -0.3 * kk(t, 0.2, 0.7) + 0.5 * kk(t, 0.9, 1.4), -0.1)
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        earbuds(f, 1.0, 0.0 if t > 1.1 else 1.0)
        group1(f, t + 3, est_eye(Nn, P), 1.0, PO.SMIRK)
        eye = est_eye(Nn, P)
        cam = eye + Vector((0.95 - 0.08 * k, -0.22, -0.04)) + handheld(t, 0.002, 10)
        bake_cam(c.cam, f, cam, eye)


@shot
def s12_stares():
    c = scene('s12_stares', 'klass', [Tt, Rr, Bb, Kk, Oo, Ee, Ff, Dd], lens=28, fstop=4.0)
    a, b = CL + Vector((-3.7, 2.6, 1.45)), CL + Vector((-1.9, 1.75, 1.42))
    for f, t, k in frames_of(c):
        u = ease_io(k, 2)
        cam = a.lerp(b, u) + Vector((0, 0, 0.02 * math.sin(t * 6.0))) + handheld(t, 0.004, 11)
        tgt = cam + Vector((0.8, -1.6, -0.35))
        bake_cam(c.cam, f, cam, tgt)
        for pp, ph in ((Tt, 0), (Rr, 1), (Bb, 2)):
            at = POS[pp.tag] + Vector((0.25, 0, 0)) * (1 if pp is Bb else 0)
            P = place(PO.stand(pp, 0.4, t + ph), at, face_to(at, cam))
            aim(P, pp, cam)
            P['expr'] = EX(pp, PO.SMIRK if pp is not Rr else PO.SNEER, f)
            pp.pose(f, P)
        for pp in (Kk, Oo):
            P = place(PO.stand(pp, 0.4, t), POS[pp.tag], face_to(POS[pp.tag], cam))
            aim(P, pp, cam)
            P['expr'] = EX(pp, PO.SNEER, f)
            pp.pose(f, P)
        Ee.pose(f, sitting(Ee, E_CHAIR, f, t, cam, PO.SMIRK))
        Ff.pose(f, sitting(Ff, F_CHAIR, f, t, cam, PO.NEUTRAL))
        Dd.pose(f, sitting(Dd, D_CHAIR, f, t, cam + Vector((0.4, 0, -0.6)), PO.GUILT, 0.5))


# ---------------------------------------------------------------------- chorus 1
N_AT_DESK = N_CHAIR + Vector((0, -0.12, 0))     # standing between chair and desk? (chair is behind her)
N_STAND = CL + Vector((N_DESK.x - CL.x, N_DESK.y - CL.y - 0.47, 0))


def n_desk_P(t, look_down=1.0):
    P = place(PO.stand(Nn), N_STAND, 180)
    PO.add(P, 'spine', (10 * look_down, 0, 0))
    PO.add(P, 'head', (28 * look_down, 0, 0))
    PO.add(P, 'neck', (8 * look_down, 0, 0))
    return P


def to_local(pp, P, world):
    return RZ(-P['face']) @ (Vector(world) - Vector(P['at']))


@shot
def s13_desk():
    c = scene('s13_desk', 'class_cold', [Nn], lens=20, fstop=4.0)
    top = N_DESK + Vector((0, 0, 0.73))
    for f, t, k in frames_of(c):
        P = n_desk_P(t)
        for s, dx in (('L', 0.22), ('R', -0.22)):
            P[f'hand_{s}'] = to_local(Nn, P, top + Vector((-dx, -0.2, 0.03))).lerp(Nn.hang(s), 1 - kk(t, 0.4, 0.9))
        P['expr'] = EX(Nn, PO.SHOCK, f)
        Nn.pose(f, P)
        lens = 20 + 30 * ease_out_expo(clamp(t / 0.3)) + 4 * k
        cam = top + Vector((0.02, 0.06, 1.05 - 0.05 * k)) + handheld(t, 0.006 * (1 - kk(t, 0.2, 0.8)) + 0.001, 12, 6)
        bake_cam(c.cam, f, cam, top + Vector((0, 0.0, 0)), roll=math.radians(4), lens=lens)


@shot
def s14_react():
    c = scene('s14_react', 'class_cold', [Nn], lens=85, fstop=1.8)
    for f, t, k in frames_of(c):
        P = n_desk_P(t)
        PO.add(P, 'head', (-6 * kk(t, 0.0, 0.3), 0, 0))
        e = PO.eblend(PO.SHOCK, PO.HURT, kk(t, 0.5, 1.4))
        e = PO.look(e, 0, -0.6)
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        eye = est_eye(Nn, P)
        cam = eye + Vector((0.08, 0.78 - 0.1 * k, -0.33)) + handheld(t, 0.002, 13)
        bake_cam(c.cam, f, cam, eye + Vector((0, 0, -0.02)))


@shot
def s15_rub():
    c = scene('s15_rub', 'class_cold', [Nn], lens=50, fstop=2.0)
    top = N_DESK + Vector((0, 0, 0.73))
    for f, t, k in frames_of(c):
        P = n_desk_P(t)
        PO.add(P, 'spine', (18, 0, 0))
        rub = top + Vector((-0.05 + 0.07 * math.sin(t * 15), -0.02 + 0.02 * math.cos(t * 15), 0.035))
        P['hand_R'] = to_local(Nn, P, rub)
        P['hand_L'] = to_local(Nn, P, top + Vector((0.2, -0.17, 0.035)))
        P['grip_R'] = 0.15
        P['expr'] = EX(Nn, PO.HURT, f)
        Nn.pose(f, P)
        cam = top + Vector((-0.42, 0.30, 0.14)) + handheld(t, 0.002, 14)
        bake_cam(c.cam, f, cam, top + Vector((-0.04, -0.03, 0.0)))


BAG_CHAIR = N_CHAIR + Vector((0, -0.19, 0.42))
B_GRAB_AT = N_CHAIR + Vector((0.45, -0.75, 0))


@shot
def s16_grab():
    c = scene('s16_grab', 'class_cold', [Nn, Bb, Tt], lens=40, fstop=2.8)
    for f, t, k in frames_of(c):
        # B walks in from behind and grabs the bag hanging on her chair
        if t < 0.7:
            Pb, pb = walkP(Bb, B_GRAB_AT + Vector((0.2, -0.5, 0)), face_to(B_GRAB_AT + Vector((0.2, -0.5, 0)), B_GRAB_AT),
                           t, speed=1.0, stride=0.5)
        else:
            Pb = place(PO.stand(Bb), B_GRAB_AT, face_to(B_GRAB_AT, BAG_CHAIR))
        reach_k = kk(t, 0.5, 0.85)
        lift = kk(t, 0.9, 1.4)
        hand_tgt = BAG_CHAIR.lerp(Vector(Pb['at']) + RZ(Pb['face']) @ Vector((-0.12, -0.38, 1.22)), lift)
        Pb['hand_R'] = to_local(Bb, Pb, hand_tgt).lerp(Bb.hang('R'), 1 - reach_k) if t < 0.9 else to_local(Bb, Pb, hand_tgt)
        Pb['apole_R'] = V((-0.7, 0.3, -0.2))
        aim(Pb, Bb, est_eye(Nn, n_desk_P(t)), kk(t, 0.9, 1.3))
        Pb['expr'] = EX(Bb, PO.eblend(PO.SMIRK, PO.LAUGH(0.6), kk(t, 1.0, 1.4)), f)
        Bb.pose(f, Pb)
        bag = hand_w(Bb, Pb, 'R') + Vector((0, 0, -0.42)) if t >= 0.85 else BAG_CHAIR + Vector((0, 0, -0.22))
        bake_loc(BAG, f, bag)
        bake_rot(BAG, f, (0, 0, 0))
        P = n_desk_P(t, 1 - kk(t, 0.7, 1.1))
        aim(P, Nn, est_eye(Bb, Pb), kk(t, 0.8, 1.2))
        P['expr'] = EX(Nn, PO.eblend(PO.HURT, PO.SHOCK, kk(t, 0.8, 1.1)), f)
        Nn.pose(f, P)
        Pt = place(PO.stand(Tt, 0.4, t), CL + Vector((-1.6, -1.2, 0)), face_to(CL + Vector((-1.6, -1.2, 0)), N_STAND))
        Pt['expr'] = EX(Tt, PO.LAUGH(0.5, math.sin(t * 12)), f)
        Tt.pose(f, Pt)
        cam = CL + Vector((-1.85, 0.75, 1.3)) + handheld(t, 0.005, 15)
        bake_cam(c.cam, f, cam, CL + Vector((-0.45, -0.55, 1.05)), focus=((N_STAND - cam).length))


# bag flight (shared by s17 / s18)
B_THROW_AT = CL + Vector((-0.35, -0.8, 0))
SHIFT = Vector((-0.25, 0.45, 0))
LAND = CL + Vector((1.85, -3.2, 0.0)) + SHIFT
REST = dict(bag=(LAND + Vector((0, 0, 0.08)), (math.radians(90), 0, math.radians(35))),
            b0=(SHIFT + CL + Vector((1.45, -2.95, 0.012)), (0, 0, math.radians(20))),
            b1=(SHIFT + CL + Vector((2.25, -2.75, 0.012)), (0, 0, math.radians(70))),
            b2=(SHIFT + CL + Vector((1.3, -3.45, 0.012)), (0, 0, math.radians(-30))),
            p0=(SHIFT + CL + Vector((1.2, -2.62, 0.006)), (math.radians(90), 0, math.radians(15))),
            p1=(SHIFT + CL + Vector((2.4, -3.45, 0.006)), (math.radians(90), 0, math.radians(80))),
            q0=(SHIFT + CL + Vector((1.7, -2.55, 0.003)), (0, 0, math.radians(12))),
            q1=(SHIFT + CL + Vector((2.5, -3.05, 0.003)), (0, 0, math.radians(-25))),
            q2=(SHIFT + CL + Vector((1.05, -3.2, 0.003)), (0, 0, math.radians(50))))
ITEMS = dict(b0=BOOKS[0], b1=BOOKS[1], b2=BOOKS[2], p0=PENS[0], p1=PENS[1], q0=PAPERS[0], q1=PAPERS[1], q2=PAPERS[2])
REL = 0.38           # release time (real seconds)
FLIGHT = 0.9         # flight duration (real seconds)


def bag_flight(tr):
    """real time tr since s17 start -> bag position"""
    p0 = B_THROW_AT + Vector((0.25, -0.2, 1.45))
    p1 = REST['bag'][0] + Vector((0, 0, 0.12))
    u = clamp((tr - REL) / FLIGHT)
    pos = p0.lerp(p1, u) + Vector((0, 0, 1.0 * 4 * u * (1 - u)))
    return pos, u


def item_pos(key, tr, i):
    """items spill out of the bag mid-flight, land at their rest spots (slow)"""
    rest, rot = REST[key]
    t_out = REL + 0.35 + 0.06 * i
    if tr < t_out:
        return None
    src, _ = bag_flight(t_out)
    land_t = REL + FLIGHT + 0.15 + 0.08 * i + (0.6 if key[0] == 'q' else 0)
    u = clamp((tr - t_out) / (land_t - t_out))
    h = 0.6 if key[0] != 'q' else 0.9
    pos = src.lerp(rest, u) + Vector((0, 0, h * 4 * u * (1 - u)))
    spin = (1 - u) * (3.0 + i)
    r = (rot[0] + spin * (1 if i % 2 else -1), rot[1] + spin * 0.7, rot[2] + spin * 0.5)
    return pos, r


@shot
def s17_throw():
    c = scene('s17_throw', 'class_cold', [Bb, Tt, Rr], lens=32, fstop=4.0)
    for f, t, k in frames_of(c):
        tr = t * 0.6                                    # slow motion
        Pb = place(PO.stand(Bb), B_THROW_AT, face_to(B_THROW_AT, LAND))
        back = kk(tr, 0.0, 0.25) * (1 - kk(tr, 0.25, REL))
        fwd = kk(tr, 0.25, REL + 0.1)
        sh = Bb.sh['R']
        hand = V((sh.x - 0.1 + 0.05 * back, sh.y + 0.25 * back - 0.4 * fwd, sh.z + 0.15 * back + 0.1 * fwd))
        Pb['hand_R'] = hand
        Pb['apole_R'] = V((-0.7, 0.4, -0.3))
        PO.add(Pb, 'spine', (6 * fwd, 18 * back - 22 * fwd, 0))
        Pb['expr'] = EX(Bb, PO.LAUGH(0.8, math.sin(t * 8)), f)
        Bb.pose(f, Pb)
        if tr < REL:
            bag = hand_w(Bb, Pb, 'R') + Vector((0, 0, -0.35))
        else:
            bag, u = bag_flight(tr)
        bake_loc(BAG, f, bag)
        bake_rot(BAG, f, (max(0, tr - REL) * 2.5, max(0, tr - REL) * 1.2, 0.6))
        for i, (key, ob) in enumerate(ITEMS.items()):
            r = item_pos(key, tr, i)
            if r:
                bake_loc(ob, f, r[0])
                bake_rot(ob, f, r[1])
        for pp, at in ((Tt, CL + Vector((-1.4, -1.6, 0))), (Rr, CL + Vector((-1.0, -2.1, 0)))):
            P = place(PO.laugh(pp, t, 0.9, hash(pp.tag) % 5), at, face_to(at, LAND))
            pp.pose(f, P)
        cam = bag + Vector((0.95, 1.6, 0.25)) * 1.3 + Vector((-0.4, 0, 0))
        bake_cam(c.cam, f, cam, bag, roll=math.radians(-6))


@shot
def s18_spill():
    c = scene('s18_spill', 'class_cold', [Tt, Rr, Bb], lens=28, fstop=2.8)
    for f, t, k in frames_of(c):
        tr = 1.8 * 0.6 + t * 0.6
        bag, u = bag_flight(tr)
        if u >= 1.0:
            s = clamp((tr - REL - FLIGHT) / 0.4)
            bag = (bag_flight(REL + FLIGHT)[0]).lerp(REST['bag'][0], ease_out(s))
            rot = Vector(REST['bag'][1]) * ease_out(s) + Vector((2.2, 1.1, 0.6)) * (1 - ease_out(s))
        else:
            rot = Vector((max(0, tr - REL) * 2.5, max(0, tr - REL) * 1.2, 0.6))
        bake_loc(BAG, f, bag)
        bake_rot(BAG, f, tuple(rot))
        for i, (key, ob) in enumerate(ITEMS.items()):
            r = item_pos(key, tr, i)
            if r:
                bake_loc(ob, f, r[0])
                bake_rot(ob, f, r[1])
        for pp, at in ((Tt, CL + Vector((-0.2, -1.5, 0))), (Rr, CL + Vector((0.3, -1.9, 0))),
                       (Bb, CL + Vector((-0.5, -2.2, 0)))):
            pp.pose(f, place(PO.laugh(pp, t, 1.0, hash(pp.tag) % 5), at, face_to(at, LAND)))
        cam = CL + Vector((1.05, -2.45, 0.14)) + handheld(t, 0.003, 16)
        bake_cam(c.cam, f, cam, LAND + Vector((0.0, -0.05, 0.1)))


def items_rest(f):
    bake_loc(BAG, f, REST['bag'][0])
    bake_rot(BAG, f, REST['bag'][1])
    for key, ob in ITEMS.items():
        bake_loc(ob, f, REST[key][0])
        bake_rot(ob, f, REST[key][1])


CROUCH_AT = CL + Vector((1.62, -2.82, 0)) + SHIFT
CIRCLE_C = CROUCH_AT + Vector((0.0, -0.1, 0))
RING = dict(T=-150, R=-105, B=150, K=105, O=40, E=-30)


def ring_pos(tag, r=1.15):
    a = math.radians(RING[tag])
    return CIRCLE_C + Vector((math.sin(a) * r, math.cos(a) * r, 0))


def crouchP(t, reach_to=None, rk=0.0, look=None):
    P = PO.crouch_pick(Nn, reach=(0.10, -0.40))
    place(P, CROUCH_AT, face_to(CROUCH_AT, LAND))
    if reach_to is not None:
        P['hand_R'] = Vector(P['hand_R']).lerp(to_local(Nn, P, reach_to), rk)
    if look is not None:
        PO.add(P, 'spine', (-22, 0, 0))
        aim(P, Nn, look)
    return P


def ring_students(f, t, tags, look_at, phone_tags=(), point_tags=()):
    out = {}
    for tag in tags:
        pp = BYTAG[tag]
        at = ring_pos(tag)
        P = PO.laugh(pp, t, 0.9, (RING[tag] % 7) * 0.9)
        place(P, at, face_to(at, CIRCLE_C))
        aim(P, pp, look_at, 0.7)
        if tag in phone_tags:
            PO.phone_up(P, pp, 'R')
        if tag in point_tags:
            PO.point_at(P, pp, 'R', to_local(pp, P, look_at + Vector((0, 0, 0.2))))
        pp.pose(f, P)
        out[tag] = P
    return out


@shot
def s19_laugh():
    c = scene('s19_laugh', 'class_cold', [Tt, Rr, Bb], lens=24, fstop=2.8)
    nloc = CROUCH_AT + Vector((0, 0, 0.9))
    for f, t, k in frames_of(c):
        items_rest(f)
        Ps = ring_students(f, t, ('T', 'R', 'B'), nloc, point_tags=('B',))
        cam = CIRCLE_C + Vector((0.1, 0.95, 0.85)) + handheld(t, 0.004, 17)
        tgt = (est_eye(Tt, Ps['T']) + est_eye(Bb, Ps['B']) + est_eye(Rr, Ps['R'])) / 3
        bake_cam(c.cam, f, cam, tgt + Vector((0, 0, -0.1)), focus=(est_eye(Tt, Ps['T']) - cam).length)


@shot
def s20_pick():
    c = scene('s20_pick', 'class_cold', [Nn, Tt, Rr, Bb], lens=35, fstop=4.0)
    for f, t, k in frames_of(c):
        items_rest(f)
        rk = kk(t, 0.2, 0.7) * (1 - kk(t, 1.0, 1.5))
        P = crouchP(t, REST['b0'][0] + Vector((0, 0, 0.05)), rk)
        P['expr'] = EX(Nn, PO.HURT, f)
        Nn.pose(f, P)
        if t > 1.0:
            bake_loc(BOOKS[0], f, hand_w(Nn, P, 'R') + Vector((0, 0, -0.02)))
        ring_students(f, t, ('T', 'R', 'B'), CROUCH_AT + Vector((0, 0, 0.6)))
        cam = CROUCH_AT + Vector((1.1, 1.25, 2.55 - 0.1 * k))
        bake_cam(c.cam, f, cam, CROUCH_AT + Vector((0.0, -0.2, 0.35)))


@shot
def s21_kick():
    c = scene('s21_kick', 'class_cold', [Nn, Kk], lens=35, fstop=2.0)
    pen0 = REST['p0'][0]
    K_AT = pen0 + Vector((-0.38, 0.32, 0))
    for f, t, k in frames_of(c):
        items_rest(f)
        P = crouchP(t, pen0 + Vector((0.03, -0.02, 0.04)), kk(t, 0.1, 0.65))
        P['expr'] = EX(Nn, PO.HURT, f)
        Nn.pose(f, P)
        Pk = place(PO.stand(Kk), K_AT, face_to(K_AT, pen0))
        kick = kk(t, 0.55, 0.75) * (1 - kk(t, 0.85, 1.3))
        Pk['foot_R'] = Vector(Pk['foot_R']).lerp(to_local(Kk, Pk, pen0 + Vector((0.05, -0.1, 0.06))), kick)
        Pk['fpitch_R'] = 20 * kick
        Pk['hip_rot'] = (0, 0, -4 * kick)
        Pk['expr'] = EX(Kk, PO.SNEER, f)
        Kk.pose(f, Pk)
        s = kk(t, 0.72, 1.3)
        pen = pen0.lerp(pen0 + Vector((-0.9, -0.55, 0)), ease_out(s, 2))
        bake_loc(PENS[0], f, pen)
        bake_rot(PENS[0], f, (math.radians(90), 0, REST['p0'][1][2] + 6 * s))
        cam = pen0 + Vector((0.12, -0.55, 0.08)) + handheld(t, 0.002, 18)
        bake_cam(c.cam, f, cam, pen0 + Vector((-0.05, 0.05, 0.04)))


@shot
def s22_circle():
    c = scene('s22_circle', 'class_cold', [Tt, Rr, Bb, Kk, Oo, Ee], lens=22, fstop=4.0)
    for f, t, k in frames_of(c):
        items_rest(f)
        nloc = CIRCLE_C + Vector((0, 0, 0.75))
        ring_students(f, t, ('T', 'R', 'B', 'K', 'O', 'E'), nloc, point_tags=('B', 'R'), phone_tags=('E',))
        cam = CIRCLE_C + Vector((0, 0, 0.6))
        a = math.radians(-160 + 70 * k)
        tgt = cam + Vector((math.sin(a), math.cos(a), 0.55))
        bake_cam(c.cam, f, cam, tgt, roll=math.radians(8 * math.sin(t * 1.2)))


def phone_in_hand(pp, P, root, f, side='R', fwd=0.07, up=0.07, eye=None, flip=False):
    hand = hand_w(pp, P, side)
    eye = eye or est_eye(pp, P)
    d = (hand - eye)
    d.z = 0
    d.normalize()
    pos = hand + d * fwd + Vector((0, 0, up))
    face_dir = (eye - pos)
    if flip:
        face_dir = -face_dir
    phone_pose(root, f, pos, face_dir)
    return pos


@shot
def s23_rec():
    c = scene('s23_rec', 'class_cold', [Nn, Tt, Rr], lens=50, fstop=2.0)
    ph, scr = PH['T']
    for f, t, k in frames_of(c):
        items_rest(f)
        P = crouchP(t, None, 0, look=est_eye(Tt, ring_students(f, t, ('T', 'R'), CIRCLE_C + Vector((0, 0, 0.7)),
                                                                    phone_tags=('T',))['T']))
        P['expr'] = EX(Nn, PO.HURT, f)
        Nn.pose(f, P)
        Pt = ring_students(f, t, ('T', 'R'), CIRCLE_C + Vector((0, 0, 0.7)), phone_tags=('T',))['T']
        teye = est_eye(Tt, Pt)
        pos = phone_in_hand(Tt, Pt, ph, f, 'R', 0.05, 0.08, eye=teye)
        key_screen(scr, f, 0)
        back = (teye - CIRCLE_C)
        back.z = 0
        back.normalize()
        side = back.cross(Vector((0, 0, 1)))
        cam = teye + back * 0.32 - side * 0.12 + Vector((0, 0, 0.04)) + handheld(t, 0.002, 19)
        bake_cam(c.cam, f, cam, pos, focus=(pos - cam).length)


@shot
def s24_phones():
    c = scene('s24_phones', 'class_cold', [Tt, Ee, Oo, Bb], lens=24, fstop=4.0, bloom=0.5)
    for f, t, k in frames_of(c):
        items_rest(f)
        nloc = CIRCLE_C + Vector((0, 0, 0.7))
        Ps = ring_students(f, t, ('T', 'E', 'O', 'B'), nloc, phone_tags=('T', 'E', 'O'))
        for i, tag in enumerate(('T', 'E', 'O')):
            pp = BYTAG[tag]
            pos = phone_in_hand(pp, Ps[tag], PH[tag][0], f, 'R', 0.05, 0.08, eye=nloc + Vector((0, 0, 3)), flip=False)
            phone_pose(PH[tag][0], f, pos, (nloc - pos))
            key_screen(PH[tag][1], f, 5)
            fl = FLASH[i]
            bake_loc(fl, f, pos + (nloc - pos).normalized() * 0.03)
            ph_ = (t * 3.1 + i * 0.37) % 1.0
            BK.put(fl.data, 'energy', f, 12.0 if ph_ < 0.06 else 0.0)
        heads = est_eye(Tt, Ps['T']).lerp(est_eye(Bb, Ps['B']), 0.25 * k)
        away = CIRCLE_C - heads
        away.z = 0
        cam = CIRCLE_C + away.normalized() * 0.45 + Vector((0, 0, 0.6))
        sw = Vector((math.sin(t * 0.7) * 0.15, math.cos(t * 0.5) * 0.1, 0.1))
        bake_cam(c.cam, f, cam, heads + sw, roll=math.radians(-10 + 6 * k))


@shot
def s25_look():
    c = scene('s25_look', 'class_cold', [Nn, Tt, Bb], lens=85, fstop=1.8)
    for f, t, k in frames_of(c):
        items_rest(f)
        Ps = ring_students(f, t, ('T', 'B'), CIRCLE_C + Vector((0, 0, 0.7)), phone_tags=('T',))
        look = est_eye(Tt, Ps['T'])
        P = crouchP(t, None, 0, look=look)
        e = PO.eadd(PO.HURT, browInnerUp=0.2, eyeSquintLeft=0.1, eyeSquintRight=0.1)
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        key_tears(f, 0.6 * kk(t, 0.6, 1.5), 0.0, t, 0.3)
        eye = est_eye(Nn, P)
        d = (look - eye).normalized()
        cam = eye + d * 0.85 + Vector((0, 0, -0.08)) + handheld(t, 0.002, 20)
        bake_cam(c.cam, f, cam, eye)


def chat_shot(name, stages, push=0.0):
    c = scene(name, 'class_cold', [Bb], lens=50, fstop=2.2)
    ph, scr = PH['B']
    B_AT = CL + Vector((-0.6, -1.3, 0))
    for f, t, k in frames_of(c):
        items_rest(f)
        P = place(PO.stand(Bb), B_AT, face_to(B_AT, CROUCH_AT))
        PO.phone_hold(P, Bb, two=True, z=0.08)
        P['expr'] = EX(Bb, PO.LAUGH(0.6, math.sin(t * 9)), f)
        Bb.pose(f, P)
        beye = est_eye(Bb, P)
        hands = (hand_w(Bb, P, 'L') + hand_w(Bb, P, 'R')) / 2
        pos = hands + (hands - beye).normalized() * 0.03 + Vector((0, 0, 0.05))
        phone_pose(ph, f, pos, beye - pos, up_hint=(Vector((0, 0, 1)) + (pos - beye).normalized()))
        idx = stages[0] if t < stages[2] else stages[1]
        key_screen(scr, f, idx)
        back = (beye - pos)
        back.z = 0
        back.normalize()
        side = back.cross(Vector((0, 0, 1)))
        cam = beye + back * 0.10 + side * 0.17 + Vector((0, 0, 0.07))
        cam = cam.lerp(pos, push * k * 1.5) + handheld(t, 0.0015, 21)
        tgt = pos + Vector((0, 0, -0.01 - 0.03 * push * k))
        bake_cam(c.cam, f, cam, tgt, focus=(pos - cam).length)


@shot
def s26_chat():
    chat_shot('s26_chat', (1, 2, 0.85))


@shot
def s27_sticker():
    chat_shot('s27_sticker', (3, 4, 0.8), push=0.12)


@shot
def s28_girlphone():
    c = scene('s28_girlphone', 'class_cold', [Tt, Rr], lens=60, fstop=2.0)
    ph, scr = PH['T']
    T_AT = CL + Vector((-2.2, -1.2, 0))
    R_AT = T_AT + RZ(200) @ Vector((0.42, 0.22, 0))
    for f, t, k in frames_of(c):
        items_rest(f)
        P = place(PO.stand(Tt), T_AT, 200)
        PO.phone_hold(P, Tt, two=True, z=0.06)
        P['expr'] = EX(Tt, PO.LAUGH(0.85, math.sin(t * 11)), f)
        PO.add(P, 'cl', (0, 0, 3 * math.sin(t * 11)))
        Tt.pose(f, P)
        teye = est_eye(Tt, P)
        hands = (hand_w(Tt, P, 'L') + hand_w(Tt, P, 'R')) / 2
        pos = hands + Vector((0, 0, 0.05))
        phone_pose(ph, f, pos, teye - pos)
        key_screen(scr, f, 4)
        bake_loc(GLOW, f, pos + (teye - pos).normalized() * 0.06)
        BK.put(GLOW.data, 'energy', f, 1.5)
        Pr = place(PO.stand(Rr), R_AT, 200 - 25)
        PO.add(Pr, 'spine', (10, -15, -6))
        aim(Pr, Rr, pos, 0.8)
        Pr['expr'] = EX(Rr, PO.LAUGH(0.8, math.sin(t * 10 + 1)), f)
        Rr.pose(f, Pr)
        cam = teye + RZ(200) @ Vector((0.15, -1.05, -0.05)) + handheld(t, 0.003, 22)
        bake_cam(c.cam, f, cam, teye + Vector((-0.1, 0, -0.06)), focus=(teye - cam).length)


def alone_setup(f, t, k):
    items_rest(f)
    P = sitP(Nn, N_CHAIR)
    PO.phone_hold(P, Nn, two=True, z=-0.14, y=0.06)
    PO.add(P, 'head', (16, 0, 0))
    PO.add(P, 'neck', (8, 0, 0))
    ph, scr = PH['N']
    neye = est_eye(Nn, P)
    hands = (hand_w(Nn, P, 'L') + hand_w(Nn, P, 'R')) / 2
    pos = hands + Vector((0, 0, 0.04))
    phone_pose(ph, f, pos, neye - pos)
    key_screen(scr, f, 4)
    bake_loc(GLOW, f, pos + (neye - pos).normalized() * 0.05)
    BK.put(GLOW.data, 'energy', f, 0.6)
    for pp, at, other, ph_ in ((Tt, CL + Vector((-1.0, -1.45, 0)), 'R', 0), (Rr, CL + Vector((-0.6, -1.6, 0)), 'T', 1)):
        o = CL + Vector((-1.0, -1.45, 0)) if other == 'T' else CL + Vector((-0.6, -1.6, 0))
        Pw = place(PO.stand(pp, 0.4, t + ph_), at, face_to(at, o))
        PO.add(Pw, 'spine', (8, 0, 0))
        glance = 0.5 + 0.5 * math.sin(t * 1.7 + ph_ * 2)
        aim(Pw, pp, neye if glance > 0.6 else est_eye(BYTAG[other], {'at': o, 'face': 0}), 0.8)
        Pw['expr'] = EX(pp, talk(PO.SMIRK, t, 0.12, ph_), f)
        pp.pose(f, Pw)
    Pd = sitting(Dd, D_CHAIR, f, t, CL + Vector((4, 0.5, 1.2)), PO.GUILT, 0.6)
    Dd.pose(f, Pd)
    return P, neye


@shot
def s29_alone():
    c = scene('s29_alone', 'class_cold', [Nn, Tt, Rr, Dd], lens=85, fstop=2.0)
    for f, t, k in frames_of(c):
        P, neye = alone_setup(f, t, k)
        P['expr'] = EX(Nn, PO.look(PO.HURT, 0, -0.5), f)
        Nn.pose(f, P)
        cam = neye + Vector((0.3, 1.0 - 0.06 * k, -0.12)) + handheld(t, 0.002, 23)
        bake_cam(c.cam, f, cam, neye + Vector((0, 0, -0.05)))


@shot
def s30_push():
    c = scene('s30_push', 'class_cold', [Nn, Tt, Rr, Dd], lens=85, fstop=1.8)
    for f, t, k in frames_of(c):
        P, neye = alone_setup(f, t, k)
        e = PO.eblend(PO.HURT, PO.CRY, kk(t, 2.0, 4.0) * 0.6)
        e = PO.eadd(e, eyeBlinkLeft=0.7 * kk(t, 2.2, 3.2), eyeBlinkRight=0.7 * kk(t, 2.2, 3.2))
        P['expr'] = EX(Nn, PO.look(e, 0, -0.5), f)
        Nn.pose(f, P)
        key_tears(f, kk(t, 2.6, 3.4), 0.5 * kk(t, 3.2, 4.0), t, 0.25)
        u = ease_io(k, 2)
        cam = neye + Vector((0.3 - 0.2 * u, 1.05 - 0.5 * u, -0.12 + 0.04 * u)) + handheld(t, 0.0015, 24)
        bake_cam(c.cam, f, cam, neye + Vector((0, 0, -0.03)))
