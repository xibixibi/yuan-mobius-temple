"""50 | 授课厅与奉献库。仅正面世界模型。米，Z 向上，+Y 向北。"""
import math
from math import cos, sin, pi, hypot, radians, sqrt
from random import Random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

O,W,H,E,L,D = 'Oak','Walnut','Honey','Ebony','Leather','Bark'
G,B,T,I = 'Gilt','Brass','Bronze','Iron'
P,F,K,V,Q = 'Parchment','Linen','Ink','Wine','Cord'
PALETTE = {O:(.158,.063,.028), W:(.072,.024,.015), G:(.51,.266,.073), V:(.215,.017,.025),
           H:(.31,.145,.050), P:(.64,.43,.23), Q:(.39,.205,.078), 'Scarlet':(.37,.03,.023),
           E:(.038,.023,.018),L:(.18,.063,.038),D:(.23,.1,.046),B:(.54,.28,.07),T:(.26,.122,.046),
           K:(.022,.022,.024),F:(.57,.46,.324), I:(.07,.068,.056),'Indigo':(.02,.034,.095),
           'Ashlar':(.315,.259,.224),'Ivory':(.59,.5,.44),'Earth':(.32,.115,.063),
           'Pearl':(.77,.72,.59),'Basalt':(.056,.054,.053),'Copper':(.43,.136,.059)}
TAU = pi*2
def X(u,v,h): return h,u,v
def Y(u,v,h): return u,h,v
def z_plane(u,v,h): return u,v,h
Z=z_plane

def rect(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


def circle(u,v,r,n=16,sy=1.):
    return [(u+cos(i*2*pi/n)*r,v+sin(i*2*pi/n)*r*sy) for i in range(n)]


def curves(*pieces):
    """逐段三次 Bézier，平直段只保留端点。"""
    line=[pieces[0]]
    for p in pieces[1:]:
        if len(p)==2:
            line.append(p)
            continue
        a,b,c,d,n=line[-1],*p
        for j in range(1,n+1):
            t=j/n
            line.append(tuple((1-t)**3*a[k]+3*t*(1-t)**2*b[k]+3*t*t*(1-t)*c[k]+t**3*d[k] for k in range(2)))
    return line


def pointed(cx,base,w,rise,n=7):
    """两圆心拱，拱脚处切线竖直。"""
    rad=(w*w+rise*rise)/(2*w)
    ang=math.atan2(rise,rad-w)
    half=[(cx-w+rad*(1-cos(ang*i/n)),base+rad*sin(ang*i/n)) for i in range(n+1)]
    return half+[(2*cx-x,y) for x,y in reversed(half[:-1])]


def normals(loop,closed):
    ns=[]
    for (x,y),(u,v) in zip(loop,loop[1:]+loop[:1] if closed else loop[1:]):
        d=hypot(x-u,y-v)
        ns.append(((y-v)/d,(u-x)/d))
    if not closed:
        ns=[ns[0]]+ns+[ns[-1]]
    bis=[]
    for a,b in zip(ns[-1:]+ns[:-1] if closed else ns,ns if closed else ns[1:]):
        d=max(.45,1+a[0]*b[0]+a[1]*b[1])
        bis.append(((a[0]+b[0])/d,(a[1]+b[1])/d))
    return bis


class Carver:
    """各零件闭合，藏在木料内的榫、压条和止口允许实体嵌接。"""
    def __init__(self):
        self.v=[]
        self.f=[]
        self.slots=[]
        self.index=[]

    def shell(self,mat,rings,closed=False):
        n=len(rings[0])
        k=len(self.v)
        first=len(self.f)
        for line in rings:
            self.v.extend(line)
        for t in range(len(rings) if closed else len(rings)-1):
            a=k+t*n
            b=k+((t+1)%len(rings))*n
            self.f.extend((a+i,a+(i+1)%n,b+(i+1)%n,b+i) for i in range(n))
        if not closed:
            self.f.extend([tuple(range(k+n-1,k-1,-1)),tuple(range(b,b+n))])
        if mat not in self.slots:
            self.slots.append(mat)
        self.index.extend([self.slots.index(mat)]*(len(self.f)-first))

    def slab(self,mat,plane,outline,h0,h1,b=0):
        if b:
            area=sum(x*v-u*y for (x,y),(u,v) in zip(outline,outline[1:]+outline[:1]))
            ns=normals(outline,True)
            b=math.copysign(b,area)
            def rim(h,w):
                return [plane(x+nx*w,y+ny*w,h) for (x,y),(nx,ny) in zip(outline,ns)]
            rings=[rim(h0,b),rim(h0+abs(b),0),rim(h1-abs(b),0),rim(h1,b)]
        else:
            rings=[[plane(x,y,h) for x,y in outline] for h in (h0,h1)]
        self.shell(mat,rings)

    def block(self,mat,x0,x1,y0,y1,z0,z1,b=.003):
        self.slab(mat,z_plane,rect(x0,y0,x1,y1),z0,z1,b)

    def trace(self,mat,plane,line,w,h,depth,closed=False,fine=False):
        # V形雕刀留脊。靠底一面压入基层，边缘可投下细影。
        section=((-w,h),(w,h),(0,h+depth)) if fine else (
            (-w,h),(w,h),(w*.44,h+depth),(-w*.44,h+depth))
        ns=normals(line,closed)
        self.shell(mat,[[plane(u+a*nx,v+a*ny,z) for a,z in section]
                        for (u,v),(nx,ny) in zip(line,ns)],closed)

    def spindle(self,mat,plane,u,v,profile,n=16,offset=0):
        self.shell(mat,[[plane(u+r*cos(offset+i*2*pi/n),v+r*sin(offset+i*2*pi/n),h)
                         for i in range(n)] for r,h in profile])

    def mesh(self,name):
        me=bpy.data.meshes.new(name+'_Mesh')
        me.from_pydata(self.v,[],self.f)
        for key in self.slots:
            mat=bpy.data.materials.get(key)
            if mat is None:
                mat=bpy.data.materials.new(key)
                mat.diffuse_color=(*PALETTE[key],1)
            me.materials.append(mat)
        me.polygons.foreach_set('material_index',np.array(self.index,dtype=np.int32))
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        # 切开大平面和镶边的法线，连续曲面共用法线。
        bm.normal_update()
        for f in bm.faces:
            f.smooth=True
        for e in bm.edges:
            assert e.is_manifold and e.is_contiguous, (name,e.index)
            e.smooth=e.calc_face_angle()<radians(39)
        bm.to_mesh(me)
        bm.free()
        me.update()
        # 以米计的主平面投影，用于可平铺纹理。总装可直接改用其统一材质。
        uv=me.uv_layers.new(name='UV0')
        for f in me.polygons:
            j=max(range(3),key=lambda k:abs(f.normal[k]))
            a,b=((1,2),(0,2),(0,1))[j]
            for i in f.loop_indices:
                v=me.vertices[me.loops[i].vertex_index].co
                uv.data[i].uv=(v[a],v[b])
        me.calc_loop_triangles()
        assert not me.validate(verbose=True), name
        assert len(me.materials)<=8 and set(m.name for m in me.materials)<=set(PALETTE)
        assert all(f.area>1e-10 and f.normal.length>.999 for f in me.polygons),name
        assert all(t.area>1e-11 and t.normal.length>.999 for t in me.loop_triangles),name
        return me



def place(c, start, x=0, y=0, z=0, yaw=0, pitch=0, roll=0):
    """零件级烘焙，避免镜像对象和辅助层级。"""
    m=Matrix.Rotation(yaw,3,'Z') @ Matrix.Rotation(pitch,3,'X') @ Matrix.Rotation(roll,3,'Y')
    t=Vector((x,y,z))
    c.v[start:]=[tuple(m@Vector(p)+t) for p in c.v[start:]]


def obj(name,c,x=0,y=0,z=0,yaw=0):
    me=c.mesh(name) if isinstance(c,Carver) else c
    ob=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location=(x,y,z)
    ob.rotation_euler.z=yaw
    assert ob.name==name and len(name.encode('ascii'))<=55
    return me


def tube(c,mat,path,r,n=7,loop=False):
    # 传递截面切向，处理穿线、织边、松散绳头。
    p=[Vector(a) for a in path]
    rings=[]
    for j,v in enumerate(p):
        t=(p[(j+1)%len(p) if loop else min(j+1,len(p)-1)]-p[j-1 if loop else max(0,j-1)]).normalized()
        if j==0 or loop:
            u=Vector((0,0,1)) if abs(t.z)<.95 else Vector((1,0,0))
        u=(u-t*u.dot(t)).normalized()
        w=t.cross(u)
        rings.append([tuple(v+r*(cos(i*TAU/n)*u+sin(i*TAU/n)*w)) for i in range(n)])
    c.shell(mat,rings,loop)


def clip(x,y,rx,ry,r):
    return [(x-rx+r,y-ry),(x+rx-r,y-ry),(x+rx,y-ry+r),(x+rx,y+ry-r),
            (x+rx-r,y+ry),(x-rx+r,y+ry),(x-rx,y+ry-r),(x-rx,y-ry+r)]


def panel(c,x,z,w,h,y,sign,wood,edge,crest=False):
    # 窄券镶板，底部槽脚与面框分离。
    a,b=w*.5,h*.5
    line=clip(x,z,a,b,min(.045,b*.24))
    c.slab(wood,Y,line,*sorted((y-.007*sign,y+.019*sign)),.004)
    c.trace(edge,Y,clip(x,z,a-.024,b-.024,.025),.011,y+.018*sign,.012*sign,True)
    if crest:
        for s in (-1,1):
            c.trace(edge,Y,[(x+s*a*.65,z-b*.55),(x+s*a*.65,z+b*.15),
                      ((x+s*a*.36),z+b*.54),(x,z+b*.71)],.008,y+.018*sign,.008*sign)
        c.trace(edge,Y,circle(x,z,.062,20),.009,y+.018*sign,.009*sign,True)
        for i in range(4):
            t=i*pi/2
            c.slab(edge,Y,[(x+u*cos(t)-v*sin(t),z+u*sin(t)+v*cos(t))
                    for u,v in ((.005,0),(.032,-.013),(.054,0),(.032,.013))],
                    *sorted((y+.017*sign,y+.026*sign)),.001)


def inlay(c,m,x,y,z,r,n=22):
    c.trace(m,Z,circle(x,y,r,n),min(.0015,r*.09),z-.00024,.00072,True,True)


def book(c,skin,x,y,z,yaw=0,w=.216,h=.285,t=.047,detail=True):
    j=len(c.v)
    a,b=w/2,h/2
    for f in (0,t-.005):
        c.slab(skin,Z,clip(0,0,a,b,.008),f,f+.005,.0015)
    c.block(P,-a+.005,a-.006,-b+.005,b-.005,.004,t-.004,.003)
    # 外包的半圆皮脊只绕过书芯背侧，露出的天头能读出皮、线、纸三层。
    arc=[(-a+.006-.015*sin(pi*i/8),.5*t-(t*.5-.001)*cos(pi*i/8)) for i in range(9)]
    c.slab(skin,Y,arc+[(u+.0045,v) for u,v in reversed(arc)],-b,b)
    for s in (-1,1):
        v=s*b*.68
        c.trace(B if detail else skin,Y,arc[1:-1],.0017,v-.004,.008)
    if detail:
        c.trace(B,Z,clip(0,0,a-.017,b-.014,.012),.0014,t-.0005,.0013,True)
        if w>.19:
            inlay(c,B,0,0,t,.036)
        else:
            c.trace(B,Z,[(0,-.048),(.026,0),(0,.048),(-.026,0)],.0019,t-.0004,.0013,True)
        # 拍紧的书帖仍能看见前切口，护角与皮面磨亮处在斜光下分开。
        for i in range(1,4):
            f=.005+(t-.01)*i/4
            c.block(L,-a+.011,a-.015,-b+.0036,-b+.006,f,f+.00075,0)
        for side in (-1,1):
            c.slab(B,Z,[(a-.033,side*(b-.006)),(a-.006,side*(b-.006)),
                     (a-.006,side*(b-.034))],t-.0004,t+.00076)
        c.slab(B,Z,[(0,-.023),(.011,0),(0,.023),(-.011,0)],t-.0002,t+.001)
        c.slab(L,Z,[(.021,-b+.019),(.037,-b+.022),(.049,-b-.025),
                       (.038,-b-.02),(.034,-b-.026)],t*.46,t*.46+.002)
        for k in (1,2,3):
            c.block(L,a-.007,a-.0055,-b+.011,b-.011,.004+(t-.01)*k/4,.005+(t-.01)*k/4,0)
    place(c,j,x,y,z,yaw)


# ----- R05 --------------------------------------------------------------
def desk_plan():
    for row in range(5):
        for side,hand in ((-1,'W'),(1,'E')):
            for lane in (0,1):
                hide=(row==0 and lane==1)
                x=((1.82,3.53) if row==0 else (1.93,4.0))[lane]
                v=(row*2+lane+int(side>0)+row//2)%3
                a=0 if hide or (row==2 and lane==1) else radians((row*5+lane*8+side*2)%7-3)*.45
                yield f'{hand}{row+1}{lane+1}',side*x,-(65.9+1.75*row),a,3 if hide and side>0 else v


def school_pair(v):
    c=Carver()
    rng=Random(503+v)
    hide=v==3
    a=.804 if hide else .833
    leg=.741 if hide else .718
    # 双人连桌。榫足下做卸载弧，抬起横枨，末排藏位保留入口。
    for s in (-1,1):
        u=leg*s
        c.slab(O,X,[(-.244,.0),(-.143,.0),(-.118,.031),(.134,.031),(.155,.0),(.226,.0),
                    (.226,.061),(.19,.091),(-.207,.091),(-.244,.067)],u-.046,u+.046,.007)
        c.slab(W,X,[(-.147,.074),(.14,.074),(.066,.21),(.081,.47),(.173,.592),
                    (.173,.661),(-.195,.68),(-.196,.612),(-.113,.453),(-.1,.219)],
                    u-.035,u+.035,.008)
        c.slab(H,X,[(-.052,.138),(.0,.138),(.023,.45),(.08,.552),(-.121,.552),(-.057,.451)],
               *sorted((u+s*.034,u+s*.042)),.002)
        c.slab(O,X,[(-.236,.646),(-.159,.596),(.14,.596),(.228,.633),(.228,.671),(-.236,.694)],
               u-.046,u+.046,.005)
        for y,z in ((0,.174),(-.121,.638),(.132,.635)):
            c.spindle(H,X,y,z,[(.012,u-.048),(.012,u+.048)],10)
        c.block(O,u-.042,u+.042,.362,.706,0,.058,.008)
        c.slab(W,X,[(.383,.047),(.689,.047),(.616,.161),(.615,.26),(.684,.351),
                    (.684,.378),(.383,.378),(.383,.35),(.45,.26),(.452,.157)],u-.036,u+.036,.006)
        c.spindle(H,X,.532,.228,[(.012,u-.039),(.012,u+.039)],10)
    if not hide:
        c.block(O,-leg-.066,leg+.066,-.076,-.016,.126,.193,.004)
        apron=curves((-leg,.68),(-leg,.373),((-leg*.5,.524),(leg*.5,.524),(leg,.373),9),(leg,.68))
        if v==2:
            apron=curves((-leg,.68),(-leg,.389),(-.659,.389),
                        ((-.592,.39),(-.554,.454),(-.482,.455),5),(.482,.455),
                        ((.554,.454),(.592,.39),(.659,.389),5),(leg,.389),(leg,.68))
            c.trace(W,Y,[(-.64,.446),(-.485,.485),(.485,.485),(.64,.446)],.007,-.209,-.006)
        c.slab(O,Y,apron,-.21,-.167,.005)
        c.trace(H,Y,[(-leg+.04,.54),(leg-.04,.54)],.006,-.21,-.006)
        if v==1:
            # 替换过的挡板削出小折角，半磨去的旧金线让夜间也能认出层次。
            for s in (-1,1):
                c.trace(G,Y,[(s*.055,.585),(s*.13,.585),(s*.163,.57),(s*.41,.57)],
                        .003,-.209,-.0037,False,True)
            c.slab(G,Y,[(0,.565),(.028,.585),(0,.606),(-.028,.585)],-.214,-.208)
        c.block(D,-leg,leg,-.184,.094,.548,.57,.004)
        c.block(W,-leg,leg,-.179,-.117,.603,.673,.004)
    else:
        # 后排藏点在前沿。左半桌翻起，背枨移至铰轴侧，保留 0.66 m 的净开口。
        for u in (-leg,leg,.031):
            c.block(O,u-.033,u+.033,.19,.284,.603,.658,.004)
        c.block(W,-leg,leg,.238,.282,.581,.668,.004)
        c.block(W,.016,leg,-.173,-.12,.596,.675,.004)
        c.slab(O,X,[(-.208,.635),(-.125,.58),(.204,.395),(.24,.4),(.24,.669),(-.208,.69)],.001,.061,.005)
        c.block(W,.011,.053,.194,.234,0,.657,.004)
        c.block(O,-.021,.092,.18,.25,0,.054,.002)
        raised=len(c.v)
        c.block(H,-.664,.001,.211,.253,.684,1.198,.006)
        for x in (-.598,-.063):
            c.block(O,x-.024,x+.024,.204,.212,.713,1.177,.003)
            c.spindle(T,X,.227,.683,[(.021,x-.044),(.021,x+.044)],12)
            c.block(T,x-.02,x+.02,.203,.218,.6,.743,.004)
            for z in (.625,.724,1.13):
                c.spindle(W,Y,x,z,[(.008,.199),(.009,.205)],9)
        c.trace(O,Y,clip(-.331,.951,.206,.179,.022),.005,.212,-.0045,True)
        c.block(O,-.504,-.148,.249,.262,.706,.717,.003)
        c.slab(W,Y,clip(-.331,1.148,.174,.014,.008),.251,.254,.001)
        c.block(T,-.354,-.309,.202,.255,1.194,1.21,.003)
        place(c,raised,y=.032)
        for x in (-.664,.002):
            c.trace(T,X,[(-.119,.68),(-.032,.827),(.252,.993)],.009,x-.005,.012)
            for y,z in ((-.119,.68),(-.032,.827),(.252,.993)):
                c.spindle(T,X,y,z,[(.015,x-.009),(.014,x+.009)],10)
    c.block(O,-leg-.057,leg+.057,.505,.562,.19,.252,.004)
    # 坐板端部仍有平整承肩。两个臀部受力区成浅凹面，前沿被衣物磨钝。
    seat=[]
    w=a-.016
    for x in [-w,-w+.006,-.69,-.617,-.533,-.441,-.382,-.296,-.214,-.121,
              0,.121,.214,.296,.382,.441,.533,.617,.69,w-.006,w]:
        b=.005 if abs(x)==w else 0.
        load=.58+.13*((v+int(x>0)*2)%4)
        sag=.0092*load*math.exp(-((abs(x)-.399)/.152)**2)
        curve=[(.365+b,.36+b),(.688-b,.36+b),(.701-b,.374),(.701-b,.397),
               (.695-b,.406-b),(.677-b,.411-b),(.619,.406-sag*.6-b),(.558,.402-sag-b),
               (.508,.401-sag-b),(.453,.403-sag*.85-b),(.394,.409-sag*.4-b),
               (.37+b,.411-b),(.357+b,.406-b),(.351+b,.394),(.351+b,.374)]
        seat.append([(x,y,z) for y,z in curve])
    c.shell(H,seat)
    for s in (-1,1):
        u=leg*s
        c.block(H,u-.053,u+.053,.5,.568,.205,.234,.004)
        for d in (.386,.665):
            c.slab(W,Z,clip(u,d,.031,.012,.004),.404,.411,.001)
            c.slab(O,Z,[(u-.027,d-.002),(u+.025,d+.003),(u+.024,d+.005)],.4105,.4117)
        # 下沿的旧刨痕只沿前口，避开受力处。
        c.trace(O,Y,[(s*.12,.384),(s*.35,.383),(s*.43,.379),(s*.65,.384)],.002,.352,-.002)
    return c


# 从北到南的就座痕迹。0 是少用的座位，3 是常坐的座位，掀板另行留空。
SEAT_WEAR={
    'W11':(3,2),'W12':(1,3),'E11':(2,0),'E12':(0,2),
    'W21':(2,3),'W22':(0,1),'E21':(1,3),'E22':(3,2),
    'W31':(2,1),'W32':(3,0),'E31':(2,1),'E32':(0,3),
    'W41':(3,2),'W42':(1,0),'E41':(3,3),'E42':(1,2),
    'W51':(0,3),'W52':(2,1),'E51':(3,1),'E52':(2,3)
}


def wrist_rail(c,left,right,wear,rng):
    # 沿桌宽改变实际截面。用掌处的边口向下塌，磕缺处露出一道浅色木茬。
    knots=[(left,0.,0.,.004),(left+.006,0.,0.,0.)]
    for s,w in zip((-1,1),wear):
        if s<0 and left>=0: continue
        p=s*.409+rng.uniform(-.036,.036)
        notch=rng.choice((-.226,.213)) if w>=2 else None
        t=rng.uniform(.0012,.002)*w
        for d in (-.295,-.156,-.09,-.012,.078,.159,.297):
            sag=t*(.06+.94*math.exp(-((d-.017)/.123)**2))
            knots.append((p+d,sag,sag*.6,0.))
        if notch is not None:
            k=p+notch
            for off,drop,inset in ((-.037,0.,0.),(-.014,.0025,.005),(.004,.005,.014),
                                   (.021,.003,.007),(.035,0.,0.)):
                knots.append((k+off,drop,inset,0.))
    knots.extend([(right-.006,0.,0.,0.),(right,0.,0.,.004)])
    rings=[]
    for x,d,shrink,b in sorted(knots):
        y=.25-shrink
        rings.append([(x,.195+b,-.051+b),(x,y-.006-b,-.051+b),(x,y-b,-.045),
                      (x,y-b,-.013-d),(x,y-.003-b,-.005-d-b),(x,y-.011-b,-d-b),
                      (x,.204+b,-d*.16-b),(x,.195+b,-b),(x,.191+b,-.005-b),(x,.191+b,-.047+b)])
    c.shell(H,rings)


def school_surface(c,v,name):
    # 每张桌面按学生侧生成，同一排合批。平整书写区与纸张共面，压损留在腕托。
    j=len(c.v)
    hide=v==3
    a=.804 if hide else .833
    leg=.741 if hide else .718
    rng=Random(876+int(name[1:])*127+ord(name[0]))
    wear=SEAT_WEAR[name]
    cut=None
    if hide:
        c.slab(H,Z,clip((-a-.664)*.5,-.005,(a-.664)*.5,.255,.01),-.051,0,.004)
    for n,(lo,hi) in enumerate(((-.259,-.171),(-.170,.19))):
        shape=clip(a*.5 if hide else 0,(lo+hi)*.5,a*.5 if hide else a,(hi-lo)/2,.011)
        if n==0 and not hide and (max(wear)>2 or name=='E11'):
            cut=rng.choice((-1,1))*rng.uniform(.206,.634)
            shape[1:1]=[(cut-.056,lo),(cut-.027,lo+.007),(cut+.014,lo+.011),(cut+.046,lo)]
            # 斜劈的纤维从凹口内壁伸出，保留一道下缘。
            c.slab(H,Z,[(cut-.038,lo+.004),(cut+.013,lo+.009),(cut+.037,lo+.004),
                     (cut+.015,lo+.015),(cut-.027,lo+.011)],-.031,-.018)
        c.slab(O if n==0 else H,Z,shape,-.051,0,.004)
    wrist_rail(c,0 if hide else -a,a,wear,rng)
    for s,w in zip((-1,1),wear):
        u=leg*s
        c.spindle(W,Z,u,-.201,[(.012,-.004),(.010,.0005)],10)
        if hide and s<0: continue
        c.spindle(W,Z,u,.146,[(.011,-.004),(.009,.0006)],10)
        mid=.4*s+rng.uniform(-.019,.019)
        length=rng.uniform(.157,.203)
        c.slab(W,Z,clip(mid,-.211,length,.017,.013),-.006,.001,.0012)
        c.slab(O,Z,clip(mid,-.211,length-.012,.009,.006),.0002,.0016)
        # 笔槽两端有积墨，压纸沿按使用年限缺一角或磨圆。
        if w>=2:
            c.slab(W,Z,circle(mid+(length-.023)*s,-.212,.009,9,.65),.0013,.0022)
        stop=rng.uniform(.151,.197)
        lip=clip(.41*s,.176,stop,.006,.0025)
        if w==3:
            x=.41*s+rng.uniform(-.073,.07)
            lip[5:5]=[(x+.022,.182),(x+.007,.178),(x-.014,.178),(x-.03,.182)]
        c.slab(O,Z,lip,-.001,.006,.0009)
        if w>0:
            # 前臂侧脏痕有方向，沿墨瓶、袖口和桌角集中，避开练习页。
            for k in range(2*w+1):
                x=u+rng.uniform(-.066,.041)
                y=rng.uniform(.026,.168)
                l=rng.uniform(.012,.058)
                c.slab(O if k%3 else W,Z,[(x,y),(x+.0028,y+.001),(x-s*l*.39,y-l)],-.001,.00062)
            for k in range(w):
                x=.404*s+rng.uniform(-.135,.13)
                if cut is not None and abs(cut-x)<.105: x+=s*(.132 if abs(x)<.43 else -.136)
                if cut is not None and abs(cut-x)<.105: continue
                c.trace(H,Y,[(x-.036,-.016),(x,-.017),(x+.015,-.022)],.0016,-.258,-.002,False,True)
        if w==3:
            # 烫黑的桌脚侧与一组未擦去的短刻；没有新增文字。
            px=s*rng.uniform(.663,.715)
            py=rng.uniform(-.091,-.052)
            for t in range(4):
                p=px+s*.011*t
                c.trace(W,Z,[(p,py),(p+.006,py+.028+rng.random()*.009)],.0013,-.0005,.0012,False,True)
            c.trace(O,Z,[(px-.012*s,py+.024),(px+.052*s,py+.011)],.0016,-.0006,.00135,False,True)
    if not hide:
        x=rng.uniform(-.119,.118)
        if v!=2 or max(wear)>2:
            c.slab(W,Z,[(x-.031,-.224),(x-.012,-.176),(x-.026,-.135),(x+.027,-.135),
                        (x+.011,-.176),(x+.031,-.224)],-.005,.0008,.0005)
            c.slab(H,Z,[(x-.009,-.19),(x-.004,-.181),(x+.004,-.158),(x-.002,-.161)],.0003,.0011)
        if v!=0:
            u=(-1 if v==1 else 1)*(a-.031)
            c.block(W,u-.023,u+.023,-.261,-.248,-.051,.0004,.002)
            c.spindle(H,Y,u,-.024,[(.008,-.263),(.009,-.259)],8)
        # 案口回折，保留长条暗缝；只给修过的包角留旧金压边。
        if v!=1:
            for s in (-1,1):
                c.trace(W,Y,[(s*.058,-.035),(s*.682,-.035),(s*.701,-.025),(s*.778,-.025)],.003,-.257,-.004)
        if name in ('E51','W11','E31','W41','E42'):
            for u in (-.77,.77):
                c.slab(G,Y,[(u-.021,-.023),(u,-.039),(u+.021,-.023),(u,-.011)],-.261,-.257)
    place(c,j,z=.731,pitch=-.054)


def lesson(c,x,y,yaw,rng,mode):
    start=len(c.v)
    # 纸垛的侧边、错页、折角做成独立厚度的截面。
    t=.004 if mode!=2 else .015
    c.slab(P,Z,clip(.001,0,.117,.149,.003),0,t,.0009)
    c.block(F,-.116,.12,-.148,.15,t,t+.0012,0)
    z=t+.002
    c.slab(P,Z,[(-.118,-.15),(.118,-.15),(.118,.15),(-.076,.15),(-.118,.11)],t+.001,z)
    c.slab(F,Z,[(-.118,.11),(-.076,.15),(-.078,.109)],z,z+.001)
    for s in (-1,1):
        c.trace(L,Z,[(s*.094,-.131),(s*.094,.124)],.0011,z-.0002,.0008)
    # 同一圆形练习，少数笔画晕开或划去，无新文字。
    for i in range(3):
        u=(i-1)*.054
        inlay(c,K,u,-.088,z,.0165,14)
        if mode==1 and i:
            inlay(c,L,u+.005,-.083,z,.0185,14)
    for i in range(4):
        v=-.04+i*.022
        for k in range(2):
            u=.078-k*.088
            b=u-rng.uniform(.033,.068)
            c.trace(K if mode!=1 else L,Z,[(u,v),((u+b)/2,v+rng.uniform(-.002,.002)),(b,v+.0005)],.0012,z-.0002,.0008,False,True)
    if mode==1:
        for k in range(5):
            c.trace(K,Z,[(rng.uniform(-.08,-.03),-.06+k*.009),(rng.uniform(.018,.063),-.026+k*.008)],
                    .0015,z,.001,False,True)
        for k in range(7):
            u=rng.uniform(.033,.077)
            v=rng.uniform(.052,.095)
            c.slab(K,Z,circle(u,v,rng.uniform(.0015,.0055),7),z-.0002,z+.0006)
    elif mode==2:
        for i in range(2):
            inlay(c,K,0,.075,z,.034-i*.01,24)
        for i in range(10):
            a=TAU*i/10
            c.trace(L,Z,[(.014*cos(a),.075+.014*sin(a)),(.032*cos(a),.075+.032*sin(a))],.0013,z,.001)
    # 未压书的页角轻卷，少数擦改页有一点撑起的毛边。
    if mode==1:
        c.slab(F,X,[(.104,z+.0002),(.122,z+.0013),(.14,z+.005),(.147,z+.01),
                    (.143,z+.011),(.136,z+.006),(.119,z+.0026),(.104,z+.001)],.033,.092)
    place(c,start,x,y,0,yaw)


def penkit(c,x,y,yaw,full,used=0):
    j=len(c.v)
    if full:
        c.spindle(T,Z,0,-.103,[(.031,0),(.036,.004),(.032,.01),(.031,.039),(.026,.046),
                              (.023,.0465),(.022,.058),(.025,.062),(.025,.066),(.018,.066),(.017,.056)],16)
        c.spindle(K,Z,0,-.103,[(.018,.052),(.018,.057)],16)
        c.trace(B,Z,circle(0,-.103,.031,16),.002,.038,.003,True)
        # 一侧的墨沿铜嘴淌到肩部，桌上只留搬动后半个底圈。
        if used>=2:
            tube(c,K,[(0,-.079,.064),(.001,-.081,.057),(.003,-.077,.046),
                      (.005,-.073,.04),(.004,-.072,.031)],.0017,5)
            c.trace(K,Z,[(.006+.035*cos(k*.218),-.09+.035*sin(k*.218)) for k in range(12)],
                    .0013,0,.00063,False,True)
            for dx,dy,r in ((.028,-.053,.003),(.037,-.064,.002),(.033,-.048,.0016)):
                c.slab(K,Z,circle(dx,dy,r,7),0,.00062)
    # 两道等高套箍直接着案，笔杆略细，不把铜箍埋进桌面。
    c.spindle(O,Y,0,.0056,[(.0045,-.037),(.005,.106),(.004,.119)],8)
    for a,b in ((-.035,-.027),(.105,.121)):
        c.spindle(B,Y,0,.0056,[(.0056,a),(.0056,b)],12)
    c.spindle(K,Y,0,.0056,[(.004,.119),(.0008,.14)],8)
    place(c,j,x,y,0,yaw)


def copybook(c,x,y,a,marked):
    # 摊开的册页以书沟、书口为支点，弧高随手翻动过的厚薄变化。
    base=len(c.v)
    c.slab(L,Z,clip(0,0,.166,.122,.01),0,.007,.0014)
    c.trace(B,Z,clip(0,0,.161,.117,.01),.001,.0066,.0011,True)
    for s in (-1,1):
        h=.013 if s>0 else .021
        def page(u,v,d):
            # 各处图线与下方三角面使用同一分段线性高度。
            t=max(0,min(9,u*9))
            k=min(8,int(t))
            arc=sin(pi*k/9)*(1-(t-k))+sin(pi*(k+1)/9)*(t-k)
            return s*(.002+u*.152),v,.009+u*(h-.003)+.012*arc+d
        c.shell(P,[[page(u,-.111,d),page(u,.111,d),(s*(.002+.152*u),.111,.007),
                    (s*(.002+.152*u),-.111,.007)] for u,d in [(i/9,0.) for i in range(10)]])
        for n in range(1,4):
            z=.007+(h-.002)*n/4
            c.block(L,s*.154-.00055,s*.154+.00055,-.105,.105,z,z+.00072,0)
        def ink(u,v,d):
            return page(u/.152,v,d)
        if s<0:
            for r in (.025,.039):
                c.trace(K,ink,circle(.072,-.022,r,36),.00115,-.0002,.00091,True,True)
            for i in range(4):
                t=i*pi/2
                c.trace(K,ink,[(.072+.008*k*cos(t),-.022+.008*k*sin(t)) for k in range(7)],
                        .00105,-.00015,.00074,False,True)
            for v in (.056,.075):
                c.trace(L,ink,[(.017*j,v) for j in range(1,8)],.0012,-.00013,.00077)
        else:
            for i in range(7 if marked else 4):
                v=-.077+.021*i
                c.trace(K,ink,[(.016*j,v+.001*cos(j+i)) for j in range(1,9-i%3)],.00114,-.0002,.00078,False,True)
    # 长书签从书沟顺到封面，再伏于案上。
    c.trace(L,X,[(-.039,.011),(.109,.01),(.123,.007),(.132,.0016),(.152,.001)],.00085,-.004,.008)
    place(c,base,x,y,0,a)


def writing_tablet(c,x,y,a):
    start=len(c.v)
    c.slab(O,Z,clip(0,0,.122,.159,.017),0,.014,.003)
    c.slab(K,Z,clip(0,0,.108,.142,.013),.013,.016,.0006)
    c.trace(B,Z,clip(0,0,.114,.149,.014),.0015,.013,.002,True)
    for rad in (.054,.038):
        c.trace(P,Z,circle(.004,-.02,rad,26),.0012,.0157,.0011,True,True)
    for i in range(3):
        v=.064+i*.018
        c.trace(F,Z,[(-.083,v),(.006,v+.001),(.047+.011*i,v-.001)],.0014,.0158,.0012,False,True)
    c.spindle(F,X,-.104,.021,[(.0047,-.07),(.005,-.052),(.005,.007)],12)
    place(c,start,x,y,0,a)


def measure(c,x,y,a):
    start=len(c.v)
    c.slab(O,Z,clip(0,0,.023,.135,.005),0,.007,.001)
    c.trace(B,Z,[(-.021,-.124),(-.021,.124)],.0012,.0063,.0014)
    for k in range(24):
        v=-.116+k*.01
        c.block(K,.005 if k%5==0 else .014,.022,v,v+.0012,.0067,.00764,0)
    place(c,start,x,y,0,a)


def rolled(c,x,y,z,length,r,mat,tie):
    j=len(c.v)
    c.spindle(mat,X,0,0,[(r*.93,-length*.5),(r,-length*.48),(r,length*.48),(r*.93,length*.5)],16)
    for s in (-1,1):
        c.spindle(tie,X,0,0,[(r+.001,s*length*.27-.006),(r+.001,s*length*.27+.006)],16)
        c.trace(Q,X,[(cos(k*.52)*r*(.06+.032*k),sin(k*.52)*r*(.06+.032*k)) for k in range(26)],
                r*.043,s*(length*.5-.0002),s*.0015,False,True)
    place(c,j,x,y,z+r)


def desks():
    library={}
    for name,x,y,a,v in desk_plan():
        if v not in library:
            library[v]=school_pair(v).mesh('R05_Joinery'+str(v))
        obj('R05_C_Desk_'+name,library[v],x,y,8,a)
    for row in range(5):
        c=Carver()
        tops=Carver()
        for name,x,y,a,v in desk_plan():
            if int(name[1])!=row+1: continue
            top=len(tops.v)
            school_surface(tops,v,name)
            place(tops,top,x,y,8,a)
            rng=Random(123+ord(name[0])*19+int(name[1:]))
            start=len(c.v)
            if name in ('W11','E41','W32','W52','E21'):
                measure(c,-.035 if name in ('W32','E41') else .034,.01,
                        -.38 if name in ('W11','E21') else .27)
            for s in (-1,1):
                if v==3 and s<0: continue
                usage=SEAT_WEAR[name][int(s>0)]
                key=name=='E32' and s>0
                if key:
                    lesson(c,.40,-.013,.009,rng,2)
                    rolled(c,.40,-.106,.017,.226,.032,P,Q)
                    # 一对纸卷承起练习卷，拾取位于卷心上方。
                    rolled(c,.40,-.043,.017,.23,.031,P,Q)
                    rolled(c,.40,-.075,.071,.225,.031,P,L)
                    bundle=[(-.139,.049),(-.13,.025),(-.106,.017),(-.043,.017),(-.017,.029),(-.011,.05),
                            (-.017,.066),(-.048,.119),(-.059,.131),(-.074,.134),(-.093,.129),(-.104,.118),
                            (-.134,.067)]
                    for dx in (-.032,.032):
                        c.trace(Q,X,bundle,.002,.396+dx,.008,True)
                    for side in (-1,1):
                        loop=curves((0,0),((.017,.022),(.039,.019),(.027,.005),7),
                                    ((.022,-.002),(.014,-.003),(0,0),6))
                        tube(c,Q,[(.43+side*u,-.075+side*v,.135+.004*sin(i*pi/13))
                              for i,(u,v) in enumerate(loop)],.0017,6)
                    c.spindle(L,Z,.43,-.075,[(.006,.133),(.008,.137),(.004,.144)],10)
                elif (name,s) in (('W12',-1),('E21',1),('W42',-1),('E51',1)):
                    copybook(c,.385*s,-.009,rng.uniform(-.087,.087),usage>1)
                elif (name,s) in (('E11',-1),('W22',1),('E31',-1)):
                    writing_tablet(c,.4*s,-.003,rng.uniform(-.047,.047))
                elif (name,s) in (('E51',-1),('W41',1),('E22',1),('W31',-1)):
                    # 课后收拢的习册，有两摞压在另外一张练习页上，书口各自有高低。
                    n=2 if name in ('E51','W31') else 1
                    lesson(c,.4*s,-.009,.044,rng,0)
                    for f in range(n):
                        book(c,L if f==0 else O,.395*s+.009*f,-.01,.006+.043*f,
                             -.095+.18*f,.187-.009*f,.239,.043)
                elif name=='W11' or usage>0 and rng.random()<.70:
                    lesson(c,.393*s+rng.uniform(-.021,.016),-.001,rng.uniform(-.12,.116),rng,
                           int((name=='W11' and s<0) or (name=='E41' and s>0)))
                elif usage and rng.random()<.68:
                    book(c,L if s<0 else O,s*.4,0,0,rng.uniform(-.16,.115),.20,.255,.049)
                if usage and (rng.random()<.74 or name=='W11'):
                    inward=name in ('W11','W21','W52') and s<0
                    hand=-s if inward else s
                    px=-.173 if inward else s*rng.uniform(.621,.663)
                    penkit(c,px,rng.uniform(-.009,.016),hand*rng.uniform(-.08,.16 if inward else .29),
                           rng.random()>.39,usage)
            place(c,start,x,y,8.731,a,-.054)
        obj(f'R05_C_Worktops_{row+1}',tops)
        obj(f'R05_C_FineExercises_{row+1}',c)


def boards():
    for s,hand in ((-1,'W'),(1,'E')):
        c=Carver()
        # 原板书离板面 5.4 mm，八组字都留在原壳。内侧短托盘接到拾取坐标。
        c.block(K,-1.45,1.45,-.055,.025,-.775,.775,.004)
        for q in (-1,1):
            x=q*1.487
            c.block(O,x-.047,x+.047,-.062,.079,-.832,.852,.008)
            c.block(W,x-.018,x+.018,.074,.088,-.796,.8,.003)
            for z in (-.772,.78):
                c.spindle(T,Y,x,z,[(.026,.079),(.028,.088),(.021,.099),(.008,.102)],12)
            z=q*.812
            c.block(O,-1.45,1.45,-.05,.077,z-.048,z+.048,.006)
        c.trace(H,Y,rect(-1.436,-.761,1.436,.761),.013,.025,.037,True)
        c.trace(W,Y,rect(-1.417,-.742,1.417,.742),.006,.024,.009,True)
        c.block(W,-1.57,1.57,-.057,.101,.851,.903,.006)
        c.block(H,-1.586,1.586,-.06,.107,.899,.927,.006)
        for q in (-1,1):
            a=1.485*q
            c.slab(O,Y,[(a-.077,.926),(a+.077,.926),(a+.05,1.024),(a,1.093),(a-.05,1.024)],-.043,.061,.005)
            c.trace(T,Y,circle(a,.978,.022,16),.006,.059,.011,True)
        arc=curves((-.69,.924),((-.39,.942),(-.254,.981),(0,1.122),7),
                                    ((.254,.981),(.39,.942),(.69,.924),7))
        c.slab(W,Y,arc,-.045,.048,.004)
        c.trace(H,Y,arc,.008,.045,.012)
        c.trace(B,Y,circle(0,1.007,.054,24),.006,.047,.009,True)
        c.slab(H,Y,[(0,.97),(-.017,1.003),(0,1.049),(.017,1.003)],.046,.06,.002)
        # 80 mm 净槽，靠门端有收口、三角托臂和独立接灰盘。
        c.block(O,-1.532,1.532,.053,.166,-.884,-.856,.005)
        c.block(H,-1.54,1.54,.151,.17,-.875,-.84,.004)
        for x in (-1.32,-.46,.46,1.32):
            c.slab(O,X,[(-.055,-1.012),(.035,-1.012),(.146,-.881),(-.055,-.881)],x-.027,x+.027,.005)
        lo,hi=sorted((-s*1.392,-s*1.944))
        c.block(W,lo,hi,-.051,.292,-.879,-.856,.005)
        c.block(H,lo,hi,.277,.294,-.874,-.84,.003)
        a=-s*1.92
        c.slab(O,X,[(-.057,-1.081),(.01,-1.081),(.263,-.87),(-.057,-.87)],a-.024,a+.024,.004)
        c.block(O,a-.024,a+.024,-.05,.287,-.862,-.84,.004)
        # 半擦掉的圆规画迹靠外侧，避开原题字区域，碎粉落在木槽里。
        for start,end,r in ((.21,2.54,.273),(2.82,4.62,.273),(5.13,6.11,.273),(.62,2.2,.242)):
            arc=[(s*(.827+cos(t)*r),.035+sin(t)*r) for t in np.linspace(start,end,23)]
            c.trace('Ashlar',Y,arc,.0023,.0248,.0013,False,True)
        for v in (-.32,-.239,.035,.31):
            c.trace('Ashlar',Y,[(s*.8,v),(s*.846,v+.001)],.0023,.0248,.0013,False,True)
        rng=Random(s+31)
        for i in range(23):
            x=rng.uniform(-1.25,1.25)
            y=rng.uniform(.09,.136)
            c.spindle('Ashlar',Z,x,y,[(.007,-.8564),(.003,-.852+rng.random()*.002)],6)
        for x in (-1.125,.01,.626):
            c.spindle('Ivory',X,.115,-.846,[(.009,x),(.01,x+.011),(.009,x+rng.uniform(.035,.092))],12)
        c.block(W,s*.903-.109,s*.903+.109,.086,.148,-.844,-.814,.004)
        c.block('Ashlar',s*.903-.107,s*.903+.107,.084,.149,-.856,-.841,.003)
        obj('R05_S_Slate_'+hand,c,s*3.55,-77.94,9.95)
    c=Carver()
    c.spindle('Scarlet',X,0,0,[(.007,-.045),(.009,-.042),(.0095,.033),(.008,.039),(.006,.041)],16)
    c.spindle('Ivory',X,0,0,[(.0095,-.037),(.0098,-.031)],16)
    for x,y in ((.027,.019),(-.035,-.018),(.051,.006)):
        c.spindle('Scarlet',Z,x,y,[(.003,-.009),(.001,-.005)],6)
    obj('R05_C_FineRedChalk',c,-1.75,-77.70,9.103,.095)


def library_bank():
    c=Carver()
    for x in (-1.44,0,1.44):
        c.block(W,x-.047,x+.047,-.218,.196,0,2.86,.006)
        c.trace(H,Y,rect(x-.026,.18,x+.026,2.774),.006,-.218,-.007,True)
        for z in (.034,2.775):
            c.block(O,x-.07,x+.07,-.244,.204,z,z+.078,.006)
    for k in range(6):
        z=.125+.55*k
        c.block(O,-1.497,1.497,-.224,.19,z-.05,z,.005)
        c.block(W,-1.504,1.504,-.243,-.222,z-.054,z-.021,.005)
    c.block(W,-1.529,1.529,-.26,.21,2.87,2.92,.009)
    c.block(W,-1.455,1.455,.157,.186,.072,2.829,.002)
    c.block(O,-1.44,1.44,-.21,-.154,0,.089,.005)
    shared=obj('R05_C_Bookcase_W',c,-3.9,-63.22,8)
    obj('R05_C_Bookcase_E',shared,3.9,-63.22,8)
    for s,hand in ((-1,'W'),(1,'E')):
        c=Carver()
        rng=Random(161+s)
        for q in (-1,1):
            for k in range(5):
                z=.125+.55*k
                x=q*.719-.616
                end=x+1.215
                if (k+q+s)%3==0:
                    for i in range(4+k%2):
                        book(c,(L,'Indigo',W)[(i+k)%3],x+.157,-.044,z+.051*i,.037*i,.256,.29,.051,False)
                    x+=.355
                ht=rng.uniform(.267,.376)
                prev=0
                seq=0
                while x+.094<end:
                    seq+=1
                    w=rng.uniform(.055,.096)
                    h=ht+rng.uniform(-.054,.062)
                    y=rng.uniform(-.235,-.17)
                    skin=rng.choice([L,O,W,'Indigo',L,W])
                    # 借前册的硬书板承托。下角接触搁板，上角靠在更高的前一册上。
                    tilt=radians(rng.uniform(8,16)) if prev>.266 and rng.random()<.24 else 0.
                    if tilt:
                        h=min(h,prev-.008)
                        x=last_edge+h*sin(tilt)
                    if x+w>end+.014: break
                    j=len(c.v)
                    width=w*.5
                    c.block(P,.006,w-.006,.014,.278,0,h-.009,0)
                    c.slab(skin,Z,[(0,.283),(0,.012),(.006,.003),(.015,-.002),(width,-.005),
                              (w-.015,-.002),(w-.006,.003),(w,.012),(w,.283),(w-.005,.283),
                              (w-.005,.017),(.005,.017),(.005,.283)],0,h)
                    # 半隐起脊，金边成组出现，间以麻签、无字压花和磨损的掉金角。
                    rich=(seq+2*k+q)%5 in (1,2)
                    for v in ((.122,.745,.85) if rich else (.15,.803)):
                        c.block(G if rich else O,.005,w-.005,-.008,.005,h*v,h*v+.007,0)
                    if rich:
                        c.slab(G,Y,[(width-.013,h*.49),(width,h*.49-.028),(width+.013,h*.49),
                                  (width,h*.49+.028)],-.009,-.004)
                        if seq%2:
                            c.trace(G,Y,[(width-.016,h*.625),(width,h*.643),(width+.016,h*.625)],
                                   .003,-.003,-.0045,False,True)
                    elif rng.random()<.67:
                        mid=rng.uniform(.36,.61)*h
                        c.slab(P,Y,[(.009,mid-.017),(w-.01,mid-.022),(w-.01,mid+.031),
                              (.012,mid+.03)],-.007,-.002)
                        c.block(L,.018,w-.017,-.008,-.005,mid+.006,mid+.009,0)
                    if (k+seq)%4==0:
                        c.slab(P,Y,[(.006,h-.005),(.018,h-.009),(.032,h-.003),(.023,h)],-.007,-.0015)
                    place(c,j,x,y,z,roll=-tilt)
                    prev=0 if tilt else h
                    last_edge=x+w*cos(tilt)
                    x=last_edge+rng.uniform(.002,.007)
        obj('R05_C_Archive_'+hand,c,s*3.9,-63.22,8)


def rostrum():
    c=Carver()
    # 旧木件把地台并在桌椅中，原 9.60 × 2.60 / +.18 通行面在同一标高补回。
    c.block(W,-4.8,4.8,-1.3,1.3,0,.13,.009)
    for k in range(10):
        v=-1.3+.26*k
        split=(-2.46,1.317,-.835,2.04)[k%4]
        for a,b in ((-4.8,split),(split+.002,4.8)):
            c.block(O,a,b,v,v+.259,.127,.18,.002)
    c.block(H,-4.8,4.8,1.297,1.315,.121,.171,.005)
    for k in range(11):
        c.block(O,k*.925-4.656,k*.925-4.594,1.29,1.312,.012,.122,.004)
    obj('R05_S_Dais',c,0,-76.45,8)
    c=Carver()
    for s in (-1,1):
        for q in (-1,1):
            x=s*.651
            y=q*.247
            c.block(W,x-.06,x+.06,y-.052,y+.052,0,.901,.008)
            c.block(O,x-.075,x+.075,y-.065,y+.065,.048,.175,.008)
            c.block(O,x-.073,x+.073,y-.063,y+.063,.711,.825,.006)
            c.spindle(H,Z,x,y,[(.082,.171),(.074,.19),(.064,.203),(.064,.684),
                        (.072,.696),(.082,.715)],10)
        c.block(O,.64*s-.04,.64*s+.04,-.25,.25,.17,.865,.005)
        c.block(W,-.649,.649,.247*s-.03,.247*s+.03,.138,.822,.006)
        for x in (-.292,.292):
            panel(c,x,.47,.536,.594,.277*s,s,O,H,True)
        c.trace(B,Y,rect(-.552,.188,.552,.756),.0035,s*.278,.003*s,True)
    for z,w,d,h,m in ((.023,.737,.313,.068,O),(.091,.751,.325,.04,H),(.128,.727,.306,.043,W),
                      (.807,.747,.317,.037,H),(.837,.778,.328,.072,W)):
        c.block(m,-w,w,-d,d,z,z+h,.006)
    # 讲者站在南侧，案面向讲者低斜。最后沿同一平面布置卷、黄铜字镇和经书。
    j=len(c.v)
    c.slab(O,Z,clip(0,0,.838,.339,.042),-.061,0,.007)
    c.trace(H,Z,clip(0,0,.813,.315,.041),.005,-.002,.003,True)
    for s in (-1,1):
        c.trace(G,Z,[(s*.68,.298),(s*.752,.298),(s*.793,.265),(s*.793,.19)],
                .0027,-.0004,.0016)
        c.slab(G,Z,[(s*.754,.247),(s*.768,.23),(s*.779,.252),(s*.764,.274)],-.0005,.001)
    c.block(W,-.674,.674,-.296,-.269,-.002,.015,.004)
    place(c,j,z=.948,pitch=.07)
    obj('R05_C_Lectern',c,-1.99,-75.91,8.18)
    c=Carver()
    for i,skin in enumerate((L,'Indigo',L)):
        book(c,skin,-.494+(.0,-.017,.012)[i],-.016+(.01,-.019,.005)[i],i*.056,
             (-.079,.035,.14)[i],(.266,.258,.228)[i],(.326,.316,.301)[i],.056)
    for i in range(5):
        j=len(c.v)
        c.slab(P if i%2==0 else F,Z,clip(0,0,.238,.181,.006),0,.003,.0006)
        place(c,j,.19,-.032,.003*i,.01*i-.022)
    for s in (-1,1):
        inlay(c,K,.19+.122*s,-.096,.015,.049)
        for i in range(3):
            c.trace(K,Z,[(.19+s*.199,.088+.022*i),(.19+s*(.041+i*.013),.088+.022*i)],.0013,.0148,.0008)
    penkit(c,.6,.016,.13,True)
    place(c,0,pitch=.07)
    obj('R05_C_FineLessonBooks',c,-1.99,-75.91,9.128)
    c=Carver()
    for i,m in enumerate((T,B)):
        c.slab(m,Z,clip(0,0,.172-i*.008,.042-i*.006,.016),.015+.018*i,.034+.019*i,.003)
    c.trace(T,Z,clip(0,0,.155,.03,.012),.002,.052,.0019,True)
    for x in (-.112,.112):
        c.spindle(B,Z,x,0,[(.019,.052),(.021,.057),(.013,.065),(.012,.082)],16)
    c.spindle(B,X,0,.081,[(.01,-.134),(.015,-.125),(.015,-.092),(.011,-.08),(.011,.08),
                         (.015,.092),(.015,.125),(.01,.134)],16)
    place(c,0,pitch=.07)
    obj('R05_C_FineBrassWeight',c,-1.80,-75.897,9.128+(.013*math.tan(.07)))


# ----- R12 --------------------------------------------------------------
# 两脚横距、错位、左右转角、楦长、卷边高度。各自以脚掌着地点为基准。
LASTS=(
    (.055, .016, -14,  2, .965,.936),
    (.059,-.013,   4, 15, .938,1.066),
    (.055,-.022,  -2,  8, .896,.857),
    (.061, .010, -17, -4,1.014,.983),
    (.056, .002,  -4, 11, .941,1.098),
    (.055,-.012, -10,  5, .996,1.00), # 仅母亲的一双
)


def shoe(c,foot,mother,style):
    """软羊毛鞋：偏楦、包底、鞋膛、卷口和开口上方的束绳均有独立断面。"""
    start=len(c.v)
    n=32 if mother else 24
    spread, stagger, left, right, length, height=LASTS[style]
    # 朱红覆盖鞋面，翻口留酒红。深色楦上用浅麻线，浅色楦间隔用深线。
    wool='Scarlet' if mother else (Q,D,Q,Q,D)[style]
    edge=D if style==3 else L
    thread=Q if style in (2,3) else F
    def point(t,kind):
        # 同一截面上的足尖比脚跟宽；脚背由趾盒向踝部收拢。
        u,v=cos(t),sin(t)
        front=max(0,-v)
        y=-.009+.096*v
        x=.043*u*(1-.135*v+.13*v*v)-foot*(.004*front**2+.001*v)
        toe=(.007+.003*sin(foot+style))*front**6
        r,cy,ry,h,dh,up=kind
        # 内足弓处收楦，前掌宽窄与鞋头上翘分别由各式鞋楦决定。
        x*=1+(0.,-.055,.061,-.034,.029,.007)[style]*front
        arch=max(0,-foot*u)**3*math.exp(-((v-.15)/.4)**2)
        x*=1-.117*arch
        return (x*r,cy+(y+.009)*ry,h+dh*front+up*toe+.0027*up*arch)
    sole=[(.909,-.009,.967,0,0,1),(.992,-.009,.999,.003,0,1),
          (1.,-.009,1.,.01,0,1),(.957,-.009,.993,.014,0,1)]
    # 连续外壁 -> 翻口 -> 内壁 -> 深色内底，鞋口没有封面。
    skin=[(.903,-.009,.94,.011,0,1),(.978,-.009,.995,.021,0,1),
          (.984,-.008,.987,.039,-.004,1),(.944,-.006,.951,.059,-.009,.82),
          (.878,.003,.831,.075,-.014,.38),(.776,.022,.626,.084,-.012,0),
          (.718,.037,.475,.091,-.004,0),(.738,.039,.455,.103,.001,0),
          (.675,.039,.428,.108,.001,0),(.59,.039,.38,.106,.001,0),
          (.574,.038,.38,.094,0,0),(.651,.032,.449,.053,0,0),(.692,.028,.50,.02,0,0)]
    def loft(mat,prof):
        c.shell(mat,[[point(i*TAU/n,row) for i in range(n)] for row in prof])
    loft(L,sole)
    loft(wool,skin)
    c.spindle(E,Z,0,.032,[(.024,.019),(.023,.022)],12)
    cuff=[(.695,.038,.438,.087,-.003,0),(.783,.038,.483,.089,-.002,0),
          (.807,.038,.48,.101,-.001,0),(.764,.039,.463,.107,.001,0),
          (.691,.039,.44,.109,.001,0),(.647,.039,.411,.106,.001,0)]
    c.shell(edge if not mother else V,[[point(i*TAU/n,row) for i in range(n)] for row in cuff],True)
    tube(c,E if style in (1,2,4) else edge,[point(i*TAU/n,(.982,-.009,.994,.019,0,1)) for i in range(n)],.0018,5 if mother else 4,True)
    # 鞋面绕过脚趾的包边线，后跟留中缝。
    tube(c,edge,[point(pi*(.953+1.094*i/16),skin[4]) for i in range(17)],.0015,5)
    tube(c,edge,[point(pi/2,k) for k in skin[1:7]],.002,5)
    # 后包跟贴随鞋楦走，补片沿接缝翻起。鞋面装饰均用外壁同一圈的离散顶点插值。
    def on_upper(phi,level,offset=0):
        k=min(5,int(level))
        z=level-k
        sample=phi*n/TAU
        i=math.floor(sample)
        f=sample-i
        def row(a):
            return Vector(point(TAU*i/n,skin[a])).lerp(Vector(point(TAU*(i+1)/n,skin[a])),f)
        p=row(k).lerp(row(k+1),z)
        return p+offset*Vector((cos(phi),sin(phi),max(0,level-2)*.63)).normalized()
    def instep(phi,level,offset=0):
        return on_upper(pi*1.5+phi,level,offset)
    def counter(i,z,h):
        a=.5*pi+(i-4)*TAU/n
        return on_upper(a,z,h)
    c.shell(edge,[[counter(i,k,h) for k,h in ((1.,-.0014),(1.,.001),(2.,.0017),
                    (3.,.0018),(3.74-.135*abs(i-4),.0014),(3.74-.135*abs(i-4),-.0012),
                    (2.,-.0013))] for i in range(9)])
    tube(c,thread,[counter(i,3.74-.135*abs(i-4),.00165) for i in range(9)],.00124,5)
    if not mother:
        # 常系的一脚压紧，松着的一脚从最外一孔退出来，带尾靠鞋面走到趾缝。
        loose=(style,foot) in ((0,-1),(2,1),(3,-1),(4,1))
        lace=L if style in (2,3) else thread
        for s in (-1,1):
            c.shell(edge,[[instep(s*p,z,h) for p,h in
                     ((.534,-.0011),(.692,-.0011),(.692,.0014),(.534,.0014))]
                     for z in (4.86,5.08,5.43,5.82,5.91)])
            for z in (5.02,5.77):
                # 眼孔压在鞋带皮边上，环截面沿鞋面的参数方向回折。
                c.shell(E,[[instep(s*.614+.083*f*cos(a),z+.094*f*sin(a),h)
                     for f,h in ((1.2,.0011),(.63,.0011),(.67,.00266),(1.12,.00245))]
                     for a in [k*TAU/9 for k in range(9)]],True)
        for s in (-1,1):
            path=[instep(s*.612*(1-2*i/10),5.01+.76*i/10,
                         .0015+(.001+.00155*(s>0))*sin(pi*i/10)) for i in range(11)]
            tube(c,lace,path,.00172,6)
            if loose and s==foot:
                pts=[instep(s*p,z,t) for p,z,t in ((.611,5.77,.0014),(.42,5.68,.0047),
                    (.28,5.44,.005),(.24,5.16,.0048),(.295,4.92,.0027),(.365,4.6,.0017),
                    (.341,4.31,.00165),(.268,4.06,.0018),(.211,3.87,.0019),(.164,3.72,.00145))]
                tube(c,lace,pts,.0019,6)
                tube(c,edge,pts[-2:],.00221,6)
            else:
                tube(c,lace,[instep(s*.612*(1-i/6),5.77-.15*i/6,.00138+.0026*sin(pi*i/6))
                             for i in range(7)],.00169,5)
        if loose:
            tube(c,lace,[instep(-foot*u,z,b) for u,z,b in ((0,5.62,.0014),(.12,5.34,.0045),
                        (.17,5.09,.005),(.221,4.87,.0022),(.275,4.66,.00145))],.00172,5)
        else:
            p=instep(0,5.62,.0024)
            c.spindle(lace,Z,p.x,p.y,[(.0029,p.z-.0028),(.0048,p.z),(.0031,p.z+.0046)],8)
        if (style+foot)%3==0:
            # 趾头擦破露出两层短针，修补比母亲那双疏得多。
            for i in range(4):
                a=foot*(.59+.066*i)
                tube(c,edge,[instep(a,3.31,.0003),instep(a+.017,3.55,.0015),
                      instep(a+.022,3.79,.00035)],.00104,4)
    else:
        for s in (-1,1):
            tube(c,F,[instep(s*.61*(1-i/5),5.05+.67*i/10,.0014+.0022*sin(i*pi/10))
                      for i in range(11)],.0021,6)
    if mother:
        # 逐针跨过回折边缘，赤棕底与绒面错色；手缝补口只落在其中一只。
        for i in range(36):
            t=i*TAU/36
            path=[point(t+.049*(j-2),k) for j,k in enumerate((cuff[1],cuff[2],cuff[3],cuff[4],skin[9]))]
            tube(c,thread,path,.00142+.00013*cos(i*2.3),5)
        for i in range(41):
            t=TAU*i/41
            path=[point(t+d,(.992,-.009,1.,z,0,1)) for d,z in ((-.044,.013),(.01,.016),(.046,.021))]
            tube(c,thread,path,.00117,5)
        for i in range(19):
            t=pi*(1.06+.88*i/18)
            p=Vector(point(t,skin[4]))
            a=p.lerp(Vector(point(t+.033,skin[3])),.29)
            b=p.lerp(Vector(point(t-.026,skin[5])),.29)
            tube(c,F,[a,p+Vector((0,0,.00185)),b],.00135,5)
        # 小蝴蝶结的两端沿脚背下垂，打结处略向外脚偏移。
        for s in (-1,1):
            path=curves((0,0),((s*.018,.014),(s*.039,.016),(s*.031,.001),6),
                        ((s*.024,-.009),(s*.01,-.006),(0,.0015),6))
            tube(c,F,[(x,-.022+y,.084+.008*sin(i*pi/12)+.002*s) for i,(x,y) in enumerate(path)],.00238,7)
            tube(c,F,[(0,-.023,.084),(s*.009,-.032,.081),(s*.015,-.045,.076),
                      (s*.013,-.057,.072),(s*.018,-.067,.068)],.0019,6)
        c.spindle(L,Z,0,-.022,[(.004,.08),(.007,.084),(.005,.09)],10)
        if foot<0:
            for i in range(6):
                t=pi*(1.14+.034*i)
                u=Vector(point(t,skin[3]))
                v=Vector(point(t+.07,skin[2]))
                tube(c,F,[u,u.lerp(v,.5)+Vector((-.0015,-.0015,0)),v],.00136,6)
    else:
        # 用原有皮革与麻绳色交替做三五枚短缝，避开母亲独有的整圈密针。
        for i in range(3+style%3):
            t=pi*(1.44+.057*i+.09*foot)
            p=Vector(point(t,skin[4]))
            tube(c,thread if thread!=wool else edge,[
                p.lerp(Vector(point(t-.021,skin[3])),.28),
                p+Vector((0,-.001,.0014)),
                p.lerp(Vector(point(t+.024,skin[5])),.26)],.00146,4)
        if style in (1,3):
            # 后跟手拉耳，随皮口一起偏斜。
            c.trace(edge,X,[(.081,.073),(.092,.109),(.087,.118),(.079,.115),(.077,.094)],
                    .0025,-.005,.01)
        if style in (0,2,4):
            # 拇趾外侧，磨掉一段鞋面包边。
            side=1.219 if foot<0 else 1.78
            tube(c,edge,[point(pi*(side+i*.029),skin[2]) for i in range(4)],.0011,4)
    # 穿用后的塌口、外翻与趾头凹痕。所有缝线跟着楦面一起变形，保留平底接触。
    angle=.72*style+foot*.78
    for idx in range(start,len(c.v)):
        x,y,z=c.v[idx]
        rim=max(0,(z-.070)/.04)*max(0,min(1,(y+.016)/.042))
        wear=(.0047 if not mother else .0024)*rim
        dent=math.exp(-((y+.061)/.017)**2-((x-.014*foot)/.026)**2)
        # 靴口的局部塌陷和挤皱也作用在后贴、滚边、系带上，底面始终落在垫上。
        crease=(.0011+.0008*cos(angle))*sin(244*y+angle)*math.exp(-((y+.041)/.023)**2)
        contact=min(1,max(0,(z-.04)/.023))
        c.v[idx]=(x*(.958+.033*cos(angle)) + wear*sin(angle),
                  length*y + wear*cos(angle),
                  z*height - wear*(1+.77*sin(62*x+angle)) -
                  contact*(dent*(.003+.002*cos(angle))+crease))
    place(c,start,foot*spread,foot*stagger,0,radians(left if foot<0 else right))


# 铜片仍按登记等距，只有布垫和鞋履相对铜片略有错落。中心两位留给镜像交换。
PAD_SHIFT=(
    ((-.021,.019),(.012,.038),(0.,0.),(0.,0.),(.026,-.006),(-.014,.024)),
    ((.024,-.007),(-.016,.034),(-.003,.017),(.019,-.005),(-.017,.042),(.008,.011)),
    ((-.021,.024),(.015,-.006),(-.016,.036),(.014,.008)),
)


def shoe_layout():
    for k,(xs,y,z) in enumerate((((-1.95,-1.17,-.35,.35,1.17,1.95),-31.0,.22),
                   ((-1.55,-.93,-.31,.31,.93,1.55),-30.29,.44),
                   ((-1.15,-1.15/3,1.15/3,1.15),-29.54,.66))):
        for i,x in enumerate(xs):
            swap=(k==0 and i in (2,3))
            u,v=PAD_SHIFT[k][i]
            yield ('C' if swap else 'S'),k+1,i+1,x+u,y+v,z,(swap and x<0)


def shoes():
    # 每排相邻两双错开版型。每种素鞋使用三次，正反面两处对换仍精确落在垫心。
    groups=((2,0,5,3,1,4),(1,3,4,0,2,3),(4,2,1,0))
    yaw=((7,-11,2,-6,13,-4),(-9,6,-12,10,-1,12),(11,-5,-9,3))
    bank={}
    for group,tier,num,x,y,z,hero in shoe_layout():
        style=groups[tier-1][num-1]
        assert hero==(style==5)
        if style not in bank:
            pair=Carver()
            for s in (-1,1): shoe(pair,s,hero,style)
            bank[style]=pair.mesh('R12_Handlast_'+str(style))
        title='Mother' if hero else 'Wool'
        obj(f'R12_{group}_{title}_{tier}_{num}',bank[style],x,y,z+.0013,radians(yaw[tier-1][num-1]))


def press(c):
    # 桌底东侧凹龛。前后有真实净空，铜压直接落在上层石面。
    c.slab(T,Z,clip(0,0,.127,.078,.019),0,.033,.005)
    c.slab('Copper',Z,clip(0,0,.12,.073,.014),.032,.047,.005)
    c.trace(B,Z,clip(0,0,.101,.056,.009),.003,.046,.003,True)
    for s in (-1,1):
        c.spindle(T,Z,.073*s,0,[(.023,.046),(.025,.055),(.015,.069),(.015,.075)],16)
    arc=curves((-.073,.07),((-.065,.125),(.065,.125),(.073,.07),15))
    tube(c,'Copper',[(x,0,z) for x,z in arc],.012,10)
    for q in (-1,1):
        c.spindle(B,Y,.081*q,.023,[(.009,-.082),(.011,-.079),(.011,-.076)],12)


def bell(c):
    # 空心钟身、厚唇、击球藏在口内，反面失声保持原游戏逻辑。
    profile=[(.125,.001),(.138,.0),(.143,.006),(.143,.014),(.135,.021),
               (.127,.028),(.118,.042),(.102,.077),(.093,.111),(.086,.142),
               (.075,.164),(.059,.183),(.041,.193),(.025,.197),(.022,.196),(.021,.174),
               (.043,.17),(.062,.158),(.074,.139),(.086,.096),(.105,.043),(.12,.015)]
    c.shell(T,[[(x,y,h) for x,y in circle(0,0,r,36)] for r,h in profile],True)
    # 内壁与外壁间只在口缘闭合；不允许用圆面封死开口。
    for z,r in ((.013,.141),(.038,.122),(.131,.09),(.145,.086)):
        c.trace(B,Z,circle(0,0,r,36),.0035,z-.002,.004,True)
    c.spindle(B,Z,0,0,[(.042,.19),(.039,.201),(.029,.205),(.026,.218),(.022,.224)],24)
    c.trace(B,Y,circle(0,.263,.046,30,1.14),.009,-.009,.018,True)
    c.spindle(I,Z,0,0,[(.015,.03),(.021,.042),(.019,.054),(.006,.063),(.006,.192)],14)
    for k in range(12):
        j=len(c.v)
        c.slab(B,Y,[(0,.056),(-.009,.088),(0,.113),(.009,.088)],-.103,-.1,.0007)
        # 钟身弧度上的锤纹
        for i in range(j,len(c.v)):
            x,y,z=c.v[i]
            c.v[i]=x,y+.32*(z-.084),z
        place(c,j,yaw=TAU*k/12)


def pad(c,x,y,z,tier,index):
    # 里芯保持定高。鞋底向外是绷紧的缝线、两层窄卷边与被扯动的角。
    # 对换两席用同一平整着力面，鞋与布垫的登记中心不动。
    first=len(c.v)
    rng=Random(1200+tier*40+index)
    outline=clip(0,0,.153,.136,.021)
    pts=[]
    for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
        divs=5 if i%2==0 else 1
        for j in range(divs):
            t=j/divs
            pts.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
    tip=(tier*3+index*5)%len(pts)
    loose=(.0028,.0049,.0067,.0031)[(tier+index)%4]
    lifts=[]
    for i,p in enumerate(pts):
        distance=min((tip-i)%len(pts),(i-tip)%len(pts))
        lifts.append((rng.uniform(-.009,.01),rng.uniform(.00013,.00065)+loose*math.exp(-distance**2*.54)))
    def fold(scale,height,tension):
        return [(x+a*(scale+d*tension),y+b*(scale+d*tension),z+height+tension*lift)
                for (a,b),(d,lift) in zip(pts,lifts)]
    c.shell(F,[fold(.946,-.0002,0),fold(.985,.0001,.69),fold(1.,.0007,1.),
               fold(.985,.0028,1.),fold(.947,.0026,.25),fold(.935,.0013,0)])
    c.trace(Q,Z,clip(x,y,.141,.125,.019),.00158,z+.00095,.00103,True)
    # 前襟一小段回缝或补针。两端被掖进底布。
    if (tier+index)%4:
        u=rng.choice((-.094,-.018,.036))
        for j in range(rng.randrange(4,9)):
            a=x+u+j*.0084
            c.trace(Q,Z,[(a,y-.124),(a+.0046,y-.119)],.00093,z+.0011,.00116,False,True)
    if (tier+index)%3==0:
        for j in range(4):
            a=x+.074+j*.006
            c.trace(Q,Z,[(a,y-.123),(a+.003,y-.134),(a+.009,y-.141-.002*(j%3))],
                    .0012,z+.00074,.00156,False,True)
    # 放下布垫时各有偏斜，前缘给铜刻让位。线迹与折边随布一起转，登记位不动。
    yaw=((-6.,8.,-3.,4.,6.,-8.),(-6.,2.,-9.,5.,-3.,8.),(9.,-4.,-7.,2.))
    theta=radians(yaw[tier-1][index-1])
    ct,st=cos(theta),sin(theta)
    sx,sy=rng.uniform(.972,1.044),rng.uniform(.994,1.047)
    drift=rng.uniform(-.053,.053)
    pull=rng.uniform(-.009,.009)
    tuck=max(.0,abs(st)*.114+.136*(sy-1)-.011-PAD_SHIFT[tier-1][index-1][1])
    for j in range(first,len(c.v)):
        u,v,h=c.v[j]
        b=(v-y)*sy
        a=(u-x)*sx+drift*b+pull*(b/.14)**2
        c.v[j]=(x+a*ct-b*st,y+b*ct+a*st+tuck,h)


def altar():
    c=Carver()
    for i,(w,d) in enumerate(((4.6,3.3),(3.8,2.55),(3.,1.8))):
        z=i*.22
        c.block('Ashlar',-w/2+.027,w/2-.027,-d+.031,0,z,z+.177,.009)
        c.block('Basalt',-w/2+.017,w/2-.017,-d+.02,-.005,z+.152,z+.174,.004)
        c.block('Ivory',-w/2,w/2,-d,0,z+.174,z+.22,.006)
        c.trace(T,Z,[(x,y) for x,y in ((-w/2+.068,-.08),(-w/2+.068,-d+.064),
                    (w/2-.068,-d+.064),(w/2-.068,-.08))],.005,z+.219,.0017)
        for x in (-(w/2-.135),w/2-.135):
            c.slab(T,Y,[(x-.054,z+.085),(x,z+.037),(x+.054,z+.085),(x,z+.133)],
                   -d+.018,-d+.037,.003)
            c.spindle(B,Y,x,z+.085,[(.012,-d+.015),(.017,-d+.019),(.017,-d+.026)],12)
    # 十六个位置由嵌铜短刻和独立薄麻垫对应，无编号字样。
    for g,i,k,x,y,z,hero in shoe_layout():
        v=y+28
        pad(c,x,v,z,i,k)
        du,dv=PAD_SHIFT[i-1][k-1]
        c.slab(T,Z,clip(x-du,v-dv-.166,.062,.012,.005),z-.001,z+.0018,.0005)
    obj('R12_S_TieredOfferings',c,0,-28,0)
    c=Carver()
    # 对称柱列落在第三级，不包死两侧龛口。正面铜压跟随翻面。
    c.block(W,-.644,.644,-1.05,-.152,.671,1.541,.014)
    c.block(O,-.719,.719,-1.098,-.123,.663,.773,.01)
    c.block(O,-1.30,1.30,-1.116,-.112,1.434,1.552,.011)
    c.block(W,-1.37,1.37,-1.143,-.096,1.506,1.569,.009)
    for s in (-1,1):
        for x in (s*.64,s*1.225):
            for y in (-.99,-.246):
                c.block(W,x-.094,x+.094,y-.087,y+.087,.66,.737,.008)
                c.spindle(O,Z,x,y,[(.102,.732),(.108,.751),(.092,.775),(.078,.794),
                               (.067,.824),(.058,1.313),(.072,1.336),(.075,1.373),
                               (.098,1.395),(.108,1.409),(.094,1.442)],16,pi/16)
                for z,r in ((.787,.084),(.818,.074),(1.333,.077),(1.392,.097)):
                    c.spindle(T,Z,x,y,[(r,z-.007),(r+.003,z),(r,z+.008)],16)
        c.block(W,s*.929-.285,s*.929+.285,-.247,-.164,.728,1.441,.006)
        panel(c,s*.93,1.078,.41,.551,-.247,-1,O,H)
        a=.929
        c.trace(T,Y,pointed(s*a,1.125,.222,.287,10),.017,-1.013,-.03)
        # 实心拱肩连接边柱，弧线下方保持开敞。
        for q in (-1,1):
            x=s*.93+q*.221
            c.slab(W,Y,[(x+q*.047,1.064),(x-q*.026,1.064),(x-q*.114,1.328),
                        (x-q*.225,1.399),(x-q*.225,1.441),(x+q*.058,1.441)],-1.026,-.951,.004)
        panel(c,s*.265,1.11,.446,.561,-1.05,-1,O,H,True)
        c.trace(T,Y,pointed(s*.265,1.192,.173,.164,10),.006,-1.068,-.008)
    c.slab('Ivory',Z,clip(0,-.62,1.45,.575,.055),1.559,1.66,.013)
    # 铜线咬住石材的直立边，避开上下倒角。
    c.trace(T,Z,clip(0,-.62,1.45,.575,.055),.0034,1.58,.009,True)
    c.trace(T,Z,clip(0,-.62,1.403,.535,.035),.005,1.659,.0015,True)
    obj('R12_S_CanopiedTable',c,0,-28,0)
    c=Carver()
    press(c)
    obj('R12_C_CopperPress',c,.95,-28.9,.66)
    c=Carver()
    bell(c)
    obj('R12_C_OfferingBell',c,-.55,-28.5,1.66,.19)


def shelf_plan():
    for s,side in ((-1,'W'),(1,'E')):
        for i,y in enumerate((29.9,33.2,36.5,39.8,43.1,33.6,37.4)):
            inner=i>=5
            v=(i+(1 if s>0 else 0))%(2 if inner else 4)+(4 if inner else 0)
            yield side+str(i+1),s*(3.35 if inner else 6.32),-y,-90*s,v


def seal(c,x,y,z,r=.029):
    # 让蜡从铜模边缘挤出，留下参差的肩与一枚压出的阴阳圈。
    rings=[]
    for d,a in ((0,.91),(-.005,1),(-.009,.93),(-.01,.71)):
        rings.append([(x+r*a*cos(k*TAU/13)*(1+.117*sin(k*17)),y+d,
                       z+r*a*sin(k*TAU/13)*(1+.099*cos(k*7))) for k in range(13)])
    c.shell(V,rings)
    c.trace(V,Y,circle(x,z,r*.53,11),.002,y-.009,-.003,True)
    c.slab(V,Y,[(x,z+r*.36),(x+.005,z),(x,z-r*.36),(x-.005,z)],y-.014,y-.009)


def parcel(c,x,z,y=-.051,w=.417,h=.243,batch=0):
    # 两道压痕夹住织边，错开的经纬带把不同批次的蜡封收在前侧。
    j=len(c.v)
    a=w*.5
    light=('Pearl',F,Q,F)[batch%4]
    tape=(Q,W,F,'Earth')[batch%4]
    shape=clip(0,0,a,.198,.023)
    profile=((.0,.93),(.014,1.),(h*.46,.991),(h*.525,.964),(h*.59,.993),(h-.013,1.),(h,.935))
    c.shell(light,[[(u*r,v*r,d) for u,v in shape] for d,r in profile])
    for u in (-a*.52,a*.52):
        c.block(tape,u-.013,u+.013,-.202,.202,.002,h+.003,0)
    c.block(tape,-a-.002,a+.002,-.203,.203,h*.475,h*.58,0)
    # 凹折和线头落在外层。第二摞重心略偏，包带仍压在底摞上。
    for p in (-1,1):
        c.slab(Q if light!=Q else W,Y,[(p*.022,h*.088),(p*a*.83,h*.158),
                 (p*a*.69,h*.161)],-.1997,-.193)
    sign=(-1 if batch%3==1 else 1)
    u=a*.52*sign
    c.slab('Pearl' if light==Q else F,Y,[(u-.036,h*.61),(u+.036,h*.61),(u+.033,.036),
                (u+.011,.029),(u+.002,.036),(u-.009,.024),(u-.036,.032)],-.211,-.202)
    seal(c,u,-.21,h*.5,.025)
    place(c,j,x,y,z,(-.044,.019,.059,-.017)[batch%4])


def urn(c,x,y,z,mat,scale):
    j=len(c.v)
    c.spindle(mat,Z,0,0,[(.074,0),(.08,.014),(.08,.039),(.116,.09),(.133,.162),
                        (.126,.228),(.099,.274),(.062,.297),(.059,.322),(.071,.329),
                        (.072,.345),(.06,.352)],12)
    c.spindle(Q,Z,0,0,[(.098,.275),(.092,.284),(.079,.292)],12)
    c.spindle(F,Z,0,0,[(.079,.31),(.071,.335),(.073,.356),(.061,.363)],11)
    c.spindle(Q,Z,0,0,[(.073,.317),(.075,.328)],11)
    for i in range(j,len(c.v)):
        c.v[i]=tuple(scale*q for q in c.v[i])
    place(c,j,x,y,z)


def bolts(c,x,z,batch):
    # 各卷按实径相切，两只底卷着板，顶卷同时落在两只底卷上。
    j=len(c.v)
    style=batch%4
    a,b,r=((.089,.104,.087),(.098,.094,.107),(.105,.089,.081),(.092,.098,.092))[style]
    half=sqrt(a*b)
    dx,dz=2*half,b-a
    d=a+b
    p=((a+r)**2-(b+r)**2+d*d)/(2*d)
    q=sqrt((a+r)**2-p*p)
    disks=[(-half,a,a),(half,b,b),(-half+(dx*p-dz*q)/d,a+(dz*p+dx*q)/d,r)]
    cloth=(('Pearl',Q,V),(V,F,'Pearl'),(Q,V,F),(F,'Earth','Pearl'))[style]
    # 顶卷有时比下面两卷缩进几厘米，最外层回卷处露出磨旧的短边。
    for k,(u,h,rad) in enumerate(disks):
        d=-.307+.014*((batch+3*k)%5)
        colour=cloth[k]
        edge=F if colour in (V,Q,'Earth') else Q
        c.spindle(colour,Y,u,h,[(rad*.91,d),(rad,d+.009),(rad,.17),(rad*.94,.179)],16)
        spiral=[(u+cos(t*.686+batch)*rad*(.055+t*.049),
                 h+sin(t*.686+batch)*rad*(.055+t*.049)) for t in range(18)]
        c.trace(edge,Y,spiral,.0036,d+.0004,-.0039,False,True)
        if k==2:
            # 布尾从上卷身侧落下，端面两层不同厚度的翻折。
            angle=.25 if batch%2==0 else 2.89
            pts=[(u+rad*cos(angle+t*.17),h+rad*sin(angle+t*.17)) for t in range(7)]
            c.trace(edge,Y,pts,.004,d+.007,-.015)
    # 绳带沿三圆的外公切线绕束，两个约束位置不完全平行。
    outline=[]
    for i in range(15):
        co,si=cos(i*TAU/15),sin(i*TAU/15)
        u,h,rr=max(disks,key=lambda c:c[0]*co+c[1]*si+c[2])
        outline.append((u+co*(rr+.002),max(.003,h+si*(rr+.002))))
    for idx,y in enumerate((-.214+.011*(batch%3),.054)):
        strap=Q if style in (1,3) else F
        c.trace(strap,Y,outline,.0048,y,-(.018 if idx else .028),True)
    # 从前一道束带引到卷头的系签，缺角与交叉线在夜色里仍保持轮廓。
    u,h,r=disks[2]
    x0=u+(.049 if style%2 else -.047)
    c.block(Q,x0-.009,x0+.009,d-.013,-.194,h+r-.017,h+r-.006,0)
    c.slab(F if colour=='Pearl' else 'Pearl',Y,
           [(x0-.017,h+r-.009),(x0+.017,h+r-.009),(x0+.024,h+.002),
            (x0+.008,h+.009),(x0-.009,h-.003)],d-.016,d-.009)
    c.spindle(V,Y,x0+.001,h+.046,[(.013,d-.023),(.016,d-.015)],8)
    place(c,j,x,0,z)


def drawer(c,x,z):
    c.block(O,x-.245,x+.245,-.257,.212,z,z+.308,.006)
    c.block(W,x-.256,x+.256,-.275,.218,z+.304,z+.35,.005)
    c.trace(W,Y,rect(x-.207,z+.036,x+.207,z+.271),.012,-.256,-.009,True)
    # 铰接拉环的提钮穿进背牌，铜片两端埋钉。两类匣面对应存放批次。
    if (x>0)==(z>.55):
        c.slab(T,Y,[(x-.068,z+.23),(x-.043,z+.175),(x-.029,z+.126),
                   (x,z+.101),(x+.029,z+.126),(x+.043,z+.175),(x+.068,z+.23),
                   (x+.024,z+.238),(x,z+.256),(x-.024,z+.238)],-.273,-.252,.002)
    else:
        c.slab(T,Y,clip(x,z+.19,.057,.063,.012),-.273,-.252,.002)
    c.trace(T,Y,circle(x,z+.163,.041,14,.83),.007,-.279,-.013,True)
    c.spindle(T,Y,x,z+.207,[(.012,-.294),(.019,-.28),(.018,-.264)],9)
    for s in (-1,1):
        c.spindle(W,Y,x+s*.035,z+.217,[(.006,-.276),(.008,-.271)],7)
    c.slab(W,Y,[(x-.005,z+.178),(x-.009,z+.15),(x+.009,z+.15),(x+.005,z+.178)],-.275,-.272)


def depot(v):
    c=Carver()
    inner=v>=4
    a=1.091 if inner else 1.145
    count=3 if inner else 4
    top=.141+.57*count
    for i in (-1,0,1):
        x=i*a
        for q in (-1,1):
            y=q*.254
            c.block(W,x-.044,x+.044,y-.042,y+.042,0,top,.006)
            c.block(T,x-.05,x+.05,y-.049,y+.049,.043,.109,.004)
            for z in (.115,top-.063):
                c.spindle(O,Y,x,z,[(.013,y-.047),(.013,y+.047)],6)
        c.block(W,x-.026,x+.026,-.25,.25,.068,top-.024,0)
    for k in range(count+1):
        z=.141+.57*k
        c.block(O,-a-.049,a+.049,-.322,.318,z-.052,z,.006)
        c.block(W,-a-.048,a+.048,-.331,-.317,z-.057,z-.023,.003)
    # 压檐分成榫头、阴线和突唇三个读得出的断面，下面的小托肩承接立柱。
    c.shell(W,[[(u,w,top+h) for u,w in clip(0,-.004,a+d,b,.019)]
               for d,b,h in ((.05,.322,-.004),(.056,.331,.009),(.049,.324,.016),
                             (.069,.345,.029),(.072,.346,.041),(.066,.34,.049))])
    c.trace(O,Z,clip(0,-.004,a+.042,.312,.022),.006,top+.048,.004,True)
    for x in (-a,0,a):
        c.slab(O,Y,[(x-.049,top-.148),(x+.049,top-.148),(x+.049,top-.115),
                    (x+.076,top-.071),(x+.076,top-.054),(x-.076,top-.054),
                    (x-.076,top-.071),(x-.049,top-.115)],-.329,-.287,.004)
        c.slab(T,Y,[(x-.023,top-.095),(x,top-.122),(x+.023,top-.095),(x,top-.068)],
               -.332,-.326,.001)
    for sign in (-1,1):
        # 压檐下不同批次的空白铜签。朝向由货架本身决定。
        pos=sign*(a*.5+(.067 if v%2 else -.032))
        c.slab(T,Y,clip(pos,top-.026,.105,.024,.009),-.34,-.324,.002)
        c.block(W,pos-.084,pos+.084,-.342,-.339,top-.037,top-.015,0)
    # 后斜撑和横挡留下通透背面，内排不做整板遮挡藏点。
    for s in (-1,1):
        c.trace(O,Y,[(s*.04,top-.091),(s*(a-.04),.196)],.038,.231,.052)
        for k in range(count):
            z=.141+.57*k
            c.block(W,min(0,a*s),max(0,a*s),.206,.239,z+.086,z+.138,0)
    rng=Random(712+v)
    for k in range(count):
        z=.141+.57*k
        for i in range(2):
            x=a*(i-.5)
            shape=(i*2+k+v)%5
            if shape==0:
                for t in (-1,1):
                    drawer(c,x+.266*t,z)
            elif shape==1:
                bolts(c,x-.257,z,v*3+2*k+i)
                parcel(c,x+.228,z,batch=v+k+i)
            elif shape==2:
                for t in range(3):
                    urn(c,x+.31*(t-1),rng.uniform(-.13,-.023),z,'Earth' if t!=1 else W,rng.uniform(.74,1.155))
            elif shape==3:
                drawer(c,x-.21,z)
                urn(c,x+.253,-.13,z,'Earth',.875)
            else:
                parcel(c,x-.25,z,h=.211,batch=k+v+1)
                parcel(c,x-.236,z+.214,y=-.019,w=.385,h=.207,batch=k+v+3)
                if (v+k)%2:
                    drawer(c,x+.243,z)
                else:
                    c.spindle(T,Z,x+.191,-.034,[(.091,z),(.085,z+.016),(.029,z+.05),(.024,z+.174),
                              (.09,z+.207),(.119,z+.288),(.107,z+.291),(.089,z+.238),(.022,z+.204)],14)
    return c


def stores():
    library={}
    for name,x,y,a,v in shelf_plan():
        if v not in library: library[v]=depot(v).mesh('R12_Inventory_'+str(v))
        obj('R12_C_Store_'+name,library[v],x,y,0,radians(a))


def crates():
    # 梯口货箱留在巡线上方，侧边走道横穿 35.50。近台两箱不压上首级。
    return [(2.275,-40.68,.0,.17),(-2.51,-40.03,.0,-.13),(-2.43,-32.03,.0,.21),
            (2.43,-31.89,.0,-.123)]


def case(c):
    for k in range(4):
        y=-.326+.163*k
        c.block(O,-.418,.418,y,y+.161,.522,.566,.004)
        z=.04+.121*k
        c.block(O,-.39,.39,-.305,.305,z,z+.119,.003)
    c.block(W,-.412,.412,-.322,.322,0,.051,.006)
    for s in (-1,1):
        x=.353*s
        c.block(W,x-.035,x+.035,-.327,.327,.028,.533,.006)
        c.block(I,x-.023,x+.023,-.331,.331,.006,.572,.002)
        for y in (-.333,.333):
            for z in (.078,.486,.545):
                c.spindle(T,Y,x,z,[(.01,y-.006),(.01,y+.006)],8)
        c.block(T,-.056,.056,s*.316-.018,s*.316+.018,.408,.568,.006)
        c.trace(I,Y,circle(0,.435,.031,14),.007,.336*s,.018*s,True)
        c.spindle(T,Y,0,.481,[(.013,s*.345-.018),(.013,s*.345+.018)],10)
        c.block(O,x-.042,x+.042,-.203,.203,.567,.588,.005)
    c.block(Q,-.012,.012,-.343,.343,.018,.579,.002)
    seal(c,0,-.34,.383,.039)


def cask(c):
    profile=[(.271,0),(.297,.119),(.326,.346),(.326,.53),(.298,.812),(.274,.918)]
    for j in range(16):
        a,b=(j+.009)*TAU/16,(j+.991)*TAU/16
        c.shell(O if j%4 else D,[[(cos(t)*r1,sin(t)*r1,z) for t,r1 in
                         ((a,r-.027),(a,r),(b,r),(b,r-.027))] for r,z in profile])
    for z in (.012,.886):
        c.spindle(W,Z,0,0,[(.265,z),(.265,z+.018)],16)
        for u in (-.16,-.08,0,.08,.16):
            v=sqrt(.247**2-u*u)
            c.block(O,u-.002,u+.002,-v,v,z+.017,z+.019,0)
    c.spindle(O,Z,.074,.047,[(.038,.902),(.035,.92)],12)
    for z,r in ((.069,.29),(.203,.312),(.678,.317),(.836,.297)):
        c.spindle(I,Z,0,0,[(r,z-.023),(r+.002,z+.023)],16)
        for s in (-1,1):
            c.spindle(T,Y,0,z,[(.012,r*s-.011),(.012,r*s+.012)],8)


def sack(c,n):
    # 沿承重点压扁，收口褶子的相位在侧面连续。
    rng=Random(n*43)
    rings=[]
    for r,z,d in ((.193,0,.008),(.268,.028,.013),(.292,.146,.021),(.304,.282,.02),
                  (.278,.506,.018),(.223,.601,.013),(.155,.651,.021),(.071,.688,.009),
                  (.059,.728,.008),(.13,.824,.024),(.093,.809,.018),(.034,.733,.004)):
        ring=[]
        for i in range(20):
            a=TAU*i/20
            rr=r+d*(.61*sin(8*a+z*3)+.38*cos(5*a-z))
            ring.append((rr*cos(a)+.065*z,rr*sin(a)*.87,z+.38*d*sin(5*a) if z else 0))
        rings.append(ring)
    c.shell(F if n%3 else Q,rings)
    for i in (0,10):
        tube(c,D,[ring[i] for ring in rings[1:8]],.005,5)
    for z in (.694,.707,.72):
        c.spindle(Q,Z,.045,0,[(.071,z-.007),(.074,z),(.07,z+.007)],12)
    tube(c,Q,[(.053,-.068,.717),(.093,-.107,.66),(.12,-.18,.6),(.104,-.216,.529)],.008,6)
    seal(c,.105,-.22,.523,.027)
    place(c,0,yaw=rng.uniform(-.88,.88))


BARRELS=((-2.495,-41.16),(-3.21,-41.28),(3.19,-41.175),(3.05,-40.18))
BAGS=((3.27,-31.48),(3.86,-31.14),(-3.48,-31.33),(-3.90,-31.94),(-2.071,-42.005))


def freight():
    c=Carver()
    case(c)
    case_me=c.mesh('R12_Ironbound')
    for k,(x,y,z,yaw) in enumerate(crates()):
        obj(f'R12_C_Chest_{k+1}',case_me,x,y,z,yaw)
    # 梯口叠放的第二只箱子居中受力。
    obj('R12_C_Chest_5',case_me,2.273,-40.68,.588,.075)
    c=Carver()
    cask(c)
    me=c.mesh('R12_BentStaves')
    for k,(x,y) in enumerate(BARRELS):
        obj(f'R12_C_Cask_{k+1}',me,x,y,0,k*1.94)
    c=Carver()
    for n,(x,y) in enumerate(BAGS):
        b=Carver()
        sack(b,n)
        place(b,0,x,y)
        p=len(c.v)
        c.v.extend(b.v)
        c.f.extend(tuple(i+p for i in f) for f in b.f)
        for key in b.slots:
            if key not in c.slots: c.slots.append(key)
        c.index.extend(c.slots.index(b.slots[i]) for i in b.index)
    obj('R12_C_TiedBags',c)


def forgotten_work():
    # 课桌腹板间收起习作，搭扣和背带从抽屉口垂下来，后排藏位不放。
    c=Carver()
    chosen={'E21':-.298,'W31':.32,'W52':-.35,'E42':-.292,'E51':.357}
    for name,x,y,yaw,v in desk_plan():
        if name not in chosen: continue
        j=len(c.v)
        c.slab(L,Z,clip(0,0,.163,.105,.017),0,.071,.006)
        c.block(P,-.146,.146,.096,.11,.018,.057,.002)
        c.slab(O,Y,[(-.158,.076),(-.155,.043),(-.12,.027),(.115,.027),(.157,.041),
                (.157,.076)],.11,.119,.002)
        c.slab(O,Z,clip(0,0,.163,.119,.009),.068,.076,.002)
        for s in (-1,1):
            u=.099*s
            c.block(W,u-.011,u+.011,.118,.124,.005,.075,.001)
            c.trace(B,Y,rect(u-.017,.025,u+.017,.052),.0025,.122,.004,True)
            c.spindle(B,Y,u,.051,[(.004,.121),(.004,.128)],8)
        # 一条皮带由两侧铜环悬垂。截面保持扁平，低点高于膝部活动区。
        points=curves((-.151,.048),((-.154,-.056),(-.087,-.106),(.012,-.111),9),
                                   ((.091,-.112),(.145,-.058),(.15,.048),8))
        c.trace(L,Y,points,.009,.117,.006)
        for u in (-.15,.15):
            c.trace(B,Y,circle(u,.048,.015,12),.003,.114,.012,True)
        place(c,j,chosen[name],.006,.57)
        place(c,j,x,y,8,yaw)
    obj('R05_C_FineSatchels',c)


def register():
    c=Carver()
    # 两只浅足杯沿用供桌烛群以外的空位，桌心放带蜡封的清册。
    for s in (-1,1):
        x=1.235*s
        c.spindle(T,Z,x,.327,[(.074,0),(.083,.007),(.083,.016),(.063,.022),(.033,.032),
                    (.022,.062),(.017,.137),(.028,.147),(.027,.166),(.047,.177),(.098,.216),
                    (.112,.257),(.114,.297),(.104,.297),(.101,.262),(.089,.228),
                    (.043,.19),(.009,.184)],18)
        c.trace(B,Z,circle(x,.327,.11,18),.004,.289,.008,True)
        c.trace(B,Z,circle(x,.327,.024,16),.005,.153,.008,True)
    book(c,L,.148,-.14,0,-.09,.29,.382,.072)
    c.block(Q,.125,.152,-.347,.065,.006,.078,.002)
    c.block(Q,-.017,.307,-.195,-.175,.006,.079,.001)
    j=len(c.v)
    seal(c,0,0,0,.044)
    place(c,j,.139,-.186,.078,pitch=-pi/2)
    obj('R12_C_SealedRegister',c,0,-28.62,1.66)


def build():
    desks()
    boards()
    library_bank()
    rostrum()
    forgotten_work()
    shoes()
    altar()
    register()
    stores()
    freight()
    bpy.context.view_layer.update()
    for room in ('R05','R12'):
        items=[o for o in bpy.context.scene.objects if o.name.startswith(room+'_')]
        # World7 的实际基数，按房间限制新增对象与含实例面数。
        old_objects,old_tris=(37,134814) if room=='R05' else (45,216464)
        assert 10<=len(items)<=old_objects+8
        count=sum(len(o.data.loop_triangles) for o in items)
        assert 120000<=count<=old_tris+70000,(room,count)
        for o in items:
            assert o.name[4:6] in ('C_','S_') and not o.parent and not o.modifiers
            assert o.matrix_world.to_3x3().determinant()>.999
            bounds=(6,63,78,7.98,11.2) if room=='R05' else (7,28,45,-.01,2.6)
            w,a,b,h,k=bounds
            for p in o.bound_box:
                x,y,z=o.matrix_world@Vector(p)
                assert abs(x)<w and a-.003<=-y<=b+.003 and h<=z<=k,(o.name,x,y,z)
