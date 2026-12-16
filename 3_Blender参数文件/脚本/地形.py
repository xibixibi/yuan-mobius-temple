# -*- coding: utf-8 -*-
"""第三批：地形、溪谷岩石、土路、远平原、灰脊山、远处城市的轮廓。"""
import math, random, bpy
from mathutils import Vector, noise
from 内装工具 import T, Rz, Rx, Ry, SC
CREEK = [(120, 85), (86, 40), (72, 8), (62, -24), (52, -46), (36.5, -62), (29, -77), (25, -98), (8, -122), (-32, -142), (-92, -156), (-200, -170)]
HILLS = [((-64, -34, 14, 48), 7.2, 46), ((-50, -24, 0, 40), 11.8, 13), ((-46, -22, -34, 0), 7.6, 18), ((-90, -47, -46, 20), 3.9, 30), ((-54, -20, -86, -44), 1.6, 26)]
FLATS = [((-19.5, 13, -93, -50), -.25, 9), ((-19, 36, -50, -19), -.25, 8), ((34, 43.5, -38, 26), -.35, 12), ((-19, -8, -118, -90), -.45, 12)]
ROADS = [[(-13.6, -93.2), (-13.8, -100), (-18, -112), (-30, -122), (-52, -130), (-84, -136), (-130, -150), (-186, -168), (-236, -215), (-262, -300), (-246, -440), (-205, -620), (-172, -795)], [(34.9, -32), (39, -31), (41.5, -24), (42, -8), (44, 10), (42, 34), (30, 60), (14, 92), (0, 140), (-6, 190), (18, 290), (70, 440), (90, 700), (40, 1050), (-40, 1480)]]
CITY = (-150.0, -1040.0)                                                    # 城市在溪谷下游方向，建在缓坡上，从铁栅出口抬头能看见
# 建筑占地按墙中线从地形里挖掉，地形边线贴到墙中线上，不会钻进屋里，也不留缝
CUT = [(-20, 12, -50, -20), (-20, 12, -85, -50), (-22.6, -4.6, -92, -85), (12, 34, -50, -20), (12, 37, -56, -36), (-12, 0, -20, -8), (-48, -20, -84, -44), (-41, -27, -44, -32), (-48, -41, -44, -32), (-64, -48, -44, -20),
       (-45, -23, -32, -18), (-40.2, -26.2, -18, 2.2), (-43, -25, 2.2, 8.2), (-37.5, -30.5, 8.2, 16.2), (-41, -27, 16.2, 32.2), (-23, -11, -24, -12), (-11, -3, -24, -12)]
sm = lambda q: (lambda v: v * v * (3 - 2 * v))(max(0., min(1., q)))
drect = lambda x, y, r: math.hypot(max(r[0] - x, 0, x - r[1]), max(r[2] - y, 0, y - r[3]))
def near(x, y):
    """离溪流中线多远，以及那一点的位置"""
    best = (1e9, 0, 0)
    for (ax, ay), (bx, by) in zip(CREEK, CREEK[1:]): dx, dy = bx - ax, by - ay; q = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))); best = min(best, (math.hypot(x - ax - q * dx, y - ay - q * dy), ax + q * dx, ay + q * dy))
    return best
def height(x, y):
    n = 1.1 * noise.noise(Vector((x * .045, y * .045, 3.1))) + .45 * noise.noise(Vector((x * .12, y * .12, 7.7))) + .14 * noise.noise(Vector((x * .35, y * .35, 1.2)))
    r = math.hypot(x + 10, y + 30); h = -1.2 + 2.2 * math.sin(x * .013 + .6) * math.sin(y * .011 + 1.1) * sm((r - 120) / 120) + n
    for rc, z, f in HILLS: h = max(h, h + (z - h) * (1 - sm(drect(x, y, rc) / f))) if z > h else h
    for rc, z, f in FLATS: k = 1 - sm(drect(x, y, rc) / f); h = h * (1 - k) + z * k
    d = near(x, y)[0]; q = max(0, min(1, ((x - 30) * 5 + (y + 56) * -8) / 89)); d = min(d, math.hypot(x - 30 - 5 * q, y + 56 + 8 * q) + 1.2); d2 = d + 1.1 * math.sin(x * .19 + y * .11) + .6 * math.sin(x * .43 - y * .31)
    c = -9.1 + .46 * max(0, d2 - 3.6) ** 1.22 + (n * .8 if d > 4 else 0); v = h - c; s = 1.6; e = min(x + 190, 190 - x, y + 200, 150 - y)
    h = c if v > s else (h if v < -s else min(h, c) - max(0, s - abs(v)) ** 2 / (4 * s)); return h if e > 24 else -1.26 + (h + 1.26) * sm(e / 24)

def build(C):
    f = C.f; axis = lambda a, b, c, d: [a + (b - a) * i / math.ceil((b - a) / 5) for i in range(math.ceil((b - a) / 5))] + [b + i for i in range(int(c - b))] + [c + (d - c) * i / math.ceil((d - c) / 5) for i in range(math.ceil((d - c) / 5) + 1)]
    def mesh(zone, part, vs, fs, mat, smooth=True):
        me = bpy.data.meshes.new(f"{zone}_{part}"); me.from_pydata(vs, [], fs); me.update(); me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons)); me.materials.append(bpy.data.materials[mat]); return C.add(zone, part, me, T((0, 0, 0)))
    X, Y = axis(-190, -75, 65, 190), axis(-200, -112, 45, 150); nx = len(X); co = [[x, y] for y in Y for x in X]
    for (x0, x1, y0, y1) in CUT:
        for j, y in enumerate(Y):
            for i, x in enumerate(X):
                q = co[j * nx + i]
                if y0 - .5 <= y <= y1 + .5: q[0] = x0 if abs(x - x0) <= .5 else x1 if abs(x - x1) <= .5 else q[0]
                if x0 - .5 <= x <= x1 + .5: q[1] = y0 if abs(y - y0) <= .5 else y1 if abs(y - y1) <= .5 else q[1]
    vs = [(x, y, height(x, y)) for x, y in co]; inside = lambda x, y, m=.01: any(r[0] - m < x < r[1] + m and r[2] - m < y < r[3] + m for r in CUT); fs = []
    for j in range(len(Y) - 1):
        for i in range(nx - 1):
            q = (j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
            if not inside(sum(co[k][0] for k in q) / 4, sum(co[k][1] for k in q) / 4): fs.append(q)
    mesh("地形", "地面", vs, fs, "白模_地形")
    def ground(x, y):
        """照着真正的地形网格取高度，粗格子的地方也贴得住"""
        if not (X[0] < x < X[-1] and Y[0] < y < Y[-1]): return -1.26
        i = max(0, min(nx - 2, sum(1 for v in X if v <= x) - 1)); j = max(0, min(len(Y) - 2, sum(1 for v in Y if v <= y) - 1)); u = (x - X[i]) / (X[i + 1] - X[i]); v = (y - Y[j]) / (Y[j + 1] - Y[j]); g = lambda a, b: vs[(j + b) * nx + i + a][2]; return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v
    C.slab("地形", "溪水", -190, 190, -200, 150, -8.62, .02, mat="白模_水")
    BIG = 6000
    for (x0, x1, y0, y1) in ((-BIG, BIG, 150, BIG), (-BIG, BIG, -BIG, -200), (-BIG, -190, -200, 150), (190, BIG, -200, 150)): C.slab("地形", "远平原", x0, x1, y0, y1, -1.26, .5, mat="白模_地形")
    # 土路：贴着地面的一条带子
    for P in ROADS:
        Q = []
        for i in range(len(P) - 1):
            p = [Vector(P[max(0, min(len(P) - 1, i + k))]) for k in (-1, 0, 1, 2)]
            n_ = max(20, int((p[2] - p[1]).length / 6))
            for q in range(n_): u = q / n_; Q.append(.5 * ((2 * p[1]) + (p[2] - p[0]) * u + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * u * u + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * u ** 3))
        Q.append(Vector(P[-1])); rv = []
        for i, p in enumerate(Q):
            d = (Q[min(i + 1, len(Q) - 1)] - Q[max(0, i - 1)]).normalized(); nn = Vector((-d.y, d.x))
            for j in range(7): q = p + nn * 3.4 * (j / 6 - .5) * (1 + .12 * math.sin(i * .9 + j)); rv.append((q.x, q.y, ground(q.x, q.y) + (.09 if 0 < j < 6 else -.12)))
        mesh("地形", "土路", rv, [(i * 7 + j + 1, i * 7 + j, i * 7 + j + 7, i * 7 + j + 8) for i in range(len(Q) - 1) for j in range(6)], "白模_路")
    rocks(C, ground, inside); far(C, mesh); C.ground = ground

# ---------------------------------------------------------------- 溪谷岩石：Poly Haven 的 6 个模型，减面后重复用
def rocks(C, ground, inside):
    f = C.f; R = "白模_岩"; rnd = random.Random(5); big = f.ph("boulder_01", "LOD3", R, .22, (-.11, .03, .0))
    small = [f.ph("rock_moss_set_01", "rock%02d" % i, R, k, at) for i, k, at in ((1, .09, (-2.8, 2.1, 0)), (2, .09, (.05, 2.1, 0)), (4, .09, (-2.6, -1.7, 0)), (5, .06, (.2, -1.6, 0)))] + [f.ph("rock_moss_set_02", "rock%02d" % i, R, .08, at) for i, at in ((7, (-2.95, -.7, 0)), (10, (3.35, -.7, 0)), (11, (-2.1, 1.15, 0)), (13, (2.6, 1.1, 0)))]
    cliff = [(f.ph("rock_face_01", None, R, .16, (.1, 1.9, 0), (0, 2.2, -4.2)), 1.0), (f.ph("rock_face_02", None, R, .11, (-.45, 1.5, 0), (0, 2.2, -4.2)), 1.05), (f.ph("namaqualand_cliff_01", "LOD0", R, .035, (.25, 1.4, 0), (0, 2.2, -4.2)), 1.0)]
    clear = lambda x, y, m: not inside(x, y, m) and math.hypot(x - 30, y + 59) > m + 4.2 and drect(x, y, (28, 34, -72, -56)) > m * .6
    pts = []
    for (ax, ay), (bx, by) in zip(CREEK, CREEK[1:]):
        ln = math.hypot(bx - ax, by - ay); pts += [(ax + (bx - ax) * q / ln, ay + (by - ay) * q / ln, (bx - ax) / ln, (by - ay) / ln) for q in [i + .5 for i in range(int(ln))]]
    core = [p for p in pts if -40 < p[0] < 95 and -150 < p[1] < 45]; n = 0; tries = 0
    while n < 95 and tries < 900:                                                    # 水边的石头，越靠近水越密
        tries += 1; px, py, dx, dy = rnd.choice(core); s = rnd.choice((-1, 1)); d = 2.6 + abs(rnd.gauss(0, 3.2)); x, y = px - dy * s * d, py + dx * s * d; k = rnd.uniform(.45, 1.15)
        if not clear(x, y, 1.6): continue
        C.add("地形", "溪石", rnd.choice(small), T((x, y, ground(x, y) + .02 * k)) @ Rz(rnd.uniform(0, 360)) @ SC(k)); n += 1
    n = 0
    while n < 22 and tries < 2000:
        tries += 1; px, py, dx, dy = rnd.choice(core); s = rnd.choice((-1, 1)); d = rnd.uniform(4.5, 11); x, y = px - dy * s * d, py + dx * s * d; k = rnd.uniform(1.1, 2.9)
        if not clear(x, y, 3.0): continue
        C.add("地形", "巨石", big, T((x, y, ground(x, y) - .16 * k)) @ Rz(rnd.uniform(0, 360)) @ Rx(rnd.uniform(-14, 14)) @ SC(k, k * rnd.uniform(.85, 1.1), k * rnd.uniform(.7, 1.0))); n += 1
    last = []
    while len(last) < 20 and tries < 6000:                                           # 岩壁嵌在溪岸的陡坡上，脸朝水
        tries += 1; px, py, dx, dy = rnd.choice(core); s = rnd.choice((-1, 1)); d = rnd.uniform(7.2, 9.4); x, y = px - dy * s * d, py + dx * s * d
        if not clear(x, y, 5.5) or any(math.hypot(x - a, y - b) < 8.5 for a, b in last): continue
        me, k = rnd.choice(cliff); k *= rnd.uniform(.85, 1.35); ang = math.degrees(math.atan2(py - y, px - x)) + 90 + rnd.uniform(-14, 14); zt = min(ground(x + dy * s * 2.6 * k, y - dx * s * 2.6 * k) - .55 * k, ground(x - dy * s * 3.2 * k, y + dx * s * 3.2 * k) - 3.6 * k); C.add("地形", "溪岸岩壁", me, T((x, y, zt)) @ Rz(ang) @ SC(k, k, k * rnd.uniform(.8, 1.0))); last.append((x, y))

# ---------------------------------------------------------------- 远景
def far(C, mesh):
    for (d0, d1, hh, nx, ny, off, nm) in ((1500, 2500, 300, 170, 34, 5.3, "灰脊山近"), (2900, 4600, 660, 170, 36, 1.9, "灰脊山远")):
        vs = []
        for j in range(ny + 1):
            for i in range(nx + 1):
                u = -1 + 2 * i / nx; v = j / ny; x = u * d1 * 1.25 - 300; y = d0 + (d1 - d0) * v; p = Vector((x / 620 + off, y / 620, off)); n = 0; amp = 1; tot = 0
                for o in range(6): n += amp * (1 - abs(noise.noise(p * (2 ** o)))) ** 2; tot += amp; amp *= .48
                env = math.sin(math.pi * min(1, v * 1.15)) ** .8 * (.35 + .65 * math.exp(-((u + .22) / .55) ** 2)); q = max(0, n / tot - .30) / .70; vs.append((x, y, -6 + hh * env * (q - .42 * max(0, q - .55))))
        mesh("远景", nm, vs, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], "白模_远山")
    # 城市：只有轮廓。一座缓坡，一圈城墙，高低错落的屋顶和几座塔
    cx, cy = CITY; hill = lambda x, y: -3 + 82 * sm(1 - math.hypot((x - cx) / 520, (y - cy) / 380)); n = 44; mesh("远景", "城市坡地", [(cx - 560 + 1120 * i / n, cy - 420 + 840 * j / n, hill(cx - 560 + 1120 * i / n, cy - 420 + 840 * j / n)) for j in range(n + 1) for i in range(n + 1)], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], "白模_地形")
    rnd = random.Random(11); vs, fs = [], []
    def house(x, y, w, d, h, r, a):
        b = len(vs); ca, sa = math.cos(a), math.sin(a); g = hill(x, y) - 4; P = lambda u, v, z: (x + u * ca - v * sa, y + u * sa + v * ca, z); w, d = w / 2, d / 2
        vs.extend([P(-w, -d, g), P(w, -d, g), P(w, d, g), P(-w, d, g), P(-w, -d, g + 4 + h), P(w, -d, g + 4 + h), P(w, d, g + 4 + h), P(-w, d, g + 4 + h), P(-w, 0, g + 4 + h + r), P(w, 0, g + 4 + h + r)]); fs.extend([tuple(i + b for i in q) for q in ((0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7), (4, 5, 9, 8), (6, 7, 8, 9), (3, 2, 1, 0))])
    def tower(x, y, r, h, t, n=8):
        b = len(vs); g = hill(x, y) - 4
        for zz, rr in ((g, r), (g + 4 + h, r), (g + 4 + h, r * 1.12)): vs.extend([(x + rr * math.cos(math.tau * i / n), y + rr * math.sin(math.tau * i / n), zz) for i in range(n)])
        vs.append((x, y, g + 4 + h + t)); fs.extend([(b + k * n + i, b + k * n + (i + 1) % n, b + (k + 1) * n + (i + 1) % n, b + (k + 1) * n + i) for k in range(2) for i in range(n)] + [(b + 2 * n + i, b + 2 * n + (i + 1) % n, b + 3 * n) for i in range(n)] + [tuple(b + i for i in reversed(range(n)))])
    for i in range(210): q = min(abs(rnd.gauss(0, .5)), rnd.uniform(.86, .98)); a = rnd.uniform(0, math.tau); x, y = cx + 300 * q * math.cos(a), cy + 190 * q * math.sin(a); house(x, y, rnd.uniform(14, 30), rnd.uniform(9, 15), rnd.uniform(8, 17) * (1.25 - min(1, q) * .5), rnd.uniform(6, 11), rnd.uniform(-.5, .5) + (math.pi / 2 if rnd.random() < .4 else 0))
    for x, y, r, h, t in ((-12, 10, 8, 46, 44), (16, 10, 8, 46, 38), (-150, 30, 6, 30, 22), (120, -20, 7, 34, 30), (205, 35, 6, 28, 20), (-230, 10, 6, 24, 18), (60, 70, 6, 32, 26)): tower(cx + x, cy + y, r, h, t)
    house(cx + 2, cy - 30, 30, 78, 30, 20, math.pi / 2)                                # 城里的大教堂
    m = 26; wall = [(cx + 345 * math.cos(math.tau * i / m), cy + 225 * math.sin(math.tau * i / m)) for i in range(m)]
    for (ax, ay), (bx, by) in zip(wall, wall[1:] + wall[:1]): house((ax + bx) / 2, (ay + by) / 2, math.hypot(bx - ax, by - ay) + 2, 5, 13, .5, math.atan2(by - ay, bx - ax)); tower(ax, ay, 6, 19, 9, 6)
    mesh("远景", "城市轮廓", vs, fs, "白模_城", False)
