"""Give uncharted wooden members a cutting direction, once, before seating.
Existing intarsia atlases and tagged UV islands must survive reassembly untouched.
No new material slots, triangles or instances. The position buffer is unchanged.
"""
from models import out,struct,np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import os
woods=set('walnut umber pear maple ebony amber lime oak ArtWoodWalnut woodpanel'.split())
def chart(v,idx):
    # Reconnect the split normals of a single board for measurements only.
    ids,local=np.unique(idx,return_inverse=True)
    pos=v[ids,:3]
    _,key=np.unique(pos.round(5),axis=0,return_inverse=True)
    tr=key[local.reshape(-1,3)]
    links=coo_matrix((np.ones(tr.size,'b'),(tr.ravel(),np.roll(tr,-1,1).ravel())))
    count,label=connected_components(links,directed=False)
    part=label[key]
    lo=np.full((count,3),1e5);hi=-lo
    np.minimum.at(lo,part,pos);np.maximum.at(hi,part,pos)
    dims=hi-lo
    # Saw along the longest dimension. Small finials stay on the lathe
    # projection unless they belong to a longer shaft.
    grain=np.argmax(dims,1)[part]
    rank=np.argsort(dims,axis=1)
    # Use a single oblique projection through the sawn stock. Its fibre
    # axis is invariant around the turn, even on a shared bevel vertex.
    across=rank[part,1];through=rank[part,0]
    i=np.arange(len(ids))
    sel=(np.max(dims[part],1)>.071)&(np.min(dims[part],1)>.00012)
    # Keep a whole tri on the same side of the chart sentinel.
    p=lo[part];offset=(p@np.array([1.476,2.1719,1.717]))%1.
    uv=np.stack([16+(pos[i,grain]+.19*pos[i,through])*.65+.52*offset,
                 (pos[i,across]+.842*pos[i,through])*1.17+.35*offset],1)
    v[ids[sel],6:8]=uv[sel]
    return sel.sum()

def finish(k):
    path=out/(k+'.bytes')
    data=bytearray(path.read_bytes())
    _,n,nm=struct.unpack_from('<iii',data)
    v=np.frombuffer(data,'<f4',count=8*n,offset=12).reshape(n,8)
    at=12+32*n
    changed=0
    for _ in range(nm):
        l=struct.unpack_from('<i',data,at)[0];at+=4
        name=data[at:at+l].decode();at+=l
        num=struct.unpack_from('<i',data,at)[0];at+=4
        idx=np.frombuffer(data,'<i4',count=num,offset=at).reshape(-1,3);at+=4*num
        if name not in woods:continue
        q=idx[(v[idx,6]<14).all(1)]
        if q.size:changed+=chart(v,q)
        assert not np.any(np.ptp((v[idx,6]>=14).astype('i1'),axis=1)),(k,name)
    if changed:
        tmp=path.with_suffix('.part')
        tmp.write_bytes(data);os.replace(tmp,path)
    return changed

def finish_room(plan):
    # The furniture bodies and the two wing frames retain their original
    # topology, seats and hand-painted inlays. New carving has authored UVs.
    items={item['key'] for item in plan['items']}
    legacy=[k for k in items if k.startswith('F') and k[1:].isdigit()]
    legacy+=['Cabinet','Leaf0','Leaf1','Fold','Service','PortaL','PortaR','SouthPortal','Ledger']
    total=sum(finish(k) for k in sorted(set(legacy)&items) if k!='F08')
    print('Oriented timber vertices:',total)
