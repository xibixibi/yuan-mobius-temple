"""Seamless cut-surface maps in linear colour. RG tangent normals, B diffuse, A gloss variation."""
from models import *
from scipy.ndimage import map_coordinates, gaussian_filter
def fields(n):
 rng=np.random.default_rng(1428)
 y,x=np.mgrid[:n,:n].astype(np.float32)/n
 def grain(h,w=None):
  if w is None:w=h
  a=rng.standard_normal((h,w),dtype='f')
  return map_coordinates(a,[y*h,x*w],mode='grid-wrap',order=3 if h<512 else 1)
 return x,y,grain

def pack(name,z,col,pol):
 d=lambda k:.5*(np.roll(z,-1,k)-np.roll(z,1,k))
 dx,dy=d(1),d(0)
 length=np.sqrt(1+dx**2+dy**2)
 data=np.stack([.5-.5*dx/length,.5+.5*dy/length,.5+col,.5+pol],-1)
 Image.fromarray(np.round(255*np.clip(data,0,1)).astype('uint8')).save(out/(name+'.png'),compress_level=4)
def timber():
 # Cathedrals on tangential cut walnut. Dark vessels follow the latewood; parts cut at a
 # different angle run out straight, so the grain never continues around two joined faces.
 x,y,g=fields(1024)
 tau=math.tau
 t=y+.025*g(4,3)+.0024*g(17,5)+.00075*g(48,10)
 core=.071+.113*(1-np.cos(tau*x))+.013*g(5,6)
 wheel=np.sqrt((np.sin(math.pi*(t-.12))/math.pi)**2+core**2)
 r=tau*(22*wheel+.11*g(11,4)+.012*g(43,11))
 early=np.cos(r)
 dark=(.5+.5*np.cos(r+.32))**14
 fiber=g(753,24)*.65+g(320,48)*.28
 pores=np.maximum(0,g(800,138)+.24*fiber-.97)*(.29+.78*dark)
 band=.52*early+.46*g(14,5)+.33*g(96,9)+.29*fiber
 pack('CutWalnut',.22*fiber-.57*pores+.085*early-.13*dark,.094*band-.118*dark-.20*pores,.086*band-.22*pores+.048*g(154,33))
def limestone():
 x,y,g=fields(1024)
 cloud=.46*g(4)+.23*g(15)+.15*g(45)+.08*g(111)
 silt=g(355,139)*.49+.36*g(1024)
 pores=np.maximum(0,g(540)+.51*g(160)-1.68)
 fissure=abs(g(4)+.57*g(12)+.144*g(45)+.057*silt)
 calcite=(np.exp(-fissure*16)*.67+.39*np.exp(-fissure*4))*np.clip(g(5)+.62,0,1)
 seam=.5+.5*np.cos(math.tau*(11*y+2*x+.35*cloud))
 pack('CutStone',.075*silt-.68*pores+.075*g(45)-.22*calcite,.085*cloud+.036*silt-.20*pores-.157*calcite+.034*seam,.087*cloud-.143*pores+.12*calcite)
if __name__=='__main__':
 timber()
 limestone()
