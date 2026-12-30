Ag='silver';Ac='chased';Br='bronze';Fe='iron';W='walnut';U='umber';A='amber';Ma='maple'
def polar(r,t,z):return (r*cos(t),r*sin(t),z)
def ring(r,z,a,k=Ag,c=(0,0),n=64):
 return tube('圆箍',[(c[0]+r*cos(t),c[1]+r*sin(t),z) for t in np.linspace(0,tau,n,endpoint=False)],a,k,8,True)
def wheel(rz,k=Ag,n=64,name='旋胎',c=(0,0,0),deform=None):return lathe(name,c,rz,k,n,deform)
def frond(fn,x,y,dx,dy,w,k=Ag):
 # embossed serrated leaf with raised midrib
 p=[];q=[]
 for t in np.linspace(0,1,17):
  u=x+t*dx;v=y+t*dy+.08*dx*sin(pi*t)
  b=w*(.02+sin(pi*t)**.72)*(.63 if round(t*16) in [5,9,13] else 1)
  d=hypot(dx,dy)
  p.append([fn(u+dy/d*b*l,v-dx/d*b*l,h*(.018+sin(pi*t))) for l,h in [(-1,-.14),(-.65,.56),(0,1.12),(.65,.56),(1,-.14),(0,-.35)]])
 skin('折叶',p,k)
def feathers(profile,start,span,r=70):
 def at(x,y,a):
  z=start+y*span/48;rad=np.interp(z,[p[1] for p in profile],[p[0] for p in profile])
  return polar(rad+a,x/r,z)
 for j in range(6):
  x0=(j/3+1)*pi*r
  def fn(x,y,z):return at(x0+x*tau*r/432,y,z)
  tube('M02 卷茎',[fn(x,15-6*cos(x*tau/72),.16) for x in np.linspace(0,72,34)],.72,Ac,7)
  tube('涡心',[fn(39+(8-t)*cos(t),29+(8-t)*sin(t),.19) for t in np.linspace(-pi*.5,5.8,27)],.76,Ag,7)
  for x,y,u,v in [(0,9,9,28),(13,12,14,31),(23,18,7,13),(38,20,20,-17),(49,18,21,20),(56,13,14,-11)]:frond(fn,x,y,u,v,4.4)
def ewer():
 part('01 喇叭足')
 wheel([(75,0),(77,1),(77,4),(75,6),(68,8),(65,11),(64,14),(60,17),(51,22),(40,31),(32,42),(27,54),(25,62),(25,81),(29,91),(36,95),(37,99),(34,104),(28,106),(28,115)])
 for r,z in [(68,9),(26,71),(27,81),(36,98)]:ring(r,z,1.5)
 part('02 锤银球腹')
 pr=[(28,112),(39,114),(49,119),(61,126),(75,138),(85,151),(92,166),(97,182),(98,196),(97,209),(94,221),(89,233),(80,246),(67,258),(54,269),(43,280),(36,292),(32,304),(32,319),(35,334),(40,346)]
 wheel(pr+[(38.5,346)]+[(r-1.65,z) for r,z in pr[-2:0:-1]],Ag,96,deform=lambda r,z,t,i: (r+(sin(24*t+.04*z)*1.22 if 125<z<183 else 0),)*2+(z,))
 for r,z in [(40,115),(97.2,178),(97,211),(32.3,307),(33,325),(34.5,330)]:ring(r,z,1.25)
 part('03 外翻流口')
 def lip(r,z,t,i):
  f=((z-346)/28);m=max(0,cos(t))**8*f**2
  return (r+38*m,r, z+10*m)
 wheel([(39.96,345.93),(43,351),(48,357),(56,365),(61,370),(62,373),(62,374),(60,374),(59,371),(54,366),(46,357),(41,351),(38.48,345.93)],Ag,96,deform=lip)
 part('04 弯柄榫头')
 def handle(pts,r):tube('卷柄',curve([(x,0,z) for x,z in pts]),r,Ag,16)
 handle([(-89,166),(-105,195),(-113,231),(-111,270),(-101,307),(-80,334),(-59,341),(-35,333)],8.33)
 handle([(-86,330),(-96,366),(-104,393),(-101,405),(-89,410),(-81,403),(-86,395)],5.2)
 for x,z in [(-89,167),(-39,333)]:oval('榫头',(x,0,z),(10,12.45,11),Ag)
 part('05 拱盖与提钮',(0,0,374))
 wheel([(58,374.3),(62,374.3),(63.2,377),(62,381),(56,385),(45,390),(30,394),(24,396),(22,400),(22,405),(20,407),(14,408),(8,412),(7,418),(10,422),(12,427),(11,433),(8,437),(4,441),(3,446),(1,448.5)])
 ring(59,382,1.3);ring(22,403,1.3)
 part('06 披羽与口箍')
 feathers(pr,224,57)
def basin():
 part('01 沉底盆胎')
 wheel([(118,0),(143,1),(157,3),(167,6),(179,13),(190,22),(204,40),(219,66),(218,68),(216,68),(201,42),(188,26),(177,16),(166,10),(154,7),(128,4),(95,4),(89,5),(82,5),(75,4),(20,4)],Ag,144,deform=lambda r,z,t,i:(r+.92*cos(t*42-z*.016)*sin(pi*min(1,z/66)),)*2+(z,))
 part('02 卷边宽沿')
 wheel([(218,65.5),(222,67),(243,73),(260,77),(263,77),(264.5,79),(264.5,81),(263,82.81),(260,82.81),(257,80),(239,76),(222,71),(216,68),(216,65.5)],Ag,144)
 ring(222,70.8,1.36);ring(256,80,1.3)
 for j in range(72):
  t=tau*j/72;path=[polar(224+29*a,t+.036*a,71.35+7.7*a) for a in np.linspace(0,1,7)]
  tube('错锤',path,[.14,.52,.81,1,.87,.55,.14],Ac,6)
 part('03 九段回藤 · 十八旋筋')
 ring(87,5,2);ring(93,4.2,1.1,Ac);ring(23,4,1.3)
 for j in range(18):
  rings=[]
  for a in np.linspace(0,1,16):
   t=tau*j/18+.21*a;r=24+57*a;w=.14+sin(pi*a)**.6*(4+7*a)
   rings.append([polar(r,t+w*cos(v)/r,4+w*.49*sin(v)) for v in np.linspace(0,tau,10,endpoint=False)])
  skin('旋筋',rings,Ag)
 def fn(x,y,z):return polar(y,x/140,np.interp(y,[95,128,154,166,177,188],[4,4,7,10,16,26])+z)
 for j in range(9):
  x=j*tau*140/9
  tube('M01 回藤',[fn(x+t*tau*140/9,158+12*cos(tau*t),.65) for t in np.linspace(0,1,40)],1.95,Ac,8)
  tube('卷须',[fn(x+65+(11-t)*cos(t),138+(10-t)*sin(t),.72) for t in np.linspace(-.6,6,26)],1.43,Ag,7)
  for l in range(4):
   for m in range(4-l):
    y=143-l*11;oval('葡萄',fn(x+25+(m-(3-l)/2)*11.5,y,.44),(5.6,5.6,4.3),Ag,12)
  for u,v,a,b in [(5,166,23,-19),(40,150,15,-25),(84,166,-2,-22),(82,157,20,-27)]:frond(lambda x,y,z:fn(x,y,z*2.9),x+u,v,a,b,9)
 part('04 可选水位参考',(0,0,38)).empty_display_size=.194
 group.empty_display_type='CIRCLE'
models.update(S01=ewer,S02=basin)
details.update(S01=((.18,-1,.36),(0,0,.105),.54),S02=((.32,-1,1.7),(0,-.13,-.034),.56))
