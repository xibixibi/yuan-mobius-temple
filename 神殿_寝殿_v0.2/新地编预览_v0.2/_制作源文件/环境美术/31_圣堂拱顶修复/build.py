"""R06 · 31 高窗承拱石与侧廊拱背接缝。无删除、无场景依赖。

坐标采用原图纸的 Blender 米制。左、右手拱肩均显式建模，所有网格均为正尺度。
半跨为 3.25 m。局部 u 沿墙指向北，x 是距中轴的绝对距离，z 是世界标高。
"""
import re
from math import sin, cos, acos, sqrt, isfinite, radians, floor
import bpy
import bmesh
from mathutils import Vector

BAYS = tuple(-82.25-6.5*i for i in range(6))
HALF = 3.25
SPRING = 20.50               # 中殿附柱顶 19.60，直段再升 0.90
SHIFT = (4.4**2-HALF**2)/(2*HALF)
RADIUS = SHIFT+HALF
T_END = acos((SHIFT+.285)/(RADIUS-.285))
PALETTE = {
    'Ashlar': (.416,.367,.312), 'Ivory': (.606,.551,.458),
    'Bronze': (.232,.105,.043), 'Verdant': (.040,.076,.063)
}


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*PALETTE[name],1)
    return m


class CutStone:
    """按闭合截面切出一块块石料。每个截面首尾共边，端部封口。"""
    def __init__(self):
        self.coords, self.faces, self.mats = [], [], []
        self.slots = {}

    def cut(self, rows, surface):
        n = len(rows[0])
        assert len(rows) >= 2 and all(len(row)==n for row in rows)
        edges = [surface]*n if isinstance(surface,str) else surface
        assert len(edges)==n
        indices = [self.slots.setdefault(s,len(self.slots)) for s in edges]
        first, begin = len(self.coords), len(self.faces)
        self.coords.extend(Vector(p) for row in rows for p in row)
        for i in range(len(rows)-1):
            a = first+i*n
            for j in range(n):
                k = (j+1)%n
                self.faces.append((a+j,a+k,a+n+k,a+n+j))
                self.mats.append(indices[j])
        self.faces.append(tuple(range(first+n-1,first-1,-1)))
        self.faces.append(tuple(range(len(self.coords)-n,len(self.coords))))
        self.mats.extend([indices[0]]*2)
        # 各向翻转均按有向体积纠正绕序，端盖也参与计算。
        p = self.coords[first]
        v = [x-p for x in self.coords[first:]]
        vol = 0.
        for face in self.faces[begin:]:
            a,b,*other = face
            for c in other:
                vol += v[a-first].dot(v[b-first].cross(v[c-first]))
                b = c
        assert abs(vol)>1.e-10
        if vol < 0:
            for i in range(begin,len(self.faces)):
                self.faces[i] = self.faces[i][::-1]

    def mesh(self,name):
        me = bpy.data.meshes.new('R06_31_'+name)
        me.from_pydata(self.coords,[],self.faces)
        for slot in self.slots:
            me.materials.append(material(slot))
        me.polygons.foreach_set('material_index',self.mats)
        me.update()
        assert not me.validate(verbose=True)
        me.shade_smooth()
        me.set_sharp_from_angle(angle=radians(31))
        # 材质走世界坐标，仍保留按米投影的 UV0 以便另行贴图。
        uv = me.uv_layers.new(name='UVMap',do_init=False)
        coords = []
        for f in me.polygons:
            k = max(range(3),key=lambda i:abs(f.normal[i]))
            for j in f.vertices:
                p = self.coords[j]
                coords.extend((p[(k+1)%3],p[(k+2)%3]))
        uv.data.foreach_set('uv',coords)
        me.update()
        return me


def place(mesh,name,y=0.):
    obj = bpy.data.objects.new('R06_S_'+name,mesh)
    obj.location.y = y
    bpy.context.scene.collection.objects.link(obj)
    return obj


def bearing():
    """十二处承拱石。底部压入原墙，外缘越过穹背，前端吃进壁肋。"""
    stone = CutStone()
    for side in (-1,1):
        for y in BAYS:
            rows = []
            for j in range(-6,7):
                u = j*.165
                def z(h):
                    return SPRING+sqrt((RADIUS+h)**2-(abs(u)+SHIFT)**2)
                # 原墙 x=5.18..6.02，顶 24.60。高处沿原两圆心加厚，
                # 顶石进墙最少 116 mm，深 842 mm，底缘在楔石之后。
                rows.append([(side*x,y+u,z(h)) for x,h in [
                    (5.163,-.399),(6.005,-.399),(6.005,.167),
                    (5.930,.233),(5.187,.233),(5.163,.169)]])
            stone.cut(rows,'Ashlar')
    return stone.mesh('WallHeadSaddles')


def aisle_curve():
    """用底图原步骤复算侧廊穹腹的边线：18 段二心拱按弧长再取 14 段。"""
    c = (3.6**2-HALF**2)/(2*HALF)
    r = HALF+c
    theta = acos(c/r)
    arc = [(c-r*cos(theta*i/18),14.2+r*sin(theta*i/18)) for i in range(19)]
    lower = []
    for k in range(14):
        t = 18*k/14
        i = floor(t)
        lower.append(tuple(a+(b-a)*(t-i) for a,b in zip(arc[i],arc[i+1])))
    return lower+[(0.,17.8)]+[(-u,z) for u,z in reversed(lower)]


def aisle_haunch(side):
    """连拱墙背与侧廊拱腹咬合。保留内侧连拱净洞及 02 组石楔和附柱。"""
    stone = CutStone()
    rows = []
    curve = aisle_curve()
    # 六跨共用交界截面，避免邻跨在同一平面上各留一张端盖。
    for y in reversed(BAYS):
        for u,z in curve[1 if rows else 0:]:
            # 中殿墙背 x=6.02，拱顶起自 6.04。铲背向上加厚至超过
            # 17.95 m 的原连拱顶，窄端仍嵌入原壁肋，底面留双斜口。
            rows.append([(side*x,y+u,z+dz) for x,dz in [
                (5.983,-.045),(6.018,-.068),(6.075,-.068),
                (6.123,-.018),(6.123,.167),(6.063,.343),(5.983,.343)]])
    stone.cut(rows,'Ashlar')
    return stone.mesh('AisleHeel'+('East' if side>0 else 'West'))


def formeret(moulding,south_end=False):
    """壁肋下的第二道退台。每半拱八块收口楔石，沿圆心放射切缝。"""
    stones = CutStone()
    for side in (-1,1):
        for hand in (-1,1):
            def point(x,h,t):
                return (side*x,hand*((RADIUS+h)*cos(t)-SHIFT),SPRING+(RADIUS+h)*sin(t))
            def foot(x,z):
                # 南端大玫瑰窗外券从端墙转入 400 mm。末跨两根直脚斜切，
                # 沿原券背斜率留 10 mm 灰缝，后榫仍收在墙内。
                if south_end and hand<0:
                    return 20.067-4.04*(x-5.089)
                return z
            # 0.90 米直脚在原附柱顶上起拱。向墙里回埋，不接触窗套。
            section = [(5.206,-.152),(5.132,-.152),(5.113,-.182),
                       (5.113,-.308),(5.128,-.336),(5.206,-.336)]
            stones.cut([[(side*x,hand*(HALF+h),foot(x,19.574)) for x,h in section],
                        [(side*x,hand*(HALF+h),20.496) for x,h in section]],'Ashlar')
            # 底口凸圆梗和凹槽连续，楔石之间为真实 6 mm 砌缝。
            lip = [(5.194,-.328),(5.132,-.328),(5.097,-.342),
                   (5.089,-.358),(5.101,-.379),(5.124,-.389),(5.194,-.389)]
            rows = [[(side*x,hand*(HALF+h),foot(x,19.587)) for x,h in lip]]
            rows.extend([[point(x,h,j*T_END/24) for x,h in lip] for j in range(25)])
            moulding.cut(rows,['Ashlar','Ashlar','Ivory','Ivory','Ivory','Ashlar','Ashlar'])
            for i in range(8):
                a,b = i*T_END/8+.00069,(i+1)*T_END/8-.00069
                steps = [(a,.012),(a+.0026,0.),((a+b)/2,0.),(b-.0026,0.),(b,.012)]
                stone = [[point(x+(inset if x<5.17 else 0),h,t)
                          for x,h in section] for t,inset in steps]
                stones.cut(stone,'Ashlar')
    return stones.mesh('RebatedFormerets'+('South' if south_end else ''))


def keyblocks(stone,south_end=False):
    """在两圆心接缝处做楔形锁石和凿出的三叶纹。"""
    for side in (-1,1):
        def slab(z,w,x):
            return [(side*d,w*t,z) for d,t in [
                (5.213,-1),(5.213,1),(x+.022,1),(x,.91),(x,-.91),(x+.022,-1)]]
        stone.cut([slab(z,w,x) for z,w,x in [
            (24.181,.105,5.116),(24.208,.169,5.080),(24.249,.234,5.068),
            (24.302,.275,5.068),(24.341,.286,5.086),(24.613,.375,5.086),
            (24.679,.374,5.106),(24.739,.318,5.143)]],'Ashlar')
        # 肋脚在石锁下汇合，榫头下口斜切，侧面接住连续凸圆线脚。
        stone.cut([slab(z,w,x) for z,w,x in [
            (24.255,.242,5.069),(24.278,.262,5.050),
            (24.305,.293,5.050),(24.333,.304,5.079)]],'Ivory')
        for hand in (-1,0,1):
            rows = []
            for h,u,w,d in [(0,.041,.011,.021),(.28,.072,.039,.036),
                            (.61,.129,.051,.055),(.79,.174,.032,.068),
                            (1.,.206,.004,.013)]:
                z = 24.334+h*(.286 if hand==0 else .196)
                rows.append([(side*(5.094-d*k),hand*u+w*j,z)
                             for j,k in [(-1,0),(-.76,.54),(0,1),(.76,.54),(1,0),(0,-.54)]])
            stone.cut(rows,'Ivory')
        # 叶根压入一道小铜花钉，放在石面后部的榫段不外露。
        stone.cut([[(side*x,k*w,24.34+j*h) for k,j in
                    [(0,-1),(.62,-.4),(1,0),(.62,.4),(0,1),(-.62,.4),(-1,0),(-.62,-.4)]]
                   for x,w,h in [(5.112,.038,.052),(5.047,.038,.052),(5.032,.012,.019)]],
                  'Bronze')
    return stone.mesh('TrefoilKeys'+('South' if south_end else ''))


def check(objects):
    seen = set()
    tris = slots = 0
    for ob in objects:
        assert re.fullmatch('R06_S_[A-Za-z0-9]+',ob.name) and len(ob.name)<=55
        assert ob.type=='MESH' and not ob.parent and not ob.modifiers and min(ob.scale)>0
        me = ob.data
        count = len(me.loop_triangles)
        assert 0<count<2800 and 0<len(me.materials)<=8, (ob.name,count)
        assert all(m.name in PALETTE for m in me.materials)
        tris += count
        slots += len(me.materials)
        for v in me.vertices:
            x,y,z = ob.matrix_world@v.co
            assert all(map(isfinite,(x,y,z)))
            assert -118.001<=y<=-78.999 and 5.02<abs(x)<6.13 and 14.12<z<25.20, (x,y,z)
        if me in seen:
            continue
        seen.add(me)
        assert all(t.area>1.e-10 for t in me.loop_triangles)
        assert all(f.normal.length>.999 for f in me.polygons)
        bm = bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        assert bm.calc_volume(signed=True)>0
        bm.free()
    print('R06/31',len(objects),'objects',len(seen),'unique meshes',tris,'triangles',slots,'slots')


def build():
    assert len(bpy.context.scene.objects)==0, 'An empty scene is required'
    parts = [place(bearing(),'WallHeadSaddles')]
    for side,label in [(-1,'West'),(1,'East')]:
        parts.append(place(aisle_haunch(side),'AisleHeel'+label))
    moulding = CutStone()
    arch = formeret(moulding)
    key = keyblocks(moulding)
    for i,y in enumerate(BAYS,1):
        if i==len(BAYS):
            moulding = CutStone()
            arch = formeret(moulding,south_end=True)
            key = keyblocks(moulding,south_end=True)
        parts.append(place(arch,'RebatedFormerets%02d'%i,y))
        parts.append(place(key,'TrefoilKeys%02d'%i,y))
    bpy.context.view_layer.update()
    check(parts)
