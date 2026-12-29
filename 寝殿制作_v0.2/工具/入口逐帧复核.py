"""Cross-check real interactive Player backbuffer records without implying scanout."""
import csv, json, hashlib, sys, re
from pathlib import Path
w=Path(__file__).resolve().parents[1]
def guard():
    if (w.parent/'环境暂停.flag').exists():raise SystemExit('暂停')
def check(a,detail):
    if not a:raise ValueError(detail)
guard()
batch,run=sys.argv[1:3]
check(re.fullmatch('B[0-9]{2}[a-z]',batch) and re.fullmatch('[a-zA-Z0-9]+',run),'path')
src=w/'取证'/batch/run
session=(src/'session.txt').read_text(encoding='utf-8-sig')
expected='mode=original' in session
info=(src.parent/('original' if expected else 'smoke')/'launch.txt').read_text(encoding='utf-8-sig')
with (src/'entry.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
r=rows[0];build=r['build']
check('build='+build in info and r['frame']=='1','entry build or first frame')
check(all(b['build']==build and int(a['frame'])+1==int(b['frame']) and float(a['seconds'])<float(b['seconds']) for a,b in zip(rows,rows[1:])),'trace continuity')
shots=[a for a in rows if a['image']]
check(shots[0]['frame']=='1' and len(shots)==len(list(src.glob('*.jpg'))),'image records')
for a in shots:
    guard()
    check((src/a['image']).stat().st_size>10000 and a['buffer']=='True' and int(a['lit'])>int(a['samples'])/5>0 and int(a['max'])-int(a['min'])>35,'reject flat frame '+a['image'])
check(r['night']==str(expected) and r['hud']==str(expected) and r['yaw']==('180' if expected else '0') and r['back']=='False' and r['hand']=='False' and r['quality']=='3' and r['dirt']=='0','initial state')
check(abs(float(r['s'])-(7 if expected else 15.11))<0.002 and abs(float(r['x'])-(1.6 if expected else 0))<.002,'first location')
def shot(test):
    a=next((a for a in shots if test(a)),None)
    if a is None:return None
    return {k:a[k] for k in ('frame','seconds','image','s','x','yaw','pitch','hud','locked','ground','ready')}
report=dict(build=build,session=session.strip(),frames=len(rows),photos=len(shots),first=shot(lambda a:True),
    focused=shot(lambda a:a['enabled']==a['focused']==a['locked']=='True'),ground=shot(lambda a:a['ground']=='True'),
    ready=shot(lambda a:a['ready']=='True'),hud=shot(lambda a:a['hKey']=='True'),click=shot(lambda a:a['click']=='True'),
    walk=shot(lambda a:a['walk']=='True' and abs(float(a['s'])-float(r['s']))>.001),
    turned=shot(lambda a:abs(float(a['yaw'])-float(r['yaw']))>(120 if expected else 5)),last={k:rows[-1][k] for k in ('frame','seconds','s','x','yaw','pitch')},
    csv_sha256=hashlib.sha256((src/'entry.csv').read_bytes()).hexdigest())
check(all(report[k] for k in ('first','focused','ground','ready','click','walk','turned')) and (expected or report['hud']),'actions incomplete')
guard()
print(json.dumps(report))
if '--save' in sys.argv:
    with (src/'summary.json').open('x',encoding='utf8') as f:json.dump(report,f,indent=2)
guard()
