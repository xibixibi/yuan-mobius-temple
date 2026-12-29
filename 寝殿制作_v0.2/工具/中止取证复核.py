"""B06b stopped run only. Never emit a regular sustained result, splice runs or infer per-frame logs."""
import json,hashlib,csv,math
from pathlib import Path
from collections import Counter
from 连续呈现复核 import W,guard,need,Evidence,tags,BEAT,read_dxgi,rolling,stats
guard()
batch=W/'取证/B06b'
p=batch/'visibleStress/capture'
src=Evidence(p)
status=tags(src.text('status.txt'))
args=src.text('arguments.txt').strip()
expected=(f'-force-d3d12 -popupwindow -screen-fullscreen 0 -screen-width 2560 -screen-height 1600 '
          f'-logFile "{p.parent / "player.log"}" -bedroomVisible "{p}" '
          f'-r01Stop "{W.parent / "环境暂停.flag"}" -r01Display 1 -r01Series sustained')
need(args==expected,'arguments')
log=src.text('player.log')
need(status['exit']=='5' and status['pid']=='19528' and status['protocol']=='sustained' and
     'Visible walk stopped or lost focus' in log and 'NVIDIA GeForce RTX 5070 Laptop GPU' in log,'wrong stopped run')
def sha(file):
 guard()
 return hashlib.sha256(file.read_bytes()).hexdigest()
freeze=list(csv.DictReader((batch/'工程/hashes.csv').open(encoding='utf-8-sig')))
source=next(q for q in freeze if q['file'].endswith('BedroomVisible.cs'))
need(sha(W/'U'/source['file'])==source['sha256'].lower(),'unexpected protocol')
absent=[name for name in ('timeline.csv','visible.csv','visible.txt','display.txt','first.png','last.png') if not (p/name).exists()]
need(len(absent)==6,'review available evidence before running')
beats=list(src.table('progress.csv',BEAT,True))
hz=10_000_000
b0=beats[0];b1=beats[-1]
start=int(b0['qpc']);end=int(b1['qpc'])
need(start<end and b0['run']=='0' and b0['total']=='1' and b1['run']=='43','id')
for b in beats:
 need(b['dxgi_status']=='2' and int(b['frame'])-int(b['total'])==101 and 0<=float(b['current_s'])<=22.7,'heartbeat')
for x,y in zip(beats,beats[1:]):
 diff=float(y['wall'])-float(x['wall'])
 need(0<diff and abs(diff-(int(y['qpc'])-int(x['qpc']))/hz)<.01 and int(y['run'])-int(x['run']) in (0,1) and
      int(y['total'])>int(x['total']) and float(x['steady_s'])<=float(y['steady_s'])<=float(x['steady_s'])+diff+1e-5,'clock')
runs=[]
for i in range(int(b1['run'])+1):
 bs=[x for x in beats if int(x['run'])==i];state=(i//2)%20
 lo=float(bs[0]['steady_s'])-float(bs[0]['current_s'])
 hi=float(bs[-1]['steady_s'])
 if i<int(b1['run']):
  nxt=next(x for x in beats if int(x['run'])==i+1)
  hi=float(nxt['steady_s'])-float(nxt['current_s'])
  need(hi-lo>=22.65-1e-6,'short stage')
 need(any(q['phase']=='2' for q in bs),'no steady pulse')
 runs.append(dict(run=i,face='B' if state&2 else 'A',night=bool(state&1),dirt=state//4,hand=bool(i%2),advanced=i<int(b1['run']),
      seconds_by_heartbeat=round(hi-lo,7),first_qpc=int(bs[0]['qpc']),last_qpc=int(bs[-1]['qpc']),pulses=len(bs)))
need(abs(sum(i['seconds_by_heartbeat'] for i in runs)-float(b1['steady_s']))<.0001,'sum')
meta=dict(hz=hz,start=start,end=end,pid=19528,hwnd=95555458,wall_s=float(status['wall_s']))
from 连续呈现复核 import DX
from bisect import bisect_left,bisect_right
times=[];ids=[];dups=[];gaps=[];bad=[];focus=0;previous=None;cfg=None;pre=post=None
last_poll=None;maxidle=0;hrs=Counter();sub0=sub1=None;subjumps=0;lastsub=None;repeats=0
for n,x in enumerate(src.table('dxgi.csv',DX),1):
 seq,aq,bq,cq,dq,freq,pid,hwnd,fg,hl,lc,hs,pc,pr,sr,t,gpu,hq,hm,*rest=map(int,x)
 need(n==seq and aq<=bq<=cq<=dq and (freq,pid,hwnd)==(hz,meta['pid'],meta['hwnd']),'poll order')
 if last_poll is not None:
  need(aq>last_poll,'non-monotonic poll')
  maxidle=max(maxidle,aq-last_poll)
 last_poll=dq
 chain=tuple(rest[-6:])
 if cfg is None:cfg=chain
 need(chain==cfg and cfg[-2:]==(2560,1600),'swap chain')
 focus+=fg!=1
 if hs:hrs[hs]+=1
 if start<=bq<=end and not hl:
  if sub0 is None:sub0=lc
  if lastsub is not None and lc not in (lastsub,lastsub+1):subjumps+=1
  lastsub=sub1=lc
 if hs or not pc or not sr or not t or sr!=pr:
  if dq>=start and aq<=end:bad.append(dict(seq=n,hr_stats=hs,pc=pc,pr=pr,sr=sr))
  continue
 need(t<=cq,'future time')
 if previous:
  a,refresh,qt,j=previous
  if pc==a:
   need((sr,t)==(refresh,qt),'conflicting time')
   repeats+=1
   continue
  need(pc>a and sr>=refresh and t>=qt and ((t==qt)==(sr==refresh)),'incoherent chronology')
  if qt<end and t>start and pc!=a+1:
   gaps.append(dict(before=a,after=pc,seq=n,missing=pc-a-1,start_qpc=qt,end_qpc=t))
  if qt<end and t>=start and qt==t:
   dups.append(dict(before=a,after=pc,refresh=sr,sync_qpc=t,seq_before=j,seq_after=n))
 previous=(pc,sr,t,n)
 if t<start:pre=pc
 elif t>end:
  if post is None:post=pc
 elif times and t==times[-1]:
  ids[-1][-1]=pc
 else:
  times.append(t);ids.append([pc,pc])
need(pre and post and times and focus==0 and not bad and not gaps,'imperfect coverage not handled')
def diagnostic(t):
 d=stats([b-a for a,b in zip(t,t[1:])],hz)
 d.pop('meets_numeric_targets',None)
 return d
def span_stats(s,e):
 i=bisect_left(times,s);j=bisect_right(times,e)
 if j-i<2:return None
 return dict(start_qpc=times[i],end_qpc=times[j-1],unique_changes=diagnostic(times[i:j]),aliases=sum(s<=d['sync_qpc']<=e for d in dups))
for r in runs:
 interval=[int(b['qpc']) for b in beats if int(b['run'])==r['run'] and b['phase']=='2']
 r['pulse_bounded_diagnostic']=span_stats(interval[0],interval[-1])
sub=dict(first_count=sub0,last_count=sub1,counter_jumps=subjumps,basis="First and last polls within the heartbeat range. Not individual submission times.")
polls=dict(samples=n,raw_stats_errors=dict(hrs),within_bounds_unpaired=bad,foreground_false=focus,chain=cfg,duplicates=repeats,max_idle_ms=maxidle/10000)
desc=dict(support='AMBIGUOUS_SHARED_REFRESH',complete=False,first_id=ids[0][0],last_id=ids[-1][-1],
 unique_sync_qpc=len(times),ambiguous=dups,gaps=gaps,missing_identifiers=sum(q['missing'] for q in gaps),
 observed_unique_changes=diagnostic(times),before=pre,after=post,
 caveat='Two or more counter values can refer to the same synchronization. Distinct sync times counted once for this diagnostic only, never as 1:1 Present or full long-run acceptance.')
events=[{'ms':round(1000*(v-u)/hz,6),'start_qpc':u,'end_qpc':v,'heartbeat_runs':[max(int(b['run']) for b in beats if int(b['qpc'])<=u),min(int(b['run']) for b in beats if int(b['qpc'])>=v)]} for u,v in sorted(zip(times,times[1:]),key=lambda z:z[1]-z[0],reverse=True)[:10]]
valid60=rolling(times,hz)
if valid60:
 for key in ('lowest_fps','lowest_low1'):
  q=valid60[key];q['start_s_from_first_heartbeat']=round((q['start_qpc']-start)/hz,6)
  q['end_s_from_first_heartbeat']=round((q['end_qpc']-start)/hz,6)
  q['overlapping_heartbeat_runs']=[r['run'] for r in runs if r['first_qpc']<=q['end_qpc'] and r['last_qpc']>=q['start_qpc']]
src.stable()
out=dict(disposition='INTERRUPTED_M8_NOT_VALIDATED',version='B06b',full_result=False,process=status,missing=absent,
 reason='Common guard: focus loss, Esc, or stop-path. Exact trigger unknown.',script_sha256=sha(Path(__file__)),
 reference_sha256=sha(W/'工具/连续呈现复核.py'),controller_sha256=source['sha256'],file_sha256=src.hashes,
 bounds=meta,beats=len(beats),first=b0,last=b1,max_heartbeat_interval_s=max(float(y['wall'])-float(x['wall']) for x,y in zip(beats,beats[1:])),
 segment_scope='Inferred only from frozen run index, phase 2 pulses and cumulative timers. Not a per-frame hardware proof.',
 runs=runs,polling=polls,submission=sub,observed_range_present=desc,window_60s_observed_only=valid60,
 longest_observed_spans=events,exceptions='Only between the first and last heartbeat. No per-frame transition/walk attribution. Never combine with another session.')
guard()
with (p/'interrupted.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2)
print(out['disposition'],len(beats),polls['samples'],desc['support'],desc['missing_identifiers'],len(desc['gaps']),desc['observed_unique_changes'],valid60)
guard()
