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
  return [np.array([r*sin(a),h,-r*cos(a)]) for a in np.linspace(-arc,arc,21)]
 rows=[nose(.281,0,6.515),nose(.281,.136,6.515),
       nose(.277,.148,6.519),nose(.261,.156,6.535)]
 for row,upper in zip(rows,rows[1:]):
  for j in range(len(row)-1):
   q=[row[j],row[j+1],upper[j+1],upper[j]]
   quad('limestone',q,norm(np.cross(q[3]-q[0],q[1]-q[0])))
 face('limestone',rows[-1],(0,1,0),[(p[0],p[2]) for p in rows[-1]])
 profile=[(.218,.156),(.218,.177),(.197,.194),(.184,.205),(.184,.254),(.199,.268),(.222,.286),(.222,.324),(.212,.335)]
 for j,((r,y),(s,h)) in enumerate(zip(profile,profile[1:])):
  cylinder('cream' if j in (1,5,7) else 'limestone',r,y,s,h,32)
 disc('cream',.212,.335,32)
 cylinder('bronze',.193,.335,.189,.336,64)
 disc('bronze',.189,.336,64)
 write('LampFoot')
def floor():
 disc('Field',7.515,.024,384)
 # Inset stone and trim appear only where the original barrier occupied the floor.
 disc('Field',1.225,.029)
 cylinder('amber',1.24,.023,1.225,.029)
 quad('Field',[(-1.09,.024,-7.41),(1.09,.024,-7.41),(1.09,.024,-8.04),(-1.09,.024,-8.04)],(0,1,0),[(.432,.037),(.568,.037),(.568,.0),(.432,0.)])
 votive_grille()
 write('Apron')
 lamp_foot()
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
  # Reserve the entire chimney bay. The arched reveal continues above the flue.
  if k==2:bottom=17.09
  # Lift the sill in a shallow arch above the portal. Maintain a visible
  # reveal even for the oblique view from immediately beneath the arch.
  if k==4:bottom=17.088
  def sill(u):
   return bottom+(.79*(1-u*u)**2 if k==4 else 0.)
  def strip(m,v0,v1,r1,r2,curved):
   for j in range(88):
    u,w=-1+j/44,-1+(j+1)/44
    h=top(u) if curved else sill(u)
    l=top(w) if curved else sill(w)
    # Above the entrance a flat, deep underside coincides with the
    # arch tip in perspective. Splay the return up into the wall instead.
    def relief(x):
     return .98*max(0,1-(x/.68)**2)**2 if k==4 and not curved and v0==v1 else 0.
    fv=[pos(u,h+v0,r1),pos(w,l+v0,r1),pos(w,l+v1+relief(w),r2),pos(u,h+v1+relief(u),r2)]
    # A horizontal return faces down at the sill and up on the crown.
    # A radial normal here inverted the shading at the centre of the arch.
    if v0==v1:
     normal=norm(np.cross(fv[1]-fv[0],fv[3]-fv[0]))
     if (normal[1]>0)!=curved:normal=-normal
    else:normal=inward((u+w)*.5)
    quad(m,fv,normal)
  for j in range(0 if k==2 else 112):
   u,w=-1+j/56,-1+(j+1)/56
   def uv(x,h):return (.5+x*.492,1-.25*(order%4+1)+.003+.244*(h-bottom)/(18.706-bottom))
   quad('Paint'+str(order//4),[pos(u,sill(u)),pos(w,sill(w)),pos(w,top(w)),pos(u,top(u))],inward(u),
     [uv(u,sill(u)),uv(w,sill(w)),uv(w,top(w)),uv(u,top(u))])
  for lo,hi,m,r0,r1 in [(0,.02,'amber',R,R-.032),(.02,.052,'plaster',R-.032,R-.081),(.052,.112,'cream',R-.081,R-.081),(.112,.135,'amber',R-.081,R-.063),(.135,.187,'plaster',R-.063,R)]:
   strip(m,lo,hi,r0,r1,True)
  # Turn the outer arch back into the stone instead of leaving a thin picture card.
  strip('limestone',.187,.187,R,7.57,True)
  if k==2:continue
  strip('plaster',-.183,.002,R-.019,R-.019,False)
  strip('amber',-.043,-.02,R-.025,R-.023,False)
  strip('sage',-.135,-.051,R-.023,R-.024,False)
  strip('limestone',-.174,-.135,R-.096,R-.034,False)
  strip('limestone',-.205,-.174,R-.024,R-.096,False)
  strip('limestone',-.205,-.205,R-.024,7.57,False)
  for side in [-1,1]:
   u=side*.999
   nn=[side*cos(a+u*half),0,-side*sin(a+u*half)]
   quad('limestone',[pos(u,bottom-.205,R-.024),pos(u,bottom-.205,7.57),pos(u,top(1)+.187,7.57),pos(u,top(1)+.187,R)],nn)
  # A rhythmic cornice of divided lozenges in alternating warm and cool pigments.
  for i in range(54):
   u=-1+(i+.5)/27;h=sill(u)-.092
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
 from carving import tile,pieces as carving_parts
 def fit(*args):
  tile(*args)
  if pieces is not carving_parts:
   pieces.extend(carving_parts);carving_parts.clear()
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
 # A solid door case returns all the way to the cylindrical wall.
 for x in [-.686,.686]:
  box('limestone',x,1.02,.246,.118,2.04,.553)
 for j in range(36):
  a=pi*j/36;b=pi*(j+1)/36
  def rim(t,z):return [.72*cos(t),2.056+.72*sin(t),z]
  quad('limestone',[rim(a,0),rim(b,0),rim(b,.536),rim(a,.536)],(cos(a),sin(a),0))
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
   fit(x,h+.312,-.115,.112,'pear','amber',1.67,4)
 fit(0,2.263,-.062,.184,'pear','walnut',1,6)
 bezel(0,2.263,-.075,.202,.015,'pear')
 for j in range(9):
  t=(j+.5)*pi/9
  x=.46*cos(t);y=2.07+.46*sin(t)
  bezel(x,y,-.064,.055,.009,'amber')
  rosette(x,y,-.065,.042,'pear')
 for s in [-1,1]:
  for h in (.211,1.981,2.11):box('limestone',s*.702,h,-.131,.226,.033,.267)
 # The straps sit on the two rails and the pull on the right stile. Their rear
 # surfaces are let into the timber. All dimensions are local metres, -Z out.
 from joinery import pin
 def rod(*args):
  pin(*args)
  if pieces is not carving_parts:
   pieces.extend(carving_parts);carving_parts.clear()
 def forged(profile,centre,vertical=False):
  # Variable-width iron with a drawn edge and slightly raised central ridge.
  def point(u,v,d):return np.array((centre+v,u,d) if vertical else (u,centre+v,d))
  def section(u,w):
   return [point(u,f*w,z) for f,z in [(-1,-.111),(-1,-.125),(-.78,-.129),(0,-.132),(.78,-.129),(1,-.125),(1,-.111)]]
  rows=[section(*k) for k in profile]
  for a,b in zip(rows,rows[1:]):
   for j in range(-1,6):
    verts=[a[j],a[j+1],b[j+1],b[j]]
    n=norm(np.cross(verts[1]-verts[0],verts[3]-verts[0]))
    if vertical:n=-n
    quad('iron',verts,n)
  for row,s in ((rows[0],-1),(rows[-1],1)):
   face('iron',row,(0,s,0) if vertical else (s,0,0),[(v[int(vertical)],v[2]) for v in row])
 def stud(x,y,r):
  rod('iron',(x,y,-.125),(x,y,-.135),r*1.34,10,r)
  rod('bronze',(x,y,-.134),(x,y,-.14),r,10,r*.62)
 # Paired jamb pintles. The stationary collars flank the moving knuckle.
 for h in (.222,1.91):
  forged([(-.576,.038),(-.517,.038),(-.48,.027),(-.335,.018),(-.298,.024),(-.261,.017),(-.18,.013),(-.151,.022),(-.121,.039),(-.106,.038),(-.091,.018),(-.058,.004)],h)
  for x,r in [(-.526,.009),(-.43,.007),(-.298,.008),(-.215,.006),(-.119,.009)]:stud(x,h,r)
  rod('iron',(-.575,h-.073,-.157),(-.575,h+.073,-.157),.011,12)
  rod('iron',(-.575,h-.037,-.157),(-.575,h+.037,-.157),.023,14)
  box('iron',-.559,h,-.142,.04,.071,.038)
  for s in (-1,1):
   y=h+s*.052
   rod('iron',(-.619,y,-.168),(-.575,y,-.157),.017,10,.013)
   rod('bronze',(-.575,y-.012,-.157),(-.575,y+.012,-.157),.019,14)
   rod('iron',(-.575,h+s*.067,-.157),(-.575,h+s*.081,-.157),.016,12,.006)
 # Trefoil-ended backplate and a small shield over the keyway.
 x=.51
 forged([(.871,.003),(.894,.017),(.915,.035),(.939,.035),(.96,.023),(.984,.04),(1.012,.027),(1.065,.025),(1.09,.042),(1.129,.045),(1.155,.031),(1.177,.016),(1.19,.024),(1.217,.003)],x,True)
 for y in (.897,1.025,1.154,1.189):stud(x,y,.006)
 rod('bronze',(x,.93,-.128),(x,.93,-.135),.019,16,.017)
 rod('ebony',(x,.933,-.132),(x,.933,-.136),.006,12)
 box('ebony',x,.922,-.135,.006,.014,.002)
 # A pair of iron ears carry the pull on a horizontal axle. The lower
 # bow comes forward, leaving a real finger gap behind the tapered grip.
 yp=1.111;zp=-.173
 for s in (-1,1):
  a=x+s*.024
  rod('iron',(a,yp,-.125),(a,yp,zp),.014,12,.009)
  rod('bronze',(a-.007,yp,zp),(a+.007,yp,zp),.015,14)
 rod('iron',(x-.037,yp,zp),(x+.037,yp,zp),.009,14)
 tilt=.256
 def ring(t,w):
  radial=np.array([sin(t),cos(t)*cos(tilt),cos(t)*sin(tilt)])
  normal=cos(w)*radial+sin(w)*np.array([0,sin(tilt),-cos(tilt)])
  axis=[x,yp-.064*cos(tilt),zp-.064*sin(tilt)]
  return axis+.064*radial+(.009-.002*cos(t))*normal,normal
 for j in range(40):
  for k in range(10):
   v,n=zip(*(ring(tau*u/40,tau*w/10) for u,w in ((j,k),(j+1,k),(j+1,k+1),(j,k+1))))
   quad('bronze',v,n)
 # The raised strike pad sits just behind the bottom of the pull.
 rod('iron',(x,.987,-.127),(x,.987,-.142),.02,16,.014)
 rod('bronze',(x,.987,-.141),(x,.987,-.149),.014,16,.016)
 write('Service')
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
def banner():
 for s in [-1,1]:
  box('walnut',s*.834,-.089,.014,.035,1.342,.04)
  box('bronze',s*.834,.55,.005,.045,.042,.052)
  box('bronze',s*.834,.047,.005,.045,.043,.052)
  box('bronze',s*.834,-.445,-.013,.054,.165,.068)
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
