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
 def pt(x1,y1,h):return [x+r*x1,y+r*aspect*y1,z-r*h]
 # Cusped perimeter with a narrower inner inlaid fillet and peened studs.
 for m,R,w in [(shadow,.875,.038),(wood,.806,.017)]:
  curve=[]
  for t in np.arange(96)*tau/96:
   q=R*(1+.119*cos(t*count))
   curve.append(pt(q*cos(t),q*sin(t),.009))
  cord(m,curve,w,True)
 for j in range(count):
  a=j*tau/count+pi*.5
  def f(u,v,h):return pt(u*cos(a)-v*sin(a),v*cos(a)+u*sin(a),h)
  leaf(f,.093,0,.638,.03,.147,wood,shadow,.04)
  for sign in (-1,1):
   leaf(f,.092,.019*sign,.271,.292*sign,.069,shadow,wood,-sign*.046,2)
  pin(wood,f(.845,0,-.006),f(.845,0,.059),r*.039,8,r*.019)
 pin(shadow,pt(0,0,-.02),pt(0,0,.058),r*.162,18,r*.123)
 pin(wood,pt(0,0,.056),pt(0,0,.105),r*.089,12,r*.045)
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
