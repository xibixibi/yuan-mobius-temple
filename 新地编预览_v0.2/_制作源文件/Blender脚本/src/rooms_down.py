# 下层：中枢大厅、厨房、石阶间、杂役院、奉献库、水闸室、暗渠、墓窖
from rooms_up import *


def pol(c, rr, a): return (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a))


def blind_door(r, M, w=DW, sp=DS, rs=DR_):
    """和真门成对的假门：同样的门套，里面是砌死的石头"""
    mb = MB(); sweep(mb, [M @ Vector((-w / 2, 0, 0))] + [M @ Vector((a, 0, sp + b)) for a, b in arch2d(w, rs, 16)] + [M @ Vector((w / 2, 0, 0))], M.to_3x3() @ Vector((0, 1, 0)), order_profile(.34), out=M @ Vector((0, 0, sp))); r.mk('假门套', mb, 'trim', 40)


def r08(m, mode='front'):
    """中枢大厅：一个圆。当中立仪轨钟，八根柱分出内圈亮、外圈暗"""
    r = Room('R08', '中枢大厅', m); z, c, R = 0.0, (0, -105.5), 12.5; back = mode == 'back'; Rc = 7.2; ZS, ZT = 3.0, 4.2
    w = MB(); round_wall(w, *c, R, R + .5, -.3, ZT + .3, [(Q, DW, -.3, DS, DR_), (-Q, DW, -.3, DS, DR_)]); r.mk('圆墙', w, 'wallU', 34); door_trim(r, 93.0, 0, face=-1); door_trim(r, 118.0, 0, face=1); thresh(r, 92.0, 0); thresh(r, 118.0, 0)
    # 先锁后开：大楼梯下口的门，闩在大厅这一侧
    door(r, 118.46, 0, -1, 100 if back else 0); wb, ib = MB(auto=True, seed=7), MB()
    if back: cbox(wb, (1.62, -117.40, .62), (.12, .16, 2.1), .015, T(0, 0, 0) @ T(1.62, -117.4, 0) @ Rx(.10) @ T(-1.62, 117.4, 0))
    else: cbox(wb, (0, -118.335, 1.16), (2.02, .10, .17), .015)
    for x in (-.82, -.24, .24, .82): cbox(ib, (x, -118.395, 1.11), (.07, .05, .30), .006); cbox(ib, (x, -118.275, 1.11), (.07, .016, .30), .006); cbox(ib, (x, -118.335, 1.055), (.07, .13, .018), .004)
    if not back: r.mk('门闩', wb, 'oak', 30); r.mk('门闩铁托', ib, 'iron', 40)
    pr = MB(); pier(pr, ZS, .34, 8, .115, .62, .62, 0, leaves=12); pm = pr.mesh('中枢大厅_束柱', m['trim'], 40); angs = [A(22.5 + 45 * k) for k in range(8)]; [r.put('束柱', pm, T(*pol(c, Rc, a), 0)) for a in angs]
    iw = MB(); aw = TAU * Rc / 8 - .95; round_wall(iw, *c, Rc - .30, Rc + .30, ZS, 5.35, [(A(45 * k), aw, ZS, ZS, 2.05) for k in range(8)]); r.mk('圈拱墙', iw, 'wallU', 34); t = MB()
    for k in range(8):
        a0 = A(45 * k)
        for rr, sg in ((Rc - .31, -1), (Rc + .31, 1)):
            pts = [Vector((*pol(c, rr, a0 + x / Rc), ZS + q)) for x, q in arch2d(aw, 2.05, 14)]; prev = None
            for p, q in zip(pts, pts[1:]): beam(t, p, q, .12, .12, .0, up=(math.cos(a0), math.sin(a0), 0.01))
    pd = dome_prof(Rc - .28, 5.3, 1.95, 1.35, 20); d = MB(); revolve(d, c, pd, 96); r.mk('中央浅穹', d, 'web', 80, recalc=False)
    for k in range(16): merid(t, c, pd, A(22.5 * k), .20, .24)
    lathe(t, [(1.25, pd[-1][1] - .16), (1.6, pd[-1][1] - .20), (1.65, pd[-1][1] + .04), (1.25, pd[-1][1] + .05), (1.25, pd[-1][1] - .16)], 64, T(*c, 0)); lathe(t, [(Rc - .29, 5.16), (Rc - .48, 5.20), (Rc - .52, 5.30), (Rc - .42, 5.40), (Rc - .29, 5.42), (Rc - .29, 5.16)], 96, T(*c, 0))
    sp = (R + Rc + .3) / 2; hw = (R - Rc - .3) / 2; ann = [(sp + x, ZT + q) for x, q in arch2d(2 * hw, 2.35, 12)]; d = MB(); revolve(d, c, ann, 128); r.mk('外圈拱顶', d, 'web', 80, recalc=False)
    for a in angs: merid(t, c, ann, a, .26, .30); shaft(t, T(*pol(c, R - .10, a), 0), 0, ZT + .05, .15, .42); shaft(t, T(*pol(c, Rc + .52, a), 0), ZS + .05, ZT + .05, .10, .30, basez=False)
    lathe(t, [(R - .01, 0), (R - .12, 0), (R - .12, .36), (R - .05, .46), (R - .01, .46), (R - .01, 0)], 128, T(*c, 0), Q + .10, Q + math.pi - .10); lathe(t, [(R - .01, 0), (R - .12, 0), (R - .12, .36), (R - .05, .46), (R - .01, .46), (R - .01, 0)], 128, T(*c, 0), -Q + .10, Q - .10); r.mk('肋与线脚', t, 'trim', 40)
    f = MB(); ringslabs(f, *c, [2.3, 3.3, 4.3, 5.3, 6.3, 7.3, 8.4, 9.5, 10.6, 11.6, R + .1], 0, 1.15, seed=7); r.mk('地面石板', f, 'floor', 30); b = MB(); disc(b, *c, R + .4, -.6, -.1); r.mk('地面基层', b, 'dark'); g = MB()
    for rr in (3.3, 6.3): lathe(g, [(rr - .035, .004), (rr + .035, .004), (rr + .035, .011), (rr - .035, .011), (rr - .035, .004)], 128, T(*c, 0))
    for k in range(12): a = A(30 * k); p, q = pol(c, 3.45, a), pol(c, 6.15 if k % 3 else 6.2, a); beam(g, (*p, .006), (*q, .006), .05 if k % 3 else .10, .010)
    r.mk('地面铜线', g, 'brass', 40)
    # 仪轨钟
    st = MB(); lathe(st, [(0, 0), (2.28, 0), (2.28, .16), (2.0, .19), (2.0, .34), (1.6, .37), (1.6, .52), (0, .52)], 64, T(*c, 0)); cbox(st, (c[0], c[1], .86), (1.5, .72, .70), .04); cbox(st, (c[0], c[1], 1.25), (1.75, .95, .12), .04); lathe(st, [(.30, 1.3), (.34, 1.36), (.22, 1.44), (.18, 1.62)], 20, T(*c, 0)); r.mk('钟座', st, 'trim', 36); g = MB(); hc, RC = 3.22, 1.62; N = (0, 1, 0); to3 = lambda a, b: Vector((c[0] + a, c[1], hc + b))
    ring(g, 0, 0, RC, to3, N, .12, .26, 96); ring(g, 0, 0, RC * .80, to3, N, .045, .16, 96); ring(g, 0, 0, RC * .30, to3, N, .05, .14, 48)
    for k in range(60): a = A(6 * k); big = k % 5 == 0; p, q = to3(RC * (.83 if big else .90) * math.cos(a), RC * (.83 if big else .90) * math.sin(a)), to3(RC * .97 * math.cos(a), RC * .97 * math.sin(a)); beam(g, p, q, .10 if big else .05, .05 if big else .02, up=(0, 1, 0))
    for k in range(12): a = A(30 * k); beam(g, to3(RC * .31 * math.cos(a), RC * .31 * math.sin(a)), to3(RC * .80 * math.cos(a), RC * .80 * math.sin(a)), .10, .022, up=(0, 1, 0))
    mobius(g, T(c[0], c[1], hc) @ Rx(Q), RC * .555, .20, .028); r.mk('仪轨钟', g, 'brass', 40); h = MB(); ha = A(90 - 62)
    for sy in (-1, 1): v = lambda l, o: Vector((c[0] + l * math.cos(ha) - o * math.sin(ha), c[1] + sy * .17, hc + l * math.sin(ha) + o * math.cos(ha))); P = [v(-.34, 0), v(-.05, -.07), v(RC * .62, -.035), v(RC * .70, -.10), v(RC * .90, 0), v(RC * .70, .10), v(RC * .62, .035), v(-.05, .07)]; h.add(P + [p + Vector((0, .02 * sy, 0)) for p in P], [tuple(range(8)), tuple(range(15, 7, -1))] + [(i, 8 + i, 8 + (i + 1) % 8, (i + 1) % 8) for i in range(8)]); lathe(h, [(0, -.03), (.10, -.03), (.12, 0), (.08, .05), (0, .06)], 20, T(c[0], c[1] + sy * .17, hc) @ Rx(-sy * Q))
    r.mk('钟针', h, 'gold', 40); wx, fl = MB(), MB()
    for k in range(12): a = A(30 * k); p = pol(c, 1.82, a); wax_candle(wx, fl, T(*p, .36), .20 + .14 * ((k * 5) % 3), .035, not (back and k % 3), 1.2)
    [candle_cluster(wx, fl, T(*pol(c, 2.75, A(a)), 0), 9, .36, k, .40) for k, a in enumerate((35, 145, 215, 325))]; [r.lights.append(('cluster', Vector((*pol(c, 2.7, A(a)), .75)), 1.6)) for a in (35, 145, 215, 325)]; r.mk('钟烛', wx, 'wax', 40); r.mk('钟烛火', fl, 'flame', 60, recalc=False)
    [r.lights.append(('candle', Vector((*pol(c, 2.1, A(a)), .95)), 1.2)) for a in (0, 90, 180, 270)]; hung_ring(r, T(c[0], c[1], 5.75), 2.6, 20, .14, 1.8)
    # 外圈：灯龛（西）、长桌（东北）、告示（东南）、油壶、假门
    a = A(180); lamp_shrine(r, T(*pol(c, R - 1.02, a), 0) @ Rz(a - Q), 1.0); wd, pa, go, cl = MB(auto=True, seed=4), MB(), MB(), MB(); a = A(0); M = T(*pol(c, R - .85, a), 0) @ Rz(a - Q); table(wd, M, 3.4, .95, .80, 3); [cbox(wd, (-1.1 + .73 * k, -.40, .64), (.66, .12, .20), .01, M) for k in range(4)]; [ball(go, (-1.1 + .73 * k, -.475, .64), .022, 10, 6, M=M) for k in range(4)]; rg = random.Random(2)
    [box(pa, (rg.uniform(-1.5, 1.5), rg.uniform(-.3, .3), .802 + .002 * q), (.22, .31, .002), M @ T(0, 0, 0) @ Rz(0)) for q in range(14)]; books(wd, pa, M @ T(1.35, .12, .80), 4, 8); cbox(wd, (0, .42, 2.05), (2.6, .07, 1.5), .012, M); [box(pa, (-1.0 + .42 * q, .372, 2.05 + .36 * (0 if q % 2 else 1) - .18), (.30, .006, .42), M) for q in range(6)]
    for aa in (45, 135, 225, 315):
        a = A(aa); M = T(*pol(c, R - .04, a), 0) @ Rz(a - Q); blind_door(r, M); dm = MB(auto=True, seed=aa); n = 5
        for k in range(n): x0, x1 = -DW / 2 + DW * k / n + .006, -DW / 2 + DW * (k + 1) / n - .006; prism(dm, [(x0, 0), (x0, DS + arch_z(DW, DR_, max(-1.09, x0))), ((x0 + x1) / 2, DS + arch_z(DW, DR_, (x0 + x1) / 2)), (x1, DS + arch_z(DW, DR_, min(1.09, x1))), (x1, 0)], -.02, .05, M)
        r.mk('封死的门', dm, 'oakZ', 30); ir = MB(); [cbox(ir, (0, -.045, zz), (DW * .94, .016, .09), .004, M) for zz in (.5, 1.5, 2.4)]; beam(ir, M @ Vector((-1.0, -.09, .9)), M @ Vector((1.0, -.09, 1.9)), .10, .05, .01); beam(ir, M @ Vector((-1.0, -.10, 1.9)), M @ Vector((1.0, -.10, .9)), .10, .05, .01); r.mk('门铁件', ir, 'iron', 40)
    oil = MB(); [jar(oil, T(*pol(c, R - .6 - .28 * (q % 2), A(68 + 3.2 * q)), 0), .17, .42 + .06 * (q % 3), q) for q in range(5)]; r.mk('油壶', oil, 'clay', 40); r.mk('长桌告示', wd, 'oak', 34); r.mk('总表残页', pa, 'paper', 30); r.mk('桌钮', go, 'brass', 40); me, gd = MB(), MB()
    for k in range(8): a = A(45 * k); M = T(*pol(c, Rc - .34, a + A(22.5)), 5.2) @ Rz(a + A(22.5) - Q); banner(cl, me, M, .62, 1.9, k)
    r.mk('挂旗', cl, 'velvet', 60, recalc=False); r.mk('旗杆', me, 'brass', 40); [torch(r, T(*pol(c, R - .02, A(q)), 2.2) @ Rz(A(q) - Q)) for q in (22.5 + 8, 157.5 - 8, 202.5 + 8, 337.5 - 8)]
    cp = MB(); carpet_run(cp, [(0, -93.0, 0), (0, -101.6, 0)], 1.9, seed=3, folds=.3); carpet_run(cp, [(0, -109.4, 0), (0, -118.0, 0)], 1.9, seed=4, folds=.3); carpet_ring(cp, *c, 2.55, 4.15, .004, A(90), A(450), 120); r.mk('圣毯', cp, 'carpet', 60, recalc=False); rule_sign(r, T(1.95, -115.2, 0) @ Rz(.45), ['绕钟只许顺行', '钟响须止步', '主位不可坐'], 3); return r


def r11(m, mode='front'):
    """杂役院：头顶是授课厅的桥屋，露天半边晾着床单，灯一过全是影子"""
    r = Room('R11', '杂役院', m); s0, s1, sm = 68.0, 92.0, 79.0; X, X2 = 16.0, 12.0; H = 6.6; rg = random.Random(5)
    nw = panel('杂役院_北墙', [(-X - .5, -.3), (-DW / 2, -.3)] + [(a, DS + b) for a, b in arch2d(DW, DR_, 16)] + [(DW / 2, -.3), (X + .5, -.3), (X + .5, H), (-X - .5, H)], [opening(sx * 11.2, 1.1, 2.1, 1.1, .8) for sx in (-1, 1)], .5, T(0, -s0 + .25, 0), m['wall']); r.put('北墙', nw); door_trim(r, s0, 0, face=-1)
    for sx in (-1, 1): r.put('侧墙', panel('杂役院_侧墙', [(-sm - .5, -.3), (-s0 + .5, -.3), (-s0 + .5, H), (-sm - .5, H)], [opening(-73.5, 0, 2.2, 1.6, .9)], .5, T(sx * (X + .25), 0, 0) @ Rz(Q), m['wall']))
    # 南侧拱廊进圣堂底层
    A5 = [(-9.6, 4.0), (-4.8, 4.0), (0, 4.0), (4.8, 4.0), (9.6, 4.0)]; out = [(-X - .5, -.3)]
    t = MB()
    for cx, w in A5: out += [(cx - w / 2, -.3)] + [(cx + a, 2.6 + b) for a, b in arch2d(w, 2.6, 14)] + [(cx + w / 2, -.3)]; sweep(t, [Vector((cx - w / 2, -sm + .55, 0))] + [Vector((cx + a, -sm + .55, 2.6 + b)) for a, b in arch2d(w, 2.6, 14)] + [Vector((cx + w / 2, -sm + .55, 0))], (0, 1, 0), order_profile(.36), out=(cx, -sm + .55, 2.6))
    r.put('拱廊墙', panel('杂役院_拱廊墙', out + [(X + .5, -.3), (X + .5, 7.3), (-X - .5, 7.3)], [], .9, T(0, -sm + .10, 0), m['wall'])); sweep(t, [(-X, -sm + .55, 6.2), (X, -sm + .55, 6.2)], (0, 1, 0), string_profile(.3, .22)); r.mk('拱廊线脚', t, 'trim', 38)
    # 圣堂底层：矮柱与拱顶
    xs = [-12, -7.2, -2.4, 2.4, 7.2, 12]; ys = [79.4, 83.6, 87.8, 92.0]; web, rb = MB(), MB()
    for a, b in zip(xs, xs[1:]):
        for p, q in zip(ys, ys[1:]): rib_vault(web, rb, a, b, -q, -p, 3.3, 2.9, 2.6, 3.4, 0, 0, rp=rib_profile(.34, .36), dp=rib_profile(.26, .30), boss=.2, nt=10, nu=4)
    r.mk('底层拱顶', web, 'web', 60); r.mk('底层拱肋', rb, 'trim', 40); [column(r, x, s_, 0, 3.32, .36) for x in xs[1:-1] for s_ in ys[1:-1]]; shell(r, -X2, X2, sm + .4, s1, 0, 6.9, {'N': [(0, -1, 6.5, 23.9, .05)], 'S': [(0, 0, DS, DW, DR_)]}); door_trim(r, s1, 0, face=1)
    # 桥墩与桥底大拱
    bp = MB()
    for s_ in (70.4, 76.4):
        for sx in (-1, 1): cbox(bp, (sx * 5.6, -s_, 2.1), (1.5, 1.3, 4.2), .05); cbox(bp, (sx * 5.6, -s_, .3), (1.8, 1.6, .6), .05)
        arch_rib(bp, -4.85, 4.85, s_, 4.2, 3.0, 1.0, .55, 18)
    for sx in (-1, 1): sweep(bp, [Vector((sx * 5.6, -70.4 - .65, 4.2))] + [Vector((sx * 5.6, -73.4 + y, 4.2 + q)) for y, q in reversed(arch2d(4.7, 2.2, 12))] + [Vector((sx * 5.6, -76.4 + .65, 4.2))], (1, 0, 0), rib_profile(.9, .5), out=(sx * 5.6, -73.4, 4.2))
    r.mk('桥墩', bp, 'wallN', 36)
    # 地面：露天铺石，雨水坑
    f = MB(auto=True, seed=3); slabs(f, -X, X, -sm + .5, -s0, 0, .62, .48, seed=52, jit=.016, tilt=lambda x, y: .45); r.mk('院子铺石', f, 'cobble', 30); f = MB(auto=True, seed=3); slabs(f, -X2 - .4, X2 + .4, -s1, -sm + .5, 0, 1.0, .8, seed=53); r.mk('底层石板', f, 'floorW', 30); b = MB(); box(b, (0, -(s0 + sm) / 2, -.38), (2 * X + 1, sm - s0 + 1, .5)); box(b, (0, -(sm + s1) / 2, -.38), (2 * X2 + 1, s1 - sm + 1, .5)); r.mk('地面基层', b, 'dark')
    # 东：晾衣场
    ps, rp, sh, pg = MB(auto=True, seed=2), MB(), MB(), MB()
    for x in (7.4, 15.2):
        for s_ in (70.2, 72.4, 74.6): lathe(ps, [(.07, 0), (.06, 2.6), (.05, 2.75), (0, 2.8)], 10, T(x, -s_, 0)); cbox(ps, (0, 0, 2.55), (.09, .5, .08), .01, T(x, -s_, 0))
    for li_, s_ in enumerate((70.2, 72.4, 74.6)):
        n = 24; pts = [(7.4 + 7.8 * k / n, -s_, 2.60 - .30 * math.sin(math.pi * k / n)) for k in range(n + 1)]; [cyl(rp, p, q, .010, 6) for p, q in zip(pts, pts[1:])]; x = 7.7 + .3 * li_
        while x < 14.6:
            w_ = rg.uniform(1.25, 2.0)
            if x + w_ > 15.0: break
            zt = lambda q: 2.60 - .30 * math.sin(math.pi * (q - 7.4) / 7.8); drape(sh, (x, -s_, zt(x + w_ / 2)), (x + w_, -s_, zt(x + w_ / 2)), rg.uniform(1.7, 2.15), rg.uniform(2.5, 4.5), .055, int(x * 10), sag=.06, wind=(.0, rg.uniform(-.22, .22), 0)); [cbox(pg, (x + q * w_, -s_, zt(x + w_ / 2) + .02), (.025, .05, .10), .004) for q in (.04, .5, .96)]; x += w_ + rg.uniform(.12, .55)
    r.mk('晾衣杆', ps, 'pale', 34); r.mk('晾衣绳', rp, 'rope', 40); r.mk('床单', sh, 'sheet', 60, recalc=False); r.mk('木夹', pg, 'pale', 30)
    # 西：水井、管事房门脸、板车、桶箱；东墙工具棚
    st, wd, ir, wt = MB(auto=True, seed=4), MB(auto=True, seed=5), MB(), kit.MB(); M = T(-10.6, -73.2, 0)
    for k in range(4):
        for q in range(12): a0, a1 = TAU * (q + .5 * (k % 2)) / 12 + .02, TAU * (q + 1 + .5 * (k % 2)) / 12 - .02; st.cur = rg.random(); lathe(st, [(.72, .22 * k + .01), (1.02, .22 * k + .01), (1.02, .22 * k + .21), (.72, .22 * k + .21), (.72, .22 * k + .01)], 3, M, a0, a1)
    lathe(st, [(.68, .90), (1.08, .90), (1.08, 1.0), (.68, 1.0), (.68, .90)], 32, M); wt.add([(M.translation.x + .74 * math.cos(TAU * q / 32), M.translation.y + .74 * math.sin(TAU * q / 32), .35) for q in range(32)], [tuple(range(32))]); [cbox(wd, (sx * .98, 0, 1.55), (.14, .14, 2.9), .02, M) for sx in (-1, 1)]; cyl(wd, M @ Vector((-1.0, 0, 2.2)), M @ Vector((1.0, 0, 2.2)), .10, 14); [beam(wd, M @ Vector((-1.3, sy * .85, 2.72)), M @ Vector((1.3, sy * .85, 2.72)), .08, .08) for sy in (-1, 1)]
    for sy in (-1, 1):
        for k in range(8): x = -1.3 + 2.6 * (k + .5) / 8; beam(wd, M @ Vector((x, sy * 1.0, 2.62)), M @ Vector((x, 0, 3.42)), .32, .035)
    cyl(ir, M @ Vector((0, 0, 2.1)), M @ Vector((0, 0, 1.25)), .014, 8); barrel(wd, ir, M @ T(0, 0, .98), .16, .28); [barrel(wd, ir, T(x, -s_, 0) @ Rz(x), q, h) for x, s_, q, h in ((-14.9, 69.3, .36, .98), (-14.1, 69.1, .34, .92), (-14.7, 70.2, .33, .9), (-7.4, 78.0, .36, .98), (13.9, 77.6, .34, .95), (14.8, 77.2, .36, 1.0))]; [crate(wd, T(x, -s_, zz) @ Rz(q), a, b_, h, int(x * 3)) for x, s_, zz, q, a, b_, h in ((-13.0, 69.2, 0, .2, .9, .7, .6), (-13.1, 69.25, .62, -.15, .7, .6, .5), (-8.6, 78.0, 0, .1, .9, .7, .62), (12.6, 77.7, 0, -.2, .95, .7, .66))]
    C = T(-12.6, -76.2, 0) @ Rz(.5); cbox(wd, (0, 0, .78), (1.2, 2.1, .08), .01, C); [cbox(wd, (sx * .60, 0, .98), (.05, 2.1, .36), .01, C) for sx in (-1, 1)]; [beam(wd, C @ Vector((sx * .45, -1.0, .74)), C @ Vector((sx * .42, -2.5, .62)), .07, .07) for sx in (-1, 1)]
    for sx in (-1, 1):
        W = C @ T(sx * .74, .1, .56) @ Ry(Q); lathe(wd, [(.48, -.04), (.56, -.04), (.56, .04), (.48, .04), (.48, -.04)], 32, W); lathe(ir, [(.56, -.045), (.575, -.045), (.575, .045), (.56, .045), (.56, -.045)], 32, W); lathe(wd, [(0, -.09), (.09, -.09), (.09, .09), (0, .09)], 12, W); [beam(wd, W @ Vector((.07 * math.cos(a), .07 * math.sin(a), 0)), W @ Vector((.49 * math.cos(a), .49 * math.sin(a), 0)), .045, .045) for a in [TAU * k / 8 for k in range(8)]]
    hy = MB(); [drape(hy, C @ Vector((-.55 + .28 * k, -.9, 1.28 + .05 * (k % 2))), C @ Vector((-.35 + .28 * k, .95, 1.28)), .42, 7, .05, k) for k in range(4)]; ball(hy, (0, 0, 1.02), .6, 24, 14, (.95, 1.55, .55), C); r.mk('干草', hy, 'herb', 60, recalc=False)
    for sx in (-1, 1):
        # 两侧披檐
        for k in range(26): y = -(s0 + .2 + 10.3 * (k + .5) / 26); wd.cur = rg.random(); beam(wd, (sx * (X + .1), y, 4.35), (sx * (X - 2.3), y, 3.25), .37, .035)
        [beam(wd, (sx * (X - 2.2), -s_, 0), (sx * (X - 2.2), -s_, 3.15), .16, .16, .02, up=(0, 1, 0)) for s_ in (68.6, 71.9, 75.2, 78.4)]; beam(wd, (sx * (X - 2.2), -s0 - .1, 3.2), (sx * (X - 2.2), -78.6, 3.2), .18, .20, .02)
    for k in range(5): beam(wd, (X - .35, -70.0 - .42 * k, .05), (X - .12, -70.0 - .42 * k, 1.9), .05, .05); cbox(ir, (X - .33, -70.0 - .42 * k, .14), (.05, .26, .30), .01)
    r.mk('井与铺石', st, 'rock', 30); r.mk('木作', wd, 'pale', 34); r.mk('铁件', ir, 'iron', 40); r.put('井水', wt.mesh('杂役院_井水', m['water'], recalc=False)); gl = MB()
    for sx in (-1, 1): window(r, T(sx * 11.2, -s0 + .2, 0), 1.1, 1.1, 2.1, .8, 'glassG', 2, .06, .16, '房窗')
    r.lights += [('chand', Vector((-11.2, -s0 + 1.0, 1.9)), .5)]; lm, lg = MB(), MB()
    for p in ((12.0, -72.72, 1.45), (-2.6, -69.2, 1.2), (-8.9, -72.0, 0.0)): lantern_prop(lm, lg, T(*p), .62 if p[2] == 0 else .5)
    cbox(st2 := MB(), (-2.6, -69.2, .6), (.5, .5, 1.2), .03); lathe(st2, [(.17, 0), (.17, .10), (.08, .16), (.065, 1.34), (.12, 1.40), (.12, 1.45), (0, 1.45)], 14, T(12.0, -72.72, 0)); r.mk('灯墩', st2, 'trim', 30); r.mk('提灯', lm, 'brass', 40); r.mk('提灯火', lg, 'flameBig', 60); r.lights += [('lamp', Vector((12.0, -72.80, 1.72)), 1.5), ('lamp', Vector((-2.6, -69.2, 1.5)), .5), ('lamp', Vector((-8.9, -72.0, .55)), .5)]
    [torch(r, T(x, -s_, 2.3) @ Rz(q)) for x, s_, q in ((-1.75, s0 + .02, 0), (1.75, s0 + .02, 0))]; [hung_ring(r, T(x, -85.7, 3.6), .7, 8, .96, .5) for x in (-4.8, 0, 4.8)]
    rule_sign(r, T(1.95, -89.6, 0) @ Rz(.4), ['床单不可落地', '见影即停', '铁器不出院'], 3); return r


def r10(m, mode='front'):
    """石阶间：一口螺旋梯井，上通厨房，下到墓窖；底层小厅旁是值房"""
    r = Room('R10', '石阶间', m); c, R, ro = (0, -60.5), 2.4, 2.8; rin = .34; w = MB(); round_wall(w, *c, R, ro, -.62, 6.9, [(Q, 1.7, 3.2 - .30, 3.2 + 2.1, 1.1), (-Q, 1.8, -.62, 2.1, 1.1)]); r.mk('梯井墙', w, 'wallU', 34)
    d = MB(); pf = dome_prof(R, 6.0, 1.3); revolve(d, c, pf, 48); r.mk('井顶', d, 'web', 80, recalc=False); LA = A(20); nw = MB(); lathe(nw, [(rin, -5.5), (rin, 6.6)], 24, T(*c, 0)); [lathe(nw, [(rin, zz - .06), (rin + .07, zz - .04), (rin + .07, zz + .04), (rin, zz + .06)], 24, T(*c, 0)) for zz in (-4.4, -1.0, 1.0, 4.2)]; r.mk('梯心柱', nw, 'trim', 40)
    spiral(r, c, rin - .02, R + .03, 3.2, 0, Q - LA, -Q + LA, 16, rail_=False, th=.16); spiral(r, c, rin - .02, R + .03, 0, -5.5, -Q - LA, -Q - TAU + LA, 28, rail_=False, th=.16); n = 10; arc = lambda rr, a0, a1: [(c[0] + rr * math.cos(a0 + (a1 - a0) * i / n), c[1] + rr * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]; b = MB()
    for am, zz in ((Q, 3.2), (-Q, 0)): plate(b, arc(R + .03, am - LA, am + LA) + list(reversed(arc(rin - .02, am - LA, am + LA))), zz - .25, zz)
    r.mk('梯台', b, 'trim', 34); thresh(r, 57.0, 3.2, 1.75); thresh(r, 62.8, 0, 1.85); rp = MB()
    helix(rp, c, [(R - .10, .95), (R - .07, .95), (R - .07, .99), (R - .10, .99)], Q - LA, -Q + LA, 3.2, 0, 40); r.mk('绳扶手', rp, 'rope', 40)
    s0, s1, X = 63.9, 67.0, 4.2; shell(r, -X, X, s0, s1, 0, 4.3, {'N': [(0, 0, 2.1, 1.8, 1.1)], 'S': [(0, 0, DS, DW, DR_)]}); door_trim(r, s0, 0, 1.8, 2.1, 1.1, -1); door_trim(r, s1, 0, face=1); thresh(r, s1, 0); web, rb = MB(), MB(); xs = [-X, -1.4, 1.4, X]
    for a, b_ in zip(xs, xs[1:]): rib_vault(web, rb, a, b_, -s1, -s0, 2.35, 1.5, 1.65, 1.8, 0, 0, rp=rib_profile(.24, .26), dp=rib_profile(.18, .22), boss=.14, nt=10, nu=4)
    r.mk('小厅拱顶', web, 'web', 60); r.mk('小厅拱肋', rb, 'trim', 40); f = MB(auto=True, seed=8); slabs(f, -X, X, -s1, -s0, 0, .8, .65, seed=61); r.mk('地面石板', f, 'floorW', 30); b = MB(); box(b, (0, -(s0 + s1) / 2, -.38), (2 * X + 1, s1 - s0 + 1, .5)); r.mk('地面基层', b, 'dark')
    # 值房：西侧隔板，内有床铺名册
    wd, ir, pa, li = MB(auto=True, seed=6), MB(), MB(), MB()
    for k in range(6): y = -s0 - .16 - .345 * k; wd.cur = wd.rg.random(); cbox(wd, (-2.1, y, .55 if 2 <= k <= 5 else 1.2), (.05, .33, 1.1 if 2 <= k <= 5 else 2.4), .006)      # 南头留一米的口子进值房
    cbox(wd, (-2.1, -66.02, 1.2), (.11, .09, 2.4), .01)
    cbox(wd, (-2.1, -65.28, 1.13), (.30, 1.38, .06), .01); cbox(wd, (-2.1, -65.45, 2.42), (.12, 3.1, .12), .02); table(wd, T(-3.56, -66.4, 0), 1.08, .7, .76); box(pa, (-3.3, -66.4, .765), (.34, .26, .02)); cbox(wd, (-3.4, -64.5, .34), (1.5, .75, .10), .02); drape(li, (-4.1, -64.85, .46), (-2.7, -64.85, .46), .32, 5, .03, 3); ball(li, (-3.4, -64.5, .44), .3, 18, 10, (2.2, 1.1, .35)); [cbox(wd, (-4.08, -65.5, 1.3 + .4 * k), (.2, 1.0, .04), .006) for k in range(2)]; [cbox(ir, (-4.0, -65.2 - .16 * k, 1.16), (.02, .03, .22), .004) for k in range(5)]
    [cyl(ir, (2.9 + .12 * k, -66.75, .0), (3.0 + .10 * k, -66.95, 1.7), .016, 8) for k in range(4)]; r.mk('值房木作', wd, 'oak', 34); r.mk('铁钎', ir, 'iron', 40); r.mk('领用单', pa, 'paper', 30); r.mk('铺盖', li, 'brown', 60); torch(r, T(2.2, -s0 - .02, 1.9) @ Rz(0)); rule_sign(r, T(1.75, -64.6, 0) @ Rz(.35), ['贴壁而下', '过值房噤声', '灯绳勿触'], 3); torch(r, T(-2.2 + .13, -66.98, 2.1) @ Rz(math.pi)); [torch(r, T(*pol(c, R - .02, A(q)), zz) @ Rz(A(q) - Q)) for q, zz in ((200, 4.6), (10, 3.3), (215, -1.6), (60, -3.2))]; return r


def r09(m, mode='front'):
    """厨房：餐厅正下方。两口大灶，一口烧着，一口冷的能躲人"""
    r = Room('R09', '厨房', m); z, s0, s1, X = 3.2, 46.0, 57.0, 8.0; H = 3.95; back = mode == 'back'; rg = random.Random(9); shell(r, -X, X, s0, s1, z, H, {'N': [(0, 0, DS, DW, 1.4)], 'S': [(0, 0, 2.1, 1.7, 1.1)]}); door_trim(r, s0, z, DW, DS, 1.4, -1); door_trim(r, s1, z, 1.7, 2.1, 1.1, 1); WX, WS = (6.3, 7.9), (47.2, 51.7)
    wd = MB(auto=True, seed=3)
    for k in range(11): y = -(s0 + .5 + (s1 - s0 - 1) * k / 10); sp = [(-X, X)] if not (WS[0] - .1 < -y < WS[1] + .1) else [(-WX[0] + .05, WX[0] - .05)]; [beam(wd, (a, y, z + H - .18), (b, y, z + H - .18), .26, .34, .03) for a, b in sp]
    for x in (-3.2, 3.2):
        beam(wd, (x, -s0, z + H - .50), (x, -s1, z + H - .50), .34, .34, .04)
        for s_ in (49.5, 53.5): cbox(wd, (x, -s_, z + (H - .66) / 2), (.30, .30, H - .66), .04); [beam(wd, (x, -s_, z + H - 1.5), (x, -s_ + sg * .85, z + H - .62), .16, .20, .02, up=(1, 0, 0)) for sg in (-1, 1)]
    pl = MB(auto=True, seed=8)
    for x0, x1, a0, a1 in ((-X, -WX[1], s0, s1), (-WX[0], WX[0], s0, s1), (WX[1], X, s0, s1), (-WX[1], -WX[0], WS[1], s1), (WX[0], WX[1], WS[1], s1), (-WX[1], -WX[0], s0, WS[0]), (WX[0], WX[1], s0, WS[0])):
        n = max(1, int((x1 - x0) / .30)); [(setattr(pl, 'cur', pl.rg.random()), cbox(pl, (x0 + (x1 - x0) * (k + .5) / n, -(a0 + a1) / 2, z + H + .02), ((x1 - x0) / n - .008, a1 - a0, .05), .004)) for k in range(n)]
    r.mk('梁柱', wd, 'beam', 34); r.mk('楼板底', pl, 'beam', 30); f = MB(auto=True, seed=4); slabs(f, -X, X, -s1, -s0, z, .72, .58, seed=91); r.mk('地面砖', f, 'floorK', 30); b = MB(); box(b, (0, -(s0 + s1) / 2, z - .36), (2 * X + 1, s1 - s0 + 1, .5)); r.mk('地面基层', b, 'dark'); thresh(r, 45.0, z)
    for sx in (-1, 1): x0, x1 = sorted((sx * WX[0], sx * WX[1])); flight(r, x0, x1, WS[0], 8.0, 27, 4.8 / 27, .27, mat='trim', soff=.34); sp_ = MB(); pts = [(WS[0], 8.0 - .55), (WS[0], 8.0), (WS[0] + 27 * .27, z), (WS[0] + 27 * .27 - 1.6, z)]; xi = sx * (WX[0] - .02); sp_.add([(xi, -a, q) for a, q in pts] + [(xi - sx * .14, -a, q) for a, q in pts], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)]); r.mk('梯梁', sp_, 'trim', 30)
    sk, cr = MB(), MB(auto=True, seed=2); [crate(cr, T(-7.1 + .1 * k, -54.0 + .9 * k, z + .64 * (k % 2)) @ Rz(.1 * k), 1.0, .8, .62, k) for k in range(3)]; [crate(cr, T(-7.1, -53.2, z + .64 * k) @ Rz(.2 * k), 1.0, .8, .62, k + 4) for k in range(2)]; r.mk('堵梯木箱', cr, 'pale', 30)
    # 南墙两口大灶
    for sx in (-1, 1):
        st, M = MB(), T(sx * 4.15, -s1, z) @ Rz(math.pi); aw = 2.7; [cbox(st, (k * 1.62, -.50, 1.05), (.52, 1.0, 2.1), .03, M) for k in (-1, 1)]; sweep(st, [M @ Vector((-aw / 2, -.95, 1.35))] + [M @ Vector((a, -.95, 1.35 + b)) for a, b in arch2d(aw, .85, 14)] + [M @ Vector((aw / 2, -.95, 1.35))], M.to_3x3() @ Vector((0, 1, 0)), order_profile(.22), out=M @ Vector((0, -.95, 1.35))); prism(st, [(-1.88, 2.22), (-1.2, H), (1.2, H), (1.88, 2.22)], -1.0, 0, M); cbox(st, (0, -.55, 2.24), (3.95, 1.22, .16), .04, M); cbox(st, (0, -.55, .10), (3.4, 1.3, .20), .03, M); r.mk('大灶', st, 'wallN', 36); bx = MB(); box(bx, (0, -.03, 1.2), (2.75, .05, 2.2), M); r.mk('灶膛', bx, 'soot')
        ir, em, lg, cu = MB(), MB(), MB(auto=True, seed=5), MB(); beam(ir, M @ Vector((-1.3, -.55, 1.62)), M @ Vector((1.3, -.55, 1.62)), .05, .05); [chain(ir, M @ Vector((x, -.55, 1.60)), M @ Vector((x, -.55, 1.22)), .09, .008) for x in (-.42, .45)]; [lathe(cu, [(0, 0), (.16, .02), (.27, .12), (.30, .26), (.27, .40), (.30, .44), (.285, .44), (.25, .40), (.27, .26), (0, .10)], 28, M @ T(x, -.55, .80 - .02 * k) @ S(1 - .15 * k, 1 - .15 * k, 1 - .15 * k)) for k, x in enumerate((-.42, .45))]; [cyl(lg, M @ Vector((-.8 + rg.uniform(-.15, .1), -.42 - .13 * k, .27 + .09 * (k % 2))), M @ Vector((.8 + rg.uniform(-.1, .15), -.42 - .13 * k, .27 + .09 * (k % 2))), .065, 10) for k in range(4)]; r.mk('灶铁架', ir, 'iron', 40); r.mk('锅', cu, 'iron', 40); r.mk('柴', lg, 'char', 34)
        if sx > 0 and not back: fire(em, M @ T(0, -.5, .28), 2.0, .85, 5); r.mk('灶火', em, 'fire', 60, recalc=False); r.lights.append(('hearth', M @ Vector((0, -1.05, .75)), .95))
    # 案台、吊锅架、碗柜、罐袋
    wd, cu, br, kn, gr, li, ja = MB(auto=True, seed=12), MB(), MB(), MB(), MB(), MB(), MB(); M = T(0, -51.4, z); table(wd, M, 3.6, 1.35, .86, 3); cbox(wd, (-.9, -.2, .885), (.75, .42, .05), .01, M); [ball(br, (-1.4 + .30 * k, .28, .95), .15, 16, 10, (1.25, .8, .62), M @ T(0, 0, 0)) for k in range(3)]; cyl(kn, M @ Vector((-.72, -.30, .93)), M @ Vector((-.50, -.22, .93)), .016, 8); cbox(kn, (-.98, -.36, .925), (.34, .05, .006), .002, M @ T(0, 0, 0)); [jar(ja, M @ T(.55 + .28 * k, .33, .86), .11, .24 + .05 * (k % 2), k) for k in range(4)]
    lathe(cu, [(0, 0), (.12, 0), (.22, .10), (.24, .13), (.22, .13), (.11, .02), (0, .02)], 24, M @ T(.35, -.22, .86)); [ball(gr, (.95 + rg.uniform(-.16, .16), -.25 + rg.uniform(-.14, .14), .92), .062, 12, 8, M=M) for _ in range(8)]; lantern_prop(kn2 := MB(), fl2 := MB(), M @ T(1.45, -.28, .86), .42); r.mk('老厨娘的油灯', kn2, 'brass', 40); r.mk('油灯火', fl2, 'flameBig', 60); r.lights.append(('lamp', M @ Vector((1.45, -.28, 1.25)), .55))
    ir = MB(); [beam(ir, (x0, -51.4 + sy * .45, z + 2.55), (x1, -51.4 + sy * .45, z + 2.55), .035, .035) for sy in (-1, 1) for x0, x1 in ((-1.7, 1.7),)]; [beam(ir, (x, -51.85, z + 2.55), (x, -50.95, z + 2.55), .035, .035) for x in (-1.7, 0, 1.7)]; [chain(ir, (x, -51.4 + sy * .45, z + 2.55), (x, -51.4 + sy * .45, z + H - .3), .09, .008) for x in (-1.6, 1.6) for sy in (-1, 1)]
    for k in range(9):
        x = -1.55 + .39 * k; sy = -1 if k % 2 else 1; P = T(x, -51.4 + sy * .45, z + 2.05) @ Rx(Q) @ S(1, 1, 1); rr = .13 + .045 * ((k * 5) % 3); lathe(cu, [(0, 0), (rr * .92, 0), (rr, .02), (rr * 1.04, .07), (rr, .07), (rr * .93, .012), (0, .012)], 24, P); cyl(cu, (x, -51.4 + sy * .45 + -.03, z + 2.05 + rr), (x, -51.4 + sy * .45 - .03, z + 2.53), .011, 8)
    for sx in (-1, 1):
        B = T(sx * 3.9, -s0 - .30, z); [cbox(wd, (q * 1.45, 0, 1.15), (.08, .50, 2.3), .01, B) for q in (-1, 0, 1)]; [cbox(wd, (0, 0, .12 + .52 * q), (2.95, .50, .05), .01, B) for q in range(5)]; cbox(wd, (0, .24, 1.15), (2.95, .02, 2.3), .004, B)
        for q in range(4):
            x = -1.3
            while x < 1.3:
                if abs(x) < .12: x += .15; continue
                k = rg.random()
                if k < .5: jar(ja, B @ T(x, rg.uniform(-.08, .06), .145 + .52 * q), rg.uniform(.07, .11), rg.uniform(.2, .34), int(x * 50)); x += .25
                elif k < .8: [lathe(ja, [(0, 0), (.05, 0), (.10, .05), (.105, .06), (.09, .055), (.04, .012), (0, .012)], 18, B @ T(x, 0, .145 + .52 * q + .03 * e)) for e in range(5)]; x += .27
                else: x += .22
    [ball(sk, (0, 0, .34), .34, 18, 12, (1, .82, 1.05), T(x, -s_, z) @ Rz(x)) for x, s_ in ((-5.6, 47.0), (-5.1, 47.5), (5.4, 47.1), (5.7, 47.9))]; [lathe(li, [(0, 0), (.24, 0), (.31, .16), (.33, .30), (.31, .31), (.28, .17), (0, .05)], 22, T(x, -s_, z)) for x, s_ in ((5.3, 49.0), (-5.4, 49.2))]; [ball(gr, (5.3 + rg.uniform(-.15, .15), -49.0 + rg.uniform(-.15, .15), z + .30 + rg.uniform(-.02, .05)), .07, 12, 8) for _ in range(10)]
    hb = MB(); [drape(hb, (x, -s_, z + H - .36), (x + .20, -s_, z + H - .36), .55, 3, .05, int(x * 9), flare=1.4) for x in (-2.4, -1.9, 2.2, 2.7) for s_ in (48.4,)]; r.mk('干草药', hb, 'herb', 60, recalc=False); r.mk('案台碗柜', wd, 'oak', 34); r.mk('铜锅', cu, 'copper', 40); r.mk('面包', br, 'bread', 60); r.mk('刀具', kn, 'iron', 40); r.mk('瓜菜', gr, 'inkred', 60); r.mk('陶罐', ja, 'clay', 40); r.mk('铁挂架', ir, 'iron', 40); r.mk('麻袋', sk, 'sack', 60); r.mk('筐', li, 'pale', 40)
    [torch(r, T(x, -s0 - .02, z + 2.0) @ Rz(0)) for x in (-1.75, 1.75)]; rule_sign(r, T(1.55, -55.7, z) @ Rz(.5), ['灶火不可熄', '过灶须缓步', '碗底勿翻'], 3); return r


def r12(m, mode='front'):
    """奉献库：供品堆成的迷宫，尽头一张供桌，台阶上摆着十六双童鞋"""
    r = Room('R12', '奉献库', m); z, s0, s1, X = 0.0, 28.0, 45.0, 7.0; rg = random.Random(12); HS = 3.1; shell(r, -X, X, s0, s1, z, 7.2, {'S': [(0, 3.2, 3.2 + DS, DW, 1.4)], 'N': [(0, 3.6, 4.6, 1.7, .85)]}); door_trim(r, s1, 3.2, DW, DS, 1.4, 1); window(r, T(0, -s0 + .22, 0), 1.7, 3.6, 4.6, .85, 'glassM', 2, .08, .2); t = MB(); d = MB(); tunnel(d, -X, X, s0, s1, HS, 3.7, 18); r.mk('筒拱', d, 'web', 80, recalc=False)
    for k in range(6): s_ = s0 + .25 + (s1 - s0 - .5) * k / 5; arch_rib(t, -X + .02, X - .02, s_, HS, 3.66, .46, .42, 20); [shaft(t, T(sx * (X - .16), -s_, 0), 0, HS + .05, .17, .45) for sx in (-1, 1)]
    [cbox(t, (sx * (X - .06), -(s0 + s1) / 2, HS - .06), (.14, s1 - s0, .16), .03) for sx in (-1, 1)]; r.mk('拱肋', t, 'trim', 40); f = MB(auto=True, seed=4); slabs(f, -X, X, -s1, -s0, 0, 1.0, .8, seed=121); r.mk('地面石板', f, 'floor', 30); b = MB(); box(b, (0, -(s0 + s1) / 2, -.38), (2 * X + 1, s1 - s0 + 1, .5)); r.mk('地面基层', b, 'dark'); flight(r, -1.35, 1.35, s1 - .9, 3.2, 16, .20, .30, base=0, d=-1, carpet=1.5); pb = MB(); cbox(pb, (0, -s1 + .45, 1.6), (2.7, .95, 3.2), .015); r.mk('梯台', pb, 'trim', 34); rl = MB()
    for sx in (-1, 1): n = 5; [beam(rl, (sx * 1.40, -(s1 - .9 - 4.8 * k / n), 3.2 - 3.2 * k / n + .95), (sx * 1.40, -(s1 - .9 - 4.8 * (k + 1) / n), 3.2 - 3.2 * (k + 1) / n + .95), .20, .12, .02) for k in range(n)]; [lathe(rl, [(.055, 0), (.034, .12), (.034, .7), (.06, .9)], 10, T(sx * 1.40, -(s1 - .9 - 4.8 * (k + .5) / 10), 3.2 - 3.2 * (k + .5) / 10)) for k in range(10)]; rail(rl, (sx * 1.40, -s1 + .02, 3.2), (sx * 1.40, -s1 + .9, 3.2), 1.0)
    r.mk('梯栏', rl, 'trim', 38); wd, ja, jd, go, li, rd, ir = MB(auto=True, seed=7), MB(), MB(), MB(), MB(), MB(), MB()
    def rack(M, L, seed, tiers=4):
        q = random.Random(seed); [cbox(wd, (x, 0, 1.15), (.09, .62, 2.3), .012, M) for x in (-L / 2, 0, L / 2)]; [cbox(wd, (0, 0, .10 + .62 * k), (L + .1, .66, .05), .01, M) for k in range(tiers)]
        for k in range(tiers):
            x = -L / 2 + .22
            while x < L / 2 - .15:
                if abs(x) < .16: x += .2; continue
                zz = .125 + .62 * k; e = q.random(); P = M @ T(x, q.uniform(-.1, .1), zz)
                if e < .34: jar(ja if q.random() < .6 else jd, P, q.uniform(.09, .14), q.uniform(.24, .42), int(x * 77) + k); x += .30
                elif e < .52: cbox(wd, (0, 0, .13), (.42, .34, .26), .02, P @ Rz(q.uniform(-.1, .1))); cbox(go, (0, -.18, .15), (.07, .02, .08), .006, P); x += .50
                elif e < .68: [cyl(li if w_ else rd, P @ Vector((-.16 + .16 * (w_ % 3), -.28, .075 + .14 * (w_ // 3))), P @ Vector((-.16 + .16 * (w_ % 3), .28, .075 + .14 * (w_ // 3))), .072, 12) for w_ in range(5)]; x += .52
                elif e < .82: lathe(go, [(0, 0), (.09, 0), (.03, .03), (.025, .12), (.10, .18), (.12, .28), (.11, .28), (.09, .19), (0, .16)], 20, P); x += .28
                else: x += .24
    for sx in (-1, 1): [rack(T(sx * (X - .45), -s_, 0) @ Rz(-sx * Q), 2.7, int(s_ * 3 + sx)) for s_ in (29.9, 33.2, 36.5, 39.8, 43.1)]; [rack(T(sx * 3.35, -s_, 0) @ Rz(-sx * Q), 2.5, int(s_ * 5 + sx), 3) for s_ in (33.6, 37.4)]
    [crate(wd, T(x, -s_, zz) @ Rz(q), a, b_, h, int(s_ * 9)) for x, s_, zz, q, a, b_, h in ((1.9, 40.6, 0, .2, .9, .7, .6), (2.1, 40.7, .62, -.2, .7, .6, .5), (-2.6, 39.9, 0, -.15, .9, .75, .62), (-2.3, 32.0, 0, .3, .8, .65, .55), (2.3, 31.6, 0, -.1, .85, .7, .6))]; [barrel(wd, ir, T(x, -s_, 0) @ Rz(x * 9), .33, .92) for x, s_ in ((-2.5, 41.2), (-3.2, 41.3), (2.9, 41.2), (2.7, 39.6))]
    ah = MB(); [sack(ah, T(x, -s_, 0) @ Rz(x * 3), .31 + .03 * (k % 2), .80 + .05 * (k % 3), k) for k, (x, s_) in enumerate(((3.25, 31.5), (3.85, 31.1), (-3.5, 31.3), (-4.05, 31.75), (-1.95, 41.9)))]; r.mk('麻袋', ah, 'sack', 60)
    # 供桌与十六双童鞋
    st = MB(); tiers = [(4.6, 3.3, .22), (3.8, 2.55, .44), (3.0, 1.8, .66)]; [cbox(st, (0, -(s0 + d_ / 2), h / 2), (w_, d_, h), .02) for w_, d_, h in tiers]; cbox(st, (0, -(s0 + .62), 1.10), (2.5, .95, .90), .03); cbox(st, (0, -(s0 + .62), 1.60), (2.9, 1.15, .12), .04); r.mk('供台', st, 'trim', 34); sh = MB(auto=True, seed=3)
    def shoe(M): ball(sh, (0, -.045, .028), .042, 12, 8, (.82, 1.35, .70), M); ball(sh, (0, .040, .034), .036, 12, 8, (.86, 1.1, .95), M); lathe(sh, [(.030, .040), (.034, .062), (.029, .062), (.026, .046)], 12, M @ T(0, .040, 0) @ S(.9, 1.15, 1))
    k = 0
    for w_, d_, h, n in ((4.6, 3.3, .22, 6), (3.8, 2.55, .44, 6), (3.0, 1.8, .66, 4)):
        for q in range(n): x = (q - (n - 1) / 2) * (w_ - .7) / (n - 1); P = T(x, -(s0 + d_ - .26), h) @ Rz(rg.uniform(-.12, .12)); [(setattr(sh, 'cur', sh.rg.random()), shoe(P @ T(sd * .055, 0, 0) @ Rz(sd * .10))) for sd in (-1, 1)]; k += 1
    r.mk('十六双童鞋', sh, 'wool', 60); B = T(0, -(s0 + .62), 1.66); lathe(go, [(0, .30), (.02, .30), (.025, .22), (.06, .20), (.10, .13), (.12, .05), (.145, 0), (.13, 0), (.10, .05), (0, .16)], 28, B @ T(-.55, 0, 0)); cbox(go, (.35, 0, .03), (.36, .10, .06), .015, B); [lathe(go, [(0, 0), (.10, 0), (.03, .04), (.03, .18), (.12, .25), (.14, .36), (.13, .36), (.10, .26), (0, .22)], 24, B @ T(x, .18, 0)) for x in (-1.1, 1.1)]
    wx, fl = MB(), MB(); [candle_cluster(wx, fl, B @ T(sx * .95, -.05, 0), 6, .22, 4 + sx, .34) for sx in (-1, 1)]; [candle_cluster(wx, fl, T(sx * 2.75, -(s0 + 1.1), 0), 14, .55, 14 + sx, .5) for sx in (-1, 1)]; [r.lights.append(('cluster', Vector((sx * 2.6, -(s0 + 1.35), .8)), 1.5)) for sx in (-1, 1)]; r.lights.append(('cluster', Vector((0, -(s0 + 1.2), 2.25)), 1.5)); r.mk('烛丛蜡', wx, 'wax', 40); r.mk('烛丛火', fl, 'flame', 60, recalc=False); r.mk('货架箱桶', wd, 'oak', 34); r.mk('陶罐', ja, 'clay', 40); r.mk('黑陶罐', jd, 'clayD', 40); r.mk('供器', go, 'gold', 40); r.mk('布卷白', li, 'linen', 50); r.mk('布卷红', rd, 'velvet', 50); r.mk('桶箍', ir, 'iron', 40); cl, me, gd = MB(), MB(), MB()
    for sx in (-1, 1): M = T(sx * 2.0, -s0 - .10, 5.4); banner(cl, me, M, .9, 3.2, 6 + sx); emblem(gd, M @ T(0, -.09, -1.4), .22, .02)
    r.mk('挂旗', cl, 'velvet', 60, recalc=False); r.mk('旗杆', me, 'brass', 40); r.mk('旗徽', gd, 'gold', 40); [hung_ring(r, T(0, -s_, 3.7), .75, 8, 1.58, .55) for s_ in (34.0, 39.2)]
    # 西北角：活板，爬梯直落暗渠南端（捷径，省掉墓窖和水闸室）
    hd = MB(auto=True, seed=6); M = T(-4.7, -29.6, 0); [cbox(hd, (-.45 + .18 * q, 0, .03), (.17, 1.1, .05), .006, M) for q in range(6)]; ih = MB(); ring(ih, 0, 0, .10, lambda a, b_: M @ Vector((a, b_ - .3, .075)), (0, 0, 1), .022, .022, 24); [cbox(ih, (0, y, .06), (1.1, .07, .012), .003, M) for y in (-.38, .38)]; r.mk('活板', hd, 'oakY', 30); r.mk('活板铁环', ih, 'iron', 40); rule_sign(r, T(1.95, -38.4, 0) @ Rz(.35), ['供品勿触', '铃响须止步', '童鞋勿数'], 3); return r


def r13(m, mode='front'):
    """水闸室：上层铁桥管闸轮，水从桥下冲出来，两侧石梯下到渠边"""
    r = Room('R13', '水闸室', m); zt, z, s0, s1, X = -5.5, -9.0, 32.0, 43.0, 6.0; HS = -3.2; CW_ = 2.2; WZ = -9.45
    d = MB(); tunnel(d, -X, X, s0, s1, HS, 2.35, 16); r.mk('砖拱', d, 'brickuv', 80, recalc=False); H = zt - z; sm = 40.4
    shell(r, -X, X, s0, s1, z - 1.0, 9.5, {'N': [(0, -1, 1.6, 8.6, 4.28)], 'S': [(0, 1.0 + H, 1.0 + H + DS, DW, 1.1), (0, 1.0 - .9, 1.0 + 1.5, 3.4, 1.2)]}, mat='brick'); t = MB(); [arch_rib(t, -X + .01, X - .01, s_, HS, 2.33, .5, .34, 18) for s_ in (s0 + .3, 35.2, 38.2, s1 - .3)]; [cbox(t, (sx * (X - .10), -s_, (HS + z) / 2), (.22, .55, HS - z), .03) for sx in (-1, 1) for s_ in (s0 + .3, 35.2, 38.2)]; door_trim(r, s1, zt, DW, DS, 1.1, 1)
    sweep(t, [Vector((-4.3, -s0, z - .4))] + [Vector((a, -s0, z + .6 + b)) for a, b in arch2d(8.6, 4.28, 18)] + [Vector((4.3, -s0, z - .4))], (0, 1, 0), order_profile(.4), out=(0, -s0, z + .6)); r.mk('拱肋', t, 'mossy', 40)
    f = MB(auto=True, seed=3)
    for sx in (-1, 1): x0, x1 = sorted((sx * CW_, sx * X)); slabs(f, x0, x1, -s1, -s0, z, .85, .7, seed=131 + sx); [cbox(f, (sx * (CW_ + .02), -(s0 + (s1 - s0) * (k + .5) / 9), z - .55), (.36, (s1 - s0) / 9 - .015, 1.16), .03) for k in range(9)]
    r.mk('渠边石板', f, 'floorW', 30); b = MB(); box(b, (0, -(s0 + s1) / 2, z - 1.32), (2 * X + 1, s1 - s0 + 1, .5)); [box(b, (sx * (X + CW_ + .5) / 2, -(s0 + s1) / 2, z - .60), (X - CW_ + .3, s1 - s0 + 1, .95)) for sx in (-1, 1)]; r.mk('基层', b, 'dark'); w = kit.MB(); w.add([(-CW_, -s1 - .5, WZ), (CW_, -s1 - .5, WZ), (CW_, -s0 + .5, WZ), (-CW_, -s0 + .5, WZ)], [(0, 1, 2, 3)]); r.put('渠水', w.mesh('水闸室_渠水', m['waterD'], recalc=False))
    # 上层平台（石）与两侧石梯
    st = MB(); box(st, (0, -(sm + s1) / 2, zt - .20), (2 * X, s1 - sm, .40)); sweep(st, [(-4.12, -sm, zt - .14), (4.12, -sm, zt - .14)], (0, 1, 0), string_profile(.22, .16)); arch_rib(st, -2.4, 2.4, sm + .02, zt - 1.75, 1.25, .5, .3, 14, leg=2.2); r.mk('上平台', st, 'mossy', 36); r.put('平台前墙', panel('水闸室_平台前墙', [(-4.2, z - 1.0), (-2.4, z - 1.0)] + [(a_, zt - 1.75 + b_) for a_, b_ in arch2d(4.8, 1.25, 14)] + [(2.4, z - 1.0), (4.2, z - 1.0), (4.2, zt - .1), (-4.2, zt - .1)], [], .5, T(0, -sm - .30, 0), m['brick'])); fl_ = MB(auto=True, seed=2); slabs(fl_, -X, X, -s1, -sm, zt + .02, .85, .7, seed=133, th=.04); r.mk('平台石板', fl_, 'floorW', 30)
    for sx in (-1, 1): x0, x1 = sorted((sx * 4.15, sx * 5.95)); flight(r, x0, x1, sm, zt, 18, 3.5 / 18, .29, base=z, d=-1, mat='mossy')
    ir, wh = MB(), MB(); [beam(ir, (a, -sm + .08, zt + h), (b_, -sm + .08, zt + h), .05, .05) for a, b_ in ((-4.1, 4.1),) for h in (.55, 1.05)]; [beam(ir, (x, -sm + .08, zt), (x, -sm + .08, zt + 1.08), .05, .05, up=(0, 1, 0)) for x in [-4.1 + 8.2 * k / 9 for k in range(10)]]
    for sx in (-1, 1):
        p, q = Vector((sx * 4.1, -sm, zt + 1.05)), Vector((sx * 4.1, -sm - -18 * .29, z + 1.05)); beam(ir, p, q, .05, .05); beam(ir, p - Vector((0, 0, .5)), q - Vector((0, 0, .5)), .04, .04); [beam(ir, p.lerp(q, k / 6) - Vector((0, 0, 1.05)), p.lerp(q, k / 6), .04, .04, up=(0, 1, 0)) for k in range(1, 7)]
    r.mk('铁栏', ir, 'iron', 34)
    # 闸门与大闸轮（在平台正中，闸门竖在桥下拱里）
    ir = MB(); [cbox(ir, (-1.5 + .5 * k, -s1 + .35, z + .1), (.09, .10, 2.6), .01) for k in range(7)]; [cbox(ir, (0, -s1 + .35, z - .9 + .65 * k), (3.3, .13, .12), .01) for k in range(5)]; M = T(0, -s1 + 1.45, zt + 1.55) @ Rx(Q) @ Rx(A(0)); lathe(wh, [(.92, -.05), (1.04, -.05), (1.04, .05), (.92, .05), (.92, -.05)], 56, M); lathe(wh, [(0, -.12), (.17, -.12), (.20, 0), (.17, .12), (0, .12)], 24, M); [cyl(wh, M @ Vector((.15 * math.cos(a), .15 * math.sin(a), 0)), M @ Vector((.95 * math.cos(a), .95 * math.sin(a), 0)), .038, 10) for a in [TAU * k / 8 for k in range(8)]]; [cyl(wh, M @ Vector((.98 * math.cos(a), .98 * math.sin(a), 0)), M @ Vector((1.28 * math.cos(a), 1.28 * math.sin(a), 0)), .030, 10, .036) for a in [TAU * k / 8 for k in range(8)]]; [cbox(ir, (sx * .34, -s1 + 1.15, zt + .78), (.14, .5, 1.6), .02) for sx in (-1, 1)]; cyl(ir, (0, -s1 + .6, zt + 1.55), (0, -s1 + 1.62, zt + 1.55), .07, 14); cyl(ir, (0, -s1 + .42, zt + 2.6), (0, -s1 + .42, z + .6), .05, 12); cyl(wh, (.55, -s1 + 1.72, zt + 1.1), (.62, -s1 + 1.45, zt + 1.12), .035, 10); r.mk('闸门', ir, 'iron', 36); r.mk('闸轮', wh, 'bronze', 40)
    # 冲出来的水帘与白沫
    wf = MB(); ogrid(wf, lambda u, v: Vector(((u - .5) * 3.0 * (1 + .06 * v), -s1 + .50 + 1.5 * v ** .8, z + .95 - 1.42 * v ** 2.1 + .05 * math.sin(u * 31 + v * 5) * v)), 40, 14); r.mk('水帘', wf, 'foam', 60, recalc=False); fb = MB(); rg = random.Random(8); [ball(fb, (rg.uniform(-1.55, 1.55), -s1 + 2.0 + rg.gauss(0, .16) + .10 * math.sin(k), WZ + .01), rg.uniform(.012, .042), 6, 4, (1, 1, .5)) for k in range(520)]; r.mk('白沫', fb, 'linen', 60); wd, li = MB(auto=True, seed=4), MB(); hp = MB(); [barrel(wd, hp, T(x, -s_, z), .34, .92) for x, s_ in ((-5.3, 33.4), (-4.7, 33.0), (5.35, 34.0))]; table(wd, T(4.9, -33.2, z) @ Rz(Q), 1.3, .65, .76); drape(li, (5.0, -34.35, z + .95), (5.6, -34.2, z + .95), .55, 4, .04, 2); r.mk('木桶', wd, 'oak', 34); r.mk('桶箍', hp, 'iron', 40); r.mk('浸水麻布', li, 'sack', 60, recalc=False)
    [torch(r, T(sx * (X - .02), -s_, zz) @ Rz(-Q * sx)) for sx in (-1, 1) for s_, zz in ((41.8, zt + 1.9), (33.8, z + 2.0))]; lm, lg = MB(), MB(); lantern_prop(lm, lg, T(4.9, -33.0, z + .78), .5); r.mk('提灯', lm, 'brass', 40); r.mk('提灯火', lg, 'flameBig', 60); r.lights.append(('lamp', Vector((4.8, -33.0, z + 1.25)), .8))
    # 通墓窖的短甬道
    cr = MB(); tunnel(cr, -1.1, 1.1, s1 + .5, 49.2, zt + DS, 1.1, 10, .6); r.mk('甬道顶', cr, 'brickuv', 80, recalc=False); cw = MB(); [box(cw, (sx * 1.35, -(s1 + .5 + 49.2) / 2, zt + 1.2), (.5, 49.2 - s1 - .5, 2.6)) for sx in (-1, 1)]; r.mk('甬道墙', cw, 'brick', 30); cf = MB(auto=True); slabs(cf, -1.15, 1.15, -50.0, -s1, zt, .7, .6, seed=139); r.mk('甬道地', cf, 'floorW', 30); box(cb := MB(), (0, -(s1 + 49.8) / 2, zt - .4), (3.2, 7.0, .6)); r.mk('甬道基层', cb, 'dark'); rule_sign(r, T(2.5, -41.1, zt) @ Rz(.35), ['闸开不过桥', '水响勿言', '闸轮只许右转'], 3); return r


def r14(m, mode='front'):
    """排水暗渠：两条走道夹一道水，凹龛左右错开；尽头圆室，月光从寝殿地心直落，洞口连倒影是一个整圆"""
    r = Room('R14', '排水暗渠', m); z, s0, s1, X = -9.0, 14.5, 31.0, 6.0; CW_, WZ = 2.2, -9.45; HS = -7.9; R = X; c = (0, -8.5); d = MB(); tunnel(d, -X, X, s0 - .2, s1, HS, 5.2, 18); r.mk('筒拱', d, 'brickuv', 80, recalc=False); t = MB()
    for k in range(5): s_ = s0 + .7 + (s1 - s0 - 1.2) * k / 4; arch_rib(t, -X + .01, X - .01, s_, HS, 5.16, .62, .40, 20); [cbox(t, (sx * (X - .18), -s_, (HS + z) / 2), (.40, .72, HS - z + .02), .04) for sx in (-1, 1)]
    r.mk('拱肋', t, 'mossy', 40); ni = [17.6, 21.6, 25.5, 29.2]; bw = MB()
    for sx in (-1, 1): r.put('侧墙', panel('暗渠_侧墙', [(-s1 - .5, z - .3), (-s0 + .2, z - .3), (-s0 + .2, HS + .6), (-s1 - .5, HS + .6)], [[(-s_ - .62, z - .02), (-s_ - .62, z + 1.07), (-s_ + .62, z + 1.07), (-s_ + .62, z - .02)] for s_ in ni], .5, T(sx * (X + .25), 0, 0) @ Rz(Q), m['brick']))
    ig = MB()      # 铁栅：两侧的龛都在，一半封着；翻面时只换铁栅
    for sx in (-1, 1):
        for s_ in (ni[1::2] if sx > 0 else ni[::2]): [cbox(ig, (sx * (X + .03), -s_ - .56 + .16 * k, z + .52), (.028, .028, 1.04), .006) for k in range(8)]; [cbox(ig, (sx * (X + .03), -s_, z + q), (.040, 1.24, .045), .006) for q in (.12, .56, 1.0)]
    r.mk('龛口铁栅', ig, 'iron', 36)
    rc = MB()      # 矮凹龛：蹲着能躲进去
    for sx in (-1, 1):
        for s_ in ni: [cbox(rc, (sx * (X + a), -s_ + b, z + c_), q, .02) for a, b, c_, q in ((.52, 0, -.10, (1.10, 1.40, .20)), (1.00, 0, .53, (.16, 1.56, 1.40)), (.72, -.70, .53, (.50, .16, 1.30)), (.72, .70, .53, (.50, .16, 1.30)), (.73, 0, 1.15, (.62, 1.56, .16)), (-.02, 0, 1.14, (.14, 1.60, .17)))]
    r.mk('矮凹龛', rc, 'mossy', 34)
    sw = [(-X - .5, z - 1.4), (-4.3, z - 1.4)] + [(a, z + .6 + b) for a, b in arch2d(8.6, 4.28, 18)] + [(4.3, z - 1.4), (X + .5, z - 1.4), (X + .5, -2.4), (-X - .5, -2.4)]; r.put('南端墙', panel('暗渠_南端墙', sw, [], .5, T(0, -s1 - .25, 0), m['brick'])); nc = MB()
    for i, s_ in enumerate(ni):
        for sx in (-1, 1):
            M = T(sx * X, -s_, z) @ Rz(-Q * sx); sweep(nc, [M @ Vector((-.75, -.04, 0))] + [M @ Vector((a, -.04, 1.15 + b)) for a, b in arch2d(1.5, .75, 10)] + [M @ Vector((.75, -.04, 0))], M.to_3x3() @ Vector((0, 1, 0)), order_profile(.22), out=M @ Vector((0, -.04, 1.15)))
    r.mk('龛套', nc, 'mossy', 38); f = MB(auto=True, seed=3)
    for sx in (-1, 1): x0, x1 = sorted((sx * CW_, sx * X)); slabs(f, x0, x1, -s1 - .5, -s0 + .4, z, .85, .7, seed=141 + sx); [cbox(f, (sx * (CW_ + .02), -(s0 + (s1 - s0 + .5) * (k + .5) / 14), z - .55), (.36, (s1 - s0 + .5) / 14 - .015, 1.16), .03) for k in range(14)]
    r.mk('走道石板', f, 'floorW', 30); b = MB(); box(b, (0, -(s0 + s1) / 2, z - 1.5), (2 * X + 1, s1 - s0 + 1.5, .5)); [box(b, (sx * (X + CW_ + .5) / 2, -(s0 + s1) / 2, z - .62), (X - CW_ + .3, s1 - s0 + .9, .98)) for sx in (-1, 1)]; r.mk('基层', b, 'dark')
    # 圆室
    AWo, ASp, ARs = 7.6, HS, 3.35; w = MB(); round_wall(w, *c, R, R + .5, z - 1.6, -3.95, [(Q, 6.4, WZ - .9, WZ, 3.2), (-Q, AWo, z - 1.6, ASp, ARs)]); r.mk('圆室墙', w, 'brickU', 34); pf = dome_prof(R, -4.1, 2.5, 1.12); d = MB(); revolve(d, c, pf, 84); r.mk('圆室穹顶', d, 'brickuv', 80, recalc=False); t = MB(); [merid(t, c, pf, A(22.5 + 45 * k), .34, .30) for k in range(8)]; lathe(t, [(1.08, pf[-1][1] - .12), (1.5, pf[-1][1] - .16), (1.55, pf[-1][1] + .2), (1.08, pf[-1][1] + .2), (1.08, pf[-1][1] - .12)], 56, T(*c, 0)); lathe(t, [(R - .01, -4.35), (R - .20, -4.28), (R - .24, -4.14), (R - .12, -4.02), (R - .01, -4.0), (R - .01, -4.35)], 84, T(*c, 0)); [cbox(t, (0, 0, (z - 4.1) / 2), (.34, .46, -4.1 - z), .04, T(*pol(c, R - .10, A(22.5 + 45 * k)), 0) @ Rz(A(22.5 + 45 * k))) for k in range(8)]
    pts = [Vector((x, c[1] + math.sqrt(max(0, R * R - x * x)) - .05, WZ + q)) for x, q in arch2d(6.5, 3.25, 24)]; [beam(t, p, q, .34, .30, .04, up=(0, 1, 0)) for p, q in zip(pts, pts[1:])]; r.mk('圆室肋', t, 'mossy', 40)
    ew = [(-X - .5, z - 1.6), (-AWo / 2, z - 1.6)] + [(a_, ASp + b_) for a_, b_ in arch2d(AWo, ARs, 20)] + [(AWo / 2, z - 1.6), (X + .5, z - 1.6), (X + .5, -2.4), (-X - .5, -2.4)]; r.put('圆室前墙', panel('暗渠_圆室前墙', ew, [], .5, T(0, -s0 + .25, 0), m['brick'])); d = MB(); tunnel(d, -AWo / 2, AWo / 2, 12.9, s0 - .4, ASp, ARs, 16, .5); r.mk('接口拱', d, 'brickuv', 80, recalc=False); jb = MB(); [box(jb, (sx * (AWo / 2 + .25), -13.7, (z - 1.6 + ASp) / 2), (.5, 1.5, ASp - z + 1.6)) for sx in (-1, 1)]; r.mk('接口墙', jb, 'brick', 30); t2 = MB(); sweep(t2, [Vector((-AWo / 2, -s0, z))] + [Vector((a_, -s0, ASp + b_)) for a_, b_ in arch2d(AWo, ARs, 20)] + [Vector((AWo / 2, -s0, z))], (0, 1, 0), order_profile(.42), out=(0, -s0, ASp)); r.mk('接口拱套', t2, 'mossy', 40)
    sh = MB(); revolve(sh, c, [(1.12, pf[-1][1] + .1), (1.12, 12.45)], 48); r.mk('光井', sh, 'brickuv', 80, recalc=False); rb = MB(); box(rb, (0, c[1], z - 1.85), (2 * R + 1, 2 * R + 1, .5)); r.mk('圆室底', rb, 'dark')
    wt = kit.MB(); wt.add([(-CW_, -s1 - .5, WZ), (CW_, -s1 - .5, WZ), (CW_, -s0 - .2, WZ), (-CW_, -s0 - .2, WZ)], [(0, 1, 2, 3)]); wt.add([(c[0] + (R + .01) * math.cos(TAU * k / 72), c[1] + (R + .01) * math.sin(TAU * k / 72), WZ + .002) for k in range(72)], [tuple(range(72))]); wt.add([(-9, c[1] + R - .6, WZ - .004), (9, c[1] + R - .6, WZ - .004), (30, c[1] + R + 46, WZ - .004), (-30, c[1] + R + 46, WZ - .004)], [(0, 1, 2, 3)]); r.put('渠水', wt.mesh('暗渠_渠水', m['waterD'], recalc=False))
    isl = MB(); lathe(isl, [(0, z - 1.5), (2.25, z - 1.5), (2.25, z - .12), (2.15, z - .04), (2.15, z), (1.55, z + .01), (1.55, z + .16), (0, z + .16)], 56, T(*c, 0)); [cbox(isl, (0, -(14.4 - .86 * k), z - .16), (1.7, .84, .30), .03) for k in range(5)]; [cbox(isl, (1.56 * k, -15.42, z - .16), (1.54, 1.15, .30), .03) for k in (-1, 0, 1)]; r.mk('圆岛与石桥', isl, 'mossy', 36)
    # 结算灯：圆岛正中，双圈铜架托一盏大灯
    g, gl = MB(), MB(); M = T(*c, z + .16); lathe(g, [(.50, 0), (.52, .05), (.34, .10), (.16, .18), (.10, .34), (.10, .62), (.17, .68), (.17, .76), (.09, .84), (.09, 1.02), (.30, 1.10), (.34, 1.16), (.10, 1.18)], 32, M); ring(g, 0, 0, .86, lambda a, b_: M @ Vector((a, 0, 2.02 + b_)), (0, 1, 0), .05, .10, 72); mobius(g, M @ T(0, 0, 2.02) @ Rx(Q), .72, .13, .022); lantern_prop(g, None, M @ T(0, 0, 1.17), 1.25); flame(gl, M @ T(0, 0, 1.55), 5.2); r.mk('结算灯', g, 'gold', 40); r.mk('结算灯火', gl, 'flameBig', 60, recalc=False); r.lights.append(('lamp', M @ Vector((0, -.4, 1.75)), 1.5)); wx, fl = MB(), MB(); [wax_candle(wx, fl, T(*pol(c, 1.82, A(30 * k + 15)), z), .12 + .10 * ((k * 5) % 3), .036, True, 1.1) for k in range(12)]; r.mk('岛烛', wx, 'wax', 40); r.mk('岛烛火', fl, 'flame', 60, recalc=False)
    # 走道上的东西：磷光苔、铁栅、铁钩、木箱
    ms = MB(); rg = random.Random(7)
    for _ in range(340): sx = rg.choice((-1, 1)); y = -rg.uniform(s0 + .2, s1 + .3); q = rg.random(); ball(ms, (sx * (CW_ - .15), y, WZ + .02 + .17 * q * q), rg.uniform(.012, .038), 7, 5, (.35, 1, .8))
    for _ in range(90): a = rg.random() * TAU; ball(ms, (*pol(c, 2.27, a), WZ + .02 + .12 * rg.random()), rg.uniform(.012, .034), 7, 5)
    r.mk('磷光苔', ms, 'glow', 60); ir = MB(); [cyl(ir, (sx * (X - .06), -s_, z + 2.6), (sx * (X - .32), -s_, z + 2.45), .018, 8) for sx in (-1, 1) for s_ in (19.6, 23.6, 27.4)]; [beam(ir, (x, c[1] + R - .10, WZ - .8), (x, c[1] + R - .10, WZ + math.sqrt(max(0, 3.2 ** 2 - x * x))), .05, .05, up=(0, 1, 0)) for x in (-2.9, -2.35, 2.35, 2.9)]; cyl(ir, (-X + .35, -s0 - 1, -5.9), (-X + .35, -s1, -5.9), .13, 18); [lathe(ir, [(.13, -.06), (.18, -.06), (.18, .06), (.13, .06), (.13, -.06)], 18, T(-X + .35, -s_, -5.9) @ Rx(Q)) for s_ in (17, 20, 23, 26, 29)]; r.mk('铁件水管', ir, 'iron', 36); wd = MB(auto=True, seed=9); hp = MB(); crate(wd, T(4.9, -24.0, z) @ Rz(.2), .95, .75, .65, 1); crate(wd, T(5.0, -23.2, z) @ Rz(-.2), .8, .7, .6, 2); barrel(wd, hp, T(-5.2, -27.3, z), .34, .92); barrel(wd, hp, T(-4.5, -27.5, z), .33, .90)
    for k in range(9): cbox(wd, (0, -22.2 - .20 * k, z + .05), (5.2, .185, .07), .008)
    r.mk('箱桶木板桥', wd, 'oak', 34); r.mk('桶箍', hp, 'iron', 40); [torch(r, T(sx * (X - .42 + .04), -s_, z + 2.2) @ Rz(-Q * sx)) for sx, s_ in ((1, 19.0), (-1, 23.0), (1, 27.0))]; ld, sw_, dk = MB(), MB(), MB(); [beam(ld, (-4.7 + .24 * k, -29.98, z), (-4.7 + .24 * k, -29.98, -5.45), .05, .05, up=(0, 1, 0)) for k in (-1, 1)]; [cyl(ld, (-4.94, -29.98, z + .30 * q), (-4.46, -29.98, z + .30 * q), .016, 8) for q in range(1, 12)]; r.mk('活板爬梯', ld, 'iron', 36)
    [cbox(sw_, (-4.7 + dx * .68, -29.6 + dy * .68, -4.75), (.12 if dx else 1.48, .12 if dy else 1.48, 1.7), .02) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]; r.mk('活板井口', sw_, 'mossy', 34); box(dk, (-4.7, -29.6, -5.50), (1.26, 1.26, .03)); r.mk('活板井底黑', dk, 'dark')
    rule_sign(r, T(-3.15, -21.6, z) @ Rz(.10), ['顺水而行', '不照水面', '见圆即止'], 3); return r


def r15(m, mode='front'):
    """历代墓窖：十六具石棺围成一圈，第十七个龛是空的，那里是出口"""
    r = Room('R15', '历代墓窖', m); z, c, R = -5.5, (0, -60.5), 11.0; Rm, Ri = 6.6, 2.85; ZC, ZV = z + 2.0, z + 2.75; ang = [Q + TAU * k / 17 for k in range(17)]; w = MB(); ops = [(Q, DW, z - .3, z + 1.6, 1.1)] + [(a, 1.55, z + .85, z + 1.45, .80) for a in ang[1:]]; round_wall(w, *c, R, R + .95, z - .3, ZV + .2, ops); r.mk('圆墙', w, 'wallU', 34); bk = MB(); lathe(bk, [(R + .90, z - .2), (R + 1.2, z - .2), (R + 1.2, ZV + .2), (R + .90, ZV + .2), (R + .90, z - .2)], 96, T(*c, 0), Q + .13, Q + TAU - .13); r.mk('龛底', bk, 'dark', 34)
    iw = MB(); nC = 16; ca = [Q + TAU * (k + .5) / nC for k in range(nC)]; aw = TAU * Rm / nC - .62; round_wall(iw, *c, Rm - .26, Rm + .26, ZC, ZV + .2, [(Q + TAU * k / nC, aw, ZC, ZC, .72) for k in range(nC)]); r.mk('圈拱墙', iw, 'wallU', 34); cm = MB(); base(cm, I4, .25, .34); lathe(cm, [(.24, .30), (.225, 1.62)], 24); capital(cm, T(0, 0, 1.58), .23, .36, .42, 8, .12); me = cm.mesh('墓窖_矮柱', m['trim'], 40); [r.put('矮柱', me, T(*pol(c, Rm, a), z)) for a in ca]
    dr = MB(); round_wall(dr, *c, 2.42, Ri, ZC + .05, ZV + .2, [(-Q + TAU * k / 8, 1.45, ZC + .05, ZC + .05, .62) for k in range(8)]); r.mk('梯井圈拱', dr, 'wallU', 34); [r.put('矮柱', me, T(*pol(c, 2.64, -Q + TAU * (k + .5) / 8), z)) for k in range(8)]; d, t = MB(), MB()
    for a, b_ in ((Ri - .02, Rm - .25), (Rm + .25, R + .02)): pr = [((a + b_) / 2 + x, ZV + q) for x, q in arch2d(b_ - a, 1.55 if b_ < 8 else 1.75, 12)]; revolve(d, c, pr, 128); [merid(t, c, pr, aa, .22, .24) for aa in (ca if b_ < 8 else [x + TAU / 34 for x in ang])]
    r.mk('环形拱顶', d, 'web', 80, recalc=False); r.mk('拱肋', t, 'trim', 40); f = MB(); ringslabs(f, *c, [.3, 1.4, 2.5, 3.4, 4.4, 5.4, 6.5, 7.6, 8.7, 9.8, R + .1], z, 1.05, seed=15); r.mk('地面石板', f, 'floorW', 30); b = MB(); disc(b, *c, R + 1.2, z - .62, z - .1); r.mk('地面基层', b, 'dark'); g = MB(); [lathe(g, [(rr - .03, z + .004), (rr + .03, z + .004), (rr + .03, z + .011), (rr - .03, z + .011), (rr - .03, z + .004)], 128, T(*c, 0)) for rr in (3.4, 7.6)]; r.mk('地面铜线', g, 'brass', 40)
    sa = MB(); sarcophagus(sa, I4); sme = sa.mesh('墓窖_石棺', m['tomb'], 34); sb = MB(); sarcophagus(sb, I4, shift=.34); smo = sb.mesh('墓窖_石棺_移盖', m['tomb'], 34); wx, fl, br, pl = MB(), MB(), MB(), MB(); NUM = '一二三四五六七八九十'; nm = lambda k: ('' if k < 10 else '十') + (NUM[k - 1] if k <= 10 else NUM[k - 11])
    for k in range(1, 17):
        a = ang[k]; M = T(*pol(c, 9.05, a), z) @ Rz(a - Q); r.put('石棺', smo if k == 16 else sme, M); L = T(*pol(c, R - .02, a), z) @ Rz(a - Q); cbox(pl, (0, -.02, .62), (.62, .05, .30), .01, L); r.text('任次', '第' + nm(k) + '任', .15, 'ink', L @ T(0, -.05, .62) @ Rx(Q), .002); lathe(br, [(.016, 0), (.10, .015), (.11, .04), (.03, .04)], 14, L @ T(0, .35, .86)); wax_candle(wx, fl, L @ T(0, .35, .90), .16 + .05 * (k % 3), .035, k not in (5, 11), 1.1); cbox(br, (.46, .42, .97), (.24, .18, .22), .012, L); candle_cluster(wx, fl, T(*pol(c, 7.62, a + .10), z), 4, .20, k, .26)
        if k % 2: r.lights.append(('candle', L @ Vector((0, .1, 1.35)), 1.1)); r.lights.append(('candle', Vector((*pol(c, 7.6, a + .10), z + .55)), .9))
    r.mk('棺烛', wx, 'wax', 40); r.mk('棺烛火', fl, 'flame', 60, recalc=False); r.mk('铜件石匣', br, 'bronze', 40); r.mk('名牌', pl, 'ivory', 34); door_trim(r, 49.5, z, DW, 1.6, 1.1, -1); lamp_shrine(r, T(*pol(c, R - 1.02, -Q), z) @ Rz(-math.pi), .60)
    sd = MB(); cbox(sd, (0, 0, .4), (1.3, .5, .8), .03, T(*pol(c, 5.2, A(150)), z) @ Rz(A(150) - Q)); cbox(sd, (0, 0, .84), (1.5, .66, .09), .03, T(*pol(c, 5.2, A(150)), z) @ Rz(A(150) - Q)); r.mk('祭灯台', sd, 'trim', 34); w2, f2 = MB(), MB(); candle_cluster(w2, f2, T(*pol(c, 5.2, A(150)), z + .885), 9, .34, 8, .34); r.mk('祭台烛', w2, 'wax', 40); r.mk('祭台烛火', f2, 'flame', 60, recalc=False); r.lights.append(('cluster', Vector((*pol(c, 5.1, A(150)), z + 1.5)), 1.2)); rule_sign(r, T(1.75, -55.6, z) @ Rz(.25), ['绕棺只许左行', '棺名勿念', '空龛勿久视'], 3); return r


def lower_mats(m, mode='front'):
    """下层专用材质"""
    m['wool'] = m_cloth('童鞋毛', (.36, .10, .085), (.66, .50, .40), weave=260, sheen=.6)
    m['brickU'] = m_stone('圆室砖', (.20, .165, .155), (.125, .115, .135), coord='uv', course=.17, block=.44, joint=.012, jd=.012, stain=.9, moss=.55, wet=.55, jdark=.5, edge=0, bevel=0); g = N_('水帘'); P = g.n('NewGeometry').outputs['Position']; n1 = g.noise(g.v('MULTIPLY', P, (9, 1.2, 1.2)), 1.0, 5, .65).outputs[0]; d = g.n('BsdfDiffuse', Color=(.62, .78, .82)); t = g.n('BsdfTransparent', Color=(.75, .92, .95)); ms = g.n('MixShader'); g.st(ms, 0, g.mr(n1, .40, .62, .10, .85)); g.t.links.new(t.outputs[0], ms.inputs[1]); g.t.links.new(d.outputs[0], ms.inputs[2]); g.t.links.new(ms.outputs[0], g.o.inputs[0]); m['foam'] = g.m; return m
