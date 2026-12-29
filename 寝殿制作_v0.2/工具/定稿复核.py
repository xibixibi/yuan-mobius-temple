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
need(re.fullmatch('B06[a-z]',v),'batch')
base=W/'取证'/'B05b'/'工程'
pair=W/'取证'/'T07'/'工程'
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
def hashes(root):
    return {r['file'].replace('\\','/'):r['sha256'].lower() for r in records(root/'hashes.csv')}
pin=hashes(folder)
old=hashes(pair)
before=hashes(base)
changed={k for k in set(pin)|set(old) if pin.get(k)!=old.get(k)}
staged={'Assets/Environment/Models/Env'+i+'.'+ext for i in ('02','09','42','43') for ext in ('json','fbx')}
need(changed==staged|{'Assets/Shaders/EnvironmentSurface.hlsl','Assets/Resources/BedroomBounce.asset','Assets/Resources/VaultRadiance.asset'},sorted(changed))
need(all(pin[k]==before[k] for k in pin if 'ChapelIrradiance' in k),'LD06 drift')
for k in changed:need(pin[k]==digest(W/'U'/k),k)
for k in sorted(staged):
    if not k.endswith('.json'):continue
    path=folder/Path(k).name
    need(pin[k]==digest(path),'copy')
    for field in ['boxes','remove']:
        need(json.loads(path.read_text('utf-8-sig'))[field]==json.loads((base/path.name).read_text('utf-8-sig'))[field],k+field)
frames=records(folder.parent/'review/review.csv')
stands=[r for r in frames if r['mode']=='standing']
need(len(frames)==171 and len(stands)==20 and len({(r['hour'],r['face'],r['dirt']) for r in stands})==20,'20 states')
need(all(r['grounded']=='True' and r['quality']=='3' and r['fsr']=='False' and r['vfov']=='66' and abs(float(r['footZ'])+15.11)<.001 and abs(float(r['footX']))<.001 for r in stands),'standing')
for r in frames:need((folder.parent/'review'/r['file']).stat().st_size>12500,'missing image')
shaders={k:v for k,v in pin.items() if 'Irradiance' in k or 'Surface.hlsl' in k or k.endswith('.asset')}
print(json.dumps(dict(batch=v,changed_from_T07=sorted(changed),preserved_boxes_and_remove=True,baseline='B05b',source_list=digest(folder.parent/'source.csv'),pins=len(pin),unityImport=prop,review=len(frames),standing=len(stands),standing_ev=sorted(set(r['exposure'] for r in stands)),shaders=shaders,assembly=(folder.parent/'assembly.sha256').read_text().strip()),ensure_ascii=False,indent=2))
guard()
