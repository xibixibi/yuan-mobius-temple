"""Validate integration without losing an error hidden among thousands of normal capture lines."""
import csv,json,argparse,re,hashlib,math
from pathlib import Path
def verify_log(folder):
    import PIL.Image
    log=(folder/'player.log').read_text('utf-8-sig',errors='replace')
    failures=re.findall('(?im)^.*(?:does not support negative scale|Shader error|Exception:|MissingReference|ENV FAIL|failed to create|invalid AABB|is not supported by the GPU|fallback shader|mesh is not readable|non-convex MeshCollider with non-kinematic|has invalid bounds|shader is not supported on this GPU).*$',log)
    assert not failures,(len(failures),failures[:3])
    counts=re.findall(r'ENV PASS (\d+) frames (\d+)x(\d+)',log)
    assert len(counts)==1,'Capture incomplete'
    n,w,h=map(int,counts[0])
    frames=list(folder.glob('*.jpg'))
    assert n==len(frames)>0
    for image in frames:
        with PIL.Image.open(image) as im:
            assert im.size==(w,h)
            im.verify()
    indices=list(folder.glob('environment*.csv'))
    assert len(indices)==1,indices
    with indices[0].open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    assert len(rows)==n and {p.name for p in frames}=={r["file"] for r in rows}
    cams={}
    for r in rows:
        assert (r["quality"],r["fsr"])==("3","0"),r
        assert (int(r["width"]),int(r["height"]))==(w,h)
        key=r["room"],r["view"]
        pose=tuple(r[x] for x in ("eyeX","eyeY","eyeZ","targetX","targetY","targetZ","verticalFov"))
        assert cams.setdefault(key,pose)==pose,key
        assert int(r["stableFrames"])>=4,r
    print(f'PASS {n} player images at {w}x{h}, no rendering or physics errors')
def verify_scene(folder):
    table=folder/'Build'/'EnvironmentObjects.csv'
    with table.open(encoding='utf8') as f:rows=list(csv.DictReader(f))
    metas=sorted((folder/'Assets/Environment/Models').glob('Env*.json'))
    all_layers=[json.loads(p.read_text(encoding='utf8')) for p in metas]
    expected=sum(1 for group in all_layers for item in group["objects"] if not item['lod'])
    assert len(rows)==expected,(len(rows),expected)
    assert all(float(q['importErrorM'])<.035 for q in rows)
    assert all(int(q['submeshes'])>=1 for q in rows)
    for m,l in zip(metas,all_layers):
        assert hashlib.sha256(m.with_suffix('.fbx').read_bytes()).hexdigest()==l['sha256']
    print('PASS',len(metas),'layers',len(rows),'LOD0 renderer placements. Peak error(m)',max(float(q['importErrorM']) for q in rows))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--proof',type=Path)
    ap.add_argument('--project',type=Path)
    a=ap.parse_args()
    if a.proof:verify_log(a.proof)
    if a.project:verify_scene(a.project)
