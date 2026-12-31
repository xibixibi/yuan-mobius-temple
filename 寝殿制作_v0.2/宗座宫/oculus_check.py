"""Offline inspection of the exact packed R01 meshes, without importing a scene.

blender -b --factory-startup --python-exit-code 1 -P oculus_check.py

The triangle test covers parts of the new mesh above 10.07 m, in the local
room frame. Designed joints may interlock. This does not test the player's
render pipeline, visibility of legacy objects, light volumes or frame time.
"""
import json
import struct
from collections import defaultdict
from pathlib import Path

from mathutils.bvhtree import BVHTree
import numpy as np

PALACE = Path(__file__).resolve().parents[1] / "U/Assets/StreamingAssets/Palace"


def read(key):
    with (PALACE / (key+".bytes")).open("rb") as f:
        header, count, slots = struct.unpack("<iii", f.read(12))
        assert header == 0x524D3034
        p = np.fromfile(f,"<f4",count=count*8).reshape(-1,8)[:,:3]
        blocks = []
        for _ in range(slots):
            f.seek(struct.unpack("<i",f.read(4))[0],1)
            size = struct.unpack("<i",f.read(4))[0]
            blocks.append(np.fromfile(f,"<i4",count=size).reshape(-1,3))
        assert f.read(1)==b""
    return p, np.vstack(blocks)


def assembly():
    pos, tris, groups = [], [], []
    offset = 0
    for j,key in enumerate(("VLTAstrarium","VLTCrown","VLTGlass")):
        p, t = read(key)
        t = t[np.max(p[t][:,:,1],axis=1)>10.07]
        print(key,len(t),"triangles in range")
        pos.append(p)
        tris.append(t+offset)
        groups.append(np.full(len(t),j))
        offset += len(p)
    p, ids = np.unique(np.vstack(pos),axis=0,return_inverse=True)
    q = ids.ravel()[np.vstack(tris)]
    return p, q, np.concatenate(groups)


def shells(p,q):
    # Weld the original UV, material and smoothing splits, then recover
    # the solids from mesh connectivity. Only used by this offline check.
    parent = list(range(len(p)))

    def root(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]]
            k=parent[k]
        return k

    for i,j,k in q.tolist():
        i,j,k=root(i),root(j),root(k)
        parent[j]=parent[k]=i
    obj=np.array([root(k) for k in q[:,0].tolist()])
    lo=np.full((len(p),3),np.inf)
    hi=-lo
    np.minimum.at(lo,obj,p[q].min(1))
    np.maximum.at(hi,obj,p[q].max(1))
    return obj, lo, hi


def inspect():
    layout=json.loads((PALACE/"layout.json").read_text("utf8"))
    for key in ("VLTAstrarium","VLTCrown","VLTGlass"):
        item,=[i for i in layout["items"] if i["key"]==key]
        assert item["p"]==[0,13,-8.5] and item["q"]==[0,0,0,1]
        assert item["fixedShell"] and item["unlit"]==(key=="VLTGlass")
    for k in ("CompoundRibs","QuatrefoilTiercerons","RebatedFrames",
              "StellarCartography","OculusDrum","RoseLeadwork","OculusGlass"):
        assert "R01_S_"+k in layout["retire"]
    assert any(f["name"]=="VLTGlass" for f in layout["finishes"])
    p,q,group=assembly()
    obj,lo,hi=shells(p,q)
    tree=BVHTree.FromPolygons(p.tolist(),q.tolist(),all_triangles=True)
    pairs=np.array(tree.overlap(tree))
    f,g=pairs[pairs[:,0]<pairs[:,1]].T
    # Neighbours in a continuous loft share an edge or a corner.
    keep=~(q[f,:,None]==q[g,None,:]).any(axis=(1,2))
    f,g=f[keep],g[keep]
    v=p[q].astype(np.float64)
    n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    n/=np.linalg.norm(n,axis=1)[:,None]
    dot=np.abs(np.sum(n[f]*n[g],axis=1))
    offset=np.abs(((v[f]-v[g,:1])*n[g,None,:]).sum(2)).max(1)
    for label,mask in [
        ("coplanar candidates", (dot>.99995)&(offset<.00008)),
        ("pane intersections", (group[f]==2)|(group[g]==2)),
        ("self intersections",obj[f]==obj[g])
    ]:
        print(label,len(f[mask]))
        assert not np.any(mask),v[f[mask][:3]].mean(1)

    joints=defaultdict(set)
    for a,b in zip(obj[f],obj[g]):
        joints[a].add(b)
        joints[b].add(a)
    vault,crown,glass=[set(obj[group==k]) for k in range(3)]
    size=hi-lo
    drum,=[k for k in crown if size[k,0]>3.]
    came,=[k for k in crown if 2.12<size[k,0]<2.14]
    assert came in joints[drum]
    reached={drum}
    while True:
        reached_next=reached.union(*(joints[k] & crown for k in reached))
        if reached==reached_next:
            break
        reached=reached_next
    assert reached==crown, "unseated crown solid"
    ribs=[k for k in vault if size[k,1]>1.4]
    bosses=[k for k in vault if .35<size[k,1]<.37 and .49<size[k,0]<.56]
    assert len(glass)==105
    assert len(ribs)==8 and set(ribs)<=joints[drum]
    assert len(bosses)==8 and all(len(joints[k])>=3 for k in bosses)
    print("Pressure ring seated on leadwork. Crown solids connected:",len(crown))
    print("Main ribs, bosses, glass panes:",len(ribs),len(bosses),len(glass))


if __name__=="__main__":
    inspect()

