"""Build the local review sheet only from captured images, never regenerate them."""
from pathlib import Path
import csv,json,sys,html
W=Path(__file__).resolve().parents[1]
def guard():
    if (W.parent/'环境暂停.flag').exists():raise SystemExit('暂停')
guard()
root=W/'取证'/'B04d'
def read(name):
    with (root/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def link(ref):
    if not (root/ref).is_file():raise FileNotFoundError(ref)
    return html.escape(ref,quote=True)
def image(ref,caption):
    url=link(ref)
    return f'<figure><a href="{url}"><img loading="lazy" src="{url}" alt="{caption}"></a><figcaption>{caption}</figcaption></figure>'
def film(ref,title):
    return f'<a class="film" href="{link(ref)}">▶　{title}</a>'
def section(key,title,text,body):
    return f'<section id="{key}"><h2>{title}</h2><p>{text}</p>{body}</section>'
def grid(items):
    return '<div class="grid">' + ''.join(items)+'</div>'
def get(name):
    return json.loads((root/name).read_text('utf-8-sig'))
parts=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>寝殿　·　B04d 实机复验</title><style>
*{box-sizing:border-box}body{margin:0;background:#11100f;color:#f3e8d7;font:16px/1.7 "Microsoft YaHei",sans-serif}
main{max-width:1480px;margin:auto;padding:38px 5vw 90px} h1,h2{font-family:"STSong",SimSun,serif;font-weight:500;letter-spacing:.08em;line-height:1.2}h1{font-size:clamp(28px,4vw,52px);margin:.3em 0}h2{font-size:29px}header,section{border-bottom:1px solid #4f4333;padding:22px 0 36px}
span,a{color:#e3bd80}nav{display:flex;gap:22px;flex-wrap:wrap}a{text-decoration:none}a:hover{color:white;text-decoration:underline}
.grid{display:grid;gap:18px;grid-template-columns:repeat(auto-fit,minmax(min(365px,100%),1fr));margin:18px 0}figure{margin:0}img{display:block;width:100%;height:auto;outline:1px solid #554637}figcaption,small,p{color:#c5b7a6}figcaption{font-size:14px;margin:8px 0}p{max-width:70em}summary{cursor:pointer;font-size:17px;color:#ebce9d;padding:10px 0}details{border-top:1px solid #40372f}.film{display:inline-block;margin:8px 14px 8px 0;border:1px solid #665235;padding:7px 14px;border-radius:3px}aside{border-left:3px solid #ae7848;padding-left:16px;color:#d6b88a}</style>
<main><header><span>圆与莫比乌斯环　 /　 V0.2　 /　 R01</span><h1>寝殿实机复验</h1>
<p>B04d　内部技术候选　·　保留 B04 美术　·　点击任意画面查看原图</p><nav><a href="#launch">01　首次进入</a><a href="#step">02　床凳</a><a href="#turn">03　灯龛</a><a href="#lighting">04　光与污染</a><a href="#perf">05　前台短测</a></nav></header>''']
items=[]
for k,title in [('entry','样板间 · 清晨门内'),('entryOriginal','原入口 · 夜间走图')]:
    r=get(k+'/summary.json')
    items.append(image(k+'/'+r['first']['image'],title+'　主相机首帧'))
parts.append(section('launch','01　首次进入','从本地快捷方式与同一目录的原程序分别启动。首图来自游戏帧尾回读。回放按实际时间保留静帧间隔，可对照完整逐帧状态表。',grid(items)+film('entry/B04d_entry.mp4','快捷入口与操作')+film('entryOriginal/B04d_entryOriginal.mp4','原生入口与回头')))
items=[]
for side in ['A','B']:
    for tick in [116,120,128]:
        rec=next(r for r in read('access/access_frames.csv') if r['face']==side and r['id']=='51' and int(r['tick'])==tick)
        items.append(image('access/'+rec['file'],f'{side} 面　步 {tick}　眼高 {float(rec["eyeY"]):.3f} m'))
parts.append(section('step','02　床凳到床面','眼高按 20 毫秒步长记录。脚下承托与原版一致，床边竖向跟随上限为每秒 1.6 米。回放由正反面和两个藏点共四段组成。',grid(items)+film('access/B04d_access.mp4','双面藏点进退')+'<a href="access/comparison.json">逐步对照</a>'))
rec=get('retreat/retreat.json')
assert rec['passed']==8
panels=[]
for r in rec['routes']:
    summary=('清晨 D0' if not r['dirt'] else '深夜 D4')+'　'+('A → B' if r['side']=='A' else 'B → A')+'　'+('翻面下一帧后退' if r['immediate'] else '原地观察再后退')+f'　{100*r["back_m"]:.1f} cm'
    pictures=grid([image('retreat/capture/'+r[k],title) for k,title in [('after','翻面当帧'),('still','退半步后'),('look','转身看向环毯')]])
    panels.append('<details'+(' open' if r['run'] in (0,7) else '')+'><summary>'+summary+'</summary>'+pictures+'</details>')
parts.append(section('turn','03　翻面与找路','八段路线记录真实控制器、长按交互与普通窗口回读。每段从原出生点开始，后退后沿原线收步再转身。镜头转动由测试输入驱动，试玩时自由操作。',''.join(panels)+film('retreat/capture/B04d_retreat.mp4','晨夜双向退步')+film('../B04c/retreat/capture/B04c_retreat_FAILED_EVIDENCE.mp4','对照 · 长退碰台')+'<aside>原朝向仍以墙和柜侧为主。转向提示只补操作说明，空间辨识留待下次美术合流。</aside>'))
if (root/'light/capture/isolate.csv').is_file() and (root/'dirt/capture/isolate.csv').is_file():
    items=[]
    for f in ('light','dirt'):
        rs=read(f+'/capture/isolate.csv')
        if not rs:continue
        if f=='light':
            on=next((r for r in rs if r['pass']=='Hand'),None)
            if on:
                items += [image(f+'/capture/'+r['file'],r['view']+' · '+r['pass']) for r in rs if r['view']==on['view'] and r['hour']==on['hour'] and r['face']==on['face'] and r['pass'] in ('All','Hand','NoPoints')][:3]
        else:
            key=rs[0]['series']
            locked=[r for r in rs if r['series']==key and r['pass']=='Locked']
            items += [image(f+'/capture/'+r['file'],r['view']+' · D'+r['dirt']+' · 固定曝光') for r in locked if r['view']==locked[0]['view'] and r['step'] in ('0','4','8')]
    parts.append(section('lighting','04　分光与污染','检查机位，保留实景探针。分光排查只隔离指定通道，不能消除所有历史反射。',grid(items)+'<nav><a href="light/capture/">分光原件</a><a href="dirt/capture/">曝光往返</a></nav>'))
if (root/'visible/capture/short.json').is_file():
    p=get('visible/capture/short.json')
    parts.append(section('perf','05　前台短测',f'2560 × 1600，原生极高。实走 {p["walk"]["seconds"]:.2f} 秒，平均 {p["walk"]["fps"]:.2f} FPS，1% Low {p["walk"]["low1"]:.2f} FPS。按前台主相机帧尾计时，未取得逐帧显示事件，未做 30 分钟长测。','<a href="visible/capture/short.json">状态与计时</a>'))
parts.append('</main></html>')
guard()
with (root/'审片.html').open('x',encoding='utf-8') as f:f.write('\n'.join(parts))
guard()
