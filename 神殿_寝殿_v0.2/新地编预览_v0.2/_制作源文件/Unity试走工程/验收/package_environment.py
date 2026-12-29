"""Collate original player images. No web server or browser file access switch needed."""
from pathlib import Path
from collections import defaultdict
import json,csv,shutil,itertools,argparse
from PIL import Image
from verify_environment import verify_log

U=Path(__file__).resolve().parents[1]
rooms=[f'R{n:02}' for n in range(1,16)]
states=list(itertools.product(rooms,('Dawn','Night'),'AB',range(5)))
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def put(f,g):
    assert f.is_file() and f.stat().st_size>0, f
    g.parent.mkdir(exist_ok=True,parents=True)
    if f.resolve()!=g.resolve():
        if g.exists(): raise FileExistsError(str(g))
        shutil.copy2(f,g)

def image(f,wh=None):
    with Image.open(f) as a:
        if wh: assert a.size==wh, (f,a.size)
        assert a.mode=='RGB',f
        a.verify()

def main(s):
    out=s.dest.resolve()
    out.mkdir(exist_ok=True,parents=True)
    for r,h,f,d in states:
        name=f'{r}_{h}_{f}_D{d}_Q3.jpg'
        for base,folder in [(s.old,'重制前'),(s.new,'高清实机')]:
            pic=base/name
            image(pic,(2560,1600))
            put(pic,out/folder/name)
    for i,r in enumerate(rooms):
        hour='Dawn' if i<6 else 'Night'
        t=s.new/'索引'/f'{r}_{hour}_A_D0_Q3.jpg'
        image(t)
        put(t,out/'缩略'/f'{r[1:]}.jpg')
    album={'titles':{}}
    if s.anchors:
        for row in readcsv(s.anchors):
            album['titles'][row['room']+row['view']]=row['title']
    seen=set()
    cams={}
    for kind,folder,data in [('close','细部',s.close),('clay','灰模',s.clay),('detail','专项',s.detail),('detail','变体',s.layers)]:
        images=album.setdefault(kind,[])
        for i,src in enumerate(data):
            verify_log(src)
            rows=readcsv(next(src.glob('environment*.csv')))
            for r in rows:
                room=r['room']; view=r['view']
                assert room in rooms
                assert (r['gray']=='1')==(kind=='clay')
                assert (room,r['hour'],r['face'],int(r['dirt'])) in states
                fn=r['file']; assert Path(fn).name==fn
                sec=r.get('captureSeconds')
                key=(kind,room,view,r['hour'],r['face'],r['dirt'],sec)
                assert key not in seen,key
                seen.add(key)
                pose=[r[x] for x in ('eyeX','eyeY','eyeZ','targetX','targetY','targetZ','verticalFov')]
                assert cams.setdefault((room,view),pose)==pose,key
                rel=Path(folder)/fn
                put(src/fn,out/rel)
                item=dict(room=room,view=view,hour=r['hour'],face=r['face'],dirt=int(r['dirt']),w=int(r['width']),h=int(r['height']),file=rel.as_posix())
                if sec is not None:item['t']=float(sec)
                images.append(item)
            for f in list(src.glob('environment*.csv'))+[src/'player.log']:
                put(f,out/'验收'/'镜头'/folder/str(i+1)/f.name)
    assert {(r[1:]) for r in seen if r[0]=='close'}=={(r[1:]) for r in seen if r[0]=='clay'}
    if not s.sample:
        for r in rooms:
            assert sum(q['room']==r for q in album['close'])>=9,r
            for t in (4,5.5):
                rows=[q for q in album['detail'] if q['room']==r and q.get('t')==t]
                assert len(rows)==20 and len({q['view'] for q in rows})==2,(r,t)
        assert len(album['titles'])==26
        assert len(album['detail'])>=792
    (out/'图录数据.js').write_text('const album='+json.dumps(album,ensure_ascii=False,separators=(',',':'))+';\n','utf-8')
    put(U/'验收'/'环境图录.html',out/'环境图录.html')
    print('Verified 300 full resolution pairs and',len(seen),'detail images.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('dest',type=Path)
    for k in ['new','old']:p.add_argument('--'+k,type=Path,required=True)
    for k in ['close','clay','detail','layers']:p.add_argument('--'+k,nargs='+',type=Path,required=True)
    p.add_argument('--anchors',type=Path)
    p.add_argument('--sample',action="store_true",help='Only for two-room development tests')
    main(p.parse_args())
