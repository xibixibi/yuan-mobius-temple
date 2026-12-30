from pathlib import Path
import json,struct,numpy as np
from scipy.spatial.transform import Rotation
def load(f):
 b=f.read_bytes()
 assert b[:4]==b'glTF' and struct.unpack_from('<I',b,8)[0]==len(b)
 off=struct.unpack_from('<I',b,12)[0]+20
 g=json.loads(b[20:off]);buf=memoryview(b)[off+8:]
 def get(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
  d={5125:'<u4',5126:'<f4',5123:'<u2',5121:'u1'}[a['componentType']];m={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
  return np.ndarray((a['count'],m),d,buf,v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',np.dtype(d).itemsize*m),np.dtype(d).itemsize))
 names=[];vtx=[];faces=[];areas=[];uvbad=0;normalbad=0;detbad=0;count=0;bad=[];parts={}
 def node(i,T):
  nonlocal uvbad,normalbad,count,detbad
  n=g['nodes'][i];X=np.eye(4)
  if 'matrix' in n:X=np.array(n['matrix']).reshape(4,4).T
  else:
   X[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1]*3))
   X[:3,3]=n.get('translation',[0]*3)
  Q=T@X
  if 'mesh' in n:
   count+=1
   if np.linalg.det(Q[:3,:3])<0:detbad+=1
   for p in g['meshes'][n['mesh']]['primitives']:
    a=p['attributes'];v=get(a['POSITION']);ix=get(p['indices']).reshape(-1,3)
    t=(v@Q[:3,:3].T+Q[:3,3])*1000
    u=get(a['TEXCOORD_0']);nor=get(a['NORMAL'])
    if not np.isfinite(u).all() or not np.isfinite(nor).all() or not np.isfinite(t).all():bad.append(n['name'])
    uvbad+=int(np.sum(np.linalg.norm(np.ptp(u[ix],axis=1),axis=1)<1e-9))
    normalbad+=int(np.sum(abs(np.linalg.norm(nor,axis=1)-1)>.005))
    names.extend([n['name'].split('.')[0]]*len(ix));vtx.append(t);faces.append(t[ix]);parts.setdefault(n['name'],[]).append(t)
  for j in n.get('children',[]):node(j,Q)
 for i in g['scenes'][0]['nodes']:node(i,np.eye(4))
 v=np.vstack(vtx);fcs=np.concatenate(faces)
 q=np.rint(fcs*10000).astype(np.int64)
 keys=(q[:,:,0]*333333331+q[:,:,1])*33333331+q[:,:,2]
 keys.sort(axis=1);dups=len(keys)-len(np.unique(keys.view('V24').reshape(-1)))
 ar=np.linalg.norm(np.cross(fcs[:,1]-fcs[:,0],fcs[:,2]-fcs[:,0]),axis=1)*.5
 dim=np.ptp(v,axis=0)[[0,2,1]]
 requested=json.loads((Path('../寝殿设计_R01_宗座宫版/图册')/(f.stem+'.json')).read_text(encoding='utf-8-sig'))['size']
 if dups or min(ar)<1e-8:
  from collections import Counter
  un,rev,cnt=np.unique(keys.view('V24').reshape(-1),return_inverse=True,return_counts=True)
  print(f.stem,'dup',Counter(np.asarray(names)[cnt[rev]>1]).most_common(5),'tiny',Counter(np.asarray(names)[ar<1e-8]).most_common(4))
 stats=dict(mm=dim.round(4).tolist(),err=round(float(max(abs(dim-requested))),5),base=round(float(v[:,1].min()),5),objects=count,tri=len(fcs),tiny=int(sum(ar<1e-8)),dup=dups,zeroUV=uvbad,normals=normalbad,negative=detbad,nonfinite=bad,embedded=all('bufferView' in i for i in g.get('images',[])))
 if f.stem=='B04':
  a=v[v[:,1]<152];stats['neck']=np.ptp(a[:,[0,2]],axis=0).round(2).tolist();stats['center']=((a[:,[0,2]].max(0)+a[:,[0,2]].min(0))/2).round(2).tolist()
 return stats
if __name__=='__main__':
 results={}
 for f in sorted(Path('.').glob('???/*.glb')):
  try:r=load(f)
  except Exception as e:print(f,e);continue
  results[f.stem]=r
  if r['err']>.05 or abs(r['base'])>.05 or r['normals'] or r['zeroUV'] or r['negative'] or not r['embedded'] or r['nonfinite']:print(f.stem,r)
 print(len(results),sum(r['tri'] for r in results.values()))
 Path('网格复检.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
