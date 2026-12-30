import json
from pathlib import Path
base=Path('../寝殿设计_R01_宗座宫版/图册')
rows=[]
for a in 'FDSLPB':
 for f in sorted(base.glob(a+'??.json')):
  c=f.stem;p=Path(c)
  o=json.loads(f.read_text(encoding='utf-8-sig'))
  d=json.loads((p/'检查.json').read_text(encoding='utf8'))
  rows.append(dict(c=c,title=o['name'],dim=' × '.join(map(str,d['mm'])),t=f"{d['triangles']:,}",k=d['materials'],note=o['placement'],tech=o['tech'],views=[v.stem for v in p.glob('*.png') if v.stem not in ['全貌','正','右','俯','侧光']]))
pairs=[['F09_并坐','同侧并坐'],['L12_炉膛','石炉与铁件'],['L01_L02','插烛'],['P05_P02','经书与斜板'],['S03_B04','百合与银瓶']]
template="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>R01 · 实模交验</title><style>
*{box-sizing:border-box}body{margin:0;background:#f7f4ed;color:#2a2422;font:15px/1.68 'Microsoft Yahei UI',sans-serif}
header{height:66px;background:#2a3037;color:#f0e2c4;display:flex;align-items:center;padding:0 3vw;justify-content:space-between}
h1,h2{font-family:SimSun,serif;font-weight:600;letter-spacing:.05em;margin:0}h1{font-size:21px}h2{font-size:26px}a{color:#783f33;text-underline-offset:4px}header a{color:#f3dfb3}
main{display:grid;grid-template-columns:246px 1fr;min-height:calc(100vh - 66px)}aside{border-right:1px solid #dcd3c4;padding:18px 12px;height:calc(100vh - 66px);position:sticky;top:0;overflow:auto}
input,button,select{font:inherit;padding:.28em .68em;color:inherit;border:1px solid #d8cfc1;border-radius:3px;background:transparent;cursor:pointer}
input,select{width:100%;background:white;margin:0 0 10px}nav button{display:block;border:none;text-align:left;font-size:14px;width:100%;padding:8px 6px}
button:hover{background:#ebdfd0}button.on{background:#75323a;color:white;border-color:#75323a}
article{padding:24px 3vw;min-width:0}.bar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:14px 0}.stage{display:grid;grid-template-columns:1.16fr 1fr;gap:14px}
figure{margin:0}figure img{width:100%;height:53vh;object-fit:contain;background:#e6e0d7;display:block}
figcaption{font-size:13px;color:#705e52;letter-spacing:.05em;margin-bottom:6px}small{color:#755c4e}
#facts{max-width:950px}#facts p{margin:8px 0}.num{font:600 14px Consolas;letter-spacing:.04em;color:#944b43;margin-right:15px}
#pairs{border-top:1px solid #d6ccbc;padding-top:14px;font-size:14px}#pairs a{margin-right:18px}
@media(max-width:800px){main{display:block}aside{height:180px;position:static}article{padding:14px}.stage{grid-template-columns:1fr}header{font-size:11px}h1{font-size:16px}figure img{height:42vh}}
</style>
<header><h1>神子寝殿　/　实模交验</h1><span>R01　·　待复核　 <a href="交验清单.md">清单</a></span></header>
<main><aside><input id="q" placeholder="查编号或名称" aria-label="搜索"><select id="filter" aria-label="类别"><option value="">全部 89 件</option><option value="F">家具</option><option value="D">软装与道具</option><option value="S">器皿</option><option value="L">灯火与炉具</option><option value="P">书具</option><option value="B">花果</option></select><nav></nav></aside>
<article><h2 id="title"></h2><div id="views" class="bar"></div><div class="stage"><figure><figcaption>GLB 重导渲染　·　点图看原大</figcaption><a target="_blank" id="mesh"><img id="view" alt="实模"></a></figure><figure><figcaption>REV 04　·　单品图册</figcaption><a id="source" target="_blank"><img id="card" alt="原设计"></a></figure></div><div id="facts"></div><div id="pairs"></div></article></main>
<script>
const data=ROWS, pairs=PAIRS, $=s=>document.querySelector(s)
function redraw(){
 let id=location.hash.slice(1),r=data.find(d=>d.c===id)||data.find(d=>d.c==='F02')
 const c=r.c
 $('nav').innerHTML=data.filter(d=>(d.c+d.title).includes($('#q').value.trim().toUpperCase())&&d.c.startsWith($('#filter').value)).map(d=>'<button class="'+(d.c===c?'on':'')+'" data-id="'+d.c+'">'+d.c+'　'+d.title+'</button>').join('')
 $('nav').querySelectorAll('button').forEach(b=>b.onclick=()=>location.hash=b.dataset.id)
 $('#title').innerHTML='<span class="num">'+c+'</span>'+r.title
 $('#card').src=$('#source').href='../寝殿设计_R01_宗座宫版/图册/'+c+'.png'
 let vs=['全貌','侧光','正','右','俯',...r.views]
 $('#views').innerHTML=vs.map(v=>'<button>'+v+'</button>').join('')
 $('#views').querySelectorAll('button').forEach(b=>b.onclick=()=>{ $('#view').src=$('#mesh').href=c+'/'+b.textContent+'.png';$('#views').querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b))})
 $('#views button').click()
 $('#facts').innerHTML='<div class="bar"><strong>'+r.dim+' mm</strong>　'+r.t+' 三角面　'+r.k.length+' 种材质　<a href="'+c+'/'+c+'.blend">Blender</a>　<a href="'+c+'/'+c+'.glb">GLB</a>　<a href="'+c+'/检查.json">检查数据</a></div><p>'+r.tech+' '+r.note+'</p><p><small>'+r.k.join('　')+'</small></p>'
 $('#pairs').innerHTML='配套试装　'+pairs.map(([p,v])=>'<a target="_blank" href="配套/'+p+'.png">'+v+'</a>').join('')
}
onhashchange=redraw;$('#q').oninput=redraw;$('#filter').onchange=redraw;redraw()
</script></html>"""
Path('实模对照.html').write_text(template.replace('ROWS',json.dumps(rows,ensure_ascii=False)).replace('PAIRS',json.dumps(pairs,ensure_ascii=False)),encoding='utf8')
