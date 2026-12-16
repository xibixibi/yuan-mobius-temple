# -*- coding: utf-8 -*-
"""自检：名字合不合规矩，有没有两种颜色的面贴在同一个平面上（走近会闪）。"""
import re, bpy, numpy as np
from mathutils import Vector

def names(cols):
    bad = [o.name for c in cols for o in c.objects if not re.fullmatch(r"[^_]+(_[^_]+)+?_\d{2,3}(_占位|_掩体|_可交互|_路线|_完好|_残破)*", o.name) or not o.name.startswith(c.name.split("_", 1)[1] + "_")]
    print("命名不合规矩的", len(bad), bad[:12]); return bad

def flicker(cols, skip=("地形_地面", "地形_远平原", "地形_溪水", "远景_")):
    """把朝着坐标轴的三角面按平面分组，同一平面、同一朝向、颜色不同又叠在一起的挑出来"""
    dg = bpy.context.evaluated_depsgraph_get(); P, K, O = [], [], []; nm = []; mats = {}
    for c in cols:
        for o in c.objects:
            if o.name.startswith(skip): continue
            ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); n = len(me.loop_triangles)
            if not n: ev.to_mesh_clear(); continue
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); M = np.array(o.matrix_world); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; ix = np.empty(n * 3, int); me.loop_triangles.foreach_get("vertices", ix); mi = np.empty(n, int); me.loop_triangles.foreach_get("material_index", mi)
            t = co[ix.reshape(-1, 3)]; nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ar = np.linalg.norm(nn, axis=1) / 2; ax = np.abs(nn).argmax(1); big = np.abs(nn[np.arange(n), ax]) / np.maximum(ar * 2, 1e-12); ok = (ar > .01) & (big > .99995)
            if ok.any():
                ms = np.array([mats.setdefault(m.name if m else "", len(mats)) for m in (ev.data.materials[:] or [None])]); P.append(t[ok]); s = (nn[np.arange(n), ax] > 0)[ok]; a = ax[ok]; K.append(np.stack([a, s, np.round(t[ok][np.arange(ok.sum()), 0, a] * 1000)], 1)); O.append(np.stack([np.full(ok.sum(), len(nm)), ms[np.minimum(mi[ok], len(ms) - 1)]], 1))
            nm.append(o.name); ev.to_mesh_clear()
    P, K, O = np.concatenate(P), np.concatenate(K), np.concatenate(O); od = np.lexsort(K.T[::-1]); P, K, O = P[od], K[od], O[od]; cut = np.flatnonzero(np.any(np.diff(K, axis=0) != 0, axis=1)) + 1; hit = {}; w = np.array([[.34, .33, .33], [.8, .1, .1], [.1, .8, .1], [.1, .1, .8], [.45, .45, .1], [.1, .45, .45], [.45, .1, .45]])
    for a, b in zip(np.r_[0, cut], np.r_[cut, len(P)]):
        if b - a < 2 or len(set(O[a:b, 1])) < 2: continue
        uv = np.delete(P[a:b], int(K[a, 0]), 2); pts = np.einsum("kj,ijd->ikd", w, uv); lo, hi = uv.min(1), uv.max(1)
        for i in range(b - a):
            oi, mi_ = O[a + i]; cand = np.flatnonzero((O[a:b, 1] != mi_) & (O[a:b, 0] != oi) & np.all(lo < hi[i] - .01, 1) & np.all(hi > lo[i] + .01, 1))
            for j in cand:
                A, B_, C_ = uv[j]; d = (B_[0] - A[0]) * (C_[1] - A[1]) - (C_[0] - A[0]) * (B_[1] - A[1])
                if abs(d) < 1e-9: continue
                q = pts[i] - A; u = (q[:, 0] * (C_[1] - A[1]) - q[:, 1] * (C_[0] - A[0])) / d; v = (q[:, 1] * (B_[0] - A[0]) - q[:, 0] * (B_[1] - A[1])) / d; ins = (u > .01) & (v > .01) & (u + v < .99)
                if ins.any():
                    n1, n2 = sorted((nm[oi], nm[O[a + j, 0]]))
                    if {"_完好", "_残破"} <= {n1[-3:], n2[-3:]}: continue
                    c3 = np.insert(pts[i][np.flatnonzero(ins)[0]], int(K[a, 0]), K[a, 2] / 1000); hit.setdefault((n1, n2), (tuple(float(q) for q in np.round(c3, 3)), "xyz"[int(K[a, 0])] + "+-"[int(K[a, 1] == 0)]))
    sc = bpy.context.scene
    def shown(c, d):
        """那一点外面是空的才算露在外面；沿法线走出去先碰到背面，说明埋在别的构件里"""
        n = Vector([(1 if d[1] == "+" else -1) * (q == d[0]) for q in "xyz"]); s = 0
        for k in (Vector((.31, .17, .05)), Vector((-.23, .11, .29)), Vector((.07, -.33, .13))):
            v = (n + k).normalized(); a_ = Vector([float(q) for q in c]) + n * .004; r = sc.ray_cast(dg, a_, v); s += r[0] and (r[2].dot(v) > 0 or (r[1] - a_).length < .1)
        return s < 2 and not (d == "z-" and s)
    hit = {k: v for k, v in hit.items() if shown(*v)}
    print("两种颜色叠在同一平面上、又露在外面的", len(hit))
    for k, v in sorted(hit.items()): print("   ", k[0], "|", k[1], "|", v[0], v[1])
    return hit
