"""R01 reference geometry in millimetres. Front -Y. z-up. No Blender dependency."""
import numpy as np
from math import *
catalog={}
def item(code,name,cat,look,tech):
 global obj
 assert code not in catalog
 obj=dict(code=code,name=name,category=cat,look=look,tech=tech,parts=[])
 catalog[code]=obj
def part(name,offset,mat):
 global group
 group=dict(name=name,offset=offset,mat=mat,pieces=[])
 obj["parts"].append(group)
def rotmat(rot):
 x,y,z=np.radians(rot)
 sx,sy,sz=sin(x),sin(y),sin(z);cx,cy,cz=cos(x),cos(y),cos(z)
 return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],[sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])
def mesh(pts,faces,mat=None):
 pts=np.asarray(pts,dtype=float)
 tris=[(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)]
 group["pieces"].append((pts,np.asarray(tris,dtype=np.int32),mat or group['mat']))
def _local(p,f,c,rot,mat):
 mesh(np.asarray(p)@rotmat(rot).T+c,f,mat)
def box(center,size,mat=None,bevel=0,rot=(0,0,0)):
 half=np.array(size,dtype=float)*.5
 b=min(bevel,min(half)*.89)
 V=[];F=[]
 for axis in range(3):
  i=(axis+1)%3;j=(axis+2)%3
  for sign in (-1,1):
   poly=[]
   for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:
    a=half-b;a[axis]=half[axis]*sign;a[i]*=u;a[j]*=v
    poly.append(len(V));V.append(a)
   F.append(poly[::sign])
 if b>0:
  def vert(k,x):
   return k*8+int(x[k]>0)*4+[(-1,-1),(1,-1),(1,1),(-1,1)].index((x[(k+1)%3],x[(k+2)%3]))
  from itertools import product
  for t in product((-1,1),repeat=3):
   F.append([vert(j,t) for j in range(3)])
   for k in range(3):
    if t[k]<0:continue
    u=list(t);u[k]=-1
    j=(k+1)%3;i=(k+2)%3
    F.append([vert(j,t),vert(i,t),vert(i,u),vert(j,u)])
 _local(V,F,center,rot,mat)
def _grid(rows,n):
 return [(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(rows-1) for i in range(n)]
def lathe(center,profile,mat=None,rot=(0,0,0),n=36):
 q=list(profile)
 V=[(r*cos(t*tau/n),r*sin(t*tau/n),z) for r,z in q for t in range(n)]
 _local(V,_grid(len(q),n),center,rot,mat)
def cyl(center,r,h,mat=None,rot=(0,0,0),n=32):
 lathe(center,[(0,-h/2),(r,-h/2),(r,h/2),(0,h/2)],mat,rot,n)
def ell(center,radii,mat=None,rot=(0,0,0),n=20):
 a,b,c=radii;M=max(6,n//2)
 V=[(a*cos(t*tau/n)*sin(i*pi/M),b*sin(t*tau/n)*sin(i*pi/M),c*cos(i*pi/M)) for i in range(M+1) for t in range(n)]
 _local(V,_grid(M+1,n),center,rot,mat)
def _unit(v):return v/max(1e-10,np.linalg.norm(v))
def tube(points,r,mat=None,n=10):
 P=np.asarray(points,dtype=float)
 if len(P)<2:return
 loop=np.linalg.norm(P[0]-P[-1])<1e-6 and len(P)>3
 V=[];U=None
 for i,o in enumerate(P):
  a=P[max(0,i-1)];b=P[min(len(P)-1,i+1)]
  if loop and i in [0,len(P)-1]:a,b=P[-2],P[1]
  d=_unit(b-a)
  if U is None or abs(d@U)>.999:U=np.eye(3)[np.argmin(abs(d))]
  H=_unit(np.cross(d,U));U=_unit(np.cross(H,d))
  V.extend(o+r*(cos(j*tau/n)*U+sin(j*tau/n)*H) for j in range(n))
 F=_grid(len(P),n)
 if not loop:F.extend([list(range(n)),list(range(len(V)-1,len(V)-n-1,-1))])
 mesh(V,F,mat)
def rod(p1,p2,r,mat=None,n=12):tube([p1,p2],r,mat,n)
def ring(center,radius,r,mat=None,rot=(0,0,0),n=40):
 lathe(center,[(radius+r*cos(i*tau/10),r*sin(i*tau/10)) for i in range(11)],mat,rot,n)
def poly(points,y,depth,mat=None):
 P=list(points);n=len(P)
 mesh([(u,v,w) for v in (y-depth/2,y+depth/2) for u,w in P],_grid(2,n)+[list(range(n)),list(range(2*n-1,n-1,-1))],mat)

