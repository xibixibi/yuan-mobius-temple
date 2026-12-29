"""R01 screenshot replay, variable frame timestamps. Encoding never certifies a route."""
from fractions import Fraction
from pathlib import Path
from itertools import groupby
import csv, hashlib, io, json, os, re, sys

W=Path(__file__).resolve().parents[1]
HZ=90000
TB=Fraction(1,HZ)

def guard():
    try: os.lstat(W.parent/'环境暂停.flag')
    except FileNotFoundError: return
    raise SystemExit('STOP')

def require(ok,reason):
    if not ok: raise ValueError(reason)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as source:
        while True:
            guard()
            block=source.read(1024*1024)
            if not block: return h.hexdigest()
            h.update(block)

def read(path):
    guard()
    require(path.resolve()==path,'redirected file')
    return path.read_text(encoding='utf-8-sig')

def table(path):
    src=csv.DictReader(io.StringIO(read(path)),strict=True)
    rows=list(src)
    require(rows and len(set(src.fieldnames))==len(src.fieldnames) and
            all(None not in r and None not in r.values() for r in rows),'invalid CSV')
    return rows

def plan(version,group):
    guard()
    old=version in ('B04c','B04d')
    turn=group=='retreatTurn'
    require((old or re.fullmatch(r'B0[56][a-z][a-z0-9]*',version)) and
            (group in ('entry','entryOriginal','retreat') or (turn and not old)),'version group')
    base=W/'取证'/version
    parent=base/group
    retreat=group=='retreat' or turn
    folder=parent/'capture' if retreat else parent
    require(folder.resolve()==folder,'redirected directory')
    data=folder/('retreat.csv' if retreat else 'entry.csv')
    rows=table(data)
    assembly=read(base/'assembly.sha256').strip()
    require(re.fullmatch('[a-fA-F0-9]{64}',assembly),'assembly')
    rec=dict(batch=version,group=group,csv=digest(data),assembly=assembly,clock_hz=HZ,
             playback='Sparse screenshots held until the next CSV timestamp. No interpolated frames.',
             source='per-run simulation seconds, manual cuts' if retreat else 'entry.csv seconds',
             judgement='Replay only. Encoding success does not verify gameplay.')
    failures=[]
    if retreat:
        checks=table(folder/'retreat_runs.csv')
        log=read(parent/'player.log')
        result=re.findall(r'R01_RETREAT runs=(\d+) frames=(\d+) errors=(\d+) source=(\S+)',log)
        n=4 if turn else 8
        require(len(result)==1 and int(result[0][0])==len(checks)==n,'run/log count')
        runs,shots,errors,source=result[0]
        require([int(c['run']) for c in checks]==list(range(n)),'run identity')
        if not old:
            marker='turnFeet' if turn else 'reference'
            require(f'R01_RETREAT runs={runs} frames={shots} errors={errors} source=window halfStep=True group={marker} ' in log,
                    'mismatched capture group')
        rec['run_count']=n
        rec['run_csv_sha256']=digest(folder/'retreat_runs.csv')
        failures=[c for c in checks if c['pass']!='1' or c['failure']]
        rec.update(source_errors=int(errors),source_log_sha256=digest(parent/'player.log'),
                   recorded_failures=failures,source_log_notes=[s for s in log.splitlines()
                   if 'R01_RETREAT' in s or 'STUDIO FAIL' in s or 'Exception:' in s])
        require({r['source'] for r in rows}=={source},'capture source')
        if version=='B04c':
            require(len(failures)==int(errors)==8 and all('short_S' in r['failure'] for r in failures),
                    'B04c failure evidence missing')
            rec['warning']='失败证据。八次长退均碰盥洗台，short_S。分段重置，非连续穿行。'
        failed=bool(failures or int(errors) or 'STUDIO FAIL' in log or 'Exception:' in log)
        rec['route_status']='FAILED_EVIDENCE' if failed else 'SOURCE_RECORDED_NO_ERRORS'
        clips=[(k,list(part)) for k,part in groupby(rows,lambda r:int(r['run']))]
        require([k for k,_ in clips]==list(range(n)),'run order')
    else:
        rec['session']=read(folder/'session.txt').strip()
        rec['build']=rows[0]['build']
        require(len({r['build'] for r in rows})==1 and rec['build'],'entry build')
        rec['route_status']='ENTRY_OBSERVATION'
        clips=[(0,rows)]
        failed=False
    col='file' if retreat else 'image'
    timeline=[]
    cuts=[]
    offset=0
    for run,part in clips:
        guard()
        times=[Fraction(r['seconds']) for r in part]
        require(times[0]>=0 and all(a<b for a,b in zip(times,times[1:])),'nonmonotonic seconds')
        require(all(int(b['frame'])==int(a['frame'])+1 for a,b in zip(part,part[1:])),'frame gap')
        pics=[(r,t) for r,t in zip(part,times) if r[col]]
        require(pics,'empty segment')
        start=pics[0][1]
        for row,t in pics:
            name=row[col]
            require(re.fullmatch(r'[A-Za-z0-9_-]+\.jpg',name) and (folder/name).resolve()==folder/name,'path')
            pts=offset+round((t-start)*HZ)
            timeline.append(dict(run=run,file=name,frame=int(row['frame']),seconds=row['seconds'],pts=pts))
            if retreat:
                timeline[-1].update(phase=row['phase'],face=row['face'],tick=int(row['tick']))
        # A final screenshot must have a positive sample duration. If CSV stops exactly
        # on it, use one measured terminal step and declare that artificial tail.
        span=round((times[-1]-start)*HZ)
        tail=0
        if offset+span==timeline[-1]['pts']:
            interval=Fraction(part[-1]['dt']) if retreat else times[-1]-times[-2]
            tail=max(1,round(interval*HZ))
        length=span+tail
        cut=dict(run=run,start_s=offset/HZ,length_s=length/HZ,start_pts=offset,duration_pts=length,
                 observed_s=span/HZ,extra_hold_s=tail/HZ,first_seconds=str(pics[0][0]['seconds']),
                 last_seconds=part[-1]['seconds'],first_file=pics[0][0][col],last_file=pics[-1][0][col],
                 images=len(pics),manual_cut=bool(run))
        if retreat:
            require(int(checks[run]['shots'])==len(pics),'per-run shots')
            cut['source_result']=checks[run]
        cuts.append(cut)
        offset+=length
    if retreat: require(int(shots)==len(timeline),'recorded shots')
    names={r['file'] for r in timeline}
    require(len(names)==len(timeline) and names=={p.name for p in folder.glob('*.jpg')},'image set')
    ends=[r['pts'] for r in timeline[1:]]+[offset]
    for row,end in zip(timeline,ends):
        row['duration_pts']=end-row['pts']
        require(row['duration_pts']>0,'time resolution')
    name=version+'_'+group+('_FAILED_EVIDENCE' if failed else '')
    rec.update(cuts=cuts,frames=len(timeline),seconds=offset/HZ,timeline=timeline)
    return folder/(name+'.mp4'),rec

def encode(out,rec):
    import av
    guard()
    manifest=out.with_suffix('.json')
    require(not out.exists() and not manifest.exists(),'preserve existing replay')
    items=rec['timeline']
    def decode(item):
        guard()
        raw=(out.parent/item['file']).read_bytes()
        require(raw.startswith(b'\xff\xd8') and raw.endswith(b'\xff\xd9'),'truncated JPEG')
        item['sha256']=hashlib.sha256(raw).hexdigest()
        with av.open(io.BytesIO(raw),'r',format='mjpeg') as source:
            frames=list(source.decode(video=0))
            require(len(frames)==1 and not frames[0].is_corrupt,'JPEG decode '+item['file'])
            return frames[0]
    # EntryOriginal switches resolution immediately after the first screenshot.
    first=decode(items[0])
    last=decode(items[-1])
    w,h=max((first.width,first.height),(last.width,last.height))
    require(w%2==0 and h%2==0,'even frame size')
    rec.update(width=w,height=h,resize='Same aspect only. Source dimensions recorded for every image.')
    durations={x['pts']:x['duration_pts'] for x in items}
    guard()
    with out.open('xb') as sink,av.open(sink,'w',format='mp4') as dest:
        dest.metadata['title']=out.stem
        dest.metadata['comment']=rec.get('warning',rec['judgement'])
        stream=dest.add_stream('libx264',rate=30)
        stream.width=w
        stream.height=h
        stream.pix_fmt='yuv420p'
        stream.options={'preset':'veryfast','crf':'16','threads':'2','bf':'0'}
        stream.codec_context.max_b_frames=0
        stream.codec_context.time_base=TB
        stream.time_base=TB
        def mux(packets):
            for packet in packets:
                guard()
                require(packet.pts in durations and packet.time_base==TB and packet.pts==packet.dts,'encoder PTS')
                packet.duration=durations[packet.pts]
                dest.mux(packet)
        for i,item in enumerate(items):
            guard()
            f=first if i==0 else last if i==len(items)-1 else decode(item)
            item['source_size']=[f.width,f.height]
            require(f.width*h==f.height*w,'aspect change')
            f=f.reformat(width=w,height=h,format='yuv420p')
            f.pts=item['pts']
            f.time_base=TB
            mux(stream.encode(f))
        mux(stream.encode())
    guard()
    with av.open(str(out),'r') as check:
        require(len(check.streams)==len(check.streams.video)==1,'unexpected streams')
        v=check.streams.video[0]
        require(v.codec_context.name=='h264' and v.start_time==0,'codec or start')
        seen=0
        for f in check.decode(video=0):
            guard()
            require(seen<len(items) and not f.is_corrupt and (f.width,f.height)==(w,h),'decoded frame')
            require(f.pts*f.time_base==items[seen]['pts']*TB,'decoded PTS')
            seen+=1
        require(seen==len(items) and v.duration*v.time_base==
                (items[-1]['pts']+items[-1]['duration_pts'])*TB,'count or duration')
        rec['decoded_frames']=seen
    rec['sha256']=digest(out)
    guard()
    with manifest.open('x',encoding='utf8') as f:
        guard()
        json.dump(rec,f,ensure_ascii=False,indent=2,allow_nan=False)
    guard()
    print(out.name,rec['route_status'],seen,rec['seconds'])
    for c in rec['cuts']:
        print('run',c['run'],'start',c['start_s'],'length',c['length_s'],c.get('source_result',{}).get('failure',''))

if __name__=='__main__':
    guard()
    require(len(sys.argv)==3,'usage: 操作回放.py B04c|B04d|B05a|B05b|B05… entry|entryOriginal|retreat|retreatTurn')
    encode(*plan(*sys.argv[1:]))
