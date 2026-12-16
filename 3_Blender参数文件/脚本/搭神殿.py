# -*- coding: utf-8 -*-
"""按 布局表.py 摆出整座神殿，存成 .blend，并按空间导出 FBX 和给 Unity 用的清单。
用法：blender -b --factory-startup --python 搭神殿.py -- <输出 blend> <FBX 文件夹> <清单 json>"""
import sys, os, math, json, importlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Matrix, Vector, noise
K = importlib.import_module("参数构件"); L = importlib.import_module("布局表"); FT = importlib.import_module("内装工具"); IN = importlib.import_module("内装"); EX = importlib.import_module("外观"); TE = importlib.import_module("地形"); RU = importlib.import_module("残破")
OUT_BLEND, OUT_FBX, OUT_JSON = sys.argv[sys.argv.index("--") + 1:][:3]
T = Matrix.Translation
Rz = lambda a: Matrix.Rotation(math.radians(a), 4, 'Z')
U, G, B, D = "U", "G", "B", "D"
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
K.build_all()

# ---------------------------------------------------------------- 按空间分组、统一命名：空间_构件_编号
ZONES = ["寝殿", "大楼梯", "餐厅", "授课室", "圣堂", "厨房食材窖", "神职楼", "正门", "纪念厅", "内部厅", "奉献库", "杂役院", "墓窖门厅", "墓窖", "水闸室", "暗渠", "南广场", "露台和供品廊", "地形", "钟楼", "圣堂残破层", "远景"]
COL = {}; NUM = {}
for i, z in enumerate(ZONES): c = bpy.data.collections.new(f"{i+1:02d}_{z}"); bpy.context.scene.collection.children.link(c); COL[z] = c
def add(zone, part, group, M, tail="", **kw):
    """group 是参数构件的名字，或者一个现成的网格（公开库模型）"""
    k = (zone, part); NUM[k] = NUM.get(k, 0) + 1; nm = f"{zone}_{part}_{NUM[k]:02d}{tail}"
    if isinstance(group, str): return K.place(nm, group, M, COL[zone], **kw)
    ob = bpy.data.objects.new(nm, group); COL[zone].objects.link(ob); ob.matrix_world = M; return ob
FIT = FT.Fit(add, L, os.path.join(HERE, "..", "..", "_制作工程", "PolyHaven原件")); OPS = []; OPEN = []                                  # OPEN：墙上每个洞口的位置，给漏缝检查用

def zone_of(lv, x, y):
    if lv == U:
        if y > 2.1: return "寝殿"
        if x < -48.3: return "神职楼"
        if x < -41 and -44 < y < -31.9: return "神职楼"
        if x > -26 and y > -24.5 and y < -15 or x > -23.5 and y > -24.5: return "厨房食材窖"
        if y > -18.01 and x < -26: return "大楼梯"
        if y > -32.01: return "餐厅"
        if x > -19.9 and y < -41: return "正门"
        if y > -43.9: return "授课室"
        return "圣堂"
    if lv == D: return "神职楼"
    if lv == B: return "墓窖"
    if y < -84 or (x > -5 and y < -50.5): return "南广场"
    if y > -19.9 and x <= .1: return "水闸室"
    if x <= -6.6: return "纪念厅"
    if x <= .1: return "内部厅"
    if y < -41.9 and x <= 12.1: return "墓窖门厅"
    if x <= 12.1 and y > -32.1: return "奉献库"
    return "杂役院"

# ---------------------------------------------------------------- 墙
def rise(kind, w, hh, lv):
    if kind == "hidden": return 0.0
    if lv == B: return w / 2
    return min(w * .87, hh * .62)
def sill(hh): return .9 if hh < 2.6 else 1.4 if hh < 3.8 else 1.2 if hh < 4.5 else 1.8 if hh < 7 else 3.2
WALLS = []
for (lv, x0, y0, x1, y1, t, z, h, op) in L.WALLS:
    op = [list(o) for o in op]
    if lv == G and h == 8 and y0 > -84.9 and y1 > -84.9: h = 7.2                       # 上面由楼板封到 +8
    if lv == G and (x0, y0, x1) == (12, -20, 34): op = []                               # 院北墙那个口在送货梯正下方，平面上只是示意，实墙封住
    if lv == U and x0 == x1 == -23 and y0 >= -18: h = 6.0
    if lv == U and (x0, y0, x1, y1) in ((-41, -44, -41, -32), (-27, -44, -27, -32)): h = 10.0
    if lv == U and z == 13 and h in (5.5, 5): h = 6.5 if abs(y1 - y0) < 1e-6 or x0 in (-38.0, -30.0) else 6.5
    if lv == B and (x0, y0, x1, y1) == (12.0, -50.0, 12.0, -20.0): op = [[-46.5, 2.4, 3.2, "arch"], [-31.0, 1.0, 2.1, "hidden"]]
    if lv == D and x0 == x1 == -51: op = [[-24.9, .9, 2.2, "door"] if abs(o[0] + 24.4) < .01 else o for o in op]
    WALLS.append([lv, x0, y0, x1, y1, t, z, h, op])
WALLS += [
 [U, -40.2, -18, -27.8, -18, .8, 16.6, 5.8, []], [U, -40.2, 2.2, -27.8, 2.2, .5, 19.5, 2.9, []],                                        # 大楼梯厅南端，餐厅屋顶以上
 [U, -41, -32, -27, -32, .9, 16.6, 1.4, []],                                            # 授课室北墙高出餐厅的部分
 [U, -41, -44, -27, -44, 1.2, 20.6, 9.4, []], [U, -41, -84, -27, -84, 1.2, 20.6, 9.4, []],
]
WALLS += [[G, 34, -50, 34, -40, .9, 4, 1, []]]                                             # 马厩东头补到屋顶高
def is_h(w): return abs(w[4] - w[2]) < 1e-6
def touch(w, x, y, full=False):
    """端点 (x,y) 处有没有与 w 垂直、高度重叠的墙；返回最厚的那道。full 时连同它顶到多高一起返回"""
    best = 0; top = -99
    for q in WALLS:
        if q is w or q[0] != w[0] or is_h(q) == is_h(w): continue
        if min(q[6] + q[7], w[6] + w[7]) - max(q[6], w[6]) < .5: continue
        if is_h(q): ok = min(q[1], q[3]) - .05 <= x <= max(q[1], q[3]) + .05 and abs(q[2] - y) < .05
        else: ok = min(q[2], q[4]) - .05 <= y <= max(q[2], q[4]) + .05 and abs(q[1] - x) < .05
        if ok: best = max(best, q[5]); top = max(top, q[6] + q[7])
    return (best, top) if full else best
def wall(zone, part, lv, x0, y0, x1, y1, t, z, h, op, ext=(0, 0), mat=None, bare=False):
    hor = abs(y1 - y0) < 1e-6; a, b = sorted((x0, x1) if hor else (y0, y1)); a -= ext[0]; b += ext[1]; c = y0 if hor else x0
    op = sorted(op, key=lambda o: o[0]); cut = [a] + [((p[0] + p[1] / 2) + (q[0] - q[1] / 2)) / 2 for p, q in zip(op, op[1:])] + [b]
    for i in range(max(1, len(op))):
        s0, s1 = (cut[i], cut[i + 1]) if op else (a, b); mid = (s0 + s1) / 2; kw = dict(长=s1 - s0, 厚=t, 高=h)
        if mat: kw["材质"] = mat
        nm = part
        if op:
            cc, w, hh, kind = op[i][:4]; kw.update(洞宽=w, 洞顶高=hh, 拱高=rise(kind, w, hh, lv), 洞偏移=cc - mid, 窗台高=sill(hh) if kind == "win" else 0.0)
            if kind == "win": kw["拱高"] = min(kw["拱高"], (hh - kw["窗台高"]) * .72)
            if len(op[i]) > 4: kw.update(op[i][4])
            nm = {"win": "窗墙", "hidden": "暗门墙", "lock": "锁门墙"}.get(kind, "门墙")
        add(zone, nm, "参数_墙", T((mid, c, z)) if hor else T((c, mid, z)) @ Rz(90), **kw)
        if op: OPEN.append([cc if hor else c, c if hor else cc, z + kw["窗台高"], z + hh, w / 2, 0 if hor else 1])
        if op and not bare: M = T((cc, c, z + kw["窗台高"] * (kind != "win"))) if hor else T((c, cc, z + kw["窗台高"] * (kind != "win"))) @ Rz(90); hh_ = hh - kw["窗台高"] * (kind != "win"); FIT.opening(zone, kind, M, w, hh_, kw["拱高"], kw["窗台高"], t); OPS.append((lv, zone, M, w, hh_, kw["拱高"], t, kind))
for w in WALLS:
    lv, x0, y0, x1, y1, t, z, h, op = w; hor = is_h(w); lo, hi = ((min(x0, x1), y0), (max(x0, x1), y0)) if hor else ((x0, min(y0, y1)), (x0, max(y0, y1)))
    e = [touch(w, *lo) / 2, touch(w, *hi) / 2]
    if not hor: e = [-e[0], -e[1]]                                                      # 横墙压到角上，竖墙顶在横墙面上，不重叠
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    wall(zone_of(lv, mx, my), "实墙", lv, x0, y0, x1, y1, t, z, h, op, e)
    if not hor:                                                                         # 横墙比竖墙矮的墙角，上面缺的一截补上
        for (cx_, cy_), s in ((lo, 1), (hi, -1)):
            b_, tp = touch(w, cx_, cy_, True)
            if b_ and tp < z + h - .05: FIT.box(zone_of(lv, mx, my), "墙角补块", cx_ - t / 2, cx_ + t / 2, min(cy_, cy_ + s * b_ / 2), max(cy_, cy_ + s * b_ / 2), tp, z + h)
# 圣堂中殿：束柱（内装.py）顶上的连拱墙，再往上是高窗
for x in (-41, -27):
    ys = [-46.8] + [-46.5 - 5 * i for i in range(1, 7)] + [-81.2]
    wall("圣堂", "连拱墙", U, x, -83.4, x, -44.6, 1.2, 16.6, 4.0, [[c, 3.4 if i in (0, 7) else 3.8, 3.3, "arch", dict(拱高=3.3)] for i, c in enumerate(ys)], bare=True)
    wall("圣堂", "高窗墙", U, x, -83.4, x, -44.6, 1.2, 20.6, 9.4, [[c, 2.4, 7.6, "win", dict(窗台高=2.0, 拱高=2.1)] for c in ys])
# 玫瑰窗的圆洞：圆心 +23.05，半径 4.3
for o in [o for o in COL["圣堂"].objects if abs(o.location.y + 84) < .1 and abs(o.location.x + 34) < .1]: K.REG[:] = [q for q in K.REG if q[0] != o]; bpy.data.objects.remove(o)
for s in (-1, 1): add("圣堂", "端墙", "参数_墙", T((-34 + s * 10.725, -84, 8)), 长=7.45, 厚=1.2, 高=12.6, 洞宽=1.9, 洞顶高=9.2, 拱高=1.8, 窗台高=4.0); FIT.opening("圣堂", "win", T((-34 + s * 10.725, -84, 8)), 1.9, 9.2, 1.8, 4.0, 1.2)
add("圣堂", "玫瑰窗墙", "参数_墙", T((-34, -84, 18.4)), 长=14, 厚=1.2, 高=11.6, 洞宽=8.6, 洞顶高=8.95, 拱高=4.3, 窗台高=.35, 底弧高=4.3)
wall("圣堂", "玫瑰窗下墙", U, -41, -84, -27, -84, 1.2, 8, 10.4, [[c, 1.9, 10.05, "win", dict(窗台高=5.0, 拱高=1.65)] for c in (-39.1, -35.7, -32.3, -28.9)])

# ---------------------------------------------------------------- 地面、楼板、屋顶
def slab(zone, part, x0, x1, y0, y1, top, th, holes=(), mat="白模_地面"):
    """矩形楼板，可以挖方洞 (x0,x1,y0,y1) 或圆洞 (cx,cy,r)"""
    if x1 - x0 < .02 or y1 - y0 < .02: return
    for i, h in enumerate(holes):
        hx0, hx1, hy0, hy1 = (h[0] - h[2] - .15, h[0] + h[2] + .15, h[1] - h[2] - .15, h[1] + h[2] + .15) if len(h) == 3 else h
        hx0, hx1, hy0, hy1 = max(hx0, x0), min(hx1, x1), max(hy0, y0), min(hy1, y1)
        if hx1 <= hx0 or hy1 <= hy0: continue
        r = holes[:i] + holes[i + 1:]
        slab(zone, part, x0, x1, y0, hy0, top, th, r, mat); slab(zone, part, x0, x1, hy1, y1, top, th, r, mat); slab(zone, part, x0, hx0, hy0, hy1, top, th, r, mat); slab(zone, part, hx1, x1, hy0, hy1, top, th, r, mat)
        if len(h) == 3: add(zone, "圆洞板", "参数_圆洞板", T((h[0], h[1], top)), 边长=2 * h[2] + .3, 洞半径=h[2], 厚=th, 材质=mat)
        return
    if mat == "白模_地面" and th > .3: add(zone, "楼板", "参数_板", T(((x0 + x1) / 2, (y0 + y1) / 2, top - .06)), 长=x1 - x0, 宽=y1 - y0, 厚=th - .06, 材质="白模_墙"); th = .06      # 上面 6 厘米是铺地，下面是结构楼板，外墙上看见的侧面是墙的颜色
    add(zone, part, "参数_板", T(((x0 + x1) / 2, (y0 + y1) / 2, top)), 长=x1 - x0, 宽=y1 - y0, 厚=th, 材质=mat)
F = lambda z, *a, **k: slab(z, "地面", *a, **k)
R = lambda z, *a, **k: slab(z, "顶板", *a, mat="白模_顶", **k)
W = lambda z, n, *a: slab(z, n, *a, mat="白模_墙")
ST = {s[0]: s for s in L.STAIRS}; SP = {s[0]: s for s in L.SPIRALS}
# 上层
F("寝殿", -41.4, -26.6, 15.8, 32.6, 13, 4); F("寝殿", -37.75, -30.25, 8.45, 15.8, 13, 4); F("寝殿", -43.25, -24.75, 1.95, 8.45, 13, 4)
R("寝殿", -41.4, -26.6, 15.8, 32.6, 20.8, .4, holes=((-34, 23.4, 5.2),)); R("寝殿", -37.75, -30.25, 8.45, 15.8, 19.4, .4); R("寝殿", -43.25, -24.75, 2.2, 8.45, 19.9, .4); R("寝殿", -42.75, -38.2, 2.45, 7.95, 17.3, .3); R("寝殿", -29.8, -25.25, 2.45, 7.95, 17.3, .3)
F("大楼梯", -40.6, -26, -17.6, -3.8, 8, 2); F("大楼梯", -40.2, -26.1, -3.8, 1.95, 13, 5); F("大楼梯", -40.6, -26, -3.8, 1.95, 8, 2); F("大楼梯", -38, -30, -12.4, -9.4, 10.5, 2.5)
add("大楼梯", "坡顶", "参数_坡顶", T((-34, -18.4, 22.4)) @ Rz(90), 长=21.0, 跨=13.0, 脊高=7.2, 檐出=.45, 山墙厚=.8)
R("大楼梯", -27.6, -26, -17.6, 1.95, 16.3, .3)
F("餐厅", -45.4, -22.6, -32.45, -17.6, 8, 2); dx0, dx1, dy0, dy1 = L.DAIS; F("餐厅", dx0, dx1, dy0, dy1, 8.3, .3); F("餐厅", dx1, dx1 + .4, dy0, dy1, 8.15, .15)
add("餐厅", "坡顶", "参数_坡顶", T((-45.4, -25, 16.6)), 长=22.8, 跨=14.6, 脊高=9.2, 檐出=0.0, 山墙厚=.8)
F("授课室", -41.7, -26.3, -44, -32.45, 8, 2); R("授课室", -41.7, -26.3, -43.4, -31.55, 18.5, .5)
F("圣堂", -48.45, -19.55, -84.6, -44, 8, 9); [add("圣堂", "侧廊顶板", "参数_板", T((-45.025, (a_ + b_) / 2, 21.0)), 长=6.85, 宽=b_ - a_, 厚=.4, 材质="白模_顶") for a_, b_ in ((-84.6, EX.BAY[0]), EX.BAY, (EX.BAY[1], -43.4))]; R("圣堂", -26.4, -19.55, -84.6, -43.4, 21.0, .4); R("圣堂", -41.6, -26.4, -84.6, -43.4, 30.5, .5)
for i in range(7): slab("圣堂", "神座台", -40.2, -27.8, -83.4, -73.0 - .38 * i, 8 + .156 * (i + 1), .156)
F("厨房食材窖", -22.6, -11, -24.4, -11.6, 8, .8); a = SP["暗梯"]; F("厨房食材窖", -11, -2.6, -24.4, -11.6, 8, .8, holes=((a[1], a[2], a[3]),))
W("厨房食材窖", "基座", -22.6, -12.6, -19.5, -11.6, 7.2, 8.2); R("厨房食材窖", -23.0, -10.6, -24.4, -11.6, 14.4, .4); R("厨房食材窖", -10.6, -2.6, -24.4, -11.6, 12.4, .4); R("厨房食材窖", -10.6, -3.4, -23.6, -12.4, 12.0, .5)
F("神职楼", -48, -41.7, -44, -32.45, 8, 2); F("神职楼", -48, -45.4, -32.45, -31.7, 8, 2); k = SP["钟楼旋梯"]; R("神职楼", -48, -41.7, -43.4, -31.7, 12.9, .4, holes=((k[1], k[2], k[3] + .1),))
F("神职楼", -64.4, -48, -44.4, -19.6, 4, 3); F("神职楼", -64.4, -48, -44.4, -19.6, 8, .6, holes=((-50.8, -49.5, -22.8, -20.4), (-49.5, -48.4, -24.3, -20.4))); R("神职楼", -64.4, -48, -44.4, -19.6, 12.9, .4)
R("正门", -19.55, -8.5, -50.8, -41.5, 17.5, .5); W("正门", "台阶顶平台", -17.3, -9.7, -50.8, -50.6, 8, 8)
# 露台（纪念厅、内部厅的屋顶）
b = SP["供品窄梯"]; TR = "露台和供品廊"
F(TR, -20.5, .5, -44, -24.4, 8, .8, holes=((b[1], b[2], b[3]),) + tuple(IN.LANTERN)); F(TR, -19.55, .5, -50.6, -44, 8, .8); F(TR, -2.6, .5, -24.4, -19.5, 8, .8); F(TR, -26.3, -20.5, -44, -32.45, 8, 9); F(TR, -22.6, -20.5, -32.45, -24.4, 8, 9)
F("奉献库", .5, 12.5, -32.4, -19.5, 8, .8); R("奉献库", .5, 11.5, -31.6, -20.5, 7.2, .7); F("墓窖门厅", .5, 12.5, -50.5, -41.6, 8, .8); R("水闸室", -12.5, .5, -11.6, -7.5, 8, .8); R("水闸室", -2.6, .5, -16.1, -11.6, 8, .8); F("水闸室", -2.6, .5, -19.5, -16.1, 8, .8)
# 地面层
F("纪念厅", -20.5, -6.67, -50.6, -19.5, 0, .5); F("内部厅", -6.67, .5, -50.6, -19.5, 0, .5)
hs = ST["奉献库暗梯"]; F("奉献库", .5, 12, -32, -19.5, 0, .5, holes=((hs[2], 11.4, hs[4], hs[5]),)); cs = ST["墓窖楼梯"]; F("墓窖门厅", .5, 12, -50.5, -42, 0, .5, holes=((cs[2], 12, cs[4], cs[5]),))
F("杂役院", .5, 12, -42, -32, 0, .5); F("杂役院", 12, 34.45, -50.45, -19.6, 0, .5); R("杂役院", 11.65, 34.45, -50.45, -39.7, 5.4, .4); R("杂役院", 29, 33.55, -24.8, -20.2, 3.2, .25)
F("杂役院", 12.44, 37.66, -56.66, -50.45, -.05, .5); F("杂役院", 34.45, 37.66, -50.45, -36, -.05, .5)
F("南广场", -19.55, 12.4, -84.3, -50.6, 0, .5); F("南广场", -23.2, -4, -92.7, -84.3, 0, .5); F("南广场", -4, 12.4, -85.4, -84.3, 0, .5); F("南广场", -17.4, -9.8, -93.7, -92.7, -.2, .6); R("南广场", -23.2, -4, -92.7, -84.3, 8.5, .5)
# 地下
F("墓窖", 11.4, 34.6, -50.6, -19.4, -4.5, .2); F("墓窖", 11.1, 11.4, cs[4], cs[5], -4.5, .5); F("墓窖", hs[2], 11.4, -32.0, hs[4], -4.5, .5)
for y in (cs[4] - .15, cs[5] + .15): add("墓窖", "梯井墙", "参数_墙", T((7.75, y, -4.5)), 长=7.3, 厚=.3, 高=4.0)
add("墓窖", "梯井墙", "参数_墙", T((hs[2] - .15, (hs[5] - 32.3) / 2, -4.5)) @ Rz(90), 长=hs[5] + 32.3, 厚=.3, 高=4.0); add("墓窖", "梯井墙", "参数_墙", T(((hs[2] + 11.4) / 2, -32.15, -4.5)), 长=11.4 - hs[2], 厚=.3, 高=4.0)
# 墓窖往南的挡墙和暗渠出口
add("暗渠", "挡墙", "参数_墙", T((24.7, -56, -11)), 长=24.6, 厚=1.4, 高=10.45, 洞宽=2.8, 洞顶高=5.6, 拱高=1.4, 窗台高=3.0, 洞偏移=5.3); add("暗渠", "挡墙", "参数_墙", T((37, -45.65, -11)) @ Rz(90), 长=19.3, 厚=1.4, 高=10.45)
W("暗渠", "出口台", 27.8, 32.2, -59.6, -56.7, -8.35, .8)
# 水闸室：地面条带、竖井、两跑梯、水池
F("水闸室", -11.5, -9.0 - 1.8, -19.5, -17.6, 0, .4); F("水闸室", -10.8, -9.0, -19.5, -18.6, 0, .4); F("水闸室", -9.0, -.5, -19.5, -17.6, 0, .4)
for (x0, y0, x1, y1, op) in ((-12.5, -8, .5, -8, []), (-12.5, -20, .5, -20, []), (-12, -19.5, -12, -8.5, []), (0, -19.5, 0, -8.5, [[-12, 2.8, 3.8, "arch", dict(拱高=1.4, 窗台高=1.2)]])): wall("水闸室", "井壁", B, x0, y0, x1, y1, 1, -9.2, 9.2, op)
F("水闸室", -2.4, -.5, -13.6, -8.5, -8, .6); F("水闸室", -11.5, -2.4, -19.5, -8.5, -9.2, .4); F("水闸室", -2.4, -.5, -19.5, -13.6, -9.2, .4); F("水闸室", -10.8, -9.0, -12.0, -9.4, -4, .4)
slab("水闸室", "水面", -11.48, -.52, -19.48, -8.52, -8.3, .05, mat="白模_水")

# ---------------------------------------------------------------- 直梯
DIR = {"+x": 0, "+y": 90, "-x": 180, "-y": -90}
def stair(zone, name, x0, x1, y0, y1, za, zb, d, n, **kw):
    w, run = ((y1 - y0), (x1 - x0)) if "x" in d else ((x1 - x0), (y1 - y0)); p = {"+x": (x0, (y0 + y1) / 2), "-x": (x1, (y0 + y1) / 2), "+y": ((x0 + x1) / 2, y0), "-y": ((x0 + x1) / 2, y1)}[d]
    add(zone, name, "参数_直梯", T((*p, za)) @ Rz(DIR[d]), 宽=w, 总高=zb - za, 级数=n, 总进深=run, **kw)
ZN = {"大楼梯_下跑": "大楼梯", "大楼梯_上跑": "大楼梯", "仆役梯": "大楼梯", "墓窖楼梯": "墓窖", "奉献库暗梯": "墓窖", "水闸梯_上": "水闸室", "水闸梯_下": "水闸室", "送货梯": "杂役院", "大台阶_下": "正门", "大台阶_上": "正门", "神职梯_a": "神职楼", "神职梯_b": "神职楼"}
for (n, lv, x0, x1, y0, y1, za, zb, d, r) in L.STAIRS:
    kw = {}
    if n in ("水闸梯_上", "水闸梯_下"): kw = dict(实心到底=False, 底板厚=.4)
    if n == "送货梯": kw = dict(实心到底=False, 底板厚=.9)
    if n == "大台阶_上": kw = dict(底面高=-4.0)
    if n == "奉献库暗梯": x1 = 11.4                                                       # 贴到墙边，不留缝
    if n == "仆役梯": x0, x1 = -27.6, -26.45
    if n == "神职梯_a": x0, y0, y1 = -50.8, -24.3, -21.4
    if n == "神职梯_b": y0, y1 = -24.3, -21.4; kw = dict(实心到底=False, 底板厚=.35)
    stair(ZN[n], n.split("_")[0] + "_" + n.split("_")[1] if "_" in n else n, x0, x1, y0, y1, za, zb, d, r, **kw)
F("神职楼", -50.8, -48.4, -21.4, -20.4, 6, .4); W("正门", "歇脚平台", -17.3, -9.7, -60.4, -58.4, 4, 4)
def ramp(zone, x, y, d, run, h, up, t=.7, **kw): add(zone, "护墙", "参数_斜护墙", T((x, y, kw.pop("z", 0))) @ Rz(DIR[d]), 长=run, 高=h, 升高=up, 厚=t, **kw)
for x in (-17.65, -9.35): ramp("正门", x, -68.7, "+y", 8.3, 1.1, 4); ramp("正门", x, -60.4, "+y", 2.0, 5.1, 0); ramp("正门", x, -58.4, "+y", 7.8, 5.1, 4)
ramp("杂役院", 15.1, -32.2, "+y", 13.4, 1.05, 8, .25, 底随坡=True); ramp("杂役院", 12.55, -32.2, "+y", 13.4, 1.05, 8, .12, 底随坡=True)

# ---------------------------------------------------------------- 栏杆
def rail(zone, p0, p1, z0, z1=None, h=1.0):
    z1 = z0 if z1 is None else z1; dx, dy = p1[0] - p0[0], p1[1] - p0[1]; add(zone, "栏杆", "参数_栏杆", T((*p0, z0)) @ Rz(math.degrees(math.atan2(dy, dx))), 长=math.hypot(dx, dy), 高=h, 升高=z1 - z0)
for x in (-37.9, -30.1): rail("大楼梯", (x, -17.9), (x, -12.4), 8.16, 10.5); rail("大楼梯", (x, -12.4), (x, -9.4), 10.5); rail("大楼梯", (x, -9.3), (x, -3.8), 10.66, 13)
rail("大楼梯", (-39.75, -3.7), (-38.05, -3.7), 13); rail("大楼梯", (-29.95, -3.7), (-28.05, -3.7), 13)
for y in (cs[4] - .12, cs[5] + .12): rail("墓窖门厅", (cs[2] + .1, y), (11.45, y), 0)
rail("奉献库", (hs[2] - .12, hs[4]), (hs[2] - .12, hs[5] - .2), 0); rail("奉献库", (hs[2], hs[4] - .12), (11.45, hs[4] - .12), 0)
rail("水闸室", (-8.9, -17.7), (-.6, -17.7), 0); rail("水闸室", (-8.9, -17.7), (-8.9, -12.0), -.6, -4); rail("水闸室", (-10.9, -17.7), (-10.9, -12.0), -.6, -4); rail("水闸室", (-11.4, -17.7), (-10.9, -17.7), 0); rail("水闸室", (-10.9, -12), (-10.9, -9.3), -4); rail("水闸室", (-10.9, -9.3), (-9.0, -9.3), -4); rail("水闸室", (-9.0, -9.3), (-2.4, -9.3), -4, -8); rail("水闸室", (-9.0, -11.3), (-2.4, -11.3), -4, -8); rail("水闸室", (-9.0, -12.0), (-9.0, -11.3), -4); rail("水闸室", (-2.3, -13.5), (-2.3, -11.3), -8); rail("水闸室", (-2.3, -13.5), (-.6, -13.5), -8)
rail("杂役院", (15.35, -18.7), (17.6, -18.7), 8)

# ---------------------------------------------------------------- 旋梯：按上下两个门的朝向自动算圈数
PATH = {}
def spiral(zone_lo, zone_hi, name, top_ang, bot_ang, z0, z1, n, want=2.6, shell_top=0, half=32, top_half=.62):
    _, cx, cy, r, ri, _ = SP[name]; best = None
    for cw in (False, True):
        s = -1 if cw else 1; a0 = bot_ang + s * half; a1 = top_ang - s * half; turn = ((s * (a1 - a0)) / 360) % 1
        for k in range(1, 7):
            if best is None or abs(turn + k - want) < abs(best[0] - want): best = (turn + k, cw, a0)
    turns, cw, a0 = best; s = -1 if cw else 1
    add(zone_lo, name, "参数_旋梯", T((cx, cy, z0)), 半径=r, 芯柱半径=ri, 总高=z1 - z0, 级数=n, 圈数=turns, 起始角=a0, 顺时针上=cw, 顶平台角=2.0 * half)
    end = top_ang + s * half; add(zone_hi, "梯口栏杆", "参数_栏杆", T((cx, cy, z1)) @ Rz(end) @ T((ri, 0, 0)), 长=r - ri, 高=1.0)
    w = .25; ha = math.degrees(math.asin(.62 / r)); shell = lambda zn, z, h, a, sw: add(zn, "石筒", "参数_弧墙", T((cx, cy, z)), 外半径=r + w, 厚=w, 高=h, 起始角=a, 张角=sw)
    h0 = 7.2 - z0 if z0 == 0 else z1 - z0
    shell(zone_lo, z0, 2.3, bot_ang + ha, 360 - 2 * ha); shell(zone_lo, z0 + 2.3, h0 - 2.3, 0, 360)
    hb = math.degrees(math.asin(top_half / r))
    if shell_top: shell(zone_hi, z1, 2.3, top_ang + hb, 360 - 2 * hb); shell(zone_hi, z1 + 2.3, shell_top - 2.3, 0, 360)
    add(zone_hi, "梯塔顶板", "参数_柱锥", T((cx, cy, z1 + shell_top - .02)), 底半径=r + w, 顶半径=r + w, 高=.25, 材质="白模_顶") if shell_top else None
    # 走梯路径（自下而上），给自动试走用
    P = []; rr = ri + (r - ri) * .56; m = max(8, int(turns * 360 / 24))
    P.append((cx + rr * math.cos(math.radians(bot_ang)), cy + rr * math.sin(math.radians(bot_ang)), z0))
    for i in range(m + 1): q = i / m; a = math.radians(a0 + s * turns * 360 * q); P.append((cx + rr * math.cos(a), cy + rr * math.sin(a), z0 + (z1 - z0) * q))
    P.append((cx + rr * math.cos(math.radians(top_ang)), cy + rr * math.sin(math.radians(top_ang)), z1)); PATH[name] = P; print(f"{name}: {turns:.2f} 圈, {'顺' if cw else '逆'}时针上, 每级 {360*turns/n:.1f} 度, 每圈升 {(z1-z0)/turns:.2f} m")
spiral("内部厅", "厨房食材窖", "暗梯", 118, -26, 0, 8, 46); spiral("内部厅", TR, "供品窄梯", 180, 30, 0, 8, 46, shell_top=3.0); spiral("神职楼", "钟楼", "钟楼旋梯", 0, 152, 8, 18.5, 61, want=3.6, half=22, shell_top=4.5, top_half=.5)

# ---------------------------------------------------------------- 廊子
for (y, flip) in ((-39.0, 0), (-37.0, 1)): wall(TR, "廊墙", U, -26.3, y, -6.3, y, .35, 8, 2.8, [[c, 1.3, 2.3, "win"] for c in (-23.8, -18.8, -13.8, -8.8)])
R(TR, -26.3, -6.3, -39.3, -36.7, 11.1, .3)
F("杂役院", .5, 17.9, -18.8, -15.9, 8, .4); wall("杂役院", "廊墙", U, -2.6, -16.1, 17.9, -16.1, .4, 8, 2.8, [[c, 1.5, 2.5, "win"] for c in (2, 6, 10, 14)]); wall("杂役院", "廊墙", U, -2.6, -18.9, 12.4, -18.9, .4, 8, 2.8, []); wall("杂役院", "廊墙", U, 17.7, -18.7, 17.7, -16.3, .4, 8, 2.8, []); R("杂役院", -2.6, 17.9, -19.1, -15.9, 11.1, .3)
wall("杂役院", "廊下墙", G, .5, -16.1, 17.9, -16.1, .4, -.5, 8.1, []); wall("杂役院", "廊下墙", G, 17.7, -19.6, 17.7, -16.3, .4, -.5, 8.1, [])

# ---------------------------------------------------------------- 暗渠
P = L.CULVERT; w2 = L.CULV_W / 2; t = .7; zc, hc = L.CULV_Z, L.CULV_H
for i, ((ax, ay), (bx, by)) in enumerate(zip(P, P[1:])):
    ln = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / ln, (by - ay) / ln; s = .5 if i == 0 else w2; e = -.7 if i == len(P) - 2 else w2
    q = (ax + ux * (1 + .5 if i == 0 else s), ay + uy * s); ln2 = ln - (1.5 if i == 0 else s) - e; a = math.degrees(math.atan2(uy, ux))
    add("暗渠", "筒拱", "参数_筒拱", T((*q, zc)) @ Rz(a), 长=ln2, 净宽=L.CULV_W, 起拱高=1.2, 拱高=hc - 1.2, 壁厚=t)
    x0, x1 = sorted((q[0], q[0] + ux * ln2)); y0, y1 = sorted((q[1], q[1] + uy * ln2)); g_ = w2 + t
    F("暗渠", x0 - abs(uy) * g_, x1 + abs(uy) * g_, y0 - abs(ux) * g_, y1 + abs(ux) * g_, zc, .5)
for (a, c, b) in zip(P, P[1:], P[2:]):
    g_ = w2 + t; F("暗渠", c[0] - w2, c[0] + w2, c[1] - w2, c[1] + w2, zc, .5); W("暗渠", "转角顶", c[0] - g_, c[0] + g_, c[1] - g_, c[1] + g_, zc + hc + t, t)
    sg = lambda v: (v > 0) - (v < 0); d1 = (sg(c[0] - a[0]), sg(c[1] - a[1])); d2 = (sg(b[0] - c[0]), sg(b[1] - c[1]))
    for d in (d1, (-d2[0], -d2[1])): add("暗渠", "转角墙", "参数_墙", T((c[0] + d[0] * (w2 + t / 2), c[1] + d[1] * (w2 + t / 2), zc - .5)) @ Rz(0 if d[1] else 90), 长=2 * w2 + (2 * t if d == d1 else 0), 厚=t, 高=hc + .5)
# ---------------------------------------------------------------- 第二批：内装和门
IN.build(FIT, L); FT.doors(FIT, L, WALLS, OPS)

# ---------------------------------------------------------------- 第三批：外观、地形、圣堂残破层
import types
CTX = types.SimpleNamespace(K=K, L=L, COL=COL, f=FIT, add=add, box=FIT.box, slab=slab, F=F, R=R, W=W, wall=wall, SP=SP, ST=ST)
EX.build(CTX); TE.build(CTX); RU.build(CTX)

# ---------------------------------------------------------------- 给 Unity 的清单：空间、灯、视点、动线
rooms = [dict(n=n.replace("（神位）", ""), x0=a, x1=b, y0=c, y1=d, z=z, h=h or 9) for (i, n, a, b, c, d, z, h, o) in L.ROOMS] + [dict(n=n, x0=a, x1=b, y0=c, y1=d, z=z, h=h) for (n, a, b, c, d, z, h) in L.EXTRA]
rooms += [dict(n=n, x0=a, x1=b, y0=c, y1=d, z=z, h=h) for (n, a, b, c, d, z, h) in (("仆役夹道", -27.8, -26.2, -18, 2.2, 8, 9), ("神职楼工作层", -64, -48, -44, -20, 8, 4.5), ("神职楼住所", -64, -48, -44, -20, 4, 3.4), ("祭衣室", -48, -41, -44, -32, 8, 4.5), ("正门门廊", -20, -9, -50, -42, 8, 9), ("供品廊", -27, -6.4, -39, -37, 8, 2.8), ("送货廊", -3, 17.9, -19, -16, 8, 2.8), ("大台阶", -17.6, -9.4, -70, -50.8, 0, 12), ("外门楼", -22.6, -4.6, -92, -85, 0, 8), ("南广场", -20, 12, -85, -50, 0, 30), ("敲钟间", -41, -27, -44, -32, 18.5, 8.5))]
lamps = []
def lamp(x, y, z, r, i, room=None):
    """离墙、离石筒太近的灯会在墙上打出白斑，按距离压暗"""
    x_, y_ = x, y
    if r > 5.5:
        for q in L.SPIRALS:
            k = math.hypot(x - q[1], y - q[2])
            if .01 < k < q[3] + 2.0: x, y = q[1] + (x - q[1]) * (q[3] + 2.0) / k, q[2] + (y - q[2]) * (q[3] + 2.0) / k
        for w in WALLS:                                                                 # 离墙不到 1.6 米的往屋里推
            if not w[6] - .5 < z < w[6] + w[7] + 1: continue
            if is_h(w) and min(w[1], w[3]) < x < max(w[1], w[3]) and abs(y - w[2]) < 1.6 + w[5] / 2: y = w[2] + (1 if y >= w[2] else -1) * (1.6 + w[5] / 2)
            if not is_h(w) and min(w[2], w[4]) < y < max(w[2], w[4]) and abs(x - w[1]) < 1.6 + w[5] / 2: x = w[1] + (1 if x >= w[1] else -1) * (1.6 + w[5] / 2)
    if room and not (room["x0"] + .3 < x < room["x1"] - .3 and room["y0"] + .3 < y < room["y1"] - .3): x, y = x_, y_      # 屋子太窄，推出去了就放回原处
    d = min([max(abs(x - (w[1] + w[3]) / 2) - abs(w[3] - w[1]) / 2, abs(y - (w[2] + w[4]) / 2) - abs(w[4] - w[2]) / 2, 0) for w in WALLS if w[6] - .5 < z < w[6] + w[7] + 1] + [abs(math.hypot(x - q[1], y - q[2]) - q[3]) for q in L.SPIRALS]); lamps.append(dict(p=[x, y, z], r=r, i=i * min(1, max(.12, d / 2.2)) if r > 5.5 else i))
for q in rooms:
    if q["n"] in ("杂役院", "南广场", "大台阶", "墓窖门厅"): continue
    lx, ly = q["x1"] - q["x0"], q["y1"] - q["y0"]; h = min(q["h"], 14); st = max(5.5, h * 1.15); nx_, ny_ = max(1, round(lx / st)), max(1, round(ly / st))
    if q["n"] == "圣堂": nx_, ny_, h = 3, 4, 14
    dim = .36 if q["n"] == "圣堂" else .7 if q["n"] in ("大楼梯", "餐厅", "授课室") else 1
    for i in range(nx_):
        for j in range(ny_): lamp(q["x0"] + lx * (i + .5) / nx_, q["y0"] + ly * (j + .5) / ny_, q["z"] + h * .5, max(8, st * 2.2), max(1.3, h * h * .15) * dim, q)
lamp(2.2, -46.5, 4.6, 14, 5); lamp(8.5, -46.5, 4.2, 14, 6); lamp(10.8, -26, -1.2, 8, 2); lamp(-6, -13, 4.5, 16, 7); lamp(-6, -13, -4, 14, 6)
for i, ((ax, ay), (bx, by)) in enumerate(zip(P, P[1:])):
    m_ = max(1, round(math.hypot(bx - ax, by - ay) / 6))
    for k in range(m_): f = (k + .5) / m_; lamp(ax + (bx - ax) * f, ay + (by - ay) * f, -6.2, 8, .9)
for n in SP: x, y = SP[n][1:3]; z0 = 8 if n == "钟楼旋梯" else 0; [lamp(x + .55, y + .3, z0 + 1.9 + 2.6 * k, 5, .7) for k in range(3)]
views = [("寝殿", -34, 26.5, 13, 180), ("大楼梯", -34, -1, 13, 180), ("餐厅", -27, -25, 8, 270), ("圣堂", -34, -47, 8, 180), ("正门和大台阶", -13.5, -75, 0, 0), ("纪念厅", -13.3, -47, 0, 0), ("内部厅", -2.2, -48, 0, 0), ("杂役院", 14.5, -36.5, 0, 70), ("墓窖", 15, -46.5, -4.5, 45), ("溪谷出口", 30, -52, -8, 180)]
places = [("上层", "寝殿", -34, 20.5, 13, 0), ("上层", "前廊", -34, 9.2, 13, 0), ("上层", "净足所", -34, 3.4, 13, 0), ("上层", "值房", -39.2, 6.8, 13, 220), ("上层", "水房", -28.6, 6.6, 13, 130), ("上层", "大楼梯口", -34, 1.0, 13, 180), ("上层", "大楼梯脚", -34, -19.6, 8, 0), ("上层", "餐厅", -27, -25, 8, 270), ("上层", "试毒间", -24.4, -20.8, 8, 250), ("上层", "授课室", -34, -33.6, 8, 180), ("上层", "圣堂", -34, -46, 8, 180), ("上层", "神座前", -34, -70, 8, 180), ("上层", "正门门廊", -17.6, -44.2, 8, 150), ("上层", "供品廊", -24.6, -38, 8, 90), ("上层", "厨房", -21, -16, 8, 90), ("上层", "食材窖", -5.6, -16.6, 8, 240), ("上层", "送货廊", -1.6, -17.5, 8, 90), ("上层", "屋顶露台", -13.3, -42, 8, 0),
 ("神职和钟楼", "祭衣室", -42.6, -37.0, 8, 220), ("神职和钟楼", "议事室", -52.2, -42.8, 8, 300), ("神职和钟楼", "神父书房", -52.2, -33.6, 8, 270), ("神职和钟楼", "抄写室", -52.2, -30.2, 8, 290), ("神职和钟楼", "神职小餐室", -52.4, -22.4, 8, 270), ("神职和钟楼", "侍祭寝室", -52.0, -39.8, 4, 270), ("神职和钟楼", "敲钟间", -38.6, -40.6, 18.5, 60), ("神职和钟楼", "神职楼西门外", -71, -33.6, 3.93, 90),
 ("地面", "外门楼外", -13.6, -103, -.42, 0), ("地面", "南广场", -6.5, -79, 0, -12), ("地面", "大台阶脚", -13.5, -75.5, 0, 0), ("地面", "纪念厅", -13.3, -47.6, 0, 0), ("地面", "内部厅", -3.0, -47.6, 0, 0), ("地面", "奉献库", 9.6, -24.6, 0, 250), ("地面", "杂役院", 14.5, -36.5, 0, 70), ("地面", "工具间", 30.4, -23.2, 0, 60), ("地面", "马厩", 15.0, -42.4, 0, 130), ("地面", "墓窖门厅", 1.6, -44.0, 0, 130), ("地面", "水闸室", -3.4, -18.6, 0, 300),
 ("地下和溪谷", "墓窖", 14.4, -46.5, -4.5, 60), ("地下和溪谷", "暗渠", 20, -40, -8, 180), ("地下和溪谷", "溪谷出口", 30, -52, -8, 180), ("地下和溪谷", "铁栅外", 30, -58.6, -8.35, 190), ("地下和溪谷", "溪谷对岸", 44, -84, -1.24, -50)]
SW = lambda n, up=True: [list(p) for p in (PATH[n] if up else PATH[n][::-1])]
zz = lambda lv, x, y: None
def seg(pts, z): return [[x, y, z] for x, y in pts]
Q = L.R; e = Q["esc"]; c = Q["cle"]; b_ = Q["bel"]
routes = [
 dict(n="神子", s=[seg(Q["god"][0][1], 999), seg(Q["god"][1][1], 999)]),
 dict(n="信众", s=[seg(b_[0][1], 999) + seg(b_[1][1], 999) + seg(b_[2][1], 999) + seg(b_[3][1], 999) + seg(b_[4][1], 999)]),
 dict(n="神职", s=[seg(c[0][1], 999) + seg([(-50.05, -24.9), (-50.05, -20.9), (-48.95, -20.9), (-48.95, -24.6)], 999) + seg(c[2][1][1:], 999), seg(c[1][1], 999), seg(c[3][1], 999), seg([(-45.6, -41.5)], 999) + SW("钟楼旋梯") + [[-40.6, -42.4, 18.5], [-36, -39, 18.5]], seg(c[5][1][:-1], 999) + seg([(-7.4, -38)], 999) + SW("供品窄梯", False) + seg(c[6][1], 999)]),
 dict(n="送货", s=[seg([(32.6, -32)] + Q["sup"][0][1][1:], 999), seg([(16.2, -18.0)] + Q["sup"][1][1][1:], 999)]),
 dict(n="逃亡", s=[seg(e[0][1][:-1], 999) + SW("暗梯", False) + seg(e[1][1][1:], 999) + seg(e[2][1], 999) + seg(e[3][1], 999) + seg(e[4][1], 999)]),
 dict(n="诱饵", s=[seg(Q["dec"][0][1], 999) + seg(Q["dec"][1][1], 999), list(reversed(seg(Q["dec"][0][1], 999) + seg(Q["dec"][1][1], 999)))]),
]
START = {"神子": [13, 8.3], "信众": [0], "神职": [4, 4, 8, 8, 8], "送货": [0, 8], "逃亡": [13], "诱饵": [8, 0]}
for r in routes: r["z"] = START[r["n"]]; r["s"] = [dict(p=[v for q in s for v in q]) for s in r["s"]]
os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
json.dump(dict(rooms=rooms, lamps=lamps, views=[dict(n=n, p=[x, y, z], yaw=a) for n, x, y, z, a in views], routes=routes, doors=FIT.doors, opens=[dict(p=[round(v, 3) for v in q]) for q in OPEN], places=[dict(g=g_, n=n, p=[x, y, z], yaw=a) for g_, n, x, y, z, a in places]), open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False)

# ---------------------------------------------------------------- 相同的构件归到一个源头
SRC = bpy.data.collections.new("00_源头（改这里，全殿一起变）"); bpy.context.scene.collection.children.link(SRC); SRC.hide_render = True
built = [o for c in COL.values() for o in c.objects if "键" in o]; ns, nr_ = K.share(built, SRC, lambda n, s: T((70 + (n % 14) * 16, 60 + (n // 14) * 16, 0)))
print(f"源头 {ns} 个，引用它们的构件 {nr_} 个，独立构件 {len(built) - nr_} 个")

# ---------------------------------------------------------------- 自检、保存、导出
import bmesh
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); tot = 0; bad = []
for o in bpy.data.objects:
    if o.name.startswith(("地形_地面", "地形_土路", "远景_灰脊山", "远景_城市坡地")): tot += sum(len(q.vertices) - 2 for q in o.data.polygons); continue
    if o.data.name.startswith("公开库_"): tot += sum(len(q.vertices) - 2 for q in o.data.polygons); continue
    ev = o.evaluated_get(dg); m_ = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(m_); n = sum(1 for q in bm.edges if not q.is_manifold or not q.is_contiguous); v = bm.calc_volume(signed=True); tot += sum(len(f.verts) - 2 for f in bm.faces)
    if n or v <= 0: bad.append((o.name, n, round(v, 3)))
    bm.free(); ev.to_mesh_clear()
print("物体", len(bpy.data.objects), "三角面", tot, "灯", len(lamps), "没封好或朝向反的", len(bad), bad[:12])
CK = importlib.import_module("检查"); CK.names(COL.values()); CK.flicker(COL.values())
LC = bpy.context.view_layer.layer_collection.children[COL["圣堂残破层"].name]; LC.hide_viewport = True      # 打开 .blend 先看到完好的；在大纲里点开眼睛就是残破层
for sp in [s for q in bpy.data.screens for ar in q.areas for s in ar.spaces if s.type == 'FILE_BROWSER' and s.params]: sp.params.directory = b"x" * 300; sp.params.directory = b"C:\\"      # 文件浏览器会记住本机用户名的路径，存盘前清掉
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True); LC.hide_viewport = False
importlib.import_module("导出").run(OUT_FBX)
