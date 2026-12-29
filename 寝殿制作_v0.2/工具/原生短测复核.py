"""Strict short RT telemetry check. No presentation or duration certification."""
from pathlib import Path
import json,csv,math,sys,hashlib
w=Path(__file__).resolve().parents[1]
def guard():
    if (w.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def need(ok,why):
    if not ok:raise ValueError(why)
guard()
batch=w/'取证'/sys.argv[1]
need(batch.resolve().parent==(w/'取证').resolve(),'batch')
p=batch/'native'/'capture'
info=(p/'native.txt').read_text('utf8')
log=(p.parent/'player.log').read_text('utf8')
rows=list(csv.DictReader((p/'native.csv').open(encoding='utf-8-sig')))
need('RTX 5070 Laptop' in info and 'RT=2560x1600' in info and 'batch=True' in info and 'api=Direct3D12' in info and ('R01_NATIVE PASS frames='+str(len(rows))) in log,'short device/capture evidence')
need((p/'last.jpg').stat().st_size>10000,'empty final frame')
need(len(rows[0])==45 and {int(x['run']) for x in rows}==set(range(8)),'modes')
for i,r in enumerate(rows):
    run=int(r['run'])
    need(float(r['interval_ms'])>0 and math.isfinite(float(r['interval_ms'])),'clock')
    if i:
        prev=rows[i-1]
        need(int(prev['frame'])+1==int(r['frame']) and abs((float(r['end_s'])-float(prev['end_s']))*1000-float(r['interval_ms']))<.001,'frame/clock continuity')
    need(all(int(r[c])==2560 for c in ('screen_w','camera_w','scaled_w')) and all(int(r[c])==1600 for c in ('screen_h','camera_h','scaled_h')),'resolution')
    need(int(r['quality'])==3 and float(r['urp_render_scale'])==1 and int(r['target_fps'])==-1 and all(int(r[c])==0 for c in ('vsync','fsr_requested','urp_fsr')),'pipeline')
    need(r['frame']==r['unity_frame'] and int(r['submits'])==i+1 and int(r['camera_callbacks'])>=i+1,'render count')
    need(int(r['environment'])<=4 and float(r['max_range'])<=5.0001 and r['hand']==str(run>=4) and r['back']==str(bool(run&2)) and r['night']==str(bool(run&1)) and int(r['dirt'])==(4 if run>=4 else 0),'state')
    if r['phase']=='2':
        need(r['move']=='True' and r['ready']=='True' and int(r['environment'])==4 and (float(r['hand_power'])>0)==(run>=4),'invalid walk')
        need(0<=float(r['travel'])<=2.6*float(r['dt'])+.012,'movement discontinuity')
def stats(sub):
    times=sorted((float(r['interval_ms']) for r in sub),reverse=True)
    n=len(times);k=math.ceil(n/100)
    return dict(frames=n,seconds=round(sum(times)/1000,5),fps=round(1000*n/sum(times),2),low1=round(1000*k/sum(times[:k]),2),max_ms=round(times[0],2))
walk=[r for r in rows if r['phase']=='2']
states=[]
for run in range(8):
    sub=[r for r in walk if int(r['run'])==run]
    keys=[int(r['node']) for r in sub]
    need(keys==sorted(keys) and set(keys)==set(range(5)) and sum(float(r['travel']) for r in sub)>5,'failed route')
    states.append(dict(run=run,face='B' if run&2 else 'A',hour='night' if run&1 else 'dawn',dirt=4 if run>=4 else 0,hand=run>=4,**stats(sub)))
rec=dict(kind='SHORT_RT_ONLY',basis='CPU wall intervals ending on URP request returns, phase 2 only, no display-present measurement',walk=stats(walk),all_phases=stats(rows),states=states,source=hashlib.sha256((p/'native.csv').read_bytes()).hexdigest())
guard()
print(json.dumps(rec,indent=2))
if '--save' in sys.argv:
    guard()
    with (p/'short.json').open('x',encoding='utf8') as f:json.dump(rec,f,indent=2)
guard()

