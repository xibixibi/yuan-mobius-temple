"""Read-only DXGI / Unity QPC reconciliation. --save exclusively creates capture/result.json."""
import argparse, bisect, csv, hashlib, io, json, math, os, re, statistics
from collections import Counter, namedtuple
from pathlib import Path

W=Path(__file__).resolve().parents[1]
DX='seq qpc_begin qpc_last qpc_stats qpc_end qpc_hz pid hwnd foreground hr_last last_present_count hr_stats present_count present_refresh_count sync_refresh_count sync_qpc_time sync_gpu_time hr_media_qi hr_media media_present_count media_present_refresh_count media_sync_refresh_count media_sync_qpc_time media_sync_gpu_time composition_mode approved_present_duration unity_api swap_effect swap_flags present_flags width height'.split()
TL='frame run phase node begin_qpc end_qpc hz'.split()
Point=namedtuple('Point','t count refresh seq')
def guard():
    try: os.lstat(W.parent/'环境暂停.flag')
    except FileNotFoundError: return
    raise SystemExit('STOP')
def need(ok,why):
    if not ok: raise ValueError(why)
def unique(items):
    obj=dict(items)
    need(len(obj)==len(items),'duplicate keys')
    return obj
def integer(x): return int(x)
def number(x):
    n=float(x)
    need(math.isfinite(n),'nonfinite')
    return n
def tags(text): return unique(re.findall(r'\b(\w+)=([^\s]+)',text))
def metrics(values,low=False):
    if not values: return dict(intervals=0)
    v=sorted(values,reverse=True)
    n=len(v)
    s=math.fsum(v)
    result=dict(intervals=n,seconds=round(s/1000,6),max_ms=round(v[0],5),
                over_33ms=sum(x>1000/30 for x in v),over_50ms=sum(x>50 for x in v),
                over_100ms=sum(x>100 for x in v))
    if low:
        k=(n+99)//100
        result.update(slow_n=k,low1=round(1000*k/math.fsum(v[:k]),3))
    return result

def audit(version,group):
    guard()
    need(re.fullmatch(r'[BT][0-9]+[A-Za-z0-9_-]*',version) and re.fullmatch(r'visible[A-Za-z0-9_-]*',group),'batch')
    p=W/'取证'/version/group/'capture'
    need(p.resolve()==p,'redirected capture')
    hashes={}
    def raw(name):
        guard()
        path=(p.parent if name in ('status.txt','arguments.txt','player.log') else p)/name
        need(path.resolve()==path and path.is_file(),'missing or redirected '+name)
        b=path.read_bytes()
        hashes[name]=hashlib.sha256(b).hexdigest()
        return b
    def text(name): return raw(name).decode('utf-8-sig')
    def table(name,fields=None):
        c=csv.DictReader(io.StringIO(text(name)),strict=True)
        need(c.fieldnames and len(set(c.fieldnames))==len(c.fieldnames) and
             (fields is None or c.fieldnames==fields),'schema '+name)
        for i,row in enumerate(c):
            if not i%256:guard()
            need(None not in row and None not in row.values(),'malformed '+name)
            yield row
    short=json.loads(text('short.json'),object_pairs_hook=unique,parse_constant=number)
    display=tags(text('display.txt'))
    status=tags(text('status.txt'))
    info=tags(text('visible.txt'))
    pid,hwnd,hz,start,end=[int(display[k]) for k in ('pid','hwnd','hz','start','end')]
    def ms(t):return round(t*1000/hz,6)
    need(0<start<end and min(pid,hwnd,hz)>0 and int(info['timer_hz'])==hz,'timing header')
    need(display['calibration']==status['calibration'] in ('True','False'),'calibration flags')
    cal=display['calibration']=='True'
    args=text('arguments.txt').strip()
    need(args.count('-r01Display 1')==1 and args.count('-r01Calibration')==int(cal) and
         ('-r01Calibration 1' in args)==cal and '-force-d3d12' in args and
         '-batchmode' not in args and '-nographics' not in args and
         f'-bedroomVisible "{p}"' in args,'launch arguments')
    need(status['exit']=='0' and int(status['pid'])==pid and
         0<(end-start)/hz<=number(status['wall_s'])<=75,'exit or wall clock')
    need(short['kind']=='SHORT_VISIBLE' and short['pid']==int(info['pid'])==pid and
         short['hwnd']==int(info['hwnd'])==hwnd and info['batch']=='False' and
         info['mode']==short['mode'] in ('Windowed','FullScreenWindow') and
         short['build']==display['build']==info['build'] and re.fullmatch('[a-fA-F0-9]{32}',info['build']) and
         info['api']==short['api']=='Direct3D12' and '5070 Laptop' in short['gpu'],'capture identity')
    log=text('player.log')
    timeline=[{k:int(v) for k,v in r.items()} for r in table('timeline.csv',TL)]
    vis=list(table('visible.csv'))
    n=len(vis)
    need(n==len(timeline)==int(info['frames'])==int(info['begins'])==int(info['ends'])>0,'frame totals')
    need(f'R01_VISIBLE PASS frames={n} callbacks={n} pid={pid}' in log.splitlines() and
         log.count('R01_VISIBLE PASS')==1 and 'CodeReloadManager destroyed' in log and
         not re.search(r'STUDIO FAIL|Exception:|device lost|fatal',log,re.I),'player log')
    for name in ('first.png','last.png'):raw(name)
    need(all(hashes[k]==short['sha256'][k] for k in ('first.png','last.png','player.log','visible.csv','visible.txt'))
         and hashes['visible.csv']==short['source'],'short.json hashes')
    need(0<int(info['first_png_frame'])<timeline[0]['frame'] and int(info['last_png_frame'])==timeline[-1]['frame'],'screen evidence')
    origin=[]
    prev=start
    intervals=[]
    for i,(t,v) in enumerate(zip(timeline,vis)):
        if not i%256:guard()
        need(t['hz']==hz and t['begin_qpc']==prev<t['end_qpc'] and
             all(t[k]==int(v[k]) for k in ('frame','run','phase','node')),'timeline joins')
        prev=t['end_qpc']
        need(t['frame']==timeline[0]['frame']+i==int(v['unity_frame']) and
             int(v['rendered_frame'])==int(vis[0]['rendered_frame'])+i and
             int(v['camera_callbacks'])==int(v['camera_begins'])==i+1,'camera sequence')
        need(all(v[k]=='True' for k in ('focused','contained','uncloaked','backbuffer')) and
             all((int(v[k+'_w']),int(v[k+'_h']))==(2560,1600) for k in ('camera','client','scaled','screen')) and
             [number(v[k]) for k in ('quality','vsync','target_fps','urp_render_scale','fsr_requested','urp_fsr')]==[3,0,-1,1,0,0],'front/native')
        need(t['phase'] in (0,1,2) and v['ready']==str(t['phase']!=0) and v['move']==str(t['phase']==2) and
             0<=t['run']<8 and 0<=t['node']<=4 and (not i or t['run'] in (timeline[i-1]['run'],timeline[i-1]['run']+1)),'phase')
        origin.append(prev-round(number(v['end_s'])*hz))
        delta=number(v['interval_ms'])
        need(delta>0 and abs(delta-ms(prev-t['begin_qpc']))<(.5 if i==0 else .1),'wall mismatch')
        if i:need(abs((number(v['end_s'])-number(vis[i-1]['end_s']))*1000-delta)<.001,'clock gap')
        intervals.append(delta)
    need(prev==end and ms(max(origin)-min(origin))<.1,'timeline bounds or QPC drift')
    cpu={}
    for phase,name in ((None,'all_phases'),(0,'transition'),(1,'warmup'),(2,'walk')):
        indices=[i for i,t in enumerate(timeline) if phase is None or t['phase']==phase]
        values=[intervals[i] for i in indices]
        ref=short[name]
        need(values and len(values)==ref['frames'] and abs(math.fsum(values)/1000-ref['seconds'])<.00001 and
             abs(max(values)-ref['max_ms'])<.006 and abs(1000*len(values)/math.fsum(values)-ref['fps'])<.006,'phase totals '+name)
        cpu[name]=dict(**metrics(values),max_frame=timeline[max(indices,key=intervals.__getitem__)]['frame'])
        if not cal:cpu[name]['fps']=ref['fps']
    need({t['run'] for t in timeline if t['phase']==2}==set(range(8)),'incomplete walk')

    rows=[]
    hresults={k:Counter() for k in ('hr_last','hr_stats','hr_media_qi','hr_media')}
    config=None
    submit=[]
    refs={}
    points=[]
    excluded=Counter()
    faults=Counter()
    last_sync=last_q=last_pc=0
    for i,fields in enumerate(table('dxgi.csv',DX),1):
        r={k:int(x) for k,x in fields.items()}
        a,b,c,d=[r[k] for k in ('qpc_begin','qpc_last','qpc_stats','qpc_end')]
        need(r['seq']==i and (not rows or rows[-1]['qpc_end']<a) and 0<a<=b<=c<=d,'poll order')
        need((r['qpc_hz'],r['pid'],r['hwnd'],r['foreground'])==(hz,pid,hwnd,1),'poll identity or focus')
        cfg={k:r[k] for k in ('width','height','unity_api','swap_effect','swap_flags','present_flags')}
        if not config:config=cfg
        need(config==cfg and (cfg['width'],cfg['height'])==(2560,1600) and cfg['unity_api'] in (7,8),'chain changed')
        rows.append(r)
        active=a<=end and d>=start
        for k in hresults:
            hresults[k][r[k]]+=1
            need(-2**31<=r[k]<2**31,'HRESULT')
        if not r['hr_last']:
            count=r['last_present_count']
            need(not submit or count>=submit[-1][1],'submission regression')
            submit.append((b,count))
        elif active:faults['hr_last']+=1
        if r['hr_stats']:
            if active:faults['hr_stats']+=1
            continue
        pc,pr,sr,q=[r[k] for k in ('present_count','present_refresh_count','sync_refresh_count','sync_qpc_time')]
        need(pc>=last_pc and sr>=last_sync and last_q<=q<=c and 0<=pr<=sr,'stats regression or future QPC')
        if sr in refs:need(refs[sr]==q,'conflicting refresh QPC')
        if sr>last_sync and last_sync:need(q>last_q,'nonadvancing reference QPC')
        refs[sr]=q
        last_sync,last_q,last_pc=sr,q,pc
        if not (pc and q and pr==sr and sr):
            excluded['unpaired_refresh']+=1
            if active:faults['unpaired_refresh']+=1
            continue
        if points and pc==points[-1].count:
            need((q,pr)==(points[-1].t,points[-1].refresh),'conflicting PresentCount')
            excluded['duplicates']+=1
            continue
        need(not points or (pc>points[-1].count and q>points[-1].t and sr>points[-1].refresh),'nonmonotonic paired points')
        points.append(Point(q,pc,sr,i))
    need(rows and rows[0]['qpc_begin']<start<end<rows[-1]['qpc_end'] and
         rows[-1]['qpc_end']-rows[0]['qpc_begin']<=number(status['wall_s'])*hz,'poll bounds')
    poll=[(b['qpc_begin']-a['qpc_begin'],a['seq'],b['seq']) for a,b in zip(rows,rows[1:])
          if b['qpc_begin']>=start and a['qpc_begin']<=end]
    worst=max(poll)
    def at(q):
        i=bisect.bisect_left(frame_ends,q)
        t=timeline[min(i,n-1)]
        return dict(frame=t['frame'],run=t['run'],phase=t['phase'])
    frame_ends=[t['end_qpc'] for t in timeline]
    def boundary(q):
        i=bisect.bisect_right(submit,(q,math.inf))
        if not (0<i<len(submit)):return None
        return dict(before=submit[i-1],after=submit[i],exact_counter=submit[i-1][1]==submit[i][1])
    left,right=boundary(start),boundary(end)
    submission=dict(start=left,end=right,basis='GetLastPresentCount polls, not timestamps of Present calls',
                    sample_jumps=sum(b[1]>a[1]+1 for a,b in zip(submit,submit[1:]) if start<=b[0]<=end))
    if left and right and left['exact_counter'] and right['exact_counter']:
        delta=right['before'][1]-left['before'][1]
        submission.update(counter_delta=delta,rate_hz=round(delta*hz/(end-start),4))
    rec=dict(kind='DXGI_CALIBRATION_ONLY' if cal else 'DXGI_SHORT',calibration=cal,
             batch=version,group=group,build=display['build'],pid=pid,hwnd=hwnd,hz=hz,
             start=start,end=end,seconds=(end-start)/hz,chain=config,submission=submission,
             refresh_reference=dict(numerator=int(display['displayNumerator']),denominator=int(display['displayDenominator']),
                  note='Reported ratio only. SyncRefreshCount and SyncQPCTime form a reference, not a frame by themselves.'),
             poll=dict(samples=len(rows),max_gap_ms=ms(worst[0]),gap_seqs=worst[1:],
                       median_gap_ms=ms(statistics.median(t[0] for t in poll)),hresults=hresults,
                       excluded=excluded,window_faults=faults),
             frame_end=cpu,qpc_offset_spread_ms=ms(max(origin)-min(origin)),sha256=hashes,
             limits='Matched DXGI statistics only. No interpolation, drop attribution, physical scan-out, tear or occlusion verification. Phase by QPC overlap, not frame identity.')
    chosen=[t for t in points if start<=t.t<=end]
    edges=[]
    gaps=[]
    for a,b in zip(points,points[1:]):
        if b.t<start or a.t>end:continue
        if b.count!=a.count+1:
            gaps.append(dict(before=a._asdict(),after=b._asdict(),unobserved_ids=b.count-a.count-1,
                             blind_span_ms=ms(b.t-a.t),overlap=at(b.t)))
        elif a.t>=start and b.t<=end:
            edges.append((a,b))
    bracket=bool(points and points[0].t<start and points[-1].t>end)
    complete=bool(bracket and not gaps and not faults and edges and len(edges)==len(chosen)-1)
    def describe(pair):
        a,b=pair
        return dict(before=a._asdict(),after=b._asdict(),ms=ms(b.t-a.t),
                    refresh_delta=b.refresh-a.refresh,overlap=at(b.t))
    def duration(pair):return pair[1].t-pair[0].t
    high=sorted(edges,key=duration,reverse=True)
    present=dict(support='COMPLETE' if complete else 'PARTIAL' if edges else 'NO_MATCHED_INTERVALS',
                 pairs=len(chosen),bracketed=bracket,gaps=gaps,complete=complete,
                 refresh_delta_histogram=Counter(b.refresh-a.refresh for a,b in edges),
                 rounded_ms_histogram=Counter(round(ms(duration(pair))) for pair in edges),
                 longest=[describe(pair) for pair in high[:5]],
                 adjacent=metrics([ms(duration(pair)) for pair in edges],complete and not cal))
    if len(chosen)>1:
        a,b=chosen[0],chosen[-1]
        span=(b.t-a.t)/hz
        present.update(first=a._asdict(),last=b._asdict(),span_s=span,
                       counter_change_hz=round((b.count-a.count)/span,4),
                       observed_changes_hz=round((len(chosen)-1)/span,4),
                       left_trim_ms=ms(a.t-start),right_trim_ms=ms(end-b.t))
    phases={}
    for ph,label in enumerate(('transition','warmup','walk')):
        spans=[(a,b) for a,b in edges if at(a.t)['phase']==at(b.t)['phase']==ph and at(a.t)['run']==at(b.t)['run']]
        phases[label]=metrics([ms(b.t-a.t) for a,b in spans])
    present['within_phase']=phases
    present['cross_phase_intervals']=len(edges)-sum(x['intervals'] for x in phases.values())
    rec['present']=present
    ss,se,sf=[int(display[k]) for k in ('stallStart','stallEnd','stallFrame')]
    if cal:
        j=sf-timeline[0]['frame']
        need(0<j<n-1 and timeline[j]['begin_qpc']<=ss<se<=timeline[j]['end_qpc'] and
             119<=ms(se-ss)<=250,'calibration injection or frame alignment')
        stall=dict(frame=sf,requested_ms=120,start_qpc=ss,end_qpc=se,actual_ms=ms(se-ss),
                   measured_minus_requested_ms=ms(se-ss)-120,
                   frame_end_ms=[round(x,5) for x in intervals[j-1:j+2]],
                   submit_at_start=boundary(ss),submit_at_end=boundary(se),aligned=False)
        candidates=[pair for pair in edges if pair[0].t<se and pair[1].t>ss]
        if candidates:
            pair=max(candidates,key=duration)
            a,b=pair
            k=edges.index(pair)
            stall.update(interval=describe(pair),start_offset_ms=ms(a.t-ss),end_offset_ms=ms(b.t-se),
                         dxgi_minus_injection_ms=ms(duration(pair)-(se-ss)),
                         neighbor_ms=[ms(duration(x)) for x in edges[max(0,k-1):k+2]],
                         aligned=abs(ms(a.t-ss))<30 and abs(ms(b.t-se))<30)
        rec['injection']=stall
    else:need((ss,se,sf)==(0,0,0),'unexpected calibration')
    guard()
    return p,rec

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('group')
    parser.add_argument('--save',action='store_true')
    opt=parser.parse_args()
    path,record=audit(opt.version,opt.group)
    data=json.dumps(record,ensure_ascii=False,allow_nan=False,indent=2)
    guard()
    if opt.save:
        with (path/'result.json').open('x',encoding='utf8') as f:
            guard()
            f.write(data+'\n')
    guard()
    print(data)

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,IndexError,TypeError,csv.Error) as exc:
        raise SystemExit('REJECT '+str(exc))