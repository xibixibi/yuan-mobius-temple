# 上层：寝殿、净足所、长楼梯间、餐厅、授课厅、圣堂、大楼梯间
from style import *

Q = math.pi / 2
MW = lambda x, s_, z: T(x, -s_, z) @ Rz(Q)      # 贴在东西墙上的东西：局部 x 朝北


def thresh(r, s_, z, w=DW, mat='floor'):
    mb = MB(auto=True, seed=int(s_ * 10)); slabs(mb, -w / 2 - .02, w / 2 + .02, -s_ - 1.0, -s_, z, .9, .5, seed=int(s_)); r.mk('门槛石', mb, mat, 30); b_ = MB(); cbox(b_, (0, -s_ - .5, z - .20), (w + .3, 1.04, .26), .01); r.mk('门槛基层', b_, 'dark')


def door(r, s_, z, south=1, deg=100, w=DW, sp=DS, rs=DR_, mat='oakZ', only=None, x=0.0):
    """双开拱门扇，贴着 s_ 处的墙"""
    for side in (-1, 1):
        if only and side != only: continue
        wd, ir = MB(auto=True, seed=side + 3), MB(); n = 5; zt = lambda a: sp + arch_z(w, rs, max(-w / 2 + .01, min(w / 2 - .01, side * w / 2 - side * a)))
        for k in range(n):
            a0, a1 = w / 2 * k / n + .004, w / 2 * (k + 1) / n - .004; prism(wd, [(-side * a0, .03), (-side * a0, zt(a0) - .03), (-side * a1, zt(a1) - .03), (-side * a1, .03)], -.035, .035)
        for z0 in (.38, 1.35, 2.25):
            for fy in (-1, 1): cbox(ir, (-side * w * .235, fy * .042, z0), (w * .46, .014, .085), .004); [ball(ir, (-side * (.10 + .19 * q), fy * .050, z0), .017, 8, 5) for q in range(5)]
        for fy in (-1, 1): ring(ir, -side * (w / 2 - .16), 1.12, .075, lambda a, b: Vector((a, fy * .075, b)), (0, 1, 0), .018, .018, 20)
        M = T(x + side * w / 2, -s_, z) @ Rz(math.radians(side * deg * south)); r.mk('门扇', wd, mat, 30, M); r.mk('门铁件', ir, 'iron', 40, M)


def confess(r, M, seed=1):
    """忏悔亭：一处能躲进去的木亭，红帘半掩"""
    w, c, g = MB(auto=True, seed=seed), MB(), MB(); W, H, Dp = 2.3, 2.75, 1.05
    cbox(w, (0, 0, .07), (W + .16, Dp + .16, .14), .02, M); cbox(w, (0, Dp / 2 - .03, H / 2), (W, .06, H), .01, M)
    for x in (-W / 2, -W * .17, W * .17, W / 2): cbox(w, (x, 0, H / 2), (.09, Dp, H), .014, M); cbox(w, (x, -Dp / 2, H / 2), (.13, .13, H), .02, M)
    cbox(w, (0, 0, H), (W + .22, Dp + .22, .12), .03, M); cbox(w, (0, 0, H + .12), (W + .34, Dp + .34, .09), .03, M)
    prism(w, [(-W * .20, H + .16), (0, H + .95), (W * .20, H + .16)], -Dp / 2 - .08, Dp / 2, M)
    for x in (-W * .335, W * .335): sweep(w, [M @ Vector((x + a, -Dp / 2 - .02, 1.95 + b)) for a, b in arch2d(W * .30, .42, 10)], M.to_3x3() @ Vector((0, 1, 0)), bar_profile(.07, .10), out=M @ Vector((x, -Dp / 2, 1.95))); cbox(w, (x, -Dp / 2 - .02, .30), (W * .30, .05, .42), .01, M)
    cbox(w, (0, -Dp / 2 - .01, 1.0), (W * .32, .05, 1.85), .01, M); tracery(w, W * .28, 2.0, 2.28, .34, lambda a, z: M @ Vector((a, -Dp / 2 - .03, z)), M.to_3x3() @ Vector((0, 1, 0)), 2, .03, .05)
    emblem(g, M @ T(0, -Dp / 2 - .07, 1.45), .20, .025)
    drape(c, M @ Vector((-W * .48, -Dp / 2 + .06, 2.28)), M @ Vector((-W * .19, -Dp / 2 + .06, 2.28)), 2.0, 5, .035, seed); drape(c, M @ Vector((W * .34, -Dp / 2 + .06, 2.28)), M @ Vector((W * .48, -Dp / 2 + .06, 2.28)), 2.0, 4, .04, seed + 4)
    r.mk('忏悔亭', w, 'oak', 34); r.mk('忏悔亭帘', c, 'velvet', 60, recalc=False); r.mk('忏悔亭徽', g, 'gold', 40)


def nave_row(r, me, part, XN, s0, B, n, z, sides=(-1, 1), mir=False):
    for i in range(n):
        for sx in sides: r.put(part, me, (S(-1, 1, 1) if (mir and sx < 0) else I4) @ T(XN if mir else sx * XN, -(s0 + B * (i + 1)), z))


def r06(m, mode='front', ruin=None, light_props=True):
    """神位与赐福厅（圣堂）"""
    r = Room('R06', '圣堂', m); back = mode == 'back'; ruin = back if ruin is None else ruin; RUX, RUS = 7.9, 88.4
    z, s0, s1, n, B = 8.0, 79.0, 118.0, 6, 6.5; XN, XO, HC = 5.6, 12.0, 6.2; WT, VS = 16.6, 11.6; RVX, RVY, RVD = 6.9, 4.4, 7.5; XI = XN - .42
    M_side = Rz(Q)
    # 柱、附柱
    mb = MB(); pier(mb, HC, .52, 8, .17, .95, .95, 1); pr = mb.mesh('圣堂_束柱', m['trim'], 40)
    mb = MB(); [shaft(mb, T(-dx, dy, 0), HC + .02, VS, rr, .5) for dy, dx, rr in ((0, .16, .15), (-.25, .05, .10), (.25, .05, .10))]; vs = mb.mesh('圣堂_拱顶附柱', m['trim'], 40)
    for i in range(n + 1):
        for sx in (-1, 1): M = T(sx * XN, -(s0 + B * i), z); r.put('束柱', pr, M); r.put('拱顶附柱', vs, T(sx * XI, -(s0 + B * i), z) @ (I4 if sx > 0 else Rz(math.pi)))
    # 中殿墙（局部 x 0..B 朝北）
    AW, AR_ = B - 1.25, 3.75; CW, CS, CP, CR = 2.5, 10.6, 13.0, 2.35
    low = [(0, HC)] + [(B / 2 + x, HC + q) for x, q in arch2d(AW, AR_, 18)] + [(B, HC), (B, WT), (0, WT)]
    wl = panel('圣堂_中殿墙', low, [opening(B / 2, CS, CP, CW, CR)], .84, M_side, m['wall'])
    mb = MB(); arc = [(0, B / 2 + x, HC + q) for x, q in arch2d(AW, AR_, 18)]; sweep(mb, arc, (1, 0, 0), order_profile(.40), out=(0, B / 2, HC)); ar = mb.mesh('圣堂_连拱线脚', m['trim'], 40); gm = MB(); bead = [(a * .5, b) for a, b in arcpts(0, 0, .034, 0, TAU * .9, 7)]
    for sg in (-1, 1): sweep(gm, [(sg * .30, B / 2 + x * .985, HC + q * .985) for x, q in arch2d(AW + .42, AR_ + .24, 18)], (1, 0, 0), [(a * 1.6, b) for a, b in arcpts(0, 0, .036, 0, TAU * .9, 7)], out=(sg * .30, B / 2, HC)); sweep(gm, [(sg * .43, B / 2 + x, HC + q) for x, q in arch2d(AW + .92, AR_ + .50, 18)], (1, 0, 0), arcpts(0, 0, .030, 0, TAU * .9, 7), out=(sg * .43, B / 2, HC))
    for sg in (-1, 1):
        for a0 in (0, math.pi): sweep(gm, [Vector((-.47, B * k / 78, 9.80 + .075 * math.sin(a0 + TAU * 12 * k / 78))) for k in range(79)], (1, 0, 0), [(-.016, -.013), (.016, -.013), (.016, .013), (-.016, .013)], out=(-.47, 0, 0)) if sg < 0 else None
    for zz in (9.67, 9.93): cbox(gm, (-.455, B / 2, zz), (.04, B, .026), .006)
    gmm = gm.mesh('圣堂_金线', m['gold'], 50); gb = MB()
    for zz in (HC - 1.0, HC - 1.14): band(gb, .52, .17, 8, zz, .055 if zz > HC - 1.1 else .03)
    gbm = gb.mesh('圣堂_柱箍', m['gold'], 50)
    for i in range(n + 1):
        for sx in (-1, 1): r.put('柱箍', gbm, T(sx * XN, -(s0 + B * i), z))
    mb = MB(); sweep(mb, [(-.44, 0, 10.05), (-.44, B, 10.05)], (-1, 0, 0), string_profile(.28, .20))
    # 暗楼小连拱
    for k in range(6):
        cy = B * (k + .5) / 6; sweep(mb, [Vector((-.42, cy + a, HC + 2.85 + 1.02 + b)) for a, b in arch2d(.74, .62, 8)], (1, 0, 0), bar_profile(.07, .16), out=(-.42, cy, HC + 3.87))
    st = mb.mesh('圣堂_腰线', m['trim'], 38)
    mb = MB(); tracery(mb, CW, CS, CP, CR, lambda a, q: Vector((0, B / 2 + a, q)), (1, 0, 0), 2, .12, .30); cw = mb.mesh('圣堂_高窗花格', m['trim'], 40); cp = pane(CW, CS, CP, CR, '圣堂_高窗玻璃', m['glassV'], T(.04, B / 2, 0) @ M_side)
    web, rb = MB(), MB(); rib_vault(web, rb, -XI, XI, 0, B, VS, RVX, RVY, RVD, 0, .9, rp=rib_profile(.44, .50), dp=rib_profile(.32, .40), boss=.38, ribx=(True, False), nt=16, nu=5); vw, vr = web.mesh('圣堂_中殿拱顶', m['web'], 60), rb.mesh('圣堂_中殿拱肋', m['trim'], 40)
    XA = XN + .44; web, rb = MB(), MB(); rib_vault(web, rb, XA, XO, 0, B, HC, 3.1, 3.6, 3.95, 0, 0, rp=rib_profile(.34, .38), dp=rib_profile(.26, .32), boss=.26, ribx=(True, False), nt=14, nu=5); aw, arb = web.mesh('圣堂_侧廊拱顶', m['web'], 60), rb.mesh('圣堂_侧廊拱肋', m['trim'], 40)
    OW, OS, OP, OR = 2.5, 2.3, 5.2, 2.3
    ow = panel('圣堂_侧墙', [(0, -.3), (B, -.3), (B, 11.2), (0, 11.2)], [opening(B / 2, OS, OP, OW, OR)], .5, M_side, m['wall'])
    mb = MB(); tracery(mb, OW, OS, OP, OR, lambda a, q: Vector((0, B / 2 + a, q)), (1, 0, 0), 2, .10, .26); sweep(mb, [(-.25, 0, OS - .35), (-.25, B, OS - .35)], (-1, 0, 0), string_profile(.20, .15)); wt = mb.mesh('圣堂_侧窗花格', m['trim'], 40); wp = pane(OW, OS, OP, OR, '圣堂_侧窗玻璃', m['glassV'], T(.04, B / 2, 0) @ M_side)
    mb = MB(); [shaft(mb, T(-dx, dy, 0), 0, HC, rr, .5) for dy, dx, rr in ((0, .18, .15), (-.25, .06, .11), (.25, .06, .11))]; cbox(mb, (-.16, 0, .22), (.34, 1.0, .44), .03); rp_ = mb.mesh('圣堂_侧廊附柱', m['trim'], 40)
    for i in range(n):
        y = -(s0 + B * (i + 1))
        r.put('中殿拱顶', vw, T(0, y, z)); r.put('中殿拱肋', vr, T(0, y, z))
        for sx in (-1, 1):
            mi = I4 if sx > 0 else S(-1, 1, 1); gone = ruin and sx > 0 and i in (1,)
            r.put('中殿墙', wl, T(sx * XN, y, z)); r.put('连拱线脚', ar, T(sx * XN, y, z)); r.put('金线', gmm, mi @ T(XN, y, z)); r.put('腰线', st, mi @ T(XN, y, z)); r.put('高窗花格', cw, T(sx * XN, y, z)); r.put('高窗玻璃', cp, mi @ T(XN, y, z))
            r.put('侧廊拱顶', aw, mi @ T(0, y, z)); r.put('侧廊拱肋', arb, mi @ T(0, y, z)); r.put('侧墙', ow, T(sx * (XO + .25), y, z)); r.put('侧窗花格', wt, mi @ T(XO + .25, y, z)); r.put('侧窗玻璃', wp, mi @ T(XO + .25, y, z)); r.put('侧廊附柱', rp_, mi @ T(XO, y, z))
            if i == 0: r.put('侧廊附柱', rp_, mi @ T(XO, -s0, z))
    # 南端：玫瑰窗、四联窗、轴线门
    RR, RZ = 4.15, 13.25; LX = (-3.63, -1.21, 1.21, 3.63); LW, LS, LP, LR = 2.06, 4.7, 7.2, 1.85
    cir = [(RR * math.cos(TAU * k / 72), RZ + RR * math.sin(TAU * k / 72)) for k in range(72)]
    dr = [(-XO - .5, -.3), (-DW / 2, -.3)] + [(a, DS + b) for a, b in arch2d(DW, DR_, 16)] + [(DW / 2, -.3), (XO + .5, -.3), (XO + .5, 11.2), (XN + .5, 11.2), (XN + .5, 20.0), (-XN - .5, 20.0), (-XN - .5, 11.2), (-XO - .5, 11.2)]
    r.put('南墙', panel('圣堂_南墙', dr, [cir] + [opening(x, LS, LP, LW, LR) for x in LX] + [opening(sx * 8.9, 3.2, 5.6, 2.0, 1.9) for sx in (-1, 1)], .5, T(0, -s1 - .25, z), m['wall']))
    e3 = lambda x, q: Vector((x, -s1 - .12, z + q)); mb = MB(); rose(mb, RR, lambda a, b: e3(a, RZ + b), (0, -1, 0), 12, .15, .42)
    for x in LX: tracery(mb, LW, LS, LP, LR, lambda a, q, x=x: e3(x + a, q), (0, -1, 0), 2, .10, .30)
    for sx in (-1, 1): tracery(mb, 2.0, 3.2, 5.6, 1.9, lambda a, q, sx=sx: e3(sx * 8.9 + a, q), (0, -1, 0), 2, .10, .28)
    ga = arch2d(10.6, 8.2, 26); sweep(mb, [Vector((-5.3, -s1, z + 4.3))] + [Vector((x, -s1, z + 9.9 + q)) for x, q in ga] + [Vector((5.3, -s1, z + 4.3))], (0, -1, 0), order_profile(.40), out=(0, -s1, z + 9.9)); sweep(mb, [(-5.5, -s1, z + 4.35), (5.5, -s1, z + 4.35)], (0, 1, 0), string_profile(.32, .28)); r.mk('玫瑰窗花格', mb, 'trim', 40)
    gl = kit.MB(); gl.add([(RR * math.cos(TAU * k / 72), -s1 - .30, z + RZ + RR * math.sin(TAU * k / 72)) for k in range(72)], [tuple(range(72))]); r.put('玫瑰窗玻璃', gl.mesh('圣堂_玫瑰窗玻璃', m_rose('玫瑰', 0, z + RZ, RR, 3.4, back), recalc=False))
    for x in LX: r.put('联窗玻璃', pane(LW, LS, LP, LR, '圣堂_联窗玻璃', m['glassS'], T(x, -s1 - .30, z)))
    for sx in (-1, 1): r.put('侧端窗玻璃', pane(2.0, 3.2, 5.6, 1.9, '圣堂_侧端窗玻璃', m['glassV'], T(sx * 8.9, -s1 - .30, z)))
    # 北端：门与唱诗台
    nr = [(-XO - .5, -.3), (-DW / 2, -.3)] + [(a, DS + b) for a, b in arch2d(DW, DR_, 16)] + [(DW / 2, -.3), (XO + .5, -.3), (XO + .5, 11.2), (XN + .5, 11.2), (XN + .5, 20.0), (-XN - .5, 20.0), (-XN - .5, 11.2), (-XO - .5, 11.2)]
    nc = [(2.6 * math.cos(TAU * k / 60), 14.2 + 2.6 * math.sin(TAU * k / 60)) for k in range(60)]; r.put('北墙', panel('圣堂_北墙', nr, [nc], .5, T(0, -s0 + .25, z), m['wall'])); mb = MB(); n3 = lambda a, b: Vector((a, -s0 + .12, z + 14.2 + b)); rose(mb, 2.6, n3, (0, 1, 0), 8, .13, .36); r.mk('北圆窗花格', mb, 'trim', 40)
    gl = kit.MB(); gl.add([(2.6 * math.cos(TAU * k / 60), -s0 + .30, z + 14.2 + 2.6 * math.sin(TAU * k / 60)) for k in range(60)], [tuple(range(60))]); r.put('北圆窗玻璃', gl.mesh('圣堂_北圆窗玻璃', m['glassM'], recalc=False))
    door_trim(r, s0, z, face=-1); door_trim(r, s1, z, face=1); door(r, s0 + .02, z, 1, 104); door(r, s1 - .02, z, -1, 8 if not back else 60); thresh(r, s0 - 1, z); thresh(r, s1, z)
    # 台阶、祭台、神座、背屏
    sd = 107.0; mb = MB()
    for i in range(6): cbox(mb, (0, -(sd + i * .36 + 114.9) / 2, z + .175 * (i + .5)), (10.3, 114.9 - sd - i * .36, .175), .015)
    r.mk('祭台基座', mb, 'trim', 34); zd = z + 1.05
    mb = MB(auto=True, seed=4); slabs(mb, -5.1, 5.1, -114.85, -109.2, zd + .012, 1.1, .9, seed=14, th=.03); r.mk('祭台地面', mb, 'floor', 30)
    mb = MB(); cbox(mb, (0, -110.9, zd + .08), (3.2, 1.5, .16), .02); cbox(mb, (0, -110.9, zd + .56), (2.5, .95, .80), .02); cbox(mb, (0, -110.9, zd + 1.02), (3.0, 1.25, .12), .03)
    for k in range(5): sweep(mb, [Vector((-1.0 + .5 * k + a, -110.41, zd + .58 + b)) for a, b in arch2d(.40, .30, 8)], (0, 1, 0), bar_profile(.05, .08), out=(-1.0 + .5 * k, -110.41, zd + .58))
    ty = -113.5
    for i in range(3): cbox(mb, (0, ty, zd + .09 + .18 * i), (3.0 - .5 * i, 2.1 - .36 * i, .18), .015)
    zt = zd + .54; cbox(mb, (0, ty + .05, zt + .26), (1.15, .85, .52), .02); cbox(mb, (0, ty - .36, zt + 1.35), (1.2, .18, 2.7), .02); [cbox(mb, (sx * .60, ty + .05, zt + .46), (.16, .90, .92), .02) for sx in (-1, 1)]
    prism(mb, [(-.62, 2.68), (0, 3.6), (.62, 2.68)], ty - .45, ty - .27, T(0, 0, zt)); r.mk('祭台神座', mb, 'trim', 38)
    g = MB(); emblem(g, T(0, ty - .22, zt + 2.15), .34, .05)
    sb = MB(); cbox(sb, (0, -115.25, z + 2.2), (10.2, .42, 4.4), .02)
    for k in range(8):
        cx = -4.45 + k * 1.271
        if abs(cx) < .9: continue
        sweep(sb, [Vector((cx - .46, -114.98, zd + .5))] + [Vector((cx + a, -114.98, zd + 2.0 + b)) for a, b in arch2d(.92, .85, 10)] + [Vector((cx + .46, -114.98, zd + .5))], (0, 1, 0), bar_profile(.09, .14), out=(cx, -114.98, zd + 2.0)); prism(sb, [(cx - .5, 2.95), (cx, 3.95), (cx + .5, 2.95)], -115.02, -114.92, T(0, 0, zd))
    for sx in (-1, 1): shaft(sb, T(sx * 5.1, -115.2, z), 0, 5.0, .16, .4); lathe(sb, [(.24, 5.0), (.26, 5.15), (.03, 6.6), (.07, 6.7), (0, 6.85)], 8, T(sx * 5.1, -115.2, z))
    r.mk('背屏', sb, 'trim', 38); r.mk('神座徽记', g, 'gold', 40)
    # 地面
    mb = MB(); sk = (lambda x, y: (x - 8.4) ** 2 + (y + 88.6) ** 2 < 1.6) if ruin else None; slabs(mb, -XO, XO, -s1, -s0, z, 1.15, .88, seed=6, skip=sk, tilt=(lambda x, y: max(0, 1 - math.hypot(x - 8.4, y + 88.6) / 3.2)) if ruin else None); r.mk('地面石板', mb, 'floor', 30); mb = MB(); box(mb, (0, -(s0 + s1) / 2, z - .36), (2 * XO + 1, s1 - s0 + 1, .5)); r.mk('地面基层', mb, 'dark')
    # 圣毯：门口到神座
    cp_ = MB(); carpet_run(cp_, [(0, -s0 + .4, z), (0, -sd + .25, z)], 2.9, seed=5, folds=.55 if not back else 1.0); pts = [(0, -sd + .02, z)]
    for i in range(6): pts += [(0, -(sd + i * .36) + .006, z + .175 * i + .002), (0, -(sd + i * .36) + .004, z + .175 * (i + 1)), (0, -(sd + (i + 1) * .36) + .01, z + .175 * (i + 1))]
    vs_ = []; nx = 8; L = [0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + math.dist(a, b))
    for p in pts: vs_ += [(-1.45 + 2.9 * j / nx, p[1] + .022, p[2] + .024) for j in range(nx + 1)]
    cp_.add(vs_, [(i * (nx + 1) + j, i * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j) for i in range(len(pts) - 1) for j in range(nx)], [[(j / nx, L[i]), ((j + 1) / nx, L[i]), ((j + 1) / nx, L[i + 1]), (j / nx, L[i + 1])] for i in range(len(pts) - 1) for j in range(nx)])
    carpet_run(cp_, [(0, -109.0, zd + .004), (0, -110.2, zd + .004)], 2.9, seed=6, folds=.2)
    q = z + .004; carpet_run(cp_, [(1.30, -103.2, q), (6.0, -103.2, q), (7.15, -103.7, q), (7.7, -104.9, q), (7.7, -114.3, q), (7.1, -115.8, q), (5.6, -116.75, q), (1.6, -116.85, q), (.4, -117.3, q), (0, -118.0, q)], 1.4, seed=7, folds=.22)      # 支毯：绕祭台东侧到背屏后的小门
    r.mk('圣毯', cp_, 'carpet', 60, recalc=False)
    # 长椅
    rg = random.Random(8); mb = MB(auto=True, seed=2); pew(mb, I4, 3.0); pw = mb.mesh('圣堂_长椅', m['oak'], 34)
    for i in range(11):
        if i == 5: continue      # 横过道：寻神者从这里横穿红毯
        for sx in (-1, 1):
            s_ = 85.2 + i * 1.58; M = T(sx * 3.35, -s_, z) @ Rz(math.pi + rg.uniform(-.015, .015))
            if ruin and sx > 0 and i in (2, 3): M = T(sx * 3.55, -s_ + .2, z + .42) @ Rz(math.pi + rg.uniform(-.5, .5)) @ Rx(-1.45) if back else M
            if ruin and sx > 0 and i in (0, 1): continue      # 倒柱砸掉的两排
            r.put('长椅', pw, M)
    # 灯烛旗
    if light_props:
        for i in range(6):
            for sx in (-1, 1): hung_ring(r, T(sx * (XN - 1.05), -(s0 + B * (i + .5)), z + 5.3 + .25 * (i % 2)), .78, 8, 10.34 - .25 * (i % 2), .42)
        for i in (0, 2, 4):
            for sx in (-1, 1): hung_ring(r, T(sx * 8.9, -(s0 + B * (i + .5)), z + 4.4), .62, 8, 3.65, .28)
        for sx in (-1, 1): standing_candles(r, T(sx * 2.15, -106.2, z) @ Rz(.3), 1.75, 5); standing_candles(r, T(sx * 3.3, -110.6, zd) @ Rz(1), 1.9, 5); standing_candles(r, T(1.95 if sx > 0 else -1.95, -87.0 if sx > 0 else -84.3, z), 1.6, 4, .8)
        wx, fl = MB(), MB()
        for i in range(1, 6):
            for sx in (-1, 1): candle_cluster(wx, fl, T(sx * (XN - 1.0), -(s0 + B * i) + .1, z) @ Rz(Q * sx), 10, .50, 10 * i + sx, .48); r.lights.append(('cluster', Vector((sx * (XN - 1.1), -(s0 + B * i) + .1, z + .62)), .8))
        for sx in (-1, 1): candle_cluster(wx, fl, T(sx * 1.05, -110.9, zd + 1.08), 7, .30, 60 + sx, .42); candle_cluster(wx, fl, T(sx * 2.6, -107.6, z + .35), 12, .55, 70 + sx, .5); r.lights.append(('cluster', Vector((sx * 2.6, -107.5, z + 1.1)), 1.6))
        r.mk('烛丛蜡', wx, 'wax', 40); r.mk('烛丛火', fl, 'flame', 60, recalc=False)
        cl, me, gd = MB(), MB(), MB()
        for i in range(1, 6):
            for sx in (-1, 1): M = T(sx * (XI - .40), -(s0 + B * i), z + 9.7) @ Rz(sx * -Q); banner(cl, me, M, .95, 4.4, i * 3 + sx); emblem(gd, M @ T(0, -.085, -2.1), .24, .02)
        r.mk('挂旗', cl, 'velvet', 60, recalc=False); r.mk('旗杆', me, 'brass', 40); r.mk('旗徽', gd, 'gold', 40)
    # 藏点、仪轨牌
    for sx, s_ in ((-1, 92.0), (1, 98.5), (-1, 105.0)): confess(r, T(sx * 11.25, -s_, z) @ Rz(-Q * sx), int(s_))
    rule_sign(r, T(2.28, -84.45, z) @ Rz(math.pi + .72), ['离堂须倒行', '烛下不停步', '神影勿踏'] if back else (['入堂者足不离毯', '钟鸣则止步', '柱石勿扶', '灯白勿视'] if ruin else ['入堂者足不离毯', '钟鸣则止步', '灯白勿视']), 1 if back else (2 if ruin else 3), dark=1 if (back or ruin) else 0)
    if ruin:
        rk = MB()
        def heap(cx, cs, n_, rad, hh, big, sd_):
            q_ = random.Random(sd_)
            for k in range(n_): rk.cur = q_.random(); a, q = q_.random() * TAU, q_.random() ** .75 * rad; sz = big * q_.uniform(.10, 1.0) ** 1.6 + .035; rock(rk, T(cx + q * math.cos(a), -cs + q * math.sin(a), z + sz * .18 + hh * max(0, 1 - q / rad) ** 1.4 * q_.random()), sz, k + sd_ * 100)
        heap(6.4, 86.1, 70, 2.0, .6, .40, 1); heap(2.75, 85.9, 34, 1.15, .05, .17, 2); heap(9.4, 88.0, 40, 1.9, .9, .55, 3); heap(5.6, 84.6, 26, 1.0, .10, .30, 6); from parts import fallen_column; dm = MB(); fallen_column(dm, T(3.75, -86.75, z + .50) @ Rz(math.pi - .22), 2.5, .45, .075, 8, 3); fallen_column(dm, T(8.8, -86.9, z + .50) @ Rz(1.2) @ Ry(-.12), 1.9, .45, .075, 8, 5, 2)
        if back: heap(-7.0, 95.5, 70, 2.6, .8, .55, 4); heap(-3.6, 88.2, 30, 1.2, .1, .22, 5); fallen_column(dm, T(-6.1, -93.2, z + .52) @ Rz(1.35), 2.8, .45, .075, 8, 9)
        r.mk('碎石', rk, 'rock', 30); r.mk('倒柱', dm, 'rock', 38)
    return r
