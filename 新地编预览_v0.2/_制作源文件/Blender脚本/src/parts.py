# 房间通用大件：楼梯、螺旋梯、穹顶、筒拱、木屋架、倒柱
from rooms_a import *


def fallen_column(mb, M, L=2.6, r=.42, rs=.13, shafts=8, seed=1, drums=3):
    """倒下的束柱：几节鼓石错开，一头崩断"""
    rg = random.Random(seed); n = 56
    def rad(a):
        q = r
        for k in range(shafts):
            d = (a - TAU * k / shafts + math.pi) % TAU - math.pi; rr = rs * (1.15 if k % 2 == 0 else .85); c = r + rr * .42; s_ = c * math.sin(d)
            if abs(s_) < rr and math.cos(d) > 0: q = max(q, c * math.cos(d) + math.sqrt(rr * rr - s_ * s_))
        return q
    x = -L / 2; Ls = [L / drums * rg.uniform(.85, 1.15) for _ in range(drums)]
    for i, l in enumerate(Ls):
        D_ = M @ T(x, rg.uniform(-.025, .025), rg.uniform(-.03, 0)) @ Rx(rg.uniform(-.12, .12)) @ Rz(rg.uniform(-.025, .025)); br = i == drums - 1; st = [(0, .955), (.018, 1.0), (l - .03 if not br else l * .80, 1.0), (l - .012 if not br else l * .93, .955 if not br else .97)]; vs = []
        ph = [rg.random() * 6 for _ in range(4)]; R1 = r + rs * 1.5; brk = lambda y, z: .22 * y / R1 + .10 * z / R1 + .035 * math.sin(z * 4.1 + ph[0]) + .022 * math.sin(y * 9 + z * 3 + ph[1]) + .012 * math.sin(z * 17 - y * 6 + ph[2])
        for j, (q, k) in enumerate(st):
            for t in range(n):
                a = TAU * t / n; y_, z_ = rad(a) * k * math.cos(a), rad(a) * k * math.sin(a); vs.append(D_ @ Vector((q + (brk(y_, z_) * (1 if j == 3 else .9) if br and j >= 2 else 0), y_, z_)))
        fs = [(j * n + t, j * n + (t + 1) % n, (j + 1) * n + (t + 1) % n, (j + 1) * n + t) for j in range(3) for t in range(n)] + [tuple(range(n - 1, -1, -1))]
        # 断面：一圈圈往里收，带坑洼
        b0 = 3 * n; rings_ = 9; base_ = len(vs)
        for q in range(1, rings_):
            for t in range(n): a = TAU * t / n; v = Vector((l * .93 if br else l - .012, 0, 0)); k = 1 - q / rings_; e = vs[b0 + t]; loc = D_.inverted() @ e; vs.append(D_ @ Vector(((l * .93 + brk(loc.y * k, loc.z * k) + rg.uniform(-.009, .009)) if br else l - .012, loc.y * k, loc.z * k)))
        for q in range(rings_ - 1):
            o0 = b0 if q == 0 else base_ + (q - 1) * n; o1 = base_ + q * n; fs += [(o0 + t, o0 + (t + 1) % n, o1 + (t + 1) % n, o1 + t) for t in range(n)]
        fs.append(tuple(base_ + (rings_ - 2) * n + t for t in range(n))); mb.cur = rg.random(); mb.add(vs, fs); x += l + .012


def flight(r, x0, x1, s0, z0, n, rise, run, base=None, d=1, mat='trim', part='台阶', carpet=0, last=False, soff=.42):
    """直跑楼梯：从 (s0, z0) 朝 s 增大的方向（d=1）往下 n 级"""
    mb = MB(auto=True, seed=n)
    for i in range(n if last else n - 1):
        top = z0 - rise * (i + 1); a = s0 + d * run * i; b = a + d * run; bot = base if base is not None else top - soff
        cbox(mb, ((x0 + x1) / 2, -(a + b) / 2, (top + bot) / 2), (x1 - x0, run + .02, top - bot), .014); cbox(mb, ((x0 + x1) / 2, -(b + d * .018), top - .028), (x1 - x0 + .03, .06, .056), .012)
    r.mk(part, mb, mat, 34)
    if carpet: cp = MB(); carpet_steps(cp, (x0 + x1) / 2, carpet, s0, z0, n, rise, run, d); r.mk('梯毯', cp, 'carpet', 60, recalc=False)


def carpet_steps(mb, xc, w, s0, z0, n, rise, run, d=1, nx=8, head=.0, tail=.0):
    P = [(s0 - d * head, z0)] if head else []
    for i in range(n): a = s0 + d * run * i; P += [(a + d * .030, z0 - rise * i), (a + d * .030, z0 - rise * (i + 1))]
    P.append((s0 + d * (run * n + tail + .02), z0 - rise * n)); L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + math.dist(a, b))
    vs = [(xc + w * (j / nx - .5), -(s + d * .016), z + .022) for s, z in P for j in range(nx + 1)]; m = nx + 1
    mb.add(vs, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(P) - 1) for j in range(nx)], [[(j / nx, L[i]), ((j + 1) / nx, L[i]), ((j + 1) / nx, L[i + 1]), (j / nx, L[i + 1])] for i in range(len(P) - 1) for j in range(nx)])


def helix(mb, c, prof, a0, a1, z0, z1, n):
    m = len(prof); vs = []
    for i in range(n + 1):
        t = i / n; a = a0 + (a1 - a0) * t; z = z0 + (z1 - z0) * t
        for rr, q in prof: vs.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), z + q))
    mb.add(vs, [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for i in range(n) for k in range(m)] + [tuple(range(m)), tuple(n * m + k for k in range(m - 1, -1, -1))])


def spiral(r, c, r0, r1, z0, z1, a0, a1, n, mat='trim', rail_=True, carpet=None, th=.30, part='螺旋梯'):
    """从 (a0, z0) 转到 (a1, z1)，n 级，最后一级就是下层地面"""
    mb = MB(auto=True, seed=n); da = (a1 - a0) / n; h = (z0 - z1) / n; k = max(3, int(abs(da) * r1 / .18)); cx, cy = c
    P = lambda rr, a: (cx + rr * math.cos(a), cy + rr * math.sin(a))
    for i in range(n - 1):
        top = z0 - h * (i + 1); b0, b1 = a0 + da * i, a0 + da * (i + 1) + da * .10; A = [b0 + (b1 - b0) * q / k for q in range(k + 1)]; mb.cur = random.Random(i).random(); plate(mb, [P(r1, a) for a in A] + [P(r0, a) for a in reversed(A)], top - h * .98, top)
        E_ = [b1, b1 + da * .07]; plate(mb, [P(r1, E_[0]), P(r1, E_[1]), P(r0, E_[1]), P(r0, E_[0])], top - .05, top - .002)
    helix(mb, c, [(r0, -h - th), (r1, -h - th), (r1, -h * 1.04), (r0, -h * 1.04)], a0, a1 - da, z0, z1 + h, n * 3); r.mk(part, mb, mat, 34)
    if rail_:
        rb = MB(); rr = r0 + .02; helix(rb, c, [(rr - .10, -.36), (rr + .12, -.36), (rr + .14, .02), (rr + .10, .10), (rr - .08, .10), (rr - .12, .02)], a0, a1, z0, z1, n * 4); helix(rb, c, [(rr - .10, .92), (rr + .12, .92), (rr + .14, .99), (rr + .06, 1.07), (rr - .04, 1.07), (rr - .12, .99)], a0, a1, z0, z1, n * 4)
        for i in range(n): a = a0 + da * (i + .5); z = z0 - h * (i + .5); lathe(rb, [(.055, .08), (.062, .12), (.034, .18), (.032, .68), (.05, .74), (.062, .84), (.062, .94)], 10, T(*P(rr, a), z))
        r.mk('梯栏', rb, 'trim', 38)
    if carpet:
        c0, c1 = carpet; cp = MB(); nx = 6; rows = []; L = 0; rm = (c0 + c1) / 2
        for i in range(n):
            b0, b1 = a0 + da * (i + .08), a0 + da * (i + 1.08); zt = z0 - h * (i + 1) + .02; rows.append((b0, zt + h, L)); L += h; rows.append((b0, zt, L)); m_ = 3
            for q in range(1, m_): L += abs(da) * rm / m_; rows.append((b0 + (b1 - b0) * q / m_, zt, L))
            L += abs(da) * rm / m_
        vs = [(*P(c0 + (c1 - c0) * j / nx, a), z) for a, z, _ in rows for j in range(nx + 1)]; m = nx + 1
        cp.add(vs, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(rows) - 1) for j in range(nx)], [[(j / nx, rows[i][2]), ((j + 1) / nx, rows[i][2]), ((j + 1) / nx, rows[i + 1][2]), (j / nx, rows[i + 1][2])] for i in range(len(rows) - 1) for j in range(nx)]); r.mk('梯毯', cp, 'carpet', 60, recalc=False)


def revolve(mb, c, prof, segs=96, a0=0.0, a1=TAU):
    """旋转曲面（单面，带砌缝 UV），prof = [(半径, 绝对高度)]"""
    L = [0]
    for a, b in zip(prof, prof[1:]): L.append(L[-1] + math.dist(a, b))
    full = abs(a1 - a0 - TAU) < 1e-6; m = len(prof); n = segs if full else segs + 1; rm = max(p[0] for p in prof); vs = [(c[0] + rr * math.cos(a0 + (a1 - a0) * i / segs), c[1] + rr * math.sin(a0 + (a1 - a0) * i / segs), z) for i in range(n) for rr, z in prof]; fs, us = [], []
    for i in range(segs):
        j = (i + 1) % n if full else i + 1
        for k in range(m - 1):
            if prof[k][0] < 1e-6 and prof[k + 1][0] < 1e-6: continue
            u0, u1 = (a1 - a0) * i / segs * rm, (a1 - a0) * (i + 1) / segs * rm; fs.append((i * m + k, j * m + k, j * m + k + 1, i * m + k + 1)); us.append([(u0, L[k]), (u1, L[k]), (u1, L[k + 1]), (u0, L[k + 1])])
    mb.add(vs, fs, us)


def merid(mb, c, prof, a, w=.30, d=.34):
    """贴在旋转曲面下的一根肋"""
    x = Vector((math.cos(a), math.sin(a), 0)); pts = [Vector((c[0], c[1], z)) + x * rr for rr, z in prof]; k = max(range(len(prof)), key=lambda i: prof[i][1]); sweep(mb, pts, Vector((-x.y, x.x, 0)), rib_profile(w, d), out=Vector((c[0], c[1], prof[0][1] - 3)) + x * (prof[len(prof) // 2][0]))


def dome_prof(ri, zs, rise, eye=0.0, n=26):
    P = arch2d(2 * ri, rise, n); P = [(x, z) for x, z in P if x >= -1e-6]; P.reverse(); out = []
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        out.append((x0, zs + z0))
        if x1 < eye: t = (x0 - eye) / (x0 - x1); out.append((eye, zs + z0 + (z1 - z0) * t)); return out
    out.append((P[-1][0], zs + P[-1][1])); return out


def tunnel(mb, x0, x1, s0, s1, z, rise, n=14, step=1.2):
    A = arch2d(x1 - x0, rise, n); cx = (x0 + x1) / 2; L = [0]
    for a, b in zip(A, A[1:]): L.append(L[-1] + math.dist(a, b))
    k = max(1, int((s1 - s0) / step)); m = len(A); vs = [(cx + x, -(s0 + (s1 - s0) * i / k), z + q) for i in range(k + 1) for x, q in A]
    mb.add(vs, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(k) for j in range(m - 1)], [[((s1 - s0) * i / k, L[j]), ((s1 - s0) * i / k, L[j + 1]), ((s1 - s0) * (i + 1) / k, L[j + 1]), ((s1 - s0) * (i + 1) / k, L[j])] for i in range(k) for j in range(m - 1)])


def arch_rib(mb, x0, x1, s_, z, rise, w=.42, d=.40, n=18, leg=0.0):
    cx = (x0 + x1) / 2; pts = ([Vector((x0, -s_, z - leg))] if leg else []) + [Vector((cx + x, -s_, z + q)) for x, q in arch2d(x1 - x0, rise, n)] + ([Vector((x1, -s_, z - leg))] if leg else []); sweep(mb, pts, (0, 1, 0), rib_profile(w, d), out=(cx, -s_, z))


def window_bank(r, side, x, ss, z, w, sill, sp, rs, glass='glassV', lights=2, bar=.10, depth=.26):
    """一排侧窗（花格 + 玻璃），共用网格。side=1 东墙，-1 西墙"""
    mb = MB(); tracery(mb, w, sill, sp, rs, lambda a, q: Vector((0, a, q)), (1, 0, 0), lights, bar, depth); me = mb.mesh(r.name + '_窗花格', r.m['trim'], 40); gl = pane(w, sill, sp, rs, r.name + '_窗玻璃', r.m[glass], T(.05, 0, 0) @ Rz(Q))
    for s_ in ss: M = T(side * x, -s_, z) @ (I4 if side > 0 else S(-1, 1, 1)); r.put('窗花格', me, M); r.put('窗玻璃', gl, M)


def timber_roof(r, x0, x1, s0, s1, zw, zr, n, mat='beam', brace=True):
    """木屋架：屋脊沿 s，n 榀带弧撑"""
    w = MB(auto=True, seed=n); cx, hw = (x0 + x1) / 2, (x1 - x0) / 2; h = zr - zw
    for i in range(n):
        y = -(s0 + (s1 - s0) * (i + .5) / n)
        for sx in (-1, 1): beam(w, (cx + sx * (hw + .1), y, zw - .12), (cx, y, zr - .16), .24, .34, .03)
        beam(w, (cx - hw * .46, y, zw + h * .52), (cx + hw * .46, y, zw + h * .52), .20, .30, .03); beam(w, (cx, y, zw + h * .52), (cx, y, zr - .3), .20, .20, .03, up=(0, 1, 0)); lathe(w, [(0, -.62), (.06, -.58), (.15, -.44), (.10, -.32), (.16, -.2), (.16, 0)], 12, T(cx, y, zw + h * .52 - .1))
        for sx in (-1, 1):
            pts = [Vector((cx + sx * hw * (1 - .50 * (1 - math.cos(t * Q)) - .02), y, zw - 1.9 + (h * .52 + 1.75) * math.sin(t * Q))) for t in [k / 14 for k in range(15)]]; sweep(w, pts, (0, 1, 0), [(-.10, -.13), (.10, -.13), (.10, .13), (-.10, .13)]); cbox(w, (cx + sx * (hw - .13), y, zw - 1.2), (.26, .24, 2.0), .03)
    for sx in (-1, 1):
        for k in range(1, 5): t = k / 5; beam(w, (cx + sx * hw * (1 - t), -s0, zw + h * t - .02), (cx + sx * hw * (1 - t), -s1, zw + h * t - .02), .16, .18, .02)
        beam(w, (cx + sx * (hw - .08), -s0, zw - .10), (cx + sx * (hw - .08), -s1, zw - .10), .26, .26, .03)
        m = int((s1 - s0) / .5)
        for k in range(m + 1): y = -(s0 + (s1 - s0) * k / m); beam(w, (cx + sx * hw, y, zw + .10), (cx, y, zr + .10), .09, .12)
    r.mk('木屋架', w, mat, 30); pl = MB(auto=True, seed=9); m = int((s1 - s0) / .34); hy = math.hypot(hw, h)
    for sx in (-1, 1):
        for k in range(m): y0, y1 = -(s0 + (s1 - s0) * k / m), -(s0 + (s1 - s0) * (k + 1) / m) + .012; pl.cur = pl.rg.random(); a, b = Vector((cx + sx * (hw + .5), 0, zw - h * .5 / hw + .20)), Vector((cx, 0, zr + .20)); up = Vector((0, 0, .05)); V = [Vector((p.x, y, p.z)) + o for o in (Vector(), up) for p, y in ((a, y0), (a, y1), (b, y1), (b, y0))]; pl.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    r.mk('望板', pl, mat, 30)


def mobius(mb, M, R=1.1, w=.34, th=.035, n=160, hand=1):
    """莫比乌斯环带：半扭一圈"""
    sec = [(-w / 2, -th / 2), (w / 2, -th / 2), (w / 2, th / 2), (-w / 2, th / 2)]; vs = []
    for i in range(n):
        u = TAU * i / n; c, s_ = math.cos(hand * u / 2), math.sin(hand * u / 2)
        for a, b in sec: q = a * c - b * s_; z = a * s_ + b * c; vs.append(M @ Vector(((R + q) * math.cos(u), (R + q) * math.sin(u), z)))
    fs = [(i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k) for i in range(n - 1) for k in range(4)] + [((n - 1) * 4 + k, (n - 1) * 4 + (k + 1) % 4, (k + 3) % 4, (k + 2) % 4) for k in range(4)]; mb.add(vs, fs)


def well_rail(r, x0, x1, s0, s1, z, open_='N'):
    """楼梯井栏杆"""
    mb = MB(); a = {'N': [(x1, s0), (x1, s1), (x0, s1), (x0, s0)], 'S': [(x0, s1), (x0, s0), (x1, s0), (x1, s1)]}[open_]
    for p, q in zip(a, a[1:]): rail(mb, (p[0], -p[1], z), (q[0], -q[1], z), .95)
    r.mk('井栏', mb, 'trim', 38)
