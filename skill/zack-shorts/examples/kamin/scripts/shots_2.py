# exec'd inside 01_build.py -- Acts 3-4 (s31..s47): canteen, toilet, corridor (the worst day).
# ====================================================================== CANTEEN
CA = S_cant.O
TAB = S_cant.tables
CAP = new_coll('PROPS_canteen', L)
SET_COLLS['canteen'] = SET_COLLS['canteen'] + [CAP]


def bench_sit(pp, table, side, dx=0.0):
    """side=-1: south bench (faces +Y), +1: north bench (faces -Y)"""
    face = 180 if side < 0 else 0
    seat = Vector(table) + Vector((dx, 0.62 * side, 0))
    P = PO.sit_chair(pp, seat_h=0.46, lean=8)
    place(P, seat - RZ(face) @ Vector((0, 0.07, 0)), face)
    P['hand_L'] = V((0.15, -0.30, 0.77))
    P['hand_R'] = V((-0.15, -0.30, 0.77))
    return P


N_TAB = TAB[0]
TRAY_C = N_TAB + Vector((0, -0.18, 0.765))
SK.rbox('ca_tray', CAP, SM['tray'], TRAY_C, (0.36, 0.26, 0.015), r=0.004)
_rice = mesh_obj('ca_rice', uv_sphere_mesh('rice_me', 24, 12, 1.0), CAP, SM['rice'], loc=TRAY_C + Vector((-0.07, 0.02, 0.012)))
_rice.scale = (0.07, 0.06, 0.035)
_food = mesh_obj('ca_food', uv_sphere_mesh('food_me', 16, 8, 1.0), CAP, SM['food'], loc=TRAY_C + Vector((0.09, 0.04, 0.012)))
_food.scale = (0.05, 0.04, 0.02)
_veg = mesh_obj('ca_veg', uv_sphere_mesh('veg_me', 16, 8, 1.0), CAP, SM['veg'], loc=TRAY_C + Vector((0.08, -0.07, 0.01)))
_veg.scale = (0.045, 0.035, 0.015)
SPOON = bpy.data.objects.new('ca_spoon', None)
CAP.objects.link(SPOON)
_h = SK.rbox('ca_spoon_h', CAP, SM['metal_light'], (0, 0, 0.06), (0.012, 0.004, 0.12), r=0.0015, seg=1)
_b = mesh_obj('ca_spoon_b', uv_sphere_mesh('spoon_me', 16, 8, 1.0), CAP, SM['metal_light'], loc=(0, 0, -0.01))
_b.scale = (0.018, 0.006, 0.026)
_h.parent = _b.parent = SPOON
for i, tb in enumerate(TAB[1:5]):
    t_ = SK.rbox(f'ca_tray{i}', CAP, SM['tray'], tb + Vector((0.3 * (i % 2 * 2 - 1), 0.1, 0.765)), (0.36, 0.26, 0.015), r=0.004)
for i in range(3):
    SK.cyl(f'ca_cup{i}', CAP, SM['plastic_white'], TAB[1] + Vector((-0.5 + i * 0.45, 0.0, 0.76)),
           TAB[1] + Vector((-0.5 + i * 0.45, 0.0, 0.86)), 0.035, seg=16)

N_SEAT_C = None


def canteen_crowd(f, t):
    groups = [(Tt, TAB[1], 1, -0.3), (Dd, TAB[1], 1, 0.35), (Rr, TAB[1], -1, -0.35), (Ee, TAB[1], -1, 0.3),
              (Bb, TAB[3], -1, -0.35), (Kk, TAB[3], -1, 0.35), (Oo, TAB[3], 1, 0.0), (Ff, TAB[4], -1, 0.0)]
    for i, (pp, tb, side, dx) in enumerate(groups):
        P = bench_sit(pp, tb, side, dx)
        mates = [g for g in groups if g[1] == tb and g[0] is not pp]
        if pp is Dd:
            P['expr'] = EX(pp, PO.GUILT, f)
            aim(P, pp, N_TAB + Vector((0, -0.62, 1.2)), 0.55 * (0.5 + 0.5 * math.sin(t * 0.9)))
        elif not mates:
            P['expr'] = EX(pp, PO.NEUTRAL, f)
            PO.add(P, 'head', (20, 0, 0))
        else:
            tgt = Vector(mates[i % len(mates)][1]) + Vector((mates[i % len(mates)][3], 0.62 * mates[i % len(mates)][2], 1.15))
            aim(P, pp, tgt, 0.7)
            P['expr'] = EX(pp, talk(PO.LAUGH(0.55, math.sin(t * 9 + i)), t, 0.25, i), f)
            PO.add(P, 'spine', (0, 0, 3 * math.sin(t * 9 + i)))
        pp.pose(f, P)


def n_canteen(f, t, stir=True):
    P = bench_sit(Nn, N_TAB, -1, 0.0)
    PO.add(P, 'spine', (12, 0, 0))
    PO.add(P, 'head', (18, 0, 0))
    a = t * 2.2
    tip = TRAY_C + Vector((-0.07 + 0.025 * math.cos(a), 0.02 + 0.02 * math.sin(a), 0.03))
    hand = tip + Vector((0.0, -0.11, 0.06))
    P['hand_R'] = to_local(Nn, P, hand)
    P['grip_R'] = 0.6
    P['hand_L'] = V((0.17, -0.27, 0.77))
    P['expr'] = EX(Nn, PO.look(PO.EMPTY, 0, -0.4), f)
    Nn.pose(f, P)
    d = (tip - hand).normalized()
    bake_loc(SPOON, f, tip)
    bake_rot(SPOON, f, (-d).to_track_quat('Z', 'Y').to_euler())
    return P


@shot
def s31_canteen():
    c = scene('s31_canteen', 'canteen', [Nn, Tt, Rr, Ee, Dd, Bb, Kk, Oo, Ff], lens=32, fstop=5.6)
    for f, t, k in frames_of(c):
        n_canteen(f, t)
        canteen_crowd(f, t)
        cam = CA + Vector((3.7 - 0.7 * k, -3.3, 2.0))
        bake_cam(c.cam, f, cam, N_TAB + Vector((0.6 - 0.2 * k, -0.4, 0.75)), focus=(N_TAB - cam).length)


@shot
def s32_spoon():
    c = scene('s32_spoon', 'canteen', [Nn, Tt, Dd], lens=60, fstop=2.0)
    for f, t, k in frames_of(c):
        P = n_canteen(f, t)
        canteen_crowd(f, t)
        neye = est_eye(Nn, P)
        cam = TRAY_C + Vector((-0.28, 0.42, 0.10)) + handheld(t, 0.0015, 30)
        tgt = TRAY_C + Vector((0, -0.2, 0.22))
        foc = (TRAY_C - cam).length * (1 - kk(t, 1.2, 2.2)) + (neye - cam).length * kk(t, 1.2, 2.2)
        bake_cam(c.cam, f, cam, tgt, focus=foc)


# ====================================================================== TOILET
WC = S_wc.O
WC_AT = WC + Vector((-0.55, 1.22, 0))
WC_LIGHT = bpy.data.objects['wc_top']


def wc_flicker(f, t):
    fl = 1.0 - 0.5 * (1 if (math.sin(t * 37) > 0.97 or (2.1 < t < 2.16)) else 0)
    BK.put(WC_LIGHT.data, 'energy', f, 220 * fl)


def toiletP(t, slide, mouth=1.0):
    Pa = PO.stand(Nn)
    PO.add(Pa, 'spine', (6, 0, 0))
    Pb = PO.sit_floor_hug(Nn, 0.25)
    P = PO.lerpd(Pa, Pb, slide)
    P['hand_R'] = Pb['hand_R'] if slide > 0.5 else Pa['hand_R']
    place(P, WC_AT, 0)
    if mouth:
        PO.hold_books(P, Nn, mouth * (1 - 0.3 * slide))
        P['grip_L'] = P['grip_R'] = 0.85
    return P


@shot
def s33_toilet():
    c = scene('s33_toilet', 'toilet', [Nn], lens=40, fstop=2.4)
    for f, t, k in frames_of(c):
        wc_flicker(f, t)
        slide = ease_io(clamp((t - 0.5) / 1.9), 2)
        sob = math.sin(t * 7) * 0.5 + 0.5
        P = toiletP(t, slide, 0.0)
        PO.add(P, 'cl', (0, 0, 2 * sob))
        PO.add(P, 'head', (4 * sob, 0, 0))
        PO.hold_books(P, Nn, 1.0 - 0.35 * slide)
        P['grip_L'] = P['grip_R'] = 0.85
        P['expr'] = EX(Nn, PO.eadd(PO.CRY, eyeSquintLeft=0.2 * sob, eyeSquintRight=0.2 * sob), f)
        Nn.pose(f, P)
        key_tears(f, 0.8, 0.8, t, 0.3)
        eye = est_eye(Nn, P)
        cam = WC + Vector((-0.1, -0.55, 1.15 - 0.4 * slide)) + handheld(t, 0.004, 31)
        bake_cam(c.cam, f, cam, eye + Vector((0, 0, -0.08)))


@shot
def s34_tear():
    c = scene('s34_tear', 'toilet', [Nn], lens=85, fstop=1.8)
    for f, t, k in frames_of(c):
        wc_flicker(f, t + 3)
        P = toiletP(t, 1.0, 0.0)
        PO.add(P, 'head', (-14, 8, 0))
        P['expr'] = EX(Nn, PO.eadd(PO.CRY, jawOpen=-0.05), f)
        Nn.pose(f, P)
        key_tears(f, 1.0, 0.7, t, 0.22, 1.2)
        eye = est_eye(Nn, P)
        cam = eye + Vector((0.12, -0.42 + 0.06 * k, -0.03)) + handheld(t, 0.0012, 32)
        bake_cam(c.cam, f, cam, eye + Vector((0.01, 0, -0.035)))


# ====================================================================== CORRIDOR (the worst day)
CPR = new_coll('PROPS_corr', L)
SET_COLLS['corridor'] = SET_COLLS['corridor'] + [CPR]
CBOOKS = [SK.book(f'co_book{i}', CPR, SM[m]) for i, m in enumerate(('book_b', 'book_y', 'book_r'))]
CPAP = [SK.plane(f'co_paper{i}', CPR, SM['paper'], (0, 0, 0), 0.21, 0.297) for i in range(5)]
for ob in CBOOKS + CPAP:
    park_add('corridor', ob, 'location', (CO.x, 0, -50))
    park_add('corridor', ob, 'rotation_euler', (0, 0, 0))

FALL_AT = CO + Vector((2.0, 0.85, CFZ))
FALLEN = FALL_AT + Vector((0.45, 0, 0))
N_SPEED, N_STRIDE = 0.9, 0.5
PUSH_T = 1.35


def corr_walk(t, t_end=PUSH_T):
    d_end = PO.walk_dist(Nn, t_end, N_SPEED, N_STRIDE)
    start = FALL_AT - Vector((d_end, 0, 0))
    P, pos = walkP(Nn, start, 90, t, N_SPEED, N_STRIDE, arms=0.0)
    PO.hold_books(P, Nn)
    PO.add(P, 'head', (10, 0, 0))
    return P, pos


def books_held(f, P, pp=None):
    pp = pp or Nn
    c_ = (hand_w(pp, P, 'L') + hand_w(pp, P, 'R')) / 2
    fwd = RZ(P['face']) @ Vector((0, -1, 0))
    for i, b in enumerate(CBOOKS):
        bake_loc(b, f, c_ + fwd * (0.05 + 0.025 * i) + Vector((0, 0, 0.06)))
        bake_rot(b, f, (math.radians(90), 0, math.radians(P['face'])))


CB_REST = [(FALLEN + Vector((1.05, -0.15, 0.012)), (0, 0, 0.4)), (FALLEN + Vector((1.55, 0.35, 0.012)), (0, 0, 1.3)),
           (FALLEN + Vector((1.25, -0.45, 0.012)), (0, 0, -0.5))]
CP_REST = [(FALLEN + Vector((0.8, 0.35, 0.004)), (0, 0, 0.2)), (FALLEN + Vector((1.9, -0.2, 0.004)), (0, 0, -0.8)),
           (FALLEN + Vector((0.6, -0.5, 0.004)), (0, 0, 1.1)), (FALLEN + Vector((2.3, 0.5, 0.004)), (0, 0, 0.5)),
           (FALLEN + Vector((1.4, 0.75, 0.004)), (0, 0, -0.3))]
FALL_SLOW = 0.35


def corr_items(f, tr):
    """books + papers fly out of her arms at tr=0 (real seconds after the push)"""
    src = FALL_AT + Vector((0.25, 0, 1.0))
    for i, (b, (rest, rot)) in enumerate(zip(CBOOKS, CB_REST)):
        land = 0.55 + 0.07 * i
        u = clamp(tr / land)
        pos = src.lerp(rest, u) + Vector((0, 0, 0.35 * 4 * u * (1 - u)))
        if tr > land:
            s = clamp((tr - land) / 0.5)
            pos = rest + (rest - src).normalized() * 0.12 * ease_out(s) * Vector((1, 1, 0))
        spin = (1 - u) * (4 + i)
        bake_loc(b, f, pos)
        bake_rot(b, f, (rot[0] + spin, rot[1] + spin * 0.6, rot[2] + spin * 0.3))
    for i, (p, (rest, rot)) in enumerate(zip(CPAP, CP_REST)):
        land = 1.4 + 0.25 * i
        u = clamp(tr / land)
        pos = src.lerp(rest, u) + Vector((0, 0, 0.6 * math.sin(math.pi * min(1, u * 1.2)))) + Vector(
            (0.08 * math.sin(tr * 6 + i), 0.08 * math.cos(tr * 5 + i), 0)) * (1 - u)
        bake_loc(p, f, pos)
        bake_rot(p, f, (math.sin(tr * 5 + i) * (1 - u) * 1.2, math.cos(tr * 4 + i) * (1 - u), rot[2] + tr * (1 - u)))


def corr_items_rest(f):
    for b, (rest, rot) in zip(CBOOKS, CB_REST):
        bake_loc(b, f, rest + (rest - (FALL_AT + Vector((0.25, 0, 1.0)))).normalized() * 0.12 * Vector((1, 1, 0)))
        bake_rot(b, f, rot)
    for p, (rest, rot) in zip(CPAP, CP_REST):
        bake_loc(p, f, rest)
        bake_rot(p, f, rot)


def bystanders(f, t, look_at, tags=('E', 'F', 'O'), w=0.8):
    spots = dict(E=CO + Vector((3.6, -0.78, CFZ)), F=CO + Vector((4.3, -0.65, CFZ)), O=CO + Vector((0.9, -0.8, CFZ)))
    for tag in tags:
        pp = BYTAG[tag]
        P = place(PO.stand(pp, 0.4, t + len(tag)), spots[tag], face_to(spots[tag], look_at))
        aim(P, pp, look_at + Vector((0, 0, 1.3)), w)
        P['expr'] = EX(pp, PO.SMIRK if tag != 'F' else PO.NEUTRAL, f)
        pp.pose(f, P)


@shot
def s35_corr():
    c = scene('s35_corr', 'corridor', [Nn, Ee, Ff, Oo], lens=50, fstop=2.4)
    for f, t, k in frames_of(c):
        P, pos = corr_walk(t - 1.9)
        P['expr'] = EX(Nn, PO.look(PO.UNEASY, 0, -0.4), f)
        Nn.pose(f, P)
        books_held(f, P)
        bystanders(f, t, pos)
        eye = est_eye(Nn, P)
        cam = pos + Vector((2.2, -0.25, 1.42)) + handheld(t, 0.004, 33)
        bake_cam(c.cam, f, cam, eye + Vector((0, 0, -0.12)), focus=(eye - cam).length)


@shot
def s36_bump():
    c = scene('s36_bump', 'corridor', [Nn, Bb, Ee, Ff], lens=40, fstop=2.8)
    b_start = None
    for f, t, k in frames_of(c):
        tt = t - c.D + PUSH_T                       # this shot ends right at the push
        P, pos = corr_walk(tt)
        jolt = kk(tt, PUSH_T - 0.05, PUSH_T + 0.1)
        PO.add(P, 'spine', (18 * jolt, 0, 0))
        PO.add(P, 'head', (-10 * jolt, 0, 0))
        P['expr'] = EX(Nn, PO.eblend(PO.look(PO.UNEASY, 0, -0.4), PO.SHOCK, jolt), f)
        Nn.pose(f, P)
        books_held(f, P)
        # B overtakes from behind and shoves
        bpos = pos - Vector((0.62 + 0.9 * (1 - kk(tt, -0.6, PUSH_T - 0.1)), 0.05, 0))
        Pb, _ = walkP(Bb, bpos, 90, tt + 3, 1.3, 0.6)
        place(Pb, bpos, 90)
        PO.push(Pb, Bb, kk(tt, PUSH_T - 0.35, PUSH_T))
        PO.add(Pb, 'spine', (10 * kk(tt, PUSH_T - 0.3, PUSH_T), 0, 0))
        Pb['expr'] = EX(Bb, PO.SNEER, f)
        Bb.pose(f, Pb)
        bystanders(f, t, pos, ('E', 'F'))
        cam = pos + Vector((1.7, -1.45, 1.35)) + handheld(t, 0.005, 34)
        bake_cam(c.cam, f, cam, pos + Vector((-0.3, 0, 1.15)), focus=(pos - cam).length)


def fallP(tr):
    """real time after the push -> N pose (stumble -> hands and knees)"""
    u = ease_in(clamp(tr / 0.55), 2)
    Pa = PO.stand(Nn)
    PO.add(Pa, 'spine', (25, 0, 0))
    Pa = PO.reach(Pa, Nn, 'L', 0.6, -0.1)
    Pa = PO.reach(Pa, Nn, 'R', 0.6, -0.1)
    Pb = PO.all_fours(Nn)
    P = PO.lerpd(Pa, Pb, u)
    place(P, FALL_AT + Vector((0.45 * ease_out(clamp(tr / 0.55), 2), 0, 0)), 90)
    return P


@shot
def s37_fall():
    c = scene('s37_fall', 'corridor', [Nn, Bb], lens=35, fstop=2.8)
    for f, t, k in frames_of(c):
        tr = t * FALL_SLOW
        P = fallP(tr)
        P['expr'] = EX(Nn, PO.eblend(PO.SHOCK, PO.HURT, kk(tr, 0.4, 0.8)), f)
        Nn.pose(f, P)
        corr_items(f, tr)
        Pb = place(PO.push(PO.stand(Bb), Bb, 1 - kk(tr, 0.1, 0.6)), FALL_AT - Vector((0.62, 0.05, 0)), 90)
        Pb['expr'] = EX(Bb, PO.LAUGH(0.7, math.sin(tr * 14)), f)
        Bb.pose(f, Pb)
        cam = FALL_AT + Vector((0.6 + 0.4 * k, -1.35, 0.55 - 0.1 * k))
        bake_cam(c.cam, f, cam, FALL_AT + Vector((0.6, 0.0, 0.55 - 0.15 * k)), roll=math.radians(-5))


@shot
def s38_books():
    c = scene('s38_books', 'corridor', [Nn], lens=35, fstop=2.2)
    for f, t, k in frames_of(c):
        tr = 2.37 * FALL_SLOW + t * 0.5
        P = fallP(tr)
        Nn.pose(f, P)
        P['expr'] = EX(Nn, PO.HURT, f)
        corr_items(f, tr)
        cam = FALLEN + Vector((2.3, 0.6, 0.12)) + handheld(t, 0.002, 35)
        bake_cam(c.cam, f, cam, FALLEN + Vector((1.1, -0.1, 0.05)))


@shot
def s39_floor():
    c = scene('s39_floor', 'corridor', [Nn], lens=60, fstop=2.0)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        P = place(PO.all_fours(Nn), FALLEN, 90)
        lift = kk(t, 0.6, 1.8)
        PO.add(P, 'neck', (25 - 30 * lift, 0, 0))
        PO.add(P, 'head', (20 - 25 * lift, 0, 0))
        P['expr'] = EX(Nn, PO.eblend(PO.HURT, PO.CRY, lift * 0.7), f)
        Nn.pose(f, P)
        key_dirt(f, 0.6)
        key_tears(f, 0.6 * lift, 0.4 * lift, t)
        eye = est_eye(Nn, P)
        cam = eye + Vector((0.62, -0.12, -0.10)) + handheld(t, 0.002, 36)
        bake_cam(c.cam, f, cam, eye + Vector((0, 0, -0.03)))


RINGC = dict(T=-40, R=-80, B=40, K=80, O=130, E=-130, F=170)


def ringc_pos(tag, r=1.35):
    a = math.radians(RINGC[tag])
    return FALLEN + Vector((math.cos(a) * r, math.sin(a) * r * 0.75 + 0.1, 0))


def corr_crowd(f, t, tags, look, slow=1.0, phones=('E', 'O'), points=('B', 'R')):
    out = {}
    for tag in tags:
        pp = BYTAG[tag]
        at = ringc_pos(tag)
        P = PO.laugh(pp, t * slow, 0.9, (RINGC[tag] % 11) * 0.7)
        place(P, at, face_to(at, FALLEN))
        aim(P, pp, look, 0.7)
        if tag in phones:
            PO.phone_up(P, pp, 'R')
        if tag in points:
            PO.point_at(P, pp, 'R', to_local(pp, P, look))
        pp.pose(f, P)
        out[tag] = P
    return out


@shot
def s40_crowd():
    c = scene('s40_crowd', 'corridor', [Tt, Rr, Bb, Kk, Oo, Ee, Ff], lens=24, fstop=4.0)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        look = FALLEN + Vector((0, 0, 0.6))
        corr_crowd(f, t, ('T', 'R', 'B', 'K', 'O', 'E', 'F'), look)
        cam = FALLEN + Vector((0.2, 0, 0.5))
        a = math.radians(-60 + 50 * k)
        bake_cam(c.cam, f, cam, cam + Vector((math.cos(a), math.sin(a), 0.75)), roll=math.radians(12))


def kneelP(t, rise_t=(0.0, 1.0)):
    Pa = PO.all_fours(Nn)
    Pb = PO.kneel_up(Nn, 0)
    P = PO.lerpd(Pa, Pb, kk(t, *rise_t))
    return place(P, FALLEN, 90)


@shot
def s41_scream():
    c = scene('s41_scream', 'corridor', [Nn, Tt, Rr, Bb, Kk, Ee], lens=50, fstop=2.0)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        P = kneelP(t, (0.0, 1.1))
        sc_ = kk(t, 1.1, 1.9)
        PO.add(P, 'head', (-14 * sc_, 0, 0))
        PO.add(P, 'neck', (-8 * sc_, 0, 0))
        PO.add(P, 'spine', (-4 * sc_ + 2 * math.sin(t * 5) * sc_, 0, 0))
        PO.add(P, 'cl', (0, 0, 6 * sc_))
        for s, sg in (('L', 1), ('R', -1)):
            P[f'hand_{s}'] = V((0.12 * sg, -0.22, 0.42 + 0.1 * sc_))
            P[f'grip_{s}'] = 0.9 * sc_
        e = PO.eblend(PO.CRY, PO.SCREAM, sc_)
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        key_dirt(f, 0.6)
        key_tears(f, 1.0, 1.0, t, 0.25, 1.2)
        corr_crowd(f, t, ('T', 'R', 'B', 'K', 'E'), FALLEN + Vector((0, 0, 0.9)), slow=0.4)
        eye = est_eye(Nn, P)
        a = math.radians(-20 + 50 * k)
        cam = eye + Vector((math.cos(a) * 0.95, math.sin(a) * 0.95, -0.05))
        bake_cam(c.cam, f, cam, eye + Vector((0, 0, -0.05)))


@shot
def s42_faces():
    c = scene('s42_faces', 'corridor', [Tt, Bb, Rr, Kk], lens=35, fstop=1.8)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        look = FALLEN + Vector((0, 0, 0.9))
        Ps = corr_crowd(f, t, ('T', 'B', 'R', 'K'), look, slow=0.5, phones=(), points=('B',))
        te, be = est_eye(Tt, Ps['T']), est_eye(Bb, Ps['B'])
        cam = look + Vector((-0.65, 0.05, 0.05))
        r = kk(t, 0.7, 1.3)
        tgt = te.lerp(be, 0.4)
        bake_cam(c.cam, f, cam, tgt, focus=(te - cam).length * (1 - r) + (be - cam).length * r)


D_BACK = FALLEN + Vector((2.9, 0.95, 0))


def d_guilt(f, t, look_away=0.0):
    P = place(PO.stand(Dd), D_BACK, face_to(D_BACK, FALLEN))
    PO.hold_books(P, Dd, 0.7)
    aim(P, Dd, FALLEN + Vector((0, 0, 0.8)), 1.0 - look_away)
    PO.add(P, 'head', (8 * look_away, 35 * look_away, 0))
    P['expr'] = EX(Dd, PO.eblend(PO.UNEASY, PO.GUILT, 0.5 + 0.5 * look_away), f)
    Dd.pose(f, P)
    return P


@shot
def s43_friend():
    c = scene('s43_friend', 'corridor', [Dd, Kk, Tt], lens=85, fstop=1.8)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        look = FALLEN + Vector((0, 0, 0.9))
        Ps = corr_crowd(f, t, ('K', 'T'), look, slow=0.5, phones=(), points=())
        Pd = d_guilt(f, t)
        de = est_eye(Dd, Pd)
        cam = FALLEN + Vector((0.1, -0.62, 0.92))
        r = kk(t, 0.6, 1.4)
        near = est_eye(Kk, Ps['K'])
        bake_cam(c.cam, f, cam, near.lerp(de, 0.5 + 0.5 * r), focus=(near - cam).length * (1 - r) + (de - cam).length * r)


@shot
def s44_guilt():
    c = scene('s44_guilt', 'corridor', [Dd], lens=85, fstop=1.8)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        Pd = d_guilt(f, t, kk(t, 1.0, 1.8))
        de = est_eye(Dd, Pd)
        d = (FALLEN + Vector((0, 0, 0.9)) - de)
        d.z = 0
        d.normalize()
        cam = de + d * (0.95 - 0.06 * k) + Vector((0, 0, -0.03)) + handheld(t, 0.0015, 37)
        bake_cam(c.cam, f, cam, de)


@shot
def s45_eyes():
    c = scene('s45_eyes', 'corridor', [Nn], lens=85, fstop=1.8)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        P = place(PO.kneel_up(Nn, 4), FALLEN, 90)
        de = D_BACK + Vector((0, 0, 1.45))
        aim(P, Nn, de, 1.0 - 0.6 * kk(t, 1.2, 1.9))
        PO.add(P, 'head', (14 * kk(t, 1.2, 1.9), 0, 0))
        e = PO.eadd(PO.HURT, browInnerUp=0.25, mouthFrownLeft=0.1, mouthFrownRight=0.1)
        P['expr'] = EX(Nn, PO.look(e, 0, -0.5 * kk(t, 1.2, 1.9)), f)
        Nn.pose(f, P)
        key_dirt(f, 0.6)
        key_tears(f, 0.8, 0.8, t, 0.2)
        eye = est_eye(Nn, P)
        d = (de - eye)
        d.z = 0
        d.normalize()
        cam = eye + d * 0.6 + Vector((0, 0, 0.03)) + handheld(t, 0.0012, 38)
        bake_cam(c.cam, f, cam, eye)


@shot
def s46_leave():
    c = scene('s46_leave', 'corridor', [Nn, Tt, Rr, Bb, Kk, Oo, Ee, Ff, Dd], lens=35, fstop=4.0)
    exits = dict(T=-25, R=-70, B=25, K=70, O=120, E=-120, F=160)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        P = place(PO.sit_fallen(Nn), FALLEN, 90)
        PO.add(P, 'head', (22, 0, 0))
        P['expr'] = EX(Nn, PO.look(PO.EMPTY, 0, -0.6), f)
        Nn.pose(f, P)
        key_dirt(f, 0.6)
        for i, tag in enumerate(exits):
            pp = BYTAG[tag]
            st = ringc_pos(tag)
            a = math.radians(exits[tag])
            fc = face_to(st, st + Vector((math.cos(a), math.sin(a) * 0.3, 0)))
            Pw, pos = walkP(pp, st, fc, t, 1.0, 0.55, t0=0.15 * i)
            if t < 0.15 * i:
                Pw = place(PO.laugh(pp, t, 0.5), st, face_to(st, FALLEN))
            Pw['expr'] = EX(pp, PO.SMIRK, f)
            pp.pose(f, Pw)
        Pd = place(PO.stand(Dd), D_BACK, face_to(D_BACK, FALLEN))
        if t > 1.9:
            Pd, _ = walkP(Dd, D_BACK, 90, t, 0.8, 0.5, t0=1.9)
        PO.hold_books(Pd, Dd, 0.6)
        Pd['expr'] = EX(Dd, PO.GUILT, f)
        Dd.pose(f, Pd)
        cam = FALLEN + Vector((4.3, -1.6, 1.15))
        bake_cam(c.cam, f, cam, FALLEN + Vector((0.3, 0.1, 0.55)), focus=(FALLEN - cam).length)


@shot
def s47_high():
    c = scene('s47_high', 'corridor', [Nn], lens=35, fstop=5.6)
    for f, t, k in frames_of(c):
        corr_items_rest(f)
        P = place(PO.sit_fallen(Nn), FALLEN, 90)
        PO.add(P, 'head', (28, 0, 0))
        PO.add(P, 'spine', (10, 0, 0))
        P['expr'] = EX(Nn, PO.EMPTY, f)
        Nn.pose(f, P)
        key_dirt(f, 0.6)
        u = ease_io(k, 2)
        cam = FALLEN + Vector((1.2 + 0.6 * u, -3.6 - 0.5 * u, 1.9 + 0.9 * u))
        bake_cam(c.cam, f, cam, FALLEN + Vector((0.5, 0.0, 0.3)))
