Fl='flax';Ve='velvet';Wi='wine';Pi='piping';Si='silk';Bl='blue';St='stone';Go='gold'
def cloth(name,fn,k,n=72,m=20,th=3,uv=lambda u,v:(u,v)):
 o=skin(name,[[fn(i/n,j/m) for i in range(n+1)] for j in range(m+1)],k,False,False,True,False)
 for l in o.data.loops:
  j,i=divmod(l.vertex_index,n+1);o.data.uv_layers.active.data[l.index].uv=uv(i/n,j/m)
 if th:
  mod=o.modifiers.new('面料厚度','SOLIDIFY');mod.thickness=th*.001;mod.offset=0
 return o
def trim(fn,a=2,k=Si,edges=(0,1,2,3),n=72):
 for i in edges:
  tube('织边',[[fn(t,0),fn(t,1),fn(0,t),fn(1,t)][i] for t in np.linspace(0,1,n)],a,k,7)
def cord():
 path=curve([(-226,288,16),(-156,283,23),(-58,228,25),(3,151,30),(65,68,27),(126,21,24),(178,6,24),(191,-52,21),(181,-128,21),(187,-203,10)],10)
 part('01 捻股')
 for j in range(3):
  pts=[]
  for i,(x,y,z) in enumerate(path):
   t=i*.89+tau*j/3;dx,dy,dz=V(path[min(i+1,len(path)-1)])-V(path[max(i-1,0)])
   a=atan2(dy,dx)
   pts.append((x-4*sin(a)*cos(t),y+4*cos(a)*cos(t),z+4*sin(t)))
  tube('捻线',pts,4.5,Ve,8)
 for j,i in enumerate([5,13,21,29,38,48,58,69,80]):
  a=V(path[i]);d=(V(path[i+1])-V(path[i-1])).normalized();w=V((-d.y,d.x,0)).normalized();m=d.cross(w)
  part('%02d '%(j+1)+('褪色末结' if j==8 else '绯红双道结'),a)
  pts=[tuple(a+d*(t*1.6-10)+w*(12*cos(t)+3*sin(2*t))+m*12*sin(t)) for t in np.linspace(0,4.65*pi,49)]
  tube('双结',pts,6.7,Pi if j==8 else Ve,10)
 part('散穗')
 for j in range(11):tube('穗丝',curve([path[-1],(183,-219,8),(166+j*2,-233,6),(118+8*j,-258-14*sin(j),4)]),1.62,Ve if j%3 else Pi,6)
def hook():
 part('01 柱身承座')
 for y,Y,r in [(-12,24,34.2),(-20,-12,29),(-23,-20,25)]:rod('承座',(0,y,43),(0,Y,43),r,Br,48,2)
 for x in [-24,24]:oval('铆钉',(x,-19,43),(4,4,4),Br)
 part('02 弧形托臂与卷唇')
 p=curve([(0,-19,43),(0,-42,40),(2,-76,21),(14,-111,13),(34,-124,24),(53,-124,61),(49,-124,84),(32,-124,90),(22,-124,80),(31,-124,69)])
 tube('回钩',p,np.linspace(14,8,len(p)),Br,20);oval('卷珠',p[-1],(9,10,9),Br)
def tassel(x,y,z,k=Ve,l=120,r=20):
 wheel([(r,0),(r*.93,.08*l),(r*.5,l*.74),(r*.53,l*.84),(r*.4,l*.92),(r*.14,l)],k,36,'穗头',(x,y,z-l),lambda a,b,t,i:(a*(1+.07*cos(12*t)),)*2+(b,))
 ring(r*.54,z-l*.2,r*.11,Br,(x,y),32)
def curtain(wide=False,side=1,x=0,y=0,z=0):
 H=2616 if wide else 2800;w=1169 if wide else 445;f=1045/H
 def fn(u,v):
  g=1-exp(-((v-f)/(.34 if v>f else .21))**2)
  a=tau*((9 if wide else 6)*u+.17*sin(v*6+u*7))
  return (x+side*((u-.5)*w*(.27+.73*g)+(.5-g)*w*.19),y+(.45+.55*g)*(66 if wide else 37)*(sin(a)+.21*sin(2*a+.3)),z+H*v+(1-v)**8*(4+4*cos(8*pi*u)))
 part('绒面与内衬')
 cloth('绒面',fn,Ve,126,46,4,lambda u,v:(w*u/165,H*v/165))
 cloth('衬面',lambda u,v:tuple(V(fn(.012+u*.976,.008+v*.982))+V((0,7,0))),Wi,126,40,2)
 trim(fn,3,Si if wide else Wi)
 part('收腰与流苏')
 X=x+.095*w*side;Y=91 if wide else 32
 for q in [-9,0,9]:
  tube('绸绳',[(X+w*.176*cos(t),y+Y*sin(t),z+1040+q+9*cos(t)) for t in np.linspace(0,tau,72,endpoint=False)],5.3,Wi if q else Si,10,True)
 for a in [-1,1] if wide else [1]:
  h=935 if not wide else 835+22*a
  tube('落绳',curve([(X,y-Y,z+1041),(X+21*a,y-Y-16,z+1008),(X+46*a,y-Y-22,z+h)]),5,Wi)
  tassel(X+46*a,y-Y-22,z+h,Ve,120,22)
def valance(w=2020,y=0,z=0,x=0,side=0):
 def fn(u,v):
  a=tau*(round(w/102)*u+.06*sin(7*u+v));l=w*(u-.5);b=18*sin(a)+4*cos(2*a)
  return (x+l if not side else x+b,y+b if not side else y+l,z+201*v+2*cos(a))
 part('直裁短帷檐')
 cloth('茜红幅',fn,Ve,210,8,6,lambda u,v:(w*u/160,v))
 for t in [.04,.09,.94]:tube('细绦',[fn(u,t) for u in np.linspace(0,1,211)],4.1,Si if t==.09 else Wi,7)
def mattress(z=0):
 part('围布与厚芯')
 pad('羊毛垫',(0,-45,z+118),(1890,2460,236),Fl,Pi,84)
 for j in range(7):
  for i in range(5):
   x=(i-2)*340+70*(-1)**j;y=-45+(j-3)*304
   oval('绗结',(x,y,z+235-8*(max(abs(x)/945,abs(y+45)/1230))**5),(12,9,5),Pi,10)
def pillow(x=0,y=0,z=0):
 part('细麻枕')
 def fn(u,v):
  a=(u-.5)*2;t=tau*v
  return (x+a*443,y+281*cos(t)*(1-.12*a**8),z+167+166*sin(t)*(1-.88*a**6)+8*a**8*sin(14*t))
 rings=[[fn(i/40,j/48) for j in range(48)] for i in range(41)]
 skin('褶口枕',rings,Fl)
 for v in [0,.5]:tube('侧滚绳',[fn(u,v) for u in np.linspace(0,1,50)],4,Pi)
 for u in [.025,.975]:tube('系边',[fn(u,v) for v in np.linspace(0,1,48,endpoint=False)],4,Pi,8,True)
def duvet(z=0):
 part('夹芯与麻面')
 pad('被褥',(0,-350,z+56),(1920,1850,112),Fl,'piping',110)
 def fn(u,v):
  return (1900*(u-.5),566-(1-v)*(440-160*u+17*sin(9*u)),z+119+17*sin(pi*v)+7*sin(26*u+5*v)+5*cos(18*u-3*v))
 cloth('斜翻被头',fn,Fl,96,24,10,lambda u,v:(12*u,3*v));trim(fn,5.5,Pi)
def cover(z=0,dy=0):
 part('石榴格垂被')
 def fn(u,v):
  t=1060*v;a=tau*12*u
  wr=(4*cos(a)+2*sin(2*a+v*5))*(.6+.4*cos(6*v))
  if t<368:y=-1458+wr;h=t
  elif t<462:
   b=(t-368)*pi/188;y=-1398-60*cos(b)+wr;h=368+60*sin(b)
  else:y=-1398+(t-462);h=428+wr
  return ((u-.5)*1920,y+dy*(1-max(0,(t-462)/598)),z+h)
 cloth('T01 绒面',fn,'T01',145,84,7,lambda u,v:(2*u,1060*v/386-.031))
 trim(fn,5,Si)
 for v in [.023,.963]:tube('压边',[fn(u,v) for u in np.linspace(0,1,150)],4.1,Si,7)
def bed():
 part('01 床箱承条')
 for a in [-1,1]:
  box('长枋',(a*1001,0,330),(110,2680,350),W,6);box('端枋',(0,1370 if a>0 else -1310,330),(1980,110,350),W,7)
  for h in [185,466]:
   box('长枋起线',(a*1056,0,h),(15,2640,26),U,5)
   box('横枋起线',(0,1425 if a>0 else -1363,h),(1960,16,26),U,5)
 for j in range(17):box('承条',(0,(j-8)*151,482),(1900,138,46),U,3)
 part('02 床头与背幔');box('床头',(0,1360,722),(1970,95,1140),W,9)
 cloth('内背幔',lambda u,v:(2010*(u-.5),1276+25*sin(36*pi*u+v*.5),831+2010*v),Wi,160,15,6,lambda u,v:(12*u,12*v))
 for a in [-1,1]:
  part('03 左柱' if a<0 else '04 右柱')
  for s in [-1,1]:
   c=(1061*a,s*1380,0)
   pr=[(82,0),(90,9),(90,52),(82,66),(75,120),(90,144),(91,166),(78,179),(78,474),(92,496),(90,533),(81,548),(72,573),(68,614),(65,810),(63,1070),(71,1092),(79,1106),(78,1134),(66,1150),(55,1230),(50,1760),(52,2250),(61,2490),(70,2540),(73,2560),(67,2580),(59,2600),(60,2666),(82,2690),(84,2716),(73,2732),(73,2942),(98,2950),(98,2970),(79,2984),(62,3000),(45,3030),(43,3050),(57,3088),(58,3110),(51,3134),(26,3160),(21,3174),(32,3196),(30,3213),(17,3233),(4,3250)]
   wheel(pr,W,48,'双节车柱',c)
   for r,h in [(90,148),(88,502),(74,1110),(69,2550),(84,2696),(78,2982),(43,3044)]:ring(r,h,6,U,c,40)
 part('05 顶架')
 box('顶帐',(0,0,2931),(2090,2760,29),Wi,7)
 for a in [-1,1]:
  box('顶侧枋',(a*1061,0,2889),(92,2670,109),W,5);box('顶横枋',(0,a*1380,2889),(2030,93,109),W,5)
  valance(2640,0,2723,a*1100,1)
  curtain(False,a,a*778,-1440,70)
 valance(2020,-1488,2723)
 mattress(505);duvet(740)
 for a in [-1,1]:pillow(a*461,880,733)
 cover(436,77)
models.update(F01=bed,F19=curtain,F20=valance,D05=hook,D06=cord,D09=pillow,D10=cover,D12=duvet,D13=mattress,D07=lambda:curtain(True))
details.update(F01=((.31,-1,.32),(0,-.23,-.226),.72),D06=((.2,-1,1.8),(.296,-.15,0),.47),D10=((.14,-1,.55),(.17,-.14,0),.41),F19=((.2,-1,.21),(0,0,-.15),.24),D07=((.22,-1,.2),(.09,0,-.12),.33))
