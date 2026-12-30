from PIL import Image
import numpy as np
from pathlib import Path
p=Path('材质')
p.mkdir(exist_ok=True)
rng=np.random.default_rng(215)
def grid(n):
 global x,y,N
 N=n
 y,x=np.mgrid[:N,:N].astype('f')/N
def noise(w,h):
 a=rng.standard_normal((h,w),dtype='f')
 return np.array(Image.fromarray(a).resize((N,N),Image.Resampling.BICUBIC))
def save(k,im):
 Image.fromarray(np.clip(im,0,255).astype('uint8')).save(p/(k+'.png'),compress_level=3)
def norm(k,d,g):
 a,b=[q*g for q in np.gradient(d)]
 v=np.stack([-b,a,np.ones_like(b)],2)
 save(k+'N',127.5+127.5*v/np.linalg.norm(v,axis=-1,keepdims=True))
def tone(k,col,d):
 save(k,np.array(bytes_to_rgb(col),dtype='f')*(1+d[:,:,None]))
def bytes_to_rgb(s):return list(bytes.fromhex(s))
grid(1024)
tau=2*np.pi
# Tangential longitudinal cut, fine latewood stripes and staggered pores.
u=y+.014*noise(3,7)+.002*noise(9,18)+.001*noise(20,30)
r=54*np.sqrt((u-.46)**2+(.16+.13*np.cos(tau*x)+.03*noise(3,4))**2)
g=np.cos(tau*r)
fib=noise(31,900)
pore=np.maximum(0,noise(128,880)-1.3)
v=.057*noise(4,23)+.035*noise(9,110)+.033*fib-.082*pore+.033*g-.07*np.maximum(g,0)**8+.018*noise(900,990)
for k,c in dict(walnut='754932',umber='47291D',pear='AB7144',maple='D6B181',ebony='2D1916',amber='915635',lime='EAC695',oak='976740').items():tone(k,c,v)
norm('wood',fib*.25-pore-.12*np.maximum(g,0)**8,.21)
grid(512)
a,b=np.sin(x*128*tau),np.sin(y*128*tau)
d=(a+b)*.5+np.cos(x*64*tau)*np.cos(y*64*tau)+.25*noise(500,500)
norm('weft',d,.18)
for k,c in dict(camel='CEA37A',piping='E7C79E',flax='F1E9D8',velvet='86323D',wine='591E28',blue='4E6580',indigo='293F58',sage='647165',silk='DAAD69').items():tone(k,c,.046*d+.018*noise(5,70)+.012*noise(180,17)+.022*noise(460,490))
# Overlapping hammer impressions and polish scratches
from scipy.spatial import cKDTree
seeds=rng.random((2450,2))
ds,ids=cKDTree(seeds,boxsize=1.).query(np.stack([x,y],2),k=5)
h=-np.log(np.sum(np.exp(-ds**2*36000),2)+1e-15)/9
fine=noise(485,509)
v=.32*h+.11*noise(18,18)+.01*fine+.009*noise(8,511)
norm('hammer',v,.47)
for k,c in dict(silver='BFC6CC',chased='93999C',brass='A27A48',bronze='856748',iron='485258',gold='DBAF57',pewter='797774').items():tone(k,c,v*.082+.012*fine+.018*noise(7,310))
for k,c in dict(stone='E1D9C9',leather='70392B',parchment='E5CFA5',wax='E7BE77',red='A32E20',leaf='526332',petal='FAF3DD',clay='A25838').items():tone(k,c,.022*noise(510,502)+.018*noise(14,29)+.022*noise(5,5))
norm('skin',noise(245,250)+noise(32,39),.086)
