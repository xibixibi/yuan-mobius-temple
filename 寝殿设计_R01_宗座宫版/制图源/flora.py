from draft import *
from math import *
from bed import grid
def plus(a,b):return tuple(i+j for i,j in zip(a,b))
def pet(O,az,k,mat='petal',tip=0):
 R=rotmat((0,tip,az))
 def f(u,v):
  x=4+72*v**1.92+2.7*sin(pi*v)*sin(radians(az))
  y=(u-.5)*(1.2+44*(sin(pi*v)**.74))
  z=108*v-80*v**4+9*(2*u-1)**2*sin(pi*v)+4*sin(u*pi*4)*v*v
  return O+R@np.array([x,y,z])*k
 grid(f,8,17,mat)
 tube([f(.5,j/17) for j in range(15)],.6*k,'bud',5)
def blade(O,deg,k,mat='leaf'):
 R=rotmat((0,0,deg))
 def f(s,t):
  w=(.9+sin(t*pi)**.72*28)*(s-.5)
  return O+R@np.array([t*88,w+8*sin(t*pi)*sin(radians(deg)),131*t-t**3*91+.24*abs(w)])*k
 grid(f,4,12,mat);tube([f(.5,i/12) for i in range(13)],.84*k,'leaf2',5)
def stamen(O,k=1):
 for a in range(6):
  q=pi*a/3
  p=plus(O,(k*23*cos(q),k*23*sin(q),k*(42+a%2*7)))
  rod(O,p,.96*k,'leaf2',6);ell(p,(1.8*k,6*k,1.85*k),'ochre',(0,8,a*60),10)
 rod(O,plus(O,(0,0,55*k)),1.1*k,'leaf2',7)
def stem(to,base=(0,0,0),r=2.6):
 x,y,z=to
 tube([base,(base[0],base[1],z*.47),(.52*x+base[0]*.48,.5*y+base[1]*.5,z*.74),to],r,'leaf',8)
def bulb(O,k):
 for j in range(3):
  def face(u,t):
   a=tau*(j+u)/3+.22*t
   r=(.9+13*sin(t*pi)**.75)*(1+.07*cos(pi*2*u))
   return plus(O,((r*cos(a)+11*t*t)*k,r*sin(a)*k,t*k*67))
  grid(face,8,14,'ivory' if j else 'linenlight')
  tube([face(.03,t/18) for t in range(19)],.5*k,'bud',n=6)
def flower(O,k):
 for j in range(6):pet(O,j*60,k,'petal' if j%2 else 'white',4 if j%2 else -9)
 stamen(O,k)
item("B01","白百合 · 盛放单枝","花材","六片花被呈细长漏斗，瓣缘自然回翻。冷白花片托出赭色花药。","花片薄面双面受光，内脉微黄。入瓶段保留直茎，不烘死交叉阴影。")
O=(0,0,366)
part("弯茎花托",(0,0,-30),"leaf")
stem(O);ell((0,0,365),(11,11,14))
part("披针形叶",(-127,0,-40),"leaf")
for i in range(4):blade((0,0,172+35*i),15+i*136,1.26-i*.15)
part("外轮三瓣",(142,0,40),"petal")
for j in range(3):pet(O,120*j,1,tip=-9)
part("内轮三瓣",(-110,0,112),"white")
for j in range(3):pet(O,120*j+60,1,'white',4)
part("蕊柱与花药",(22,0,177),"ochre");stamen(O)
item("B02","白百合 · 待放花苞","花材","三条芽绿合缝在尖部收束，花苞略向光源倾斜。","与盛放枝共用材质，近景保留花尖接缝。摆放时改变弯向。")
part("分枝茎",(0,0,-32),"leaf");stem((25,0,310))
part("细叶",(-110,0,0),"leaf2")
for i in range(4):blade((10+i*4,0,170+i*32),i*145,.80-i*.09,'leaf2')
part("花苞",(0,0,42),"ivory");bulb((25,0,310),1)
part("萼托",(92,0,0),"leaf")
for i in range(3):blade((25,0,305),120*i,.24)
item("B03","百合 · 配叶枝","花材","披针形叶随茎上升逐层缩短，下层叶尖向外下垂。","叶鞘收拢接茎，枝梢变细，正反两面明度与叶脉不同。")
part("细茎",(0,0,0),"leaf");stem((0,0,348),r=2.1)
for i in range(2):
 part(['下层大叶','上层嫩叶'][i],[(120,0,-60),(-111,0,60)][i],['leaf','leaf2'][i])
 for j in range(i*4,4*i+4):blade((0,0,160+26*j),j*139+21,1.19-.078*j,['leaf','leaf2'][i])
item("B04","银瓶用百合花束","花材","三花两苞逐层抬高，最低一枝斜向铜镜。瓶颈处束幅小于55。","插入 S03 时根部放在瓶底以上 100，花瓣朝向错开，瓶身另计。")
for i,(x,y,z,k) in enumerate([(-81,-27,313,.98),(96,-11,347,.92),(-15,41,417,.89)]):
 part(['左花枝','右花枝','高花枝'][i],[( -260,0,30),(250,0,30),(0,0,234)][i],'petal')
 stem((x,y,z),(x*.13,y*.12,0));flower((x,y,z),k)
part("两枝花苞",(121,158,245),"ivory")
for x in [-67,83]:
 stem((x,58,363),(x*.09,11,0));bulb((x,58,363),.87)
part("配叶",(0,0,-180),"leaf")
for i in range(3):
 t=i*120;x=18*cos(radians(t));y=18*sin(radians(t));stem((x,y,295),(x,y,0))
 for j in range(4):blade((x,y,170+31*j),t+j*24,1.26-j*.1)
item("B05","桌上小花插","花材","矮腹银插开十四道缓旋起筋，双花一苞压低，避开镜中视线。","银胎旋压出圈足，枝条单独枢轴。茶几与梳理台可复用。")
part("银瓶",(0,0,0),"silver");lathe((0,0,0),[(0,0),(45,0),(47,6),(32,16),(62,51),(64,69),(46,92),(24,101),(26,123),(33,126),(32,130),(21,130),(19,105),(27,88),(45,61),(18,20),(0,20)])
part("压银口与足",(-135,0,-12),"silver")
for z,r in [(9,42),(104,26),(128,33)]:ring((0,0,z),r,1.8)
part('细长起筋',(15,-147,-22),'silver')
for i in range(14):
 a=i*tau/14
 tube([(r*cos(a+.06*j),r*sin(a+.06*j),z) for j,(r,z) in enumerate([(34,17),(62,51),(64,69),(46,92)])],1.2,'silver',6)
part("两朵白花",(0,0,115),"white")
for i in [-1,1]:
 O=(48*i,-5,219+i*22);stem(O,(i*6,0,36),1.8);flower(O,.59)
part("叶与苞",(141,0,60),"leaf")
stem((9,40,236),(0,5,34),1.5);bulb((9,40,236),.63)
for i in range(5):blade((0,0,143+i*9),145*i,.75,'leaf2' if i%2 else 'leaf')
def fruit(code,name,pr,col,r,H):
 item(code,name,"果品","果肩分五处缓棱，果萼内收。保留自然偏轴，落于 S12 银盘。","果皮、果梗和叶按生长方向分层。果梗插入顶窝，避免悬空。")
 part('果体',(0,0,0),col)
 def turn(a,r,z):
  sc=r*(1+.028*cos(5*a)+.017*sin(2*a))
  return (sc*cos(a)+(5 if code=='B07' else -2)*(z/H)**2,sc*sin(a),z*(1+.012*sin(5*a)))
 profile=np.asarray(pr,dtype=float)
 refined=[]
 for j in range(len(profile)-1):
  a,b,c,d=[profile[min(len(profile)-1,max(0,j+n))] for n in (-1,0,1,2)]
  for u in np.arange(6)/6:
   r1,z1=.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3)
   refined.append((max(0,r1),max(0,z1)))
 pr=refined+pr[-1:]
 pts=[turn(i*tau/70,r,z) for r,z in pr for i in range(71)]
 mesh(pts,[(j*71+i,j*71+i+1,j*71+i+72,j*71+i+71) for i in range(70) for j in range(len(pr)-1)],col)
 part('蒂窝与果萼',(0,0,-18),'brown')
 for j in range(5):
  a=tau*j/5
  rod((0,0,4),(8*cos(a),8*sin(a),2.8),1.1,'brown',n=6)
 part('果梗',(0,0,27),'dark');tube([(0,0,H-10),(2,0,H+6),(8,2,H+15)],1.9,'brown')
 part('叶片',(33,0,18),'leaf');blade((3,0,H+6),-28,r/93)
fruit('B06','红皮苹果',[(0,5),(16,0),(27,5),(39,29),(42,54),(36,70),(25,76),(13,74),(0,64)],'pome',42,70)
fruit('B07','长颈秋梨',[(0,3),(16,0),(32,7),(41,27),(39,44),(32,56),(21,72),(14,95),(8,99),(0,94)],'ochre',37,96)
item('B08','紫葡萄串','果品','紫褐小果在穗肩聚拢，梗向一侧倾出。横卧于银盘外侧。','疏密错开，近镜保留果粉和细小果蒂，远处用合组网格。')
part('支梗',(0,0,42),'leaf');tube([(-70,0,33),(0,0,44),(54,0,39),(83,0,64)],3)
for i in range(3):
 part(['穗尖','中段','穗肩'][i],[( -60,0,-15),(0,0,-32),(60,0,0)][i],'plum')
 for j in range(2):
  for k in range(i+2):
   x=-68+(i*2+j)*24+2*sin(k*2+i);y=(k-(i+1)/2)*23+j*4+3*cos(j+k+i)
   rod((x*.84,0,39),(x,y,21),1.36,'leaf',n=6)
   ell((x,y,14),(12.9,12.6,14),'plum' if (k+j)%2 else 'ink',(0,0,0),26)
   if k<=i:ell((x+2,y+10,33),(12,12,14),'ink',n=26)
part('叶',(35,0,75),'leaf2')
for ang in [20,63,116]:blade((60,0,40),ang,.46)

