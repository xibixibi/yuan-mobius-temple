"""Build only the shadow hulls of closed bound volumes. The roller tooling
and the ink lines remain visible in full on the real renderers. No LOD swap.
"""
from scipy.spatial import ConvexHull
import numpy as np
from models import out,write_mesh,norm
from seat import mesh


def build():
    keys=['P01']+[p.stem for p in sorted(out.glob('Folio[0-9][0-9].bytes'))]
    assert len(keys)>5
    for key in keys:
        v,_=mesh(key)
        v=np.unique(v.round(6),axis=0)
        hull=ConvexHull(v)
        i,faces=np.unique(hull.simplices,return_inverse=True)
        faces=faces.reshape(-1,3)
        p=v[i].astype('f8')
        a,b,c=p[faces].transpose(1,0,2)
        n=np.cross(b-a,c-a)
        back=((a-p.mean(0))*n).sum(1)<0
        faces[back]=faces[back,::-1]
        n[back]*=-1
        normals=np.zeros_like(p)
        for t in faces.T:np.add.at(normals,t,n)
        normals=norm(normals)
        assert np.allclose(v.min(0),p.min(0)) and np.allclose(v.max(0),p.max(0))
        assert len(faces)<3000 and np.min(np.linalg.norm(normals,axis=1))>.99
        write_mesh('Shade'+key,[('umber',p,normals,p[:,::2],faces)])
if __name__=='__main__':build()
