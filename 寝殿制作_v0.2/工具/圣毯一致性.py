"""Compare B06a and B06b, including frozen assets, code, exported player and aligned route records."""
import csv,json,sys,hashlib,math,collections
from pathlib import Path
w=Path(__file__).resolve().parents[1];out=w/'取证/B06b';a=w/'取证/B06a'
def guard():
 if (w.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def table(p):
 guard()
 return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def hashfile(p):
 guard()
 return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(key,path):
 def manifest(p):
  r=table(p/path);m={x[key]:x['sha256'].lower() for x in r}
  assert len(r)==len(m)
  return m
 b,c=manifest(a),manifest(out)
 return dict(before=len(b),after=len(c),changes={k:[b.get(k),c.get(k)] for k in sorted(set(b)|set(c)) if b.get(k)!=c.get(k)})
guard()
r={}
for key,f in [('file','工程/hashes.csv'),('path','工程/player.csv'),('file','source.csv')]:
 r[f]=inventory(key,f)
r['matching_tables']={x:hashfile(a/'工程'/x)==hashfile(out/'工程'/x) for x in ['EnvironmentObjects.csv','EnvironmentTopology.csv','data.sha256','R01Display.dll','R01Display.cpp']}
r['assembly_same']=(a/'assembly.sha256').read_text('utf-8-sig').strip()==(out/'assembly.sha256').read_text('utf-8-sig').strip()
r['assembly']=(out/'assembly.sha256').read_text('utf-8-sig').strip()
print({k:list(v['changes']) for k,v in r.items() if isinstance(v,dict) and 'changes' in v},r['matching_tables'],r['assembly_same'])
assert r['工程/hashes.csv']['before']==130==r['工程/hashes.csv']['after']
assert list(r['工程/hashes.csv']['changes'])==[r'Assets\Shaders\EnvironmentSurface.hlsl']
assert list(r['source.csv']['changes'])==['Unity试走工程/Assets/Shaders/EnvironmentSurface.hlsl']
assert r['assembly_same'] and all(r['matching_tables'].values())
assert hashfile(w/'U/Assets/Shaders/EnvironmentSurface.hlsl')=='7652890f0d06a9fdbe4ad34e5eeac3a14f3f7b3e3f48ed53b56cb4b2310fb3ae'
if '--save' in sys.argv:
 old,new=[table(z/'visit/visit.csv') for z in [a,out]]
 assert len(old)==len(new)==4976
 delta=collections.Counter(k for x,y in zip(old,new) for k in x if x[k]!=y[k])
 print(delta)
 assert set(delta)<={'frame'}
 r['visit']=dict(ticks=len(new),pictures=sum(bool(x['file']) for x in new),differences=delta,old_sha256=hashfile(a/'visit/visit.csv'),new_sha256=hashfile(out/'visit/visit.csv'))
 guard()
 with (out/'工程/版本对照.json').open('x',encoding='utf8') as f:json.dump(r,f,ensure_ascii=False,indent=2)
guard()
