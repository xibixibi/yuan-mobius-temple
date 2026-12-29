"""Assemble the editable Chinese review from the local Player's captures and metrics."""
from __future__ import annotations
from pathlib import Path
import argparse, csv, datetime as dt, html, json, math

argp = argparse.ArgumentParser()
argp.add_argument("root", type=Path, help="folder with 高清实机, 画质对照 and 验收")
args = argp.parse_args()
qa = args.root.resolve()/"验收"
raw = qa/"实测数据"
def data(stem):
    return json.loads((qa/(stem+".json")).read_text(encoding="utf-8-sig"))
def rows(group, name="measure.csv"):
    with (raw/group/name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
def safe(x):
    return html.escape(str(x), quote=True)
visual = data("画面统计")
perf = data("性能统计")
allp = perf["profiles"]
native=allp["native"]; fsr=allp["fsr"]
main=native["steady"]; superres=fsr["steady"]
walk = data("试走统计")
routes=walk["routes"]
light=rows("signs"); album=rows("album")
if len(light)!=600 or any(int(t["per_room_max"])!=int(t["currentLights"]) or
        int(t["currentLights"])!=4+int(t["hand"]) or float(t["range"])>5 for t in light):
    raise RuntimeError("点光预算没有通过复验")
if any((int(t["width"]),int(t["height"]))!=(2560,1600) for t in album):
    raise RuntimeError("分辨率不一致")
scenes=json.loads((Path(__file__).resolve().parents[1]/"Assets/新地编/data.json").read_text(encoding="utf-8-sig"))["rooms"]
names=[""]+[safe(r["name"]) for r in scenes]
log=(raw/"native/run.log").read_text(encoding="utf-8-sig").splitlines()
ymd=dt.date.fromisoformat(log[0][:10]).strftime("%Y . %m . %d")
info=log[1].split(" | ")
device=info[3].strip().replace("NVIDIA GeForce ","").replace(" GPU","")
pages=[]
def number(x,dec=1):
    return f"{float(x):,.{dec}f}"
def picture(img,cap="",height=None,pos="50% 50%",alt=""):
    h=f' style="height:{height}px"' if height else ""
    sub=f"<figcaption>{cap}</figcaption>" if cap else ""
    desc=safe(alt or Path(img).stem)
    if not (qa/img).is_file(): raise FileNotFoundError(img)
    return f'<figure{h}><img class="photo" src="{safe(img)}" alt="{desc}" style="object-position:{pos}">{sub}</figure>'
def pic(n,time="Dawn",face="A",grime=0):
    return f"../高清实机/R{n:02}_{time}_{face}_D{grime}_Q3.jpg"
def item(n,t="Dawn",b="A",d=0,c="",h=None,pos="50% 50%"):
    return picture(pic(n,t,b,d),c,h,pos,names[n])
def metric(value,unit,title):
    return f'<div class="metric"><div class="num">{value} <small>{unit}</small></div><label>{title}</label></div>'
def grid(items,n="two",style="",cls=""):
    return f'<div class="grid {n} {cls}" style="{style}">'+"".join(items)+'</div>'
def title(label,name,body):
    return f'<header><div><div class="k">{label}</div><h2>{name}</h2></div><p>{body}</p></header>'
def add(section,body,cls=""):
    pages.append((section,body,cls))
def table(headers,records,cls="",emph=-1):
    head="".join(f"<th>{k}</th>" for k in headers)
    def row(fields,i):
        tag=' class="focus"' if emph==i else ''
        return f'<tr{tag}>'+''.join(f"<td>{x}</td>" for x in fields)+'</tr>'
    return f'<table class="table {cls}"><thead><tr>{head}</tr></thead><tbody>'+''.join(row(rowdata,i)for i,rowdata in enumerate(records))+'</tbody></table>'
def two_panels(a,b,widths="1fr 1fr",gap=32):
    return grid([f"<div>{a}</div>",f"<div>{b}</div>"],style=f"grid-template-columns:{widths};gap:{gap}px")
def step(head,copy):
    return f'<div class="step"><h3>{head}</h3><p>{copy}</p></div>'
def caption(lead,sub):
    return f'<div class="ribbon"><span>{lead}</span><p>{sub}</p></div>'
def note(txt):
    return f'<p class="note">{txt}</p>'
def state(slug):
    room,t,b,d=slug.split("_")[:4]
    return f'{room} {names[int(room[1:])]} · '+("清晨" if t=="Dawn" else "深夜")+("正面" if b=="A" else "反面")+" · "+d
def ms(x):
    return f"{x:.2f}"
def link(url,label):
    return f'<a href="{safe(url)}">{label}</a>'
def docs(key,label):
    return link("https://docs.unity3d.com/6000.0/Documentation/"+key+".html",label)

add("R06　神位与赐福厅　/　清晨正面　·　污损 0",f"""
<img class="photo" src="{pic(6)}" alt="清晨的主殿"><div class="veil"></div>
<div class="k">YUAN　 /　 LIGHTING STUDY　　 V 0.2</div>
<h1><small>圆与莫比乌斯环</small>神殿灯光<br>验收报告</h1>
<p style="margin-top:26px;color:#ede6df">Windows 实机　·　{device}<br>2560 × 1600　/　原生极高　/　Direct3D 12</p>
<div class="metrics">
{metric("15","间","沿用审核通过的 V0.2 地编")}
{metric("300","组","同机位实拍 · 正反面 × 昼夜 × 污损")}
{metric(number(main["avg"]),"FPS","原生极高 · 60,000 帧稳态均值")}
{metric(number(main["low1"]),"FPS","同组最慢 1% 帧 · 合并计算")}
</div>""","cover")

sheets=[item(n,"Dawn" if n in (1,2,3,4,5,6,11,12,13) else "Night","A",0,f"<b>{n:02}</b>{names[n]}") for n in range(1,16)]
add("取景索引　/　原生极高　·　正面　·　污损 0",
    title("01　/　FIFTEEN ROOMS","十五间房，十五处视线落点","从寝殿床帐下的烛光，到墓窖柱间的冷光。<br>按房号在灯光台选房，按 F4 复现这组固定机位。")
    +grid(sheets,"five",cls="index")
    +note("01–06、11–13 为清晨，其余为深夜。全幅原图保留在「高清实机」中。"))

if (qa.parent/"原版对照/原版对照.csv").exists():
    def original(n,hour,title,back=False):
        num=n-1+(15 if back else 0)
        img=f"../原版对照/{hour}/{num:02}.png"
        return picture(img,title,290,"50% 50%")
    prev_views=[
        original(6,"原版","R06　获批地编　 /　入室正面"),
        original(6,"清晨","R06　灯光版　 /　清晨正面"),
        original(8,"原版","R08　获批地编　 /　入室正面"),
        original(8,"深夜","R08　灯光版　 /　深夜正面")]
    add("原版与灯光版　/　两个 Windows 程序的同向拍摄",
        title("01 B　/　BEFORE AND AFTER","保留原来的空间","两版程序都使用 V0.2 原有的入室镜头。<br>相机高 1.50 米，向上仰 4°，垂直视野 66°。")
        +grid(prev_views,"two","gap:10px")
        +'<div style="margin-top:13px">'+note("两边均取自 1600 × 900 PNG，页面按相同比例裁切。完整 30 个落点见图鉴「原版」。原版不区分清晨与深夜。")+'</div>')

quartet=[
    item(6,"Dawn","A",0,"<b>01</b> 清晨正面　晨光穿过窗花，落在红毯上",313,"50% 39%"),
    item(6,"Dawn","B",0,"<b>02</b> 清晨反面　日光尚暖，烛芯已经泛白",313,"50% 39%"),
    item(6,"Night","A",0,"<b>03</b> 深夜正面　冷色退到墙边，祭台前的烛火领路",313,"50% 39%"),
    item(6,"Night","B",0,"<b>04</b> 深夜反面　窗光与白焰合在一处，长椅隐入暗部",313,"50% 39%")]
add("晨夜与镜像　/　R06　神位与赐福厅",title("02　/　THE CHAPEL","一扇玫瑰窗的四种光","同一台相机，固定视野，清晨与深夜分别调光。<br>F1 改变时段，T 按原版规则翻转陈设。")+grid(quartet,"two","gap:12px",cls="pair"))

weather=[]
for k,(n,t,b,explanation) in enumerate([(1,"Dawn","A","晨光下，比较床帐下方的石阶、墙砖和地面的铜栅。"),(6,"Night","B","冷光下，比较门廊石柱的斑驳、长椅的高光和红毯的旧痕。")]):
    weather.append(caption(f'R{n:02}　{names[n]}　 /　'+("清晨正面" if not k else "深夜反面"),explanation))
    weather.append(grid([item(n,t,b,d,f"<b>D{d}</b>",205) for d in range(5)],"five","gap:9px"))
add("环境状态　/　15 房 × 2 时段 × 2 面 × 5 档",title("03　/　PATINA","时间留在材质表面","[ 与 ] 逐级调节。污损只供开发预览。<br>没有接入计时、仪轨、守卫或叙事进度。")
    +''.join(weather)+f"""<div class="cut"><p>逐房固定相机，300 张实拍均有独立文件指纹。相邻污损档共 240 对，抽样亮度的平均绝对差为 <b>{visual['mae_min']:.2f}–{visual['mae_max']:.2f} / 255</b>。细微磨损请在图鉴中拖动分隔线检查。数值用于查找重复画面，污损位置与可读性另行目检。</p></div>""")

max_range=max(float(v["range"]) for v in light)
readsign=[picture("实测数据/signs/R04_Night_B_D4_Q3_"+a+".jpg",tag,403) for a,tag in [("sign","R04　反面 · 污损 4　 /　手灯关闭"),("light","同机位　 /　手灯开启")]]
add("照明约束　/　点光源与手持灯",title("04　/　LIGHT PLACEMENT","每间房预留一盏手灯","灯具依附于窗、壁龛、桌烛与火炉。<br>室内没有定向光和聚光灯。")
    +grid(readsign,"two","gap:12px")
    +grid([metric("60","处","15 个房间，各 4 个固定点光位"),metric("4 + 1","盏","每房动态上限，手灯计入"),metric(number(max_range,2),"m","运行时观测最大点光半径"),metric("600","帧","每个状态分别拍手灯开、关两张")],"four","margin-top:21px")
    +two_panels(f"""<div class="cut"><h3>五米按照射半径计</h3><p>逐灯核对 {docs("ScriptReference/Light-range","Light.range")}。手灯半径 4.5 米，贴近墙面时降低亮度。火苗、发光窗与体积光束由材质绘制，不生成额外的 Light。</p></div>""",
        """<div class="cut"><h3>隔门看见的灯也有归属</h3><p>从门口看入邻室时，部分灯位会提前亮起，随后渐入。每盏灯始终计入所属房间。看向多扇门时，整幅画面中可见的灯会超过五盏。</p></div>"""))


opts=rows("tiers")[:4]
labels=["低","中","高","极高"]
coating=[]
for i,m in enumerate(opts):
    coating.append((labels[i],["FXAA","SMAA 低","SMAA 中","SMAA 高"][i],
        "开启" if int(m["ssao"]) else "关闭",["关闭","柔和 · 低","柔和 · 中","柔和 · 高"][i],
        m['shadowTier'] if int(m['shadowTier']) else "—",m['shadowAtlas'],m['boxFace'],["环境","环境","1/3 宽","1/2 宽"][i]))
t=table(["画质","抗锯齿","接触遮蔽","点光软阴影","单面目标 px","图集边长 px","反射单面 px","水面镜像"],coating,"dense",3)
water=item(2,"Night","A",0,"R02　净足所　 /　平面反射随视线更新",373)
lumen=link("https://dev.epicgames.com/documentation/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine","Lumen")
explain=step("窗光与石墙反弹","采用 Unity URP Forward+。用半米网格预计算静态建筑内的反弹光，按昼夜调色。光束读取深度，刻画窗前的雾与浮尘。")
explain+=step("室内与水面分开处理",f'室内用{docs("Manual/urp/reflection-probes","盒投影")}与逐面更新的 HDR 立方图，高档以上增加 GGX 预滤波。净足所、水闸室、暗渠另做水面镜像。')
explain+=step("已知边界",f'这套方案替代了对 {lumen} 的需求。间接光依赖静态结构，反射盒不会逐帧追踪手持灯。移动家具后需重新烘焙。')
add("渲染方法　/　Unity 6000.6.12f1　·　URP 17　·　线性空间",
    title("05　/　REFLECTIONS","石墙留住余光，水面跟随视角","在 F2 的四档画质之间切换。<br>点光阴影优先留给辨路和建立空间层次的灯位。")
    +two_panels(water,explain,"600px 1fr",31)
    +'<div style="margin-top:21px">'+t+'</div>'
    +'<div style="margin-top:12px">'+note(f'极高档的寝殿、餐厅、主殿和厨房各有两盏投影点光，其余房间一盏。{docs("Manual/urp/shadow-resolution-urp","阴影分辨率")}列为单面请求值，实际分配受图集容量影响。')+'</div>')

diff=visual["ssim8_worst"]; benchshot=diff["native"]
demo=next(r for r in rows("pairs") if r["name"]==diff["fsr"])
detail=[]
for slug,txt,res in [(benchshot,"原生极高","2560 × 1600"),(diff["fsr"],"FSR 质量模式",demo["scaledW"]+" × "+demo["scaledH"])]:
    file="../画质对照/"+slug+".jpg"
    detail.append(picture(file,"",263,"50% 31%")+caption(txt,"内部尺寸　"+res)
        +f'<div class="crop" style="background-image:url(&quot;{safe(file)}&quot;)"></div>')
add("超分画质　/　"+state(benchshot),title("06　/　NATIVE AND FSR","放大看细部轮廓","对照 15 房各两个时段的正面 D2。<br>下排从相同位置截取，保留原图像素比例。")
    +grid(["<div>"+pair+"</div>" for pair in detail],"two","gap:21px")
    +'<div class="cut tight">'+f'<p style="font-size:18px">30 对实拍的平均亮度 SSIM 为 <b>{visual["ssim8_mean"]:.4f}</b>。本页是最低的一对，得分 <b>{diff["ssim8_luma"]:.4f}</b>。F3 将每轴内部渲染比例降到 77%，再重建到原生输出，不使用插帧。重点比较细线、高反差亮边和材质纹理。</p>'
    +note("指标使用 JPEG 的 8×8 非重叠块和 Rec.709 亮度权重，含压缩误差。这项静帧比较无法评价运动中的闪烁或拖影。")+"</div>")

profiles=[("q0","原生低"),("q1","原生中"),("q2","原生高"),("native","原生极高"),("fsr","极高 FSR")]
top=math.ceil(max(t["steady"]["avg"] for t in allp.values())/25)*25
bars=[];fpsrows=[]
for k,name in profiles:
    p=allp[k];s=p["steady"]
    bars.append(f"""<div class="bar"><div>{name}</div><div class="rail"><i style="width:{s['avg']*100/top}%"></i>
        <em style="width:{s['low1']*100/top}%"></em><u style="left:{6000/top}%"></u></div>
        <span class="blue">{s['avg']:.1f}</span><span><b>{s['low1']:.1f}</b></span></div>""")
    fpsrows.append([name,f"{p['slowest']['value']:.1f}",f"{p['weakest']['value']:.1f}",ms(s["p95"]),ms(s["p99"]),ms(s["max"]),s["over60"]])
barheading='<div class="bar note"><div>渲染方式</div><div>白线为 60 FPS　 /　横轴从 0 至 '+str(top)+' FPS</div><span class="blue">平均 FPS</span><span><b>1% Low</b></span></div>'
freq=table(["渲染方式","最慢场景均值","最低单组 1% Low","P95 ms","P99 ms","最大 ms","超时帧数"],fpsrows,"dense",3)
add("稳态性能　/　2560 × 1600　·　垂直同步关闭　·　无锁帧",title("07　/　FRAME TIME","五种配置，三十万帧","每种配置覆盖全部 300 组，分别预热 30 帧、采样 200 帧。<br>最慢场景按每组 200 帧的总时间换算。")
    +'<div class="chart">'+barheading+''.join(bars)+'</div><div style="margin-top:23px">'+freq+'</div>'
    +f'<div class="cut"><p>原生极高最慢的一组为 <b>{state(native["slowest"]["image"])}</b>。合并样本 P99 为 <b>{main["p99"]:.2f} ms</b>。稳定段共 <b>{main["over60"]:,} 帧</b>超过 60 FPS 的单帧预算，最长 <b>{main["max"]:.2f} ms</b>。</p>'
    +note("均值用总帧数除以总秒数。1% Low 用最慢 1% 帧的平均间隔换算。单组只有两帧进入尾部，较容易受系统调度影响。超时按间隔大于 1000/60 毫秒计。")+'</div>')

byroom=[]
for n in range(1,16):
    key=f"R{n:02}"
    rr=allp["native"]["rooms"][key]
    byroom.append([f"<b>{key}</b>　{names[n]}"]+[number(allp[k]["rooms"][key]["avg"])for k,_ in profiles]
        +[number(rr["low1"]),ms(rr["p99"])])
detailed=table(["房间","低","中","高","极高","极高 FSR","原生极高 1% Low","原生极高 P99 ms"],byroom,"room")
add("分房实测　/　原始分组见「逐房帧率.csv」",
    title("08　/　ROOM BY ROOM","逐房帧率","每格合并同一房间的 20 个状态，共 4,000 帧。<br>前五列性能数据为平均 FPS，末两列只统计原生极高。")
    +detailed+'<div style="margin-top:11px">'+note("清晨和深夜、正面和反面、污损 0 至 4 全部计入。FSR 单列，未与原生数据混算。静态取景配合少量镜头摆动，连续移动另测。")+'</div>')

def frame_graph():
    groups=rows("native","summary.csv")
    other=rows("fsr","summary.csv")
    check=lambda r:tuple(r[k]for k in ("room","night","back","dirt"))
    if not len(groups)==len(other)==300 or list(map(check,groups))!=list(map(check,other)):
        raise ValueError("unmatched frame sequences")
    left,top,width,height=50,39,1233,320
    maxval=max(20,5*math.ceil(max(float(r["max_ms"])for r in groups)/5))
    def y(t):return top+height*(1-float(t)/maxval)
    def x(j):return left+(j+.5)*width/300
    s=[f'<svg viewBox="0 0 1302 402" width="1302" height="402" role="img" aria-label="三百组原生极高单帧耗时分布" style="display:block;font:15px Segoe UI;fill:#a4b4c7">']
    s.append('<text x="10" y="18" fill="#d6dfe8">ms</text>')
    for r in range(15):
        start=left+r*width/15
        s.append(f'<rect x="{start:.2f}" y="{top}" width="{width/15:.2f}" height="{height}" fill="{["#151b24","#101620"][r%2]}"></rect>')
        s.append(f'<text x="{start+width/30:.2f}" y="388" text-anchor="middle">R{r+1:02}</text>')
    for t in range(0,maxval+1,5 if maxval<50 else 10):
        s.append(f'<path d="M{left} {y(t):.2f} h{width}" stroke="#2e3947"/><text x="{left-13}" y="{y(t)+5:.2f}" text-anchor="end">{t}</text>')
    s.append(f'<path d="M{left} {y(1000/60):.2f} h{width}" stroke="#eea499" stroke-width="1.5" stroke-dasharray="6 4"/>')
    s.append(f'<text x="{left+width-5}" y="{y(1000/60)-9:.2f}" fill="#ffb5a8" text-anchor="end">16.67 ms　/　60 FPS</text>')
    for j,row in enumerate(groups):
        ymax=y(row["max_ms"])
        s.append(f'<path d="M{x(j):.2f} {y(row["p50_ms"]):.2f} V {ymax:.2f}" stroke="#617689" stroke-width="2.2"/>')
        if float(row["max_ms"])>1000/60:s.append(f'<circle cx="{x(j):.2f}" cy="{ymax:.2f}" r="4.8" fill="#ffad9f"/>')
    for series,c in [(groups,"#f0ce8e"),(other,"#9bc9f7")]:
        coords=" ".join(f'{x(j):.2f},{y(a["p50_ms"]):.2f}' for j,a in enumerate(series))
        s.append(f'<polyline fill="none" points="{coords}" stroke="{c}" stroke-width="2.2" stroke-linejoin="round"/>')
    return ''.join(s)+"</svg>",max(groups,key=lambda row:float(row["max_ms"]))
chart,worstcase=frame_graph()
prefix=worstcase["room"]+"_"+("Night"if worstcase["night"]=="1"else"Dawn")+"_"+("B"if worstcase["back"]=="1"else"A")+"_D"+worstcase["dirt"]
more=""
if (raw/"repeat/summary.csv").is_file():
    repeated=rows("repeat","summary.csv")
    matched=next(r for r in repeated if all(worstcase[k]==r[k] for k in ("room","night","back","dirt")))
    more=f"复测该组最长帧为 <b>{float(matched['max_ms']):.2f} ms</b>。"
copy=f'''<div class="cut"><h3>最慢的一帧出现在{state(prefix)}</h3><p>首轮第 {worstcase["segment"]} 组，中位间隔 {float(worstcase['p50_ms']):.2f} ms，最长 <b>{float(worstcase["max_ms"]):.2f} ms</b>。{more}每条竖线的长度表示该组从中位帧到最长帧的差距。</p></div>'''
add("稳态逐组回看　/　从单帧间隔重新核算　·　每房 20 组",title("08 B　/　FRAME PACING","一帧需要多长时间","每个位置是一组，按房间及场景的测试顺序排列。<br>横坐标间距相等，纵坐标越低代表帧间隔越短。")
    +'<p style="font-size:17px;margin-bottom:7px"><b>━　原生极高中位值</b>　　 <span class="blue">━　极高 FSR 中位值</span>　　 <span style="color:#b0bdcd">│　原生中位值至最大值</span>　　 <span style="color:#ffad9f">●　原生超时组</span></p>'
    +chart+copy)



if (qa/"复测对照.csv").is_file():
    with (qa/"复测对照.csv").open("r",encoding="utf-8-sig",newline="")as f:compare_again=list(csv.DictReader(f))
    after=data("单次_repeat")
    after_fsr=data("单次_repeatFsr")
    values=[("原生　首轮",native),("原生　复测",after["profiles"]["repeat"]),
            ("FSR　首轮",fsr),("FSR　复测",after_fsr["profiles"]["repeatFsr"])]
    rerows=[]
    for key,z in values:
        m=z["steady"];tr=z["transition"]
        rerows.append([key,number(m["avg"]),number(m["low1"]),ms(m["p99"]),ms(m["max"]),
            m["over60"],ms(tr["max"]),tr["over60"]])
    again_table=table(["极高画质","平均 FPS","1% Low","P99 ms","稳态峰值 ms","稳态超时帧","切换峰值 ms","切换超时帧"],rerows,"",1)
    drift=[]
    for kind in ["native","fsr"]:
        p=sorted(abs(float(v["change_pct"]))for v in compare_again if v["profile"]==kind)
        if len(p)!=300:raise ValueError(kind+" repeat")
        drift.append((p[149]+p[150])/2)
    worst_change=max((v for v in compare_again if v["profile"]=="fsr" and int(v["segment"])>1),key=lambda v:float(v["first_switch"]))
    comparison_name=state(worst_change["room"]+"_"+("Night" if worst_change["night"]=="1"else "Dawn")+"_"+("B" if worst_change["back"]=="1"else"A")+"_D"+worst_change["dirt"])
    againNote="复测该处仍有超时帧。" if float(worst_change["again_switch"])>1000/60 else "在复测的同一处未再次超时。"
    add("重复性　/　同一 Windows 构建　·　两次独立启动　·　两种内部尺寸",
        title("08 C　/　SECOND PASS","从解压包再跑一遍","两轮使用相同的房间、时段、正反面、污损和画质顺序。<br>每行 6 万个稳态帧。切换阶段不含首次加载。")
        +again_table
        +grid([metric("600","对","通过环境状态、分辨率和渲染设置核验"),
               metric(f"{drift[0]:.2f}","%","原生逐组平均帧率相对变化绝对值的中位数"),
               metric(f"{drift[1]:.2f}","%","FSR 逐组平均帧率相对变化绝对值的中位数")],"three","margin-top:28px")
        +two_panels(f"""<div class="cut"><h3>回到首轮 FSR 切换最慢的位置</h3><p>{comparison_name}。首轮切换时最长间隔 <b>{float(worst_change["first_switch"]):.2f} ms</b>。复测为 <b>{float(worst_change["again_switch"]):.2f} ms</b>。{againNote}</p></div>""",
                    """<div class="cut"><h3>同一帧率目标，两个观察阶段</h3><p>切换从请求下达计到反射稳定，之后再预热 30 帧才进入稳态。首段另外报告。统计保留两轮结果，超时指单帧间隔超过 1000/60 毫秒。</p></div>""")
        +'<div style="margin-top:12px">'+note("每组对照见「复测对照.csv」。帧率相对变化取复测值与首轮之差，除以首轮值。主图和图鉴仍使用首轮数据。")+'</div>')

switch_info=""
tier_spikes=qa/"超时帧_levels.csv"
if tier_spikes.exists():
    with tier_spikes.open("r",encoding="utf-8-sig",newline="")as f:over=[r for r in csv.DictReader(f) if r["phase"]=="transition"]
    if over and all(int(r["segment"])==301 for r in over):switch_info=f"其中 {len(over)} 帧出现在从低档切到中档时。"
movecases=[("sunA","清晨正面 · 步行"),("sunB","清晨反面 · 持灯"),("moveA","深夜正面"),("moveB","深夜反面 · 持灯"),("moveFsr","深夜反面 · 持灯 FSR")]
trips=[]
for key,name in movecases:
    rt=routes[key]; m=rt["motion"]; e=rt["entry"]
    trips.append([name,f"{m['samples']:,}",number(m['avg']),number(m['low1']),ms(m['p99']),ms(m['max']),m['over60'],ms(e['p99'])])
motion_table=table(["路线设置","移动帧","平均 FPS","1% Low","P99 ms","最大 ms","超时帧","进房 P99 ms"],trips,"dense",3)
swt=walk["switches"];peak=max(v["priming"]["max"] for v in routes.values())
worst=min(routes[key]["motion"]["low1"]for key,_ in movecases if key!="moveFsr")
path_count=sum(p["motion"]["samples"]for p in routes.values())
add("移动实测　/　不抓图、不录屏　·　均为极高画质、污损 4",title("09　/　ON FOOT","走完原版六条路线","上层、下层、首轮绕路、奉献库、西廊、竖井。<br>使用原有角色控制器移动，记录跨门、转弯与楼梯。")
    +motion_table+grid([metric("30","/ 30","5 种设置各完成全部 6 条路线"),
        metric(f"{path_count:,}","帧","移动样本，含进入新房的前 0.4 秒"),
        metric(f"{worst:.1f}","FPS","四组原生试走中最低的 1% Low")],"three","margin-top:24px")
    +two_panels("""<div class="cut"><h3>通路与门锁单独验证</h3><p>清晨正面以 2.6 米/秒步行，其余组以 4.2 米/秒跑动。测试脚本打开门闩以便连续走完路线。另行验证了 30 个安全落点、18 段通路和未开门时的阻挡。</p></div>""",
        f"""<div class="cut"><h3>首帧、预热和跳转另算</h3><p>每条路线起步前至少停留 0.95 秒并等待反射就绪，这些准备帧最长 {peak:.1f} ms。另测 45 次选房，首载单列，其余 44 次的帧间隔 P99 为 {swt["p99"]:.2f} ms，最长 {swt["max"]:.2f} ms。</p></div>""")
    +'<div style="margin-top:12px">'+note(f"五种配置转场合计 {sum(p['transition']['over60'] for p in allp.values())} 帧超过 16.67 ms，最长 {max(p['transition']['max'] for p in allp.values()):.2f} ms。{switch_info}首次加载另计。")+'</div>')

def doorpic(key,title):
    return picture("实测数据/doors/"+key+".jpg",title,302,"50% 68%")
doorpair=[doorpic("R08_Dawn_A_D4_Q3_gate02_0","驻留中枢大厅　 /　向杂役院看"),
         doorpic("R11_Dawn_A_D4_Q3_gate02_1","驻留杂役院　 /　镜头位置不动")]
dw=visual["gate_worst"]
dest=dw["after"].split("_")[0]
door_name=state(dw["before"])+" 至 "+names[int(dest[1:])]
cross= data("门槛复核") if (qa/"门槛复核.json").is_file() else None
if cross:
    locked=cross["fixed"]; moving=cross["moving"]
    time_check=f"""<div class="cut"><h3>把一步拆成连续帧</h3><p>另用带采集脚本的复核工程，对 12 种门口情况分别慢走和锁定相机。固定机位相邻帧的最大平均绝对差为 <b>{locked['mae']['mae']:.2f} / 255</b>，慢走时最大的全画面平均亮度变化为 <b>{abs(moving['drift']['mean_delta']):.2f} / 255</b>。</p></div>"""
else:
    time_check="""<div class="cut"><h3>目检顺序</h3><p>先从中枢大厅走向杂役院，低头看几排地砖。再从授课厅走进主殿，检查红毯、烛火与长椅的明暗是否连续。静态照片只描述两端的差异。</p></div>"""
add("门槛对照　/　R08 至 R11　·　清晨正面　·　污损 4",title("10　/　AT THE THRESHOLD","跨过门槛，地砖如何接光","两张照片共享位置、焦距和朝向。<br>只改变当前房间，让灯位和反射盒完成切换。")
    +grid(doorpair,"two","gap:12px")
    +two_panels(f"""<div class="cut"><h3>18 个位置，72 组切换前后对照</h3><p>上图注意中间几排砖的冷暖变化。全部对照中变化最大的是{door_name}，平均绝对差 <b>{dw['mean']:.2f} / 255</b>。约 {dw['over35_pct']:.2f}% 的像素亮度差超过 35。</p></div>""",time_check)
    +'<div class="cut">'+note("房间反射分六个方向更新。完成预滤波后，用 20 帧渐入新的倒影。数值检查用于找出突变帧，不能排除所有视角的局部漏光、遮挡误差或反射变化。")+'</div>')

def reflection_study():
    # Historical runs are optional on a fresh replay. The final verdict always
    # comes from the latest independently captured passages.
    variants=[("A_反射强度","原强度曲线","#e69487"),("B_投影盒过渡","混合区过渡","#a7b4c7"),
              ("C_地砖高光过渡","最终交接","#e9c587")]
    base=qa/"返工记录"
    if not all((base/k/"连续过门.csv").is_file() for k,_,_ in variants):return
    traces=[]
    for folder,title_,tint in variants:
        with (base/folder/"连续过门.csv").open(encoding="utf-8-sig",newline="")as f:
            seq=[r for r in csv.DictReader(f)if r["batch"]=="3"]
        if [int(t["frame"]) for t in seq]!=list(range(1,94)):raise ValueError("S03 frame count")
        traces.append([float(t["mae"])for t in seq])
    if not all(r["room"]==("8" if int(r["frame"])<15 else "11") for r in seq):
        raise ValueError("S03 wrong room")
    def x(t):return 59+(t-1)/92*1214
    def y(v):return 229-v*59
    svg=['<svg viewBox="0 0 1302 270" width="1302" height="270" role="img" aria-label="过门前后相邻帧平均亮度绝对差" style="display:block;font:15px Segoe UI;fill:#b9c7d8">']
    svg.append('<rect x="59" y="18" width="1214" height="211" fill="#151b24"/>')
    for value in [0,1,2,3]:
        svg.append(f'<text x="40" y="{y(value)+5}" text-anchor="end">{value}</text>')
        svg.append(f'<path d="M59 {y(value)} h1214" stroke="#34404c"/>')
    for loc in [1,15,30,39,50,60,75,90]:
        svg.append(f'<text x="{x(loc):.1f}" y="256" text-anchor="middle">{loc}</text>')
    for frame,key in [(15,"切入杂役院"),(39,"旧版反射激活")]:
        svg.append(f'<path d="M{x(frame)} 18 V229" stroke="#8491a2" stroke-dasharray="4,5"/>')
        svg.append(f'<text x="{x(frame)+12:.2f}" y="39" style="font:15px Microsoft YaHei">{key}</text>')
    for values,(folder,label,tint) in zip(traces,variants):
        points=" ".join(f"{x(i+1):.1f},{y(t):.2f}" for i,t in enumerate(values))
        svg.append(f'<polyline points="{points}" fill="none" stroke="{tint}" stroke-width="2.5" stroke-linejoin="round"/>')
        svg.append(f'<circle cx="{x(39)}" cy="{y(values[38])}" r="5" fill="{tint}"/>')
    svg.append('</svg>')
    legend=''.join(f'<span style="color:{tint}">━　{label}　{max(v):.2f}　　　 </span>' for v,(_,label,tint) in zip(traces,variants))
    frames=[picture(f"返工记录/{folder}/S03_00{i}.jpg",f"{label} 　/　{i} 帧",159,"50% 94%")
            for folder,label,_ in variants[::2] for i in (38,39)]
    add("返工记录　/　S03　中枢大厅至杂役院　·　清晨反面　·　污损 4",
        title("10 B　/　REFLECTION HANDOFF","地砖暗下去的那一帧","把镜头锁在门口，比较三次实机录制。<br>图中数值是相邻帧的平均亮度绝对差，按 0–255 标度。")
        +grid(frames,"four","gap:9px")
        +'<div style="margin-top:18px;font-size:17px"><span style="float:right;color:#b9c7d8">横轴为帧序号</span>本机位峰值　　 '+legend+'</div>'
        +''.join(svg)
        +two_panels(f'''<div class="cut tight"><h3>为什么先暗一下</h3><p>原来把新反射的强度从零调起。在第 39 帧，黑色反射暂时盖住了原有的环境光。同一位置的亮度绝对差从 <b>{traces[0][38]:.2f}</b> 降到 <b>{traces[2][38]:.2f}</b>。</p></div>''',
        '''<div class="cut tight"><h3>先保留环境，再引入倒影</h3><p>先扩大探针混合区，再按地砖距离调节权重，让新倒影缓慢接手。三次使用相同位置、同一模拟步长。这些数据用于比较光影，不用于计算帧率。</p></div>'''))
reflection_study()

if cross:
    def stairs_pair(st):
        return grid([picture("实测数据/passages/"+f,tag,200,"50% 62%") for f,tag in zip((["S24_0000.jpg","S24_0224.jpg","S24_0496.jpg"] if st["batch"]==24 else st["samples"]),["起步","转折","落底"])],"three","gap:10px")
    long,mirrored,short,opposite=cross["stairs"]
    add("辨路复核　/　脚本采集　·　极高档　·　深夜污损 4",
        title("11　/　THE DESCENT","从梯顶看到最后一级","再走一次静帧没拍清楚的梯井和石阶。<br>相机随角色俯视，正反面分别走到下层。")
        +caption("石阶间至历代墓窖　 /　正面",f'实测相机下降 {long["drop"]:.2f} 米')+stairs_pair(long)
        +caption("石阶间上层至下层　 /　反面",f'实测相机下降 {opposite["drop"]:.2f} 米')+stairs_pair(opposite)
        +'<div class="cut"><p style="font-size:18px">两条楼梯正反各走一次，四次都抵达目标高度。转台与踏步间有一小处三角透缝，见 S26_0208 与 S27_0224。按获批地编保留原有几何与碰撞。复核副本带逐帧采集脚本，这些画面不参与性能采样。</p></div>')

therm=perf["hardware"]
working=[("native","原生极高"),("fsr","极高 FSR"),("levels","低、中、高合测")]
vr=table(["组别","采样数","进程专用 MiB","进程共享 MiB","显卡温度 °C","显卡功率 W","首载最长 ms"],
    [[label,therm[key]["count"],number(therm[key]["dedicated"]),number(therm[key]["shared"]),
      number(therm[key]["celsius"],0),number(therm[key]["power"]),number(perf["first"][key]["max"])] for key,label in working],"dense",0)
figures=[metric(f"{native['gpu_ms']:.2f}","ms","平均 GPU 帧时间 · FrameTimingManager"),
         metric(f"{native['transition']['p99']:.2f}","ms","原生极高 · 切换段 P99，不含首段"),
         metric(f"{native['warmup']['over60']:,}","帧","原生极高 · 9,000 帧预热中超时")]
term=""
if (qa/"单次_repeat.json").exists():
    double=data("单次_repeat")["profiles"]["repeat"]["steady"]
    term=f'再跑原生极高 300 组，均值 {double["avg"]:.1f} FPS，1% Low {double["low1"]:.1f} FPS，超时 {double["over60"]} 帧。主表保留首轮。'
else:
    term="请结合逐帧时间与多次重复测试判断性能。"
add("测试边界　/　Windows 独立播放器　·　Direct3D 12",title("12　/　TEST CONDITIONS","显存、温度与首载",f"{safe(info[2].strip().split(' with ')[0])}　 /　{safe(device)}<br>{safe(info[1].strip())}　·　{safe(info[0])}")
    +vr+grid(figures,"three","margin-top:22px")
    +f"""<div class="cut"><h3>怎样看这些峰值</h3><p>显存取 Windows PDH 对本次游戏进程的统计。温度和功率取 NVML 的整张显卡读数，约每半秒采一次。各列独立取峰，可能错过短促尖峰。首载是第一个状态准备期间的最长帧间隔。</p></div>
    <div class="cut"><h3>60 FPS 目标的适用条件</h3><p>在独立 Windows 桌面运行无边框渲染窗口，屏幕、相机和桌面尺寸均为 2560 × 1600。逐帧计时来自相邻 Update 的时间差，未测显示器扫描或输入延迟。首次加载、驱动、供电和温度可能造成卡顿。日志有 D3D12 信息队列查询提示（0x80004002），未中断采样。</p></div>
    <div class="cut tight"><p style="font-size:17px;color:var(--gold)">{term}</p></div>""")

studio=picture("实测数据/panel/R06_Dawn_A_D0_Q3_desk.jpg","",497)
shortcut=[("Tab","打开灯光台"),("F4","固定机位 / 试走"),("F1","清晨 / 深夜"),("T","翻面"),("[  ]","逐级污损"),("F","手灯"),("F2","画质档位"),("F3","原生 / 超分"),("H","隐藏提示"),("F5","截图")]
keys='<div class="keys">'+''.join(f'<div><span class="key">{k}</span>{v}</div>' for k,v in shortcut)+'</div>'
nextstep=step("先看清晨主殿","完整解压 Windows 文件夹，运行「01 清晨主殿.cmd」。按 F1 看月光，按 T 比较冷白火焰，再逐步增加污损。")
nextstep+=step("回到角色视角","按 F4 落地。单击画面，WASD 走动，鼠标环视，Shift 跑动。Esc 释放鼠标，Tab 面板右下角可以退出。")
nextstep+=step("从头开始","直接双击游戏程序从深夜寝殿开始。选择「02 清晨试走.cmd」可从同一位置看清晨。两种启动均默认原生极高。")
left=studio+'<div style="margin-top:16px;padding-top:15px;border-top:1px solid var(--rule)"><p style="font-size:17px">同房同面结束观景会回到进入前的位置。换房或翻面后从安全落点继续。<br>灯光台已执行 319 项状态与控制逻辑检查，覆盖全部 300 种组合。</p></div>'
add("查看实机　/　level-lighting-v0.2　·　审核基线 b615ae24",title("13　/　FIELD GUIDE","亲自看一遍","完整素材与原始测量保存在本地交付目录。<br>图鉴与两段影片均可离线查看。")
    +two_panels(left,nextstep+'<div class="cut">'+keys+'</div>',"795px 1fr",34))

css=(Path(__file__).with_name("报告.css")).read_text(encoding="utf-8-sig")
book=[]
for idx,(subtitle,body,kind) in enumerate(pages,1):
    stamp=ymd if idx==1 else "V 0.2"
    book.append(f'<section class="page {kind}" data-p="{idx}"><article>{body}</article><footer><span>{subtitle}</span><span>{stamp}　　　 {idx:02}　 /　 {len(pages):02}</span></footer></section>')
target=qa/"灯光验收报告.html"
target.write_text('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>圆与莫比乌斯环 · V0.2 灯光验收报告</title><style>'+css+
       '</style></head><body>'+"\n".join(book)+'</body></html>',encoding="utf-8")
print(target,len(pages),"pages")
