"""Side-by-side comparison using the original, matched Player stills."""
import csv,hashlib,json
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
w=Path(__file__).resolve().parents[1]
aa,bb=(w/'取证'/n for n in ['B06a','B06b'])
def guard():
 if (w.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def rows(path):
 guard()
 return list(csv.DictReader(path.open(encoding='utf-8-sig')))
def digest(path):
 guard()
 return hashlib.sha256(path.read_bytes()).hexdigest()
data=json.loads((bb/'工程/版本对照.json').read_text('utf-8'))
pairs=[]
def compare(group,title,x,y,extra):
 files=[aa/group/x,bb/group/y]
 guard()
 with Image.open(files[0]) as im,Image.open(files[1]) as other:
  assert im.size==other.size==(2560,1600)
  diff=ImageChops.difference(im.convert("L"),other.convert("L"))
  d=round(ImageStat.Stat(diff).mean[0],4)
  hist=diff.histogram()
  band=[round(ImageStat.Stat(diff.crop((0,top,2560,top+800))).mean[0],4) for top in (0,800)]
 pairs.append(dict(label=title,a='../B06a/'+group+'/'+x,b=group+'/'+y,extra=extra,abs_mean=d,upper_lower=band,over8=sum(hist[9:]),sha=[digest(i) for i in files]))
def entry(p):
 r=rows(p/'entry/entry.csv')
 assert r[0]['hud']=='False' and r[0]['locked']=='True' and r[0]['night']=='False' and r[0]['back']=='False' and r[0]['dirt']=='0'
 return r[0],next(x for x in r if x['image'] and x['ready']=='True' and x['ground']=='True')
for n,(x,y) in enumerate(zip(entry(aa),entry(bb))):
 assert all(x[k]==y[k] for k in ['quality','hud','x','y','s','yaw','pitch','eyeY','night','dirt','back'])
 compare('entry',['首次记录','入场站稳'][n],x['image'],y['image'],'清晨 A · 便携入口 · 无界面')
a,b=[rows(p/'visit/visit.csv') for p in (aa,bb)]
for pose in ['Dawn0A','Dawn0B','Night4A','Night4B']:
 for route,label,ticks in [('cord','床阶',[6,36,66,96,126,156]),('care','盥洗',[36,66,96,126,153])]:
  for t in ticks:
   if pose.startswith("Night") and t not in (6,36,96,153):continue
   i=next(i for i,x in enumerate(a) if x['pose']==pose and x['route']==route and int(x['tick'])==t)
   x=a[i];y=b[i]
   assert x['file'] and all(x[k]==y[k] for k in x if k!='frame') and x['grounded']=='True'
   state=('晨 D0 ' if pose.startswith('Dawn') else '夜 D4 ')+pose[-1]
   compare('visit',f'{state} · {label} {t}',x['file'],y['file'],f"步 {t} · X {float(x['x']):.2f} m · S {float(x['s']):.2f} m · 眼高 {float(x['eyeY'])-float(x['y']):.3f} m")
guard()
print('pairs',len(pairs))
for x in pairs[:13]:print(x['label'],x['upper_lower'],x['over8'])
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>R01　圣毯实走对照</title>
<style>body{background:#141311;color:#efe7d8;font:16px/1.6 "Microsoft YaHei",sans-serif;max-width:1760px;margin:30px auto;padding:0 3vw 6vh}h1{font:36px Georgia,serif}h2{font-size:18px}a{color:#e3bf7a}article{display:grid;grid-template-columns:1fr 1fr;gap:14px}img{width:100%;display:block;margin:6px 0}small{color:#bdb3a3}nav{position:sticky;top:0;background:#211f1bf5;padding:12px}button,select{padding:6px 10px;background:#27221e;color:#f6e8cf;border:1px solid #726142;border-radius:3px;margin:3px;cursor:pointer}section{scroll-margin:86px;border-top:1px solid #443d32;margin-top:28px}body.old article,body.fresh article{grid-template-columns:1fr}body.old .b,body.fresh .a{display:none}button[aria-pressed=true]{background:#e7c984;color:#31261c}</style>
<h1>R01　从床阶走到盥洗处</h1>
<p>同一条路，比较踏鼻、常踩的绒面和转脚处。先看入场全景，再看清晨两面，最后检查深夜。原图为 2560 × 1600，点击可单独打开。</p>
<p><a href="实走左右对照.mp4">14 秒实走 · 左 B06a 右 B06b</a>　<a href="visibleDX/capture/呈现.html">前台短测</a>　原入口同点低头 45.84°　<a href="../B06a/entryOriginal/screen_000930.jpg">改前</a> / <a href="entryOriginal/screen_001057.jpg">改后</a>　<a href="entry/screen_001477.jpg">样板入口无提示低头</a></p>
<p><a href="工程/版本对照.json">版本差异</a>　<a href="visit/visit.csv">全部实走记录</a>　<a href="对照帧.json">配对摘要</a>　<a href="../B06a/审片.html">前版动态与退转</a></p>
<nav><button data-c="" aria-pressed="true">并排</button><button data-c="old">B06a 改前</button><button data-c="fresh">B06b 改后</button><select aria-label="切换站位" onchange="location.hash=this.value">"""
for i,q in enumerate(pairs):page+=f'<option value="scene{i}">{q["label"]}</option>'
page+="""</select></nav>"""
for i,q in enumerate(pairs):
 page+=f'<section id="scene{i}"><h2>{q["label"]}　<small>{q["extra"]}</small></h2><article>'
 for code,legend in [('a','B06a 改前'),('b','B06b 改后')]:
  page+=f'<a class="{code}" href="{q[code]}">{legend}<img loading="lazy" width="2560" style="aspect-ratio:8/5" src="{q[code]}" alt="{q["label"]} {legend}"></a>'
 page+='</article></section>'
page+="""<script>const buttons=document.querySelectorAll("button");buttons.forEach(b=>b.onclick=()=>{const s=Array.from(document.querySelectorAll("section")).find(v=>v.getBoundingClientRect().bottom>86);document.body.className=b.dataset.c;buttons.forEach(k=>k.setAttribute("aria-pressed",k===b));if(s)s.scrollIntoView()})</script></html>"""
guard()
with (bb/'对照帧.json').open('x',encoding='utf-8') as f:json.dump(dict(units="original JPEG L difference, not a shader-only mask",pairs=pairs),f,ensure_ascii=False,indent=2)
guard()
with (bb/'圣毯对照.html').open('x',encoding='utf-8') as f:f.write(page)
guard()
