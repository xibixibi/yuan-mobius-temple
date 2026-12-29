"""R06 • 焰叶与盲拱。米制，家具原点在坐面中线正下方，坐者面向局部 -Y。
总装只调用 build()。检查、碰撞清单和示意渲染都在 proof/check05.py 单独执行。
"""
import math
from math import cos, sin, pi, hypot, radians, tan
import bpy
import bmesh
import numpy as np

O, W, G, V = 'Oak', 'Walnut', 'Gilt', 'Wine'
PALETTE = {O:(.158,.063,.028), W:(.072,.024,.015), G:(.51,.266,.073), V:(.238,.014,.033)}
PALETTE.update(Honey=(.31,.145,.050), Parchment=(.64,.43,.23), Cord=(.39,.205,.078), Scarlet=(.336,.026,.022))
LEAN = tan(radians(11))
# 固定仪轨牌和落地烛台所在的两跨单独定距，横廊中心仍走 s=93.50。
ROWS = (85.55, 88.00, 89.53, 91.06, 92.59, 95.15, 96.73, 98.31, 99.89, 101.47)
MID = 2.93
PEW_HALF = 1.09
STALL_STEP = .72
FLOOR = 8.


def placements():
    for i, s in enumerate(ROWS, 1):
        for side, name in ((-1, 'W'), (1, 'E')):
            yield 'Pew', f'Pew_{name}{i:02}', side*MID, -s, 0
    for side, name in ((-1, 'W'), (1, 'E')):
        yield 'Choir', f'ChoirPair_{name}', side*3.625, -104.965, -side*90
        yield 'Chair', f'CeremonialChair_{name}', side*3.68, -81.94, -side*32


def x_plane(u,v,h):
    return h,u,v


def z_plane(u,v,h):
    return u,v,h


def back(u,v,h):
    # 背板正面基准。沿高度向北倾，前侧没有贴花或横档顶住肩胛。
    return u, .205+(v-.43)*LEAN+h, v


def side(x, sign=1):
    return lambda u,v,h: (x+sign*h,u,v)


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
        me=bpy.data.meshes.new('R06_Seating_'+name)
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


def tint(c,idx,material):
    if material not in c.slots:
        c.slots.append(material)
    c.index[idx]=c.slots.index(material)


def quilt(c,plane,point,height,base,hems,nx=24,ny=20):
    """连续放样的软包。面料在嵌线、回折与底皮之间闭合，褶皱走向由钉位确定。"""
    k=len(c.v)
    start=len(c.f)
    for j in range(ny+1):
        for i in range(nx+1):
            a,b=point(2*i/nx-1,2*j/ny-1)
            c.v.append(plane(a,b,height(a,b)))
    for j in range(ny):
        for i in range(nx):
            p=k+j*(nx+1)+i
            # 真实三角，避免非共面格在引擎里取另一对角线。
            q=[p,p+1,p+nx+2,p+nx+1]
            if (i+j)%2:
                q=q[1:]+q[:1]
            c.f.extend([(q[0],q[1],q[2]),(q[0],q[2],q[3])])
    edge=[(i,0) for i in range(nx)]+[(nx,j) for j in range(ny)]
    edge+=[(i,ny) for i in range(nx,0,-1)]+[(0,j) for j in range(ny,0,-1)]
    ids=[k+j*(nx+1)+i for i,j in edge]
    line=[point(2*i/nx-1,2*j/ny-1) for i,j in edge]
    ns=normals(line,True)
    n=len(ids)
    seam=[]
    for d,z,mat in hems:
        nxt=[]
        for (a,b),(dx,dy) in zip(line,ns):
            dd=d+.00065*sin(44*a+23*b)
            nxt.append(len(c.v))
            c.v.append(plane(a-dx*dd,b-dy*dd,z+.0009*cos(a*41-b*24)))
        if mat:
            seam.extend((len(c.f)+i,mat) for i in range(n))
        c.f.extend((ids[i-1],ids[i],nxt[i],nxt[i-1]) for i in range(n))
        ids=nxt
    center=len(c.v)
    c.v.append(plane(*point(0,0),base))
    c.f.extend((ids[i],ids[i-1],center) for i in range(n))
    if V not in c.slots:
        c.slots.append(V)
    c.index.extend([c.slots.index(V)]*(len(c.f)-start))
    for idx,mat in seam:
        tint(c,idx,mat)


def bolster(c,x0,x1,y0,y1,z0,z1):
    """坐压留下稍偏心的浅窝。前侧缝绳起伏与坐窝同向，包边受挤后凸出。"""
    mid=(x0+x1)*.5
    spin=1 if mid>=0 else -1
    w=(x1-x0)*.5-.015
    center=(y0+y1)*.5
    depth=(y1-y0)*.5-.015
    def point(u,v):
        return mid+w*u*(1-.029*v**10),center+depth*v*(1-.046*u**10)
    def shape(a,b):
        x=a-mid
        u=x/w
        v=(b-center)/depth
        t=math.exp(-((x-.036*spin)/.137)**2-((b-.066)/.111)**2)
        # 受压点两侧回弹。保留中央坐骨的接触高度，并在常用侧形成更深的窝。
        bump=.009 if mid<0 else .0067
        z=z1+bump*(math.exp(-(.036/.137)**2-(.008/.111)**2)-t)
        z-=.012*(abs(u)**5+.90*abs(v)**6)+.004*math.exp(-((b+.14)/.068)**2)
        z-=.004*math.exp(-((b-.085)/.076)**2)*(1-math.exp(-(x/.08)**2))
        for xk,s in ((-.18,.29),(-.11,-.26),(.114,.17),(.18,-.34)):
            z-=.005*math.exp(-((x-xk-s*(b+.17))/.016)**2-((b+.17)/.064)**2)
        # 坐骨接触区域受压趋平，余量向两侧转移。
        weight=math.exp(-(x/.112)**6-((b-.074)/.056)**4)
        return (1-weight)*(z+.001*sin(38*x)*sin(19*b))+weight*(z1-.00011)
    quilt(c,z_plane,point,shape,z0,[(.007,z1-.021,None),(.011,z1-.029,None),
              (.014,z1-.031,W),(.014,z1-.034,W),(.011,z1-.036,None),
              (.009,z0+.010,None),(.002,z0,None)],28,22)
    # 缝线收头与几针补线留在坐垫前角，避开膝窝。
    for i in range(7):
        xx=mid+spin*(w-.090+i*.009)
        y=y0+.015+depth*.046*((xx-mid)/w)**10
        zz=z1-.031+.0009*cos(xx*41-y*24)
        c.spindle('Cord',lambda a,b,h:(a,y-h,b),xx,zz,[(.0014,.005),(.0016,.0155)],6)
        c.trace('Cord',lambda a,b,h:(a,y-h,b),[(xx,zz),(xx+spin*.006,zz-.001)],.001,.009,.008,fine=True)


def back_pad(c,plane,x,pw,v):
    """软背以八个下陷拉扣固定，拉扣之间回弹，斜褶消失在外圈包边前。"""
    top=v+.057
    low=.611
    span=top-low
    def point(u,b):
        z=low+.5*span*(1+b)-(.044*u*u+.007*u**6)*((1+b)/2)**1.5+.010*u**10*((1-b)/2)**4
        return x+u*(pw-.015-.004*b**6),z
    buttons=[(x+i*pw*.304,.658+row*(v-.665)/2)
             for row in range(3) for i in range(-2+(row%2),3,2)]
    def shape(a,b):
        u=(a-x)/(pw-.015)
        z=(b-low)/span
        lift=.029+.003*cos((z-.54)*pi)-.010*(abs(u)**7+abs(2*z-1)**7)
        for bx,bz in buttons:
            dx,dy=a-bx,b-bz
            lift-=.014*math.exp(-(dx*dx+dy*dy)/.00092)
            lift-=.0031*math.exp(-((abs(dx)-abs(dy)*1.33)/.011)**2-(dx*dx+dy*dy)/.005)
        return lift
    quilt(c,plane,point,shape,.001,[(.006,.016,None),(.009,.013,W),
          (.008,.010,W),(.007,.006,None),(.001,.001,None)],32,24)
    for u,z in buttons:
        c.spindle(V,plane,u,z,[(.010,.007),(.011,.017),(.007,.020)],10)
    for k in (-1,1):
        for z in (.642,v-.033):
            c.spindle(W,plane,x+k*(pw-.039),z,[(.007,.011),(.008,.027),(.004,.030)],9)


def press_pad(c,alternate):
    """跪垫。截面一体包过止口；不同跪痕深浅不对称，磨低的双窝之间留一道隆起。"""
    stations=(-.7905,-.2635,.2635,.7905)
    pressure=(.014,.006,.011,.004) if alternate else (.008,.011,.005,.015)
    xs=[-1.074,-1.066,-1.049]
    for center in stations:
        xs.extend(center+q for q in (-.199,-.136,-.093,-.048,.005,.065,.108,.158,.206))
    xs.extend([1.049,1.066,1.074])
    lines=[]
    for x in xs:
        # 滚边、侧带、包角和双膝压痕共边，减少看不见的内层。
        end=max(0,(abs(x)-1.049)/.025)**2
        shift=.0013*sin(28*x)+.001*cos(15*x)
        ctr=.4565
        edge=.1095-.019*end
        line=[(x,ctr-edge+.008,.110),(x,ctr-edge,.127),(x,ctr-edge+.003,.147-.009*end)]
        for u in (-.86,-.58,-.22,.14,.55,.86):
            z=.164-.009*(u**4)-.016*end
            for i,(origin,d) in enumerate(zip(stations,pressure)):
                xx=x-origin+u*.010
                z-=d*(math.exp(-((xx+.099)/.065)**2)+.85*math.exp(-((xx-.112)/.070)**2))*math.exp(-((u+.12*cos(i))/.69)**2)
            line.append((x,ctr+u*edge,z+shift*u*.38))
        line.extend([(x,ctr+edge-.003,.148-.009*end),(x,ctr+edge-.001,.139+shift-.005*end),
                     (x,ctr+edge+.002,.135+shift-.005*end),(x,ctr+edge,.131+shift-.005*end),
                     (x,ctr+edge-.002,.120),(x,ctr+edge-.008,.110)])
        lines.append(line)
    first=len(c.f)
    c.shell(V,lines)
    for i in range(len(xs)-1):
        for j in (10,11):
            tint(c,first+i*len(lines[0])+j,W)


def palm(c,x,curve,width,base=.011):
    """从扶手卷鼻至靠背的弧形压条，握持处磨平、露浅木。"""
    normals2=normals(curve,False)
    profile=[(-1,-.68),(-1,.28),(-.78,.84),(-.35,1.04),(.44,1.04),(.85,.80),(1,.25),(1,-.68)]
    rows=[]
    for i,((y,z),(ny,nz)) in enumerate(zip(curve,normals2)):
        t=i/(len(curve)-1)
        grip=math.exp(-((t-.34)/.20)**2)
        ring=[]
        for a,b in profile:
            q=base*(b-.22*grip*max(b,0))
            xx=x+width*(a-.056*grip*sin(6*a+t*7))
            ring.append((xx,y+q*ny,z+q*nz))
        rows.append(ring)
    first=len(c.f)
    c.shell(W,rows)
    for i in range(len(curve)-1):
        for j in (1,2,3,4,5):
            t=(i+.5)/(len(curve)-1)
            warm=(.17<t<.50 and j in (2,3)) or (.24<t<.40 and j==4)
            tint(c,first+len(profile)*i+j,'Honey' if warm else O)


def ember(c,plane,u,v,h,s=1):
    # 种子状焰芯，围绕它的两片叶共用一条向上的曲线。
    for k in (-1,1):
        line=curves((0,-.106),((-.018,-.072),(-.11,-.048),(-.063,.048),6),
                    ((-.049,.081),(-.015,.066),(-.009,.128),5),
                    ((-.005,.058),(-.046,.043),(-.038,.012),4),
                    ((-.034,-.026),(-.005,-.046),(0,-.106),4))[:-1]
        # 叶尖保留棱脊，两瓣不共面叠合。
        line=[(u+k*s*(.006-a),v+s*b) for a,b in line]
        c.slab(O,plane,line,h-.002,h+.010*s)
        c.trace(W,plane,[(u+k*s*x,v+s*y) for x,y in
                         ((.011,-.085),(.057,-.032),(.064,.007),(.052,.044),(.029,.078))],
                .003*s,h+.009*s,.005*s,fine=True)
    c.slab(G,plane,[(u+s*x,v+s*y) for x,y in
                   ((0,-.045),(.017,-.012),(.015,.014),(0,.058),(-.015,.014),(-.017,-.012))],
           h-.002,h+s*.011,.002*s)


def rosette(c,plane,u,v,h,r):
    c.spindle(W,plane,u,v,[(r,h-.003),(r,h+.004),(.9*r,h+.013),(.71*r,h+.014)],20)
    c.trace(G,plane,circle(u,v,.79*r,20),.003,h+.011,.005,True,True)
    for i in range(6):
        a=i*pi/3+pi/6
        contour=[(u+r*(cos(a)*x-sin(a)*y), v+r*(sin(a)*x+cos(a)*y)) for x,y in
                 ((.12,0),(.44,-.184),(.68,0),(.44,.184))]
        c.shell(O,[[plane(u+(a-u)*scale,v+(b-v)*scale,h+d) for a,b in contour]
                    for scale,d in ((1,.012),(.86,.020))])
    c.spindle(G,plane,u,v,[(r*.21,h+.012),(r*.21,h+.020),(r*.13,h+.025)],10)


def pew_end(c,k):
    mid=k*PEW_HALF
    end=side(mid,k)
    # 一整块榫接颊板，前端回卷，后端升向叶冠。底缘挖出卸力拱。
    cheek=curves((-.237,.018),(-.237,.106),(-.204,.147),(-.196,.377),
        ((-.196,.466),(-.264,.474),(-.264,.576),5),
        ((-.264,.649),(-.206,.671),(-.141,.663),6),
        ((.085,.635),(.186,.749),(.184,.873),8),
        ((.181,.955),(.122,.972),(.166,1.051),6),
        ((.19,1.093),(.257,1.113),(.277,1.166),5),
        ((.301,1.113),(.377,1.075),(.387,1.014),6),
        ((.401,.945),(.342,.934),(.339,.855),5),
        (.283,.147),(.312,.106),(.312,.018),(.119,.018),(.111,.091),
        ((.067,.160),(-.034,.160),(-.074,.091),6),(-.082,.018))
    c.slab(O,x_plane,cheek,mid-.036,mid+.036,.006)
    # 前后脚套和贯穿榫。横向拉档一直延伸到脚套上方。
    for a,b in ((-.254,-.067),(.102,.328)):
        c.block(W,mid-.05,mid+.05,a,b,0,.060,.007)
        c.block(O,mid-.046,mid+.046,a+.003,b-.003,.054,.079,.005)
    for y,z in ((-.139,.333),(.149,.287)):
        c.slab(W,end,rect(y-.033,z-.04,y+.033,z+.04),.034,.046,.0035)
        c.slab(O,end,[(y-.024,z-.026),(y-.013,z-.026),(y+.024,z+.026),(y+.013,z+.026)],.045,.048)
    for y,z in ((-.176,.428),(.204,.789),(.234,.939)):
        c.spindle(W,end,y,z,[(.012,.035),(.009,.043)],8)
    # 压低的尖拱芯板、起脊包边、卷叶与上端铜嵌线六瓣花。
    p=[(-.082,.202),(-.082,.455)]+pointed(.016,.481,.098,.153)+[(.114,.202)]
    c.slab(W,end,p,.034,.041)
    c.trace(O,end,p,.010,.038,.013,True)
    ember(c,end,.016,.407,.041,.98)
    c.trace(W,end,curves((-.194,.549),((-.235,.559),(-.209,.629),(-.161,.617),6),
        ((-.026,.583),(.169,.643),(.218,.809),9),((.235,.871),(.212,.875),(.212,.918),4)),
        .012,.034,.011)
    c.spindle(W,end,-.188,.575,[(.03,.035),(.036,.040),(.031,.047),(.017,.051)],12)
    c.spindle(G,end,-.188,.575,[(.014,.049),(.013,.052),(.009,.055)],8)
    rosette(c,end,.273,1.009,.036,.072)
    # 扶手顶置的圆角握边向两面包出。
    cap=curves((-.248,.61),((-.231,.665),(-.183,.67),(-.127,.664),5),
               ((.028,.643),(.147,.702),(.18,.825),7))
    palm(c,mid,cap,.043)


def boards(c,half):
    # 坐面前缘瀑布圆边，后低 12 mm，三块拼板之间留细缝。
    def height(y):
        return .445-(y+.235)*.012/.445
    for i,(u,v) in enumerate(((-.235,-.082),(-.0805,.062),(.0635,.211))):
        if i==0:
            prof=curves((u+.014,.394),(u+.002,.402),
                        ((u-.006,.424),(u+.003,.443),(u+.022,height(u+.022)),5))
        else:
            prof=[(u+.004,height(u)-.051),(u,height(u)-.047),(u,height(u)-.003),(u+.003,height(u))]
        prof.extend([(v-.003,height(v-.003)),(v,height(v)-.003),
                     (v,height(v)-.047),(v-.004,height(v)-.051)])
        if i:
            c.slab(O,x_plane,prof,-half+.031,half-.031)
        else:
            # 前唇局部磨圆。只分段一次，以露木的断续面代替整条亮边。
            cuts=[-half+.031,-.87,-.61,-.25,.16,.36,.72,.95,half-.031]
            laps=(0,.52,.64,.11,.36,.88,.63,.25,0)
            start=len(c.f)
            c.shell(O,[[(x,a+.0028*d if 2<=k<=5 else a,
                         z-.0018*d if 4<=k<=6 else z) for k,(a,z) in enumerate(prof)]
                       for x,d in zip(cuts,laps)])
            for interval,face in ((1,4),(4,4),(5,4),(6,3)):
                tint(c,start+interval*len(prof)+face,'Honey')
    for y,z in ((-.139,.333),(.149,.287)):
        c.block(W,-half+.018,half-.018,y-.034,y+.034,z-.043,height(y)-.048,.004)
    c.block(O,-half+.028,half-.028,-.186,-.168,.361,.385,.003)


def screens(c,half,n,choir=False):
    # 正面是顺滑的腰背承托，门口看见的背面留盲拱、榫柱和收分线脚。
    wide=(half-.035)*2/n
    for i in range(n):
        u=(i-(n-1)/2)*wide
        c.slab(O,back,rect(u-wide/2+.001,.449,u+wide/2-.001,.956),0,.031,.003)
        # 正面埋入式线饰。最高只出平面 1.2 mm，避开腰椎支点。
        front=lambda a,b,h:back(a,b,-h)
        inset=[(u+wide*t,z) for t,z in ((-.407,.581),(-.355,.556),(.355,.556),(.407,.581),
               (.407,.874),(.355,.901),(-.355,.901),(-.407,.874))]
        c.trace(W,front,inset,.003,-.0008,.0018,True,True)
        for k in (-1,1):
            c.spindle(W,front,u+k*.343*wide,.862,[(.008,-.0006),(.007,.0012)],7)
        lozenge=[(u-d,.852+h) for d,h in ((0,-.039),(.034,0),(0,.039),(-.034,0))]
        c.trace(W,front,lozenge,.004,-.0007,.0018,True,True)
        c.slab(G,front,[(u,.831),(u-.010,.85),(u,.875),(u+.010,.85)],-.0006,.001)
        p=[(u-wide*.405,.555)]+pointed(u,.695,wide*.405,.219,7)+[(u+wide*.405,.555)]
        c.slab(W,back,p,.029,.035)
        c.trace(O,back,p,.011,.033,.015,True)
        for sign in (-1,1):
            root=u+sign*.20*wide
            q=[(root-.175*wide,.555)]+pointed(root,.65,.175*wide,.109,5)+[(root+.175*wide,.555)]
            c.trace(O,back,q,.006,.034,.008,fine=True)
        q=[(u+(.046+.012*cos(4*a))*cos(a),.816+(.046+.012*cos(4*a))*sin(a))
           for a in [2*pi*j/24 for j in range(24)]]
        c.trace(O,back,q,.006,.034,.008,True,True)
        c.slab(G,back,[(u,.794),(u-.012,.813),(u,.84),(u+.012,.813)],.034,.042)
    for i in range(1,n):
        x=(i-n/2)*wide
        c.slab(O,back,rect(x-.02,.505,x+.02,.955),.027,.060,.005)
    c.slab(W,back,rect(-half+.032,.408,half-.032,.533),-.005,.064,.006)
    c.slab(O,back,rect(-half+.031,.515,half-.031,.548),.019,.075,.005)
    c.slab(W,back,rect(-half+.030,.929,half-.030,.982),-.004,.068,.004)
    # 蘑菇形上横档，托手圆边与暗金细嵌。
    section=curves((.271,.97),(.26,.982),((.25,.997),(.258,1.021),(.284,1.022),5),
                   (.356,1.022),((.383,1.021),(.39,.998),(.38,.982),5),(.37,.97))
    c.slab(O,x_plane,section,-half+.026,half-.026)
    c.slab(G,back,rect(-half+.028,.954,half-.028,.960),.067,.071)


def kneeler(c,alternate):
    # 三根短臂从脚柱后伸，压板下设落地支脚。坐者使用前一排背后的软垫。
    for x in (-1.046,0,1.046):
        prof=[(.165,.036),(.165,.087),(.528,.087),(.55,.064),(.55,.0),(.441,0),
              (.431,.043),(.345,.05),(.292,.036)]
        c.slab(W,x_plane,prof,x-.031,x+.031)
        c.spindle(O,side(x,1 if x>0 else -1),.497,.041,[(.013,.03),(.012,.035)],7)
    c.block(O,-1.085,1.085,.343,.571,.075,.113,.005)
    press_pad(c,alternate)


def pew(alternate=False):
    c=Carver()
    for k in (-1,1):
        pew_end(c,k)
    boards(c,PEW_HALF)
    screens(c,PEW_HALF,4)
    # 落地中撑，左右两跨净长约一米。下缘与前后拉档互锁。
    c.slab(O,x_plane,[(-.19,.0),(.237,.0),(.237,.061),(.15,.142),(.162,.315),
                      (.20,.375),(-.192,.39),(-.151,.29),(-.123,.14),(-.19,.065)],-.035,.035,.005)
    c.block(W,-.05,.05,-.2,.248,0,.047,.004)
    kneeler(c,alternate)
    return c.mesh('PewWorn' if alternate else 'Pew')


def acorn(c,x,y,z,r):
    c.spindle(W,z_plane,x,y,[(r*.69,z-.01),(r*.81,z+.005),(r*.88,z+.024),
              (r*.59,z+.035),(r*.61,z+.052),(r*.96,z+.076),(r,z+.091),
              (r*.74,z+.111),(r*.35,z+.129),(r*.12,z+.15)],16)
    c.spindle(G,z_plane,x,y,[(r*.80,z+.022),(r*.88,z+.026),(r*.85,z+.031),
                               (r*.61,z+.035)],16)


def arch_screen(c,x,w,spring,rise):
    """唱诗席与单椅共用尖背芯板。软背只在前侧，内框可从两面看。"""
    outer=[(x-w,.531)]+pointed(x,spring,w,rise,12)+[(x+w,.531)]
    c.slab(O,back,outer,.0,.041,.005)
    c.slab(W,back,rect(x-w,.396,x+w,.565),.003,.063,.006)
    inner=[(x-w+.044,.591)]+pointed(x,spring-.01,w-.044,rise-.052,10)+[(x+w-.044,.591)]
    c.slab(W,back,inner,-.004,.047,.002)
    for k in (-1,1):
        plane=lambda u,v,h:back(u,v,.041+h if k==1 else -h)
        c.trace(O,plane,inner,.014,.002,.018,True)
        c.trace(W,plane,pointed(x,spring,w-.012,rise-.02,12),.017,-.002,.024)
        c.trace(G,plane,pointed(x,spring-.008,w-.035,rise-.041,12),.003,.0,.006,fine=True)
        rosette(c,plane,x,spring+.11,.007,.073)
        for wing in (-1,1):
            path=curves((x+wing*(w-.059),spring-.049),
                 ((x+wing*(w-.103),spring+.061),(x+wing*.105,spring+.042),
                  (x+wing*.051,spring+.050),10))
            c.trace(O,plane,path,.008,.003,.013)
            path=curves((x+wing*.075,spring+.111),
                 ((x+wing*.159,spring+.133),(x+wing*.018,spring+.182),
                  (x,spring+.226),10))
            c.trace(O,plane,path,.007,.004,.011)
        # 扇形肋条和三叶拱。后背木饰面、中间留绒面靠垫。
        for sign in (-1,1):
            line=curves((x+sign*(w-.047),spring-.12),
                        ((x+sign*(w-.072),spring+.005),(x+sign*.104,spring-.025),(x,spring+.017),9))
            c.trace(O,plane,line,.009,.005,.012)
        if k==1:
            tw=(w-.058)*.5
            for i in (-1,1):
                u=x+i*tw
                path=[(u-tw+.009,.61)]+pointed(u,spring-.16,tw-.009,.13,8)+[(u+tw-.009,.61)]
                c.trace(O,plane,path,.009,.005,.014)
                ember(c,plane,u,(spring+.5)/2,.006,min(.91,(spring-.75)*3.1))
        else:
            back_pad(c,plane,x,w-.072,spring-.145)


def choir():
    c=Carver()
    # 连排共用中隔板。端板从扶手卷鼻到背柱根部连成曲线。
    for x in (-STALL_STEP,0,STALL_STEP):
        edge=curves((-.223,.0),(-.223,.084),(-.172,.151),(-.17,.407),
               ((-.17,.530),(-.268,.551),(-.268,.661),7),
               ((-.268,.734),(-.198,.727),(-.147,.711),6),
               ((.021,.654),(.169,.793),(.212,.898),8),(.269,1.188),
               (.385,1.188),(.265,.171),(.298,.096),(.298,0),(.08,0),
               ((.059,.123),(-.039,.123),(-.054,0),8))
        c.slab(O,x_plane,edge,x-.033,x+.033,.006)
        c.block(W,x-.048,x+.048,-.242,.313,0,.07,.008)
        c.block(O,x-.044,x+.044,-.229,.302,.061,.09,.004)
        c.slab(W,back,rect(x-.047,.59,x+.047,1.258),-.004,.084,.009)
        c.slab(O,back,rect(x-.056,1.188,x+.056,1.238),-.019,.102,.006)
        c.slab(G,back,rect(x-.051,1.18,x+.051,1.192),-.015,.095,.003)
        acorn(c,x,.402,1.252,.051)
        cap=curves((-.241,.678),((-.225,.738),(-.158,.704),(-.113,.699),6),
                   ((.063,.684),(.196,.836),(.219,.9),8))
        palm(c,x,cap,.048,.018)
        for k in (-1,1):
            plane=side(x,k)
            rosette(c,plane,-.193,.638,.033,.056)
            c.trace(W,plane,curves((-.117,.646),((.024,.619),(.192,.722),(.234,.837),8)),
                    .008,.031,.013)
            if k*x<=0:
                continue
            p=[(-.1,.146)]+pointed(.033,.394,.133,.201,9)+[(.166,.146)]
            c.slab(W,plane,p,.031,.038,.002)
            c.trace(O,plane,p,.012,.036,.016,True)
            ember(c,plane,.033,.36,.038,1.19)
            for y in (-.14,.199):
                c.slab(W,plane,rect(y-.022,.299,y+.022,.352),.03,.044,.005)
    for sign in (-1,1):
        x=sign*STALL_STEP/2
        arch_screen(c,x,.34,1.046,.424)
        c.block(O,x-.332,x+.332,-.237,.226,.341,.395,.009)
        bolster(c,x-.318,x+.318,-.235,.203,.39,.445)
        for y in (-.139,.185):
            c.block(W,x-.337,x+.337,y-.024,y+.024,.244,.36,.005)
        c.block(O,x-.326,x+.326,-.171,-.153,.29,.31,.003)
    return c.mesh('ChoirPair')


def turned_leg(c,x,y,up):
    r=.038
    sections=[(.034,0),(.042,.007),(.043,.027),(.033,.041),(.026,.049),(.026,.066),
              (.035,.086),(.035,.149),(.041,.155),(.041,.167),(.026,.178),
              (.021,.218),(.03,.249),(.044,.272),(.044,.289),(.034,.304),(.034,up)]
    c.spindle(O,z_plane,x,y,sections,16)
    c.spindle(W,z_plane,x,y,[(r,.152),(.044,.158),(.044,.164),(.038,.171)],16)
    c.spindle(G,z_plane,x,y,[(.044,.273),(.046,.277),(.046,.284),(.044,.288)],16)


def chair():
    c=Carver()
    for k in (-1,1):
        x=.306*k
        for y in (-.192,.218):
            turned_leg(c,x,y,.365)
            c.block(W,x-.041,x+.041,y-.041,y+.041,.303,.392,.005)
        c.block(W,x-.019,x+.019,-.191,.222,.096,.133,.003)
        c.block(O,x-.029,x+.029,-.186,.223,.31,.38,.004)
        c.slab(W,back,rect(x-.036,.359,x+.036,1.11),-.009,.068,.006)
        c.slab(O,back,rect(x-.047,1.038,x+.047,1.084),-.015,.081,.005)
        acorn(c,x,.361,1.1,.047)
        # 扶手前撑的车木细颈与 C 形托臂。
        c.spindle(W,z_plane,x,-.165,[(.035,.378),(.039,.427),(.042,.439),
                  (.034,.457),(.024,.494),(.021,.538),(.035,.582),(.036,.636)],16)
        c.spindle(G,z_plane,x,-.165,[(.036,.583),(.039,.59),(.037,.599),(.033,.602)],16)
        arm=curves((-.195,.597),((-.091,.664),(.052,.608),(.201,.668),8),
            (.272,.691),(.272,.743),((.127,.709),(.043,.676),(-.114,.692),8),
            ((-.19,.696),(-.254,.723),(-.263,.655),6),
            ((-.27,.615),(-.242,.583),(-.195,.597),6))[:-1]
        c.slab(O,x_plane,arm,x-.043,x+.043,.006)
        crown=curves((-.242,.681),((-.222,.705),(-.173,.699),(-.119,.692),6),
                     ((.036,.676),(.127,.709),(.245,.735),9))
        palm(c,x,crown,.041,.008)
        rosette(c,side(x,k),-.214,.644,.043,.039)
        c.trace(W,side(x,k),curves((-.155,.666),((-.066,.634),(.068,.65),(.216,.696),8)),.005,.041,.01)
    c.block(W,-.334,.334,-.236,.242,.353,.399,.008)
    c.block(O,-.302,.302,-.212,-.174,.294,.368,.004)
    c.block(O,-.302,.302,.187,.233,.294,.368,.004)
    c.block(W,-.31,.31,.197,.239,.096,.135,.004)
    c.block(W,-.31,.31,-.013,.028,.102,.143,.004)
    c.trace(W,back,[(-.287,.444),(.287,.444)],.013,.018,.061)
    bolster(c,-.269,.269,-.24,.203,.39,.445)
    arch_screen(c,0,.285,.949,.36)
    # 下围板收边和榫钉。
    for k in (-1,1):
        c.spindle(G,lambda u,v,h:(u,-h,v),k*.305,.336,
                  [(.012,.231),(.012,.236),(.009,.24)],12)
    return c.mesh('CeremonialChair')


def prayer():
    """唯一一张无字祈愿签。签根夹在东列第三排跪垫与底板间，回折露出补强铜眼。"""
    c=Carver()
    # 逐个截面给出横向漂移、前后、标高、半宽和纸面法线。折口在止边内。
    spine=[(.257,.5610,.11370,.023,0,-1),(.257,.5672,.1141,.024,.4,-.8),
           (.257,.5698,.120,.024,1,-.15),(.256,.5700,.135,.025,1,0),
           (.258,.5675,.150,.025,.88,.45),(.260,.560,.158,.025,.57,.82),
           (.262,.545,.164,.025,.13,1),(.264,.517,.167,.026,.02,1),
           (.268,.489,.166,.026,0,1),(.271,.449,.167,.026,.01,1),
           (.273,.430,.168,.024,0,1),(.273,.422,.168,.017,0,1)]
    # 中折与一角残留卷翘。末端削去两角。
    rings=[]
    for i,(x,y,z,w,ny,nz) in enumerate(spine):
        line=[]
        for k,s in ((-1,1),(-.24,1),(1,1),(1,-1),(-.24,-1),(-1,-1)):
            rise=(.0012*abs(k+.24)+.0006*k)*min(1,max(0,(i-4)/2))
            if i>=9 and k<-.5:
                rise+=.0018*(i-8)
            d=rise+s*.00057
            line.append((x+k*w,y+ny*d,z+nz*d))
        rings.append(line)
    c.shell('Parchment',rings)
    # 两面的折线必须沿同一条对角线，防止纸角在导出三角化时翻穿。
    for i in range(len(spine)-1):
        for j in (0,1,3,4):
            idx=i*6+j
            a,b,d,e=c.f[idx]
            if j>=3:
                a,b,d,e=b,d,e,a
            c.f[idx]=(a,b,d)
            c.f.append((a,d,e))
            c.index.append(c.slots.index('Parchment'))
    # 两面齐平的旧铜护眼与朱红穿绳；压实的束结下，一股绳松回圈，一股断尾散开。
    c.spindle(G,z_plane,.268,.467,[(.0081,.1662),(.0081,.1688),(.0065,.170)],16)
    c.spindle(W,z_plane,.268,.467,[(.004,.169),(.003,.1702)],12)
    def braid(path,r,mat='Scarlet'):
        from mathutils import Vector
        rings=[]
        for i,p in enumerate(path):
            a=Vector(path[max(0,i-1)])
            b=Vector(path[min(i+1,len(path)-1)])
            normal=(b-a).normalized()
            side=normal.cross(Vector((0,0,1))).normalized()
            up=normal.cross(side)
            rings.append([tuple(Vector(p)+r*(side*cos(j*pi/3)+up*sin(j*pi/3))) for j in range(6)])
        c.shell(mat,rings)
    braid([(.265,.467,.169),(.259,.474,.175),(.249,.482,.175),(.246,.497,.172),
           (.249,.508,.171),(.258,.513,.172),(.267,.502,.175),(.270,.484,.176),
           (.268,.474,.175),(.271,.467,.169)],.00215)
    braid([(.265,.476,.174),(.277,.480,.174),(.285,.492,.172),(.281,.512,.173),
           (.285,.526,.173),(.292,.538,.169)],.0023)
    for i in (-1,0,1):
        braid([(.291,.537,.169),(.294+i*.002,.542,.168),(.296+i*.003,.549-.002*i,.166)],.00095)
    braid([(.256,.476,.171),(.26,.476,.176),(.265,.476,.178),
           (.270,.476,.177),(.273,.476,.174),(.274,.476,.17)],.0026)
    braid([(.256,.481,.171),(.261,.480,.177),(.266,.480,.179),
           (.272,.480,.178),(.275,.48,.173),(.2765,.480,.17)],.0015,'Cord')
    return c.mesh('PrayerSlip')


def build():
    meshes={'Pew':pew(), 'PewWorn':pew(True), 'Choir':choir(), 'Chair':chair()}
    objects=[]
    for kind,label,x,y,yaw in placements():
        name='R06_C_'+label
        assert len(name.encode('ascii'))<=55
        # 两套压痕按排交替，共用其余结构参数。第三排与较常用的北侧外座不同。
        if kind=='Pew' and (int(label[-2:])+int(x<0))%4 in (0,3):
            kind='PewWorn'
        obj=bpy.data.objects.new(name,meshes[kind])
        bpy.context.scene.collection.objects.link(obj)
        obj.location=(x,y,FLOOR)
        obj.rotation_euler.z=radians(yaw)
        assert obj.name==name and not obj.parent and not obj.modifiers
        objects.append(obj)
    token=bpy.data.objects.new('R06_C_ThirdPewPrayer',prayer())
    bpy.context.scene.collection.objects.link(token)
    token.location=(MID,-ROWS[2],FLOOR)
    objects.append(token)
    bpy.context.view_layer.update()
    print('Pew triangle count',len(meshes['Pew'].loop_triangles))
    assert all(len(meshes[n].loop_triangles)<=9000 for n in ('Pew','PewWorn'))
    assert sum(len(o.data.loop_triangles) for o in objects)<=330000
    for obj in objects:
        assert all(1.60<abs(x)<4.21 and -102.2<y<-80.8 and 7.999<z<9.6 or
                   2.9<abs(x)<4.21 and -105.9<y<-104.0 and 7.999<z<9.6
                   for x,y,z in (obj.matrix_world@v.co for v in obj.data.vertices))
    return objects
