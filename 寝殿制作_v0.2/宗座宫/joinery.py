"""Finishing meshes for wall fastenings, returns and the chimney breast. Y up in metres."""
from shell import *
def pin(m,p,q,r,n=10,r1=None):
 p=np.array(p);q=np.array(q)
 direction=norm(q-p)
 x=norm(np.cross(direction,[1,0,0] if abs(direction[0])<.8 else [0,1,0]))
 y=np.cross(direction,x)
 if r1==None:r1=r
 def v(i):return cos(tau*i/n)*x+sin(tau*i/n)*y
 for i in range(n):
  a,b=v(i),v(i+1)
  quad(m,[p+a*r,p+b*r,q+b*r1,q+a*r1],[a,b,b,a])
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
 # The sandstone stack rises behind the hood and steps into the masonry below the springing.
 box('stone',0,3.564,.99,1.38,2.516,.464)
 for x in (-.993,.993):box('stone',x,1.145,1.006,.349,2.25,.477)
 for j,(y0,y1,z,w) in enumerate([(4.89,4.96,.204,1.39),(4.96,5.168,.24,1.34),(5.168,5.188,.215,1.374),(5.188,5.342,.251,1.308)]):
  box('stone',0,(y0+y1)/2,(1.255+z)/2,w,y1-y0,1.255-z)
 for x in (-.616,.616):
  box('limestone',x,5.118,.232,.061,.335,.062)
 # Pitched cap merging with the vault, closed sides with a projecting drip edge.
 for y,z,t,v,r,s in [(5.341,.213,5.406,.188,.707,.737),(5.406,.188,5.756,1.112,.737,.623)]:
  def edge(b):return [b*r,y,z],[b*s,t,v],[b*s,t,1.255],[b*r,y,1.255]
  for b in [-1,1]:quad('stone',edge(b),(b,0,0))
  quad('limestone',[[-r,y,z],[r,y,z],[s,t,v],[-s,t,v]],norm(np.array([0,v-z,y-t])))
 # Stepped mantel and undercut roll. Separate recessed voussoirs around the opening.
 for h,w,z,l,m in [(2.077,1.214,-.198,.023,'stone'),(2.177,1.249,-.224,.011,'umber'),(2.196,1.253,-.228,.016,'stone'),(2.215,1.277,-.248,.021,'limestone'),(4.65,.819,.075,.013,'stone')]:
  pin(m,[-w,h,z],[w,h,z],l,12)
 write('Flue')
if __name__=='__main__':
 hanger()
 stack()
