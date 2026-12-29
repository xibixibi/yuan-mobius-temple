"""python -B -X utf8 终审索引.py B06a [--check]. Read one capture batch only."""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

sys.dont_write_bytecode = True
from 合流审片索引 import Sheet, Links, HEAD, FOOT, esc, grid, guard, groups, note, panel, pose_label, state

GROUPS = ("review","entry","entryOriginal","visit","access","footing","duo","site","verify","walk",
          "smoke","original","visibleDX","cycle","retreat","retreatTurn")
TICKS = (180,216,240,300,336)


def need(ok, message):
    if not ok:
        raise ValueError(message)


class Final(Sheet):
    def __init__(self, version):
        super().__init__(version)
        self.omitted, self.records, self.valid, self.hashes = {}, {}, {}, {}
        self.assembly = self.data("assembly.sha256", True).strip().lower()

    def digest(self, name):
        if name not in self.hashes:
            path = self.existing(name)
            need(path, "缺少摘要来源")
            h = hashlib.sha256()
            with path.open("rb") as src:
                while True:
                    guard()
                    chunk = src.read(1024*1024)
                    if not chunk:
                        break
                    h.update(chunk)
            self.hashes[name] = h.hexdigest()
        return self.hashes[name]

    def matched(self, name, digest):
        need(digest and self.digest(name)==digest.lower(), "文件摘要不符")

    def evidence(self, group, pattern=""):
        text = self.data(group+"/player.log")
        need(text and not re.search(r"Exception:|ENV FAIL|STUDIO FAIL|Crash!!!",text), "未见正常日志")
        m = re.search(pattern, text, re.M) if pattern else True
        need(m, "未见完成记录")
        return m

    def table(self, name):
        rows = self.data(name)
        need(rows, "表格缺失或未写完")
        return rows

    def photo(self, folder, row, title, field="file"):
        name = row.get(field, "")
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.jpg", name):
            return ""
        path = self.existing(folder+"/"+name)
        if path and path.stat().st_size>32:
            with path.open("rb") as f:
                start = f.read(2)
                f.seek(-2,2)
                if start==b"\xff\xd8" and f.read(2)==b"\xff\xd9":
                    return self.image(folder, name, title)
        self.omitted[folder+"/"+name] = "图片缺失或未写完"
        return ""

    def film(self, group, folder, source, title, shots):
        key = folder+"/"+self.version+"_"+group
        try:
            manifest = self.data(key+".json",True)
            need(manifest and manifest["batch"]==self.version and manifest["group"]==group
                 and manifest["frames"]==shots and shots>0, "缺少匹配影片清单")
            need(re.fullmatch("[0-9a-f]{64}",self.assembly) and manifest["assembly"].lower()==self.assembly,
                 "程序集不符")
            self.matched(folder+"/"+source,manifest["csv"])
            self.matched(key+".mp4",manifest["sha256"])
            if group.startswith("retreat"):
                need(manifest.get("source_errors")==0 and not manifest["recorded_failures"] and
                     manifest["route_status"]=="SOURCE_RECORDED_NO_ERRORS", "源路线有异常")
                self.matched(group+"/player.log",manifest["source_log_sha256"])
                self.matched(folder+"/retreat_runs.csv",manifest["run_csv_sha256"])
            return self.link(key+".mp4","▶  "+title,True)
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            self.omitted[group+" 影片"]="缺少成片或核验不符"
            return ""

    def standing(self):
        rows=self.table("review/review.csv")
        m=self.evidence("review",r"^R01_REVIEW frames=(\d+) standing=(\d+)")
        poses=[r for r in rows if r["mode"]=="standing" and r["view"]=="Stand"]
        need(len(rows)==int(m[1]) and len(poses)==int(m[2]),"站姿记录数量不符")
        cards={}
        for r in poses:
            k=(r["hour"],r["face"],r["dirt"])
            need(k not in cards and r["grounded"]=="True" and r["vfov"]=="66" and
                 r["quality"]=="3" and r["fsr"]=="False" and abs(float(r["footX"]))<.001 and
                 abs(float(r["footZ"])+15.11)<.001,"站姿或画质不符")
            cards[k]=self.photo("review",r,f'{state(r)} · 眼高 {r["eyeHeight"]} m · 66°')
        hero=cards.get(("Dawn","A","0"))
        if hero:
            self.add("首眼","门内初见","清晨 A · D0　站姿定点，按落脚后的眼高取景。实际窗口首帧另列。",hero)
        else:
            self.omitted["首眼"]="缺少指定站姿"
        body=self.refs("review","review.csv")
        for hour in ("Dawn","Night"):
            for face in "AB":
                pictures=[cards.get((hour,face,str(i))) for i in range(5)]
                if any(pictures):
                    body+=panel(("清晨 " if hour=="Dawn" else "夜间 ")+face+" 面",grid(p for p in pictures if p))
        need(any(cards.values()),"无可用站姿")
        return ("站姿","同位晨夜与污损",f"可查 {sum(map(bool,cards.values()))} 张站姿图。按面与污损档位排列。",body)

    def launch(self,group):
        folder=group+"/"
        sample=group=="entry"
        rows=self.table(folder+"entry.csv")
        session=self.data(folder+"session.txt").strip()
        expected=("sample","replay") if sample else ("original",)
        mode=re.search(r"\bmode=(\w+)",session)
        need(mode and mode[1] in expected and re.search(r"\bexit=0\b",session),"启动方式或退出记录不符")
        photos={r["image"]:r for r in rows if r["image"]}
        need(photos and len({r["build"] for r in rows})==1 and rows[0]["build"] and
             all(int(b["frame"])==int(a["frame"])+1 and float(b["seconds"])>float(a["seconds"])
                 for a,b in zip(rows,rows[1:])),"入口帧序不符")
        summary=self.data(folder+"summary.json",True)
        if summary:
            self.matched(folder+"entry.csv",summary["csv_sha256"])
            need(summary["session"]==session and summary["build"]==rows[0]["build"] and
                 summary["frames"]==len(rows) and summary["photos"]==len(photos),"入口摘要不符")
        items=[]
        seen=set()
        for key,label in (("first","首帧"),("ready","就绪"),("walk","移动输入"),("turned","转头")):
            item=rows[0] if key=="first" else (summary.get(key) or {})
            ref=item.get("image")
            if ref and ref not in seen and ref in photos and item["frame"]==photos[ref]["frame"]:
                items.append(self.photo(group,photos[ref],f'{label} · F{item["frame"]}',"image"))
                seen.add(ref)
        if not any(items):
            r=next(iter(photos.values()))
            items=[self.photo(group,r,f'窗口记录 · F{r["frame"]}',"image")]
        body=self.film(group,group,"entry.csv","入口回放",len(photos))
        body+=self.refs(group,"session.txt","entry.csv","summary.json")
        label="样板入口" if sample else "原入口"
        method={"sample":"快捷方式","replay":"复用快捷方式参数","original":"原程序直接启动"}[mode[1]]
        if (self.root/"工程/portable.csv").is_file() and mode[1]!="replay":
            method="便携包 · 01 开始寝殿样板间" if sample else "便携包 · 02 原版试走"
        return (label,label,method+" · 普通窗口输入记录。回放按采样时间保留静帧。",body+grid(items))

    def visit(self):
        rows=self.table("visit/visit.csv")
        photos=[r for r in rows if r["file"]]
        m=self.evidence("visit",r"^R01_VISIT routes=16 errors=0 frames=(\d+)")
        need(len(photos)==int(m[1]),"实走图片数量不符")
        body=self.film("visit","visit","visit.csv","四条生活动线",len(photos))+self.refs("visit","visit.csv")
        care=groups([r for r in photos if r["route"]=="care"],"pose","tick")
        for pose in ("Dawn0A","Dawn0B","Night4A","Night4B"):
            cards=[]
            for tick in TICKS:
                match=care.get((pose,str(tick)),[])
                if len(match)!=1:
                    self.omitted[pose+" "+str(tick)]="指定步缺失或重复"
                    continue
                r=match[0]
                if r["file"]!=f'{pose}_care_{int(r["node"]):02}_{tick:04}.jpg':
                    self.omitted[pose+" "+str(tick)]="图名与脚步不符"
                    continue
                cards.append(self.photo("visit",r,f'步 {tick} · 眼高 {float(r["eyeY"])-float(r["y"]):.2f} m'))
            if any(cards):
                body+='<h3>'+esc(pose_label(pose))+'</h3>'+grid(cards)
        for key,title in (("study","书桌与椅后"),("cord","床侧与记岁绳"),("shade","内帐")):
            seq=[r for r in photos if r["route"]==key]
            if seq:
                body+=panel(title,grid(self.photo("visit",v[len(v)//2],pose_label(k[0])+" · "+key)
                                      for k,v in groups(seq,"pose").items()))
        return ("近看","盥洗台到柜前 · 正常视距","控制器测试输入，按 60 Hz 物理步记录。选取 180、216、240、300、336 步，末段包含蹲入动作。点击原图，在同组内用左右键比较。",body)

    def movement(self,group):
        access=group=="access"
        name="access_frames.csv" if access else "footing_ticks.csv"
        rows=self.table(group+"/"+group+".csv")
        need(all(r["pass"]=="1" for r in rows),"存在未通过分段")
        pictures=[r for r in self.table(group+"/"+name) if r["file"]]
        if access:
            self.evidence(group,r"^R01_ACCESS routes=4 errors=0")
            m=self.evidence(group,r"^R01_ACCESS_PHOTOS frames=(\d+) failed=0")
            need(all(r["status"]=="ok" for r in pictures),"藏点图像记录异常")
            body=self.film(group,group,name,"双面藏点进退",len(pictures))
        else:
            m=self.evidence(group,r"^R01_FOOTING routes=10 errors=0 frames=(\d+)")
            body=""
        need(len(pictures)==int(m[1]),"图像数量不符")
        body+=self.refs(group,group+".csv",name)
        if access and self.data(group+"/access_ticks.csv",True):
            body+=self.refs(group,"access_ticks.csv")
        for (face,item), seq in groups(pictures,"face","id" if access else "route").items():
            key="phase" if access else "direction"
            cards=[]
            for (k,), part in groups(seq,key).items():
                if k in ("spawn","settle"):
                    continue
                r=part[len(part)//2]
                cards.append(self.photo(group,r,f'{k} · 步 {r["tick"]}'))
            if any(cards):
                body+=panel(f'{face} 面 · {dict(zip(("51","52"),("床内","衣柜"))).get(item,item)}',grid(cards))
        return (("藏点","藏点进退","控制器测试输入 · 50 Hz 物理步与眼位。",body) if access else
                ("落脚","床阶与日常落脚","控制器步行，采用脚下观察机位。接地、碰撞和脚高见逐步表。",body))

    def photo_set(self):
        rows=self.table("duo/environment.csv")
        m=self.evidence("duo",r"^ENV PASS (\d+) frames \d+x\d+ gray=False")
        need(len(rows)==int(m[1]),"摄影数量不符")
        body=self.refs("duo","environment.csv")
        for (hour,face,dirt),part in groups(rows,"hour","face","dirt").items():
            imgs=[self.photo("duo",r,r["view"]) for r in part if r["room"]=="R01" and r["gray"]=="0"]
            if any(imgs):
                body+=panel(state(part[0]),grid(imgs))
        return ("摄影","空间与陈设","指定摄影机位，供构图对照。",body)

    def technical(self,group):
        if group in ("smoke","original"):
            line=self.data(group+"/launch.txt").strip()
            self.evidence(group,r"^STUDIO PASS Launch R01 ")
            need(line.startswith("R01 ") and all(k in line for k in
                 ("cc=True","tripod=False","batch=False","grounded=True","ggx=True")),"启动检查记录不全")
            return self.link(group+"/launch.txt","样板启动检查" if group=="smoke" else "原程序启动检查")
        if group=="walk":
            text=self.data("walk/walk.txt")
            need("== 正面 ==" in text and "== 反面 ==" in text and "结算灯" in text
                 and not re.search("不对|失败|出错",text),"步行检查缺项")
            return self.link("walk/walk.txt","原有步行功能记录")
        if group=="site":
            rows=self.table("site/site.csv")
            m=self.evidence("site",r"^SITE CHECK total=(\d+) review=0")
            need(len(rows)==int(m[1]) and all(r["result"]=="PASS" for r in rows),"点位记录不符")
            return self.link("site/site.csv",f"点位记录 · {len(rows)} 项")
        rows=self.table("verify/qa.csv")
        m=self.evidence("verify",r"^R01_AUDIT checks=(\d+) errors=0")
        need(len(rows)==int(m[1]) and all(r["pass"]=="1" for r in rows),"专项记录不符")
        body=self.link("verify/qa.csv",f"专项检查 · {len(rows)} 项")
        if self.data("verify/walked.csv",True):
            body+=self.link("verify/walked.csv","专项脚点")
        return body

    def local_page(self,folder,name,label):
        rel=folder+"/"+name
        page=self.data(rel,True)
        if (self.version not in page or "</html>" not in page.lower() or
            re.search(r'''(?:href|src)\s*=\s*["'](?:[a-z]+:|[/\\])''',page,re.I)):
            self.omitted[rel]="缺页或版本不匹配"
            return ""
        return self.link(rel,label)

    def cycle(self):
        r=self.data("cycle/cycle.json")
        need(r and r["version"]==self.version and r.get("group","cycle")=="cycle" and len(r["stages"])==18,
             "同点复核摘要不符")
        self.evidence("cycle",rf'^R01_CYCLE frames={int(r["frames"])} pictures={int(r["pictures"])} stages=18 pid={int(r["pid"])} ')
        status=self.data("cycle/status.txt")
        need(f'pid={r["pid"]} exit=0 ' in status,"退出记录不符")
        self.matched("cycle/capture/cycle.csv",r["sha256"]["csv"])
        self.matched("cycle/player.log",r["sha256"]["log"])
        pics=r["sha256"]["images"]
        need(len(pics)==r["pictures"] and set(pics)=={s["file"] for part in r["stages"] for s in part["shots"]},
             "同点图片清单不符")
        for name,digest in pics.items():
            need(re.fullmatch(r"c\d+_[A-Za-z]+_[A-Za-z]+_f\d+\.jpg",name),"同点图名不符")
            self.matched("cycle/capture/"+name,digest)
        body=self.local_page("cycle","cycle.html","打开同点往返") + self.refs("cycle","cycle.json","capture/cycle.csv")
        return ("同点","同点往返与回望",f'专项测试输入 · {r["frames"]} 帧，{r["pictures"]} 张窗口回读。逐阶段复看灯光与反射，截图开销计入实时时钟。',body)

    def dx(self):
        folder="visibleDX/capture"
        result=self.data(folder+"/result.json")
        short=self.data(folder+"/short.json")
        need(result and result["batch"]==self.version and result["group"]=="visibleDX" and
             not result["calibration"] and short and all(short[k]==result[k] for k in ("pid","build","hwnd")),
             "前台短测来源不符")
        need(f'pid={result["pid"]} exit=0 ' in self.data("visibleDX/status.txt"),"前台退出记录不符")
        self.evidence("visibleDX",r"^R01_VISIBLE PASS frames=\d+ callbacks=\d+ pid=\d+")
        for name in ("short.json","visible.csv","dxgi.csv","timeline.csv"):
            self.matched(folder+"/"+name,result["sha256"][name])
        body=self.local_page(folder,"呈现.html","打开呈现时序") + self.refs(folder,"result.json","short.json")
        return ("短测","前台与交换链",f'取证窗口 {result["seconds"]:.2f} 秒 · DXGI 记录 {result["present"]["support"]}。引擎帧尾与呈现统计分列，短测不覆盖持续表现。',body)

    def return_video(self,group):
        n=4 if group=="retreatTurn" else 8
        key="turnFeet" if n==4 else "reference"
        cap=group+"/capture"
        m=self.evidence(group,rf"^R01_RETREAT runs={n} frames=(\d+) errors=0 source=window halfStep=True group={key} guide=False torch=False")
        report=self.data(group+"/retreat.json")
        need(report and report["group"]==key and report["guide_free"] is True and report["torch_off"] is True
             and report["pictures"]==int(m[1]) and report["passed"]==len(report["routes"])==n,
             "复核摘要缺失或不符")
        self.matched(cap+"/retreat.csv",report["sha256"])
        # No blind image, filename, correspondence table, source CSV or per-route answer is emitted.
        return self.film(group,cap,"retreat.csv","退转实走 · 四段" if n==4 else "退步实走 · 八段",int(m[1]))

    def collect(self,group):
        if group=="review": return self.standing()
        if group in ("entry","entryOriginal"): return self.launch(group)
        if group=="visit": return self.visit()
        if group in ("access","footing"): return self.movement(group)
        if group=="duo": return self.photo_set()
        if group=="cycle": return self.cycle()
        if group=="visibleDX": return self.dx()
        if group.startswith("retreat"): return self.return_video(group)
        return self.technical(group)

    def render(self):
        guard()
        checks,returns="", ""
        for group in GROUPS:
            guard()
            if not (self.root/group).is_dir():
                self.omitted[group]="未见本组"
                continue
            before=len(self.sections)
            try:
                value=self.collect(group)
                need(value,"未找到已核验材料")
                if isinstance(value,tuple):
                    if group=="review":
                        self.records["standing"]=value
                    else:
                        self.add(*value)
                elif group.startswith("retreat"):
                    returns+=value
                else:
                    checks+=value
                self.valid[group]=True
            except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,csv.Error) as exc:
                del self.sections[before:]
                self.omitted[group]=str(exc) if type(exc) is ValueError else "缺件或记录未完成"
        if "standing" in self.records:
            self.add(*self.records["standing"])
        if checks:
            self.add("检查","点位、启动与通行","原始技术检查记录，供独立复核。",checks)
        nav,body="",""
        for i,(label,title,content) in enumerate(self.sections,1):
            nav+=f'<a href="#s{i}">{esc(label)}</a>'
            body+=f'<section id="s{i}"><h2><small>{i:02}</small>　{esc(title)}</h2>{content}</section>'
        if returns:
            body+='<aside>'+panel("仅限盲评封存后查看 · 回程实走",
                note("两组均为测试输入驱动的控制器实走，按分段窗口截图时间回放。请先封存全部原位判断。")+returns)+'</aside>'
        blind=self.root/"原位盲图"
        status="请由独立验收负责人单独发放。" if blind.is_dir() and blind.resolve()==blind else "本版暂未见该目录，请联系独立验收负责人。"
        header=HEAD.split("<header>")[0].replace("@batch@",self.version).replace("同版审片","实机终审")
        style="""
        <style>aside{margin:28px 0;border:1px solid #886d46;padding:18px 24px;border-radius:5px}
        aside details{border:none;margin:0}aside summary{font-size:18px}
        h1{font-size:clamp(28px,4vw,48px)}header{border-bottom:1px solid #735d42}
        header strong{color:#f3cf8b}main>details>summary{font-size:19px;padding:20px 0}
        main>details>nav{background:#141514}section .grid{grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr))}
        section h3+.grid{grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr))}
        </style>"""
        header=header.replace("</head>",style+"</head>")
        intro=f"""<header><small>圆与莫比乌斯环　/　R01　/　{self.version}</small>
        <h1>先做原位盲评</h1>
        <p>未接触回程路线的新评审只看四张无提示原位图。请独立记录判断与不确定性，允许回答“无法判断”。由验收负责人封存判断后，再对照同版实走。内部图像盲评不能推算人类首次试玩成功率。</p>
        <aside><strong>单独目录　原位盲图/</strong><p>{status}本页不展示盲图或对应关系。</p></aside></header>"""
        contents=(panel("判断已封存后，展开同版实机终审资料",'<nav>'+nav+'</nav>'+
                        note("点击图片放大，左右键切换同组，Esc 返回。只收录本次生成时可核对的资料，缺组不代表评审结果。")+body)
                  if body else note("尚无可收录的同版资料。"))
        page=header+intro+contents+FOOT
        parser=Links()
        parser.feed(page)
        parser.close()
        for ref in parser.refs:
            name=unquote(ref)
            if name.startswith("#"):
                need(name[1:] in parser.ids,"页内导航错误")
                continue
            group=name.partition("/")[0]
            need(group in self.valid and self.existing(name) and "盲" not in name,"链接越界或不可用")
            need(not group.startswith("retreat") or name.endswith(".mp4"),"回程仅可收录影片")
        self.files={unquote(ref) for ref in parser.refs if not ref.startswith("#")}
        guard()
        return page


if __name__=="__main__":
    guard()
    p=argparse.ArgumentParser()
    p.add_argument("version")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    sheet=Final(args.version)
    page=sheet.render()
    if not args.check:
        need(sheet.valid,"没有可核验的材料，未创建审片页")
        guard()
        with (sheet.root/"审片.html").open("x",encoding="utf-8") as stream:
            stream.write(page)
    guard()
    print(json.dumps(dict(version=args.version,check=args.check,groups=list(sheet.valid),
                          images=sum(f.endswith(".jpg") for f in sheet.files),
                          movies=sum(f.endswith(".mp4") for f in sheet.files),
                          reports=sorted(f for f in sheet.files if f.endswith(".html")),
                          skipped=sheet.omitted),ensure_ascii=False))
