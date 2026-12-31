"""R01 06 全景配套寝具设计投影。按 mm 取形。"""
from draft import *
from math import *
def grid(fn,N,M,mat):
 v=[fn(i/N,j/M) for j in range(M+1) for i in range(N+1)]
 mesh(v,[(i,i+1,i+N+2,i+N+1) for j in range(M) for i in range(j*(N+1),j*(N+1)+N)],mat)
def column(x,y):
 # F01 — a compact square shoe, turned baluster, collar, pear-shaped wooden finial
 box((x,y,131),(154,154,262),'dark',9)
 base=[(0,240),(88,240),(88,277),(64,286),(65,330),(75,342),(67,367),(54,386),
 (58,487),(80,610),(76,659),(58,691),(46,696),(46,718),(61,730),(61,781),(55,800),
 (43,811),(47,996),(50,1185),(48,1410),(46,1768),(47,2138),(50,2386),
 (56,2400),(56,2433),(43,2452),(55,2519),(62,2580),(59,2649),(51,2688),
 (77,2702),(77,2740),(55,2752),(0,2752)]
 lathe((x,y,0),base,'wood',n=28)
 box((x,y,2840),(133,133,220),'dark',5)
 for z,R in [(277,87),(358,72),(703,52),(747,66),(790,62),(2419,61),(2722,81),(2942,92)]:
  ring((x,y,z),R,6,'pear',n=28)
 for z in [748,2725]:ring((x,y,z),66 if z<800 else 82,3,'patina',n=26)
 lathe((x,y,0),[(0,2946),(88,2946),(88,2963),(59,2979),(47,2996),(62,3016),(63,3030),(41,3043),(28,3062),(52,3084),(65,3110),(68,3130),(57,3158),(32,3180),(18,3208),(21,3221),(22,3233),(0,3250)],'wood',n=28)
def pleat(u,t):
 # standing height 2.80 m. Wider drape at hem and head than at tied waist
 w=157+232*(abs(t-.365)/.635)**1.22+112*max(0,1-t/.365)**2
 x=(u-.5)*w+57*t-50*sin(pi*t)
 y=(.54+.9*abs(.37-t))*(31*sin(tau*6*u+.95*t)+6*cos(26*pi*u-2*t))-12*t
 z=11+t*2790+10*(1-t)*cos(9*pi*u)
 return x,y,z
def tab(x,y,z):
 tube([(x,y,z),(x-28,y-7,z-15),(x-16,y-32,z-94),(x-18,y-38,z-139)],6,'lining',n=7)
 lathe((x-18,y-38,z-221),[(0,0),(23,0),(16,33),(9,57),(16,64),(15,76),(6,84),(0,84)],'madder',n=16)
 ring((x-18,y-38,z-169),10,2,'patina')
def pelmet(u,t):
 return ((u-.5)*2020,-11*cos(15*pi*u)+6*sin(41*pi*u+.7*t)+9*t,206-196*t+8*t*cos(14*pi*u))
def hem(f):
 for t in [.072,.912,.972]:tube([f(i/104,t) for i in range(105)],3.6,'madder' if t!=.912 else 'lining',7)
def knots(f):
 for j in range(28):
  a,b,c=f((j+.5)/28,.956)
  ell((a,b-1,c-7),(4,4,5),'lining',n=8)
def curtain(s):
 def f(u,t):
  x,y,z=pleat(u,t)
  return s*(836-x),-1358+y,z+70
 grid(f,72,24,'velvet')
 for u in [.005,.995]:tube([f(u,j/31) for j in range(32)],4,'madder',6)
 tube([f(i/48,.365) for i in range(49)],11,'lining',n=6)
 tab(*f(.63,.365))
def viewstrip(x0,y0,z0,width,height,kind=0):
 # Minuscule perspectival city skyline in a dark panel.
 def face(x,z,w,h,col,dy=0):
  box((x0+x*width,y0-dy,z0+z*height),(w*width,1.8,h*height),col)
 face(0,.48,1,.95,'ebony')
 for s in [-1,1]:face(s*.492,.505,.008,.992,'maple',2)
 for t in [.018,.97,.1]:face(0,t,.99,.017,'maple',2)
 for j in range(-5,6):
  u=j*.083;ht=[.51,.58,.32,.47,.41,.56,.61,.34,.73,.46,.36][j+5]
  face(u,.115+ht/2,.080,ht,'pear' if j%2 else 'maple',3)
  face(u+.028,.115+ht/2,.019,ht,'wood',4.8)
  poly([(x0+(u+v)*width,z0+(ht+p)*height) for v,p in [(-.041,.115),(.041,.115),(0,.229)]],y0-4,2,'fawn' if j%2 else 'pear')
  for m in range(2):
   for k in [-1,1]:face(u-.009+k*.014,.119+ht*(.48+.30*m),.009,.092,'ebony',6.6)
  face(u-.007,.216,.024,.196,'dark',6.6)
 for j in range(-2,3):
  x=x0+width*j*.085
  z=z0+height*.335
  box((x,y0-9,z),(width*.084,2,height*.44),'pear')
  box((x,y0-10.7,z0+height*.222),(width*.061,1.7,height*.218),'ebony')
  poly([(x+width*.0305*cos(i*pi/12),z0+height*(.33+.139*sin(i*pi/12))) for i in range(13)],y0-10.7,1.7,'ebony')
  face(j*.085,.552,.084,.031,'maple',12)
import decor
def bedding_panel(key,delta):
 for layer in catalog[key]['parts']:
  for points,faces,mat in layer['pieces']:
   catalog['F01']['parts'][-1]['pieces'].append((points+np.asarray(delta),faces,mat))
item('F01','茜绒四柱寝床','寝具','双节车木床柱与平帷檐围出深茜红帐内。白麻翻头落在石榴纹被面上。','床箱 2120 × 2840，柱顶高3250。D01 横帷独立挂墙，D06 和帐内藏点按原位复核。')
part('床箱与承条',(0,0,0),'wood')
box((0,0,330),(2120,2840,350),'wood',13)
for z in [163,197,466,491]:box((0,0,z),(2142,2850,17),'dark',4)
for x in [-710,0,710]:
 box((x,-1423,321),(659,15,205),'dark',4)
 for z in [230,413]:box((x,-1434,z),(623,3,4),'pear')
part('床头与内背幔',(0,2030,660),'velvet')
box((0,1352,782),(2060,120,1260),'dark',12)
grid(lambda u,t:((u-.5)*1998,1264+sin(36*pi*u)*16,772+2076*t),104,8,'velvet')
for sign in [-1,1]:
 part('左车木柱' if sign<0 else '右车木柱',(sign*1345,0,20),'wood')
 for y in [-1380,1380]:column(sign*1061,y)
part('顶架与直帷檐',(0,0,2080),'velvet')
box((0,0,2918),(2118,2814,57),'madder',9)
for s in [-1,1]:
 box((s*1061,0,2850),(98,2790,104),'dark',5)
 box((0,s*1380,2838),(2092,95,125),'wood',9)
 grid(lambda u,t:(s*(1068-16*cos(27*pi*u)),2700*(u-.5),2920-192*t),80,6,'velvet')
def front(u,t):
 x,y,z=pelmet(u,t);return (x,y-1449,z+2720)
grid(front,104,10,'velvet');hem(front);knots(front)
part('束帘与绸带',(-2670,-2710,-350),'velvet')
for s in [-1,1]:curtain(s)
part('软垫与翻麻被',(0,-215,988),'linenlight')
bedding_panel("D13",(0,-45,505))
for x in (-460,460):bedding_panel('D09',(x,852,729))
bedding_panel('D12',(0,-340,720))
part('石榴纹垂被',(864,-3380,1110),'madder')
bedding_panel('D10',(0,-1125,432))
item('F02','城景镶嵌床尾坐箱','寝具','低矮长箱配浅驼色薄垫。正面一幅回廊城景，边框退进深色胡桃木。','外包1120 × 530，座高496。箱盖后缘为结构分缝，无新交互。')
part('托座与短脚',(0,0,-215),'dark')
for u in [-481,481]:
 for v in [-194,194]:box((u,v,43),(92,99,86),'dark',7)
box((0,0,92),(1105,517,58),'wood',7)
box((0,0,120),(1086,503,18),'dark',4)
part('榫接空箱',(0,0,0),'wood')
for s in [-1,1]:
 box((s*513,0,261),(42,464,284),'wood',3)
 box((0,s*222,261),(996,43,284),'wood',3)
box((0,0,145),(1002,416,34),'dark')
part('城景镶片',(0,-554,0),'pear')
viewstrip(0,-245,141,969,242)
part('后铰与掀盖',(0,90,345),'wood')
box((0,0,412),(1120,530,53),'wood',5)
for s in [-1,1]:rod((s*355,253,395),(s*446,253,395),7,'patina')
part('驼色坐面',(0,0,705),'fawn')
box((0,0,465),(1097,500,62),'fawn',26)
for i in range(-4,5):
 for j in [-1,1]:ell((114*i,j*191,494),(7,7,2),'lining',n=8)
item('F19','丝绒束帘与系带','寝具','绒面从帐顶直落，窄绸带收在中下部。只有穗头保留一道暗铜箍。','左右帘成镜像，单幅高约2800。系点约在距幅底1028处，绕开 D05 铜钩受力面。')
part('外幅',(0,0,0),'velvet');grid(pleat,72,24,'velvet')
part('窄绸带',(0,-327,0),'lining')
tube([pleat(i/48,.365) for i in range(49)],11,'lining',n=6)
part('内卷包边',(501,0,0),'madder')
for u in [.005,.995]:tube([pleat(u,j/31) for j in range(32)],4,'madder',6)
part('绸穗与铜箍',(-564,-540,-22),'madder');tab(*pleat(.63,.365))
item('F20','直裁短帷檐','寝具','整幅茜色短帷檐，压明暗细绦。下缘随竖褶轻起伏，留出上方白焰横帷。','正面一幅净宽2020。两侧依顶架另裁，褶量向柱后收，不加金穗或尖垂片。')
part('丝绒面',(0,0,0),'velvet');grid(pelmet,104,12,'velvet')
part('衬布与缝边',(0,316,115),'lining')
grid(lambda u,t:(pelmet(u,t)[0],pelmet(u,t)[1]+6,pelmet(u,t)[2]),104,8,'lining')
part('三道细绦',(0,-320,137),'madder');hem(pelmet)
part('包边暗扣',(0,0,-229),'lining');knots(pelmet)

