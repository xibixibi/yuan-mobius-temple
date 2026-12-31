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
def votive_grille():
 # A flush pierced-work border to the prayer stone. The bronze trellis
 # follows the lobes of the carved flower, with no lid, hinge or bolt.
 def pt(t,r,h):return np.array([r*sin(t),h,r*cos(t)])
 for r in (.944,1.155):
  cylinder('bronze',r-.014,.029,r-.010,.032)
  cylinder('bronze',r-.010,.032,r+.010,.032)
  cylinder('bronze',r+.010,.032,r+.014,.029)
 for j in range(40):
  for sign in (-1,1):
   for k in range(8):
    def rail(v,dx):
     t=(j+sign*(v-.5))*tau/40
     return pt(t+dx,.954+v*.191,.0308+.00065*sign*sin(v*tau))
    a=k/8;b=(k+1)/8
    for l,r,m in [(-.011,-.007,'umber'),(-.007,.007,'bronze'),(.007,.011,'umber')]:
     quad(m,[rail(a,l),rail(a,r),rail(b,r),rail(b,l)],(0,1,0))
def lamp_foot():
 # Return the front of the lower plinth to the stepped niche. The FBX
 # nosing is at r=6.515, with a 20 mm round-over to its 13.18 m tread.
 # The upper course sits on the tread and clears the riser at r=6.825.
 axis=6.106*sin(radians(112))-2.467*cos(radians(112))
 def nose(r,h,end):
  tail=end-axis
  arc=acos(-tail/r)
  return [np.array([r*sin(a),h,-r*cos(a)]) for a in np.linspace(-arc,arc,65)]
 rows=[nose(.281,0,6.515),nose(.281,.136,6.515),
       nose(.277,.148,6.519),nose(.261,.156,6.535)]
 for row,upper in zip(rows,rows[1:]):
  for j in range(len(row)-1):
   q=[row[j],row[j+1],upper[j+1],upper[j]]
   quad('limestone',q,norm(np.cross(q[3]-q[0],q[1]-q[0])))
 face('limestone',rows[-1],(0,1,0),[(p[0],p[2]) for p in rows[-1]])
 profile=[(.218,.156),(.218,.177),(.197,.194),(.184,.205),(.184,.254),(.199,.268),(.222,.286),(.222,.324),(.212,.335)]
 for j,((r,y),(s,h)) in enumerate(zip(profile,profile[1:])):
  cylinder('cream' if j in (1,5,7) else 'limestone',r,y,s,h,112)
 disc('cream',.212,.335,112)
 write('LampFoot')
def floor():
 from pilework import field_panels,dais
 field_panels(pieces)
 # Inset stone and trim appear only where the original barrier occupied the floor.
 disc('Field',1.225,.029)
 cylinder('amber',1.24,.023,1.225,.029)
 votive_grille()
 write('Apron')
 lamp_foot()
 # Fold the oxblood cloth over both existing concentric risers.
 dais(pieces)
 write('Steps')
def wall():
 from fresco import build
 build()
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
def fire():
 # One camera-facing sheet per volume. Three crossed translucent
 # planes previously exposed a razor-thin edge as the viewer moved.
 v=[(x,y,0.) for x,y in [(-.415,0),(.415,0),(.415,.772),(-.415,.772)]]
 quad('fire',v,(0,0,-1),[(0,0),(1,0),(1,1),(0,1)])
 write('Embers')
 for j in range(12):
  a=j*tau/12;b=(j+1)*tau/12
  def pt(t,h,r):return [sin(t)*r+.004*sin(h*54),h,cos(t)*r]
  for (y,r),(z,s) in zip([(0,.002),(.012,.008),(.022,.007)],[(.012,.008),(.022,.007),(.049,.0006)]):
   quad('flame',[pt(a,y,r),pt(b,y,r),pt(b,z,s),pt(a,z,s)],(sin(a),0,cos(a)))
 write('Wick')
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
 floor();wall();fire();closet()
 write_mesh('Fold',read('F17',lambda path:not path[0].startswith('选配')))
