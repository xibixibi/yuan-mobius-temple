"""Local chart of a complete short DXGI match and the separate injected hitch."""
from pathlib import Path
import csv,json,math,sys,re,itertools,hashlib
W=Path(__file__).resolve().parents[1]
def guard():
    if (W.parent/'环境暂停.flag').exists():raise SystemExit('STOP')
def need(b,m):
    if not b:raise ValueError(m)
guard()
v=sys.argv[1]
need(re.fullmatch('B0[56][a-z]',v),'batch')
p=W/'取证'/v/'visibleDX'/'capture'
def get(name):
    with (p/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
a=json.loads((p/'result.json').read_text('utf8'))
b=json.loads((p/'short.json').read_text('utf8'))
need(a['present']['complete'] and not a['calibration'],'requires complete normal capture')
lo,hi,hz=[a[k] for k in ['start','end','hz']]
pairs={}
for r in get('dxgi.csv'):
    t=int(r['sync_qpc_time'])
    if not lo<=t<=hi or r['hr_stats']!='0' or r['present_refresh_count']!=r['sync_refresh_count']:continue
    pairs[int(r['present_count'])]=t
dt=lambda d:d*1000/hz
ts=list(pairs.values())
need(len(ts)==a['present']['pairs']==max(pairs)-min(pairs)+1,'match')
changes=[(x,y,dt(y-x)) for x,y in zip(ts,ts[1:])]
times=get('timeline.csv')
runs=[list(it) for _,it in itertools.groupby(times,lambda t:t['run'])]
need(len(runs)==8,'runs')
def q(r):return int(r['end_qpc'])
def p99(v):
    k=math.ceil(len(v)/100)
    return 1000*k/sum(sorted(v,reverse=True)[:k])
r=a['present']['adjacent']
need(abs(p99([m for _,_,m in changes])-r['low1'])<.001,'slow tail')
style="""<style>body{color:#eee9dd;background:#121719;font:16px/1.7 "Microsoft YaHei",sans-serif;max-width:1190px;margin:auto;padding:4vw}h1,h2{font-weight:500;font-family:SimSun,serif}small,p{color:#b9c3c2}a,strong{color:#e3bf84;text-decoration:none}table{width:100%;border-collapse:collapse}td,th{padding:7px 10px;text-align:right;border-bottom:1px solid #475054}td:first-child,th:first-child{text-align:left}svg{width:100%;min-width:720px}figure{margin:1.2rem 0;overflow-x:auto}text{font-size:13px;fill:#dad9cb}.teal{color:#72d3c9}</style>"""
page=['<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>前台实走 · '+v+'</title>'+style]
page.append(f'<h1>{v}　前台实走的七次换段</h1><p>RTX 5070 Laptop · DX12 · 2560 × 1600 极高原生 · 关闭 FSR · 不限帧 · 无垂直同步</p><h2>DXGI 呈现　<strong>{a["present"]["observed_changes_hz"]:.2f} FPS</strong>　1% Low　<strong>{r["low1"]:.2f} FPS</strong></h2>')
page.append(f'<p>匹配 {len(ts):,} 个不同呈现点，共 {len(changes):,} 个连续间隔。已计入状态换段、准备与步行。下图每个 50 毫秒时间格取最大间隔。<span class="teal">青线是相邻呈现点</span>，<strong>金线是引擎窗口帧尾</strong>。灰带表示换段与准备期。横轴为秒，纵轴为毫秒。</p>')
X=lambda t:55+1080*(t-lo)/(hi-lo)
Y=lambda n:267-11*n
s=['<figure><svg viewBox="0 0 1150 310" role="img" aria-label="按时间段观察两种计时的最长间隔">']
for i,group in enumerate(runs):
    t=int(group[0]['begin_qpc'])
    startWalk=next(int(x['begin_qpc']) for x in group if x['phase']=='2')
    s.append(f'<rect x="{X(t):.1f}" y="29" width="{X(startWalk)-X(t):.1f}" height="238" fill="#293339"/><text x="{X(t)+4:.1f}" y="20">{i+1}</text>')
for i in [0,4,8,12,16,20]:
    s.append(f'<path d="M55 {Y(i)}h1080" stroke="#424847"/><text x="18" y="{Y(i)+5}">{i}</text>')
for k in range(0,int((hi-lo)/hz)+1,2):
    s.append(f'<text x="{X(lo+k*hz):.1f}" y="292">{k}</text>')
for rows,color in [([(q(x),dt(q(x)-int(x["begin_qpc"]))) for x in times],'#e3bf84'),([(t,m) for _,t,m in changes],'#72d3c9')]:
    points=[]
    for k,group in itertools.groupby(rows,lambda z:(z[0]-lo)*20//hz):
        t,m=max(group,key=lambda z:z[1])
        points.append(f'{X(t):.2f},{Y(m):.2f}')
    s.append('<polyline fill="none" stroke-width="1.25" stroke="'+color+'" points="'+' '.join(points)+'"/>')
s.append('</svg></figure>')
page.extend(s)
page.append('<table><tr><th>起始状态</th><th>起点 秒</th><th>切换期最长 毫秒</th><th>全段最长 毫秒</th><th>超过 16 毫秒</th></tr>')
for i,group in enumerate(runs):
    t0=int(group[0]['begin_qpc'])
    t1=q(group[-1])
    t2=max([q(x) for x in group if x['phase']=='0'],default=t0)
    data=[m for _,t,m in changes if t0<t<=t1]
    cut=[m for _,t,m in changes if t0<t<=t2]
    label=f'{i+1}　'+('夜' if i%2 else '晨')+(' B' if i&2 else ' A')+(' D4 手灯' if i>=4 else ' D0 空手')
    page.append(f'<tr><td>{label}</td><td>{(t0-lo)/hz:.3f}</td><td>{max(cut):.3f}</td><td>{max(data):.3f}</td><td>{sum(m>16 for m in data)}</td></tr>' if cut else f'<tr><td>{label}</td><td>0</td><td>起始段</td><td>{max(data):.3f}</td><td>{sum(m>16 for m in data)}</td></tr>')
page.append('</table><p>按间隔终点与程序时钟对齐。切换期仅含 phase 0，全段含准备与行走。切换伴随复位与光照改变，时间重叠不能证明单一原因。呈现与帧尾在各自时钟位置取样，帧号没有一一配对。</p>')
page.append(f'<p>1% Low 取最慢 {r["slow_n"]} 个间隔平均值的倒数。全程窗口帧尾为 {b["all_phases"]["fps"]:.2f} / {b["all_phases"]["low1"]:.2f} FPS。首尾读图在计时区间外。DXGI 刷新序号匹配并去重，不代表物理屏幕扫描、无遮挡或无撕裂。未做持续测试。</p>')
page.append('<p><a href="result.json">交换链统计</a>　<a href="dxgi.csv">原始查询</a>　<a href="timeline.csv">区间时钟</a>　<a href="visible.csv">窗口帧尾</a>　<a href="../../../T06/visibleCal/capture/result.json">另批人工停顿校准</a></p></html>')
guard()
with (p/'呈现.html').open('x',encoding='utf-8') as f:f.write('\n'.join(page))
guard()
print('\n'.join(x for x in page if x.startswith('<tr>')))
