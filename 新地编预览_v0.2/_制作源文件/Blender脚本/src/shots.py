# 各镜头：建哪些房间、怎么打光、机位
from rooms_up import *


def shut(r, s_, z, south=1, deg=0, w=DW, sp=DS, rs=DR_):
    """只为出图临时关上的门，不进交付模型"""
    door(r, s_, z, south, deg, w, sp, rs)


def base(col=(.10, .10, .22), p=.25): world(bpy.context.scene, col, p)


def sanctuary(mode='front'):
    m = make_mats(mode); r = r06(m, mode, ruin=True); back = mode == 'back'; z = 8.0
    relight(r, 1.0 if not back else .16, back=back); base((.08, .08, .20), .16)
    fog((0, -98.5, z + 9), (24, 38.8, 18.6), .0105, .70, (1, .95, .93)); k = SUNG if not back else (.66, .80, 1)
    sun((-.045, .80, -.40), k, 30 if not back else 13, .45)
    area((0, -117.0, z + 11.5), (0, -92, z + 2), (8, 8), k, 800 if not back else 600, spread=110); area((0, -113, z + 3.4), (0, -100, z + 6), (8, 2), (1, .50, .18) if not back else k, 900 if not back else 120, spread=170)
    area((0, -80, z + 15), (0, -100, z + 2), (9, 4), (.26, .25, .85), 420, spread=150)
    for sx in (-1, 1): area((sx * 11.6, -98, z + 5.2), (0, -98, z + 1), (36, 4), (.24, .26, .95), 520)
    return r


def hero():
    r = sanctuary(); m = r.m; z = 8.0
    P = T(.30, -93.4, z + .02) @ Rz(math.radians(141)); seeker_fig(m, P, r=r); L = P @ Vector((.34, -.80, 2.40)); B = P @ Vector((.6, -11, .1)); spot(L, B, (.80, .90, 1.0), 9000, 31, .18, .035); lamp_cone(L, B, 15, 11.5, .030)
    area((.9, -80.6, z + 2.3), (3.2, -84.0, z + 1.3), (1.0, .8), (1, .82, .62), 16, spread=80); camera((-1.25, -81.0, z + 1.62), (4.6, -100, z + 4.6), 20); return dict(exp=.15)


def split_cam():
    c = camera((0, -79.9, 8 + 1.75), (0, -118, 8 + 1.75), 15.0, shift=(0, .125)); return c


def split_front():
    """正面：整洁、金光"""
    m = make_mats('front'); r = r06(m, 'front', ruin=False); sanct_light(r, False); split_cam(); return dict(exp=.1)


def split_back():
    """反面：同一座圣堂左右翻转、银光、破败"""
    m = make_mats('back'); r = r06(m, 'back', ruin=True); sanct_light(r, True); flip_scene(); split_cam(); return dict(exp=.1)


def sanct_light(r, back):
    z = 8.0; m = r.m; k = (.62, .78, 1) if back else SUNG; relight(r, .12 if back else 1.0, back=back); base((.08, .08, .20), .30 if back else .16); fog((0, -98.5, z + 9), (24, 38.8, 18.6), .0105, .70, (1, .95, .93)); sun((0, .80, -.40), k, 17 if back else 30, .45)
    area((0, -117.0, z + 11.5), (0, -92, z + 2), (8, 8), k, 700 if back else 800, spread=110); area((0, -113, z + 3.4), (0, -100, z + 6), (8, 2), (.55, .70, 1) if back else (1, .50, .18), 300 if back else 900, spread=170); area((0, -80, z + 15), (0, -100, z + 2), (9, 4), (.26, .25, .85), 420, spread=150)
    for sx in (-1, 1): area((sx * 11.6, -98, z + 5.2), (0, -98, z + 1), (36, 4), (.24, .26, .95), 520)
    area((.6, -80.3, z + 2.5), (2.4, -84.4, z + 1.35), (.9, .7), (.74, .84, 1) if back else (1, .82, .62), 20 if back else 15, spread=70)
    P = T(0, -92.0, z + .02) @ Rz(math.pi); guard_fig(m, P, 2.02, r=r)


def s01():
    m = make_mats(); r = r01(m); z = 13; relight(r, 1.5); base(p=.12); fog((0, -8.5, z + 5), (14.8, 14.8, 11), .020, .30); spot((0, -8.5, z + 17), (0, -8.5, z), (.62, .74, 1), 42000, 9.8, .25, .12)
    for a in (45, 90): spot((15 * math.cos(A(a)), -8.5 + 15 * math.sin(A(a)), z + 9.5), (-2 * math.cos(A(a)), -10.0, z), (.50, .62, 1), 30000, 22, .3, .2)
    area((0, -8.5, z + 2.6), (0, -8.5, z + 12), (9, 9), (.34, .42, 1), 620, spread=170); area((1.6, -8.6, z + 3.6), (0, -4.2, z + 1.0), (1.6, 1), (1, .62, .32), 120, spread=140); camera((2.35, -13.9, z + 1.62), (-.05, -5.0, z + 2.35), 18); return dict(exp=.35)


def s02():
    m = make_mats(); r = r02(m); z = 13; relight(r, 2.2); base(p=.14); fog((0, -22, z + 2.6), (11, 10, 5.4), .018, .4); [spot((-13, -s_, z + 9.5), (-1.2, -s_ - .6, z - .3), (.50, .66, 1), 34000, 14, .3, .12) for s_ in (19.5, 24.5)]; shut(r, 27.4, z); area((0, -22, z - .52), (0, -22, z + 5), (2.4, 6.2), (.10, .62, .72), 70, spread=175); area((-4.9, -22, z + 2.6), (0, -22, z), (8, 1.5), VIOLET, 130); area((4.9, -22, z + 2.6), (0, -22, z), (8, 1.5), (1, .60, .30), 60); camera((-.85, -17.9, z + 1.62), (.55, -26, z + .85), 16); return dict(exp=.35)


def s03():
    m = make_mats(); r = r03(m); z = 8; relight(r, 1.3); base(p=.12); fog((0, -36.5, z + 7), (14, 17, 14), .014, .55); sun((.80, .16, -.60), (.56, .64, 1.0), 12, .6); area((0, -44.4, z + 10.6), (0, -33, z + 5), (3.2, 4.5), SUNG, 700, spread=120); area((0, -31.5, z + 11), (0, -40, z + 2), (9, 2), VIOLET, 420); area((0, -28.6, z + 2.6), (0, -36, z + .5), (5, 1), (1, .55, .22), 120); shut(r, 27.6, 13); camera((-1.15, -44.2, z + 1.50), (.45, -33.0, z + 3.95), 16); return dict(exp=.25)


def s04():
    m = make_mats(); r = r04(m); z = 8; relight(r, 1.0); base(p=.12); fog((0, -54, z + 5.5), (20, 16, 12), .012, .55); sun((.62, .42, -.60), (.56, .62, 1.0), 14, .6); area((0, -61.6, z + 8.6), (0, -50, z + 1), (2.6, 3), SUNG, 650, spread=110); area((-9.4, -54, z + 4.6), (-3, -54, z), (12, 3), (.30, .32, .95), 420); area((0, -54, z + 6.2), (0, -54, z + 13), (14, 12), (.95, .50, .24), 260, spread=170); acolyte_fig(m, T(3.4, -58.6, z) @ Rz(A(168)), r=r); shut(r, 62.4, z); area((9.2, -54, z + 5.0), (4, -54, z), (10, 2), (.30, .32, .95), 160); area((0, -59.5, z + 5.6), (0, -62, z + 2.5), (12, 1.5), (1, .60, .30), 240, spread=150); camera((-.75, -46.75, z + 1.82), (.12, -58, z + 2.35), 16); return dict(exp=.25)


def s05():
    m = make_mats(); r = r05(m); z = 8; relight(r, 1.2); base(p=.12); fog((0, -70.5, z + 4), (12, 15, 9), .016, .55); sun((-.80, -.14, -.40), SUNG, 24, .5); area((-5.6, -70, z + 4), (0, -70, z), (12, 2), VIOLET, 700); area((0, -75.0, z + 3.6), (0, -78, z + 2), (8, 1), (1, .66, .36), 170, spread=150); area((0, -69, z + 4.2), (0, -71, z + 9), (9, 12), (.50, .42, .85), 260, spread=170); shut(r, 78.4, z); area((4.6, -64.4, z + 3.4), (-.5, -69, z + .4), (5, 1.4), (.62, .58, .98), 210, spread=130); camera((-2.95, -63.9, z + 1.62), (.6, -75.5, z + 2.05), 18); return dict(exp=.3)


def s07():
    m = make_mats(); r = r07(m); relight(r, 1.2); base(p=.10); fog((0, -124.5, 9), (11, 11, 19), .014, .5); sun((.50, .42, -.62), (.60, .66, 1), 12, .6); area((0, -124.5, 18.6), (0, -124.5, 0), (2, 2), (.55, .66, 1), 900, spread=90); area((0, -124.5, .4), (0, -124.5, 9), (5, 5), (1, .55, .24), 130, spread=170); shut(r, 118.6, 0); shut(r, 118.6, 8); camera((.45, -128.75, 4.45 + 1.55), (-.10, -121, 5.75), 14); return dict(exp=.3)


SHOTS = dict(hero=hero, split_front=split_front, split_back=split_back, r01=s01, r02=s02, r03=s03, r04=s04, r05=s05, r07=s07)
from shots_down import DOWN
SHOTS.update(DOWN)
