"""分段比例人偶，仅用于几何试坐。前向 f = -Y。"""
import math
from math import pi,sin,cos,sqrt,radians,hypot
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

HEIGHTS=(1.60,1.75,1.90)
STEPS=21
GAP=1.53


class Dummy:
    """分段轮廓以身高为尺度。双腿用两段定长反解，踝部在整个起身过程中固定。"""
    def __init__(self,h,t,soft=False,kneel_z=None):
        self.v=[]
        self.f=[]
        self.owner=[]
        self.h=h
        self.joints={}
        self.t=t
        # 鞋底到外踝、胫骨、股骨、髋到头顶。站立时总长正好是 h。
        ankle=.054*h
        shin=.255*h
        thigh=.245*h
        seat=.4454 if soft else .43695
        hip0=seat+.052*h
        rest=-.074 if soft else -.086
        foot=rest+sqrt(thigh**2-(hip0-ankle-shin)**2)
        def ease(low,high):
            a=min(1,max(0,(t-low)/(high-low)))
            return a*a*(3-2*a)
        # 先前移、俯身，再抬髋伸膝。股骨和小腿长度全程固定。
        f=rest+(.105-rest)*ease(0,.42)+(foot-.105)*ease(.35,1.)
        z=hip0+.03*ease(.01,.37)+(ankle+shin+thigh-hip0-.03)*ease(.37,1.)
        dx=foot-f
        dz=z-ankle
        L=hypot(dx,dz)
        q=(L*L+shin*shin-thigh*thigh)/(2*L)
        r=sqrt(max(0,shin*shin-q*q))
        kf=foot+(-dx*q+dz*r)/L
        kz=ankle+(dz*q+dx*r)/L
        kneel=kneel_z is not None
        if kneel:
            # 膝盖落在前一排背后，鞋尖反向撑地。保持站姿同一套髋膝踝骨长。
            kf=GAP-.467
            kz=kneel_z
            ankle=.106*h
            foot=kf-sqrt(shin**2-(kz-ankle)**2)
            f=kf-.107*h
            z=kz+sqrt(thigh**2-(f-kf)**2)
        assert abs(hypot(kf-f,kz-z)-thigh)<1e-6
        assert abs(hypot(kf-foot,kz-ankle)-shin)<1e-6
        self.joints=dict(hip=(f,z),knee=(kf,kz),ankle=(foot,ankle))
        ang=radians(-8+44*ease(0,.4)-36*ease(.43,1))
        if kneel:
            ang=radians(10)
        self.angle=round(math.degrees(ang),2)

        def pivot(d,bias=0):
            return (f+h*(d*sin(ang)+bias*cos(ang)),z+h*(d*cos(ang)-bias*sin(ang)))
        # 臀部在坐面压平，胸、腹、肩胛分别放样。
        self.form('pelvis',0,(f,z),0,[(-.052,.037,.008,0),(-.048,.061,.044,0),
            (-.035,.081,.052,0),(-.005,.088,.057,0),(.025,.084,.056,0),(.056,.072,.047,0)])
        self.form('torso',0,(f,z),ang,[(.013,.071,.044,0),(.042,.083,.057,0),
            (.09,.073,.051,0),(.13,.08,.054,.003),(.183,.093,.064,.005),
            (.219,.096,.061,.003),(.252,.113,.05,0),(.268,.102,.041,0),
            (.285,.047,.035,0),(.29,.031,.03,0)])
        self.form('neck',0,pivot(.259),ang,[(0,.028,.026,0),(.038,.029,.029,.003),
            (.068,.031,.032,.008),(.084,.032,.032,.009)])
        head=pivot(.317,.012)
        self.form('head',0,head,ang*.51,[(0,.018,.018,.022),(.009,.031,.037,.012),
            (.035,.039,.046,.009),(.044,.041,.048,.008),(.068,.044,.055,.004),
            (.09,.044,.056,0),(.108,.038,.048,-.003),(.124,.026,.03,-.003),
            (.129,.012,.014,-.004)])
        self.form('nose',0,head,ang*.51,[(.041,.008,.006,.054),(.045,.009,.012,.055),
            (.057,.007,.007,.054),(.068,.006,.003,.053)])
        for s in (-1,1):
            hipx=s*.057*h
            # 膝髋之间的扁椭圆截面，小腿肚和鞋使用独立轮廓。
            def limb(name,x,a,b,profile):
                d=math.dist(a,b)/h
                self.form(name,x,a,math.atan2(b[0]-a[0],b[1]-a[1]),
                          [(u*d,w,rad,shift) for u,w,rad,shift in profile])
            limb('thigh',hipx,(f,z),(kf,kz),[(-.05,.024,.036,0),(.04,.04,.05,0),(.22,.045,.049,-.006),
                (.49,.042,.045,-.007),(.75,.035,.036,-.004),(.95,.029,.029,0),(1.02,.024,.025,0)])
            limb('calf',hipx,(kf,kz),(foot,ankle),[(-.06,.024,.026,0),(.07,.03,.029,0),
                (.27,.032,.031,.005),(.47,.03,.029,.006),(.80,.018,.017,0),
                (.99,.019,.019,0),(1.06,.014,.014,0)])
            self.ball('knee',hipx,(kf,kz),.031)
            if kneel:
                self.form('shoe',hipx,(foot,0),0,[(0,.018,.010,-.067),
                    (.012,.025,.017,-.066),(.030,.028,.022,-.059),(.065,.028,.026,-.036),
                    (.098,.024,.032,-.013),(.123,.022,.025,-.008),(.141,.017,.017,-.014)])
            else:
                self.form('shoe',hipx,(foot,0),0,[(0,.026,.074,.039),(.008,.03,.08,.04),
                    (.02,.029,.079,.041),(.028,.027,.067,.033),(.036,.024,.048,.016),
                    (.053,.021,.031,-.003),(.064,.017,.022,0)])
            # 由前放至体侧的两段手臂。前倾时手自然垂向小腿外侧。
            sh=pivot(.25,.005)
            upper=radians(23-18*ease(.0,.41)-5*ease(.6,1.))
            lower=radians(77-33*ease(.03,.48)-44*ease(.50,1.))
            if kneel:
                upper=radians(-7)
                lower=radians(153)
            ax=s*(.102+.002*ease(.3,.86))*h
            el=(sh[0]+.173*h*sin(upper),sh[1]-.173*h*cos(upper))
            wr=(el[0]+.139*h*sin(lower),el[1]-.139*h*cos(lower))
            hand=(wr[0]+.093*h*sin(lower-.08),wr[1]-.093*h*cos(lower-.08))
            self.ball('shoulder',ax,sh,.033)
            limb('upper arm',ax,sh,el,[(-.09,.026,.026,0),(.16,.032,.033,0),
                 (.5,.027,.027,.001),(.95,.02,.021,0),(1.05,.017,.019,0)])
            self.ball('elbow',ax,el,.021)
            start=len(self.v)
            limb('forearm',ax,el,wr,[(-.065,.018,.019,0),(.25,.024,.025,.003),
                 (.63,.02,.02,.002),(1.03,.014,.014,0)])
            limb('hand',ax,wr,hand,[(-.05,.013,.013,0),(.27,.018,.015,0),(.53,.018,.015,0),
                 (.92,.012,.009,0),(1,.007,.005,0)])

            if kneel:
                # 双手向中线合拢，腕部向内旋转。
                for i in range(start,len(self.v)):
                    x,y,zv=self.v[i]
                    a=max(0,min(1,(zv-el[1])/(wr[1]-el[1])))
                    self.v[i]=(x-s*h*.082*a,-(-y-(wr[0]-el[0])*.15*a),zv)

    def form(self,name,x,base,tilt,profile):
        n=12
        start=len(self.v)
        ff=len(self.f)
        for d,w,r,b in profile:
            for j in range(n):
                a=j*2*pi/n
                lateral=r*cos(a)+b
                f=base[0]+self.h*(d*sin(tilt)+lateral*cos(tilt))
                z=base[1]+self.h*(d*cos(tilt)-lateral*sin(tilt))
                self.v.append((x+self.h*w*sin(a),-f,z))
        for i in range(len(profile)-1):
            k=start+n*i
            for j in range(n):
                k0=k+j
                k1=k+(j+1)%n
                self.f.extend([(k0,k1,k1+n),(k0,k1+n,k0+n)])
        k=len(self.v)-n
        for j in range(1,n-1):
            self.f.extend([(start,start+j+1,start+j),(k,k+j,k+j+1)])
        self.owner.extend([name]*(len(self.f)-ff))

    def ball(self,name,x,center,r):
        self.form(name,x,center,0,[(r*sin(a),r*cos(a),r*cos(a),0)
                                  for a in np.linspace(-1.32,1.32,7)])


def audit(obs,arrays):
    results={}
    total=0
    for tag,index,xpos in (('pew',0,.2635),('pewWorn',5,.2635),('choir',20,.36),('chair',21,0)):
        v,tri=arrays(obs[index].data)
        v[:,0]-=xpos
        here=BVHTree.FromPolygons(v,tri,all_triangles=True)
        trees=[here]
        if tag.startswith('pew'):
            trees.append(BVHTree.FromPolygons(v-[0,GAP,0],tri,all_triangles=True))
        if tag=='pewWorn':
            a,b=arrays(obs[-1].data)
            trees.append(BVHTree.FromPolygons(a-[xpos,0,0],b,all_triangles=True))
            trees.append(BVHTree.FromPolygons(a-[xpos,GAP,0],b,all_triangles=True))
        stations=(-.7905,-.2635,.2635,.7905) if tag.startswith('pew') else {'choir':(-.36,.36),'chair':(0,)}[tag]
        seats=[]
        for height in HEIGHTS:
            data={'height_m':height,'frames':[]}
            for j in range(STEPS):
                person=Dummy(height,j/(STEPS-1),not tag.startswith('pew'))
                points=np.array(person.v)
                assert abs(points[:,2].min())<1e-6
                if j==STEPS-1:
                    assert abs(points[:,2].max()-height)<1e-5
                posed=BVHTree.FromPolygons(points,person.f,all_triangles=True)
                hits=[]
                if tag.startswith('pew'):
                    assert np.ptp(points[:,0])<.527
                for offset in stations:
                    test=posed if offset==xpos else BVHTree.FromPolygons(points+[offset-xpos,0,0],person.f,all_triangles=True)
                    hits.extend((n,u,i) for n,tree in enumerate(trees) for u,i in test.overlap(tree))
                total+=len(hits)
                if hits:
                    print('hit',tag,height,j,len(hits),set((n,person.owner[u]) for n,u,i in hits))
                # 横向余量按最坏包围盒计算；前排靠背与跪垫分别取最突点。
                data['frames'].append(dict(step=j,tilt=person.angle,
                    joints_fz_m={k:np.round(p,5).tolist() for k,p in person.joints.items()},
                    forward_m=round(float(-points[:,1].min()),5),width_m=round(float(np.ptp(points[:,0])),5),
                    collisions=len(hits)))
                if j==0:
                    assert person.joints['knee'][0]>0 and person.joints['ankle'][0]>0
                    hip=person.joints['hip']
                    contact=here.ray_cast(Vector((0,-hip[0],hip[1])),Vector((0,0,-1)))[0]
                    data['seat_gap_mm']=round((hip[1]-.052*height-contact.z)*1000,3)
                    data['knee_front_mm']=round((person.joints['knee'][0]-.235)*1000,2)
                    data['sole_height_m']=float(points[:,2].min())
                    assert 0<data['seat_gap_mm']<1.
                    data['stations_local_x_m']=stations
            if tag.startswith('pew'):
                data['min_forward_clearance_m']=round(GAP-.571-max(t['forward_m'] for t in data['frames']),4)
            seats.append(data)
        results[tag]=seats
    print('contact and knee(mm)',{k:[(d['seat_gap_mm'],d['knee_front_mm']) for d in data] for k,data in results.items()})
    print('body intersections',total)
    assert total==0
    return results

def kneeling(obs,arrays):
    """逐位置压至首次接触，外加小于 0.1 mm 的离散误差。检测鞋、手、前后座和签。"""
    checks=[]
    for label,idx in [('ordinary',0),('tagged',5)]:
        v,t=arrays(obs[idx].data)
        chair=BVHTree.FromPolygons(v-[0,GAP,0],t,all_triangles=True)
        a,b=arrays(obs[3].data)
        rear=BVHTree.FromPolygons(a,b,all_triangles=True)
        a,b=arrays(obs[-1].data)
        tag=BVHTree.FromPolygons(a-[0,GAP,0],b,all_triangles=True)
        for x in (-.7905,-.2635,.2635,.7905):
            for h in HEIGHTS:
                def probe(kz):
                    body=Dummy(h,0,kneel_z=kz)
                    vv=np.array(body.v)+[x,0,0]
                    test=BVHTree.FromPolygons(vv,body.f,all_triangles=True)
                    return body,test,{body.owner[i] for i,_ in test.overlap(chair)}
                low=.14+.029*h
                high=.171+.032*h
                assert probe(low)[2] and not probe(high)[2],(x,h,probe(high)[2])
                for _ in range(10):
                    mid=(low+high)/2
                    if probe(mid)[2]:
                        low=mid
                    else:
                        high=mid
                person,bvh,overlap=probe(high)
                hit=probe(low)[2]
                assert not overlap and not bvh.overlap(rear)
                assert hit and hit<={'thigh','calf','knee'},(h,x,hit)
                assert abs(min(q[2] for q in person.v))<1e-7
                assert label!='tagged' or not bvh.overlap(tag),(x,h,'tag')
                checks.append(dict(type=label,x_m=x,height_m=h,contact=sorted(hit),
                     knee_m=round(high,7),contact_tolerance_mm=round((high-low)*1000,4),
                     joints_fz_m={k:np.round(p,5).tolist() for k,p in person.joints.items()},
                     furniture_hits=0,tag_hits=0 if label=='tagged' else None))
    print('Kneeling checks',len(checks))
    return checks
