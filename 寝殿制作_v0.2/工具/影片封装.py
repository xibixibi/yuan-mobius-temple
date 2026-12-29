"""Offline R01 film export. Retain real-time source timestamps for the Player routes."""
import av,csv,sys,re,hashlib,json,io
from fractions import Fraction
from pathlib import Path
root=Path(__file__).resolve().parents[2]
def guard():
    if (root/'环境暂停.flag').exists():raise SystemExit('STOP')
def require(expr,desc):
    if not expr: raise ValueError(desc)
guard()
version,group=sys.argv[1:3]
require(re.fullmatch(r'[A-Z]\d\d[a-z]?',version) and group in ('film','walkVideo','prayer','visit','access'),'batch')
folder=Path(__file__).resolve().parents[1]/'取证'/version/group
film=group=='film'
steps=group in ('visit','access')
log=(folder/'player.log').read_text('utf-8-sig')
if steps:
    require(('R01_VISIT routes=16 errors=0' if group=='visit' else 'R01_ACCESS routes=4 errors=0') in log and 'Exception:' not in log,'route capture failed')
else:require(('R01_MOVIE PASS' in log if film else re.search(r'R01_TRANSIT runs=[12] frames=\d+ errors=0',log)) and 'Exception:' not in log,'player')
data=folder/{'visit':'visit.csv','access':'access_frames.csv','film':'film.csv'}.get(group,'transit.csv')
rows=list(csv.DictReader(data.open(encoding='utf-8-sig')))
if film:
    rate=int(rows[0]['fps'])
    require(len(rows)==37*rate and {int(r['shot']) for r in rows}==set(range(10)), 'duration or shots')
    require(all(int(r['frame'])==j and int(r['fps'])==rate and abs(float(r['time'])-6-j/rate)<.001 for j,r in enumerate(rows)),'timecode')
    paths=[(folder/f'f{j:05}.jpg',j) for j in range(len(rows))]
    tb=Fraction(1,rate)
elif steps:
    import itertools
    tickrate=60 if group=='visit' else 50
    key=(lambda x:(x['pose'],x['route'])) if group=='visit' else (lambda x:(x['face'],x['id']))
    tb=Fraction(1,90000);rate=30;paths=[];offset=0;clips=[]
    for pair,clip in itertools.groupby(rows,key):
        images=[r for r in clip if r['file']]
        require(images and all(Path(r['file']).name==r['file'] and r.get('status','ok')=='ok' for r in images),'images')
        clips.append([*pair,offset/90000,len(images)])
        for r in images:
            pts=offset+round(90000*(int(r['tick'])-int(images[0]['tick']))/tickrate)
            paths.append((folder/r['file'],pts))
        offset=paths[-1][1]+round(90000*(6 if group=='visit' else 4)/tickrate)
    require(len(clips)==(16 if group=='visit' else 4),'clips')
else:
    rate=30
    require(all(int(b['frame'])==int(a['frame'])+1 for a,b in zip(rows,rows[1:])),'missed Unity frames')
    photos=[r for r in rows if r['photo']]
    require(all(re.fullmatch(r'walk_\d{6,}\.jpg',r['photo']) for r in photos),'frame path')
    t0=float(photos[0]['seconds'])
    paths=[(folder/r['photo'],round(90000*(float(r['seconds'])-t0))) for r in photos]
    tb=Fraction(1,90000)
require(len(set(p for p,_ in paths))==len(paths)==len(list(folder.glob('*.jpg'))),'frame count')
require(all(b[1]>a[1] for a,b in zip(paths,paths[1:])),'nonmonotonic time')
out=folder/(version+'_'+group+'.mp4')
require(not out.exists(),'preserve output')
def decode(path):
    with av.open(str(path),'r',format='mjpeg') as c:
        return next(c.decode(video=0))
first=decode(paths[0][0])
w,h=first.width,first.height
guard()
with out.open('xb') as sink,av.open(sink,'w',format='mp4') as dest:
    s=dest.add_stream('libx264',rate=rate)
    s.width=w;s.height=h;s.pix_fmt='yuv420p'
    s.options={'preset':'veryfast','crf':'16','threads':'2'}
    s.codec_context.time_base=tb
    s.time_base=tb
    for path,pts in paths:
        guard()
        f=decode(path)
        require((f.width,f.height)==(w,h),'size')
        f=f.reformat(format='yuv420p')
        f.pts=pts;f.time_base=tb
        for packet in s.encode(f):
            guard();dest.mux(packet)
    for packet in s.encode():
        guard();dest.mux(packet)
guard()
with av.open(str(out),'r') as c:
    require(len(c.streams.video)==1 and not c.streams.audio,'streams')
    seen=0
    for f in c.decode(video=0):
        guard()
        require(abs(f.time-float(paths[seen][1]*tb))<.001 and (f.width,f.height)==(w,h),'encoded frame')
        seen+=1
    require(seen==len(paths),'decoded count')
    rec=dict(batch=version,group=group,source='camera rails' if film else 'route physics clock' if steps else 'player wall clock',frames=seen,
        width=w,height=h,seconds=c.duration/av.time_base,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
        csv=hashlib.sha256(data.read_bytes()).hexdigest(),assembly=(folder.parent/'assembly.sha256').read_text().strip())
if steps:rec['cuts']=clips
guard()
with out.with_suffix('.json').open('x',encoding='utf-8') as f:json.dump(rec,f,indent=2)
print(rec)
guard()

