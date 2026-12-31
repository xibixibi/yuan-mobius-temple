"""宗座宫木作图版。毫米，正面朝 −Y。嵌片是立面分色图，非成品网格。"""
from draft import *
from math import sin, cos, radians, degrees, pi, tau, ceil, hypot


class Inlay:
    """每块板的独立切向画面。0..100 由左下至右上。d 仅供制图顺序分层。"""
    def __init__(self,xyz,w,h,t=0):
        self.xyz,self.w,self.h,self.t=xyz,w,h,t
    def at(self,u,v,d=0):
        x,y,z=self.xyz
        p=(u-50)*self.w/100
        return x+p*cos(self.t)-d*sin(self.t), y-p*sin(self.t)-d*cos(self.t), z+(v-50)*self.h/100
    def patch(self,q,m,d=0):
        mesh([self.at(u,v,d*.45) for u,v in q],[tuple(range(len(q)))],m)
    def rect(self,u,v,w,h,m,d=0):
        self.patch([(u,v),(u+w,v),(u+w,v+h),(u,v+h)],m,d)
    def disc(self,u,v,w,h,m,d=0,n=24):
        self.patch([(u+w*cos(i*tau/n),v+h*sin(i*tau/n)) for i in range(n)],m,d)
    def line(self,pts,r,m,d=0):
        for (a,b),(c,e) in zip(pts,pts[1:]):
            x,y=(c-a)*self.w,(e-b)*self.h
            t=50*r/max(1e-5,hypot(x,y))
            i,j=t*y/self.w,-t*x/self.h
            self.patch([(a+i,b+j),(a-i,b-j),(c-i,e-j),(c+i,e+j)],m,d)
    def oval(self,u,v,w,h,r,m,d=0,ang=0):
        self.line([(u+w*cos(tau*j/32),v+h*sin(tau*j/32)+ang*cos(tau*j/32))
                   for j in range(33)],r,m,d)
    def rim(self):
        for j,m in enumerate(['pear','maple','dark','wood','ebony']):
            t=[0,2,3.1,5.6,6.5][j]
            self.rect(t,t,100-2*t,100-2*t,m,j)
    def niche(self):
        self.rim()
        for q,c in [([(7,7),(93,7),(80,14),(20,14)],'pear'),
                    ([(7,93),(7,7),(20,14),(20,86)],'wood'),
                    ([(93,7),(93,93),(80,86),(80,14)],'dark'),
                    ([(7,93),(93,93),(80,86),(20,86)],'dark')]:self.patch(q,c,5)
        self.rect(7,6,86,1.8,'maple',6)

def lattice(p):
    # 整板镶片。菱格内透出暗色，交点由深木榫眼与枫木点收束。
    p.rim()
    for s in [-1,1]:
        for k in range(-5,6):
            a,b=max(-42,-42-17*k),min(42,42-17*k)
            if b<=a:continue
            q=[(50+s*t,50+t+17*k) for t in (a,b)]
            p.line(q,p.w*.055,'pear',6)
            p.line(q,p.w*.031,'maple',7)
    for j in range(-4,5):
        for k in range(-4,5):
            if (j+k)%2==0:
                u,v=50+j*8.5,50+k*8.5
                p.patch([(u-3,v),(u,v+4),(u+3,v),(u,v-4)],'wood',8)

def books(p,v=12):
    for i,(x,w,h,m) in enumerate([(22,10,27,'pear'),(34,13,20,'maple'),(49,9,29,'wood'),(61,13,24,'pear')]):
        dx=8 if i==3 else 0
        p.patch([(x,v),(x+w,v),(x+w+dx,v+h),(x+dx,v+h)],m,9)
        p.patch([(x+w,v),(x+w+5,v+2),(x+w+5+dx,v+h+2),(x+w+dx,v+h)],'dark',10)
        p.patch([(x+dx,v+h),(x+w+dx,v+h),(x+w+dx+5,v+h+2),(x+dx+5,v+h+2)],'bone',10)
        for frac in [.15,.77,.87]:p.rect(x+dx*frac,v+frac*h,w,1,'dark' if i==1 else 'maple',11)

def globe(p,v=30):
    p.rect(33,v-20,34,2,'maple',8)
    p.rect(46,v-18,8,7,'pear',8)
    p.oval(50,v,18,11,10,'maple',9)
    p.oval(50,v,9,11,8,'pear',10)
    p.oval(50,v,19,3,8,'maple',11,-3)
    p.line([(40,v-13),(60,v+13)],6,'pear',12)

def bottle(p,x,y,r,h):
    for k,m in [(1,'pear'),(.64,'maple')]:
        p.disc(x+(k-1)*r,y+h*.30,k*r,.251*h,m,9 if k==1 else 11)
    p.patch([(x-r*.85,y+h*.42),(x+r*.85,y+h*.42),(x+r*.27,y+h*.71),(x-r*.27,y+h*.71)],'pear',12)
    p.rect(x-r*.27,y+.7*h,.54*r,.29*h,'maple',13)
    for v,w in [(0,.55),(.95,.41)]:p.rect(x-r*w,y+h*v,r*w*2,.06*h,'pear',14)

def objects(p,i):
    p.niche()
    p.rect(7,48,86,3,'pear',7)
    p.rect(7,47,86,1,'maple',8)
    if i==0:
        books(p,53);globe(p)
    if i==1:
        p.line([(50,91),(50,88),(31,69),(69,69),(50,88)],7,'maple',7)
        for x in (31,69):
            p.line([(x,69),(x-8,59),(x+8,59),(x,69)],6,'pear',8)
            p.disc(x,59,9,2,'maple',9)
        books(p)
    if i==2:
        books(p,53);bottle(p,50,11,16,33)
    if i==3:
        globe(p,73)
        bottle(p,36,11,10,34);bottle(p,65,11,13,25)

def arcade(p,x,y,w,h,n,d):
    p.rect(x,y,w,h,'pear',d)
    p.rect(x,y+h*.89,w,h*.11,'maple',d+1)
    for j in range(n):
        u=x+(j+.5)*w/n
        a=.318*w/n
        p.disc(u,y+.55*h,a,.2*h,'dark',d+2,14)
        p.rect(u-a,y,2*a,.55*h,'dark',d+2)
        p.rect(u-a*1.19,y,a*.26,h*.56,'maple',d+3)
        for s in [-1,1]:p.rect(u+s*a-.075*a,y+.53*h,.15*a,.06*h,'bone',d+4)

def city(p,i):
    p.rim()
    p.rect(7,7,86,16,'wood',5)
    for x in range(8,94,14):p.line([(x,7),(50,34)],p.w*.009,'pear',6)
    p.rect(7,9,86,1,'maple',7)
    for x,y,w,h,n in [(9,19,17,24,2),(69,22,19,27,3),(79,18,12,16,1)]:
        arcade(p,x,y,w,h,n,7)
    if i==0:
        arcade(p,22,16,55,24,4,14);arcade(p,22,40,55,23,4,19)
        p.patch([(20,63),(51,75),(79,63)],'maple',25)
    if i==1:
        for x in [20,64]:
            arcade(p,x,16,16,52,1,13);p.patch([(x-1,68),(x+8,82),(x+17,68)],'pear',14)
        arcade(p,32,16,36,41,3,20)
        p.rect(30,57,40,4,'maple',25)
    if i==2:
        p.disc(50,51,21,24,'pear',13)
        for w in [17,9]:p.oval(50,51,w,24,p.w*.01,'dark',14)
        p.rect(47,75,6,7,'maple',14)
        arcade(p,26,42,48,14,5,16);arcade(p,21,16,58,26,5,21)
    if i==3:
        arcade(p,11,16,78,22,6,15)
        arcade(p,17,38,44,18,4,21);arcade(p,61,38,22,37,2,21)
        p.patch([(59,75),(72,83),(85,75)],'maple',26)

def temple(p):
    p.rim()
    for i in range(3):p.rect(15+i*4,13+i*4,70-i*8,4,'maple' if i%2==0 else 'pear',6)
    arcade(p,27,25,46,36,1,8)
    for x in [21,70]:
        p.rect(x,25,9,37,'maple',15)
        p.rect(x-2,60,13,3,'bone',16)
        p.rect(x+3,27,2,31,'pear',16)
    p.patch([(14,63),(50,83),(86,63)],'maple',17)
    p.patch([(25,65),(50,79),(75,65)],'wood',18)
    p.disc(50,70,4,3,'bone',19)
    p.rect(49,80,2,8,'maple',19)

def seal(p,flower=True):
    p.rim()
    p.rect(7,7,86,86,'wood',5)
    p.disc(50,50,32,39,'dark',6)
    for r in [30,34]:p.oval(50,50,r,r*1.18,p.w*.013,'maple',7)
    n=6 if flower else 8
    for i in range(n):
        a=tau*i/n
        def pt(x,y):return (50+x*cos(a)-y*sin(a),50+1.2*(x*sin(a)+y*cos(a)))
        p.patch([pt(0,0),pt(11,6),pt(26,0)],'maple',8)
        p.patch([pt(0,0),pt(11,-6),pt(26,0)],'pear',8)
        if flower:
            p.patch([pt(9,7),pt(13,17),pt(17,18),pt(15,12)],'pear',9)
    if flower:
        for sign in (-1,1):
            arc=[]
            for j in range(35):
                a=-pi*.48+j*pi*.96/34
                arc.append((50+sign*28*cos(a),50+33*sin(a)))
            p.line(arc,p.w*.009,'pear',10)
            for j in range(8):
                a=-pi*.47+j*.37
                def uv(t,r):return (50+sign*r*cos(t),50+r*1.18*sin(t))
                p.patch([uv(a,28),uv(a+.1,24),uv(a+.34,22),uv(a+.23,26)],'maple',11)
                p.patch([uv(a,28),uv(a+.13,31),uv(a+.31,31),uv(a+.13,28)],'pear',11)
    p.disc(50,50,5,6,'bone',10)

def feather(p,n=9):
    p.rect(0,0,100,100,'dark')
    for v in (4,90):p.rect(0,v,100,5,'maple',1)
    for i in range(n):
        u=100/n
        for s,m in [(-1,'pear'),(1,'maple')]:
            p.patch([(u*(i+t),50+s*h) for t,h in [(0,0),(.46,34),(.93,34),(.49,0)]],m,2)

def hinge(x,y,z,length,t=0):
    s=1 if length>0 else -1
    cyl((x,y,z),7,60,'patina',n=12)
    p=Inlay((x+length*cos(t)/2,y-length*sin(t)/2,z),abs(length),38,t)
    p.rect(0,37,100,26,'iron',2)
    for j in [0,1,2]:
        u=10+j*34 if s>0 else 90-j*34
        for v in [20,80]:
            p.patch([(u,50),(u,v),(u+s*13,v),(u+s*17,50)],'patina',3)
        p.disc(u+s*7,50,3,11,'brass',4,10)


def pull(x,y,z,k=1):
    cyl((x,y-4*k,z),18*k,8*k,'brass',(90,0,0),16)
    rod((x,y-6*k,z),(x,y-29*k,z),7*k,'bronze')
    ell((x,y-24*k,z),(12*k,11*k,12*k),'gold',n=12)
    ring((x,y-24*k,z-29*k),29*k,4.6*k,'gold',(90,0,0),24)


def joint(x,y,h,w):
    cyl((x,y,h*.273),w*.41,h*.546,'wood',n=14)
    box((x,y,h*.769),(w,w,h*.462),'wood',5)
    cyl((x,y,h*.544),w*.477,9,'pear',n=16)
    cyl((x,y,9),w*.43,18,'dark',n=16)


def pegged_board(w,d,h):
    # 有限长通板夹两块端木，窄梨木嵌线与木端销孔错开
    for j in range(3):
        box((0,(j-1)*d/3,h-22),(w-173,d/3-1,44),'wood',3)
    for t in [-1,1]:
        box((t*(w/2-43),0,h-22),(86,d,44),'wood',3)
        for k in [-1,0,1]:
            cyl((t*(w/2-51),k*d*.363,h-2),6,4,'dark',n=12)
        box((0,t*(d/2-22),h-1.5),(w-42,4,3),'pear')
        box((t*(w/2-21),0,h-1.5),(4,d-42,3),'pear')
        box((0,t*(d/2-2),h-32),(w-7,4,6),'dark')


class Bow:
    """弧材沿真实恒定半径采样，0°为各柜对称轴。各叶独立，不强拆到弦上。"""
    def __init__(self,ri,ro,degs):
        self.ri,self.ro=ri,ro
        self.lim=radians(degs*.5)
        self.oy=(ri*cos(self.lim)+ro)/2
    def at(self,r,t,z):
        return r*sin(t),r*cos(t)-self.oy,z
    def band(self,lo,hi,z0,z1,mat,a=None,b=None):
        if a is None: a=-self.lim
        if b is None: b=self.lim
        n=max(1,ceil(degrees(b-a)*1.6))
        pts=[self.at(r,a+(b-a)*i/n,z) for i in range(n+1)
             for r,z in ((lo,z0),(hi,z0),(hi,z1),(lo,z1))]
        faces=[(0,1,2,3),(4*n+3,4*n+2,4*n+1,4*n)]
        for i in range(n):
            for j in range(4):
                u,v=4*i+j,4*i+(j+1)%4
                faces.append((u,u+4,v+4,v))
        mesh(pts,faces,mat)
    def stroke(self,pts,r,mat='pear'):
        tube([self.at(*p) for p in pts],r,mat,8)
    def case(self,base,top,side=50):
        l=self.lim
        self.band(self.ro-side,self.ro-15,base,top,'dark')
        for s in [-1,1]:
            a,b=sorted([s*(l-.002),s*(l-side/self.ri-.002)])
            self.band(self.ri+52,self.ro-side,base,top,'wood',a,b)
            self.band(self.ri+31,self.ri+76,base,top,'dark',a,b)
            self.band(self.ri+25,self.ri+33,base,top,'pear',a+.002,b-.002)
    def slab(self,z,stone=False):
        self.band(self.ri+17,self.ro-8,z-73,z-37,'dark')
        self.band(self.ri+8,self.ro-4,z-43,z-33,'pear')
        self.band(self.ri,self.ro,z-33,z,'gesso' if stone else 'wood')

    def insert(self,r,t,z,w,h):
        # 实木芯保弧，外饰面落在浅弦上；留足弓高避免镶片边缘埋进主面。
        b=r-w*w/(8*r)-5
        box(self.at((b+r+3)/2,t,z),(w+8,r-b+3,h+8),'dark',2,(0,0,-degrees(t)))
        return Inlay(self.at(b-1,t,z),w,h,t)
    def wardrobe(self,j,a,b,sign):
        self.band(5894,5931,197,2420,'wood',a,b)
        mid=(a+b)/2
        for v in (a+.003,b-.003):
            self.band(5884,5894,209,2410,'dark',v-.0021,v+.0021)
            self.band(5882,5884,218,2406,'pear',v-.0006,v+.0006)
        w=(b-a)*5894-79
        seam=1802 if j%2==0 else 1492
        for high,(lo,hi) in enumerate([(1020,seam-10),(seam+10,2358)]):
            canvas=self.insert(5894,mid,(lo+hi)/2,w,hi-lo)
            if high != j%2:lattice(canvas)
            else:objects(canvas,j)
        city(self.insert(5894,mid,609,w,466),j)
        foot=self.insert(5894,mid,291,w,105)
        foot.rect(0,0,100,100,'dark')
        foot.disc(50,50,9,45,'pear',1);foot.disc(50,50,7,36,'ebony',2)
        for s in [-1,1]:
            for i in [12,27,37]:
                u=50+s*i
                foot.patch([(u,50),(u+s*6,17),(u+s*10,24),(u+s*7,50)],'pear',2)
                foot.patch([(u,50),(u+s*6,83),(u+s*10,76),(u+s*7,50)],'maple',2)
        feather(self.insert(5894,mid,937,w-94,71),12)
        for z in [228,357,865,992,2373]:
            self.band(5884,5894,z-5,z+5,'pear',a+.005,b-.005)
        t=a+.002 if sign<0 else b-.002
        for z in [226,991,2393]:hinge(*self.at(5881,t,z),-sign*130,t)
        t=b-.009 if sign<0 else a+.009
        pull(*self.at(5883,t,964),1.12)
    def leaf(self,a,b,base,top,sign,j=-1):
        r=self.ri+53
        h=top-base
        self.band(r,r+36,base,top,'wood',a,b)
        u,v=(a+b)/2,(top+base)/2
        w=(b-a)*r-88
        p=self.insert(r,u,v,w,h-110)
        if j<0:seal(p)
        else:
            p.niche()
            if j==1:
                for k in (27,46):
                    p.patch([(18,k+12),(82,k+12),(67,k),(33,k)],'pear',6)
                    p.rect(17,k+12,66,3,'maple',7)
                    p.rect(38,k-4,24,4,'maple',7)
            else:
                bottle(p,50,12,24,49 if j==0 else 60)
                p.oval(70 if j==0 else 30,44,12,11,7,'maple',9)
        t=b-.002 if sign>0 else a+.002
        for z in [base+27,top-27]:hinge(*self.at(r-8,t,z),-sign*min(207,w*.52),t)
        pull(*self.at(r-9,a+.004 if sign>0 else b-.004,v+67),.79)


item('F03','山花小殿床侧柜','柜桌木作','方柱落在实座上，单扇门以三色木片拼出一座小殿。','右侧短铰，门扇左边设小拉环。顶板两端穿带，床灯置中。')
part('束腰台基',(0,0,-314),'dark')
for z,h,w,d,m in [(21,42,569,515,'dark'),(46,8,559,499,'pear'),(69,38,545,490,'wood')]:
    box((0,0,z),(w,d,h),m,4)
part('立梃与柜腹',(0,0,0),'wood')
for s in [-1,1]:
    box((s*243,0,378),(35,443,580),'wood',3)
    box((s*240,-211,378),(57,65,580),'dark',4)
    box((s*240,-245,378),(12,4,532),'pear')
box((0,214,376),(461,27,576),'dark')
for z in [112,618]:box((0,0,z),(457,448,46),'wood',3)
box((0,-219,637),(425,41,60),'wood',3)
feather(Inlay((0,-240,637),394,31),18)
part('单扇实板门',(-393,-240,38),'wood')
box((0,-203,369),(409,39,458),'wood',5)
pull(-187,-227,410,.72)
for z in (162,577):hinge(204,-226,z,-112)
part('山花小殿镶板',(-612,-581,45),'pear')
box((0,-229,369),(331,14,378),'dark',3)
temple(Inlay((0,-237,369),326,372))
part('端榫面板',(0,0,317),'wood')
pegged_board(590,550,711)

item('F04','弧形四扇藏身衣柜','柜桌木作','前后半径5840与6950，圆心角26°，四扇上嵌格棂器物，下接城景。','内侧两叶分别绕两翼门梃旋转。错视格棂不透空，中央两扇后留藏身净空。')
arc=Bow(5840,6950,26)
part('弧形脚台',(0,0,-780),'dark')
arc.band(5840,6950,0,89,'dark')
arc.band(5848,6946,89,103,'pear')
arc.band(5865,6940,103,162,'wood')
arc.band(5850,6946,162,190,'dark')
part('壁板与边框',(0,0,0),'wood')
arc.case(190,2432,82)
part('内隔板与衣杆',(0,1580,354),'dark')
d=(arc.lim-.019)/2
for sign in [-1,1]:
    arc.band(5940,6860,190,2420,'wood',sign*d-.003,sign*d+.003)
    lo,hi=sorted((sign*(d+.003),sign*(arc.lim-.016)))
    for z in [772,1400,1990]:
        arc.band(5980,6860,z,z+40,'dark',lo,hi)
arc.stroke([(6390,i*d/10,2210) for i in range(-10,11)],19,'brass')
for j,off in enumerate([(-1890,-830,260),(-813,-1510,-120),(931,-1080,440),(1940,-432,-130)]):
    part(['左翼门','左中活动门','右中活动门','右翼门'][j],off,'wood')
    arc.wardrobe(j,(j-2)*d+.001,(j-1)*d-.001,(-1,-1,1,1)[j])
part('羽带叠檐',(0,0,1360),'dark')
arc.band(5865,6940,2432,2592,'dark')
arc.band(5856,6940,2450,2466,'pear')
arc.slab(2660)
for j in range(-4,4):
    feather(arc.insert(5865,(j+.5)*arc.lim/4,2528,293,61),9)

item('F05','月桂圆章盥洗柜','柜桌木作','半径6080至7010，张角29°。四扇各配一枚花叶圆章，灰白石悬边。','柜脚藏于深色踢脚座后。滴边单出，连续石台供摆银盆，不开水槽。')
arc=Bow(6080,7010,29)
part('收进式弧台脚',(0,0,-440),'dark')
arc.band(6130,6978,0,97,'dark')
arc.band(6103,6998,97,120,'wood')
arc.band(6118,6978,120,146,'pear')
part('底座与弧背',(0,0,0),'dark')
arc.band(6090,7000,146,211,'dark')
arc.band(6088,6993,192,204,'pear')
arc.case(211,857)
for i in [-1,0,1]:
    u=i*(arc.lim-.014)/2
    arc.band(6176,6954,211,857,'wood',u-.0025,u+.0025)
d=(arc.lim-.014)/2
for k in range(2):
    part(('左双门','右双门')[k],((-1 if k==0 else 1)*790,-832,-485),'wood')
    for j in [2*k,2*k+1]:
        arc.leaf((j-2)*d+.001,(j-1)*d-.001,214,852,1 if j%2 else -1)
part('弧形木围边',(0,0,393),'wood')
arc.band(6100,7004,857,891,'wood')
arc.band(6096,6100,872,878,'pear')
part('石台与滴边',(0,0,994),'gesso')
arc.slab(964,True)
arc.band(6084,6096,910,931,'gesso')

item('F06','羽纹梳理案与壁镜','柜桌木作','半径6060至7010，张角14.8°。两侧短枋走羽纹，镜外绕金线与铜叶。','梳理案和壁镜分装。案心下留膝位，镜心挂高1530，镜背随圆墙定位。')
arc=Bow(6060,7010,14.8)
part('方肩木脚与侧枨',(0,0,-507),'wood')
for s in [-1,1]:
    for r in [6190,6870]:
        x,y,_=arc.at(r,s*.109,0)
        joint(x,y,771,87)
        box((x,y,102),(85,85,66),'dark',6)
        cyl((x,y,151),41,13,'pear')
    arc.band(6190,6870,165,210,'wood',s*.109-.003,s*.109+.003)
arc.band(6840,6882,157,213,'wood',-.109,.109)
part('侧枋与后撑',(0,0,0),'wood')
arc.case(625,771)
arc.band(6116,6176,702,771,'dark')
part('羽镶短枋',(-482,-757,-140),'pear')
for s in [-1,1]:
    a,b=sorted((.05*s,.1*s))
    arc.band(6111,6161,626,770,'wood',a,b)
    arc.band(6161,6900,626,770,'dark',.05*s-.003,.05*s+.003)
    feather(arc.insert(6111,s*.075,699,260,54))
    for z in [634,760]:arc.band(6103,6111,z-5,z+5,'dark',a,b)
part('梳理台板',(0,0,411),'wood')
arc.slab(844)
for i in [-1,1]:
    arc.stroke([(r,i*.116,842) for r in [6076,6990]],2,'pear')
for r in [6080,6987]:arc.band(r,r+4,840,844,'pear')
part('镜背与悬挂件',(0,339,430),'dark')
cyl((0,475,1530),266,40,'dark',(90,0,0),n=64)
ring((0,470,1788),25,5,'patina',(90,0,0))
part('卷叶雕框',(-617,-267,136),'patina')
for R,y,r,mat in [(233,450,32,'patina'),(205,428,8,'gold'),(253,429,8,'brass'),(263,442,6,'dark')]:
    ring((0,y,1530),R,r,mat,(90,0,0),n=56)
for j in range(16):
    a=j*tau/16
    x,z=258*sin(a),1530+258*cos(a)
    ell((x,430,z),(16,9,21),'brass',(0,degrees(a),0),n=12)
    ell((x,422,z),(8,5,12),'ebony',(0,degrees(a),0),n=10)
for s in [-1,1]:
    tube([(s*u,437,1530+v) for u,v in [(0,269),(39,262),(63,274),(57,292),(41,295),(37,281)]],7,'brass')
    ell((s*23,437,1814),(11,9,28),'patina',(0,s*30,0),n=12)
ell((0,434,1828),(16,13,28),'brass',n=18)
part('凸面镜芯',(624,-498,419),'silver')
lathe((0,449,1530),[(0,-5),(207,-5),(207,11),(184,18),(142,29),(79,40),(0,43)],'silver',(90,0,0),n=60)

item('F07','弧形侍奉边柜','柜桌木作','前后半径6400与7000，张角12.9°，瓶与浅盏错视嵌面。','台面前缘齐平，后缘抬高挡盘。铁叶铰链收在外侧，避开侧门。')
arc=Bow(6400,7000,12.9)
part('通长踢脚座',(0,0,-337),'dark')
arc.band(6435,6970,0,83,'dark')
arc.band(6413,6991,83,99,'pear')
arc.band(6411,6998,99,127,'wood')
part('柜框与背板',(0,0,0),'wood')
arc.case(127,873)
d=2*(arc.lim-.014)/3
for s in [-1,1]:
    a=s*d*.5
    arc.band(6499,6948,127,873,'dark',a-.002,a+.002)
    rod(arc.at(6945,s*.073,726),arc.at(6990,s*.073,826),8,'iron')
part('器皿层板',(0,899,339),'wood')
for i in [-1,0,1]:
    arc.band(6514,6932,452,480,'wood',d*(i-.5)+.003,d*(i+.5)-.003)
for j in [-1,0,1]:
    part(['左门扇','中门扇','右门扇'][j+1],(j*398,-702,-377 if j!=0 else -591),'wood')
    arc.leaf((j-.5)*d+.001,(j+.5)*d-.001,130,870,1 if j==1 else -1,j+1)
part('挡边台板',(0,0,780),'wood')
arc.slab(946)
arc.band(6972,6998,946,991,'dark')
arc.band(6972,6998,991,999,'pear')
for s in [-1,1]:
    a,b=sorted((s*.107,s*.112))
    arc.band(6670,6972,946,980,'wood',a,b)

item('F08','六格单列藏书柜','柜桌木作','上部六格，立梃收细线。下部单扇门嵌八向放射章。','炉边成对布置。净格高约358，书册分件，锁面与拉环分开。')
part('承重地柜',(0,0,0),'wood')
box((0,4,64),(874,471,128),'dark',11)
box((0,4,120),(878,472,14),'pear',2)
box((0,216,464),(787,28,674),'dark')
for s in [-1,1]:box((s*386,6,463),(66,430,677),'wood',5)
box((0,0,803),(869,473,45),'wood',6)
box((0,-4,807),(875,474,9),'pear',2)
part('下柜门与锁',(-436,-570,-451),'wood')
box((0,-193,451),(700,39,620),'wood',5)
for z in [175,727]:hinge(347,-219,z,-175)
poly([(-330,413),(-278,413),(-278,496),(-304,523),(-330,496)],-217,7,'iron')
cyl((-304,-222,479),8,4,'ebony',(90,0,0))
pull(-304,-223,446,.62)
part('放射章门芯',(-945,-1090,-735),'pear')
box((0,-217,451),(545,9,501),'dark',3)
seal(Inlay((0,-223,451),534,492),False)
part('槽拼书格背板',(916,1355,106),'dark')
for x in range(-300,301,120):box((x,208,1978),(119,33,2304),'dark',3)
for s in [-1,1]:
    part('左侧立梃' if s<0 else '右侧立梃',(s*790,18,0),'wood')
    box((s*383,0,1978),(57,438,2304),'wood',6)
    box((s*383,-221,1978),(82,35,2304),'dark',5)
    for d in [-1,1]:box((s*383+d*26,-239,1978),(4,5,2210),'pear')
    for z in [870,3094]:
        box((s*383,-221,z),(87,40,65),'wood',4)
        box((s*383,-241,z),(47,6,44),'pear',4)
part('五块搁板',(-760,-1540,270),'wood')
for i in range(1,6):
    z=826+384*i
    box((0,-6,z),(710,396,26),'wood',3)
    box((0,-205,z),(710,14,33),'dark',2)
    box((0,-213,z),(706,4,6),'pear')
part('分层柜檐',(0,0,882),'wood')
for w,d,z,h,mat in [(823,450,3155,50,'wood'),(849,467,3189,18,'pear'),
                     (869,475,3212,28,'dark'),(885,490,3238,24,'wood')]:
    box((0,0,z),(w,d,h),mat,4)

feather(Inlay((0,-226,3155),776,34),28)

item('F09','炉边架脚书案','柜桌木作','厚案面下设深色围牙，板脚腰部内收，前后端做方台。羽边嵌平木面。','案面1600×800，高770。横枨收在案面下，神子与神父同侧并坐朝向壁炉。')
for s in [-1,1]:
    part('左架脚' if s<0 else '右架脚',(s*518,0,-336),'wood')
    x=s*609
    box((x,0,53),(185,670,106),'dark',7)
    for j in [-1,1]:
        y=j*224
        box((x,y,114),(192,232,42),'wood',5)
        v=[(x+a*w,y+b*w,z) for z,w in [(135,87),(169,71),(273,54),(535,51),(581,66),(620,70)] for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        mesh(v,[(i*4+j,i*4+(j+1)%4,i*4+(j+1)%4+4,i*4+j+4)
                for i in range(5) for j in range(4)],'wood')
        box((x,y,613),(155,155,43),'dark',5)
        box((x,y,624),(156,156,8),'pear')
    box((x,0,678),(156,661,96),'wood',5)
part('穿榫横枨与托木',(0,0,0),'dark')
for y in [-241,241]:
    box((0,y,667),(1412,52,100),'dark',3)
    for s in [-1,1]:
        box((s*701,y,675),(16,75,86),'pear',2)
        rod((s*460,y,688),(s*602,y,565),21,'wood',8)
part('四边素木围牙',(-153,-432,272),'wood')
for s in [-1,1]:
    box((0,s*319,677),(1066,45,98),'wood',4)
    box((0,s*342,641),(1063,3,7),'dark')
    box((s*706,0,679),(42,632,94),'wood',4)
part('端木三拼案面',(0,0,709),'wood')
pegged_board(1600,800,769.5)
part('枫木羽边与角章',(0,0,1075),'maple')
for s in [-1,1]:
    for i in range(-32,33):
        x=i*21
        for j,m in [(-1,'pear'),(1,'maple')]:
            mesh([(x+u,s*(348+j*v),770) for u,v in [(-15,0),(-5,13),(6,13),(-4,0)]],[(0,1,2,3)],m)
    for t in [-1,1]:
        x,y=719*s,323*t
        ring((x,y,768),24,2,'pear',n=22)
        cyl((x,y,769),7,2,'maple',n=10)

item('F10','城景八角茶几','柜桌木作','八块城景围牙上承三色木镶台面。下座留八处拱洞，转角立细柱。','跨角980，木面高560，收边高562。拱洞留空，八块围牙按边对缝。')
part('双层八角座',(0,0,-305),'dark')
lathe((0,0,0),[(0,0),(274,0),(274,31),(261,46),(255,73),(0,73)],'dark',n=8)
cyl((0,0,48),265,6,'pear',n=8)
part('八柱拱廊',(0,0,0),'wood')
for i in range(8):
    a=i*pi/4
    x,y=213*sin(a),213*cos(a)
    box((x,y,176),(31,31,207),'wood',3,(0,0,-degrees(a)))
    for z in [92,260]:
        box((x,y,z),(44,44,35),'dark',3,(0,0,-degrees(a)))
    t=a+pi/8
    def point(u,z,r=197):
        return r*sin(t)+u*cos(t),r*cos(t)-u*sin(t),z
    for k in range(10):
        arc=[(67*cos(j*pi/10),209+72*sin(j*pi/10)) for j in (k,k+1)]
        q=arc+[(arc[1][0],322),(arc[0][0],322)]
        mesh([point(u,v,r) for r in (184,210) for u,v in q],
             [(0,1,2,3),(4,5,6,7),(0,1,5,4)],'wood')
        rod(*(point(u,v,210) for u,v in arc),3,'pear',6)
part('台面承托',(0,0,246),'dark')
lathe((0,0,0),[(0,305),(255,305),(271,339),(429,339),(466,355),(466,367),(0,367)],'dark',n=8)
cyl((0,0,374),467,14,'pear',n=8)
part('城景八面围牙',(-154,-489,215),'pear')
for i in range(8):
    a=(i+.5)*pi/4
    def at_r(r):return r*sin(a),-r*cos(a),447
    box(at_r(407),(338,33,137),'wood',3,(0,0,degrees(a)))
    city(Inlay(at_r(424),320,126,-a),i%4)
cyl((0,0,511),477,16,'dark',n=8)
part('八角台面',(0,0,661),'wood')
lathe((0,0,0),[(0,520),(478,520),(490,535),(490,547),(481,560),(0,560)],'wood',n=8)
part('木片与镶线',(0,0,941),'maple')
for r in [257,416,443]:
    tube([(r*cos(a*pi/4),r*sin(a*pi/4),559) for a in range(9)],3,'pear',8)
for i in range(8):
    a=i*pi/4

    for j in [-1,0,1]:
        x0,y0=333*cos(a)-j*87*sin(a),333*sin(a)+j*87*cos(a)
        for k,col in enumerate(['maple','ebony','pear']):
            ang=a+k*2*pi/3
            mesh([(x0+d*cos(ang+u),y0+d*sin(ang+u),560.5) for d,u in [(0,0),(47,0),(47,pi/3),(47,2*pi/3)]],[(0,1,2,3)],col)

cyl((0,0,558),26,4,'pear',n=20)


item('F11','双层木托盘壁架','柜桌木作','双层搁板前缘拼羽带。两端弧撑内收，细铜栏保持器物轮廓完整。','背面靠墙，板面净深约320，铜钩锚入后立柱。')
part('背柱与墙锚',(0,385,0),'dark')
for x in [-558,558]:
    box((x,154,441),(96,52,862),'dark',6)
    box((x,125,443),(62,14,851),'wood',4)
    for z in [109,464,829]:
        cyl((x,113,z),15,14,'patina',(90,0,0),16)
        rod((x,158,z),(x,190,z),8,'iron')
part('双层弧撑',(0,0,-113),'wood')
for x in [-558,558]:
    for z in [0,492]:
        box((x,103,z+103),(66,34,206),'wood',3)
        box((x,-26,z+199),(70,264,34),'dark',3)
        q=[(83,20),(74,70),(46,114),(7,150),(-51,175),(-126,185)]
        for (y,h),(v,k) in zip(q,q[1:]):
            mesh([(x+s,y0,z+h0) for s in [-25,25] for y0,h0 in [(y,h),(v,k),(v,197),(y,197)]],
                 [(0,1,2,3),(4,5,6,7),(0,1,5,4)],'wood')
        tube([(x,y,z+h) for y,h in q],4,'pear',8)
for i,z in enumerate([236,728]):
    part('下托板' if i==0 else '上托板',(-258,-461,-194) if i==0 else (0,0,392),'wood')
    box((0,-31,z),(1472,318,40),'wood',5)
    feather(Inlay((0,-190,z),1361,19),62)
part('护栏与端珠',(200,-574,193),'brass')
for z in [256,748]:
    for x in [-687,0,687]:
        cyl((x,-165,z+39),8,78,'brass',n=14)
        ell((x,-165,z+78),(13,13,13),'gold',n=12)
        if x:
            box((x,-188,z-16),(41,4,30),'bronze',2)
            cyl((x,-189,z-16),7,3,'brass',(90,0,0),n=10)
    rod((-683,-165,z+68),(683,-165,z+68),5.5,'gold',12)
# 供壁挂件单独替换和制作。F06 中只保留一个装配实例。
mirror=catalog['F06']['parts'][-3:]
item('F21','卷叶铜框凸面镜','梳理','圆镜内缘收窄金圈，铜叶沿外圈点缀。顶饰成对回卷，中央起一束叶。','与 F06 共用镜件，取材凡艾克 NG186，中心挂高1530。')
for q,offset in zip(mirror,[(0,245,0),(0,-110,0),(0,-600,0)]):
    part(q['name'],offset,q['mat'])
    for verts,faces,m in q['pieces']:mesh(verts-[0,450.5,1251],faces,m)

