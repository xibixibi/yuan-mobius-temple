# 走查：0.2 米一格铺满可站的地面，从寝殿出发往外走（台阶 ≤0.35，净高 ≥1.85，身体半径 0.3）
import sys, os, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import *
import shots, shots_all
import numpy as np
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]; t0 = time.time()
reset(); m, R = shots_all.build_all('front'); bpy.context.view_layer.update()
SKIP = ('门扇', '门闩', '门铁', '火', '烛', '蜡', '灯', '字', '题', '链', '帘', '帐', '毯', '旗', '光锥', '雾', '水', '白沫', '苔', '纸', '书', '巾', '布', '床单', '干草', '玻璃', '栅光', '徽', '镇纸', '粉笔', '领用单', '匣', '鞋', '铃', '盘', '碗', '杯', '刀', '瓜', '面包', '铜锅', '银针', '绳', '吊')
KEEP = ('地面', '台阶', '铜栅', '木桥', '平台')
dg = bpy.context.evaluated_depsgraph_get(); VS, TS, OWN, names = [], [], [], []; base = 0
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    n = o.name.split('_', 1)[-1]
    if any(k in n for k in SKIP) and not any(k in n for k in KEEP): continue
    me = o.data; me.calc_loop_triangles(); nv, nt = len(me.vertices), len(me.loop_triangles)
    if not nt: continue
    v = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); M = np.array(o.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]; t = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); VS.append(v); TS.append(t.reshape(-1, 3) + base); OWN.append(np.full(nt, len(names), np.int32)); names.append(o.name); base += nv
V = np.concatenate(VS); TT = np.concatenate(TS); OWN = np.concatenate(OWN); print('WALK tris %d objs %d %.1fs' % (len(TT), len(names), time.time() - t0)); bvh = BVHTree.FromPolygons(V.tolist(), TT.tolist(), all_triangles=True); print('WALK bvh %.1fs' % (time.time() - t0))
G = .2; down, up = Vector((0, 0, -1)), Vector((0, 0, 1)); DIR = [Vector((math.cos(a), math.sin(a), 0)) for a in [TAU * k / 8 for k in range(8)]]
cells = {}        # (i,j) -> [z...]
nx0, nx1, ns0, ns1 = int(-16.4 / G), int(16.4 / G), int(1.0 / G), int(131 / G)
def stand(x, y, z):
    for h in (.45, 1.0, 1.55):
        p = Vector((x, y, z + h))
        for d in DIR:
            if bvh.ray_cast(p, d, .30)[0] is not None: return False
    return True
rays = 0
for j in range(ns0, ns1 + 1):
    y = -j * G + .013
    for i in range(nx0, nx1 + 1):
        x = i * G + .007; L = []
        for ox, oy in ((0, 0), (.06, .05), (-.05, -.06)):      # 三点取样，免得正好落在石板缝里
            z = 29.0; last = None
            for _ in range(60):
                h = bvh.ray_cast(Vector((x + ox, y + oy, z)), down, 60); rays += 1
                if h[0] is None: break
                hz = h[0].z
                if abs(h[1].z) > .70 and not (last is not None and last - hz < .5):
                    u = bvh.ray_cast(Vector((x + ox, y + oy, hz + .03)), up, 1.85); rays += 1
                    if u[0] is None:
                        last = hz
                        if not any(abs(q - hz) < .16 for q in L): L.append(hz)
                z = hz - .02
        if L: cells[i, j] = L
print('WALK cells %d rays %d %.1fs' % (sum(map(len, cells.values())), rays, time.time() - t0))
ok = {}
def good(i, j, z):
    k = (i, j, round(z, 2))
    if k not in ok: ok[k] = stand(i * G + .007, -j * G + .013, z)
    return ok[k]
def start_near(x, s, z):
    best = None
    for (i, j), L in cells.items():
        d = math.hypot(i * G - x, j * G - s)
        if d < 1.2:
            for q in L:
                if abs(q - z) < .4 and good(i, j, q) and (best is None or d < best[0]): best = (d, i, j, q)
    return best[1:]
seen = {}; st = start_near(2.2, 10.5, 13.0); Q_ = collections.deque([st]); seen[st[0], st[1], round(st[2], 2)] = None
while Q_:
    i, j, z = Q_.popleft()
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        for q in cells.get((i + di, j + dj), ()):
            k = (i + di, j + dj, round(q, 2))
            if k in seen or abs(q - z) > .36: continue
            if not good(i + di, j + dj, q): continue
            seen[k] = (i, j, round(z, 2)); Q_.append((i + di, j + dj, q))
print('WALK reached %d %.1fs' % (len(seen), time.time() - t0))
BOX = dict(R01=(1, 16, 12, 16), R02=(17, 27, 12, 16), R03=(28, 45, 7.5, 16), R04=(46, 62, 7.5, 10), R05=(63, 78, 7.5, 10), R06=(79, 118, 7.5, 10), R07=(119, 130, -.5, 10), R08=(93, 118, -.5, 3), R11=(68, 92, -.5, 3), R10=(58, 67, -5.6, 3.6), R09=(46, 57, 3, 5), R12=(28, 45, -.5, 3.6), R13=(32, 43, -9.5, -5), R15=(49.5, 71.5, -5.8, -4), R14=(2.5, 31, -10.5, -7.5))
for c, (a, b, z0, z1) in BOX.items():
    allc = [(i, j, q) for (i, j), L in cells.items() if a <= j * G <= b for q in L if z0 <= q <= z1 and good(i, j, q)]; got = [k for k in seen if a <= k[1] * G <= b and z0 <= k[2] <= z1]; print('ROOM %s reach %d / %d  (%.0f%%) zmin %.2f zmax %.2f' % (c, len(got), len(allc), 100 * len(got) / max(1, len(allc)), min([k[2] for k in got], default=0), max([k[2] for k in got], default=0)))
# 中轴各段
for a, b, z in ((16, 17, 13), (27, 28, 13), (45, 46, 8), (62, 63, 8), (78, 79, 8), (118, 119, 8), (118, 119, 0), (92, 93, 0), (67, 68, 0), (62.8, 63.9, 0), (57, 58, 3.2), (45, 46, 3.2), (43.4, 49.2, -5.5), (31, 32, -9)):
    s = (a + b) / 2; j = round(s / G); w = [i * G for i in range(-12, 13) if any(k[0] == i and k[1] == j and abs(k[2] - z) < .4 for k in [(i, j, round(q, 2)) for q in cells.get((i, j), ())] if k in seen)]; print('DOOR s%.1f z%.1f  %s' % (s, z, ('x %.1f..%.1f' % (min(w), max(w))) if w else 'BLOCKED'))
np.savez(OUT, seen=np.array([[k[0] * G, k[1] * G, k[2]] for k in seen], np.float32), allc=np.array([[i * G, j * G, q] for (i, j), L in cells.items() for q in L], np.float32)); print('WALK done %.1fs' % (time.time() - t0))
# 中轴逐格诊断：能到的最远处往前，看是谁挡着
def why(x, y, z):
    out = {}
    for h in (.45, 1.0, 1.55):
        for d in DIR:
            q = bvh.ray_cast(Vector((x, y, z + h)), d, .30)
            if q[0] is not None: n = names[OWN[q[2]]]; out[n] = min(out.get(n, 9), round(q[3], 2))
    return out
import json
diag = os.environ.get('DIAG', '')
for seg in [q for q in diag.split(';') if q]:
    x, a, b, z = map(float, seg.split(',')); i = round(x / G)
    for j in range(round(a / G), round(b / G) + 1):
        L = cells.get((i, j), []); near_ = [q for q in L if abs(q - z) < 1.2]; print('DIAG x%.1f s%.1f' % (i * G, j * G), [(round(q, 2), 'reach' if (i, j, round(q, 2)) in seen else ('ok' if good(i, j, q) else why(i * G + .007, -j * G + .013, q))) for q in near_] or ('no floor; down hit ' + str((lambda h: (names[OWN[h[2]]], round(h[0].z, 2)) if h[0] is not None else None)(bvh.ray_cast(Vector((i * G + .007, -j * G + .013, z + 1.2)), down, 5)))))
for mp in [q for q in os.environ.get('MAP', '').split(';') if q]:
    a, b, z0, z1 = map(float, mp.split(',')); print('MAPP s%.1f-%.1f z%.1f..%.1f' % (a, b, z0, z1)); rows = []
    for j in range(round(a / G), round(b / G) + 1):
        row = ''
        for i in range(-36, 37):
            L = [q for q in cells.get((i, j), []) if z0 <= q <= z1]; row += ' ' if not L else ('o' if any((i, j, round(q, 2)) in seen for q in L) else ('.' if any(good(i, j, q) for q in L) else 'x'))
        print('MAPP %5.1f |%s|' % (j * G, row))
