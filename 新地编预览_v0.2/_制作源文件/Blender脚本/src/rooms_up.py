# 上层其余房间
from parts import *
A = math.radians


def r01(m, mode='front'):
    """寝殿：圆室，床在北，地心一圈铜栅，月光从穹眼直落到暗渠"""
    r = Room('R01', '寝殿', m); z, c, R = 13.0, (0, -8.5), 7.5; back = mode == 'back'
    win = [(Q + A(a), 1.5, z + 1.9, z + 4.0, 1.45) for a in (0, 45, -45, 90, -90)]; w = MB(); round_wall(w, *c, R, R + .5, z - .3, z + 6.6, [(-Q, DW, z - .3, z + DS, DR_)] + win); r.mk('圆墙', w, 'wallU', 34); door_trim(r, 16.0, z, face=1)
    for a, ww, sl, sp, rs in win: M = T(c[0] + (R + .22) * math.cos(a), c[1] + (R + .22) * math.sin(a), 0) @ Rz(a - Q); window(r, M, ww, sl, sp, rs, 'glassM' if not back else 'glassV', 2, .08, .22)
    pf = dome_prof(R, z + 6.0, 5.6, 1.25); d = MB(); revolve(d, c, pf, 96); r.mk('星穹', d, 'stars', 80, recalc=False); t = MB()
    for k in range(8): a = A(22.5 + 45 * k); merid(t, c, pf, a, .30, .36); shaft(t, T(c[0] + (R - .12) * math.cos(a), c[1] + (R - .12) * math.sin(a), z), 0, 6.02, .15, .5)
    lathe(t, [(1.02, pf[-1][1] - .12), (1.45, pf[-1][1] - .18), (1.5, pf[-1][1] + .1), (1.45, pf[-1][1] + 1.5), (1.02, pf[-1][1] + 1.5), (1.02, pf[-1][1] - .12)], 48, T(*c, 0)); lathe(t, [(R - .02, z + 5.86), (R - .20, z + 5.90), (R - .24, z + 6.0), (R - .16, z + 6.10), (R - .02, z + 6.12), (R - .02, z + 5.86)], 96, T(*c, 0)); lathe(t, [(R - .02, z), (R - .10, z), (R - .10, z + .34), (R - .05, z + .42), (R - .02, z + .42), (R - .02, z)], 96, T(*c, 0), -Q + .16, -Q + TAU - .16); r.mk('穹肋', t, 'trim', 40)
    f = MB(); ringslabs(f, *c, [1.25, 2.1, 3.0, 3.95, 4.9, 5.85, 6.8, R + .1], z, 1.05, seed=3); r.mk('地面石板', f, 'floor', 30); f = MB(); lathe(f, [(1.12, z - .62), (R + .4, z - .62), (R + .4, z - .10), (1.12, z - .10), (1.12, z - .62)], 72, T(*c, 0)); r.mk('地面基层', f, 'dark')
    g = MB(); lathe(g, [(1.06, z - .06), (1.30, z - .06), (1.30, z + .022), (1.06, z + .022), (1.06, z - .06)], 72, T(*c, 0)); lathe(g, [(.52, z - .05), (.60, z - .05), (.60, z + .012), (.52, z + .012), (.52, z - .05)], 48, T(*c, 0))
    for k in range(12): a = TAU * k / 12; beam(g, (c[0] + .58 * math.cos(a), c[1] + .58 * math.sin(a), z - .02), (c[0] + 1.08 * math.cos(a), c[1] + 1.08 * math.sin(a), z - .02), .05, .06)
    L = T(c[0], c[1], z - .02); pts = [L @ Vector((.50 * math.cos(t) / (1 + math.sin(t) ** 2), .50 * math.sin(t) * math.cos(t) / (1 + math.sin(t) ** 2) * 1.15, 0)) for t in [TAU * k / 64 for k in range(64)]]; sweep(g, pts, (0, 0, 1), [(-.03, -.022), (.03, -.022), (.03, .022), (-.03, .022)], closed=True); r.mk('地心铜栅', g, 'bronze', 40)
    # 床：圆阶上的四柱床
    b = (0, -4.15); st = MB(); lathe(st, [(0, z), (2.85, z), (2.85, z + .15), (2.50, z + .17), (2.50, z + .31), (0, z + .31)], 64, T(*b, 0)); r.mk('床阶', st, 'trim', 34); zb = z + .31; wd, go, ve, li = MB(auto=True, seed=4), MB(), MB(), MB(); BW, BL = 1.75, 2.35; B = T(b[0], b[1], zb) @ S(1.28, 1.22, 1.30)
    cbox(wd, (0, 0, .30), (BW, BL, .32), .03, B); cbox(wd, (0, BL / 2, .95), (BW, .10, 1.5), .03, B); cbox(wd, (0, -BL / 2, .55), (BW, .10, .75), .03, B); prism(wd, [(-BW / 2, 1.7), (-.3, 1.95), (0, 2.25), (.3, 1.95), (BW / 2, 1.7)], BL / 2 - .05, BL / 2 + .05, B); emblem(go, B @ T(0, BL / 2 - .07, 1.35), .26, .03)
    for sx in (-1, 1):
        for sy in (-1, 1): lathe(wd, [(.085, 0), (.085, .5), (.06, .56), (.08, .62), (.045, .75), (.055, 1.5), (.045, 2.2), (.075, 2.3), (.075, 2.46)], 14, B @ T(sx * (BW / 2 - .02), sy * (BL / 2 - .02), 0)); lathe(go, [(.05, 2.5), (.08, 2.54), (.03, 2.62), (.05, 2.70), (0, 2.84)], 12, B @ T(sx * (BW / 2 - .02), sy * (BL / 2 - .02), 0))
    for sy in (-1, 1): cbox(wd, (0, sy * (BL / 2 - .02), 2.42), (BW + .12, .12, .14), .02, B)
    for sx in (-1, 1): cbox(wd, (sx * (BW / 2 - .02), 0, 2.42), (.12, BL + .12, .14), .02, B)
    for sx in (-1, 1):
        for sy, gz in ((-1, .56), (1, .60)): x0 = sx * (BW / 2 + .05); y0 = sy * (BL / 2 - .02); drape(ve, B @ Vector((x0, y0, 2.36)), B @ Vector((x0, y0 - sy * .62, 2.36)), 2.2, 6, .05, 5 + sx + sy, gather=(.34, gz))
        drape(ve, B @ Vector((sx * BW / 2, -BL / 2 - .05, 2.36)), B @ Vector((sx * .42, -BL / 2 - .05, 2.36)), 2.2, 5, .05, 9 + sx, gather=(.34, .56)); cyl(go, B @ Vector((sx * (BW / 2 + .02), -BL / 2 - .1, 1.12)), B @ Vector((sx * (BW / 2 - .22), -BL / 2 - .12, 1.12)), .012, 8)
    drape(ve, B @ Vector((-BW / 2, -BL / 2 - .07, 2.46)), B @ Vector((BW / 2, -BL / 2 - .07, 2.46)), .34, 9, .03, 3)
    for sx in (-1, 1): drape(ve, B @ Vector((sx * (BW / 2 + .07), -BL / 2, 2.46)), B @ Vector((sx * (BW / 2 + .07), BL / 2, 2.46)), .34, 11, .03, 4 + sx)
    ogrid(ve, lambda u, v: B @ Vector(((u - .5) * BW, (v - .5) * BL, 2.50 + .16 * math.sin(math.pi * u) * math.sin(math.pi * v))), 10, 10)
    ogrid(li, lambda u, v: B @ Vector(((u - .5) * (BW + .16), -BL / 2 + .06 + v * (BL - .75), .50 + .10 * max(0, math.sin(math.pi * u)) ** .5 - (.22 if u in (0, 1) else 0) + .018 * math.sin(u * 17 + v * 6) * math.sin(v * 9 + 1) + .03 * math.sin(u * 5 + v * 3))), 36, 30)
    for sx in (-.42, .42): ball(li, (sx, BL / 2 - .34, .66), .30, 20, 12, (1.15, .62, .42), B)
    cr = MB(); lathe(go, [(.40, 3.30), (.46, 3.33), (.46, 3.42), (.40, 3.45), (.40, 3.30)], 36, B); [prism(go, [(x * .9, zz + 3.44) for x, zz in flame_shape(.24)], -.008, .008, B @ Rz(TAU * k / 8) @ T(0, -.43, 0)) for k in range(8)]
    for k in range(4): a = A(45 + 90 * k); e0, e1 = A(90 * k + 6), A(90 * k + 84); p0, p1 = Vector((.42 * math.cos(e0), .42 * math.sin(e0), 3.34)), Vector((.42 * math.cos(e1), .42 * math.sin(e1), 3.34)); q0, q1 = Vector(((BW / 2) * (1 if math.cos(e0) > 0 and k in (0, 3) else -1) if False else BW / 2 * [1, -1, -1, 1][k], BL / 2 * [1, 1, -1, -1][k], 2.50)), None; nx = [(1, 1, -1, 1), (-1, 1, -1, -1), (-1, -1, 1, -1), (1, -1, 1, 1)][k]; qa, qb = Vector((nx[0] * BW / 2, nx[1] * BL / 2, 2.50)), Vector((nx[2] * BW / 2, nx[3] * BL / 2, 2.50)); ogrid(ve, lambda u, v: B @ (p0.lerp(p1, u).lerp(qa.lerp(qb, u), v) + Vector((0, 0, -.30 * math.sin(math.pi * v) * (1 - .25 * math.sin(u * TAU * 4))))), 32, 12)
    cyl(go, B @ Vector((0, 0, 3.40)), (b[0], b[1], z + 10.2), .012, 6); r.mk('床', wd, 'oak', 34); r.mk('床帐', ve, 'velvet', 60, recalc=False); r.mk('被褥', li, 'linen', 60); r.mk('床饰', go, 'gold', 40)
    # 书桌、衣柜（单侧内容）
    wd, go, pa, bk = MB(auto=True, seed=8), MB(), MB(), MB(); M = T(5.25, -11.2, z) @ Rz(A(-63)); table(wd, M, 1.6, .8, .76); chair(wd, M @ T(0, -.72, 0) @ Rz(math.pi + .3)); books(bk, pa, M @ T(-.5, .1, .76), 5, 3); books(bk, pa, M @ T(.55, .18, .76), 3, 7); box(pa, (.1, -.05, .765), (.32, .42, .006), M); wx, fl = MB(), MB(); wax_candle(wx, fl, M @ T(.28, .22, .78), .22, .028); wax_candle(wx, fl, M @ T(.36, .14, .78), .13, .026); r.lights.append(('candle', M @ Vector((.3, .1, 1.2)), 1.3))
    W = T(-5.75, -10.9, z) @ Rz(A(62)); cbox(wd, (0, .1, 1.2), (1.7, .62, 2.4), .03, W); [cbox(wd, (sx * .41, -.23, 1.25), (.76, .05, 2.0), .02, W) for sx in (-1, 1)]; [cbox(wd, (sx * .41, -.265, zz), (.54, .03, .78), .02, W) for sx in (-1, 1) for zz in (.78, 1.75)]; cbox(wd, (0, .08, 2.46), (1.9, .74, .12), .03, W); [ball(go, (sx * .07, -.29, 1.25), .03, 10, 6, M=W) for sx in (-1, 1)]
    r.mk('家具', wd, 'oak', 34); r.mk('书', bk, 'leather', 30); r.mk('纸页', pa, 'paper', 30); r.mk('家具铜件', go, 'brass', 40); r.mk('桌烛', wx, 'wax', 40); r.mk('桌烛火', fl, 'flame', 60, recalc=False)
    la = A(-22); lamp_shrine(r, T(c[0] + (R - .30) * math.cos(la), c[1] + (R - .30) * math.sin(la), z) @ Rz(la - Q), .92); [standing_candles(r, T(sx * 3.05, -5.9, z) @ Rz(sx), 1.7, 5, .9) for sx in (-1, 1)]
    cp = MB(); carpet_run(cp, [(0, -16.0, z), (0, -9.95, z)], 1.9, seed=3, folds=.5); r.mk('圣毯', cp, 'carpet', 60, recalc=False); door(r, 15.98, z, 1, 12 if not back else 70); rule_sign(r, T(1.95, -14.1, z) @ Rz(math.pi + .45), ['钟未响不离榻', '足不踏铜栅', '帐落后勿语'], 3); return r


def r02(m, mode='front'):
    """净足所：中轴是一道浅池，规矩要求涉水而过，两侧是干路"""
    r = Room('R02', '净足所', m); z, s0, s1, X = 13.0, 17.0, 27.0, 5.5; h = 5.9
    shell(r, -X, X, s0, s1, z, h, {'N': [(0, 0, DS, DW, DR_)], 'S': [(0, 0, DS, DW, DR_)], 'E': [(s_, 2.2, 3.4, 1.3, 1.1) for s_ in (19.5, 24.5)], 'W': [(s_, 2.2, 3.4, 1.3, 1.1) for s_ in (19.5, 24.5)]}); [door_trim(r, a, z, face=f) for a, f in ((s0, -1), (s1, 1))]; thresh(r, 16.0, z); thresh(r, s1, z)
    for sd in (-1, 1): window_bank(r, sd, X + .22, (19.5, 24.5), z, 1.3, 2.2, 3.4, 1.1, 'glassM', 2, .07, .2)
    xs = [-X, -2.35, 2.35, X]; web, rb = MB(), MB()
    for a, b in zip(xs, xs[1:]):
        for sA in (17.0, 22.0): rib_vault(web, rb, a, b, -(sA + 5), -sA, z + 2.85, 2.35 if b - a > 4 else 2.0, 2.45, 2.75, 0, 0, rp=rib_profile(.28, .30), dp=rib_profile(.22, .26), boss=.18, nt=12, nu=5)
    r.mk('拱顶', web, 'web', 60); r.mk('拱肋', rb, 'trim', 40); [column(r, sx * 2.35, 22, z, z + 2.87, .24) for sx in (-1, 1)]; hf = MB()
    for s_ in (17.0, 22.0, 27.0):
        for x in xs:
            if abs(x) < 3 and s_ == 22.0: continue
            px = x - math.copysign(.10, x) if abs(x) > 3 else x; py = -s_ + (-.1 if s_ == 17 else .1 if s_ == 27 else 0); shaft(hf, T(px, py, z), 0, 2.87, .15, .36)
    r.mk('壁柱', hf, 'trim', 40)
    P0, P1, PX = 18.5, 25.5, 1.55; f = MB(); slabs(f, -X, X, -s1, -s0, z, .95, .78, seed=12, skip=lambda x, y: abs(x) < PX + .42 and P0 - .42 < -y < P1 + .42); r.mk('地面石板', f, 'floorW', 30)
    b = MB(); box(b, (-(X + PX) / 2 - .25, -(s0 + s1) / 2, z - .40), (X - PX + .5, s1 - s0 + 1, .60)); box(b, ((X + PX) / 2 + .25, -(s0 + s1) / 2, z - .40), (X - PX + .5, s1 - s0 + 1, .60)); box(b, (0, -(s0 - .5 + P0) / 2, z - .40), (2 * PX, P0 - s0 + .5, .60)); box(b, (0, -(s1 + .5 + P1) / 2, z - .40), (2 * PX, s1 + .5 - P1, .60)); box(b, (0, -22, z - .86), (2 * PX + .6, P1 - P0 + .6, .34)); r.mk('地面基层', b, 'dark')
    t = MB(auto=True, seed=5)
    for sx in (-1, 1):
        for k in range(8): cbox(t, (sx * (PX + .20), -(P0 - .4 + (P1 - P0 + .8) * (k + .5) / 8), z - .05), (.44, (P1 - P0 + .8) / 8 - .012, .16), .03)
    for e, d in ((P0, 1), (P1, -1)):
        [cbox(t, (-PX + (2 * PX) * (k + .5) / 3, -(e - d * .20), z - .05), (2 * PX / 3 - .012, .44, .16), .03) for k in range(3)]; [cbox(t, (0, -(e + d * (.17 + .34 * i)), z - .17 - .15 * i - .25), (2 * PX, .34, .5), .015) for i in range(3)]
    slabs(t, -PX, PX, -P1, -P0, z - .60, .7, .6, seed=8); r.mk('池沿', t, 'mossy', 34); w = kit.MB(); w.add([(-PX, -P1, z - .135), (PX, -P1, z - .135), (PX, -P0, z - .135), (-PX, -P0, z - .135)], [(0, 1, 2, 3)]); r.put('池水', w.mesh('净足所_池水', m['water'], recalc=False))
    bl, wx0, fl0 = MB(), MB(), MB(); rg = random.Random(21)
    for k in range(13): x, y = rg.uniform(-1.2, 1.2), -rg.uniform(19.3, 24.9); lathe(bl, [(0, -.03), (.05, -.03), (.095, .01), (.11, .045), (.10, .045), (.07, .0), (0, -.005)], 18, T(x, y, z - .135)); wax_candle(wx0, fl0, T(x, y, z - .135), .05 + .03 * (k % 2), .032, True, 1.0); r.lights += [('wick', Vector((x, y, z + .12)), 1.6)] if k % 2 else []
    r.mk('浮碗', bl, 'copper', 40); r.mk('浮烛', wx0, 'wax', 40); r.mk('浮烛火', fl0, 'flame', 60, recalc=False)
    # 两侧石台、铜盆、巾
    st, cu, li, wd, wt = MB(), MB(), MB(), MB(auto=True, seed=6), kit.MB()
    for sx in (-1, 1):
        for s_ in (19.5, 24.5):
            cbox(st, (sx * (X - .35), -s_, z + .24), (.70, 3.3, .48), .03)
            for k in range(3):
                y = -s_ + (k - 1) * 1.05; M = T(sx * (X - .42), y, z + .48)
                if sx > 0: lathe(cu, [(0, .01), (.15, .01), (.24, .10), (.29, .20), (.33, .21), (.33, .225), (.28, .222), (.22, .115), (.14, .03), (0, .03)], 28, M); wt.add([(M.translation.x + .26 * math.cos(TAU * q / 24), M.translation.y + .26 * math.sin(TAU * q / 24), z + .66) for q in range(24)], [tuple(range(24))])
                else: [cbox(li, (random.Random(k * 9 + q).uniform(-.02, .02), 0, .03 + .062 * q), (.40, .30, .055), .022, M @ Rz(random.Random(k * 7 + q).uniform(-.1, .1))) for q in range(3 + k)]
    cyl(cu, (X - .62, -19.2, z + .70), (X - .95, -19.55, z + .98), .012, 8); ball(cu, (X - .60, -19.17, z + .66), .07, 14, 8)
    for s_ in (18.3, 25.7): M = T(-X + .16, -s_, z + 1.2) @ Rz(Q); cbox(wd, (0, 0, 0), (1.2, .12, .10), .01, M); [drape(li, M @ Vector((-.45 + .32 * k, -.08, 0)), M @ Vector((-.20 + .32 * k, -.08, 0)), .55 + .1 * (k % 2), 3, .02, k) for k in range(3)]
    r.mk('石台', st, 'trim', 34); r.mk('铜盆', cu, 'copper', 40); r.mk('巾', li, 'linen', 50); r.mk('挂杆', wd, 'oak', 34); r.put('盆水', wt.mesh('净足所_盆水', m['water'], recalc=False))
    for s_ in (19.5, 24.5): hung_ring(r, T(0, -s_, z + 2.75), .55, 8, .71, .5)
    wx, fl = MB(), MB(); [candle_cluster(wx, fl, T(sx * (PX + .62), -s_, z), 8, .30, int(s_ * 3 + sx), .36) for sx in (-1, 1) for s_ in (18.2, 25.8)]; [r.lights.append(('cluster', Vector((sx * (PX + .62), -s_, z + .55)), .7)) for sx in (-1, 1) for s_ in (18.2, 25.8)]; r.mk('烛丛蜡', wx, 'wax', 40); r.mk('烛丛火', fl, 'flame', 60, recalc=False)
    rule_sign(r, T(2.75, -18.1, z) @ Rz(math.pi + .75), ['净足者须涉水', '不可回头', '旧巾勿触'], 3); return r


def r03(m, mode='front'):
    """长楼梯间：高处挑台，东西两跑左右对称；一侧被旧轿堵死"""
    r = Room('R03', '长楼梯间', m); z, zt, s0, s1, X = 8.0, 13.0, 28.0, 45.0, 7.0; h = 8.4; SB = 32.2
    shell(r, -X, X, s0, s1, z, 13.6, {'N': [(0, 5.0, 5.0 + DS, DW, DR_), (0, 9.5, 11.3, 2.2, 1.75)], 'S': [(0, 0, DS, DW, DR_), (0, 6.2, 9.6, 3.4, 2.9)], 'E': [(s_, 5.2, 8.4, 1.9, 1.9) for s_ in (34.3, 38.3, 42.3)], 'W': [(s_, 5.2, 8.4, 1.9, 1.9) for s_ in (34.3, 38.3, 42.3)]})
    door_trim(r, s0, zt, face=-1); door_trim(r, s1, z, face=1); thresh(r, s1, z)
    for sd in (-1, 1): window_bank(r, sd, X + .22, (34.3, 38.3, 42.3), z, 1.9, 5.2, 8.4, 1.9, 'glassV', 2, .09, .26)
    window(r, T(0, -s1 - .22, z), 3.4, 6.2, 9.6, 2.9, 'glassS', 2, .13, .30); window(r, T(0, -s0 + .22, z), 2.2, 9.5, 11.3, 1.75, 'glassV', 2, .10, .26); web, rb = MB(), MB(); n = 3; B = (s1 - s0) / n
    for i in range(n): rib_vault(web, rb, -X, X, -(s0 + B * (i + 1)), -(s0 + B * i), z + h, 5.4, 3.6, 5.9, 0, 1.2, rp=rib_profile(.40, .46), dp=rib_profile(.30, .38), boss=.34, nt=16, nu=5)
    r.mk('拱顶', web, 'web', 60); r.mk('拱肋', rb, 'trim', 40); hf = MB()
    for i in range(n + 1):
        for sx in (-1, 1): [shaft(hf, T(sx * (X - dx), max(-s1 + .12, min(-s0 - .12, -(s0 + B * i) + dy)), z), 0, h, q, .5) for dx, dy, q in ((.16, 0, .15), (.05, .25, .10), (.05, -.25, .10))]
    r.mk('壁柱', hf, 'trim', 40)
    # 挑台
    f = MB(auto=True, seed=3); slabs(f, -X, X, -SB, -s0, zt, 1.05, .8, seed=31); r.mk('挑台石板', f, 'floor', 30); t = MB(); box(t, (0, -(s0 + SB) / 2, zt - .30), (2 * X, SB - s0, .40)); sweep(t, [(-3.70, -SB, zt - .22), (3.70, -SB, zt - .22)], (0, -1, 0), string_profile(.36, .24)); out = [(-X, z - .02)]
    for cx, w, rs in ((-5.35, 2.5, 1.6), (0, 3.4, 2.0), (5.35, 2.5, 1.6)): out += [(cx - w / 2, z - .02)] + [(cx + a, z + 2.2 + b) for a, b in arch2d(w, rs, 12)] + [(cx + w / 2, z - .02)]; sweep(t, [Vector((cx - w / 2, -SB, z))] + [Vector((cx + a, -SB, z + 2.2 + b)) for a, b in arch2d(w, rs, 12)] + [Vector((cx + w / 2, -SB, z))], (0, 1, 0), order_profile(.30), out=(cx, -SB, z + 2.2))
    r.put('挑台拱墙', panel('长楼梯间_挑台拱墙', out + [(X, z - .02), (X, zt - .2), (-X, zt - .2)], [], .45, T(0, -SB + .225, 0), m['wall'])); r.mk('挑台线脚', t, 'trim', 38)
    lamp_shrine(r, T(0, -s0 - .92, z), .80)      # 挑台底下的灯龛
    n, ri, ru = 28, 5.0 / 28, .30; XA, XB = 3.75, 6.62
    for sx in (-1, 1): flight(r, min(sx * XA, sx * XB), max(sx * XA, sx * XB), SB, zt, n, ri, ru, base=z, carpet=1.7 if sx > 0 else 0)
    rl = MB(); ls = SB + n * ru; rail(rl, (-XA + .05, -SB + .14, zt), (XA - .05, -SB + .14, zt), 1.0)
    for sx in (-1, 1):
        k = 9
        for i in range(k):
            a, b = SB + (ls - SB) * i / k, SB + (ls - SB) * (i + 1) / k; za, zb = zt - 5.0 * i / k, zt - 5.0 * (i + 1) / k; p, q = Vector((sx * (XA - .12), -a, za)), Vector((sx * (XA - .12), -b, zb)); beam(rl, p + Vector((0, 0, .98)), q + Vector((0, 0, .98)), .24, .14, .02); beam(rl, p + Vector((0, 0, .02)), q + Vector((0, 0, .02)), .30, .46, .02)
            for j in range(3): g_ = p.lerp(q, (j + .5) / 3); lathe(rl, [(.06, .20), (.07, .24), (.036, .30), (.034, .68), (.05, .74), (.07, .84), (.07, .92)], 10, T(*g_))
        cbox(rl, (0, 0, .62), (.40, .40, 1.24), .03, T(sx * (XA - .12), -ls - .1, z)); lathe(rl, [(.22, 1.24), (.25, 1.30), (.15, 1.38), (.19, 1.50), (.10, 1.66), (0, 1.72)], 16, T(sx * (XA - .12), -ls - .1, z))
        poly = [(SB, z), (SB, zt - .22), (ls, z)]; w2 = MB(); x0 = sx * (XA - .02); w2.add([(x0, -a, b) for a, b in poly] + [(x0 - sx * .24, -a, b) for a, b in poly], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]); r.mk('梯侧墙', w2, 'wall', 30)
    r.mk('石栏', rl, 'trim', 38); f = MB(auto=True, seed=4); slabs(f, -X, X, -s1, -s0, z, 1.1, .85, seed=33); r.mk('地面石板', f, 'floor', 30); b = MB(); box(b, (0, -(s0 + s1) / 2, z - .36), (2 * X + 1, s1 - s0 + 1, .5)); r.mk('地面基层', b, 'dark')
    cp = MB(); carpet_run(cp, [(0, -s0 + .2, zt), (0, -29.9, zt), (2.2, -30.35, zt), (4.6, -30.6, zt), (5.18, -31.2, zt), (5.18, -SB - .05, zt)], 1.7, seed=4, folds=.30); carpet_run(cp, [(5.18, -ls + .0, z), (5.0, -ls - 1.4, z), (3.6, -43.0, z), (1.2, -43.7, z), (.1, -44.4, z), (0, -s1, z)], 1.7, seed=8, folds=.30); r.mk('圣毯', cp, 'carpet', 60, recalc=False)
    # 旧轿：底层当中一顶，西跑转角堵一顶
    sedan(r, T(0, -38.4, z + .30) @ Rz(.12)); pl = MB(); lathe(pl, [(0, 0), (2.05, 0), (2.05, .12), (1.85, .15), (1.85, .30), (0, .30)], 8, T(0, -38.4, z) @ Rz(A(22.5))); r.mk('轿台', pl, 'trim', 30); sedan(r, T(-5.15, -31.35, zt) @ Rz(A(82)) @ Ry(A(7))); wd = MB(auto=True, seed=11); rg = random.Random(5)
    [beam(wd, (-5.2 + rg.uniform(-1.3, 1.3), -32.5 - rg.uniform(0, .5), zt - .2 + rg.uniform(0, .2)), (-5.2 + rg.uniform(-1.4, 1.4), -32.6 - rg.uniform(0, .6), zt + rg.uniform(.6, 1.5)), .14, .05) for _ in range(7)]; r.mk('断木', wd, 'oak', 30)
    cl, me, gd = MB(), MB(), MB()
    for sx in (-1, 1): M = T(sx * 2.75, -s1 + .10, z + 10.2) @ Rz(math.pi); banner(cl, me, M, 1.05, 5.4, 4 + sx); emblem(gd, M @ T(0, -.09, -2.4), .28, .02)
    r.mk('挂旗', cl, 'velvet', 60, recalc=False); r.mk('旗杆', me, 'brass', 40); r.mk('旗徽', gd, 'gold', 40); hung_ring(r, T(0, -38.4, z + 6.2), 1.35, 12, 6.24, 1.6)
    for sx in (-1, 1): standing_candles(r, T(sx * 2.9, -43.9, z) @ Rz(sx), 1.6, 5, 1.0); [torch(r, T(sx * (X - .02), -s_, zh + 1.7) @ Rz(Q * -sx)) for s_, zh in ((33.0, zt), (36.3, 11.4), (40.3, 8.6))]
    rule_sign(r, T(-2.9, -29.0, zt) @ Rz(math.pi - .5), ['沿毯而下', '逢轿让左', '松阶勿踏'], 3); return r


def r04(m, mode='front'):
    """餐厅：一张通长的大桌，垂地桌布底下能爬；东西两道传菜梯通厨房"""
    r = Room('R04', '餐厅', m); z, s0, s1, X = 8.0, 46.0, 62.0, 10.0; H = 6.6; zr = 13.2; back = mode == 'back'
    wins = [(s_, 3.5, 5.0, 1.7, 1.5) for s_ in (48.6, 59.4)]; shell(r, -X, X, s0, s1, z, H, {'N': [(0, 0, DS, DW, DR_)], 'S': [(0, 0, DS, DW, DR_), (0, 6.2, 8.2, 2.8, 2.4)], 'E': wins, 'W': wins}, tops={k: [(X + .5, z + H), (0, z + zr), (-X - .5, z + H)] for k in 'NS'})
    door_trim(r, s0, z, face=-1); door_trim(r, s1, z, face=1); thresh(r, s1, z); [window_bank(r, sd, X + .22, (48.6, 59.4), z, 1.7, 3.5, 5.0, 1.5, 'glassV', 2, .09, .24) for sd in (-1, 1)]; window(r, T(0, -s1 - .22, z), 2.8, 6.2, 8.2, 2.4, 'glassS', 2, .12, .28)
    timber_roof(r, -X, X, s0, s1, z + H, z + zr, 4); WX, WS = (6.3, 7.9), (47.2, 51.7); hole = lambda x, y: WX[0] - .25 < abs(x) < WX[1] + .25 and WS[0] - .2 < -y < WS[1] + .2
    f = MB(auto=True)
    for x0, x1, a0, a1, sd in ((-X, -WX[1] - .02, s0, s1, 1), (-WX[0] + .02, WX[0] - .02, s0, s1, 2), (WX[1] + .02, X, s0, s1, 3), (-WX[1], -WX[0], WS[1] + .02, s1, 4), (WX[0], WX[1], WS[1] + .02, s1, 5), (-WX[1], -WX[0], s0, WS[0] - .02, 6), (WX[0], WX[1], s0, WS[0] - .02, 7)): slabs(f, x0, x1, -a1, -a0, z, 1.0, .8, seed=41 + sd)
    r.mk('地面石板', f, 'floor', 30); b = MB()
    for x0, x1, a0, a1 in ((-X - .5, -WX[1], s0 - .5, s1 + .5), (-WX[0], WX[0], s0 - .5, s1 + .5), (WX[1], X + .5, s0 - .5, s1 + .5), (-WX[1], -WX[0], WS[1], s1 + .5), (WX[0], WX[1], WS[1], s1 + .5), (-WX[1], -WX[0], s0 - .5, WS[0]), (WX[0], WX[1], s0 - .5, WS[0])): box(b, ((x0 + x1) / 2, -(a0 + a1) / 2, z - .33), (x1 - x0, a1 - a0, .45))
    r.mk('地面基层', b, 'dark')
    for sx in (-1, 1): x0, x1 = sorted((sx * WX[0], sx * WX[1])); well_rail(r, x0 - .14, x1 + .14, WS[0] + .05, WS[1] + .14, z, 'N')
    # 通长大桌
    TL, TW, ts = 10.6, 1.45, 54.1; wd, li, si, cl, wx, fl, br = MB(auto=True, seed=7), MB(), MB(), MB(), MB(), MB(), MB(); M = T(0, -ts, z) @ Rz(Q); table(wd, M, TL, TW, .78, 5); rg = random.Random(3); hw, hl = TW / 2 + .04, TL / 2 + .05; tot = 4 * (hw + hl)
    def edge(d):
        d %= tot
        for a, b, L in (((-hl, -hw), (hl, -hw), 2 * hl), ((hl, -hw), (hl, hw), 2 * hw), ((hl, hw), (-hl, hw), 2 * hl), ((-hl, hw), (-hl, -hw), 2 * hw)):
            if d <= L: t = d / L; return Vector((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0)), Vector((b[1] - a[1], a[0] - b[0], 0)).normalized()
            d -= L
        return Vector((-hl, -hw, 0)), Vector((0, -1, 0))
    def skirt(u, v):
        p, o = edge(u * tot); w = .055 * v * math.sin(u * tot * 5.2) + .03 * v * math.sin(u * tot * 2.3 + 1); return M @ (p + o * (w + .07 * v) + Vector((0, 0, .80 - .70 * v + .02 * math.sin(u * tot * 3.1) * v)))
    ogrid(li, skirt, 420, 9, closed_u=True); ogrid(li, lambda u, v: M @ Vector(((u - .5) * 2 * hl, (v - .5) * 2 * hw, .80 + .004 * math.sin(u * 60) * math.sin(v * 9))), 60, 8)
    ogrid(cl, lambda u, v: M @ Vector(((u - .5) * TL * .985, (v - .5) * .50, .812)), 60, 3, lambda u, v: (v, u * TL))
    for i in range(7):
        x = -TL / 2 + .8 + i * 1.5
        for sy in (-1, 1): chair(wd, M @ T(x, sy * 1.20, 0) @ Rz((math.pi if sy < 0 else 0) + rg.uniform(-.14, .14)), 1.2); lathe(si, [(0, .012), (.09, .012), (.135, .024), (.14, .030), (.09, .020), (0, .018)], 24, M @ T(x, sy * .48, .80)); cyl(si, M @ Vector((x + .19, sy * .60, .812)), M @ Vector((x + .19, sy * .40, .812)), .007, 6); cyl(si, M @ Vector((x - .19, sy * .60, .812)), M @ Vector((x - .19, sy * .40, .812)), .007, 6); lathe(br, [(0, 0), (.035, 0), (.01, .015), (.01, .07), (.035, .09), (.042, .15), (.038, .15), (.03, .095), (0, .085)], 16, M @ T(x + .13, sy * .34, .81))
    for x in (-3.9, -1.3, 1.3, 3.9): candelabrum(br, wx, fl, M @ T(x, 0, .81) @ S(.62, .62, .62), 1.15, 5, .30); r.lights.append(('candle', M @ Vector((x, 0, 1.85)), 2.2))
    lathe(br, [(0, 0), (.13, 0), (.09, .03), (.20, .10), (.23, .20), (.20, .28), (.10, .33), (.03, .36), (.05, .41), (0, .43)], 28, M @ T(.1, .06, .81)); cbox(br, (2.6, .14, .86), (.30, .20, .10), .012, M); cbox(br, (2.6, .14, .915), (.31, .21, .02), .006, M); cbox(wd, (-2.5, -.12, .88), (.30, .22, .14), .01, M)
    fr = MB(); [ball(fr, (q * .07, rg.uniform(-.06, .06), .85), .042, 12, 8, M=M @ T(x, .16, 0)) for x in (-2.0, .75, 3.2) for q in range(-1, 2)]; r.mk('果', fr, 'inkred', 50)
    r.mk('长桌椅', wd, 'oak', 34); r.mk('桌布', li, 'sheet', 60, recalc=False); r.mk('桌旗', cl, 'carpet', 60, recalc=False); r.mk('银盘', si, 'silver', 40); r.mk('餐具铜器', br, 'brass', 40); r.mk('桌烛', wx, 'wax', 40); r.mk('桌烛火', fl, 'flame', 60, recalc=False)
    # 东西壁炉：一边燃着，一边冷
    for sx in (-1, 1):
        st, go, M = MB(), MB(), T(sx * X, -54.1, z) @ Rz(-Q * sx); [cbox(st, (k * 1.35, -.42, .95), (.42, .84, 1.9), .03, M) for k in (-1, 1)]; [shaft(st, M @ T(k * 1.35, -.92, 0), 0, 1.95, .12, .34) for k in (-1, 1)]; cbox(st, (0, -.50, 2.12), (3.5, 1.06, .36), .04, M); cbox(st, (0, -.52, 2.36), (3.7, 1.16, .12), .04, M); prism(st, [(-1.6, 2.4), (-.75, 5.4), (.75, 5.4), (1.6, 2.4)], -.86, 0, M); emblem(go, M @ T(0, -.92, 3.5), .42, .05); cbox(st, (0, -.5, .06), (3.3, 1.5, .12), .03, M); r.mk('壁炉', st, 'trim', 36); r.mk('壁炉徽', go, 'gold', 40); bx = MB(); box(bx, (0, -.04, 1.0), (2.3, .06, 1.95), M); r.mk('炉膛', bx, 'soot')
        lg, em, ir = MB(auto=True, seed=3), MB(), MB(); [cyl(lg, M @ Vector((-.7 + rg.uniform(-.1, .1), -.35 - .16 * k, .24 + .10 * (k % 2))), M @ Vector((.7 + rg.uniform(-.1, .1), -.35 - .16 * k + rg.uniform(-.1, .1), .24 + .10 * (k % 2))), .075, 10) for k in range(4)]; [cbox(ir, (k * .55, -.55, .20), (.05, .9, .05), .01, M) for k in (-1, 1)]; r.mk('柴', lg, 'char' if sx > 0 else 'oak', 34); r.mk('柴架', ir, 'iron', 34)
        if sx > 0 and not back: fire(em, M @ T(0, -.55, .26), 1.75, 1.15, 3); r.mk('炉火', em, 'fire', 60, recalc=False); r.lights.append(('hearth', M @ Vector((0, -.95, .75)), 1.0))
    # 西侧：备餐长案、碗柜、酒桶（单侧内容，翻面后到东侧）
    sw, sl, sj, sh_, sb = MB(auto=True, seed=12), MB(), MB(), MB(), MB(); Ms = T(-8.95, -57.6, z) @ Rz(Q); table(sw, Ms, 4.4, .95, .84, 3); [jar(sj, Ms @ T(-1.9 + .27 * k, .12 * (-1) ** k, .84), .10 + .02 * (k % 3), .26 + .05 * (k % 2), k) for k in range(5)]; [lathe(sb, [(0, .012 + .022 * k), (.10, .012 + .022 * k), (.145, .026 + .022 * k), (.15, .032 + .022 * k), (.10, .022 + .022 * k), (0, .020 + .022 * k)], 24, Ms @ T(x, .05, .84)) for x in (.1, .55) for k in range(7)]; [ball(sl, (1.15 + .34 * k, .05 * (-1) ** k, .93), .17, 18, 10, (1.0, .62, .52), Ms) for k in range(3)]
    drape(sh_, Ms @ Vector((-2.22, -.49, .845)), Ms @ Vector((2.22, -.49, .845)), .62, 15, .035, 5); ogrid(sh_, lambda u, v: Ms @ Vector(((u - .5) * 4.44, (v - .5) * .98, .846)), 24, 6)
    for k, (bx_, bs_) in enumerate(((-9.35, 52.6), (-8.65, 52.35), (-9.3, 53.35))): barrel(sw, sb, T(bx_, -bs_, z), .34, .92)
    r.mk('备餐案', sw, 'oak', 34); r.mk('备餐面包', sl, 'bread', 60); r.mk('备餐罐', sj, 'clay' if 'clay' in m else 'tomb', 60); r.mk('备餐布', sh_, 'sheet', 60, recalc=False); r.mk('备餐盘箍', sb, 'brass', 40); standing_candles(r, T(-6.9, -60.6, z) @ Rz(.4), 1.75, 5, 1.1); standing_candles(r, T(6.9, -60.6, z) @ Rz(-.4), 1.75, 5, .8)
    wp = MB(auto=True, seed=8); mp = MB()
    def wains(x0, y0, x1, y1, n_):
        a, b_ = Vector((x0, y0, 0)), Vector((x1, y1, 0)); d_ = (b_ - a); L_ = d_.length; W_ = Matrix(((d_.x / L_, -d_.y / L_, 0, a.x), (d_.y / L_, d_.x / L_, 0, a.y), (0, 0, 1, z), (0, 0, 0, 1))); cbox(wp, (L_ / 2, -.03, 1.0), (L_, .05, 2.0), .004, W_); cbox(wp, (L_ / 2, -.07, 2.06), (L_, .16, .12), .02, W_); cbox(wp, (L_ / 2, -.06, .12), (L_, .10, .24), .015, W_)
        for k in range(n_ + 1): cbox(wp, (L_ * k / n_, -.07, 1.08), (.10, .08, 1.86), .012, W_)
        for k in range(n_): w_ = L_ / n_ - .24; sweep(wp, [W_ @ Vector((L_ * (k + .5) / n_ + p, -.06, 1.30 + q)) for p, q in arch2d(w_, w_ * .72, 8)], W_.to_3x3() @ Vector((0, 1, 0)), bar_profile(.05, .06), out=W_ @ Vector((L_ * (k + .5) / n_, -.06, 1.30)))
    for sx in (-1, 1): wains(*((1.55, -s1 + .02, X, -s1 + .02) if sx > 0 else (-X, -s1 + .02, -1.55, -s1 + .02)), 9); wains(*((X, -s0 - .02, 1.55, -s0 - .02) if sx > 0 else (-1.55, -s0 - .02, -X, -s0 - .02)), 9)
    wains(X - .02, -s1, X - .02, -56.1, 6); wains(X - .02, -52.1, X - .02, -s0, 6); wains(-X + .02, -s0, -X + .02, -52.1, 6); wains(-X + .02, -56.1, -X + .02, -s1, 6); r.mk('护墙板', wp, 'oakZ', 34); cl, me, gd = MB(), MB(), MB()
    for sx in (-1, 1):
        for x in (3.0, 6.4): M = T(sx * x, -s1 + .12, z + 7.6 + (.9 if x < 4 else 0)) @ Rz(math.pi); banner(cl, me, M, 1.15, 4.4, int(x) + sx); emblem(gd, M @ T(0, -.09, -1.9), .30, .02)
    for sx in (-1, 1):
        for s_ in (51.0, 57.2): M = T(sx * (X - .14), -s_, z + 6.2) @ Rz(-Q * sx); banner(cl, me, M, 1.05, 3.5, int(s_) + sx); emblem(gd, M @ T(0, -.09, -1.5), .26, .02)
    r.mk('挂旗', cl, 'velvet', 60, recalc=False); r.mk('旗杆', me, 'brass', 40); r.mk('旗徽', gd, 'gold', 40); [hung_ring(r, T(0, -s_, z + 4.3), 1.15, 12, 7.56 if s_ < 55 else 7.4, .9) for s_ in (50.2, 58.0)]
    cp = MB(); carpet_run(cp, [(0, -s0, z), (0, -46.7, z), (1.0, -47.3, z), (2.7, -48.2, z), (3.15, -49.8, z), (3.15, -58.6, z), (2.7, -60.0, z), (1.0, -60.9, z), (0, -61.5, z), (0, -s1, z)], 1.6, seed=9, folds=.25); r.mk('圣毯', cp, 'carpet', 60, recalc=False); rule_sign(r, T(1.95, -46.75, z) @ Rz(math.pi + .5), ['席间不语', '不立主位后', '银针勿露'], 3); return r


def r05(m, mode='front'):
    """授课厅：架在杂役院上空的一座桥屋，两面长窗，黑板成对"""
    r = Room('R05', '授课厅', m); z, s0, s1, X = 8.0, 63.0, 78.0, 6.0; H, zr = 4.7, 9.3; ws = [64.9, 67.7, 70.5, 73.3, 76.1]; wins = [(s_, 1.25, 3.2, 1.5, 1.3) for s_ in ws]
    shell(r, -X, X, s0, s1, z, H, {'N': [(0, 0, DS, DW, DR_)], 'S': [(0, 0, DS, DW, DR_)], 'E': wins, 'W': wins}, tops={k: [(X + .5, z + H), (0, z + zr), (-X - .5, z + H)] for k in 'NS'}); door_trim(r, s0, z, face=-1); door_trim(r, s1, z, face=1); thresh(r, s1, z)
    [window_bank(r, sd, X + .22, ws, z, 1.5, 1.25, 3.2, 1.3, 'glassC', 2, .07, .22) for sd in (-1, 1)]; timber_roof(r, -X, X, s0, s1, z + H, z + zr, 5); f = MB(auto=True, seed=4); n = 34
    for k in range(n): y = -(s0 + (s1 - s0) * (k + .5) / n); rg = random.Random(k); xs = sorted([-X, X] + [rg.uniform(-5, 5) for _ in range(3)]); [cbox(f, ((a + b) / 2, y, z - .03 + rg.uniform(-.004, .004)), (b - a - .008, (s1 - s0) / n - .008, .06), .006) for a, b in zip(xs, xs[1:]) if b - a > .1]
    r.mk('木地板', f, 'oak', 30); b = MB(); box(b, (0, -(s0 + s1) / 2, z - .32), (2 * X + 1, s1 - s0 + 1, .5)); r.mk('地面基层', b, 'dark'); wd, pa, bk, br = MB(auto=True, seed=6), MB(), MB(), MB(); rg = random.Random(4)
    for i in range(5):
        for sx in (-1, 1):
            for q in (0, 1):
                M = T(sx * (1.95 + q * 2.05), -(65.9 + i * 1.75), z) @ Rz(math.pi + rg.uniform(-.03, .03)) @ Rz(math.pi); cbox(wd, (0, 0, .72), (1.75, .48, .05), .012, M @ Rx(A(7))); [cbox(wd, (k * .80, .02, .36), (.06, .40, .72), .012, M) for k in (-1, 1)]; cbox(wd, (0, -.18, .42), (1.6, .03, .40), .008, M); cbox(wd, (0, .58, .44), (1.7, .28, .045), .012, M); [cbox(wd, (k * .74, .58, .22), (.06, .24, .44), .012, M) for k in (-1, 1)]
                for k in (-1, 1):
                    if rg.random() < .75: box(pa, (k * .40, 0, .765), (.24, .31, .008 + .02 * rg.random()), M @ Rx(A(7)) @ Rz(rg.uniform(-.3, .3) * .2))
                    if rg.random() < .35: cbox(br, (k * .40 + .24, .08, .80), (.16, .12, .08), .01, M)
    # 讲台、讲案、成对黑板、书架
    cbox(wd, (0, -76.45, z + .09), (9.6, 2.6, .18), .02); M = T(-1.95, -76.0, z + .18); cbox(wd, (0, 0, .50), (1.5, .62, 1.0), .03, M); cbox(wd, (0, .02, 1.04), (1.7, .78, .07), .015, M @ Rx(A(6))); [cbox(wd, (k * .46, .33, .52), (.5, .03, .62), .012, M) for k in (-.8, .8)]; books(bk, pa, M @ T(-.5, 0, 1.08), 3, 5); box(pa, (.12, .04, 1.09), (.5, .36, .03), M @ Rx(A(6))); cbox(br, (.48, .02, 1.12), (.30, .05, .04), .008, M @ Rx(A(6)))
    for sx in (-1, 1):
        sl, ck = MB(), MB(); B = T(sx * 3.55, -s1 + .06, z + 1.95) @ Rz(math.pi); cbox(sl, (0, 0, 0), (2.9, .05, 1.55), .004, B); r.mk('黑板', sl, 'slate', 30); [cbox(wd, (0, -.03, zz), (3.06, .09, .09), .012, B) for zz in (-.80, .80)]; [cbox(wd, (q * 1.49, -.03, 0), (.09, .09, 1.6), .012, B) for q in (-1, 1)]; cbox(wd, (0, -.10, -.84), (2.7, .13, .03), .006, B); cyl(ck, B @ Vector((.5, -.12, -.815)), B @ Vector((.59, -.11, -.815)), .009, 8); r.mk('红粉笔', ck, 'inkred', 40)
        for k, t in enumerate(('圆者无始', '亦无终', '行满一周', '左右相易')):
            o = r.text('板书', t, .27, 'chalk', B @ T(-.45 if k % 2 == 0 else -.20, -.031, .50 - .34 * k) @ Rx(Q) @ Rz(A(1.2 * (-1) ** k)), .0006, 'kai')
            if sx > 0: o.matrix_world = B @ S(-1, 1, 1) @ B.inverted() @ o.matrix_world
        sh = T(sx * 3.9, -s0 - .22, z); [cbox(wd, (q * 1.45, 0, 1.45), (.07, .40, 2.9), .01, sh) for q in (-1, 0, 1)]; [cbox(wd, (0, 0, .10 + .55 * q), (2.95, .40, .05), .01, sh) for q in range(6)]; cbox(wd, (0, .19, 1.45), (2.95, .02, 2.9), .004, sh); [shelf_books(bk, pa, sh @ T(c_, -.04, .125 + .55 * q), 1.32, int(q * 7 + sx + c_ * 10)) for q in range(5) for c_ in (-.725, .725)]
    ge = MB(); emblem(ge, T(0, -s1 + .10, z + 5.35) @ Rz(math.pi), .62, .07); r.mk('门上徽', ge, 'gold', 40); r.mk('课桌椅', wd, 'oak', 34); r.mk('书', bk, 'leather', 30); r.mk('纸页', pa, 'paper', 30); r.mk('铜镇纸经匣', br, 'brass', 40); [hung_ring(r, T(0, -s_, z + 3.7), .80, 8, 4.28, .5) for s_ in (67.2, 72.4)]; standing_candles(r, T(-4.3, -75.9, z + .18), 1.5, 4, .9)
    cp = MB(); carpet_run(cp, [(0, -s0, z), (0, -75.1, z)], 1.5, seed=5, folds=.25); carpet_run(cp, [(0, -75.2, z + .18), (0, -s1, z + .18)], 1.5, seed=6, folds=.1); r.mk('圣毯', cp, 'carpet', 60, recalc=False); rule_sign(r, T(1.35, -64.1, z) @ Rz(math.pi + .5), ['先生未坐勿坐', '粉笔勿触', '左板勿读'], 3); return r


def r07(m, mode='front'):
    """大楼梯间：一整圈的大螺旋。正面顺时针下，反面逆时针下，抬头就知道在哪一面"""
    r = Room('R07', '大楼梯间', m); z, c, R = 8.0, (0, -124.5), 5.5; H = 15.6; wins = [(Q + A(a), 1.05, zz, zz + 2.2, .95) for a, zz in ((75, 9.6), (130, 8.2), (180, 9.6), (-130, 8.2), (-75, 9.6), (100, 2.4), (180, 2.4), (-100, 2.4))]
    w = MB(); round_wall(w, *c, R, R + .5, -.3, H, [(Q, DW, -.3, DS, DR_), (Q, DW, z, z + DS, DR_)] + wins); r.mk('圆墙', w, 'wallU', 34); door_trim(r, 119.0, 0, face=-1); door_trim(r, 119.0, z, face=-1)
    for a, ww, sl, sp, rs in wins: window(r, T(c[0] + (R + .22) * math.cos(a), c[1] + (R + .22) * math.sin(a), 0) @ Rz(a - Q), ww, sl, sp, rs, 'glassV', 2, .06, .2)
    pf = dome_prof(R, H - .2, 4.6, .9); d = MB(); revolve(d, c, pf, 84); r.mk('穹顶', d, 'web', 80, recalc=False); t = MB()
    for k in range(8): a = A(22.5 + 45 * k); merid(t, c, pf, a, .26, .32); shaft(t, T(c[0] + (R - .1) * math.cos(a), c[1] + (R - .1) * math.sin(a), 0), z + 1.2, H - .18, .12, .4, basez=False)
    lathe(t, [(.8, pf[-1][1] - .1), (1.05, pf[-1][1] - .14), (1.1, pf[-1][1] + .6), (.8, pf[-1][1] + .6), (.8, pf[-1][1] - .1)], 40, T(*c, 0)); lathe(t, [(R - .02, H - .5), (R - .16, H - .46), (R - .2, H - .36), (R - .12, H - .26), (R - .02, H - .22), (R - .02, H - .5)], 84, T(*c, 0)); r.mk('穹肋', t, 'trim', 40)
    f = MB(); ringslabs(f, *c, [0.0001, .7, 1.5, 2.4, 3.4, 4.4, R + .1], 0, .95, seed=5); r.mk('地面石板', f, 'floor', 30); b = MB(); disc(b, *c, R + .4, -.6, -.1); r.mk('地面基层', b, 'dark'); r0, LA = 2.45, A(21)
    # 上平台（北侧）与螺旋
    n = 14; arc = lambda rr, a0, a1: [(c[0] + rr * math.cos(a0 + (a1 - a0) * i / n), c[1] + rr * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]; b = MB(); plate(b, arc(R + .02, Q - LA, Q + LA) + list(reversed(arc(r0, Q - LA, Q + LA))), z - .34, z); r.mk('上平台', b, 'trim', 34); spiral(r, c, r0, R + .02, z, 0, Q - LA, Q - TAU + LA, 45, carpet=(3.05, 4.75))
    rb = MB(); helix(rb, c, [(r0 - .10, .92), (r0 + .14, .92), (r0 + .16, .99), (r0 + .06, 1.07), (r0 - .04, 1.07), (r0 - .12, .99)], Q + LA, Q - LA, z, z, 16); [lathe(rb, [(.055, 0), (.062, .12), (.034, .18), (.032, .68), (.05, .74), (.062, .84), (.062, .94)], 10, T(c[0] + (r0 + .02) * math.cos(Q + LA - 2 * LA * (k + .5) / 6), c[1] + (r0 + .02) * math.sin(Q + LA - 2 * LA * (k + .5) / 6), z)) for k in range(6)]; a = Q + LA; rail(rb, (c[0] + (r0 + .1) * math.cos(a), c[1] + (r0 + .1) * math.sin(a), z), (c[0] + (R - .1) * math.cos(a), c[1] + (R - .1) * math.sin(a), z), 1.0); r.mk('平台栏', rb, 'trim', 38)
    cp = MB(); carpet_ring(cp, *c, 3.05, 4.75, z, Q - LA, Q + LA * .35, 14); r.mk('圣毯', cp, 'carpet', 60, recalc=False); g, wx, fl, ir = MB(), MB(), MB(), MB(); zc = 6.4
    mobius(g, T(c[0], c[1], zc) @ Rx(A(14)), 1.25, .42, .035); chain(ir, (c[0], c[1], zc + 3.0), (c[0], c[1], pf[-1][1]), .16, .014)
    for k in range(3): a = A(90 + 120 * k); p = T(c[0], c[1], zc) @ Rx(A(14)) @ Vector((1.25 * math.cos(a), 1.25 * math.sin(a), 0)); chain(ir, p, (c[0], c[1], zc + 3.0), .10, .009)
    for k in range(16): a = TAU * k / 16; p = T(c[0], c[1], zc) @ Rx(A(14)) @ Vector((1.25 * math.cos(a), 1.25 * math.sin(a), 0)); e = .21 * abs(math.sin(a / 2)); lathe(g, [(.012, .0), (.05, .03), (.055, .05), (.02, .05)], 10, T(p.x, p.y, p.z + e + .02)); wax_candle(wx, fl, T(p.x, p.y, p.z + e + .07), .17, .022, True, 1.1)
    r.lights.append(('chand', Vector((c[0], c[1], zc + .75)), 2.6)); r.mk('莫比乌斯灯', g, 'gold', 50); r.mk('灯链', ir, 'iron', 40); r.mk('灯蜡', wx, 'wax', 40); r.mk('灯火', fl, 'flame', 60, recalc=False); g = MB(); lathe(g, [(1.5, .004), (1.58, .004), (1.58, .012), (1.5, .012), (1.5, .004)], 72, T(*c, 0)); r.mk('地心铜圈', g, 'brass', 40)
    [torch(r, T(c[0] + (R - .02) * math.cos(a), c[1] + (R - .02) * math.sin(a), zz) @ Rz(a - Q)) for a, zz in ((Q - A(60), 8.4), (Q - A(150), 6.0), (Q - A(215), 4.6), (Q - A(300), 2.4))]; sedan(r, T(-.2, -127.9, 0) @ Rz(Q + .15)); rule_sign(r, T(1.75, -120.6, 0) @ Rz(math.pi + .4), ['靠外侧而行', '中途不停步', '勿回望来处'], 3); return r
