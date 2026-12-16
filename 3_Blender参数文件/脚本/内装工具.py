# -*- coding: utf-8 -*-
"""摆内装用的工具：洞口配件、公开库模型、门、拱顶、占位。由 搭神殿.py 调用。
名字末尾的记号：_占位 = 人物和剧情物件，_掩体 = 能躲人的东西，_可交互 = 门和机关，_路线 = 守卫走的线。"""
import math, os, bpy, bmesh
from mathutils import Matrix, Vector
T = Matrix.Translation
Rz = lambda a: Matrix.Rotation(math.radians(a), 4, 'Z')
Rx = lambda a: Matrix.Rotation(math.radians(a), 4, 'X')
Ry = lambda a: Matrix.Rotation(math.radians(a), 4, 'Y')
SC = lambda a, b=None, c=None: Matrix.Diagonal((a, b or a, c or a, 1))

def eye(w, h, r, n, b=.11):
    """花窗圆环：夹在主拱和小尖拱之间，算出最大能放多大、放多高"""
    if n < 2: return 0.0, 0.0
    hw = w / 2; c = (r * r - hw * hw) / w; R = hw + c; sw = w / n; sr = sw * .92; sp = h - r; ssp = sp - sw * .18
    c2 = (sr * sr - sw * sw / 4) / sw; R2 = sw / 2 + c2; mid = [(i - (n - 1) / 2) * sw for i in range(n)]; best = (0, 0)
    def out(z): return min(math.hypot(abs(m) + c2, z - ssp) - R2 if z > ssp else 9 for m in mid)
    z = ssp
    while z < h:
        k = min(R - math.hypot(c, z - sp) if z > sp else hw, out(z)) - b * .9
        if k > best[0]: best = (k, z)
        z += .01
    return (round(best[0], 2), round(best[1], 2)) if best[0] > .12 else (0.0, 0.0)

class Fit:
    def __init__(s, add, L, lib): s.add, s.L, s.lib, s.doors, s.mesh, s.gid = add, L, lib, [], {}, 0

    # ---------------------------------------------------------------- 洞口配件：墙一摆好就跟着装
    def opening(s, zone, kind, M, w, hh, rise, sill, t):
        """M 在洞口底边中点，X 沿墙，Y 沿墙厚"""
        if kind == "hidden" or w < .3: return
        if kind == "win":
            n = 2 if w > 1.45 else 1; h = hh - sill; a, b = eye(w, h, rise, n)
            s.add(zone, "花窗", "参数_花窗", M @ T((0, 0, sill)), 宽=w, 高=h, 拱高=rise, 分格=n, 圆环半径=a, 圆环高=b, 条宽=.11 if w > 1.2 else .08, 条厚=min(.24, t * .7))
        else: s.add(zone, "石套", "参数_拱圈", M, 洞宽=w, 洞顶高=hh, 拱高=rise, 圈宽=.26 if w > 2.9 else .15, 内凸=.03, 进深=t + .12)

    # ---------------------------------------------------------------- 公开库模型：只取网格，统一成一个颜色，按需减面
    def ph(s, name, pick=None, mat="白模_木", keep=1.0, at=(0, 0, 0), skirt=None):
        """skirt：单面的岩壁扫描件，把开口边往这个方向拉出一圈裙边，从背后看也不漏"""
        k = (name, pick, mat, at)
        if k in s.mesh: return s.mesh[k]
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(s.lib, name + "_1k.fbx")); new = [o for o in bpy.data.objects if o not in before]
        use = [o for o in new if o.type == 'MESH' and (not pick or any(q in o.name for q in pick.split("|")))]
        for o in use:
            if keep < 1: o.modifiers.new("减面", 'DECIMATE').ratio = keep
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
        for o in use:
            e = o.evaluated_get(dg); m = e.to_mesh(); b = len(vs); vs += [tuple(o.matrix_world @ v.co - Vector(at)) for v in m.vertices]; fs += [tuple(i + b for i in p.vertices) for p in m.polygons]; e.to_mesh_clear()
        for o in new: bpy.data.objects.remove(o)
        me = bpy.data.meshes.new("公开库_" + name + ("_" + pick.split("|")[0] if pick else "")); me.from_pydata(vs, [], fs); me.update()
        if skirt:
            bm = bmesh.new(); bm.from_mesh(me); r = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary]); bmesh.ops.translate(bm, vec=skirt, verts=[q for q in r["geom"] if isinstance(q, bmesh.types.BMVert)]); bm.to_mesh(me); bm.free()
        me.materials.append(bpy.data.materials[mat]); s.mesh[k] = me; return me
    def lay(s, zone, part, me, M, tail=""): return s.add(zone, part, me, M, tail=tail)

    # ---------------------------------------------------------------- 门
    def door(s, zone, M, w, hh, rise, t, side=1, hinge=1, opened=True, ang=95, mech=False, double=False, kind="leaf"):
        """side 门开向洞口的哪一侧（局部 Y 的正负），hinge 合页在哪一边（局部 X 的正负）。opened=False 就关着"""
        s.gid += 1; c = M @ Vector((0, 0, 0)); v = M.to_3x3() @ Vector((0, 1, 0)); where = dict(p=[round(q, 3) for q in c], v=[round(v.x, 3), round(v.y, 3)], w=w)
        for h in ((-1, 1) if double else (hinge,)):
            lw = w / 2 if double else w; P = M @ T((h * w / 2, side * (t / 2 + .11), 0)); sw = (1 if h < 0 else -1) * side * ang; now = sw if opened else 0
            col = "白模_机关" if mech else "白模_铁" if kind == "iron" else "白模_木"
            if kind == "leaf": o = s.add(zone, "门扇", "参数_门扇", P @ Rz((180 if h > 0 else 0) + now), tail="_可交互", 洞宽=w, 洞顶高=hh, 拱高=rise, 叶宽=lw, 材质=col)
            elif kind == "castle":                                           # 原模型左扇合页在 x=-1.01，右扇在 x=0.92
                me = s.ph("large_castle_door", "door_left" if h < 0 else "door_right", col, .6, (-1.01, 0, .04) if h < 0 else (.92, 0, .04)); o = s.lay(zone, "城堡门", me, P @ Rz(now) @ SC(lw / .965, 1.2, hh / 2.83), "_可交互")
            else:
                me = s.ph("large_iron_gate", "left_door" if h < 0 else "right_door", col, .45, (-1.43, 0, 0) if h < 0 else (1.43, 0, 0)); o = s.lay(zone, "铁门", me, P @ Rz(now) @ SC(lw / 1.43, 1.2, hh / 2.92), "_可交互")
            s.doors.append(dict(n=o.name, a=round(sw if opened else -sw, 1), g=s.gid, m=1 if mech else 0, o=1 if opened else 0, **where))      # a：在 Unity 里切换一次要转的角度（Unity 偏航和 Blender 反号）
    def hidden(s, zone, M, w, h, t, side, hinge): s.door(zone, M, w, h, 0.0, t, side, hinge, False, 95, True)
    def grille(s, zone, M, w, hh, rise):
        s.gid += 1; o = s.add(zone, "铁栅", "参数_铁栅", M, tail="_可交互", 宽=w - .06, 高=hh, 拱高=rise, 竖条数=max(5, round(w / .2)), 材质="白模_机关"); s.doors.append(dict(n=o.name, a=0, u=round(hh * .86, 2), g=s.gid, m=1, o=0, p=[round(q, 3) for q in M @ Vector((0, 0, 0))], v=[round(q, 3) for q in (M.to_3x3() @ Vector((0, 1, 0)))[:2]], w=w))          # 铁栅往上提

    # ---------------------------------------------------------------- 常用小件
    def box(s, zone, part, x0, x1, y0, y1, z0, z1, mat="白模_墙", tail=""): return s.add(zone, part, "参数_板", T(((x0 + x1) / 2, (y0 + y1) / 2, z1)), tail=tail, 长=x1 - x0, 宽=y1 - y0, 厚=z1 - z0, 材质=mat)
    def person(s, zone, part, x, y, z, yaw=0, h=1.7, guard=False, mat=None, lie=False):
        return s.add(zone, part, "参数_人形", T((x, y, z)) @ Rz(yaw) @ (Rx(-90) if lie else Matrix()), tail="_占位", 身高=h, 守卫=guard, 持矛=guard, 材质=mat or ("白模_守卫" if guard else "白模_人物"))
    def crates(s, zone, x, y, z, w, d, h, tail="_掩体", mat="白模_掩体", yaw=0):
        """把公开库木箱叠成大约 宽×深×高 的一堆"""
        me = s.ph("wooden_crate_02", None, mat, .35); nx, ny, nz = max(1, round(w / 1.2)), max(1, round(d / .58)), max(1, round(h / .5)); sx, sy, sz = w / (nx * 1.2), d / (ny * .56), h / (nz * .45)
        for k in range(nz):
            for i in range(nx - (1 if k == nz - 1 and nx > 1 else 0)):
                for j in range(ny): s.lay(zone, "木箱堆", me, T((x, y, z)) @ Rz(yaw) @ T(((i + .5) * w / nx - w / 2, (j + .5) * d / ny - d / 2, k * h / nz)) @ Rz(2.5 * ((i + j + k) % 3 - 1)) @ SC(sx * .97, sy * .97, sz), tail)
    def barrels(s, zone, pts, z, k=1.0):
        me = s.ph("wine_barrel_01", None, "白模_木", .34)
        for i, q in enumerate(pts): s.lay(zone, "木桶", me, T((q[0], q[1], z + (q[2] if len(q) > 2 else 0))) @ Rz(37 * i) @ SC(k))
    def table(s, zone, part, x0, x1, y0, y1, z, h, **kw):
        a, b = x1 - x0, y1 - y0; s.add(zone, part, "参数_桌", T(((x0 + x1) / 2, (y0 + y1) / 2, z)) @ Rz(90 if b > a else 0), 长=max(a, b), 宽=min(a, b), 高=h, **kw)
    def sedan(s, zone, x, y, h, tail="_掩体"):
        """神子的轿子，轿身沿 Y"""
        m = "白模_掩体"; s.box(zone, "轿身", x - .85, x + .85, y - 1.35, y + 1.35, h + .5, h + 2.0, m, tail); s.add(zone, "轿顶", "参数_锥台", T((x, y, h + 2.0)), tail=tail, 长=1.95, 宽=2.95, 顶长=.1, 顶宽=.4, 高=.75, 材质=m)
        for q in (-1, 1):
            s.box(zone, "轿杠", x + q * .78 - .045, x + q * .78 + .045, y - 2.5, y + 2.5, h + .72, h + .81, m, tail)
            for r in (-1, 1): s.box(zone, "轿脚", x + q * .75 - .06, x + q * .75 + .06, y + r * 1.2 - .06, y + r * 1.2 + .06, h, h + .5, m, tail)
    def cart(s, zone, x, y, h):
        w = "白模_木"; s.box(zone, "板车", x - 1.3, x + 1.3, y - .7, y + .7, h + .7, h + .8, w)
        for q in (-1, 1):
            s.box(zone, "板车栏", x - 1.3, x + 1.3, y + q * .68 - .03, y + q * .68 + .03, h + .8, h + 1.2, w); s.box(zone, "板车辕", x + 1.3, x + 2.5, y + q * .45 - .04, y + q * .45 + .04, h + .62, h + .7, w)
            s.add(zone, "车轮", "参数_转轮", T((x - .2, y + q * .82, h + .58)), 半径=.55, 辐条数=10, 粗=.06, 把手=False, 材质=w)
    def route(s, zone, pts, z, loop=False):
        """守卫走的线：贴地的红条，每段中间一个箭头"""
        q = list(pts) + ([pts[0]] if loop else [])
        for a, b in zip(q, q[1:]):
            d = math.hypot(b[0] - a[0], b[1] - a[1]); M = T((a[0], a[1], z)) @ Rz(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
            s.add(zone, "守卫走线", "参数_板", M @ T((d / 2, 0, .035)), tail="_路线", 长=d + .08, 宽=.08, 厚=.03, 材质="白模_路线"); s.add(zone, "守卫走线箭头", "参数_柱锥", M @ T((d / 2, 0, .004)), tail="_路线", 边数=3, 底半径=.26, 顶半径=.26, 高=.04, 材质="白模_路线")

    # ---------------------------------------------------------------- 拱顶
    def vaults(s, zone, xs, ys, z, rx, ry, rd, holes=(), shafts=(), **kw):
        """xs、ys 是开间分界线，一格一间"""
        for a, b in zip(xs, xs[1:]):
            for j, (c, d) in enumerate(zip(ys, ys[1:])):
                q = dict(kw); cx, cy = (a + b) / 2, (c + d) / 2; hole = [h[2] for h in holes if abs(h[0] - cx) < .5 and abs(h[1] - cy) < .5]
                if hole: q.update(中孔半径=hole[0], 拱心石=0.0)
                for hx, hy, hr in shafts:                                     # 旋梯石筒：凡是碰到的开间都让开
                    if math.hypot(max(a - hx, 0, hx - b), max(c - hy, 0, hy - d)) < hr + .3: q.update(让位半径=hr, 让位X=hx - cx, 让位Y=hy - cy)
                s.add(zone, "肋拱顶", "参数_肋拱顶", T((cx, cy, z)), X跨=b - a, Y跨=d - c, X拱高=rx, Y拱高=ry, 对角拱高=rd, 南横肋=True, 北横肋=j == len(ys) - 2, **q)
    def corbels(s, zone, pts, z, h=.6, r=.32):
        for x, y in pts: s.add(zone, "牛腿", "参数_牛腿", T((x, y, z)), 高=h, 半径=r)

# ==================================================================== 门：自动挑一个不碰墙、不挡路的开法
def doors(f, L, WALLS, OPS):
    """OPS：(层, 空间, 矩阵, 宽, 顶高, 拱高, 墙厚, 种类)"""
    walls = []
    for w in WALLS:
        v = abs(w[1] - w[3]) < 1e-6; e = w[5] / 2; walls.append((w[0], min(w[1], w[3]) - (e if v else 0), max(w[1], w[3]) + (e if v else 0), min(w[2], w[4]) - (0 if v else e), max(w[2], w[4]) + (0 if v else e)))
    ways = {}; solid = [(q[1], q[2], q[3], q[4], q[5]) for q in L.STAIRS] + [(q[0], q[2], q[3], q[4], q[5]) for q in L.FURN if q[1] not in ("床台", "神座台", "壁画", "灶台", "书桌")] + [(v, q[1] - q[3] - .3, q[1] + q[3] + .3, q[2] - q[3] - .3, q[2] + q[3] + .3) for q in L.SPIRALS for v in q[5]]
    for r in L.R.values():
        for lv, p in r: ways.setdefault(lv, []).extend(zip(p, p[1:]))
    ways.setdefault("U", []).append(((-48.95, -24.6), (-48.95, -33.9)))
    def dseg(p, a, b): dx, dy = b[0] - a[0], b[1] - a[1]; q = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy + 1e-9))); return math.hypot(p[0] - a[0] - q * dx, p[1] - a[1] - q * dy)
    drect = lambda p, r: math.hypot(max(r[1] - p[0], 0, p[0] - r[2]), max(r[3] - p[1], 0, p[1] - r[4]))
    at = lambda M, x=0, y=0: tuple((M @ Vector((x, y, 0)))[:2]); cen = [(o[0], at(o[2]), o[3]) for o in OPS]; rep = []
    for (lv, zone, M, w, hh, rise, t, kind) in OPS:
        c = at(M); north = at(M, 0, 1)
        if kind == "gate": f.door(zone, M, w, hh, rise, t, 1 if north[1] > c[1] else -1, 1, True, 92, False, True); continue
        if kind == "lock":
            if abs(c[0] + 6.67) < .1: f.door(zone, M, w, hh, rise, t, -1 if north[0] > c[0] else 1, 1, False, 100, True, True, "castle")
            elif abs(c[0] - 3.5) < .1: f.grille(zone, M, w, hh, rise)
            elif abs(c[0] - 34) < .1: f.door(zone, M, w, hh, 0, 0, 1 if north[0] < c[0] else -1, 1, False, 95, True, True, "iron")
            else: f.door(zone, M, w, hh, rise, t, 1, 1, False, 95, True)
            continue
        if kind != "door": continue
        if abs(c[0] + 34) < .1 and abs(c[1] - 16.2) < .1: f.door(zone, M, w, hh, rise, t, 1 if north[1] > c[1] else -1, 1, True, 100, False, True, "castle"); continue
        best = None
        for side in (1, -1):
            for hinge in (1, -1):
                for ang in (172, 92):
                    d = (1 if hinge < 0 else -1) * side * ang; R = M @ T((hinge * w / 2, side * (t / 2 + .11), 0)) @ Rz((180 if hinge > 0 else 0) + d); pts = [at(R, w * k / 8) for k in range(1, 9)]
                    cw = min((drect(p, q) for p in pts for q in walls if q[0] == lv), default=9); cr = min((dseg(p, a, b) for p in pts for a, b in ways.get(lv, [])), default=9); cf = min((drect(p, q) for p in pts for q in solid if q[0] == lv), default=9)
                    co = min((math.hypot(p[0] - q[1][0], p[1] - q[1][1]) - q[2] / 2 for p in pts for q in cen if q[0] == lv and q[1] != c), default=9)
                    sc = min(cw / .05, 1) + min(cr / .42, 1) * 2 + min(cf / .1, 1) + min(max(co, 0) / .1, 1) + (.06 if ang == 172 else 0) + .001 * min(cr, 3)
                    if best is None or sc > best[0]: best = (sc, side, hinge, ang, cw, cr, cf, co)
        _, side, hinge, ang, cw, cr, cf, co = best; f.door(zone, M, w, hh, rise, t, side, hinge, True, ang)
        if cw < .03 or cr < .36 or cf < .05 or co < 0: rep.append((zone, tuple(round(q, 1) for q in c), ang, f"离墙 {cw:.2f} 离动线 {cr:.2f} 离家具 {cf:.2f} 离别的门 {co:.2f}"))
    print("门", len(f.doors), "扇；要人工看一眼的", len(rep))
    for q in rep: print("   ", q)
