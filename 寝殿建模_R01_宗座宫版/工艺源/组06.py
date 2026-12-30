Gl='glass'
def shell(p,k=Ag,d=1.8,n=64,df=None):
 return wheel(p+[(r-d,z) for r,z in p[:0:-1]],k,n,'折返内壁',deform=df)
def ribprofile(p,z):return np.interp(z,[q[1] for q in p],[q[0] for q in p])
def vase():
 part('双阶卷足')
 wheel([(49,0),(50,2),(50,5),(47,8),(39,11),(36,18)])
 part('鼓腹与卷唇')
 p=[(36,15),(42,24),(63,37),(76,52),(85,72),(90,94),(90,109),(87,125),(78,144),(61,161),(44,176),(37,187),(35,198),(35,207),(38,217),(44,226),(51,236),(53,246),(50,250)]
 body=shell(p,d=2.5,n=88)
 ring(50,239,2.8);ring(50,247,2.6)
 part('腹下剑叶')
 for i in range(24):
  def fn(u,v,h):return polar(ribprofile(p,v)+1.58*h,tau*i/24+u/90,v)
  frond(fn,0,40,1,85 if i%2 else 72,9)
 ring(88,123,1.25);ring(86,129,1)
 C.view_layer.update()
 a,b=bbox(C.scene.objects)
 for v in body.data.vertices:
  x,y,z=v.co*1000
  r=hypot(x,y)
  if abs(r-32.5)<.01 or (abs(z-250)<.01 and abs(r-47.5)<.01):
   v.co.x*=float((b[0]-a[0])/.18308);v.co.y*=float((b[1]-a[1])/.18308)
 body.data.update()
def jug():
 part('酒水壶胎与挑唇')
 p=[(54,0),(61,4),(64,12),(78,23),(89,47),(92,71),(91,93),(83,116),(66,133),(48,146),(40,158),(39,174),(45,197),(51,214),(60,227),(63,230)]
 def lip(r,z,t,j):
  a=max(0,(z-198)/32)**2*max(0,cos(t))**7
  return (r+28*a,r,z+16*a)
 shell(p,Ag,2,80,lip);ring(40,162,1.7,Ac)
 part('弓把')
 pp=curve([(-79,0,69),(-113,0,91),(-128,0,131),(-122,0,174),(-90,0,204),(-65,0,205),(-44,0,190)])
 tube('扁把',pp,7,Ag,20).scale.y=1.76
 for q in [pp[0],pp[-1]]:oval('焊根',q,(8,13,12),Ag)
 for t in np.linspace(0,tau,24,endpoint=False):
  tube('斜棱',[polar(ribprofile(p,z),t+z*.004,z) for z in np.linspace(75,133,24)],[.08+sin(pi*i/23)*1.4 for i in range(24)],Ag,7)
def tumbler():
 part('波齿足与杯壁')
 wheel([(26,0),(27,2),(26,6),(23,7)],Gl,72,deform=lambda r,z,t,i:(r+1.4*sin(18*t),)*2+(z,))
 p=[(24,4),(27,9),(32,23),(35,43),(35,68),(32,86),(30,94),(33,102),(33,105)]
 shell(p,Gl,1.8)
 part('错位贴滴')
 for j in range(4):
  for a in range(8):
   t=tau*(a+j*.5)/8;z=14+17*j
   rings=[]
   for b,d,r in [(0,0,.5),(2,1,4),(5,1,5.4),(8,.8,4.2),(12,.5,2.3),(16,0,.25)]:
    rings.append([polar(ribprofile(p,z+b)+d+r*sin(v),t+r*cos(v)/33,z+b) for v in np.linspace(0,tau,14,endpoint=False)])
   skin('热贴滴',rings,Gl)
def dish(i):
 r,z,h,foot,ratio,n={6:(88.35,3.3,22,40,.49,12),7:(220,6,36.45,134,.685,48),11:(132.53,4.3,29,60,.49,12),12:(190.55,26,76,80,.3,16)}[i]
 part('圈足')
 wheel([(foot*.94,0),(foot,1),(foot,.28*z+1),(foot*.92,.52*z+1),(foot*(.44 if i==12 else .98),z+1)])
 part('锤银盘胎')
 p=[(ratio*r,z),(r*(ratio+.07),z+1),(r*.8,z+.62*(h-z)),(r*.96,h-4),(r*.995,h-3),(r,h-1.8),(r*.992,h),(r*.96,h-.85),(r*.8,z+2.1+.62*(h-z)),(r*(ratio+.07),z+3),(ratio*r,z+2)]
 wheel(p,Ag,112)
 part('沿口分区')
 ring(r*.96,h-.79,.79,Ag,n=96)
 ring(r*(ratio+.015),z+2.3,.63,Ac)
 if i==11:ring(r*(ratio+.066),z+2.94,.56)
 for j in range(n):
  t=j*tau/n+(.14 if i==12 and j%2 else 0)
  start=.884 if i==7 else ratio+.091
  q=[polar(u*r,t+(u-start)*(.49*(-1)**j if i==11 else .117),np.interp(u*r,[a for a,b in p[::-1][:4]],[b for a,b in p[::-1][:4]])) for u in np.linspace(start,.94,13)]
  tube('斜錾',q,.56 if i!=12 else .88,Ac,6)
 if i==6:
  tube('麦秆',[(j*.5,j,z+2.1) for j in [-28,-9,6,28]],.64,Ag)
  for j in range(6):
   for s in [-1,1]:
    y=j*6-14;frond(lambda u,v,d:(u,v,z+2+d*.61),y*.5,y,10*s,11,2.5,Ag)
def salve():
 part('药罐')
 shell([(32,0),(39,4),(39,11),(36,16),(35,30),(33,50),(34,72),(39,90),(38,96),(34,103),(33,119),(36,121)])
 part('波卷')
 for z in [34,70]:ring(34.4,z,1)
 tube('草纹',[polar(33.7,t,51+10*sin(8*t)) for t in np.linspace(0,tau,176,endpoint=False)],1.1,Ac,7,True)
 part('亚麻封盖')
 wheel([(40,98),(37,108),(39,120),(35,124)],Fl,88,deform=lambda r,z,t,i:(r+cos(22*t)*(2 if i==0 else .6),)*2+(z,))
 ring(37.2,109,1.6,U)
 for s in [-1,1]:tube('颈绳',curve([(0,-37,110),(s*3,-41,105),(s*9,-46,78+4*s)]),1.3,U)
def perfume():
 part('玻璃胎')
 wheel([(30,0),(33,2),(33,5),(30,7)],Gl)
 p=[(29,3),(35,11),(36,23),(34,36),(33,65),(33,98),(36,112),(34,119),(25,130),(13,141),(10,150),(12,155),(11,172),(13,177),(13,180)]
 def waist(r,z,t,i):
  a=r*(1-.26*max(0,1-abs(z-73)/50)*cos(2*t)**4)
  return (a,a,z)
 shell(p,Gl,2,80,waist)
 ring(11,154,2.5,Gl)
 part('液面与亚麻塞')
 wheel([(r-2.35,z) for r,z in p[1:6]],'water',80,deform=waist)
 wheel([(8,166),(8,179),(11,182),(10,188)],Fl,36)
def jewellery():
 part('匣底与木帮')
 box('底',(0,0,10),(343,219,20),U,3)
 for a in [-1,1]:
  box('前后板',(0,99*a,68),(337,18,96),W,2)
  box('端板',(160*a,0,68),(17,180,96),W,2)
  rod('铰销',(a*81-25,113,116),(a*81+25,113,116),5,Fe)
 part('茜红绒托');pad('托芯',(0,0,40),(300,179,40),Ve,Wi,19)
 for j in range(-8,9):
  x=j*18;diamond(x,-108.1,62,14,52,Ma if j%2 else 'ebony')
 part('拱盖',(0,113,116))
 p=[(y,161-40*(y/112)**2) for y in np.linspace(-112,112,27)]
 solid('拱木',p+[(y,z-6) for y,z in reversed(p)],0,-171,171,W,1)
 for s in [-1,1]:
  solid('盖帮',[(-111,116)]+p+[(111,116)],0,155*s-10,155*s+10,W,1)
 for x in [-154,-73,0,73,154]:
  solid('铁带',[(y,z+1) for y,z in p]+[(y,z-.5) for y,z in reversed(p)],0,x-5,x+5,Fe,.4)
  box('包角',(x,-110,67),(11,5,107),Fe,.9)
 part('双卷锁扣')
 for a in [-1,1]:
  tube('W08 卷钩',[(a*(12+(11-1.4*t)*cos(t)),-117,94+(11-1.4*t)*sin(t)) for t in np.linspace(-1.77,5.8,36)],3,Fe)
 box('搭扣',(0,-117,89),(13,9,76),Fe,2);oval('销头',(0,-123,70),(6,5,6),Br)
def goblet():
 part('外撇足与高柄')
 wheel([(50,0),(53,2),(50,5),(34,9),(19,15),(12,24),(8,35),(7,64),(9,82),(15,91),(24,99),(32,102),(35,107)],Gl)
 part('杯斗')
 p=[(31,105),(33,115),(34,137),(42,164),(51,186),(65,207),(72,221),(77,253),(78,265),(78,267)]
 shell(p,Gl,1.8,96,lambda r,z,t,j:(r+.93*cos(24*t)*max(0,1-abs(z-160)/65),)*2+(z,))
 for j in range(12):oval('热贴珠',polar(37,j*pi/6,148),(3.4,3.4,4.9),Gl,14)
def tower():
 part('三足')
 for j in range(3):
  t=pi/2+tau*j/3
  tube('撇足',curve([polar(r,t,z) for r,z in [(90,5),(84,28),(75,94),(63,127)]]),6,Ag,14)
  oval('足垫',polar(90,t,4),(9,9,4),Ag,18)
 part('筒身')
 shell([(58,114),(66,120),(66,126),(61,132),(60,231),(65,245),(65,284),(63,288)])
 for z in [222,230,278,284]:ring(64 if z>240 else 61,z,2.4)
 for j in range(28):
  t=tau*j/28;rod('齿缘',polar(64,t,270),polar(64,t,297),4.5,Ag,10)
 part('尖盖');wheel([(59,286),(59,294),(50,299),(37,327),(26,363),(18,401),(12,414),(9,420),(13,429),(11,437),(2,444.5)])
 part('出水旋塞')
 tube('水嘴',curve([(0,-56,153),(0,-95,153),(0,-121,151),(0,-125,131)]),8,Ag,16)
 rod('塞柄',(0,-96,147),(0,-96,176),5,Ag);rod('把头',(-14,-96,174),(14,-96,174),4,Ag)
def pearl():
 part('小足节柄')
 for t in np.arange(4)*pi/2:oval('小足',polar(35,t,9),(7,7,9),Ag,14)
 wheel([(41,17),(42,20),(36,26),(15,33),(10,44),(16,52),(18,59),(12,67),(18,73),(22,79)])
 part('多棱盅身')
 o=shell([(20,77),(23,82),(29,134),(37,180),(37,183)],Gl,1.7,14)
 for p in o.data.polygons:p.use_smooth=False
 ring(22,82,2);ring(37,178,3)
 for j in range(24):oval('嵌珠',polar(37,tau*j/24,182),(3.6,3.6,3.6),Pi,14)
 part('拱盖')
 wheel([(40,185),(41,188),(40,191),(36,196),(26,202),(15,206),(8,212),(8,217),(11,224),(9,232),(2,240)])
models.update(S03=vase,S04=jug,S05=tumbler,S06=lambda:dish(6),S07=lambda:dish(7),S08=salve,S09=perfume,S10=jewellery,S11=lambda:dish(11),S12=lambda:dish(12),S13=goblet,S14=tower,S15=pearl)
for c in ['S06','S07','S11','S12']:details[c]=((.21,-1,1.9),(.13,-.13,0),.61)
details.update(S03=((.3,-1,.15),(0,-.27,-.14),.56),S10=((.28,-1,.17),(0,-.32,0),.52),S14=((.32,-1,.14),(0,-.19,-.16),.39))
