# exec'd inside 01_build.py -- Acts 5-7 (s48..s70): the dark room, the door, walking into the light, loop.
# ====================================================================== BEDROOM
BR = S_bed.O
N_FLOOR = BR + Vector((0.62, 0.0, 0.0))
N_FACE = -90
BPR = new_coll('PROPS_bed', L)
SET_COLLS['bedroom'] = SET_COLLS['bedroom'] + [BPR]
PH_BR, SCR_BR = make_phone('br_phone', BPR, [SCR_LOCK_IBU] + SCR_MUM + [SCR_F1, SCR_F2, SCR_OFF])
I_IBU, I_MUM0, I_F1, I_F2, I_OFF = 0, 1, 13, 14, 15
PHONE_FLOOR = BR + Vector((0.52, -0.44, 0.0045))
GAP_STRIP = SK.box('br_gapstrip', BPR, SK.glow_mat('M_gapglow', '#ffc27a', 30.0), BR + Vector((-1.0, 1.86, 0.007)), (0.86, 0.06, 0.012))
FACE_FILL = new_light('br_face_fill', BPR, 'AREA', 0.0, (1.0, 0.82, 0.62, 1), loc=BR + Vector((-0.6, 0.6, 1.6)), size=0.8,
                      target=BR + Vector((-1.0, 2.2, 1.45)))


def volume_box(name, coll, center, size, density, color=(1, 1, 1, 1), aniso=0.5):
    m = new_mat('M_' + name)
    t = NT(m)
    v = t.n('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value = density
    v.inputs['Color'].default_value = color
    v.inputs['Anisotropy'].default_value = aniso
    t.l(v.outputs[0], t.out.inputs['Volume'])
    return SK.box(name, coll, m, center, size)


VOL_BED = volume_box('br_volume', BPR, BR + Vector((-0.3, 1.0, 1.4)), (4.2, 5.6, 2.9), 0.012, aniso=0.55)
VOL_GOLD = volume_box('co_volume', S_corr.l_gold, CO + Vector((4, -0.5, 1.7)), (60, 9, 3.6), 0.006,
                      color=(1.0, 0.93, 0.82, 1), aniso=0.65)
DOORL, HALLL, GAPL, PHL, MOONL = S_bed.door_light, S_bed.hall_light, S_bed.gap_light, S_bed.phone_light, S_bed.moon
park_add('bedroom', S_bed.door, 'rotation_euler', (0, 0, 0))
park_add('bedroom', GAP_STRIP, 'scale', (0.86, 0.06, 0.0))
for li, v in ((DOORL, 0.0), (HALLL, 220.0), (GAPL, 0.0), (PHL, 0.0), (MOONL, 180.0), (FACE_FILL, 0.0)):
    park_add('bedroom', li.data, 'energy', v)
park_add('bedroom', PH_BR, 'location', tuple(PHONE_FLOOR))
park_add('bedroom', PH_BR, 'rotation_euler', (0, 0, math.radians(200)))
for i, p in enumerate(SCR_BR):
    park_add('bedroom', p, 'hide_render', 0 if i == I_OFF else 1)


def vol_scene(c, tile='4'):
    e = c.sc.eevee
    e.taa_render_samples = 40
    try:
        e.volumetric_tile_size = tile
        e.volumetric_samples = 48
        e.use_volumetric_shadows = True
        e.volumetric_end = 40.0
    except Exception as ex:
        print('vol settings', ex)


def floorP(curl=0.8, head_side=0.0):
    P = PO.sit_floor_hug(Nn, curl)
    PO.add(P, 'head', (0, 0, 0))
    PO.add(P, 'head', (0, 18 * head_side, 14 * head_side))
    return place(P, N_FLOOR, N_FACE)


def phone_floor(f, idx, buzz=0.0, t=0.0):
    j = Vector((math.sin(t * 90), math.cos(t * 77), 0)) * 0.004 * buzz
    phone_pose(PH_BR, f, PHONE_FLOOR + j, (0, 0, 1), up_hint=(1, 0.3, 0), roll=0.0)
    key_screen(SCR_BR, f, idx)
    bake_loc(PHL, f, PHONE_FLOOR + Vector((0, 0, 0.08)))


@shot
def s48_room():
    c = scene('s48_room', 'bedroom', [Nn], lens=28, fstop=2.8, exposure=0.2)
    vol_scene(c)
    for f, t, k in frames_of(c):
        P = floorP(0.85, 0.6)
        P['expr'] = EX(Nn, PO.EMPTY, f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        phone_floor(f, I_OFF)
        u = ease_io(k, 2)
        cam = BR + Vector((-1.35 + 0.35 * u, -1.45 + 0.3 * u, 1.55 - 0.2 * u))
        bake_cam(c.cam, f, cam, N_FLOOR + Vector((-0.1, 0, 0.45)))


@shot
def s49_sleeve():
    c = scene('s49_sleeve', 'bedroom', [Nn], lens=50, fstop=2.0, exposure=0.3)
    vol_scene(c)
    for f, t, k in frames_of(c):
        P = floorP(0.85, 0.6)
        for s in 'LR':
            P[f'hand_{s}'] = Vector(P[f'hand_{s}']) + Vector((0, 0, 0.004 * math.sin(t * 23 + (1 if s == 'L' else 0))))
            P[f'grip_{s}'] = 0.6 + 0.08 * math.sin(t * 19)
        P['expr'] = EX(Nn, PO.EMPTY, f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        phone_floor(f, I_OFF)
        hl = hand_w(Nn, P, 'L')
        cam = hl + Vector((-0.38, -0.32, 0.12)) + handheld(t, 0.0015, 40)
        bake_cam(c.cam, f, cam, hl + Vector((0.02, 0.05, 0.03)))


@shot
def s50_dark():
    c = scene('s50_dark', 'bedroom', [Nn], lens=85, fstop=1.8, exposure=0.9)
    vol_scene(c)
    for f, t, k in frames_of(c):
        P = floorP(0.35)
        PO.add(P, 'head', (-8, 0, 0))
        e = PO.eadd(PO.EMPTY, eyeBlinkLeft=0.75 * kk(t, 2.4, 2.9) * (1 - kk(t, 3.3, 3.8)),
                    eyeBlinkRight=0.75 * kk(t, 2.4, 2.9) * (1 - kk(t, 3.3, 3.8)))
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        key_tears(f, 0.4 * kk(t, 3.4, 4.4), 0, t, 0.18)
        phone_floor(f, I_OFF)
        eye = est_eye(Nn, P)
        u = ease_io(k, 2)
        cam = eye + Vector((-0.95 + 0.35 * u, 0.12, -0.06)) + handheld(t, 0.001, 41)
        bake_cam(c.cam, f, cam, eye)


@shot
def s51_ibu():
    c = scene('s51_ibu', 'bedroom', [Nn], lens=40, fstop=1.8, exposure=0.4)
    vol_scene(c)
    for f, t, k in frames_of(c):
        on = t > 0.6
        P = floorP(0.4)
        w = kk(t, 1.2, 2.0)
        aim(P, Nn, PHONE_FLOOR, w)
        P['expr'] = EX(Nn, PO.look(PO.eblend(PO.EMPTY, PO.UNEASY, w), 0.2 * w, -0.4 * w), f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        phone_floor(f, I_IBU if on else I_OFF, 1.0 if 0.6 < t < 0.9 else 0.0, t)
        BK.put(PHL.data, 'energy', f, 1.2 * kk(t, 0.6, 0.7))
        eye = est_eye(Nn, P)
        cam = PHONE_FLOOR + Vector((-0.5, -0.38, 0.13))
        r = kk(t, 2.2, 3.0)
        foc = (PHONE_FLOOR - cam).length * (1 - r) + (eye - cam).length * r
        bake_cam(c.cam, f, cam, PHONE_FLOOR.lerp(eye, 0.3 * r), focus=foc)


def holding_phone_P(t):
    P = floorP(0.15)
    for s, sg in (('L', 1), ('R', -1)):
        P[f'hand_{s}'] = V((0.045 * sg, -0.36, 0.55))
        P[f'grip_{s}'] = 0.55
        P[f'apole_{s}'] = V((0.6 * sg, 0.3, 0.2))
    return P


def phone_held(f, P, idx):
    eye = est_eye(Nn, P)
    hands = (hand_w(Nn, P, 'L') + hand_w(Nn, P, 'R')) / 2
    pos = hands + Vector((0, 0, 0.045))
    phone_pose(PH_BR, f, pos, eye - pos, up_hint=Vector((0, 0, 1)) + (pos - eye).normalized() * 0.5)
    key_screen(SCR_BR, f, idx)
    bake_loc(PHL, f, pos + (eye - pos).normalized() * 0.06)
    return pos, eye


@shot
def s52_type():
    c = scene('s52_type', 'bedroom', [Nn], lens=45, fstop=2.0, exposure=0.4)
    vol_scene(c)
    for f, t, k in frames_of(c):
        P = holding_phone_P(t)
        pos0, eye0 = est_point(Nn, P, V((0, -0.36, 0.6))), est_eye(Nn, P)
        aim(P, Nn, pos0)
        P['expr'] = EX(Nn, PO.look(PO.HURT, 0, -0.5), f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        idx = I_MUM0 + min(11, max(0, int((t - 0.3) / 0.3)))
        pos, eye = phone_held(f, P, idx)
        BK.put(PHL.data, 'energy', f, 1.0)
        side = RZ(N_FACE) @ Vector((-1, 0, 0))
        cam = eye + side * 0.2 + Vector((0, 0, 0.16)) + (eye - pos).normalized() * 0.1 + handheld(t, 0.001, 42)
        bake_cam(c.cam, f, cam, pos, focus=(pos - cam).length)


@shot
def s53_face():
    c = scene('s53_face', 'bedroom', [Nn], lens=85, fstop=1.8, exposure=0.5)
    vol_scene(c)
    for f, t, k in frames_of(c):
        P = holding_phone_P(t)
        aim(P, Nn, est_point(Nn, P, V((0, -0.36, 0.6))))
        tremble = 0.5 + 0.5 * math.sin(t * 17)
        e = PO.eadd(PO.eblend(PO.HURT, PO.CRY, 0.6), mouthPressLeft=0.2 * tremble, mouthPressRight=0.2 * tremble)
        P['expr'] = EX(Nn, PO.look(e, 0, -0.5), f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        pos, eye = phone_held(f, P, I_MUM0 + 11)
        BK.put(PHL.data, 'energy', f, 1.2)
        key_tears(f, 0.9, 0.7, t, 0.22)
        front = RZ(N_FACE) @ Vector((0, -1, 0))
        side = RZ(N_FACE) @ Vector((-1, 0, 0))
        cam = eye + front * 0.5 + side * 0.42 + Vector((0, 0, -0.02)) + handheld(t, 0.001, 43)
        bake_cam(c.cam, f, cam, eye + Vector((0, 0, -0.02)))


@shot
def s54_down():
    c = scene('s54_down', 'bedroom', [Nn], lens=35, fstop=2.8, exposure=0.2)
    vol_scene(c)
    for f, t, k in frames_of(c):
        d = kk(t, 0.2, 1.0)
        curl = kk(t, 1.0, 2.4)
        Pa = holding_phone_P(t)
        Pb = floorP(1.0)
        Pmid = dict(Pa)
        Pmid['hand_L'] = to_local(Nn, Pa, PHONE_FLOOR + Vector((0.03, 0.0, 0.03)))
        P = PO.lerpd(Pa, Pmid, d) if t < 1.0 else PO.lerpd(Pmid, Pb, curl)
        P['expr'] = EX(Nn, PO.CRY, f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        if t < 1.0:
            hl = hand_w(Nn, P, 'L')
            phone_pose(PH_BR, f, hl + Vector((0, 0, 0.0)), (0, 0, 1), up_hint=(1, 0.3, 0))
            key_screen(SCR_BR, f, I_MUM0 + 11 if t < 0.8 else I_OFF)
        else:
            phone_floor(f, I_OFF)
        BK.put(PHL.data, 'energy', f, 1.0 * (1 - kk(t, 0.7, 0.9)))
        bake_loc(PHL, f, PHONE_FLOOR + Vector((0, 0, 0.1)))
        cam = BR + Vector((-0.75, 1.25, 1.35)) + handheld(t, 0.002, 44)
        bake_cam(c.cam, f, cam, N_FLOOR + Vector((-0.15, -0.1, 0.42)))


@shot
def s55_buzz():
    c = scene('s55_buzz', 'bedroom', [Nn], lens=50, fstop=1.8, exposure=0.4)
    vol_scene(c)
    for f, t, k in frames_of(c):
        P = floorP(1.0 - 0.35 * kk(t, 1.8, 3.0))
        P['expr'] = EX(Nn, PO.CRY, f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        phone_floor(f, I_F1 if t > 0.5 else I_OFF, 1.0 if 0.5 < t < 0.85 else 0.0, t)
        BK.put(PHL.data, 'energy', f, 1.2 * kk(t, 0.5, 0.6))
        cam = PHONE_FLOOR + Vector((-0.36, -0.22, 0.12))
        bake_cam(c.cam, f, cam, PHONE_FLOOR + Vector((0.02, 0.03, 0.0)), focus=(PHONE_FLOOR - cam).length)


DOOR_GAP = BR + Vector((-1.0, 1.82, 0.02))


@shot
def s56_lift():
    c = scene('s56_lift', 'bedroom', [Nn], lens=60, fstop=1.8, exposure=0.4)
    vol_scene(c)
    for f, t, k in frames_of(c):
        P = floorP(0.65 - 0.5 * kk(t, 0.5, 1.3))
        look_phone = kk(t, 0.6, 1.2) * (1 - kk(t, 2.5, 3.2))
        look_door = kk(t, 2.5, 3.2)
        aim(P, Nn, PHONE_FLOOR, look_phone)
        aim(P, Nn, DOOR_GAP + Vector((0, 0, 0.9)), look_door)
        e = PO.eblend(PO.CRY, PO.eadd(PO.SHOCK, browInnerUp=0.3, eyeWideLeft=-0.3, eyeWideRight=-0.3), kk(t, 1.0, 1.8))
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        key_tears(f, 0.6, 0.5, t, 0.2)
        phone_floor(f, I_F2 if t > 0.4 else I_F1, 1.0 if 0.4 < t < 0.75 else 0.0, t)
        BK.put(PHL.data, 'energy', f, 1.2)
        BK.put(GAPL.data, 'energy', f, 60.0 * kk(t, 2.0, 2.6))
        BK.put(DOORL.data, 'energy', f, 6.0 * kk(t, 2.0, 2.6))
        eye = est_eye(Nn, P)
        cam = eye + Vector((-0.85, -0.45, -0.05))
        r = kk(t, 2.9, 3.8)
        tgt = eye.lerp(DOOR_GAP + Vector((0, 0, 0.22)), r)
        bake_scale(GAP_STRIP, f, (0.86, 0.06, 0.012 * kk(t, 2.0, 2.6)))
        foc = (eye - cam).length * (1 - r) + (DOOR_GAP - cam).length * r
        bake_cam(c.cam, f, cam, tgt, focus=foc)


# ---------------------------------------------------------------------- the door opens
N_DOOR = BR + Vector((-0.82, 1.22, 0))
D_HALL = BR + Vector((-1.0, 2.5, 0))
MOM_HALL = BR + Vector((-0.45, 2.75, 0))


def door_angle(t, t0=0.25, t1=1.5):
    return -math.radians(78) * ease_io(clamp((t - t0) / (t1 - t0)), 2)


def knob_world(a):
    return S_bed.door.location + Matrix.Rotation(a, 3, 'Z') @ Vector((0.8, -0.06, 1.0))


def light_up(f, k):
    BK.put(DOORL.data, 'energy', f, 6 + 110 * k)
    BK.put(HALLL.data, 'energy', f, 220 + 120 * k)
    BK.put(GAPL.data, 'energy', f, 60 * (1 - k))
    BK.put(MOONL.data, 'energy', f, 180 * (1 - 0.6 * k))


@shot
def s57_open():
    c = scene('s57_open', 'bedroom', [Nn, Dd], lens=32, fstop=2.8, exposure=0.0, bloom=0.6, threshold=0.9)
    vol_scene(c)
    for f, t, k in frames_of(c):
        a = door_angle(t)
        bake_rot(S_bed.door, f, (0, 0, a))
        P = place(PO.stand(Nn), N_DOOR + Vector((0, -0.25 * kk(t, 0.5, 1.4), 0)), 180)
        knob = knob_world(a)
        hold = 1 - kk(t, 0.9, 1.4)
        P['hand_R'] = to_local(Nn, P, knob).lerp(Nn.hang('R'), 1 - hold)
        P['apole_R'] = V((-0.6, 0.3, -0.2))
        P['expr'] = EX(Nn, PO.eadd(PO.SHOCK, eyeSquintLeft=0.3 * k, eyeSquintRight=0.3 * k), f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        light_up(f, kk(t, 0.3, 1.6))
        Pd = place(PO.stand(Dd), D_HALL, 0)
        Pd['expr'] = EX(Dd, PO.GUILT, f)
        Dd.pose(f, Pd)
        cam = N_DOOR + Vector((0.45, -1.35, 1.5)) + handheld(t, 0.003, 45)
        bake_cam(c.cam, f, cam, BR + Vector((-1.0, 2.2, 1.25)), focus=(N_DOOR - cam).length + 0.2)


def door_open_state(f):
    bake_rot(S_bed.door, f, (0, 0, door_angle(5)))
    light_up(f, 1.0)
    BK.put(FACE_FILL.data, 'energy', f, 30.0)


@shot
def s58_friend():
    c = scene('s58_friend', 'bedroom', [Nn, Dd], lens=50, fstop=2.0, exposure=0.0, bloom=0.5, threshold=0.9)
    vol_scene(c)
    for f, t, k in frames_of(c):
        door_open_state(f)
        P = place(PO.stand(Nn), N_DOOR + Vector((0, -0.25, 0)), 180)
        P['expr'] = EX(Nn, PO.eblend(PO.SHOCK, PO.CRY, kk(t, 1.5, 2.5)), f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        Pd = place(PO.stand(Dd), D_HALL, 0)
        aim(Pd, Dd, est_eye(Nn, P))
        maaf = kk(t, 0.9, 1.05) * (1 - kk(t, 1.35, 1.5))
        e = PO.eblend(PO.GUILT, PO.CRY, kk(t, 0.3, 1.2))
        e = PO.eadd(e, jawOpen=0.18 * maaf, mouthPucker=0.3 * maaf)
        Pd['expr'] = EX(Dd, PO.look(e, 0, 0.1), f)
        PO.reach(Pd, Dd, 'R', kk(t, 1.7, 2.6), -0.2)
        Dd.pose(f, Pd)
        neye, deye = est_eye(Nn, P), est_eye(Dd, Pd)
        side = Vector((1, 0, 0))
        cam = neye + side * 0.26 + Vector((0, -0.42, 0.03)) + handheld(t, 0.002, 46)
        bake_cam(c.cam, f, cam, deye + Vector((0, 0, -0.06)), focus=(deye - cam).length)


HUG_N = BR + Vector((-1.0, 1.60, 0))
HUG_D = BR + Vector((-1.0, 1.97, 0))


def hugP(pp, at, face, k, t, ph=0.0):
    P = place(PO.stand(pp), at, face)
    PO.hug(P, pp, k, lowR=(pp is Dd))
    PO.add(P, 'head', (8 * k, 28 * k * (1 if pp is Nn else -1), 6 * k))
    sob = 0.5 + 0.5 * math.sin(t * 6 + ph)
    PO.add(P, 'cl', (0, 0, 3 * sob * k))
    PO.add(P, 'spine', (6 * k, 0, 0))
    return P


@shot
def s59_hug():
    c = scene('s59_hug', 'bedroom', [Nn, Dd], lens=50, fstop=2.2, exposure=0.0, bloom=0.5, threshold=0.9)
    vol_scene(c)
    for f, t, k in frames_of(c):
        door_open_state(f)
        hk = kk(t, 0.2, 1.0)
        n_at = (N_DOOR + Vector((0, -0.25, 0))).lerp(HUG_N, kk(t, 0.0, 0.7))
        P = hugP(Nn, n_at, 180, hk, t)
        P['expr'] = EX(Nn, PO.eadd(PO.CRY, eyeBlinkLeft=0.5 * hk, eyeBlinkRight=0.5 * hk), f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        key_tears(f, 1.0, 1.0, t, 0.25)
        Pd = hugP(Dd, D_HALL.lerp(HUG_D, kk(t, 0.0, 0.6)), 0, hk, t, 1.3)
        Pd['expr'] = EX(Dd, PO.eadd(PO.CRY, eyeBlinkLeft=0.6 * hk, eyeBlinkRight=0.6 * hk), f)
        Dd.pose(f, Pd)
        ctr = (HUG_N + HUG_D) / 2 + Vector((0, 0, 1.38))
        a = math.radians(24 + 18 * k)
        cam = ctr + Vector((math.sin(a) * 1.2, -math.cos(a) * 1.2, -0.02))
        bake_cam(c.cam, f, cam, ctr)


@shot
def s60_mom():
    c = scene('s60_mom', 'bedroom', [Nn, Dd, MOM], lens=45, fstop=2.4, exposure=0.0, bloom=0.5, threshold=0.9)
    vol_scene(c)
    for f, t, k in frames_of(c):
        door_open_state(f)
        P = hugP(Nn, HUG_N, 180, 1.0, t + 3)
        P['expr'] = EX(Nn, PO.eblend(PO.CRY, PO.TEARY_SMILE, kk(t, 1.8, 2.8)), f)
        Nn.pose(f, P)
        key_dirt(f, 1.0)
        key_tears(f, 0.9, 0.9, t + 3, 0.25)
        Pd = hugP(Dd, HUG_D, 0, 1.0, t + 3, 1.3)
        Pd['expr'] = EX(Dd, PO.CRY, f)
        Dd.pose(f, Pd)
        m_at = (MOM_HALL + Vector((0.6, 0.4, 0))).lerp(BR + Vector((-0.62, 2.12, 0)), kk(t, 0.0, 1.0))
        Pm = place(PO.stand(MOM), m_at, face_to(m_at, HUG_N))
        neye = est_eye(Nn, P)
        Pm['hand_R'] = to_local(MOM, Pm, neye + Vector((0.0, 0.03, 0.12))).lerp(MOM.hang('R'), 1 - kk(t, 0.9, 1.6))
        Pm['apole_R'] = V((-0.6, 0.3, -0.3))
        Pm['grip_R'] = 0.3
        aim(Pm, MOM, neye)
        Pm['expr'] = EX(MOM, PO.eblend(PO.CRY, PO.TEARY_SMILE, 0.6), f)
        MOM.pose(f, Pm)
        cam = BR + Vector((-0.25, 0.45, 1.5)) + handheld(t, 0.002, 47)
        bake_cam(c.cam, f, cam, BR + Vector((-0.85, 1.95, 1.42)), focus=(HUG_N + Vector((0, 0, 1.4)) - cam).length)


# ====================================================================== THE LIGHT (gold corridor)
LX0 = 4.0
LY = 0.85


def light_scene(name, chars, **kw):
    c = scene(name, 'light', chars, **kw)
    vol_scene(c, '8')
    return c


@shot
def s61_bright():
    c = light_scene('s61_bright', [Nn], lens=35, fstop=4.0, bloom=0.6, threshold=0.9)
    for f, t, k in frames_of(c):
        P, pos = walkP(Nn, CO + Vector((LX0, LY, CFZ)), 90, t, 0.75, 0.5, arms=0.6)
        P['expr'] = EX(Nn, PO.NEUTRAL, f)
        Nn.pose(f, P)
        cam = pos + Vector((-2.4, -0.2, 1.5)) + handheld(t, 0.004, 50)
        bake_cam(c.cam, f, cam, pos + Vector((4.0, 0.1, 1.1)), focus=(pos - cam).length)


@shot
def s62_side():
    c = light_scene('s62_side', [Nn], lens=60, fstop=2.0, bloom=0.6, threshold=0.9)
    for f, t, k in frames_of(c):
        P, pos = walkP(Nn, CO + Vector((LX0 + 2.6, LY, CFZ)), 90, t, 0.75, 0.5, arms=0.6)
        P['expr'] = EX(Nn, PO.eblend(PO.NEUTRAL, PO.SMILE_SOFT, kk(t, 1.0, 2.8) * 0.7), f)
        Nn.pose(f, P)
        eye = est_eye(Nn, P)
        cam = Vector((eye.x + 0.25, CO.y - 0.75, eye.z - 0.05)) + handheld(t, 0.003, 51)
        bake_cam(c.cam, f, cam, eye + Vector((0.05, 0, -0.05)))


N_TURN = CO + Vector((LX0 + 5.4, LY, CFZ))


def turnP(t, t_stop=0.7, t_turn=(0.8, 2.0)):
    if t < t_stop:
        P, pos = walkP(Nn, N_TURN - Vector((PO.walk_dist(Nn, t_stop, 0.75, 0.5), 0, 0)), 90, t, 0.75, 0.5, arms=0.6)
        return P
    P = PO.stand(Nn)
    face = 90 + 180 * ease_io(clamp((t - t_turn[0]) / (t_turn[1] - t_turn[0])), 2)
    return place(P, N_TURN, face)


@shot
def s63_turn():
    c = light_scene('s63_turn', [Nn], lens=85, fstop=1.8, bloom=0.6, threshold=0.9)
    for f, t, k in frames_of(c):
        P = turnP(t)
        P['expr'] = EX(Nn, PO.look(PO.eadd(PO.NEUTRAL, browInnerUp=0.3 * kk(t, 1.0, 2.0)), 0, 0), f)
        Nn.pose(f, P)
        eye = est_eye(Nn, P)
        cam = Vector((N_TURN.x - 0.15, CO.y - 0.35, eye.z - 0.04)) + handheld(t, 0.0015, 52)
        bake_cam(c.cam, f, cam, eye)


FAM_START = N_TURN.x - 6.2


def family(f, t, t0=0.0, stop_at=None, reach_k=0.0):
    out = {}
    for pp, dy, sp in ((MOM, 0.45, 0.72), (DAD, -0.45, 0.72), (Dd, 0.0, 0.78)):
        start = Vector((FAM_START, LY + dy, CFZ + CO.z))
        P, pos = walkP(pp, start, 90, t + t0, sp, 0.5, arms=0.7)
        if stop_at is not None and pos.x > stop_at - (0.5 if pp is Dd else 1.0):
            P = place(PO.stand(pp), Vector((stop_at - (0.5 if pp is Dd else 1.0), LY + dy, CFZ)), 90)
        P['expr'] = EX(pp, PO.TEARY_SMILE if pp is Dd else PO.WARM, f)
        if pp is Dd and reach_k:
            PO.reach(P, pp, 'L', reach_k, -0.25)
        aim(P, pp, N_TURN + Vector((0, 0, 1.45)), 0.6)
        pp.pose(f, P)
        out[pp.tag] = (P, pos)
    return out


@shot
def s64_family():
    c = light_scene('s64_family', [MOM, DAD, Dd], lens=85, fstop=2.0, bloom=0.6, threshold=0.9)
    for f, t, k in frames_of(c):
        out = family(f, t, 0.0, reach_k=kk(t, 1.8, 2.8))
        cam = N_TURN + Vector((-0.1, 0.25, 1.42)) + handheld(t, 0.002, 53)
        de = est_eye(Dd, out['D'][0])
        bake_cam(c.cam, f, cam, de + Vector((0, 0, -0.2)), focus=(de - cam).length)


HANDS_MID = N_TURN + Vector((-0.32, 0.05, 0.95))


@shot
def s65_hands():
    c = light_scene('s65_hands', [Nn, Dd], lens=85, fstop=2.0, bloom=0.6, threshold=0.9)
    for f, t, k in frames_of(c):
        P = place(PO.stand(Nn), N_TURN, 270)
        rk = kk(t, 0.2, 1.1)
        P['hand_R'] = to_local(Nn, P, HANDS_MID + Vector((0.03, 0, 0))).lerp(Nn.hang('R'), 1 - rk)
        P['apole_R'] = V((-0.6, 0.3, -0.3))
        P['grip_R'] = 0.25 + 0.4 * kk(t, 1.1, 1.5)
        P['expr'] = EX(Nn, PO.TEARY_SMILE, f)
        Nn.pose(f, P)
        d_at = N_TURN - Vector((0.64, 0, 0))
        Pd = place(PO.stand(Dd), d_at, 90)
        Pd['hand_L'] = to_local(Dd, Pd, HANDS_MID - Vector((0.03, 0, 0))).lerp(Dd.hang('L'), 1 - kk(t, 0.0, 0.9))
        Pd['apole_L'] = V((0.6, 0.3, -0.3))
        Pd['grip_L'] = 0.25 + 0.4 * kk(t, 1.1, 1.5)
        Pd['expr'] = EX(Dd, PO.TEARY_SMILE, f)
        Dd.pose(f, Pd)
        cam = HANDS_MID + Vector((0.05, -1.55, 0.35)) + handheld(t, 0.0015, 54)
        bake_cam(c.cam, f, cam, HANDS_MID + Vector((0, 0, 0.16)), lens=45)


@shot
def s66_smile():
    c = light_scene('s66_smile', [Nn, Dd], lens=85, fstop=1.6, bloom=0.7, threshold=0.85)
    for f, t, k in frames_of(c):
        P = place(PO.stand(Nn), N_TURN, 270)
        P['hand_R'] = to_local(Nn, P, HANDS_MID + Vector((0.03, 0, 0)))
        P['grip_R'] = 0.65
        e = PO.eblend(PO.TEARY_SMILE, PO.eadd(PO.SMILE, browInnerUp=0.4), kk(t, 1.0, 2.2))
        P['expr'] = EX(Nn, e, f)
        Nn.pose(f, P)
        key_tears(f, 0.7, 0.5, t, 0.15)
        d_at = N_TURN - Vector((0.64, 0, 0))
        Pd = place(PO.stand(Dd), d_at, 90)
        Pd['hand_L'] = to_local(Dd, Pd, HANDS_MID - Vector((0.03, 0, 0)))
        Pd['expr'] = EX(Dd, PO.TEARY_SMILE, f)
        Dd.pose(f, Pd)
        eye = est_eye(Nn, P)
        cam = eye + Vector((-0.5 + 0.06 * k, -0.42, -0.02)) + handheld(t, 0.001, 55)
        bake_cam(c.cam, f, cam, eye)


GROUP = [(Nn, 0.0, 'R'), (Dd, -0.46, 'L'), (MOM, 0.5, None), (DAD, -0.95, None)]


def together(f, t, x0):
    out = {}
    for pp, dy, hold in GROUP:
        start = Vector((x0, LY + dy, CFZ + CO.z))
        start.x += CO.x
        P, pos = walkP(pp, start, 90, t, 0.72, 0.5, arms=0.0 if hold else 0.7)
        if hold == 'R':
            P['hand_R'] = V((-0.22, -0.06, pp.hip0.z + 0.0))
        elif hold == 'L':
            P['hand_L'] = V((0.22, -0.06, pp.hip0.z + 0.0))
        e = PO.TEARY_SMILE if pp in (Nn, Dd) else PO.WARM
        P['expr'] = EX(pp, e, f)
        if pp is Nn:
            aim(P, pp, est_point(Dd, {'at': pos + Vector((0, -0.46, 0)), 'face': 90}, Dd.eyes0), 0.35 * (0.5 + 0.5 * math.sin(t * 0.8)))
        pp.pose(f, P)
        out[pp.tag] = (P, pos)
    return out


@shot
def s67_together():
    c = light_scene('s67_together', [Nn, Dd, MOM, DAD], lens=32, fstop=4.0, bloom=0.7, threshold=0.85)
    for f, t, k in frames_of(c):
        out = together(f, t, N_TURN.x - CO.x - 1.0)
        ctr = out['N'][1] + Vector((0, -0.2, 0))
        cam = ctr + Vector((-3.1, -0.1, 1.6)) + handheld(t, 0.004, 56)
        bake_cam(c.cam, f, cam, ctr + Vector((3.5, 0, 1.05)), focus=(ctr - cam).length)


@shot
def s68_feet():
    c = light_scene('s68_feet', [Nn, Dd, MOM, DAD], lens=40, fstop=2.8, bloom=0.7, threshold=0.85)
    for f, t, k in frames_of(c):
        out = together(f, t, N_TURN.x - CO.x + 3.5)
        ctr = out['N'][1] + Vector((0, -0.25, 0))
        cam = ctr + Vector((0.35, -1.5, 0.2)) + handheld(t, 0.003, 57)
        bake_cam(c.cam, f, cam, ctr + Vector((0.1, 0, 0.18)))


@shot
def s69_crane():
    c = light_scene('s69_crane', [Nn, Dd, MOM, DAD], lens=28, fstop=5.6, bloom=0.9, threshold=0.8)
    for f, t, k in frames_of(c):
        out = together(f, t, N_TURN.x - CO.x + 6.0)
        ctr = out['N'][1] + Vector((0, -0.2, 0))
        u = ease_io(k, 2)
        cam = ctr + Vector((-2.8 - 1.6 * u, -0.1, 1.4 + 1.5 * u))
        tgt = ctr + Vector((4.0 + 6 * u, 0, 1.1 + 0.3 * u))
        bake_cam(c.cam, f, cam, tgt)
        BK.put(c.sc.view_settings, 'exposure', f, -0.3 + 2.8 * ease_in(kk(t, c.D - 3.2, c.D), 2))


# ====================================================================== LOOP back to the first frame
@shot
def s70_loop():
    c = scene('s70_loop', 'home', [Nn], lens=50, fstop=2.0)
    for f, t, k in frames_of(c):
        tt = (f - NFRAMES) / FPS
        Nn.pose(f, tie_P(tt))
        tie_cam(c, f, tt)
