from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtGui import QPainter,QImage
import xml.etree.ElementTree as E
from pathlib import Path
import numpy as np
from PIL import Image
E.register_namespace('','http://www.w3.org/2000/svg')
E.register_namespace('xlink','http://www.w3.org/1999/xlink')
base=Path('../寝殿设计_R01_宗座宫版/纹样')
for p in base.glob('T*.svg'):
 k=p.stem
 r=E.parse(p).getroot();defs,g=r[0]
 for q in list(g):
  if 'loom' in q.get('fill','') or 'rib' in q.get('fill',''):g.remove(q)
 for q in r.iter():
  if q.get('fill','').endswith(k+'g)'):q.set('fill','#d2aa77')
 g[0].set('fill',dict(T01='#86323d',T02='#4e6580',T03='#f1e9d8',T04='#283b37',T05='#e5cfa5')[k])
 w=2048 if k in ['T02','T04'] else 1024
 im=QImage(w,w//2,QImage.Format.Format_RGB32);im.fill(0xffffffff)
 painter=QPainter(im);QSvgRenderer(E.tostring(r)).render(painter);painter.end()

 tmp=im.convertToFormat(QImage.Format.Format_RGB888)
 a=np.frombuffer(tmp.constBits().asstring(w*w//2*3),'uint8').reshape(w//2,w,3)
 grain=np.asarray(Image.open('材质/flax.png'))[:,:,0].astype(float)/241
 b=a*np.tile(grain,(w//1024,w//512))[:,:,None]
 Image.fromarray(b.clip(0,255).astype('uint8')).save('材质/'+k+'.png')
