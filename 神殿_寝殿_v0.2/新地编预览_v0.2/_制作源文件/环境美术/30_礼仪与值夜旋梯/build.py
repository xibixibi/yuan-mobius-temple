"""30 · 大楼梯间 / 石阶间。无外部素材，空场景调用 build()。
复用基线踏级和梯毯；a 为东起逆时针弧度，坐标用 Blender 世界米。
"""
from math import pi,tau,sin,cos,radians,exp,atan2
from random import Random
import re
import bpy
import bmesh
from mathutils import Vector,Matrix

V = Vector
X,Y,Z = (V(v) for v in ((1,0,0),(0,1,0),(0,0,1)))
I = (X,Y,Z)
Q = pi/2
A = radians
C7,C10 = V((0,-124.5,0)),V((0,-60.5,0))
CARRIAGE = V((-.20,-127.9,0))
YAW = Q+.15
PAL = {
    'Ashlar':(.38,.34,.30),'Ivory':(.68,.59,.47),'Marble':(.54,.50,.43),
    'Basalt':(.083,.078,.096),'Verdant':(.043,.081,.072),'Earth':(.215,.094,.052),
    'Oak':(.232,.112,.048),'Walnut':(.116,.049,.021),'Ebony':(.042,.021,.018),
    'Honey':(.365,.179,.06),'Leather':(.155,.062,.026),'Bronze':(.247,.115,.048),
    'Iron':(.038,.037,.044),'Gilt':(.565,.309,.087),'BrightGold':(.70,.431,.142),
    'Copper':(.42,.157,.074),'Brass':(.394,.228,.066),'Silver':(.37,.356,.332),
    'Patina':(.076,.21,.17),'Wine':(.201,.019,.028),'Scarlet':(.35,.027,.03),
    'Indigo':(.031,.042,.105),'Linen':(.467,.386,.256),'Cord':(.318,.195,.093),
    'Parchment':(.633,.51,.33),'Ink':(.028,.017,.011),'Wax':(.78,.62,.389),
}


def material(name):
    m = bpy.data.materials.get(name)
    if not m:
        m=bpy.data.materials.new(name)
        m.diffuse_color=(*PAL[name],1)
        if name in ('Bronze','Iron','Gilt','BrightGold','Copper','Brass','Silver'):
            m.metallic=.7
            m.roughness=.39
    return m


def span(a,b,n):
    return [a+(b-a)*j/n for j in range(n+1)]


def R(t):
    return V((cos(t),sin(t),0))


def polar(c,r,a,z):
    return c+R(a)*r+Z*z


def yaw(t):
    return R(t),R(t+Q),Z


def rot(t,axis):
    m=Matrix.Rotation(t,3,axis)
    return tuple(m@u for u in I)


def local(o,b,x,y,z):
    return V(o)+b[0]*x+b[1]*y+b[2]*z


def ring2(rx,ry,n):
    return [(rx*cos(tau*i/n),ry*sin(tau*i/n)) for i in range(n)]


class Piece:
    """同构件的多种实体合并。截面闭合，适用于反向扫掠、扭带和带厚度织物。"""
    def __init__(self,name):
        self.name=name
        self.v,self.f,self.mi=[],[],[]
        self.slots={}

    def loft(self,rows,mat,loop=False,offset=0,cloth=False,plain_back=False):
        n=len(rows[0])
        start,k0=len(self.v),len(self.f)
        assert n>=3 and len(rows)>1 and all(len(row)==n for row in rows)
        names=[mat]*n if isinstance(mat,str) else mat
        assert len(names)==n,(self.name,n,names)
        ids=[self.slots.setdefault(m,len(self.slots)) for m in names]
        for row in rows:
            self.v.extend(row)
        for i in range(len(rows) if loop else len(rows)-1):
            a,b=start+i*n,start+((i+1)%len(rows))*n
            shift=offset if b==start else 0
            for j in range(n):
                k=(j+1)%n
                self.f.append((a+j,a+k,b+(k+shift)%n,b+(j+shift)%n))
                self.mi.append(ids[j])
        if not loop:
            for g,reverse in ((start,True),(len(self.v)-n,False)):
                if cloth:
                    faces=[(g+j,g+j+1,g+n-j-2,g+n-j-1) for j in range(n//2-1)]
                elif plain_back:
                    # 织纹只分割外表面，内衬用整幅背板。两端用短边三角扇封实。
                    mid=(n-2)//2
                    faces=[(g+j,g+j+1,g+n-1-int(j>=mid)) for j in range(n-3)]
                    faces.append((g+mid,g+n-2,g+n-1))
                else:
                    faces=[tuple(range(g,g+n))]
                self.f.extend(f[::-1] if reverse else f for f in faces)
                self.mi.extend([ids[0]]*len(faces))
        p=self.v[start]
        vv=[v-p for v in self.v[start:]]
        vol6=0.
        for f in self.f[k0:]:
            a,b,*rest=f
            for c in rest:
                vol6+=vv[a-start].dot(vv[b-start].cross(vv[c-start]))
                b=c
        assert abs(vol6)>1.e-13,(self.name,k0)
        if vol6<0:
            for i in range(k0,len(self.f)):
                self.f[i]=self.f[i][::-1]

    def emit(self,smooth=35,origin=(0,0,0),turn=0.):
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v,[],self.f)
        for key in self.slots:
            mesh.materials.append(material(key))
        mesh.polygons.foreach_set('material_index',self.mi)
        mesh.update()
        assert not mesh.validate(verbose=True), self.name
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=A(smooth))
        uv=mesh.uv_layers.new(name='UVMap',do_init=False)
        data=[]
        for f in mesh.polygons:
            a=max((0,1,2),key=lambda i:abs(f.normal[i]))
            for j in f.vertices:
                p=self.v[j]
                data.extend((p[(a+1)%3],p[(a+2)%3]))
        uv.data.foreach_set('uv',data)
        mesh.update()
        ob=bpy.data.objects.new(self.name,mesh)
        ob.location=origin
        ob.rotation_euler.z=turn
        bpy.context.scene.collection.objects.link(ob)
        return ob


def box(m,mat,p,size,d=.004,b=I):
    p=V(p)
    x,y,z=[v*.5 for v in size]
    d=min(.48*min(x,y,z),d)
    if d>0:
        # 八角截面和退台端盖，留小的平直角面便于捕捉掠射光。
        rows=[]
        for zz,s in [(-z,.79*d),(-z+d,0),(z-d,0),(z,.79*d)]:
            u,v=x-s,y-s
            q=d-.63*s
            rect=[(-u+q,-v),(u-q,-v),(u,-v+q),(u,v-q),(u-q,v),(-u+q,v),(-u,v-q),(-u,-v+q)]
            rows.append([local(p,b,i,j,zz) for i,j in rect])
    else:
        rows=[[local(p,b,i,j,zz) for i,j in [(-x,-y),(x,-y),(x,y),(-x,y)]] for zz in (-z,z)]
    m.loft(rows,mat)


def axis_basis(v,ref=None):
    d=v.normalized()
    if ref is None or abs(d.dot(ref))>.996:
        ref=X if abs(d.x)<.88 else Y
    a=(ref-d*ref.dot(d)).normalized()
    return a,d.cross(a),d


def bar(m,mat,p,q,w,h,bevel=.003,ref=None):
    p,q=V(p),V(q)
    box(m,mat,(p+q)*.5,(w,h,(q-p).length),bevel,axis_basis(q-p,ref))


def lathe(m,mat,p,rz,n=14,axis=Z,ref=None):
    p=V(p)
    a,b,d=axis_basis(axis,ref)
    dirs=[a*u+b*v for u,v in ring2(1,1,n)]
    m.loft([[p+d*z+r*t for t in dirs] for r,z in rz],mat)


def pin(m,mat,p,q,r,n=9):
    d=V(q)-V(p)
    lathe(m,mat,p,[(r,0),(r,d.length)],n,d.normalized())


def stud(m,p,axis,r=.014,mat='Brass',n=8):
    lathe(m,mat,p,[(r,-.38*r),(r,.24*r),(.72*r,.58*r),(.32*r,.7*r)],n,axis)


def frames(path,ref=None,loop=False):
    a=ref
    for i,p in enumerate(path):
        lo=path[i-1] if loop or i else p
        hi=path[(i+1)%len(path)] if loop or i<len(path)-1 else p
        d=((p-lo).normalized()+(hi-p).normalized()).normalized()
        a,b,_=axis_basis(d,a)
        yield p,a,b


def tube(m,mat,path,r,n=7,ref=None,loop=False):
    r2=ring2(r,r,n)
    m.loft([[p+a*u+b*v for u,v in r2] for p,a,b in frames(path,ref,loop)],mat,loop)


def oval(m,mat,p,a,b,rx,ry,r,n=18,k=7):
    path=[V(p)+a*u+b*v for u,v in ring2(rx,ry,n)]
    tube(m,mat,path,r,k,a.cross(b).normalized(),True)


def rope(m,path,r,pitch=.136,sides=6,mat='Cord',strands=3):
    """每股按中心线弧长计算捻距。带芯索的三股纤维落在同一截面内。"""
    seq=list(frames(path))
    distance=0.
    strand=[[] for i in range(strands)]
    for i,(p,a,b) in enumerate(seq):
        if i:
            distance+=(p-path[i-1]).length
        for j in range(strands):
            t=tau*(distance/pitch+j/strands)
            strand[j].append(p+(a*cos(t)+b*sin(t))*r*.48)
    for line in strand:
        tube(m,mat,line,r*.52,sides)


def quilt(m,mat,fn,nu,nv,normal,thick=.009):
    rows=[]
    for j in range(nv+1):
        row=[fn(i/nu,j/nv) for i in range(nu+1)]
        rows.append(row+[p-normal*thick for p in reversed(row)])
    m.loft(rows,mat,cloth=True)


def lozenge(m,mat,p,across,up,w,h,d):
    n=across.cross(up).normalized()
    points=[across*w,up*h,-across*w,-up*h]
    m.loft([[p+t*k+n*z for t in points] for k,z in ((1,-.35*d),(1,.22*d),(.3,d))],mat)


def loop_chain(m,p,q,pitch,width,r,steps=14,sides=6):
    """相邻长圆链节交错 90°。按吊点距离整分节距。"""
    x,y,d=axis_basis(q-p)
    dist=(q-p).length
    count=max(1,round(dist/pitch))
    h=dist/count
    for j in range(count):
        shaft=x if j%2 else y
        oval(m,'Iron',p+d*((j+.5)*h),shaft,d,width,.5*h+1.45*r,r,steps,sides)


def lamp():
    metal=Piece('R07_C_TwistedSanctuaryLamp')
    emboss=Piece('R07_C_FineChasedStuds')
    cups=Piece('R07_C_DripPansAndFerrules')
    brace=Piece('R07_C_SuspensionYokes')
    chain=Piece('R07_C_ThreeSlings')
    main=Piece('R07_S_HoistChain')
    axis=C7+Z*6.4
    tilt=Matrix.Rotation(A(14),3,'X')
    def basis(t):
        r=tilt@R(t)
        u=tilt@R(t+Q)
        v=tilt@Z
        return axis+1.25*r,r*cos(t/2)+v*sin(t/2),-r*sin(t/2)+v*cos(t/2),u
    # 半周扭转后截面错开一半顶点缝合。两面均有卷边、暗槽和断续鎏金。
    half=[(-.218,0.),(-.214,-.019),(-.203,-.026),(-.187,-.026),(-.18,-.018),
          (-.139,-.018),(-.135,-.0145),(-.128,-.0145),(-.124,-.018),
          (.124,-.018),(.128,-.0145),(.135,-.0145),(.139,-.018),
          (.18,-.018),(.187,-.026),(.203,-.026),(.214,-.019)]
    edge=['Bronze','Gilt','Gilt','Bronze','Bronze','Bronze','Patina','Bronze','Bronze',
          'Bronze','Patina','Bronze','Bronze','Bronze','Gilt','Gilt','Bronze']
    profile=half+[(-i,-j) for i,j in half]
    rings=[]
    for i in range(192):
        p,a,b,u=basis(tau*i/192)
        rings.append([p+a*s+b*t for s,t in profile])
    metal.loft(rings,edge*2,True,len(half))
    for i in range(96):
        t=tau*(i+.5)/96
        p,a,b,u=basis(t)
        for sign in (-1,1):
            if i%2==1:
                stud(emboss,p+a*.16+b*(.018*sign),b*sign,.012,'Brass',7)
                stud(emboss,p-a*.16+b*(.018*sign),b*sign,.012,'Brass',7)
            if i%6==2:
                lozenge(emboss,'Gilt',p+b*(.018*sign),u*sign,a,.054,.096,.008)
                stud(emboss,p+b*(.027*sign),b*sign,.022,'Verdant',10)
    for i in range(16):
        t=tau*i/16
        p,a,b,u=basis(t)
        # 灯蜡与火焰沿用原件。铜托盘底柱从扭带中脊直立，逐座适配原烛底。
        h=.21*abs(sin(t/2))+.07
        lathe(cups,'Bronze',p,[(.031,-.012),(.033,.017),(.019,.028),
                                (.019,h-.037),(.05,h-.025),(.075,h-.021),
                                (.082,h-.012),(.083,h+.002),(.067,h+.003),
                                (.054,h-.006),(.025,h+.001)],18)
        lathe(cups,'Gilt',p,[(.081,h-.010),(.085,h-.008),(.085,h-.003),(.081,h-.001)],18)
        lathe(cups,'Brass',p,[(.025,h-.004),(.031,h+.005),(.029,h+.016),(.020,h+.018)],14)
        for sign in (-1,1):
            q=p+a*.155*sign
            tube(cups,'Bronze',[q,p+a*.09*sign+Z*(.58*h),p+Z*(h-.028)],.010,7)
    top=C7+Z*9.40
    lathe(brace,'Bronze',top,[(.019,-.226),(.048,-.185),(.064,-.134),
                                (.114,-.107),(.125,-.064),(.13,.002),(.106,.034),
                                (.064,.057),(.045,.104),(.034,.113)],20)
    lathe(brace,'Gilt',top,[(.121,-.082),(.132,-.073),(.132,-.049),(.125,-.046)],20)
    # 在相邻烛杯之间设置三个吊耳。吊索绕开火焰和滴蜡盘。
    for deg in (101.25,213.75,326.25):
        t=A(deg)
        p,a,b,u=basis(t)
        high=top+R(t)*.169-Z*.023
        low=p+Z*(.245*abs(sin(t/2))+.098)
        for side in (-1,1):
            q=p+a*(side*.17)
            stud(brace,q+b*.018,b,.025,'Gilt')
            tube(brace,'Bronze',[q,p+a*(side*.116)+Z*(.55*(low-p).z),low],.017,9)
        oval(brace,'Bronze',low,Z,u,.065,.045,.014,22,8)
        oval(brace,'Iron',high,Z,R(t),.052,.078,.014,20,8)
        pin(brace,'Bronze',high-R(t)*.096,high-R(t)*.029,.026,10)
        loop_chain(chain,low+Z*.041,high-Z*.028,.103,.029,.0095,14,6)
    # 18 组的吊座轴心下沿 19.767 m。主链只做到座底，留在固定壳中。
    oval(main,'Bronze',top+Z*.159,Z,Y,.092,.062,.019,20,8)
    loop_chain(main,top+Z*.229,C7+Z*19.779,.16,.046,.014,12,6)
    for obj in (metal,emboss,cups,brace,chain,main):
        obj.emit(38)


def repeat(mesh_obj,name,origin,t):
    obj=bpy.data.objects.new(name,mesh_obj.data)
    obj.location=origin
    obj.rotation_euler.z=t
    bpy.context.scene.collection.objects.link(obj)
    return obj


def flight(c,r,a,z,sweep,drop,n):
    return [(polar(c,r,a+sweep*q,z-drop*q),R(a+sweep*q)) for q in span(0,1,n)]


def grand_rail():
    # 栏杆影线贯穿平台和井侧。靠墙短边垂直于环段，在同一根角柱收口。
    curb=Piece('R07_C_MouldedInnerCurb')
    rail=Piece('R07_C_PolishedHandrail')
    wear=Piece('R07_C_FinePalmWear')
    pier=Piece('R07_C_ReturnAndLanding')
    finial=Piece('R07_C_StairNewels')
    rg=Random(2704)
    def section(m,seq,shape,mat):
        m.loft([[p+d*r+Z*z for r,z in shape] for p,d in seq],mat)
    landing=flight(C7,2.47,A(111),8,-A(42),0,24)
    main=flight(C7,2.47,A(69),8,-A(318),8,180)
    ret=[(polar(C7,r,A(111),8),R(A(21))) for r in span(2.47,5.435,18)]
    for seg in (landing+main[1:],ret):
        section(curb,seg,[(-.132,-.36),(.125,-.36),(.125,.045),(.10,.080),
                          (.076,.099),(-.092,.099),(-.144,.044),(-.144,.004),
                          (-.11,-.018),(-.11,-.27),(-.148,-.30),(-.148,-.34)],
                ['Basalt','Verdant','Verdant','Marble','Ashlar','Marble','Ashlar',
                 'Basalt','Verdant','Basalt','Ashlar','Ashlar'])
        section(rail,seg,[(-.078,.918),(.078,.918),(.097,.93),(.097,.947),(.078,.956),
                          (.088,.968),(.100,.977),(.104,1.003),(.097,1.024),(.070,1.047),
                          (.032,1.057),(-.032,1.057),(-.070,1.047),(-.097,1.024),
                          (-.104,1.003),(-.100,.977),(-.088,.968),(-.078,.956),
                          (-.097,.947),(-.097,.93)],
                ['Walnut','Ebony','Bronze','Ebony','Ebony','Walnut','Ebony','Ebony','Walnut',
                 'Walnut','Walnut','Walnut','Walnut','Ebony','Ebony','Walnut','Ebony','Ebony',
                 'Bronze','Ebony'])
        # 局部手掌蹭亮和木纹刮痕，端点收尖，位置随下行自然偏移。
        for j in range(1,len(seg)-3,4):
            if rg.random()<.12:
                continue
            w=rg.uniform(.005,.012)
            s=rg.uniform(-.010,.010)
            rows=[]
            run=seg[j:j+rg.randint(3,6)]
            for k,(p,d) in enumerate(run):
                s=max(-.011,min(.011,s+rg.uniform(-.006,.006)))
                h=w*(.16 if k in (0,len(run)-1) else 1)
                rows.append([p+d*(s+y)+Z*(1.057+z) for y,z in
                             ((-h,-.002),(h,-.002),(h*.81,.002),(-h*.85,.002))])
            wear.loft(rows,'Oak' if j%3 else 'Leather')
    # 相同的五跨段用共享网格。腰柱端头埋入上、下口，适应梯段坡度。
    def spindle(m,p,d,rich,grade=0):
        side=Z.cross(d)
        lathe(m,'Verdant',p,[(.066,.054),(.066,.142),(.052,.155),(.048,.185),(.062,.206),
                            (.064,.232),(.052,.271),(.035,.31),(.029,.559),(.044,.671),
                            (.058,.716),(.052,.738),(.039,.751),(.041,.8),(.065,.843),(.065,.963)],10,Z,d)
        lathe(m,'Brass' if rich else 'Basalt',p,[(.049,.765),(.056,.773),(.056,.792),(.046,.801)],10,Z,d)
        # 立柱插入带斜肩的铜承窝，顶帽与扶手底面等坡。平台平接。
        rows=[]
        for r,z,k in ((.055,.831,0),(.069,.845,0),(.071,.859,.27),(.075,.887,.92),
                      (.079,.898,1),(.079,.924,1)):
            rows.append([p+d*x+side*y+Z*(z+grade*k*y) for x,y in ring2(r,r,10)])
        m.loft(rows,'Bronze')
        if rich:
            lathe(m,'Bronze',p,[(.065,.202),(.067,.214),(.067,.23),(.063,.243)],10,Z,d)
            for sign in (-1,1):
                lozenge(m,'Gilt',p+Z*.221+d*(.064*sign),side*sign,Z,.017,.029,.008)
    for k,(p,d) in enumerate(landing[2::4]+ret[2:-1:2]):
        spindle(pier,p,d,True)
    # 每段五小跨，分界处为带箍的大柱。下端的无饰柱比上部更素。
    library={}
    for j in range(9):
        rich=j<4
        angle=-A(318)*j/9
        name='R07_C_BalustradeBay%02d'%(j+1)
        origin=C7-Z*(8*j/9)
        if rich in library:
            repeat(library[rich],name,origin,angle)
        else:
            bay=Piece(name)
            for i in range(5):
                p,d=main[4*i+2]
                spindle(bay,p-C7,d,rich,8/(2.47*A(318)))
            library[rich]=bay.emit(40,origin,angle)
    for j,(p,d) in enumerate([landing[0],ret[-1]]+main[::20]):
        side=Z.cross(d)
        b=(d,side,Z)
        box(finial,'Basalt',p+Z*.14,(.21,.202,.2),.018,b)
        box(finial,'Verdant',p+Z*.594,(.146,.151,.777),.018,b)
        for z,w,h,mat in ((.227,.202,.049,'Ashlar'),(.264,.172,.029,'Bronze'),
                          (.84,.174,.048,'Bronze'),(.898,.213,.08,'Verdant'),
                          (1.003,.217,.158,'Ebony'),(1.081,.225,.032,'Bronze')):
            box(finial,mat,p+Z*z,(w,w,h),.01,b)
        lathe(finial,'Verdant',p,[(.082,1.088),(.083,1.115),(.053,1.135),
                                (.052,1.155),(.079,1.181),(.073,1.213),(.045,1.25),(.011,1.271)],14)
        for sign in (-1,1):
            # 穿过榫接方帽的明销，镦头咬住两侧花垫。
            boss=p+Z*.995+d*(sign*.107)
            lozenge(finial,'Bronze',boss,side*sign,Z,.049,.057,.011)
            stud(finial,boss+d*(sign*.01),d*sign,.019,'Brass' if j<7 else 'Bronze',8)
            pt=p+Z*.55+d*(.073*sign)
            lozenge(finial,'Basalt',pt,side*sign,Z,.048,.226,.014)
            if j<7:
                lozenge(finial,'Brass',pt+d*(.009*sign),side*sign,Z,.031,.139,.013)
                stud(finial,pt+d*(.021*sign),d*sign,.016,'Bronze')
    for m in (curb,rail,wear,pier,finial):
        m.emit(36)


def landing_lip(stones,a,z,hand,departure):
    """两端实收边。压条沿石口向下折，旧销钉落在外段；脚掌磨亮的中段不另贴色块。"""
    along,back,_=yaw(a)
    back*=hand
    # 同一道口分两块嵌石。平台通向下一级的一侧有铜护鼻，另侧只留浅石断面。
    joint=1.624 if z else 1.202
    for lo,hi in ((.438,joint-.0025),(joint+.0025,2.308)):
        rows=[]
        for t in (0,.022,.128,.28,.46,.63,.81,.961,1):
            r=lo+(hi-lo)*t
            wear=exp(-((r-1.456)/.335)**2)
            end=1 if t in (0,1) else 0
            lip=.010-.0032*wear-.0014*end
            depth=(.084 if departure else .052)-.006*wear-.013*end
            toe=.010-.002*wear
            profile=[(-toe*.65,-.047),(.011,-.047),(.014,-.012),(depth,-.007),
                     (depth-.005,.002),(depth-.013,lip*.79),(.020,lip),
                     (.010,lip*.92),(.002,lip*.73),(-toe*.65,.002),
                     (-toe,-.008),(-toe,-.036)]
            p=polar(C10,r,a,z)
            rows.append([p+back*x+Z*v for x,v in profile])
        # 立面在深夜还能凭材质和倒角区分于下一踏面。避免沿行走带形成深色宽条。
        sections=['Bronze','Ashlar','Ashlar','Ashlar','Ivory','Marble','Ivory',
                  'Brass','Brass','Bronze','Bronze','Bronze'] if departure else [
                  'Ashlar']*4+['Ivory']*5+['Ashlar']*3
        stones.loft(rows,sections)
    if departure:
        for r in (.517,.931,1.898,2.249):
            p=polar(C10,r,a,z-.022)-back*.010
            lathe(stones,'Brass',p,[(.008,-.005),(.009,.001),(.006,.003)],8,-back,along)


def stair_repairs(c,z0,z1,start,turn,n,grand=False):
    """补石和原线脚石都走石材通道 2。修补只落在磨伤的短段上，不沿整级铺深色条。"""
    head='R07_C_' if grand else 'R10_C_'+('Upper' if z0 else 'Lower')
    stones=Piece(head+'RebatedNosings')
    rg=Random(n+702)
    da=A(turn)/n
    patches={45:(2,6,10,14,15,19,25,29,31,35,40,42),
             16:(1,3,6,7,11,14),28:(0,3,7,9,10,13,17,21,22,26)}[n]
    if not grand:
        # 平台石本体不动。A 面首级在 70° / −110°，两道收边都随旋向一起翻面。
        landing_lip(stones,A(start),z0,1,True)
        landing_lip(stones,A(start+40),z0,-1,False)
    for i in range(n-1):
        z=z0+(z1-z0)*(i+1)/n
        a=A(start)+da*(i+1.17)
        f,back,_=yaw(a)
        repair=i in patches
        if grand:
            if not repair:
                continue
            r0,r1=(4.842,5.145) if i in (6,14,29,31) else (2.695,2.953)
        else:
            # 首、末级嵌石一直收到梯心附近，中段只在常踩的部位提亮磨边。
            threshold=i in (0,n-2)
            if threshold:
                r0,r1=.555,2.212
            else:
                r0,r1=rg.uniform(.767,1.034),rg.uniform(1.879,2.103)
        depth=rg.uniform(.061,.089) if repair else rg.uniform(.019,.032)
        rows=[]
        for k,q in enumerate((0,.034,.107,.225,.40,.53,.68,.814,.931,.973,1)):
            r=r0+(r1-r0)*q
            belly=sin(pi*q)**2
            end=1 if k in (0,10) else .35 if k in (1,9) else 0.
            d=max(.018,depth*(1-.32*end+rg.uniform(-.059,.059)))
            # 后缘埋进旧石，前缘倒圆。中央磨低而两侧仍有嵌石的短肩。
            if not grand:
                belly=exp(-((r-(1.45+.061*sin(i*2.7)))/.271)**2)
                if threshold:
                    d=.077-.009*belly-.012*end
                elif repair:
                    # 仅在破损的一小段加深榫肩，修补痕不会被看成横沟。
                    d=.032+.058*exp(-((q-(.32 if i%2 else .67))/.19)**4)-.007*end
                else:
                    d=.034+.004*sin(q*5+i)-.008*end
            h=((.0064 if repair else .0042)-.0021*belly)*(1-.66*end)
            if not grand:
                h=(.0086 if threshold else .0069)-.0023*belly-.0022*end
            nose=(.009 if repair else .0055)-.0022*belly-.0023*end
            drop=(.042 if repair else .026)-.009*end-.003*belly
            profile=[(-nose*.37,-drop),(.012,-drop),(.012,-.012),(d,-.009),
                     (d*.96,-.002),(d*.83,h*.37),(d*.60,h),(.006,h),
                     (.002,h*.77),(-nose*.61,-.001),(-nose,-.008),(-nose,-drop+.006)]
            p=polar(c,r,a,z)
            rows.append([p+back*x+Z*y for x,y in profile])
        if grand:
            stones.loft(rows,'Ashlar')
        else:
            face=['Ashlar']*12
            face[5:9]=['Ivory','Marble','Ivory','Ivory']
            if threshold:
                face[4]='Ivory'
                face[8:11]=['Brass','Bronze','Bronze']
            stones.loft(rows,face)
        if repair and (i in (6,15,29,42) if grand else i in (3,10,11,21)):
            # 少量旧销留在竖向短侧，避免从井上看到一排黑横线。
            for s in (-1,1):
                p=polar(c,r0+(r1-r0)*(.5+s*.34),a,z-.022)+back*(-.0081)
                lathe(stones,'Bronze',p,[(.009,-.005),(.009,.001),(.006,.0028)],8,-back)
    stones.emit(32)



def carpet_finish():
    """保留旧毯纹和踏面，补实原织物在悬挑踏鼻处陷进石里的短段。"""
    bends=Piece('R07_C_RunnerFolds')
    welts=Piece('R07_C_RunnerSelvedges')
    hooks=Piece('R07_C_LacqueredRunnerHooks')
    start,da,rise=A(69),-A(318)/45,8/45
    # 金线只接续毯边，中心弧面为绒布。弯头按内外径分别追到原毯的 i+.08，
    # 前沿越过石唇 i+.17 再折下；最上一级是没有外挑石唇的平台。
    # 依照原毯 1.70 米的幅宽、46 厘米纹距和井心弧长，接续双边辫纹。
    # 暗处金线用朝上的折面和绒面底纱衬出，不靠自发光。
    # 锁边内侧露出浅麻芯。金属线正对暗部时，麻芯仍能在冷色环境光下读出边界。
    field=['Scarlet','Gilt','Linen','Wine','Gilt','Wine','Gilt','Wine','Gilt','Linen']
    mats=field+['Wine']+field[::-1]+['Wine']*3
    for i in range(45):
        a=start+da*(i+(.17 if i else .08))
        down=-R(a+Q)
        z=8-rise*i
        rows=[]
        path=[(0,.023,0,.012),(-.016,.022,-.015,.009),(-.002,.017,-.004,.007),
              (.010,.011,.003,.004),(.015,.002,.006,.001),(.017,-.022,.006,-.022),
              (.018,-.046,.007,-.046),(.015,-.078,.004,-.078),(.012,.069-rise,.001,.069-rise),
              (.015,.041-rise,.004,.038-rise),(.024,.029-rise,.017,.019-rise),(.045,.023-rise,.045,.012-rise)]
        for k,(u,v,b,h) in enumerate(path):
            along=u if k else -3.9*sin(-da*(.09 if i else .08))-.009
            length=(Q-a)*3.9+along+8.02-z-v
            wave=.012+.024*abs(sin(tau*length/.46))
            border=(-.005,.043,.058,.066,.130-wave-.010,.130-wave+.010,
                    .130+wave-.010,.130+wave+.010,.195,.211,.219)
            radii=[3.05+e for e in border]+[4.75-e for e in reversed(border)]
            row=[]
            for j,r in enumerate(radii):
                off=u if k else -r*sin(-da*(.09 if i else .08))-.009
                # 丝绦和绒布共用缝口，缎线靠近井壁的一缘略高，形成窄斜面。
                raised=.0021 if min(j,len(radii)-1-j) in (2,5,7,9) and 0<k<len(path)-1 else 0
                row.append(polar(C7,r,a,z+v)+down*off+(down if k>3 else Z)*raised)
            for r in (radii[-1],radii[0]):
                off=b if k else -r*sin(-da*(.09 if i else .08))-.009
                row.append(polar(C7,r,a,z+h)+down*off)
            rows.append(row)
        mark=len(bends.mi)
        bends.loft(rows,mats,plain_back=True)
        # 迎光的卷折磨出一条窄绒棱，脚下和立面仍是原酒红。
        for k in (2,3):
            bends.mi[mark+len(mats)*k+len(field)]=bends.slots['Scarlet']

    def piping(a0,a1,z,n):
        # 收边下面是压实的毛毡断面，上面卷出一根偏红的包绳。
        shape=[(-.013,.003),(.003,.003),(.008,.009),(.008,.019),
               (.005,.024),(-.002,.026),(-.008,.022),(-.013,.016)]
        for r,s in ((3.05,-1),(4.75,1)):
            rows=[[polar(C7,r+s*u,a,z+h) for u,h in shape] for a in span(a0,a1,n)]
            welts.loft(rows,['Wine','Wine','Wine','Scarlet','Scarlet','Wine','Wine','Wine'])
    # parts.spiral 仅写入每级的 0、1/3、2/3 三列，末级没有下一行补齐。
    tail=start+da*(44+.08+2/3)
    piping(A(97.35),start,8,14)
    for i in range(45):
        piping(start+da*(i+(.17 if i else .08)),tail if i==44 else start+da*(i+1.08),
               8-rise*(i+1),3)

    for a,z,sign in ((A(97.35),8,1),(tail,0,-1)):
        # 头尾横边卷入双层压条，旧漆扣从外侧回钩，销脚落在毯外石面。
        x,y=R(a),R(a+Q)*sign
        def pos(r,d,h):
            return polar(C7,r,a,z)+y*d+Z*h
        def crossrail(section,mat,limits=(3.043,4.757)):
            hooks.loft([[pos(r,d,h) for d,h in section] for r in limits],mat)
        crossrail([(-.064,.007),(.019,.003),(.026,.009),(.022,.017),(.008,.022),
                   (-.009,.025),(-.05,.025),(-.064,.021)],'Wine')
        crossrail([(-.029,.018),(.018,.014),(.027,.012),(.036,.007),(.045,.006),
                   (.046,.012),(.032,.021),(.014,.026),(-.022,.026),(-.032,.025)],
                  'Bronze',(3.029,4.771))
        crossrail([(-.022,.022),(.005,.022),(.005,.0275),(-.021,.0275)],'Wine')
        for end in (-1,1):
            r=3.05 if end<0 else 4.75
            # 端部包角有回舌、铜滚边和露出底色的漆面，圆鼻钩紧压条上的小横销。
            shape=[(-.116,-.003),(.063,-.003),(.068,.008),(.058,.018),
                   (.034,.025),(.024,.039),(-.033,.042),(-.061,.033),(-.112,.029)]
            crossrail(shape,'Bronze',(r-.043*end,r+.083*end))
            crossrail([(-.103,.025),(-.052,.025),(-.035,.036),(-.045,.040),(-.103,.033)],
                      'Wine',(r-.033*end,r+.073*end))
            pin(hooks,'Bronze',pos(r-.047*end,-.011,.043),pos(r+.085*end,-.011,.043),.012,10)
            center=r+.044*end
            # 弯钩沿局部截面锻弯，两端钉压同一块转角底板。
            path=[(.056,.009),(.046,.03),(.029,.049),(.007,.062),(-.007,.063),
                  (-.023,.058),(-.032,.045),(-.028,.035)]
            tube(hooks,'Bronze',[pos(center,d,h) for d,h in path],.009,8,x)
            for d,h in ((-.086,.035),(.051,.022)):
                stud(hooks,pos(center,d,h),Z,.010,'Brass')
            for k in range(3):
                p=pos(r+end*(.012-.015*k),-.072+.007*k,.034)
                bar(hooks,'Bronze',p,p+x*(.009*end)-y*.017,.003,.004,0,Z)
        for j in range(22):
            r=3.14+1.52*j/21
            # 缝线两端埋入卷边；压钉按更疏的节奏落位。
            tube(hooks,'Bronze',[pos(r-.009,-.055,.023),pos(r,-.050,.026),
                                 pos(r+.009,-.046,.023)],.0025,5,x)
            if j%3==0:
                lathe(hooks,'Brass',pos(r,-.008,.026),[(.007,0),(.008,.002),(.005,.003)],8)
    for part in (bends,welts,hooks):
        part.emit(36)


def softpad(m,mat,p,dim,b=I,n=36,crush=.01):
    p=V(p)
    x,y,h=[v*.5 for v in dim]
    rows=[]
    for z,k in ((-1,.87),(-.88,.955),(-.5,.991),(-.06,1),(.62,.978),(.9,.918),(1,.79),(1.01,.51)):
        row=[]
        for j in range(n):
            t=tau*j/n
            u,v=cos(t),sin(t)
            s=k*(u**6+v**6)**(-1/6)
            wrinkle=crush*(.6*sin(7*t+z)+.4*cos(9*t-2*z))
            row.append(local(p,b,s*u*(x+wrinkle),s*v*(y+wrinkle),h*z+wrinkle*.66))
        rows.append(row)
    m.loft(rows,mat)


def binding(m,mat,c,d,rad,width,count,r,sides=6):
    a,b,d=axis_basis(d)
    r=min(r,.474*width/count)
    t=span(0,tau*count,count*10)
    path=[c+(a*cos(v)+b*sin(v))*rad+d*(width*(v/t[-1]-.5)) for v in t]
    tube(m,mat,path,r,sides,d)


def sedan():
    frame=Piece('R07_C_ProcessionSeat')
    shell=Piece('R07_C_CovedCanopy')
    poles=Piece('R07_C_LitterPoles')
    mesh=Piece('R07_C_SeatScreens')
    textile=Piece('R07_C_GatheredVelvet')
    pulls=Piece('R07_C_FineCurtainTies')
    shift=Piece('R07_C_PortersRest')
    line=Piece('R07_C_CoiledHarness')
    def pt(x,y,z):
        return V((x,y,z))
    # 带榫肩的穿杠，只有两端手握处露出浅木。轿身由四只包铜脚落地。
    for s in (-1,1):
        x=s*.62
        for t in (-1,1):
            foot=pt(x,t*.74,0)
            box(frame,'Walnut',foot+Z*.911,(.091,.093,1.824),.012)
            for z,w,h,mat in ((.045,.122,.09,'Bronze'),(.153,.104,.046,'Oak'),
                              (.37,.13,.087,'Walnut'),(.705,.113,.042,'Brass'),
                              (1.72,.133,.08,'Bronze')):
                box(frame,mat,foot+Z*z,(w,w,h),.009)
            # 轿杠侧面的抱铁将载荷回传到角柱。
            block=pt(.732*s,.74*t,.622)
            box(frame,'Walnut',block,(.245,.186,.171),.014)
            for k in (-1,1):
                lathe(poles,'Bronze',block+Y*(k*.086),[(.077,-.024),(.081,-.019),(.081,.018),(.077,.024)],12,Y)
            bar(frame,'Oak',foot+Z*.36,block+X*(s*.053)-Z*.055,.104,.109,.011,Y)
            for dz in (-.05,.05):
                stud(frame,block+X*(.122*s)+Z*dz,X*s,.016)
        box(frame,'Walnut',pt(x,0,.305),(.102,1.7,.174),.009)
        box(frame,'Oak',pt(0,s*.731,.276),(1.34,.125,.099),.009)
        # 侧面透雕窗和窗下凹板
        box(mesh,'Walnut',pt(x,0,.64),(.048,1.45,.62),.011)
        box(mesh,'Ebony',pt(x+s*.025,0,.655),(.024,1.235,.442),.009)
        for z in (.39,.93,1.64):
            box(mesh,'Oak',pt(x,0,z),(.096,1.419,.087),.009)
            box(mesh,'Bronze',pt(x+s*.047,0,z),(.011,1.378,.017),.002)
        for k in (-1,0,1):
            p=pt(x+s*.038,k*.389,.681)
            lozenge(mesh,'Walnut',p,Y*s,Z,.178,.172,.018)
            lozenge(mesh,'Bronze',p+X*(s*.015),Y*s,Z,.057,.117,.014)
            stud(mesh,p+X*(s*.029),X*s,.026,'Brass')
        for k in range(5):
            y=-.675+.27*k
            for side in (0,1):
                a,b=y+.27*side,y+.27*(1-side)
                bar(mesh,'Walnut',pt(x,a,.96),pt(x,b,1.63),.03,.029,.005,X)
            stud(mesh,pt(x+.016*s,y+.135,1.295),X*s,.020,'Brass')
        pole=pt(s*.732,0,.622)
        lathe(poles,'Oak',pole,[(.034,-2.35),(.052,-2.31),(.051,-2.26),(.043,-2.20),
                              (.046,-1.71),(.060,-1.52),(.062,-.68),(.067,0),
                              (.062,.68),(.060,1.52),(.046,1.71),(.043,2.20),
                              (.051,2.26),(.052,2.31),(.034,2.35)],16,Y)
        for t in (-1,1):
            d=Y*t
            lathe(poles,'Bronze',pole,[(.052,2.254),(.059,2.276),(.059,2.315),(.043,2.352),(.028,2.364)],14,d)
            lathe(poles,'Honey',pole,[(.046,1.756),(.049,1.776),(.047,2.088),(.044,2.101)],14,d)
            for u in (1.60,2.165):
                binding(poles,'Leather',pole+d*u,d,.057 if u<2 else .047,.090,6,.0085)
    for j in range(6):
        box(frame,'Oak',pt(-.5+.2*j,0,.285),(.197,1.457,.077),.007)
    box(frame,'Bronze',pt(0,-.754,.325),(.891,.078,.009),.003)
    for i in (-3,-2,-1,0,1,2,3):
        stud(frame,pt(.137*i,-.758,.329),Z,.007,'Brass')
    box(frame,'Walnut',pt(0,.529,.335),(1.13,.357,.056),.005)
    box(frame,'Walnut',pt(0,.739,1.02),(1.16,.053,1.407),.012)
    box(frame,'Walnut',pt(0,.532,.498),(1.167,.365,.291),.018)
    softpad(frame,'Wine',(0,.526,.691),(1.129,.397,.134))
    softpad(frame,'Wine',(0,.657,.972),(1.034,.111,.53))
    # 上收的八角盝顶，四条长脊用半圆木压条收住，罩面接舆柱。
    def corners(w,h,z):
        d=.136*w
        return [pt(a,b,z) for a,b in ((-w+d,-h),(w-d,-h),(w,-h+d),(w,h-d),
                                     (w-d,h),(-w+d,h),(-w,h-d),(-w,-h+d))]
    roof=[corners(w,h,z) for w,h,z in ((.681,.794,1.71),(.708,.823,1.752),(.80,.907,1.788),
           (.811,.91,1.829),(.755,.851,1.85),(.656,.751,1.889),(.539,.632,1.974),
           (.414,.491,2.097),(.305,.352,2.18),(.213,.25,2.211),(.153,.177,2.219))]
    shell.loft(roof,'Ebony')
    for i in range(8):
        tube(shell,'Bronze',[row[i] for row in roof[3:]],.014,8)
    for z,w,h,mat in ((1.79,.806,.915,'Bronze'),(1.829,.811,.913,'Brass'),(2.177,.31,.359,'Bronze')):
        tube(shell,mat,corners(w,h,z),.012,8,Z,True)
    lathe(shell,'Bronze',pt(0,0,2.216),[(.162,-.02),(.161,.009),(.129,.033),
           (.089,.049),(.073,.096),(.104,.128),(.11,.166),(.09,.21),(.039,.259),
           (.035,.296),(.024,.327),(.009,.346)],20)
    lathe(shell,'Gilt',pt(0,0,2.216),[(.106,.135),(.114,.142),(.114,.16),(.109,.166)],20)
    # 左后角一幅帘留在旧道具点，前帘一束短一束长，开口朝外。
    for s in (-1,1):
        pin(pulls,'Bronze',pt(-.634,.687*s,1.681),pt(.634,.687*s,1.681),.014,10)
        def curtain(u,v):
            o=.5+.5*cos(pi*(v-.47)*2)
            w=(.282 if s<0 else .254)-.148*o
            x=s*(.593-w*(1-u))+.025*s*sin(tau*v)
            y=-.689+(.04-.025*o)*sin(8*pi*u+.7*v)-.033*sin(pi*v)
            z=1.665-v*((1.228 if s<0 else 1.07)+.067*sin(pi*u)+.02*cos(8*pi*u))
            return pt(x,y,z)
        quilt(textile,'Wine',curtain,32,22,-Y,.012)
        for u in (.037,.962):
            tube(textile,'Scarlet',[curtain(u,v)-Y*.004 for v in span(0,1,22)],.009,6)
        tube(textile,'Brass',[curtain(u,.967)-Y*.003 for u in span(0,1,32)],.006,6)
        for k in range(5):
            oval(pulls,'Brass',curtain(k/4,0)+Z*.011,Y,Z,.049,.041,.005,12,5)
        p=curtain(.42,.47)
        oval(pulls,'Cord',pt(.518*s,-.724,p.z),X,Y,.115,.064,.012,20,7)
        tube(pulls,'Cord',[pt(s*.62,-.741,p.z+.04),p-Y*.073,p-Y*.081-Z*.185],.008,6)
        lathe(pulls,'Brass',p-Y*.081-Z*.188,[(.022,-.012),(.027,.019),(.01,.035)],10)
        for j in range(7):
            r=R(tau*j/7)
            pin(pulls,'Cord',p-Y*.081-Z*.192+r*.014,p-Y*.071-Z*.319+r*.027,.008,6)
    def half(u,v):
        return pt(-.572+u*(.411+.065*v),.477+.057*sin(9*pi*u+.5*v)+.169*(1-v)**4,
                  1.674-v*(.838+.048*cos(pi*u)+.027*sin(12*pi*u)))
    quilt(textile,'Wine',half,36,19,-Y,.012)
    for v in (.905,.96):
        tube(textile,'Scarlet',[half(u,v)-Y*.006 for u in span(0,1,36)],.007,6)
    # 木马架托住外端，两根短撑夹持半松的轿绳；扣位精确对齐原轿绳锚点。
    pc=pt(.17,-2.86,.9)
    for s in (-1,1):
        for t in (-1,1):
            bar(shift,'Oak',pt(.696*s,-2.234+t*.235,0),pt(.66*s,-2.234,.541),.079,.094,.010,X)
        box(shift,'Leather',pt(s*.732,-2.23,.549),(.17,.147,.045),.01)
        stud(shift,pt(s*.666,-2.305,.47),-Y,.019,'Iron')
        box(shift,'Walnut',pt(s*.711,-2.23,.477),(.245,.145,.113),.011)
        box(shift,'Oak',pt(s*.677,-2.233,.26),(.081,.325,.073),.007)
        box(shift,'Walnut',pt(s*.694,-2.233,.026),(.242,.554,.052),.006)
    bar(shift,'Oak',pt(.661,-2.23,.261),pc+Z*.038,.072,.078,.008,X)
    bar(shift,'Walnut',pt(.647,-2.23,.476),pt(.414,-2.54,.61),.066,.076,.008,X)
    pin(shift,'Iron',pc-X*.112,pc+X*.112,.023,11)
    for t in (-1,1):
        stud(shift,pc+X*(.111*t),X*t,.029,'Bronze')
    for k in range(6):
        x=.097+.028*k
        oval(line,'Cord',pt(x,-2.867+.009*cos(k),.592),Y,Z,.119+.004*k,.341+.007*sin(k),.014,32,8)
    for j in range(3):
        oval(line,'Leather',pt(.17,-2.867,.748+j*.021),X,Y,.101,.131,.011,24,7)
    rope(line,[pt(.272-.077*t,-2.854+.652*t,.931-.297*t-.264*sin(pi*t))+
               X*(.538*t) for t in span(0,1,48)],.014,.122)
    for m in (frame,shell,poles,mesh,textile,pulls,shift,line):
        m.emit(39,CARRIAGE,YAW)


def roster():
    wood=Piece('R07_C_NightWatchBoard')
    metal=Piece('R07_C_FineShiftTokens')
    p=V((-1.7,-119.9,1.5))
    turn=atan2(4.6,-1.7)-Q
    # 两道三角托架把板面从鼓墙送到轮值牌锚点。
    for x in (-.204,.204):
        box(wood,'Oak',(x,.292,.109),(.064,.622,.072),.007)
        bar(wood,'Iron',(x,.58,-.297),(x,.044,.087),.046,.043,.005)
        box(wood,'Iron',(x,.559,-.073),(.089,.076,.581),.009)
    for x in (-.17,0,.17):
        box(wood,'Walnut',(x,.013,.007),(.167,.052,.554),.007)
    for z in (-.237,.245):
        box(wood,'Oak',(0,-.011,z),(.57,.053,.061),.007)
        for x in (-.216,.216):
            stud(metal,V((x,-.038,z)),-Y,.016,'Iron')
    box(wood,'Ebony',(0,.001,.292),(.582,.151,.042),.009)
    for k in range(5):
        x=(k-2)*.099
        c=V((x,-.066,.143))
        pin(metal,'Bronze',c+Y*.07,c-Y*.018,.01,9)
        stud(metal,c-Y*.018,-Y,.014,'Brass')
        if k==3:
            continue
        b=rot((-.147,.051,-.071,0,.24)[k],'Y')
        a,d=b[0],b[2]
        oval(metal,'Brass',c,a,d,.018,.025,.004,14,6)
        mid=c-d*.119
        box(wood,'Leather' if k==4 else 'Oak',mid,(.072,.022,.207),.007,b)
        lozenge(metal,'Brass' if k==4 else 'Bronze',mid-Y*.012,a,d,.027,.066,.004)
        for j in range(k+1):
            bar(metal,'Ivory',mid-Y*.016+d*(.032-.015*j)-a*.012,
                mid-Y*.016+d*(.026-.015*j)+a*.012,.004,.004,0)
    for m in (wood,metal):
        m.emit(37,p,turn)



def lifeline(top):
    head='R10_C_'+('Upper' if top else 'Lower')
    strand=Piece(head+'HempRail')
    hardware=Piece(head+'Stanchions' if not top else head+'WallIrons')
    lash=Piece(head+'ServedEnds')
    z0,z1,start,turn,n=(3.2,0,70,-140,16) if top else (0,-5.5,-110,-320,28)
    seats=[.62,3.32,6.33,9.19,12.42,14.94] if top else [.59,3.63,6.55,9.48,12.64,15.38,18.55,21.63,24.53,26.82]
    radius=2.239
    def pos(t):
        return polar(C10,radius,A(start+turn*t/n),z0+.959+(z1-z0)*t/n)
    def slope(t):
        return (pos(t+.01)-pos(t-.01)).normalized()
    for k,t in enumerate(seats):
        angle=A(start+turn*t/n)
        normal,side,_=yaw(angle)
        mid=pos(t)
        d=slope(t)
        # 铁环面垂直于绳的局部切线，环下有短颈和锻锤压扁的承面。
        oval(hardware,'Iron',mid,normal,normal.cross(d),.046,.045,.0115,20,8)
        if top:
            p=mid+normal*.146
            lathe(hardware,'Iron',p,[(.054,-.032),(.074,-.025),(.078,-.013),(.078,.035)],12,normal)
            lathe(hardware,'Bronze',p,[(.028,-.061),(.033,-.044),(.047,-.036),(.045,-.023)],12,normal)
            pin(hardware,'Iron',p-normal*.071,mid+normal*.041,.017,10)
            for sign in (-1,1):
                stud(hardware,p-normal*.026+Z*(.058*sign),-normal,.012,'Brass')
            if k in (1,3,4):
                box(hardware,'Basalt',mid+normal*.16-Z*.014,(.065,.232,.287),.012,(normal,side,Z))
        else:
            # 下井段无法靠井壁锚固，脚座埋到当前踏级，逐根算高。
            foot=polar(C10,2.297,angle,z0+(z1-z0)*(int(t)+1)/n)
            high=(mid-foot).z
            box(hardware,'Iron',foot+Z*.018,(.172,.19,.054),.009,(normal,side,Z))
            for i in (-1,1):
                for j in (-1,1):
                    stud(hardware,foot+normal*(.059*i)+side*(.068*j)+Z*.044,Z,.013,'Iron',6)
            lathe(hardware,'Iron',foot,[(.073,.029),(.073,.058),(.045,.088),(.039,.161),
                  (.029,.196),(.026,high-.211),(.033,high-.183),(.039,high-.171),
                  (.031,high-.103),(.018,high-.076)],10,Z,normal)
            tube(hardware,'Iron',[foot+Z*(high-.145),foot+Z*(high-.082),
                                   mid+normal*.021-Z*.054,mid-Z*.042],.021,9,side)
            lathe(hardware,'Bronze',foot,[(.038,high-.174),(.041,high-.169),
                                         (.041,high-.145),(.037,high-.139)],10)
            if k in (1,3,6):
                binding(lash,'Leather',foot+Z*.354,Z,.034,.12,7,.009)
    # 微垂的整根三股索穿环，端头回弯并做缠扎。中间两处掺用旧皮。
    path=[]
    for i,(a,b) in enumerate(zip(seats,seats[1:])):
        sag=.029+.011*(i%3)
        for q in span(0,1,max(2,int((pos(a)-pos(b)).length/.019)))[:-1]:
            path.append(pos(a+q*(b-a))-Z*(4*sag*q*(1-q)))
        if i%4==1:
            t=a+.66*(b-a)
            base=pos(t)-Z*(4*sag*.66*.34)
            binding(lash,'Leather',base,slope(t),.0273,.157,10,.0088)
    path.append(pos(seats[-1]))
    rope(strand,path,.027,.176,7)
    for t,sign in ((seats[0],-1),(seats[-1],1)):
        d=slope(t)*sign
        r=R(A(start+turn*t/n))
        u=r.cross(d)
        if u.z<0:
            u=-u
        p=pos(t)
        curve=[p,p+d*.059,p+d*.092]
        curve.extend(p+d*(.092+.054*sin(q))-u*.054*(1-cos(q)) for q in span(0,pi,10)[1:])
        curve.extend([p+d*.038-u*.107,p-d*.085-u*.086,p-d*.145-u*.06,p-d*.289-u*.054])
        tube(lash,'Cord',curve,.024,9,r)
        binding(lash,'Leather',p+d*.067,d,.026,.048,4,.0067)
        for j in range(6):
            oval(lash,'Cord',p-d*(.14+j*.015)-u*.028,u,r,.057,.033,.008,16,6)
        lathe(lash,'Bronze',p-u*.055,[(.017,-.309),(.026,-.297),(.026,-.27),(.024,-.265)],10,d)
    for m in (strand,hardware,lash):
        m.emit(47)
    stair_repairs(C10,z0,z1,start,turn,n)


def service_stair():
    lifeline(True)
    lifeline(False)
    stone=Piece('R10_S_NaveRibCorbels')
    column=Piece('R10_S_ShaftMasonry')
    seep=Piece('R10_C_WellSoffitStains')
    # 小厅两排悬空肋脚承托。底尖靠墙，逐层放大到原肋肩。
    for x in (-1.4,1.4):
        for y,d in ((-63.9,-1),(-67,1)):
            p=V((x,y,0))
            rows=[]
            for z,w,h in ((1.935,.036,.037),(1.978,.055,.081),(2.023,.086,.094),
                          (2.049,.081,.092),(2.114,.106,.141),(2.19,.168,.217),
                          (2.233,.182,.229),(2.285,.208,.256),(2.342,.209,.264)):
                rows.append([p+X*(a*w)+Y*(b*h*d)+Z*z for a,b in
                             ((-1,-.08),(1,-.08),(1,.58),(.62,.91),(.31,1),(-.31,1),(-.62,.91),(-1,.58))])
            stone.loft(rows,'Ashlar')
            for z,h,w in ((2.017,.109,.17),(2.239,.239,.389),(2.315,.275,.449)):
                box(stone,'Basalt' if z==2.239 else 'Marble',p+Y*(h*.48*d)+Z*z,(w,h,.039),.009)
            for s in (-1,1):
                tube(stone,'Marble',[p+X*(w*s)+Y*(h*d)+Z*z for w,h,z in
                    ((.012,.051,1.968),(.029,.101,2.059),(.052,.14,2.119),
                     (.078,.181,2.164),(.095,.2,2.22))],.011,7)
    # 不动的中柱八段石箍与拼缝。外径不超旧石裙。
    for z in (-4.4,-1,1,4.2):
        for s in (-1,1):
            lathe(column,'Basalt',C10+Z*z,[(.333,.041*s),(.381,.045*s),
                   (.385,.073*s),(.364,.08*s),(.358,.103*s),(.339,.125*s)],32)
        lathe(column,'Iron',C10+Z*z,[(.409,-.018),(.413,-.01),(.413,.011),(.407,.018)],32)
        for j in range(8):
            r=R(tau*(j+.5)/8)
            stud(column,C10+Z*z+r*.412,r,.014,'Bronze')
    for z in (-5.03,-3.58,-2.73,-1.86,-.37,.33,1.72,2.48,3.36,5.11,5.83):
        lathe(column,'Basalt',C10+Z*z,[(.336,-.009),(.342,-.004),(.342,.004),(.336,.008)],28)
    # 仍在原来的六处墙段。井壁按原 round_wall 的五十边折面贴合，旧凿口边缘已钝，
    # 有的遇灰缝断开，旁边留较短的复凿痕。凹口由两侧石唇托出，不切原墙。
    rg=Random(210)
    step=tau/50
    def wall(t):
        return 2.4*cos(step/2)/cos(t%step-step/2)
    def cut(theta,x,z,drift,length,width,worn):
        rows=[]
        lean=rg.uniform(-.007,.007)
        for q in (0,.065,.19,.37,.54,.71,.9,1):
            u=A(theta)+(x+drift*q+lean*sin(pi*q)+rg.uniform(-.0018,.0018))/2.4
            half=width*(.13+.87*sin(pi*q)**.62)*rg.uniform(.7,1.15)/2.4
            raised=(.0024 if worn else .0046)*(.29+.71*sin(pi*q)**.5)
            pattern=[(-1,-.003),(-1,0),(-.49,raised),(-.06,.00065),
                     (.48,raised*(.61+.33*q)),(1,0),(1,-.003)]
            rows.append([polar(C10,wall(u+s*half)-v,u+s*half,z-q*length)
                         for s,v in pattern])
        edge='Ashlar' if worn else 'Ivory'
        core='Ashlar' if worn else 'Verdant'
        seep.loft(rows,['Ashlar',edge,core,core,edge,'Ashlar','Ashlar'])
    for theta,h,marks in (
            (33,5.61, ((-.146,.073),(-.106,.26),(-.049,.152),(.069,.081),(.112,.218))),
            (-29,3.07,((-.139,.202),(-.074,.138),(.031,.285),(.076,.057))),
            (138,4.03,((-.187,.094),(-.112,.294),(-.075,.174),(-.014,.228),(.077,.082),(.155,.133))),
            (183,2.63,((-.156,.212),(-.107,.103),(-.043,.138),(.072,.241),(.108,.066))),
            (158,1.38,((-.114,.176),(-.035,.082),(.005,.114),(.148,.217))),
            (-27,1.96,((-.155,.113),(-.035,.247),(.04,.165)))):
        for j,(x,length) in enumerate(marks):
            depth=rg.uniform(.005,.011)
            z=h+rg.uniform(-.069,.046)
            drift=rg.uniform(-.037,.027)
            if length>.24:
                cut(theta,x,z,drift*.53,length*.53,depth,True)
                cut(theta,x+drift*.61,z-length*.61,drift*.39,length*.39,depth*.8,False)
            else:
                cut(theta,x,z,drift,length,depth,j%3==0)
            if length>.17 and j%2:
                cut(theta,x+.014,z-.036,.022,.041,depth*.47,True)
    for m in (stone,column,seep):
        m.emit(32)



def booth():
    wood=Piece('R10_C_DutyScreen')
    hatch=Piece('R10_C_CounterShutter')
    iron=Piece('R10_C_WindowStraps')
    tally=Piece('R10_C_FineKeysAndChits')
    p=V((-2.10,-65.28,0))
    rg=Random(530)
    # 西隔断。南侧最后一根立柱外缘与旧柱对齐，空出烛盏那一端。
    for y in (-.74,.708,1.322):
        box(wood,'Walnut',(0,y,1.197),(.107,.089,2.395),.011)
        box(wood,'Oak',(0,y,.112),(.133,.094,.205),.009)
        box(iron,'Iron',(0,y,.029),(.14,.096,.055),.007)
        for z in (.179,.94,1.246,2.269):
            stud(iron,V((.054,y,z)),X,.012,'Iron',7)
            stud(iron,V((-.054,y,z)),-X,.012,'Iron',7)
    for k in range(12):
        h=1.059 if k<8 else 2.36
        y=-.695+.169*(k+.5) if k<8 else .751+.132*(k-7.5)
        w=.166 if k<8 else .129
        x=rg.uniform(-.005,.005)
        box(wood,'Oak' if k%5 else 'Walnut',(x,y,.5*h+.038),(.055,w,h),.006)
        if k in (1,2,6,8,10):
            z=rg.uniform(.26,.88)
            for off in (-.012,.011):
                lathe(tally,'Walnut',(x+.027,y+off,z),[(.007,-.003),(.008,.002)],7,X)
            for j in range(3):
                a=V((x+.028,y+rg.uniform(-.039,.039),z+rg.uniform(-.03,.03)))
                bar(tally,'Walnut',a,a+Y*.008+Z*rg.uniform(.08,.158),.002,.003,0,X)
    for y,l,z in ((.29,2.029,.101),(.29,2.031,.922),(.99,.64,1.428),(.99,.64,2.20)):
        for s in (-1,1):
            box(wood,'Walnut',(s*.042,y,z),(.049,l,.089),.006)
            for t in (-1,1):
                stud(iron,V((s*.067,y+t*(.5*l-.045),z)),X*s,.013,'Iron')
    for k in (-1,1):
        bar(wood,'Walnut',(-.06,-.673 if k<0 else .209,.153),(-.06,.192 if k<0 else .671,.888),
            .052,.085,.007,X)
    # 受火一端的过梁在门柱处榫接，门上不伸到灯芯。
    box(wood,'Walnut',(0,.287,2.411),(.151,2.203,.131),.013)
    box(wood,'Oak',(.012,.294,2.325),(.153,2.151,.051),.007)
    for y in (-.74,.708):
        bar(wood,'Oak',(0,y,2.027),(0,y*.576,2.343),.068,.078,.009,X)
        box(iron,'Iron',(0,y,2.401),(.16,.085,.148),.008)
    for x in (-.113,0,.113):
        box(wood,'Oak',(x,-.008,1.13),(.11,1.392,.062),.007)
    box(wood,'Honey',(.168,-.008,1.126),(.024,1.395,.053),.005)
    for y in (-.612,.578):
        for s in (-1,1):
            bar(wood,'Walnut',(.041*s,y,.899),(.15*s,y,1.113),.055,.059,.006,Y)
        for x in (-.12,.12):
            stud(iron,V((x,y,1.161)),Z,.009,'Iron')
    # 北侧一扇窄木活板，朝室内略掩，边上有可抽销和两道铰链。
    ang=.15
    axes=rot(-ang,'Z')
    a,b,_=axes
    def panel(x,y,z):
        return local((-.018,.664,0),axes,x,y,z)
    for j in range(4):
        box(hatch,'Oak',panel(0,-.109*j-.055,1.693),(.039,.106,1.032),.004,axes)
    for z in (1.311,2.088):
        box(hatch,'Walnut',panel(-.036,-.22,z),(.045,.434,.076),.005,axes)
        box(iron,'Iron',panel(.025,-.188,z),(.012,.401,.039),.003,axes)
        for y in (-.36,-.18,-.051):
            stud(iron,panel(.032,y,z),a,.011,'Brass')
        lathe(iron,'Iron',panel(.028,.009,z),[(.013,-.073),(.023,-.06),(.019,-.048),
                  (.018,.048),(.022,.06),(.013,.073)],10)
        box(iron,'Iron',(.036,.709,z),(.046,.077,.057),.006)
    stud(iron,panel(.021,-.381,1.56),a,.025,'Bronze')
    oval(iron,'Bronze',panel(.053,-.381,1.521),b,Z,.034,.048,.006,18,7)
    # 夜班留下的一对钥匙和三张无字认领筹，外侧递单口留空。
    peg=V((.103,.968,1.452))
    pin(tally,'Iron',peg-X*.079,peg+X*.026,.013)
    stud(tally,peg+X*.026,X,.018,'Brass')
    oval(tally,'Brass',peg-Z*.042,Y,Z,.054,.054,.006,24,7)
    for s in (-1,1):
        c=peg+Y*(s*.029)-Z*.103
        d=(Y*(s*.12)-Z).normalized()
        oval(tally,'Iron',c,X,d,.024,.031,.006,16,7)
        pin(tally,'Iron',c+d*.027,c+d*.139,.007)
        for j in (0,1):
            box(tally,'Bronze',c+d*(.113+.018*j)+Y*(.009*s),(.011,.022+.008*j,.012),.002)
    for j in range(3):
        c=V((-.021,.051+.031*j,1.165+.007*j))
        box(tally,'Leather' if j==0 else 'Parchment',c,(.143,.095,.006),.001,yaw(.1-.13*j))
    for m in (wood,hatch,iron,tally):
        m.emit(34,p)


def desk():
    body=Piece('R10_C_ClerksDesk')
    leaves=Piece('R10_C_RequisitionLedger')
    tools=Piece('R10_C_FineInkAndSeal')
    shelf=Piece('R10_C_BoardAndPegs')
    stash=Piece('R10_C_ShelfStores')
    base=V((-3.56,-66.4,0))
    for s in (-1,1):
        x=s*.447
        for t in (-1,1):
            point=V((x,t*.26,0))
            box(body,'Walnut',point+Z*.358,(.076,.078,.716),.009)
            box(body,'Oak',point+Z*.041,(.088,.091,.074),.007)
            stud(body,point+Y*(t*.041)+Z*.151,Y*t,.013,'Iron')
        box(body,'Oak',(x,0,.152),(.06,.54,.058),.006)
        box(body,'Walnut',(x,0,.644),(.075,.567,.112),.007)
        box(body,'Walnut',(0,s*.26,.645),(.885,.054,.112),.007)
        bar(body,'Walnut',(x,0,.463),(x-s*.19,0,.703),.062,.051,.007,Y)
    box(body,'Oak',(0,0,.159),(.917,.063,.068),.006)
    for k in range(5):
        box(body,'Oak' if k!=3 else 'Walnut',(0,(k-2)*.14,.728),(1.079,.138,.064),.007)
        for s in (-1,1):
            stud(tools,V((s*.447,(k-2)*.14,.76)),Z,.008,'Iron')
    box(body,'Oak',(-.021,.299,.633),(.60,.043,.106),.007)
    for x in (-.242,.2):
        stud(tools,V((x,.324,.63)),Y,.023,'Brass')
        oval(tools,'Bronze',V((x,.341,.601)),X,Z,.032,.039,.005,16,6)
    # 原领用单位置露卷边。两片木夹板绕书脊销转动，墨迹在半盖下若隐若现。
    at=V((.247,0,0))
    angle=.102
    b=yaw(angle)
    a,d,_=b
    def paper(x,y,z):
        return local(at,b,x,y,z)
    box(leaves,'Walnut',paper(-.022,0,.773),(.384,.326,.026),.005,b)
    for k in range(4):
        box(leaves,'Parchment',paper(.005+k*.002,0,.788+k*.003),(.353,.272,.0029),.00065,yaw(angle+k*.016))
    def page(u,v):
        curl=max(0.,u-.797)/.203
        return paper(-.16+.37*u-.021*curl**3,v*.259-.131,
                     .802+(.036+.009*cos(v*pi))*curl**2+.0011*sin(tau*v+u*3))
    quilt(leaves,'Parchment',page,26,7,Z,.003)
    for j in range(6):
        for k in range(3):
            box(leaves,'Ink',paper(-.095+.087*k,.087-.031*j,.804),
                (.045+.011*sin(k*3+j),.003,.0017),0,b)
    pin(leaves,'Bronze',paper(-.183,-.164,.803),paper(-.183,.164,.803),.012,12)
    for s in (-1,1):
        lathe(leaves,'Brass',paper(-.183,s*.10,.803),[(.015,-.031),(.015,.031)],12,d)
    theta=.274
    face=(a*cos(theta)+Z*sin(theta),d,Z*cos(theta)-a*sin(theta))
    mid=paper(-.183,0,.804)+face[0]*.161
    box(leaves,'Oak',mid,(.327,.302,.019),.006,face)
    for s in (-1,1):
        c=mid+d*(s*.097)+face[2]*.011
        box(leaves,'Leather',c,(.291,.034,.006),.002,face)
        for t in (-1,1):
            stud(leaves,c+face[0]*(.125*t)+face[2]*.004,face[2],.009,'Brass')
    box(leaves,'Walnut',mid+face[2]*.011,(.18,.132,.011),.005,face)
    # 墨瓶、圈迹、削尖的苇笔和干封蜡。
    p=V((-.333,-.189,.761))
    lathe(tools,'Earth',p,[(.049,0),(.062,.013),(.064,.07),(.059,.099),(.036,.123),
                (.033,.138),(.041,.144),(.042,.156),(.031,.16),(.028,.153),(.028,.119)],20)
    lathe(tools,'Ink',p,[(.028,.122),(.028,.124)],18)
    lathe(tools,'Brass',p,[(.064,.044),(.067,.049),(.066,.063),(.061,.067)],20)
    for k in range(2):
        q=p+X*(.013-.031*k)+Z*.124
        t=V((-.35+.63*k,.12+.23*k,1)).normalized()
        lathe(tools,'Honey',q,[(.004,0),(.007,.12),(.006,.198+.021*k),(.003,.205+.021*k)],9,t)
        lathe(tools,'Ink',q,[(.007,.065),(.008,.092)],9,t)
    oval(tools,'Leather',V((-.315,-.036,.761)),X,Y,.057,.054,.0027,26,5)
    for j in range(9):
        stud(tools,V((-.261+.037*sin(j*1.74),-.062+j*.013,.761)),Z,.0028+.002*(1+cos(j*3)),'Ink',7)
    for j in range(2):
        q=V((-.402+j*.018,.139+.041*j,.778))
        pin(tools,'Wine',q,q+X*(.146-.025*j)+Y*.03,.014,9)
    lathe(tools,'Bronze',(-.16,.192,.76),[(.038,0),(.041,.01),(.029,.022),(.012,.026),
           (.012,.056),(.029,.081),(.026,.097),(.009,.117)],12)
    # 西侧原墙架。下排五挂钩，架上收折布、皮卷和两只带箍的备用匣。
    for j in range(2):
        z=1.30+j*.40
        box(shelf,'Oak',(-.52,.90,z),(.223,1.03,.047),.005)
        for y in (.485,1.315):
            box(shelf,'Walnut',(-.606,y,z-.104),(.066,.063,.311),.006)
            bar(shelf,'Walnut',(-.598,y,z-.238),(-.433,y,z-.019),.049,.052,.006,Y)
            stud(shelf,V((-.573,y,z+.026)),X,.011,'Iron')
        c=V((-.518,.712+.329*j,z+.109))
        box(stash,'Oak' if j else 'Walnut',c,(.172,.335,.172),.008)
        box(stash,'Walnut',c+Z*.092,(.18,.344,.034),.005)
        for t in (-1,1):
            box(stash,'Iron',c+Y*(t*.109)+Z*.012,(.185,.029,.203),.005)
            stud(stash,c+Y*(t*.109)+X*.094,X,.008,'Brass')
        box(stash,'Brass',c+X*.089+Z*.069,(.014,.046,.043),.003)
    for k in range(5):
        c=V((-.464,1.2-.16*k,1.26))
        tube(shelf,'Iron',[c+Z*.03,c-Z*.137,c-Z*.174+X*.01,c-Z*.197+X*.027,
                           c-Z*.193+X*.056,c-Z*.166+X*.072,c-Z*.15+X*.067],.009,8,Y)
        if k in (1,2,4):
            oval(stash,'Leather',c-Z*.252+X*.036,Y,Z,.037,.081,.008,20,8)
    for j in range(2):
        c=V((-.513,1.075+.113*j,1.375))
        lathe(stash,'Linen',c,[(.043,-.084),(.052,-.075),(.051,.064),(.042,.09)],15,X)
        binding(stash,'Cord',c,X,.051,.034,3,.006)
    for j in range(3):
        softpad(stash,'Linen' if j else 'Indigo',(-.52,.655,1.75+.046*j),(.181,.289,.053),n=20,crush=.004)
    for m in (body,leaves,tools,shelf,stash):
        m.emit(36,base)



def bunk():
    bed=Piece('R10_C_JoinersCot')
    pads=Piece('R10_C_HorsehairMattress')
    quilted=Piece('R10_C_RumpledCoverlet')
    trim=Piece('R10_C_FineBlanketWelts')
    belongings=Piece('R10_C_CotSatchel')
    # 低铺下只能放下标记。沿四角柱抬高，保留原占地和地面藏点，前侧空出蹲行净高。
    lift=.99
    base=V((-3.4,-64.5,lift))
    ladder=Piece('R10_C_BunkLadder')
    for s in (-1,1):
        x=s*.704
        for t in (-1,1):
            p=V((x,t*.332,0))
            h=.747 if s<0 else .457
            box(bed,'Walnut',p+Z*((h-lift)/2),(.079,.081,h+lift),.008)
            box(bed,'Iron',p+Z*(.019-lift),(.082,.084,.049),.005)
            box(bed,'Oak',p+Z*(.118-lift),(.087,.087,.157),.007)
            box(bed,'Iron',p+Z*(.195-lift),(.090,.09,.039),.005)
            box(bed,'Walnut',p+Z*.23,(.107,.108,.115),.009)
            stud(bed,p+Z*.225+Y*(t*.054),Y*t,.015,'Bronze')
            box(bed,'Oak',p+Z*h,(.089,.092,.031),.007)
            stud(bed,p+Z*.35+Y*(t*.041),Y*t,.014,'Iron')
        box(bed,'Oak',(x,0,.326),(.076,.684,.096),.007)
        box(bed,'Walnut',(0,.331*s,.335),(1.35,.072,.093),.008)
        box(bed,'Walnut',(x,0,.25-lift),(.071,.672,.066),.007)
        bar(bed,'Oak',(x,-.313,.254-lift),(x,.308,.238),.05,.066,.006,X)
        bar(bed,'Walnut',(x,.318,.25-lift),(0,.318,.225),.053,.058,.006,Y)
    box(bed,'Walnut',(0,.331,.252-lift),(1.38,.071,.069),.007)
    box(bed,'Walnut',(0,.331,.222),(1.38,.073,.083),.007)
    # 脚端朝走道设短梯，避免在隔断旁的窄缝攀爬。两只膝撑接入前后床枨。
    for x in (.372,.706):
        bar(ladder,'Oak',(x,-.557,-lift),(x,-.455,.357),.067,.067,.007,X)
        box(ladder,'Iron',(x,-.554,.038-lift),(.074,.082,.079),.006)
        box(ladder,'Walnut',(x,-.402,.317),(.081,.162,.078),.007)
        box(ladder,'Iron',(x,-.462,.318),(.078,.083,.085),.008)
        stud(ladder,V((x,-.504,.319)),-Y,.016,'Bronze')
        bar(ladder,'Walnut',(x,-.474,.116),(x,-.333,.321),.048,.056,.004,X)
    for k in range(4):
        z=.252+.266*k
        y=-.557+.102*z/1.347
        box(ladder,'Oak',(.539,y,z-lift),(.343,.111,.05),.008)
        box(ladder,'Honey',(.539,y-.052,z-lift+.009),(.283,.013,.023),.004)
        for x in (.372,.706):
            stud(ladder,V((x,y-.054,z-lift)),-Y,.012,'Iron')
    for j in range(10):
        box(bed,'Oak',(-.605+.134*j,0,.365),(.117,.638,.036),.005)
    for j in range(3):
        box(bed,'Oak',(-.7,0,.46+.106*j),(.042,.61,.099),.007)
    softpad(pads,'Linen',(0,0,.449),(1.391,.695,.148),n=56,crush=.009)
    softpad(pads,'Linen',(-.506,.029,.606),(.339,.53,.145),yaw(.113),44,.017)
    for j in range(2):
        seam=[]
        for theta in span(0,tau,64)[:-1]:
            u,v=cos(theta),sin(theta)
            k=(u**6+v**6)**(-1/6)
            seam.append(V((.688*u*k,.346*v*k,.422+j*.063+.006*sin(7*theta))))
        tube(trim,'Cord',seam,.005,6,Z,True)
    # 盖毯顺前沿翻落，中央掀起一角，保留铺下缺口。翻折段随曲面转动厚度。
    def cloth(u,v):
        x=-.393+u*1.078+.069*(1-u)**3*sin(9*v+.9)+.013*cos(14*v+3*u)
        bump=exp(-((u-.44)/.202)**2)
        depth=.257-.16*bump+.025*sin(tau*4*u+.2)
        wave=.016*sin(29*u+3*v)+.012*sin(14*u-5*v)+.007*cos(46*u+5*v)
        turn=max(0,min(Q,Q*(v-.621)/.132))
        over=max(0,(v-.753)/.247)
        y=.315-min(.621,v)*1.004-(.068+.97*wave)*sin(turn)-.033*over
        z=.569+.014*sin(12*v+1.2)*cos(7*u)+.72*wave*cos(turn)-.093*(1-cos(turn))-depth*over
        if v<.621:
            z=max(.536,z)
        z+=.037*(1-u)**3+.045*bump*exp(-((v-.45)/.23)**2)
        return V((x,y,z)),Z*cos(turn)-Y*sin(turn)
    rows=[]
    for v in span(0,1,36):
        path=[cloth(u,v) for u in span(0,1,54)]
        rows.append([p for p,n in path]+[p-n*.013 for p,n in reversed(path)])
    quilted.loft(rows,'Indigo',cloth=True)
    for u in (.018,.049,.921,.968):
        path=[cloth(u,v) for v in span(0,1,41)]
        tube(trim,'Cord' if u in (.018,.968) else 'Linen',[p+n*.003 for p,n in path],.006,6,X)
    for v in (.929,.973):
        path=[cloth(u,v) for u in span(0,1,58)]
        tube(trim,'Linen',[p+n*.004 for p,n in path],.006,6,Z)
    for j in range(32):
        p,n=cloth((j+.5)/32,1)
        tube(trim,'Cord',[p,p-Z*.014+Y*.008,p-Z*(.025+.007*cos(j*3))+X*.006],.003,5)
    # 小皮囊挂在床尾柱上，缺口和钥匙呼应。
    c=V((.827,-.246,.307))
    softpad(belongings,'Leather',c,(.127,.235,.231),n=24)
    softpad(belongings,'Walnut',c+Z*.057+X*.044,(.074,.241,.128),n=24,crush=.004)
    box(belongings,'Leather',c+X*.078,(.017,.049,.134),.004)
    stud(belongings,c+X*.084-Z*.025,X,.017,'Brass')
    tube(belongings,'Leather',[c+Z*.064-Y*.072,V((.763,-.356,.448)),
         V((.699,-.379,.441)),V((.665,-.337,.444)),V((.701,-.29,.439)),c+Z*.089+Y*.043],.012,8)
    for m in (bed,pads,quilted,trim,belongings,ladder):
        m.emit(43,base)


def smith():
    picks=Piece('R10_C_DressedStoneChisels')
    hafts=Piece('R10_C_GripBindings')
    rack=Piece('R10_C_SmithsToolRack')
    hammer=Piece('R10_C_MalletAndWedges')
    chips=Piece('R10_C_FineSpalls')
    base=V((3,-66.8,0))
    rg=Random(7310)
    # 四钎扁刃、冲尖与蘑菇头各异，尖端插入同一道石板缝。
    for j in range(4):
        toe=V((-.1+.12*j,.052-.015*j,0))
        head=V((.10*j,-.124,1.7-.049*j))
        z=(head-toe).normalized()
        x,y,_=axis_basis(z,R(.204*j-.27))
        l=(head-toe).length
        if j%2:
            rows=[]
            for w,d,h in ((.031,.002,-.006),(.031,.006,.023),(.024,.011,.052),(.015,.015,.133)):
                rows.append([toe+x*a*w+y*b*d+z*h for a,b in
                             ((-.82,-1),(.82,-1),(1,-.72),(1,.72),(.82,1),(-.82,1),(-1,.72),(-1,-.72))])
            picks.loft(rows,'Silver')
        else:
            lathe(picks,'Silver',toe,[(.002,-.009),(.007,.033),(.012,.055),(.018,.12),(.016,.147)],8,z)
        lathe(picks,'Iron',toe,[(.016,.119),(.02,.158),(.021,.182),(.017,.273),
                  (.018,.631),(.022,.736),(.022,l-.238),(.018,l-.14),
                  (.019,l-.045),(.025,l-.024),(.027,l-.01),(.019,l-.003)],8,z,x)
        lathe(picks,'Silver',toe,[(.026,l-.015),(.029,l-.009),(.025,l+.002),(.017,l+.004)],9,z)
        at=.793-.052*j
        if j!=2:
            p=toe+z*at
            lathe(hafts,'Leather',p,[(.024,-.146),(.029,-.122),(.028,.105),(.024,.124)],10,z)
            binding(hafts,'Cord' if j==3 else 'Leather',p-z*.008,z,.029,.211,12,.009)
            for s in (-1,1):
                binding(hafts,'Iron',p+z*(.119*s),z,.028,.031,3,.006)
        for k in range(6):
            p=toe+z*rg.uniform(.22,.577)+y*.017
            bar(hafts,'Silver',p,p+z*rg.uniform(.009,.039)+x*.003,.002,.002,0,x)
        p=toe.lerp(head,1.296/l)
        # 锻弯的 U 形挂钩，后背钉入墙板。
        tube(rack,'Iron',[V((p.x+dx,y_,1.297)) for dx,y_ in
             ((-.046,-.171),(-.046,p.y+.027),(-.026,p.y+.048),
              (.027,p.y+.048),(.046,p.y+.025),(.046,-.171))],.009,8,Z)
    box(rack,'Walnut',(.109,-.175,1.292),(.676,.055,.139),.01)
    for s in (-1,1):
        x=.109+.29*s
        box(rack,'Iron',(x,-.143,1.294),(.043,.028,.164),.005)
        for z in (1.253,1.34):
            stud(rack,V((x,-.127,z)),Y,.012,'Bronze',7)
    # 修补中的缝口用不规则石肩围住；散片在工具下方就地堆放。
    box(chips,'Basalt',(.1,.027,.007),(.646,.015,.008),.001,yaw(-.127))
    for i in range(46):
        p=V((rg.uniform(-.30,.872),rg.uniform(-.034,.31),.003))
        n=rg.randint(4,7)
        t=rg.uniform(0,pi)
        profile=[R(t+tau*(k+rg.uniform(-.27,.27))/n)*rg.uniform(.012,.04) for k in range(n)]
        h=rg.uniform(.008,.025)
        chips.loft([[p+v*(.71 if j else 1)+Z*(h*j) for v in profile] for j in (0,1)],
                   ('Ashlar','Marble','Basalt')[i%3])
    # 铁箍榔头靠在矮工具匣旁，木楔与手钎分格收纳。
    box(hammer,'Walnut',(.717,.036,.041),(.444,.36,.073),.007)
    for s in (-1,1):
        box(hammer,'Oak',(.717,.036+s*.16,.149),(.421,.032,.185),.005)
        box(hammer,'Oak',(.717+.207*s,.036,.194),(.031,.351,.295),.007)
        box(hammer,'Iron',(.717+.168*s,.036,.126),(.032,.362,.166),.004)
        stud(hammer,V((.717+.168*s,.218,.161)),Y,.011,'Bronze')
    pin(hammer,'Walnut',(.486,.036,.29),(.946,.036,.29),.024,12)
    for j in range(6):
        p=V((.581+.049*j,.108,.078))
        d=V((.36*sin(j*4),.082+.21*cos(j),1)).normalized()
        lathe(hammer,'Iron' if j%2 else 'Honey',p,[(.003,0),(.021,.109),
                (.022,.198+.039*cos(j)),(.017,.215+.039*cos(j))],7,d)
    p=V((.486,.263,.067))
    b=yaw(-.22)
    lathe(hammer,'Iron',p,[(.05,-.119),(.063,-.111),(.059,-.062),
            (.044,-.046),(.053,.008),(.051,.072),(.046,.115),(.036,.135)],8,b[1])
    for s in (-1,1):
        lathe(hammer,'Silver',p,[(.047,.101),(.049,.115),(.043,.123)],8,b[1]*s)
    d=(-b[0]-Z*.071).normalized()
    lathe(hammer,'Honey',p,[(.02,-.073),(.028,-.057),(.025,.155),(.019,.283),
                           (.023,.437),(.029,.474),(.021,.487)],11,d)
    binding(hammer,'Leather',p+d*.39,d,.023,.139,9,.0087)
    for m in (picks,hafts,rack,hammer,chips):
        m.emit(36,base)


def hitch():
    fixture=Piece('R10_C_LampCleat')
    cord=Piece('R10_C_QuickReleaseBight')
    p=V((2.2,-64,1.9))
    # 从原壁烛托的侧耳引到墙上双角绳栓。绳头保留可抽出的活套，止于墙边。
    box(fixture,'Iron',(.031,.077,-.061),(.159,.05,.252),.016)
    for z in (-.15,.034):
        for x in (-.023,.085):
            stud(fixture,V((x,.049,z)),-Y,.012,'Brass')
    lathe(fixture,'Bronze',(.025,.073,-.029),[(.038,.001),(.039,.033),(.019,.058),(.019,.103)],14,-Y)
    # 活套的长弯挂在另一枚壁钉上；另一端在原烛托的锻铁细臂上有实扣。
    eye=V((.198,-.051,-.119))
    pin(fixture,'Iron',eye+Y*.16,eye,.014)
    stud(fixture,eye,-Y,.026,'Bronze')
    lathe(fixture,'Bronze',eye+Y*.141,[(.033,-.011),(.045,-.003),(.045,.017)],12,Y)
    oval(fixture,'Iron',V((.009,-.085,-.081)),X,Z,.028,.022,.007,18,7)
    tube(fixture,'Iron',[V((x,y,z)) for x,y,z in ((-.099,-.038,.004),(-.068,-.024,-.021),
                (-.031,-.021,-.028),(.068,-.021,-.028),(.128,-.025,-.014),(.161,-.036,.012))],.015,9,Z)
    def through(points,n):
        path=[V(v) for v in points]
        out=[]
        for j in range(len(path)-1):
            a,b,c,d=path[max(0,j-1)],path[j],path[j+1],path[min(len(path)-1,j+2)]
            for u in span(0,1,n)[:-1]:
                out.append((b*2+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*(b-c)+d-a)*u**3)*.5)
        return out+[path[-1]]
    rope(cord,through([(.032,-.088,-.074),(.019,-.065,-.059),(-.054,-.034,-.054),
         (-.071,-.012,-.023),(-.057,.005,.013),(.036,.008,-.036),(.098,-.006,-.057),
         (.123,-.012,-.031),(.106,-.025,.008),(.017,-.059,-.023),(-.032,-.079,-.054),
         (-.046,-.073,-.142),(-.046,-.067,-.198),(-.038,-.068,-.216),(-.02,-.071,-.223),
         (-.002,-.075,-.216),(.009,-.081,-.191),(.022,-.11,-.089),(.026,-.114,-.061),
         (.038,-.113,-.045),(.056,-.109,-.043),(.072,-.112,-.056),
         (.081,-.117,-.099),(.126,-.091,-.32),(.194,-.06,-.436),
         (.223,-.028,-.444),(.253,-.012,-.314),(.228,-.027,-.147),(.198,-.027,-.094),
         (.157,-.024,-.127),(.126,-.033,-.238),(.071,-.053,-.422),(.115,-.035,-.568)],10),.011,.091,6)
    binding(cord,'Leather',V((.098,-.043,-.519)),V((.24,.09,-.966)),.014,.053,5,.0055)
    lathe(cord,'Bronze',(.118,-.033,-.57),[(.017,-.022),(.019,-.015),(.018,.011),(.013,.018)],10)
    for m in (fixture,cord):
        m.emit(48,p)



def check():
    """交付前的检查也在集成入口运行，保证对象和三角预算随参数生效。"""
    bpy.context.view_layer.update()
    counted=set()
    for room in ('R07','R10'):
        objects=[o for o in bpy.context.scene.objects if o.name.startswith(room+'_')]
        total,slots=0,0
        for o in objects:
            assert re.fullmatch(r'R(07|10)_[CS]_[A-Za-z][A-Za-z0-9]*',o.name) and len(o.name)<=55,o.name
            assert o.type=='MESH' and not o.parent and not o.modifiers and o.matrix_world.determinant()>0,o.name
            me=o.data
            assert 1<=len(me.materials)<=8 and all(m.name in PAL for m in me.materials),o.name
            assert len(me.uv_layers)==1 and me.polygons,o.name
            slots+=len(me.materials)
            total+=len(me.loops)-2*len(me.polygons)
            for v in me.vertices:
                x,y,z=o.matrix_world@v.co
                assert abs(x)<5.65 and ((-130.15<y<-118.85 and -.59<z<19.84) if room=='R07'
                    else (-67.13<y<-57.82 and -5.6<z<6.15)),(o.name,x,y,z)
            if me in counted:
                continue
            counted.add(me)
            me.calc_loop_triangles()
            assert all(t.area>1e-11 and t.normal.length>.99 for t in me.loop_triangles),o.name
            assert all(f.area>1e-11 and f.normal.length>.99 for f in me.polygons),o.name
            bm=bmesh.new()
            bm.from_mesh(me)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges),o.name
            assert bm.calc_volume(signed=True)>0,o.name
            bm.free()
        assert 10<=len(objects)<=50 and 120000<=total<=220000,(room,total)
        print('30',room,len(objects),'objects',len(set(o.data for o in objects)),'meshes',
              total,'triangles',slots,'slots',flush=True)


def build():
    lamp()
    grand_rail()
    stair_repairs(C7,8,0,69,-318,45,True)
    carpet_finish()
    sedan()
    roster()
    service_stair()
    booth()
    desk()
    bunk()
    smith()
    hitch()
    check()
