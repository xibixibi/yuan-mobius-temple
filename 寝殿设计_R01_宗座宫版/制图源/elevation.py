"""Develop the four front faces to their arc lengths on one plane."""
from plates import paint,data,np,base
import wood
def draw():
 v,k,lo,hi,parts=data(wood.catalog['F04'])
 origin=(5840*np.cos(np.radians(13))+6950)/2
 r=np.hypot(v[:,:,0],v[:,:,1]+origin)
 v[:,:,0]=np.arctan2(v[:,:,0],v[:,:,1]+origin)*5840
 v[:,:,1]=r
 im,*_=paint(v,k,(2670,2670),0)
 im.save(base/'纹样/F04_衣柜展立面.png')
if __name__=='__main__':draw()
