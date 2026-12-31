"""R01 宗座宫版 · 盥洗、梳妆、饮食与侍奉器物。单位 mm。
拆图中的压花、镶线、卷边是独立工艺层，器皿的实体壁和内膛另行表示。
"""
from draft import *
from math import atan,cos,sin,pi,tau


def _revolve(profile, material="silver", n=56):
    lathe((0,0,0), profile, material, n=n)


def _cup(profile, thick, material="silver", n=56):
    """从底外缘沿外壁至口，再折入内壁，底板留双倍厚度。"""
    inner=[(r-thick,z) for r,z in profile[:1:-1]]
    inner.extend([(profile[1][0]-thick,profile[1][1]+thick),
                  (profile[0][0]-thick,profile[0][1]+2*thick)])
    _revolve([(0,profile[0][1])]+profile+inner+[(0,inner[-1][1])], material,n)


def _curve(pts,steps=5):
    pts=[pts[0]]+list(pts)+[pts[-1]]
    result=[]
    for i in range(len(pts)-3):
        for s in range(steps):
            t=s/steps
            result.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+
                                    (-a+3*b-3*c+d)*t**3)
                                for a,b,c,d in zip(*pts[i:i+4])))
    return result+[pts[-1]]


def _bead(z,r,t,mat="silver"):
    ring((0,0,z),r,t,mat,n=56)


def _wire(pts,r,mat="silver",n=8):
    tube([(x,0,z) for x,z in _curve(pts)],r,mat,n=n)


def _handle(pts,r):
    _wire(pts,r,"silver",12)
    for s in (-1,1):
        tube([(x,r*.91*s,z) for x,z in _curve(pts)],r*.18,"silver",n=7)
    for x,z in (pts[0],pts[-1]):
        ell((x,0,z),(1.27*r,1.66*r,1.84*r),"silver",n=14)
        ell((x,0,z),(1.4*r,1.54*r,1.7*r),"silver",n=14)


def _rim(r,z,k,mat="silver",n=56):
    # 右侧抬升的倾注唇，开口沿正 X 方向。
    def point(a):
        lift=max(0,cos(a))**12
        return (r*cos(a)+k*lift,r*sin(a),z+k*.34*lift)
    tube([point(tau*j/n) for j in range(n+1)],1.9,mat,n=10)


def _lip(rb,zb,rt,zt,projection,t,n=64):
    """双层薄壳，用同一提升曲线让内外缘跟随流口。"""
    row=[(rb,zb,0),(.7*rb+.3*rt,(zb+zt)*.5,.23),
         (rt-2,zt-3,.86),(rt,zt,1)]
    row+= [(r-t,z,f) for r,z,f in row[::-1]]
    verts=[];faces=[]
    for i,(r,z,f) in enumerate(row):
        for j in range(n):
            a=tau*j/n
            d=f*projection*max(0,cos(a))**12
            verts.append((r*cos(a)+d,r*sin(a),z+.34*d))
            top=i*n+j
            if i:
                nextp=i*n+((j+1)%n)
                faces.append((top-n,nextp-n,nextp,top))
    mesh(verts,faces,"silver")
    _rim(rt-.45*t,zt,projection,n=n)


def _radius(profile,z):
    for (r,l),(R,u) in zip(profile,profile[1:]):
        if l<=z<=u:return r+(R-r)*(z-l)/(u-l)
    raise ValueError(z)


def _stem(uv,mapper,width,mat="silver",n=6,steps=3):
    tube([mapper(*p) for p in _curve(uv,steps)],width,mat,n=n)


def _leaf(uv,mapper,width,height,mat="silver",serration=.0):
    """锤揲带棱叶片。铺开描线后，按投影函数重新卷回曲面。"""
    path=_curve(uv,4)
    v=[];f=[]
    for j,(x,y) in enumerate(path):
        u=j/(len(path)-1)
        p=path[max(0,j-1)];q=path[min(j+1,len(path)-1)]
        dx,dy=q[0]-p[0],q[1]-p[1]
        r=max(.001,(dx*dx+dy*dy)**.5)
        scale=(.03+sin(pi*u)**.76)*(.65+.55*u)
        w=width*scale*(1+serration*sin(7*pi*u))
        for k,(t,h) in enumerate([(-1,-.09),(-.48,.65),(-.06,1),(.10,.83),(.52,.44),(1,-.09)]):
            v.append(mapper(x-t*dy*w/r,y+t*dx*w/r,h*height*scale))
            m=len(v)-1
            if j and k:f.append((m-7,m-6,m,m-1))
    mesh(v,f,mat)


def _on_body(profile,radius,azimuth):
    def project(x,h,relief=0):
        rho=_radius(profile,h)+relief
        t=azimuth+x/radius
        return rho*cos(t),rho*sin(t),h
    return project

def _garland(r,z,count,wave,wire,mat="silver",fluted=0):
    pts=[]
    for j in range(count*10+1):
        a=tau*j/(count*10)
        rr=r+wave*cos(a*count)
        pts.append((rr*cos(a),rr*sin(a),z+fluted*sin(a*count)))
    tube(pts,wire,mat,n=6)


def _on_flat(x,y,z):
    return lambda a,b,h=0:(x+a,y+b,z+h)

def _finial(z,r,mat="silver"):
    lathe((0,0,z),[(0,0),(r,0),(r,.30*r),(.50*r,.58*r),(.40*r,.8*r),
                   (.82*r,1.35*r),(.85*r,1.65*r),(.69*r,1.96*r),(.35*r,2.20*r),
                   (0,2.45*r)],mat,n=28)


def _feather_scroll(profile):
    # M02 一周六节，枝头内卷；下缘长叶挑向下一节，短叶则逆卷。
    for j in range(6):
        project=_on_body(profile,80,tau*j/6-pi/2)
        _stem([(-42,224),(-24,219),(0,225),(18,240),(15,249),
               (1,251),(-10,244),(-5,237),(3,240)],project,.93)
        _stem([(18,238),(28,231),(42,224)],project,.81)
        for path,w,metal in [
            ([(-30,219),(-29,231),(-35,239),(-41,240)],5.1,"silver"),
            ([(-25,219),(-19,229),(-20,239),(-30,248)],4.6,"silver"),
            ([(-17,220),(-10,225),(-7,231),(-9,235)],3.3,"silver"),
            ([(0,225),(12,225),(18,230),(20,236)],4.4,"silver"),
            ([(3,225),(18,220),(28,220),(41,215)],4.4,"silver"),
            ([(25,234),(32,240),(33,249),(29,255)],4.4,"silver")]:
            _leaf(path,project,w,1.6,metal,.17)
        ell(project(3,240), (1.9,1.9,2.1),"silver",n=8)

def _service_dish(R,height,relief,count):
    """浅胎宽沿，分区錾出细线。"""
    part("折起足圈",(0,0,-.58*R),"silver")
    _revolve([(.419*R,0),(.454*R,0),(.454*R,.162*height),(.419*R,.162*height),(.419*R,0)])
    part("旋敲浅胎",(0,0,0),"silver")
    _revolve([(0,.15*height),(.48*R,.15*height),(.54*R,.22*height),(.76*R,.74*height),
              (.97*R,.85*height),(R,.94*height),(.997*R,height),(.95*R,.935*height),
              (.73*R,.821*height),(.536*R,.33*height),(.48*R,.24*height),(0,.24*height)])
    _bead(height*.97,R*.997,R*.007)
    part("錾刻分区",(0,0,.70*R),"silver")
    for i in range(count):
        a=tau*i/count
        rod((.545*R*cos(a),.545*R*sin(a),.353*height),
            (.733*R*cos(a),.733*R*sin(a),.828*height),R*.007,"silver",n=6)
        b=a+pi/count
        ell((.847*R*cos(b),.847*R*sin(b),.887*height),(.013*R,.013*R,.012*R),
            "silver",n=8)
    _bead(height*.851,R*.78,R*.006)
    on_plate=_on_flat(0,0,height*.24)
    if count==8:
        # 斜置的麦穗配细芒。小盘沿只在四角压出扇骨，长侧留白。
        _stem([(-22,-19),(-8,-10),(2,1),(11,14)],on_plate,.63)
        for s in (-1,1):
            for i in range(4):
                k=5*i-9+(1 if s>0 else 0)
                _leaf([(k,k-1),(k+2-4*s,k+2+4*s),(k+5-6*s,k+6+6*s)],on_plate,2.01,1.11,"silver")
                _stem([(k+5-6*s,k+6+6*s),(k+11-8*s,k+15+7*s)],on_plate,.33,"silver")
        _leaf([(8,10),(11,15),(14,22)],on_plate,2,.96,"silver")
        for i in range(4):
            a=i*pi/2+pi/4
            for k in range(-3,4):
                rod((.786*R*cos(a+.021*k),.786*R*sin(a+.021*k),height*.853),
                    (.933*R*cos(a+.037*k),.933*R*sin(a+.037*k),height*.918),.44,"silver",n=5)

    else:
        # 宽沿分格里留磨光素面与刻满短划的扇区，盘心只有细线双圈。
        _bead(height*.24,relief*R,.73)
        _bead(height*.24,(relief+.035)*R,.55,"silver")
        for j in range(count//2):
            for k in range(9):
                a=tau*(2*j+.14+.088*k)/count
                b=a+.066*(-1)**j
                rod((R*.754*cos(a),R*.754*sin(a),height*.835),
                    (R*.933*cos(b),R*.933*sin(b),height*.921),.54,"silver",n=5)

item("S01","高足银执壶","盥洗银器","细颈球腹，阔口右倾，柄收左侧，肩头錾出六段回旋的披羽卷叶。","高约450，卷叶沿肩头收势，口盖与壶身分件。")
body=[(35,112),(56,121),(78,140),(92,162),(96,187),(93,210),(80,232),
      (61,249),(43,263),(32,284),(32,307),(34,318),(40,332),(44,346)]
part("喇叭足",(0,0,-78),"silver")
_revolve([(0,0),(74,0),(77,4),(75,8),(65,12),(58,16),(45,25),(35,39),(28,56),(25,68),(26,81),
          (26,95),(34,101),(39,107),(35,116),(0,116)])
_bead(8,75,1.8);_bead(103,35,1.7)
part("锤银球腹",(0,0,0),"silver")
_cup(body,2)
_bead(188,96,2,"silver");_bead(193,95.6,1.1)
part("外翻流口",(0,0,62),"silver")
_lip(44,346,61,369,38,2)
part("弯柄与榫头",(-108,-30,14),"silver")
_handle([(-41,339),(-76,340),(-101,318),(-113,281),(-109,243),(-92,211),(-86,174)],7.9)
_wire([(-89,332),(-88,352),(-70,369),(-56,386)],3.15)
for a in (-1,1):
    _arcpts=[(-80,a*4,333),(-99,a*4,378),(-99,a*4,402),(-81,a*4,412),(-76,a*4,399),(-84,a*4,398)]
    tube(_curve(_arcpts),3.35,"silver",n=7)

part("拱盖与提钮",(0,0,150),"silver")
_revolve([(0,367),(56,367),(62,372),(62,379),(57,386),(44,392),(34,400),(17,405),(0,405)])
_bead(376,61.5,1.7)
_revolve([(0,404),(19,404),(20,410),(15,413),(16,421),(17,425),(0,425)],"silver",n=8)
_finial(424,10)
part("披羽卷叶与口箍",(142,44,-36),"silver")
_feather_scroll(body)
# 壶腹锤出十二道向上回抱的浅棱。窄处让开柄根，不增加壶身最大外径。
for j in range(12):
    ph=-pi/2+tau*j/12
    project=_on_body(body,87,ph)
    _leaf([(-6,128),(-16,141),(-11,155),(-1,171),(3,178)],project,7.2,1.32,"silver",.1)
    _stem([(0,134),(8,152),(0,163),(-3,159)],project,.66,"silver")
_bead(319,34.5,1.6);_bead(329,38,1.12)


item("S02","宽沿洗漱银盆","盥洗银器","宽斜沿下收浅腹，外缘错排锤纹，内膛九段回藤托住十八道旋筋。","上口约五百三十，盆高八十三。水位圈只标液面，出图保留盆底起伏。")
part("沉底盆胎",(0,0,0),"silver")
_revolve([(0,0),(102,0),(106,2),(120,2),(153,6),(177,15),(195,33),(213,58),(219,66),
          (217,68),(210,60),(192,36),(175,18),(151,10),(119,4),(0,4)],n=80)
part("卷边宽沿",(0,0,169),"silver")
_revolve([(218,65),(252,75),(264.5,78),(264.5,82),(254,81),(215,68),(218,65)],n=80)
_bead(81,262,1.9)
# 斜沿分作三十二窄瓣，折线沿折肩下落到腹外侧。
for i in range(32):
    a=i*tau/32
    pts=[(r*cos(a+v),r*sin(a+v),z) for r,v,z in
         [(158,-.05,7.6),(175,-.027,14.3),(195,0,33),(213,.035,58),(218,.055,64)]]
    tube(pts,1.9,"silver",n=5)
    for s in (-1,1):
        rod((222*cos(a),222*sin(a),70),(245*cos(a+s*.052),245*sin(a+s*.052),78),.88,"silver",n=5)

part("回藤与旋筋",(-303,-101,-54),"silver")
# M01 内膛锤揲九段回藤，串珠上宽下尖；十八片旋筋留出光滑中心。
for r in (26,86,94):_bead(4.1,r,.97,"silver" if r==86 else "silver")
for i in range(96):
    a=tau*i/96
    ell((90*cos(a),90*sin(a),4.3),(1.18,1.18,1.1),"silver",n=5)
for j in range(18):
    a=j*tau/18
    def spiral(t,r,h=0):
        b=a+t/54
        return r*cos(b),r*sin(b),4+h
    _leaf([(-6,28),(-4,40),(1,56),(4,69),(3,82)],spiral,6.9,3.1)
for i in range(9):
    a=tau*i/9
    def basin(x,r,h=0):
        z=_radius([(4,0),(4,119),(10,151),(18,175),(36,192),(60,210)],r)
        b=a+x/152
        return r*cos(b),r*sin(b),z+h
    _stem([(-53.05,165),(-44,176),(-23,182),(-2,175),(21,164),
           (37,163),(45,167),(37,174),(27,170)],basin,1.46,"silver",steps=3)
    _stem([(45,167),(48,163),(53.05,165)],basin,1.28)
    _stem([(-9,178),(-10,168),(0,151)],basin,1.36)
    for path,w in [([(-13,178),(-33,164),(-44,160)],8),
                   ([(19,165),(31,153),(42,155)],7),
                   ([(29,159),(40,146),(43,135)],6.7),
                   ([(-37,171),(-30,149),(-39,141)],7.8)]:
        _leaf(path,basin,w,4.5,"silver",.16)
    for j in range(4):
        for k in range(4-j):
            x=(k-(3-j)*.5)*10.4+(.9*j*j)
            r=155-10*j
            ell(basin(x,r,.4),(5.6,5.6,5.15),"silver",n=8)
part("可选水位线",(278,104,-32),"water")
_bead(38,193,1.0,"water")

item("S03","百合银花瓶","盥洗银器","宽底、圆肩与短侈口取自陶质盛水罐，改成无耳银瓶，腹下起一圈剑叶。","瓶高250，口内径95，最窄颈内径65；花束茎部包络不超过55。")
body=[(35,15),(37,26),(46,39),(67,53),(84,84),(90,109),(88,124),(81,142),(69,157),
      (49,177),(39,193),(35,203),(35,220),(39,232),(50,242),(50,250)]
part("双阶高卷足",(0,0,-61),"silver")
_revolve([(0,0),(49,0),(50,3),(46,6),(44,8),(40,10),(37,14),(36,18),(0,18)])
_bead(4,48,1.25);_bead(10,40,.92)

part("鼓腹锤银胎",(0,0,0),"silver")
_cup(body,2.5)
part("加厚卷唇",(0,0,48),"silver")
_bead(247,50,3,"silver");_bead(236,43,1.4)
part("腹纹与细棱",(165,35,-8),"silver")
# 银瓶腹下从足根升起长短交错的剑叶，北端仅在转折处透一道暗金。
for i in range(18):
    surface=_on_body(body,87,tau*i/18)
    h=115 if i%2==0 else 91
    _leaf([(-10,37),(-3,52),(2,68),(5,h-8),(2,h)],surface,10,1.40,"silver",.045)
    if i%2==0:
        _stem([(-11,39),(-5,53),(1,72),(3,92)],surface,.52)

_bead(110,89.85,1.69,"silver")
_bead(127,87,1.25,"silver");_bead(131,85,1.06)


item("S04","酒水执壶","起居饮器","弓形扁把接阔肩，短束颈斜挑一处出水唇。与高足洗漱壶靠比例区分。","不做独立壶嘴与壶盖，把手焊口落于肩、颈外侧，留出握持空间。")
body=[(50,0),(60,4),(62,9),(66,15),(78,29),(87,52),(92,73),(90,97),(80,122),(61,141),
      (50,150),(40,166),(39,180),(43,194),(48,203),(49,218)]
part("低腹银胎",(0,0,0),"silver")
_cup(body,2.4)
_bead(7,61.8,1.2)
part("斜挑水口",(0,0,70),"silver")
_lip(49,218,58,238,20,2.4)
part("扁把与双根",(-89,-19,9),"silver")
_handle([(-47,202),(-78,210),(-115,178),(-126,142),(-123,112),(-111,89),(-91,79)],8.4)
part("斜瓜棱与领箍",(164,51,-33),"silver")
# 酒水壶压出短斜瓜棱，近把处留一段素面。
for i in range(1,18):
    surface=_on_body(body,88,pi+tau*(i+.1)/18)
    _leaf([(-10,77),(-8,89),(0,103),(7,110),(14,115)],surface,7.25,1.77,"silver")
    _stem([(-16,78),(-14,93),(-6,107),(3,114)],surface,.53,"silver")

_bead(203,48,2.2,"silver")
_bead(63,90,1.33)
tube([(91.23*cos(tau*i/64),91.165*sin(tau*i/64),83) for i in range(65)],1,"silver",n=8)


item("S05","无耳贴花杯","起居饮器","轻束口、鼓腹、波齿底，杯外错列数枚上挑的玻璃贴滴。","近无色带浅绿，贴滴底要热合在杯壁上，不做杯柄；玻璃留双层。")
body=[(21,4),(24,9),(30,24),(34,42),(35,59),(34,72),(31,82),(30,91),(35,100),(35,105)]
part("卷唇杯身",(0,0,0),"glass")
_cup(body,1.6,"glass")
part("波齿圈足",(0,0,-23),"glass")
_revolve([(0,0),(25,0),(25,3),(22,6),(0,6)],"glass")
_garland(25,3,21,1.83,1.34,"glass",.93)
part("贴滴防滑纹",(69,21,-2),"glass")
# M03 贴滴底部热合为圆盘，尖梢提起后略偏向一侧，留一道长亮边。
for j,(r,z) in enumerate([(28.5,23),(34,46),(33,69)]):
    for i in range(6):
        a=(i+.5*(j%2))*tau/6
        v=[];f=[];n=16
        for k,(x,y,ww,hh,depth) in enumerate([(0,0,7.7,8.3,-2.2),(0,0,8.8,9.1,.35),
            (0,0,8.7,9.7,1.7),(-1.3,.3,5.6,8.3,3.45),(-1.5,2.2,3.9,5.8,4.5),
            (-1.2,5.4,2.36,4.2,5.4),(-1,10,1.55,2.4,6.30),(0,12.6,.2,.25,7.02)]):
            for l in range(n):
                b=tau*l/n
                u=x+ww*cos(b);h=z+y+hh*sin(b)
                d=r+depth*(1,.902,1.08058)[j]+(h-z)*(.19,.04,-.06)[j]
                v.append((d*cos(a)-u*sin(a),d*sin(a)+u*cos(a),h))
                p=k*n+l;q=k*n+(l+1)%n
                if k:f.append((p-n,q-n,q,p))
        mesh(v,f+[tuple(range(len(v)-n,len(v)))],"glass")

item("S06","小食浅盘","起居饮器","分格宽沿、内底一穗银麦，独立摆放，供少量干果与面包。","银胎取陶盘分格而不做杯槽，盘径176；刻线在器壁上浅起。")
_service_dish(88,22,.185,8)


item("S07","侍奉圆托盘","侍奉银器","大尺寸浅盘卷出厚边，双手托底；不留凸出提耳或盘心立件。","直径440，高36，承物平心直径约300；压印仅置于盘沿。")
part("低圈足",(0,0,-120),"silver")
_revolve([(129,0),(134,0),(134,7),(129,7),(129,0)])
part("锤银盘胎",(0,0,0),"silver")
_revolve([(0,6),(155,6),(176,9),(193,20),(202,27),(218,31),(220,35),(216,36),
          (201,32),(190,25),(175,14),(154,10),(0,10)],n=72)
part("卷边与细錾纹",(0,0,156),"silver")
_bead(34.69,218,1.85)
_bead(10.9,155,1.35,"silver")
# 两股线交错，只在外口保留一道卷边。
for s in (-1,1):
    strand=[]
    for j in range(353):
        t=tau*j/352
        r=208+4.4*s*cos(22*t)
        strand.append((r*cos(t),r*sin(t),32+(r-201)*.267+.43*s*sin(22*t)))
    tube(strand,.82,"silver",n=5)

item("S08","束腰香膏罐","梳理器物","窄颈直壁、下腹轻收，中间束腰便于取放；双道浅线间錾出波浪卷草。","形制取储药陶罐，改为矮银胎；亚麻小盖由一根绕颈绳固定。")
body=[(36,0),(38,5),(39,9),(35,16),(33,51),(34,73),(38,86),(39,93),(35,100),(31,105),(31,115),(35,121)]
part("银胎药罐",(0,0,0),"silver")
_cup(body,2)
part("曲草细腰",(73,16,13),"silver")
for i in range(5):
    project=_on_body(body,33.5,tau*i/5)
    _stem([(-21,46),(-8,50),(2,60),(11,64),(17,58),(14,54),(8,55)],project,.62)
    _stem([(-21,46),(-14,41),(5,40),(21,46)],project,.49,"silver")
    _leaf([(-9,50),(1,51),(5,49),(11,50)],project,2.4,1.11,"silver",.17)
    _leaf([(-14,49),(-8,58),(-17,66)],project,4.06,1.18,"silver")
_bead(34,34,.8);_bead(71,34,.8)

part("亚麻封盖",(0,0,52),"linen")
_revolve([(0,122),(35.5,122),(36,119),(33,111),(36,104),(40,98),(42,98),
          (35,111),(38,121),(36,124),(0,124)],"linen",n=24)
part("颈绳",(-60,-21,30),"linen")
_bead(111,35,1.1,"brown")
tube([(0,-35,111),(-4,-42,104),(-5,-46,77)],1,"brown")

item("S09","压腰香液瓶","梳理器物","青灰玻璃瓶腰四面压陷，四脊向肩头合拢，细颈下保留鼓圈。","由口沿折返建出内壁，压腰不得穿透；封口用亚麻布，不安机械喷头。")
part("吹制压腰瓶",(0,0,0),"glass")
rows=[(28,3,0),(35,8,0),(39,18,.06),(39,30,.21),(37,50,.42),(36,74,.51),
      (37,103,.49),(38,114,.27),(35,125,.10),(27,132,0),(15,142,0),(11,147,0),(10,154,0)]
verts=[];faces=[];N=48
for i,(r,z,f) in enumerate(rows+[(r-1.65,z if z>8 else z+2,f) for r,z,f in rows[::-1]]):
    for j in range(N):
        a=tau*j/N
        rr=r*(1-f*(.5+.5*cos(4*a)))
        verts.append((rr*cos(a),rr*sin(a),z))
        if i:
            k=i*N+j;t=i*N+(j+1)%N
            faces.append((k-N,t-N,t,k))
faces.extend([tuple(range(N)),tuple(range(len(verts)-N,len(verts)))])
mesh(verts,faces,"glass")
part("附加玻璃底圈",(0,0,-36),"glass")
_revolve([(24,0),(31,0),(33,6),(27,7),(24,0)],"glass")
part("颈珠与口沿",(0,0,41),"glass")
_revolve([(10,154),(12,155),(13,158),(12,160),(9,162),(8,173),(10,177),
          (10,180),(6.5,180),(6.5,163),(8.35,154),(10,154)],"glass")
part("亚麻塞",(-23,0,77),"linen")
_revolve([(0,166),(5,166),(6,180),(11,183),(10,187),(0,188)],"linen")


item("S10","拱盖首饰匣","梳理器物","木匣外覆铁带，低拱盖、前锁扣、细木镶纹和茜红内衬分层装配。","铰轴沿后缘；侧板压在木芯上，枫木和乌木交织，中央铁扣独立。")
part("匣底框",(0,0,-83),"dark")
box((0,0,10),(343,219,20),"dark",bevel=2)
part("木胎与边帮",(0,0,0),"wood")
for j in (-1,1):
    box((0,101*j,68),(337,14,99),"wood",bevel=2)
    box((161*j,0,68),(15,188,99),"wood",bevel=2)
part("铁带与木镶纹",(0,-181,-41),"iron")
for x in (-159,-89,0,89,159):
    box((x,-110,69),(12,5,116),"iron",bevel=1.2)
    for z in (19,106):ell((x,-114,z),(3.9,2.4,3.9),"iron",n=8)
for z in (14,107):box((0,-112,z),(343,6,15),"iron",bevel=1)
for s in (-1,1):
    for x0,x1 in [(11,78),(99,151)]:
        xm=s*(x0+x1)/2;d=(x1-x0)/2
        box((xm,-109,60),(2*d+1,2,76),"pear",bevel=.5)
        for k in range(-1,2):
            x=xm+d*.58*k
            _stem([(x,25),(x+9,49),(x-8,78),(x,98)],lambda u,v:(u,-111,v),1.26,"ebony")
            _stem([(x,25),(x-8,49),(x+9,78),(x,98)],lambda u,v:(u,-111,v),1.03,"maple")
    for x in [132*s,43*s]:
        for z in [29,94]:
            ell((x,-111,z),(2.6,2.1,2.6),"iron",n=8)

part("茜红丝绒托",(-245,-78,84),"madder")
box((0,0,27),(302,182,14),"madder",bevel=4)
for i in range(5):rod((-145,-68+i*34,47),(145,-68+i*34,47),14,"madder",n=12)
part("拱木盖体",(0,0,180),"wood")
def lidtop(y):return 158-38*(y/109)**2
for j in range(16):
    y=-109+218*(j+.5)/16
    a=-76*y/109**2
    box((0,y,lidtop(y)-6),(338,14*(1+a*a)**.5,12),"wood",rot=(atan(a)*360/tau,0,0))
for x in (-162,-89,0,89,162):
    tube([(x,y,lidtop(y)) for y in range(-109,110,2)],4,"iron",n=8)
for s in (-1,1):
    box((0,107*s,118),(342,8,12),"iron",bevel=2)
part("后铰链",(31,166,35),"iron")
for x in (-89,89):
    box((x,110,102),(22,6,55),"iron",bevel=1.3)
    rod((x-17,114,117),(x+17,114,117),5,"iron")
part("双卷钩搭扣",(178,-142,-20),"iron")
box((0,-119,86),(42,9,81),"iron",bevel=3)
for s in (-1,1):
    _stem([(0,83),(3*s,95),(13*s,104),(13*s,113),(7*s,115),(5*s,108),(9*s,108)],
          lambda x,z:(x,-124,z),1.45,"iron")
    _leaf([(2*s,91),(9*s,92),(16*s,99)],lambda x,z,h:(x,-123.7-h,z),2.9,1.76,"iron")

cyl((0,-125,69),5,6,"black",rot=(90,0,0))
box((0,-125,63),(4,5,10),"black")


item("S11","分格餐盘","侍奉银器","宽沿十二分区斜錾交替，盘底双圈收边，盘缘保留锤痕。","把馆藏陶盘绘纹改为浅錾线；器壁厚薄随盘口转折，不加独立脚珠。")
_service_dish(132,29,.265,12)


item("S12","圈足果盘","起居饮器","去除细高柄，宽盘短足，沿上留出宽窄交替的八对分区。","以馆藏宽沿盘的直径定尺，周边轻轻上扬；果实另装。")
part("束颈矮足",(0,0,-99),"silver")
_revolve([(0,0),(78,0),(80,4),(75,7),(62,11),(51,17),(46,21),(47,25),(54,29),(0,29)])
_bead(7,74,1.24,"silver");_bead(22,46,1.47,"silver")
for i in range(24):
    a=tau*i/24
    tube([(r*cos(a),r*sin(a),z) for r,z in [(67,10),(54,15),(47,20)]],.73,"silver",n=5)

part("低弧果盘",(0,0,0),"silver")
_revolve([(0,26),(67,26),(89,29),(114,35),(146,53),(169,68),(190.5,72),
          (190.5,76),(168,74),(144,60),(113,39),(86,32),(0,31.5)])
part("扇区与卷银沿",(0,0,151),"silver")
_bead(74,189,1.55)
for i in range(8):
    for t in [-.13,.13]:
        a=i*tau/8+t
        tube([(r*cos(a),r*sin(a),z) for r,z in [(87,32),(113,39),(144,60),(168,74)]],1.25,"silver")
# 宽盘中央浅錾一幅熟果小枝。左右叶距与果形均有变化。
fruit=_on_flat(0,0,31.5)
_stem([(-49,-12),(-16,-2),(1,2),(24,18),(36,43)],fruit,.96)
for x,y,r in [(18,-17,13.5),(-1,-24,10.3),(-19,-24,8.4)]:
    _stem([(x,y+r),(x-3,y+r+5),(x*.57,6)],fruit,.83)
    ring(fruit(x,y),r,.79,"silver",n=24)
for path in [[(-29,-8),(-36,7),(-53,12)],[(-20,-4),(-14,17),(-30,34)],
             [(4,6),(8,22),(-1,42)],[(15,12),(36,11),(57,23)]]:
    _leaf(path,fruit,7.8,1.48,"silver",.13)

item("S13","吹制高脚杯","侍奉银器","透明薄壁下接纤细杯柄，杯口敞开，腹下有拔长的竖棱和小玻璃点。","高267，杯口直径156；内膛通顺，柄、足与杯斗相接处不可露缝。")
part("外撇玻璃足",(0,0,-48),"glass")
_revolve([(0,0),(52,0),(53,2),(49,5),(34,7),(20,13),(14,21),(8,33),(7,44),(0,44)],"glass")
part("细高杯柄",(0,0,0),"glass")
_revolve([(0,43),(7,43),(5.9,57),(5.7,78),(6.5,87),(9,96),(14,102),(33,106),(0,106)],"glass")
_bead(105,33,2.1,"glass")
part("敞口杯斗",(0,0,80),"glass")
goblet=[(32,105),(36,114),(35,136),(39,161),(49,186),(68,211),(74,231),(78,267)]
_cup(goblet,1.7,"glass")
part("拉长竖棱",(136,56,8),"glass")
for i in range(16):
    a=tau*i/16
    tube([(r*cos(a),r*sin(a),z) for r,z in goblet[:6]],1.88,"glass",n=6)
    for j in range(8):
        z=116+j*6;r=35+max(0,z-136)*.16
        t=a+.060*sin(j*.87)
        if j:rod((r0*cos(t0),r0*sin(t0),z-6),(r*cos(t),r*sin(t),z),1.44,"ink",n=6)
        t0=t;r0=r
for j in range(4):
    for i in range(40):
        a=(i+.5*(j%2))*tau/40
        z=239+5.3*j
        r=74+(z-231)/9
        ell((r*cos(a),r*sin(a),z),(.81,.81,.88),"glass",n=6)

item("S14","塔形储水罐","侍奉银器","短柱罐身与尖顶盖落在三根外撇足上，下腹设一处朝前的注水旋塞。","取塔形盥水器比例，锤银改制；出水口朝负Y，不用双耳酒坛轮廓。")
part("三足支承",(0,0,-123),"silver")
for i in range(3):
    a=tau*i/3+pi/2
    _arclegs=[(r*cos(a),r*sin(a),z) for r,z in [(86,10),(78,19),(70,51),(64,84),(59,126)]]
    tube(_curve(_arclegs),5,"silver")
    ell((86*cos(a),86*sin(a),8),(10,10,8),"silver")
    ell((59*cos(a),59*sin(a),116),(12,12,16),"silver")
part("筒身",(0,0,0),"silver")
_cup([(59,114),(64,118),(61,136),(59,201),(60,263),(65,276),(66,288)],2.4,"silver")
for z,r in [(133,62),(196,60),(208,60),(272,63)]:_bead(z,r,2.6,"silver")
part("顶沿齿纹",(127,45,-31),"silver")
_bead(285,66,1.47)
for j in range(16):
    a=tau*j/16
    box((65*cos(a),65*sin(a),292),(7,11.5,11),"silver",bevel=1,rot=(0,0,j*22.5))
    for s in (-1,1):
        tube([(r*cos(a+s*q),r*sin(a+s*q),z) for r,q,z in
              [(59.3,.123,219),(60,.123,249),(60,.105,256),(60,0,265)]],.89,"silver",n=6)

part("尖顶罐盖",(0,0,92),"silver")
_revolve([(0,284),(59,284),(59,292),(48,313),(38,340),(29,374),(23,397),(27,408),
           (26,416),(20,420),(0,420)])
_bead(409,27,1.48)
_finial(420,10)
part("旋塞与流口",(0,-140,0),"iron")
rod((0,-58,145),(0,-109,145),7.2,"iron")
tube(_curve([(0,-107,145),(0,-124,140),(0,-127,127)]),6.6,"iron")
cyl((0,-97,154),8,35,"iron")
rod((-14,-97,174),(14,-97,174),3,"silver")


item("S15","珠边带盖盅","侍奉银器","四小足托起透明锥盅，低拱顶盖与口圈间嵌浅色珠饰，保留窄银线。","总高约240，平直杯面做切棱；透明盅与上下银套分开，装配留微隙。")
part("覆银小足",(0,0,-45),"silver")
for j in range(4):
    a=tau*j/4+pi/4
    ell((35*cos(a),35*sin(a),9),(5,5,9),"silver")
_revolve([(0,14),(41,14),(40,21),(34,24),(23,27),(17,34),(0,34)],"silver",n=12)
_bead(20,41,1.33)
part("节柄",(0,0,0),"silver")
_revolve([(0,32),(17,32),(15,41),(9,44),(11,52),(11,59),(9,65),(16,71),(19,81),(0,81)])
_bead(55,13,3.5,"glass")
part("多棱盅身",(0,0,48),"glass")
_cup([(20,77),(24,90),(30,144),(37,174),(37,183)],2.5,"glass",n=12)
part("花箍与嵌珠",(84,31,32),"silver")
for z,r in [(84,23),(172,37),(182,38)]:
    _bead(z,r,2.3,"silver")
    _bead(z-3,r,1.05)
for j in range(16):
    a=j*tau/16
    ell((37.5*cos(a),37.5*sin(a),177),(3.1,3.1,3.1),"ivory",n=10)
part("拱形盅盖",(0,0,118),"silver")
_revolve([(0,179),(32,179),(32,184),(41,184),(40,188),(34,193),(30,198),
          (15,205),(10,211),(0,211)])
_bead(190,40,1.23)
_finial(211,11.75,"silver")

