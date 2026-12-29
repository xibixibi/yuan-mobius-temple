"""Copy unaltered, de-identified first views separately from route and correspondence."""
import csv,hashlib,json,random,re,sys,shutil
from pathlib import Path
from PIL import Image
w=Path(__file__).resolve().parents[1]
def guard():
 if (w.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def check(ok,key):
 if not ok:raise ValueError(key)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
guard()
v=sys.argv[1]
check(re.fullmatch('B06[a-z]',v),'version')
b=w/'取证'/v
r=b/'retreatTurn'
check(b.resolve()==b,'redirect')
report=json.loads((r/'retreat.json').read_text(encoding='utf8'))
src=r/'capture/retreat.csv'
check(report['guide_free'] and report['torch_off'] and report['passed']==4 and report['sha256']==sha(src),'retreat')
rows=list(csv.DictReader(src.open(encoding='utf-8-sig')))
order=[0,1,2,3]
random.SystemRandom().shuffle(order)
out=b/'原位盲图'
items=[]
for n,i in enumerate(order,1):
 guard()
 p=[x for x in rows if int(x['run'])==i]
 flip=next(x for x in p if x['face']!=p[0]['face'])
 first=next(x for x in p if int(x['frame'])>int(flip['frame']) and x['ready']=='True' and x['file'])
 check(first['face']==flip['face'] and first['edge']=='256' and first['source']=='window','recovery')
 settled=next(x for x in p if x['phase']=='observe' and x['fade']=='0' and x['file'])
 end=next(x for x in p if x['phase']=='backTurn')
 for x in [flip,settled]:
  check(x['file'] and x['source']=='window' and not x['hint'] and x['hud']=='False' and x['grounded']=='True' and abs(float(x['forwardY']))<.001 and x['edge'] in ('0','256') and x['hudAlpha']=='0' and int(x['frame'])<int(end['frame']),'standing')
  path=r/'capture'/x['file']
  with Image.open(path) as im:
   check(im.size==(2560,1600) and not im.getexif() and not im.info.get('comment'),'image')
   im.verify()
 items.append(dict(id=n,name=f'{n:02}.jpg',run=i,flip=flip['file'],settled=settled['file'],ready=first['file'],ready_phase=first['phase'],first_ready_after_frames=int(first['frame'])-int(flip['frame']),sha256=sha(r/'capture'/flip['file']),ready_sha256=sha(r/'capture'/first['file'])))
guard()
out.mkdir()
for x in items:
 guard()
 f=out/x['name']
 with f.open('xb') as s:s.write((r/'capture'/x['flip']).read_bytes())
 check(sha(f)==x['sha256'],'copy')
guard()
with (r/'对应表.json').open('x',encoding='utf8') as f:
 json.dump(dict(method='First frame of the new face before backing or turning. First probe-ready frames listed separately.',batch=v,sha256=sha(src),items=items),f,ensure_ascii=False,indent=2)
print('4 unaltered 2560x1600 images. No captions or route references.')
guard()
