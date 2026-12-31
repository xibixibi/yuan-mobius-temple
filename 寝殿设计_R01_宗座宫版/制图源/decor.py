"""R01 宗座宫版装饰与织物分解。原剧情件采用局部正交示意，实际以已有锚点和交互为准。"""
from draft import *
from math import sin, cos, pi, sqrt, copysign, exp

def sheet(f,nu=32,nv=18,mat=None):
    vertices=[f(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]
    mesh(vertices,[(a,a+1,a+nu+2,a+nu+1) for j in range(nv) for i in range(nu) for a in [j*(nu+1)+i]],mat)

def frame(x,y,z,w,h,r,col):
    tube([(x+i*w/2,y,z+j*h/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))],r,col)

def disk(x,y,z,r,col):
    cyl((x,y,z),r,4,col,(90,0,0),n=36)

def flame(x,y,z,r):
    pts=[(x+a*r,z+b*r) for a,b in [(0,-.8),(-.47,-.52),(-.56,-.14),(-.33,.30),(-.29,-.06),(-.13,.02),(.03,.46),(-.17,.99),(.27,.64),(.51,.20),(.57,-.19),(.39,-.62)]]
    mesh([(x,y,z-r*.40)]+[(a,y,b) for a,b in pts],[(0,i+1,(i+1)%len(pts)+1) for i in range(len(pts))],"white")
    tube([(a,y-2,b) for a,b in pts+[pts[0]]],r*.026,"ochre")

def rail(w,z):
    rod((-w/2,0,z),(w/2,0,z),15,"wood")
    for s in (-1,1):
        lathe((s*w/2,0,z),[(0,0),(22,0),(23,8),(14,13),(24,22),(19,31),(0,39)],"patina",(0,s*90,0),12)
    for j in range(9):
        ring((w*.108*(j-4),0,z-16),23,3.4,"patina",(0,90,0),16)

def twig(x,y,z,k=1,sign=1):
    def p(dx,dz):
        return x+sign*k*dx,y,z+k*dz
    tube([p(i, .18*i+.00068*i*i) for i in range(0,521,20)],k*4.52,"ochre",6)
    for j in range(8):
        a=34+j*61
        b=.18*a+.00068*a*a
        s=1 if j%2==0 else -1
        tube([p(a,b),p(a+36,b+47*s),p(a+60,b+86*s)],k*2.3,"ochre",6)
        for u,v in [(18,26),(42,52)]:
            mesh([p(a+u+dx,b+s*(v+dz)) for dx,dz in [(0,0),(-25,11),(-33,36),(-8,24)]],[(0,1,2,3)],"sage")
            mesh([p(a+u+dx,b+s*(v+dz)) for dx,dz in [(0,0),(4,21),(34,32),(26,4)]],[(0,1,2,3)],"silk")
        cyl(p(a+60,b+86*s),8*k,2.3,"ivory",(90,0,0),n=9)

def wildflower(x,y,z,r,col):
    # T04 千花地景中的五瓣野花。花叶只占据织纹色层。
    for j in range(5):
        a=j*pi*.4
        mesh([(x+r*(u*cos(a)-v*sin(a)),y,z+r*(u*sin(a)+v*cos(a))) for u,v in
              [(.12,0),(.53,.28),(.87,.21),(1,0),(.87,-.21),(.53,-.28)]],[tuple(range(6))],col)
    cyl((x,y-2,z),r*.20,3,"ochre",(90,0,0),n=7)

def fruit(place,r):
    # T01 拆分石榴轮廓和金籽，以金丝衬出绒地。
    tube([place(r*cos(i*pi/16),r*1.14*sin(i*pi/16)) for i in range(33)],r*.071,"silk",6)
    tube([place(r*x,r*y) for x,y in [(-.28,1.06),(-.51,1.5),(-.13,1.34),(0,1.62),(.13,1.34),(.51,1.5),(.28,1.06)]],r*.05,"silk",6)
    tube([place(0,-r*1.14),place(0,r*1.12)],r*.052,"silk",6)
    for sign in [-1,1]:
        for x,y in [(.27,.58),(.27,.04),(.27,-.5),(.62,.26),(.62,-.24)]:
            mesh([place(r*(sign*x+dx),r*(y+dy)) for dx,dy in [(0,.2),(.13,0),(0,-.21),(-.13,0)]],[(0,1,2,3)],"silk")

def birdpanel(panel):
    # T02 靠枕图样沿鼓面延伸。中心树和牵枝共用一条经向中线。
    def at(x,y):
        return np.add(panel(x*1.15,y*1.02),(0,-2,0))
    def shape(pts,color):
        mesh([np.add(at(x,y),(0,{"dark":-3.6,"silk":-2.4,"sage":-1.8}.get(color,0),0)) for x,y in pts],[tuple(range(len(pts)))],color)
    def line(pts,w=2.42,c='gold'):
        tube([at(x,y) for x,y in pts],w,c,6)
    line([(0,-115),(0,119)],3.7)
    for s in [-1,1]:
        line([(0,-98),(43*s,-60),(122*s,-50),(147*s,-28)])
        line([(0,42),(34*s,69),(101*s,74),(128*s,91)])
        line([(50*s,-20),(54*s,-58)],2.6)
        line([(71*s,-26),(74*s,-56)],2.6)
        for x,y in [(0,105),(127*s,90),(102*s,-114)]:
            shape([(x+dx,y+dy) for dx,dy in [(-23,26),(-8,33),(0,47),(8,33),(23,26),(17,3),(0,-4),(-17,3)]],"madder")
        shape([(s*x,y) for x,y in [(19,31),(24,54),(47,59),(56,24),(96,14),(86,-18),(64,-32),(29,-22)]],"ivory")
        shape([(s*x,y) for x,y in [(76,-16),(94,20),(151,-66),(127,-48),(130,-74)]],"ivory")
        shape([(s*x,y) for x,y in [(36,50),(6,42),(24,38)]],"silk")
        shape([(s*x,y) for x,y in [(24,47),(34,52),(39,46),(34,41)]],"dark")
        shape([(s*x,y) for x,y in [(34,7),(78,18),(112,20),(80,-9),(58,-12)]],"sage")
        line([(42*s,1),(64*s,1),(97*s,15)],1.7)
        for i in range(3):
            line([(88*s,4-i*7),(s*(143-i*10),-53-i*7)],1.47,'ochre')
        line([(149*s,-35),(155*s,1),(140*s,38),(122*s,68)],1.65)

        line([(0,-61),(20*s,-84),(89*s,-89),(102*s,-114)])
        for x,y in [(18,56),(58,71),(94,76),(18,-81),(55,-59)]:
            shape([(s*(x+dx),y+dy) for dx,dy in [(0,0),(7,14),(29,23),(19,6)]],"sage")

item("D01","床头白焰横帷","墙饰","石蓝窄横帷，中心白焰，左右两股灰绿折枝贴边上扬。","对齐床架中线，原有床头交互不变。绣线随底布起伏。")
part("胡桃木横杆",(0,0,388),"wood")
rail(1750,588)
part("石蓝横帷",(0,0,0),"slate")
def banner(x,z):
    return x,-17+6*sin(x*.044+.3*z/500),z+4*cos(x*.019)*(1-z/560)
sheet(lambda u,v:banner(1700*(u-.5),18+542*v),82,6)
for i in [-1,1]:
    tube([banner(i*825,33+514*k/8) for k in range(9)],4,"silk",6)
for z in [38,536]:
    tube([banner(1634*(k/80-.5),z) for k in range(81)],4,"silk",6)
part("灰绿草木绣层",(0,-86,-760),"sage")
for s in [-1,1]:
    twig(s*117,-27,125,1.07,s)
    for k in range(4):
        wildflower(s*759,-29,105+k*116,23,"ochre")
part("短放射光轮",(792,-44,358),"silk")
for j in range(29):
    t=pi*2*j/29
    d=178-(j%2)*24
    rod((126*cos(t),-30,303+126*sin(t)),(d*cos(t),-30,303+d*sin(t)),3.2,"silk",6)
part("白焰刺绣",(-757,-73,358),"ivory")
flame(0,-33,307,134)

item("D02","山谷果林横挂毯","墙饰","两侧果树衬出连续山野，溪流从远处折向近景，边框绕一圈小花。","各组为 T04 织纹色层。单幅贴合墙弧，垂边避开下方靠枕。")
part("横杆与铜环",(0,0,606),"wood")
rail(3060,1690)
part("挂毯底与阔边",(0,0,0),"wool")
box((0,-23,824),(3000,14,1640),"green",6)
for w,h in [(2960,1600),(2690,1340),(2650,1300)]:
    frame(0,-35,824,w,h,5,"silk")
for s in [-1,1]:
    for j in range(25):
        x=(j-12)*112
        wildflower(x,-39,824+s*731,37,"ivory" if j%2 else "rose")
    for j in range(11):
        wildflower(1410*s,-39,824+(j-5)*120,34,"ochre")
part("远山与柏树",(0,0,-1662),"slate")
box((0,-36,824),(2624,4,1268),"linen")
def hills(pts,y,col):
    for (x0,h0),(x1,h1) in zip(pts,pts[1:]):
        poly([(x0,196),(x1,196),(x1,h1),(x0,h0)],y,2.8,col)
hills([(-1310,1084),(-760,984),(-590,1134),(-413,1096),(-205,1234),(123,1110),(365,1149),(519,1054),(903,1216),(1310,961)],-41,"slate")
hills([(-1310,1074),(-470,937),(68,1024),(221,946),(650,1078),(1310,971)],-46,"sage")
hills([(-1310,610),(-799,812),(-302,879),(40,764),(343,884),(925,965),(1310,1010)],-51,"ochre")
for x,z in [(-419,863),(420,864),(537,854),(800,938),(-698,792)]:
    for i in [-1,1]:
        q=x+i*22
        h=168+i*33
        poly([(q-18,z+3),(q-25,z+h*.36),(q,z+h),(q+24,z+h*.36),(q+13,z+5)],-56,3,"green")
part("草坡与溪流",(0,0,-2780),"sage")
hills([(-1310,642),(-727,536),(-186,703),(216,648),(854,795),(1310,706)],-60,"sage")
stream=[(-274,335,154),(123,494,85),(228,582,55),(88,668,31),(-208,731,21),(-16,771,5)]
mesh([(x+s*w,-65,z) for x,z,w in stream for s in [-1,1]],[(i,i+1,i+3,i+2) for i in range(0,10,2)],"glass")
for x,z,w in stream[1:-1]:
    rod((x-.5*w,-69,z),(x+.5*w,-69,z),3,"ivory",6)

part("前景果树与花草",(0,0,-3955),"green")
for side in [-1,1]:
    for j in [0,1]:
        x=side*(714+406*j)
        z=442-j*55
        h=1230+j*46
        poly([(x-53,z),(x+54,z),(x+13,h-60),(x-27,h-60)],-72,2.9,"brown")
        for k in range(6):
            a=k*2.4
            xx=x+136*sin(a)
            zz=h+44*cos(a*2)-j*8
            rod((x,-77,h-194),(xx,-77,zz),11,"brown",6)
            ell((xx,-84-k,zz),(124,4,109),"green" if k%2 else "sage",n=10)
            for i in [1,2,3]:
                cyl((xx+58*cos(2.094*i),-103,zz+55*sin(2.094*i)),17,4,"rose" if side<0 else "ochre",(90,0,0),n=8)
hills([(-1310,426),(-520,385),(0,287),(518,380),(1310,511)],-109,"green")
for j in range(34):
    x=-1262+76*j
    z=221+55*sin(j*2.6)**2
    rod((x,-113,z),(x-9,-113,z+84),3.5,"sage",5)
    wildflower(x-9,-116,z+87,24,["ivory","rose","ochre"][j%3])
    mesh([(x+u,-116,z+v) for u,v in [(0,25),(8,48),(31,55),(20,34)]],[(0,1,2,3)],"sage")

item("D03","私祷小三联画","墙饰","双翼收成掌宽，胡桃木细框内绘灰蓝远山和两株柏树。","中心留白焰，未写入文字与人物。两侧独立铰链可合拢。")
def niche(x,y,b,w,h,t,col):
    r=w*.5
    poly([(x-r,b),(x+r,b)]+[(x+r*cos(pi*i/24),b+h-r+r*sin(pi*i/24)) for i in range(25)],y,t,col)
for j in [0,-1,1]:
    part(["中扇橡木胎","右翼橡木胎","左翼橡木胎"][j],(j*189,0,0),"oak")
    x=j*245
    w=160 if j else 324
    box((x,0,210),(w,21,420),bevel=4.1)
    box((x,-11,210),(w-9,5,406),"dark",1.5)
    frame(x,-14,210,w-17,398,2.4,"pear")
    frame(x,-14,210,w-29,386,1.2,"maple")
    niche(x,-15,33,w-44,348,3,"silk")
    niche(x,-18,38,w-54,338,2,"slate")
    q=(w-54)/2
    poly([(x-q,38),(x+q,38),(x+q,166+j*38),(x,199-j*26),(x-q,141-j*27)],-21,2,"sage")
    poly([(x-q,38),(x+q,38),(x+q,97-j*26),(x,131+j*13),(x-q,119+j*12)],-24,2,"ochre")
    if j:
        for dx in [-1,1]:
            ell((x+dx*16,-26,181+dx*16),(9,1.5,74+dx*16),"green",n=12)
    else:
        disk(x,-24,242,60,"ochre")
        flame(x,-28,245,42)
    for h in [22,398]:
        rod((x-w*.39,-17,h),(x+w*.39,-17,h),1.1,"maple",6)
part("小铜铰链",(0,0,-393),"patina")
for j in [-1,1]:
    for z in [64,332]:
        x=164*j
        for side in [-1,1]:
            box((x+side*12,-17,z),(21,4,15),bevel=1.4)
            for q in [-1,1]:cyl((x+side*17,-19,z+q*3.8),1.44,2,"brass",(90,0,0),n=8)
        cyl((x,-19,z),3.8,32)

item("D04","壁挂礼服","更衣","灰白宽袖袍外覆旧茜红弧摆，石蓝披肩合于旧铜扣。","衣架按肩线塑形，宽袖与袍身分裁，衣摆保留自然落差。")
part("胡桃木挂架",(0,0,350),"wood")
tube([(-276,0,1248),(-79,0,1337),(0,0,1361),(79,0,1337),(276,0,1248)],18)
tube([(0,0,1360),(0,0,1419),(24,0,1445),(54,0,1450),(72,0,1430),(74,0,1403)],7,"patina")
def gown(u,v):
    return ((u-.5)*(798-341*v),-27-42*sin(pi*v)+19*sin(15*pi*u+v),11+1322*v+10*cos(6*pi*u)-80*v**7*(2*u-1)**2)
part("袍身",(0,0,0),"ivory")
sheet(gown,64,28)
for s in [-1,1]:
    part("左袖" if s<0 else "右袖",(s*415,0,0),"linen")
    def sleeve(u,v):
        return (s*(422-231*v+(u-.5)*(318-146*v)),-23+23*cos(7*pi*u)+9*v,634+608*v+125*(u-.5))
    sheet(sleeve,36,18)
    tube([sleeve(i/36,.072) for i in range(37)],11,"silk")
def mantle(u,v):
    t=2*u-1
    return (t*(268-76*v+124*sin(pi*v)**2), -110-17*sin(12*pi*u+v*1.47)-18*sin(pi*v),
            184+1139*v+202*t*t*(1-v)**6-96*t*t*v**6)
part("旧茜红罩衣",(0,-706,-413),"madder")
sheet(mantle,68,32)
for u in [.025,.975]:
    tube([mantle(u,j/32) for j in range(33)],5,"silk",6)
for v in [.023,.045]:
    tube([mantle(j/68,v) for j in range(69)],5,"silk",6)
part("石蓝披肩",(0,0,778),"slate")
for s in [-1,1]:
    def cope(u,v):
        return (s*(u*(335-43*v)+6),-168-9*cos(5*pi*u)+13*v,
                1107+165*v+v*91*sin(pi*u)-(1-v)*158*u-22*u**3)
    sheet(cope,27,12)
    for v in [.06,.941]:
        tube([cope(i/27,v) for i in range(28)],7,"silk",6)
    for j in range(3):
        x,y,z=cope(.26+.28*j,.5)
        tube([(x+i,-183,z+j) for i,j in [(-23,-13),(0,13),(23,-13)]],4,"silk",6)
part("襟边与扣饰",(568,0,0),"silk")
sheet(lambda u,v:np.add(mantle(.421+.158*u,.078+.752*v),(0,-4,0)),16,33,"slate")
for u in [.425,.575]:
    tube([np.add(mantle(u,.08+.75*j/31),(0,-6,0)) for j in range(32)],4,"silk",6)
for sign in [-1,1]:
    tube([np.add(mantle(.5+sign*.047*sin(j*pi/8),.084+.75*j/80),(0,-7,0)) for j in range(81)],3.1,"silk",6)
disk(0,-185,1189,41,"patina")
disk(0,-190,1189,34,"madder")
disk(0,-193,1189,16,"ivory")
for h in [.03,.044]:tube([gown(j/64,h) for j in range(65)],4,"sage",6)
for s in [-1,1]:
    for h in [.09,.21,.33,.45]:
        tube([np.add(mantle(.5+s*(.12+.22*j/19),h-.038*sin(j*pi/19)),(0,-3,0)) for j in range(20)],3.2,"silk",6)


item("D05","床帐铜钩","剧情物件","钩唇向内回卷，圆肩见旧铜，谷底接帷绳，承座直径六十八毫米。","保留 R01 道具 A 原位与交互。按现有床柱嵌入深度复核挂钩。")
part("柱身承座",(0,46,0),"patina")
lathe((0,0,43),[(0,-24),(24,-24),(33,2),(34,7),(31,11),(24,13),(19,21),(13,23),(0,23)],"patina",(90,0,0))
ring((0,-6,43),33,1.2,"patina",(90,0,0))
for j in range(4):
    a=j*pi/2
    ell((25*cos(a),-13,43+25*sin(a)),(1.7,1.7,1.7),"patina",n=8)
part("弧形托臂",(0,0,0),"patina")
def arm(t):
    return 41*t**3,-17-106*(1-(1-t)**1.8),42-28*sin(.5*pi*t)**2
tube([arm(j/31) for j in range(32)],14,"patina",16)
for j in [-1,1]:
    tube([np.add(arm(i/31),(j*5,0,12.8)) for i in range(22)],.59,"patina",6)
part("卷唇",(71,-33,16),"patina")
tube([(41+17*sin(pi*j/20)-6*sin(pi*j/40)**4,-123,14+37*(1-cos(pi*j/20))) for j in range(21)],10,"patina")
ell((35,-123,88),(12,12,12),"patina")
disk(35,-135,88,5.02,"ebony")

item("D06","九节记岁绳","剧情物件","一根绳上恰有九结。前八结绯红，末结褪色，绳穗长短不一。","保留 R01 道具 B 原位和交互。沿现有床褥伏放，不能拉直或漏结。")
def sat(t):
    u=max(0,min(1,t))
    return u*u*(3-2*u)
def cord(t):
    return (-226+542*t+37*sin(pi*t)+49*t*sin(2*pi*t+.51)-155*sat((t-.73)/.32),
            275-151*t-435*t*t+34*sin(3*pi*t+.16)+121*sat((t-.55)/.45),17+18*sin(pi*t))
part("捻股主绳",(0,0,0),"silk")
def strand(t,phase):
    tangent=np.subtract(cord(t+.001),cord(t-.001))
    side=np.cross((0,0,1),tangent)
    side/=np.linalg.norm(side)
    a=phase+57*pi*t
    return np.add(cord(t),4.1*(side*cos(a)+np.array((0,0,sin(a)))))
for i in range(3):
    tube([strand(j/308,2*pi*i/3) for j in range(309)],4.68,["velvet","madder","velvet"][i],6)
for i,t in enumerate((.065,.165,.257,.349,.451,.572,.728,.838,.944)):
    if i==0:part("前八个双道结",(0,0,580),"madder")
    if i==8:part("褪色末结",(120,0,239),"linen")
    pt=np.array(cord(t))
    v=np.subtract(cord(t+.01),cord(t-.01))
    v/=np.linalg.norm(v)
    w=np.cross((0,0,1),v)
    w/=np.linalg.norm(w)
    def knot(u):
        ang=3.35*pi*u-.54*pi+.33*i
        return pt+v*(31*(u-.5))+(6.5+6.6*sin(pi*u))*(w*cos(ang)+np.array((0,0,sin(ang))))+(0,0,3)
    tube([knot(j/28) for j in range(29)],5.5,n=8)
part("散穗",(0,-146,0),"linen")
x,y,z=cord(1)
for i in range(8):
    tube([(x,y,z),(x-8,y-22,12),(x-38+40*sin(2.4*i+.2),y-61-17*cos(1.78*i),3)],2.9,"madder" if i%3 else "linen",6)


item("D07","遮光帐布","剧情物件","旧茜红天鹅绒收在铜钩处，外侧短褶斜向坠入下摆。","保留 R01 道具 C 原位与交互。按旧帷位复核避让床边伸手点。")
def curtain(u,v):
    pull=exp(-((v-.402)/.22)**2)
    return ((u-.5)*(950+220*v-765*pull)+120*pull,62*sin(13*pi*u+.6*v+.8*pull)*(1-.49*pull)+11*sin(24*pi*u-3*v),18+2600*v+16*sin(4*pi*u)*(1-v))
part("外层绒布",(0,0,0),"madder")
sheet(curtain,75,34)
part("遮光内衬",(1532,0,0),"flax")
sheet(lambda u,v:np.add(curtain(.012+.976*u,.014+.972*v),(0,10,0)),75,34)
part("赭丝包边",(-1280,0,0),"silk")
for u in [.035,.965]:tube([curtain(u,j/32) for j in range(33)],9)
for v in [.023,.091,.956]:
    tube([np.add(curtain(j/75,v),(0,-4,0)) for j in range(76)],6,"silk",6)
for sign in [-1,1]:
    tube([np.add(curtain(.034+.93*j/98,.057+.023*sign*sin(j*pi/7)),(0,-10,0)) for j in range(99)],4,"silk",6)
part("拢帘绳与穗",(-612,-364,283),"silk")
tube([(128+170*cos(j*pi/18),64*sin(j*pi/18),1071+16*cos(j*pi/18)) for j in range(37)],11,"silk")
rod((144,-64,1072),(144,-97,864),9,"silk")
for i in range(11):
    a=i*pi*2/11
    tube([(144+cos(a)*r,-97+sin(a)*r,z) for r,z in [(12,814),(25,788),(49,708),(42+6*cos(a),687+5*sin(3*a))]],4,"ochre",6)
lathe((144,-97,707),[(0,0),(49,1),(25,80),(16,117),(28,128),(8,161),(0,161)],"silk")

def spow(t,n):
    return copysign(abs(t)**n,t)
def pillow(w,d,h,k,face):
    def surface(u,v,r=1):
        a=pi*2*u
        b=pi*(v-.5)
        x=(w/2-4)*spow(cos(a),.401)*spow(cos(b),.67)*r
        y=(d/2-4)*spow(sin(a),.401)*spow(cos(b),.67)*r
        z=h*.5*spow(sin(b),.68)*r
        if not k:
            z*=1-.118*sin(y*.062)**2*exp(-((abs(x)/w-.39)/.064)**2)
        if k:return x,-z,d/2+y
        return x,y,h/2+z
    part("羊毛填充芯",(-w*.95,0,-h*.6),"wool")
    sheet(lambda u,v:surface(u,v,.91),44,22)
    part("前片" if k else "枕面",(0,-h if k else 0,h*.8 if not k else 0),face)
    sheet(lambda u,v:surface(u,.5+.5*v),44,16)
    part("后片" if k else "枕底",(0,h if k else 0,-h*.8 if not k else 0),"ivory")
    sheet(lambda u,v:surface(u,.5*v),44,16)
    def panel(x,y):
        a=x/(w/2-4)
        b=y/(d/2-4)
        rho=min(.9999,(abs(a)**(2/.401)+abs(b)**(2/.401))**(.401/2))
        z=h/2*(1-rho**(2/.67))**(.68/2)+1.2
        if not k:
            z*=1-.118*sin(y*.062)**2*exp(-((abs(x)/w-.39)/.064)**2)
        return (x,-z,d/2+y) if k else (x,y,h/2+z)
    part("对鸟树锦" if k else "枕面织带",(w*.96,-h*.22 if k else 0,h*1.31),"silk")
    if k:birdpanel(panel)
    for i in [-1,1]:
        for f in [.337,.395] if k else [.363,.406]:
            tube([panel(i*w*f,d*(j/30-.5)*.738) for j in range(31)],1.72 if k else 1.36,"silk",6)
        if k:

            for f in [.33,.372]:
                tube([panel(w*(j/30-.5)*.789,i*d*f) for j in range(31)],1.71,"silk",6)
        else:
            for j in range(10):
                tube([panel(i*w*(.369+.03*l/5),d*(j-4.5)*.077) for l in range(6)],1.1,"ivory",6)
    part("滚边绳",(-w*.84,0,h*.92),"silk")
    tube([surface(j/80,.5) for j in range(81)],4,"silk",8)
item("D08","软榻高背靠枕","织物","石蓝锦面织 T02 长尾对鸟，枕芯鼓起，四角轻收。","立放于弧形软榻。芯、套与绳边按软装层拆分。")
pillow(550,475,215,True,"slate")
item("D09","寝床大枕","织物","原色亚麻宽枕，两端压细褶，滚绳压在侧缝。","并排落于 D13 上。为 D06 九节绳保留枕口，不遮掉末结。")
pillow(894,570,334,False,"flax")


item("D10","旧茜红石榴格垂被","织物","跨床尾一千九百二十，平铺约六百五十，沿床脚下垂约四百二十。","旧茜红绒面织 T01。拐角顺势绕过床褥，石榴纹保持直立。")
def throw(u,t,offset=0):
    x=(u-.5)*1920
    # 从下摆沿床脚上行，转四分之一圆后沿床深方向展开。
    if t<372:
        return x,-325+13*sin(u*12*pi+.2)*(1-t/372)-offset,9+t+5*sin(u*pi*5)*(1-t/372)
    if t<447.4:
        a=(t-372)/48
        return x,-277-(48+offset)*cos(a),381+(48+offset)*sin(a)
    b=(t-447.4)/602
    return x,-277+602*b,429+offset+b*(8*sin(15*pi*u+1.4*b)-3*cos(7*b))
part("亚麻下衬",(0,0,-725),"flax")
sheet(lambda u,v:throw(u,v*1049.4,-8),68,28)
part("旧茜红绒面",(0,0,0),"madder")
sheet(lambda u,v:throw(u,v*1049.4),68,28)
part("垂面石榴花格",(0,-417,690),"silk")
for k in range(6):
    def weave(x,y):
        return throw((k+.5)/6+x/1920,191+y,2.5)
    for s in [-1,1]:
        tube([weave(s*150*max(0,sin(pi*j/26))**.81,323*(j/26-.5)) for j in range(27)],3.9,"silk",6)
        tube([weave(s*(42+49*sin(i*pi/14)),104-i*16) for i in range(15)],2.1,"ochre",6)
    fruit(weave,62)
part("卧面折枝",(0,515,968),"silk")
for i in range(6):
    def surface(x,y):
        return throw((i+.5)/6+x/1920,728+y,2)
    for s in [-1,1]:
        tube([surface(s*150*max(0,sin(pi*j/26))**.77,429*(j/26-.5)) for j in range(27)],3.7,"silk",6)
    fruit(surface,81)
part("压边与缝线",(1297,0,-86),"silk")
for t in [28,42,1018,1030]:
    tube([throw(.011+.978*u/60,t,2.72) for u in range(61)],2.6,"ochre",6)
for s in [.01,.99]:
    tube([throw(s,t*1049.4/70,2.7) for t in range(71)],2.9,"silk",6)

item("D11","巾端靛蓝亚麻巾","织物","背端搭在洗漱台，前端垂下，靛蓝织带里留出 T03 一列浅色水禽。","折向台外，三层表示同一块布的区段。巾端抽经留短穗。")
def towel(x,z):
    return x,-13+7*sin(.074*x+z*.002)*(1-z/347),z
part("搭台后幅",(0,214,166),"flax")
sheet(lambda u,v:((u-.5)*334,256*v,363+2*sin(12*pi*u)),40,12)
part("台沿折弯",(0,0,61),"ivory")
sheet(lambda u,v:((u-.5)*334,-13*cos(pi*v/2),350+13*sin(pi*v/2)),40,8)
part("垂下面",(0,0,0),"flax")
sheet(lambda u,v:towel(334*(u-.5),67+283*v),42,16)
part("靛蓝织带",(0,-113,-146),"slate")
for z,w in [(89,3),(97,5),(104,2),(179,5),(186,3),(193,1)]:
    tube([np.add(towel(i*8,z),(0,-1,0)) for i in range(-20,21)],w*.5,"slate",6)
sheet(lambda u,v:np.add(towel((u-.5)*322,111+61*v),(0,-1.3,0)),40,6,"slate")
for i in range(4):
    for pts in [[(-30,9),(-18,14),(-21,-1),(-14,-7),(11,-7),(28,8)], [(-9,-7),(-9,-18),(-14,-18)],[(6,-7),(6,-18),(2,-18)],[(-8,0),(18,3)]]:
        tube([np.add(towel(78*(i-1.5)+x,142+z),(0,-3.4,0)) for x,z in pts],2.64,"ivory",6)
part("散穗",(0,0,-267),"flax")
for i in range(33):
    x=10*(i-16)
    tube([towel(x,67),towel(x+2,51),towel(x+6*sin(i),4+9*sin(i)**2)],2.4,"ivory",6)

item("D12","寝床被褥","织物","原色白麻被头斜翻，床脚侧压到石榴绒被边缘。","铺于 D13 床垫。边缘自然越过床垫，保留床角和床脚通路。")
def quilt(u,v):
    z=82+21*sin(pi*u)*sin(pi*v)+11*cos(11*pi*u+v*7)+9*sin(pi*6*v-5*u)-39*(2*u-1)**10
    return ((u-.5)*1920,(v-.5)*1850,z)
part("下衬",(0,0,-1170),"flax")
sheet(lambda u,v:np.add(quilt(u,v),(0,0,-20)),58,40)
part("夹层羊毛",(0,0,-577),"wool")
sheet(lambda u,v:np.add(quilt(.006+.988*u,.01+.98*v),(0,0,-10)),58,40)
part("原色麻被面",(0,0,674),"flax")
sheet(quilt,58,40)
for s in [0,1]:
    sheet(lambda u,v:np.add(quilt(s,u),(0,0,-20*v)),40,3)
    sheet(lambda u,v:np.add(quilt(u,s),(0,0,-20*v)),58,3)
    tube([quilt(.014+.972*s,.003+.994*j/40) for j in range(41)],4,"linen")
part("翻折被头",(0,0,1430),"ivory")
def fold(u,v):
    return np.add(quilt(.004+.992*u,1-(1-v)*(.234+.065*sin(2*pi*u)-.046*cos(pi*u))),(0,0,11+23*sin(pi*v)+9*cos(10*pi*u)))
sheet(fold,58,14)
for v in [.095,.167]:tube([fold(j/58,v) for j in range(59)],2.9,"linen")
for i in range(13):
    tube([fold((i+1)/14,t) for t in [.11,.13,.17]],1.44,"ochre",5)
item("D13","寝床软垫","织物","厚羊毛芯垫撑起亚麻围布，收边压双线，错行留小束绗结。","宽一千八百九十，长二千四百六十。入床框复核包边余量。")
part("羊毛芯垫",(0,0,0),"wool")
box((0,0,113),(1878,2448,192),bevel=66)
part("床底包布",(0,0,-1525),"flax")
box((0,0,13),(1890,2460,26),bevel=11)
part("宽幅围布",(2462,0,956),"flax")
for j in [-1,1]:
    for side in [0,1]:
        def seam(u,v):
            t=2*u-1
            a=j*(941 if side else 1226)
            b=t*(1226 if side else 941)
            a-=j*(2*sin(pi*t*8+v)**2+5*(2*v-1)**4)*(1-t*t)
            return (a,b,15+195*v) if side else (b,a,15+195*v)
        sheet(seam,76,9)
        for v in [.062,.925]:
            tube([seam(k/76,v) for k in range(77)],4,"ochre",6)
part("绗缝层",(0,0,1464),"ivory")
box((0,0,205),(1885,2455,18),bevel=7)
def ticking(u,v):
    a,b=6*pi*u+.5*pi*sin(4*pi*v)**2,8*pi*v
    depth=20*(1-(cos(a)**2*cos(b)**2)**2)
    return (1888*(u-.5),2458*(v-.5),211+depth*(.98+.02*cos(a+b)**2)+9*min(1,1.06*(sin(pi*u)*sin(pi*v))**.5))
sheet(ticking,72,80)
part("错行绗结",(1023,-922,2184),"ochre")
for i in range(1,6):
    for j in range(1,8):
        x,y,z=ticking((i-.5*(j%2))/6,j/8)
        for k in [-1,1]:
            rod((x-13,y-4*k,z+4),(x+13,y+4*k,z+4),2.13,"ochre",6)

item("D14","仪轨牌与支座","剧情物件","双柱托胡桃木牌心，梨木浅枫细嵌弧廊，文字区域留空。","保留 R01 牌位、正反面朝向和交互，复用原牌文与尺寸。")
part("双足与接地板",(0,0,-853),"patina")
for x in [-374,374]:
    box((x,0,44),(208,476,88),bevel=23)
    lathe((x,0,88),[(0,0),(94,0),(94,23),(71,34),(51,86),(48,147),(0,147)])
part("两侧立柱",(0,0,0),"wood")
for x in [-374,374]:
    cyl((x,0,976),36,1538,"wood",n=8)
    for h in [252,611,1553,1733]:
        lathe((x,0,h),[(0,-26),(39,-26),(45,-19),(57,-12),(57,8),(47,12),(39,25),(0,25)],"brass",n=12)
        ring((x,0,h),57,2,"patina",(0,0,0),12)
    ell((x,0,1807),(54,54,61),"pear")
    for j in [-1,1]:
        rod((x+17*j,-30,291),(x+17*j,-30,1700),2.1,"maple",6)
part("深木牌心",(1262,0,812),"wood")
box((0,0,1053),(755,101,1098),bevel=12)
box((0,-52,1053),(643,12,994),"dark",4)
part("异木嵌边",(-1219,0,0),"pear")
for w,r,m in [(706,11,"ebony"),(699,4,"maple"),(681,3,"pear")]:
    frame(0,-65,1053,w,1034-706+w,r,m)
for z in [510,1601]:
    box((0,0,z),(928,164,56),"dark",8)
    box((0,-83,z),(886,4,37),"pear",1.4)
    for i in range(-8,9):
        x=i*52
        poly([(x-17,z-14),(x+17,z-14)]+[(x+17*cos(a*pi/9),z-3+17*sin(a*pi/9)) for a in range(10)],-86,2,"ebony")
        rod((x-20,-87,z-15),(x-20,-87,z+7),2,"maple",6)
    for j in [-1,1]:
        rod((-443,-85,z+j*19),(443,-85,z+j*19),2,"maple",6)
part("白焰铜圈",(0,0,695),"patina")
ring((0,0,1858),235,22,"patina",(90,0,0))
ring((0,0,1858),199,8,"brass",(90,0,0))
flame(0,-12,1858,123)

