"""41 · 一盅汤。餐厅和厨房。坐标沿用原工程，Y 为 -s，单位米。"""
from math import pi, tau, sin, cos, exp, atan2, sqrt
from contextlib import contextmanager
import re
import bpy
import bmesh
import numpy as np
from mathutils import Vector as V, Matrix

X, Y, Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
I = Matrix.Identity(4)
S = (-1, 1)
T = lambda x,y,z: Matrix.Translation((x,y,z))
rz = lambda a: Matrix.Rotation(a, 4, 'Z')
rx = lambda a: Matrix.Rotation(a, 4, 'X')
ry = lambda a: Matrix.Rotation(a, 4, 'Y')
scale = lambda x,y,z: Matrix.Diagonal((x,y,z,1.))
COLOR = dict(Oak=(.18,.066,.026), Walnut=(.085,.024,.011), Honey=(.42,.19,.061),
    Ebony=(.032,.012,.009), Leather=(.20,.073,.039), Bark=(.115,.044,.019),
    Bronze=(.26,.108,.033), Brass=(.48,.21,.045), Copper=(.62,.165,.049),
    Gilt=(.56,.30,.082), BrightGold=(.82,.49,.17), Silver=(.64,.60,.53),
    Patina=(.047,.15,.113), Iron=(.073,.061,.056), Midnight=(.024,.031,.067),
    Linen=(.61,.49,.313), Pearl=(.87,.77,.625), Scarlet=(.41,.023,.025),
    Wine=(.155,.009,.024), Indigo=(.048,.08,.17), Cord=(.38,.21,.10),
    Parchment=(.76,.61,.372), Wax=(.92,.64,.32), Ink=(.023,.013,.010),
    Ivory=(.67,.55,.435), Plaster=(.47,.394,.313), Earth=(.403,.115,.058),
    Basalt=(.115,.103,.113), Ashlar=(.344,.294,.259), Verdant=(.032,.105,.055))

def material(k):
    mat = bpy.data.materials.get(k)
    if mat is None:
        mat = bpy.data.materials.new(k)
        mat.diffuse_color = (*COLOR[k], 1)
        metal = k in ('Silver','Copper','Gilt','BrightGold','Iron','Brass','Bronze')
        mat.metallic = .81 if metal else 0
        mat.roughness = (.40 if k in ('Iron','Bronze') else .26) if metal else .68
    return mat

def seq(n):
    return [i/n for i in range(n+1)]

def angles(n):
    return [tau*i/n for i in range(n)]

def ga(x):
    return exp(-x*x)

def bez(a,b,c,d,n=8):
    a,b,c,d = map(V, (a,b,c,d))
    return [(1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d for t in seq(n)]

def arc(c, r, side, up, start, end, n=12):
    return [V(c)+r*(cos(t)*side+sin(t)*up) for t in (start+(end-start)*q for q in seq(n))]

def rounded(w,d,r,n=2):
    r = min(r,w*.49,d*.49)
    return [V((sx*(w*.5-r)+r*cos(q),sy*(d*.5-r)+r*sin(q),0))
            for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
            for q in ((i+t)*pi/2 for t in seq(n))]

class Mesh:
    """闭合放样构件。模具局部坐标，交付时仅重复件保留实例变换。"""
    def __init__(self):
        self.v, self.f, self.mi, self.mat = [], [], [], {}
        self.M = I

    @contextmanager
    def at(self,m):
        prev = self.M
        self.M = prev @ m
        try:
            yield
        finally:
            self.M = prev

    def add(self,rows):
        i = len(self.v)
        self.v.extend(self.M @ V(v) for v in rows)
        return list(range(i,len(self.v)))

    def face(self,m,vs):
        self.f.append(vs)
        self.mi.append(self.mat.setdefault(m,len(self.mat)))

    def join(self,m,a,b,closed=True):
        for i in range(0 if closed else 1,len(a)):
            self.face(m,(a[i-1],a[i],b[i],b[i-1]))

    def loft(self,m,rows,closed=False,trim=None):
        rings = [self.add(row) for row in rows]
        if closed:
            rings.append(rings[0])
        else:
            self.face(m,rings[0][::-1])
            self.face(m,rings[-1])
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            self.join(trim.get(i,m) if trim else m,a,b)

    def box(self,m,c,d,b=.004,r=0,n=1):
        w,l,h = d
        b = min(b,.39*w,.39*l,.38*h)
        rr = min(max(r,b*1.55),.48*w,.48*l)
        with self.at(T(*c)):
            self.loft(m, [[p+z*Z for p in rounded(w-2*s,l-2*s,rr-s,n)]
                          for z,s in ((-.5*h,b),(-.5*h+b,0),(.5*h-b,0),(.5*h,b))])

    def bar(self,m,a,b,w,l,bevel=.003):
        d = V(b)-V(a)
        with self.at(T(*((V(a)+V(b))*.5)) @ d.to_track_quat('Z','Y').to_matrix().to_4x4()):
            self.box(m,(0,0,0),(w,l,d.length),bevel)

    def pot(self,m,c,profile,n=20,trim=None,flute=None):
        self.loft(m, [[V(c)+Z*z+(r if not flute else r*flute(t,i))*(cos(t)*X+sin(t)*Y)
                       for t in angles(n)] for i,(r,z) in enumerate(profile)], trim=trim)

    def bead(self,m,c,r,n=10,l=5):
        x,y,z=(r,r,r) if isinstance(r,(int,float)) else r
        self.loft(m, [[V(c)+V((x*cos(q)*cos(t),y*cos(q)*sin(t),z*sin(q))) for t in angles(n)]
                      for q in ((u-.5)*2.78 for u in seq(l))])

    def pipe(self,m,points,r,n=7,loop=False,normal=None):
        path = list(map(V,points))
        rows, up = [], None
        for i,p in enumerate(path):
            a = path[i-1] if loop or i else p
            b = path[(i+1)%len(path)] if loop or i+1<len(path) else p
            axis = ((p-a).normalized()+(b-p).normalized()).normalized()
            if normal is not None:
                up = normal
            elif up is None:
                up = Z if abs(axis.z)<.88 else X
            across = axis.cross(up).normalized()
            up = across.cross(axis)
            radius = r[i] if isinstance(r,(tuple,list)) else r
            rows.append([p+radius*(cos(q)*up+sin(q)*across) for q in angles(n)])
        self.loft(m,rows,loop)

    def ring(self,m,c,r,w,n=22,k=6,x=X,y=Y):
        self.pipe(m,[V(c)+r*(cos(q)*x+sin(q)*y) for q in angles(n)],w,k,True,x.cross(y))

    def cloth(self,m,rows,offset,band=None):
        top = [self.add(row) for row in rows]
        inside = [self.add([V(p)-(offset(i,j) if callable(offset) else offset)
                  for i,p in enumerate(row)]) for j,row in enumerate(rows)]
        for j in range(len(rows)-1):
            for i in range(len(rows[0])-1):
                color = band(i,j) if band else m
                for layer,mat in ((top,color),(inside,m)):
                    a,b = layer[j],layer[j+1]
                    self.face(mat,(a[i],a[i+1],b[i+1]))
                    self.face(mat,(a[i],b[i+1],b[i]))
        for k in (0,-1):
            self.join(m,top[k],inside[k],False)
            self.join(m,[a[k] for a in top],[a[k] for a in inside],False)

    def make(self,name):
        assert 1<=len(self.mat)<=8 and self.mat.keys()<=COLOR.keys(), (name,list(self.mat))
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        for k in self.mat:
            me.materials.append(material(k))
        me.polygons.foreach_set('material_index',np.asarray(self.mi,np.int32))
        assert not me.validate(verbose=True),name
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.normal_update()
        for e in bm.edges:
            assert e.is_manifold and e.is_contiguous, (name,e.index)
            e.smooth = e.calc_face_angle()<1.135
        for f in bm.faces:
            assert f.normal.length_squared>.99,(name,f.index,tuple(f.verts[0].co))
            f.smooth = len(f.verts)<=4
            if not f.smooth:
                for e in f.edges:
                    e.smooth=False
        bm.to_mesh(me)
        bm.free()
        me.update()
        me.calc_loop_triangles()
        v = np.empty((len(me.vertices),3),np.float32)
        t = np.empty((len(me.loop_triangles),3),np.int32)
        me.vertices.foreach_get('co',v.ravel())
        me.loop_triangles.foreach_get('vertices',t.ravel())
        a,b,c=v[t].transpose(1,0,2)
        area = np.linalg.norm(np.cross(b-a,c-a),axis=1)
        assert np.isfinite(v).all() and area.min()>2e-10,(name,area.min(),a[area.argmin()])
        normal = np.empty((len(me.polygons),3),np.float32)
        count = np.empty(len(normal),np.int32)
        vi = np.empty(len(me.loops),np.int32)
        me.polygons.foreach_get('normal',normal.ravel())
        me.polygons.foreach_get('loop_total',count)
        me.loops.foreach_get('vertex_index',vi)
        axis = np.repeat(np.abs(normal).argmax(1),count)
        uv = np.column_stack((v[vi,(axis==0).astype(int)],v[vi,np.where(axis==2,1,2)]))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.ravel())
        return me

class Room:
    def __init__(self,code):
        self.code=code
        self.objs=[]

    def put(self,suffix,form,world=I):
        name = self.code+'_'+suffix
        assert len(name)<=55 and re.fullmatch(r'R(04|09)_[CS]_[A-Za-z0-9_]+',name),name
        me = form.make(name) if isinstance(form,Mesh) else form
        obj=bpy.data.objects.new(name,me)
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world=world
        assert obj.name==name,name
        self.objs.append(obj)
        return me

    def check(self):
        bpy.context.view_layer.update()
        tris=sum(len(o.data.loop_triangles) for o in self.objs)
        unique=set(o.data for o in self.objs)
        print('ROOM',self.code,'objects',len(self.objs),'tri',tris,'masters',len(unique),
              'unique tri',sum(len(me.loop_triangles) for me in unique),
              'slots',sum(len(o.material_slots) for o in self.objs),flush=True)
        low,high=((-10.02,-62,7.999),(10.02,-46,14.6)) if self.code=='R04' else ((-6.16,-57.05,3.199),(6.16,-46,7.16))
        for o in self.objs:
            pts=np.array([o.matrix_world@V(p) for p in o.bound_box])
            assert (pts.min(0)>=low).all() and (pts.max(0)<=high).all(),(o.name,pts.min(0),pts.max(0))
            assert not o.parent and not o.modifiers and o.matrix_world.to_3x3().determinant()>.999
        assert 10<=len(self.objs)<=50 and 120000<=tris<=220000,(self.code,tris,len(self.objs))


# 餐厅。局部 x 轴朝北，-y 对应正面红毯一侧。
TABLE = T(0,-54.1,8) @ rz(pi/2)
TRAY = .183                      # 鎏银托盘与中案汤渍共用足圈
SEATS = (-4.50,-3.01,-1.92,.0,1.50,3.02,4.49)

def refectory(room):
    a = Mesh()
    a.box('Oak',(0,0,.737),(10.60,1.45,.114),.009,.067,3)
    for side in S:
        a.box('Walnut',(0,side*.634,.636),(10.32,.062,.112),.006)
        for x in (-4.88,-2.47,0,2.48,4.88):
            a.pot('Oak',(x,side*.614,0),[(.078,0),(.081,.031),(.054,.062),(.047,.18),
                (.077,.27),(.077,.307),(.055,.348),(.048,.50),(.075,.557),(.075,.70)],10,
                {0:'Walnut',4:'Walnut'})
    room.put('C_RefectoryOak',a,TABLE)
    # 一整块亚麻外皮，从板边圆角过渡到重力褶。藏点处两面掀起。
    linen=Mesh()
    perimeter=[]
    for sx,sy,count in ((1,1,118),(-1,1,19),(-1,-1,118),(1,-1,19)):
        p=V((sx*5.255,sy*.674,0))
        first=atan2(sy,sx)-pi/4
        perimeter += [(p,V((cos(q),sin(q),0))) for q in
                      (first+t*pi/2 for t in seq(5)[:-1])]
        v = V((cos(first+pi/2),sin(first+pi/2),0))
        dest = V((-p.x,p.y,0)) if count>20 else V((p.x,-p.y,0))
        perimeter += [(p.lerp(dest,t),v) for t in seq(count)[:-1]]
    # 红旗下方的亚麻受重力压平，两层在桌端共用同一个圆角截面。
    # t 是裙边的原始层位，q 是截面的外法线相对竖直方向的角度。
    def bend(q):
        return (5.280+.060*sin(q),.740+.060*cos(q),q)
    shoulder=[(5.221,.799,0)]+[bend(t*pi/2) for t in seq(4)]
    shoulder += [(5.34,z,pi/2) for z in (.709,.684,.663,.581,.421,.252,.176,.161,.139,.116,.106,.094)]
    def seat_point(sx,y,x,z):
        drop=max(0.,.740-z)
        x+=drop*(.069+.018*sin(10*y+sx*.37)+.013*cos(16*y-.52))
        return V((sx*x,y,z))
    def edge(i,t,inner):
        p,v=perimeter[i]
        u=i/len(perimeter)*tau
        slack = .52*ga((p.x+1.30+.088*v.y)/.44)*abs(v.y)
        q = u*51+.46*sin(11*u)+.64*t*cos(21*u)
        ripple = .033*sin(q)+.016*cos(33*u+.4*t)+.011*sin(87*u+1.25*t)
        corner=ga((abs(p.x)-5.255)/.28)*ga((abs(p.y)-.674)/.20)
        # 布在桌角和每个席位的夹点抽紧，放开的部分顺重力展开。
        fall=max(0,t)
        z=.757-(.670+.030*sin(17*u)+.016*cos(36*u)-slack)*fall
        pull=0.
        if abs(v.y)>.95:
            for k,seat in enumerate(SEATS):
                dx=p.x-seat-.25*v.y*cos(k*4.27)-.097*fall*sin(3*k+v.y)
                pull+=ga(dx/.105)-.52*ga((dx+.139)/.106)
        else:
            dx=abs(p.y)-.46+.038*sin(v.x*3+fall*4)
            pull=ga(dx/.084)-.62*ga((dx+.11)/.074)
        gather=.0105*pull+.007*sin(q+.7)+.006*corner*sin(2*q+.2)
        reach=.084+.058*fall+(.24+.76*fall)*ripple+.061*corner*fall
        reach+=.041*fall*slack+.016*sin(q*.51+8*fall)*fall
        reach+=.034*pull*(.53+fall)+.023*corner*sin(q*1.6+.7)
        reach+=.015*sin(2*q-.79+3*fall)*ga((fall-.20)/.25)*(1-corner)
        reach=max(.057,reach)
        z+=gather*(1.0-.61*fall)
        if t<0:
            if t<=-2:
                # 回到餐盘下的平整区域。保留中心桌旗和全部器皿的支承高度。
                r=p+v*.046
                inset=1. if t==-3 else .49
                return V((r.x*(1-.015*inset),r.y*(1-.094*inset),
                          (.799 if t==-3 else .803+.27*gather)-(.006 if inner else 0)))
            reach,z=(.046,.807+.64*gather) if t<-.5 else (.066+.50*gather,.792+gather)
        return p+v*(reach-(.005 if inner else 0))+Z*(z-(.006 if inner and t<0 else 0))
    # 板面压平，面边埋入翻下的布口。
    linen.box('Pearl',(0,0,.793),(10.505,1.349,.014),.003,.043,4)
    steps=[-3,-2,-1,-.25,0,.051,.067,.104,.12,.24,.48,.72,.875,.895,.925,.965,.981,1]
    def cloth_edge(i,k,inner):
        base=edge(i,steps[k],inner)
        p,v=perimeter[i]
        if abs(v.x)<.99 or abs(p.y)>.470 or k>=len(shoulder):
            return base
        x,z,q=shoulder[k]
        smooth=seat_point(v.x,p.y,x,z)
        if inner:
            smooth-=.006*(v.x*sin(q)*X+cos(q)*Z)
        w=min(1.,max(0.,(.470-abs(p.y))/.147))
        return base.lerp(smooth,w*w*(3-2*w))
    rings=[[cloth_edge(i,k,inner) for i in range(len(perimeter))]
           for inner in (False,True)
           for k in (reversed(range(len(steps))) if inner else range(len(steps)))]
    # 内外面共用对角线，防止褶口穿插。
    shell=[linen.add(row) for row in rings]
    for j,(a,b) in enumerate(zip(shell,shell[1:]+shell[:1])):
        m={5:'Linen',7:'Linen',12:'Linen',13:'Wine',15:'Linen',17:'Linen'}.get(j,'Pearl')
        if j>=len(steps):
            a,b=b,a
        for i in range(len(a)):
            linen.face(m,(a[i-1],a[i],b[i]))
            linen.face(m,(a[i-1],b[i],b[i-1]))
    # 手缝两道回边。靠近餐位的滚绳随裙边同起同落。
    for t in (.875,.965):
        line=[cloth_edge(i,steps.index(t),False)+perimeter[i][1]*.001 for i in range(len(perimeter))]
        linen.pipe('Linen',line,.0033,5,True,Z)
    # 上沿的十字盘绣从布面采样，跟随受力点抬起，不增加材质槽。
    # 交叉绣在旗边外侧收针，避免线股从受压区顶起旗面。
    for phase in S:
        thread=[]
        start=next(i for i,(p,v) in enumerate(perimeter) if abs(v.x)>.99 and abs(p.y)<.24)
        for j in range(len(perimeter)+1):
            i=(start+j)%len(perimeter)
            p,v=perimeter[i]
            if abs(v.x)>.99 and abs(p.y)<.24:
                if thread:
                    for k in (0,-1):
                        thread[k].x-=.004*(1 if thread[k].x>0 else -1)
                    linen.pipe('Wine' if phase==1 else 'Linen',thread,.0026,5,False,Z)
                    thread=[]
                continue
            s=.5+phase*(.445 if i%2 else -.445)
            thread.append(rings[6][i].lerp(rings[7][i],s)+.0019*v)
    room.put('C_LinenLiftedHem',linen,TABLE)

    b=Mesh()
    # 桌旗厚 9.65 mm。板上由亚麻承托，越过圆角后略松，旗尖独立垂下。
    xs=[(5.221*t,.800,0) for t in seq(5)]+[bend(t*pi/2) for t in seq(8)]
    xs+=[(5.34,z,pi/2) for z in (.69,.58,.454,.381,.356,.336,.317)]
    paths=[(-x,z,-t) for x,z,t in xs[:0:-1]]+xs
    ys=(-.232,-.220,-.213,-.204,-.175,-.167,-.085,0,.085,.167,.175,.204,.213,.220,.232)
    rows=[]
    for x,z,q in paths:
        r=[]
        for y in ys:
            sx=1 if x>0 else -1
            tip=max(0.,(.48-z)/.163)
            h=z-.072*(1-(y/.232)**2)*tip
            base=seat_point(sx,y,abs(x),h)
            slack=.00035+.00265*sin(q)**2+.0026*max(0.,.74-h)+.001*tip
            slack+=.00165*ga((abs(x)-5.31)/.047)*ga((h-.79)/.091)
            r.append(base+(.00965+slack)*(sin(q)*X+cos(q)*Z))
        rows.append(r)
    b.cloth('Wine',rows,lambda i,j:.00965*(sin(paths[j][2])*X+cos(paths[j][2])*Z),
            lambda i,j:'Gilt' if i in (1,4,9,12) or j in (1,len(rows)-3) else
            'Scarlet' if i in (3,10) or j in (2,len(rows)-4) else 'Wine')
    for sx in S:
        for k in range(15):
            e=rows[0 if sx<0 else -1]
            y=(k-7)*.030
            n=next(i for i in range(1,len(e)) if e[i].y>=y)
            p=e[n-1].lerp(e[n],(y-e[n-1].y)/(e[n].y-e[n-1].y))
            p.x-=sx*.003
            b.pipe('Gilt',[p+.007*Z,p+.003*sx*X-.016*Z,p+V((sx*.012,.004*sin(k),-.047-.007*sin(2.3*k)))],
                   [.004,.005,.009],5)
        for k in range(7):
            c=V((SEATS[k],sx*.191,.811))
            b.pipe('Gilt',[c+V((.084*cos(t),.014*sin(2*t),.004*sin(t))) for t in angles(32)],
                   .0020,5,True,Z)
        # 狭带上的断续金线绕开大交环，在转折处换针。
        for x0,x1 in zip((-5.24,)+SEATS,SEATS+(5.24,)):
            length=x1-x0-.217
            n=max(12,int(length/.038))
            for phase in S:
                b.pipe('Gilt',[V((x0+.108+t*length,sx*.19+.0105*phase*sin(t*round(length/.163)*pi),
                    .8105+.0017*phase*cos(t*round(length/.163)*pi))) for t in seq(n)],.0021,5)
    room.put('C_DamaskRunnerAndFringe',b,TABLE)

def chair(royal, rounded_cap=False):
    a=Mesh()
    for sx in S:
        for sy in S:
            px,py=.207*sx,.196*sy
            a.pot('Oak',(px,py,0),[(.028,0),(.034,.020),(.026,.045),(.018,.105),
                (.022,.196),(.034,.277),(.032,.31),(.025,.334),(.035,.361),(.034,.424)],8,
                {0:'Walnut',5:'Walnut'})
        a.box('Walnut',(sx*.207,0,.39),(.050,.40,.076),.004)
        a.pipe('Oak',[(sx*.207,-.207,.177),(sx*.207,.206,.177)],.018,8)
        a.box('Oak',(0,sx*.194,.39),(.422,.052,.086),.005)
        # 背柱连后脚，肩线外张，靠背有后倾角。
        with a.at(T(sx*.207,-.196,.405) @ rx(.091)):
            a.pot('Oak',(0,0,0),[(.033,0),(.031,.117),(.027,.159),(.028,.527),
                   (.037,.55),(.036,.578),(.028,.588),(.032,.658),(.034,.698),
                   (.025,.709)]+([(.036,.728),(.037,.748),(.026,.767),(.009,.772)]
                   if rounded_cap else [(.033,.74),(.024,.77),(.006,.80)]),
                   10,{4:'Walnut',8:'Gilt',9:'Walnut' if rounded_cap else 'Oak'})
        a.pipe('Walnut',[(sx*.112,-.207,.44),(sx*.13,-.241,.908)],.012,7)
    a.pipe('Oak',[(-.205,.018,.177),(.205,.018,.177)],.018,8)
    a.box('Walnut',(0,0,.434),(.506,.467,.047),.007,.043,2)
    a.loft('Wine' if royal else 'Leather',[[p+z*Z for p in rounded(w,d,r,2)]
        for z,w,d,r in ((.454,.463,.433,.055),(.467,.476,.44,.054),
                        (.494,.448,.412,.061),(.499,.37,.338,.074))],trim={0:'Walnut'})
    # 双弧形透雕，合在一枚下垂的花苞上。
    with a.at(T(0,-.196,.405) @ rx(.091)):
        a.box('Walnut',(0,0,.286),(.401,.047,.066),.005)
        for sx in S:
            a.pipe('Oak',bez((sx*.200,0,.707),(sx*.133,0,.653),(sx*.082,0,.706),
                            (0,0,.766),6),[.039,.038,.036,.036,.035,.036,.039],9)
            a.pipe('Oak',bez((sx*.187,0,.313),(sx*.184,0,.51),(sx*.111,0,.55),
                            (0,0,.617),7),.018,7)
            a.pipe('Walnut',bez((sx*.184,0,.565),(sx*.10,0,.493),(sx*.033,0,.392),
                            (0,0,.307),6),.013,6)
        a.pot('Walnut',(0,0,0),[(.010,.535),(.042,.611),(.029,.659),(.025,.723),
            (.032,.77),(.014,.804)],10,{2:'Gilt'})
        a.bead('Gilt',(0,-.038,.614),(.022,.009,.027),8,4)
        if royal:
            a.box('Wine',(0,.008,.47),(.348,.065,.405),.016,.044,3)
            for s in S:
                for k in range(6):
                    a.bead('Gilt',(.156*s,.039,.315+.062*k),.006,7,4)
                a.pipe('Gilt',bez((0,.040,.347),(.177*s,.043,.488),
                       (.052*s,.043,.534),(0,.041,.633),10),.005,6)
            a.ring('Gilt',(0,.036,.488),.092,.006,26,6,X,Z)
            a.bead('Bronze',(0,.044,.488),(.032,.014,.046),14,6)
    if royal:
        for sx in S:
            a.pot('Oak',(sx*.22,.144,.439),[(.028,0),(.023,.034),(.016,.073),
                (.026,.12),(.028,.15),(.021,.18),(.031,.21)],12,{3:'Gilt'})
            a.box('Walnut',(sx*.22,-.012,.648),(.075,.49,.048),.009,.034,3)
            a.pipe('Gilt',[V((sx*.22,0,.474))+p for p in rounded(.032,.407,.014,3)],
                   .004,5,True,Z)
    return a


def spoon(a,c,length=.21,m='Silver'):
    # 凹勺面、细颈与掌端鼓起的柄。局部 +Y 为勺头。
    with a.at(T(*c) @ scale(length/.21,length/.21,length/.21)):
        with a.at(T(0,.056,0) @ scale(.70,1,1)):
            a.pot(m,(0,0,0),[(.010,0),(.028,.005),(.039,.013),(.040,.017),
                (.038,.018),(.026,.009),(.009,.004)],14)
        a.pipe(m,[(0,.023,.014),(0,-.016,.015),(0,-.079,.007),(0,-.103,.007),
                     (0,-.112,.007)],[.006,.004,.005,.008,.004],7)

def setting(folded=False, spread=False):
    a=Mesh()
    # 同一套餐具按摆放手势复用四组网格。杯脚避开刀尖，匙柄都朝向座位。
    cup,ladle,knife,twist = (
        ((-.161,.151),(.204,-.048,-.059),(-.195,-.062,.033),-.105),
        ((-.211,.121),(.193,-.036,.078),(-.208,-.078,-.045),.173),
        ((-.264,.103),(.219,-.027,.123),(-.192,-.080,.092),-.218),
        ((-.211,.145),(.201,-.057,-.061),(-.201,-.071,-.108),.085)
    )[int(folded)+2*int(spread)]
    a.pot('Silver',(0,0,0),[(.072,0),(.094,.001),(.119,.014),(.144,.019),
        (.151,.023),(.150,.027),(.128,.024),(.116,.022),(.099,.011),(.080,.008)],32,
        {4:'Gilt',6:'Bronze'})
    a.pot('Bronze',(*cup,0),[(.039,-.001),(.042,.003),(.04,.008),(.016,.015),
        (.009,.035),(.008,.075),(.016,.085),(.013,.094),(.035,.107),(.044,.133),
        (.048,.181),(.045,.184),(.043,.179),(.039,.134),(.027,.115),(.008,.105)],
        16,{1:'Gilt',5:'Gilt',9:'Silver',10:'Gilt',11:'Gilt'})
    # 匙背与柄尾同时着布。相邻席位的餐刀有两种磨过的刃线。
    with a.at(T(*ladle[:2],-.0006)@rz(ladle[2])):
        spoon(a,(0,0,0))
    with a.at(T(*knife[:2],0)@rz(knife[2])):
        a.pipe('Bronze',[(0,-.086,.006),(0,-.074,.006),(0,-.032,.006),(0,0,.006)],
               [.006,.009,.006,.008],7)
        shape=[(-.006,-.005),(-.007,.107),(-.005,.127),(.004,.137 if folded else .132),
               (.012,.121),(.011,.031),(.008,.017),(.005,-.005)]
        a.loft('Silver',[[V((x,y,.0035-.017*y+z*(.55 if x>0 else 1))) for x,y in shape]
                         for z in (-.002,.002)])
    # 折好的餐巾在盘心，斜包边和留在内层的阴影。
    with a.at(T(0,.001,.008) @ rz(twist)):
        for z,w,d in ((.005,.136,.162),(.014,.123,.151)):
            a.box('Pearl',(0,0,z),(w,d,.011),.003,.008)
        sash=.027 if folded else -.028
        a.box('Wine',(0,sash,.021),(.124,.023,.005),.0015)
        a.pipe('Pearl',[(-.057,-.068,.018),(-.056,.032,.021),(-.052,.069,.017)],
               [.006,.005,.004],6)
        a.bead('Gilt',(0,sash,.024),(.012,.012,.0035),9,4)
    return a

def supper(room):
    seats,plates={},{}
    # 顺着桌沿摆盘，两岸在同一座次略有前后差。独席及汤盅位置保持不变。
    settings=(
        (.032,.483,.032),  (-.053,.463,.106),
        (-.064,.456,.082), (.011,.485,-.051),
        (.026,.477,-.094), (.067,.462,.020),
        None,               (-.041,.489,.066),
        (-.052,.457,-.062),(.034,.471,.094),
        (.054,.481,.096),  (-.004,.461,-.028),
        (-.038,.469,-.049),(.061,.480,.041))
    for i,x in enumerate(SEATS):
        for sy in S:
            used=sy==-1 and i==3
            index=i*2+(sy+1)//2
            rot=pi if sy>0 else 0
            pos=TABLE@T(x+(.063 if used else .018*sin(index*3.124)),
                    sy*(1.399 if used else 1.123+.024*cos(1.447*index)),0)
            if used:
                room.put('C_DrawbackChair',chair(True),pos@rz(-.194))
                continue
            cap=index in (1,4,7,10,12)
            folded=index in (0,3,7,9,12,13)
            seats[cap]=room.put('C_Chair%02d'%index,seats.get(cap) or chair(False,cap),
                                pos@rz(rot+.031*sin(index*2.16)))
            key=(folded,index in (1,2,5,8,9,12))
            dx,depth,yaw=settings[index]
            plates[key]=room.put('C_Place%02d'%index,plates.get(key) or setting(*key),
                        TABLE@T(x+dx,sy*depth,.799)@rz(rot+yaw))
    # 盘底的薄汤、香叶和切开的根菜，只在用过的一侧出现。
    a=Mesh()
    with a.at(T(.025,-.461,.799)):
        a.pot('Silver',(0,0,0),[(.119,0),(.149,.003),(.177,.015),(.185,.026),
                (.179,.032),(.156,.025),(.136,.014),(.10,.012)],38,{3:'Gilt'})
        a.pot('Pearl',(0,0,.012),[(.065,0),(.083,.005),(.089,.018),(.123,.044),
             (.135,.070),(.14,.077),(.134,.081),(.127,.078),(.116,.05),(.088,.027),
             (.068,.014),(.048,.012)],36,{1:'Gilt',4:'Indigo',5:'Gilt',7:'Indigo'})
        soup(a,(0,0,.064),.116)
        # 饮过的汤沿留几滴凝结的油和一圈雾痕。
        for i in range(14):
            t=i*2.394
            a.bead('Honey',(.117*cos(t),.117*sin(t),.064+.0015*sin(1.57*i)),
                   (.0028,.0028,.0021),7,3)
        for q in (.55,3.51):
            a.pipe('Silver',arc((0,0,.014),.131,X,Y,q,q+1.84,16),.00165,5)
        # 搁在外沿，勺头浸入汤内，勺尾指向用餐者右手。
        with a.at(T(.082,-.085,.075) @ rz(.88) @ rx(-.216)):
            spoon(a,(0,0,0),.245)
        a.pot('Silver',(-.248,.112,0),[(.048,0),(.054,.006),(.048,.012),(.022,.02),
             (.009,.066),(.022,.082),(.013,.099),(.020,.113),(.052,.136),(.061,.20),
             (.06,.223),(.056,.224),(.054,.202),(.047,.143),(.018,.12)],24,
             {1:'Gilt',4:'Gilt',5:'Gilt',9:'Gilt',10:'Gilt'})
        a.pot('Scarlet',(-.248,.112,.153),[(.0485,0),(.053,.028),(.052,.030)],24)
    room.put('C_OnlyUsedPlace',a,TABLE)
    a=Mesh()
    # 匆忙放下的巾角压在桌边，顺重力落在椅边。帕上残留几点汤汁。
    rows=[]
    def rag(u,v):
        slip=.075*sin(5*u+.25)+.036*cos(u*10)
        y=-.25-.65*v+.032*u-.071*sin(2.9*u)+slip*v
        x=.37+.334*u+.041*v+.013*sin(6*v+u*4)
        drop=max(0,-y-.706)
        ripple=.016*sin(15*u-5*v)+.011*cos(21*u+4*v)
        h=(.042+.030*sin(7*u+3*v)+.014*sin(14*u+8*v))*ga((v-.48-.22*u)/.20)
        return V((x,max(y,-.706)-.13*(1-exp(-drop/.050))+.48*ripple*min(1,drop*9),
                  .817+ripple*.55+h*(1-min(1,drop*16))-.85*drop))
    rows=[[rag(u,v) for u in seq(17)] for v in seq(19)]
    a.cloth('Pearl',rows,V((0,-.004,.006)),
            lambda i,j:'Indigo' if i in (1,15) or j in (1,17) else 'Pearl')
    a.pipe('Linen',rows[-1],.003,5)
    for i,j in ((5,9),(6,10),(7,10)):
        a.bead('Honey',rows[j][i],(.007,.005,.002),7,3)
    room.put('C_ThrownNapkin',a,TABLE)

def soup(a,c,r):
    # 同一批切成斜片的白根、红粒与一对对生尖叶。
    with a.at(T(*c) @ scale(r/.116,r/.116,r/.116)):
        a.pot('Honey',(0,0,0),[(.101,-.012),(.116,-.001),(.116,.001),(.10,0)],30)
        for x,y,w in ((-.048,.044,.022),(-.074,-.011,.019),(.026,.071,.016)):
            with a.at(T(x,y,.0005)@rz(17*x)):
                a.box('Parchment',(0,0,0),(w,.014,.007),.0025,.006)
        for x,y in ((-.017,.006),(-.035,.021),(.056,.046),(-.009,-.027)):
            a.bead('Scarlet',(x,y,0),(.006,.006,.003),7,4)
        for ang in (.46,2.6):
            with a.at(T(.003,.012,.001)@rz(ang)):
                a.loft('Verdant',[[V((t*.049,r*cos(q),.36*r*sin(q)+.001*t)) for q in angles(6)]
                    for t,r in ((0,.0015),(.48,.009),(.88,.005),(1,.0009))])

def candle_tree():
    a=Mesh()
    # 原房间蜡根位于 9.523 / 9.554。杆、臂、杯均在同一模具上。
    a.pot('Bronze',(0,0,0),[(.101,0),(.112,.008),(.11,.019),(.089,.029),(.071,.034),
        (.048,.047),(.032,.072),(.027,.127),(.034,.147),(.039,.176),(.022,.206),
        (.016,.225),(.013,.388),(.030,.4),(.038,.429),(.024,.459),
        (.019,.485),(.017,.588),(.029,.616),(.016,.643),(.012,.719)],
        16,{1:'Gilt',5:'Gilt',8:'Brass',12:'Gilt',14:'Brass',17:'Gilt'})
    for i in range(5):
        with a.at(rz(.4+tau*i/5)):
            a.pipe('Bronze',bez((.017,0,.424),(.112,0,.453),(.182,0,.48),
                  (.186,0,.688),10),[.017-.011*t+.005*t*t for t in seq(10)],8)
            a.pipe('Gilt',bez((.182,0,.628),(.15,0,.523),(.088,0,.619),
                  (.139,0,.624),8),[.008-.004*t for t in seq(8)],6)
            a.bead('Brass',(.14,0,.624),.009,8,4)
            a.pipe('Gilt',bez((.062,0,.031),(.103,0,.027),(.11,0,.012),
                   (.133,0,.009),4),[.012,.013,.012,.008,.007],6)
    for i in range(6):
        q=.4+tau*i/5
        c=(.186*cos(q),.186*sin(q),.713) if i<5 else (0,0,.744)
        a.pot('Brass',c,[(.009,-.045),(.019,-.029),(.043,-.016),(.048,-.008),
              (.047,-.003),(.042,-.006),(.023,-.010),(.021,.006),(.018,.007),
              (.016,0)],14,{0:'Bronze',2:'Gilt',4:'Gilt',7:'Gilt'})
    return a


def tureen(room):
    a=Mesh()
    # 原汤盅锚点 (-.06,-54.0)。托耳为双曲卷草，银盖向一边滑开。
    p=TABLE @ T(.1,.06,.809)
    a.pot('Silver',(0,0,0),[(TRAY-.008,0),(TRAY,.002),(.19,.011),(.208,.016),
        (.212,.023),(.206,.026),(.197,.021),(.176,.011),(.155,.009)],44,{3:'Gilt',6:'Gilt'})
    a.ring('Bronze',(0,0,.010),.137,.0028,36,5)
    a.pot('Pearl',(0,0,.008),[(.093,0),(.100,.007),(.10,.017),(.082,.027),
         (.080,.053),(.111,.078),(.168,.126),(.185,.171),(.183,.213),(.163,.264),
         (.174,.278),(.176,.289),(.164,.294),(.153,.279),(.151,.259),(.166,.214),
         (.173,.176),(.159,.137),(.123,.11),(.072,.097)],40,
         {0:'Gilt',2:'Gilt',4:'Indigo',8:'Indigo',9:'Gilt',11:'Gilt',12:'Gilt'},
         lambda q,j:1+.018*cos(16*q) if 4<=j<=7 else 1)
    for sx in S:
        with a.at(rz(pi if sx<0 else 0)):
            a.pipe('Brass',bez((.155,0,.143),(.233,0,.139),(.288,0,.32),
                        (.16,0,.267),12),[.014+.004*cos(2*pi*t) for t in seq(12)],9)
            a.pipe('Gilt',bez((.196,0,.243),(.243,0,.324),(.30,0,.264),
                        (.266,0,.249),10),[.012-.006*t for t in seq(10)],7)
            a.bead('Gilt',(.266,0,.25),.01,8,5)
    for i in range(12):
        with a.at(rz(tau*i/12)):
            a.pipe('Gilt',[(.181-.015*t*t,.023*sin(tau*t),.224+.04*t)
                       for t in seq(10)],.003,5)
    with a.at(T(.005,.043,.286) @ rx(.097)):
        a.pot('Pearl',(0,0,0),[(.148,0),(.169,.004),(.172,.016),(.163,.021),
            (.142,.031),(.106,.064),(.067,.087),(.042,.090),(.024,.099),(.043,.117),
            (.036,.137),(.012,.161)],36,{1:'Gilt',2:'Gilt',3:'Indigo',6:'Indigo',
            7:'Gilt',8:'Bronze',9:'Gilt',10:'Gilt'})
    a.pipe('Silver',bez((.051,-.119,.22),(.060,-.146,.31),(.138,-.183,.34),
               (.21,-.20,.37),8),[.009,.008,.007,.006,.006,.007,.008,.010,.008],9)
    a.bead('Gilt',(.207,-.199,.368),(.021,.012,.013))
    room.put('C_CobaltSoupTureen',a,p)
    a=Mesh()
    soup(a,(0,0,.248),.157)
    room.put('C_TureenBroth',a,p)

def satin_sack(a,m,c,r,h,seed):
    with a.at(T(*c)):
        rings=[]
        for u,w in [(0,.69),(.055,.89),(.15,.978),(.32,1),(.61,.84),(.755,.43),
                   (.806,.26),(.88,.28),(.956,.46),(1,.48),(.99,.412),(.87,.21),(.81,.15)]:
            line=[]
            for q in angles(22):
                amp=.023+.105*u**2
                rad=w*r*(1+amp*(sin(7*q+.56*u+seed)+.62*sin(q*5-.97*u)))
                z=h*(u+.028*sin(q*3-.45)*u**4)
                line.append(V((rad*cos(q)+.21*r*u*u,rad*.865*sin(q),z)))
            rings.append(line)
        a.loft(m,rings)
        for dz in (.812,.862):
            a.ring('Cord',(.148*r,0,dz*h),.273*r,.043*r,17,5)
        a.pipe('Cord',bez((.38*r,0,h*.85),(.68*r,-r*.09,h*.89),
                  (.70*r,0,h*.65),(.83*r,-.1*r,h*.595),6),.033*r,5)

def evidence(room):
    a=Mesh()
    with a.at(T(.1,.06,.810)@rz(-.19)):
        # 药方被托盘压住，封蜡破开，只露出末几行。
        a.box('Parchment',(0,-.144,.001),(.174,.214,.0026),.0006)
        for j in range(5):
            for k in range(3):
                x=-.063+.043*k
                a.pipe('Ink',[(x+.032*t,-.225+.007*j+.0013*sin(21*t+j+k),.00255)
                       for t in seq(7)],.00065,4)
        a.bead('Wine',(.069,-.237,.003),(.015,.012,.003),9,4)
    with a.at(T(2.60,.14,.81)@rz(-.043)):
        a.box('Walnut',(0,0,.030),(.324,.149,.061),.006,.012,2)
        a.box('Gilt',(0,0,.059),(.320,.147,.011),.004)
        a.box('Wine',(0,0,.065),(.301,.125,.007),.003)
        for y in (-.030,-.005,.023):
            a.pipe('Silver',[(-.124,y,.071),(-.096,y,.071),(.073,y,.071),(.112,y,.071)],
                  [.0008,.0026,.0026,.004],7)
            a.bead('Silver',(.119,y,.072),(.01,.006,.005),8,4)
        with a.at(T(0,.069,.068)@rx(-.60)@T(0,-.073,0)):
            a.box('Walnut',(0,0,0),(.329,.147,.017),.004)
            a.pipe('Gilt',[p+.008*Z for p in rounded(.30,.121,.018,3)],.003,6,True,Z)
        for sx in S:
            a.box('Gilt',(.135*sx,-.075,.034),(.021,.01,.046),.002)
    with a.at(T(-2.50,-.12,.810)):
        satin_sack(a,'Linen',(0,0,0),.099,.175,.45)
        for i in range(8):
            a.bead('Ink',(.113+.014*i,.026*sin(17*i),.004),.0052,7,3)
    room.put('C_AssayCaseAndRecipe',a,TABLE)

def apple(a,c,r,m,seed):
    with a.at(T(*c)):
        a.pot(m,(0,0,0),[(.48*r,0),(.77*r,.21*r),(.973*r,.74*r),(r,1.12*r),
            (.84*r,1.51*r),(.49*r,1.73*r),(.28*r,1.70*r),(.11*r,1.54*r)],13,
            flute=lambda q,j:1+.043*cos(5*q+seed))
        a.pipe('Walnut',[(0,0,1.5*r),(0,0,1.83*r),(.13*r,.05*r,2*r)],.052*r,5)
        with a.at(rz(seed)):
            a.loft('Verdant',[[r*V((t*.86,.26*k*cos(q),1.78+t*.17+.12*k*sin(q)))
                for q in angles(5)] for t,k in ((0,.15),(.4,1),(.85,.54),(1,.07))])

def loaf(a,c,r):
    # 弧形割包口，面团在烤裂处露出浅色。
    with a.at(T(*c)@scale(r,.63*r,.90*r)):
        def height(x,y):
            return .385+.68*sqrt(max(.001,1-x*x-y*y))
        a.pot('Honey',(0,0,0),[(.74,0),(.94,.10),(1,.385),(.967,.56),(.866,.725),
               (.708,.866),(.5,.974),(.258,1.042),(.085,1.064)],22)
        for x in (-.45,0,.45):
            pts=[]
            for t in seq(9):
                u=x+.183*(t-.5)
                v=(t-.5)*1.26
                pts.append((u,v,height(u,v)-.008))
            a.pipe('Parchment',pts,[.018+.030*sin(t*pi) for t in seq(9)],6)

def fruit(room):
    a=Mesh()
    for i,x in enumerate((-2.00,.761,3.22)):
        with a.at(T(x,.077,.810)@rz(.27*sin(i))):
            a.pot('Bronze',(0,0,0),[(.087,0),(.101,.003),(.127,.032),(.129,.052),
                (.124,.054),(.111,.032),(.083,.012)],18,{3:'Gilt'})
            for j in range(3):
                t=j*tau/3+i*1.2
                apple(a,(.057*cos(t),.057*sin(t),.011),.043+.003*cos(i+3*j),
                      'Scarlet' if i!=j else 'Honey',t+.83)
    for x in (.334,.50,.675):
        a.bead('Honey',(x,-.625,.801),(.008,.006,.003),6,3)
    room.put('C_SpiceryAndFruit',a,TABLE)

def dining(room):
    refectory(room)
    supper(room)
    tureen(room)
    evidence(room)
    fruit(room)
    hearths(room)
    sideboard(room)
    template=None
    for j,x in enumerate((-3.9,-1.3,1.3,3.9)):
        template=room.put('C_VotiveTree%d'%j,template or candle_tree(),TABLE@T(x,0,.81))


# 南墙灶龛，+Y 朝房心。随面移动的是锅、挂链、炭迹与柴架。
def keystone(a,m,t0,t1,y0,y1,ri,ro,zi,zo,z0,bevel):
    def section(y,s):
        return [V((r*cos(q),y,z0+h*sin(q))) for r,h,seq_ in (
               (ri+s,zi+s,(t0+s*.8,t1-s*.8)),(ro-s,zo-s,(t1-s*.8,t0+s*.8))) for q in seq_]
    a.loft(m,[section(y0,bevel),section(y0+bevel,0),section(y1-bevel,0),section(y1,bevel)])

def stove_shell():
    a=Mesh()
    # 磨圆的石砌炉床，平地至炉床顶高 .18，中间留足冷膛净宽。
    a.box('Basalt',(0,.56,.067),(3.79,1.115,.134),.018)
    for i in range(5):
        a.box('Ashlar',((i-2)*.741,.58,.149),(.736,1.154,.060),.008)
    for sx in S:
        x=1.575*sx
        for z,w,h,d,m in ((.109,.713,.218,1.182,'Basalt'),(.24,.658,.075,1.128,'Ashlar'),
              (.29,.614,.050,1.097,'Ivory'),(1.304,.649,.108,1.128,'Basalt'),
              (1.392,.690,.092,1.163,'Ashlar')):
            a.box(m,(x,d*.5,z),(w,d,h),.012)
        for i in range(4):
            a.box('Ashlar' if i!=1 else 'Plaster',(x,.51,.435+.234*i),
                  (.588,1.02,.232),.008)
        # 内口耐火砖与压住拱脚的壁柱。
        for j in range(8):
            a.box('Basalt',(sx*1.265,.491,.249+j*.14),(.09,.929,.136),.006)
        for dx in (-.163,.163):
            a.pot('Ashlar',(x+dx,1.021,0),[(.072,.293),(.076,.342),(.061,.384),
                   (.050,.405),(.048,1.171),(.061,1.204),(.076,1.234),(.074,1.279)],12,
                   {1:'Basalt',5:'Ivory'})
        a.box('Ashlar',(sx*1.73,.49,1.81),(.327,.978,.824),.012)
        a.box('Iron',(sx*1.644,1.019,1.69),(.170,.066,.496),.018)
        a.pipe('Iron',bez((sx*1.64,1.01,1.57),(sx*1.64,1.15,1.59),
               (sx*1.64,1.041,2.055),(sx*1.64,1.177,2.119),9),.036,8)
        for z in (1.52,1.844):
            a.bead('Bronze',(sx*1.644,1.052,z),(.024,.014,.024),9,4)
    # 砖环一直砌到烟喉。拱关键石前凸，灰缝留深度。
    for k in range(17):
        center=(k+.5)*pi/17
        t0,t1=center-pi/34+.0023,center+pi/34-.0023
        key=k==8
        keystone(a,'Ivory' if key else ('Plaster' if k%4==1 else 'Ashlar'),t0,t1,
             .033,1.095+(.059 if key else .007*cos(3*k)),1.222,1.561,
             .593-(.048 if key else 0),.849,1.36,.009)
    for i in range(21):
        keystone(a,'Basalt',(i+.013)*pi/21,(i+.987)*pi/21,.07,1.077,
                  1.160,1.237,.537,.609,1.36,.005)
    # 拱券上方用两片实砌拱肩接入炉楣，顶视和贴墙看不到透缝。
    for sx in S:
        wing=[]
        for i in range(11):
            x=.58+.097*i
            z=1.36+.808*sqrt(max(.002,1-(x/1.56)**2))
            wing.append([V((sx*x,y,h)) for y,h in ((.064,z),(.967,z),(.967,2.138),(.064,2.138))])
        a.loft('Ashlar',wing)
    for w,d,h,z,m in ((3.688,1.112,.060,2.12,'Basalt'),(3.901,1.169,.116,2.206,'Ashlar'),
                     (3.943,1.192,.057,2.286,'Ivory'),(3.787,1.09,.067,2.34,'Basalt')):
        a.box(m,(0,d*.5,z),(w,d,h),.012)
    # 罩面从炉肩收至梁下，斜面的叠石与竖向包铁都服从同一坡度。
    a.loft('Plaster',[[p+V((0,d*.5,z)) for p in rounded(w,d,.042,2)]
           for z,w,d in ((2.34,3.66,1.02),(2.41,3.66,1.02),(3.722,2.44,.61),
                         (3.764,2.44,.61),(3.777,2.35,.58),(3.95,2.35,.58))])
    for sx in S:
        for off in (0,.192):
            a.bar('Basalt' if not off else 'Iron',(sx*(1.765-off),1.01,2.356),
                  (sx*(1.152-off),.60,3.743),.073 if not off else .039,.055,.007)
    for z,w,d in ((2.456,3.651,1.020),(3.68,2.534,.657),(3.778,2.572,.681)):
        a.box('Ashlar',(0,d*.5,z),(w,d,.071),.011)
    return a

def cold_ash(a):
    # 熄火后往两侧拨开的灰，几块半炭化的劈柴压住灰堆。冷膛前半留空。
    for g,(x,y,w,d) in enumerate(((-.474,.331,.442,.199),(.471,.412,.368,.209),
                                   (-.013,.254,.274,.135))):
        rings=[]
        for rad,h in ((1.,-.003),(.932,.008),(.607,.026),(.327,.039),(.092,.045)):
            line=[]
            for t in angles(23):
                r=rad*(1+.181*sin(5*t+.2*g)+.11*cos(9*t+g))
                line.append(V((x+w*r*cos(t),y+d*r*sin(t),.179+h+.003*sin(6*t+g))))
            rings.append(line)
        a.loft('Ashlar',rings,trim={0:'Basalt',2:'Basalt'})
        for k in range(8):
            q=k*2.37+g
            a.bead('Basalt' if k%3 else 'Iron',(x+w*.71*cos(q),y+d*.73*sin(q),.197),
                   (.034+.023*cos(k)**2,.029,.017+.009*sin(q)**2),7,4)
        if g<2:
            with a.at(T(x,y,.231)@rz(.20-.59*g)@ry(pi/2-.081)):
                a.pot('Iron',(0,0,0),[(.023,-.224),(.048,-.199),(.056,-.087),
                     (.043,.098),(.037,.208),(.018,.245)],9,{0:'Basalt',4:'Ashlar'},
                     lambda t,k:1+.14*sin(k*1.29+4*t))
                for j in range(5):
                    with a.at(rz(tau*j/5)):
                        a.pipe('Basalt',[(.035,0,-.16),(.052,.008,-.062),(.039,0,.151)],
                               [.009,.015,.006],6)


def fireback(room):
    # 焦红和蓝灰的砖缝在原灶火下方对调，不增加发光件。
    a=Mesh()
    for sx in S:
        with a.at(T(sx*4.15,-57,3.2)):
            # 冷端用同批青灰耐火砖，灰浆在砖面后退五毫米；靠近烟喉的缝被熏暗。
            if sx<0:
                a.box('Ashlar',(0,.068,1.028),(2.517,.087,1.854),.008)
                a.box('Basalt',(0,.096,1.811),(1.422,.034,.309),.005)
                cold_ash(a)
            else:
                a.box('Basalt',(0,.042,1.03),(2.84,.073,2.06),.005)
            # 冷灶烟喉改用矮砖找平，挂杆的投影落在一整行砖面上。
            levels=[.1785+.163*k-(.064*max(0.,1-abs(k-9)/3) if sx<0 else 0.)
                    for k in range(12)]
            for j,(low,high) in enumerate(zip(levels,levels[1:])):
                center=(low+high)*.5
                joint=.005 if sx<0 and j>=6 else .008
                n=6+j%2
                for i in range(n):
                    w=2.52/n
                    heat=abs(i-(n-1)*.5)+.35*j+.42*sin(i*3.3+j)
                    m=('Earth' if heat<2.65 else 'Iron' if heat<4.21 else 'Basalt') if sx>0 else 'Basalt'
                    cx=(i-(n-1)*.5)*w
                    cy=.092+(.0017*sin(13*i+2.62*j) if sx<0 else 0.)
                    a.box(m,(cx,cy,center),(w-joint-.001,.050,high-low-joint),.005)
                    if sx<0 and j>2:
                        # 擦过的烟垢沿砖面渐断，在高处合拢。保持原有砖缝的深度。
                        span=.148+.068*j+.083*sin(j*1.67)
                        left=max(cx-.465*w,-span+.093*sin(j))
                        right=min(cx+.465*w,span+.081*cos(2*j))
                        if right-left>.061:
                            rows=[]
                            for v in seq(4):
                                z0=center+(high-low-joint)*(.76*v-.39)
                                dx=.014*sin(j*3.31+v*3.66)
                                lo=max(cx-.481*w,left+dx)
                                hi=min(cx+.481*w,right-.67*dx)
                                row=[]
                                for t in seq(6):
                                    x=lo+(hi-lo)*t
                                    # 烟边断续缩进同一块砖内，避免出现矩形污斑。
                                    dist=abs(x+.055*sin(4*j+v*3.1))/span
                                    stain=.0047-.0062*dist**2+.0024*sin(21*x+7*v+j)
                                    stain-=.0033*(.5+.5*cos(tau*v))*(.7+.3*cos(x*9))
                                    row.append(V((x,cy+.025+max(-.003,stain),z0+.004*sin(10*t+j))))
                                rows.append(row)
                            a.cloth('Iron',rows,.009*Y)
            for side in S:
                a.pipe('Iron',[(side*1.222,.55,1.63),(side*1.318,.55,1.63)],.085,12)
            if sx>0:
                a.pipe('Iron',[(-1.27,.55,1.63),(1.27,.55,1.63)],.032,12)
            for k in range(4):
                x=(-1)**k*(.47+.17*k)
                a.pipe('Iron',[(x,1.148,2.193),(x,1.227,2.136),(x,1.24,2.062),
                       (x,1.287,2.039),(x,1.324,2.076),(x,1.328,2.115)],.012,7)
    room.put('C_RangesBrickAndSpit',a)

def fuel(a,scale_factor=1):
    # 炉篦的横档坐在两根铁犬上，劈柴端露出浅色横截面。
    with a.at(scale(scale_factor,1,1)):
        for sx in S:
            for y in (.274,.849):
                a.pot('Iron',(.658*sx,y,0),[(.047,0),(.050,.023),(.030,.07),(.035,.13)],9)
            a.box('Iron',(.658*sx,.56,.126),(.068,.738,.062),.007)
            a.pot('Iron',(.658*sx,.893,.082),[(.044,0),(.038,.119),(.021,.286),
                       (.034,.324),(.028,.354),(.008,.383)],10,{3:'Bronze'})
        for k in range(5):
            y=.262+.144*k
            a.box('Iron',(0,y,.171),(1.66,.034,.047),.006)
        # 底层劈柴伏在篦条上，上层顺着下层之间的槽滚落。
        for j,(y,z,length,angle) in enumerate(((.288,.242,.733,-.051),(.506,.236,.764,.056),
                    (.712,.235,.751,.019),(.408,.339,.622,.12),(.623,.347,.688,-.084))):
            with a.at(T(.045*sin(j*3),y,z)@rz(angle)@ry(pi/2+.037*cos(j*5))@rz(j*1.73)):
                a.pot('Ebony',(0,0,0),[(.046,-length),(.066,-.972*length),(.074,-.34),
                     (.068,.08),(.079,.47),(.068,.961*length),(.053,length)],10,
                     {0:'Bark',5:'Bark'},lambda q,i:1+.108*sin(4*q+2*i+j))
                for step in range(4):
                    with a.at(rz(step*pi/2+.612*j)):
                        a.pipe('Bark',[(.058,0,-length*.82),(.073,0,-.21),
                               (.063,-.013,.06),(.074,.012,.36),(.061,.009,.61*length)],
                               [.006,.009,.013,.009,.004],5)
        for i in range(15):
            a.bead('Bark' if i%3 else 'Earth',(.796*cos(i*2.4),.559+.26*sin(i*1.9),.017),
                    (.04+.026*sin(i)**2,.04,.023),7,3)

def hanging_pot(a,soup_bowl,x,z,r,h,full):
    # 铁提梁直接入耳，梁顶钩住杆上的 S 钩。两侧耳座由铜铆钉固定。
    with a.at(T(x,.55,z)):
        prof=[(.36,0),(.54,.032),(.73,.103),(.91,.23),(.993,.463),(1,.58),
              (.945,.797),(.875,.932),(.925,.95),(.961,.981),(.956,1),(.913,1.015),
              (.878,.99),(.858,.941),(.91,.794),(.96,.58),(.948,.46),(.868,.24),
              (.68,.141),(.47,.077),(.31,.065)]
        a.pot('Iron',(0,0,0),[(u*r,v*h) for u,v in prof],32,
              {0:'Ebony',1:'Ebony',2:'Ebony',5:'Bronze',6:'Copper',8:'Brass',
               9:'Copper',10:'Brass',11:'Bronze'})
        a.ring('Bronze',(0,0,.597*h),r,.008,32,5)
        if full:
            soup(soup_bowl,(x,-56.45,z+3.2+.846*h),.90*r)
        for sx in S:
            a.bead('Bronze',(sx*r,0,.755*h),(.043,.062,.058),12,6)
            a.ring('Iron',(sx*1.078*r,0,.812*h),.042,.015,16,6,Y,Z)
            a.bead('Brass',(sx*r,.055,.755*h),.012,9,4)
        rise=.806*h+.82*r
        a.pipe('Iron',[V((1.079*r*cos(t),0,.803*h+.82*r*sin(t))) for t in
              (-.085+(pi+.17)*q for q in seq(28))],.016,10)
        # 十边形截面内侧与弧段留量合计 1.35 mm，调低钩心让承压面落在杆顶。
        cap=1.63-z-.00135
        # 火上用铁提梁与铜裹 S 钩，弯钩内径贴合横杆。直段两股金属丝捻合，
        # 首尾收在双道束结中，摩擦亮面只留给横杆限位环、提梁顶和结头。
        foot=rise+.0165
        bend=.049
        path=arc((0,0,foot),bend,Y,Z,pi*1.07,pi*2,11)
        path+=arc((0,0,cap),bend,Y,Z,0,pi*1.04,12)
        a.pipe('Bronze',path,.0165,10,normal=X)
        for sx in S:
            a.ring('Brass',(sx*.025,0,1.63-z),.033,.005,16,6,Y,Z)
            phi=pi/2+sx*.106
            a.ring('Bronze',(1.079*r*cos(phi),0,.803*h+.82*r*sin(phi)),
                   .016,.004,12,5,Y,Z)
        for strand in (0,1):
            helix=[]
            for t in seq(36):
                angle=tau*2.5*t+pi*strand+x
                helix.append(V((.0159*cos(angle),bend+.0159*sin(angle),
                                 foot+.024+(cap-foot-.048)*t)))
            a.pipe('Copper' if strand else 'Brass',helix,.0038,5)
        for anchor,sign in ((foot,1),(cap,-1)):
            for dz in (.015,.025):
                a.ring('Brass' if dz<.02 else 'Bronze',
                       (0,bend,anchor+sign*dz),.018,.0055,14,6)
            # 余丝折入绳扣，外侧磨亮。
            a.pipe('Brass',[V((.013,bend+.009,anchor+sign*.009)),
                            V((.012,bend+.018,anchor+sign*.018)),
                            V((.003,bend+.021,anchor+sign*.026)),
                            V((-.004,bend+.014,anchor+sign*.038))],.004,6)

def stoves(room):
    shell=stove_shell()
    stone=None
    for sx in S:
        stone=room.put('S_Voussoirs'+('East' if sx>0 else 'West'),stone or shell,T(sx*4.15,-57,3.2))
    fireback(room)
    a,b=Mesh(),Mesh()
    # 灶下冷膛两吊锅分居两端，灶床中间和入口不设碰撞体。
    with a.at(T(4.15,-57,3.2)):
        with a.at(T(0,0,.177)):
            fuel(a)
        hanging_pot(a,b,.391,.743,.322,.437,True)
        hanging_pot(a,b,-.521,.82,.239,.379,False)
    with a.at(T(-4.15,-57,3.2)):
        # 冷灶横杆与吊锅同批，避开新增材质槽。钩口来回磨亮上前侧，底部留黑。
        ends=[a.add([V((x,.55+.032*cos(t),1.63+.032*sin(t))) for t in angles(16)])
              for x in (-1.27,1.27)]
        a.face('Iron',ends[0][::-1])
        a.face('Iron',ends[1])
        left,right=ends
        for k in range(16):
            a.face('Bronze' if k in (0,1,2,3) else 'Iron',
                   (left[k-1],left[k],right[k],right[k-1]))
        hanging_pot(a,b,-.917,.856,.201,.313,False)
        hanging_pot(a,b,.882,.805,.227,.378,False)
    room.put('C_SuspendedIronAndEmbers',a)
    room.put('C_StockPotGarnish',b,T(4.15,0,0))


def kitchen(room):
    stoves(room)
    pot_rail(room)
    prep(room)
    stowed(room)
    pantry(room)
    stores(room)
    herbs(room)
    ashes(room)


PREP=T(0,-51.4,3.2)

def suspension(a,x,y):
    # 纵向承梁下的锻铁吊环，链节交错，末环包住下框。
    for z in (2.585,3.317):
        a.box('Iron',(x,y,z),(.119,.123,.061),.009)
        a.ring('Bronze',(x,y,z+(.050 if z<3 else -.050)),.041,.011,16,6,X if z<3 else Y,Z)
    for j in range(6):
        basis=Y if j%2==0 else X
        z=2.714+.0948*j
        a.pipe('Iron',[V((x,y,z))+.030*cos(t)*basis+.0567*sin(t)*Z
               for t in angles(12)],.010,6,True,Z.cross(basis))

def s_hook(a,x,y,z):
    # z 为钩住的柄眼中心。 S 钩的上口抱住管架，下口托住环眼。
    path=arc((x,y,z+.006),.035,Y,Z,pi*.94,2*pi,8)
    path+=arc((x,y,2.55),.035,Y,Z,0,1.13*pi,8)
    a.pipe('Iron',path,.009,7)

def pan(a,r,d,h,k):
    # 以柄眼为旋转中心。手柄向锅底展开成铆接的燕尾，正反可见不同金属。
    a.ring('Brass',(0,0,0),.025,.0075,13,6,X,Z)
    a.pipe('Iron',[(0,0,z) for z in (-.022,-.041,-h*.45,-h+.041,-h+.014)],
           [.010,.016,.012,.018,.022],9)
    for sx in S:
        a.pipe('Bronze',[(0,0,-h+.04),(.025*sx,-.003,-h+.006),(.041*sx,-.013,-h-.042)],
                 [.012,.014,.010],7)
        a.bead('Brass',(.041*sx,-.017,-h-.042),.015,8,4)
    with a.at(T(0,-.014,-h-r+.015) @ rx(-pi/2)):
        lining='Silver' if k in (0,4) else 'Bronze'
        a.pot('Copper',(0,0,0),[(.54*r,-.004),(.69*r,-.004),(.79*r,.001),
            (.863*r,.010),(.90*r,.31*d),(.967*r,.83*d),(r,d-.008),(r+.002,d),
            (.99*r,d+.004),(r-.009,d),(.951*r,.84*d),(.869*r,.36*d),(.81*r,.018),
            (.72*r,.009),(.58*r,.008)],28,
            {0:'Iron',1:'Bronze',2:'Bronze',6:'Brass',7:'Brass',8:'Brass',
             9:lining,10:lining,11:lining,12:lining,13:lining})
        a.ring('Bronze',(0,0,.47*d),r*.922,.004,26,5)
        a.ring('Copper',(0,0,-.003),r*.44,.0035,22,5)
        if k in (0,3):
            a.pipe('Bronze',bez((-.057,-r*.88,.037),(-.123,-r*1.39,.047),
                (.123,-r*1.39,.047),(.057,-r*.88,.037),10),.008,7)
        if k==4:
            for i in range(12):
                q=tau*i/12
                a.bead('Iron',(.093*cos(q),.093*sin(q),.008),(.007,.007,.003),6,3)

def ladle(a,h,r,fork):
    a.ring('Bronze',(0,0,0),.023,.007,14,6,X,Z)
    a.pipe('Iron',[(0,0,-.017),(0,0,-.058),(0,0,-h*.47),(0,.006,-h)],
           [.012,.018,.012,.009],9)
    for z in (-.064,-.125):
        a.ring('Brass',(0,0,z),.014,.003,10,5)
    if fork:
        for sx in S:
            a.pipe('Silver',bez((0,.006,-h+.014),(.081*sx,0,-h-.027),
                    (.031*sx,.012,-h-.1),(.042*sx,.028,-h-.19),8),
                   [.011-.009*t for t in seq(8)],6)
    else:
        with a.at(T(0,-.010,-h-r+.014) @ rx(-1.09)):
            a.pot('Copper',(0,0,0),[(.32*r,0),(.71*r,.19*r),(.93*r,.50*r),
                (r,.83*r),(.94*r,.844*r),(.88*r,.56*r),(.66*r,.245*r),(.30*r,.06*r)],
                23,{3:'Brass',4:'Silver',5:'Silver',6:'Silver'})

def pot_rail(room):
    a=Mesh()
    for sx in S:
        x=1.535*sx
        # 托梁跨过原梁的 -50.5 / -51.5 / -52.5 三个锚点。
        a.box('Oak',(x,-.10,3.464),(.144,2.281,.19),.012)
        for dy in (-1.10,-.10,.90):
            a.box('Iron',(x,dy,3.429),(.172,.13,.14),.008)
            a.bead('Brass',(x,dy,3.356),(.024,.024,.015),9,4)
        for sy in S:
            y=sy*.445
            a.box('Iron',(x,y,3.354),(.164,.187,.059),.009)
            suspension(a,x,y)
            # 三角锻角防侧向摆动。每角磨出一条铜光。
            with a.at(T(sx*1.70,y,2.55)):
                a.pipe('Iron',bez((-.315*sx,0,0),(-.147*sx,-.054*sy,0),
                    (-.048*sx,-.12*sy,0),(0,-.318*sy,0),8),.019,8)
                a.bead('Bronze',(0,0,0),(.052,.048,.049),11,6)
        a.pipe('Iron',[(-1.725,sx*.445,2.55),(1.725,sx*.445,2.55)],.028,12)
        a.pipe('Bronze',[(-1.716,sx*.445,2.571),(1.716,sx*.445,2.571)],.010,8)
    for x in (-1.70,0,1.70):
        a.pipe('Iron',[(x,-.445,2.55),(x,.445,2.55)],.026,10)
    room.put('C_SmithsPotRail',a,PREP)
    a,b=Mesh(),Mesh()
    # 两排打散到不同的钩位，长柄勺、肉叉和小乳锅之间保留空钩。
    for k,(x,sy,z,yaw,tilt,r,h,depth) in enumerate((
        (-1.316,1,2.364,.24,.087,.199,.296,.099),
        (-.948,-1,2.417,2.59,-.087,.158,.24,.13),
        (-.224,1,2.442,-.36,-.098,.234,.223,.066),
        (.57,-1,2.35,3.45,.139,.194,.265,.094),
        (1.226,1,2.396,.24,.055,.155,.172,.066))):
        s_hook(a,x,.445*sy,z)
        with b.at(T(x,.445*sy,z)@rz(yaw)@ry(tilt)):
            pan(b,r,depth,h,k)
    for x,sy,z,h,r,fork,q in ((-.85,1,2.37,.39,.098,False,-.54),
           (-.565,1,2.42,.36,.0,True,.08),(.30,1,2.404,.275,.081,False,.43),
           (1.31,-1,2.377,.477,.130,False,2.12),(-.253,-1,2.38,.474,.096,False,3.03)):
        s_hook(a,x,.445*sy,z)
        with b.at(T(x,.445*sy,z)@rz(q)):
            ladle(b,h,r,fork)
    for x,sy in ((.795,1),(-1.275,-1),(.11,-1)):
        s_hook(a,x,.445*sy,2.411)
    room.put('C_DropHooks',a,PREP)
    room.put('C_TinnedPansAndLadles',b,PREP)


def workbench(a,w,d,h):
    # 刃口磨圆的厚板、穿榫肩、下层搁板和两侧扁铁包角。
    for j in range(5):
        y=d*(j-2)/5
        a.box('Oak',(0,y,h-.053),(w,d/5-.002,.106),.006,.018,2)
        for sx in S:
            a.pot('Walnut',((w/2-.131)*sx,y,h-.005),[(.013,0),(.011,.0055)],9)
    for sx in S:
        a.box('Walnut',(sx*(w/2-.178),0,h-.177),(.095,d-.167,.15),.006)
        a.box('Walnut',(0,sx*(d/2-.123),h-.178),(w-.269,.071,.152),.006)
        a.box('Oak',(0,sx*(d/2-.134),.213),(w-.201,.095,.135),.006)
        for sy in S:
            x,y=sx*(w/2-.172),sy*(d/2-.138)
            a.box('Oak',(x,y,.379),(.148,.145,.749),.009,.019)
            a.box('Walnut',(x,y,.048),(.175,.171,.096),.008)
            a.box('Iron',(x,y,.097),(.161,.166,.043),.004)
            a.box('Iron',(x,y,.653),(.174,.168,.117),.006)
            a.box('Iron',(x-sx*.111,y+.083*sy,h-.16),(.37,.018,.077),.005)
            for i in range(3):
                a.bead('Bronze',(x+sx*(.019-.126*i),y+sy*.092,h-.16),(.013,.009,.013),8,4)
            a.bar('Oak',(x,y,.351),(x-.315*sx,y,h-.201),.074,.093,.005)
            a.box('Honey',(x,y+.080*sy,.215),(.079,.022,.069),.005)
    for j in (-1,0,1):
        a.box('Bark',(0,j*(d-.47)/3,.268),(w-.241,(d-.48)/3,.050),.004)
    for x in (-.224*w,.224*w):
        a.box('Walnut',(x,0,.217),(.08,d-.22,.072),.004)
    for sy in S:
        for x in (-.268*w,.253*w):
            a.box('Oak',(x,sy*(d/2-.156),h-.187),(.373*w,.077,.119),.006)
            a.box('Bronze',(x,sy*(d/2-.113),h-.182),(.156,.021,.064),.006,.017,2)
            a.pipe('Iron',[V((x+.058*cos(t),sy*(d/2-.080-.024*sin(t)),h-.174-.051*sin(t)))
                    for t in (pi*j/10 for j in range(11))],.008,7)
            for dx in S:
                a.bead('Brass',(x+.058*dx,sy*(d/2-.095),h-.174),(.013,.026,.013),9,5)

def vessel(a,c,r,h,k,handle=False,top=False,n=20):
    with a.at(T(*c)):
        profiles=[
            [( .52,0),(.62,.035),(.63,.111),(.95,.30),(1,.53),(.939,.639),(.67,.775),
             (.453,.838),(.436,.934),(.55,.962),(.56,.997),(.432,1),(.379,.979),(.36,.836),(.61,.724),(.72,.585)],
            [(.64,0),(.74,.038),(.815,.116),(.968,.31),(1,.54),(.937,.694),(.754,.802),
             (.71,.854),(.681,.92),(.77,.935),(.78,.985),(.66,1),(.604,.975),(.605,.867),(.691,.765),(.734,.60)],
            [(.54,0),(.61,.043),(.697,.133),(.895,.245),(.971,.403),(1,.50),(.873,.62),
             (.471,.727),(.35,.94),(.45,.959),(.45,.994),(.361,1),(.27,.987),(.287,.761),(.501,.677),(.707,.526)]]
        m=('Earth','Ivory','Earth','Indigo','Earth','Verdant')[k%6]
        accent='Indigo' if k%3 else 'Ivory'
        a.pot(m,(0,0,0),[(r*u,h*z) for u,z in profiles[k%3]],n,
              {1:'Bronze',4:accent,8:accent,10:'Ivory',14:'Bark'})
        if handle:
            a.pipe(m,bez((.402*r,0,.878*h),(1.58*r,0,1.064*h),(1.53*r,0,.546*h),
                   (.863*r,0,.419*h),12),[r*(.109+.02*cos(t*tau)) for t in seq(12)],8)
        if top:
            w=r*(.445,.669,.349)[k%3]
            a.pot('Bark',(0,0,h),[(w*.80,-.016),(w,-.003),(w*1.21,.006),(w*1.14,.027)],12)

def bowl(a,c,r,h,wood=False,n=19):
    m='Honey' if wood else 'Ivory'
    a.pot(m,c,[(.463*r,0),(.505*r,.058*h),(.501*r,.15*h),(.717*r,.28*h),(.871*r,.53*h),
        (.994*r,.88*h),(r,h),(.936*r,1.015*h),(.906*r,.925*h),(.796*r,.58*h),(.633*r,.368*h),
        (.47*r,.218*h),(.283*r,.165*h)],n,{1:'Bark' if wood else 'Earth',
         5:'Walnut' if wood else 'Indigo',6:'Honey' if wood else 'Indigo'})

def wipe(a,w,d,x0,y0,z0,seed):
    # 布巾趴在案面，边角卷向操作者一侧。
    steps=[(.338,0),(.266,0),(.17,0),(.08,0),(.022,0),(.004,.008),
           (-.017,.031),(-.042,.095),(-.048,.22),(-.080,.334),(-.091,.389),
           (-.093,.401),(-.096,.419),(-.097,.438)]
    rows=[]
    for y,fall in steps:
        row=[]
        for t in seq(19):
            rip=sin(18*t+seed+fall*5)+.46*sin(33*t-2*fall)
            x=x0+w*(t-.5)+.026*sin(10*y+3*fall)
            row.append(V((x,y0+y-.057*fall*rip,z0+.015+.01*rip*(1-min(1,fall*19))
                          -fall*d+.045*fall*sin(8*t+seed))))
        rows.append(row)
    a.cloth('Linen',rows,V((0,-.003,.008)),
        lambda i,j:'Indigo' if j in (10,12) or i in (1,17) else 'Linen')
    a.pipe('Cord',rows[-1],.0035,5)

def knife_board(room):
    a=Mesh()
    # 沿原刀具落点，畸零榫板，磨出的凹槽可见。
    with a.at(T(-.907,-.220,.86)@rz(.102)):
        a.box('Honey',(0,0,.027),(.871,.518,.054),.008,.052,4)
        for x in (-.40,.40):
            a.box('Oak',(x,0,.029),(.031,.502,.051),.004,.012,2)
        a.pipe('Oak',[p+.0538*Z for p in rounded(.73,.465,.046,4)],.003,6,True,Z)
        for i in range(17):
            x=-.164+.014*i+.047*cos(7*i)
            y=.058+.03*sin(3*i)
            a.pipe('Oak',[(x+.084*cos(i*.71),y-.092,.054),(x,y,.054),
                   (x-.077*cos(i*.71),y+.065+.047*sin(i*1.3),.054)],[.0004,.0011,.0004],4)
        with a.at(T(.067,-.122,.054)@rz(.147)):
            # 厚背厨刀，实际刃线和上翘尖端，柄内保留通长刀茎。
            shape=[(-.376,.039),(-.119,.048),(-.038,.045),(-.024,.024),(.20,.020),
                   (.208,-.013),(-.042,-.016),(-.055,-.063),(-.22,-.058),(-.298,-.032)]
            a.loft('Silver',[[V((x,y,z)) for x,y in shape] for z in (.008,.015)])
            a.pipe('Iron',[(x,y,.014) for x,y in shape[:3]],.0032,6)
            a.box('Walnut',(.088,.003,.016),(.249,.054,.033),.006,.023,3)
            a.box('Brass',(-.035,.003,.015),(.02,.061,.031),.004)
            for x in (.014,.136):
                a.pot('Brass',(x,0,.031),[(.007,0),(.007,.002),(.005,.003)],10)
        # 切下的几片白根和仍带叶的半根。
        for j in range(5):
            with a.at(T(-.211+.043*j,.101+.025*sin(1.33*j),.054)@rz(.41*j)):
                a.pot('Parchment',(0,0,0),[(.025,0),(.031,.004),(.030,.013),(.028,.015)],13,
                      {1:'Honey'})
        with a.at(T(.201,.086,.101)@ry(pi/2)):
            a.pot('Parchment',(0,0,0),[(.031,-.121),(.035,-.118),(.048,-.048),
                   (.049,-.031),(.037,.004),(.009,.025)],14,{4:'Honey'})
        for j in range(4):
            with a.at(T(.218,.081,.102)@rz((j-1.5)*.55)):
                a.loft('Verdant',[[V((x,w*cos(t),z+.004*sin(t))) for t in angles(6)]
                      for x,w,z in [(0,.004,0),(.041,.008,.029),(.11,.022,.022),(.155,.003,-.022)]])
    room.put('C_KnifeCutsAndRoot',a,PREP)

def oven_loaf(a,kind):
    # 圆胚、三刀短面包和长形窄胚。按割口位置加密截面，露出的内瓤与面皮共边。
    w,d,h,cuts,width = (
        (.149,.142,.166,(.222,),.097),
        (.186,.107,.123,(-.462,-.048,.388),.060),
        (.092,.213,.109,(.312,),.104))[kind]
    stations=[-.996,-.961,-.881,-.774,-.644,-.49,-.33,-.17,0.,
              .17,.33,.49,.644,.774,.881,.961,.996]
    stations=[x for x in stations if min(abs(x-c) for c in cuts)>width*2.48]
    for c in cuts:
        stations.extend(c+width*q for q in (-2.,-1.14,-.61,-.15,.51,.94,1.89))
    stations.sort()
    rings=[]
    n=28
    for u in stations:
        row=[]
        span=sqrt(1-u*u)
        dist=min(cuts,key=lambda c:abs(c-u))
        for t in angles(n):
            v=span*sin(t)
            up=span*cos(t)
            # 扩张的割口在端部收尖，背向刃口的一侧烤出不对称脆壳。
            s=(u-dist)/width
            opening=max(0.,cos(t))**1.9
            lip=(.075*ga((s+.89)/.50)-.075*ga((s+.10)/.54)+.014*ga((s-.89)/.57))
            if kind==0:
                lean=.24-.54*v*v+.052*v
            elif kind==1:
                lean=.185*v+.061*v*v
            else:
                lean=.23*v+.14*v*v-.071
            x=u+span**2*lean
            y=v*(1+.024*sin(5*u+kind)+.019*cos(3*t+u))+.048*span**2*sin(3*u+kind)
            z=.316+.68*up+opening*lip
            z+=max(0.,up)*(.027*sin(8*u+kind)*cos(6*v+u)+.018*sin(9*v+.4)+.037*u)
            row.append(V((x*w,y*d,max(0.,z)*h)))
        rings.append(a.add(row))
    a.face('Honey',rings[0][::-1])
    a.face('Honey',rings[-1])
    for i,(left,right) in enumerate(zip(rings,rings[1:])):
        x=(stations[i]+stations[i+1])*.5
        slit=min(abs(x-c) for c in cuts)/width
        for k in range(n):
            t=tau*(k-.5)/n
            crumb=cos(t)>.56 and slit<.61*cos(t)
            a.face('Parchment' if crumb else 'Honey',(left[k-1],left[k],right[k],right[k-1]))

def prep(room):
    a=Mesh()
    workbench(a,3.60,1.35,.86)
    room.put('S_ChoppingIsland',a,PREP)
    a=Mesh()
    wipe(a,.491,1.04,.729,-.668,.86,.95)
    room.put('C_IndigoStripedWipe',a,PREP)
    knife_board(room)
    a=Mesh()
    # 同一只托盘留下的断环和擦开的汤汁。
    for t0,t1 in ((.09,2.17),(2.34,4.8),(5.1,5.55),(5.72,6.04)):
        pts=arc((.315,-.182,.8598),TRAY,X,Y,t0,t1,19)
        a.pipe('Leather',pts,[.0032+.0013*sin(i*1.91) for i in range(20)],5)
    for i in range(12):
        u=.342+.167*cos(i*2.4)+.007*i
        v=-.171+.170*sin(i*2.4)
        a.bead('Honey',(u,v,.8601),(.005+.011*sin(i)**2,.005,.0017),8,4)
    # 保留原油灯和原火，灯下加托盘，伸出灯芯，避开火焰。
    a.pot('Bronze',(1.45,-.28,.858),[(.073,0),(.11,.001),(.112,.009),(.117,.014),
        (.113,.016),(.104,.007),(.086,.004),(.069,.002)],24,{3:'Brass'})
    a.pot('Brass',(1.45,-.28,.858),[(.072,0),(.071,.006),(.041,.012),(.014,.036),
           (.021,.054),(.031,.065),(.017,.078),(.016,.109),(.072,.112),
           (.074,.121),(.027,.122),(.013,.129)],18,{1:'Bronze',4:'Bronze',8:'Bronze'})
    a.pipe('Ink',[(1.45,-.28,.982),(1.45,-.28,.994),(1.452,-.28,1.003)],.0043,6)
    room.put('C_BrothPrintAndLampSaucer',a,PREP)
    a=Mesh()
    for j,(x,y,r,h,k) in enumerate(((.295,.355,.138,.357,0),(.69,.21,.104,.224,4),
                     (.981,.333,.146,.437,2),(1.306,.263,.104,.285,3))):
        with a.at(T(x,y,.86)@rz(.35+1.781*j)):
            vessel(a,(0,0,0),r,h,k,j!=1,j in (1,2),23)
    bowl(a,(-.189,.239,.86),.176,.115,True,27)
    room.put('C_GlazedOilAndSeasoning',a,PREP)
    a=Mesh()
    for q,(x,y,yaw) in enumerate(((-.689,.297,-.21),(-1.057,.356,.297),(-1.439,.331,-.273))):
        with a.at(T(x,y,.86)@rz(yaw)):
            oven_loaf(a,q)
    for k in range(4):
        apple(a,(.856+.119*k,-.099+.064*sin(2.46*k),.86),.061-.004*cos(k),
                'Scarlet' if k!=2 else 'Honey',1.78*k)
    for k in range(19):
        a.bead('Parchment',(-.65-.51*sin(k*1.2)**2,.096+.025*sin(1.86*k),.861),
               (.005+.003*cos(k),.004,.0028),7,3)
    room.put('C_FreshBreadAndPeels',a,PREP)


SHELVES=(.17,.560,.975,1.433,1.847)
def dresser():
    a=Mesh()
    for x in (-1.429,1.429):
        a.box('Oak',(x,0,1.15),(.088,.514,2.30),.007)
        a.box('Walnut',(x,0,.073),(.118,.550,.146),.008)
        a.box('Oak',(x,-.266,1.20),(.093,.061,2.11),.007)
        a.pot('Walnut',(x,-.288,0),[(.051,.16),(.052,.218),(.029,.324),
              (.028,2.025),(.041,2.146),(.051,2.226)],10,{1:'Bronze'})
    for k in range(10):
        a.box('Bark',((k-4.5)*.279,.216,1.194),(.277,.047,2.142),.004)
    a.box('Walnut',(-.201,.202,1.163),(.067,.056,2.095),.005)
    for h in SHELVES:
        a.box('Oak',(0,0,h-.024),(2.86,.527,.048),.006)
        a.box('Walnut',(0,-.268,h-.026),(2.84,.038,.046),.005)
        a.box('Honey',(0,-.291,h-.020),(2.808,.01,.009),.002)
        for sx in (-1.422,1.421):
            a.bead('Bronze',(sx,-.296,h-.029),(.011,.009,.011),8,4)
    a.box('Walnut',(0,0,2.253),(2.97,.553,.077),.009)
    a.box('Oak',(0,0,2.304),(3.036,.582,.053),.009)
    # 木板隔口与三角托肩
    for x in (-1.379,1.372):
        s=1 if x<0 else -1
        a.pipe('Oak',bez((x,-.224,2.023),(x+.045*s,-.224,2.132),
               (x+.165*s,-.224,2.19),(x+.254*s,-.224,2.24)),.029,7)
    return a

def stack(a,x,y,z,r,n,k):
    h=.62*r
    for j in range(n):
        bowl(a,(x+.004*sin(j*2+k),y+.004*cos(j*3+k),z+h*.335*j),r,h,False,16)

def pantry(room):
    shared=None
    for sx in S:
        tr=T(sx*3.90,-46.30,3.2)
        side='West' if sx<0 else 'East'
        shared=room.put('S_Dresser'+side,shared or dresser(),tr)
        a=Mesh()
        # 大罐置下，盘碗叠在手边，架顶零星残余，厨娘手边木碗左右留空。
        for j,z in enumerate(SHELVES):
            xs=[-1.128,-.59,.066,.572,1.075] if (j+sx)%2 else [-1.131,-.712,.199,.682,1.135]
            for k,x in enumerate(xs):
                if (sx==-1 and j==2 and k==2) or (j==4 and k==3) or (k==1 and j==1 and sx==1):
                    continue
                n=(j*31+k*7+3*sx)
                with a.at(T(x+.037*cos(7*n),-.035+.037*sin(5*n),z)@rz(sx*.51+.29*sin(3*n))):
                    if (n%5==2 and j<4) or (j==2 and k in (0,4)):
                        stack(a,0,0,0,.147+.02*sin(k),2+(n%3),k)
                    else:
                        r=.139+.017*cos(n)
                        vessel(a,(0,0,0),r,.271+.048*sin(n*2.27),n,n%3==0,n%5==3,16)
        room.put('C_Stoneware'+side,a,tr)
    a=Mesh()
    # 木碗底的记号向下，开口朝上。轮沿留一道修补的搭扣。
    bowl(a,(0,0,0),.157,.119,True,32)
    for i in (-1,0,1):
        a.pipe('Walnut',[(-.041,.016*i,.001),(.027,.016*i,.001)],.002,5)
    for j in (0,1):
        a.pipe('Bronze',[(.035+.019*j,-.132,.095),(.039+.019*j,-.147,.120),
               (.039+.019*j,-.138,.122),(.035+.019*j,-.126,.098)],.0032,6)
    room.put('C_CooksMendedWoodenBowl',a,T(-3.80,-46.4,4.175))

def rush_basket(a,r,h):
    # 每一圈经纬错开，篮口粗篾包边与两侧提耳相接。
    a.pot('Oak',(0,0,0),[(r*.68,0),(r*.742,.037),(r*.934,h*.82),(r*.948,h*.97),
          (r*.894,h*.96),(r*.879,h*.82),(r*.687,.059),(r*.53,.034)],22)
    for j in range(9):
        z=.022+j*(h-.033)/8
        a.pipe('Cord' if j%3!=1 else 'Honey',[
             (r*(.733+.234*z/h)+.0065*cos(10*t+pi*j))*V((cos(t),sin(t),0))+z*Z
             for t in angles(40)],.014,5,True,Z)
    for t in angles(20):
        out=V((cos(t),sin(t),0))
        a.pipe('Honey',[r*(.735+.239*k)*out+Z*(h*k+.012) for k in seq(2)],.011,5)
    a.ring('Bark',(0,0,h),.972*r,.021,28,7)
    for sx in S:
        a.pipe('Bark',arc((0,sx*.924*r,h-.007),.114,X,Z,-.16,pi+.16),.016,7)

def stores(room):
    for sx in S:
        p=T(5.30,-49,3.20) if sx>0 else T(-5.40,-49.2,3.20)
        if sx<0:
            rush=Mesh()
            rush_basket(rush,.318,.306)
            shared=room.put('C_BasketOfRoots',rush,p)
        else:
            room.put('C_BasketOfApples',shared,p)
        b=Mesh()
        b.pot('Bark',(0,0,0),[(.193,.040),(.246,.195),(.243,.244)],20)
        for j in range(7):
            q=tau*j/7
            with b.at(T(.174*cos(q),.174*sin(q),.232)@rz(q)):
                if sx>0:
                    apple(b,(0,0,0),.073+.006*cos(j*3),'Scarlet' if j%3 else 'Honey',q+.76)
                else:
                    b.pot('Parchment',(0,0,0),[(.035,0),(.067,.04),(.061,.112),(.025,.139)],10)
                    b.pipe('Verdant',[(0,0,.127),(.024,0,.178),(.059,0,.199)],.012,5)
        for j in range(3):
            apple(b,(.071*cos(2.09*j),.071*sin(2.09*j),.275),.076,
                  'Honey' if sx<0 else 'Scarlet',j*1.61)
        room.put('C_Roots' if sx<0 else 'C_OrchardWindfalls',b,p)
    a=Mesh()
    for i,(x,s) in enumerate(((-5.633,47.012),(-5.13,47.58),(5.38,47.136),(5.68,47.883))):
        with a.at(T(x,-s,3.2)@rz(.86*i)):
            satin_sack(a,'Linen' if i%3 else 'Cord',(0,0,0),.323+.014*sin(i),.635+.09*sin(2.1*i),.27*i)
    room.put('C_FlourAndPulses',a)

def herbs(room):
    a=Mesh()
    # 每束挂在原横梁下，抽绳在切口上方收紧。
    for i,x in enumerate((-2.31,-1.807,2.227,2.746)):
        with a.at(T(x,-48.45,6.825)@rz(i*1.55)):
            a.ring('Iron',(0,0,-.043),.054,.009,15,6,X,Z)
            a.pipe('Cord',[(0,0,-.079),(.009,.013,-.162),(0,0,-.265)],.011,6)
            for q in range(8):
                with a.at(rz(tau*q/8)):
                    reach=.107+.036*sin(1.13*q+3.4*i)
                    fall=.476+.047*sin(i*3+q*5)
                    a.pipe('Honey',[(.017,0,-.176),(.024,0,-.23),
                           (.043,0,-.308),(reach,0,-fall)],.006,5)
                    if i%2:
                        a.bead('Parchment',(.69*reach,0,-fall+.039),(.047,.038,.057),9,5)
                        a.pipe('Cord',[(.69*reach,0,-fall),(.77*reach,0,-fall-.038)],.007,5)
                    else:
                        for sx in S:
                            a.loft('Verdant' if (q+sx)%3 else 'Honey',[
                                [V((reach*t,.046*sx*t*t+w*cos(angle),-z+.009*sin(angle)))
                                 for angle in angles(5)] for t,w,z in
                                 ((.202,.009,.234),(.76,.030,.364),(1.05,.029,fall),
                                  (1.16,.003,fall+.074))])
            a.ring('Cord',(0,0,-.232),.031,.009,16,5)
    room.put('C_GarlicAndBayFromBeam',a)

def ashes(room):
    a=Mesh()
    for i in range(23):
        x=.122*sin(2.412*i)
        y=.107*cos(3.97*i)
        a.bead('Basalt' if i%3 else 'Iron',(x,y,.012),(.028+.016*cos(i),.028,.012),8,4)
    rows=[[V((.052+.123*u,-.028+.116*v,.007+.021*ga((u-.25)/.4)+.005*sin(9*u+5*v)))
          for u in seq(7)] for v in seq(4)]
    a.cloth('Parchment',rows,.003*Z,lambda i,j:'Bark' if i==0 else 'Parchment')
    room.put('C_AshAndScorchedPaper',a,T(2.40,-55.50,3.20)@rz(-.54))


def chimneypiece():
    a=Mesh()
    a.box('Basalt',(0,.583,.037),(3.67,1.166,.074),.01)
    for j in range(7):
        a.box('Ashlar',((j-3)*.515,.592,.093),(.51,1.18,.058),.009)
    # 护石承重，前立柱开浅棱线，槽楣和小拱窗同构。
    for side in S:
        x=1.401*side
        for k in range(5):
            a.box('Ashlar' if k%2==0 else 'Plaster',(x,.438,.300+.363*k),
                   (.525,.873,.36),.007)
        for w,d,z,h,m in ((.657,1.125,.208,.178,'Basalt'),(.61,1.10,.337,.082,'Ivory'),
             (.577,1.064,.397,.062,'Ashlar'),(.611,1.088,1.808,.096,'Ashlar'),
             (.668,1.115,1.891,.084,'Ivory')):
            a.box(m,(x,d*.5,z),(w,d,h),.011)
        for dx in (-.139,.139):
            a.pot('Ivory',(x+dx,.896,0),[(.124,.38),(.122,.457),(.105,.476),
                (.110,.501),(.089,.538),(.060,.58),(.061,1.573),(.071,1.593),
                (.074,1.645),(.092,1.705),(.12,1.749),(.120,1.785)],15,
                {1:'Ashlar',3:'Ashlar',7:'Ashlar',9:'Ashlar'},
                lambda t,j:1+.046*cos(5*t) if j in (5,6) else 1)
        a.pipe('Basalt',[(x,.877,.422),(x,.877,1.766)],.026,7)
        # 拱肩的双曲托石。
        a.pipe('Ashlar',bez((x,.919,1.557),(x,1.078,1.585),
                   (x,.985,1.907),(x,1.11,1.945),9),.062,9)
    for j in range(15):
        keystone(a,'Basalt' if j%2 else 'Ashlar',pi*(j+.017)/15,pi*(j+.983)/15,
                 .030,.889,1.119,1.197,.340,.481,1.558,.006)
    for w,d,z,h,m in ((3.468,.978,1.986,.139,'Ashlar'),(3.603,1.007,2.067,.059,'Basalt'),
          (3.502,1.013,2.146,.144,'Ivory'),(3.576,1.116,2.242,.072,'Ashlar'),
          (3.682,1.162,2.301,.054,'Ivory'),(3.718,1.17,2.372,.103,'Ashlar')):
        a.box(m,(0,d*.5,z),(w,d,h),.009)
    for k in range(-7,8):
        a.pipe('Basalt',[(k*.216+.070*cos(t),1.013,2.146+.050*sin(t)) for t in angles(12)],
               .006,5,True,Y)
        with a.at(T(.216*k,1.015,2.146)@ry(pi/4)):
            a.box('Bronze',(0,0,0),(.038,.024,.038),.004)
    # 原壁炉徽仍在距墙 .89–.95 的位置，灰石盾底只贴到徽背。
    a.loft('Plaster',[[p+V((0,.428,z)) for p in rounded(w,.855,.034,2)]
           for z,w in ((2.399,3.176),(2.49,3.155),(5.208,1.676),(5.392,1.65))])
    for side in S:
        a.bar('Ashlar',(side*1.503,.855,2.43),(side*.788,.855,5.305),.074,.068,.009)
        a.bar('Ivory',(side*1.399,.853,2.43),(side*.682,.853,5.305),.027,.041,.005)
    for w,z,h in ((1.889,5.225,.064),(1.84,5.292,.070),(1.968,5.364,.086)):
        a.box('Ashlar',(0,.466,z),(w,.93,h),.012)
    with a.at(T(0,.849,3.50)@rx(-pi/2)):
        a.pot('Basalt',(0,0,0),[(.709,0),(.714,.027),(.676,.050),(.651,.052),
              (.624,.028),(.578,.034),(.544,.044)],46,
              {1:'Ashlar',2:'Ivory',3:'Ashlar'},
              lambda q,i:1+.071*cos(4*q) if i<5 else 1)
        for k in range(8):
            t=tau*k/8
            a.bead('Gilt',(.597*cos(t),.597*sin(t),.038),(.019,.019,.012),9,4)
    # 内火砖整片排砌，留出能蹲人的冷膛。
    a.box('Iron',(0,.033,1.032),(2.298,.066,1.86),.004)
    for j in range(10):
        n=5+j%2
        w=2.29/n
        for i in range(n):
            a.box('Basalt',((i-(n-1)*.5)*w,.079,.209+j*.181),
                  (w-.007,.051,.177),.006)
    return a

def hearths(room):
    stone=None
    fuelbed,panels=Mesh(),Mesh()
    p=lambda sx: T(10*sx,-54.1,8)@rz(sx*pi/2)
    for sx in S:
        stone=room.put('S_StoneMantel'+('East' if sx>0 else 'West'),
                  stone or chimneypiece(),p(sx))
        with panels.at(p(sx)):
            # 加深原护墙板上的镶框。两侧挂钩入木，低于彩窗台。
            for sy in S:
                for i in range(3):
                    x=sy*(2.515+.996*i)
                    panels.box('Walnut',(x,.103,1.146),(.84,.124,1.489),.008)
                    panels.box('Oak',(x,.173,1.135),(.747,.065,1.385),.012)
                    for h in (-.328,.328):
                        panels.box('Walnut',(x+h,.218,1.09),(.038,.045,1.244),.004)
                        panels.pipe('Walnut',bez((x+h,.216,1.54),(x+h,.216,1.671),
                                    (x+.32*h,.216,1.752),(x,.216,1.823)),.023,7)
                    lobes=(0,4,3)[(i+sx*sy)%3]
                    panels.pipe('Walnut',[(x+(.182+.026*cos(lobes*q))*cos(q),.214,
                                 1.428+(.206+.021*cos(lobes*q))*sin(q))
                                 for q in angles(20)],.012,6,True,Y)
                    if lobes==3:
                        # 卸去过的挂钩只余木塞及两处磨亮的旧钉。
                        panels.box('Walnut',(x,.211,1.416),(.116,.022,.224),.009,.022)
                        for dz in (-.069,.058):
                            panels.bead('Bronze',(x,.224,1.419+dz),(.014,.006,.014),8,4)
                        continue
                    panels.box('Iron',(x,.223,1.428),(.093,.046,.234),.012,.018)
                    panels.pipe('Iron',[(x,.222,1.418),(x,.283,1.372),(x,.338,1.393),
                           (x,.354,1.439)],.017,8)
                    panels.bead('Bronze',(x,.354,1.443),.023,9,5)
        # 南墙原护板前加连续压条与成组浅雕。门口及原落地烛台一线保持净空。
        with panels.at(T(0,-61.98,8)):
            for z in (.391,1.922):
                panels.box('Oak',(sx*5.77,.132,z),(8.338,.077,.082),.009)
            for k in range(9):
                x=sx*(2.019+.939*k)
                panels.box('Walnut',(x,.107,1.156),(.793,.102,1.411),.009)
                panels.box('Oak',(x,.16,1.134),(.674,.042,1.272),.009)
                if k in (1,4,7):
                    for s in S:
                        panels.pipe('Walnut',bez((x,.182,.636),(x+s*.387,.182,1.029),
                            (x+s*.291,.182,1.329),(x,.182,1.673),8),.022,6)
                    panels.bead('Bronze',(x,.178,1.162),(.063,.028,.108),9,5)
    room.put('S_WainscotAndWroughtHooks',panels)
    with fuelbed.at(T(0,0,.120)):
        fuel(fuelbed,1.077)
    # 炉膛背部黑痕贴住热端，另一边留空。
    for j in range(9):
        n=5+j%2
        w=2.29/n
        for i in range(n):
            x=(i-(n-1)*.5)*w
            if abs(x)<.88-.036*j+.13*cos(1.48*j):
                fuelbed.box('Iron' if (i+j*2)%4 else 'Ebony',
                     (x,.106,.209+j*.181),(w-.019,.009,.166),.003)
    room.put('C_LitHearthAndFireDogs',fuelbed,p(1))

def sideboard(room):
    # 避开壁炉肩口和井栏。备餐长案与厨房中案使用同一制式的穿榫。
    p=T(-8.956,-57.916,8)@rz(pi/2)
    a=Mesh()
    workbench(a,3.807,.949,.84)
    room.put('C_ServingCredenza',a,p)
    a=Mesh()
    wipe(a,.751,1.035,-.407,-.463,.84,1.13)
    room.put('C_CredenzaDropCloth',a,p)
    a=Mesh()
    for i in range(4):
        with a.at(T(-1.63+.335*i,.056+.109*sin(i*2.89),.84)@rz(.53*i)):
            vessel(a,(0,0,0),.128+.01*sin(i),.31+.059*sin(3*i),i,i in (0,2),i==1)
    for i in range(3):
        stack(a,-.209+.389*i,.135 if i!=1 else .047,.84,.147,3+i,i)
    room.put('C_ServiceCrocksAndBowls',a,p)
    a=Mesh()
    for j,x in enumerate((.92,1.242,1.536)):
        with a.at(p@T(x,.063*cos(j*3.45),.84)@rz(.179+.61*j)):
            loaf(a,(0,0,0),.159)
    for k,(x,s) in enumerate(((-8.485,52.51),(-8.361,53.245),(-8.65,60.345))):
        with a.at(T(x,-s,8)):
            a.pot('Bark',(0,0,0),[(.277,0),(.312,.137),(.329,.446),(.304,.808),(.283,.911)],22)
            for t in angles(18):
                with a.at(rz(t)):
                    a.loft('Oak' if cos(t*7)>-.51 else 'Honey',
                        [[(r*cos(v),r*sin(v),z) for r,v in ((w,-.169),(w,.169),
                          (w-.036,.169),(w-.036,-.169))]
                          for z,w in ((0,.288),(.123,.321),(.439,.347),(.798,.32),(.921,.29))])
            for z,r in ((.074,.315),(.23,.34),(.681,.338),(.843,.316)):
                a.pot('Iron',(0,0,z),[(r-.013,-.024),(r,-.020),(r,.018),(r-.013,.023)],20)
            a.pot('Oak',(0,0,.902),[(.279,0),(.278,.014)],19)
            a.pot('Honey',(.11,0,.91),[(.034,0),(.036,.023)],12)
    room.put('C_CooperedCasksAndBread',a)


def stowed(room):
    # 中案下部的清洗盆和叠碗。正对案前的一边留出放腿与伸手的余地。
    a=Mesh()
    with a.at(T(.743,.012,.2925)@rz(.15)):
        a.pot('Copper',(0,0,0),[(.192,0),(.236,.012),(.255,.034),(.292,.177),
              (.295,.188),(.304,.199),(.302,.208),(.290,.211),(.279,.201),
              (.28,.178),(.243,.037),(.224,.024),(.165,.016)],29,
              {0:'Bronze',2:'Bronze',5:'Brass',7:'Brass',8:'Silver',9:'Silver',10:'Silver',11:'Silver'})
        for sx in S:
            a.pipe('Brass',arc((sx*.255,0,.159),.084,X*sx,Y,-1.34,1.34,10),.012,7)
            for sy in S:
                a.bead('Iron',(sx*.268,.079*sy,.162),.017,9,4)
    for i in range(3):
        stack(a,-1.153+.401*i,-.091+.169*(i%2),.2925,.172,3 if i<2 else 2,i)
    room.put('C_WashingBasinAndStack',a,PREP)

    # 炉边短柄工具落在灶口两侧。铁钎不穿过热雾中心。
    a=Mesh()
    for sx in S:
        with a.at(T(4.15+sx*1.60,-55.874,3.2)):
            a.box('Iron',(0,-.044,1.076),(.251,.062,.124),.008)
            a.pipe('Bronze',[(0,-.039,1.070),(0,.061,1.027),(0,.077,1.067)],.016,8)
            a.ring('Iron',(0,.045,1.059),.042,.011,16,6,X,Z)
            a.pipe('Iron',[(0,.045,1.032),(.005,.056,.942),(.022,.074,.475),
                   (.022,.083,.328)],[.016,.021,.012,.016],8)
            if sx>0:
                a.box('Iron',(.022,.08,.337),(.192,.032,.172),.008,.024,2)
                a.box('Bronze',(.022,.097,.259),(.21,.047,.025),.005)
            else:
                for j in S:
                    a.pipe('Iron',[(.022,.08,.482),(.022+j*.057,.078,.371),
                           (.022+.039*j,.119,.248)],.012,7)
    room.put('C_TongsAndAshShovel',a)



def build():
    for code,make in (('R04',dining),('R09',kitchen)):
        room=Room(code)
        make(room)
        room.check()
