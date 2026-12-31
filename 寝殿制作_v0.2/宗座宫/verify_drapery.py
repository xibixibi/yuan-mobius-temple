"""python -B verify_drapery.py <blender executable>
Check R01 cloth topology, assembled interferences and tie-back attachment.
Run after tester.build() and cortina.hanging(). Does not write into Unity.
"""
import sys, tempfile, subprocess
from pathlib import Path
import numpy as np


def assemble(db,key,items):
    vertices=[]
    faces=[]
    count=0
    for _,p,_,_,t in items:
        vertices.append(p)
        faces.append(t+count)
        count+=len(p)
    db[key+'_v']=np.vstack(vertices)
    db[key+'_t']=np.vstack(faces)


def check(db):
    from mathutils.bvhtree import BVHTree
    tree={k[:-2]:BVHTree.FromPolygons(db[k].tolist(), db[k[:-2]+'_t'].tolist(),all_triangles=True)
          for k in db.files if k.endswith('_v')}
    def contacts(a,b):
        pairs=np.array(tree[a].overlap(tree[b]),dtype=int)
        if len(pairs)==0:return 0
        if a==b:
            # Exclude adjacent triangles, including duplicated UV seams.
            faces=db[a+'_v'][db[a+'_t'][pairs]]
            match=np.linalg.norm(faces[:,0,None]-faces[:,1,:,None],axis=-1).min((1,2))
            return np.count_nonzero(match>1.e-6)
        return len(pairs)
    for a,b in [('side','side'),('side','sideTie'),('foot','foot'),('foot','footTie'),
                ('foot','hook'),('foot','eye'),('side','F01'),('side','F03'),
                ('side','BedArt'),('F01','F02')]:
        assert contacts(a,b)==0, (a,b)
        print(a,b,'clear')
    for a,b in [('eye','hook'),('footTie','eye')]:
        assert contacts(a,b)>0,(a,b)
        print(a,b,'seated')


def export():
    from bedvelvet import _drape
    from holdback import eye
    from seat import mesh
    db={}
    for side,key in ((True,'side'),(False,'foot')):
        parts=_drape(side)
        assemble(db,key,parts[:12])
        start=12+(10 if side else 6)
        assemble(db,key+'Tie',parts[start:start+3])
        v=db[key+'_v']
        _,index=np.unique(np.rint(v*1e6).astype('int64'),axis=0,return_inverse=True)
        t=index.ravel()[db[key+'_t']]
        e=np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])
        _,count=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
        assert np.all(count==2),key
        assert .008<v[:,1].min()<.032,key
        print(key,'closed edges',len(count),'min hem mm',round(v[:,1].min()*1000,2),flush=True)
        if side:
            # Place the east drape. West is mounted the opposite way round.
            for name in ('side_v','sideTie_v'):
                p=db[name]
                db[name]=np.stack([p[:,2],p[:,1],.64-p[:,0]],axis=1)
    for name in ('F01','F02','F03','BedArt','D05'):
        v,t=mesh(name)
        if name=='F03':v=v+[1.686,0,.58]
        if name=='F02':v=v+[0,0,-1.76]
        if name=='D05':
            name='hook'
            v=(v+[1.076,1.116,-1.493])*[1,1,-1]
        db[name+'_v']=v
        db[name+'_t']=t
    cord=[]
    eye(cord)
    assemble(db,'eye',cord)
    return db


if __name__=='__main__':
    if '--' in sys.argv:
        with np.load(sys.argv[-1]) as db:
            check(db)
    else:
        with tempfile.TemporaryDirectory(prefix='R01_cloth_') as folder:
            f=Path(folder)/'samples.npz'
            np.savez(f,**export())
            subprocess.run([sys.argv[1] if len(sys.argv)>1 else 'blender','-b','--factory-startup',
                            '--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',str(f)],check=True)

