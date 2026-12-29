"""版本 [--turn] [--save]. Validate each window capture independently, including legacy blocked routes."""
import csv, sys, math, json, hashlib
from itertools import groupby
from pathlib import Path
w=Path(__file__).resolve().parents[1]
def guard():
    if (w.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def require(a,e):
    if not a:raise ValueError(e)
guard()
turn='--turn' in sys.argv
folder=w/'取证'/sys.argv[1]/('retreatTurn' if turn else 'retreat')
require(folder.resolve().parent.parent==(w/'取证').resolve(),'folder')
legacy=not turn and folder.parent.name in ('B04c','B04d')
count=4 if turn else 8
group='turnFeet' if turn else 'reference'
def load(name):
    with (folder/'capture'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
rows=load('retreat.csv');runs=load('retreat_runs.csv')
log=(folder/'player.log').read_text('utf-8-sig')
markers=[line.strip() for line in log.splitlines() if line.strip().startswith('R01_RETREAT runs=')]
require(len(markers)==1,'missing or repeated player completion')
half='halfStep=True' in markers[0]
require(len(runs)==count and [int(r['run']) for r in runs]==list(range(count)) and
        [int(k) for k,_ in groupby(rows,key=lambda r:r['run'])]==list(range(count)),'route order')
photos=[r for r in rows if r['file']]
files={f.name for f in (folder/'capture').glob('*.jpg') if f.stat().st_size>0}
require(len(photos)==len(files) and {r['file'] for r in photos}==files and all(
    r['file']==f"r{r['run']}_{r['phase']}_{int(r['tick']):04d}_f{int(r['frame']):06d}.jpg" for r in photos),'photo manifest')
errors=sum(r['pass']!='1' for r in runs)
marker=f'R01_RETREAT runs={count} frames={len(photos)} errors={errors} source=window'
if legacy:
    require(markers[0]==marker+(' halfStep=True' if folder.parent.name=='B04d' else ''),'legacy evidence')
else:
    require(not errors and markers[0]==marker+f' halfStep=True group={group} guide=False torch=False','unclean window or failed runs')
    require(all(r.get('hint')=='' and float(r['hudAlpha'])==0 for r in rows),'prompt or HUD')
def xy(r):
    return float(r['x']),float(r['z'])
def yaw_delta(a,b):
    return (float(b['yaw'])-float(a['yaw'])+180)%360-180
result=[]
for i,m in enumerate(runs):
    guard()
    p=[r for r in rows if int(r['run'])==i]
    need='B' if i%2 else 'A'
    immediate=not turn and bool(i&2)
    night=i>=count//2
    reverse='backTurn' if turn else 'backS'
    phases='spawn arc ring junction approach aim holdE'.split()
    if not immediate:phases.append('observe')
    phases.extend([reverse,'feet' if turn else 'still'])
    if half and not turn:phases.append('recover')
    phases+=['turn','look']+([] if turn else ['retrace'])+['return','ringEnd','finish']
    require([k for k,_ in groupby(p,key=lambda r:r['phase'])]==phases,'phase order')
    require(m['immediate']==str(immediate) and m['startFace']==p[0]['face']==need and
            m['night']==str(night) and m['dirt']==p[0]['dirt'] and int(m['shots'])==sum(bool(r['file']) for r in p),'run metadata')
    require(all(int(r['tick'])==n+1 and r['source']=='window' and r['hud']=='False' and r['dirt']==('4' if night else '0') and r['night']==str(night) and (not r['file'] or float(r['meanY8'])>4) for n,r in enumerate(p)),'state')
    require(all(r['eHeld']==str(r['phase']=='holdE') and r['sHeld']==str(r['phase']==reverse) and float(r['dt'])>0 for r in p),'input phase')
    require(all(int(a['frame'])+1==int(b['frame']) and float(a['seconds'])<float(b['seconds']) for a,b in zip(p,p[1:])),'continuity')
    change=[b for a,b in zip(p,p[1:]) if a['face']!=b['face']]
    require(len(change)==1 and change[0]['eHeld']=='True' and change[0]['face']!=need and int(m['lap1'])==int(m['lap0'])+1 and abs(float(m['maxDrift']))<.001 and float(m['turnError'])<.01,'drift or lap')
    s=[r for r in p if r['sHeld']=='True']
    require(m['firstS']==s[0]['frame'] and m['flipFrame']==change[0]['frame'] and
            all(r['lap']==m['lap0' if r['face']==need else 'lap1'] for r in p),'flip and first S')
    delta=int(s[0]['frame'])-int(change[0]['frame'])
    pre=[r for r in p if r['phase']=='holdE' and r['face']==need]
    require(sum(float(r['dt']) for r in pre+[change[0]])>1.199 and float(m['firstBackM'])>0 and (delta==1)==immediate,'use or retreat')
    contacts=sorted(set(r['hit'] for r in s if r['hit']))
    hints=[r for r in p if r.get('hint','').startswith('向')]
    require(all(r['grounded']=='True' for r in s) and p[-1]['ready']=='True' and float(m['ringGap'])<.055,'return')
    if not legacy:
        station=(float(m['standX']),float(m['standZ']))
        side=1 if need=='A' else -1
        anchor=(5.74119234,-9.451121) if side==1 else (-5.775136,-9.450126)
        require(math.dist(station,anchor)<.01 and max(float(r['flipShift']) for r in p)<.005 and
                all(math.dist(xy(r),station)<.001 for r in p if r['phase'] in ('holdE','observe')),'station moved')
        require(math.dist(xy(p[-1]),(side*2.2,-8.9))<.055 and p[-1]['grounded']=='True' and
                all(side*float(r['x'])>0 for r in p),'physical ring return')
        require(change[0]['file'] and all(any(r['file'] and r['phase']==k for r in p) for k in phases),'missing key image')
        require(all(abs(float(r['eyeY'])-float(r['y'])-1.5)<.01 and
                    math.dist(xy(r),(float(r['eyeX']),float(r['eyeZ'])))<.01 for r in p
                    if r['phase'] in ('holdE','observe',reverse,'feet','still','turn','look')),'eye offset')
        base=pre[-1]
        for r in s:
            a=p[int(r['tick'])-2]
            dx,dz=float(a['x'])-float(r['x']),float(a['z'])-float(r['z'])
            require(dx*float(r['forwardX'])+dz*float(r['forwardZ'])>0,'no backward motion')
            require(abs(float(r['backM'])-((station[0]-float(r['x']))*float(base['forwardX'])+
                    (station[1]-float(r['z']))*float(base['forwardZ'])))<.001,'retreat projection')
            if turn:
                require(0<side*yaw_delta(a,r)<=150*float(r['dt'])+.01,'reverse and turn together')
        require(abs(float(s[-1]['backM'])-float(m['backM']))<.001 and not contacts,'back or contact')
    if turn:
        feet=[r for r in p if r['phase']=='feet']
        require(.10<=float(m['backM'])<=.22 and abs(float(m['sideM']))<=.06,'turn step')
        require(all(math.dist(xy(r),xy(s[-1]))<.001 and r['grounded']=='True' for r in feet) and
                any(r['file'] and float(r['forwardY'])<-.985 for r in feet) and
                all(abs(float(r['forwardY']))<.01 for r in p if r['phase']=='look'),'down and up')
    elif half:
        require(m['pass']=='1' and .25<=float(m['backM'])<=.38 and not contacts and abs(float(m['sideM']))<.012,'half step')
        if legacy:require(hints and all(r['hint'].startswith('向右' if need=='A' else '向左') for r in hints) and not p[-1]['hint'],'direction')
    def photo(phase,last=True):
        candidates=[r for r in p if r['phase']==phase and r['file']]
        return candidates[-1 if last else 0]['file'] if candidates else ''
    result.append(dict(run=i,side=need,dirt=int(p[0]['dirt']),immediate=immediate,delay_frames=delta,
                       first_m=float(m['firstBackM']),back_m=float(m['backM']),lateral_m=float(m['sideM']),
                       contacts=contacts,station_drift=float(m['maxDrift']),shift_max=max(float(r['flipShift']) for r in p),
                       observe=photo('observe'),reverse=photo(reverse),feet=photo('feet'),turn=photo('turn'),return_ring=photo('ringEnd'),
                       reverse_yaw_deg=yaw_delta(pre[-1],s[-1]),reverse_frames=len(s),
                       hint=hints[0]['hint'] if hints else None,after=photo('holdE'),still=photo('still'),look=photo('look'),end=photo('finish'),
                       return_gap=float(m['ringGap']),failure=m['failure']))
report=dict(group=group,legacy=legacy,guide_free=None if legacy else True,torch_off=None if legacy else True,
            short_step=half,frames=len(rows),pictures=len(photos),passed=sum(m['pass']=='1' for m in runs),routes=result,
            sha256=hashlib.sha256((folder/'capture/retreat.csv').read_bytes()).hexdigest())
print(json.dumps(report,ensure_ascii=False))
guard()
if '--save' in sys.argv:
    with (folder/'retreat.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
guard()
