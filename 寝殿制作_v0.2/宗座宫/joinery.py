"""Finishing meshes for wall fastenings, returns and the chimney breast. Y up in metres."""
from shell import *
def pin(m,p,q,r,n=10,r1=None):
 p=np.array(p);q=np.array(q)
 direction=norm(q-p)
 x=norm(np.cross(direction,[1,0,0] if abs(direction[0])<.8 else [0,1,0]))
 y=np.cross(direction,x)
 if r1==None:r1=r
 # Keep the arris of a round ferrule within a quarter mm of the lathe profile.
 n=max(n,min(48,ceil(pi/acos(max(0.,1-.00025/max(r,r1)))))) if max(r,r1)>.003 else n
 def v(i):return cos(tau*i/n)*x+sin(tau*i/n)*y
 for i in range(n):
  a,b=v(i),v(i+1)
  slope=(r-r1)/np.linalg.norm(q-p)
  quad(m,[p+a*r,p+b*r,q+b*r1,q+a*r1],norm(np.array([a,b,b,a])+slope*direction))
 for c,k,t in [(p,r,-direction),(q,r1,direction)]:
  face(m,[c+k*v(i) for i in range(n)],t,[(.5+.5*cos(tau*i/n),.5+.5*sin(tau*i/n)) for i in range(n)])
def fasten(x,h,z,back,m='bronze',s=.044):
 box(m,x,h,(back+z)/2,s,s,back-z)
 box(m,x,h-.06,back-.055,s*2.18,.248,.165)
 pin(m,(x,h-.184,back-.08),(x,h,z+.017),s*.39,8)
 pin(m,(x,h,z+.006),(x,h,z-.018),s*.76,12,s*.52)
def hanger():
 # Inventory wall shelves, mural triptych, two suspended lamps and woven landscape.
 for x in (-.564,.564):
  box('walnut',x,.432,.39,.10,.845,.41)
  for h in (.179,.681):
   fasten(x,h,.091,.602,'walnut',.063)
   pin('bronze',(x,h,.1),(x,h,.06),.016)
 write('Ledger')
 for x in (-1.287,1.287):
  fasten(x,1.686,-.018,.488,'bronze',.027)
  box('walnut',x,1.635,.314,.135,.293,.172)
  box('bronze',x,1.68,-.039,.045,.064,.053)
 write('TextileCleats')
 for x in (-.199,.199):
  box('walnut',x,.192,.258,.066,.269,.487)
  box('bronze',x,.312,.035,.103,.066,.041)
 write('PanelCleats')
 # Mount flush to masonry. A narrow hammered escutcheon covers the screw heads.
 box('bronze',0,.211,.198,.085,.407,.092)
 for h in (.053,.342):
  pin('iron',(0,h,.222),(0,h,.134),.068,16,.054)
  pin('bronze',(0,h,.14),(0,h,.108),.018,10,.012)
 for h in (.009,.414):
  pin('bronze',(0,h,.216),(0,h,.143),.044,12,.021)
 write('SconceCleat')
def stack():
 # The raking hood itself now extends all the way to the round wall.
 from chimney import smoke_breast, mantel_returns
 smoke_breast()
 mantel_returns()
 # Stepped mantel and undercut roll. Separate recessed voussoirs around the opening.
 for h,w,z,l,m in [(2.077,1.214,-.198,.023,'stone'),(2.177,1.249,-.224,.011,'umber'),(2.196,1.253,-.228,.016,'stone'),(2.215,1.277,-.248,.021,'limestone')]:
  pin(m,[-w,h,z],[w,h,z],l,12)
 write('Flue')
if __name__=='__main__':
 hanger()
 stack()
