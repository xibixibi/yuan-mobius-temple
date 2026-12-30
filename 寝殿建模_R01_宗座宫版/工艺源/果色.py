from PIL import Image
import numpy as np
g=np.random.default_rng(30)
def tex(n):
 return np.asarray(Image.fromarray(g.standard_normal((n,n),dtype='f')).resize((512,512),Image.Resampling.BICUBIC))
y,x=np.mgrid[0:512,0:512]/512
for k,c,d in [('apple','98262A','EEB258'),('quince','AEB34F','D88936'),('grape','422332','7B7480'),('grape2','261C31','73647C'),('grape3','4F2A38','8B8590'),('lily','EAEDD7','FFFFF5'),('bud','96A458','F4F1DA'),('foliage','324323','78904E')]:
 a,b=[np.array(list(bytes.fromhex(s))) for s in (c,d)]
 n=tex(9)*.068+tex(25)*.052+tex(170)*.031
 mix=(.5-.46*np.cos(x*np.pi*2))
 if k=='apple':t=n+.17*mix+.074*np.sin(191*x+tex(6)*2)+.5*(tex(286)>2.27)
 elif k=='quince':t=.28+n*1.5+mix*.54-.43*(tex(397)>1.97)
 elif k.startswith('grape'):t=n*1.7+.335
 elif k=='foliage':t=n+.19+.36*np.exp(-abs(x-.5)*22)+.11*np.sin(x*51+y*9)
 else:t=y+n*.32+.081*np.cos(x*75)
 t=t.clip(0,1)[:,:,None]
 Image.fromarray((a+(b-a)*t).astype('uint8')).save('材质/'+k+'.png')
