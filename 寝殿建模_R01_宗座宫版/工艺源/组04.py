def arc(name,r,R,g,z,Z,k=W,t=0,b=2,n=None):
 n=n or max(3,ceil(g/1.5))
 poly=[(a*sin(radians(t+v)),a*cos(radians(t+v))) for a,l in [(r,1),(R,-1)] for v in np.linspace(-g*l/2,g*l/2,n+1)]
 return solid(name,poly,2,z,Z,k,b)
def pull(x,y,z,r=24):
 rod('环座',(x,y,z),(x,y-13,z),r*.55,Br)
 loopXZ(x,y-14,z-r*.83,r,r*.13)
def diamond(x,y,z,w,h,k=Ma):
 solid('菱片',[(x-w/2,z),(x,z+h/2),(x+w/2,z),(x,z-h/2)],1,y-1,y,k)
def temple(x,y,z,w,h):
 def p(u,v):return (x+w*u,z+h*v)
 def slab(u,v,s,t,k):box('门楼',(*[x+u*w,y-t*.01],z+v*h),(w*s,1.2,t*h),k,0)
 slab(0,-.035,.74,.63,'pear')
 for j in [-1,1]:
  slab(.32*j,-.08,.072,.56,Ma)
  for a in [-.349,.19]:slab(.32*j,a,.13,.049,'lime')
 for v,d,k in [(-.42,.95,Ma),(-.38,.82,A),(.25,.85,Ma),(.293,.96,A)]:slab(0,v,d,.04,k)
 solid('山花',[p(-.48,.31),p(0,.49),p(.48,.31)],1,y-1,y,Ma)
 solid('三角芯',[p(-.33,.33),p(0,.446),p(.33,.33)],1,y-1.5,y-1,A)
 solid('拱洞',[p(-.203,-.35),p(.203,-.35)]+[p(.203*cos(t),.203*sin(t)) for t in np.linspace(0,pi,20)],1,y-1.5,y-.51,U)
def featherband(x,y,z,w,h):
 for j in range(round(w/h)):
  X=x-w*.5+j*h
  for s in [-1,1]:solid('W04 羽边',[(X,z+s*h*.45),(X+h*.45,z+s*.033),(X+h*.84,z+s*.033),(X+h*.39,z+s*h*.45)],1,y-1,y,Ma if s<0 else 'pear')
def bedside():
 part('束腰台基')
 for z,Z,w,h,k in [(0,35,569,515,U),(35,53,549,501,W),(53,88,532,481,U),(88,132,526,446,W),(608,667,527,446,W),(667,681,562,493,U),(681,711,590,550,W)]:box('座与平檐',(0,0,(z+Z)/2),(w,h,Z-z),k,3)
 part('立梃与柜腹')
 for s in [-1,1]:
  box('立梃',(s*240,-218,370),(57,58,563),W,4)
  box('侧板',(s*245,15,370),(35,415,557),W,2,2)
  box('木嵌线',(s*240,-247,370),(6,3,534),'pear',1)
 box('背板',(0,205,370),(458,35,562),U,2)
 featherband(0,-223,639,396,22)
 part('右铰单扇',(211,-222,370))
 box('实芯门',(0,-202,370),(420,39,474),W,3)
 panel(0,-227,370,398,460,27,U);panel(0,-225,370,329,377,7,Ma)
 box('小殿底',(0,-222.7,370),(319,3,369),U,1)
 temple(0,-225,370,254,258);pull(-188,-231,394)
 for z in [183,554]:rod('短铰',(210,-233,z-19),(210,-233,z+19),7,Br)
def gridwork(y,z,w,h):
 for s in [-1,1]:
  for a in range(-5,6):
   i=a*w*.29
   low=max(-h/2,(-w/2-i)/.65);hi=min(h/2,(w/2-i)/.65)
   if hi-low<2:continue
   beam('W01 实底格棂',(i+.65*low,y,s*low+z),(i+.65*hi,y,s*hi+z),12,2,Ma if s==1 else 'pear',.4)
def illusion(y,z,w,h,kind):
 # shaped veneers cut to the shelf
 box('搁板脚线',(0,y,z-.38*h),(w,4,.049*h),'pear',.5)
 def pts(p,s=1):return [((w*a+.04)*s,z+b*h) for a,b in p]
 if kind==1:
  for j in range(3):
   box('错视书页',(-w*.23,y-2,z+h*(-.28+.115*j)),(.4*w,2,.091*h),Ma,.4)
   box('书脊',(-w*.36,y-4,z+h*(-.28+.115*j)),(.084*w,2,.104*h),A,.35)
  r=min(w,h)*.283;loopXZ(w*.17,y-3,z+.065*h,r,3,Ma)
  for a in [-.65,.62]:
   tube('天球弧',[(w*.17+r*(cos(t)*cos(a)-.38*sin(t)*sin(a)),y-4,z+.065*h+r*(cos(t)*sin(a)+.38*sin(t)*cos(a))) for t in np.linspace(0,tau,36,endpoint=False)],2,'pear',6,True)
  diamond(w*.17,y-4,z-.27*h,w*.18,.18*h)
 else:
  for s in [-1,1]:
   p=[(0,-.36),(.184,-.36),(.172,-.31),(.088,-.27),(.196,-.16),(.222,-.084),(.218,.012),(.078,.173),(.065,.31),(.111,.35),(0,.35)] if kind==0 else [(0,-.36),(.21,-.36),(.035,-.27),(.035,-.08),(.21,.025),(.36,.21),(.36,.25),(0,.25)]
   solid('W02 器影',pts(p,s),1,y-3,y,Ma if s==-1 else 'pear')
  if kind==0:loopXZ(w*.147,y-4,z+.138*h,w*.094,4,'pear')
def medallion(y,z,r):
 for a,k in [(1,'pear'),(.93,Ma)]:loopXZ(0,y,z,r*a,2.4,k,64)
 def fn(x,v,d):return (x,y-1-d,v+z)
 for j in range(6):
  t=j*pi/3;frond(fn,.018*r*cos(t),.018*r*sin(t),.46*r*cos(t),.46*r*sin(t),.109*r,Ma)
 for j in range(28):
  t=tau*j/28;frond(fn,.75*r*cos(t),.75*r*sin(t),-.25*r*sin(t)+.1*r*cos(t),.25*r*cos(t)+.1*r*sin(t),.056*r,'pear' if j%2 else Ma)
def cupboard(kind):
 r,R,g,h,H,N,L,base= {4:(5840,6950,26,2432,2660,4,6.06,190),5:(6080,7010,29,857,964,4,6.8,146),7:(6400,7000,12.9,873,999,3,3.8,127)}[kind]
 part('01 弧台与柜框')
 for l,u,q,k in [(0,base*.45,19,U),(base*.45,base*.72,0,W),(base*.72,base,12,U)]:arc('脚座',r+q,R-q,g,l,u,k,b=0 if kind==4 and not q else 2)
 arc('弧背',R-36,R,g-.15,base,h,W)
 for s in [-1,1]:
  arc('侧板',r+20,R-36,.39,base,h,W,s*(g/2-.22))
  arc('前框',r+40,r+122,(g-N*L)/2,base,h,W,s*(g+N*L)/4)
 if kind==4:
  part('02 两翼内隔与衣杆')
  for s in [-1,1]:
   arc('隔板',r+145,R-36,.32,base,h-5,W,s*L)
   for z in [758,1420,2060]:arc('侧搁板',r+155,R-40,5.85,z,z+25,W,s*9.36)
  rod('衣杆',(-660,6420,2240),(660,6420,2240),21,W)
 elif kind==7:arc('层板',r+148,R-42,g-.92,452,480,W)
 for j in range(N):
  t=(j-(N-1)/2)*L;w=r*radians(L)-14;s=-1 if j<N/2 else 1;z=(base+h)/2
  pivot=(s*w/2,r+52,z);door=part(('翼左','中左','中右','翼右')[j] if kind==4 else '门扇'+str(j+1),pivot)
  box('实木底',(0,r+94,z),(w,47,h-base-14),W,3,2)
  panel(0,r+63,z,w,h-base-14,56,U)
  panels=[(469,424),(1115,668),(1911,744)] if kind==4 else [(z,h-base-160)]
  for m,(zz,hh) in enumerate(panels):
   ww=w-134
   box('贴木心',(0,r+65,zz),(ww,11,hh),U,1.9)
   panel(0,r+57,zz,ww,hh,10,'pear')
   if kind==4 and m==0:city(0,r+59,zz,ww-25,hh-24)
   elif kind==5:medallion(r+58,zz,hh*.401)
   elif kind==4 and (j+m)%2==0:gridwork(r+54,zz,ww-36,hh-29)
   else:illusion(r+56,zz,ww-32,hh-20,(j%2+1 if kind==4 else (j%2)*2))
  if kind==4:
   for l in [731,1495,2344]:box('腰枋',(0,r+56,l),(w-110,28,62),W,3)
  pull(-s*(w/2-71),r+39,751 if kind==4 else h-74,32 if kind==4 else 19)
  for k in (base+110,h-110):
   rod('门轴',(pivot[0],r+52,k-41),(pivot[0],r+52,k+41),6,Fe)
   if kind==7:
    tube('W07 叶铰',[(s*(w*.5-u*129),r+42,k+16*sin(u*6.28)) for u in np.linspace(0,1,24)],5,Fe)
  turn(door,(0,0,0),-radians(t))
 part('叠檐与台面')
 if kind==4:
  for a,b,q,k in [(h,2480,32,W),(2480,2502,9,U),(2502,2586,23,W),(2586,2616,12,U),(2616,H,0,W)]:arc('叠檐',r+q,R,g,a,b,k,b=5)
  for j in range(-37,38):
   t=j*.0058
   for s in [-1,1]:beam('羽线',polar(r+22,pi/2-t,2544),polar(r+22,pi/2-t-.003,2544+s*22),7,4,'pear',.5)
 elif kind==5:
  arc('木围边',r+31,R-7,g,h,891,W);arc('滴边',r+11,r+39,g,885,908,St);arc('石台',r,R,g,901,H,St,b=7)
 else:
  arc('通板',r,R,g,h,934,W,b=5);arc('挡边',R-57,R,g,934,H,U)
def shelf():
 part('地柜')
 for z,Z,w,d,k in [(0,67,878,478,U),(67,141,842,455,W),(761,826,878,478,W),(3130,3162,862,450,U),(3162,3213,856,458,W),(3213,3250,885,490,U)]:box('叠檐',(0,0,(z+Z)/2),(w,d,Z-z),k,4)
 box('背板',(0,208,1630),(756,33,2990),U)
 for s in [-1,1]:
  box('侧板',(388*s,0,1630),(56,422,2997),W,3)
  box('立梃',(384*s,-212,1630),(87,65,2997),W,4)
  box('镶线',(384*s,-244,1630),(12,6,2995),'pear')
 part('单扇',(349,-210,451));box('实板',(0,-190,451),(693,40,620),W,4);panel(0,-215,451,560,526,25,U)
 pull(-303,-217,523,25);box('锁面',(-302,-215,449),(38,8,53),Br)
 for j in range(8):
  t=j*pi/4
  for s in [-1,1]:solid('W09 放射章',[(.24*cos(t+s*.2),451+.24*sin(t+s*.2)),(182*cos(t+s*.00025),451+182*sin(t+s*.00025)),(90*cos(t+s*.3923),451+90*sin(t+s*.3923))],1,-212,-210,Ma if s<0 else A)
 loopXZ(0,-212,451,188,4,'pear',64)
 part('五搁板')
 for j in range(1,6):box('搁板',(0,-12,826+j*384),(720,407,32),W,3)
models.update(F03=bedside,F04=lambda:cupboard(4),F05=lambda:cupboard(5),F07=lambda:cupboard(7),F08=shelf)
details.update(F03=((.33,-1,.12),(0,-.316,.02),.65),F04=((.31,-1,.14),(.112,-.143,-.191),.46),F05=((.2,-1,.25),(.112,-.1,.01),.4),F07=((.22,-1,.2),(.177,-.139,.045),.5),F08=((.3,-1,.11),(0,-.06,-.34),.34))
