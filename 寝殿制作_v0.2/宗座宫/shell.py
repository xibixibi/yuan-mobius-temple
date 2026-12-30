"""Supplementary chamber architecture, in the original 15 m circular shell."""
from models import *
from math import *
pieces=[]
def face(m,v,n,uv,tri=None):
 v=np.array(v,float);n=np.array(n,float)
 if len(n.shape)==1:n=np.tile(n,(len(v),1))
 if tri is None:tri=np.array([[0,j,j+1] for j in range(1,len(v)-1)])
 tri=np.asarray(tri)
 if np.dot(np.cross(v[1]-v[0],v[2]-v[0]),n[0])<0:tri=tri[:,::-1]
 pieces.append((m,v,n,uv,tri))
def quad(m,v,n,uv=None):
 if uv is None:
  w=np.linalg.norm(np.subtract(v[0],v[1]));h=np.linalg.norm(np.subtract(v[1],v[2]))
  uv=[(0,0),(w,0),(w,h),(0,h)]
 face(m,v,n,uv)
def box(m,x,y,z,w,h,d):
 p=np.asarray([x,y,z]);dim=np.asarray([w,h,d])*.5
 for i in range(3):
  a,b=np.eye(3)[(i+1)%3]*dim,np.eye(3)[(i+2)%3]*dim
  for sign in (-1,1):
   n=np.eye(3)[i]*sign;c=p+n*dim
   quad(m,[c-a-b,c+a-b,c+a+b,c-a+b],n)
def write(k):
 write_mesh(k,pieces);pieces.clear()
def cylinder(m,r,y,r1,y1,N=192):
 for j in range(N):
  a=tau*j/N;b=tau*(j+1)/N
  def p(t,h,r):return (sin(t)*r,h,cos(t)*r)
  def n(t):return norm(np.array([sin(t)*(y1-y),r-r1,cos(t)*(y1-y)]))
  start=j*tau*r/N;end=(j+1)*tau*r/N
  quad(m,[p(a,y,r),p(b,y,r),p(b,y1,r1),p(a,y1,r1)],[n(a),n(b),n(b),n(a)],[(start,0),(end,0),(end,hypot(r-r1,y-y1)),(start,hypot(r-r1,y-y1))])
def disc(m,r,y,n=192):
 v=[(sin(tau*i/n)*r,y,cos(tau*i/n)*r) for i in range(n)]
 face(m,v,(0,1,0),[(.5+x/16,.5+z/16) for x,_,z in v])
def floor():
 disc('Field',7.515,.024,384)
 # Inset stone and trim appear only where the original barrier occupied the floor.
 disc('Field',1.225,.029)
 cylinder('amber',1.24,.023,1.225,.029)
 quad('Field',[(-1.09,.024,-7.41),(1.09,.024,-7.41),(1.09,.024,-8.04),(-1.09,.024,-8.04)],(0,1,0),[(.432,.037),(.568,.037),(.568,.0),(.432,0.)])
 write('Apron')
 # Fold the oxblood cloth over both existing concentric risers.
 for a,b,y,z,m in [(2.856,2.852,.02,.139,'wine'),(2.852,2.835,.139,.17,'velvet'),(2.835,2.81,.17,.175,'piping'),(2.81,2.59,.175,.175,'wine'),(2.59,2.574,.175,.175,'piping'),(2.574,2.509,.175,.175,'wine'),(2.509,2.509,.17,.31,'velvet'),(2.509,2.49,.31,.335,'wine'),(2.49,2.47,.335,.337,'piping'),(2.47,2.446,.337,.338,'wine'),(2.446,2.429,.338,.338,'piping')]:
  cylinder(m,a,y,b,z)
 disc('bedrug',2.431,.338)
 write('Steps')
def wall():
 for k in range(8):
  # Paint the true arc length. Stop before the engaged marble piers.
  a=radians(k*45);half=.356;R=7.238
  order=[6,7,3,0,1,2,5,4][k]
  def pos(u,h,r=R):
   t=a+u*half
   return np.array([r*sin(t),h,r*cos(t)])
  def inward(u):return (-sin(a+u*half),0,-cos(a+u*half))
  def top(u):return 17.271+1.435*sqrt(max(0,1-u*u))
  bottom=16.88
  if k==2:bottom=17.32
  if k==4:bottom=17.0
  def strip(m,v0,v1,r1,r2,curved):
   for j in range(88):
    u,w=-1+j/44,-1+(j+1)/44
    h=top(u) if curved else bottom
    l=top(w) if curved else bottom
    quad(m,[pos(u,h+v0,r1),pos(w,l+v0,r1),pos(w,l+v1,r2),pos(u,h+v1,r2)],inward(u))
  for j in range(112):
   u,w=-1+j/56,-1+(j+1)/56
   def uv(x,h):return (.5+x*.492,1-.25*(order%4+1)+.003+.244*(h-bottom)/(18.706-bottom))
   quad('Paint'+str(order//4),[pos(u,bottom),pos(w,bottom),pos(w,top(w)),pos(u,top(u))],inward(u),
     [uv(u,bottom),uv(w,bottom),uv(w,top(w)),uv(u,top(u))])
  for lo,hi,m,r0,r1 in [(0,.02,'amber',R,R-.032),(.02,.052,'plaster',R-.032,R-.081),(.052,.112,'cream',R-.081,R-.081),(.112,.135,'amber',R-.081,R-.063),(.135,.187,'plaster',R-.063,R)]:
   strip(m,lo,hi,r0,r1,True)
  strip('plaster',-.183,.002,R-.019,R-.019,False)
  strip('amber',-.043,-.02,R-.025,R-.023,False)
  strip('sage',-.135,-.051,R-.023,R-.024,False)
  strip('limestone',-.174,-.135,R-.096,R-.034,False)
  strip('limestone',-.205,-.174,R-.024,R-.096,False)
  # A rhythmic cornice of divided lozenges in alternating warm and cool pigments.
  for i in range(54):
   u=-1+(i+.5)/27;h=bottom-.092
   quad('ochre' if i%2 else 'cream',[pos(u-.014,h,R-.029),pos(u,h+.033,R-.029),pos(u+.014,h,R-.029),pos(u,h-.033,R-.029)],inward(u))
  for x in [-1,1]:
   u=x*.999;v=x*1.017
   quad('amber',[pos(u,bottom),pos(v,bottom),pos(v,top(1)),pos(u,top(1))],inward(u))
 write('Stories')
def rosette(x,y,z,r,m='pear'):
 for k in range(8):
  a=k*tau/8
  def pt(l,b,f):return [x+l*cos(a)-b*sin(a),y+l*sin(a)+b*cos(a),z+f]
  for s in (-1,1):
   quad(m if s<0 else 'amber',[pt(0,0,0),pt(.48*r,s*.188*r,-.002),pt(r,0,0),pt(.46*r,0,-.01)],(0,0,-1))
def bezel(x,y,z,r,b,m='bronze',s=1):
 for i in range(36):
  a=i*tau/36;t=(i+1)*tau/36
  def p(j,r,d):return [x+r*cos(j),y+r*sin(j)*s,z+d]
  for f,g,h,k in [(r-b,r-.38*b,0,-.006),(r-.38*b,r,-.006,0)]:
   quad(m,[p(a,f,h),p(t,f,h),p(t,g,k),p(a,g,k)],(0,0,-1))
def door():
 # Blind service doors. No wall or navmesh cut.
 z=-.035
 for i in range(13):
  x=(i-6)*.093
  h=2.06+sqrt(.628**2-x*x)
  box('walnut',x,.5*h,z,.093,h,.055)
 for sign in [-1,1]:
  for radius,width,a,b,m in [(.623,.042,-.12,.16,'umber'),(.678,.086,-.079,.214,'limestone'),(.742,.031,-.15,.155,'cream'),(.776,.046,-.106,.188,'limestone')]:
   box(m,sign*radius,1.028,a,width,2.06,b)
   for j in range(18):
    t0=(j+.003)*pi/36;t1=(j+.997)*pi/36
    def p(t,r,d):return np.array([sign*r*cos(t),2.056+r*sin(t),d+a])
    l=radius-width/2;r=radius+width/2
    quad(m,[p(t0,l,-b/2),p(t1,l,-b/2),p(t1,r,-b/2),p(t0,r,-b/2)],(0,0,-1))
    for R in (l,r):
     quad(m,[p(t0,R,-b/2),p(t1,R,-b/2),p(t1,R,b/2),p(t0,R,b/2)],np.array([sign*cos(t0),sin(t0),0])*(-1 if R==l else 1))
  box('plaster',sign*.696,.115,-.119,.197,.23,.27)
  box('cream',sign*.696,2.04,-.121,.212,.092,.244)
 for h in (.22,.97,1.16,1.91):box('umber',0,h,-.082,1.19,.115,.061)
 for x in (-.51,0,.51):box('umber',x,1.061,-.083,.119,1.865,.065)
 for h in [.25,1.183]:
  for sign in [-1,1]:
   x=.255*sign
   box('pear',x,h+.312,-.086,.393,.597,.025)
   box('walnut',x,h+.312,-.103,.355,.558,.024)
   for l,w,d,k in [(0,.021,-.123,'umber'),(.029,.006,-.122,'pear'),(.044,.009,-.124,'umber')]:
    for s in [-1,1]:
     box(k,x+s*(.176-l),h+.312,d,w,.554-2*l,.016)
     box(k,x,h+.312+s*(.277-l),d,.352-2*l,w,.016)
   bezel(x,h+.312,-.12,.121,.012,'pear',1.7)
   rosette(x,h+.312,-.126,.107)
 rosette(0,2.263,-.071,.183)
 bezel(0,2.263,-.075,.202,.015,'pear')
 for j in range(9):
  t=(j+.5)*pi/9
  rosette(.46*cos(t),2.07+.46*sin(t),-.069,.061,'amber')
 for s in [-1,1]:
  for h in (.211,1.981,2.11):box('limestone',s*.702,h,-.131,.226,.033,.267)
 for h in [.28,1.85]:box('iron',-.354,h,-.129,.51,.053,.016)
 box('iron',.44,1.057,-.141,.107,.228,.022)
 for j in range(24):
  a=j*tau/24;b=(j+1)*tau/24
  f=lambda t,r:(.44+r*cos(t),1.052+r*sin(t),-.166)
  quad('bronze',[f(a,.044),f(a,.063),f(b,.063),f(b,.044)],(0,0,-1))
 write('Service')
def fire():
 for i in range(3):
  a=pi*i/3
  v=[(x*cos(a),y,x*sin(a)) for x,y in [(-.415,0),(.415,0),(.415,.772),(-.415,.772)]]
  quad('fire',v,(sin(a),0,-cos(a)),[(0,0),(1,0),(1,1),(0,1)])
 write('Embers')
 for j in range(12):
  a=j*tau/12;b=(j+1)*tau/12
  def pt(t,h,r):return [sin(t)*r+.004*sin(h*54),h,cos(t)*r]
  for (y,r),(z,s) in zip([(0,.002),(.012,.008),(.022,.007)],[(.012,.008),(.022,.007),(.049,.0006)]):
   quad('flame',[pt(a,y,r),pt(b,y,r),pt(b,z,s),pt(a,z,s)],(sin(a),0,cos(a)))
 write('Wick')
def banner():
 for s in [-1,1]:
  box('walnut',s*.834,-.089,.014,.035,1.342,.04)
  box('bronze',s*.834,.55,.005,.045,.042,.052)
  box('bronze',s*.834,.047,.005,.045,.043,.052)
 write('BannerRod')
def inlay(j,door):
 # Recess the lattice behind a fillet of pearwood and cut maple corners.
 angle=Rotation.from_euler('Y',(j-1.5)*6.06,degrees=True)
 v=angle.inv().apply(np.vstack([p for m,p,n,u,f in door if m=='maple']))
 x=(np.min(v[:,0])+np.max(v[:,0]))*.5
 z=np.min(v[:,2])-.003
 for i,(h,b) in enumerate([(.469,.212),(1.115,.334),(1.911,.372)]):
  for side in (-1,1):
   for gap,t,mat in [(.001,.008,'pear'),(.017,.009,'amber')]:
    box(mat,x+side*(.233-gap),h,z,t,2*b-2*gap,.007)
    box(mat,x,h+side*(b-gap),z,.466-2*gap,t,.007)
   for d in (-1,1):rosette(x+side*.188,h+d*(b-.05),z-.002,.037)
  if i and (j+i)%2==0:
   for k in range(-2,3):
    for l in range(-1,2):
     if (k+l)%2==0:rosette(x+l*.125,h+k*.177,z-.003,.029,'pear')
 for s in [-1,1]:
  for h in [.731,1.495,2.344]:
   for col in range(4):rosette(x+s*(.031+col*.054),h,z+.004,.019,'amber')
 outparts=[(m,angle.apply(p),angle.apply(n),u,f) for m,p,n,u,f in pieces]
 pieces.clear()
 return outparts
def closet():
 # Retain the door pivots from the GLB, separated for the existing walk-in hiding place.
 g=list(read('F04',lambda path:path[0] not in ['中左','中右']))
 # The central rod sits on the back row of pegs so a crouched observer clears the robe.
 rods=[p for m,p,n,u,f in g if np.ptp(p[:,0])>1.31 and p[:,1].min()>2.21 and p[:,1].max()<2.27 and p[:,2].min()>.07 and p[:,2].max()<.13]
 assert len(rods)==1
 rods[0][:,2]+=.29
 for i,name in [(0,'翼左'),(3,'翼右')]:
  g.extend(inlay(i,read('F04',lambda path:path[0]==name)))
 write_mesh('Cabinet',g)
 for j,name in enumerate(['中左','中右']):
  hinge=np.array([(-1 if j==0 else 1)*.613,0,-.453])
  door=list(read('F04',lambda path:path[0]==name))
  side=[(m,p-hinge,n,u,f) for m,p,n,u,f in door+inlay(j+1,door)]
  write_mesh('Leaf'+str(j),side)
if __name__=='__main__':
 floor();wall();door();fire();banner();closet()
 write_mesh('Fold',read('F17',lambda path:not path[0].startswith('选配')))
