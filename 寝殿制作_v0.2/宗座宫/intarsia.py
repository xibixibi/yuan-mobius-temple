"""R01 Italian tarsia cycle. One bookmatched walnut case, nineteen panels.
Rebuild after shell.py, before layout.py. All mesh sources come from the GLBs.
The cut plan is encoded in panel-local coordinates, the tarsia surface colours
from individual sheets of figured veneer. Y is up for both drawings and meshes.
"""
from joinery import *
from scipy.ndimage import gaussian_filter as blur
from PIL import ImageDraw

# Ebony, dark walnut, smoked walnut, heartwood, pear, boxwood, maple, pale
# maple, greenheart and holly. Each polygon selects an independent grain cut.
TINT = np.float32([[36,26,23],[55,39,32],[73,51,39],[89,61,45],
                   [106,75,54],[128,91,62],[146,107,73],[167,131,91],
                   [189,157,114],[213,186,146],[104,93,65],[134,128,89],
                   [82,82,64],[183,172,138],[143,73,43],[75,44,35]])
A,B=4096,2048
def slot(j):
 if j<12:
  level=j%3
  return 12+j//3*524,(10,830,1564)[level],498,(790,704,450)[level]
 if j<16:return 2115+(j%2)*651,14+((j-12)//2)*652,632,612
 return 2115+(j-16)*445,1330,311,673

class Cut:
 def __init__(self,j):
  self.j=j
  _,_,w,h=slot(j)
  self.W=500;self.H=round(500*h/w)
  self.scale=2*w/500
  self.map=Image.new('L',(w*2,h*2),33)
  self.d=ImageDraw.Draw(self.map);self.n=j
 def coords(self,v):
  return [(round(x*self.scale),round((self.H-y)*self.scale)) for x,y in v]
 def tone(self,t):
  self.n+=7
  return t+16*(self.n%16)
 def poly(self,t,*v):
  self.d.polygon(self.coords(v),fill=self.tone(t))
 def line(self,t,b,*v):
  self.d.line(self.coords(v),fill=self.tone(t),width=max(1,round(self.scale*b)),joint='curve')
 def rect(self,t,x,y,r,h):
  self.poly(t,(x,y),(r,y),(r,h),(x,h))
 def oval(self,t,x,y,rx,ry):
  self.poly(t,*[(x+rx*cos(i*tau/48),y+ry*sin(i*tau/48)) for i in range(48)])
 def hoop(self,t,x,y,r,b=3,sy=1,rot=0):
  self.line(t,b,*[(x+cos(a)*r*cos(rot)-sin(a)*r*sy*sin(rot),y+cos(a)*r*sin(rot)+sin(a)*r*sy*cos(rot)) for a in np.linspace(0,tau,100)])
 def leaf(self,x,y,dx,dy,t=10,w=.21):
  mid=(x+dx*.42,y+dy*.54)
  for s,m in ((1,t),(-1,t+1)):
   self.poly(m,(x,y),(x+.29*dx-dy*w*s*.87,y+.29*dy+dx*w*s*.87),
             (x+.56*dx-dy*w*s,y+.56*dy+dx*w*s),(x+dx,y+dy),mid)
  self.line(2,1.6,(x,y),mid,(x+dx,y+dy))
 def branch(self,x,y,dx,h,count=4):
  arc=lambda a:(x+dx*(sin(a*1.72)+.11*sin(a*6.28)),y+h*a)
  self.line(6,4,*[arc(a) for a in np.linspace(0,1,36)])
  for n in range(count):
   p=arc(.18+.72*n/count)
   t=(-1 if n%2 else 1)
   self.leaf(*p,t*h*.24+h*.1*dx/h,h*(.13+.09*cos(n)),(10,4,6)[n%3])
  x,y=arc(1)
  for i in range(5):
   u=i*tau/5+self.j
   self.leaf(x,y,25*cos(u),26*sin(u),7,.29)
  self.oval(4,x,y,6,6)
 def pavement(self,low,high,off):
  # A grid projected on to the floor of the niche.
  def row(y):return (250+off)*(1-y)+y*250,low+(high-low)*(1-y),95+230*y
  ys=(0,.128,.30,.56,1.)
  for k in range(4):
   a,h,r=row(ys[k]);b,h2,q=row(ys[k+1])
   for j in range(-3,3):
    self.poly(6 if (j+k)%2 else 3,(a+j*r/3,h),(a+(j+1)*r/3,h),(b+(j+1)*q/3,h2),(b+j*q/3,h2))
 def pier(self,x,low,high,s):
  for u,v,t in [(-19,-12,3),(-12,-4,6),(-4,6,8),(6,13,7),(13,19,4)]:
   self.rect(t,x+s*u,low,x+s*v,high)
  for y,sign in [(low,1),(high,-1)]:
   for q,w,h,t in [(0,32,9,4),(8,32,5,8),(12,24,10,6),(20,26,5,7),(25,20,3,3)]:
    self.rect(t,x-w,y+q*sign,x+w,y+(q+h)*sign)
 def arch(self,sky):
  H=self.H; spring=H-244
  self.rect(3,0,0,500,H)
  for s in (1,-1):
   x=250-s*145
   self.poly(1,(250-s*209,45),(x,158),(x,spring),(250-s*209,spring))
   self.line(5,4,(x,159),(x,spring))
   for n in range(7):
    self.line(2,3,(x,160+n*42),(250-s*208,45+n*56))
  # Looking into an illuminated second arcade through a deeper stone reveal.
  cx=250+(self.j//3-1.5)*18
  if sky:
   self.oval(7,cx,spring,123,134)
   self.rect(7,cx-123,157,cx+123,spring)
   for j in range(3):
    self.poly([6,10,4][j],(cx-123,150),
              *[(cx+u,spring-85-42*j+23*sin(u*.03+self.j+j)+11*cos(.07*u+j)) for u in range(-123,124,6)],(cx+123,150))
   for k in range(6):
    x=cx-98+k*36;y=spring-149+(k*37+self.j*21)%94
    self.rect(5,x,150,x+31,y)
    self.poly(8,(x,150),(x+22,150),(x+22,y),(x,y))
    self.poly(3,(x-2,y),(x+14,y+20),(x+34,y))
    for z in range(3):
     self.rect(3,x+4,z*27+y-79,x+10,z*27+y-65)
     self.rect(4,x+14,z*27+y-79,x+18,z*27+y-65)
   if self.j in (3,6):
    x=cx-44 if self.j==3 else cx+39
    self.rect(6,x-33,spring-120,x+33,spring-17)
    self.rect(8,x-27,spring-120,x+2,spring-17)
    self.oval(4,x,spring-17,35,41)
    self.oval(7,x-5,spring-17,24,41)
    self.rect(5,x-39,spring-25,x+39,spring-12)
    self.line(3,4,(x,spring+25),(x,spring+51))
    for i in (-1,0,1):
     self.rect(3,x+19*i-4,spring-69,x+19*i+4,spring-45)
     self.oval(3,x+19*i,spring-45,4,6)
   for n in (-1,1):
    x=cx+n*100
    self.pier(x,150,spring-47,n)
    self.oval(4,cx+n*68,257,11,71)
    self.line(1,4,(cx+n*68,169),(cx+n*68,260))
   self.rect(4,102,136,397,177)
   self.rect(8,101,167,397,180)
  else:
   self.rect(1,103,140,397,spring)
   self.oval(2,250,spring,159,161)
   for band in range(16):
    a,b=np.linspace(0,pi,17)[band:band+2]
    self.poly((2,3,4,2)[band%4],(250,spring-55),(250+163*cos(a),spring+166*sin(a)),(250+163*cos(b),spring+166*sin(b)))
   self.rect(1,103,110,397,spring-34)
   self.rect(2,108,121,392,spring-39)
  for k in range(19):
   t=(k/19)*pi;u=(k+1)/19*pi
   def p(a,r):return (250+r*cos(a),spring+r*sin(a))
   self.poly([5,6,6,7,5][k%5],p(t,178),p(u,178),p(u,219),p(t,219))
   self.line(3,2,p(t,178),p(t,219))
  for r,m,b in [(221,2,7),(214,8,5),(181,7,6),(175,3,4),(166,6,3)]:
   self.line(m,b,*[p(a,r) for a in np.linspace(0,pi,64)])
  self.pavement(50,166,cx-250)
  for x,s in ((54,1),(446,-1)):
   self.pier(x,45,spring,s)
   for i in range(3):self.leaf(x+s*14,H-64,s*(28+19*i),-80+i*24,5)
  self.sill(37)
 def sill(self,y):
  for u,v,t in [(0,12,3),(12,17,8),(17,26,5),(26,30,2)]:
   self.rect(t,10,y+u,490,y+v)
 def vessel(self,x,y,h,w,kind=0):
  profile=(
   [(0,.55),(.05,.55),(.08,.36),(.17,.27),(.24,.68),(.38,.95),(.51,1),(.62,.90),(.77,.42),(.91,.36),(.95,.55),(1,.55)],
   [(0,.68),(.07,.72),(.14,.39),(.2,.48),(.26,.80),(.5,.94),(.71,.86),(.76,.52),(.80,.53),(.91,.40),(.98,.68),(1,.7)],
   [(0,.72),(.06,.67),(.12,.32),(.25,.27),(.32,.5),(.38,.35),(.45,.29),(.51,.58),(.67,.96),(.81,1),(.92,.99),(.95,1.12),(1,1.12)]
  )[kind]
  cuts=[-1,-.84,-.54,-.32,.16,.63,.86,1]
  for (v,r),(v2,r2) in zip(profile,profile[1:]):
   for k,(l,u) in enumerate(zip(cuts,cuts[1:])):
    self.poly([3,6,9,7,5,4,6][k],(x+w*l*r,y+v*h),(x+w*u*r,y+v*h),(x+w*u*r2,y+v2*h),(x+w*l*r2,y+v2*h))
  for v,r in profile[1:-1:3]:
   self.line(3,3,(x-w*r,y+h*v),(x+w*r,y+h*v))
   self.line(7,2,(x-w*r*.81,y+h*v+3),(x+w*r*.72,y+h*v+3))
  r=profile[-1][1]*w
  self.oval(8,x,y+h,r,9);self.oval(2,x,y+h,r*.88,5)
  if kind==0:
   self.line(6,9,(x+w*.44,y+.87*h),(x+w*1.06,y+.89*h),(x+w*1.29,y+.76*h),(x+w*1.15,y+.63*h),(x+w*.78,y+.48*h))
 def codex(self,x,y,w,h,t):
  dx=w*.24
  self.poly(t,(x,y),(x+w,y),(x+w,y+h),(x,y+h))
  self.rect(8,x+7,y+6,x+w-4,y+h-5)
  self.poly(4,(x+w,y),(x+w+dx,y+19),(x+w+dx,y+h+18),(x+w,y+h))
  self.poly(t,(x,y+h),(x+w,y+h),(x+w+dx,y+h+18),(x+dx,y+h+18))
  for k in range(4):
   self.line(6,1,(x+9,y+8+k*(h-16)/4),(x+w-6,y+8+k*(h-16)/4))
  self.line(1,2,(x,y),(x+w,y),(x+w+dx,y+19))
  self.line(8,2,(x+w+6,y+9),(x+w+dx-5,y+19))
 def score(self):
  # Opposing slanted folios, prickings, ruled staves and square notation.
  for s in (-1,1):
   pt=lambda u,v:(250+s*(u-14*v/222),99+v+u*.23)
   self.poly(1,pt(-1,-12),pt(180,-12),pt(188,224),pt(1,222))
   self.poly(6,pt(0,-9),pt(173,-9),pt(173,214),pt(0,214))
   self.poly(9 if s<0 else 8,pt(0,0),pt(171,0),pt(171,217),pt(0,220))
   self.line(5,4,pt(0,0),pt(2,220))
   self.line(14,3,pt(14,17),pt(14,200),pt(157,200))
   self.line(14,3,pt(157,19),pt(14,19))
   for h in (39,78,117,156):
    for k in range(4):self.line(4,1.8,pt(21,h+k*6),pt(156,h+k*6))
    for k in range(7):
     u=27+k*19;y=h+(k*7+h*s)%18
     self.poly(1,pt(u,y),pt(u+6,y+2),pt(u+6,y+8),pt(u,y+6))
     if k%3:self.line(1,2,pt(u,y),pt(u,y-9))
 def armillary(self,x,y,r):
  self.vessel(x,y,r*.85,.38*r,2)
  h=y+1.72*r
  self.hoop(7,x,h,r,9)
  self.hoop(5,x,h,r*.92,5)
  for u,v,t in [(.32,.23,8),(.52,1.8,6),(.14,-.33,7),(.55,-.84,5)]:
   self.hoop(t,x,h,r-6,5,u,v)
  self.line(7,4,(x-r*.4,h-1.12*r),(x+.4*r,h+1.12*r))
  self.oval(6,x,h,r*.15,r*.15)
  for k in range(30):
   t=k*pi/15
   self.line(2,3,(x+cos(t)*(r-4),h+sin(t)*(r-4)),(x+cos(t)*(r+4),h+sin(t)*(r+4)))
 def floral(self,j):
  x=242+round(17*cos(j*.93));y=80;w=[73,86,76,81][j]
  self.rect(2,16,14,484,self.H-15)
  # Walnut block, hollow ogee shadow and the reflected light on the left jamb.
  self.poly(4,(20,22),(57,54),(57,self.H-61),(20,self.H-23))
  self.poly(1,(480,22),(443,54),(443,self.H-61),(480,self.H-23))
  self.poly(3,(56,54),(444,54),(444,self.H-61),(56,self.H-61))
  self.rect(2,68,62,432,self.H-71)
  self.pavement(43,119,j*10)
  self.sill(18)
  self.oval(1,x+17,80,w*1.35,14)
  kind=[0,1,2,1][j]
  h=[149,131,121,151][j]
  self.vessel(x,y,h,w,kind)
  cuts=[(-110,-44,28,116),(-122,-80,-19,96,127),(-96,6,61),(-132,-67,-17,48,95,126)][j]
  for k,dx in enumerate(cuts):
   self.branch(x,y+h,dx,179+39*sin(j*4+k*2.3)-abs(dx)*.34,3+j%2)
  for s in (-1,1):
   self.leaf(x+101*s,79,49*s,21,10)
   self.oval(5,x+118*s,96,19,19)
   self.oval(7,x+112*s,98,11,15)
 def panel(self):
  j=self.j;h=self.H
  if j<12:
   k=j//3
   if j%3==0:
    self.arch(True)
    if k in (0,3):
     x=128 if not k else 367
     self.vessel(x,88,203,66,1)
     for dx in (-72,21,75):self.branch(x,288,dx,162+dx*.2,4)
    elif k==1:
     self.codex(79,88,184,43,2);self.codex(87,131,171,55,14)
     self.vessel(346,104,144,59,0)
    else:
     self.codex(213,80,150,53,4)
     self.armillary(290,146,71)
   if j%3==1:
    self.arch(False)
    if k==0:
     self.vessel(285,111,252,87,0)
     for v in (-112,-9,63):self.branch(285,361,v,145+v*.3,4)
     self.codex(79,93,122,41,14)
    if k==1:
     self.armillary(233,136,133)
     self.codex(249,86,137,47,10)
    if k==2:
     self.vessel(177,183,286,43,2)
     self.rect(8,165,468,190,574)
     self.leaf(176,573,10,48,7)
     self.score()
    if k==3:
     for p in range(4):
      self.codex(103+13*sin(p*1.63),90+54*p,173+13*cos(p),54,[1,4,14,10][p])
     self.vessel(344,98,153,54,1)
     for i in range(3):self.leaf(344,242,-20+i*43,141+i*20,6,.09)
   if j%3==2:
    # Lower doors are quieter: diagonal marquetry, articulated braid, no emblems.
    for side in (-1,1):
     for i in range(11):
      x=250+side*(i*26)
      u=x+side*26
      self.poly(3+i%2,(x,0),(u,0),(u,h),(x,h))
      self.line(2,2,(x,0),(x,h))
    for m,g in ((1,43),(5,49),(3,57),(7,62)):
     self.line(m,4,(g,g),(500-g,g),(500-g,h-g),(g,h-g),(g,g))
    for s in (-1,1):
     for sign in (-1,1):
      self.leaf(250+181*s,h/2+sign*(h/2-68),-68*s,-30*sign,5)
      self.leaf(250+181*s,h/2+sign*(h/2-68),-29*s,-62*sign,4)
    for t in (0,pi/2):
     a=np.linspace(0,tau,120)
     u=t+pi/4*(k%2)
     r=96+21*(k in (1,2))
     self.line(6,4,*[(250+r*cos(v)*cos(u)-61*sin(v)*sin(u),h*.5+r*cos(v)*sin(u)+61*sin(v)*cos(u)) for v in a])
    for s in (-1,1):self.leaf(250,h*.5,s*57,s*42*(1 if k<2 else -1),6)
  elif j<16:self.floral(j-12)
  else:
   self.arch(False)
   x=232 if j==16 else 259
   self.vessel(x,139,[421,392,485][j-16],96,j-16)
   for i in (-119,0,104):self.branch(x,[560,531,624][j-16],i,209+42*cos(i+j),4)
   if j==17:
    for y in (93,153):self.codex(93,y,147,60,4 if y==93 else 10)
   else:
    for i in range(3):
     xx=104+54*i if j==18 else 274+49*i
     self.oval(3,xx+10,99,43,11)
     self.oval(5,xx,128,31,32);self.oval(7,xx-7,132,18,25)
     self.leaf(xx,155,-14,25,10)
  for g,m,b in [(5,1,14),(13,6,5),(20,1,8),(23,7,3),(28,2,5)]:
   self.line(m,b,(g,g),(500-g,g),(500-g,h-g),(g,h-g),(g,g))
  return np.asarray(self.map)
def veneers():
 rgb=Image.new('RGB',(A,B),(68,49,37)); relief=Image.new('RGB',(A,B),(128,128,128))
 rng=np.random.default_rng(537)
 for j in range(19):
  x,y,w,h=slot(j)
  mask=Cut(j).panel();v=(mask>>4)*np.float32(1.97)
  a,b=np.indices(mask.shape,dtype=np.float32)
  grain=b*np.cos(v)+a*np.sin(v)
  grain+=7*np.sin(grain*.024+j+a*.009)+2*np.sin(.036*a+.019*b)
  fibre=np.sin(grain*.37)+.77*np.cos(grain*.82)+.56*np.sin(grain*.099+v)
  grain=1+fibre*.039+.038*np.sin(.045*grain)+.036*np.cos(v)+.04*rng.standard_normal(a.shape,dtype=np.float32)
  edge=(mask!=np.roll(mask,1,0)) | (mask!=np.roll(mask,1,1))
  tone=TINT[mask%16]*((1-.34*edge)*grain)[:,:,None]
  dy,dx=np.gradient(blur(np.float32(edge)*-1.7+.08*fibre,1.32))
  bump=np.dstack((128-216*dx,128+216*dy,128+21*fibre))
  for atlas,tex in ((rgb,tone),(relief,bump)):
   tile=Image.fromarray(np.uint8(tex.clip(0,255))).resize((w,h),Image.Resampling.LANCZOS)
   atlas.paste(Image.fromarray(np.pad(np.asarray(tile),((8,8),(8,8),(0,0)),mode='edge')),(x-8,y-8))
 rgb.save(out/'ArtWoodInlay.png');relief.save(out/'ArtWoodRelief.png')
 # Quarter-sawn casework. Periodic carrier with shallow nested cathedrals.
 yy,xx=np.indices((1024,1024),dtype=np.float32)*(tau/1024)
 q=yy*19+.9*np.sin(yy*6+2*np.sin(xx))+.8*np.sin(xx*2+yy*3)+.5*np.cos(xx+yy)
 g=1+.064*np.sin(q)+.038*np.sin(q*3)+.03*np.sin(q*7)+.041*np.sin(yy*7+.8*np.sin(xx))+rng.normal(0,.028,q.shape)
 Image.fromarray(np.uint8(g[:,:,None]*np.array([99,75,58]))).save(out/'ArtWoodWalnut.png')

def surround(x,y,z,w,h):
 # Four mitred rails. Dark return, pearwood cockbead and narrow raised lip.
 rows=[]
 for d,f,m in [(0,.002,'umber'),(.002,-.005,'ArtWoodWalnut'),(.006,-.009,'pear'),(.01,-.009,'ArtWoodWalnut'),(.015,-.005,'umber'),(.018,-.003,'umber'),(.019,.001,'umber')]:
  r=w/2-d;t=h/2-d
  row=np.array([(x+s*r,y+k*t,z+f) for s,k in ((-1,-1),(1,-1),(1,1),(-1,1))])
  if rows:
   a=rows[-1]
   for i in range(4):
    j=(i+1)%4
    n=norm(np.cross(row[i]-a[i],a[j]-a[i]))
    quad(m,[a[i],a[j],row[j],row[i]],n)
  rows.append(row)

def handle(x,y,z,r):
 # Teardrop backplate pierced by a little swivelling drop ring, oxidised hinge.
 s=r/.044
 def p(a,b,d):return [x+s*a,y+s*b,z-s*d*.67584]
 for a,b,c,d in [(0,0,.03,.009),(0,.042,.012,.007),(0,-.042,.012,.007)]:
  pin('iron',p(a,b,-.003),p(a,b,d),c*s,18,c*s*.81)
  pin('bronze',p(a,b,d-.002),p(a,b,d+.008),c*s*.73,14,c*s*.43)
 for side in (-1,1):
  pin('iron',p(0,0,.004),p(0,side*.044,.004),.015*s,8,.005*s)
  pin('bronze',p(.013*side,0,.006),p(.013*side,0,.034),.008*s,10,.006*s)
 pin('iron',p(-.023,0,.034),p(.023,0,.034),.007*s,12)
 def pt(a,b):
  u=np.array([sin(a),cos(a),0])
  n=u*cos(b)+np.array([0.,0.,sin(b)])
  c=p(.038*sin(a),.045*(cos(a)-1),.034+.007*(1-cos(a)))
  return c+n*s*(.0054-.0012*cos(a)),n
 for i in range(48):
  for j in range(12):
   v,n=zip(*(pt(tau*a/48,tau*b/12) for a,b in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]))
   quad('bronze',v,n)

def artdoor(code,key,index):
 # Pull the exact local panel plane from its own GLB, including the fan angle.
 def sourceparts(words):
  return list(read(code,lambda a:a[0]==key and (len(a)==1 or a[-1].split('.')[0] in words)))
 m,p,n,u,t=sourceparts({'实木底'})[0]
 triangle=p[t]
 normals=np.cross(triangle[:,1]-triangle[:,0],triangle[:,2]-triangle[:,0])
 normal=norm(normals[np.argmax(np.linalg.norm(normals,axis=1))])
 if normal[2]<0:normal=-normal
 R=Rotation.from_euler('Y',atan2(normal[0],normal[2]))
 orig=sourceparts({'实木底','贴木心','横框','立框','腰枋','门轴'})
 orig=[(m,p,n,u,t) for m,p,n,u,t in orig if m!='pear']
 card=sourceparts({'贴木心'})
 for j,(_,v,*_) in enumerate(card):
  tile=index*3+2-j if code=='F04' else index+(12 if code=='F05' else 16)
  local=R.inv().apply(v);x,y,z=local.min(0);X,Y,Z=local.max(0)
  assert Z-z < .012 and 0 < X-x < .6
  surround((x+X)/2,(y+Y)/2,z,X-x,Y-y)
  l,b,w,h=slot(tile)
  tex=[(l/A,1-(b+h)/B),((l+w)/A,1-(b+h)/B),((l+w)/A,1-b/B),(l/A,1-b/B)]
  a=.016;d=z-.00125
  quad('ArtWoodInlay',[(x+a,y+a,d),(X-a,y+a,d),(X-a,Y-a,d),(x+a,Y-a,d)],(0,0,-1),tex)
 # The handle sits on the free stile, opposite the hinge, at a usable height.
 door=R.inv().apply(p);xl,_,zl=door.min(0);xr,_,_=door.max(0)
 hinge=R.inv().apply(sourceparts({'门轴'})[0][1])[:,0].mean()
 if code=='F07':
  # Seat short pivot hinges entirely on the outside stile.
  from joiner_fix import knuckle
  for _,shaft,*_ in sourceparts({'门轴'}):
   pivot=R.inv().apply(shaft).mean(0)
   knuckle(pivot,1 if hinge<(xl+xr)/2 else -1,zl-.024)
 offset=.047 if code=='F04' else .038
 face_x=xr-offset if hinge<(xl+xr)/2 else xl+offset
 handle(face_x,1.136 if code=='F04' else .711,zl-.0225,.044 if code=='F04' else .034)
 if code=='F04':
  # Fluted stiles below and above the escutcheon.
  for xx in (xl+.028,xr-.028):
   for bot,top in [(.279,1.002),(1.242,2.32)]:
    for dd,m in ((-.012,'umber'),(.012,'umber'),(0,'ArtWoodWalnut')):
     pin(m,(xx+dd,bot,zl-.024),(xx+dd,top,zl-.024),.004,8)
   for high in (.27,1.01,1.235,2.33):
    box('ArtWoodWalnut',xx,high,zl-.026,.047,.016,.009)
    box('pear',xx,high,zl-.03,.043,.003,.002)
  for hh in (.731,1.495,2.344):
   x0=(xl+xr)/2
   for s in (-1,1):
    box('umber',x0,hh+.019*s,zl-.029,.474,.006,.004)
    for j in range(9):
     xx=x0+s*(.012+j*.0245)
     # Grain cut into a branching, low-relief guilloche.
     q=1 if j%2 else -1
     def g(x,y,d):return np.array([xx+s*x,hh+y,zl-.028-d])
     for sign in [-1,1]:
      v=[g(-.012,-.003*q,0),g(.001,.004*q+sign*.006,0),g(.013,.013*q,0),g(.002,.005*q,.005)]
      quad('ArtWoodWalnut' if sign==1 else 'pear',v[1:]+v[:1],(0,0,-1))
 orig.extend((m,R.apply(v),R.apply(n),u,t) for m,v,n,u,t in pieces)
 pieces.clear()
 return orig
def furniture():
 backup=base/'.本地保留'/'R01_木作镶嵌_改前'
 backup.mkdir(parents=True,exist_ok=True)
 for k in ('Cabinet','Leaf0','Leaf1','F05','F07'):
  original=out/(k+'.bytes')
  if not (backup/original.name).exists():shutil.copyfile(original,backup/original.name)
 def emit(k,parts):
  write_mesh(k,[('ArtWoodWalnut' if m=='walnut' else m,v,n,u,f) for m,v,n,u,f in parts])
 for k,count in [('F05',4),('F07',3)]:
  body=list(read(k,lambda path:not path[0].startswith('门扇')))
  for j in range(count):body.extend(artdoor(k,'门扇'+str(j+1),j))
  emit(k,body)
 names=['翼左','中左','中右','翼右']
 g=list(read('F04',lambda path:path[0] not in names))
 rods=[p for m,p,n,u,f in g if np.ptp(p[:,0])>1.31 and p[:,1].min()>2.21 and p[:,1].max()<2.27 and p[:,2].min()>.07 and p[:,2].max()<.13]
 assert len(rods)==1
 rods[0][:,2]+=.29
 for j,name in enumerate(names):
  tmp=artdoor('F04',name,j)
  if j in (1,2):
   pivot=np.array([(-1 if j==1 else 1)*.613,0,-.453])
   emit('Leaf'+str(j-1),[(m,p-pivot,n,u,f) for m,p,n,u,f in tmp])
  else:g.extend(tmp)
 emit('Cabinet',g)
if __name__=='__main__':
 veneers()
 furniture()

