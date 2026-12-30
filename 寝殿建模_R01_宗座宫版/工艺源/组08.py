Le='leather';Pa='parchment'
def book(big=False,soft=False):
 w,h,z,b=(242,330,78,13) if big else (145,198,11,3) if soft else (190,256,34,6)
 rootbook=part('装订册')
 part('折页',(0,0,0),rootbook)
 for j in range(10):box('帖',(0,0,b+z*(j+.5)/10),(w-8-j%3,h-8-j%2,z/10),Pa,.27)
 part('封壳',(0,0,0),rootbook)
 H=b*2+z
 for d in [b/2,H-b/2]:box('皮封板',(0,0,d),(w,h,b),Le,1.8)
 for j in range(2):
  r=8+5*j
  for a in [-1,1]:
   box('盲压纹',(a*(w/2-r),0,H),(.7,h-r*2,.31),U,.1)
   box('盲压纹',(0,a*(h/2-r),H),(w-r*2,.7,.31),U,.1)
 spine=13 if big else (5 if soft else 9)
 skin('皮脊',[[(-w/2+3+spine*cos(t),y,H/2+H/2*sin(t)) for t in np.linspace(0,tau,36,endpoint=False)] for y in [-h*.492,h*.492]],Le)
 for a in [-1,1]:
  if not soft:
   y=a*h*.29
   for d in [1,H-1]:box('铜扣舌',(w/2-10,y,d),(30,13,4),Br,1)
   box('桥扣',(w/2+4,y,H/2),(4,13,H),Br,1)
   box('铜鼻',(w/2-16,y,H+1),(7,20,3),Br,.7)
  for s in [-1,1]:
   if not soft:solid('铜护角',[(a*(w/2-2),s*(h/2-2)),(a*(w/2-2),s*(h/2-32)),(a*(w/2-32),s*(h/2-2))],2,H-.2,H+1,Br,.3)
 if soft:
  box('折封',(w*.36,0,H),(w*.25,h*.96,2),Le,.8)
  box('皮带',(2,0,H+1),(146,12,1.8),U,.55)
  for j in range(9):
   y=(j-4)*18;tube('麻线',[(-w*.41,y+7,H),(-w*.52,y,H*.8),(-w*.52,y,H*.25),(-w*.41,y-7,.3)],.82,Fl)
 else:
  for s in [-1,1]:rod('斜压纹',(-.38*w,-s*.38*h,H),(.38*w,s*.38*h,H),.72,U,6)
  rod('中心章',(0,0,H),(0,0,H+1.8),w*.123,Br,44)
  ring(w*.096,H+1.8,.76,Br)
  for j in [-3,-1,1,3]:
   tube('脊肋',[(-w/2+3-spine*cos(t),j*.104*h,H*(.5+.49*sin(t))) for t in np.linspace(-1.68,1.68,22)],2,Le,8)
 if big:
  turn(rootbook,(0,0,0),pi/2,'X');turn(rootbook,(0,0,0),pi/2,'Z')
def manuscript():
 part('摊开封壳')
 box('封底',(0,0,5),(477,320,10),Le,4)
 for s in [-1,1]:
  part('左页' if s<0 else '右页')
  def surface(u,v,d=0):
   return (s*(2+229*u),304*(v-.5),d+28+(-5 if s>0 else 0)+26*sin(pi*u)**.62+6*u+1.1*sin(v*6+u))
  for j in range(6):
   cloth('册页',lambda u,v:(s*(2+(229-j*.16)*u),304*(v-.5),10+(surface(u,v)[2]-10)*(j+.5)/6),Pa,48,6,3)
  # shaped fore-edge and head band
  for v in [0,1]:cloth('书口',lambda u,t:(surface(u,v)[0],304*(v-.5),10+t*(surface(u,v)[2]-10)),Pa,48,4,1.5)
  cloth('切边',lambda v,t:(s*231,304*(v-.5),10+t*(surface(1,v)[2]-10)),Pa,16,4,1)
  cloth('页面',surface,Pa,56,10,.64)
  if s<0:
   cloth('T05 白蔓瓶花',lambda u,v:surface(.93-.86*u,.058+.884*v,1.6),'T05',65,26,.37)
  else:
   for u in [.094,.123,.905]:tube('页边金箔',[surface(u,v,.59) for v in np.linspace(.06,.94,18)],.78,Go,6)
   for i in range(17):
    v=.882-i*.047
    for j in range(2):
     u=.17+.37*j
     if i in [0,6,13]:cloth('红行首',lambda a,b:surface(u+.042*a,v+.034*b,1),'red',3,3,.2)
     tube('行位',[surface(q,v,.93) for q in np.linspace(u+.052,u+.299+.038*sin(i),12)],.42,'ink',5)
def quill():
 part('削口与羽管')
 for s in [-1,1]:solid('剖尖',[(s*.13,0),(s*2.3,16),(s*.13,17)],1,-.55,.55,'ink',.08)
 path=curve([(0,0,15),(-3,0,103),(3,4,174),(29,8,252),(48,10,288)],12)
 tube('羽轴',path,np.linspace(2.4,.32,len(path)),Pa)
 for s in [-1,1]:
  part('羽瓣')
  def edge(u,v):
   idx=min(47,17+v*30);lo=int(idx);x,y,z=V(path[lo]).lerp(V(path[lo+1]),idx-lo)
   k=(1 if round(80*v)%11 else .75)
   return (x+s*u*sin(pi*v)**.84*k*(27-9*s),y+u*u*5+u*sin(8*v),z+u*25*sin(pi*v))
  cloth('卷羽',edge,Fl,6,80,.28,lambda u,v:(u,v))
  for i in range(2,75,3):tube('羽枝',[edge(t,i/80) for t in np.linspace(0,1,8)],.18,Pi,5)
def inkwell():
 part('铜足墨盂')
 wheel([(44,0),(44,3),(36,8),(34,11)],Br);ring(40,5,.9,Ag)
 shell([(33,9),(39,13),(41,24),(39,35),(33,45),(20,55),(19,61),(23,64),(23,69)],Br,2.5,72,lambda r,z,t,i:((r+.6*cos(18*t) if 13<z<55 else r),)*2+(z,))
 wheel([(31,12),(36,21),(35,33)],'ink')
 part('小盖',(0,0,69));wheel([(23,69),(23,72),(16,76),(6,79),(8,83),(6,88)],Br)
def lectern():
 top=111.724
 part('底与双侧托');box('底座',(0,0,12),(500,320,24),W,4)
 for s in [-1,1]:
  x=s*201
  solid('开拱托',[(133,top+133*tan(radians(24))-9.3),(133,24),(108,24)]+[(91*cos(t),24+72*sin(t)+23*cos(t)*sin(t)) for t in np.linspace(0,pi,24)]+[(-127,24),(-127,top-127*tan(radians(24))-9.3)],0,x-17,x+17,W,2)
 part('斜板')
 box('读板',(0,0,top),(520,350,17),W,3)
 box('止书唇',(0,-163.64,top+21.8),(502,17,28),U,2)
 for i in range(-8,9):
  x=i*27
  tube('小拱',[(x+11*cos(t),-172.64,top+21.8+10*sin(t)) for t in np.linspace(0,pi,14)],1.5,Ma,6)
  box('细柱',(x-11,-172.64,top+16.8),(3,1.5,11),'pear',.38)
 turn(group,(0,0,top),radians(24),'X')
def globe():
 part('木座与叉托')
 wheel([(80,0),(80,5),(71,11),(51,13),(46,19),(24,23)],W)
 wheel([(32,23),(30,27),(14,33),(16,51),(12,61)],Br)
 c=(0,0,156)
 tube('铜叉',[(105*cos(t),0,156-105*sin(t)) for t in np.linspace(0,pi,50)],5,Br,12)
 rod('横轴',(-111.5,0,156),(111.5,0,156),3,Br)
 part('子午环',c);loopXZ(*c,92,4,Br,72)
 part('黄道与刻点',c)
 ring(80,156,3.5,Br)
 for j in range(12):oval('刻点',polar(80,j*pi/6,160),(3,3,3),Ma,12)
 turn(group,c,.401,'X')
 part('赤道与极轴',c);ring(88,156,2.6,Br);rod('极轴',(0,0,51),(0,0,261),3,Br);oval('天球',c,(28.5,28.5,28.5),Bl,40)
def scrollpaper():
 part('横卧卷轴')
 rod('轴',(-157,0,26),(157,0,26),9,W)
 for s in [-1,1]:
  for x,X,r,k in [(130,137,20,'pear'),(137,142,18,'ebony'),(142,151,15,'pear')]:rod('轴头',(s*x,0,26),(s*X,0,26),r,k,28,1.3)
  oval('瘤钮',(151*s,0,26),(10,11,11),'pear')
 def fn(u,v):
  a=v*12*pi+.7;r=10+15*v+.33*cos(11*u)
  return (262*u-131,r*cos(a),26+r*sin(a))
 cloth('羊皮卷',fn,Pa,15,240,1.6,lambda u,v:(u*1.4,4*v))
 rod('系带',(-14,0,26),(14,0,26),26,Ve)
 for s in [-1,1]:tube('打结',curve([(0,0,50),(16*s,-8,50),(31*s,-23,44),(26*s,-33,38),(5*s,-17,47)]),3,Ve)
def penrest():
 part('槽板与衬布');box('船槽',(0,0,4),(142,37,8),W,2)
 box('绒衬',(0,0,8.6),(97,21,2),Ve,.6)
 for s in [-1,1]:
  box('枫木线',(0,15*s,8),(132,2,1),Ma,.28)
  x=s*59
  solid('开缺托肩',[(-18,7),(-18,19),(-6,19)]+[(6*cos(t),19-6*sin(t)) for t in np.linspace(pi,0,15)[1:-1]]+[(18,19),(18,7)],0,x-4,x+4,W,.56)
def seal(wax=False):
 k='red' if wax else Br
 z=11.9 if wax else 21.6
 if not wax:
  part('背脊')
  solid('握脊',[(-4,0),(4,0),(6,16),(-6,16)],1,-22,22,Br,.7)
  tube('小耳',[(0,22+7*cos(t),8+7*sin(t)) for t in np.linspace(-pi/2,pi/2,25)],1.75,Br)
 part('朱蜡阳印' if wax else '尖椭阴刻')
 def xy(a,t):return (21.5*a*cos(t)*(.72+.28*abs(cos(t))),36*a*sin(t))
 solid('印胎',[xy(1.016 if wax else 1,t) for t in np.linspace(0,tau,100,endpoint=False)],2,z-5.7,z-1.12,k,.33)
 def point(t,a):
  x,y=xy(a,t);phi=atan2(y,x if wax else -x);r=hypot(x,y)
  def bell(a,b,w):return exp(-((a-b)/w)**2)
  h=max(bell(a,.92,.017),bell(a,.721,.016),bell(a,.82,.039)*max(0,cos(32*t))**2,bell(r,8+4*cos(8*phi+.45),.66),bell(r,3,.56),bell(abs(x)/17+abs(y)/22,1,.029))
  return (x,y,z+(.74 if wax else -.74)*h)
 skin('八瓣与卷珠',[[point(t,a) for t in np.linspace(0,tau,164,endpoint=False)] for a in np.linspace(1,.001,88)],k,caps=False,fix=False)
 # join stamp rim to the cast body
 skin('边口',[[(*xy(1,t),h) for t in np.linspace(0,tau,164,endpoint=False)] for h in [z-1.2,z]],k,caps=False,fix=False)
def bell():
 part('铜壳')
 wheel([(48,0),(48,3),(43,7),(37,16),(28,34),(23,41),(14,44),(10,45),(9,42),(19,39),(25,32),(34,15),(44,0)],Br,96,deform=lambda r,z,t,i:(r+.52*cos(12*t)*sin(pi*z/45),)*2+(z,))
 loopXZ(0,0,62,14,4,Br);part('吊耳与钟舌',(0,0,41));rod('悬杆',(0,0,11),(0,0,43),2.3,Fe);oval('舌',(0,0,11),(6,6,8),Br)
def comb():
 part('仿骨中梁与边框')
 box('中梁',(0,0,3.3),(151,35,6.6),Pi,1.6)
 for s in [-1,1]:
  box('护边',(s*65,0,3.3),(21,121,6.6),Pi,2)
  box('银线',(0,s*14,6.6),(146,1,.45),Ag,.15)
  part('疏齿' if s<0 else '密齿')
  n=20 if s<0 else 37
  for i in range(n):
   x=(i-(n-1)/2)*108/n;w=40/n
   solid('梳齿',[(x-w,s*17),(x+w,s*17),(x+.42,s*59),(x,s*60.5),(x-.42,s*59)],2,1.3 if s<0 else 2.3,5.3 if s<0 else 4.3,Pi,.28)
  tube('银枝',[(s*x,4*sin(x*.111),6.6) for x in np.linspace(0,65,27)],.52,Ag,6)
  for x in range(2,56,9):frond(lambda u,v,d:(u,v,6.6+d*.52),s*x,4*sin(x*.111),8*s,7*(-1)**x,1.7,Ag)
def letter():
 part('散页')
 for i in range(4):turn(box('纸张',(0,0,.41+i*.82),(219,283,.81),Pa,.33),(0,0,0),(i-1.5)*.043)
 part('封函')
 box('折页',(0,0,5.1),(179,109,3.7),Pa,1.4)
 solid('封舌',[(-88,52),(88,52),(0,-18)],2,6.9,7.54,Pa,.2)
 for s in [-1,1]:tube('绯绳',curve([(s*88,0,7),(0,0,8),(s*38,-38,8)]),1.1,Ve)
 seal(True)
def tablets():
 for s in [-1,1]:
  x=41*s;part('写蜡板',(0,0,3))
  box('木芯',(x,0,1.3),(78,117,2.4),W,.7)
  box('写蜡',(x,0,3.6),(67,105,2.3),U,.6)
  for a in [-1,1]:
   box('仿骨边',(x+a*36.3,0,4),(5.4,117,3.4),Pi,.4)
   box('端框',(x,a*55.5,4),(67,6,3.4),Pi,.5)
   if s<0:rod('缝轴',(0,a*24,3),(0,a*44,3),2.5,Br)
   box('铜页',(x*.085,a*34,3),(6,18,1),Br)
  for j in [-1,0,1]:
   X=x+j*21
   tube('背嵌拱',[(X-10,-44,0)]+[(X+10*cos(t),33+10*sin(t),0) for t in np.linspace(pi,0,18)]+[(X+10,-44,0)],.71,Ma,7)
def stylus():
 part('八棱笔杆')
 rod('笔杆',(-34,0,3.2),(34,0,3.2),3.22,Br,8,.34)
 skin('针尖',[[(x,r*cos(t),3.2+r*sin(t)) for t in np.linspace(0,tau,12,endpoint=False)] for x,r in [(34,2.5),(49,1.6),(60,.12)]],Br)
 skin('抹刃',[[(x,s*w,3.2+a*h) for s,a in [(-1,-1),(1,-1),(1,1),(-1,1)]] for x,w,h in [(-34,2.6,2),(-52,4.9,1.3),(-64,5,.34)]],Br,smooth=False)
for j,fn in enumerate([book,manuscript,quill,inkwell,lectern,globe,scrollpaper,penrest,lambda:book(soft=True),seal,bell,comb,lambda:book(True),letter,tablets,stylus]):models['P%02d'%(j+1)]=fn
for c in ['P01','P02','P05','P07','P08','P09','P10','P12','P14','P15','P16']:details[c]=((.26,-1,2.4),(0,0,0),.73)
details.update(P05=((.26,-1,.59),(.167,-.288,-.102),.39),P02=((.35,-1,2),(-.19,0,.02),.68),P03=((.34,-1,.13),(0,0,.21),.45),P10=((.14,-1,2.8),(0,0,.13),.74),P14=((.29,-1,2.2),(0,0,.01),.34))
