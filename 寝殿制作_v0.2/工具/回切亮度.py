"""Read-only patch statistics for frozen B06a cycle. No editing or source replacement."""
from pathlib import Path
import hashlib,sys,json,csv,re
from PIL import Image,ImageStat
w=Path(__file__).resolve().parents[1]
def guard():
    if (w.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
guard()
v=sys.argv[1]
if not re.fullmatch('B06[a-z]',v):raise ValueError('version')
src=w/'取证'/v/'cycle'
r=json.loads((src/'cycle.json').read_text('utf8'))
with (src/'capture/cycle.csv').open(encoding='utf-8-sig') as f:rows={x['file']:x for x in csv.DictReader(f) if x['file']}
patches={'lampA':(513,768,605,895),'boardA':(1615,816,1711,956),'threshold':(1880,901,2070,983),'wall':(1150,540,1380,750)}
table=[]
for s in r['stages'][1:12]:
    for a in s['shots']:
        guard()
        n=a['file'];file=src/'capture'/n
        assert hashlib.sha256(file.read_bytes()).hexdigest() in str(r['sha256'])
        with Image.open(file) as im:
            assert im.size==(2560,1600)
            y=im.convert('L')
            q={k:round(ImageStat.Stat(y.crop(b)).mean[0],3) for k,b in patches.items()}
            table.append(dict(stage=s['stage'],frame=a['frame'],face='B' if s['back'] else 'A',hand=s['hand'],night=s['night'],mark=a['mark'],file=n,ready=rows[n]['ready'],**q))
stable={x['stage']:x for x in table if x['mark']=='stable'}
assert len(stable)==11
pairs=[[1,3],[1,11],[4,10],[5,9],[6,8]]
errors={f'{i}_{j}':{k:round(abs(stable[i][k]-stable[j][k]),3) for k in patches} for i,j in pairs}
print(json.dumps(dict(batch=v,bounds_xyxy=patches,units='mean JPEG Y, 0 to 255; image patches, no optical or OCR claim',revisit_abs_diff=errors,table=table),ensure_ascii=False,indent=2))
guard()
