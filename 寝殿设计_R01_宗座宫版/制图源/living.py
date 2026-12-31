"""宗座宫座具与壁挂，毫米。F13 箱座和石蓝长垫按原榻半径放样。"""
from draft import *
from math import pi, sin, cos, tau, radians, degrees, atan2, hypot

def pin(x,y,z,r):
    cyl((x,y,z),r,8,'patina',(90,0,0),n=14)
    ell((x,y-5,z),(r*.64,4,r*.64),'brass',n=10)

def lowleg(x,y,h,w):
    profile=[(0,0),(.37,0),(.43,.07),(.4,.16),(.34,.2),(.32,.56),(.42,.61),(.41,.68),(.32,.71),(0,.71)]
    lathe((x,y,0),[(r*w,z*h) for r,z in profile],'wood',n=12)
    box((x,y,.848*h),(w,w,.304*h),'dark',4)
    for z in [.13,.64]:cyl((x,y,z*h),w*.439,6,'pear',n=12)

def fringe(w,d,z,h):
    # 织带下挂分束金穗，长度错开。后沿在椅背前收口。
    for j in range(4):
        a=pi*j/2
        side,off=(w,d) if j%2==0 else (d,w)
        n=int(side/14)
        def pt(u,v,b):return u*cos(a)+v*sin(a),u*sin(a)-v*cos(a),b
        box(pt(0,off/2,z+4),(side,7,10),'silk',2,(0,0,90*j))
        for i in range(n):
            x=side*((i+.5)/n-.5)
            end=z-h+(i%3)*1.6
            mesh([pt(x+u,off/2+v,b) for u,v,b in [(-4,0,z),(4,0,z),(6,2,end),(-5,2,end)]],
                 [(0,1,2,3)],'gold' if i%2 else 'silk')
            rod(pt(x,off/2+3,z),pt(x+1,off/2+4,end+4),1.4,'maple',5)

def sqval(t,k=.33):
    return (1 if t>=0 else -1)*abs(t)**k


def cushion(w,d,h,xyz,mat,trim='gold'):
    def edge(t,z,s):
        return xyz(s*w/2*sqval(cos(t)),s*d/2*sqval(sin(t)),z)
    N=48
    sections=[(-h*.5,.77),(-h*.418,.936),(-h*.285,.988),(0,1),(.245*h,.989),
              (.375*h,.955),(.46*h,.87),(.5*h,.682)]
    v=[edge(i*tau/N,z,scale) for z,scale in sections for i in range(N)]
    f=[(k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i) for k in range(len(sections)-1) for i in range(N)]
    top=(len(sections)-1)*N
    f.extend([(i,(i+1)%N,len(v)) for i in range(N)])
    f.extend([(i+top,(i+1)%N+top,len(v)+1) for i in range(N)])
    mesh(v+[xyz(0,0,-.5*h),xyz(0,0,.5*h)],f,mat)
    for z in [-.29*h,.285*h]:
        tube([edge(t*tau/N,z,.983) for t in range(N+1)],3.5,trim,7)


def frame(w,d,h,t):
    box((0,0,h-t/2),(w,d,t),'dark',8)
    for z in [h-t+9,h-7]:box((0,0,z),(w+3,d+3,5),'pear',2)
    box((0,-d/2-2,h-t/2),(w*.76,5,t*.487),'wood',2)
    if t>40:pin(0,-d/2-6,h-t/2,t*.115)


item('F12','金穗梳理软凳','座具','四根收腰木腿用低横枨连成一圈。茜红绒垫外沿绕一圈窄织带和短穗。','约480×421，高453。凳脚收在垫边以内，四角榫眼避开长短枨交口。')
part('束腰脚与横枨',(0,0,-211),'wood')
for x in [-182,182]:
    for y in [-148,148]:lowleg(x,y,318,52)
    box((x,0,96),(25,282,32),'wood',3)
for y in [-148,148]:
    box((0,y,107),(351,23,33),'wood',3)
part('浅裙与端销',(0,0,0),'wood')
for s in [-1,1]:
    box((0,s*148,271),(320,37,89),'wood',4)
    box((182*s,0,271),(37,248,89),'wood',4)
    for x in [-182,182]:pin(x,s*174,257,5)
part('座板',(0,0,183),'dark')
frame(464,400,351,33)
part('金绦与短穗',(-115,-375,273),'silk')
fringe(468,408,340,53)
part('茜红活动垫',(0,0,501),'madder')
cushion(480,420,102,lambda x,y,z:(x,y,z+402),'madder','silk')

limit=radians(14);oy=(6140*cos(limit)+7000)/2
def at(a,r,z):return r*sin(a),r*cos(a)-oy,z
def plank(a,b,r0,r1,z0,z1,m):
    n=max(2,int(degrees(b-a)*1.5)+1)
    v=[at(a+(b-a)*j/n,r,z) for j in range(n+1) for r,z in [(r0,z0),(r1,z0),(r1,z1),(r0,z1)]]
    faces=[(0,1,2,3),(n*4+3,n*4+2,n*4+1,n*4)]
    for i in range(n):
        for k in range(4):
            x=i*4+k;y=i*4+(k+1)%4
            faces.append((x,x+4,y+4,y))
    mesh(v,faces,m)
def bead(a,b,r,z,thick=4,mat='wood'):
    n=max(2,int(degrees(b-a)*1.5)+1)
    tube([at(a+(b-a)*j/n,r,z) for j in range(n+1)],thick,mat,8)

item('F13','石蓝弧形箱座长凳','座具','半径6140至7000，张角28°。实木分格低背配整条石蓝垫，花鸟靠枕另配。','长垫可取下。三扇箱盖各由一对同轴合页承托，围板低于坐面。')
part('双层弧脚座',(0,0,-578),'dark')
plank(-limit,limit,6140,7000,0,59,'dark')
plank(-limit,limit,6145,6995,59,72,'wood')
part('弧形箱座与隔板',(0,0,0),'wood')
plank(-.227,.227,6168,6212,72,333,'wood')
plank(-.227,.227,6912,6976,72,333,'dark')
for i in [-1,1]:
    plank(i*.076-.003,i*.076+.003,6212,6912,72,333,'wood')
for i in range(6):
    a=(i-2.5)*.0755
    for da,r0,r1,l,h,m in [(.034,6154,6168,94,310,'dark'),(.031,6149,6154,112,293,'wood'),
                          (.027,6146,6149,131,275,'dark'),(.026,6144,6146,138,268,'wood')]:
        plank(a-da,a+da,r0,r1,l,h,m)
part('实木格背',(0,826,647),'wood')
plank(-.241,.241,6908,6976,333,487,'wood')
for i in range(9):
    a=(i-4)*.053
    plank(a-.0265,a+.0265,6906,6976,487,1032,'wood')
    plank(a-.022,a+.022,6890,6906,509,1008,'dark')
    plank(a-.019,a+.019,6883,6890,539,977,'wood')
    for t in [a-.024,a+.024]:plank(t-.002,t+.002,6876,6906,483,1032,'wood')
part('分层压顶',(0,721,1265),'dark')
plank(-limit,limit,6874,6996,1029,1061,'wood')
plank(-limit,limit,6855,7000,1061,1086,'dark')
bead(-limit,limit,6855,1068,3,'pear')
for i in [-1,1]:
    part('左封板' if i<0 else '右封板',(i*841,-202,225),'wood')
    a,b=sorted((i*.227,i*.243))
    plank(a,b,6153,6977,72,362,'wood')
    plank(a,b,6148,6994,362,397,'dark')
    plank(a,b,6142,6182,93,333,'dark')
    plank(a+.003,b-.003,6140,6142,123,303,'wood')
part('三扇箱盖与合页',(0,-925,-381),'wood')
for j in [-1,0,1]:
    a=j*.151
    plank(a-.075,a+.075,6143,6857,333,377,'wood')
    # 两片合页绕同一条弦转动
    for q in [-1,1]:
        t=a+q*.044
        x,y,z=at(t,6841,377)
        box((x-47*sin(a),y-47*cos(a),z),(27,94,4),'patina',1,(0,0,-degrees(a)))
        rod((x-20*cos(a),y+20*sin(a),z),(x+20*cos(a),y-20*sin(a),z),5,'brass')
part('整条石蓝垫',(0,-309,1753),'slate')
# 长垫端头收圆，中段沿弧面等宽，保持前缘连续。
rows=[(-51,282,.217),(-44,324,.221),(-24,348,.224),(0,352,.226),
      (30,347,.225),(45,330,.222),(54,301,.218)]
def contour(d,a,z):
    return [at(i*a/26,6502-d,428+z) for i in range(-26,27)]+[at(a,6502+d,428+z)]+[at(i*a/26,6502+d,428+z) for i in range(25,-27,-1)]
v=[p for z,d,a in rows for p in contour(d,a,z)]
n=106
f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n) for j in range(len(rows)-1)]
for end in (0,n*(len(rows)-1)):
    f.extend([(end+i,end+i+1,end+n-2-i,end+n-1-i) for i in range(52)])
mesh(v,f,'slate')
for z,d,a in [rows[2],rows[4]]:
    q=contour(d,a,z)
    tube(q+q[:1],3.2,'fawn',6)

def trestle_ends(x,y,h):
    for s in [-1,1]:
        for j in [-1,1]:
            xx,yy=s*x,j*y
            box((xx,yy,h/2),(54,54,h),'wood',6)
            box((xx,yy,23),(61,61,46),'dark',4)
            box((xx,yy,55),(60,60,10),'pear',2)
            box((xx,yy,h-29),(58,58,52),'dark',4)
        box((s*x,0,153),(24,2*y-48,61),'wood',4)
    box((0,0,147),(2*x,40,47),'wood',3)


def finial(x,y,z,r):
    lathe((x,y,z),[(k*r,h*r) for k,h in [(0,0),(.97,0),(.97,.3),(.61,.52),(.9,1.1),(.75,1.6),(.27,2.2),(0,2.5)]],'dark',n=14)
    cyl((x,y,z+r*.36),r*.94,4,'pear',n=14)

item('F14','起居高背扶手椅','座具','取箱座长凳的分格木背，侧臂内收，两端滚圆。活垫用同组石蓝织物。','座高470。两侧留透空，手握处高约660，背板由后嵌入。')
part('方腿与横档',(0,0,-464),'wood')
trestle_ends(312,271,266)
part('榫接底架',(0,0,0),'dark')
frame(731,654,365,99)
part('石蓝活动垫',(0,-732,-219),'slate')
cushion(582,555,105,lambda x,y,z:(x,y-43,z+417.5),'slate','fawn')
part('立梃与背架',(0,448,577),'wood')
for i in [-1,1]:
    box((i*320,291,770),(52,54,810),'wood',5)
    finial(320*i,291,1175,22)
for z in [421,1129]:box((0,291,z),(589,41,90),'wood',4)
box((0,290,1156),(594,50,21),'dark',3)
part('双格椅背',(0,1038,903),'wood')
for s in [-1,1]:
    x=s*146
    box((x,288,775),(292,30,619),'dark',3)
    box((x,267,775),(253,14,574),'wood',3)
    box((x,258,775),(221,5,544),'dark',2)
    box((x,254,775),(210,4,535),'wood',2)
for j in [-1,1]:
    part('左扶手' if j<0 else '右扶手',(j*601,-50,341),'wood')
    x=320*j
    box((x,-273,489),(53,53,248),'wood',4)
    box((x,-273,595),(65,68,36),'dark',5)
    rod((x,-304,634),(x,270,634),34,'wood',16)
    box((x,-15,609),(56,560,17),'dark',4)
    cyl((x,-312,634),28,14,'pear',(90,0,0))
    pin(x,-319,634,14)
    for y in [-225,211]:
        rod((x,y,607),(x,y*.52,482),12,'wood')
    box((x,-10,465),(19,512,32),'wood',4)

item('F15','起居脚凳','座具','石蓝绒垫下收两片透弧板脚，方榫横枨贯穿。短围边只走一道梨木。','620×428，最高310。板脚缩进软垫，横枨两端楔紧。')
part('透弧板脚',(0,0,-212),'wood')
for x in [-229,229]:
    for s in [-1,1]:
        box((x,s*123,73),(49,67,146),'wood',4)
        box((x,s*123,16),(54,72,32),'dark',3)
    for j in range(12):
        a,b=[pi*i/12 for i in (j,j+1)]
        q=[(91*cos(t),31+65*sin(t)) for t in (a,b)]
        mesh([(x+u,v,z) for u in (-21,21) for v,z in q+[(q[-1][0],147),(q[0][0],147)]],
             [(0,1,2,3),(4,5,6,7),(0,1,5,4)],'wood')
part('贯穿枨与端楔',(366,-238,-65),'wood')
box((0,0,120),(571,34,37),'dark',3)
for x in [-265,265]:
    poly([(x-5,79),(x+4,79),(x+10,147),(x-7,147)],0,25,'pear')
part('腰框',(0,0,0),'dark')
frame(584,390,211,64)
part('石蓝绒凳面',(0,0,244),'slate')
cushion(620,428,99,lambda x,y,z:(x,y,z+260.5),'slate','fawn')

item('F16','神子高背书案椅','座具','高靠背三道通拱随中脊升起，后柱收木芽。深红丝绒座下露短金穗。','座高455。后柱穿榫，无扶手。椅背中央拱高于两侧，镂空处保留透光。')
part('方腿与穿榫横档',(0,0,-297),'wood')
trestle_ends(196,197,311)
part('座面边框',(0,0,0),'dark')
frame(459,455,367,56)
part('活动丝绒坐垫',(-248,-390,394),'velvet')
cushion(451,403,88,lambda x,y,z:(x,y-25,z+411),'velvet','silk')
part('织金穗边',(-223,-428,182),'silk')
fringe(462,460,356,52)
part('后立柱与顶枋',(261,384,275),'wood')
for j in [-1,1]:
    x=193*j
    box((x,203,681),(49,49,628),'wood',4)
    finial(x,203,995,24.4)
    box((x,177,707),(6,4,513),'pear',1)
    a=(j*175,203,887);b=(0,203,1015)
    rod(a,b,24,'wood',8)
    rod((j*175,183,888),(0,183,1016),3,'pear',8)
box((0,203,511),(342,39,39),'dark',4)
part('三拱透雕芯',(118,-271,667),'wood')
for j in [-1,1]:
    x=j*56
    box((x,203,674),(22,31,310),'wood',3)
for j in [-1,0,1]:
    x=j*112
    crown=957 if j==0 else 896
    for s in [-1,1]:
        pts=[(x+s*u,203,v) for u,v in [(56,782),(55,817),(48,842),(32,crown-31),(0,crown)]]
        tube(pts,11,'wood',8)
        tube([(x0,193,z) for x0,_,z in pts],2,'pear',6)
for s in [-1,1]:
    tube([(s*106,203,890),(s*74,203,887),(s*44,203,906),(s*39,203,935),(s*58,203,955)],10,'wood',8)
box((0,203,1015),(35,42,35),'wood',2,(0,45,0))
rod((0,203,951),(0,203,1014),11,'dark')
pin(0,190,982,15)


item('F17','神父交叉折椅','座具','交错胡桃木弯肋配圆扶手，铜轴盘收小，边肋嵌梨木。靠背板与薄垫可取下。','展开外廓约640×492×818。实物有后改。靠背与薄垫为选配，枢转另验。')
def rib(s,y,j):
    # 同组肋共用切线连续的 S 曲线，轴心高267。前后边肋较宽。
    points=[]
    for i in range(-12,13):
        t=i/12
        z=267+t*(366 if t>=0 else 229)
        x=-s*(261 if t>=0 else 213)*sin(t*pi*.48)
        points.append((x,z))
    w=23 if j in [0,5] else 16
    vv=[]
    for i,(x,z) in enumerate(points):
        a,b=points[max(0,i-1)];c,d=points[min(24,i+1)]
        v=hypot(c-a,d-b)
        for sign,depth in [(-1,-13),(1,-13),(1,13),(-1,13)]:
            vv.append((x+sign*w*(d-b)/v,y+depth,z-sign*w*(c-a)/v))
    mesh(vv,[(4*i+k,4*i+(k+1)%4,4*i+(k+1)%4+4,4*i+k+4) for i in range(24) for k in range(4)]
         +[(0,1,2,3),(96,97,98,99)],'wood')
    if j in [0,5]:
        tube([(x,y-14,z) for x,z in points],2.2,'pear',6)
for s in [-1,1]:
    part('左起弯肋与脚板' if s<0 else '右起弯肋与脚板',(s*416,0,-318),'wood')
    box((s*213,7,24),(76,445,48),'dark',6)
    pin(s*213,-217,24,14)
    for j in range(6):rib(s,-190+j*70+(35 if s==1 else 0),j)
part('弧座与横销',(0,0,0),'wood')
for j in range(12):
    y=-190+j*35
    q=[(32*i,390+1.36*i*i) for i in range(-5,6)]
    v=[(x,y+b,z+h) for x,z in q for b,h in [(-13,0),(13,0),(13,20),(-13,20)]]
    mesh(v,[(4*i+k,4*i+(k+1)%4,4*i+(k+1)%4+4,4*i+k+4) for i in range(10) for k in range(4)],'wood')
for s in [-1,1]:rod((s*165,-214,429),(s*165,212,429),9,'patina')
part('中穿轴与花盘',(-75,-544,-103),'patina')
cyl((0,0,267),15,444,'iron',(90,0,0),n=18)
cyl((0,-218,267),54,23,'dark',(90,0,0),n=32)
ring((0,-231,267),45,4,'brass',(90,0,0),n=24)
for i in range(8):
    a=tau*i/8
    ell((26*sin(a),-232,267+26*cos(a)),(6,4,13),'brass',(0,degrees(a),0),n=10)
pin(0,-237,267,14)
part('圆木扶手与铜帽',(0,281,309),'wood')
for s in [-1,1]:
    x=s*262
    rod((x,-224,643),(x,221,643),46,'wood',24)
    for y in [-204,-39,126,201]:ring((x,y,643),46,3,'pear',(90,0,0),24)
    cyl((x,-228,643),40,9,'dark',(90,0,0))
    ring((x,-232,643),28,4,'brass',(90,0,0),24)
    pin(x,-235,643,13)
part('选配低背板',(0,186,658),'wood')
box((0,221,741),(640,48,113),'wood',8)
box((0,219,807),(631,49,22),'dark',3)
for i in [-1,1]:
    box((i*262,212,676),(43,42,89),'dark',4)
    box((0,195,741+i*37),(572,5,6),'pear')
for i in range(-11,12):
    x=i*24
    for s,m in [(-1,'pear'),(1,'maple')]:
        poly([(x-14,741),(x-3,741+s*17),(x+10,741+s*17),(x,741)],194,4,m)
part('选配薄垫',(0,-197,465),'madder')
cushion(333,387,46,lambda x,y,z:(x,y,432+z+.00130*x*x),'madder','silk')

item('F18','壁挂礼服架备选','柜桌木作','木背板嵌一列窄羽边，双托臂托木杆。下方两枚铜叶承腰带钩。','不占地。挂装时以背板背面贴墙，避让衣柜门扇与衣物垂下范围。')
part('羽纹背板与墙锚',(0,0,0),'wood')
box((0,96,443),(856,36,211),'dark',9)
box((0,74,444),(817,14,181),'wood',4)
for z in (380,517):box((0,65,z),(770,4,5),'pear')
for i in range(-10,11):
    x=i*28
    for s,m in [(-1,'pear'),(1,'maple')]:
        poly([(x-14,450),(x,450+s*20),(x+14,450+s*20),(x,450)],66,3,m)
for x in [-368,368]:
    for z in [396,496]:pin(x,62,z,10)
part('铜托臂',(0,-212,177),'brass')
for x in [-304,304]:
    rod((x,70,474),(x,-84,474),11,'brass')
    tube([(x,69,394),(x,18,400),(x,-62,474)],10,'brass')
    cyl((x,-84,474),26,44,'patina',(0,90,0),16)
part('木杆与端帽',(0,-260,387),'wood')
rod((-352,-86,474),(352,-86,474),17,'wood',20)
for i in [-1,1]:
    ell((i*354,-86,474),(23,24,24),'brass',n=12)
part('叶形锚片',(-65,-389,-120),'patina')
for s in [-1,1]:
    x=s*343
    poly([(x-27,371),(x,351),(x+27,371),(x+19,436),(x,464),(x-19,436)],62,11,'patina')
    for j in [-1,1]:
        for z in [393,413,433]:
            rod((x,55,z-10),(x+14*j,55,z),2,'brass',6)
    rod((x,55,381),(x,55,450),3,'brass',6)
    pin(x,55,372,8)
part('曲柄腰带钩',(294,-242,-331),'patina')
for i in [-1,1]:
    x=i*343
    cyl((x,3,4.5),8,9,'patina',n=10)
    tube([(x,55,372),(x,52,239),(x,47,48),(x,34,13),(x,3,9),(x,-20,24),(x,-29,73)],9,'patina')
    ell((x,-29,76),(12,12,18),'brass',n=12)
