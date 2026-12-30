# W03 · polygonal marquetry. All cutting lines resolved into a single flush tessellation.
def city(cx,y,cz,w,h):
 verts=[];fs=[];materials=[];directions=[]
 def cut(points,k,a=2):
  if sum(a*d-b*c for (a,b),(c,d) in zip(points,points[1:]+points[:1]))<0:points=points[::-1]
  fs.append(list(range(len(verts),len(verts)+len(points))));verts.extend(points);materials.append(k);directions.append(a)
 def rec(x,b,X,t,k,a=2):cut([(x,b),(X,b),(X,t),(x,t)],k,a)
 def line(x,z,X,Z,d,k):
  dx,dz=V((z-Z,X-x)).normalized()*(d/2);cut([(x+dx,z+dz),(X+dx,Z+dz),(X-dx,Z-dz),(x-dx,z-dz)],k,0 if abs(x-X)>abs(z-Z) else 2)
 def arc(x,z,a,b,k):
  cut([(x+a*cos(t),z+b*sin(t)) for t in np.linspace(0,pi,21)],k)
 def gate(x,z,w,h):
  a=w*.5;b=a*.9;u=z+h-b
  for width,rise,col in [(a+3,b+2,'maple'),(a,b,'walnut'),(a-2,b-1,'ebony')]:
   cut([(x+width,z)]+[(x+width*cos(t),u+rise*sin(t)) for t in np.linspace(0,pi,17)]+[(x-width,z)],col)
  for s in (-1,1):
   X=x+s*(a+1.5);rec(X-1.5,z,X+1.5,u,'maple');rec(X-3,u-1,X+3,u+2,'lime',0);rec(X-3,z,X+3,z+2,'lime',0)
 rec(-480,0,480,236,'umber',0)
 for s in [-1,1]:
  for j,(x,b,a) in enumerate([(408,107,49),(351,143,54),(296,123,46),(234,167,52),(198,137,29),(134,151,40),(95,133,30)]):
   x=x*s;u=x-a*.5;v=x+a*.5
   rec(u,36,v,b,['pear','maple','amber'][j%3]);rec(x+a*.14,36,v,b,'walnut')
   cut([(u-2,b),(x-3,b+11+j%2*5),(v+2,b)],'amber',0)
   for l in range(2):
    for m in range(3):rec(u+5+l*9,b-15-m*19,u+9+l*9,b-5-m*19,'umber')
   if j in (1,3):
    rec(u+3,b,v-3,b+24,'pear');rec(u+1,b+23,v,b+26,'maple',0)
    for l in [-1,0,1]:gate(x+l*12,b+4,5,15)
    cut([(u,b+26),(x,b+49),(v,b+26)],'ebony',0)
 # courtyard
 rec(-450,12,450,65,'pear',0)
 for a in np.arange(-18,19):
  line(24*a,12,9*a,65,1.15,'umber')
 for i in (14,29,41,51,58,63):rec(-450,i,450,i+1.55,'walnut',0)
 for s in [-1,1]:
  cut([(s*291,15),(s*291,168),(s*97,134),(s*97,65)],'walnut',0)
  line(s*291,166,s*94,131,7,'maple');line(s*291,14,s*98,64,3,'ebony')
  rec(min(s*294,s*285),13,max(s*294,s*285),176,'pear')
  for j in range(4):
   t=[0,.33,.61,.83,1];a,b=t[j:j+2];x=s*(282-178*(a+b)/2);z=19+48*(a+b)/2
   gate(x,z,(b-a)*144,111-61*(a+b)/2)
 # dome, ribs and lantern
 arc(0,149,85,58,'amber')
 for a in [78,44,15]:
  p=[(a*cos(t),149+57*sin(t)) for t in np.linspace(.03,pi-.03,23)]
  for (x,z),(X,Z) in zip(p,p[1:]):line(x,z,X,Z,1.55,'maple')
 rec(-9,204,9,215,'pear');rec(-2,214,2,220,'maple')
 rec(-104,64,104,132,'pear');rec(-106,124,106,131,'maple',0)
 rec(-104,131,104,143,'walnut',0);rec(-111,141,111,144,'ebony',0)
 cut([(-108,144),(0,178),(108,144)],'pear',0)
 for s in [-1,1]:line(0,178,s*110,143,2,'ebony')
 cut([(8*cos(t),155+8*sin(t)) for t in np.linspace(0,tau,24,endpoint=False)],'umber')
 for x in [-66,0,66]:gate(x,65,51,51)
 rec(-112,62,112,66,'umber',0);rec(-116,59,116,62,'maple',0)
 for q,d,k in [(0,7,'walnut'),(6,2,'maple'),(8,4,'ebony'),(12,1.4,'pear')]:
  for a in [q,236-q-d]:rec(-480+q,a,480-q,a+d,k,0)
  for a in [-480+q,480-q-d]:rec(a,q,a+d,236-q,k)
 for x in [-471,471]:
  for z in [9,227]:
   for a,k in [(8,'ebony'),(5,'maple')]:cut([(x+a,z),(x,z+a),(x-a,z),(x,z-a)],k)
 vs,es,tr,_,_,ids=mathutils.geometry.delaunay_2d_cdt([V(v) for v in verts],[],fs,1,.001,True)
 v=[(cx+a*w/960,y,cz+(b-118)*h/236) for a,b in vs];faces=[];slots=[];axes=[];pieces=[]
 for f,g in zip(tr,ids):
  if g:
   faces.append(f);i=max(g);slots.append(materials[i]);axes.append(directions[i]);pieces.append(i)
 o=obj('W03 · 镶木刀路',v,faces,slots,axis=axes,fix=False)
 me=o.data;attr=me.attributes.new('veneer_id','INT','FACE');attr.data.foreach_set('value',pieces)
 for p,i in zip(me.polygons,pieces):
  for j in p.loop_indices:me.uv_layers.active.data[j].uv.x+=(i*.618)%1
 return o
def chest():
 part('01 托座与短脚')
 for x in [-483,483]:
  for y in [-211,211]:
   box('短脚',(x,y,34),(90,90,68),'umber',4)
   box('脚缘',(x,y,9),(91,91,10),'walnut',2)
 for z,w,h,a,k,b in [(75,1092,506,14,'umber',3),(93,1105,517,22,'walnut',4),(106,1082,496,4,'umber',1),(113.5,1078,493,11,'walnut',3)]:
  box('起线台座',(0,0,z),(w,h,a),k,b)
 part('02 榫接空箱')
 for s in [-1,1]:
  box('前后长板',(0,s*228.5,261),(996,30,284),'walnut',1.7)
  box('侧板',(s*518,0,261),(32,409,284),'walnut',1.8,2)
  for t in [-1,1]:
   box('角梃',(s*516,t*224,261),(36,39,284),'umber',2.2)
   for z in [161,342]:
    box('穿榫',(s*515.8,t*229, z),(36.6,14,38),'walnut',.65,0)
   box('内压条',(s*489,t*209,151),(15,9,64),'umber',1.4)
  box('侧板内榫',(s*499.9,0,261),(4.2,409,282),'umber',.8)
  for t in [-1,1]:box('侧板盖缝',(s*498,t*209,262),(8.2,10,280),'walnut',.6)
 for i in range(5):box('箱底拼板',(0,-170.8+i*85.4,128),(996,85.32,18),'walnut',.6)
 part('03 城景镶片')
 box('镶板胎',(0,-248.65,262.725),(969,10.3,241.03),'umber',1.7)
 city(0,-253.89,262.725,954,226)
 for s in [-1,1]:
  box('直压边',(s*480.75,-255.85,262.725),(7.5,4.1,241.03),'walnut',1.2)
  box('平压边',(0,-255.85,262.725+s*116.75),(954,4.1,7.5),'walnut',1.25)
 body=group
 lid=part('04 后铰与掀盖',(0,251,397))
 box('掀盖',(0,0,421.5),(1120,530,34),'walnut',4)
 box('盖缘线',(0,-6,406),(1105,504,5),'umber',1.7)
 for x in [-362,362]:
  box('盖底穿带',(x,0,395),(33,402,17),'umber',2)
  box('上铰叶',(x,251,403.8),(22,6,5),'bronze',.5)
  rod('后铰销',(x-40,251,397),(x+40,251,397),3,'bronze')
  for j in [-1,0,1]:
   group_set(lid if j==0 else body)
   rod('铰节',(x+j*24-11.8,251,397),(x+j*24+11.8,251,397),6,'bronze')
  box('后铰叶',(x,245.5,392),(70,4,20),'bronze',.8)
  for a in [-21,21]:rod('钉',(x+a,247.5,390),(x+a,249.3,390),3.3)
  group_set(lid)
 part('05 驼色坐面',(0,0,438.5),lid)
 pad('薄坐垫',(0,0,467.25),(1097,500,57.5))
def group_set(g):
 global group
 group=g
models={'F02':chest}
