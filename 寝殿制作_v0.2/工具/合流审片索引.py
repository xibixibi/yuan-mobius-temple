"""python -B 合流审片索引.py B05b  —  single-batch offline review, no media generation."""
import csv
import html
import json
import os
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote

W = Path(__file__).resolve().parents[1]


def guard():
    try:
        os.lstat(W.parent / "环境暂停.flag")
    except FileNotFoundError:
        return
    raise SystemExit("暂停")


def esc(value):
    return html.escape(str(value), quote=True)


def note(value):
    return '<p>' + esc(value) + '</p>'


def grid(items):
    body = "".join(items)
    return '<div class="grid">' + body + '</div>' if body else note("本组未找到对应图像。")


def panel(title, body, opened=False):
    return '<details' + (' open' if opened else '') + '><summary>' + esc(title) + '</summary>' + body + '</details>'


def groups(rows, *fields):
    result = defaultdict(list)
    for row in rows:
        result[tuple(row.get(k) for k in fields)].append(row)
    return result


def state(row):
    hour = row.get("hour", "")
    return f'{dict(Dawn="清晨", Night="夜间").get(hour, hour)} {row.get("face","")} · D{row.get("dirt","")}'


def pose_label(pose):
    return re.sub(r'^(Dawn|Night)(\d)([AB])$', lambda m:
                  ("清晨" if m[1] == "Dawn" else "夜间") + f' {m[3]} · D{m[2]}', pose)


class Links(HTMLParser):
    """Inspect the final markup independently, including fragment targets."""
    def __init__(self):
        super().__init__()
        self.refs, self.ids = set(), set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src"):
                self.refs.add(value)
            if key == "id":
                self.ids.add(value)


class Sheet:
    def __init__(self, version):
        guard()
        if not re.fullmatch(r"[A-Z][0-9]{2}[a-z0-9]*", version):
            raise ValueError("版本目录名无效")
        self.version = version
        self.root = W / "取证" / version
        if self.root.resolve() != self.root or not self.root.is_dir():
            raise ValueError("版本目录不存在或重定向")
        self.sections, self.missing = [], set()

    def existing(self, name):
        guard()
        if not name or any(c in name for c in ":\\?#\r\n") or any(
                part in ("", ".", "..") for part in name.split("/")):
            raise ValueError("不允许跨目录或外部链接")
        p = self.root / name
        if p.is_file() and p.resolve() == p and p.stat().st_size:
            return p

    def data(self, name, optional=False):
        path = self.existing(name)
        if path:
            with path.open(encoding="utf-8-sig", newline="") as src:
                if name.endswith(".csv"):
                    rows = list(csv.DictReader(src, strict=True))
                    if any(None in r or None in r.values() for r in rows):
                        raise ValueError("表格未写完 " + name)
                    return rows
                if name.endswith(".json"):
                    return json.load(src)
                return src.read()
        if not optional:
            self.missing.add(name)
        return [] if name.endswith(".csv") else {} if name.endswith(".json") else ""

    def link(self, name, title, film=False):
        if not self.existing(name):
            return ""
        return f'<a class="{"movie" if film else "file"}" href="{quote(name)}">{esc(title)}</a>'

    def refs(self, folder, *names):
        return "".join(self.link(folder + "/" + name, name) for name in names)

    def videos(self, folder):
        guard()
        path = self.root / folder
        if path.resolve() != path:
            raise ValueError("影片目录重定向")
        movies = sorted(p.name for p in path.glob("*.mp4") if self.existing(folder + "/" + p.name))
        if not movies:
            self.missing.add(folder + "/*.mp4")
        return "".join(self.link(folder + "/" + f, "▶  " + f, True) for f in movies)

    def image(self, folder, name, title):
        if not name:
            return ""
        if not re.fullmatch(r"[^/\\:]+[.](jpg|jpeg|png)", name, re.I):
            raise ValueError("图名无效")
        ref = folder + "/" + name
        if not self.existing(ref):
            self.missing.add(ref)
            return ""
        url = quote(ref)
        return (f'<figure><a class="zoom" href="{url}"><img src="{url}" alt="{esc(title)}" '
                f'loading="lazy" decoding="async"></a><figcaption>{esc(title)}</figcaption></figure>')

    def add(self, label, title, intro, content):
        self.sections.append((label, title, note(intro) + content))

    def entry(self, stands):
        first = next((r for r in stands if (r["hour"], r["face"], r["dirt"]) == ("Dawn", "A", "0")), None)
        if first:
            text = "定点站姿 · " + state(first) + f' · 眼高 {first["eyeHeight"]} m · 垂直视角 {first["vfov"]}°'
            self.add("初见", "清晨门内", "站位取自控制器落脚，朝向与视角由审查脚本指定。实际启动首帧见双入口。",
                     self.image("review", first["file"], text) + self.refs("review", "review.csv") + self.link("比光.html","查看原光与 LD_06 对照"))
        else:
            self.add("初见", "清晨门内", "缺少清晨 A 面 D0 站姿记录。", "")
        content = ""
        for folder, title in (("entry", "样板入口"), ("entryOriginal", "原入口")):
            summary = self.data(folder + "/summary.json", True)
            session = self.data(folder + "/session.txt", True) or summary.get("session", "")
            mode = re.search(r"\bmode=(\w+)", session)
            method = {"sample":"本地快捷方式", "original":"直接启动原程序", "replay":"按快捷方式参数启动"}.get(
                mode[1] if mode else "", "未见启动方式记录")
            rows = [r for r in self.data(folder + "/entry.csv") if r["image"]]
            images = []
            seen = set()
            for key, label in (("first","首帧"), ("ready","场景就绪"), ("walk","步行"), ("turned","转头"), ("last","末帧")):
                r = summary.get(key) or {}
                if not r.get("image"):
                    continue
                seen.add(r["image"])
                images.append(self.image(folder, r["image"], f'{label} · F{r["frame"]}'))
            if rows:
                for row in (rows[0], rows[-1]):
                    if row["image"] not in seen:
                        seen.add(row["image"])
                        images.append(self.image(folder, row["image"], f'窗口采样 · F{row["frame"]}'))
            content += (f'<h3>{title}　<small>{esc(method)}</small></h3>' + self.videos(folder)
                        + self.refs(folder, "session.txt", "summary.json", "entry.csv") + grid(images))
        self.add("双入口", "实际启动与普通输入", "窗口帧尾回读。影片按记录时间保持截图，两次采样之间没有补拍画面。", content)

    def routes(self):
        routes = self.data("visit/visit.csv")
        content = self.videos("visit") + self.refs("visit", "visit.csv")
        for key, title, nodes in (("care","盥洗、柜门与柜内", (3,7,8,9)), ("study","书桌与椅后", (5,6,8)),
                                  ("cord","床侧与记岁绳", (1,3,5)), ("shade","床侧另一向", (1,2))):
            rows = [r for r in routes if r["route"] == key and r["file"]]
            body = ""
            for (pose,), part in groups(rows, "pose").items():
                anchors = {int(r["node"]):r for r in part}
                selected = [anchors[i] for i in nodes if i in anchors] or [part[-1]]
                body += '<h4>' + esc(pose_label(pose)) + '</h4>' + grid(
                    self.image("visit", r["file"], f'节点 {r["node"]} · 步 {r["tick"]}') for r in selected)
            content += panel(title + " · " + key, body or note("未见本段图像。"), key == "care")
        self.add("日常", "四条日常动线", "visit 以测试输入驱动角色控制器，每段重置起点。按 60 Hz 物理步采样，视线跟随指定目标。", content)
        frames = self.data("access/access_frames.csv")
        content = self.videos("access") + self.refs("access", "access.csv", "access_ticks.csv", "access_frames.csv", "comparison.json", "clearance.json")
        for (face, item), part in groups(frames, "face", "id").items():
            pictures = []
            for (phase,), seq in groups(part, "phase").items():
                if phase not in ("in_stool", "in_door", "arrive", "out_stool", "out_door", "exit"):
                    continue
                r = seq[len(seq)//2]
                pictures.append(self.image("access", r["file"], f'{phase} · 步 {r["tick"]} · 眼位 Y {float(r["eyeY"]):.3f} m'))
            content += panel(f'{face} 面 · {dict(zip(("51","52"),("床内","衣柜"))).get(item,item)} · {item}', grid(pictures))
        self.add("藏点", "床内与衣柜进退", "access 使用控制器与测试输入，按 50 Hz 物理步记录。逐步位置、眼位和接地状态可查原表。", content)

    def retreat(self):
        content = ""
        for folder, title in (("retreat","半步直退与收步"), ("retreatTurn","边退边转与低头")):
            report = self.data(folder + "/retreat.json")
            cap = folder + "/capture"
            routes = report.get("routes", [])
            tags = []
            if report.get("guide_free") is True and not any(r.get("hint") for r in routes) and routes:
                tags.append("无提示")
            elif any(r.get("hint") for r in routes):
                tags.append("记录含方向提示")
            else:
                tags.append("提示状态未核实")
            tags.append("无手灯" if report.get("torch_off") is True else "手灯状态未核实")
            content += (f'<h3>{title}　<small>{len(routes)} 条 · {" · ".join(tags)}</small></h3>'
                        + self.videos(cap) + self.refs(folder, "retreat.json") + self.refs(cap, "retreat_runs.csv", "retreat.csv"))
            evidence = self.data(folder + "/carpet.json")
            if evidence:
                content += self.refs(folder, "carpet.json")
                if not evidence["pass"]:
                    boundary = self.data(folder + "/boundary.json")
                    if boundary:
                        level = boundary["levels"]["0"]
                        n = level["counts"]["rim_ticks"]
                        m = sum(len(x["hem_below_radius_ticks"]) for x in level["per_run"].values())
                        content += note(f"留审　四趟直接切回井环时，圆周每帧取 64 点检出 {n} 帧部分越出毯边。按整圈到边界最近距离复算有 {m} 帧。中心点均在毯上。半径 270 毫米的控制器投影不能证明鞋底触石。") + self.refs(folder, "boundary.json")
                    else:
                        content += note("留审　投毯检验发现越界。")
            for r in routes:
                side = r["side"]
                label = (f'#{r["run"]}　' + ("清晨" if r["dirt"] == 0 else "夜间") + f' D{r["dirt"]}　{side} → '
                         + ("B" if side == "A" else "A") + ("　下一帧后退" if r["immediate"] else "　原位观察")
                         + f'　{100*r["back_m"]:.1f} cm')
                keys = (("after","翻面当帧"), ("observe","停留观察"), ("reverse","后退末帧"), ("still","退后站定"),
                        ("feet","俯看脚下"), ("turn","转身"), ("look","辨认去路"), ("return_ring","回到环毯"), ("end","结束站位"))
                body = grid(self.image(cap, r.get(k), t) for k,t in keys)
                if r.get("failure"):
                    body = note("原始记录　" + str(r["failure"])) + body
                content += panel(label, body, r["run"] == 0)
        self.add("翻面", "灯龛原位与退转", "测试输入驱动长按交互与角色控制器，按运行段切开窗口回读。距离为沿原朝向的后退投影。", content)

    def transit(self):
        content = ""
        for folder, title in (("walkVideo","过门与回程"), ("prayer","祈祷与翻面")):
            rows = self.data(folder + "/transit.csv")
            content += f'<h3>{title}</h3>' + self.videos(folder) + self.refs(folder, "transit.csv")
            for (run,), part in groups([r for r in rows if r["photo"]], "run").items():
                chosen = {}
                for (room, side, night, dirt), seq in groups(part, "room","back","night","dirt").items():
                    for r in (seq[0], seq[-1]):
                        chosen[int(r["frame"])] = r
                content += grid(self.image(folder, r["photo"], f'#{run} · F{n} · R{int(r["room"]):02} · '
                            + ("B" if r["back"]=="True" else "A") + (" 夜" if r["night"]=="True" else " 晨") + f' D{r["dirt"]}')
                            for n,r in sorted(chosen.items()))
        self.add("过门", "过门与祈祷", "控制器按测试路径实走，画面由检查相机回读。过门组包含脚本切态，祈祷组使用长按交互。", content)
        if self.existing("film/film.csv") or (self.root / "film").is_dir():
            content = self.videos("film") + self.refs("film", "film.csv")
            if content:
                self.add("摄影", "摄影轨道", "摄影脚本指定眼位、视角和时间。该组供构图审看。", content)

    def lighting(self, stands):
        content = self.refs("review", "review.csv")
        states = {(r["hour"], r["face"], r["dirt"]):r for r in stands}
        for hour in ("Dawn", "Night"):
            for face in "AB":
                items = [states[(hour, face, str(i))] for i in range(5) if (hour,face,str(i)) in states]
                if items:
                    content += '<h4>' + ("清晨" if hour=="Dawn" else "夜间") + ' ' + face + '</h4>' + grid(
                        self.image("review", r["file"], f'D{r["dirt"]} · EV {r["exposure"]}') for r in items)
        self.add("20 态", "晨夜、双面与污损", f'从 review 的站姿记录读取 {len(states)} 个状态。按 D0 至 D4 排列，保留各自曝光值。', content)
        for folder, title, intro in (
            ("light","分光","摄影检查按同一机位分组。通道以原始 pass 为准，探针及反射可能保留其他贡献。"),
            ("dirt","污染往返","摄影检查按机位和曝光方式分组。Locked 为固定曝光，Natural 为场景曝光，按实录顺序查看升降。")):
            cap = folder + "/capture"
            rows = self.data(cap + "/isolate.csv")
            body = self.refs(folder,"check.json") + self.refs(cap, "isolate.csv","probe.csv","sources.csv","transport.csv")
            for (series,), part in groups(rows, "series").items():
                body += '<h3>' + esc(series) + '</h3>'
                keys = ("view",) if folder=="light" else ("view","pass")
                for key, seq in groups(part, *keys).items():
                    items = (self.image(cap, r["file"], (r["pass"] if folder=="light" else f'步 {r["step"]} · D{r["dirt"]}')
                                        + f' · EV {r["stackEV"]}') for r in seq)
                    body += panel(" · ".join(key) + f'　{len(seq)} 张', grid(items))
            self.add(title,title,intro,body)

    def performance(self):
        folder = "visibleDX/capture"
        short = self.data(folder + "/short.json")
        dx = self.data(folder + "/result.json")
        chain = dx.get("chain", {})
        content = self.refs(folder, "short.json","result.json","visible.txt","display.txt","timeline.csv","visible.csv","dxgi.csv")
        if short:
            content += note(" · ".join(str(short[k]) for k in ("gpu","api","mode") if k in short))
            content += '<table><tr><th>主相机帧尾</th><th>秒</th><th>平均 FPS</th><th>1% Low</th><th>最长 ms</th></tr>'
            for key, label in (("all_phases","全段"), ("walk","行走"), ("transition","切态"), ("warmup","预热")):
                if key in short:
                    content += '<tr><th>' + label + '</th>' + "".join(
                        '<td>' + esc(short[key].get(k,"—")) + '</td>' for k in ("seconds","fps","low1","max_ms")) + '</tr>'
            content += '</table>'
        if dx:
            if dx.get("batch",self.version)!=self.version or dx.get("group","visibleDX")!="visibleDX":
                raise ValueError("DXGI 数据版本或组名不符")
            if short and any(short.get(k)!=dx.get(k) for k in ("build","pid","hwnd")):
                raise ValueError("前台与交换链来源不一致")
            present = dx.get("present", {})
            stats = [f'交换链 {chain.get("width","?")} × {chain.get("height","?")}',
                     f'提交计数速率 {dx.get("submission",{}).get("rate_hz","—")} Hz',
                     f'呈现记录 {present.get("support","—")}', f'缺口 {len(present.get("gaps",[]))} 处']
            if dx.get("calibration"):
                stats.append("含校准停顿")
            if present.get("complete") and not dx.get("calibration") and present.get("adjacent",{}).get("low1") is not None:
                stats += [f'呈现 {present["observed_changes_hz"]:.2f} FPS',f'1% Low {present["adjacent"]["low1"]:.2f} FPS']
            content += note(" · ".join(stats)) + self.link(folder + "/呈现.html","前台呈现时间线")
        content += grid(self.image(folder, name, caption) for name, caption in
                        (("first.png","计时前回读"),("last.png","计时结束回读")))
        self.add("短测", "前台短测与交换链", "主相机帧尾按引擎墙钟计时。DXGI 轮询单列，提交速率不可代替屏幕帧率。短测不覆盖长时间稳定性。", content)

    def render(self):
        stands = [r for r in self.data("review/review.csv") if r["mode"]=="standing" and r["view"]=="Stand"]
        self.entry(stands)
        self.routes()
        self.retreat()
        self.transit()
        self.lighting(stands)
        self.performance()
        nav, body = "", ""
        for i,(label,title,content) in enumerate(self.sections,1):
            nav += f'<a href="#s{i}">{esc(label)}</a>'
            body += f'<section id="s{i}"><h2><small>{i:02}</small>　{esc(title)}</h2>{content}</section>'
        if self.missing:
            body += panel("未收录的缺件 · " + str(len(self.missing)), note("　/　".join(sorted(self.missing))))
        page = (HEAD.replace("@batch@",self.version) + '<nav>' + nav + '</nav>' + body + FOOT)
        check = Links()
        check.feed(page)
        check.close()
        for ref in check.refs:
            if not (ref[1:] in check.ids if ref.startswith("#") else self.existing(unquote(ref))):
                raise ValueError("无效链接 " + ref)
        guard()
        return page


HEAD = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'">
<title>寝殿 · @batch@ 同版审片</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#141514;color:#f2ebdc;font:15px/1.65 "Microsoft YaHei",sans-serif}
main{max-width:1540px;padding:3.5vw 4vw 9vh;margin:auto}h1,h2{font-family:STSong,SimSun,serif;font-weight:500;margin:0;line-height:1.4}
h1{font-size:clamp(30px,4vw,58px);margin-top:12px}h2{font-size:clamp(23px,2.2vw,34px)}h3{margin:1.5em 0 .4em}h4{margin:1em 0 0}
p,figcaption{color:#c7c5bb}p{max-width:75em;margin:.7em 0 1.3em}a,summary,small,button{color:#e6bf85}small{font:14px/1.5 sans-serif}
a{text-decoration:none}a:hover,summary:hover,button:hover{color:white;text-decoration:underline}
nav{position:sticky;top:0;z-index:1;background:#141514f7;display:flex;gap:24px;padding:16px 0;overflow:auto;white-space:nowrap;border-bottom:1px solid #544d40}
section{padding:38px 0;border-bottom:1px solid #4e473c;scroll-margin-top:48px}
.grid{display:grid;gap:18px 14px;grid-template-columns:repeat(auto-fit,minmax(min(275px,100%),1fr));margin:16px 0}
figure{margin:0;min-width:0}img{display:block;width:100%;height:auto;cursor:zoom-in;background:#252522}
figcaption{font-size:13px;margin:.4em 0;overflow-wrap:anywhere}.file,.movie{display:inline-block;margin:4px 15px 8px 0;overflow-wrap:anywhere;max-width:100%}
.movie,button{border:1px solid #7e6949;padding:.4em .8em;border-radius:4px;background:transparent;font:inherit}
summary,button{cursor:pointer}summary{padding:12px 0}details{margin-top:6px;border-top:1px solid #353631}
table{font-size:clamp(11px,2.7vw,15px);width:100%;max-width:860px;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:.65em .3em;border-bottom:1px solid #43453e}th:first-child{text-align:left}
dialog{background:#101110;color:#f1e6d6;border:0;padding:12px;width:96vw;max-width:96vw;max-height:98vh}
dialog::backdrop{background:#000d}dialog img{max-height:80vh;object-fit:contain;cursor:default}
footer{display:flex;align-items:center;justify-content:center;gap:10px;flex-wrap:wrap;margin-top:8px}
</style></head><body><main><header><small>圆与莫比乌斯环　/　R01　/　@batch@</small><h1>寝殿　同版审片</h1>
<p>按取证来源分组。点击画面放大，左右键浏览同组，Esc 返回。影片直接打开本地文件。记录只供审看。</p></header>"""

FOOT = """</main><dialog aria-label="查看原图"><img alt=""><footer>
<button id="prev">上一张</button><span></span><a id="raw" target="_blank" rel="noopener">原图</a>
<button id="next">下一张</button><button id="close">关闭</button></footer></dialog>
<script>
const d=document.querySelector('dialog'),big=d.querySelector('img'),caption=d.querySelector('span');
let group=[],i=0;
function show(step){
 i=(i+step+group.length)%group.length;
 const a=group[i]; big.src=a.href; big.alt=a.querySelector('img').alt;
 d.querySelector('#raw').href=a.href; caption.textContent=big.alt+'　'+(i+1)+' / '+group.length;
}
document.addEventListener('click',e=>{
 const a=e.target.closest('.zoom');
 if(!a||e.ctrlKey||e.metaKey||e.shiftKey||!d.showModal)return;
 e.preventDefault();group=Array.from((a.closest('.grid')||a.closest('section')).querySelectorAll('.zoom'));
 i=group.indexOf(a);show(0);d.showModal();
});
d.querySelector('#prev').onclick=()=>show(-1);d.querySelector('#next').onclick=()=>show(1);
d.querySelector('#close').onclick=()=>d.close();
d.onkeydown=e=>{if(e.key==='ArrowLeft')show(-1);if(e.key==='ArrowRight')show(1)};
</script></body></html>"""


if __name__ == "__main__":
    guard()
    if len(sys.argv)!=2:
        raise SystemExit("python -B 合流审片索引.py B05b")
    sheet = Sheet(sys.argv[1])
    page = sheet.render()
    guard()
    with (sheet.root/"审片.html").open("x", encoding="utf-8") as f:
        f.write(page)
    guard()
    print(sheet.version, "审片.html", "分组",len(sheet.sections),"缺件",len(sheet.missing))
