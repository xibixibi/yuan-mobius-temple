"""R01 宗座宫版 · 读写与梳理。毫米，前视方向为 -Y。墨线表示版心节奏，正文不在模型中定稿。"""
from draft import *
from math import sin, cos, pi, sqrt, radians


def rim(x, y, z, w, d, r, metal="gold"):
    tube([(x+i*w/2, y+j*d/2, z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))],r,metal)


def flower(x,y,z,r,mat="gold"):
    for j in range(8):
        t=pi*j/4
        a=r*(.729 if j%2 else 1)
        mesh([(x+a*(u*cos(t)-v*sin(t)),y+a*(u*sin(t)+v*cos(t)),z) for u,v in
              [(.13,0),(.46,.163),(.81,.102),(1,0),(.81,-.1),(.46,-.16)]], [tuple(range(6))],mat)
    box((x,y,z+.013*r),(.23*r,.23*r,.053*r),mat,0,(0,0,45))


def slab(xs, low, high, depth, mat):
    """Closed book sections, sampled in X. Keep slope continuity by sharing vertices."""
    vertices=[]
    faces=[]
    for i,x in enumerate(xs):
        for z,y in ((low(x),-depth/2),(low(x),depth/2),(high(x),depth/2),(high(x),-depth/2)):
            vertices.append((x,y,z))
        if i:
            k=4*i
            for j in range(4):
                l=(j+1)%4
                faces.append((k-4+j,k-4+l,k+l,k+j))
    mesh(vertices,faces+[(3,2,1,0),tuple(range(len(vertices)-4,len(vertices)))],mat)



def diamond(x,y,z,r,metal="gold"):
    tube([(x+r*a,y+1.22*r*b,z) for a,b in [(1,0),(0,1),(-1,0),(0,-1),(1,0)]],max(.18,.025*r),metal,6)
    flower(x,y,z,r*.696,metal)

def cap(x,y,z,s,t,w):
    pts=[(x+s*a*w,y+t*b*w,z) for a,b in [(0,0),(1,0),(.95,.19),(.76,.30),(.66,.49),(.49,.66),(.30,.76),(.19,.95),(0,1)]]
    mesh(pts,[(0,i,i+1) for i in range(1,len(pts)-1)],"patina")
    for i in (2,4,6):
        a,b,h=pts[i]
        cyl((a,b,h+.23),w*.054,.53,"patina",n=10)
    cyl((x+s*w*.24,y+t*w*.24,z+.72),w*.14,1.5,"patina",n=16)

item("P01","铜扣手抄本","读写","褐皮包木，斜交压纹围一枚小铜章，前口留窄双扣。","平放。按板厚包皮，皮脊圆缓，缝线隆起，扣舌留活口。")

part("下封板",(0,0,-178),"leather")
box((0,0,3),(190,256,6),bevel=2)
part("缝订书芯",(0,0,0),"parch")
box((-1,0,23),(181,246,34),bevel=1)
for h in range(10,39,5):
    for side in [-1,1]:
        box((-1,side*123,h),(180,.65,.6),"ochre")
    box((89.5,0,h),(.5,245,.6),"ochre")
part("起棱圆脊",(-78,0,14),"leather")
ell((-93,0,23),(10,124,22))
box((-93,0,23),(8,254,39),bevel=3)
for y in [-103,-61,0,61,103]:
    rod((-94,y-3,23),(-94,y+3,23),10,"brown")
    tube([(-93-10.5*sin(j*pi/20),y,23-21*cos(j*pi/20)) for j in range(21)],1.2,"patina")
part("压花褐皮封面",(0,0,162),"leather")
box((0,0,43),(190,256,6),bevel=2)
for k in [12,17]:
    rim(0,0,46,190-2*k,256-2*k,.84,"brown")

for r,col in [(31,"patina"),(27,"brown")]:
    cyl((0,0,46.7),r,1.2 if r==36 else 1.39,col,n=40)
for i in range(16):
    ell((30*cos(i*pi/8),30*sin(i*pi/8),47.5),(1.81,1.81,.72),"patina",n=8)
for sign in [-1,1]:
    stalk=[(sign*16*sin(pi*j/25),-22+44*j/25,47.5) for j in range(26)]
    tube(stalk,.9,"patina",6)
    for i in range(4):
        x,y,z=stalk[5+5*i]
        ell((x-sign*4,y+2,z),(6,1.64,.32),"patina",(0,0,-36*sign),10)
tube([(0,-23,47.62),(0,22,47.62)],.82,"patina",6)
for i in [-1,1]:
    for j in [-1,1]:
        for k in [0,6]:
            tube([(i*67,j*(46+k),46.3),(i*(29-k),j*93,46.3),(0,j*(102+k),46.3)],.71,"brown",6)
            tube([(i*(49+k),0,46.3),(i*(22+k),j*39,46.3),(0,j*(49+k),46.3)],.69,"brown",6)

for i in [-1,1]:
    for j in [-1,1]:
        cap(93*i,126*j,46.4,-i,-j,33)

part("扣带与桥扣",(108,0,62),"patina")
for j in [-1,1]:
    box((97,j*71,24),(4,15,43),"brown",1)
    for h in [3,47]:
        box((84,j*71,h),(31,15,3),bevel=1)
        cyl((73,j*71,h+1.38),4,1,"patina")


item("P02","展开的彩饰经书","读写","书页从装订沟拱起，左页白蔓瓶花，右页留红色行首。","两侧厚薄有差，边饰按 T05 随纸弯曲。安放于 P05 斜板。")
part("摊开封壳",(0,0,-245),"leather")
for side in [-1,1]:
    box((side*119,0,4),(236,318,8),bevel=3)
box((0,0,5),(19,316,10),bevel=4)
for y in [-143,143]:
    for i in [-1,1]:
        box((i*228,y,4.3),(21,34,8.5),"brass",2)
def page(x):
    s=abs(x)/230
    return 25+((14 if x<0 else 9)*(1-(1-s)**8))+12*sin(pi*s)
for side in [-1,1]:
    part("左页书芯" if side<0 else "右页书芯",(side*72,0,0),"parch")
    xx=sorted([side*(1+229*i/32) for i in range(33)])
    slab(xx,lambda x:8.1,page,304,"parch")
    for i in range(1,6):
        for j in [-1,1]:
            tube([(x,j*152,8+(page(x)-8)*i/6) for x in xx],.39,"ochre",6)
        box((side*230,0,8+(page(230*side)-8)*i/6),(.5,303,.65),"ochre")
    slab([.976*x for x in xx],lambda x:page(x)+.08,lambda x:page(x)+1.15,300,"ivory")
part("彩绘与金箔",(0,0,248),"gold")
def illuminated(points,w,col):
    tube([(x,y,page(x)+1.48) for x,y in points],w,col,6)
for sign in [-1,1]:
    for inset,col,width in [(13,"ochre",1.24),(18,"madder",.83)]:
        x1,x2=sign*(inset+7),sign*(227-inset)
        for j in [-1,1]:
            illuminated([(x1+(x2-x1)*i/18,j*(147-inset)) for i in range(19)],width,col)
        for x in [x1,x2]:
            illuminated([(x,147-inset),(x,inset-147)],width,col)
# T05 石蓝画地上留白蔓。色层沿左页拱面展开。
xx=[-196+i*160/40 for i in range(41)]
mesh([(x,y,page(x)+1.39) for x in xx for y in (-106,106)],[(i,i+1,i+3,i+2) for i in range(0,80,2)],'slate')
def line(points,w,col):
    tube([(x-116,y,page(x-116)+1.96) for x,y in points],w,col,6)
for sign in [-1,1]:
    for x in [sign*28,sign*203]:
        illuminated([(x,-122),(x,122)],3.9,'slate')
        illuminated([(x+2.3*sin(j*pi/7),-121+2.42*j) for j in range(101)],.94,'ivory')
    for row in [-49,32]:
        pts=[(sign*(38+(34-j*.28)*cos(j*.114)),row+(34-j*.28)*sin(j*.114)) for j in range(93)]
        line(pts,1.8,'ivory')
        for idx in range(5,54,9):
            x,y=pts[idx]
            line([(x,y),(x+sign*4,y+6),(x+sign*11,y+9)],2.31,'sage' if idx%2 else 'ochre')
        x,y=pts[-1]
        line([(x+5*cos(a*pi/10),y+5*sin(a*pi/10)) for a in range(21)],3.5,'madder')
    line([(sign*x,y) for x,y in [(0,-16),(11,-4),(8,4),(16,13),(7,18),(7,28),(12,32),(0,32)]],3.1,'ochre')
    line([(0,29),(0,64),(25*sign,78),(36*sign,64)],1.84,'ivory')
line([(13*cos(i*pi/20),80+13*sin(i*pi/20)) for i in range(41)],2.1,'ochre')

# Two columns of broken rubrication. Keep all teaching text nonsemantic.
for j in range(19):
    y=112-12.35*j
    for k in (0,1):
        if not k and j<4:continue
        x=40+k*85
        for m in range(4):
            a=x+m*17
            illuminated([(a,y),(a+10+(m*11+j)%6,y)],1.03,"madder" if j%6==0 else "ink")
illuminated([(40,70),(93,70),(93,117),(40,117),(40,70)],2.7,"slate")
illuminated([(66+(.8+j/3)*cos(j*pi/21),94+(.8+j/3)*sin(j*pi/21)) for j in range(57)],1.95,"gold")
for s in [-1,1]:
    for j in range(11):
        x=s*(40+j*15)
        for y in [-127,127]:
            illuminated([(x+4*cos(t*pi/2),y+4*sin(t*pi/2)) for t in range(5)],1.23,"slate" if j%2 else "madder")

item("P03","削管羽毛笔","读写","长管留空握持，顶段留偏斜羽瓣，窄尖剖缝收墨。","按根部落点定位。两片羽瓣需保留卷度，羽缝透光。")
def quill(z):
    u=z/288
    return (59*u*u-11*u,9*sin(pi*u)+8*u*u,z)
part("削口与墨痕",(0,0,-42),"ink")
for s in [-1,1]:
    poly([(.18*s,0),(s*2.52,8),(s*2.47,16),(s*.26,16)],.94,1.35,"horn")
    rod((.14*s,.94,.2),(s*1.46,.94,5),.17,"ink")
part("中空羽轴",(0,0,0),"horn")
for j in range(32):
    z=15+273*j/32
    rod(quill(z),quill(z+273/32),2.52-2.14*(j/32)**1.36,"horn",10)
for s in [-1,1]:
    part("左侧羽瓣" if s<0 else "右侧羽瓣",(s*78,0,0),"feather")
    def barb(t,f):
        z=114+173*t
        hh=(1-t)**.61*(sin(t*pi*.94)+.22)
        w=hh*(28 if s<0 else 21)
        x,y,z=quill(z)
        return (x+s*(.88+w*f),y-8.1*hh*sin(f*pi)+s*f*(5-10*t),z+hh*(31*f+10*f*f))
    for i in range(50):
        gap=.52 if i in ([11,12,30,39] if s<0 else [7,19,20,32]) else .035
        vertices=[]
        for k in range(7):
            f=k/6
            for t in [(i+.02)/50,(i+1-gap*f)/50]:
                vertices.append(barb(t,f))
        mesh(vertices,[(2*q,2*q+1,2*q+3,2*q+2) for q in range(6)],"feather")
        if i%4==0:
            tube([barb((i+.02)/50,k/6) for k in range(7)],.23,"white",5)




item("P04","旧铜梨腹墨盂","读写","矮足承圆腹，窄口与小盖同心，底缘错一线银。","盂身留腔，取下盖后将 P03 插入束口，口缘按执笔方向磨浅。")
part("外撇矮足",(0,0,-47),"patina")
lathe((0,0,0),[(0,3),(32,3),(36,0),(43,0),(44,3),(43,5),(38,7),(34,10),(0,10)])
ring((0,0,5),42.65,.57,"silver")
part("圆腹束口",(0,0,0),"patina")
lathe((0,0,0),[(0,9),(33,9),(39,14),(41,23),(40,32),(36,41),(29,49),(21,55),(18,59),(18,64),(22,65),(22,69),(14,69),(14,57),(23,49),(31,40),(36,31),(37,20),(32,14),(0,14)])
for radius,h in [(37,13),(39,16),(17.8,62),(21.7,67)]:ring((0,0,h),radius,.69,"bronze")
part("腹部浅棱",(94,0,-19),"bronze")
for i in range(12):
    a=i*pi/6
    tube([(rho*cos(a),rho*sin(a),z) for rho,z in [(40,19),(41,23),(40,32),(36,41),(29,49),(21,55)]],.49,"bronze",6)
part("墨液",(-86,0,-31),"ink")
lathe((0,0,0),[(0,14),(31,14),(36,20),(35,31),(33,37),(0,37)])
part("提钮小盖",(0,0,56),"patina")
lathe((0,0,0),[(0,66),(13,66),(13,69),(23,69),(23,72),(15,74),(9,79),(5,79),(5,84),(0,84)])
ell((0,0,84),(6,6,4),"bronze")

item("P05","斜面读书架","读写","胡桃木二十四度倾板，两侧肋开圆拱，前唇嵌梨木小廊。","板面五百二十乘三百五十毫米，正面低后沿高，书脊居中。")
part("座板",(0,0,-151),"dark")
box((0,0,10),(500,320,20),bevel=5)
box((0,0,21),(478,310,7),"wood",2)
part("双侧木托",(0,0,0),"wood")
ang=radians(24)
def desk(u,h):
    return (u*cos(ang)-h*sin(ang),111+u*sin(ang)+h*cos(ang))
for x in [-205,205]:
    a,b=desk(-147,-10),desk(147,-10)

    # Two ribs, each divided under the plane into stone-arch-profiled wedges.
    def archbot(y):
        return 24+51*sqrt(max(0,1-(y/94)**2))
    coords=[a[0]]+[-94+j*188/22 for j in range(23)]+[b[0]]
    for yy,zz in zip(coords,coords[1:]):
        vertices=[(x+s,y,z) for s in [-13,13] for y,z in [(yy,archbot(yy)),(zz,archbot(zz)),(zz,111+zz*sin(ang)/cos(ang)-10/cos(ang)),(yy,111+yy*sin(ang)/cos(ang)-10/cos(ang))]]
        mesh(vertices,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])

    for y in [-111,111]:
        cyl((x,y,22),6,28,"ebony")
part("斜置台面",(0,0,199),"wood")
box((0,0,111),(520,350,20),bevel=4,rot=(24,0,0))
for x in [-244,244]:
    rod((x,*desk(-164,10)),(x,*desk(164,10)),1.36,"maple")
part("挡书唇",(-44,-195,97),"dark")
box((0,*desk(-164,24)),(502,17,28),bevel=3,rot=(24,0,0))
box((0,*desk(-154,20)),(477,3,16),"madder",1,(24,0,0))
part("异木镶片",(397,0,16),"pear")
for j in [-1,1]:
    rod((-231,*desk(-173,24+j*9)),(231,*desk(-173,24+j*9)),.68,"maple",6)
for i in range(-8,9):
    x=26*i
    pts=[(x-9,*desk(-173,16)),(x+9,*desk(-173,16))]+[(x+9*cos(j*pi/9),*desk(-173,22+9*sin(j*pi/9))) for j in range(10)]
    mesh(pts,[tuple(range(12))],"pear")
    tube([(x+6*cos(j*pi/9),*desk(-173.5,22+6*sin(j*pi/9))) for j in range(10)],.92,"ebony",6)
for i in range(-6,7):
    for j in [-1,1]:
        x=31*i
        poly([(x-15,11),(x,4),(x+15,11),(x,17)],160*j,1.7,"maple" if i%2 else "pear")

item("P06","旧铜天球仪","读写","铜环三层相交，十二刻点围黄道，中央悬一枚石蓝小球。","底座与叉托固定，极轴及环架独立。总高控制在书柜层距以内。")
part("木座",(0,0,-70),"dark")
lathe((0,0,0),[(0,0),(77,0),(80,4),(80,10),(67,14),(65,21),(36,23),(0,23)])
ring((0,0,11),75,1.2,"maple")
ring((0,0,20),66,1.2,"pear")
for j in range(24):
    a=j*pi/12
    mesh([(radius*cos(a+t),radius*sin(a+t),23-(radius-36)/15) for radius,t in [(38,0),(48,.09),(60,0),(48,-.09)]],[(0,1,2,3)],"pear" if j%2 else "maple")
part("叉托",(0,0,-29),"patina")
lathe((0,0,0),[(0,23),(36,23),(34,25),(23,28),(17,32),(21,37),(20,41),(12,43),(13,47),(19,51),(15,57),(0,59)])
for s in [-1,1]:
    tube([(s*99*sin(t*pi/32),0,164-114*cos(t*pi/32)) for t in range(17)],4,"patina")
    cyl((s*99,0,164),7,25,"patina",(0,90,0))
part("子午环",(0,0,13),"patina")
ring((0,0,164),90,4,"patina",(90,0,0),64)
for j in range(72):
    t=j*pi/36
    rod((87*cos(t),-3,sin(t)*87+164),((92 if j%3 else 96)*cos(t),-3,164+(92 if j%3 else 96)*sin(t)),.68,"patina",6)
for i in range(24):
    t=i*pi/12
    ell((90*sin(t),-3.6,164+90*cos(t)),(1.75,1,1.75),"patina",n=10)
part("赤道与黄道",(0,0,188),"patina")
ring((0,0,164),80,3.3,"patina",(0,0,0),60)
ring((0,0,164),72,4.2,"patina",(25,0,0),60)
for side in [-1,1]:
    rod((side*66,0,164),(side*91,0,164),2.7,"patina",12)
    cyl((side*72,0,164),5.27,4,"patina",(0,90,0),n=12)
    cyl((side*80,0,164),4.81,4,"patina",(0,90,0),n=12)
for j in range(12):
    a=pi*j/6
    ell((72*cos(a),72*sin(a)*cos(radians(25)),164+72*sin(a)*sin(radians(25))),(4,4,4),"slate",n=10)
part("极轴与天球",(218,0,87),"slate")
rod((0,0,65),(0,0,263),3,"patina")
ell((0,0,164),(28,28,28),"slate")
for z in [145,183]:ring((0,0,z),20.6,1,"patina")
for i in range(4):
    ring((0,0,164),28,.74,"patina",(90,0,i*45))
for z in [66,262]:ell((0,0,z),(6,6,7),"patina")


item("P07","系带羊皮卷","读写","横卧胡桃木轴，两端梨木瘤钮嵌乌木圈，卷腰束茜色带。","沿轴向保留轻微翘曲，木端帽单独车制，散卷交界处留缝。")
part("卷轴芯",(0,0,-67),"dark")
rod((-157,0,26),(157,0,26),9)
part("羊皮卷层",(0,0,0),"parch")
for j in range(3):
    rod((-131+j,0,26),(131-j,0,26),13+6*j,"parch" if j!=1 else "ivory",36)
for s in [-1,1]:
    tube([(129.6*s,(22-.3*i)*cos(.25*i),(22-.3*i)*sin(.25*i)+26) for i in range(34)],.65,"ochre")
# Folded upper margin, upper and lower ink rules and an undecorated field.
for j in range(18):
    a=j*pi/18
    x1=117*cos(a)
    tube([(x1,25.2*cos(u/20),26+25.2*sin(u/20)) for u in range(10,17)],.46,"ochre",5)
for s in [-1,1]:
    ring((s*114,0,26),25.05,.64,"madder",(0,90,0))
    ring((s*119,0,26),25.05,.42,"silk",(0,90,0))
part("双端轴头",(0,0,-141),"pear")
for j in [-1,1]:
    lathe((132*j,0,26),[(9,0),(17,0),(19,4),(17,8),(8,11),(9,15),(14,20),(13,23),(9,27),(0,29)],"pear",(0,j*90,0))
    ring((136*j,0,26),19,.92,"ebony",(0,90,0))
    ring((151*j,0,26),13.6,.67,"maple",(0,90,0))
part("系带与绳结",(0,0,77),"madder")
cyl((0,0,26),26,26,"madder",(0,90,0))
for j in [-1,1]:
    ring((11*j,0,26),25.66,.34,"silk",(0,90,0))
    tube([(j*4,-19,42),(j*17,-29,46),(j*31,-33,42),(j*25,-30,37),(0,-20,42)],2.5,"madder")
ell((0,-21,42),(7,5,5),"velvet")



item("P08","胡桃木笔床","读写","长舟形浅槽，两端低挡开半圆缺口，羽尖出挑。","书案余料制作，槽边嵌枫木，窄肩嵌乌木细片。")
part("槽板",(0,0,-41),"dark")
poly([(-71,2),(-64,0),(64,0),(71,2),(71,7),(-71,7)],0,37)
rim(0,0,7.12,123,24,.46,"maple")
for i in range(-6,7):
    for j in [-1,1]:
        mesh([(i*9+x,j*(15+y),7.1) for x,y in [(-4,0),(0,2),(4,0),(0,-2)]],[(0,1,2,3)],"pear" if i%2 else "maple")
part("开口托肩",(0,0,0),"wood")
for x in [-58,58]:
    for j in range(24):
        y=(j-11.5)*1.5
        h=12-7*sqrt(max(0,1-(y/7.5)**2))
        box((x,y,7+h/2),(11,1.51,h),bevel=.37)
    tube([(x,7.5*cos(j*pi/24),19-7*sin(j*pi/24)) for j in range(25)],.69,"ebony")
part("贴身软衬",(0,0,36),"madder")
box((0,0,7.78),(97,21,1.42),bevel=.53)
for x in [-42,42]:rod((x,-8,8.62),(x,8,8.62),.47,"maple",6)

item("P09","软皮习字簿","读写","棕色软皮折过书口，麻线交缝，皮带穿双缝收紧。","装订孔与缝线对位，系带压出浅痕，内页不写正文。")
part("软皮封底",(0,0,-126),"leather")
box((0,0,1.5),(145,198,3),bevel=1.25)
part("折页",(0,0,0),"parch")
for j in range(5):
    box((.34*(j%2),0,4.1+j*2.2),(137+j*.37,192+j%3,2.17),"parch" if j%2==0 else "ivory",.51)
part("软皮折封",(0,0,117),"leather")
box((0,0,15.5),(145,198,3),bevel=1.25)
rim(3,0,17,114,178,.45,"brown")
part("折口与皮带",(109,5,49),"brown")
mesh([(x,y,17.39) for x,y in [(72,-96),(72,96),(31,72),(24,0),(31,-72)]],[(0,1,2,3,4)],"leather")
box((72,0,9),(2,191,17),"leather",.7)
box((0,0,18.14),(145,12,1.27),bevel=.36)
for x in [-24,38]:
    box((x,0,18.47),(12,21,1.81),"leather",.54)
    for y in [-8,8]:rod((x-4,y,19.45),(x+4,y,19.45),.44,"flax",6)

part("麻线书脊",(-111,0,79),"flax")
for y in [-79,-54,-14,11,52,77]:
    tube([(-61,y,0.7),(-73,y,.9),(-74,y+5,16),(-61,y+5,17.4),(-61,y,.7)],1.08,"flax")



item("P10","菱花尖椭铜印","读写","尖椭印牌背起脊，内缘双线绕一周卷珠，中央八瓣花。","印版朝上示纹。成品阴刻反纹，压蜡后与 P14 印痕相合。")

part("铸造背脊",(0,0,-50),"patina")
poly([(-4,0),(4,0),(6,16),(-6,16)],0,36)
ring((0,18,8),6,2,"bronze",(0,90,0))
part("两尖印版",(0,0,0),"patina")
vs=[(s*21.5*(1-(2*i/32-1)**2),72*i/32-36,z) for i in range(33) for z,s in [(16,-1),(16,1),(21,1),(21,-1)]]
mesh(vs,[(4*i+j,4*i+(j+1)%4,4*i+(j+1)%4+4,4*i+j+4) for i in range(32) for j in range(4)])
part("印面雕纹",(0,0,64),"bronze")
for r in [.93,.735]:
    tube([(s*r*21.5*(1-t*t),36*t*r,21.15) for s in [1,-1] for j in range(33) for t in [(j/16-1)*s] if not(s==-1 and j==0)],.44,"bronze",6)
def beadline(y,z,m):
    for i in range(15):
        t=i/7.5-.932
        for j in [-1,1]:
            x=j*17.62*(1-t*t)
            tube([(x+j*.94*cos(a*pi/6),y+30*t+1.18*sin(a*pi/6),z) for a in range(13)],.23,m,5)
beadline(0,21.23,"brass")
diamond(0,0,21.3,13.9,"bronze")


item("P11","铸铜环耳小铃","读写","下缘外撇，壳体压浅棱，旧铜提耳接扁圆肩。","铜铃按案头尺度缩小，钟舌悬于内耳，不突出口沿。")
part("钟铜铸壳",(0,0,0),"patina")
lathe((0,0,0),[(44,0),(48,0),(48,4),(42,7),(36,13),(29,25),(24,35),(18,42),(10,45),(0,45),(0,42),(12,41),(21,34),(25,24),(32,12),(40,5),(44,0)])
for r,h in [(46,4),(36,13),(31,21),(25,34),(17,42)]:ring((0,0,h),r,.89,"bronze")
for j in range(12):
    t=j*pi/6
    tube([(r*cos(t),r*sin(t),h) for r,h in [(38,11),(36,13),(29,25),(24,35),(18,42)]],.64,"bronze",6)
part("铃舌与吊环",(0,0,-73),"patina")
ring((0,0,37),5,1.52,"patina",(90,0,0))
rod((0,0,33),(0,0,12),2.1)
ell((0,0,12),(7,7,7),"iron")
part("一体提耳",(0,0,52),"bronze")
lathe((0,0,45),[(0,0),(11,0),(10,4),(8,6),(0,6)])
ring((0,0,62),14,3.7,"bronze",(90,0,0))
ring((0,-3.6,62),14,.81,"patina",(90,0,0))


item("P12","双面疏密梳","梳理","上下两面梳齿，纵向护边，中央浅雕橄榄枝隔开疏密齿。","用仿骨替代馆藏象牙，中央镶银枝，无真实象牙。")
part("仿骨梳心",(0,0,0),"bone")
box((0,0,3),(151,36,6),bevel=1.25)
for j in [-1,1]:
    for q in [-1,1]:
        box((j*65,q*39,3),(21,43,6),bevel=1.42)
        box((j*65,q*39,6.13),(16,35,.45),"ivory")
        ell((j*65,q*39,6.48),(3,10,.41),"silver",n=10)
part("疏齿",(0,79,0),"bone")
for j in range(17):
    x=(j-8)*6.17
    lathe((x,17.4,3),[(0,0),(2.42,0),(2.04,32),(1.33,41),(0,43)],"bone",(-90,0,0),10)
part("密齿",(0,-78,0),"bone")
for j in range(44):
    x=(j-21.5)*2.402
    lathe((x,-17.7,3),[(0,0),(.96,0),(.73,34),(.53,41.6),(0,42.72)],"bone",(90,0,0),8)
part("银叶与暗边",(0,0,113),"silver")
for sign in [-1,1]:
    tube([(i*sign,6*sin(pi*i/34),6.33) for i in range(69)],.55,"ebony",6)
    for i in range(8):
        x=sign*(5+i*8)
        y=6*sin(pi*abs(x)/34)
        for j in [-1,1]:
            ell((x+2*sign,y+3*j,6.42),(4.7,1.3,.48),"silver",(0,0,48*sign*j),10)
for j in [-1,1]:rod((-74,j*15,6.34),(74,j*15,6.34),.49,"ebony")

item("P13","厚板大部头","读写","厚木板蒙深褐皮，四条压皮横肋，铜护角与双扣束紧书口。","保留前口双扣，书脊以横肋分段，按书格高度控制体量。")
part("厚册书芯",(0,0,0),"parch")
box((0,4,165),(78,220,318),bevel=2)
for x in range(-37,38,4):
    box((x,4,324),(.68,218,.42),"ochre")
for side in [-1,1]:
    part("左书板" if side<0 else "右书板",(side*185,0,0),"leather")
    box((43*side,0,165),(8,242,330),"leather",2.5)
    tube([(47*side,y,z) for y,z in [(-92,20),(98,20),(98,310),(-92,310),(-92,20)]],1,"brown")
    for j in [-1,1]:
        for k in [-1,1]:
            box((47.8*side,j*98,165+k*144),(3.4,46,42),"patina",1.31)
            cyl((50*side,j*95,165+k*141),6.43,2.26,"bronze",(0,90,0))
    cyl((47.7*side,0,165),37,3.34,"patina",(0,90,0))
    for j in [-1,1]:
        for k in [-1,1]:
            tube([(side*47.3,j*72,165),(side*47.3,j*13,165+k*101),(side*47.3,0,165+k*118)],.75,"brown",6)
    for r in [16,28]:
        ring((side*49.6,0,165),r,1.17,"bronze",(0,90,0),24)
    ell((side*50,0,165),(2.45,9,9),"ebony",n=12)
part("蒙皮缝合脊",(0,-232,-225),"leather")
ell((0,-111,165),(46,17,164),"leather")
for z in [46,119,212,284]:
    tube([(45*cos(i*pi/16),-112-16*sin(i*pi/16),z) for i in range(17)],4.4,"brown")
part("前口双扣",(0,210,202),"patina")
for h in [64,262]:
    box((0,120,h),(98,5,17),"leather",2)
    for j in [-1,1]:
        box((48*j,105,h),(4,32,18),"patina",1)
        cyl((50*j,96,h),3.8,3,"bronze",(0,90,0))

item("P14","无字散页与封函","读写","淡色散页稍微错开，折角处留叠层，朱蜡压出细边。","羊皮纸自折，露出茜色系绳。印模对应 P10，封函不题字。")
part("散页",(0,0,-72),"parch")
for j in range(3):
    box((j*4-4,0,.44+j*.85),(209,282,.84),"parch" if j!=1 else "ivory",.28,(0,0,j*4-4))
part("自折信函",(0,0,43),"parch")
box((0,0,4.3),(177,109,3.5),"parch",1.45)
for i in [-1,1]:
    box((i*45,0,6.34),(86,104,.58),"ivory",.12)
    rod((i*88,-49,5.25),(i*88,49,5.25),1.4,"parch",8)
part("收折与封舌",(0,0,139),"parch")
box((0,21,7),(175,65,.71),"parch",.28)
rod((-86,53,5.42),(86,53,5.42),1.83,"parch",8)
tube([(-87,-11.53,7.37),(87,-11.53,7.37)],.47,"ochre")
box((0,-12,7.8),(19,58,.84),"ivory",.21)
for i in [-1,1]:
    tube([(i*9,-40,8.21),(i*9,15,8.21),(i*6,41,7.7)],.41,"flax",6)
    tube([(i*4,-33,8.45),(i*11,-37,8.12),(i*18,-42,8.44),(i*35,-47,7.9)],.87,"madder",6)
part("朱蜡印",(0,0,218),"sealwax")
mesh([(s*21.5*(1-(i/12-1)**2),i*3-44,z) for i in range(25) for z,s in [(7,-1),(7,1),(12,1),(12,-1)]],
    [(4*i+j,4*i+(j+1)%4,4*i+(j+1)%4+4,4*i+j+4) for i in range(24) for j in range(4)],"sealwax")
for r in [.74,.975]:
    tube([(s*r*21.5*(1-t*t),t*36*r-8,11.82) for s in [-1,1] for j in range(25) for t in [s*(j/12-1)] if not(s==1 and j==0)],1.13,"sealwax")
beadline(-8,12.1,"rose")
diamond(0,-8,12.23,13.9,"rose")

item("P15","双扇写蜡板","读写","掌中双扇蜡板，合页外背嵌枫木圆拱廊和梨木竖柱。","每叶一百一十七乘七十八毫米，仿骨护边，合拢前取出刻笔。")
part("两叶薄板",(0,0,-74),"wood")
for x in [-41,41]:
    box((x,0,2.05),(78,117,2.30),"wood",1.11)
part("仿骨框",(0,0,0),"bone")
for x in [-41,41]:
    for j in [-1,1]:
        box((x+j*36.5,0,4.69),(5,117,3.08),"bone",.48)
        box((x,j*55.53,4.69),(68,5.91,3.08),"bone",.48)
part("两面着蜡",(0,0,91),"wax")
for x in [-41,41]:box((x,0,4.13),(67.9,104.82,1.86),"brown",.46)
part("缝叶铜轴",(110,0,108),"patina")
for y in [-35,35]:
    box((0,y,3.1),(12,15,2.25),bevel=.4)
    rod((0,y-9,4),(0,y+9,4),2.1,"patina")
part("异木圆拱廊",(-84,0,-179),"maple")
for x in [-41,41]:
    for i in [-1,1]:
        for k in [-1,1]:
            x1,y1=x+i*17,k*27
            path=[(x1-14,y1-22,.46)]+[(x1-14*cos(j*pi/20),y1+8+14*sin(j*pi/20),.46) for j in range(21)]+[(x1+14,y1-22,.46)]
            tube(path,.45,"maple",6)
            for sign in [-1,1]:
                box((x1+sign*11.5,y1-8,.5),(2.34,28,.92),"pear",.25)
                box((x1+sign*11.5,y1+7,.5),(4.2,3,.92),"ebony",.25)

item("P16","双头铜刻笔","读写","旧铜细杆留多面握位，尖头写字，扁刃抹平蜡面。","横置全长一百二十四毫米，随 P15 单独收纳。")
part("笔杆",(0,0,0),"patina")
lathe((-32,0,4),[(0,0),(2.7,0),(2.55,14),(2.91,28),(2.48,46),(2.68,68),(0,68)],"patina",(0,90,0),8)
for x in [-29,-26,19,23,31]:
    ring((x,0,4),2.84,.38,"bronze",(0,90,0),16)
part("刻写针尖",(42,0,23),"bronze")
lathe((36,0,4),[(0,0),(2.68,0),(1.94,10),(.36,25),(0,26)],"bronze",(0,90,0))
part("扁平刮头",(-43,0,23),"bronze")
lathe((-32,0,4),[(0,0),(3.19,0),(3.12,10),(0,10)],"bronze",(0,-90,0))
mesh([(-42,-2,2),(-42,2,2),(-42,2,6),(-42,-2,6),(-62,-5,3.25),(-62,5,3.25),(-62,5,4.75),(-62,-5,4.75)],
     [(0,1,2,3),(4,7,6,5),(0,4,5,1),(2,6,7,3),(0,3,7,4),(1,5,6,2)],"bronze")
