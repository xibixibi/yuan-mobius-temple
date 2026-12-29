# 导出第一步：建整座模型 -> 分组 -> 修面朝向 -> 位置点和路线 -> 镜头场景 -> 存 .blend
# 用法: blender -b --factory-startup --python src_exp/exp_build.py -- 输出.blend [quick]
import sys, os, time, math, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import *
import shots, shots_all, shots_down, rooms_a, rooms_up, rooms_down, kit2
from shots_all import *
import numpy as np, bmesh
from mathutils import Euler
from mathutils.bvhtree import BVHTree
import level_data as L
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT = A_[0]; QUICK = len(A_) > 1 and A_[1] == 'quick'; t0 = time.time(); say = lambda *a: print('EXP %5.0fs' % (time.time() - t0), *a, flush=True)
# ------------------------------------------------------------ 门：交付模型里开到 100 度（闩着的那扇除外）
_door = rooms_a.door
def door_open(r, s_, z, south=1, deg=100, *a, **k): return _door(r, s_, z, south, deg if (deg == 0 or deg >= 60) else 100, *a, **k)
SIGN_M = {}; _rs = {}
def rec(mod):
    f = mod.rule_sign
    def g(r, M, *a, **k): SIGN_M[r.code] = M.copy(); return f(r, M, *a, **k)
    _rs[mod] = f; mod.rule_sign = g
for mod in (rooms_a, rooms_up, rooms_down): mod.door = door_open; rec(mod)
reset(); sc = bpy.context.scene; sc.name = '整座神殿'; m, R = build_all('front'); bpy.context.view_layer.update()
for mod in (rooms_a, rooms_up, rooms_down): mod.door = _door; mod.rule_sign = _rs[mod]
say('build', len(bpy.data.objects))


def part(o): return re.sub(r'(_\d+)?(\.\d+)?$', '', o.name.split('_', 1)[1])
def wmesh(o):
    me = o.data; me.calc_loop_triangles(); nv, nt = len(me.vertices), len(me.loop_triangles); v = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', v); t = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); p = np.empty(nt, np.int32); me.loop_triangles.foreach_get('polygon_index', p); M = np.array(o.matrix_world, np.float64); return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], t.reshape(-1, 3), p


# ------------------------------------------------------------ 分组：左右对称的归“壳”，不对称的归“内容”
rg = np.random.RandomState(1); GRP = {}; REP = []
def symm(obs, n=900):
    V, TT, b = [], [], 0
    for o in obs: v, t, _ = wmesh(o); V.append(v); TT.append(t + b); b += len(v)
    V = np.concatenate(V); TT = np.concatenate(TT); a = np.linalg.norm(np.cross(V[TT[:, 1]] - V[TT[:, 0]], V[TT[:, 2]] - V[TT[:, 0]]), axis=1)
    if a.sum() <= 0: return 0, 0
    i = rg.choice(len(TT), n, p=a / a.sum()); u, w = rg.rand(n), rg.rand(n); q = u + w > 1; u[q], w[q] = 1 - u[q], 1 - w[q]; P = V[TT[i, 0]] + (V[TT[i, 1]] - V[TT[i, 0]]) * u[:, None] + (V[TT[i, 2]] - V[TT[i, 0]]) * w[:, None]; P[:, 0] *= -1; bv = BVHTree.FromPolygons(V.tolist(), TT.tolist(), all_triangles=True); d = np.array([bv.find_nearest(Vector(p))[3] for p in P]); return float(np.percentile(d, 98)), float(d.max())


SIGN = ('仪轨牌框', '仪轨牌面', '仪轨牌题', '仪轨牌字', '灯芯托', '灯芯', '灯芯火'); FORCE = ('圣毯', '梯毯', '长桌椅', '桌旗', '银盘', '长椅', '龛口铁栅', '闸轮'); FLOOR_ = ('地面石板', '地面砖', '门槛石', '走道石板', '渠边石板', '甬道地', '院子铺石', '底层石板', '挑台石板', '木地板', '池沿')
for code, r in R.items():
    P = {}
    for o in r.c.objects: P.setdefault(part(o), []).append(o)
    g = GRP[code] = {'壳': [], '内容': [], '仪轨牌': []}
    for p, obs in P.items():
        if p in SIGN: g['仪轨牌'] += obs; continue
        d98, dm = symm(obs); k = '壳' if p in FLOOR_ or (d98 < .035 and dm < .35 and p not in FORCE) else '内容'; g[k] += obs; REP.append((code, p, k, round(d98, 3), round(dm, 3), len(obs)))
say('grouped'); open(os.path.join(os.path.dirname(OUT) if not QUICK else 'out', '_groups.txt') if QUICK else 'out/_groups.txt', 'w', encoding='utf8').write('\n'.join('%s %s %s %.3f %.3f %d' % q for q in REP))

# ------------------------------------------------------------ 修面朝向：封闭块朝外；敞口面片按“玩家看见的那面”定
W = np.load('out/walk.npz'); CE = W['seen'].astype(np.float64).copy(); CE[:, 1] *= -1; say('walk', CE.shape)
BOX = dict(R01=(.4, 16.6, 12), R02=(16.4, 27.6, 12), R03=(27.4, 45.6, 7.4), R04=(45.4, 62.6, 5), R05=(62.4, 78.6, 7.4), R06=(78.4, 118.6, 7.4), R07=(118.4, 130.6, -.5), R08=(92.4, 118.6, -.5), R09=(45.4, 57.6, 2.7), R10=(57.4, 67.6, -5.7), R11=(67.4, 92.6, -.5), R12=(27.4, 45.6, -.5), R13=(31.4, 49.8, -10), R14=(2, 31.6, -10), R15=(49, 72, -6)); TOPZ = dict(R01=15, R02=15, R03=14, R04=8.6, R05=9, R06=10, R07=9, R08=1.5, R09=8, R10=4, R11=1.2, R12=3.6, R13=-5, R14=-8, R15=-3.6)
def eyes(code, n=260):
    s0, s1, zb = BOX[code]; c = CE[(-CE[:, 1] > s0) & (-CE[:, 1] < s1) & (CE[:, 2] > zb) & (CE[:, 2] < TOPZ[code])]; i = rg.choice(len(c), min(n, len(c)), replace=False); c = c[i].astype(np.float64); h = rg.choice([.7, 1.3, 1.62, 1.62], len(c)); c[:, 2] += h; return c


def islands(me):
    """每个面属于哪个连通块；哪些块有敞口边"""
    nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons); lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv); le = np.empty(nl, np.int32); me.loops.foreach_get('edge_index', le); ls = np.empty(nf, np.int32); me.polygons.foreach_get('loop_start', ls); ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2); lab = np.arange(nv)
    while True:
        a = np.minimum(lab[ev[:, 0]], lab[ev[:, 1]]); n = lab.copy(); np.minimum.at(n, ev[:, 0], a); np.minimum.at(n, ev[:, 1], a); n = n[n]
        if (n == lab).all(): break
        lab = n
    fl = lab[lv[ls]]; cnt = np.bincount(le, minlength=len(me.edges)); opn = np.zeros(nv, bool); opn[lab[ev[cnt == 1, 0]]] = True; return fl, opn


ISL = {}; VOTE = {}
def room_bvh(obs):
    V, TT, own, pol, b = [], [], [], [], 0
    for k, o in enumerate(obs): v, t, p = wmesh(o); V.append(v); TT.append(t + b); own.append(np.full(len(t), k)); pol.append(p); b += len(v)
    V = np.concatenate(V); TT = np.concatenate(TT); return V, TT, np.concatenate(own), np.concatenate(pol), BVHTree.FromPolygons(V.tolist(), TT.tolist(), all_triangles=True)


def face_n(o, f): p = o.data.polygons[f]; return (o.matrix_world.inverted_safe().transposed().to_3x3() @ p.normal).normalized()


for code, r in R.items():
    obs = [o for o in r.c.objects if o.type == 'MESH' and len(o.data.polygons)]; V, TT, own, pol, bv = room_bvh(obs); E = eyes(code); hit = 0
    for k, o in enumerate(obs):
        me = o.data
        if me.name not in ISL: ISL[me.name] = islands(me); VOTE[me.name] = {}
        fl, opn = ISL[me.name]; tri = np.nonzero(own == k)[0]; tf = pol[tri]; il = fl[tf]; mk = opn[il]
        if not mk.any(): continue
        tri, il = tri[mk], il[mk]; od = np.argsort(il, kind='stable'); tri, il = tri[od], il[od]; st = np.nonzero(np.r_[True, il[1:] != il[:-1]])[0]; en = np.r_[st[1:], len(il)]
        for a, b in zip(st, en):
            lab = int(il[a]); vt = VOTE[me.name].setdefault(lab, [0, 0]); ts = tri[a:b] if b - a <= 10 else tri[rg.choice(np.arange(a, b), 10, replace=False)]
            if vt[0] + vt[1] > 60: continue
            for ti in ts:
                c = V[TT[ti]].mean(0); d = np.linalg.norm(E - c, axis=1); near = np.argsort(d)[:60]; n_ = face_n(o, int(pol[ti]))
                for ei in near[::10]:
                    e = Vector(E[ei]); di = (Vector(c) - e); ln = di.length
                    if ln < 1e-3: continue
                    h = bv.ray_cast(e, di / ln, ln + .02)
                    if h[0] is None or own[h[2]] != k: continue
                    f2 = int(pol[h[2]])
                    if int(fl[f2]) != lab: continue
                    q = face_n(o, f2).dot(di)
                    if abs(q) < .02 * ln: continue
                    vt[0 if q < 0 else 1] += 1; hit += 1
    say(code, 'votes', hit, 'tris', len(TT))
FLIP = DBL = UNSEEN = 0
for mn, vt in VOTE.items():
    me = bpy.data.meshes[mn]; fl, opn = ISL[mn]; fs, ds = set(), set()
    for lab, (a, b) in vt.items():
        if a + b == 0: UNSEEN += 1; continue
        if min(a, b) >= 2 and min(a, b) / (a + b) > .15: ds.add(lab)
        elif b > a: fs.add(lab)
    if not fs and not ds: continue
    bm = bmesh.new(); bm.from_mesh(me); ly = (bm.faces.layers.int.get('双面') or bm.faces.layers.int.new('双面')) if ds else None; bm.faces.ensure_lookup_table(); F = [bm.faces[i] for i in np.nonzero(np.isin(fl, list(fs)))[0]] if fs else []; D = [bm.faces[i] for i in np.nonzero(np.isin(fl, list(ds)))[0]] if ds else []; FLIP += len(F); DBL += len(D)
    if F: bmesh.ops.reverse_faces(bm, faces=F)
    if D:
        for q in D: q[ly] = 1
    bm.to_mesh(me); bm.free()
say('flip faces', FLIP, 'double faces', DBL, 'unseen islands', UNSEEN)
def mark(me, labs):
    fl, opn = ISL[me.name]; f = np.isin(fl, list(labs)).astype(np.int32); at = me.attributes.get('双面') or me.attributes.new('双面', 'INT', 'FACE'); old = np.empty(len(f), np.int32); at.data.foreach_get('value', old); at.data.foreach_set('value', np.maximum(old, f))
CLOTH = ('玻璃', '旗', '帘', '帐', '床单', '桌布', '备餐布', '巾', '火', '纸', '叶', '残页', '领用单')
for r in R.values():
    for o in r.c.objects:
        if any(q in part(o) for q in CLOTH) and o.data.name in ISL: fl, opn = ISL[o.data.name]; labs = set(np.unique(fl[opn[fl]]).tolist()); labs and mark(o.data, labs)
# 再撒一遍光线：敞口面片两面都被看见的，标成双面
bpy.context.view_layer.update()
for code, r in R.items():
    obs = [o for o in r.c.objects if o.type == 'MESH' and len(o.data.polygons)]; V, TT, own, pol, bv = room_bvh(obs); E = eyes(code, 900); cnt = {}
    for k in range(60000):
        e = Vector(E[k % len(E)]); d = Vector(rg.normal(size=3)).normalized(); h = bv.ray_cast(e, d, 80)
        if h[0] is None: continue
        o = obs[own[h[2]]]; f = int(pol[h[2]]); fl, opn = ISL.get(o.data.name, (None, None))
        if fl is None or not opn[fl[f]]: continue
        c = cnt.setdefault(o.data.name, {}).setdefault(int(fl[f]), [0, 0]); c[0 if face_n(o, f).dot(d) < 0 else 1] += 1
    nd = 0
    for mn, q in cnt.items():
        labs = {lb for lb, (a, b) in q.items() if b >= 2}; nd += len(labs); labs and mark(bpy.data.meshes[mn], labs)
    say('double', code, nd)
bpy.context.view_layer.update(); BAD = {}
for code, r in R.items():       # 复查：从玩家眼睛高度往四面八方打光线，数打到背面的
    obs = [o for o in r.c.objects if o.type == 'MESH' and len(o.data.polygons)]; V, TT, own, pol, bv = room_bvh(obs); E = eyes(code, 400); N = 14000; bad = tot = 0; who = {}
    for k in range(N):
        e = Vector(E[k % len(E)]); d = Vector(rg.normal(size=3)).normalized(); h = bv.ray_cast(e, d, 80)
        if h[0] is None: continue
        o = obs[own[h[2]]]; tot += 1; tn = h[1]; a, b_, c_ = (Vector(V[i]) for i in TT[h[2]]); q = face_n(o, int(pol[h[2]])).dot(d)
        if q > .02:
            at = o.data.attributes.get('双面'); same = bool(at and at.data[int(pol[h[2]])].value)       # 标了双面的不算错
            for nb in bv.find_nearest_range(h[0], .003):
                if face_n(obs[own[nb[2]]], int(pol[nb[2]])).dot(d) < -.02: same = True; break
            if not same:
                bad += 1; who[part(o)] = who.get(part(o), 0) + 1
                if QUICK and part(o) in ('外圈拱顶', '环形拱顶', '梯井墙', '窗玻璃', '圆墙', '玫瑰窗玻璃', '祭灯台', '底层拱顶') and who[part(o)] <= 12: print('BACK', code, part(o), 'eye', [round(q_, 2) for q_ in e], 'hit', [round(q_, 2) for q_ in h[0]], 'dist %.2f' % h[3])
    BAD[code] = (bad, tot, sorted(who.items(), key=lambda q: -q[1])[:5]); say('check', code, 'back %d / %d' % (bad, tot), BAD[code][2])

# ------------------------------------------------------------ 父级空物体：翻面只改“内容”的 Scale X
def empty(name, coll, parent=None, M=I4, size=.5, kind='PLAIN_AXES'):
    o = bpy.data.objects.new(name, None); o.empty_display_type = kind; o.empty_display_size = size; coll.objects.link(o); o.matrix_world = M
    if parent: o.parent = parent; o.matrix_parent_inverse = I4; o.matrix_basis = parent.matrix_world.inverted() @ M
    return o


NM = {k: v for k, v in L.ROOMS.items()}; ROOT = {}
for code, r in R.items():
    r.c.name = '%s_%s' % (code, NM[code]); root = ROOT[code] = empty('%s_%s' % (code, NM[code]), r.c, size=1.0)
    for k, lab in (('壳', '壳_不动'), ('内容', '内容_翻面'), ('仪轨牌', '仪轨牌_字不翻')):
        c = bpy.data.collections.new('%s_%s' % (code, lab)); r.c.children.link(c); e = empty('%s_%s' % (code, lab), c, root, SIGN_M.get(code, I4) if k == '仪轨牌' else I4, .4)
        for o in GRP[code][k]:
            Mw = o.matrix_world.copy(); r.c.objects.unlink(o); c.objects.link(o); o.parent = e; o.matrix_parent_inverse = I4; o.matrix_basis = (SIGN_M[code].inverted() @ Mw) if k == '仪轨牌' else Mw
bpy.context.view_layer.update(); say('parented'); json.dump([[c, k, round(p.x, 3), round(p.y, 3), round(p.z, 3), s_] for c, r in R.items() for k, p, s_ in r.lights], open('out/_lights.json', 'w'))

# ------------------------------------------------------------ 收口：抬杆不穿墙、灯龛不出外墙、渠口外的水面单独成块
def reshape(nm, fn):
    o = bpy.data.objects[nm]; o.data = o.data.copy(); M = o.matrix_world; Mi = M.inverted(); n = 0
    for v in o.data.vertices:
        w = M @ v.co; q = fn(w.copy())
        if (q - w).length > 1e-5: v.co = Mi @ q; n += 1
    o.data.update(); say('reshape', nm, n)


def at_wall(w): w.x = max(w.x, -6.985); return w
def in_round(w):
    d = math.hypot(w.x, w.y + 8.5)
    if d > 7.86: k = 7.86 / d; w.x *= k; w.y = -8.5 + (w.y + 8.5) * k
    return w


for nm in ('长楼梯间_轿身_02', '长楼梯间_轿饰_02'): reshape(nm, at_wall)
reshape('寝殿_灯龛石壳_01', in_round)
wo = bpy.data.objects['排水暗渠_渠水_01']; far = [p.index for p in wo.data.polygons if max(wo.data.vertices[i].co.y for i in p.vertices) > 20]; assert len(far) == 1, far
w2 = wo.copy(); w2.data = wo.data.copy(); w2.name = '排水暗渠_渠口外水面_01'; wo.users_collection[0].objects.link(w2)
for o, keep in ((wo, False), (w2, True)):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.index in far) != keep], context='FACES'); bm.to_mesh(o.data); bm.free()
bpy.context.view_layer.update(); say('split water', len(wo.data.polygons), len(w2.data.polygons))

# ------------------------------------------------------------ 位置点、路线
PC = bpy.data.collections.new('位置点'); sc.collection.children.link(PC); RC = bpy.data.collections.new('路线'); sc.collection.children.link(RC); P3 = lambda x, s, z: T(x, -s, z)
def sub(nm, par=PC): c = bpy.data.collections.new(nm); par.children.link(c); return c
pr = empty('位置点', PC, size=1); c = sub('道具45件'); e0 = empty('道具45件', c, pr)
KIND = dict(A='通行', B='证物', C='生路')
for k, (n, x, s, z) in L.ITEMS.items(): empty('道具_%s_%s_%s' % (k, KIND[k[-1]], n), c, e0, P3(x, s, z), .18, 'SPHERE')
c = sub('灯龛与结算灯'); e0 = empty('灯龛与结算灯', c, pr); [empty('灯龛_%s_%s' % (r_, NM[r_]), c, e0, P3(x, s, z), .4, 'CONE') for r_, x, s, z in L.LAMPS]; empty('结算灯', c, e0, P3(*L.FINAL), .8, 'CIRCLE')
c = sub('藏点'); e0 = empty('藏点', c, pr); [empty('藏点_%s_%s_%02d' % (r_, t, i + 1), c, e0, P3(x, s, z), .35, 'CUBE') for i, (r_, t, x, s, z) in enumerate(L.HIDES)]
LZ = dict(up=8.0, low=0.0, deep=-5.5)
def zat(lay, x, s): return 13.0 if lay == 'up' and s < 32 else (8.0 if lay == 'up' else (0.0 if lay == 'low' else (-9.0 if s < 41 else -5.5)))
c = sub('巡逻与岗位'); e0 = empty('巡逻与岗位', c, pr)
for i, (who, lay, pts, f) in enumerate(L.PATROL):
    e = empty('巡逻%02d_%s' % (i + 1, who), c, e0, P3(*pts[0], zat(lay, *pts[0])), .3); [empty('巡逻%02d_%s_点%02d' % (i + 1, who, j + 1), c, e, P3(x, s, zat(lay, x, s)), .2, 'SINGLE_ARROW') for j, (x, s) in enumerate(pts)]
YAW = {0: 0, 90: Q, 180: math.pi, 270: -Q}       # 朝向：0 南 90 东 180 北 270 西（局部 -Y 为正面）
for i, (who, lay, x, s, o_) in enumerate(L.POSTS): empty('岗位%02d_%s' % (i + 1, who), c, e0, P3(x, s, zat(lay, x, s)) @ Rz(YAW[o_]), .4, 'SINGLE_ARROW')


def tube(nm, pts, col, rad=.035, lift=.12, closed=False):
    cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); cu.bevel_depth = rad; cu.bevel_resolution = 1; sp.use_cyclic_u = closed
    for p, (x, s, z) in zip(sp.points, pts): p.co = (x, -s, z + lift, 1)
    nm_ = '路线_' + col[0]; mt = bpy.data.materials.get(nm_)
    if not mt: mt = m_emit(nm_, col[1], 1.2); mt.diffuse_color = (*col[1], 1)
    cu.materials.append(mt); o = bpy.data.objects.new(nm, cu); RC.objects.link(o); return o


GO, PA, GR, VI, RE = ('主路线金', (1, .62, .16)), ('绕路浅黄', (1, .80, .42)), ('支线绿', (.35, .85, .40)), ('捷径紫', (.52, .26, 1)), ('巡逻红', (1, .12, .07))
tube('路线_一圈_上层', L.MAIN_UP + L.MAIN_UP2, GO); tube('路线_一圈_下层', L.MAIN_LOW + L.MAIN_DEEP, GO); tube('路线_头一回绕路', L.FIRST_UP + L.FIRST_LOW, PA); tube('路线_奉献库支线', L.BRANCH_LOW, GR)
for t, lay, pts in L.SHORT: tube('捷径_' + t, [(x, s, (13.0 - max(0, min(1, (s - 32.2) / 8.4)) * 5.0) if lay == 'up' and s < 45 else zat(lay, x, s)) for x, s in pts], VI)
for i, (who, lay, pts, f) in enumerate(L.PATROL): tube('巡逻%02d_%s_线' % (i + 1, who), [(x, s, zat(lay, x, s)) for x, s in pts], RE, .02, closed=len(pts) > 2)
say('markers')

# ------------------------------------------------------------ 材质的平均色：视口和 FBX 用
MS = [q for q in {s.material for r in R.values() for o in r.c.all_objects if o.type == 'MESH' for s in o.material_slots if s.material}]; MS.sort(key=lambda q: q.name); n = math.ceil(math.sqrt(len(MS))); ts = bpy.data.scenes.new('色板'); cd = bpy.data.cameras.new('色板'); cd.type = 'ORTHO'; cd.ortho_scale = n * 2.4; co = bpy.data.objects.new('色板', cd); ts.collection.objects.link(co); ts.camera = co; co.matrix_world = T(0, -400, 0) @ Rx(Q); TMP = [co]
for i, mt in enumerate(MS):
    cx, cz = (i % n - (n - 1) / 2) * 2.4, ((n - 1) / 2 - i // n) * 2.4; me = bpy.data.meshes.new('色板'); me.from_pydata([(cx - 1.2, -390, cz - 1.2), (cx + 1.2, -390, cz - 1.2), (cx + 1.2, -390, cz + 1.2), (cx - 1.2, -390, cz + 1.2)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UV'); [setattr(uv.data[k], 'uv', q) for k, q in enumerate(((0, 0), (2.4, 0), (2.4, 2.4), (0, 2.4)))]; me.materials.append(mt); o = bpy.data.objects.new('色板', me); ts.collection.objects.link(o); TMP.append(o)
tw = bpy.data.worlds.new('色板'); ts.world = tw; tw.use_nodes = True; [setattr(q.inputs[0], 'default_value', (1, 1, 1, 1)) or setattr(q.inputs[1], 'default_value', 1.0) for q in tw.node_tree.nodes if q.type == 'BACKGROUND']
setup_cycles(ts, n * 24, n * 24, 24, 0, 'None', 1, 0, .05, 0); ts.view_settings.view_transform = 'Raw'; ts.cycles.use_denoising = False; ts.render.image_settings.file_format = 'OPEN_EXR'; ts.render.filepath = os.path.abspath('out/_swatch.exr'); bpy.ops.render.render(write_still=True, scene=ts.name); im = bpy.data.images.load(os.path.abspath('out/_swatch.exr')); px = np.array(im.pixels[:], np.float32).reshape(n * 24, n * 24, 4)[::-1]; COL = {}
for i, mt in enumerate(MS):
    c = px[(i // n) * 24 + 3:(i // n) * 24 + 21, (i % n) * 24 + 3:(i % n) * 24 + 21, :3].reshape(-1, 3).mean(0); mx = float(c.max()); c = c / mx if mx > 1 else c; COL[mt.name] = [round(float(q), 4) for q in c]; mt.diffuse_color = (*[float(q) for q in c], 1)
bpy.data.images.remove(im); [bpy.data.objects.remove(o, do_unlink=True) for o in TMP]; bpy.data.scenes.remove(ts); bpy.data.worlds.remove(tw); json.dump(COL, open('out/_colors.json', 'w', encoding='utf8'), ensure_ascii=False); say('colors', len(COL), {k: COL[k] for k in list(COL)[:6]})

# ------------------------------------------------------------ 镜头场景：共用同一套模型，按 F12 就是预览图
base((.10, .11, .18), .6); sun((.35, .45, -.8), (1, .95, .88), 2.0, 2); MN = {re.sub(r'\.\d+$', '', o.name) for r in R.values() for o in r.c.all_objects}; MMAT = {q.name: q for q in bpy.data.materials}; KEEPW = {}
VIEWS = [('镜头_主视觉_圣堂', 'hero', 3840, 2160, 'own'), ('镜头_圣堂_正面', 'split_front', 3840, 2160, ''), ('镜头_圣堂_反面', 'split_back', 3840, 2160, 'own')] + [('镜头_%s_%s' % (k.upper(), NM[k.upper()]), k, 2560, 1440, '') for k in ('r01', 'r02', 'r03', 'r04', 'r05', 'r07', 'r08', 'r09', 'r10', 'r11', 'r12', 'r13', 'r14', 'r15')] + [('镜头_整座剖面', 'section', 5440, 1760, '')]
SH = dict(shots.SHOTS); SH.update(shots_all.ALL)
for nm, key, W_, H_, mode in ([] if QUICK else VIEWS):
    s2 = bpy.data.scenes.new(nm); s2.world = bpy.data.worlds.new(nm); before = set(bpy.data.materials)
    with bpy.context.temp_override(scene=s2, view_layer=s2.view_layers[0]): cfg = SH[key]() or {}
    for c in list(s2.collection.children):
        code = c.name[:3]
        if mode == 'own': c.name = 'R06_圣堂_' + ('破败版（第三圈）' if key == 'hero' else '反面'); continue
        for o in list(c.objects):
            if o.type == 'MESH' and re.sub(r'\.\d+$', '', o.name) in MN: bpy.data.objects.remove(o, do_unlink=True)
        c.name = nm + '_人物与临时门'; s2.collection.children.link(R[code].c)
        if not len(c.objects): bpy.data.collections.remove(c)
    if mode != 'own' or key == 'hero':
        for q in [q for q in bpy.data.materials if q not in before]:
            b = re.sub(r'\.\d+$', '', q.name)
            if b in MMAT and q != MMAT[b]: q.user_remap(MMAT[b])
    else:
        for q in [q for q in bpy.data.materials if q not in before and q.users]: q.name = re.sub(r'\.\d+$', '', q.name) + '_反面'
    setup_cycles(s2, W_, H_, 200, cfg.get('exp', 0.0), cfg.get('look', 'AgX - Medium High Contrast'), cfg.get('bounces', 5), cfg.get('clamp', 4.0), cfg.get('noise', .02), cfg.get('vol', 1)); s2.cycles.volume_step_rate = 2.0; s2.render.filepath = '//' + nm
    for me in [q for q in bpy.data.meshes if not q.users]: bpy.data.meshes.remove(me)
    say('view', nm, len(s2.objects))
bpy.data.orphans_purge(do_recursive=True)
setup_cycles(sc, 1920, 1080, 64, 0, 'AgX - Medium High Contrast', 4, 4, .05, 1); sc.render.filepath = '//'
cd = bpy.data.cameras.new('俯看全殿'); cd.lens = 30; cd.clip_end = 600; co = bpy.data.objects.new('俯看全殿', cd); sc.collection.objects.link(co); co.matrix_world = T(0, 0, 0); co.location = (120, 60, 90); co.rotation_euler = (Vector((0, -66, 4)) - co.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
# ------------------------------------------------------------ 打开时的样子、清掉本机路径
for scn in bpy.data.screens:
    for ar in scn.areas:
        for sp in ar.spaces:
            if sp.type == 'VIEW_3D': sp.shading.type = 'SOLID'; sp.shading.color_type = 'MATERIAL'; sp.clip_end = 1000; sp.region_3d.view_distance = 90; sp.region_3d.view_location = (0, -66, 4)
            if sp.type == 'FILE_BROWSER' and sp.params:
                try: sp.params.directory = b'x' * 300; sp.params.directory = b'C:\\'
                except Exception as e: print('fb', e)
say('objects', len(bpy.data.objects), 'meshes', len(bpy.data.meshes), 'mats', len(bpy.data.materials), 'scenes', len(bpy.data.scenes))
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=not QUICK, check_existing=False, relative_remap=False); say('SAVED', OUT, os.path.getsize(OUT) // 1048576, 'MB')
