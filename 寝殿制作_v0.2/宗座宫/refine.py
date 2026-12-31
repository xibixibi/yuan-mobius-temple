"""Fitting details milled or sewn after export. Originals in the model library remain editable."""
from joinery import *
def commit(key,body):
 write_mesh(key,body+pieces)
 pieces.clear()
def warp(q,shift):
 m,p,n,u,t=q
 # Inverse-transpose the normal through the Jacobian of the cloth displacement.
 v=shift(*p.T)
 J=np.stack([(shift(*(p+.0003*a).T)-v)/.0003 for a in np.eye(3)],axis=-1)
 n=norm(np.linalg.solve(np.swapaxes(J,1,2),n[:,:,None])[:,:,0])
 return (m,v,n,u,t)
def linen(x,y,z):
 def g(u):return np.exp(-np.square(u))
 r=.043*np.sin(6*z+.7)+.028*np.sin(4*x-.1)
 a=x+.32*z+r
 tuck=(g((a+.74)*25)-.64*g((a+.687)*20))*g((z-.11)*2.35)
 fold=(.55*g((x-.57-z*.36)*19)-.46*g((x-.64-z*.36)*18))*g((z+.09)*3.17)
 lip=g((z-.25+.08*np.sin(x*3))*10)*np.sin(10*x+z*3)
 dye=.0032*np.sin(x*12-z*4)+.0036*np.sin(9*z+6*x)+.0018*np.sin(x*32+z*13)
 # Keep the nine-knotted cord's bearing area unchanged.
 amp=np.clip((y-.758)*13,0,1)*np.clip((.81-y+.14)*11,0,1)
 amp*=1-np.clip((x-.07)*7,0,1)*np.clip((.49-z)*11,0,1)*np.clip((z+.28)*12,0,1)*np.clip((.88-x)*8,0,1)
 return np.stack([x,y+amp*(dye+.017*tuck+.014*fold+.006*lip),z+.021*np.sin(5*x+.9)*g((z-.2)*4)],-1)
def feather(x,y,z):
 t=x-.461*np.sign(x);u=z-.878
 h=np.clip(8*(y-.922),0,1)
 t0=t+.021*np.sin(u*15)
 pinch=np.sin(50*t0+u*7)*np.exp(-((abs(u)-.205)*13)**2)
 gathers=np.sin(53*u-19*t)*np.exp(-((abs(t)-.356)*13)**2)
 wrinkle=.006*pinch+.007*gathers+.004*np.sin(16*x+z*17)-.032*np.exp(-((t0+.045)*4.8)**2-(u*8)**2)
 return np.stack([x+.015*np.sin(11*z)*h,y+wrinkle*h,z+.018*np.sin(x*5)*h],-1)
def brocade(x,y,z):
 a=.032*np.sin(12*x+.2)+.015*np.sin(24*x)+.006*np.sin(53*x+.73)
 fall=np.clip((.87-y)*2.15,0,1)
 return np.stack([x,y+.012+.91*fall*a+.002*np.cos(19*z+15*x),z+fall*(a-.021)],-1)
def roll(m,x,z,h,r1,r2,w,steps=32):
 for j in range(steps):
  a,b=tau*j/steps,tau*(j+1)/steps
  def pt(t,r,y):return [x+r*cos(t),h+y,z+r*sin(t)]
  def nn(t):return norm(np.array([w*cos(t),r1-r2,w*sin(t)]))
  quad(m,[pt(a,r1,0),pt(b,r1,0),pt(b,r2,w),pt(a,r2,w)],[nn(a),nn(b),nn(b),nn(a)])
def bed():
 body=list(read('F01'))
 for i in (103,104,105,108,109):body[i]=warp(body[i],linen)
 for i in range(143,153):body[i]=warp(body[i],feather)
 for i in range(136,143):
  body[i]=warp(body[i],brocade)
 for x in [-1.061,1.061]:
  for z in [-1.342,1.381]:
   for h,r in [(.23,.082),(.76,.071),(.92,.07),(2.607,.069),(2.814,.082)]:
    for v,b,t,m in [(-.026,.78,1.02,'walnut'),(-.013,1.02,1.07,'pear'),(0,1.07,1.01,'walnut'),(.013,1.01,.71,'umber')]:
     roll(m,x,z,h+v,b*r,t*r,.013)
 # Slender passementerie on the lower lip, interrupted by the curtain returns.
 for j in range(99):
  x=(j-49)*.0201
  pin('silk' if j%5==0 else 'wine',(x,2.734,-1.455),(x,2.68+.012*cos(j*tau/9),-1.46),.005,6,.0095)
 pin('silk',(-1.004,2.729,-1.469),(1.004,2.729,-1.469),.007,10)
 commit('F01',body)
def codices():
 # Leather-covered raised sewing supports, paired blind rules and a small fittings field.
 for j in range(4):
  b=list(read('P13'))
  cover=['leather','umber','sage','indigo'][j]
  b=[(cover if m=='leather' else m,p,n,u,t) for m,p,n,u,t in b]
  for y in (.014,.062,.131,.199,.268,.314):
   for offset,r,mat in [(0,.0047,cover),(-.0054,.0012,'umber'),(.0054,.0012,'amber')]:
    pin(mat,[-.049,y+offset,-.125],[.048,y+offset,-.125],r,8)
  for sy in [[.098,.235],[.17],[.098],[.168,.235]][j]:
   box('leather' if j>0 else 'umber',0,sy-.003,-.126,.079,.047,.003)
   for x in [-.031,.031]:box('pear',x,sy-.003,-.1275,.001,.038,.001)
   for y in [-.018,.018]:box('pear',0,sy+y-.003,-.1275,.062,.001,.001)
   bezel(0,sy-.003,-.128,.009,.002,'amber' if j==0 else 'pear')
   for x in [-.022,.022]:pin('bronze',(x,sy-.003,-.126),(x,sy-.003,-.1295),.0026,8)
  sy=[1,.877,.788,.953][j];sx=[1,.905,.833,.945][j]
  scale=np.array([sx,sy,1.0])
  allparts=[(m,p*scale,norm(n/scale),u,t) for m,p,n,u,t in b+pieces]
  pieces.clear()
  write_mesh(['P13','FolioRusset','FolioOlive','FolioBlue'][j],allparts)
def cases():
 body=list(read('F08'))
 from carving import tile
 # The bookcase doors have their own trefoil and leaf-cut field in the original pear roundel.
 del body[5:21]
 tile(0,.451,-.208,.166,'pear','amber',1.0,3)
 for s in (-1,1):
  x=.388*s
  for dx,r,m in [(0,.012,'walnut'),(-.019,.004,'pear'),(.019,.004,'amber')]:
   pin(m,(x+dx,.856,-.208),(x+dx,3.111,-.208),r,10)
  for h in [.838,3.082]:box('walnut',x,h,-.214,.079,.066,.028)
 for j in range(6):
  y=.794 if j==0 else 1.205+.384*(j-1)
  z=-.239 if j==0 else -.216
  pin('pear',[-.362,y,z],[.362,y,z],.004,8)
  pin('umber',[-.362,y+.01,z],[.362,y+.01,z],.007,8)
 for j in range(23):box('walnut',(j-11)*.035,3.168,-.237,.021,.042,.032)
 commit('F08',body)
 body=list(read('F03'))
 for s in [-1,1]:
  x=.19*s
  for y,h,r,q,m in [(.159,.021,.026,.026,'umber'),(.18,.016,.026,.02,'pear'),(.196,.347,.018,.014,'walnut'),(.543,.019,.014,.025,'amber'),(.562,.022,.026,.028,'walnut')]:
   roll(m,x,-.226,y,r,q,h,14)
 for y,z,w in [(.09,-.24,.256),(.63,-.223,.259),(.682,-.246,.271)]:pin('amber',(-w,y,z),(w,y,z),.005,9)
 commit('F03',body)
 body=list(read('F06'))
 # Swing mirror: counterbalanced bronze pivots on a stepped, lathe-turned dressing stand.
 for x in (-.319,.319):
  z=.449
  box('walnut',x,.867,.41,.128,.046,.163)
  box('amber',x,.895,z,.108,.018,.097)
  for h,k,r,q,m in [(.903,.927,.055,.043,'umber'),(.927,.96,.042,.03,'pear'),(.96,1.006,.029,.043,'walnut'),(1.006,1.064,.043,.027,'walnut'),(1.064,1.391,.027,.019,'walnut'),(1.391,1.413,.024,.031,'pear'),(1.413,1.45,.031,.027,'umber'),(1.45,1.57,.029,.034,'walnut'),(1.57,1.592,.036,.028,'bronze'),(1.592,1.623,.025,.035,'walnut'),(1.623,1.674,.035,.003,'walnut')]:
   roll(m,x,z,h,r,q,k-h,20)
  pin('bronze',(x*1.158,1.53,z),(x*.805,1.53,z),.017,16)
  pin('bronze',(x*1.086,1.53,z),(x*1.145,1.53,z),.03,16,.019)
 box('walnut',0,.873,.444,.58,.055,.059)
 pin('pear',(-.27,.891,.414),(.27,.891,.414),.006)
 commit('F06',body)
 body=list(read('F09'))
 for y in (.637,.705,.733):
  pin('walnut',(-.728,y,-.342),(.728,y,-.342),.011,10)
 for x in [-.65,-.57,.57,.65]:pin('bronze',(x,.679,-.339),(x,.679,-.352),.011,10,.008)
 for y in [-.133,.133]:box('umber',0,.7699,y,1.449,.00045,.0014)
 commit('F09',body)
if __name__=='__main__':
 # All tiles in the hearth are fired clay, including the dark tiles from the palette.
 write_mesh('L12', [('kiln' if m in ['clay','leather'] else m,p,n,u,t) for m,p,n,u,t in read('L12')])
 bed()
 codices()
 cases()
