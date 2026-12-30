def loopXZ(x,y,z,r,a,k=Br,n=40):
 return tube('环',[(x+r*cos(t),y,z+r*sin(t)) for t in np.linspace(0,tau,n,endpoint=False)],a,k,8,True)
def flame(x,y,z,l,k=Fl):
 for a,p in enumerate([[(-.08,0),(-.29,.2),(-.34,.46),(-.15,.35),(-.19,.62),(-.07,1),(.02,.79),(.25,.48),(.28,.23),(.15,.05)],[(.17,.02),(.34,.28),(.29,.6),(.42,.44),(.39,.18)]]):
  solid('白焰',[(x+l*u,z+l*v) for u,v in p],1,y-l*.033,y,k,0)
def bough(x,y,z,sign,l,k='sage'):
 def fn(u,v,a):return (x+sign*l*u,y-a*3,z+l*v)
 tube('折枝',[fn(t,.46*t*t,0) for t in np.linspace(0,1,36)],l*.007,k,7)
 for t in np.linspace(.09,.82,7):
  for s in [-1,1]:frond(fn,t,.46*t*t,.14,.15*t+.115*s,.031,k)
def hanging(big=False):
 w,h=(3000,1640) if big else (1700,545)
 def fn(u,v):
  return (w*(u-.5),-17+(10 if big else 6)*sin(24*pi*u+v)- (97 if big else 0)*(2*u-1)**2, h*v+3*sin(6*pi*u)*(1-v))
 part('挂杆与吊环')
 tube('挂杆',[(fn(u,1)[0],fn(u,1)[1]+16,h+40) for u in np.linspace(-.03,1.03,64)],19,W,20)
 for t in np.linspace(.02,.98,17 if big else 10):
  x,y,z=fn(t,1);tube('吊环',[(x,y+16+24*cos(v),z+29+32*sin(v)) for v in np.linspace(0,tau,28,endpoint=False)],3.8,Br,7,True)
 part('T04 横毯' if big else '石蓝横帷')
 cloth('织面',fn,'T04' if big else Bl,140,20,7,(lambda u,v:(u,v)) if big else lambda u,v:(10*u,3*v));trim(fn,4,Si)
 if not big:
  part('灰绿绣枝与白焰');flame(0,-29,166,236)
  for a in [-1,1]:bough(a*185,-29,66,a,555)
  for t in np.linspace(0,tau,32,endpoint=False):
   r=142 if round(16*t/pi)%2 else 129
   rod('短芒',(r*cos(t),-28,284+r*sin(t)),(174*cos(t),-28,284+174*sin(t)),2.1,Pi,6)
def cushion():
 part('衬芯');oval('毛芯',(0,0,237),(246,93,212),Fl)
 for a in [-1,1]:
  def fn(u,v):
   x=2*u-1;z=2*v-1
   return (271*x*(1-.13*z**10),a*(1.7+106*(max(0,(1-x*x)*(1-z*z)))**.52),237+233*z*(1-.13*x**10))
  part('对鸟锦' if a<0 else '素背')
  cloth('枕片',fn,'T02' if a<0 else Bl,56,44,3)
  if a<0:trim(fn,5,Si)
def towel():
 def fn(u,v):
  t=548*v
  if t<285:y=-13+4*sin(u*23)*(1-t/285);z=65+t
  elif t<305:y=-13*cos((t-285)*pi/40);z=350+13*sin((t-285)*pi/40)
  else:y=t-305;z=363
  return ((u-.5)*334,y,z)
 part('亚麻巾与水禽织带')
 cloth('T03 巾端',lambda u,v:fn(u,v*.28),'T03',52,16,4)
 cloth('后幅',lambda u,v:fn(u,.28+v*.72),Fl,52,60,4,lambda u,v:(2*u,v*3))
 trim(fn,2.3,Pi,[2,3]);part('抽经')
 for u in np.linspace(.02,.98,55):
  x,y,z=fn(u,0);tube('散穗',[(x,y,z),(x+3,y-2,49),(x+2*sin(77*u),y-3,6+5*cos(56*u))],1.6,Fl,6)
def robe():
 part('挂架')
 tube('木肩',curve([(-277,0,1240),(-112,0,1320),(0,0,1342),(112,0,1320),(277,0,1240)]),16,W)
 tube('吊钩',curve([(0,0,1340),(0,0,1405),(-25,0,1428),(0,0,1450),(27,0,1433)]),6,Br)
 part('内袍与袖')
 for s in [-1,1]:
  def sleeve(u,v):return (s*(581-276*u-207*v),-30+24*sin(24*u+v),570+107*u+695*v-80*u*v)
  cloth('宽袖',sleeve,Fl,39,32,7,lambda u,v:(u*2,v*5));trim(sleeve,5,Pi,[0])
 def base(u,v):return ((2*u-1)*(394-151*v),-51+28*sin(63*u+.7*v),20+1230*v+72*v*sin(pi*u)-14*cos(25*u))
 cloth('袍身',base,Fl,106,40,7,lambda u,v:(5*u,8*v));trim(base,5,Si,[0])
 part('弧摆与罩衣')
 def front(u,v):
  x=2*u-1
  return (x*(351-115*v),-117+25*sin(45*u+v),186+329*x*x+v*(1127-395*x*x))
 cloth('罩袍',front,Ve,90,42,7,lambda u,v:(4*u,7*v))
 cloth('T01 下摆',lambda u,v:tuple(V(front(.03+.94*u,.03+.122*v))+V((0,-6,0))),'T01',92,9,3,lambda u,v:(u+.16,.27+.5*v))
 trim(front,6,Si)
 for u in [.47,.53]:tube('衣襟',[front(u,v) for v in np.linspace(0,1,30)],8,Bl)
 part('披肩')
 def cape(u,v):return ((u-.5)*(678-258*v),-162+19*cos(20*u+v),934+172*sin(pi*u)+v*(342-98*sin(pi*u)))
 cloth('披肩',cape,Bl,66,18,6,lambda u,v:(3*u,2*v));trim(cape,6,Si)
 for z in [1145,1240]:oval('铜扣',(0,-182,z),(26,14,26),Br)
def panel(x,y,z,w,h,r,k=W):
 for s in [-1,1]:
  box('立框',(x+s*(w-r)*.5,y,z),(r,r*.6,h),k,r*.09)
  box('横框',(x,y,z+s*(h-r)*.5),(w-2*r,r*.6,r),k,r*.09)
def triptych():
 for s in [0,-1,1]:
  x=s*245;w=160 if s else 324
  part(['中央','右翼','左翼'][s],(163*s,-19,0))
  box('橡木胎',(x,-2,210),(w,25,420),'oak',2)
  panel(x,-20,210,w,420,16)
  a=w/2-16
  solid('天青',[(x-a,25),(x+a,25)]+[(x+a*cos(t),386-a+a*sin(t)) for t in np.linspace(0,pi,30)],1,-17,-14,Bl)
  for i,k in enumerate(['sage',A,'oak']):
   b=142-i*44
   solid('山景',[(x-a,22),(x+a,22),(x+a,b),(x+a*.33,b+32),(x-a*.33,b-14),(x-a,b+13)],1,-18.5-i,-17-i,k)
  if s:
   for j in [-1,1]:oval('柏',(x+j*22,-22,152),(14,5,88+21*j),'sage',16)
   for z in [64,341]:rod('铰节',(163*s,-22,z-17),(163*s,-22,z+17),4,Br)
  else:
   rod('光轮',(0,-17,263),(0,-19,263),87,'camel',64)
   flame(0,-20,195,142)
def plaque():
 part('双足与柱')
 for s in [-1,1]:
  x=374*s
  box('足板',(x,0,38),(208,476,76),U,8)
  box('足座',(x,0,149),(138,208,154),W,8)
  wheel([(54,206),(59,228),(54,260),(43,288),(43,1650),(55,1675),(52,1701),(29,1740),(41,1787),(30,1823),(5,1868)],W,36,'立柱',(x,0,0))
 part('牌心 · 留空')
 box('牌心',(0,0,1053),(755,82,1098),W,5)
 panel(0,-48,1053,794,1140,43,U)
 for z in [529,1573]:
  box('通枋',(0,0,z),(928,159,84),U,6)
  for j in range(-7,8):
   x=j*56
   tube('圆拱',[(x+25*cos(t),-80,z+25*sin(t)) for t in np.linspace(0,pi,15)],3,Ma,7)
   box('细柱',(x-25,-81,z-15),(6,4,33),'pear',1)
 part('白焰铜圈');loopXZ(0,0,1858,236,21,Br,72);flame(0,0,1711,269,Pi)
models.update(D01=hanging,D02=lambda:hanging(True),D03=triptych,D04=robe,D08=cushion,D11=towel,D14=plaque)
details.update(D11=((.3,-1,.3),(0,-.34,-.14),.79),D14=((.3,-1,.18),(0,0,.338),.42),D04=((.1,-1,.1),(0,-.07,-.24),.53),D02=((.46,-1,.08),(-.25,0,-.045),.51))
