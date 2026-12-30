"""Export the approved Blender assets. All transformations are in metres, Unity Y up."""
from pathlib import Path
import numpy as np,struct,io,json,sys,math,shutil
from scipy.spatial.transform import Rotation
from collections import defaultdict
from PIL import Image
from functools import lru_cache
base=Path(__file__).resolve().parents[2]
source=base/'寝殿建模_R01_宗座宫版'
design=base/'寝殿设计_R01_宗座宫版'
out=base/'寝殿制作_v0.2/U/Assets/StreamingAssets/Palace'
out.mkdir(exist_ok=True,parents=True)
def norm(v):
 return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def read(code,filterpart=None):
 raw=(source/code/(code+'.glb')).read_bytes()
 assert raw[:4]==b'glTF'
 l=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+l]);b=memoryview(raw)[28+l:]
 def acc(i):
  a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
  dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
  dt={5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4'}[a['componentType']]
  assert 'byteStride' not in v
  return np.frombuffer(b,dtype=dt,count=a['count']*dim,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,dim)
 def visit(index,t0,path):
  n=d['nodes'][index];path=path+[n.get('name','')]
  if filterpart and not filterpart(path):return
  t=np.identity(4)
  if 'matrix'in n:t=np.array(n['matrix']).reshape((4,4)).T
  else:
   if 'rotation'in n:t[:3,:3]=Rotation.from_quat(n['rotation']).as_matrix()
   t[:3,:3]*=n.get('scale',[1,1,1])
   t[:3,3]=n.get('translation',[0,0,0])
  t=t0@t
  if 'mesh'in n:
   for q in d['meshes'][n['mesh']]['primitives']:
    a=q['attributes']
    p=acc(a['POSITION'])@t[:3,:3].T+t[:3,3]
    nn=norm(acc(a['NORMAL'])@np.linalg.inv(t[:3,:3]))
    uv=acc(a['TEXCOORD_0'])*[1,-1]+[0,1]
    faces=acc(q['indices']).reshape(-1,3)
    if np.linalg.det(t[:3,:3])<0:faces=faces[:,::-1]
    key=d['materials'][q['material']]['name']
    yield key,p,nn,uv,faces
  for j in n.get('children',[]):yield from visit(j,t,path)
 for i in d['scenes'][d.get('scene',0)]['nodes']:yield from visit(i,np.diag([1.,1.,-1.,1.]),[])
def write_mesh(code,pieces,examine=False):
 bank=defaultdict(list);verts=[];count=0
 for m,v,n,u,f in pieces:
  assert len(f)>0 and len(v)==len(n)==len(u) and np.min(f)>=0 and np.max(f)<len(v),code
  verts.append(np.column_stack([v,n,u]).astype('<f4'))
  bank[m].append(np.asarray(f,dtype='<i4')+count);count+=len(v)
 allv=np.vstack(verts);assert np.isfinite(allv).all()
 path=out/(code+'.bytes')
 with open(path.with_suffix('.part'),'wb') as w:
  w.write(struct.pack('<iii',0x524D3034,count,len(bank)))
  allv.tofile(w)
  tri=0
  for m,a in bank.items():
   s=m.encode('utf8');f=np.vstack(a).astype('<i4')
   w.write(struct.pack('<i',len(s)));w.write(s);w.write(struct.pack('<i',f.size));f.tofile(w);tri+=f.size//3
 path.with_suffix('.part').replace(path)
 dims=(np.ptp(allv[:,[0,2,1]],axis=0)*1000).round(2)
 if examine:
  ref=json.loads((design/'图册'/(code+'.json')).read_text('utf8'))['size']
  diff=np.max(np.abs(dims-ref))
  checks=json.loads((source/code/'检查.json').read_text('utf-8-sig'))
  if checks['invalid'] or checks['missingUV'] or diff>2:print('REVIEW',code,'delta',diff,checks['invalid'],checks['missingUV'])
 print(code,count,tri,len(bank),dims,'base',round(float(allv[:,1].min()),4),flush=True)
 return list(bank)
def package():
 for f in (source/'材质').glob('*.png'):
  t=out/f.name
  if not t.exists() or f.stat().st_mtime>t.stat().st_mtime:shutil.copy2(f,t)
 for f in sorted(source.glob('*/检查.json')):
  k=f.parent.name
  if len(k)!=3:continue
  p=out/(k+'.bytes')
  if len(sys.argv)>1 and k not in sys.argv[1:]:continue
  if not (f.parent/(k+'.glb')).exists():
   if p.is_file() and len(sys.argv)==1:continue
   raise FileNotFoundError('先用 Blender 运行 export_glb.py 导出 '+k)
  if p.is_file() and p.stat().st_mtime>max(f.stat().st_mtime,(f.parent/(k+'.glb')).stat().st_mtime,Path(__file__).stat().st_mtime):continue
  write_mesh(k,read(k),True)
if __name__=='__main__':package()
