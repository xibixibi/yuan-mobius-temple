"""Bake floor occlusion from actual assembled mesh heights, with a separate bed dais reference."""
from models import *
from scipy.ndimage import gaussian_filter,maximum_filter
from PIL import Image

def bake(plan):
 N=1024
 layers=np.zeros((3,N,N),np.float32)
 for item in plan['items']:
  k=item['key']
  if k in {'Apron','Stories','Embers','Wick','Steps','Leaf0','Leaf1'}: continue
  if item['p'][1]>14.3:continue
  with (out/(k+'.bytes')).open('rb') as f:
   _,n,_=struct.unpack('<iii',f.read(12))
   points=np.fromfile(f,dtype='<f4',count=8*n).reshape(-1,8)[:,:3]
  world=Rotation.from_quat(item['q']).apply(points)+item['p']-[0,13.024,-8.5]
  x,h,z=world.T
  h=h-np.where(x*x+(z-4.35)**2<2.48**2,.314,0)
  u=np.clip((N*(.5+x/16)).astype(int),0,N-1)
  v=np.clip((N*(.5-z/16)).astype(int),0,N-1)
  for i,a in enumerate([.07,.35,1.17]):
   j=h<a;layers[i,v[j],u[j]]=1
 oc=np.ones((N,N),np.float32)
 for layer,b,s,weight in zip(layers,[5,10,20],[2.1,6.0,14.0],[.94,.75,.61]):
  oc*=1-weight*gaussian_filter(maximum_filter(layer,b),s)
 x,z=np.meshgrid(np.arange(N)/64-8,8-np.arange(N)/64)
 oc*=1-.69*np.exp(-np.square((np.hypot(x,z-4.35)-2.83)/.118))
 oc*=1-.56*np.exp(-np.square((np.hypot(x,z)-7.10)/.235))
 Image.fromarray((np.clip(oc,0,1)*255).astype('uint8')).save(out/'Contact.png')

if __name__=='__main__':bake(json.loads((out/'layout.json').read_text('utf8')))
