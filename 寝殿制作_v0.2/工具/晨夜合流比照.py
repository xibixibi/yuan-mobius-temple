"""Compare two unedited Player captures, guard against unequal assets and viewpoints."""
import csv,hashlib,html,json,sys,re
from pathlib import Path
import numpy as np
from PIL import Image
W=Path(__file__).resolve().parents[1]
def guard():
    if (W.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def require(b,msg):
    if not b:raise ValueError(msg)
guard()
a,b=sys.argv[1:3]
require(all(re.fullmatch('B05[a-z]',v) for v in [a,b]),'batch')
left,right=(W/'取证'/v for v in [a,b])
def table(folder,name):
    guard()
    with (folder/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def hashes(k):
    return {r['file']:r['sha256'] for r in table(k,'工程/hashes.csv')}
olda,newb=map(hashes,[left,right])
changed=[k for k in olda if olda[k]!=newb[k]]
only='Assets\\Shaders\\ChapelIrradiance.hlsl'
require(set(olda)==set(newb) and [k for k in changed if k.startswith('Assets')] == [only],'asset mismatch '+str(changed))
require(olda[only].startswith('E59BDB0D92A1') and newb[only].startswith('448C935F8B06'),'wrong LD version')
require((left/'source.csv').read_bytes()==(right/'source.csv').read_bytes(),'art provenance mismatch')
def load(k,kind):
    if kind=='retreatTurn':
        records=json.loads((k/kind/'retreat.json').read_text('utf-8'))
        require(records['guide_free'] and records['torch_off'] and records['passed']==4,'invalid window')
        data=table(k,kind+'/capture/retreat.csv')
        return {str(row['run']):row for row in data if row['phase']=='observe' and row['ready']=='True' and row['file']}
    data=table(k,'visit/visit.csv' if kind=='visit' else 'duo/environment.csv')
    return {r['file']:r for r in data if r['file']}
def pixels(p):
    with Image.open(p) as f:
        c=np.array(f.convert('RGB'),np.float32)
        return c[:,:,0]*.2126+c[:,:,1]*.7152+c[:,:,2]*.0722
def metric(x,y):
    return dict(before=round(float(x.mean()),3),after=round(float(y.mean()),3),
                abs_diff=round(float(np.abs(y-x).mean()),3),bright_pixels=[int((im>=249).sum()) for im in (x,y)])
def put(fname,txt):
    guard()
    with (right/fname).open('x',encoding='utf-8') as f:f.write(txt)
result=dict(base=a,candidate=b,asset_changes=changed,verified_count=len(olda),pairs=[],totals={})
page=['''<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>寝殿 · 同位比光</title>
<style>body{background:#131315;color:#e7ded4;max-width:1560px;margin:0 auto;padding:3vw;font:16px/1.6 "Microsoft YaHei",sans-serif}h1,h2{font-family:SimSun,serif}section{display:grid;grid-template-columns:1fr 1fr;gap:12px}section a{display:block}img{display:block;width:100%}a{color:#dab682;text-decoration:none}details,article{border-top:1px solid #625542;padding:15px 0}nav{position:sticky;top:0;background:#131315ee;padding:10px 0}nav a{margin-right:25px}article{scroll-margin-top:60px}small{color:#b9afa3}summary{cursor:pointer}</style>
<h1>寝殿　同位比光</h1><p>左为原光，右为 LD_06。点击查看实机原图。两版使用同批模型、材质、照明缓存与控制器。翻面取无提示窗口就绪后的最后一张原地帧，实际时刻略有不同。走近物件用控制器轨迹。摄影只作细节对照。</p>
<nav><a href="#retreatTurn">翻面</a><a href="#visit">靠近</a><a href="#duo">摄影</a><a href="比光.json">核对数据</a></nav>''']
labels=['晨间 A → B','晨间 B → A','深夜 A → B','深夜 B → A']
for kind,cap in [('retreatTurn','翻面后原位'),('visit','走近生活痕迹'),('duo','固定摄影机位')]:
    page.append(f'<article id="{kind}"><h2>{cap}</h2>')
    L,R=load(left,kind),load(right,kind)
    require(L.keys()==R.keys() and len(L)=={'retreatTurn':4,'visit':912,'duo':45}[kind],kind+' mismatched list')
    max_err=0
    for k,row in L.items():
        guard()
        if kind=='duo':
            keys='eyeX eyeY eyeZ targetX targetY targetZ qx qy qz qw verticalFov quality fsr probeEdge'
        elif kind=='visit':keys='eyeX eyeS eyeY qx qy qz qw tick'
        else:keys='eyeX eyeY eyeZ forwardX forwardY forwardZ'
        err=max(abs(float(row[m])-float(R[k][m])) for m in keys.split())
        max_err=max(max_err,err)
        if kind=='retreatTurn' and err>=.001:
            require(err<.005,'different station '+k)
            result.setdefault('visually_only',{})[k]=dict(peak_component=err,reason='different foot position. Not a pixel-matched pair')
        else:require(err<.001,'different camera '+k+' '+str(err))
    result['totals'][kind]=dict(poses=len(L),max_abs_coordinate_or_component_difference=max_err)
    for k,row in L.items():
        guard()
        if kind=='visit' and not (k.startswith(('Dawn0A_','Dawn0B_','Night4B_')) and k.endswith(('care_05_0168.jpg','care_08_0300.jpg','care_09_0336.jpg','cord_05_0246.jpg','study_06_0216.jpg'))):continue
        if kind=='duo' and not (k.startswith(('R01_01_','R01_05_','R01_06_','R01_07_','R01_10_','R01_11_')) and 'Night_A' not in k):continue
        rel=kind+('/capture/' if kind=='retreatTurn' else '/')
        aa,bb=rel+row['file'],rel+R[k]['file']
        x,y=pixels(left/aa),pixels(right/bb)
        require(x.shape==y.shape,'different pixels')
        pair=dict(group=kind,id=k,old=aa,new=bb,whole=metric(x,y))
        unmatched=kind=='retreatTurn' and k in result.get('visually_only',{})
        if unmatched:pair.pop('whole')
        if kind=='retreatTurn' and not unmatched:
            # Reflect the sampled columns only in the analysis coordinates for the opposite route.
            h,w=x.shape
            require((h,w)==(800,1280),'window dimensions')
            if int(k)%2:x,y=x[:,::-1],y[:,::-1]
            for zone,region in {'near_post':(1020,1140,240,620),'rail':(810,1030,396,427),'panel':(810,1030,250,360),'stone':(96,434,240,640)}.items():
                x0,x1,y0,y1=region
                pair[zone]=dict(roi=region,**metric(x[y0:y1,x0:x1],y[y0:y1,x0:x1]))
        result['pairs'].append(pair)
        title=labels[int(k)] if kind=='retreatTurn' else html.escape(k)
        if unmatched:title+='　脚点偏差 3.8 毫米，仅供目视，不作像素比对'
        op=' open' if kind=='retreatTurn' or k.endswith(('care_08_0300.jpg','Entry_Dawn_A_D0.jpg')) else ''
        page.append(f'<details{op}><summary>{title}</summary><section>')
        for rel,tag in [(f'../{a}/'+aa,a+' · 原光'),(bb,b+' · LD_06')]:
            url=html.escape(rel,quote=True)
            page.append(f'<a href="{url}">{tag}<img loading="lazy" src="{url}" alt="{title}"></a>')
        page.append('</section></details>')
    page.append('</article>')
page.append('<small>像素值仅供定位。采用原始 JPG 的 8 位编码亮度，未线性化，不代表真实照度。柜端区域按翻面方向对称取样，区域包含邻接部分。画面没有重调曝光。</small></html>')
print(result['totals'])
for r in result['pairs'][:4]:
    if 'near_post' not in r:continue
    print(r['id'],[(key,r[key]['before'],r[key]['after']) for key in ('near_post','rail','panel','stone')])
if '--save' in sys.argv:
    put('比光.json',json.dumps(result,ensure_ascii=False,indent=2))
    put('比光.html','\n'.join(page))
guard()
