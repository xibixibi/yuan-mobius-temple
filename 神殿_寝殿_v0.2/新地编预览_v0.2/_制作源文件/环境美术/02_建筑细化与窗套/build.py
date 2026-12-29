"""V0.2 · 02  室内石作、木作、嵌饰。入口 build()。不读写原场景。

尺寸均为米。型板坐标 (u, d, z) 中 d 朝观察者，转换到 Blender 时 d = -Y。
寝殿以原内半径为基准展开实砌圆墙和木工。圣堂保留原窗及柱廊。
"""
from math import sin, cos, atan2, acos, sqrt, hypot, pi, tau, radians
import re

import bpy
from mathutils import Matrix
import numpy as np

# Only set viewport swatches when creating new materials.
SWATCH = {
    'Ivory': (.72, .617, .447), 'Ashlar': (.49, .402, .304),
    'Marble': (.66, .63, .54), 'Verdant': (.041, .093, .082),
    'Oak': (.158, .059, .024), 'Walnut': (.082, .026, .012),
    'Bronze': (.242, .119, .042), 'Gilt': (.56, .32, .082),
    'Iron': (.065, .056, .052), 'Patina': (.079, .20, .19),
    'Wine': (.245,.016,.026), 'Scarlet': (.406,.038,.034),
}


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*SWATCH[name], 1.)
    return m


def uv_project(me, xyz):
    """Metre-scale box projection in part space, independent of the final room shader."""
    def array(seq, attr, shape, dtype):
        a = np.empty(shape, dtype=dtype)
        seq.foreach_get(attr, a.ravel())
        return a

    n = len(me.polygons)
    normals = array(me.polygons, 'normal', (n, 3), np.float32)
    counts = array(me.polygons, 'loop_total', n, np.int32)
    vi = array(me.loops, 'vertex_index', len(me.loops), np.int32)
    axis = np.repeat(abs(normals).argmax(axis=1), counts)
    uv = np.column_stack((xyz[vi, np.where(axis == 0, 1, 0)],
                          xyz[vi, np.where(axis == 2, 1, 2)]))
    me.uv_layers.new(name='UVMap', do_init=False).data.foreach_set(
        'uv', np.ascontiguousarray(uv, dtype=np.float32).ravel())


class Piece:
    """One reusable joinery/stone assembly. Each loft is a closed shell."""
    def __init__(self):
        self.v, self.f, self.slots, self.ids = [], [], [], []
        self.first, self.shell = [], []

    def loft(self, rows, mat, loop=False, edges=None, paired=False):
        rows = list(rows)
        m, n, start = len(rows[0]), len(rows), len(self.v)
        assert m >= 3 and n >= 2 and all(len(r) == m for r in rows)
        self.first.append(start)
        fi = len(self.f)
        lut = []
        for j in range(m):
            key = (edges or {}).get(j, mat)
            if key not in self.slots:
                self.slots.append(key)
            lut.append(self.slots.index(key))
        for row in rows:
            self.v.extend((x, -d, z) for x, d, z in row)
        for i in range(n if loop else n - 1):
            a, b = start + i*m, start + ((i+1) % n)*m
            self.f.extend((a+j, a+(j+1) % m, b+(j+1) % m, b+j) for j in range(m))
            self.ids.extend(lut)
        if not loop:
            k = start + m*(n-1)
            if mat not in self.slots:
                self.slots.append(mat)
            if paired:
                # Corresponding front and lining vertices along a folded textile.
                assert not m%2
                for j in range(m//2-1):
                    rim = (j,j+1,m-2-j,m-1-j)
                    self.f.extend((tuple(start+a for a in rim[::-1]),tuple(k+a for a in rim)))
                    self.ids.extend([self.slots.index(mat)]*2)
            else:
                self.f += [tuple(range(start+m-1, start-1, -1)), tuple(range(k, k+m))]
                self.ids.extend([self.slots.index(mat)]*2)
        self.shell.extend([len(self.first)-1]*(len(self.f)-fi))

    def mesh(self, name, angle=36):
        # Orient *each* island by its own signed volume, even for mirrored sections.
        xyz = np.array(self.v, np.float64)
        count = np.fromiter(map(len, self.f), int)
        idx = np.fromiter((i for f in self.f for i in f), int)
        corner = np.cumsum(count)-count
        base = np.repeat(corner, count-2)
        mid = np.arange(len(base)) + np.repeat(2*np.arange(len(count))+1, count-2)
        shell = np.repeat(self.shell, count-2)
        ref = xyz[np.array(self.first)[shell]]
        a, b, c = (xyz[idx[k]]-ref for k in (base, mid, mid+1))
        vol = np.bincount(shell, np.einsum('ij,ij->i', a, np.cross(b, c))) / 6
        assert np.all(np.isfinite(xyz)) and np.all(abs(vol) > 1e-11), (name, min(abs(vol)))
        faces = [f[::-1] if rev else f for f, rev in zip(self.f, vol[self.shell] < 0)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], faces, shade_flat=False)
        assert not me.validate(verbose=True), name
        for key in self.slots:
            me.materials.append(material(key))
        me.polygons.foreach_set('material_index', np.array(self.ids, np.int32))
        me.update()
        me.set_sharp_from_angle(angle=radians(angle))
        uv_project(me, xyz)
        me.update()
        return me


def lin(a, b, n):
    return [a+(b-a)*k/n for k in range(n+1)]


def circle(n, phase=0):
    return [(cos(phase+tau*k/n), sin(phase+tau*k/n)) for k in range(n)]


def rounded(w, h, v):
    """Symmetric eased strip section (half width, half height, chamfer)."""
    return [(-w, -h+v), (-w+v, -h), (w-v, -h), (w, -h+v),
            (w, h-v), (w-v, h), (-w+v, h), (-w, h-v)]


def rod(p, path, section, mat, loop=False, edges=None, warp=None):
    """Mitered planar sweep. Positive profile offset lies to the left of travel."""
    rows = []
    for i, (x, d, z) in enumerate(path):
        u = path[i-1] if i or loop else None
        v = path[(i+1) % len(path)] if i+1 < len(path) or loop else None
        def normal(a, b):
            dx, dz = b[0]-a[0], b[2]-a[2]
            length = hypot(dx, dz)
            return -dz/length, dx/length
        n = normal(u, path[i]) if u else normal(path[i], v)
        s = normal(path[i], v) if v else n
        t = 1/(1+n[0]*s[0]+n[1]*s[1])
        dx, dz = (n[0]+s[0])*t, (n[1]+s[1])*t
        row = [(x+dx*r, d+y, z+dz*r) for r, y in section]
        rows.append([warp(*q) for q in row] if warp else row)
    p.loft(rows, mat, loop, edges)


def regular(p, x, d, z, profile, mat, n=12, edges=None, warp=None, phase=0):
    """Turned surface about a face normal. Section is (radius, projection)."""
    rows = [[(x+r*a, d+y, z+r*b) for r, y in profile] for a, b in circle(n, phase)]
    if warp:
        rows = [[warp(*q) for q in row] for row in rows]
    p.loft(rows, mat, True, edges)


def turning(p, x, d, profile, mat, n=12, phase=0):
    p.loft([[(x+c*r, d+s*r, z) for c, s in circle(n, phase)] for r, z in profile], mat)


def ashlar(p, x0, x1, section, mat, edges=None):
    p.loft([[(x, d, z) for d, z in section] for x in (x0, x1)], mat, edges=edges)


def arch(h, rise, spring, n=16):
    c = (rise*rise-h*h)/(2*h)
    left = [(c-(c+h)*cos(t), spring+(c+h)*sin(t)) for t in lin(0, atan2(rise, c), n)]
    return left + [(-x, z) for x, z in left[-2::-1]]


def hood(p, h, spring, rise, sill, section, mat, n, edges=None, warp=None):
    path = [(-h, sill)] + arch(h, rise, spring, n) + [(h, sill)]
    rod(p, [(x, 0, z) for x, z in path], section, mat, edges=edges, warp=warp)


def leaf(p, transform, w, h, mat, curl=.0, sway=.0, flutes=False):
    """Chisel-cut leaf. Six-sided spine with lobed silhouette and curved tip."""
    shape = [(0,.16),(.20,.46),(.38,.96),(.43,.61),(.64,1),(.69,.55),
             (.83,.66),(.94,.41),(1,.038)] if flutes else [(0,.14),(.35,.86),(.64,1),(.85,.61),(1,.04)]
    rows = []
    for t, f in shape:
        k = .5*w*f
        q = (.11+.12*sin(t*pi))*w*sqrt(f)
        u = sway*t**1.45
        d = curl*t**2.3
        rows.append([transform(u+a*k, d+b*q, t*h) for a, b in
                     [(-1, .15),(-.42,.53),(0,1.1),(.42,.53),(1,.15),(0,-.6)]])
    p.loft(rows, mat)


def flower(p, warp, radius, mat, seed, lobes=4, phase=pi/4):
    """Cast boss with a bevelled annulus, four creased lobes and a turned eye."""
    r = radius
    regular(p,0,0,0,[(k*r,d*r) for k,d in [(.14,-.145),(1,-.09),(.93,.126),(.14,.043)]],
            mat,n=12,warp=warp)
    for cs,sn in circle(lobes,phase):
        p.loft([[warp(r*(cs*v-sn*x*w),d*r,r*(sn*v+cs*x*w)) for x,d in
                 ((-1,.084),(0,.24),(1,.084),(0,.018))]
                for w,v in ((.09,.13),(.269,.51),(.022,.85))],mat)
    p.loft([[warp(x*k*r,d*r,z*k*r) for x,z in circle(6)]
            for k,d in ((.21,-.10),(.216,.218),(.1,.319))],seed)


# ---------- R01   Round chamber ----------
R = 7.5
HALF = R*pi/8


def wedges(p, h, rise, spring, inner, outer, back, front, count, cuts,
           mat, warp=None, end=1., gap=.005, chamfer=.01):
    """Coursed arch stones, bed joints run along actual radii of the two centres."""
    c = (rise*rise-h*h)/(2*h)
    r0 = c+h
    step = atan2(rise,c)*end/count
    trim = gap*.5/r0
    for sign in (-1,1):
        for i in range(count):
            f = front + (.004 if i%3 == 0 else 0)
            j = chamfer
            profile = [(inner, back), (outer, back), (outer, f-j),
                       (outer-j, f), (inner+j, f), (inner, f-j)]
            rows = []
            for t in lin(i*step+trim,(i+1)*step-trim,cuts):
                row = [(sign*((r0+v)*cos(t)-c), d, spring+(r0+v)*sin(t))
                       for v,d in profile]
                rows.append([warp(*q) for q in row] if warp else row)
            p.loft(rows,mat)


def wrap(u, d, z):
    """Cylindrical joinery. Origin at the chamber axis, u measured along the wall."""
    return (R-d)*sin(u/R), -(R-d)*cos(u/R), z


def rail(p, left, right, section, mat, edges=None):
    n = max(1,round((right-left)/.207))
    p.loft([[wrap(u,d,z) for d,z in section] for u in lin(left,right,n)],mat,edges=edges)


def panel_field(p, u, half, style):
    carved = style in ('fold','lancet')
    # Mitred bolection, profiled across the grain. Horizontal mouldings bend
    # with the rails; the two mitres through the corners remain radial cuts.
    mould = [(0,.049),(0,.077),(.008,.086),(.024,.086),(.033,.079),(.034,.067),
             (.046,.063),(.051,.059),(.051,.045)]
    rows = []
    for side in (-1,1):
        for t in lin(-1,1,8 if style=='spandrel' else 4):
            rows.append([wrap(u+side*t*(half-r),d,1.032+side*(.366-r)) for r,d in mould])
    p.loft(rows,'Oak',True,{3:'Bronze'})
    # Shallow linenfold panels: alternating rolls, pinches and undercuts.
    w = half-.049
    n = 5 if style=='fold' else 3
    profile = [(-1,.044),(-1,.054)]
    for k in range(n):
        for t,d in [(.08,.054),(.39,.070),(.56,.069),(.86,.054)]:
            profile.append((-1+2*(k+t)/n,d))
    profile += [(1,.054),(1,.044)]
    if not carved:
        profile = [(-1,.043),(-1,.054),(-.91,.066),(-.46,.066),(0,.066),
                   (.46,.066),(.91,.066),(1,.054),(1,.043)]
    # Keep the wide panels curved behind the relief.
    profile.extend((t,.043) for t in lin(1,-1,5 if style=='spandrel' else 2)[1:-1])
    rows = []
    for z,amount in [(-.319,0),(-.285,.08),(-.24,1),(.231,1),(.28,.12),(.319,0)]:
        rows.append([wrap(u+w*t, d if d<.05 else .054+amount*(d-.054),z+1.032)
                     for t,d in profile])
    p.loft(rows,'Walnut' if carved else 'Oak')
    if style=='fold':
        # Linenfolds pinched and tacked at the crests, with an ogee cut at
        # each end of the board. No stamped flowers on the narrower bays.
        for sign in (-1,1):
            line = [(u+w*k/10,.071,1.032+sign*(.272-.023*cos(k*pi/2)))
                    for k in range(-10,11)]
            rod(p,line,[(-.011,-.019),(.011,-.019),(.009,.005),(-.009,.005)],
                'Oak',warp=wrap)
    elif style=='spandrel':
        # Wide panel between the stiles. Two low relief branches grow from
        # the same socket and are cut down to the recessed oak face.
        for side in (-1,1):
            branch = [(u+side*w*t,.074,.848+.30*t+.047*sin(pi*2*t)) for t in lin(0,.91,12)]
            rod(p,branch,[(-.013,-.008),(.013,-.008),(.011,.007),(0,.013),(-.011,.007)],
                'Walnut',warp=wrap)
            for t,sgn in ((.14,1),(.29,-1),(.47,1),(.60,-1),(.73,1)):
                cx = u+side*w*t
                cz = .848+.30*t+.047*sin(pi*2*t)
                leaf(p,lambda x,d,z:wrap(cx+side*x,.069+d,cz+sgn*z),
                     .075,.137 if sgn<0 else .174,'Walnut',.007,.118,flutes=t==.47)
        rod(p,[(u,.073,.843),(u,.073,1.143)],rounded(.013,.011,.004),'Walnut',warp=wrap)
        mount = lambda x,d,z: wrap(u+x,.076+d,1.165+z)
        regular(p,0,0,0,[(.092,-.014),(.114,-.014),(.114,.003),(.111,.009),
                         (.105,.012),(.096,.006)],'Walnut',20,{3:'Bronze'},mount)
        flower(p,mount,.101,'Bronze','Oak')
    elif carved:
        # Blind cusped head and pendant. The inner cusp is cut as a matching pair.
        h = min(w-.019,.324)
        pts = [(-h,.713)] + arch(h,h*1.06,1.320-h*1.06,9)+[(h,.713)]
        rod(p,[(u+x,.071,z) for x,z in pts],[(-.014,-.019),(.014,-.019),(.014,.003),
            (.009,.011),(-.002,.014),(-.014,.007)],'Oak',warp=wrap)
        for side in (-1,1):
            path = [(u+side*h*(.56+.44*cos(a)),.072,1.311-h*(1.06-.32*sin(a)))
                    for a in lin(0,pi,10)]
            path.extend([(u+side*h*.079,.072,1.264-h*1.06),(u,.072,1.212-h*1.06)])
            rod(p,path,[(-.009,-.019),(.009,-.019),(.009,.006),(0,.011),(-.009,.006)],'Oak',warp=wrap)
        flower(p,lambda x,d,z:wrap(u+x,.075+d,1.205+z),.055,'Bronze','Oak')
    else:
        # Low shield-shaped field on the quieter panels, in a walnut bead.
        shape = [(0,.278),(.63,.186),(.63,-.134),(.42,-.203),(0,-.27),
                 (-.42,-.203),(-.63,-.134),(-.63,.186)]
        rod(p,[(u+x*w,.068,1.032+z) for x,z in shape],
            [(-.009,-.005),(.009,-.005),(.009,.002),(0,.008),(-.009,.002)],
            'Walnut',loop=True,warp=wrap)
        for s in (-1,1):
            leaf(p,lambda x,d,z:wrap(u+x,.067+d,1.027+s*z),.065,.202,'Walnut',.002)
            for flip in (-1,1):
                leaf(p,lambda x,d,z:wrap(u+flip*x,.066+d,1.027+s*z),
                     .054,.118,'Walnut',-.001,sway=.086)


def joinery(name, spans):
    p = Piece()
    for left,right,n in spans:
        # Recessed backing and drips. No geometry below the 03 plinth datum.
        rail(p,left,right,[(-.02,.476),(.051,.476),(.051,1.566),(-.02,1.566)],'Walnut')
        # Individually bedded lower course with 4 mm recessed bed joints.
        nb = max(1,round((right-left)/1.04))
        cuts = lin(left,right,nb)
        for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
            lip = .098+(.003 if i%2 else 0)
            rail(p,a+.002,b-.002,[(.027,.476),(.091,.476),(lip,.485),(lip,.514),
                    (.085,.528),(.072,.533),(.084,.554),(.084,.571),(.027,.571)],
                 'Ashlar',{3:'Verdant'})
        rail(p,left,right,[(.027,.572),(.093,.572),(.101,.581),(.101,.61),(.084,.617),
                           (.079,.634),(.079,.653),(.068,.661),(.068,.675),(.027,.675)],'Oak')
        rail(p,left,right,[(.027,1.39),(.067,1.39),(.079,1.401),(.079,1.419),(.094,1.424),
                           (.097,1.434),(.089,1.443),(.081,1.443),(.081,1.49),(.091,1.49),
                           (.115,1.525),(.123,1.53),(.123,1.548),(.027,1.548)],
             'Walnut',{4:'Bronze',5:'Bronze',7:'Oak'})
        rail(p,left,right,[(-.012,1.548),(.132,1.548),(.144,1.557),(.144,1.584),(.137,1.594),
                           (.124,1.597),(.123,1.614),(.111,1.62),(-.012,1.62)],
             'Ashlar',{2:'Verdant',3:'Verdant',4:'Verdant'})
        # Original stile spacing flanks the wide panels.
        a,b = left+.045,right-.045
        if name.endswith('North'):
            marks = [a,-1.745,-.866,.866,1.745,b]
            pattern = ['lancet','shield','spandrel','shield','lancet']
        elif name.endswith('East'):
            marks = [a,-1.81,-.866,.866,b]
            pattern = ['lancet','shield','spandrel','fold']
        elif name.endswith('West'):
            marks = [a,-.866,.866,1.583,b]
            pattern = ['fold','spandrel','shield','lancet']
        elif name.endswith('South'):
            marks = lin(a,b,2)
            pattern = ['shield','fold'] if a<0 else ['fold','shield']
        else:
            marks = lin(a,b,n)
            pattern = ['shield','fold','lancet','fold','shield']
        for k,u in enumerate(marks):
            p.loft([[wrap(u+s,d,z) for s,d in [(-.045,.027),(-.045,.076),(-.034,.087),
                    (-.024,.087),(-.019,.08),(.019,.08),(.024,.087),(.034,.087),(.045,.076),(.045,.027)]]
                    for z in (.652,1.4)],'Walnut')
            for z in (.704,1.351):
                p.loft([[wrap(u+x*r,y,z+b*r) for x,b in circle(6,pi/6)]
                        for r,y in ((.012,.078),(.012,.086),(.008,.091))],'Bronze')
            if k < len(pattern):
                pitch = marks[k+1]-u
                panel_field(p,u+.5*pitch,.5*pitch-.048,pattern[k])
    return p.mesh(name)


# The original round_wall samples its south opening in 20 chords measured
# on the developed inner radius. Retain even the 1e-6 radian rounding.
JAMB, SPRING, RISE = 1.10, 2.30, 1.60
BEDS = (1.594, 1.878, SPRING, 2.900, 3.470, 4.210, 4.875, 5.424, 5.806)
BAYS = ('East', 'NE', 'North', 'NW', 'West', 'SW', 'South', 'SE')


def door_nodes():
    c = (RISE**2-JAMB**2)/(2*JAMB)
    for j in range(21):
        t = round(1.5*pi+JAMB*(j/10-1)/R, 6)
        u = (t-1.5*pi)*R
        rise = 0 if j in (0,20) else sqrt((JAMB+c)**2-(abs(u)+c)**2)
        yield u, SPRING+rise


def wall_core():
    """One continuous, capped wall. The jambs share vertices with the soffit.
    Only the upper beds step back 14 mm, down to the bottom of the joints.
    The door, foot, dome seat and exposed stone faces stay on the 7.50 m datum.
    """
    p = Piece()
    p.slots, p.first = ['Ashlar'], [0]
    door = list(door_nodes())

    def section(u, profile):
        x,y = sin(u/R),-cos(u/R)
        base = len(p.v)
        p.v.extend((r*x,r*y,z) for r,z in profile)
        return list(range(base,len(p.v)))

    def bridge(a,b):
        assert len(a)==len(b)
        for j in range(len(a)):
            p.f.append((a[j-1],a[j],b[j],b[j-1]))

    outer = R+.50
    bed = R+.014
    rows = []
    for i,u in enumerate(lin(door[-1][0],tau*R+door[0][0],176)):
        r = R if i in (0,176) else bed
        row = section(u,[(R,-.30),(outer,-.30),(outer,SPRING),(outer,6.60),
                         (R,6.60),(R,5.822),(bed,5.787),(bed,4.008),
                         (r,SPRING),(r,1.616),(R,1.585)])
        if rows:
            bridge(rows[-1],row)
        rows.append(row)

    def spring(row, reverse):
        # Triangulate the return below the springer without hanging vertices.
        for a,b in ((2,8),(8,9),(9,10),(10,0)):
            p.f.append((row[1],row[b],row[a]) if reverse else (row[1],row[a],row[b]))
        return [row[j] for j in (8,2,3,4,5,6,7)]

    prev = spring(rows[-1],False)
    for u,h in door[1:-1]:
        row = section(u,[(R,h),(outer,h),(outer,6.60),(R,6.60),
                         (R,5.822),(bed,5.787),(bed,4.008)])
        bridge(prev,row)
        prev = row
    bridge(prev,spring(rows[0],True))
    p.shell = [0]*len(p.f)
    p.ids = [0]*len(p.f)
    return p.mesh('R01_RoundWall',30)


def bed_stone(p, left, right, bottom, top, seed, quiet=False, boss=False):
    """Radial stone with a full return, a dressed margin and a recessed joint.
    Each end is a pair of developed coordinates at the lower and upper bed.
    Three nested perimeters keep the end chamfers true on sloping cuts too.
    """
    if not isinstance(left,tuple):
        left = (left,left)
    if not isinstance(right,tuple):
        right = (right,right)
    length = max(b-a for a,b in zip(left,right))
    n = max(2, int(length/.315)+1)
    grain = lambda k: sin(seed*3.817+1.225*k)*cos(.76*k-3*seed)
    gap = .0018 if quiet else .0031
    depth = .122 + .017*grain(5)
    draft = .0036 if quiet else .0077+.0021*grain(4)
    face = .017 if boss else -.0008*(1+grain(7))
    # Local punctures interrupt the broad pitching chisel on the low beds.
    # They are cuts in the arris itself. No decal or extra shadow geometry.
    cuts = lin(0,1,n)
    nick = not quiet and bottom<2.91 and seed%5 in (1,4) and length>.92 and left[0]==left[1]
    if nick:
        k = int(.44*n)
        pivot = (k+.5+.12*grain(1))/n
        cuts[k+1:k+1] = [pivot+s/length for s in (-.058,-.019,.006,.031,.069)]

    rings = [[],[],[]]
    for side,(a,b) in enumerate(zip(left,right)):
        for j,t in enumerate(cuts):
            direction = 1-2*side
            loss = 0.
            if nick and not side:
                loss = max(0.,1-abs(t-pivot)*length/.063)*.013
            unit = grain(j+13*side)
            bevel = draft*(1+.22*unit)
            z = (bottom if not side else top) + direction*(gap+.00036*unit)
            u = a+gap+(b-a-2*gap)*t
            d = face-.00052*(1+unit)
            rings[0].append(wrap(u,-depth,z))
            # Tuck the existing bevel heel toward the bed line, leaving
            # a hair joint. Preserve the front cut (including the nick),
            # the original deep key, and every stone at the south portal.
            if p.bed_edges is not None:
                shoulder=(bottom if not side else top)+direction*.00005
                heel=(.013 if boss else -.0032 if quiet else -.0042)
                end=a+.00005+(b-a-.00010)*t
                rings[1].append(wrap(end,heel,shoulder))
            else:
                rings[1].append(wrap(u,d-draft-loss*.18,z))
            # Recess the short arrises as well as the long bed joints.
            dz = direction*(bevel+loss)
            du = ((1-2*t)*draft + dz*((right[1]-right[0])*t+
                  (left[1]-left[0])*(1-t))/(top-bottom))
            rings[2].append(wrap(u+du,d,z+dz))
    m = len(cuts)
    if p.bed_edges is not None:
        p.return_faces.extend(range(len(p.f),len(p.f)+2*m))
        front=len(p.v)+4*m
        for i in range(2*m):
            p.bed_edges.add((front+i,front+i+1) if i+1<2*m else (front,front+i))
    p.loft([row[:m]+row[m:][::-1] for row in rings],'Ashlar',paired=True)


def over_door(p):
    """Shoulder stones cut to the polygonal arch already inside the door trim."""
    nodes = list(door_nodes())
    def border(z):
        if z <= SPRING:
            return JAMB
        if z >= SPRING+RISE:
            return 0.
        for (a,b),(c,d) in zip(nodes,nodes[1:11]):
            if z<=d:
                return -(a+(z-b)*(c-a)/(d-b))
        return 0.

    def rake(low,high):
        # A tangent bound on the *retained* chords keeps even the back of
        # each stone outside the opening at intermediate heights.
        a,b = border(low),border(high)
        margin = max([0.] + [-u-a-(b-a)*(z-low)/(high-low)
                               for u,z in nodes[:11] if low<z<high])
        return (a+margin+.017,b+margin+.017)

    for sign in (-1,1):
        height = [BEDS[0],BEDS[1],SPRING,2.900,3.470,3.731,3.916]
        for i,(l,h) in enumerate(zip(height,height[1:])):
            border_u = tuple(sign*u for u in rake(l,h))
            end = (1.952+.092*sign if i%2==0 else 2.336-.056*sign)*sign
            order = [border_u,end,sign*HALF]
            if sign<0:
                order.reverse()
            for j,(a,b) in enumerate(zip(order,order[1:])):
                bed_stone(p,a,b,l,h,91+i*5+j+sign)
    for k,(l,h) in enumerate(zip((-HALF,-1.83,-.63,.63,1.83),(-1.83,-.63,.63,1.83,HALF))):
        bed_stone(p,l,h,3.916,4.210,29+k)

def carved_header(p, centre, z, east):
    """Two low reliefs, an opening spray to the east, a hanging one to the west.
    Each rib and the back of every leaf key into a single limestone header.
    """
    reach = 1.155 if east else 1.026
    height = .295 if east else .225

    def frond(start, end, bow, width, lobed):
        # Sweep perpendicular to a bowed midrib. The two chisel cuts into
        # each margin stop short of the central vein, offset on opposite sides.
        sx,sz = start
        dx,dz = end[0]-sx,end[1]-sz
        length = hypot(dx,dz)
        rows = []
        shape = [(0,.20),(.17,.52),(.34,.83),(.46,1),(.505,.71),(.643,.89),
                 (.683,.61),(.79,.67),(.916,.33),(1,.032)] if lobed else [
                 (0,.23),(.15,.44),(.32,.79),(.51,1),(.68,.87),(.835,.53),(.935,.21),(1,.043)]
        for t,w in shape:
            f = 4*t*(1-t)*bow/length
            slope = 4*(1-2*t)*bow/length
            x,h = sx+t*dx-f*dz,sz+t*dz+f*dx
            vx,vy = dx-slope*dz,dz+slope*dx
            span = .5*w*width/hypot(vx,vy)
            ridge = .009+.020*sin(pi*t)**.76
            rows.append([wrap(x-a*span*vy,.012+b*ridge,h+a*span*vx)
                         for a,b in ((-1,.16),(-.47,.55),(-.07,1.12),
                                     (.36,.58),(1,.16),(0,-.18))])
        p.loft(rows,'Ashlar')

    for hand in (-1,1):
        def stem(t):
            wave = .32*sin(2.28*pi*t-.44)+.10 if east else .55*sin(pi*t+.09)-.19
            return (centre+hand*reach*t,.024,z+height*wave)
        rod(p,[stem(t) for t in lin(0,1,25)],
            [(-.022,-.020),(-.019,.004),(-.008,.014),(.006,.017),(.019,.006),(.024,-.020)],
            'Ashlar',warp=wrap)
        # Alternating leaves grow with the grain of the stone. Shorter shoots
        # on the rising side leave a little air around each returning volute.
        shoots = ((.047,1,.314),(.124,-1,.329),(.285,1,.375),(.344,-1,.304),
                  (.503,1,.364),(.566,-1,.303),(.701,1,.277)) if east else (
                  (.085,-1,.275),(.122,1,.278),(.278,-1,.277),(.369,1,.295),
                  (.463,-1,.291),(.617,1,.287),(.675,-1,.232))
        for k,(t,sign,run) in enumerate(shoots):
            u,_,v = stem(t)
            tip = z+sign*height*(.937-.24*t+.044*hand*sin(k+2))
            bow = hand*sign*(.041+.009*cos(k))
            frond((u,v),(u+hand*run,tip),bow,.135-.039*t,east if sign<0 else not east)
        u,_,v = stem(1)
        def curl(t):
            a,r = t*1.63*pi,.073*(1-.68*t)
            return (u+hand*r*sin(a),.022,v+(1 if east else -1)*(.073-r*cos(a)))
        rod(p,[curl(t) for t in lin(0,1,17)],
            [(-.013,-.011),(-.014,.004),(0,.012),(.014,.003),(.013,-.011)],
            'Ashlar',warp=wrap)
    # The binding on the two sprays is cut as a little three-lobed palm.
    direction = 1 if east else -1
    for hand in (-1,1):
        frond((centre,z),(centre+hand*.154,z+direction*height*.692),
              .021*direction*hand,.103,False)
    frond((centre,z),(centre,z+direction*height*.954),0.,.121,False)
    frond((centre,z),(centre,z-direction*height*.818),0.,.126,True)
    regular(p,centre,.028,z,[(.021,-.019),(.073,-.018),(.066,.010),(.054,.018),
                             (.035,.018),(.021,.011)],'Ashlar',14,warp=wrap,phase=pi/4)


def masonry(bay):
    """Lay the bond between column axes. Keep the cleanest bed behind the canopy."""
    p = Piece()
    p.return_faces=[]
    p.bed_edges=None if bay=='South' else set()
    north = bay=='North'
    if bay=='South':
        over_door(p)
    for course,(low,high) in enumerate(zip(BEDS,BEDS[1:])):
        if bay=='South' and low<4.210:
            continue
        seed = BAYS.index(bay)*73+course*13
        if north:
            # No vertical arris in the sightline over the crown, nor at the
            # two iron escutcheons at 16.9 degrees each side of north.
            if course==7:
                continue
            if course==6:
                high = BEDS[-1]
            w = (1.62,1.237,1.713,1.286,1.804,1.29,1.823)[course]
            marks = [-HALF,-w-.071*sin(course),w+.058*cos(course),HALF]
        elif (bay,course) in (('East',4),('West',3)):
            shift = -.176 if bay=='East' else .205
            half = 1.342 if bay=='East' else 1.231
            marks = [-HALF,shift-half,shift+half,HALF]
            carved_header(p,shift,(low+high)/2,bay=='East')
        else:
            # Alternate through-stones and longer stretchers with short
            # closers. The exposed returns disappear behind the eight piers.
            short = (course+BAYS.index(bay)+(bay=='West'))%2
            centres = (-2.115,-.705,.705,2.115) if short else (-1.438,0.,1.438)
            marks = [-HALF]
            for j,u in enumerate(centres):
                offset = .112*sin(3.242*seed+2.06*j)+.054*cos(3.67*j+seed)
                mark = u+offset
                # Keep the existing hanging-rail screws clear of head joints.
                if course==5 and ((bay=='NE' and u>1.) or (bay=='NW' and u<-1.)):
                    mark = 1.281 if bay=='NE' else -1.312
                marks.append(mark)
            marks.append(HALF)
        for k,(a,b) in enumerate(zip(marks,marks[1:])):
            raised = k==1 and (bay,course) in (('East',4),('West',3))
            bed_stone(p,a,b,low,high,seed+k,north,raised)

    # At the 03 capital a returned throat sits under the projecting cornice.
    # Keep only the shallow cove over the bed. The lower rim casts a soft
    # stone-on-stone shadow; no dark stripe or gold across the upper wall.
    section = [(-.048,5.688),(.003,5.688),(.013,5.696),(.014,5.713),
               (.022,5.741),(.046,5.774),(.048,5.808),(-.048,5.808)] if north else [
               (-.048,5.616),(.006,5.616),(.018,5.624),(.026,5.637),
               (.026,5.652),(.017,5.660),(.009,5.662),(.009,5.685),
               (.014,5.714),(.033,5.750),(.062,5.776),(.063,5.808),(-.048,5.808)]
    p.loft([[wrap(u,d,h) for d,h in section] for u in lin(-HALF+.164,HALF-.164,22)],'Ashlar')
    me=p.mesh('R01_CoursedStone'+bay,30)
    if p.bed_edges:
        # Separate the shallow bevel normals from the large fair faces.
        # Retain the original smoothing around the cylinder and carvings.
        for edge in me.edges:
            if edge.key in p.bed_edges:
                edge.use_edge_sharp=True
        # The distance modifier can merge the two bevel rings. A flat
        # buried return must never lend its 90 degree normal to the face.
        for i in p.return_faces:
            me.polygons[i].use_smooth=False
        me.update()
    return me


# ---------- R01   Springing stones beneath the existing cornice ----------
# s is developed from the pier nearest the bed, in either hand. Keep the
# 4 original instance keys through re-export. The two VineLedge instances
# now form a high, quiet cap course above the old carved header.
SPAN = 2*HALF


class Springing:
    def __init__(self, hand):
        self.hand = hand
        self.p = Piece()

    def at(self, s, d, h):
        return wrap(self.hand*(s-HALF),d,h-13.)

    def capital(self, main):
        """An undercut bed for the existing eaves, splayed past the leaf tips.
        The top 12 mm interlock with the 03 stone, behind the arris only.
        """
        section = [
            (18.524,-.045,.335),(18.524,.066,.335),(18.535,.098,.336),
            (18.552,.118,.341),(18.581,.118,.343),(18.598,.099,.348),
            (18.607,.094,.353),(18.631,.099,.360),(18.655,.120,.366),
            (18.679,.157,.377),(18.693,.164,.379),(18.727,.164,.382),
            (18.744,.151,.386),(18.752,.130,.387),(18.766,.111,.389),
            (18.800,.088,.391),(18.812,.074,.394),(18.812,-.045,.394)]
        rows=[]
        # The return is also cut across the mouldings. Turning the full
        # end face to stone avoids two conspicuous white end caps.
        for u in [0.,.016,.034]+lin(.073,SPAN-.073,32)+[SPAN-.034,SPAN-.016,SPAN]:
            v=1.-2*u/SPAN
            bevel=max(0.,1.-min(u,SPAN-u)/.034)
            row=[]
            for h,d,gap in section:
                proj=d*(1. if main else .83) if d>0 else d
                if proj>0:
                    proj-=.026*bevel
                row.append(self.at(u+v*gap,proj,h))
            rows.append(row)
        self.p.loft(rows,'Ashlar',edges={9:'Ivory',10:'Ivory'} if main else {10:'Ivory'})

    def pier_seat(self,top,depth,width,span,outer=False):
        """A chamfered corbel bonded into the wall beside the engaged shaft.
        A narrow neck takes the thrust into a much wider square abacus.
        """
        course=[(0.,.41,.29),(.035,.48,.42),(.080,.54,.46),
                (.131,.56,.46),(.158,.52,.41),(.174,.50,.395),
                (.225,.51,.415),(.35,.57,.51),(.505,.66,.66),
                (.613,.80,.84),(.665,.855,.907),(.692,.89,.91),
                (.712,.892,.86),(.749,.90,.86),(.783,.968,.96),
                (.814,1.,1.),(.907,1.,1.),(.945,.959,.932),(1.,.95,.89)]
        rows=[]
        for t,scale,f in course:
            z=top-span*(1.-t)
            start=.244 if z<18.128 else .278
            edge=width*scale
            nose=depth*f
            if top<17.:
                # Scribe the hidden cheek around the shaft and the narrow
                # engaged roll on its flank. The shoulder dies into that
                # return, not into a vertical gap beside the column.
                nose=.137+f*(depth-.137)
                start=.238
                cheek=[(.119,-.042),(.119,-.006),(.144,.016),(.162,.043),
                       (.172,.068),(.197,.097),(.219,.118),(.231,.132)]
                end=start+edge-.016
                shoulder=[(start,nose-.012),(.242,nose),(.256,nose),
                          (start+edge*.62,nose-.003),(end-.043,nose-.006),
                          (end-.022,nose-.016),(end,nose-.042),(end,-.042)]
                rows.append([self.at(a,d,z) for a,d in cheek+shoulder])
                continue
            # Shallow rebates in the broad front, a soft chamfer to the
            # exposed side and a square return directly into the masonry.
            def point(a,d):
                s=start+edge*a
                return self.at(SPAN-s if outer else s,d,z)
            section=[(0,-.042),(0,nose-.021),(.085,nose-.004),
                     (.189,nose),(.234,nose-.009),(.271,nose-.012),
                     (.609,nose-.012),(.663,nose-.005),(.728,nose),
                     (.824,nose),(.964,nose-.021),(1,nose-.039),(1,-.042)]
            rows.append([point(a,d) for a,d in section])
        self.p.loft(rows,'Ashlar')

    def wing(self):
        """A single fan of carved springing blocks. A hollow and two rolls
        diverge on the same stone face, then run level above the bronze rod.
        The spandrel behind the ribs is filled all the way to the cornice.
        """
        # The arch never returns down the wall on the banner side.
        z=16.793
        reach=3.961 if self.hand>0 else 3.824
        def sweep(t,q):
            a=1.-t
            x=(.71-.442*q)*a**3+3*(.871-.59*q)*a*a*t+3*(2.18-.51*q)*a*t*t+reach*t**3
            y=18.046+.525*q
            h=z*a**3+3*(17.78+.606*q)*a*a*t+y*(3*a*t*t+t**3)
            return x,h

        self.pier_seat(z+.046,.196,.518,.953 if self.hand>0 else .913)
        # Backing stone, stopped just behind the cut at the foot. Its
        # exposed surface is continuous where the old bed joints would show.
        rows=[]
        for u,v in [(.204,z),(.325,z)]+[sweep(t,.12) for t in lin(0,1,27)]:
            rows.append([self.at(u,d,h) for d,h in
                         [(-.048,v),(.038,v),(.052,v+.016),(.052,18.576),(-.048,18.576)]])
        # The upper end of the block returns behind the column neck.
        rows[0]=[self.at(u,d,h) for u,d,h in
                 [(.20,-.048,z),(.20,.038,z),(.20,.052,z+.016),
                  (.288,.052,18.576),(.288,-.048,18.576)]]
        self.p.loft(rows,'Ashlar')

        # s/h are two guide curves, q runs across them. Quirks are sunk
        # into the section itself, including the throat facing downwards.
        face=[(0,-.032),(0,.072),(.029,.12),(.063,.149),(.096,.157),
              (.139,.157),(.165,.146),(.184,.123),(.195,.106),
              (.228,.103),(.253,.119),(.277,.128),(.315,.127),
              (.364,.105),(.450,.085),(.516,.080),(.623,.079),
              (.724,.085),(.814,.102),(.864,.126),(.885,.145),
              (.92,.152),(.947,.146),(.979,.124),(1,.108),(1,-.032)]
        marks=(0.,.222,.407,.563,.718,.87,1.) if self.hand>0 else (0.,.206,.385,.567,.705,.868,1.)
        for i,(a,b) in enumerate(zip(marks,marks[1:])):
            # Radial joints are drafted, not drawn. A full-width ashlar
            # core below each drafted face keeps the joint from turning black.
            cuts=[a+.00053]+lin(a+.004,b-.004,5)+[b-.00053]
            rows=[]
            for j,t in enumerate(cuts):
                rebate=.010 if j in (0,len(cuts)-1) else .0
                rows.append([self.at(x,d-rebate if d>0 else d,h)
                             for q,d in face for x,h in [sweep(t,q)]])
            self.p.loft(rows,'Ashlar',edges={3:'Ivory',4:'Ivory'})
        # Drop the bed face by 94 mm over the two existing bronze saddles.
        # The arch's moulded lower edge turns down with the bearing itself.
        # The shallow hollow between them stays clear of all suspension loops.
        rod=R*radians(60.05-22.5)
        cuts=[(reach+.002,0.),(rod-.725,0.),(rod-.656,.011),
              (rod-.568,.057),(rod-.518,.081),(rod-.477,.094),
              (rod-.354,.094),(rod-.302,.088),(rod-.241,.073),
              (rod-.12,.058),(rod,.056),(rod+.12,.058),(rod+.241,.073),
              (rod+.302,.088),(rod+.354,.094),(rod+.477,.094),
              (rod+.529,.089),(SPAN-.30,.075)]
        rows=[]
        for i,(u,drop) in enumerate(cuts):
            row=[]
            for q,d in face:
                s=u-.043*q*max(0.,1.-(SPAN-.30-u)/.22)
                edge=.012 if i==0 else .0
                proj=d-edge+.028*(drop/.094)*(1.-q)**2 if d>0 else d
                row.append(self.at(s,proj,18.046+.525*q-drop*(1.-q)**2))
            rows.append(row)
        self.p.loft(rows,'Ashlar',edges={3:'Ivory',4:'Ivory'})

    def side(self):
        # The two side bays have a plain fascia and two short returns,
        # without a second fan, picture frame or shelf under the relief.
        for outer in (False,True):
            self.pier_seat(18.448,.139,.554 if not outer else .47,
                           .616 if not outer else .508,outer)
        rows=[]
        for u in lin(.303,SPAN-.303,35):
            rows.append([self.at(u,d,h) for d,h in
                ((-.04,18.365),(.042,18.365),(.082,18.383),(.091,18.401),
                 (.091,18.435),(.068,18.449),(.060,18.471),(.066,18.506),
                 (.086,18.537),(.076,18.563),(-.040,18.563))])
        self.p.loft(rows,'Ashlar')


def side_dressings(put):
    for hand,wing,side in ((1,'NE','East'),(-1,'NW','West')):
        for main,name in ((True,'HoursShoulder'+wing),(False,'VineLedge'+side)):
            stone=Springing(hand)
            stone.capital(main)
            if main:
                stone.wing()
            else:
                stone.side()
            put('R01_S_'+name,stone.p.mesh('R01_'+name,31),
                (0,-8.5,13),-hand*(pi/4 if main else pi/2))


def chamber(put):
    centre = (0,-8.5,13)
    put('R01_S_RoundWall',wall_core(),centre)
    for i,bay in enumerate(BAYS):
        put('R01_S_CoursedStone'+bay,masonry(bay),centre,pi*i/4-pi/2)
    end = HALF-.218
    # 1.43 m returns beside the lamp niche on both faces. Door clears the hinge iron.
    layouts = {
        'North':[(-end,end,7)],
        'East':[(-end,1.455,5)],
        'West':[(-1.455,end,5)],
        'South':[(-end,-1.244,2),(1.244,end,2)],
        'Study':[(-end,1.455,5)], 'Cabinet':[(-1.455,end,5)]
    }
    wood = {key:joinery('R01_Wainscot'+key,value) for key,value in layouts.items()}
    for i,key in enumerate(('East','North','North','North','West','Study','South','Cabinet')):
        put('R01_S_CurvedWainscot%02d'%(i+1),wood[key],(0,-8.5,13),pi*i/4-pi/2)


def _check(objects,room):
    obs = [o for o in objects if o.name.startswith(room+'_')]
    total = sum(len(o.data.loop_triangles) for o in obs)
    print('02',room,'objects',len(obs),'slots',sum(len(o.data.materials) for o in obs),'triangles',total)
    assert 10 <= len(obs) <= 60
    visited = set()
    for o in obs:
        m = o.data
        assert re.fullmatch(room+r'_[SC]_[A-Za-z0-9_]+',o.name) and len(o.name) <= 55
        assert not o.parent and not o.modifiers and min(o.scale) > 0
        assert 1 <= len(m.materials) <= 8 and all(a.name in SWATCH for a in m.materials)
        if m not in visited:
            visited.add(m)
            assert all(poly.area > 1e-10 and poly.normal.length > .999 for poly in m.polygons),m.name
            area = min(q.area for q in m.loop_triangles)
            print('  ',m.name,len(m.loop_triangles),'min. area',round(area,10))
            assert area > 1e-10, (m.name, area)
            assert all(v.normal.length > .99 for v in m.vertices), m.name
        xyz = np.empty((len(m.vertices),3),np.float32)
        m.vertices.foreach_get('co',xyz.ravel())
        xyz = xyz @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
        x,y,z = xyz.T
        assert np.all(np.isfinite(xyz)),o.name
        if room == 'R01':
            radius = np.hypot(x,y+8.5)
            if '_S_CurvedWainscot' in o.name:
                assert radius.min()>7.14 and radius.max()<7.90 and z.min()>13.475 and z.max()<18.685,o.name
                assert np.all((abs(x)>1.18) | (y>-14)),o.name
                alpha = np.arctan2(y+8.5,abs(x))
                assert np.all((abs(alpha + radians(22)) > .171) | (z>17.12)),o.name
            else:
                if o.name=='R01_S_RoundWall':
                    assert np.allclose([radius.min(),radius.max(),z.min(),z.max()],
                                       [R,R+.50,12.70,19.60],rtol=0,atol=3e-6)
                elif o.name.startswith(('R01_S_HoursShoulder','R01_S_VineLedge')):
                    # Closely fitted vertical joints beside the clustered piers.
                    # Only the upper bed may pass the old Z=18.58 cap.
                    assert 7.30<=radius.min() and radius.max()<=7.60,o.name
                    assert z.min()>=15.87 and z.max()<=18.813,o.name
                    assert np.all((z<=18.58)|((radius>=7.33)&(radius<=7.55))),o.name
                    wing = '_HoursShoulder' in o.name
                    hand = 1 if o.name.endswith(('NE','East')) else -1
                    angle = np.arctan2(hand*x,y+8.5)
                    span = (angle-(pi/8 if wing else 3*pi/8))*R
                    assert span.min()>.115 and span.max()<SPAN-.24,o.name
                    assert {mat.name for mat in m.materials}=={'Ashlar','Ivory'}
                    if wing:
                        assert np.all((span<4.28)|(z>17.950)),o.name
                    else:
                        assert z.min()>17.82,o.name
                else:
                    assert '_S_CoursedStone' in o.name
                    assert radius.min()>7.43 and radius.max()<7.65 and z.min()>14.58 and z.max()<18.812,o.name
                # Inspect both jambs and every chord of the original door.
                u = np.arctan2(x,-y-8.5)*R
                door = np.array(list(door_nodes()))
                inside = (u>door[0,0]+.0001) & (u<door[-1,0]-.0001)
                assert np.all(z[inside]>=12.9999+np.interp(u[inside],*door.T)),o.name
                # A sealed component needs precisely two opposite loops per edge.
                vi = np.fromiter((loop.vertex_index for loop in m.loops),np.int64)
                vj = np.roll(vi,-1)
                for poly in m.polygons:
                    vj[poly.loop_start+poly.loop_total-1] = vi[poly.loop_start]
                count = len(m.vertices)
                directed = vi*count+vj
                assert len(np.unique(directed))==len(directed)==2*len(m.edges),m.name
                assert np.array_equal(np.sort(directed),np.sort(vj*count+vi)),m.name
        else:
            assert abs(x).max()<12.50 and y.min()>-118.45 and y.max()<-78.55,o.name
            assert z.min()>8 and z.max()<27 and np.all((abs(x)>4.52) | (z>12.3)),o.name
            if '_C_WineStandard' in o.name:
                # Conservative envelope of the retained capitals begins at |x|=4.606.
                assert abs(x).max()<4.506 and z.min()>13.40, o.name
    if room=='R01':
        assert sum('_S_CurvedWainscot' in o.name for o in obs)==8
        assert sum('_S_CoursedStone' in o.name for o in obs)==8
        shell = next(o for o in obs if o.name=='R01_S_RoundWall')
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        skin = BVHTree.FromPolygons([v.co for v in shell.data.vertices],
                                   [tri.vertices for tri in shell.data.loop_triangles],all_triangles=True)
        for az in range(0,181,45):
            for arc in (-.82,-.375,0.,.375,.82):
                t = radians(az)+arc/R
                direction = Vector((cos(t),sin(t),0))
                for h in (1.86,1.90,2.30,3.47,4.,4.875,5.45,5.56):
                    start = Vector((0,0,h))
                    inside = skin.ray_cast(start,direction)[3]
                    outside = skin.ray_cast(start+direction*9.,-direction)[3]
                    assert inside is not None and outside is not None
                    assert 9.-inside-outside>.485, (az,arc,h)
        for x in (-1.099,0.,1.099):
            t = x/R
            assert skin.ray_cast((0,0,2.299),(sin(t),-cos(t),0))[0] is None
    if room=='R06':
        assert sum('_C_WineStandard' in o.name for o in obs)==10
    return total


def build():
    objects = []
    def put(name,mesh,position,yaw=0):
        obj = bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = Matrix.Translation(position) @ Matrix.Rotation(yaw,4,'Z')
        objects.append(obj)

    chamber(put)
    church(put)
    furnishings(put)
    old_end = len(objects)
    side_dressings(put)
    bpy.context.view_layer.update()
    extras = objects[old_end:]
    assert len(extras)==4 and sum(len(o.data.materials) for o in extras)<=8
    added = sum(len(o.data.loop_triangles) for o in extras)
    room = _check(objects,'R01')
    total = room + _check(objects,'R06')
    assert total-added < 270000 and room<=114000 and total<=290000,(total,room,added)
    print('02: total triangles',total,'added',added)


# ---------- R06   Nave and aisles ----------
def repeat_bay(p, name, copies=2, axis=0):
    """Build a shared two-bay mesh to batch the thin inlays by material."""
    q = Piece()
    q.slots = list(p.slots)
    for j in range(copies):
        shift = 6.5*(j-(copies-1)*.5)
        nv, ns = len(q.v), len(q.first)
        q.v.extend((x+shift if axis == 0 else x, y+shift if axis == 1 else y, z)
                   for x,y,z in p.v)
        q.f.extend(tuple(k+nv for k in f) for f in p.f)
        q.ids.extend(p.ids)
        q.first.extend(nv+i for i in p.first)
        q.shell.extend(ns+i for i in p.shell)
    return q.mesh(name)


def pier_work(end=False, choir=False):
    """Applied stonework on the existing 8-shaft order. +X is the aisle side.
    End piers receive only the half facing into the hall (d positive).
    """
    p = Piece()
    for i in range(1,4) if end else range(8):
        a = i*pi/4
        cs, sn = cos(a),sin(a)
        r = .17*(.82 if i%2 else 1.15)
        center = .52+r*.42

        def shaft(x,d,z):
            # Morticed onto the 14-sided attached shaft, not onto its centre core.
            y = center+sqrt(r*r-x*x)+d
            return cs*y-sn*x,sn*y+cs*x,z

        if i%2:
            fluting = [(-.055,-.013),(-.055,.002),(-.046,.013),(-.025,.013),
                       (0,.028),(.025,.013),(.046,.013),(.055,.002),(.055,-.013)]
            foot = 1.104 if choir and cs < 0 else 1.033
            for lo,hi in ((foot,2.998),(3.16,5.055)):
                p.loft([[shaft(t*k,d,z) for t,d in fluting] for k,z in
                        ((.45,lo),(1,lo+.082),(1,hi-.082),(.45,hi))],
                       'Marble',edges={3:'Verdant',4:'Verdant'})
        else:
            # Reeded lancet with stone leafwork set on an inset serpentine field.
            widths = [(.011,1.085),(.084,1.193),(.117,1.33),(.117,2.513),
                      (.093,2.665),(.058,2.765),(.012,2.847)]
            p.loft([[shaft(x*w,d,z) for x,d in
                    [(-1,-.026),(-1,.009),(-.9,.021),(-.77,.021),(-.72,.009),
                     (-.35,.009),(0,.009),(.35,.009),(.72,.009),(.77,.021),
                     (.9,.021),(1,.009),(1,-.026)]]
                    for w,z in widths], 'Ivory',edges={3:'Bronze',4:'Verdant',5:'Verdant',
                                                      6:'Verdant',7:'Verdant',8:'Bronze'})
            rod(p,[(0,.018,1.176),(0,.018,2.742)],[(-.012,-.01),(.012,-.01),(.012,.004),
                (0,.012),(-.012,.004)],'Bronze',warp=shaft)
            for k in (-1,1):
                for s in (-1,1):
                    leaf(p,lambda x,d,z:shaft(x,.013+d,1.744+k*(z+.028)),
                         .048,.226 if k>0 else .187,'Ivory',.016,sway=s*.072)
            leaf(p,lambda x,d,z:shaft(x,.028+d,1.88+z),.077,.685,'Ivory',.002,flutes=True)
            regular(p,0,.024,1.744,[(.031,-.015),(.076,-.015),(.068,.014),(.054,.022),
                                     (.044,.022),(.032,.013)],'Bronze',12,{3:'Gilt'},shaft,pi/12)
            p.loft([[shaft(x*w,d,1.744+y*h) for x,y in circle(6,pi/2)]
                    for w,h,d in ((.039,.055,.018),(.025,.04,.053),(.007,.012,.062))],'Gilt')
            # A smaller lance carries the profile above the string course.
            if end or i != 4:  # Leave the inward face free for 10's bracket.
                leaf(p,lambda x,d,z:shaft(x,.003+d,3.22+z),.1,1.79,'Marble',-.003)
    # The two short returns on the retained capital reach r=.74558 at
    # z=5.731 and r=.83078 at z=5.899. Fit a continuous carved bell over
    # both, including the face towards the nave. Leave the abacus exposed.
    profile = [(.547,5.288),(.687,5.288),(.696,5.354),(.768,5.731),
               (.855,5.899),(.855,5.978),(.758,6.046)]
    angles = lin(0,pi,12) if end else [tau*i/24 for i in range(24)]
    p.loft([[(r*cos(a),r*sin(a),z) for r,z in profile] for a in angles],
           'Marble',loop=not end)

    # Carve the cheeks back on either side of a raised fold. The shoulder
    # flares twice, then rolls underneath each corner of the octagonal slab.
    for i in range(4 if end else 8):
        a = pi*(i+.5)/4
        cs,sn = cos(a),sin(a)
        hand = (-1)**(i+int(choir))
        shift = .024*hand + .011*sin(3*a)
        split = .022*hand
        blade = [ # height, seat radius, half span, relief, lateral turn
            (5.291,.626,.048,.056,0),
            (5.414,.672,.102,.085,.24),
            (5.608+split,.713,.186,.103,.82),
            (5.674+split,.739,.134,.104,1),
            (5.798,.756,.222 if choir else .205,.141,.9),
            (5.847,.800,.173,.142,.62),
            (5.919,.847,.186 if choir else .206,.129,.23),
            (5.988,.836,.131,.093,-.15),
            (6.053,.783,.053,.041,0)]
        rows=[]
        for z,r,w,h,b in blade:
            # Sink the outside arrises into the circular ground. The vein
            # is offset a little so successive lobes catch different light.
            row=[]
            for u,v in ((0,-.19),(-1,.32),(-.39,.51),(.085*hand,1),(.39,.51),(1,.32)):
                x = w*u+shift*b
                y = sqrt(r*r-x*x)+h*v
                row.append((cs*y-sn*x,sn*y+cs*x,z))
            rows.append(row)
        p.loft(rows,'Ivory')

        # Short water leaves emerge from the shaft heads between the crochets.
        if end and i==0:
            continue
        a -= pi/8
        cs,sn = cos(a),sin(a)
        rows=[]
        # The tall leaves lean in alternating pairs. Narrow the intervening
        # bud where the pair converges, preserving a shadow cut on each edge.
        waist = .096 if hand>0 else .061
        for z,r,w,h,b in ((5.284,.665,.039,.044,0),(5.472,.706,.107,.091,.35),
                          (5.611-split,.741,waist,.105,1),(5.763-split,.763,.013,.045,.5)):
            row=[]
            for u,v in ((0,-.46),(-1,.19),(0,1),(1,.19)):
                x = w*u+.0042*sin(3*a)*b
                y = sqrt(r*r-x*x)+h*v
                row.append((cs*y-sn*x,sn*y+cs*x,z))
            rows.append(row)
        p.loft(rows,'Ivory')
    # Necking follows the actual abacus arrises. Stop the bands flush with the end walls.
    for section,mat,n,phase in [
        ([(.759,3.045),(.796,3.046),(.809,3.063),(.809,3.095),(.796,3.112),(.759,3.112)],
         'Verdant',32,0),
        ([(.774,6.102),(.851,6.102),(.861,6.12),(.861,6.16),(.848,6.174),(.774,6.174)],
         'Verdant',8,pi/8),
        ([(.865,.419),(.901,.419),(.906,.43),(.906,.562),(.901,.575),(.865,.575)],
         'Verdant',8,pi/8)]:
        angles = [phase+tau*j/n for j in range(n)]
        if end:
            angles = [a for a in angles if 0<a<pi]
            angles = [0]+angles+[pi]
        angle = 1.14 if choir and section[0][1]<1 else 0
        if angle:
            # Stop on the diagonals clear of the altar steps and floor candles.
            angles = [pi+angle]+angles[5:]+angles[:3]+[pi-angle]
        rows = []
        for a in angles:
            k = (cos(phase) if end and a in (0,pi) else 1)
            if angle and a in (angles[0],angles[-1]):
                k = cos(phase)/cos(pi/4-angle)
            # Octagonal radius in the base mesh is specified across flats.
            k /= cos(phase)
            rows.append([(r*cos(a)*k,r*sin(a)*k,z) for r,z in section])
        p.loft(rows,mat,not (angle or end),edges={3:'Bronze'})
    return p


def arcade():
    p = Piece()
    # New voussoirs sit in the reveal between the existing mouldings and braid.
    # The drip terminates where the original horizontal frieze crosses the apex.
    def frieze(x,d,z):
        return x, d- min(.054,max(0.,z-9.52)*.52)*max(0.,(d-.365)/.114), z
    wedges(p,2.625,3.75,6.2,-.063,.192,.365,.479,12,2,'Ashlar',frieze,
           end=.969,gap=.012,chamfer=.021)
    path = [(x,0,z) for x,z in arch(2.625,3.75,6.2,21)]
    rod(p,path,[(-.296,-.061),(-.334,-.054),(-.353,-.032),(-.357,.032),
                (-.334,.054),(-.296,.061)],'Verdant',edges={2:'Bronze'})
    # Saddle with a stepped intrados, seated into the voussoirs on both sides.
    # The earlier long drop had a flat underside with no transition to the ribs.
    p.loft([[(w*t,d,z) for t,d in [(-1,-.337),(1,-.337),(1,q-.033),
             (.8,q),(-.8,q),(-1,q-.033)]]
            for z,w,q in [(9.395,.089,.335),(9.438,.147,.421),(9.512,.209,.481),
                          (9.591,.242,.482),(9.795,.162,.385)]],'Ivory')
    for sign in (-1,1):
        path = [(sign*x,0,z) for x,z in [(.114,9.465),(.237,9.473),(.405,9.42),
                                         (.55,9.34),(.701,9.22)]]
        rod(p,path,[(x,d) for x,d in [(-.045,-.183),(.075,-.183),(.075,.18),
                                      (-.019,.18),(-.045,.147)]],'Ashlar')
    # Hanging floral boss faces the nave visitor instead of sitting above their eye.
    flower(p,lambda x,d,z:(x,d+.475,9.502+z),.109,'Ashlar','Gilt')
    regular(p,0,0,0,[(.022,-.031),(.084,-.009),(.075,.014),(.022,.019)],
            'Bronze',10,warp=lambda x,d,z:(x,z,9.395-d))
    # The clerestory and the arch beneath it share the same bay and stone palette.
    # Its inner face is 420 mm nearer the nave. Store both in one draw group.
    start = len(p.v)
    clerestory(p)
    p.v[start:] = [(x,y-.42,z) for x,y,z in p.v[start:]]
    return p


def tenons(p, center, scale, d, spring, mat):
    """Narrow connectors for the otherwise loose trefoils in the retained screens."""
    for sign in (-1,1):
        cx = center+sign*.375*scale
        for k in (-1,1):
            paths = [[(.238,4.002),(.332,4.044)],[(.052,4.071),(.118,4.127),(.191,4.056)],
                     [(.066,3.854),(0,3.808)]]
            if k==1:
                paths.append([(0,4.29),(0,4.55)])
            for path in paths:
                rod(p,[(cx+k*x*scale,d,spring+(z-4)*scale) for x,z in path],
                    [(-.025,-.05),(.025,-.05),(.025,.04),(0,.051),(-.025,.04)],mat)


def clerestory(p):
    spring,rise,sill = 13,2.35,10.6
    profile = [(-.016,-.246),(.194,-.038),(.194,.046),(.169,.069),
               (.111,.069),(.08,.043),(.041,.058),(.022,.092),(-.012,.078)]
    hood(p,1.25,spring,rise,sill,profile,'Ivory',15,{4:'Verdant',5:'Verdant'})
    ashlar(p,-1.505,1.505,[(-.244,10.54),(.113,10.54),(.146,10.599),
                           (.146,10.63),(.128,10.653),(-.244,10.653)],'Ashlar')
    tenons(p,0,1.25/.75,-.362,spring,'Ivory')


def aisle_lancet():
    p = Piece()
    spring,rise,sill = 5.2,2.3,2.3
    tenons(p,0,1.25/.75,-.22,spring,'Ivory')
    profile = [(-.026,-.132),(.223,-.078),(.223,.041),(.207,.064),(.17,.064),
               (.147,.033),(.113,.038),(.094,.072),(.076,.104),(.053,.11),
               (.025,.104),(.004,.075),(.004,.034),(-.026,-.054)]
    hood(p,1.25,spring,rise,sill,profile,'Ivory',18,
         {4:'Verdant',5:'Verdant',6:'Verdant',11:'Bronze'})
    wedges(p,1.25,rise,spring,.21,.323,-.023,.038,6,3,'Ashlar',end=.992,gap=.008)
    for side in (-1,1):
        # Attached shafts are seated in the sill, under the outer label.
        x = side*1.518
        turning(p,x,.042,[(.098,2.322),(.098,2.446),(.071,2.489),(.058,2.515),
                        (.058,5.015),(.078,5.054),(.063,5.079),(.118,5.153),
                        (.128,5.164),(.128,5.222)],'Ashlar',12)
        regular(p,x,.166,5.192,[(.018,-.036),(.047,-.03),(.045,.003),(.027,.014)],
                'Bronze',8)
        ashlar(p,x-.104,x+.104,[(-.052,2.043),(.092,2.043),(.122,2.131),
                          (.177,2.17),(.177,2.221),(-.052,2.221)],'Ashlar')
    ashlar(p,-1.676,1.676,[(-.147,2.202),(.179,2.202),(.193,2.229),(.197,2.265),
                         (.236,2.286),(.236,2.325),(.21,2.341),(-.147,2.341)],
           'Ivory',{2:'Verdant',3:'Verdant'})
    p.loft([[(k*width,d,z) for k,d in ((-1,-.02),(1,-.02),(1,.108),(.83,.125),(-.83,.125),(-1,.108))]
            for width,z in ((.083,7.575),(.211,7.843),(.189,7.89))],'Ivory')
    for sign in (-1,1):
        leaf(p,lambda u,d,z:(u,d+.125,7.613+z),.059,.175,'Bronze',.002,sign*.107)
    leaf(p,lambda u,d,z:(u,d+.13,7.588+z),.077,.255,'Bronze',.002)
    return p


def south_end():
    p = Piece()
    for c in (-3.63,-1.21,1.21,3.63):
        # Four coupled lights. The outer arcs return into the massive rose above.
        profile = [(.042,-.077),(.147,-.06),(.147,.055),(.128,.094),
                   (.101,.106),(.077,.089),(.042,.051)]
        line = [(-1.03,4.716)]+arch(1.03,1.85,7.2,14)+[(1.03,4.716)]
        rod(p,[(x+c,0,z) for x,z in line],profile,'Marble',edges={4:'Bronze'})
        tenons(p,c,1.03/.75,-.067,7.2,'Marble')
        for side in (-1,1):
            x = c+side*1.124
            turning(p,x,.082,[(.056,7.096),(.078,7.14),(.09,7.155),(.09,7.228),
                               (.083,7.24),(.055,7.241)],'Ivory',10)
        ashlar(p,c-1.193,c+1.193,[(-.104,4.565),(.082,4.565),(.168,4.638),
                         (.168,4.708),(.159,4.725),(-.104,4.725)],'Marble',{2:'Verdant'})
    return p.mesh('R06_QuadLancets')


def rose(r,n):
    p = Piece()
    # Keep clear of the old glazing, spoke tracery and the central rosette.
    regular(p,0,0,0,[(r+.08,.225),(r+.393,-.019),(r+.393,.27),(r+.372,.31),
            (r+.345,.32),(r+.338,.366),(r+.321,.39),(r+.301,.396),(r+.285,.388),
            (r+.271,.361),(r+.166,.361),(r+.148,.383),(r+.127,.383),
            (r+.102,.377),(r+.083,.35)],'Ivory',n*10,
            {8:'Bronze',9:'Verdant',10:'Bronze',11:'Gilt',12:'Bronze'})
    for i in range(n):
        a = tau*i/n
        cs,sn = cos(a),sin(a)
        def radial(u,d,z):
            return cs*(r+.22+z)-sn*u,.388+d,sn*(r+.22+z)+cs*u
        flower(p,radial,.169 if n==12 else .139,'Ivory','Bronze')
        for k in (-1,1):
            def vine(u,d,z):
                t = a+k*(.123+z)/(r+.22)
                return (r+.218+u)*cos(t),.366+d,(r+.218+u)*sin(t)
            leaf(p,vine,.093,.432,'Bronze',.001)
    return p.mesh('R06_RoseCorona%d'%n)


def church(put):
    half = pier_work(True).mesh('R06_WallPier')
    column = pier_work()
    single = column.mesh('R06_ClusterPier')
    pair = repeat_bay(column,'R06_ClusterPierPair',axis=1)
    choir = repeat_bay(pier_work(choir=True),'R06_ChoirPierPair',axis=1)
    arches = repeat_bay(arcade(),'R06_ArchAndClerestoryPair')
    low = repeat_bay(aisle_lancet(),'R06_AisleWindowPair')
    for side,label in ((1,'East'),(-1,'West')):
        yaw = 0 if side==1 else pi
        for y,angle,stop in [(-79,0,'North'),(-118,pi,'South')]:
            put('R06_S_WallPier'+label+stop,half,(side*5.6,y,8),angle)
        for j,y in enumerate((-88.75,-98.5,-108.25)):
            put('R06_S_CarvedPiers'+label+str(j+1),(pair,single,choir)[j],(side*5.6,y,8),yaw)
        for j,y in enumerate((-85.5,-98.5,-111.5)):
            for kind,group,x in (('ArchAndClerestory',arches,5.6),
                                 ('AisleWindows',low,12)):
                put('R06_S_'+kind+label+str(j+1),group,(side*x,y,8),-side*pi/2)
    put('R06_S_GreatRoseCorona',rose(4.15,12),(0,-118,21.25),pi)
    put('R06_S_NorthRoseCorona',rose(2.6,8),(0,-79,22.2))
    put('R06_S_CoupledLancets',south_end(),(0,-118,8),pi)


# ---------- R06   Suspended textiles and their anchors ----------
# The shaft centre is d=0, the old projecting impost ends at about d=.86.
# Hooks are anchored to the stone string, clear of the attached shafts.
POLE = 1.155
ZBAR = 9.747


def standard():
    p = Piece()
    for side in (-1,1):
        u = .565*side
        # Twin through-bolted stays with a triangular return behind the rod.
        ashlar(p,u-.068,u+.068,[(.378,9.832),(.514,9.832),(.54,9.864),
               (.54,10.269),(.519,10.305),(.378,10.305)],'Bronze')
        ashlar(p,u-.029,u+.029,[(.512,9.863),(POLE+.03,9.863),(POLE+.038,9.916),
               (1.101,9.932),(.53,10.238),(.531,10.187),(.992,9.916),(.512,9.916)],'Bronze')
        for z in (9.861,10.245):
            p.loft([[(u+c*r,d,z+s*r) for c,s in circle(6,pi/6)]
                    for r,d in ((.026,.51),(.027,.557),(.017,.565))],'Gilt')
        # Forged cheek and eye around the through-rod.
        ashlar(p,u-.035,u+.035,[(POLE-.049,ZBAR+.056),(POLE+.049,ZBAR+.056),
                 (POLE+.031,9.907),(POLE-.031,9.907)],'Bronze')
        regular(p,0,0,0,[(.032,-.041),(.07,-.041),(.082,.025),(.071,.041),(.032,.041)],
                'Bronze',10,{2:'Gilt'},lambda x,d,z: (u+side*d,POLE+x,ZBAR+z))
    section = [(-.737,.01),(-.678,.059),(-.642,.059),(-.61,.03),
                (.61,.03),(.642,.059),(.678,.059),(.737,.01)]
    p.loft([[(x,POLE+r*a,ZBAR+r*b) for a,b in circle(10)] for x,r in section],'Gilt')
    return p


def standard_silk(seed):
    """A hanging lined velvet standard with five sewn loops and couched borders.
    The folds gather at the straps, then open out under the weight of the skirt.
    The badge follows the front of the cloth; it is not a flat floating decal.
    """
    p = Piece()
    h = 9.646
    us = [-1,-.954]+lin(-.9,.9,18)+[.954,1]
    ts = [0,.03,.095,.23,.39,.56,.715,.852,.958,.976,.988,1]
    def fall(u,t):
        phi = .57*seed
        tilt = (.015*sin(phi*1.76)+.008)*t*t
        x = .487*u*(1-.041*t)+tilt
        # Vertical direction is always gravity. No horizontal wind displacement.
        ridge = pi*(4.5*u+.21*t*sin(3.3*u+phi)+.135*sin(t*pi))
        fold = (.033+.007*sin(6*u+phi))*cos(ridge)
        under = .018*sin(pi*(2.4*u-t*.3)+phi)+.009*cos(4.0*u+phi+3*t)
        d = POLE + min(1,8*t)*(fold+under) + .019*t*t*cos(3*u+phi)
        scallop = .037*(1-t)**5*(1-cos(u*5*pi))*.5
        z = h-3.407*t-scallop-.612*(1-abs(u))*t**3 + .022*t*sin(4*u+phi)
        return x,d,z

    # Radiused outer folds, woven stripe and a double band on the pointed hem.
    rows = []
    for u in us:
        line = [fall(u,t) for t in ts]
        rows.append([(x,d+.005,z) for x,d,z in line]+[(x,d-.005,z) for x,d,z in line[::-1]])
    p.loft(rows,'Wine',edges={0:'Scarlet',8:'Scarlet',9:'Gilt',10:'Scarlet',11:'Gilt',
                               12:'Scarlet',13:'Gilt',14:'Scarlet'},paired=True)
    span = len(ts)*2
    for i in (0,len(us)-2):
        for j in range(len(ts)-1):
            for k in (j,span-2-j):
                p.ids[i*span+k] = p.slots.index('Gilt' if j!=8 else 'Scarlet')

    # Use the same diagonal through each pleat on both faces. Letting the
    # tessellator choose independent diagonals can cut through the 10 mm lining.
    quads,ids = p.f,p.ids
    p.f,p.ids = [],[]
    for i,(face,mat) in enumerate(zip(quads,ids)):
        a,b,c,d = face
        if i%span >= len(ts):
            a,b,c,d = b,c,d,a
        p.f.extend(((a,b,c),(c,d,a)))
        p.ids.extend((mat,mat))
    p.shell = [0]*len(p.f)

    for u in (-.8,-.4,0,.4,.8):
        x = .487*u
        # Wrapped sleeve with separate inner and outer edges; the rod passes through.
        profile = [(-.018,-.139),(-.049,-.012),(-.043,.023),(-.023,.043),
                   (.022,.043),(.044,.023),(.049,-.012),(.016,-.139),
                   (.004,-.128),(.033,-.009),(.027,.017),(0,.033),
                   (-.027,.017),(-.033,-.009),(-.005,-.128)]
        ashlar(p,x-.038,x+.038,[(POLE+d,ZBAR+z) for d,z in profile],'Scarlet',{6:'Gilt'})

    # Piecewise-linear lifting onto each grid cell makes both faces of the badge
    # travel with the actual folds. The centre samples are inside a single fabric span.
    def stitch(u,d,z):
        z += 7.736
        samples=[]
        for row in rows:
            for a,b in zip(row[:len(ts)-1],row[1:len(ts)]):
                if a[2]>=z>=b[2]:
                    q=(z-a[2])/(b[2]-a[2])
                    samples.append((a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q))
                    break
        for (x0,v0),(x1,v1) in zip(samples,samples[1:]):
            if x0<=u<=x1:
                return u,v0+(u-x0)*(v1-v0)/(x1-x0)+d,z
        raise ValueError('Badge outside velvet')

    # Preserve the flame within a ring of the original order. Embroider both sides.
    regular(p,0,0,0,[(.219,-.011),(.237,-.011),(.237,.013),(.219,.013)],'Gilt',32,warp=stitch)
    braid = []
    for a in lin(0,tau,48)[:-1]:
        r = .259+.019*sin(12*a)
        braid.append([stitch((r+w)*cos(a),d,(r+w)*sin(a))
                      for w,d in ((-.006,-.012),(.006,-.012),(.006,.016),(-.006,.016))])
    p.loft(braid,'Gilt',loop=True)
    flame = []
    for t in lin(0,1,9):
        w = .132*sin(pi*(t*.92+.08))**.9*(1-t)**.42 + .003
        x = .036*sin(t*pi*1.4)*t
        flame.append([stitch(x+q*w,(.017-.003*abs(q))*sign,.346*t-.17)
                      for sign in (1,-1) for q in lin(-sign,sign,5)])
    p.loft(flame,'Gilt',paired=True)
    assert min(v[1] for row in rows for v in row) > 1.05
    return p.mesh('R06_GatheredStandard%d'%seed,57)


def suspension(nave):
    p = Piece()
    # Vault/rib soffit sampled at the old chain axes x=4.55 or 8.90.
    # Local d points into the nave so the seat rises with the vault web.
    slope = .425 if nave else .154
    for offset in ((-3.25,3.25) if nave else (0,)):
        p.loft([[(offset+r*c,r*s,z+slope*r*s) for c,s in circle(12)]
                for r,z in ((.068,-.139),(.134,-.096),(.165,-.062),
                            (.172,-.032),(.163,.042))],'Bronze')
        # Closed eye seated on a collar, aligned with the last link.
        regular(p,offset,0,-.198,[(.059,-.022),(.102,-.018),(.102,.018),(.059,.022)],
                'Gilt',12,warp=None if nave else lambda x,d,z:(d,x,z))
    return p.mesh('R06_NaveChainSeats' if nave else 'R06_AisleChainSeat',40)


def furnishings(put):
    stay = standard()
    hardware = stay.mesh('R06_TwinStayCrossbar',42)
    paired = repeat_bay(stay,'R06_TwinStayPair')
    cloth = [standard_silk(k) for k in range(3)]
    crown,side_eye = suspension(True),suspension(False)
    for side,label in ((1,'East'),(-1,'West')):
        yaw = -side*pi/2
        for j,y in enumerate((-88.75,-98.5,-108.25)):
            put('R06_S_BannerStay'+label+str(j+1),hardware if j==1 else paired,(side*5.6,y,8),yaw)
        for i in range(1,6):
            pivot = (side*5.6,-79-6.5*i,8)
            put('R06_C_WineStandard'+label+str(i),cloth[(i+side)%3],pivot,yaw)
        for j in range(3):
            put('R06_S_NaveAnchor'+label+str(j+1),crown,(side*4.55,-85.5-j*13,25.1676),yaw)
            put('R06_S_AisleAnchor'+label+str(j+1),side_eye,(side*8.9,-82.25-j*13,17.5698),yaw)
