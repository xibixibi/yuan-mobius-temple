def blade(origin,t,rise,length,width,arch,kind='foliage',size=1,lean=0):
 x,y,z=origin
 def fn(u,v):
  q=u*2-1;f=sin(pi*v)**.71
  a=t+.1*sin(pi*v);l=length*v
  b=(.027+f)*width*q
  h=rise*v+arch*f+(abs(q)**1.6*.29-.12)*width*f+1.2*sin(v*12)*q**3
  return (x+size*(l*cos(a)-b*sin(a)),y+size*(l*sin(a)+b*cos(a)-h*lean),z+h*size)
 cloth('花被' if kind=='lily' else '披针叶',fn,kind,8,24,.24*size)
 tube('中脉',[fn(.5,v) for v in np.linspace(.01,.94,18)],.46*size,'piping' if kind=='lily' else 'leaf',5)
def branch(kind=1,x=0,y=0,z=0,X=0,Y=0,H=365,s=1,angle=.13,neck=150,leaves=5):
 root=part(['','盛开枝','花苞枝','配叶枝'][kind],(x,y,z))
 def pos(u):
  v=max(0,(u-neck)/(H-neck))
  return (x+X*v**1.36,y+Y*v**1.36,z+u)
 tube('茎',[pos(t) for t in np.linspace(0,H,33)],[s*(3.1-.85*t) for t in np.linspace(0,1,33)],'foliage',12)
 for j in range(leaves):
  t=j/max(1,leaves-1);h=neck+12*s+t*(H-neck-46*s)
  blade(pos(h),angle+2.4*j,21+53*t,(103-36*t)*(1 if kind!=2 else .62),13-3*t,46-9*t,size=s)
 if kind==3:return
 p=pos(H);a,b,c=p
 oval('萼托',p,(10*s,10*s,14*s),'leaf',20)
 if kind==2:
  rings=[]
  for v in np.linspace(0,1,25):
   rings.append([(a+s*(9*v+(1+13.5*sin(pi*v)**.68)*(1+.069*cos(t*3))*cos(t)),b+s*(1+13*sin(pi*v)**.72)*sin(t),c+v*67*s) for t in np.linspace(0,tau,30,endpoint=False)])
  skin('花苞',rings,'bud',scale=74*s)
  for j in [0,10,20]:tube('萼缝',[r[j] for r in rings],.45*s,'foliage',6)
  return
 for j in range(6):
  t=angle+j*pi/3;L=(70+6*(j%2));h=48+7*sin(t*2)
  def petal(u,v):
   q=2*u-1;f=sin(pi*v)**.62
   r=5+L*(1-cos(v*pi*.55))-.08*L*v**5;w=(20+3*(j%2))*(.085+f)*q
   height=h*v+31*sin(v*pi*.86)+7*q*q*f+1.7*q**3*sin(19*v)-19*v**6
   return (a+s*(r*cos(t)-w*sin(t)),b+s*(r*sin(t)+w*cos(t)-.26*height),c+s*(height+sin(t)*r*.22))
  cloth('外轮' if j%2 else '内轮',petal,'lily',13,27,.26*s)
  tube('黄白脉',[petal(.5,v) for v in np.linspace(.02,.82,16)],.47*s,Pi,5)
  st=[(a+s*r*cos(t),b+s*(r*sin(t)-.26*v),c+s*v) for r,v in [(2,1),(7,24),(18,44),(23,48)]]
  tube('花丝',curve(st),.89*s,Pi,7);an=oval('花药',st[-1],(5.1*s,1.8*s,1.65*s),A,14);turn(an,st[-1],t+pi/2)
 tube('花柱',[p,(a,b-s*15,c+s*57)],1.37*s,'green')
 oval('柱头',(a,b-s*15,c+s*57),(3*s,3*s,2*s),'green',12)
def bunch(small=False):
 if small:
  part('十四道旋筋矮插')
  wheel([(39,0),(43,6),(39,11),(32,16)])
  shell([(30,14),(47,25),(63,43),(64,61),(59,75),(41,90),(26,101),(25,113),(31,125),(33,130)],Ag,2.4,98,lambda r,z,t,i:(r+1.1*cos(14*t+z*.036)*max(0,1-abs(z-60)/53),)*2+(z,))
  ring(32,127,1.4)
  for j,(k,x,y,h) in enumerate([(1,-48,-3,179),(1,45,2,207),(2,5,16,201)]):branch(k,6*(j-1),0,36,x,y,h,.575,j*.81,98,3)
 else:
  for j,(k,x,y,h) in enumerate([(1,-88,-22,322),(1,91,-22,348),(1,-12,45,415),(2,-38,14,342),(2,56,21,364),(3,0,-16,278)]):
   a=tau*j/6
   branch(k,10*cos(a),10*sin(a),0,x,y,h,.93,j*.59,157,3 if k!=3 else 5)
def fruit(pear=False):
 part('果体与果萼')
 pr=[(3,4),(11,.8),(24,1),(34,6),(40,16),(41,26),(39,39),(34,51),(25,64),(20,77),(17,91),(14,97),(8,100),(3,96)] if pear else [(3,5),(13,1),(22,1),(29,6),(35,16),(41,33),(42,47),(39,60),(32,71),(22,76),(16,75),(10,71),(4,65)]
 rings=[]
 for r,z in pr:
  ringp=[]
  for t in np.linspace(0,tau,72,endpoint=False):
   l=cos(5*t+.013*z);R=r*(1+.026*l+.021*cos(t*2+.7))
   ringp.append((R*cos(t)+(.00081*z*z if pear else .027*z),R*sin(t),z+1.33*l*(r/42)))
  rings.append(ringp)
 skin('秋梨' if pear else '苹果',rings,'quince' if pear else 'apple',scale=174)
 oval('萼',(0,0,4),(6,6,2.6),U,16)
 part('弯蒂与叶')
 h=94 if pear else 63;x=6 if pear else 1
 tube('果梗',curve([(x,0,h),(x+1,0,h+6),(7,2,h+14),(11,2,h+21)]),1.62,U)
 blade((7,1,h+14),-.61,6,32,7,14,size=.96)
def grapes():
 part('支梗')
 tube('主枝',curve([(-68,0,27),(-19,0,41),(39,0,44),(65,0,52),(85,0,65)]),2.5,'foliage')
 for i,n in enumerate([1,2,2,3,4,4,3]):
  x=-68+21*i;part('穗尖' if i<2 else '中段' if i<4 else '穗肩')
  for level in range(2):
   for j in range(n-level):
    y=(j-(n-level-1)/2)*23+sin(i*3)*4;z=12+level*20
    p=(x+level*4,y,z+random.uniform(-1.5,1.5))
    tube('小果蒂',[(x,0,35+i*1.1),p],1.1,'leaf',5)
    oval('葡萄',p,(11.5,12,12.8),random.choice(['grape','grape2','grape3']),20)
 part('叶')
 for j in range(5):blade((67,0,52),.18+j*.62,-1,36,9,14,size=.86)
models.update(B01=branch,B02=lambda:branch(2,X=25,H=310),B03=lambda:branch(3,H=350,leaves=9),B04=bunch,B05=lambda:bunch(True),B06=fruit,B07=lambda:fruit(True),B08=grapes)
for c in ['B01','B02','B03','B04','B05']:details[c]=((.34,-1,.65),(0,0,.345),.53)
details.update(B06=((.3,-1,.66),(0,0,.25),.59),B07=((.3,-1,.66),(0,0,.25),.59))
