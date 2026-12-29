import csv,hashlib,json,sys,re,collections
from pathlib import Path
W=Path(__file__).resolve().parents[1]
def guard():
    if (W.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def need(ok,why):
    if not ok:raise ValueError(why)
def records(f):
    guard()
    with f.open(encoding='utf-8-sig') as r:return list(csv.DictReader(r))
def digest(p):
    guard()
    return hashlib.sha256(p.read_bytes()).hexdigest().lower()
guard()
v=sys.argv[1]
need(re.fullmatch('B05[a-z]',v),'batch')
base=W/'取证'/'B04'/'工程'
pair=W/'取证'/'B05a'/'工程'
folder=W/'取证'/v/'工程'
def external(root,table,fields):
    return collections.Counter(tuple(r[k] for k in fields.split()) for r in records(root/table) if r['room']!='R01')
prop={}
for t,fields in [('EnvironmentTopology.csv','module room mesh level expected imported'),('EnvironmentObjects.csv','layer room state name triangles submeshes importErrorM')]:
    rows=records(folder/t)
    old,new=(external(r,t,fields) for r in [base,folder])
    need(old==new,'outside room changed '+t)
    if 'Topology' in t:
        need(all(r['imported']==r['expected'] for r in rows),'triangle count')
    prop[t]=dict(count=len(rows),outside_r01=sum(new.values()),outside_changes=0)
proof=json.loads((pair/'一致性.json').read_text('utf-8-sig'))
need(proof['ok'],'art comparison')
pin={r['file'].replace('\\','/'):r['sha256'].lower() for r in records(folder/'hashes.csv')}
for id_,layer in proof['layers'].items():
    for ext,val in layer['new'].items():
        name='Env'+id_+'.'+ext
        need(val==pin['Assets/Environment/Models/'+name]==digest(W/'U/Assets/Environment/Models'/name),name)
        if ext=='json':need(val==digest(folder/name),'bad copy')
    need(layer['boxes_equal'] and layer['remove_equal'] and not layer['protected_drift'],id_)
frames=records(folder.parent/'review/review.csv')
stands=[r for r in frames if r['mode']=='standing']
need(len(frames)==171 and len(stands)==20 and len({(r['hour'],r['face'],r['dirt']) for r in stands})==20,'20 states')
need(all(r['grounded']=='True' and r['quality']=='3' and r['fsr']=='False' and r['vfov']=='66' and abs(float(r['footZ'])+15.11)<.001 and abs(float(r['footX']))<.001 for r in stands),'standing')
for r in frames:need((folder.parent/'review'/r['file']).stat().st_size>12500,'missing image')
shaders={k:v for k,v in pin.items() if 'Irradiance' in k or 'Surface.hlsl' in k or k.endswith('.asset')}
print(json.dumps(dict(batch=v,artAudit=digest(pair/'一致性.json'),pins=len(pin),unityImport=prop,review=len(frames),standing=len(stands),standing_ev=sorted(set(r['exposure'] for r in stands)),shaders=shaders,assembly=(folder.parent/'assembly.sha256').read_text().strip()),ensure_ascii=False,indent=2))
guard()
