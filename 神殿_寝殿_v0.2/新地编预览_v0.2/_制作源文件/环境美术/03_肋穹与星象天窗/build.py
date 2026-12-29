"""R01 • 八瓣星穹、束柱、彩绘穹眼。仅在空场景中调用 build()。
尺寸为 Blender 世界米。局部画面坐标 x 向观者右，s 沿拱腹上行，d 朝室内。
每件型材都是封闭实体。无外部依赖，曲面格网使用弧长坐标。
"""
from bisect import bisect_right
from math import pi, tau, radians, cos, sin, acos, sqrt, hypot, dist, isfinite
from random import Random
import re

import bpy
import bmesh
from mathutils import Vector

CY = -8.50
STEP = pi / 4
SPRING = 19.0
EYE = 1.04
A, B, SHIFT = 8.5, 5.75, 1.0
V = Vector
Z = V((0, 0, 1))
ORIGIN = V((0, CY, 0))
NORTH = pi / 2
# Blender 预览的线性颜色。成品材质与壁画图像由总装统一绑定。
COLORS = {
    'Ashlar': (.41, .365, .303), 'Ivory': (.71, .608, .46),
    'Marble': (.58, .542, .49), 'Basalt': (.073, .072, .08), 'Plaster': (.56, .465, .393),
    'Verdant': (.032, .078, .072), 'Midnight': (.012, .033, .112),
    'Walnut': (.114, .046, .021), 'Ebony': (.045, .023, .015),
    'Gilt': (.532, .292, .071), 'BrightGold': (.843, .528, .159),
    'Bronze': (.24, .117, .044), 'Iron': (.037, .034, .04),
    'Oculus': (.42, .70, .99)
}
for _i in range(8):
    COLORS['Fresco%02d' % (_i+1)] = (.337, .175, .105)


def _mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*COLORS[name], 1)
        if name in ('BrightGold', 'Gilt', 'Bronze', 'Iron'):
            m.metallic = .72
            m.roughness = .32
    return m


def span(a, b, n):
    return [a+(b-a)*i/n for i in range(n+1)]


def rad(a):
    return V((cos(a), sin(a), 0))


def polar(a, r, z):
    return V((r*cos(a), CY+r*sin(a), z))


def _lengths(points):
    out = [0.]
    for p, q in zip(points, points[1:]):
        out.append(out[-1]+dist(p, q))
    return out


class Batch:
    """合并同构件中的小件。每次 loft 都是有体积、绕序一致的独立连通域。"""
    def __init__(self, name):
        self.name = 'R01_S_' + name
        self.xyz, self.faces, self.mats, self.uv = [], [], [], []
        self.slots = {}

    def loft(self, rings, material, loop=False, uv=None, cap=None, paired=False):
        # 同一截面各顶点间的边可以指定不同材质。环路在接合点单独展开 UV。
        nr, n = len(rings), len(rings[0])
        first, begin = len(self.xyz), len(self.faces)
        edge = [material]*n if isinstance(material, str) else material
        assert n == len(edge) and nr >= 2 and n >= 3
        self.xyz.extend(p for row in rings for p in row)
        ids = [self.slots.setdefault(m, len(self.slots)) for m in edge]
        section = _lengths(rings[0]+[rings[0][0]])
        run = _lengths([row[0] for row in rings] + ([rings[0][0]] if loop else []))
        for i in range(nr if loop else nr-1):
            a = first+i*n
            b = first+((i+1) % nr)*n
            for j in range(n):
                k = (j+1) % n
                self.faces.append((a+j, a+k, b+k, b+j))
                self.mats.append(ids[j])
                if uv is not None:
                    self.uv.append((uv[i][j], uv[i][k], uv[(i+1)%nr][k], uv[(i+1)%nr][j]))
                else:
                    u0, u1 = section[j], section[j+1]
                    v0, v1 = run[i], run[i+1]
                    self.uv.append(((u0,v0), (u1,v0), (u1,v1), (u0,v1)))
        if not loop:
            for i, order in [(0, range(n-1,-1,-1)), (nr-1, range(n))]:
                if paired:
                    # 画顶与画脚是双曲边。正、背皮逐格缝合，避免凹形长端盖切穿湿灰层。
                    assert n%2 == 0 and uv is not None
                    for j in range(n//2-1):
                        cols = [j,j+1,n-2-j,n-1-j]
                        if i == 0:
                            cols.reverse()
                        self.faces.append(tuple(first+i*n+k for k in cols))
                        self.mats.append(self.slots.setdefault(cap or edge[0],len(self.slots)))
                        self.uv.append(tuple((min(k,n-1-k)/(n//2-1),float(k>=n//2)) for k in cols))
                    continue
                self.faces.append(tuple(first+i*n+j for j in order))
                self.mats.append(self.slots.setdefault(cap or edge[0], len(self.slots)))
                # 端盖按实际截面投影，避免长柱端头的拉伸。
                p = rings[i]
                normal = (p[1]-p[0]).cross(p[n//2]-p[0])
                ax = max(range(3), key=lambda h: abs(normal[h]))
                self.uv.append(tuple((p[j][(ax+1)%3], p[j][(ax+2)%3]) for j in order))
        # 以局部原点求有向体积，独立翻转内环或反向扫掠，不依赖近零法线猜测。
        base = self.xyz[first]
        points = [v-base for v in self.xyz[first:]]
        vol6 = 0.
        for face in self.faces[begin:]:
            a, b, *rest = face
            va, vb = points[a-first], points[b-first]
            for k in rest:
                vc = points[k-first]
                vol6 += va.dot(vb.cross(vc))
                vb = vc
        assert abs(vol6) > 1e-12, (self.name, begin, vol6)
        if vol6 < 0:
            for k in range(begin, len(self.faces)):
                self.faces[k] = self.faces[k][::-1]
                self.uv[k] = self.uv[k][::-1]

    def emit(self, smooth=38):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.xyz, [], self.faces)
        for name in self.slots:
            mesh.materials.append(_mat(name))
        mesh.polygons.foreach_set('material_index', self.mats)
        uv0 = mesh.uv_layers.new(name='UVMap', do_init=False)
        uv0.data.foreach_set('uv', [v for face in self.uv for point in face for v in point])
        mesh.update()
        assert not mesh.validate(verbose=True), self.name
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(smooth))
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def ring(m, profile, mat, n=160, start=0., end=None):
    """绕寝殿中轴回转封闭截面，末端省略时构成整圈。"""
    angles = span(start, end, n) if end is not None else [start+tau*i/n for i in range(n)]
    m.loft([[polar(a,r,z) for r,z in profile] for a in angles], mat, end is None)


def turned(m, origin, profile, mat, n, axis=Z, phase=0):
    """带实心端盖的车制件，也用于径向的花心、锚座和石榫。"""
    x = axis.orthogonal().normalized()
    y = axis.cross(x).normalized()
    dirs = [x*cos(tau*j/n+phase)+y*sin(tau*j/n+phase) for j in range(n)]
    m.loft([[origin+axis*z+u*r for u in dirs] for r,z in profile], mat)


def axes(points, normals, loop=False):
    last = len(points)-1
    for i, p in enumerate(points):
        prev = points[i-1] if loop or i else p
        nxt = points[(i+1) % len(points)] if loop or i < last else p
        t = ((p-prev).normalized()+(nxt-p).normalized()).normalized()
        x = t.cross(normals[i]).normalized()
        yield p, x, x.cross(t).normalized()


def sweep(m, points, normals, profile, mat, loop=False):
    basis = axes(points, normals, loop)
    m.loft([[p+x*u+y*v for u,v in profile] for p,x,y in basis], mat, loop)


def fillet(m, points, normals, w, h, mat, loop=False):
    sweep(m, points, normals, [(-w,-h), (w,-h), (w,h*.32), (0,h), (-w,h*.32)], mat, loop)


def jewel(m, center, up, out, w, h, depth, mat, count=4, notch=.40):
    """切面星芒。收尖的小台面留给高光，背面埋入基底。"""
    right = up.cross(out).normalized()
    edge = []
    for j in range(count*2):
        a = j*pi/count
        radius = notch if j%2 else (1 if j % 4 == 0 else .82)
        edge.append((right*(w*sin(a))+up*(h*cos(a)))*radius)
    m.loft([[center+e*f+out*(depth*z) for e in edge]
            for f,z in ((1,-.68), (.12,1))], mat)


# 椭圆弧向内偏心 1 m，保留穹眼附近的微尖收势。以弧长查表，避免画框向拱顶挤扁。
_T = span(0, 1.34, 1800)
_S = _lengths([(A*cos(t)-SHIFT, B*sin(t)) for t in _T])


def _lookup(table, values, key):
    i = min(len(table)-2, max(0, bisect_right(table,key)-1))
    f = (key-table[i])/(table[i+1]-table[i])
    return values[i]+(values[i+1]-values[i])*f


def section(s):
    t = _lookup(_S, _T, s)
    c, b = cos(t), sin(t)
    L = hypot(B*c, A*b)
    return A*c-SHIFT, SPRING+B*b, B*c/L, A*b/L


def at(a, x, s, d=0.):
    r,z,nr,nz = section(s)
    return polar(a-x/r, r-d*nr, z-d*nz)


def inside(a, x, s):
    r,_,nr,nz = section(s)
    return -rad(a-x/r)*nr-Z*nz


def on_web(m, a, path, d, profile, mat, loop=False):
    sweep(m, [at(a,x,s,d) for x,s in path], [inside(a,x,s) for x,s in path],
          profile, mat, loop)


def inlay(m, a, path, d, w, mat, loop=False):
    fillet(m, [at(a,x,s,d) for x,s in path], [inside(a,x,s) for x,s in path],
           w, w*.72, mat, loop)


def gild_star(m, a, x, s, w, h, d=.016, count=4, mat='Gilt'):
    _,_,nr,nz = section(s)
    up = (-rad(a-x/section(s)[0])*nz+Z*nr)
    jewel(m, at(a,x,s,d), up, inside(a,x,s), w, h, .036, mat, count, .34)


def bed_anchor():
    """床帐吊链的上端，Blender 世界坐标，单位米。链顶插入吊环。"""
    return (0., -4.15, 23.135)


def vault():
    web = Batch('OctopartiteVault')
    # 连续内皮由肩部包住原墙内唇。外皮向外加厚并回到墙芯。
    top = acos((1.20+SHIFT)/A)
    skin = [(A*cos(t)-SHIFT, SPRING+B*sin(t)) for t in span(0.,top,44)]
    outer = [(A*cos(t)-SHIFT+.29*cos(t), SPRING+(B+.29)*sin(t))
             for t in span(top,0.,17)]
    profile = skin+outer
    ring(web, profile, ['Midnight']*44+['Ashlar']*(len(outer)+1), 192)
    web.emit()

    ribs = Batch('CompoundRibs')
    joints = ribs
    # 有凹槽、圆梗、斜切肩和鎏金中脊的主筋，向穹眼收窄。
    half = [(.244,-.067), (.244,.023), (.223,.054), (.18,.063),
            (.162,.084), (.153,.14), (.132,.152), (.106,.14),
            (.084,.157), (.072,.22), (.045,.255), (.017,.263)]
    section_rib = [(-u,v) for u,v in half]+half[::-1]
    face = ['Ashlar','Ivory','Ashlar','Walnut','Ashlar','Ivory','Ashlar',
            'Verdant','Ashlar','Marble','Ivory']
    stone = face+['Gilt']+face[::-1]+['Ashlar']
    for i in range(8):
        a = (i+.5)*STEP
        tang = rad(a-pi/2)
        def course(s, scale=1.):
            r,z,nr,nz = section(s)
            p, n = polar(a,r,z), -rad(a)*nr-Z*nz
            width = scale*(.50+.50*r/7.50)
            h = scale*(.72+.28*r/7.50)
            return [p+tang*(u*width)+n*(v*h) for u,v in section_rib]
        ribs.loft([course(s) for s in span(.08,8.96,42)], stone)
        for j,s in enumerate([.54,1.42,2.31,3.22,4.15,5.07,6.0,6.94,7.88]):
            # 隔皮的束带与石榫。束带绕过明面，背脊埋在拱腹内。
            wide = j in (0,4,8)
            w = .073 if wide else .018
            idx = (0,1,3,6,9,11,12,14,17,20,22,23)
            joints.loft([[p for k,p in enumerate(course(s+u*w,scale)) if k in idx]
                        for u,scale in ((-1,1.02),(-.60,1.14),(.6,1.14),(1,1.02))],
                        'Bronze' if wide else 'Basalt')
            if wide:
                h = .264*(.72+.28*section(s)[0]/7.5)
                gild_star(joints,a,0,s,.09,.145,h+.035,4,'Gilt')
    ribs.emit(34)


def dado(m):
    # 南门套外边约为 x=±1.15。端面落入门套，不在门口跨槛。
    p = [(7.545,12.991), (7.356,12.991), (7.356,13.066), (7.364,13.085),
         (7.392,13.102), (7.392,13.141), (7.427,13.164), (7.433,13.308),
         (7.42,13.321), (7.396,13.327), (7.384,13.34), (7.384,13.354),
         (7.399,13.368), (7.415,13.374), (7.415,13.39), (7.366,13.415),
         (7.358,13.421), (7.358,13.438), (7.373,13.45), (7.548,13.45)]
    mats = ['Basalt']*4+['Ashlar','Ashlar','Verdant','Verdant','Bronze',
            'Gilt','Gilt','Bronze','Bronze','Basalt','Marble','Marble',
            'Marble','Ivory','Ashlar','Ashlar']
    ring(m,p,mats,192,-NORTH+.152,NORTH*3-.152)


def leaves(m, base, a, z0, radius, h, length, w, mat):
    """石叶的正脊、两条凿槽与分瓣。近顶板处向外返卷，叶根埋入钟体。"""
    f, side = rad(a), rad(a+NORTH)
    shape = [(0,0,.34,.18),(.28,.087,.68,.31),(.49,.25,1.,.40),
             (.61,.376,.785,.41),(.754,.556,1.06,.47),(.885,.768,.79,.45),
             (.953,.973,.54,.345),(.856,1.115,.161,.167)]
    centers = [base+Z*(z0+h*z)+f*(radius+length*dr) for z,dr,_,_ in shape]
    sections = []
    for i, p in enumerate(centers):
        tangent = (centers[min(i+1,len(centers)-1)]-centers[max(0,i-1)]).normalized()
        out = side.cross(tangent).normalized()
        width,thick = shape[i][2:]
        sections.append([p+side*(w*width*u)+out*(w*thick*v)
                         for u,v in [(-1.,0),(-.77,.51),(-.42,.22),(-.144,.74),(0,1.),
                                     (.144,.74),(.42,.22),(.77,.51),(1.,0),(0,-.72)]])
    m.loft(sections,mat)
    return [row[4] for row in sections]


def volute(m, base, front, right, side):
    """从叶根向檐板外挑的石涡卷，背侧咬入钟体。沿螺线渐收，内圈不悬置铜件。"""
    pts = []
    for t in span(0.,1.,28):
        u = -2.26-1.3*tau*t
        r = .142*(1.-t)**1.18+.024
        depth = .244+.085*min(1.,t*3.)-.024*t
        pts.append(base+front*depth+right*(side*(.221+r*cos(u)))+Z*(5.715+r*sin(u)))
    rows = []
    # 檐下背石沿径向加深，内侧细线刻入正面。侧向切向来自卷线平面投影。
    for i,p in enumerate(pts):
        t = i/(len(pts)-1)
        across = (pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).cross(front).normalized()
        w = .049-.039*t
        rows.append([p+across*(x*w)+front*d for x,d in
                     ((-1.,-.116),(-1.,0),(-.75,.014),(-.44,.014),(-.28,.006),
                      (.42,.008),(.77,.018),(1.,.001),(1.,-.116))])
    m.loft(rows,['Ashlar','Ivory','Ivory','Ashlar','Marble','Ivory','Ivory','Ashlar','Ashlar'])
    turned(m,pts[-1]-front*.088,[(.022,0),(.024,.091),(.021,.103),(.012,.109)],
           'Ivory',12,front)


def springer(m, a):
    """起拱石从柱头顶板逐层过渡至束肋。两侧斜肩将副券落入同一石座。"""
    across = rad(a-NORTH)
    def block(z,w,nose):
        # 后缘藏入原闭合穹壳，正面的斜切榫肩与主筋交叠。
        return [polar(a,r,z)+across*(w*x) for x,r in
                ((-1.,7.556),(-1.,7.329),(-.82,nose+.079),(-.49,nose+.019),
                 (-.29,nose),(.29,nose),(.49,nose+.019),(.82,nose+.079),(1.,7.329),(1.,7.556))]
    m.loft([block(*q) for q in ((19.105,.325,7.046),(19.145,.368,7.034),
            (19.177,.368,7.049),(19.198,.343,7.079),(19.264,.307,7.127),
            (19.38,.279,7.173),(19.49,.245,7.216))],
           ['Ashlar','Ashlar','Marble','Ashlar','Ivory','Ashlar','Marble','Ashlar','Ashlar','Ashlar'])
    for sign in (-1,1):
        rows = []
        for z,u,w,r in ((19.14,.223,.085,7.164),(19.211,.239,.088,7.206),
                        (19.312,.274,.093,7.295),(19.421,.332,.083,7.373),
                        (19.533,.382,.061,7.411)):
            rows.append([polar(a,v,z)+across*(sign*(u+w*x)) for x,v in
                         ((-1.,7.524),(-1.,r+.031),(-.59,r),(.59,r),(1.,r+.031),(1.,7.524))])
        m.loft(rows,['Ashlar','Marble','Ivory','Marble','Ashlar','Ashlar'])


def columns():
    plinth = Batch('OpenPlinthAndBases')
    dado(plinth)
    shafts = bells = foliage = Batch('ClusteredPiersAndLeafCapitals')
    for i in range(8):
        a = STEP*(i+.5)
        front, right = -rad(a), rad(a-NORTH)
        # 两根柱均兼容灯龛翻面。避开半径 7.596 m 起的铜灯，又不碰灯前蜡烛。
        recessed = i in (4,7)
        base = polar(a,7.403 if recessed else 7.376,13.)
        turned(plinth,base,[(.32,-.008),(.32,.083),(.307,.10),(.293,.115),
                            (.293,.165),(.274,.19)],'Basalt',12,phase=a+pi/12)
        turned(plinth,base,[(.261,.18),(.277,.19),(.286,.211),(.283,.238),
                            (.268,.254),(.237,.265),(.219,.302),(.215,.327),
                            (.228,.344),(.255,.349),(.266,.37),(.266,.39),
                            (.254,.415),(.215,.43),(.205,.482)],'Ashlar',24)
        turned(plinth,base,[(.216,.309),(.224,.316),(.224,.327),(.215,.336)],
               'Bronze',24)
        # 收分柱心，两侧附柱与前面一道凸肋分别落在柱础的上圆盘上。
        turned(shafts,base,[(.183,.409),(.183,.493),(.174,.536),(.172,1.25),
                            (.164,3.95),(.15,5.16),(.157,5.275),(.173,5.36)],
               'Marble',28,phase=a)
        for side in (-1,0,1):
            off = base+right*(side*.158)+front*(.12 if not side else .045)
            size = .076 if side else .066
            turned(shafts,off,[(size*1.18,.411),(size*1.23,.49),(size,.555),
                               (size*.85,5.205),(size*1.12,5.292),(size*1.21,5.37)],
                   'Ashlar' if side else 'Verdant',14)
        for z in (.5, 5.225):
            turned(shafts,base,[(.209,z-.072),(.238,z-.039),(.248,z-.023),
                                (.248,z+.023),(.235,z+.038),(.209,z+.068)],
                   'Ashlar',24)
            turned(shafts,base,[(.247,z-.017),(.256,z-.010),(.256,z+.010),
                                (.247,z+.017)], 'Bronze',24)
        for k in (-1,0,1):
            f = rad(a+pi+.64*k)
            jewel(shafts,base+f*.251+Z*.50,Z,f,.043,.053,.023,'Gilt')
        # 钟体、颈圈、八方顶板。顶板上缘承接环楣和主筋。
        b = polar(a,7.365,13.)
        turned(bells,base,[(.21,5.26),(.244,5.31),(.255,5.34),
                           (.251,5.384),(.23,5.416),(.228,5.50),(.252,5.64),
                           (.303,5.76),(.342,5.83),(.351,5.92)],'Ashlar',24)
        turned(bells,base,[(.231,5.398),(.243,5.411),(.243,5.439),(.226,5.447)],
               'Gilt',24)
        turned(bells,b,[(.291,5.774),(.372,5.827),(.393,5.846),(.393,5.9),
                        (.375,5.916),(.36,5.926),(.354,6.0),(.406,6.048),
                        (.416,6.067),(.416,6.123),(.398,6.145)],'Ivory',12,phase=a+pi/12)
        turned(bells,b,[(.373,5.927),(.385,5.943),(.385,5.991),(.372,6.009)],
               'Walnut',12,phase=a+pi/12)
        for j in (-3,-2,-1,1,2,3):
            leaves(foliage,base,a+pi+j*pi/6,5.421,.212,.324,.126,.071,'Marble')
        for j in range(-3,3):
            leaves(foliage,base,a+pi+(j+.5)*pi/6,5.553,.218,.319,.176,.081,'Ivory')
        for side in (-1,1):
            volute(foliage,base,front,right,side)
        vein = leaves(foliage,base,a+pi,5.418,.226,.424,.166,.103,'Ivory')
        # 铜丝沿上行叶脊嵌入，在返卷之前收住，截面的朝向保持一致。
        fillet(foliage,vein[:6],[front]*6,.005,.006,'Bronze')
        jewel(foliage,b+front*.375+Z*5.958,Z,front,.082,.093,.036,'Gilt',8,.44)
        springer(bells,a)
    plinth.emit(35)
    shafts.emit(29)



def frieze():
    bed = braid = Batch('BraidedSpringingCornice')
    # 叠涩石檐托住连续深木雕楣，主肋落在檐顶。与实墙面沿用原起拱标高。
    profile = [(7.56,18.80),(7.423,18.80),(7.407,18.806),(7.407,18.82),
               (7.365,18.836),(7.351,18.841),(7.297,18.85),(7.286,18.86),
               (7.286,18.881),(7.348,18.905),(7.348,19.145),(7.310,19.153),
               (7.299,19.179),(7.299,19.23),(7.247,19.256),(7.238,19.29),
               (7.245,19.32),(7.281,19.327),(7.312,19.357),(7.387,19.378),
               (7.42,19.40),(7.575,19.4)]
    faces = ['Ashlar']*4+['Marble','Ivory','Bronze','Gilt','Ebony','Walnut',
             'Ebony','Bronze','Verdant','Ashlar','Marble','Ivory','Ivory',
             'Walnut','Gilt','Bronze','Ashlar','Ashlar']
    ring(bed, profile, faces, 176)
    for i in range(8):
        mid = i*STEP
        spread = STEP*.5-.049
        for j in range(19):
            a = mid+spread*(j-9)/9
            p = [(7.39,19.177),(7.292,19.177),(7.273,19.198),(7.264,19.245),(7.39,19.245)]
            ring(bed,p,'Ashlar',1,a-.009,a+.009)
        for direction in (-1,1):
            pts, normal = [], []
            for t in span(0,1,63):
                a = mid+spread*(2*t-1)
                wave = 9*pi*t
                pts.append(polar(a,7.32+.016*direction*cos(wave),19.027+.088*direction*sin(wave)))
                normal.append(-rad(a))
            fillet(braid,pts,normal,.016,.019,'Bronze' if direction == -1 else 'Gilt')
        for j in range(9):
            a = mid+2*spread*(j-4)/9
            jewel(braid,polar(a,7.339,19.027),Z,-rad(a),.098,.065,.025,
                  'Gilt' if j%2==0 else 'Bronze',4,.50)
    bed.emit(34)


# 八瓣共用一套拱肩和灰泥边界，不动图像和集成材质的 0.72 适配。
# x 为等高圆弧上的有符号长度，s 为穹顶母线弧长，以下尺寸均为米。
# 门内仰看南瓣时，画脚须越过连续檐口。留出承托，避免截断窄幅下缘。
PH = 4.03
PW = PH*.72
LOW = 1.20
HIGH = LOW+PH
MID = (LOW+HIGH)*.5
PAINT_D = .009
ARCH_S = 3.94
ARCH_RISE = 1.435
ARCH_TOP = ARCH_S+ARCH_RISE
# 中心均匀，券脚与肩角逐级加密。边缘几何和金线使用完全相同的节点。
_HALF = (0.,.082,.164,.246,.328,.410,.492,.574,.656,.738,.820,.888,.942,.977,.994,1.)
_U = tuple(-t for t in _HALF[:0:-1])+_HALF
_V = tuple(span(0,1,28))


def mural_xy(t, v):
    """把完整方域布到穹腹。中线以弧长计，拱矢主要消化在两肩，脚下浅收圆角。"""
    foot = .048*t*t + .157*(1-sqrt(1-.996*t**12))/(1-sqrt(.004))
    arch = .985*(1-sqrt(1-.976*t*t))/(1-sqrt(.024))
    s = LOW + PH*v + foot*(1-v)**3 - arch*v*v
    # 顺着上窄下宽的穹瓣轻收，部分抵消高处经向的剪切。画心不受横向压缩。
    half = PW*.5-.047*(s-MID)-.004*(s-MID)**2
    # 下翼随副券舒展。把增量分给两边，保持中部人物的比例。
    half += .036*max(MID-s,0.)**2*(.48+.52*t*t)
    return (half*t,s)


def mural_uv():
    """以一瓣实际曲面求调和坐标，八瓣共用。只在四边各锁一个分量，角点锁定。"""
    import numpy as np
    points = np.array([tuple(at(0,*mural_xy(t,v),PAINT_D)) for v in _V for t in _U])
    grid = np.arange(len(points)).reshape(len(_V),len(_U))
    lap = np.zeros((grid.size,grid.size))
    a,b,c,d = [q.ravel() for q in (grid[:-1,:-1],grid[:-1,1:],grid[1:,1:],grid[1:,:-1])]
    # 对两个三角剖分取平均，避免穹瓣左右偏向同一条对角线。
    for tri in ((a,b,c),(a,c,d),(a,b,d),(b,c,d)):
        for k in range(3):
            i,j = tri[k-2],tri[k-1]
            u,w = points[i]-points[tri[k]],points[j]-points[tri[k]]
            cot = (u*w).sum(axis=1)/np.linalg.norm(np.cross(u,w),axis=1)
            lap[i,i] += cot
            lap[j,j] += cot
            lap[i,j] -= cot
            lap[j,i] -= cot

    def axis(lo,hi):
        free = np.setdiff1d(grid,np.r_[lo,hi])
        val = np.zeros(grid.size)
        val[hi] = 1.
        val[free] = np.linalg.solve(lap[np.ix_(free,free)],-lap[np.ix_(free,hi)].sum(axis=1))
        return val.reshape(grid.shape)

    u,v = axis(grid[:,0],grid[:,-1]),axis(grid[0],grid[-1])
    # 余下两成取弧长参数，避免拱肩挤压画角，也使中线人物保持尺度。
    u = .80*u+.10*(1+np.asarray(_U))
    v = .80*v+.20*np.asarray(_V)[:,None]
    return np.stack((u,v),axis=-1).tolist()


def icon(m, a, index, coords):
    # 外观面只高出内壳 9 mm，背面埋入内壳 18 mm。弧面上没有独立底板。
    cols = len(_U)-1
    faces = ['Fresco%02d' % index]*cols+['Midnight']*(cols+2)
    rings, uv = [], []
    for v,line in zip(_V,coords):
        p = [mural_xy(t,v) for t in _U]
        rings.append([at(a,x,s,PAINT_D) for x,s in p]+
                     [at(a,x,s,-.018) for x,s in reversed(p)])
        uv.append(line+line[::-1])
    m.loft(rings,faces,uv=uv,cap='Midnight',paired=True)


def mural_edge():
    return ([mural_xy(t,0) for t in _U[:-1]]+
            [mural_xy(1,v) for v in _V[:-1]]+
            [mural_xy(t,1) for t in _U[:0:-1]]+
            [mural_xy(-1,v) for v in _V[:0:-1]])


def frame(m, a):
    # 灰泥由画面边沿羽化入群青。唯一一道旧金贴在灰泥小圆唇上，出挑小于 2 cm。
    profile = [(-.0015,-.012),(-.0015,.011),(.007,.014),(.023,.0155),
               (.034,.017),(.045,.009),(.050,-.012)]
    on_web(m,a,mural_edge(),0,profile,
           ['Plaster','Plaster','Plaster','Gilt','Bronze','Midnight','Midnight'],True)


def arch_x(s):
    # 拱券由主肋的两侧分出，至拱肩过渡到一整条椭圆弧。
    if s < ARCH_S:
        f = (ARCH_S-s)/(ARCH_S-.312)
        return 1.66+1.01*f*f
    q = (s-ARCH_S)/ARCH_RISE
    return 1.66*sqrt(max(0.,1.-q*q))


def archivolt(m, a):
    # 不另立方框和横枋。两侧肋脚从檐顶进石，在拱肩与券顶连续过渡。
    ss = span(.312,ARCH_S,18)[:-1]+[ARCH_S+ARCH_RISE*sin(t)
                                   for t in span(0,NORTH,15)[:-1]]
    path = [(-arch_x(s),s) for s in ss]+[(0,ARCH_TOP)]+[(arch_x(s),s) for s in reversed(ss)]
    profile = [(-.075,-.038),(-.075,.013),(-.061,.024),(-.043,.031),
               (-.033,.051),(-.014,.062),(.007,.063),(.023,.051),
               (.034,.029),(.055,.023),(.063,.012),(.063,-.035)]
    on_web(m,a,path,0,profile,['Ashlar','Ashlar','Ashlar','Ivory','Ivory','Marble',
           'Ivory','Ashlar','Bronze','Gilt','Ashlar','Ashlar'])
    # 收窄的券顶石咬入原八枚吊座，接缝两侧保留一线阴影。
    m.loft([[at(a,x*w,s,d) for x,d in
             ((-1,-.031),(-1,.029),(-.72,.058),(0,.084),(.72,.058),(1,.029),(1,-.031))]
             for s,w in ((ARCH_TOP-.06,.077),(ARCH_TOP+.041,.104),
                         (5.514,.125),(5.62,.099))],
           ['Ashlar','Ivory','Marble','Marble','Ivory','Ashlar','Ashlar'])


def paintings():
    frames = Batch('RebatedFrames')
    arches = Batch('QuatrefoilTiercerons')
    coords = mural_uv()
    for group in range(2):
        panels = Batch('Murals'+('NorthEast' if not group else 'SouthWest'))
        for k in range(4):
            i = group*4+k
            a = NORTH-STEP*i
            icon(panels,a,i+1,coords)
            frame(frames,a)
            archivolt(arches,a)
        panels.emit(32)
    frames.emit(35)
    arches.emit(34)



# 每瓣一幅星图。位置以局部米记录，刻线在星点下通过，端点留埋深。
CHARTS = (
    [(-.92,6.31),(-.62,6.84),(-.16,6.68),(.36,7.04),(.73,6.64),(.26,6.40),(-.16,6.68)],
    [(-.87,6.97),(-.62,6.54),(-.26,7.04),(.08,6.44),(.57,6.96),(.87,6.42)],
    [(-.82,6.86),(-.37,6.30),(.18,6.66),(.76,6.38),(.52,6.89),(.08,7.21),(-.37,7.08),(-.82,6.86)],
    [(-.83,6.45),(-.46,6.47),(-.21,6.76),(.18,7.12),(.71,6.98),(.57,6.55),(.30,6.26),(-.21,6.76)],
    [(-.98,6.47),(-.48,6.40),(-.24,6.74),(.19,6.81),(.36,7.14),(.74,6.77),(.41,6.44),(.19,6.81)],
    [(-.84,6.80),(-.49,7.16),(.16,7.03),(.04,6.42),(.61,6.57),(.92,6.38)],
    [(-.95,6.40),(-.47,6.99),(.05,6.61),(.31,7.14),(.67,6.58),(.40,6.24),(.05,6.61)],
    [(-.96,6.61),(-.46,6.43),(-.29,7.10),(.29,6.88),(.51,6.46),(.86,6.88)],
)


def star_parallel(m, s, w, mat):
    profile = []
    for shift,d in [(-w,-.014),(-w,.011),(0,.026),(w,.011),(w,-.014)]:
        r,z,nr,nz = section(s+shift)
        profile.append((r-nr*d,z-nz*d))
    ring(m,profile,mat,112)


def map_stars():
    m = Batch('StellarCartography')
    seeds = m
    for s,w in [(6.105,.015),(7.362,.023),(7.75,.014),(8.12,.026)]:
        star_parallel(m,s,w,'Gilt' if w > .014 else 'Bronze')
    for i, chart in enumerate(CHARTS):
        a = NORTH-i*STEP
        for p,q in zip(chart,chart[1:]):
            line = [(p[0]*(1-t)+q[0]*t,p[1]*(1-t)+q[1]*t) for t in (0,.5,1)]
            inlay(m,a,line,.008,.0115,'Gilt')
        for k,(x,s) in enumerate(dict.fromkeys(chart)):
            major = k in (1,4)
            size = .115 if major else .070
            gild_star(m,a,x,s,size,size*1.19,.019,8 if major else 4,'BrightGold')
        # 留出画边负空间。大星只落在副券与主肋之间，避开金线和吊座。
        for side in (-1,1):
            for s in (2.35,4.94):
                x = .5*(arch_x(s)+section(s)[0]*STEP*.5-.135)
                gild_star(m,a,side*x,s,.099,.162,.016,8)
        for k in range(-3,4):
            w = .119 if not k else .062
            gild_star(m,a,k*.22,7.558,w,w*1.28,.016,8 if not k else 4)
        gild_star(m,a,0,7.953,.193,.14,.018,8,'BrightGold')
        rng = Random(6351+i)
        accepted = []
        for _ in range(225):
            if len(accepted) >= 17:
                break
            s = rng.uniform(.73,6.02)
            inner = arch_x(s)+.206 if s < ARCH_TOP else .56
            outer = section(s)[0]*STEP*.5-.31
            if outer < inner:
                continue
            x = rng.choice((-1,1))*rng.uniform(inner,outer)
            if any(hypot(x-xx,s-ss) < .183 for xx,ss in accepted):
                continue
            if min(abs(s-ss) for ss in (2.35,4.94)) < .24:
                continue
            if s > 5.16 and (x/1.88)**2+((s-ARCH_S)/1.63)**2 < 1:
                continue
            accepted.append((x,s))
            size = rng.uniform(.023,.052)
            gild_star(seeds,a,x,s,size,size*1.24,.012,4,'Gilt')
    suspension(m)
    m.emit(33)


def suspension(m):
    # 每片穹腹的尖拱尽端均嵌一朵倒垂花。北瓣的竖向锚栓与床中心同轴。
    for i in range(8):
        a = NORTH-i*STEP
        seat = polar(a,4.35,23.47)
        turned(m,seat,[(.069,-.215),(.113,-.198),(.147,-.16),(.168,-.12),
                       (.211,-.097),(.227,-.064),(.213,.068),(.147,.132)],
               'Bronze',20)
        jewel(m,seat-Z*.133,rad(a),-Z,.262,.271,.061,'Gilt',8,.64)
        turned(m,seat,[(.048,-.254),(.078,-.233),(.091,-.206),(.078,-.182)],
               'Gilt',16)
    anchor = V(bed_anchor())
    turned(m,anchor,[(.022,.033),(.031,.045),(.032,.093),(.054,.122)],
           'Bronze',14)
    loop = [anchor+V((.043*cos(t),0,.043*sin(t))) for t in (j*tau/24 for j in range(24))]
    sweep(m,loop,[V((0,-1,0))]*24,[(.011*cos(u*tau/8),.011*sin(u*tau/8)) for u in range(8)],'Bronze',True)



GLASS_Z = 24.790


def collar():
    m = Batch('OculusDrum')
    # 按内切圆锁净空，孔壁对面垂直距离不小于 2.08 m。
    n = 144
    r0 = EYE/cos(pi/n)
    profile = [(r0+.013,24.715),(r0+.013,24.41),(1.062,24.378),(1.095,24.365),
               (1.13,24.320),(1.13,24.277),(1.156,24.249),(1.207,24.234),
               (1.232,24.24),(1.255,24.26),(1.386,24.29),(1.425,24.263),
               (1.478,24.263),(1.496,24.287),(1.504,24.33),(1.624,24.37),
               (1.657,24.425),(1.65,24.57),(1.54,24.661),(1.486,24.866),
               (1.437,24.971),(1.301,24.971),(1.229,24.926),(1.086,24.926),
               (r0+.015,24.873),(r0+.015,24.818),(1.108,24.815),(1.108,24.765),
               (r0+.013,24.765)]
    materials = ['Midnight','Bronze','Gilt','Ivory','Ashlar','Bronze','Gilt',
                 'Bronze','Walnut','Verdant','Bronze','Gilt','Bronze','Ashlar',
                 'Ivory','Ashlar','Ashlar','Ashlar','Ashlar','Ashlar','Ashlar',
                 'Bronze','Bronze','Bronze','Iron','Iron','Iron','Iron','Bronze']
    ring(m,profile,materials,n)
    # 上下两圈铜框把玻璃压在石座内槽。
    ring(m,[(r0,24.757),(r0,24.794),(1.10,24.795),(1.10,24.755)],'Bronze',n)
    ring(m,[(r0,24.810),(r0,24.833),(1.10,24.833),(1.10,24.809)],'Iron',n)
    dial = m
    for i in range(12):
        a = tau*i/12
        # 四方大星，其余小星。月井地栅采用相同的正东起分与间隔。
        boss = polar(a,1.313,24.263)
        jewel(dial,boss,rad(a),-Z,.146 if i%3==0 else .105,.103,.052,
              'Gilt',8 if i%3==0 else 4,.45)
        turned(dial,boss,[(.036,.036),(.031,.061),(.018,.078)],'Gilt',8,-Z)
        for k in range(1,10):
            t = a+k*tau/120
            w = .011 if k != 5 else .019
            v = .038 if k != 5 else .066
            ring(dial,[(1.321-v,24.248),(1.321+v,24.26),
                       (1.321+v,24.301),(1.321-v,24.297)],'Bronze' if k != 5 else 'Gilt',1,t-w,t+w)
        # 内壁铜箍的轴向龙骨，内缘与井光相切。
        ring(dial,[(r0,24.412),(1.071,24.412),(1.071,24.742),(r0,24.742)],
             'Gilt',1,a-.018,a+.018)
    dial.emit(34)


def skylight():
    collar()
    # 连续实心玻璃，玻璃背面、侧边都收进铜制企口，无独立天空面。
    m = Batch('OculusGlass')
    rr = 1.083
    turned(m,ORIGIN,[(rr,GLASS_Z),(rr,GLASS_Z+.024)],'Oculus',144)
    glass = m.emit(32)
    for l in glass.data.loops:
        v = glass.data.vertices[l.vertex_index].co
        glass.data.uv_layers[0].data[l.index].uv = (.5+v.x/(2*rr),.5-(v.y-CY)/(2*rr))

    lead = Batch('RoseLeadwork')
    z = GLASS_Z
    # 两道旧金薄唇正对 Glass.shader 彩绘玻璃的蜜色圈，内盘对应地栅 .52/.60。
    for r,w in ((.552,.025),(.865,.0095),(.946,.0105)):
        ring(lead,[(r-w,z+.004),(r-w,z-.019),(r-w*.55,z-.035),
                   (r+w*.55,z-.035),(r+w,z-.019),(r+w,z+.004)],
             ['Iron','Bronze','Gilt','Bronze','Iron','Iron'],96)
    for i in range(12):
        a = i*tau/12
        # 辐条下包铜条，铅芯铆入内外两道圈。
        spoke = [polar(a,r,z-.023) for r in (.543,1.057)]
        sweep(lead,spoke,[-Z]*2,[(-.017,-.026),(-.017,.014),(-.011,.023),
                                  (.011,.023),(.017,.014),(.017,-.026)],
              ['Iron','Bronze','Gilt','Bronze','Iron','Iron'])
        t = a+tau/24
        for hand in (-1,1):
            curve = [polar(t,.557+.487*u,z-.011)+rad(t+NORTH)*(hand*.127*sin(pi*u)**.79)
                     for u in span(0,1,14)]
            fillet(lead,curve,[-Z]*15,.012,.016,'Iron')
        for r in (.552,.866,1.013):
            turned(lead,polar(a,r,z-.031),[(.029,0),(.029,.016),(.018,.03)],
                   'Bronze' if r == .866 else 'Gilt',8,-Z)
        jewel(lead,polar(t,.774,z-.017),rad(t),-Z,.040,.079,.029,'Bronze',4,.55)
    # 莫比乌斯环的前后两股在交点错层，实体嵌边连续，东西两端焊接内盘。
    knot = lead
    path = []
    for t in (tau*i/112 for i in range(112)):
        f = 1+sin(t)**2
        path.append(V((.51*cos(t)/f,CY+.585*sin(t)*cos(t)/f,
                       z-.083-.035*sin(t)**3)))
    shape = [(-.036,-.010),(-.033,.010),(-.022,.018),(-.014,.016),
             (0,.011),(.014,.016),(.022,.018),(.033,.010),(.036,-.010),(0,-.018)]
    sweep(knot,path,[-Z]*len(path),shape,
          ['Iron','Gilt','BrightGold','Bronze','Bronze','BrightGold','Gilt','Iron','Iron','Iron'],True)
    for hand in (-1,1):
        pos = V((hand*.529,CY,z))
        turned(knot,pos,[(.035,.016),(.046,.052),(.046,.083),(.028,.105)],'Bronze',12,-Z)
        jewel(knot,pos-Z*.1,rad(0),-Z,.035,.035,.026,'Gilt',4,.5)
    knot.emit(34)



def check_cover(objects):
    """独立检查窗盘，再从室内五处向起拱圆盘发射射线。排除装饰件遮漏的假阳性。"""
    from mathutils.bvhtree import BVHTree

    def solid(names):
        pts, faces = [], []
        for ob in objects:
            if ob.name[6:] not in names:
                continue
            first = len(pts)
            pts.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
            faces.extend(tuple(first+k for k in f.vertices) for f in ob.data.polygons)
        return BVHTree.FromPolygons(pts, faces)

    roof = solid({'OctopartiteVault', 'OculusDrum', 'OculusGlass'})
    glass = solid({'OculusGlass'})
    for pos in [(0,CY,14.62),(0,-4.15,14.93),(0,-15.38,14.62),
                (7.01,CY,14.62),(2.22,-13.42,14.62)]:
        eye = V(pos)
        for i in range(180):
            a = (i+.001)*tau/180
            for j in range(35):
                q = polar(a,7.455*(j+.037)/35,SPRING+.015)
                p,n,_,_ = roof.ray_cast(eye,(q-eye).normalized())
                assert p is not None and n.dot(eye-p)>0, (pos, q, 'open vault')
    for i in range(282):
        for j in range(8):
            q = polar(i*tau/282,EYE*(1-j/8),24.65)
            p,n,_,_ = glass.ray_cast(q,Z)
            assert p is not None and abs(p.z-GLASS_Z)<.00001 and n.z<-.99, q


def self_check(objects):
    """交付前同时核面朝向、拓扑、八张画的独立 UV 以及世界坐标。"""
    total, slots = 0, 0
    area = {'Fresco%02d' % k: 0. for k in range(1,9)}
    oculus = []
    assert 10 <= len(objects) <= 60
    for o in objects:
        assert re.fullmatch(r'R01_S_[A-Za-z0-9_]+',o.name) and len(o.name) <= 55, o.name
        assert o.type == 'MESH' and not o.parent and not o.modifiers and min(o.scale) > 0
        me = o.data
        names = [m.name for m in me.materials]
        assert 0 < len(names) <= 8 and set(names) <= COLORS.keys(), (o.name,names)
        slots += len(names)
        me.calc_loop_triangles()
        assert len(me.polygons) and min(t.area for t in me.loop_triangles) > 1.e-10, o.name
        total += len(me.loop_triangles)
        assert all(f.normal.length > .999 and f.area > 1.e-10 for f in me.polygons), o.name
        bm = bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), o.name
        assert bm.calc_volume(signed=True) > 0, o.name
        bm.free()
        for v in me.vertices:
            x,y,z = o.matrix_world @ v.co
            assert all(map(isfinite,(x,y,z))) and 12.98 < z < 25.0 and hypot(x,y-CY)<7.99
            if z < 18.46:
                assert hypot(x,y-CY) > 7.00
        if 'Oculus' in names:
            assert names == ['Oculus']
            oculus.append(o)
            assert abs(o.dimensions.x-2.166)<.001 and abs(o.dimensions.y-2.166)<.001
        if not area.keys() & set(names):
            continue
        uv = me.uv_layers[0].data
        for f in me.polygons:
            slot = names[f.material_index]
            if slot not in area:
                continue
            assert f.normal.dot(ORIGIN+Z*16-f.center)>0, (slot, 'backfacing')
            idx = list(f.loop_indices)
            q = [uv[j].uv for j in idx]
            assert all(0 <= val <= 1 for xy in q for val in xy)
            for j,k in zip(idx,idx[1:]+idx[:1]):
                da,db = uv[j].uv,uv[k].uv
                area[slot] += .5*(da.x*db.y-da.y*db.x)
        # 拱弧网格的边不再平行于 UV 轴，逐三角形检查实际 U/V 切向及正向雅可比。
        for tri in me.loop_triangles:
            if names[tri.material_index] not in area:
                continue
            q0,q1,q2 = [uv[k].uv for k in tri.loops]
            p0,p1,p2 = [me.vertices[k].co for k in tri.vertices]
            a,b = q1-q0,q2-q0
            assert a.x*b.y-b.x*a.y > 1e-7, (o.name,'folded UV')
            right = (p1-p0)*b.y-(p2-p0)*a.y
            up = (p2-p0)*a.x-(p1-p0)*b.x
            assert up.z>0 and right.dot((p0-ORIGIN).cross(Z))>0, (o.name,'reversed image')
    assert all(abs(value-1.)<1.e-5 for value in area.values()), area
    assert len(oculus)==1 and 0 < total <= 242000, (len(oculus),total)
    check_cover(objects)
    print('R01 vault OK |',len(objects),'objects |',total,'triangles |',slots,
          'material slots | 8 inward full UVs | bed anchor',bed_anchor())


def build():
    """总装入口。由调用方提供空场景，不改场景设置，不触发保存或导出。"""
    scene = bpy.context.scene
    assert not scene.objects[:], 'R01 requires an empty scene'
    vault()
    columns()
    frieze()
    paintings()
    map_stars()
    skylight()
    bpy.context.view_layer.update()
    self_check(list(scene.objects))
