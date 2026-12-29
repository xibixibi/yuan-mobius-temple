"""Reproject a frozen candidate's actual foot positions. No inferred bones or soles."""
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
import csv,json,hashlib,math,sys
w=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(w/'工具/技术审计/E14'))
from audit_steps import Mesh,Patch,surfaces
def guard():
    if (w.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def require(c,why):
    if not c:raise ValueError(why)
guard()
b=w/'取证'/sys.argv[1]
require(b.resolve().parent==(w/'取证').resolve(),'batch')
def table(name):
    with (b/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
pins={r['file'].replace('\\','/'):r['sha256'].lower() for r in table('工程/hashes.csv')}
p='Assets/Environment/Models/Env42'
raw=(w/'U'/(p+'.fbx')).read_bytes()
spec=(b/'工程/Env42.json').read_bytes()
require(hashlib.sha256(spec).hexdigest()==pins[p+'.json'],'json')
require(hashlib.sha256(raw).hexdigest()==pins[p+'.fbx'],'mesh')
require((b/'assembly.sha256').read_text().strip().lower()==next(x for k,x in pins.items() if k.endswith('Assembly-CSharp.dll')),'assembly')
routes={}
def add(label,items,back):
    samples=[]
    for row in items:
        x,s=float(row['x']),float(row['s'])
        if s<=16.5:samples.append((-x if back(row) else x,s))
    require(samples,label)
    routes[label]=samples
add('daily',table('verify/walked.csv'),lambda r:r['face']=='B')
for route in ['study','care','cord','shade']:
    add(route,[r for r in table('visit/visit.csv') if r['route']==route],lambda r:r['pose'].endswith('B'))
for group in ('walkVideo','prayer'):
    add(group,table(group+'/transit.csv'),lambda r:r['back']=='True')
add('cabinet',[r for r in table('access/access_ticks.csv') if r['id']=='52'],lambda r:r['face']=='B')
for name in ('Q06_direct','Q06_via'):
    add(name,[r for r in table('footing/footing_ticks.csv') if r['route']==name and r['phase']=='move' and int(r['node'])>=4],lambda r:r['face']=='B')
spec=json.loads(spec)
result=dict(batch=sys.argv[1],sha256=spec['sha256'],levels={})
for obj in spec['objects']:
    guard()
    tri,near=surfaces(raw,obj,spec['sha256'].lower())
    guard()
    mesh=Mesh([Patch(t) for t in tri])
    @lru_cache(None)
    def covered(p):
        return any(poly.has(p) for poly in mesh.candidates(p,p))
    levels=dict(triangles=obj['tri'],margin=near[0]-1.3)
    for label,pts in routes.items():
        guard()
        missing=[(i,x,s) for i,(x,s) in enumerate(pts) if not covered((x,s))]
        item=dict(inside=len(pts),missing=len(missing),first=missing[:2])
        if label.startswith('Q06'):
            offsets=[(.27*math.cos(i*math.pi/32),.27*math.sin(i*math.pi/32)) for i in range(64)]
            gaps=[]
            for i,(x,s) in enumerate(pts):
                if i%32==0:guard()
                for a,c in offsets:
                    if not covered((x+a,s+c)):gaps.append((i,x+a,s+c))
            item.update(rim=len(pts)*64,rim_gap=len(gaps),first_rim=gaps[:1])
        levels[label]=item
    result['levels'][str(obj['lod'])]=levels
    guard()
print(json.dumps(result))
if '--save' in sys.argv:
    guard()
    with (b/'footing/carpet.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
guard()

