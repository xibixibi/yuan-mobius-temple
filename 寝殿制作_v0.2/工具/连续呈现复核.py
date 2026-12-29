"""R01 visible series audit, stdlib only. CLI: VERSION visibleMatrix|visibleStress [--save]."""
from array import array
from bisect import bisect_left, bisect_right, insort
from collections import Counter
from itertools import zip_longest
from pathlib import Path
import argparse, csv, hashlib, heapq, json, math, os, re, struct, zlib

W = Path(__file__).resolve().parents[1]
DX = 'seq qpc_begin qpc_last qpc_stats qpc_end qpc_hz pid hwnd foreground hr_last last_present_count hr_stats present_count present_refresh_count sync_refresh_count sync_qpc_time sync_gpu_time hr_media_qi hr_media media_present_count media_present_refresh_count media_sync_refresh_count media_sync_qpc_time media_sync_gpu_time composition_mode approved_present_duration unity_api swap_effect swap_flags present_flags width height'.split()
TL = 'frame run phase node begin_qpc end_qpc hz'.split()
BEAT = 'wall run phase frame total steady_s current_s qpc dxgi_status'.split()
VIS = 'run frame end_s interval_ms dt phase ready back night dirt hand hand_power environment max_range node move x y z travel grounded rendered_frame camera_begins camera_callbacks backbuffer focused uncloaked contained client_x client_y client_w client_h quality fsr_requested screen_w screen_h camera_w camera_h desktop_w desktop_h urp_render_scale urp_fsr vsync target_fps scaled_w scaled_h unity_frame timing_frame_start cpu_latest_ms gpu_latest_ms draw_calls rendered_triangles batches'.split()
GOAL = ((2.15,-7.7),(2.2,-8.9),(1.5,-10.3),(.3,-11.4),(0.,-12.4))
PH = ('transition','warmup','walk')

def guard():
    try: os.lstat(W.parent/'环境暂停.flag')
    except FileNotFoundError: return
    raise SystemExit('STOP')

def need(condition, why):
    if not condition: raise ValueError(why)

def finite(x):
    v=float(x)
    need(math.isfinite(v),'non-finite value')
    return v

def tags(s):
    items=re.findall(r'\b(\w+)=([^\s]+)',s)
    need(len(items)==len(dict(items)),'duplicate metadata')
    return dict(items)

def short(x):return round(x,6)

def f32(x):
    return struct.unpack('<f',struct.pack('<f',x))[0]

def arrived(x,z,node):
    # Reproduce the Unity Vector2 float32 threshold near a rounded CSV coordinate.
    gx,gz=GOAL[node]
    dx=f32(f32(gx)-f32(x))
    dz=f32(f32(gz)-f32(z))
    return f32(math.sqrt(f32(f32(dx*dx)+f32(dz*dz))))<f32(.09)

class Evidence:
    """Only read named regular inputs. Hash the same bytes used for the audit."""
    def __init__(self,p):
        self.p=p
        self.hashes={}
        self.files={}

    def chunks(self,name,lines):
        guard()
        path=(self.p.parent if name in ('arguments.txt','status.txt','player.log') else self.p)/name
        need(path.is_file() and path.resolve()==path,'missing or redirected '+name)
        item=path.stat()
        self.files[path]=(item.st_size,item.st_mtime_ns,item.st_ino)
        h=hashlib.sha256()
        with path.open('rb') as f:
            i=0
            while True:
                data=f.readline(8192) if lines else f.read(1048576)
                if not data:break
                if not i%1024 or not lines:guard()
                h.update(data)
                if lines:need(data.endswith(b'\n'),'truncated '+name)
                yield data
                i+=1
        self.hashes[name]=h.hexdigest()

    def text(self,name):
        data=bytearray()
        for chunk in self.chunks(name,False):
            data+=chunk
            need(len(data)<=16*1024**2,'oversized '+name)
        return data.decode('utf-8-sig')

    def table(self,name,header,as_dict=False):
        lines=(s.decode('utf-8') for s in self.chunks(name,True))
        reader=csv.reader(lines,strict=True)
        head=next(reader,[])
        if head:head[0]=head[0].lstrip('\ufeff')
        need(head==header,'schema '+name)
        for r in reader:
            if len(r)!=len(header):raise ValueError(f'{name} row {reader.line_num}')
            yield dict(zip(header,r)) if as_dict else r

    def png(self,name):
        data=bytearray()
        for b in self.chunks(name,False):
            data.extend(b)
            need(len(data)<32*1024**2,'PNG size')
        need(data[:8]==b'\x89PNG\r\n\x1a\n' and len(data)>10000,'PNG signature')
        pos=8
        packed=bytearray()
        channels=0
        while pos<len(data):
            guard()
            n,tag=struct.unpack_from('>I4s',data,pos)
            part=data[pos+8:pos+8+n]
            crc,=struct.unpack_from('>I',data,pos+8+n)
            need(crc==zlib.crc32(part,zlib.crc32(tag)),'PNG checksum')
            if tag==b'IHDR':
                w,h,bits,t,c,f,i=struct.unpack('>IIBBBBB',part)
                need(pos==8 and (w,h,bits,c,f,i)==(2560,1600,8,0,0,0) and t in (2,6),'PNG format')
                channels=4 if t==6 else 3
            if tag==b'IDAT':packed+=part
            pos+=12+n
            if tag==b'IEND':break
        need(channels and tag==b'IEND' and n==0 and pos==len(data),'PNG end')
        stride=2560*channels+1
        dec=zlib.decompressobj()
        pixels=dec.decompress(packed,1600*stride+1)
        need(dec.eof and not dec.unused_data and len(pixels)==1600*stride and
             all(x<=4 for x in pixels[::stride]),'PNG scanlines')
        need(sum(len(set(pixels[y*stride+1+channels:(y+1)*stride:channels]))>4
                 for y in range(0,1600,16))>10,'flat screen')
        return hashlib.sha256(pixels).hexdigest()

    def stable(self):
        for path,expected in self.files.items():
            guard()
            s=path.stat()
            need((s.st_size,s.st_mtime_ns,s.st_ino)==expected and path.resolve()==path,
                 'input changed '+path.name)

def stats(ticks,hz,tail=True):
    n=len(ticks)
    if not n:return {'intervals':0}
    total=sum(ticks)
    need(total>0,'zero span')
    r=dict(intervals=n,seconds=short(total/hz),max_ms=short(1000*max(ticks)/hz),
           over_16ms=sum(v*1000>16*hz for v in ticks),over_33ms=sum(v*30>hz for v in ticks),
           over_50ms=sum(v*20>hz for v in ticks),over_100ms=sum(v*10>hz for v in ticks),
           at_least_1s=sum(v>=hz for v in ticks))
    if tail:
        k=(n+99)//100
        worst=sum(sorted(ticks,reverse=True)[:k])
        r.update(fps=short(n*hz/total),slow_n=k,low1=short(k*hz/worst),
                 slow_mean_ms=short(1000*worst/(hz*k)),
                 meets_numeric_targets=(n*hz>=90*total and k*hz>=60*worst))
    return r

def rolling(times,hz):
    """Exact sweep over every membership change. Each interval belongs to its right endpoint."""
    width=60*hz
    if len(times)<2 or times[-1]-times[0]<width:return None
    start=times[0]; finish=times[-1]-width
    left=1
    right=bisect_right(times,start+width)
    live=sorted(times[i]-times[i-1] for i in range(left,right))
    lowest_count=lowest_tail=None
    windows=0
    while True:
        if windows%1024==0:guard()
        windows+=1
        n=len(live)
        k=(n+99)//100
        slow=sum(live[-k:]) if k else 0
        def snapshot():
            return dict(start_qpc=start,end_qpc=start+width,intervals=n,fps=short(n/60),
                        slow_n=k,low1=short(k*hz/slow) if k else None,
                        max_ms=short(1000*live[-1]/hz) if n else None)
        if lowest_count is None or n<lowest_count['intervals']:lowest_count=snapshot()
        if k and (lowest_tail is None or slow*best_k>best_slow*k):
            lowest_tail=snapshot();best_slow,best_k=slow,k
        if start>=finish:break
        start=min(finish,times[left] if left<len(times) else finish,
                  times[right]-width if right<len(times) else finish)
        while left<right and times[left]<=start:
            value=times[left]-times[left-1]
            live.pop(bisect_left(live,value))
            left+=1
        while right<len(times) and times[right]<=start+width:
            insort(live,times[right]-times[right-1])
            right+=1
    return dict(windows_checked=windows,lowest_fps=lowest_count,lowest_low1=lowest_tail,
                basis='All changes in (start,start+60s] membership, whole intervals by end QPC. FPS=count/60.')

def identity(run):
    state=(run//2)%20
    return dict(run=run,cycle=run//40+1,state=state,face='B' if state&2 else 'A',
                hour='night' if state&1 else 'dawn',hand=bool(run&1),dirt=state//4)

def read_frames(src,meta,limit,target,runs):
    hz=meta['hz']; prev_q=meta['start']
    clock=array('q',[prev_q])
    offsets=[]
    progress=src.table('progress.csv',BEAT,True)
    beat=next(progress,None)
    beat_count=0
    next_beat=credit=0.
    segments=[]
    prev=None
    prev_time=0.
    max_error=0.
    lamps=Counter()
    for index,(t,r) in enumerate(zip_longest(src.table('timeline.csv',TL),src.table('visible.csv',VIS,True)),1):
        need(t and r and index<=650000,'frame cardinality')
        frame,run,ph,node,a,b,h=map(int,t)
        def check(ok,reason):
            if not ok:raise ValueError(f'frame {frame} run {run}: {reason}')
        check(a==prev_q<b and h==hz and (frame,run,ph,node)==tuple(int(r[k]) for k in
              ('frame','run','phase','node')),'timeline')
        check(0<=run<runs and ph in (0,1,2) and 0<=node<5,'state index')
        if index==1:
            f0=frame;render0=int(r['rendered_frame'])
            check(0<meta['first_png']<frame and render0>=0,'first capture')
        check(frame==int(r['unity_frame'])==f0+index-1 and int(r['rendered_frame'])==render0+index-1 and
              int(r['camera_begins'])==int(r['camera_callbacks'])==index,'camera continuity')
        check(all(r[k]=='True' for k in ('backbuffer','focused','uncloaked','contained')) and
              all((int(r[k+'_w']),int(r[k+'_h']))==(2560,1600) for k in ('screen','client','camera','scaled')),'foreground')
        int(r['client_x']);int(r['client_y'])
        check([finite(r[k]) for k in ('quality','fsr_requested','urp_render_scale','urp_fsr','vsync','target_fps')]==[3,0,1,0,0,-1],'native profile')
        now,ms,dt,x,y,z,travel,power,radius=[finite(r[k]) for k in
              ('end_s','interval_ms','dt','x','y','z','travel','hand_power','max_range')]
        err=abs((b-a)*1000/hz-ms)
        check(0<now<limit and ms>0 and 0<dt<=1 and err<5 and
              (index==1 or abs((now-prev_time)*1000-ms)<.00001),'clock agreement')
        max_error=max(err,max_error)
        offset=b-round(now*hz)
        if not offsets:offsets=[offset,offset]
        offsets[0]=min(offsets[0],offset);offsets[1]=max(offsets[1],offset)
        check(offsets[1]-offsets[0]<hz*.005,'QPC drift')
        if prev is None or run!=prev['run']:
            check(run==len(segments) and (prev is None or done),'missing or truncated run')
            seg=identity(run)
            seg.update(start_qpc=a,end_qpc=b,walk_start=None,warm_start=None,
                       first_frame=frame,last_frame=frame,metres=0.,airborne=0)
            segments.append(seg)
            route=0.
            arrivals=0;direction=1;goal=0
            reached=now
            warm_since=None
            done=False
            pos=(1.6,-7.)
            prev_ph=-1
        check(not done,'extra frames beyond route target')
        check(r['night']==str(seg['hour']=='night') and r['back']==str(seg['face']=='B') and
              r['hand']==str(seg['hand']) and int(r['dirt'])==seg['dirt'],'state mapping')
        check(r['grounded'] in ('True','False') and r['ready']==str(ph!=0) and
              r['move']==str(ph==2) and (prev_ph!=2 or ph==2),'phase/readiness')
        env=int(r['environment'])
        check(0<=env<=4 and 0<=radius<=5.0001 and power>=0 and (seg['hand'] or power==0)
              and (not (env or power) or radius>0),'light budget')
        lamps[(env,seg['hand'])]+=1
        x=-x if seg['face']=='B' else x
        check(abs(y-13)<.25 and 0<=travel<=2.6*dt+.012 and abs(math.dist(pos,(x,z))-travel)<.001,'step')
        if ph==0:warm_since=None
        elif ph==1:
            if warm_since is None:warm_since=now
            if seg['warm_start'] is None:seg['warm_start']=a
        if ph!=2:
            check(node==0 and math.dist((x,z),(1.6,-7.))<.04,'idle drift')
            check(prev_ph!=1 or warm_before is None or prev_time-warm_before<.550001 or not ground_before,'delayed walk')
        else:
            if prev_ph!=2:
                check(prev_ph==1 and warm_since is not None and prev_time-warm_since>=.549999 and ground_before,'warmup')
                seg['walk_start']=a
            check((not seg['hand'] or power>0) and env>0,'steady light')
            check(node==goal,'route order')
            gap=math.dist((x,z),GOAL[node])
            check(gap<=math.dist(pos,GOAL[node])+.012,'route reversal')
            check(now-reached<=7.001,'blocked route')
            if arrived(x,z,node):
                arrivals+=1;reached=now
                if node==0:direction=1
                if node==4:direction=-1
                goal+=direction
            seg['metres']+=travel
            seg['airborne']+=r['grounded']!='True'
            delta=now-prev_time
            if delta<1:
                credit+=delta;route+=delta
            done=route>=target and arrivals>=5
        if now>=next_beat:
            check(beat is not None and int(beat['dxgi_status'])==2 and
                  tuple(int(beat[k]) for k in ('run','phase','frame','total','qpc'))==(run,ph,frame,index,b)
                  and abs(finite(beat['wall'])-now)<1e-7 and abs(finite(beat['steady_s'])-credit)<1e-6 and
                  abs(finite(beat['current_s'])-route)<1e-6,'heartbeat')
            next_beat=now+2;beat_count+=1;beat=next(progress,None)
        seg.update(end_qpc=b,last_frame=frame,credited_s=short(route),arrivals=arrivals)
        check((b-seg['start_qpc'])/hz<(32.2 if runs==80 else 9.2),'segment timeout')
        if done:check(seg['metres']>5 and arrivals>=5,'short walk')
        clock.append(b)
        pos=(x,z);prev=seg;prev_ph=ph;prev_q=b;prev_time=now
        ground_before=r['grounded']=='True';warm_before=warm_since
    need(len(segments)==runs and done and prev_q==meta['end'] and len(clock)-1==meta['frames'] and
         segments[-1]['last_frame']==meta['last_png'] and beat is None,'unfinished series')
    need(abs(credit-meta['logged_walk'])<.00001 and credit>=target*runs-.00001,'walk credit')
    for seg in segments:seg['metres']=short(seg['metres'])
    return clock,segments,dict(steady_s=short(credit),heartbeats=beat_count,max_interval_difference_ms=short(max_error),
       clock_offset_spread_ms=short(1000*(offsets[1]-offsets[0])/hz),
       environment_hand_histogram={f'{e}+{int(h)}':n for (e,h),n in lamps.items()})

def read_dxgi(src,m,segments):
    """Stream raw polls. Retain only packed integer times, compact fault records and counters."""
    hz,start,end=m['hz'],m['start'],m['end']
    config=None;last_q=last_ref=last_id=0
    matched=None;last_submit=None;before=after=None
    boundary=[{'qpc':q} for q in (start,end)]
    pts=array('q')
    bad=Counter(); hrs={k:Counter() for k in ('last','stats','media_qi','media')}
    repeats=skip=0;times=Counter();histogram=Counter()
    breaks=[];gaps=[];largest=(0,0);prev=0;seen=0;first=None
    starts=[s['start_qpc'] for s in segments]
    def period(q):
        i=max(0,bisect_right(starts,q)-1)
        seg=segments[i]
        return i,'walk' if q>=seg['walk_start'] else 'warmup' if q>=seg['warm_start'] else 'transition'
    for seen,fields in enumerate(src.table('dxgi.csv',DX),1):
        (seq,a,b,c,d,freq,pid,hwnd,focus,hl,last,hs,pc,pr,sr,q,gpu,hq,hm,
         mpc,mpr,msr,mq,mg,composition,duration,api,effect,swap,flags,w,h)=map(int,fields)
        if not (seq==seen and prev<a<=b<=c<=d and
                (freq,pid,hwnd,focus)==(hz,m['pid'],m['hwnd'],1)):
            raise ValueError(f'poll clock/identity/foreground at {seq}')
        cfg=(api,effect,swap,flags,w,h)
        if config is None:
            config=cfg
            need(api in (7,8) and (w,h)==(2560,1600),'swap chain')
            first_poll=a
        need(cfg==config,'chain changed')
        active=d>=start and a<=end
        if prev and prev<end and a>start:
            largest=max(largest,(a-prev,seq))
            times[min(100,round((a-prev)*1000/hz))]+=1
        prev=d
        for k,v in (('last',hl),('stats',hs),('media_qi',hq),('media',hm)):
            if not -2147483648<=v<=2147483647:raise ValueError('HRESULT range')
            hrs[k][v]+=1
        if not hl:
            need(0<=last<2**32 and (last_submit is None or last>=last_submit),'submission regression')
            if active and last_submit is not None and last>last_submit+1:skip+=1
            last_submit=last
            for edge in boundary:
                if b<=edge['qpc']:edge['before']=(b,last)
                elif 'after' not in edge:edge['after']=(b,last)
        elif active:bad['hr_last']+=1
        if hs:
            if active:bad['hr_stats']+=1
            continue
        if not (last_id<=pc<2**32 and last_ref<=sr<2**32 and last_q<=q<=c and
                0<=pr<=sr and (not last_ref or (sr==last_ref)==(q==last_q))):
            raise ValueError(f'incoherent DXGI reference at {seq}')
        last_id,last_ref,last_q=pc,sr,q
        if not(pc and q and sr and pr==sr):
            if active:bad['unpaired_refresh']+=1
            continue
        if matched and pc==matched[1]:
            need((q,sr)==(matched[0],matched[2]),'conflicting PresentCount')
            repeats+=1
            continue
        if matched:
            earlier,old_id,refresh,old_seq=matched
            need(q>earlier and pc>old_id and sr>refresh,'paired QPC not increasing')
            if earlier<end and q>start and pc!=old_id+1:
                run,phase=period(q)
                gaps.append(dict(before=old_id,after=pc,missing=pc-old_id-1,
                       first_qpc=earlier,last_qpc=q,seq_before=old_seq,seq_after=seq,
                       span_ms=short(1000*(q-earlier)/hz),run=run,phase=phase))
                if start<=earlier and q<=end:breaks.append(len(pts))
            elif start<=earlier and q<=end:
                histogram[sr-refresh]+=1
        matched=(q,pc,sr,seq)
        if q<start:before=matched
        elif q>end:
            if after is None:after=matched
        else:
            if not pts:first=matched
            pts.append(q)
            final=matched
    need(seen and first_poll<start<end<prev and (prev-first_poll)/hz<=m['wall_s'] and
         (prev-first_poll)/hz<=2161,'DXGI polling bounds')
    submission=dict(start=boundary[0],end=boundary[1],sample_jumps=skip,
                    basis='GetLastPresentCount at polls, no individual submit timestamps')
    if all('after' in x and 'before' in x and x['before'][1]==x['after'][1] for x in boundary):
        delta=boundary[1]['before'][1]-boundary[0]['before'][1]
        submission.update(counter_delta=delta,rate_hz=short(delta*hz/(end-start)))
    complete=bool(before and after and not bad and not gaps and len(pts)>=2)
    desc=dict(support='COMPLETE' if complete else 'PARTIAL' if len(pts)>1 else 'UNAVAILABLE',
              complete=complete,pairs=len(pts),bracketed=bool(before and after),gaps=gaps,
              missing_identifiers=sum(g['missing'] for g in gaps),refresh_delta_histogram=histogram)
    if len(pts)>1:
        span=pts[-1]-pts[0]
        desc.update(first_id=first[1],last_id=final[1],span_s=span/hz,
                    counter_change_hz=short((final[1]-first[1])*hz/span),
                    observed_changes_hz=short((len(pts)-1)*hz/span),
                    left_trim_ms=short((pts[0]-start)*1000/hz),right_trim_ms=short((end-pts[-1])*1000/hz))
    missing=set(breaks)
    adjacent=array('q',(pts[i]-pts[i-1] for i in range(1,len(pts)) if i not in missing))
    desc['adjacent']=stats(adjacent,hz,complete)
    need(sum(histogram.values())==len(adjacent),'DXGI edge reconciliation')
    return pts,desc,submission,dict(samples=seen,errors_in_window=bad,hresult_counts=hrs,
                duplicate_reads=repeats,max_poll_idle_ms=short(largest[0]*1000/hz),max_gap_ends_at_seq=largest[1],
                rounded_idle_ms_capped_100=times,chain=dict(zip(
                ('unity_api','swap_effect','swap_flags','present_flags','width','height'),config)))

def rank(records,metric='all_phases'):
    usable=[r for r in records if r[metric]['intervals']]
    def get(key,reverse=False):
        if not usable:return None
        row=(max if reverse else min)(usable,key=lambda r:r[metric][key])
        return {k:v for k,v in row.items() if k in ('run','state','cycle','face','hour','dirt','hand',metric)}
    return dict(lowest_fps=get('fps'),lowest_low1=get('low1'),longest=get('max_ms',True))

def summarize(times,segments,hz):
    # Assign once by interval end. This includes edges crossing a switch.
    by_run=[];groups={};states={}
    phases={name:array('q') for name in PH}
    all_ticks=array('q')
    longest=[];slow=0
    for seg in segments:
        guard()
        lo=max(1,bisect_right(times,seg['start_qpc']))
        hi=bisect_right(times,seg['end_qpc'])
        cut=[array('q'),array('q'),array('q')]
        for i in range(lo,hi):
            dt=times[i]-times[i-1]
            ph=2 if times[i]>seg['walk_start'] else 1 if times[i]>seg['warm_start'] else 0
            cut[ph].append(dt)
            if dt*30>hz:slow+=1
            if len(longest)<10 or dt>longest[0][0]:
                heapq.heappush(longest,(dt,times[i-1],times[i],seg['run'],ph))
                if len(longest)>10:heapq.heappop(longest)
        values=cut[0]+cut[1]+cut[2]
        all_ticks.extend(values)
        by_run.append(dict(**identity(seg['run']),all_phases=stats(values,hz),
                           **{name:stats(v,hz) for name,v in zip(PH,cut)}))
        for name,v in zip(PH,cut):phases[name].extend(v)
        for target,key in ((groups,seg['run']%40),(states,seg['state'])):
            block=target.setdefault(key,(array('q'),array('q')))
            block[0].extend(values);block[1].extend(cut[2])
    need(len(all_ticks)==len(times)-1 and sum(all_ticks)==times[-1]-times[0],'interval attribution')
    paired=[];states20=[]
    for target,source in ((paired,groups),(states20,states)):
        for key,(vals,walking) in sorted(source.items()):
            tags=identity(key if source is groups else key*2)
            del tags['cycle'],tags['run']
            if source is states:del tags['hand']
            target.append(dict(**tags,all_phases=stats(vals,hz),walk=stats(walking,hz)))
    return dict(all_phases=stats(all_ticks,hz),**{k:stats(v,hz) for k,v in phases.items()},
                runs=by_run,states20=states20,state_hand40=paired,worst_run=rank(by_run),
                worst_group=rank(paired),worst_state=rank(states20),worst_walking_group=rank(paired,'walk'),
                over_33ms=slow,longest=[dict(ms=short(1000*dt/hz),begin_qpc=a,end_qpc=b,run=r,phase=ph)
                                        for dt,a,b,r,ph in sorted(longest,reverse=True)],
                worst_60s=rolling(times,hz))

def observational(record):
    # Lower-bound and engine-only summaries cannot certify the presentation target.
    if isinstance(record,dict):
        record.pop('meets_numeric_targets',None)
        for child in record.values():observational(child)
    elif isinstance(record,list):
        for child in record:observational(child)
    return record

def audit(version,group):
    guard()
    need(re.fullmatch(r'[BT][0-9]{2}[a-z]?',version) and re.fullmatch(r'visible(?:Matrix|Stress)[A-Za-z0-9]*',group),'batch or group')
    stress=group.startswith('visibleStress')
    protocol,runs,target,limit=('sustained',80,22.65,2140) if stress else ('matrix',40,2.6,231)
    p=W/'取证'/version/group/'capture'
    src=Evidence(p)
    args=src.text('arguments.txt').strip()
    expected=(f'-force-d3d12 -popupwindow -screen-fullscreen 0 -screen-width 2560 -screen-height 1600 '
              f'-logFile "{p.parent / "player.log"}" -bedroomVisible "{p}" '
              f'-r01Stop "{W.parent / "环境暂停.flag"}" -r01Display 1 -r01Series {protocol}')
    need(args==expected,'launch arguments')
    display=tags(src.text('display.txt'))
    status=tags(src.text('status.txt'))
    manifest=src.text('visible.txt')
    info=tags(manifest)
    log=src.text('player.log')
    pid,hwnd,hz,start,end=[int(display[k]) for k in ('pid','hwnd','hz','start','end')]
    wall=finite(status['wall_s'])
    need(min(pid,hwnd,hz)>0 and 0<start<end and
         0<(end-start)/hz<limit and (end-start)/hz<=wall<=(2160 if stress else 246),'elapsed limit')
    need(display['calibration']=='False' and all(display[k]=='0' for k in ('stallStart','stallEnd','stallFrame')),'calibration')
    need(manifest.startswith(protocol.upper()+'_VISIBLE ') and status['protocol']==protocol and
         status['exit']=='0' and int(status['pid'])==int(info['pid'])==pid and int(info['hwnd'])==hwnd and
         info['build']==display['build'] and re.fullmatch('[0-9a-fA-F]{32}',info['build']) and int(info['build'],16) and
         info['batch']=='False' and info['mode'] in ('Windowed','FullScreenWindow') and
         info['api']=='Direct3D12' and int(info['timer_hz'])==hz and int(info['lamps'])>=5,'identity/exit')
    gpu=re.search(r'gpu=(NVIDIA (?:GeForce )?RTX 5070 Laptop GPU)\s*$',manifest.splitlines()[0])
    count=int(info['frames'])
    need(gpu and re.search(r'Renderer:\s*'+re.escape(gpu[1])+r'\b',log) and re.search(r'Version:\s*Direct3D 12\b',log)
         and 0<count==int(info['begins'])==int(info['ends'])<=650000,'GPU or frame counts')
    series=re.findall(r'^R01_SERIES kind=(\w+) runs=(\d+) walk=(\S+)\s*$',log,re.M)
    mark=f'R01_VISIBLE PASS frames={count} callbacks={count} pid={pid}'
    warning='d3d12: failed to query info queue interface (0x80004002).'
    cleaned='\n'.join(x for x in log.splitlines() if x.strip()!=warning)
    need(len(series)==1 and series[0][:2]==(protocol,str(runs)) and log.count('R01_VISIBLE PASS')==1 and
         mark in log.splitlines() and log.index('R01_SERIES')<log.index(mark)<log.rindex('CodeReloadManager destroyed') and
         not re.search(r'exception|fatal|device lost|\bfail(?:ed)?\b|\berror\b|assertion|crash!',cleaned,re.I),'player log')
    need(src.png('first.png')!=src.png('last.png'),'duplicate screen')
    m=dict(pid=pid,hwnd=hwnd,hz=hz,start=start,end=end,frames=count,wall_s=wall,build=display['build'],
           first_png=int(info['first_png_frame']),last_png=int(info['last_png_frame']),logged_walk=finite(series[0][2]))
    clock,segments,proof=read_frames(src,m,limit,target,runs)
    guard()
    pts,present,submission,poll=read_dxgi(src,m,segments)
    guard()
    cpu=observational(summarize(clock,segments,hz))
    if present['complete']:
        present.update(summarize(pts,segments,hz))
        need(present['adjacent']==present['all_phases'],'matched interval reconciliation')
    elif len(pts)>1:
        # No synthetic split and no official Low for a partial observation.
        present['observed_lower_bound']=dict(
          basis='Unsplit elapsed time between observed points. Includes jumps as a single interval. Not certified.',
          **observational(summarize(pts,segments,hz)))
    receiver='MATRIX_ONLY' if not stress else 'SUSTAINED'
    if not present['complete']:receiver+='_INCOMPLETE_DXGI'
    elif stress:
        need(proof['steady_s']>=1800,'steady walking duration')
        receiver+='_NUMERIC_TARGETS_MET' if present['all_phases']['meets_numeric_targets'] else '_BELOW_TARGET'
    src.stable()
    guard()
    return p,dict(kind=protocol.upper()+'_VISIBLE',status=receiver,version=version,group=group,
        **m,seconds=short((end-start)/hz),gpu=gpu[1],route=proof,segments=segments,
        display_reference=[int(display['displayNumerator']),int(display['displayDenominator'])],
        submission=submission,frame_end=cpu,present=present,poll=poll,sha256=src.hashes,
        warnings=[warning] if warning in log else [],
        definitions=[
        'Full span includes all switches, warmup, and stalls. Walking credit excludes intervals >=1s. No screenshot readback inside measured QPC.',
        'DXGI: S_OK, matching present and sync refresh counts and a consistent QPC. No interpolation or attribution of missing counts to dropped frames.',
        'FPS is interval count divided by total time. Low1 uses reciprocal mean of slowest ceil(N/100) intervals. Whole intervals assigned by end QPC, not by frame identity.',
        'Reported refresh ratio and Unity frame ends are not physical scan-out. Foreground status does not rule out occlusion or tearing. Matrix is rehearsal only.'])

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('version')
    cli.add_argument('group')
    cli.add_argument('--save',action='store_true')
    opt=cli.parse_args()
    p,report=audit(opt.version,opt.group)
    data=json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)
    guard()
    if opt.save:
        with (p/'result.json').open('x',encoding='utf8') as stream:
            for i in range(0,len(data),65536):
                guard()
                stream.write(data[i:i+65536])
            guard()
            stream.write('\n')
    guard()
    print(data)

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,TypeError,IndexError,csv.Error,struct.error,zlib.error) as exc:
        raise SystemExit('REJECT '+str(exc))
