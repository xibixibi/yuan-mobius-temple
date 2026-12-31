"""Arched service door and hinged paired palace leaves, Y up, all lengths in metres.
Generate *after* shell.py. PortalInlay/PortalRelief use the same palette as the
studiolo, with their own eight full door cartoons and independent veneer cuts.
"""
import sys
from math import cos,sin,pi,tau,atan2,hypot
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from models import norm, out, write_mesh
from carving import face, quad, box, pin, pieces, cord, leaf
from intarsia import Cut, TINT
from loggia import profile, rim
from lunette import service_head, conch

timber='ArtWoodWalnut'
ivory='ArtBayAlabaster'
green='ArtBayVerde'
W,H=3072,2048

def rect(j):
    return j%4*768+12,j//4*1024+12,744,990 if j<4 else 744

class Cartoon(Cut):
    def __init__(self,j):
        _,_,w,h=rect(j)
        self.j=self.n=j
        self.W=500
        self.H=round(500*h/w)
        self.scale=w/250
        self.map=Image.new('L',(2*w,2*h),33)
        self.d=ImageDraw.Draw(self.map)
    def archivolt(self,x,y,r,foot,t):
        # Recess in a lighter wall plane, followed by the inner archivolt.
        for k in [0,1]:
            q=r*(1-.15*k)
            self.oval((t,1)[k],x,y,q,q)
            self.rect((t,1)[k],x-q,foot,x+q,y+.1)
        self.line(3,1.7,*[(x+r*cos(a),y+r*sin(a)) for a in np.linspace(0,pi,50)])
        for i in range(9):
            a=pi*i/8
            self.line(3,1.4,(x+r*cos(a),y+r*sin(a)),(x+.85*r*cos(a),y+.85*r*sin(a)))
    def tower(self,x,y,w,h,s):
        c=x+s*w*.61
        a,b=x-s*w*.40,x+s*w*.40
        self.poly(6,(a,y),(b,y),(b,y+h),(a,y+h))
        self.poly(3,(b,y),(c,y+9),(c,y+h+7),(b,y+h))
        for t in (.42,.78,1):
            level=y+t*h
            self.line(8,3,(a-2*s,level),(b+s*2,level))
            self.line(5,3,(b+s*2,level),(c+s,level+7))
            for k in [-1,0,1]:
                self.archivolt(x+k*w*.224,level-h*.12,w*.092,level-h*.24,7)
        self.poly(5,(a-4*s,y+h+3),(x,y+h+w*.57),(b+s*4,y+h+3))
        self.poly(2,(b+s*4,y+h+3),(x,y+h+w*.57),(c+s*3,y+h+8))
        self.line(8,2,(x,y+h+w*.54),(x,y+h+w*.77))
        self.oval(7,x,y+h+w*.77,3,3)
    def piazza(self):
        # A receding arcade surrounds an open piazza. Every roof, voussoir
        # and checker is sawn separately. All lines converge on one point.
        h=self.H
        v=[250,287,213,250][self.j]
        self.rect(6,0,0,500,h)
        for i in range(3):
            self.poly([5,10,4][i],(0,0),*[(x,377+24*sin(.044*x+i)+12*cos(x*.021)-i*57) for x in range(0,501,5)],(500,0))
        for j in range(9):
            x=77+j*39
            y=245+24*abs(cos(j*3.9+self.j))
            self.rect(5,x,187,x+39,y)
            self.poly(2,(x-4,y),(x+17,y+15),(x+43,y))
            for t in range(3):
                self.rect(2,x+6+11*t,224,x+10+11*t,237)
        self.tower([283,295,205,205][self.j],203,56,177+21*(self.j%2),(-1)**self.j)
        # The octagonal crossing above the market loggia.
        x=[174,197,303,284][self.j];y=289
        if self.j!=3:
            for k in range(6):
                a=pi*k/6;b=a+pi/6
                p=lambda t,r:(x+54*cos(t)*r,y+59*(1-r*r))
                self.poly((3,4,5,6,7,5)[k],p(a,1),p(a,.77),p(a,.4),(x,y+61),p(b,.4),p(b,.77),p(b,1))
            self.rect(6,x-54,204,x+54,y)
            self.rect(3,x+30,204,x+54,y)
            for k in range(-2,3):
                self.archivolt(x+k*21,266,7,244,8)
            self.rect(7,x-56,y-4,x+56,y+1)
            self.rect(8,x-7,y+55,x+7,y+72)
            self.poly(2,(x-10,y+72),(x,y+87),(x+10,y+72))
        self.rect(3,0,0,500,203)
        rows=[202,191,177,157,129,90,37]
        def pavement(y,k):return v+(244-y)*k*.534,y
        for i,(a,b) in enumerate(zip(rows,rows[1:])):
            for k in range(-12,12):
                self.poly((4,7)[(i+k)%2],pavement(a,k),pavement(a,k+1),pavement(b,k+1),pavement(b,k))
        for s in (-1,1):
            def pt(x,y):return (v+s*x,y)
            for k in range(4):
                r=1.23**k*35;x=1.8*r;z=x*1.235
                self.poly(3 if s>0 else 5,pt(x,244-r),pt(z,244-r*1.235),pt(z,244+r*2.05),pt(x,244+r*1.66))
                self.poly(1,pt(x+2,244-r),pt(z-2,244-r*1.235),pt(z-2,244+r*1.56),pt(x+1,244+r*1.33))
                self.line(7,2,pt(x,244-r),pt(x,244+r*1.65))
                self.line(7,3,pt(x-2,244+r*1.66),pt(z,244+r*2.05))
                self.line(4,2,pt(x,244+r*1.83),pt(z,244+r*2.26))
            # Vaulted ceiling in perspective with a coffered soffit.
            self.poly(2,(250+s*141,395),(250+s*141,153),(250+s*187,56),(250+s*187,410))
            for k in range(7):
                self.line(4,2,(250+s*141,152+k*39),(250+s*185,65+k*54))
        spring=400
        for k in range(21):
            a=pi*k/21;b=pi*(k+1)/21
            pos=lambda t,r:(250+cos(t)*r,spring+sin(t)*r)
            self.poly((3,4,5,4)[k%4],pos(a,139),pos(b,139),pos(b,184),pos(a,184))
            self.line(2,2,pos(a,139),pos(a,187))
            self.poly((5,6,7,6)[k%4],pos(a,187),pos(b,187),pos(b,218),pos(a,218))
            self.line(3,1.4,pos(a,187),pos(a,221))
        for r,c,w in [(138,2,4),(143,7,2),(182,2,5),(187,8,4),(217,3,7),(221,7,3)]:
            self.line(c,w,*[pos(t,r) for t in np.linspace(0,pi,90)])
        for x,s in [(54,1),(446,-1)]:
            self.pier(x,47,405,s)
            self.rect(3,x-28,414,x+25,494)
            self.rect(3,x-24,595,x+24,630)
            self.poly(3,(x-25,512),(x+s*119,630),(x-25,630))
            for k in [-1,0,1]:
                self.leaf(x+4*s,611,s*(68+27*k),-67+27*k,5,.15)
        self.sill(22)
    def coffer(self):
        # The carved perspective bevels alternate warm and cool cuts around
        # a quiet walnut field. No metalwork interrupts the central roundel.
        j=self.j-4
        self.rect(3,0,0,500,500)
        for theta in range(8):
            a=(theta+.5)*tau/8;b=a+pi/4
            p=lambda t,r:(250+r*cos(t),250+r*sin(t))
            self.poly(2+theta%2,(250,250),p(a,236),p(b,236))
            for r,R,c in [(224,233,1),(219,224,6),(193,219,6 if theta in (0,1,2,3) else 4),(189,193,7),(184,189,1)]:
                self.poly(c,p(a,r),p(b,r),p(b,R),p(a,R))
        for s in [-1,1]:
            for q in [-1,1]:
                self.leaf(250+s*197,250+q*197,-s*71,-q*13,6,.15)
                self.leaf(250+s*197,250+q*197,-s*13,-q*71,5,.15)
        for r,c in [(155,5),(149,1),(99,5),(94,1)]:self.hoop(c,250,250,r,3)
        for s in [1,-1]:
            for i in range(13):
                a=-1.56+.224*i
                u,v=cos(a)*s,sin(a)
                x,y=250+u*123,250+v*123
                for k in [-1,1]:
                    self.leaf(x,y,-s*v*37+k*u*21,s*u*37+k*v*21,6 if k==1 else 5,.146)
        self.oval(6,250,124,11,7)
        for t in np.arange(6+j*2)*tau/(6+j*2):
            x,y=cos(t),sin(t)
            self.poly(6,(250,250),(250+82*x,250+82*y),(250+26*x+18*y,250+26*y-18*x))
            self.poly(4,(250,250),(250+82*x,250+82*y),(250+26*x-18*y,250+26*y+18*x))
        self.oval(1,250,250,18,18)
        self.oval(8,250,250,11,11)
    def make(self):
        if self.j<4:self.piazza()
        else:self.coffer()
        for inset,t,b in [(9,2,22),(14,6,3),(20,1,5),(25,7,2)]:
            x=inset;X=500-x;Y=self.H-inset
            self.line(t,b,(x,x),(X,x),(X,Y),(x,Y),(x,x))
        return np.asarray(self.map)

def veneer():
    rgb=Image.new('RGB',(W,H),(72,48,39))
    relief=Image.new('RGB',(W,H),(128,128,128))
    for j in range(8):
        x,y,w,h=rect(j)
        m=Cartoon(j).make()
        angle=(m>>4)*np.float32(1.36)
        v,u=np.indices(m.shape,dtype=np.float32)
        a=v*np.cos(angle)+u*np.sin(angle)
        fibres=a+9*np.sin(.014*a+.004*u)+4*np.sin(.031*v+.013*u)
        tone=.984+.038*np.cos(.23*fibres)+.032*np.sin(.067*fibres)+.041*np.sin(.035*a+.003*v)
        tone+=.035*np.random.default_rng(1495+j).standard_normal(a.shape,dtype=np.float32)
        edge=np.float32((m!=np.roll(m,1,1))|(m!=np.roll(m,1,0)))
        tone*=1-.33*edge
        dy,dx=np.gradient(gaussian_filter(-edge*1.3+.051*np.sin(.14*fibres),1.13))
        for output,source in [(rgb,TINT[m%16]*tone[:,:,None]),(relief,np.dstack([128-dx*175,128+dy*175,128+27*edge]))]:
            im=Image.fromarray(np.uint8(source.clip(0,255))).resize((w,h),Image.Resampling.LANCZOS)
            output.paste(Image.fromarray(np.pad(np.asarray(im),((8,8),(8,8),(0,0)),mode='edge')),(x-8,y-8))
    rgb.save(out/'PortalInlay.png')
    relief.save(out/'PortalRelief.png')

# Shapes below are authored from the outside (visible surface towards -Z).
# The local wood face is z=0. Bronze parts are confined to the central rail.
def section(x,y,w,h,rows):
    prev=None
    for offset,z,m in rows:
        a=w*.5-offset;b=h*.5-offset
        row=np.array([(x+a*s,y+b*v,z) for s,v in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        if prev is not None:
            for k in range(4):
                j=(k+1)%4
                quad(m,[prev[k],prev[j],row[j],row[k]],norm(np.cross(row[k]-prev[k],prev[j]-prev[k])))
        prev=row

def frame(x,y,w,h,rich):
    # Mitred cavetto, dark fillet, cockbead and a pale maple string.
    section(x,y,w,h,[(0,.001,None),(.003,-.009,'umber'),(.008,-.012,timber),
         (.013,-.012,timber),(.016,-.014,'pear'),(.019,-.014,'amber'),
         (.021,-.008,'pear'),(.027,-.007,'umber'),(.032,-.014,'walnut'),
         (.039,-.021,timber),(.044,-.022,'pear'),(.049,-.021,timber),
         (.055,-.015,timber),(.061,-.012,'umber'),(.063,-.004,'umber'),(.065,0,timber)])
    gap=.016 if rich else .012
    section(x,y,w+gap*2,h+gap*2,[(0,.001,None),(.002,-.001,'umber'),
        (.005,-.001,'maple' if rich else 'pear'),(.006,.001,'umber')])

def panel(x,y,w,h,j):
    l,t,a,b=rect(j)
    u,v=l/W,1-(t+b)/H
    U,V=(l+a)/W,1-t/H
    z=-.0016;a=w*.5-.063;b=h*.5-.063
    quad('PortalInlay',[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z)],
         (0,0,-1),[(u,v),(U,v),(U,V),(u,V)])

def rosette(x,y,z,r,n,wood='pear',shade=timber):
    for i in range(n):
        a=i*tau/n
        def pt(u,v,h):
            return (x+r*(u*cos(a)-v*sin(a)),y+r*(v*cos(a)+u*sin(a)),z-h*min(r,.118))
        leaf(pt,.065,0,.86,0,.59*pi/n,wood,shade,.041,2)
    pin('umber',(x,y,z+.003),(x,y,z-.007),r*.196,20,r*.158)
    pin('brass',(x,y,z-.007),(x,y,z-.012),r*.123,16,r*.08)

def wreath(x,y,z,r):
    for s in (-1,1):
        def pos(a,t,h):return [x+s*t*cos(a),y+t*sin(a),z-h]
        cord('walnut',[pos(a,r,.001) for a in np.linspace(-1.65,1.40,32)],.006)
        for j in range(11):
            a=-1.5+j*.264
            def pt(u,v,h):
                return pos(a+u/r,r+v,h+.001)
            for e in (-1,1):
                leaf(pt,0,0,r*.251,e*r*.122,.039*r,'pear',timber,-e*r*.019,1)
    pin('bronze',(x,y-r,z+.004),(x,y-r,z-.012),.016,12,.01)

def roundel(x,y,w,h):
    r=min(w,h)*.36
    # A flowering boss within a continuous turned border and a carved laurel.
    profile(x,y,[(.002,-.003,None),(.62*r,-.003,'umber'),(.65*r,-.009,timber),
            (.67*r,-.013,'pear'),(.69*r,-.014,'pear'),(.70*r,-.006,timber),
            (.735*r,-.005,'umber'),(.75*r,-.003,'amber'),(.792*r,.001,timber)],tau,56)
    rosette(x,y,-.004,r*.584,10,timber,'pear')
    wreath(x,y,-.0006,r*.946)
    for s in (-1,1):
        for t in (-1,1):
            def fn(u,v,d):return [x+s*(w*.5-.106-u),y+t*(h*.5-.099-v),-d]
            leaf(fn,0,0,.116,.038,.022,'pear',timber,-.011)
            leaf(fn,0,0,.059,.129,.024,timber,'pear',.013)

def flowerurn(x,low,shoulder,r,variation):
    # Fluted shallow urn, leaf stems and two nodding flowers under the shell.
    h=(shoulder-low)*.51
    profileRows=[(.0,.31),(.035,.34),(.083,.31),(.13,.135),(.21,.12),(.29,.19),
                 (.40,.377),(.523,.441),(.66,.425),(.70,.405),(.83,.211),(.91,.209),
                 (.947,.292),(1.,.29)]
    for j,((t,a),(v,b)) in enumerate(zip(profileRows,profileRows[1:])):
        def p(t,a,k):return [x+a*r*cos(k),low+t*h,-.0023-.018*sin(k)*(1+.157*cos(14*k))]
        for i in range(28):
            c=i*pi/28;d=(i+1)*pi/28
            pts=np.array([p(t,a,c),p(v,b,c),p(v,b,d),p(t,a,d)])
            n=norm(np.cross(pts[1]-pts[0],pts[3]-pts[0]))
            if n[2]>0:n=-n
            quad('maple' if j in [1,8,12] else 'pear',pts,n)
    for u,t in [(0,.31),(1,.29)]:
        pin('walnut',(x-t*r,low+u*h,-.008),(x+t*r,low+u*h,-.008),.014,12)
    for s in [-1,1]:
        for i in [0,1]:
            def stem(t):
                return [x+s*(.018+r*(.155+.32*i)*sin(t*1.98)),low+h+t*(.772-.22*i)*h,-.004]
            cord('pear',[stem(t) for t in np.linspace(0,1,14)],.0056)
            for j in [1,2]:
                X,Y,Z=stem(.27*j)
                leaf(lambda a,b,d:(a,b,-d-.001),X,Y,s*(.042 if j==1 else -.035),.062,.015,timber,'pear',.012*s)
            X,Y,Z=stem(1)
            rosette(X,Y,-.002,.046 if i else .034,5+variation)
    for s in [-1,1]:
        def curve(t):return [x+s*r*(.33+.222*sin(t*pi)),low+h*(.467+.387*t),-.009]
        cord('walnut',[curve(t) for t in np.linspace(0,1,18)],.008)

def niche(x,y,w,h,variant):
    r=(w-.192)*.43
    y0=y-h/2+.1
    spring=y+h/2-.098-1.115*r
    # Walnut predella, two turned orders and shallow shell lunette.
    conch(x,spring,r,-.002)
    for s in [-1,1]:
        X=x+s*1.05*r
        pin(timber,(X,y0,-.001),(X,spring-.026,-.001),.019,24,.015)
        for h0,sign in [(y0,1),(spring-.026,-1)]:
            for a,b,r1,r2,m in [(0,.014,.037,.037,'walnut'),(.014,.023,.035,.026,timber),
                    (.023,.032,.028,.031,'pear'),(.032,.043,.029,.018,timber)]:
                pin(m,(X,h0+sign*a,-.001),(X,h0+sign*b,-.001),r1,16,r2)
    pin(timber,(x-r*1.14,y0,-.002),(x+r*1.14,y0,-.002),.016,24)
    pin('umber',(x,spring,.002),(x,spring,-.019),.044,24,.038)
    rosette(x,spring,-.019,.038,7,'maple')
    flowerurn(x,y0+.022,spring-.036,r,variant)

def pull(x,y,rich):
    # A forged ring suspended on two pierced trunnions. No strap hinges.
    r=.061 if rich else .055
    for a,b,k,h,m in [(.001,-.006,1.01,.98,'umber'),(-.006,-.012,.982,.88,'bronze'),
                      (-.012,-.014,.853,.77,'brass'),(-.014,-.02,.77,.62,'bronze')]:
        pin(m,(x,y,a),(x,y,b),k*r,36,h*r)
    for j in range(10):
        a=j*pi/5
        X=x+.047*cos(a);Y=y+.047*sin(a)
        pin('bronze',(X,Y,-.010),(X,Y,-.017),.0045,9,.002)
    for sign in (-1,1):
        X=x+sign*.016
        pin('bronze',(X,y,-.016),(X,y,-.052),.011,14,.008)
    pin('bronze',(x-.026,y,-.051),(x+.026,y,-.051),.009,14)
    for j in range(36):
        def pt(a,b):
            N=np.array([sin(a)*cos(b),cos(a)*cos(b),sin(b)])
            C=np.array([x+r*sin(a),y+r*1.093*(cos(a)-1),-.051-.008*(1-cos(a))])
            return C+N*(.008-.0023*cos(a)),N
        for k in range(10):
            q,n=zip(*(pt(tau*i/36,tau*t/10) for i,t in [(j,k),(j+1,k),(j+1,k+1),(j,k+1)]))
            quad('bronze',q,n)
    pin('brass',(x-.016,y-2.19*r,-.067),(x+.016,y-2.19*r,-.067),.012,12)
    # Restrained key escutcheon, separated from the hanging ring.
    y-=.20
    pin('bronze',(x,y,.001),(x,y,-.007),.031,22,.024)
    pin('ebony',(x,y+.005,-.006),(x,y+.005,-.008),.006,14)
    box('ebony',x,y-.005,-.0075,.006,.013,.002)

def mount(start,ox,oz,sx=1,sz=1):
    for i in range(start,len(pieces)):
        m,v,n,uv,t=pieces[i]
        factor=np.array([sx,1.,sz])
        pieces[i]=m,v*factor+[ox,0,oz],n*factor,uv,(t if sx*sz>0 else t[:,::-1])

def applied_stiles(w,height,tiers):
    for s in [-1,1]:
        for x,m,size in [(.035,'walnut',.01),(.047,'umber',.006),(.056,'walnut',.006)]:
            box(m,s*(w*.5-x),height*.5,.0,size,height-.118,.004)
    for lo,hi in tiers:
        mid=(lo+hi)*.5
        # A mitred low step unites the large panels, leaving solid edges.
        section(0,mid,w-.141,hi-lo,
            [(0,.001,None),(.004,-.006,timber),(.011,-.006,timber),
             (.014,-.004,'pear'),(.016,-.001,'umber'),(.022,.0005,timber)])

def double_leaf(left):
    # Pivot at the outer jamb, 76 mm core. The front faces the chamber (+Z).
    # The upper shell and lower perspective follow the register order of
    # the Sala degli Angeli doors, Urbino (ICCD 1100264130).
    # https://catalogo.beniculturali.it/detail/HistoricOrArtisticProperty/1100264130
    # https://commons.wikimedia.org/wiki/File:Il_Palazzo_ducale_di_Urbino_e_la_Galleria_nazionale_delle_Marche_(1922)_(14751978156).jpg
    s=1 if left else -1
    width=.975;h=2.546
    box(timber,s*width/2,h*.5,0,width,h,.076)
    # Rounded meeting stiles. Keep the full profile inside a 980 mm
    # hinge radius when both leaves swing and close the visible light slit.
    for z,w,r in [(0,.00476,.02),(-.014,.00432,.008),(.014,.00432,.008),
                  (-.023,.0032,.01),(.023,.0032,.01),(-.032,.0017,.008),(.032,.0017,.008)]:
        box('umber',s*(width+(w-.002)*.5),h*.5,z,w+.002,h-.002,r)
    for front in (True,False):
        k=len(pieces)
        applied_stiles(width,h,[(.055,1.167),(1.207,2.485)])
        frame(0,.615,.712,.978,True)
        frame(0,1.854,.712,1.126,True)
        if front:
            panel(0,.615,.712,.978,1 if left else 2)
            niche(0,1.854,.712,1.126,0 if left else 1)
        else:
            # A square coffer in a portrait reveal. Two short banded rails
            # retain the circular proportions of the compass-drawn wreath.
            panel(0,.615,.712,.712,5 if left else 6)
            for side in (-1,1):
                rail=.615+side*.354
                section(0,rail,.586,.130,[(0,-.002,None),(.009,-.008,'walnut'),
                        (.015,-.009,'pear'),(.019,-.004,'umber'),(.022,.001,timber)])
                for d in range(-3,4):
                    X=d*.073
                    for t in (-1,1):
                        face('pear' if t==1 else 'walnut',
                             [(X-.031,rail,-.0013),(X,rail+t*.021,-.002),(X+.031,rail,-.0013)],
                             (0,0,-1),[(0,0),(.5,1),(1,0)])
            roundel(0,1.854,.712,1.126)
        # A narrow ribbon of boxwood mitred into the rail, no metal straps.
        for y in [1.162,1.212]:
            box('pear',0,y,-.001,.664,.005,.004)
        pull(.413,1.191,True)
        mount(k,s*width*.5,.038 if front else -.038,s,-1 if front else 1)
    write_mesh('PortaL' if left else 'PortaR',pieces)
    pieces.clear()

def foot(X):
    # Chamfer the square stone on eight arrises with sloped transitions.
    # Its rear plugs into the jamb and the front projects beyond the reeds.
    course=[(.000,.109,.136,.023,'limestone'),
            (.018,.109,.136,.023,'limestone'),(.035,.103,.127,.024,ivory),
            (.047,.091,.118,.024,ivory),(.061,.091,.118,.024,'limestone'),
            (.069,.097,.124,.026,ivory),(.081,.097,.124,.026,ivory),
            (.091,.091,.118,.026,'limestone'),(.098,.087,.115,.027,green),
            (.112,.087,.115,.027,green),(.126,.096,.123,.026,ivory),
            (.139,.098,.125,.026,ivory),(.158,.092,.12,.026,'limestone'),
            (.181,.079,.104,.025,'limestone'),(.197,.074,.099,.021,ivory),
            (.210,.074,.099,.021,'limestone'),(.217,.080,.105,.021,ivory),
            (.225,.082,.107,.022,ivory),(.237,.078,.103,.019,ivory),
            (.248,.071,.096,.018,'limestone'),(.257,.069,.094,.016,ivory)]
    def contour(y,a,b,d,m):
        return np.array([[X+x,y,-.117+z] for x,z in [(-a+d,-b),(a-d,-b),(a,-b+d),(a,b-d),(a-d,b),(-a+d,b),(-a,b-d),(-a,-b+d)]])
    for i,(a,b) in enumerate(zip(course,course[1:])):
        v,w=contour(*a),contour(*b)
        for j in range(8):
            k=(j+1)%8
            q=[v[j],v[k],w[k],w[j]]
            quad(b[4],q,norm(np.cross(w[j]-v[j],v[k]-v[j])))
    face(ivory,w,(0,1,0),w[:,[0,2]])
    face('limestone',contour(*course[0]),(0,-1,0),w[:,[0,2]])

def jambs():
    Y=2.057
    # The jamb return and archivolt die into the cylindrical masonry.
    rows=[(.593,.094,None),(.593,-.128,'umber'),(.600,-.152,'walnut'),
          (.614,-.155,timber),(.623,-.168,'umber'),(.634,-.187,'limestone'),
          (.647,-.194,ivory),(.658,-.188,ivory),(.666,-.175,'limestone'),
          (.671,-.181,'cream'),(.678,-.181,'cream'),(.683,-.172,'limestone'),
          (.694,-.167,green),(.718,-.166,green),(.726,-.181,'limestone'),
          (.737,-.198,ivory),(.753,-.209,ivory),(.767,-.209,ivory),
          (.78,-.198,'limestone'),(.787,-.181,'limestone'),(.796,-.176,ivory),
          (.804,-.169,ivory),(.807,-.142,'limestone'),(.807,.526,'limestone')]
    profile(0,Y,rows,pi,86)
    for sign in [-1,1]:
        X=.703*sign
        box('limestone',X,Y/2,.235,.183,Y,.576)
        box('umber',.6*sign,Y/2,-.021,.03,Y,.25)
        foot(X)
        for a,b in zip(rows,rows[1:]):
            x,z,_=a;xx,zz,m=b
            v=[[x*sign,.245,z],[x*sign,1.923,z],[xx*sign,1.923,zz],[xx*sign,.245,zz]]
            quad(m,v,norm(np.array([sign*(zz-z),0,x-xx])))
        # Two narrow flutes spring from the torus and pour into the capital.
        for X1 in (.694,.716):
            pin(ivory,(X1*sign,.243,-.171),(X1*sign,1.928,-.171),.0065,12)
        for y,h,w,d,mat in [(1.922,.017,.176,-.203,ivory),(1.938,.022,.186,-.214,'limestone'),
                    (1.959,.022,.161,-.19,green),(1.99,.041,.187,-.217,ivory),
                    (2.017,.015,.207,-.221,'limestone'),(2.034,.019,.223,-.235,ivory),
                    (2.055,.026,.216,-.216,'limestone')]:
            box(mat,X,y,(d+.113)/2,w,h,.113-d)
        for j in range(-2,3):
            box(ivory,X+j*.032,1.991,-.216,.015,.037,.019)
    # Pearly notches rhythmically divide the dark inner course.
    for j in range(1,29):
        t=j*pi/29
        x=.706*cos(t);y=Y+.706*sin(t)
        pin(ivory,(x,y,-.163),(x,y,-.173),.0065,10,.004)
    # Projecting keystone with mitred returns and a little stone floret.
    def key(w,base,cap,z):
        return np.array([[-w*.67,Y+base,z],[w*.67,Y+base,z],[w,Y+cap,z],[-w,Y+cap,z]])
    last=key(.112,.626,.829,-.139)
    for w,b,c,d,m in [(.112,.626,.829,-.228,'limestone'),(.103,.636,.821,-.239,ivory),
                       (.093,.646,.811,-.24,'cream'),(.085,.656,.802,-.247,'limestone')]:
        row=key(w,b,c,d)
        for i in range(4):
            k=(i+1)%4
            quad(m,[last[i],last[k],row[k],row[i]],norm(np.cross(row[i]-last[i],last[k]-last[i])))
        last=row
    face(ivory,last,(0,0,-1),last[:,:2])
    rosette(0,Y+.731,-.248,.057,7,ivory,'limestone')

def service():
    Y=2.057;z=-.097
    # One solid door with blind pintles. An unglazed fluted head is
    # jointed to the top rail of the leaf.
    box(timber,0,Y/2,.014,1.194,Y,.222)
    k=len(pieces)
    applied_stiles(1.194,Y,[(.056,.998),(1.073,1.982)])
    for y,h,j in [(.531,.837,0),(1.53,.807,4)]:
        frame(0,y,.854,h,False)
        panel(0,y,.854,h,j)
    pull(.497,1.043,False)
    mount(k,0,z)
    service_head()
    jambs()
    write_mesh('Service',pieces)
    pieces.clear()

if __name__=='__main__':
    if '--mesh' not in sys.argv:veneer()
    service()
    double_leaf(True)
    double_leaf(False)


