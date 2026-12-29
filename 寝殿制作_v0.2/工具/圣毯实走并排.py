"""Pair only the required morning walk sections on their recorded physics clock."""
from pathlib import Path
import av,numpy as np,csv,json,hashlib
from fractions import Fraction
w=Path(__file__).resolve().parents[1]
a=w/'取证/B06a';b=w/'取证/B06b'
def guard():
 if (w.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def sha(p):
 guard()
 return hashlib.sha256(p.read_bytes()).hexdigest()
guard()
comp=json.loads((b/'工程/版本对照.json').read_text('utf8'))
for tag,root in [('old',a),('new',b)]:
 assert sha(root/'visit/visit.csv')==comp['visit'][tag+'_sha256']
rows=list(csv.DictReader((b/'visit/visit.csv').open(encoding='utf-8-sig')))
pts=[];cuts=[];at=0
for pose in ['Dawn0A','Dawn0B']:
 for route in ['cord','care']:
  sel=[q for q in rows if q['route']==route and q['pose']==pose and q['file'] and (route=='cord' or int(q['tick'])<=168)]
  cuts.append((pose,route,at/60,len(sel)))
  for q in sel:pts.append((q['file'],at+int(q['tick'])-int(sel[0]['tick'])))
  at=pts[-1][1]+6
tb=Fraction(1,60)
def read(p):
 guard()
 with av.open(str(p),'r',format='mjpeg') as source:
  f=next(source.decode(video=0))
  assert (f.width,f.height)==(2560,1600)
  return f.reformat(width=1280,height=800,format='rgb24').to_ndarray()
out=b/'实走左右对照.mp4'
guard()
with out.open('xb') as sink,av.open(sink,'w',format='mp4') as dst:
 s=dst.add_stream('libx264',rate=10)
 s.width=2560;s.height=800;s.pix_fmt='yuv420p'
 s.options={'crf':'15','threads':'2','preset':'veryfast','bf':'0'}
 s.codec_context.time_base=tb;s.time_base=tb
 for name,t in pts:
  f=av.VideoFrame.from_ndarray(np.hstack([read(root/'visit'/name) for root in (a,b)]),format='rgb24').reformat(format='yuv420p')
  f.pts=t;f.time_base=tb
  for packet in s.encode(f):guard();dst.mux(packet)
 for packet in s.encode():guard();dst.mux(packet)
guard()
with av.open(str(out),'r') as v:
 times=[]
 for f in v.decode(video=0):
  guard()
  times.append(f.time)
 assert len(times)==len(pts) and all(abs(t-q[1]/60)<.001 for t,q in zip(times,pts))
 record=dict(left='B06a',right='B06b',cuts=cuts,frames=len(pts),seconds=v.duration/av.time_base,sha256=sha(out),source="physics clock, 60 ticks/s, only sampled views, no interpolation or audio",routes=comp['visit'])
print(record)
guard()
with out.with_suffix('.json').open('x',encoding='utf8') as f:json.dump(dict(**record,source_frames=pts),f,indent=2)
