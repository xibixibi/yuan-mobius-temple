# -*- coding: utf-8 -*-
"""神殿结构白模：参数构件库（Blender 5.3，几何节点）。
每个构件是一个节点组，打开 .blend 后在"修改器"面板里拖滑杆就能改。这个脚本只负责把节点组搭出来。
约定：构件原点在地面，长度方向是局部 +X，厚度方向是局部 Y（居中），高度是 +Z。单位米。"""
import bpy, math
from mathutils import Vector

# ---------------------------------------------------------------- 写公式用的小工具
class V:
    """把节点插口包起来，让节点运算能写成普通公式"""
    def __init__(s, ng, sock): s.ng, s.s = ng, sock
    def _m(s, op, o=None, rev=False):
        n = s.ng.nodes.new("ShaderNodeMath"); n.operation = op
        for i, q in enumerate([s, o] if not rev else [o, s]):
            if q is None: continue
            if isinstance(q, V): s.ng.links.new(q.s, n.inputs[i])
            else: n.inputs[i].default_value = q
        return V(s.ng, n.outputs[0])
    def __add__(s, o): return s._m('ADD', o)
    __radd__ = __add__
    def __sub__(s, o): return s._m('SUBTRACT', o)
    def __rsub__(s, o): return s._m('SUBTRACT', o, True)
    def __mul__(s, o): return s._m('MULTIPLY', o)
    __rmul__ = __mul__
    def __truediv__(s, o): return s._m('DIVIDE', o)
    def __rtruediv__(s, o): return s._m('DIVIDE', o, True)
    def __neg__(s): return s * -1.0
    def abs(s): return s._m('ABSOLUTE')
    def sqrt(s): return s._m('SQRT')
    def sin(s): return s._m('SINE')
    def cos(s): return s._m('COSINE')
    def sign(s): return s._m('SIGN')
    def acos(s): return s._m('ARCCOSINE')
    def atan2(s, o): return s._m('ARCTAN2', o)
    def floor(s): return s._m('FLOOR')
    def ceil(s): return s._m('CEIL')
    def mod(s, o): return s._m('FLOORED_MODULO', o)
    def max(s, o): return s._m('MAXIMUM', o)
    def min(s, o): return s._m('MINIMUM', o)
    def gt(s, o): return s._m('GREATER_THAN', o)
    def lt(s, o): return s._m('LESS_THAN', o)

def mix(c, a, b): return c * a + (1.0 - c) * b      # c=1 取 a，c=0 取 b

TYPES = {"f": "NodeSocketFloat", "i": "NodeSocketInt", "b": "NodeSocketBool", "m": "NodeSocketMaterial", "o": "NodeSocketObject", "g": "NodeSocketGeometry"}

class Group:
    """一个节点组：参数表 + 常用节点的简写"""
    def __init__(s, name, params, note=""):
        s.ng = ng = bpy.data.node_groups.new(name, "GeometryNodeTree"); ng.is_modifier = True; ng.description = note
        s.ids = {}; ng.interface.new_socket(name="几何", in_out='OUTPUT', socket_type='NodeSocketGeometry')
        for p in params:
            n, t, d = p[:3]; q = ng.interface.new_socket(name=n, in_out='INPUT', socket_type=TYPES[t]); 
            if t != "g": q.default_value = bpy.data.materials[d] if t == "m" else d
            if len(p) > 3 and p[3] is not None: q.min_value, q.max_value = p[3], p[4]
            if len(p) > 5: q.description = p[5]
            s.ids[n] = q.identifier
        s.gi = ng.nodes.new("NodeGroupInput"); s.go = ng.nodes.new("NodeGroupOutput"); s.p = {p[0]: V(ng, s.gi.outputs[p[0]]) for p in params}
    def N(s, t, **kw):
        n = s.ng.nodes.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def put(s, n, name, v):
        q = n.inputs[name]
        if isinstance(v, V): s.ng.links.new(v.s, q)
        elif isinstance(v, bpy.types.NodeSocket): s.ng.links.new(v, q)
        else: q.default_value = v
    def xyz(s, x, y, z):
        c = s.N("ShaderNodeCombineXYZ"); [s.put(c, i, q) for i, q in enumerate((x, y, z))]; return c.outputs[0]
    def pos(s):
        n = s.N("GeometryNodeInputPosition"); q = s.N("ShaderNodeSeparateXYZ"); s.ng.links.new(n.outputs[0], q.inputs[0]); return [V(s.ng, q.outputs[i]) for i in range(3)]
    def index(s): return V(s.ng, s.N("GeometryNodeInputIndex").outputs[0])
    def setpos(s, g, vec): n = s.N("GeometryNodeSetPosition"); s.put(n, "Geometry", g); s.put(n, "Position", vec); return n.outputs[0]
    def move(s, g, t=None, r=None, sc=None):
        n = s.N("GeometryNodeTransform"); s.put(n, "Geometry", g)
        if t is not None: s.put(n, "Translation", t)
        if r is not None: s.put(n, "Rotation", r)
        if sc is not None: s.put(n, "Scale", sc)
        return n.outputs[0]
    def join(s, *g):
        n = s.N("GeometryNodeJoinGeometry"); [s.ng.links.new(q, n.inputs[0]) for q in g if q is not None]; return n.outputs[0]
    def switch(s, c, g):
        """c 为真才输出 g"""
        n = s.N("GeometryNodeSwitch", input_type='GEOMETRY'); s.put(n, "Switch", c); s.put(n, "True", g); return n.outputs[0]
    def weld(s, g, d=.0005): n = s.N("GeometryNodeMergeByDistance"); s.put(n, "Geometry", g); s.put(n, "Distance", d); return n.outputs[0]
    def flip(s, g): n = s.N("GeometryNodeFlipFaces"); s.put(n, "Mesh", g); return n.outputs[0]
    def grid(s, nx, ny):
        n = s.N("GeometryNodeMeshGrid"); n.inputs["Size X"].default_value = 1; n.inputs["Size Y"].default_value = 1; s.put(n, "Vertices X", nx); s.put(n, "Vertices Y", ny); return n.outputs["Mesh"]
    def quad(s, x0, x1, z0, z1):
        """XZ 平面里的一块矩形，朝 -Y"""
        g = s.grid(2, 2); x, y, z = s.pos(); a, b = x.gt(0.0), y.gt(0.0); return s.setpos(g, s.xyz(mix(a, x1, x0), 0.0, mix(b, z1, z0)))
    def thick(s, g, t, center=True, axis=(0.0, 1.0, 0.0)):
        """把朝 -Y 的平面片挤出厚度，封成闭合实体"""
        if center: g = s.move(g, s.xyz(*[(t * (-.5 * a) if a else 0.0) for a in axis]))
        n = s.N("GeometryNodeExtrudeMesh"); s.put(n, "Mesh", s.flip(g)); s.put(n, "Offset", s.xyz(*axis)); s.put(n, "Offset Scale", t); n.inputs["Individual"].default_value = False
        return s.weld(s.join(n.outputs["Mesh"], g))
    def box(s, x0, x1, y0, y1, z0, z1):
        n = s.N("GeometryNodeMeshCube"); n.inputs["Size"].default_value = (1, 1, 1); x, y, z = s.pos(); a, b, c = x.gt(0.0), y.gt(0.0), z.gt(0.0)
        return s.setpos(n.outputs["Mesh"], s.xyz(mix(a, x1, x0), mix(b, y1, y0), mix(c, z1, z0)))
    def cyl(s, r, h, z0=0.0, seg=24, r1=None):
        n = s.N("GeometryNodeMeshCone"); s.put(n, "Vertices", seg); s.put(n, "Radius Bottom", r); s.put(n, "Radius Top", r1 if r1 is not None else r); s.put(n, "Depth", h); return s.move(n.outputs["Mesh"], s.xyz(0.0, 0.0, z0))
    def mat(s, g, name): n = s.N("GeometryNodeSetMaterial"); s.put(n, "Geometry", g); s.put(n, "Material", bpy.data.materials[name] if isinstance(name, str) else name); return n.outputs[0]
    def inst(s, pts, g, rot=None, sel=None):
        n = s.N("GeometryNodeInstanceOnPoints"); s.put(n, "Points", pts); s.put(n, "Instance", g)
        if rot is not None: s.put(n, "Rotation", rot)
        if sel is not None: s.put(n, "Selection", sel)
        return n.outputs[0]
    def line(s, count, start, step): n = s.N("GeometryNodeMeshLine"); s.put(n, "Count", count); s.put(n, "Start Location", start); s.put(n, "Offset", step); return n.outputs[0]
    def real(s, g): n = s.N("GeometryNodeRealizeInstances"); s.put(n, 0, g); return n.outputs[0]
    def done(s, g):
        s.ng.links.new(g, s.go.inputs[0])
        for i, n in enumerate(s.ng.nodes): n.location = ((i % 24) * 190, -(i // 24) * 240)
        s.gi.location = (-260, 0); s.go.location = (24 * 190 + 60, 0); return s

def arch(g, half, rise):
    """拱线：给出 x 处的高度。拱高 > 半宽是尖拱，等于半宽是半圆，小于是一段平缓圆弧，0 是平头"""
    h = half.max(.001); r = rise.max(0.0); c = (r * r - h * h) / (h * 2.0); R = h + c
    def z(x):
        pointed = ((R * R - (x.abs() + c) * (x.abs() + c)).max(0.0)).sqrt(); q = r.max(.001); R2 = (h * h + q * q) / (q * 2.0); flat = r.gt(.002) * (r - R2 + ((R2 * R2 - x * x).max(0.0)).sqrt()); return mix(r.gt(h * .999), pointed, flat)
    return z

# ---------------------------------------------------------------- 构件
LIB = {}
def reg(g): LIB[g.ng.name] = g; return g

def wall(mat):
    """一段墙，最多一个洞口。洞宽为 0 就是实墙"""
    g = Group("参数_墙", [("长", "f", 5, .1, 60), ("厚", "f", .8, .05, 4), ("高", "f", 6, .1, 40), ("洞宽", "f", 0, 0, 12, "0 = 实墙"), ("洞顶高", "f", 3, 0, 30, "从墙脚量到洞口最高点"),
                      ("拱高", "f", 1, 0, 12, "0 = 平头；等于半宽 = 半圆；更大 = 尖拱"), ("窗台高", "f", 0, 0, 20, "0 = 门洞"), ("洞偏移", "f", 0, -30, 30, "洞口中心离墙段中点多远"), ("底弧高", "f", 0, 0, 12, "洞口下沿往下弯多少；拱高和底弧高都等于半宽 = 圆窗"), ("山尖高", "f", 0, 0, 30, "墙顶中间比两头高多少；带洞口时，洞口要居中"), ("材质", "m", mat)], "一段带门窗洞的墙")
    p = g.p; L, t, H, w = p["长"], p["厚"], p["高"], p["洞宽"]; half = w * .5; cx = p["洞偏移"]; rise = p["拱高"].min(p["洞顶高"]); sp = p["洞顶高"] - rise; sill = p["窗台高"].min(sp); low = (sill + p["底弧高"]).min(sp); az = arch(g, half, rise); lz = arch(g, half, p["底弧高"]); x0, x1 = L * -.5, L * .5
    NV = 27; gr = g.grid(NV, 2); x, y, z = g.pos(); st = 1 / (NV - 1); e = x.abs().gt(.5 - st * .5); u = x / (.5 - st); xi = (u.max(-1.0).min(1.0) * (math.pi / 2)).sin() * half
    X = mix(e, mix(x.gt(0.0), x1, x0), xi + cx); up = y.gt(0.0); top = g.setpos(gr, g.xyz(X, 0.0, mix(up, H + p["山尖高"] * (1.0 - X.abs() / x1), sp + (1.0 - e) * az(xi))))
    parts = [top]
    for a, b in ((x0, cx - half), (cx + half, x1)): parts += [g.quad(a, b, low, sp), g.quad(a, b, 0.0, low)]
    g2 = g.grid(NV - 2, 2); x, y, z = g.pos(); xi = (x * math.pi).sin() * half
    parts.append(g.switch(sill.gt(.001), g.setpos(g2, g.xyz(xi + cx, 0.0, y.gt(0.0) * (low - lz(xi))))))
    holed = g.weld(g.join(*parts)); g3 = g.grid(3, 2); x, y, z = g.pos(); solid = g.setpos(g3, g.xyz(x * L, 0.0, y.gt(0.0) * (H + p["山尖高"] * (1.0 - x.abs() * 2.0)))); c = w.gt(.01)
    return reg(g.done(g.mat(g.thick(g.join(g.switch(c, holed), g.switch(1.0 - c, solid)), t), p["材质"])))

def slab(mat):
    g = Group("参数_板", [("长", "f", 4, .05, 200), ("宽", "f", 4, .05, 200), ("厚", "f", .3, .02, 10), ("材质", "m", mat)], "楼板、台面、顶板。顶面在原点高度")
    p = g.p; return reg(g.done(g.mat(g.box(p["长"] * -.5, p["长"] * .5, p["宽"] * -.5, p["宽"] * .5, -p["厚"], 0.0), p["材质"])))

def stair(mat):
    """直跑楼梯：沿 +X 往上走，原点在最下一级前沿的中点"""
    g = Group("参数_直梯", [("宽", "f", 2, .4, 30), ("总高", "f", 3, .1, 20), ("级数", "i", 18, 2, 120), ("总进深", "f", 5, .3, 60), ("底板厚", "f", .35, .05, 3, "斜底的厚度"), ("实心到底", "b", True), ("底面高", "f", 0, -20, 0, "实心时往下垫到多深"), ("材质", "m", mat)], "一跑直楼梯")
    p = g.p; n = p["级数"]; r = p["总高"] / n; t = p["总进深"] / n; N = n * 2 + 1
    # 侧面轮廓：2n+1 个踏步折点，再加下面 3 个点，首尾相连填成一片，再挤出宽度
    k = g.index(); base = p["底面高"]; solid = p["实心到底"]; low = (p["总高"] - p["底板厚"]).max(base); hit = ((p["底板厚"] + base) / r * t).max(0.0).min(p["总进深"])
    c1, c2 = k.gt(N - .5), k.gt(N + .5); c3 = k.gt(N + 1.5)
    x = mix(c1, mix(c3, 0.0, mix(c2, mix(solid, p["总进深"] * .5, hit), p["总进深"])), (k * .5).floor() * t); z = mix(c1, mix(c2, base, mix(solid, base, low)), (k * .5).ceil() * r)
    ln = g.weld(g.setpos(g.line(N + 3.0, (0, 0, 0), (1, 0, 0)), g.xyz(x, z, 0.0)), .0002)
    cv = g.N("GeometryNodeMeshToCurve"); g.put(cv, "Mesh", ln); cy = g.N("GeometryNodeSetSplineCyclic"); g.put(cy, 0, cv.outputs[0]); cy.inputs["Cyclic"].default_value = True
    fl = g.N("GeometryNodeFillCurve"); g.put(fl, 0, cy.outputs[0]); fl.inputs["Mode"].default_value = "N-gons"; x, y, z = g.pos()
    return reg(g.done(g.mat(g.thick(g.setpos(fl.outputs[0], g.xyz(x, 0.0, y)), p["宽"]), p["材质"])))

def spiral(mat):
    """旋梯：原点在底面圆心。从起始角开始，绕芯柱往上"""
    g = Group("参数_旋梯", [("半径", "f", 1.3, .6, 6), ("芯柱半径", "f", .18, .05, 2), ("总高", "f", 8, .5, 40), ("级数", "i", 46, 4, 240), ("圈数", "f", 2.9, .2, 14), ("起始角", "f", 0, -360, 720, "第一级前沿的角度，正东为 0，逆时针"), ("顺时针上", "b", False), ("踏板厚", "f", .22, .04, 1), ("顶平台角", "f", 0, 0, 180, "到顶后再铺多少度的歇脚板"), ("材质", "m", mat)], "绕芯柱的旋转楼梯")
    p = g.p; n = p["级数"]; r = p["总高"] / n; d = mix(p["顺时针上"], -1.0, 1.0); da = p["圈数"] * math.tau / n; a0 = p["起始角"] * (math.pi / 180); SEG = 4
    # 一级踏板：SEG 段的扇形板，直接按顶点编号铺开
    cell = g.N("GeometryNodeMeshCube"); cell.inputs["Size"].default_value = (1, 1, 1); g.put(cell, "Vertices X", SEG + 1); x, y, z = g.pos(); ang = (x + .5) * da * 1.02; rad = mix(y.gt(0.0), p["半径"], p["芯柱半径"] * .8)
    one = g.setpos(cell.outputs["Mesh"], g.xyz(ang.cos() * rad, ang.sin() * rad, mix(z.gt(0.0), r, r - p["踏板厚"])))
    one = g.flip(one)
    pts = g.line(n, (0, 0, 0), g.xyz(0.0, 0.0, r)); i = g.index(); ccw = g.real(g.inst(pts, one, rot=g.xyz(0.0, 0.0, i * da)))
    c2 = g.N("GeometryNodeMeshCube"); c2.inputs["Size"].default_value = (1, 1, 1); c2.inputs["Vertices X"].default_value = 9; x, y, z = g.pos(); ang = n * da + (x + .5) * p["顶平台角"] * (math.pi / 180); rad = mix(y.gt(0.0), p["半径"], p["芯柱半径"] * .8)
    top = g.flip(g.setpos(c2.outputs["Mesh"], g.xyz(ang.cos() * rad, ang.sin() * rad, mix(z.gt(0.0), p["总高"], p["总高"] - p["踏板厚"])))); ccw = g.join(ccw, g.switch(p["顶平台角"].gt(.5), top))
    x, y, z = g.pos(); cw = g.flip(g.move(ccw, None, None, (1, -1, 1)))
    body = g.join(g.switch(1.0 - p["顺时针上"], g.move(ccw, None, g.xyz(0.0, 0.0, a0))), g.switch(p["顺时针上"], g.move(cw, None, g.xyz(0.0, 0.0, a0))))
    return reg(g.done(g.mat(g.join(body, g.cyl(p["芯柱半径"], p["总高"] + 1.1, 0.0, 16)), p["材质"])))

def ringwall(mat):
    """弧墙：石筒、塔身、圆殿都用它。原点在圆心地面"""
    g = Group("参数_弧墙", [("外半径", "f", 1.6, .2, 40), ("厚", "f", .25, .03, 4), ("高", "f", 3, .05, 60), ("起始角", "f", 0, -720, 720), ("张角", "f", 360, 1, 360), ("段数", "i", 24, 3, 128), ("材质", "m", mat)], "一段圆弧形的墙")
    p = g.p; g0 = g.grid(g.p["段数"] + 1, 2); x, y, z = g.pos(); ang = (p["起始角"] + (x + .5) * p["张角"]) * (math.pi / 180); R = p["外半径"]; q = y.gt(0.0)
    out = g.setpos(g0, g.xyz(ang.cos() * R, ang.sin() * R, q * p["高"])); Ri = R - p["厚"]
    g1 = g.grid(g.p["段数"] + 1, 2); x, y, z = g.pos(); ang = (p["起始角"] + (x + .5) * p["张角"]) * (math.pi / 180); q = y.gt(0.0); inn = g.flip(g.setpos(g1, g.xyz(ang.cos() * Ri, ang.sin() * Ri, q * p["高"])))
    caps = []
    for lv, fl in ((1, False), (0, True)):
        c = g.grid(g.p["段数"] + 1, 2); x, y, z = g.pos(); ang = (p["起始角"] + (x + .5) * p["张角"]) * (math.pi / 180); rr = mix(y.gt(0.0), Ri, R); c = g.setpos(c, g.xyz(ang.cos() * rr, ang.sin() * rr, p["高"] * float(lv))); caps.append(g.flip(c) if fl else c)
    ends = []
    for at, fl in ((0.0, False), (1.0, True)):
        c = g.grid(2, 2); x, y, z = g.pos(); ang = (p["起始角"] + at * p["张角"]) * (math.pi / 180); rr = mix(x.gt(0.0), R, Ri); c = g.setpos(c, g.xyz(ang.cos() * rr, ang.sin() * rr, y.gt(0.0) * p["高"])); ends.append(g.flip(c) if fl else c)
    e = g.switch(p["张角"].lt(359.9), g.join(*ends))
    return reg(g.done(g.mat(g.weld(g.join(out, inn, *caps, e)), p["材质"])))

def holeslab(mat):
    """方板中间开圆洞，铺在旋梯穿过楼板的地方。顶面在原点高度"""
    g = Group("参数_圆洞板", [("边长", "f", 3, .3, 20), ("洞半径", "f", 1.3, .1, 10), ("厚", "f", .3, .02, 4), ("材质", "m", mat)], "带圆洞的方形楼板")
    p = g.p; m = g.grid(33, 2); x, y, z = g.pos(); a = (x + .5) * math.tau; o = (p["边长"] * .5) / a.cos().abs().max(a.sin().abs()); r = mix(y.gt(0.0), p["洞半径"], o)
    return reg(g.done(g.mat(g.thick(g.weld(g.setpos(m, g.xyz(a.cos() * r, a.sin() * r, 0.0))), p["厚"], False, (0.0, 0.0, -1.0)), p["材质"])))

def ramp(mat):
    """顶面带坡的矮墙：台阶两侧的护墙。沿 +X"""
    g = Group("参数_斜护墙", [("长", "f", 8, .2, 60), ("厚", "f", .6, .05, 90), ("高", "f", 1, 0, 10), ("升高", "f", 4, -20, 20, "终点比起点高多少"), ("底随坡", "b", False), ("底面高", "f", 0, -20, 20), ("材质", "m", mat)], "顶面带坡的护墙")
    p = g.p; b = g.box(0.0, 1.0, p["厚"] * -.5, p["厚"] * .5, 0.0, 1.0); x, y, z = g.pos(); s = x * p["升高"]; return reg(g.done(g.mat(g.setpos(b, g.xyz(x * p["长"], y, mix(z.gt(.5), s + p["高"], mix(p["底随坡"], s, p["底面高"])))), p["材质"])))

def gable(mat):
    """人字坡顶：屋脊沿 +X，原点在起点檐口高度的中线"""
    g = Group("参数_坡顶", [("长", "f", 10, .5, 80), ("跨", "f", 8, .5, 40), ("脊高", "f", 3, .1, 30, "屋脊比檐口高多少"), ("厚", "f", .35, .05, 2), ("檐出", "f", .4, 0, 3), ("山墙厚", "f", .6, 0, 3, "0 = 不封山墙"), ("材质", "m", mat), ("山墙材质", "m", "白模_墙")], "人字坡顶，可带两头山墙")
    p = g.p; h = p["跨"] * .5; e = h + p["檐出"]; H = p["脊高"]
    m = g.grid(3, 2); x, y, z = g.pos(); u = x.abs() * 2.0; roof = g.thick(g.setpos(m, g.xyz(0.0, x * -2.0 * e, H - u * H * (e / h) + y.gt(0.0) * p["厚"])), p["长"], False, (1.0, 0.0, 0.0))
    m = g.grid(3, 2); x, y, z = g.pos(); tri = g.weld(g.setpos(m, g.xyz(0.0, x * -2.0 * h, y.gt(0.0) * (1.0 - x.abs() * 2.0) * H))); gw = g.thick(tri, p["山墙厚"], False, (1.0, 0.0, 0.0)); gw = g.join(gw, g.move(gw, g.xyz(p["长"] - p["山墙厚"], 0.0, 0.0)))
    return reg(g.done(g.join(g.mat(roof, p["材质"]), g.mat(g.switch(p["山墙厚"].gt(.01), gw), p["山墙材质"]))))

def rail(mat):
    """栏杆：方柱加扶手，沿 +X；两端高度可以不同，用在楼梯上"""
    g = Group("参数_栏杆", [("长", "f", 4, .3, 60), ("高", "f", 1.0, .3, 2), ("升高", "f", 0, -20, 20, "终点比起点高多少"), ("立柱间距", "f", .45, .12, 3), ("立柱粗", "f", .09, .02, .6), ("扶手粗", "f", .16, .04, .8), ("材质", "m", mat)], "栏杆")
    p = g.p; L, h = p["长"], p["高"]; n = (L / p["立柱间距"]).ceil().max(1.0); k = p["升高"] / L; w = p["立柱粗"] * .5; q = p["扶手粗"] * .5
    pts = g.line(n + 1.0, (0, 0, 0), g.xyz(L / n, 0.0, p["升高"] / n)); posts = g.real(g.inst(pts, g.box(-w, w, -w, w, 0.0, h)))
    bar = g.box(0.0, 1.0, -q, q, h - q * .6, h + q); x, y, z = g.pos(); bar = g.setpos(bar, g.xyz(x * L, y, z + x * p["升高"]))
    return reg(g.done(g.mat(g.join(posts, bar), p["材质"])))

def barrel(mat):
    """筒拱通道：沿 +X。原点在通道底面起点的中线"""
    g = Group("参数_筒拱", [("长", "f", 8, .1, 80), ("净宽", "f", 2.8, .6, 12), ("起拱高", "f", 1.2, 0, 10), ("拱高", "f", 1.4, .1, 8), ("壁厚", "f", .7, .1, 4), ("材质", "m", mat)], "带直墙脚的拱顶通道（墓窖暗渠用）")
    p = g.p; h = p["净宽"] * .5; T_ = p["壁厚"]; ai, ao = arch(g, h, p["拱高"]), arch(g, h + T_, p["拱高"] + T_); NS = 23
    m = g.grid(NS, 2); x, y, z = g.pos(); st = 1 / (NS - 1); e = x.abs().gt(.5 - st * .5); s_ = (x / (.5 - st)).max(-1.0).min(1.0); k = (s_ * (math.pi / 2)).sin(); o = y.gt(0.0)
    yy = k * (h + o * T_); zz = (1.0 - e) * (p["起拱高"] + mix(o, ao(yy), ai(yy))); m = g.setpos(m, g.xyz(0.0, -yy, zz))
    return reg(g.done(g.mat(g.thick(m, p["长"], False, (1.0, 0.0, 0.0)), p["材质"])))

# ================================================================ 第二批：柱、拱、拱顶、花窗、门、家具、占位
def arc(g, h, r):
    """半边拱的圆弧：拱高不小于半跨是两心尖拱（等于就是半圆），小于半跨是一段平缓圆弧。返回圆心 x、圆心 z、半径"""
    h = h.max(.001); p = r.gt(h * .999); c = (r * r - h * h) / (h * 2.0); R2 = (h * h + r * r) / (r * 2.0); return mix(p, -c, 0.0), mix(p, 0.0, r - R2), mix(p, h + c, R2)
def arcz(g, h, r):
    cx, cz, R = arc(g, h, r); return lambda x: cz + ((R * R - (x.abs() - cx) * (x.abs() - cx)).max(0.0)).sqrt()
def halfarch(g, h, r, w, v0, v1, xe=0.0, seg=10, chamfer=True, w1=None):
    """半边拱肋：在 XZ 平面里，从 x=+h 的起拱点弯到 x=xe。w 进深（Y 方向），v0 到 v1 是沿半径方向的范围，负的朝洞里。chamfer 把朝里的两条棱削掉"""
    cx, cz, R = arc(g, h, r); n = g.N("GeometryNodeMeshCube"); n.inputs["Size"].default_value = (1, 1, 1); n.inputs["Vertices X"].default_value = seg + 1; n.inputs["Vertices Y"].default_value = 4 if chamfer else 2; x, y, z = g.pos(); s = x + .5; top = z.gt(0.0)
    if chamfer: out = y.abs().gt(.3); u = y.sign() * mix(out, w * .5, w * .24); v = mix(top, v1, mix(out, v0 * .5 + v1 * .5, v0))
    else: u = y.sign() * w * .5; v = mix(top, v1, v0)
    a0 = ((h - cx) / R).min(1.0).acos(); a1 = ((xe - cx) / (R + v)).max(-1.0).min(1.0).acos(); a = a0 + (a1 - a0) * s
    return g.flip(g.setpos(n.outputs["Mesh"], g.xyz(cx + (R + v) * a.cos(), u, cz + (R + v) * a.sin())))
def fullarch(g, *a, **k): q = halfarch(g, *a, **k); return g.join(q, g.move(q, None, (0, 0, math.pi)))
def ringbar(g, r, w, d, seg=32):
    """XZ 平面里的圆环，方截面"""
    m = g.grid(seg + 1, 5); x, y, z = g.pos(); a = x * math.tau; j = ((y + .5) * 4.0 + .5).floor().mod(4.0); ro = j.gt(.5) * j.lt(2.5); yo = j.gt(1.5); rr = r + (ro - .5) * w
    return g.flip(g.weld(g.setpos(m, g.xyz(a.cos() * rr, (yo - .5) * d, a.sin() * rr))))
def arcbar(g, r, a0, a1, w, d, seg=12):
    n = g.N("GeometryNodeMeshCube"); n.inputs["Size"].default_value = (1, 1, 1); n.inputs["Vertices X"].default_value = seg + 1; x, y, z = g.pos(); a = a0 + (a1 - a0) * (x + .5); rr = r + z * w
    return g.flip(g.setpos(n.outputs["Mesh"], g.xyz(rr * a.cos(), y * d, rr * a.sin())))
def beam(g, p0, p1, w, h):
    """YZ 平面里的一根斜梁，p 是 (y, z)"""
    n = g.N("GeometryNodeMeshCube"); n.inputs["Size"].default_value = (1, 1, 1); x, y, z = g.pos(); s = y + .5; return g.setpos(n.outputs["Mesh"], g.xyz(x * w, p0[0] + (p1[0] - p0[0]) * s, p0[1] + (p1[1] - p0[1]) * s + z * h))
def stack(g, prof, seg, **k): return [g.cyl(a[0], b[1] - a[1], a[1], seg, b[0]) for a, b in zip(prof, prof[1:])]      # 一节一节的锥台，叠成柱脚柱头

def pier(mat):
    """束柱：八角柱脚、圆柱身、一圈附柱、外撇的柱头"""
    g = Group("参数_束柱", [("高", "f", 8.6, .5, 30), ("柱身半径", "f", .6, .05, 3), ("附柱数", "i", 8, 0, 16), ("附柱半径", "f", .17, .01, 1), ("柱脚高", "f", .9, .05, 3), ("柱头高", "f", .9, .05, 3), ("柱头挑出", "f", 1.5, 1, 3, "柱头顶面是柱身的几倍宽"), ("材质", "m", mat)], "哥特束柱；附柱数为 0 就是墓窖用的粗圆柱")
    p = g.p; H, r, rs, b, c = p["高"], p["柱身半径"], p["附柱半径"], p["柱脚高"], p["柱头高"]; has = p["附柱数"].gt(.5); ro = r + has * rs * 1.1; t = r * p["柱头挑出"]
    parts = [g.cyl(ro * 1.28, b * .5, 0.0, 8), g.cyl(ro * 1.28, b * .12, b * .5, 8, ro * 1.12), g.cyl(ro * 1.12, b * .22, b * .62, 24), g.cyl(ro * 1.12, b * .16, b * .84, 24, r), g.cyl(r, H - b * .5 - c, b * .5, 24), g.cyl(r * 1.1, c * .1, H - c, 24), g.cyl(r, c * .35, H - c * .95, 24, r * .75 + t * .25), g.cyl(r * .75 + t * .25, c * .35, H - c * .6, 24, t * .98), g.cyl(t * 1.06, c * .25, H - c * .25, 8)]
    sh = g.join(g.cyl(rs, H - b * .6 - c, b * .6, 10), g.cyl(rs * 1.35, b * .14, b * .84, 10), g.cyl(rs * 1.3, c * .1, H - c * 1.02, 10), g.cyl(rs, c * .5, H - c, 10, rs * 1.9)); n = p["附柱数"].max(1.0)
    ln = g.line(n, (0, 0, 0), (1, 0, 0)); a = g.index() * math.tau / n; pts = g.setpos(ln, g.xyz(a.cos() * (r + rs * .35), a.sin() * (r + rs * .35), 0.0))
    return reg(g.done(g.mat(g.join(*parts, g.switch(has, g.real(g.inst(pts, sh)))), p["材质"])))

def respond(mat):
    """贴墙的附柱：一根或三根一组，原点在墙面上，朝 +Y"""
    g = Group("参数_附柱", [("高", "f", 7, .3, 40), ("半径", "f", .16, .02, 1), ("三根一组", "b", True), ("柱头高", "f", .5, .05, 2), ("有柱脚", "b", True), ("材质", "m", mat)], "贴墙的细柱，接住拱肋")
    p = g.p; H, r, c = p["高"], p["半径"], p["柱头高"]; one = lambda q: g.join(g.cyl(r * q, H - c * .5, 0.0, 12), g.cyl(r * q * 1.25, c * .12, H - c, 12), g.cyl(r * q, c * .62, H - c * .88, 12, r * q * 1.9), g.switch(p["有柱脚"], g.join(g.cyl(r * q * 1.7, r * 1.3, 0.0, 8), g.cyl(r * q * 1.7, r * .9, r * 1.3, 12, r * q))))
    s = one(.72); d = r * 1.55; tri = g.join(g.move(s, g.xyz(d, r * -.2, 0.0)), g.move(s, g.xyz(-d, r * -.2, 0.0))); ab = g.box(r * -3.2, r * 3.2, r * -1.2, r * 2.0, H - c * .26, H); ab1 = g.box(r * -2.0, r * 2.0, r * -1.2, r * 2.0, H - c * .26, H)
    return reg(g.done(g.mat(g.join(one(1.0), g.switch(p["三根一组"], g.join(tri, ab)), g.switch(1.0 - p["三根一组"], ab1)), p["材质"])))

def corbel(mat):
    g = Group("参数_牛腿", [("高", "f", .7, .1, 4), ("半径", "f", .34, .05, 2), ("材质", "m", mat)], "从墙上挑出来接拱肋的石托。原点在顶面")
    p = g.p; H, r = p["高"], p["半径"]; return reg(g.done(g.mat(g.move(g.join(g.cyl(r * .12, H * .22, 0.0, 8, r * .42), g.cyl(r * .42, H * .5, H * .22, 8, r * .9), g.cyl(r, H * .28, H * .72, 8)), g.xyz(0.0, 0.0, -H)), p["材质"])))

def archtrim(mat):
    """门洞和连拱的石套。原点在洞口底边中点，洞口沿 X，墙厚沿 Y"""
    g = Group("参数_拱圈", [("洞宽", "f", 2, .2, 20), ("洞顶高", "f", 3, .2, 30), ("拱高", "f", 1.5, .05, 14), ("圈宽", "f", .16, .02, 2, "石套在墙面上多宽"), ("内凸", "f", .03, 0, 1, "往洞里凸多少"), ("进深", "f", .9, .05, 5), ("有腿", "b", True), ("材质", "m", mat)], "沿着洞口的一圈石套")
    p = g.p; h = p["洞宽"] * .5; r = p["拱高"]; sp = p["洞顶高"] - r; a = g.move(fullarch(g, h, r, p["进深"], -p["内凸"], p["圈宽"], seg=12, chamfer=False), g.xyz(0.0, 0.0, sp)); d = p["进深"] * .5
    legs = g.join(g.box(h - p["内凸"], h + p["圈宽"], -d, d, 0.0, sp), g.box(-h - p["圈宽"], -h + p["内凸"], -d, d, 0.0, sp)); return reg(g.done(g.mat(g.join(a, g.switch(p["有腿"], legs)), p["材质"])))

def vault(mat):
    """一间四分肋拱顶。原点在起拱高度的平面中心，X 跨和 Y 跨各自有自己的拱高"""
    g = Group("参数_肋拱顶", [("X跨", "f", 6, .4, 30), ("Y跨", "f", 5, .4, 30), ("X拱高", "f", 3.6, .1, 16), ("Y拱高", "f", 3.4, .1, 16), ("对角拱高", "f", 4, .1, 18), ("板厚", "f", .1, .02, 1), ("肋宽", "f", .34, .04, 2), ("肋高", "f", .36, .04, 2), ("南横肋", "b", True), ("北横肋", "b", True), ("侧肋", "b", True), ("拱心石", "f", .26, 0, 1.5), ("中孔半径", "f", 0, 0, 5, "0 = 不开；给采光亭留的圆孔"), ("让位半径", "f", 0, 0, 5, "0 = 不让；旋梯石筒穿过拱顶的地方挖掉多大"), ("让位X", "f", 0, -20, 20), ("让位Y", "f", 0, -20, 20), ("板材质", "m", "白模_顶"), ("材质", "m", mat)], "四分肋拱顶，一个开间")
    p = g.p; hx, hy = p["X跨"] * .5, p["Y跨"] * .5; hd = (hx * hx + hy * hy).sqrt(); ad = arcz(g, hd, p["对角拱高"]); NT, NQ = 17, 5
    def cell(a, b, r):
        z1 = arcz(g, a, r); m = g.grid(NT, NQ); x, y, z = g.pos(); u = (x * math.pi).sin(); q = y + .5; k = u.abs(); return g.setpos(m, g.xyz(u * a, (k + (1.0 - k) * q) * b, (1.0 - q) * ad(k * hd) + q * z1(u * a)))
    A, C = cell(hx, hy, p["X拱高"]), cell(hy, hx, p["Y拱高"]); R_ = lambda m, a: g.move(m, None, (0, 0, a)); web = g.weld(g.join(A, R_(A, math.pi), R_(C, math.pi / 2), R_(C, -math.pi / 2)))
    web = g.thick(g.flip(web), p["板厚"], False, (0.0, 0.0, 1.0)); d = g.N("GeometryNodeMeshBoolean", operation='DIFFERENCE'); g.put(d, "Mesh 1", web); g.ng.links.new(g.cyl(p["中孔半径"].max(.05), p["对角拱高"] + 2.0, 0.0, 32), d.inputs["Mesh 2"]); has = p["中孔半径"].gt(.01); web = g.mat(g.join(g.switch(has, d.outputs["Mesh"]), g.switch(1.0 - has, web)), p["板材质"])
    w, t, e = p["肋宽"], p["肋高"], p["中孔半径"]; rx = fullarch(g, hx, p["X拱高"], w, -t, .03); ry = R_(fullarch(g, hy, p["Y拱高"], w, -t, .03), math.pi / 2); rd = fullarch(g, hd, p["对角拱高"], w * .72, t * -.8, .03, xe=e, seg=12); an = hy.atan2(hx)
    ribs = g.join(g.switch(p["南横肋"], g.move(rx, g.xyz(0.0, -hy, 0.0))), g.switch(p["北横肋"], g.move(rx, g.xyz(0.0, hy, 0.0))), g.switch(p["侧肋"], g.join(g.move(ry, g.xyz(hx, 0.0, 0.0)), g.move(ry, g.xyz(-hx, 0.0, 0.0)))), g.move(rd, None, g.xyz(0.0, 0.0, an)), g.move(rd, None, g.xyz(0.0, 0.0, -an)), g.switch(p["拱心石"].gt(.01) * e.lt(.01), g.cyl(p["拱心石"], t * 1.25, p["对角拱高"] - t * 1.2, 12, p["拱心石"] * 1.1)))
    whole = g.join(web, g.mat(ribs, p["材质"])); cut = g.N("GeometryNodeMeshBoolean", operation='DIFFERENCE', solver='EXACT'); g.put(cut, "Mesh 1", whole); cut.inputs["Self Intersection"].default_value = True; g.ng.links.new(g.move(g.cyl(p["让位半径"].max(.05), 12.0, -2.0, 32), g.xyz(p["让位X"], p["让位Y"], 0.0)), cut.inputs["Mesh 2"]); on = p["让位半径"].gt(.01)
    return reg(g.done(g.join(g.switch(on, cut.outputs["Mesh"]), g.switch(1.0 - on, whole))))

def tracery(mat):
    """花窗：石框、竖梃、小尖拱、一个圆环，再加一片玻璃。原点在窗台中点"""
    g = Group("参数_花窗", [("宽", "f", 1.9, .2, 10), ("高", "f", 5, .3, 24, "窗台到拱尖"), ("拱高", "f", 1.65, .05, 10), ("分格", "i", 2, 1, 4), ("圆环半径", "f", .35, 0, 3), ("圆环高", "f", 4.1, 0, 24), ("条宽", "f", .11, .02, .6), ("条厚", "f", .24, .02, 1), ("玻璃", "b", True), ("玻璃材质", "m", "白模_玻璃"), ("材质", "m", mat)], "带玻璃的花窗")
    p = g.p; h = p["宽"] * .5; r = p["拱高"]; sp = p["高"] - r; b, d = p["条宽"], p["条厚"]; n = p["分格"]; sw = p["宽"] / n; ssp = sp - sw * .18
    fr = g.join(g.move(fullarch(g, h, r, d * 1.3, b * -1.3, .02, seg=10, chamfer=False), g.xyz(0.0, 0.0, sp)), g.box(h - b * 1.3, h + .02, d * -.65, d * .65, 0.0, sp), g.box(-h - .02, -h + b * 1.3, d * -.65, d * .65, 0.0, sp), g.box(-h, h, d * -.75, d * .75, -.02, b * 1.5))
    sub = fullarch(g, sw * .5, sw * .92, d, b * -.5, b * .5, seg=7, chamfer=False); subs = g.real(g.inst(g.line(n, g.xyz(sw * .5 - h, 0.0, ssp), g.xyz(sw, 0.0, 0.0)), sub)); ml = g.real(g.inst(g.line(n - 1.0, g.xyz(sw - h, 0.0, 0.0), g.xyz(sw, 0.0, 0.0)), g.box(b * -.5, b * .5, d * -.5, d * .5, 0.0, ssp)))
    rg = g.move(ringbar(g, p["圆环半径"], b, d, 24), g.xyz(0.0, 0.0, p["圆环高"])); m = g.grid(17, 2); x, y, z = g.pos(); u = (x * math.pi).sin() * h; az = arcz(g, h, r); pane = g.thick(g.setpos(m, g.xyz(u, 0.0, y.gt(0.0) * (sp + az(u)))), .03)
    return reg(g.done(g.join(g.mat(g.join(fr, g.switch(n.gt(1.5), g.join(subs, ml)), g.switch(p["圆环半径"].gt(.03), rg)), p["材质"]), g.mat(g.switch(p["玻璃"], pane), p["玻璃材质"]))))

def rose(mat):
    g = Group("参数_玫瑰窗", [("半径", "f", 4.3, .5, 10), ("花瓣数", "i", 12, 4, 24), ("条宽", "f", .17, .02, .8), ("条厚", "f", .42, .04, 2), ("玻璃材质", "m", "白模_玻璃"), ("材质", "m", mat)], "玫瑰窗。原点在圆心，朝 Y")
    p = g.p; R, n, b, d = p["半径"], p["花瓣数"], p["条宽"], p["条厚"]; da = math.tau / n; sn = (da * .5).sin(); r0, r2 = R * .17, R * .70; rp = r2 * sn / (1.0 + sn); rc = r2 - rp; r3 = R * .85; rs = (r3 * sn * .9).min(R * .14); cs = (da * .5).cos()
    petal = g.join(g.move(arcbar(g, rp * .97, -1.75, 1.75, b, d), g.xyz(rc, 0.0, 0.0)), g.move(g.box(r0, rc * cs, d * -.5, d * .5, b * -.4, b * .4), None, g.xyz(0.0, da * -.5, 0.0)), g.box(r2, R * .98, d * -.4, d * .4, b * -.35, b * .35), g.move(ringbar(g, rs, b * .85, d, 18), g.xyz(r3 * cs, 0.0, r3 * sn)))
    i = g.index(); pet = g.real(g.inst(g.line(n, (0, 0, 0), (0, 0, 0)), petal, rot=g.xyz(0.0, i * da, 0.0)))
    glass = g.move(g.cyl(R, .03, -.015, 48), None, (math.pi / 2, 0, 0)); return reg(g.done(g.join(g.mat(g.join(ringbar(g, R - b * .8, b * 2.2, d * 1.4, 64), ringbar(g, r0, b, d, 24), pet), p["材质"]), g.mat(glass, p["玻璃材质"]))))

def dome(mat):
    """圆穹顶，顶上开天窗。原点在起拱高度的圆心"""
    g = Group("参数_穹顶", [("半径", "f", 5.2, .5, 20), ("拱高", "f", 3.4, .2, 20, "起拱到天窗口"), ("天窗半径", "f", 2.9, 0, 15), ("壳厚", "f", .4, .05, 3), ("肋数", "i", 8, 0, 32), ("肋宽", "f", .3, .04, 2), ("肋高", "f", .28, .04, 2), ("板材质", "m", "白模_顶"), ("玻璃材质", "m", "白模_玻璃"), ("材质", "m", mat)], "带肋的圆穹顶和天窗")
    p = g.p; R, t, ro = p["半径"], p["壳厚"], p["天窗半径"].max(.05); fm = (ro / R).acos(); Hz = p["拱高"] / fm.sin(); M = 10
    m = g.grid(49, 2 * M + 1); x, y, z = g.pos(); a = x * math.tau; j = ((y + .5) * (2.0 * M) + .5).floor().mod(2.0 * M); outer = j.gt(M - .5); q = mix(outer, (2.0 * M - 1.0) - j, j) / (M - 1.0); f = fm * q; rr = (R + outer * t) * f.cos(); zz = (Hz + outer * t) * f.sin(); shell = g.flip(g.weld(g.setpos(m, g.xyz(a.cos() * rr, a.sin() * rr, zz))))
    n = g.N("GeometryNodeMeshCube"); n.inputs["Size"].default_value = (1, 1, 1); n.inputs["Vertices X"].default_value = M + 1; x, y, z = g.pos(); f = fm * (x + .5); v = z.gt(0.0) * .04 - z.lt(0.0) * p["肋高"]; rib = g.flip(g.setpos(n.outputs["Mesh"], g.xyz((R + v) * f.cos(), y * p["肋宽"], (Hz + v) * f.sin()))); k = p["肋数"].max(1.0); da = math.tau / k
    i = g.index(); ribs = g.real(g.inst(g.line(k, (0, 0, 0), (0, 0, 0)), rib, rot=g.xyz(0.0, 0.0, i * da))); bar = g.box(.2, ro, p["肋宽"] * -.22, p["肋宽"] * .22, 0.0, .3); i = g.index(); bars = g.move(g.real(g.inst(g.line(k, (0, 0, 0), (0, 0, 0)), bar, rot=g.xyz(0.0, 0.0, i * da))), g.xyz(0.0, 0.0, p["拱高"]))
    lip = g.move(g.move(ringbar(g, ro, .35, .5, 48), None, (math.pi / 2, 0, 0)), g.xyz(0.0, 0.0, p["拱高"] + .1)); hub = g.cyl(.34, .42, p["拱高"] - .05, 12); glass = g.cyl(ro, .04, p["拱高"] + .3, 48)
    return reg(g.done(g.join(g.mat(shell, p["板材质"]), g.mat(g.join(g.switch(p["肋数"].gt(.5), g.join(ribs, bars, hub)), lip), p["材质"]), g.mat(glass, p["玻璃材质"]))))

def truss(mat):
    """木屋架：跨 Y，原点在檐口高度的中线"""
    g = Group("参数_木屋架", [("跨", "f", 13.2, 1, 40), ("脊高", "f", 8.6, .3, 24), ("梁粗", "f", .34, .05, 1.2), ("拱撑", "b", True), ("系梁位置", "f", .56, .05, .95, "在屋脊高度的几成处"), ("材质", "m", mat)], "一榀木屋架")
    p = g.p; h, H, w = p["跨"] * .5, p["脊高"], p["梁粗"]; q = p["系梁位置"]; raf = g.flip(beam(g, (h, H * 0.0), (w * 0.0, H), w, w * 1.3)); yc = h * (1.0 - q)
    br = g.move(fullarch(g, h * .94, H * q * 1.02, w * .8, w * -.9, 0.0, seg=10, chamfer=False), g.xyz(0.0, 0.0, H * -.08), (0, 0, math.pi / 2))
    return reg(g.done(g.mat(g.join(raf, g.move(raf, None, (0, 0, math.pi)), g.box(w * -.42, w * .42, -yc, yc, H * q - w * .5, H * q + w * .5), g.box(w * -.35, w * .35, w * -.35, w * .35, H * q, H), g.switch(p["拱撑"], br)), p["材质"])))

def frustum(mat):
    g = Group("参数_锥台", [("长", "f", 2, .02, 40), ("宽", "f", 2, .02, 40), ("顶长", "f", 1, .0, 40), ("顶宽", "f", 1, 0, 40), ("高", "f", 1, .02, 30), ("材质", "m", mat)], "上下两头大小不同的方台：烟罩、棺盖、攒尖小顶")
    p = g.p; b = g.box(-1.0, 1.0, -1.0, 1.0, 0.0, 1.0); x, y, z = g.pos(); return reg(g.done(g.mat(g.setpos(b, g.xyz(x * .5 * mix(z.gt(.5), p["顶长"].max(.01), p["长"]), y * .5 * mix(z.gt(.5), p["顶宽"].max(.01), p["宽"]), z * p["高"])), p["材质"])))

def cone(mat):
    g = Group("参数_柱锥", [("边数", "i", 24, 3, 64), ("底半径", "f", 1, .01, 20), ("顶半径", "f", 1, 0, 20), ("高", "f", 1, .01, 40), ("材质", "m", mat)], "圆柱、棱柱、尖锥")
    p = g.p; return reg(g.done(g.mat(g.cyl(p["底半径"], p["高"], 0.0, p["边数"], p["顶半径"]), p["材质"])))

def leaf(mat):
    """门扇：合页在原点，门沿 +X。叶宽小于洞宽就是对开门的一扇"""
    g = Group("参数_门扇", [("洞宽", "f", 1.2, .3, 8), ("洞顶高", "f", 2.4, .5, 10), ("拱高", "f", 1, 0, 6), ("叶宽", "f", 1.2, .2, 8), ("厚", "f", .07, .02, .5), ("横档", "b", True), ("材质", "m", mat), ("铁件材质", "m", "白模_铁")], "木门扇，顶边跟着门洞的尖拱走")
    p = g.p; h = p["洞宽"] * .5; r = p["拱高"]; sp = p["洞顶高"] - r; az = arcz(g, h, r.max(.01)); m = g.grid(17, 2); x, y, z = g.pos(); u = (x + .5) * p["叶宽"]; pane = g.thick(g.setpos(m, g.xyz(u, 0.0, mix(y.gt(0.0), sp + mix(r.gt(.02), az(u - h), 0.0) - .02, .02))), p["厚"])
    t = p["厚"]; bar = lambda z0: g.box(p["叶宽"] * .04, p["叶宽"] * .9, t * -.85, t * .85, z0, z0 + .1); ring = g.move(ringbar(g, .09, .025, .03, 12), g.xyz(p["叶宽"] * .88, t * .95, 1.0))
    return reg(g.done(g.join(g.mat(pane, p["材质"]), g.mat(g.switch(p["横档"], g.join(bar(sp * .16), bar(sp * .86), ring)), p["铁件材质"]))))

def grille(mat):
    g = Group("参数_铁栅", [("宽", "f", 1.6, .2, 8), ("高", "f", 2.6, .3, 8), ("拱高", "f", 0, 0, 5), ("竖条数", "i", 8, 2, 40), ("条粗", "f", .06, .01, .3), ("横条数", "i", 3, 1, 12), ("材质", "m", mat)], "铁栅。原点在底边中点")
    p = g.p; h = p["宽"] * .5; n = p["竖条数"]; w = p["条粗"] * .5; sp = p["高"] - p["拱高"]; az = arcz(g, h, p["拱高"].max(.01)); s = p["宽"] / n; i = g.index(); x = s * (i + .5) - h; top = sp + p["拱高"].gt(.02) * az(x)
    b = g.inst(g.line(n, g.xyz(s * .5 - h, 0.0, 0.0), g.xyz(s, 0.0, 0.0)), g.box(-w, w, -w, w, 0.0, 1.0)); q = g.N("GeometryNodeScaleInstances"); g.put(q, "Instances", b); i = g.index(); x = s * (i + .5) - h; g.put(q, "Scale", g.xyz(1.0, 1.0, sp + p["拱高"].gt(.02) * az(x))); bars = g.real(q.outputs[0])
    m = p["横条数"]; hz = g.real(g.inst(g.line(m, g.xyz(0.0, 0.0, sp * .12), g.xyz(0.0, 0.0, sp * .8 / (m - 1.0).max(1.0))), g.box(-h, h, w * -.8, w * .8, w * -1.4, w * 1.4))); return reg(g.done(g.mat(g.join(bars, hz), p["材质"])))

def table(mat):
    g = Group("参数_桌", [("长", "f", 2, .2, 14), ("宽", "f", .9, .2, 5), ("高", "f", .8, .2, 2), ("面厚", "f", .09, .02, .5), ("腿粗", "f", .12, .03, .6), ("腿对数", "i", 2, 2, 6), ("横撑", "b", True), ("材质", "m", mat)], "桌、凳、台")
    p = g.p; L, W, H, t = p["长"] * .5, p["宽"] * .5, p["高"], p["面厚"]; q = p["腿粗"] * .5; n = p["腿对数"]; a = L * .9 - q; st = a * 2.0 / (n - 1.0); pair = g.join(g.box(-q, q, W * .82 - q * 2.0, W * .82, 0.0, H - t), g.box(-q, q, W * -.82, W * -.82 + q * 2.0, 0.0, H - t))
    return reg(g.done(g.mat(g.join(g.box(-L, L, -W, W, H - t, H), g.real(g.inst(g.line(n, g.xyz(-a, 0.0, 0.0), g.xyz(st, 0.0, 0.0)), pair)), g.switch(p["横撑"], g.box(-a, a, q * -.7, q * .7, H * .22, H * .22 + q * 1.6))), p["材质"])))

def pew(mat):
    g = Group("参数_长椅", [("长", "f", 3.5, .6, 12), ("座高", "f", .46, .2, .8), ("背高", "f", 1.1, .5, 2), ("座深", "f", .44, .2, 1), ("材质", "m", mat)], "长椅。人朝 +Y 坐")
    p = g.p; L, s, b, d = p["长"] * .5, p["座高"], p["背高"], p["座深"]; end = lambda x0: g.join(g.box(x0, x0 + .07, d * -.62, d * .5, 0.0, s * 1.35), g.box(x0, x0 + .07, d * -.62, d * -.3, s * 1.3, b))
    return reg(g.done(g.mat(g.join(g.box(-L, L, d * -.5, d * .5, s - .05, s), g.box(-L, L, d * -.56, d * -.44, s, b), g.box(-L, L, d * -.66, d * -.34, b, b + .06), end(-L - .05), end(L - .02), g.box(-L, L, d * -.3, d * -.22, .08, s - .05)), p["材质"])))

def shelf(mat):
    g = Group("参数_架子", [("长", "f", 3, .3, 14), ("深", "f", .6, .1, 3), ("高", "f", 2.4, .3, 6), ("层数", "i", 4, 1, 10), ("板厚", "f", .06, .02, .3), ("背板", "b", False), ("材质", "m", mat)], "货架、书架")
    p = g.p; L, D_, H, t = p["长"] * .5, p["深"] * .5, p["高"], p["板厚"]; n = p["层数"]; sh = g.real(g.inst(g.line(n, g.xyz(0.0, 0.0, H * .06), g.xyz(0.0, 0.0, H * .88 / (n - 1.0).max(1.0))), g.box(-L, L, -D_, D_, 0.0, t))); m = (p["长"] / 1.6).ceil() + 1.0
    post = g.real(g.inst(g.line(m, g.xyz(-L, 0.0, 0.0), g.xyz(p["长"] / (m - 1.0), 0.0, 0.0)), g.join(g.box(t * -.8, t * .8, -D_ - .01, -D_ + t * 1.6, 0.0, H), g.box(t * -.8, t * .8, D_ - t * 1.6, D_ + .01, 0.0, H)))); return reg(g.done(g.mat(g.join(sh, post, g.switch(p["背板"], g.box(-L, L, D_ - .02, D_ + .03, H * .05, H))), p["材质"])))

def bed(mat):
    g = Group("参数_床", [("长", "f", 2, .8, 4), ("宽", "f", .9, .4, 4), ("高", "f", .45, .1, 2), ("床头高", "f", 1, .2, 5), ("材质", "m", mat), ("被褥材质", "m", "白模_布")], "床。床头在 +Y 端，原点在地面中心")
    p = g.p; L, W, H = p["长"] * .5, p["宽"] * .5, p["高"]; return reg(g.done(g.join(g.mat(g.join(g.box(-W, W, -L, L, H * .35, H * .7), g.box(-W - .04, W + .04, L - .04, L + .05, 0.0, p["床头高"]), g.box(-W - .03, W + .03, -L - .05, -L + .03, 0.0, H * 1.15), g.box(-W, -W + .08, -L, L, 0.0, H * .4), g.box(W - .08, W, -L, L, 0.0, H * .4)), p["材质"]), g.mat(g.join(g.box(-W + .03, W - .03, -L + .04, L - .05, H * .7, H), g.box(W * -.7, W * .7, L - .5, L - .1, H, H + .12)), p["被褥材质"]))))

def tomb(mat):
    g = Group("参数_石棺", [("长", "f", 2.5, .5, 6), ("宽", "f", 1.2, .3, 4), ("高", "f", .95, .2, 3), ("盖高", "f", .28, .02, 1.5), ("盖顶收分", "f", .55, 0, 1), ("材质", "m", mat)], "石棺，盖子是四坡的")
    p = g.p; L, W, H, c = p["长"] * .5, p["宽"] * .5, p["高"], p["盖高"]; zc = H - c; b = g.box(-1.0, 1.0, -1.0, 1.0, 0.0, 1.0); x, y, z = g.pos(); k = p["盖顶收分"]; lid = g.setpos(b, g.xyz(x * mix(z.gt(.5), L - W * (1.0 - k), L), y * mix(z.gt(.5), W * k, W), zc + c * .35 + z * c * .65))
    return reg(g.done(g.mat(g.join(g.box(-L, L, -W, W, 0.0, H * .14), g.box(-L + .08, L - .08, -W + .08, W - .08, H * .14, zc), g.box(-L, L, -W, W, zc, zc + c * .35), lid), p["材质"])))

def person(mat):
    """占位假人。守卫戴方尖帽，剪影照已通过的人设"""
    g = Group("参数_人形", [("身高", "f", 1.7, .5, 2.6), ("守卫", "b", False), ("持矛", "b", False), ("材质", "m", mat)], "占位假人")
    p = g.p; k = p["身高"] / 1.8; a = stack(g, [(.26, 0.0), (.22, .5), (.15, 1.0), (.20, 1.32), (.07, 1.47), (.06, 1.56)], 16); n = g.N("GeometryNodeMeshUVSphere"); n.inputs["Segments"].default_value = 16; n.inputs["Rings"].default_value = 10; n.inputs["Radius"].default_value = .125; head = g.move(n.outputs["Mesh"], (0, 0, 1.65), None, (1, 1, 1.2))
    b = stack(g, [(.28, 0.0), (.24, .5), (.18, 1.02), (.23, 1.36), (.12, 1.5)], 16) + [g.move(g.join(g.cyl(.46, .07, 1.46, 4), g.cyl(.46, .45, 1.53, 4, .01)), None, (0, 0, math.pi / 4))]; sp = g.join(g.move(g.cyl(.02, 2.2, 0.0, 8), (.36, .1, 0)), g.move(g.cyl(.05, .3, 2.2, 6, .005), (.36, .1, 0)))
    return reg(g.done(g.mat(g.move(g.join(g.switch(1.0 - p["守卫"], g.join(*a, head)), g.switch(p["守卫"], g.join(*b)), g.switch(p["持矛"], sp)), None, None, g.xyz(k, k, k)), p["材质"])))

def hoop(mat):
    g = Group("参数_吊灯", [("环半径", "f", .95, .2, 4), ("吊杆长", "f", 4, .1, 30), ("蜡烛数", "i", 10, 3, 48), ("材质", "m", mat)], "环形吊灯。原点在灯环高度")
    p = g.p; R = p["环半径"]; n = p["蜡烛数"]; ring = g.move(ringbar(g, R, .07, .2, 40), None, (math.pi / 2, 0, 0)); ln = g.line(n, (0, 0, 0), (1, 0, 0)); a = g.index() * math.tau / n; cd = g.real(g.inst(g.setpos(ln, g.xyz(a.cos() * R, a.sin() * R, .08)), g.cyl(.035, .2, 0.0, 6))); d = R * 1.2
    arms = []
    for i in range(4):
        c = g.box(-.018, .018, 0.0, 1.0, -.018, .018); x, y, z = g.pos(); arms.append(g.move(g.setpos(c, g.xyz(x, y * R * .98, z + .06 + (1.0 - y) * d)), None, (0, 0, math.pi / 2 * i)))
    return reg(g.done(g.mat(g.join(ring, cd, *arms, g.cyl(.022, p["吊杆长"], d, 6), g.cyl(.07, .12, d - .03, 8)), p["材质"])))

def wheel(mat):
    g = Group("参数_转轮", [("半径", "f", .55, .1, 4), ("辐条数", "i", 6, 2, 24), ("粗", "f", .08, .02, .5), ("把手", "b", True), ("材质", "m", mat)], "闸轮、车轮。轮面在 XZ 平面")
    p = g.p; R, n, w = p["半径"], p["辐条数"], p["粗"]; i = g.index(); sp = g.real(g.inst(g.line(n, (0, 0, 0), (0, 0, 0)), g.join(g.box(0.0, R, w * -.4, w * .4, w * -.4, w * .4), g.switch(p["把手"], g.box(R, R * 1.25, w * -.35, w * .35, w * -.35, w * .35))), rot=g.xyz(0.0, i * math.tau / n, 0.0))); hub = g.move(g.cyl(w * 1.5, w * 2.6, w * -1.3, 12), None, (math.pi / 2, 0, 0)); return reg(g.done(g.mat(g.join(ringbar(g, R, w, w, 32), sp, hub), p["材质"])))

def build_two():
    s = "白模_饰"; pier(s); respond(s); corbel(s); archtrim(s); vault(s); tracery(s); rose(s); dome(s); truss("白模_木"); frustum("白模_墙"); cone("白模_墙"); leaf("白模_木"); grille("白模_铁"); table("白模_木"); pew("白模_木"); shelf("白模_木"); bed("白模_木"); tomb("白模_墙"); person("白模_人物"); hoop("白模_铁"); wheel("白模_铁")

# ================================================================ 第三批：外观和残破
def buttress(mat):
    g = Group("参数_扶壁", [("高", "f", 12, .5, 60), ("宽", "f", 1.1, .1, 8), ("底出挑", "f", 1.9, .1, 8), ("顶出挑", "f", 1.2, .05, 8), ("级数", "i", 3, 1, 6), ("斜肩高", "f", .7, .05, 4), ("材质", "m", mat)], "一级一级收进的扶壁。原点在墙面的墙脚，朝 +X 伸出")
    p = g.p; n, H = p["级数"], p["高"]; s = p["斜肩高"].min(H / n * .8); k = g.index(); j = ((k - 1.0) * .5).floor(); up = (k - 1.0).mod(2.0).gt(.5); first, last = k.lt(.5), k.gt(n * 2.0 + .5)
    pr = p["底出挑"] + (p["顶出挑"] - p["底出挑"]) * j / (n - 1.0).max(1.0); x = (1.0 - first) * (1.0 - last) * pr; z = (1.0 - first) * mix(last, H, j * H / n + up * (H / n - s))
    ln = g.setpos(g.line(n * 2.0 + 2.0, (0, 0, 0), (1, 0, 0)), g.xyz(x, z, 0.0)); cv = g.N("GeometryNodeMeshToCurve"); g.put(cv, "Mesh", ln); cy = g.N("GeometryNodeSetSplineCyclic"); g.put(cy, 0, cv.outputs[0]); cy.inputs["Cyclic"].default_value = True
    fl = g.N("GeometryNodeFillCurve"); g.put(fl, 0, cy.outputs[0]); fl.inputs["Mode"].default_value = "N-gons"; x, y, z = g.pos(); return reg(g.done(g.mat(g.thick(g.setpos(fl.outputs[0], g.xyz(x, 0.0, y)), p["宽"]), p["材质"])))

def flyer(mat):
    g = Group("参数_飞券", [("跨", "f", 7.7, .5, 30), ("升高", "f", 4.4, .2, 20, "券底从起点到落点升多少"), ("起厚", "f", 2, .2, 8), ("末厚", "f", 2.2, .2, 8), ("宽", "f", .56, .1, 4), ("起点角", "f", 30, 0, 80, "越小，券底越弯"), ("材质", "m", mat)], "飞扶壁的斜券。从 x=0 起，越过侧廊，顶到 x=跨 的高墙上")
    p = g.p; m = g.grid(21, 2); x, y, z = g.pos(); q = x + .5; a0 = p["起点角"] * (math.pi / 180); a = a0 + (math.pi / 2 - a0) * q; s = 1.0 - a.cos() / a0.cos(); zb = p["升高"] * (a.sin() - a0.sin()) / (1.0 - a0.sin()); zt = p["起厚"] + (p["升高"] + p["末厚"] - p["起厚"]) * s
    return reg(g.done(g.mat(g.thick(g.setpos(m, g.xyz(s * p["跨"], 0.0, mix(y.gt(0.0), zt, zb))), p["宽"]), p["材质"])))

def spire(mat):
    g = Group("参数_尖塔", [("边数", "i", 8, 3, 24), ("半径", "f", 1.2, .1, 12, "量到棱角"), ("身高", "f", 4, .02, 60), ("檐高", "f", .3, .02, 3), ("檐出", "f", .16, 0, 2), ("尖高", "f", 6, .1, 50), ("棱肋粗", "f", 0, 0, 1, "0 = 不要棱肋"), ("顶饰", "b", True), ("尖材质", "m", mat), ("材质", "m", mat)], "塔身、檐口、尖顶、顶饰。大尖塔、角塔、小尖塔都用它")
    p = g.p; n, R, H, e, t = p["边数"], p["半径"], p["身高"], p["檐高"], p["尖高"]; zb = H + e; Rc = R + p["檐出"] * .5; f = (R * .16).min(.34); top = zb + t
    c = g.N("GeometryNodeMeshCube"); c.inputs["Size"].default_value = (1, 1, 1); x, y, z = g.pos(); s = x + .5; w = p["棱肋粗"]; rib = g.flip(g.setpos(c.outputs["Mesh"], g.xyz(Rc * (1.0 - s) + z * w, y * w * (1.0 - s * .5), zb + t * s))); i = g.index(); ribs = g.real(g.inst(g.line(n, (0, 0, 0), (0, 0, 0)), rib, rot=g.xyz(0.0, 0.0, i * math.tau / n)))
    fin = g.join(g.cyl(f * .5, f * 1.6, top - f * 1.6, 8), g.cyl(f * .5, f, top, 8, f * 1.5), g.cyl(f * 1.5, f * 1.5, top + f, 8, .01)); body = g.join(g.cyl(R, H, 0.0, n), g.cyl(R + p["檐出"], e, H, n), g.switch(w.gt(.005), ribs), g.switch(p["顶饰"], fin))
    return reg(g.done(g.move(g.join(g.mat(body, p["材质"]), g.mat(g.cyl(Rc, t, zb, n, .03), p["尖材质"])), None, g.xyz(0.0, 0.0, math.pi / n))))

def coping(mat):
    g = Group("参数_压顶", [("长", "f", 4, .1, 80), ("宽", "f", .95, .05, 8), ("厚", "f", .14, .02, 3), ("尖高", "f", .24, 0, 4, "中间比两边高多少"), ("升高", "f", 0, -40, 40, "沿 +X 走到头升多少；山墙和台阶的斜压顶用"), ("材质", "m", mat)], "墙顶、山墙、护墙上的压顶石。原点在起点中线")
    p = g.p; n = g.N("GeometryNodeMeshCube"); n.inputs["Size"].default_value = (1, 1, 1); n.inputs["Vertices Y"].default_value = 3; x, y, z = g.pos(); s = x + .5; return reg(g.done(g.mat(g.setpos(n.outputs["Mesh"], g.xyz(s * p["长"], y * p["宽"], z.gt(0.0) * (p["厚"] + (1.0 - y.abs() * 2.0) * p["尖高"]) + s * p["升高"])), p["材质"])))

def bell(mat):
    g = Group("参数_钟", [("口径", "f", 1.5, .2, 5), ("高", "f", 1.4, .2, 5), ("材质", "m", mat)], "铜钟。原点在钟口中心")
    p = g.p; r, h = p["口径"] * .5, p["高"]; pf = [(1.0, 0.0), (.97, .07), (.76, .24), (.66, .5), (.56, .82), (.3, .93)]; return reg(g.done(g.mat(g.join(*[g.cyl(r * a[0], h * (b[1] - a[1]), h * a[1], 24, r * b[0]) for a, b in zip(pf, pf[1:])], g.cyl(r * .16, h * .16, h * .92, 8)), p["材质"])))

def noise3(g, vec, scale, seed):
    """三维噪声，0 到 1"""
    n = g.N("ShaderNodeTexNoise"); n.noise_dimensions = '4D'; g.put(n, "Vector", vec); g.put(n, "W", seed); g.put(n, "Scale", scale); n.inputs["Detail"].default_value = 2.0; return V(g.ng, n.outputs[0])

def rubble(mat):
    g = Group("参数_碎石", [("长", "f", 1, .05, 10), ("宽", "f", .8, .05, 10), ("高", "f", .6, .05, 10), ("点数", "i", 16, 6, 80), ("方正", "f", .6, 0, 1, "0 = 圆钝，1 = 像切下来的石块"), ("种子", "i", 0, 0, 9999), ("材质", "m", mat)], "一块碎石。换种子就换形状")
    p = g.p; r = g.N("FunctionNodeRandomValue", data_type='FLOAT_VECTOR'); r.inputs["Min"].default_value = (-1, -1, -1); r.inputs["Max"].default_value = (1, 1, 1); g.put(r, "Seed", p["种子"]); q = g.N("ShaderNodeSeparateXYZ"); g.ng.links.new(r.outputs["Value"], q.inputs[0]); a, b, c = [V(g.ng, q.outputs[i]) for i in range(3)]
    m = a.abs().max(b.abs()).max(c.abs()).max(.05); l = (a * a + b * b + c * c).sqrt().max(.05); k = mix(p["方正"], 1.0 / m, 1.0 / l) * .5; h = g.N("GeometryNodeConvexHull"); g.put(h, 0, g.setpos(g.line(p["点数"], (0, 0, 0), (1, 0, 0)), g.xyz(a * k * p["长"], b * k * p["宽"], (c * k + .5) * p["高"]))); return reg(g.done(g.mat(h.outputs[0], p["材质"])))

def broken(mat):
    """断柱：沿 +X 的一段束柱，断口坑坑洼洼"""
    g = Group("参数_断柱", [("长", "f", 4, .2, 20), ("柱身半径", "f", .52, .05, 3), ("附柱数", "i", 8, 0, 16), ("附柱半径", "f", .17, .01, 1), ("断口深", "f", .7, 0, 4), ("起点平", "b", False, None, None), ("种子", "f", 0, -999, 999), ("材质", "m", mat)], "断掉的一段束柱。起点平 = 只有末端是断口，竖起来就是残桩")
    p = g.p; R, rs = p["柱身半径"], p["附柱半径"]; has = p["附柱数"].gt(.5); n = p["附柱数"].max(1.0); m = g.grid(97, 16); x, y, z = g.pos(); a = x * math.tau; j = ((y + .5) * 15.0 + .5).floor(); far = j.gt(7.5); t = mix(far, 15.0 - j, j) / 7.0
    da = math.tau / n; dl = (a + da * .5).mod(da) - da * .5; d = R + rs * .35; sh = d * dl.cos() + ((rs * rs - d * d * dl.sin() * dl.sin()).max(0.0)).sqrt(); hit = has * (d * dl.sin()).abs().lt(rs) * dl.cos().gt(0.0); r = R.max(hit * sh) * t; yy, zz = r * a.cos(), r * a.sin()
    nz = noise3(g, g.xyz(yy, zz, far * 9.0), 1.1 / R, p["种子"]); vo = g.N("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = '4D'; g.put(vo, "Vector", g.xyz(yy, zz, far * 9.0)); g.put(vo, "W", p["种子"]); g.put(vo, "Scale", 1.7 / R); sp = g.N("FunctionNodeSeparateColor"); g.ng.links.new(vo.outputs["Color"], sp.inputs[0]); bite = ((nz - .5) * 1.5 + (V(g.ng, sp.outputs[0]) - .5) * .9 + (yy / R) * .4).max(-1.0).min(1.0) * p["断口深"] * .5; xx = mix(far, p["长"] + bite, (1.0 - p["起点平"]) * bite); return reg(g.done(g.mat(g.weld(g.setpos(m, g.xyz(xx, yy, zz))), p["材质"])))

def smashed():
    """砸洞：叠在任何构件后面的第二个修改器，用一个毛糙的球去挖"""
    g = Group("参数_砸洞", [("原件", "g", None), ("X", "f", 0, -200, 200), ("Y", "f", 0, -200, 200), ("Z", "f", 0, -200, 200), ("半径", "f", 2, .05, 40), ("毛糙", "f", .35, 0, 1), ("碎块大小", "f", 1, .1, 10), ("压扁", "f", 1, .1, 4, "上下方向的比例"), ("种子", "f", 0, -999, 999), ("断面材质", "m", "白模_饰")], "在构件上砸一个洞。X、Y、Z 是洞心，按构件自己的坐标")
    p = g.p; s = g.N("GeometryNodeMeshIcoSphere"); s.inputs["Radius"].default_value = 1.0; s.inputs["Subdivisions"].default_value = 4; x, y, z = g.pos(); at = g.xyz(x * p["半径"], y * p["半径"], z * p["半径"]); vo = g.N("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = '4D'; g.put(vo, "Vector", at); g.put(vo, "W", p["种子"]); g.put(vo, "Scale", 2.1 / p["碎块大小"]); sp = g.N("FunctionNodeSeparateColor"); g.ng.links.new(vo.outputs["Color"], sp.inputs[0]); r = p["半径"] * (1.0 + (V(g.ng, sp.outputs[0]) - .5) * p["毛糙"] * 1.25 + (noise3(g, g.xyz(x * p["半径"], y * p["半径"], z * p["半径"]), 1.0 / p["碎块大小"], p["种子"]) - .5) * 1.5 * p["毛糙"]); ball = g.setpos(s.outputs["Mesh"], g.xyz(p["X"] + x * r, p["Y"] + y * r, p["Z"] + z * r * p["压扁"]))
    fl = g.N("GeometryNodeSetShadeSmooth"); g.ng.links.new(g.mat(ball, p["断面材质"]), fl.inputs["Mesh"]); fl.inputs["Shade Smooth"].default_value = False; d = g.N("GeometryNodeMeshBoolean", operation='DIFFERENCE', solver='EXACT'); g.put(d, "Mesh 1", p["原件"]); g.ng.links.new(fl.outputs["Mesh"], d.inputs["Mesh 2"]); d.inputs["Self Intersection"].default_value = True; return reg(g.done(d.outputs["Mesh"]))

def smash(ob, M, at, radius, rough=.35, size=1.0, flat=1.0, seed=0.0):
    """给已经摆好的构件加一个破洞。at 是世界坐标"""
    q = M.inverted() @ Vector(at); g = LIB["参数_砸洞"]; md = ob.modifiers.new("砸洞", 'NODES'); md.node_group = g.ng; kw = dict(X=q.x, Y=q.y, Z=q.z, 半径=radius, 毛糙=rough, 碎块大小=size, 压扁=flat, 种子=seed)
    for k, v in kw.items(): getattr(md.properties.inputs, g.ids[k]).value = v
    ob["键"] += "砸" + repr([round(v, 3) for v in kw.values()]); ob.update_tag(); return ob

def build_three():
    buttress("白模_墙"); flyer("白模_墙"); spire("白模_墙"); coping("白模_饰"); bell("白模_铁"); rubble("白模_墙"); broken("白模_墙"); smashed()

def ref():
    """引用源头：形状完全跟着源头走。改源头的滑杆，所有引用它的地方一起变"""
    g = Group("参数_引用源头", [("源头", "o", None)], "跟随源头构件。想单独改这一处，就把这个修改器应用掉再改网格")
    n = g.N("GeometryNodeObjectInfo", transform_space='ORIGINAL'); g.put(n, "Object", g.p["源头"]); return reg(g.done(n.outputs["Geometry"]))

def build_all():
    for n, c in (("白模_墙", (.62, .60, .57)), ("白模_地面", (.47, .46, .45)), ("白模_楼梯", (.56, .535, .50)), ("白模_顶", (.55, .555, .57)), ("白模_木", (.42, .35, .28)), ("白模_铁", (.20, .21, .23)), ("白模_地形", (.445, .465, .40)), ("白模_水", (.37, .45, .49)), ("白模_机关", (.85, .45, .12)), ("白模_饰", (.68, .66, .62)), ("白模_玻璃", (.62, .72, .78)), ("白模_布", (.74, .72, .68)), ("白模_地毯", (.30, .07, .06)), ("白模_守卫", (.70, .12, .10)), ("白模_人物", (.12, .50, .52)), ("白模_神子", (.92, .91, .88)), ("白模_掩体", (.16, .34, .66)), ("白模_路线", (.95, .20, .12)), ("白模_岩", (.45, .445, .42)), ("白模_路", (.50, .46, .385)), ("白模_远山", (.36, .40, .42)), ("白模_城", (.30, .33, .38))):
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .9; m.diffuse_color = (*c, 1)
    wall("白模_墙"); slab("白模_地面"); stair("白模_楼梯"); spiral("白模_楼梯"); ringwall("白模_墙"); rail("白模_铁"); barrel("白模_墙"); holeslab("白模_地面"); ramp("白模_墙"); gable("白模_顶"); build_two(); build_three(); ref(); return LIB

def share(objs, coll, home):
    """把滑杆值完全相同的构件归到一个源头，其余改成引用"""
    by = {}
    for o in objs: by.setdefault(o["键"], []).append(o)
    n = 0
    for k, q in by.items():
        if len(q) < 2: continue
        s = q[0].copy(); s.data = bpy.data.meshes.new("源头"); s.name = "源头_" + q[0].name.rsplit("_", 1)[0] + f"_{n+1:02d}"; coll.objects.link(s); s.matrix_world = home(n, s); n += 1
        for o in q:
            o.modifiers.clear(); md = o.modifiers.new("引用源头", 'NODES'); md.node_group = LIB["参数_引用源头"].ng; getattr(md.properties.inputs, LIB["参数_引用源头"].ids["源头"]).value = s; o["源头"] = s.name; o.update_tag()
    return n, sum(len(q) for q in by.values() if len(q) > 1)

REG = []                                                                     # 摆过的构件：(物体, 构件名, 位置, 滑杆值)，残破层靠它找原件
def place(name, group, M, coll, mat=None, **kw):
    """按一组滑杆值摆一个构件"""
    g = LIB[group]; ob = bpy.data.objects.new(name, bpy.data.meshes.new(name)); coll.objects.link(ob); ob.matrix_world = M; md = ob.modifiers.new("参数", 'NODES'); md.node_group = g.ng
    for k, v in kw.items(): getattr(md.properties.inputs, g.ids[k]).value = bpy.data.materials[v] if isinstance(v, str) else v
    ob["键"] = group + repr(sorted((k, round(v, 4) if isinstance(v, float) else v) for k, v in kw.items())); ob.update_tag(); REG.append((ob, group, M.copy(), dict(kw))); return ob
