"""Carved two-plane leaves, bent fillets and inlaid cusps. Dimensions in metres.
Construction follows the fine stem, divided blade, seed and cord vocabulary
of the palace W/M motifs. Each band fits the actual joinery or tilted hood."""
from joinery import *
def cord(mat,points,r,closed=False):
 v=np.array(points)
 if closed:v=np.vstack((v,v[0]))
 d=np.diff(v,axis=0)
 d=norm(d)
 b=norm(np.vstack([d[0],d[:-1]+d[1:],d[-1]]))
 if closed:b[0]=b[-1]=norm(d[-1]+d[0])
 a=norm(np.cross(b,np.array([0.,0.,1.])))
 c=norm(np.cross(a,b))
 angle=np.arange(6)*tau/6
 n=a[:,None,:]*np.cos(angle)[None,:,None]+c[:,None,:]*np.sin(angle)[None,:,None]
 p=(v[:,None,:]+n*r).reshape(-1,3)
 uv=np.array([(i/25,j/6) for i in range(len(v)) for j in range(6)])
 tris=[]
 for i in range(len(v)-1):
  for j in range(6):
   l=i*6+j;q=i*6+(j+1)%6
   tris.extend([[l,q,l+6],[l+6,q,q+6]])
 tris=np.array(tris)
 n=n.reshape(-1,3)
 if np.dot(np.cross(p[1]-p[0],p[6]-p[0]),n[0])<0:tris=tris[:,::-1]
 pieces.append((mat,p,n,uv,tris))
def leaf(fn,x,y,dx,dy,width,mat,vein,bow=0,lobes=3):
 # A bent keel and scalloped outer contours meet at a raised midrib.
 span=hypot(dx,dy)
 u,v=-dy/span,dx/span
 rows=[]
 for j in range(13):
  t=j/12
  m=sin(t*pi)
  w=width*(.012+m**.77*(.88-.15*cos(t*tau*lobes)))
  cx=x+t*dx+u*bow*m;cy=y+t*dy+v*bow*m
  rows.append([np.array(fn(cx+u*w*l,cy+v*w*l,width*(.025+m*h))) for l,h in [(-1,-.03),(-.61,.24),(0,.57),(.61,.26),(1,-.03)]])
 for a,b in zip(rows,rows[1:]):
  for j in range(4):
   pts=[a[j],a[j+1],b[j+1],b[j]]
   n=norm(np.cross(pts[1]-pts[0],pts[3]-pts[0]))
   if n[2]>0:n=-n
   quad(vein if j==1 else mat,pts,n)
def tile(x,y,z,r,wood,shadow,aspect=1.,count=4):
 # One cut surface, including the ground between the lobes. All dimensions
 # below scale with the roundel, including the depth of the hand-cut lines.
 n=math.lcm(count*8,8)*max(1,144//math.lcm(count*8,8))
 a=tau*np.arange(n)/n
 u,v=np.cos(a),np.sin(a)
 t=(a-pi/2)*count
 lobes=(1+np.cos(t))*.5
 petal=(1+np.cos(2*t))*.5
 tip=np.power(petal,1.6)*(.51+.49*lobes)
 flower=.188+.38*tip
 cusp=.565+.22*np.sqrt(.025+.975*lobes)
 rows=[]
 def cut(radius,depth,mat):
  rows.append((np.column_stack([x+r*radius*u,y+r*aspect*radius*v,z-r*(depth+0*a)]),mat))
 cut(.032,.047,wood)
 cut(.052,.038,wood)
 cut(.065,.021,shadow)
 cut(.076,.015,'umber')
 cut(.092,.018,'maple')
 cut(.100,.020,'umber')
 # Six split petals. Maple on the ridge, pear and amber on its two banks.
 for d,h,mat in [(.24,.026,wood),(.61,.024,wood),(.92,.014,wood),(1,.004,shadow)]:
  cut(.1+d*(flower-.1),h+.016*tip*(1-d),mat)
 cut(flower+.011,.002,'umber')
 cut(flower+.024,.007,wood)
 cut(flower+.031,.006,'umber')
 cut(cusp-.078,.005,'walnut')
 cut(cusp-.063,.002,'umber')
 cut(cusp-.054,.004,wood)
 cut(cusp-.040,.004,'maple')
 cut(cusp-.031,.002,wood)
 cut(cusp-.024,.001,'umber')
 cut(cusp-.012,.008,'walnut')
 cut(cusp+.001,.013,shadow)
 cut(cusp+.014,.012,shadow)
 cut(cusp+.026,.006,'walnut')
 cut(cusp+.033,0,'umber')
 cut(.859,0,'walnut')
 cut(.872,0,'umber')
 cut(.882,0,'maple')
 cut(.892,0,'umber')
 cut(.914,.008,shadow)
 cut(.934,.011,wood)
 cut(.953,.008,wood)
 cut(.980,0,'walnut')
 cut(1.,0,'umber')
 # Split normal at the lip of each sharp cut, smooth along the perimeter.
 V=np.array([q for q,m in rows])
 radii=np.diff(V,axis=0)
 tangent=np.roll(V,-1,axis=1)-np.roll(V,1,axis=1)
 assert np.all((radii[:,:,0]*u+radii[:,:,1]*v)>0)
 near,far=norm(np.cross(tangent[:-1],radii)),norm(np.cross(tangent[1:],radii))
 smooth=norm(near[1:]+far[:-1])
 for i in (0,1,2,6,7,8,19,20,21,27,28,29):
  near[i+1]=far[i]=smooth[i]
 def emit(mat,p,nn,indices):
  pieces.append((mat,p,nn,np.column_stack([16+.65*p[:,1],1.17*p[:,0]+.35]),indices))
 k=np.arange(n);j=(k+1)%n
 emit(wood,np.vstack([V[0],[x,y,z-.049*r]]),np.vstack([near[0],[0,0,-1]]),np.column_stack([j,k,k*0+n]))
 for i in range(1,len(rows)):
  p=np.vstack([V[i-1],V[i]])
  nn=np.vstack([near[i-1],far[i-1]])
  tri=np.stack([np.column_stack([k,j,k+n]),np.column_stack([k+n,j,j+n])],axis=1)
  if i in (6,7,8):
   left=np.sin(2*t+tau*count/n)>0
   for mat,mask in ((wood,left),(shadow,~left)):
    emit(mat,p,nn,tri[mask].reshape(-1,3))
  else:emit(rows[i][1],p,nn,tri.reshape(-1,3))
def relief():
 # Inclined surface of L12. Thin paired mouldings end below the top cornice.
 def hood(x,y,h):return [x,y,-.139+(y-2.304)*.329/2.196-h]
 for s in [-1,1]:
  for gap,r,mat in [(.086,.016,'stone'),(.141,.006,'limestone')]:
   cord(mat,[hood(s*(1.137-.407*(y-2.304)/2.196-gap),y,.001) for y in [2.321,4.491]],r)
  # Two laurel branches grow out of the same socket, leaving the white flame in reserve.
  def loc(x,y,h):return hood(x*s,y,h)
  def branch(t):return (.045+.514*sin(t*1.94),2.498+.88*t-.12*sin(t*3.14))
  cord('stone',[loc(*branch(t),.004) for t in np.linspace(0,1,40)],.014)
  for j in range(9):
   t=.06+j*.103
   x,y=branch(t)
   a,b=branch(t+.009);q=atan2(b-y,a-x)
   for side in (-1,1):
    if side==1 and j in (2,3):continue
    l=(.139+.038*sin(j))* (1 if side<0 else .88)
    angle=q+side*(.62+.09*sin(j))
    leaf(loc,x,y,l*cos(angle),l*sin(angle),.033,'stone','limestone',.018*side)
  leaf(loc,*branch(.978),-.072,.143,.037,'stone','limestone',-.014)
 # Voussoirs and a shallow lamb's tongue, sectioned at the same pitch as the pilaster caps.
 for j in range(27):
  x=(j-13)*.087
  box('limestone',x,2.126,-.206,.046,.065,.016)
  box('stone',x,2.15,-.214,.052,.018,.011)
 for j in range(17):
  x=(j-8)*.089
  box('stone',x,4.669,.085,.053,.062,.038)
 write('BayCarving')
def cushion():
 # The matching smaller pair uses a cut damask face, leaving the figural tapestry on the centre pillow.
 b=list(read('D08'))
 m,v,n,uv,t=b[0]
 b[0]=('T01',v,n,uv*[.993,.908]+[.004,.05],t)
 write_mesh('Cushion',b)
if __name__=='__main__':
 relief()
 cushion()
