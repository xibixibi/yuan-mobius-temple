"""Bake floor occlusion from actual assembled mesh heights, with a separate bed dais reference."""
from models import *
from scipy.ndimage import gaussian_filter,maximum_filter
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull

def bedside_shadow(world, N):
 # The two fixed candle stands each have a wick above the centre of the top.
 # Project the actual upper silhouette onto the dais. A filtered footprint
 # replaces the oversized, razor-edged shadow of a point above a broad lid.
 top=world[:,1].max()
 centre=(world.min(0)+world.max(0))*.5
 centre[1]=14.61-13.024  # BedKey / BedFill in RoomLights.cs
 rim=world[world[:,1]>top-.055]
 projected=centre+(rim-centre)*((centre[1]-.314)/(centre[1]-rim[:,1:2]))
 planar=projected[:,::2]
 pts=N*(.5+planar[ConvexHull(planar).vertices]*[1/16,-1/16])
 mask=Image.new('L',(N,N))
 ImageDraw.Draw(mask).polygon([tuple(p) for p in pts],fill=1)
 return gaussian_filter(np.asarray(mask,np.float32),.16*N/16)

def bake(plan):
 N=1024
 layers=np.zeros((3,N,N),np.float32)
 penumbra=np.zeros((N,N),np.float32)
 for item in plan['items']:
  k=item['key']
  if k in {'Apron','Stories','Embers','Wick','Steps','Leaf0','Leaf1'}: continue
  if item['p'][1]>14.3:continue
  with (out/(k+'.bytes')).open('rb') as f:
   _,n,_=struct.unpack('<iii',f.read(12))
   points=np.fromfile(f,dtype='<f4',count=8*n).reshape(-1,8)[:,:3]
  world=Rotation.from_quat(item['q']).apply(points)+item['p']-[0,13.024,-8.5]
  if k=='F03' and item.get('unlit'):
   penumbra+=bedside_shadow(world,N)
  x,h,z=world.T
  h=h-np.where(x*x+(z-4.35)**2<2.48**2,.314,0)
  u=np.clip((N*(.5+x/16)).astype(int),0,N-1)
  v=np.clip((N*(.5-z/16)).astype(int),0,N-1)
  for i,a in enumerate([.07,.35,1.17]):
   j=h<a;layers[i,v[j],u[j]]=1
 oc=1-.29*penumbra
 for layer,b,s,weight in zip(layers,[5,10,20],[2.1,6.0,14.0],[.94,.75,.61]):
  oc*=1-weight*gaussian_filter(maximum_filter(layer,b),s)
 x,z=np.meshgrid(np.arange(N)/64-8,8-np.arange(N)/64)
 oc*=1-.69*np.exp(-np.square((np.hypot(x,z-4.35)-2.83)/.118))
 oc*=1-.56*np.exp(-np.square((np.hypot(x,z)-7.10)/.235))
 Image.fromarray((np.clip(oc,0,1)*255).astype('uint8')).save(out/'Contact.png')
 furniture(plan)

def cord_shadow(load,table,size,n):
 # A convex hull would darken the empty linen between the braid and tassel.
 # Downsample their real lower envelope, weighting only near-contact fibres.
 from seat import envelopes
 origin,step,gap=envelopes(load,table,.82,1.,640)
 samples=np.argwhere(np.isfinite(gap))
 x,z=np.floor(n*((origin+samples*step)/size+.5)).astype(int).T
 shade=np.zeros((n,n),np.float32)
 np.maximum.at(shade,(z,x),np.exp(-np.maximum(0,gap[tuple(samples.T)])/.012))
 return 1-.55*gaussian_filter(shade,.004*n/size)-.28*gaussian_filter(shade,.012*n/size)

def furniture(plan):
 # Receiver-local XZ, 16 separate charts. Only the intended supporting face is shaded.
 from seat import checks,mesh,local
 planes={'F01':.863,'F03':.711,'F05':.964,'F06':.844,'F07':.934,'F09':.77,'F10':.562,'F13':.482,'L12':.22,'S07':.008,'S12':.037}
 groups=defaultdict(list)
 for load,table,*_ in checks(plan):
  if table['key'] in planes:groups[table['label']].append((load,table))
 assert len(groups)<=16
 n=512
 atlas=Image.new('L',(n*4,n*4),255)
 for i,g in enumerate(groups.values()):
  base=g[0][1]
  size=max(np.ptp(mesh(base['key'])[0][:,[0,2]],axis=0))+.066
  y=planes[base['key']]
  base['imprint']=list(map(float,[size,y,i%4,i//4]))
  mask=np.ones((n,n),np.float32)
  for load,_ in g:
   if load['key']=='D06':
    mask*=cord_shadow(load,base,size,n)
    continue
   v=local(load,base);lo=max(y,v[:,1].min())
   for h,b,k in [(.007,.004,.55),(.035,.016,.36),(.14,.043,.26)]:
    xy=v[(v[:,1]<lo+h)&(v[:,1]>y-.006)][:,[0,2]]
    if len(xy)<3 or np.linalg.matrix_rank(xy-xy.mean(0))<2:continue
    pt=n*(xy[ConvexHull(xy).vertices]/size+.5)
    layer=Image.new('L',(n,n))
    ImageDraw.Draw(layer).polygon([tuple(p) for p in pt],fill=1)
    if load['key'] in {'S01','S02','S03'}:
     # Narrow chased foot, broad shoulder. Avoid a full black disc at the
     # shoulder diameter where the tabletop remains exposed to skylight.
     k*=1. if h<.01 else .61 if h<.05 else .44
    mask*=1-k*gaussian_filter(np.asarray(layer,np.float32),max(1,b*n/size))
  atlas.paste(Image.fromarray((255*mask[::-1]).astype('uint8')),((i%4)*n,(3-i//4)*n))
 atlas.save(out/'Supports.png')
 print('Contact receivers',len(groups))

if __name__=='__main__':bake(json.loads((out/'layout.json').read_text('utf8')))
