"""Offline verification of the V0.2 environment player and its acceptance captures.

Run with Python 3.10+, NumPy and Pillow. Never edits an image or a test log.
All values are recomputed from the Windows player measurements.
"""
import argparse, csv, hashlib, itertools, json, math, re, statistics
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image

ARGS=argparse.ArgumentParser()
ARGS.add_argument("release",type=Path,help="Folder containing 高清实机 and 验收")
ARGS.add_argument("--part",choices=("image","perf","walk","repeat","repeatFsr","all"),default="all")
args=ARGS.parse_args()
root=args.release.resolve()
qa=root/"验收"
raw=qa/"实测数据"
checks=[]
failures=[]
def performance(ok,message):
    # Keep all metrics for diagnosis. Any miss still fails the batch at exit.
    if not ok:
        failures.append(message)
        print("FAIL",message,flush=True)
def demand(ok,message):
    if not ok:
        raise RuntimeError(message)
def passed(message):
    checks.append(message)
    print("PASS",message,flush=True)
def csv_in(path,name=None):
    f=raw/path/name if name else path
    with f.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))
def player(tag,need="STUDIO PASS"):
    log=(raw/tag/"player.log").read_text(encoding="utf-8-sig",errors="replace")
    demand(need in log and not re.search(r"(Exception:|STUDIO FAIL|Shader error|Render Graph Execution error|^ERROR:|out of memory)",log,re.I|re.M),tag+" log")
def write_csv(name,items):
    with (qa/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
def metric(v):
    return round(float(v),4)
def remember(name,data):
    (qa/(name+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
def pose(row):
    return tuple(row[k] for k in ["position","yaw","pitch","roll","fov"])
def info(tag,count):
    player(tag)
    rows=csv_in(tag,"measure.csv")
    demand(len(rows)==count and len(set(r["name"]for r in rows))==count,"duplicate or missing rows "+tag)
    for r in rows:
        name=r["name"]
        q=int(re.search(r"_Q(\d)",name)[1])
        up="_FSR" in name
        require=[0<float(r["range"])<=5,int(r["per_room_max"])<=5,int(r["currentLights"])==4+int(r["hand"]),
                 int(r["active"])>=int(r["currentLights"]),int(r["casters"])>150,int(r["soft"])>0 if q else int(r["soft"])==0,
                 int(r["shadowAtlas"])==(1024,2048,2048,4096)[q],int(r["shadowTier"])==(0,256,512,1024)[q],
                 int(r["shadowDistance"])==(12,18,24,32)[q],int(r["boxFace"])==32<<q,
                 int(r["ggx"])==int(q>=2),int(r["ssao"])==int(q>0),float(r["scale"])==(.77 if up else 1.),
                 int(r["settledFrames"])>=12,int(r["width"])>0,int(r["height"])>0]
        if name[:3] in ("R02","R13","R14"):
            require.append(int(r["waterW"])>0 if q>=2 else int(r["waterW"])==0)
        if tag in ("album","pairs","tiers","panel"):
            require.extend([int(r["width"])==2560,int(r["height"])==1600,
                            (r["scaledW"],r["scaledH"])==(("1971","1231") if up else ("2560","1600"))])
        demand(all(require),f"render conditions {name} {require}")
    passed(f"{tag} {count} renders, cameras and lighting conditions")
    return rows
def imagedata(path,row,stride=6):
    with Image.open(path) as photo:
        demand(photo.size==(int(row["width"]),int(row["height"])) and photo.mode=="RGB",str(path))
        rgb=np.asarray(photo)[::stride,::stride].astype(np.float32)
    lum=rgb[:,:,0]*.2126+rgb[:,:,1]*.7152+rgb[:,:,2]*.0722
    demand(float(lum.std())>4.5 and float(lum.max()-lum.min())>38,"flat image "+str(path))
    demand(float(np.mean((rgb[:,:,0]>240)&(rgb[:,:,2]>240)&(rgb[:,:,1]<14)))<.001,"fallback magenta "+str(path))
    return lum
def ssim8(a,b):
    """Mean luminance SSIM on non-overlapping 8x8 blocks, no resizing or mask."""
    def blocks(x):
        h,w=x.shape
        return x.reshape(h//8,8,w//8,8)
    def avg(x):return np.mean(x,axis=(1,3))
    x,y=blocks(a),blocks(b)
    m1,m2=avg(x),avg(y)
    v1,v2=avg(x*x)-m1*m1,avg(y*y)-m2*m2
    cov=avg(x*y)-m1*m2
    c1,c2=(.01*255)**2,(.03*255)**2
    index=(2*m1*m2+c1)*(2*cov+c2)/((m1*m1+m2*m2+c1)*(v1+v2+c2))
    return metric(index.mean())
def image_tests():
    rows=info("album",300)
    stills=root/"高清实机"; compare=root/"画质对照"
    labels={f"R{i:02}_{t}_{b}_D{d}_Q3" for i,t,b,d in itertools.product(range(1,16),("Dawn","Night"),"AB",range(5))}
    demand(labels==set(r["name"]for r in rows)==set(f.stem for f in stills.glob("*.jpg")),"state matrix")
    views=defaultdict(set);file_ids=set();shots=[];deltas=[]
    for row in rows:
        name=row["name"]; path=stills/(name+".jpg")
        views[name[:3]].add(pose(row));file_ids.add(hashlib.sha256(path.read_bytes()).digest())
        y=imagedata(path,row,5)
        diff=None
        if "_D0_" not in name:
            demand(last[:11]==name[:11] and int(last[-4])+1==int(name[-4]),"grime order")
            diff=metric(np.abs(y-previous).mean());deltas.append(diff)
        shots.append(dict(image=name,mean=metric(y.mean()),black_pct=metric(100*(y<4).mean()),
                          white_pct=metric(100*(y>=250).mean()),contrast_sd=metric(y.std()),previous_grime_mae=diff))
        previous,last=y,name
    demand(len(file_ids)==300 and len(views)==15 and all(len(v)==1 for v in views.values()),"duplicate image or changed pose")
    demand(len(deltas)==240 and min(deltas)>.10,"missing weather progression")
    write_csv("画面检查.csv",shots)
    passed("15 fixed views, 300 unique full-size frames, 240 dirt transitions")
    pairs=info("pairs",60)
    sim=[]
    for a,b in zip(pairs[::2],pairs[1::2]):
        demand(pose(a)==pose(b) and a["name"]+"_FSR"==b["name"],"FSR pair")
        left,right=(imagedata(compare/(r["name"]+".jpg"),r,1)for r in(a,b))
        sim.append(dict(native=a["name"],fsr=b["name"],ssim8_luma=ssim8(left,right),mae_luma=metric(np.abs(left-right).mean())))
    write_csv("超分画面对照.csv",sim)
    tiers=info("tiers",12)
    for row in tiers:imagedata(compare/"四档"/(row["name"]+".jpg"),row)
    for i in range(0,len(tiers),4):
        quartet=tiers[i:i+4]
        demand(len({pose(x) for x in quartet})==1 and all(r["name"].endswith(f"_Q{j}") for j,r in enumerate(quartet)),"preset poses/order")
    for row in info("panel",3):imagedata(raw/"panel"/(row["name"]+".jpg"),row)
    for group,count in [("signs",600),("sign-front",8),("landing",60)]:
        rs=info(group,count)
        for i,r in enumerate(rs):
            imagedata(raw/group/(r["name"]+".jpg"),r)
            if group.startswith("sign"):
                demand(int(r["hand"])==i%2,"unexpected hand light")
                if i%2:demand(pose(r)==pose(rs[i-1]) and r["name"].replace("_light","_sign")==rs[i-1]["name"],"sign angle")
    gates=info("doors",144);changes=[]
    for a,b in zip(gates[::2],gates[1::2]):
        demand(pose(a)==pose(b) and a["name"][3:-1]==b["name"][3:-1],"gate pose")
        v,w=(imagedata(raw/"doors"/(r["name"]+".jpg"),r)for r in(a,b))
        d=np.abs(w-v)
        changes.append(dict(before=a["name"],after=b["name"],mean=metric(np.mean(d)),p95=metric(np.percentile(d,95)),over35_pct=metric(100*(d>35).mean())))
    write_csv("门槛同机位.csv",changes)
    demand(len(changes)==72 and max(z["mean"]for z in changes)<8 and max(z["over35_pct"]for z in changes)<5,"crossing window")
    levels=[s["mean"]for s in shots]
    ssim=[d["ssim8_luma"]for d in sim]
    res=dict(stills=300,cameras=15,letters=608,landing=60,doors=72,mae_min=min(deltas),mae_max=max(deltas),
             luma_min=min(levels),luma_max=max(levels),black_pct=max(s["black_pct"]for s in shots),
             white_pct=max(s["white_pct"]for s in shots),gate_worst=max(changes,key=lambda d:d["mean"]),
             ssim8_min=min(ssim),ssim8_mean=metric(statistics.mean(ssim)),ssim8_max=max(ssim),ssim8_worst=min(sim,key=lambda s:s["ssim8_luma"]))
    passed("72 threshold pairs, 30 full-resolution FSR comparisons")
    remember("画面统计",res);print(json.dumps(res,ensure_ascii=False))

def summarize(times):
    a=np.array(times,dtype=np.float64)
    demand(len(a)>0 and np.all(np.isfinite(a)) and a.min()>0,"lost sample")
    ordered=np.sort(a);last=ordered[-max(1,math.ceil(len(a)*.01)):]
    d={"samples":len(a),"avg":metric(1000/a.mean()),"low1":metric(1000/last.mean()),
       "p50":metric(np.percentile(a,50)),"p95":metric(np.percentile(a,95)),
       "p99":metric(np.percentile(a,99)),"max":metric(ordered[-1]),
       "over60":int((a>1000/60).sum()),"seconds":metric(a.sum()/1000)}
    d["under_budget_pct"]=metric(100-100*d["over60"]/len(a))
    return d

def hardware(tag):
    snapshots=csv_in(tag,"adapter.csv")
    demand(len(snapshots)>10,"missing hardware samples "+tag)
    def peak(key):return max(float(r[key])for r in snapshots if r[key]!="")
    return dict(count=len(snapshots),dedicated=peak("player_dedicated_mib"),shared=peak("player_shared_mib"),
                celsius=peak("device_temp_C"),power=peak("device_power_W"),duration=peak("elapsed_s"))

def fps(tag):
    report=(raw/tag/"run.log").read_text(encoding="utf-8-sig")
    demand("exit=0" in report and "RTX 5070 Laptop" in report and "frame_timing=True"in report and "Direct3D 12"in report,tag)
    player(tag,"Shutdown")
    rows=csv_in(tag,"summary.csv")
    tiers=range(3) if tag=="levels" else [3]
    up=tag in ("fsr","repeatFsr")
    combos=set(itertools.product(tiers,range(1,16),range(2),range(2),range(5)))
    meta={int(r["segment"]):r for r in rows}
    demand(len(meta)==len(rows)==len(combos),tag+" number of states")
    frames=defaultdict(list);metrics=defaultdict(list);by_room=defaultdict(list)
    spikes=[];first=[]
    with (raw/tag/"frames.csv").open(encoding="utf-8-sig",newline="") as data:
        for f in csv.DictReader(data):
            s=int(f["segment"]);r=meta[s];q=int(r["quality"]);v=float(f["interval_ms"]);phase=f["phase"]
            if phase=="transition" and s==1:first.append(v)
            else:metrics[q,phase].append(v)
            if phase=="steady":
                by_room[q,r["room"]].append(v)
                frames[s].append(v)
            if v>1000/60 and not (s==1 and phase=="transition"):
                spikes.append(dict(segment=s,room=r["room"],night=r["night"],face=r["back"],grime=r["dirt"],
                                   tier=q,phase=phase,unity_frame=f["unity_frame"],time_ms=metric(v),gc=f["gc0_count"]))
    for i,r in meta.items():
        q=int(r["quality"])
        combos.remove((q,int(r["room"][1:]),int(r["night"]),int(r["back"]),int(r["dirt"])))
        demand(len(frames[i])==int(r["steady_frames"])==200 and int(r["warmup_frames"])==30,tag+" segment length")
        demand(r["screen_w"]==r["camera_w"]==r["desktop_w"]=="2560" and
               r["screen_h"]==r["camera_h"]==r["desktop_h"]=="1600",tag+" resolution")
        demand(r["vsync"]=="0" and r["target_fps"]=="-1" and int(r["urp_fsr"])==int(r["fsr_requested"])==up and
               math.isclose(float(r["urp_render_scale"]),.77 if up else 1.,abs_tol=.0001),tag+" URP")
        demand(abs(200000/sum(frames[i])-float(r["mean_fps"]))<.001,"frame ledger differs from player "+tag)
    demand(not combos,tag+" missing states")
    if spikes:write_csv("超时帧_"+tag+".csv",spikes)
    reports={}
    for q in tiers:
        group=[r for r in rows if int(r["quality"])==q]
        label=f"q{q}" if tag=="levels" else tag
        stable=summarize(metrics[q,"steady"]);turn=summarize(metrics[q,"transition"])
        warm=summarize(metrics[q,"warmup"])
        demand(stable["samples"]==60000 and warm["samples"]==9000,label+" sample count")
        def worst(key):
            r=min(group,key=lambda x:float(x[key]))
            return dict(image=r["room"]+"_"+("Night"if r["night"]=="1"else"Dawn")+"_"+("B"if r["back"]=="1"else"A")+"_D"+r["dirt"],value=metric(r[key]),segment=int(r["segment"]))
        per_room={r:summarize(v) for (tier,r),v in sorted(by_room.items())if tier==q}
        data=dict(steady=stable,transition=turn,warmup=warm,slowest=worst("mean_fps"),weakest=worst("low_1pct_fps"),
                  cpu_ms=metric(statistics.mean(float(r["cpu_mean_ms"]) for r in group if int(r["cpu_n"])>0)),
                  gpu_ms=metric(statistics.mean(float(r["gpu_mean_ms"]) for r in group if int(r["gpu_n"])>0)),
                  scenes_under_60=sum(float(r["mean_fps"])<60 for r in group),
                  scenes_low1_under_60=sum(float(r["low_1pct_fps"])<60 for r in group),rooms=per_room)
        demand(len(per_room)==15,label+" incomplete room coverage")
        performance(data["scenes_under_60"]==0 and stable["low1"]>=60 and stable["p99"]<=1000/60,
                    f"{label} failed performance goal, {data['scenes_under_60']} scenes under 60, low1={stable['low1']}, p99={stable['p99']}")
        reports[label]=data
        passed(f"{label} recorded 300 states, {stable['samples']} steady frames, mean {stable['avg']}, 1% low {stable['low1']}, >16.67ms {stable['over60']}")
    return reports,hardware(tag),summarize(first)

def perf_tests():
    all_profiles={};memory={};startup={}
    for tag in ["native","fsr","levels"]:
        prof,memory[tag],startup[tag]=fps(tag)
        all_profiles.update(prof)
    lines=[]
    for profile,values in all_profiles.items():
        for room,metrics in values["rooms"].items():lines.append({"room":room,"profile":profile,**metrics})
    write_csv("逐房帧率.csv",lines)
    remember("性能统计",dict(profiles=all_profiles,hardware=memory,first=startup))

def walk_tests():
    gate=(raw/"walk"/"gate.txt").read_text(encoding="utf-8-sig")
    result=(raw/"walk"/"walk.txt").read_text(encoding="utf-8-sig")
    demand("FAIL" not in gate and gate.count("PASS")>=12 and result.count("落脚 ")==30 and result.count("：走通，")==18 and "挡住的是 中枢大厅_门扇" in result,"physics, masks and layout")
    player("actions");actions=(raw/"actions"/"controls.txt").read_text(encoding="utf-8-sig").splitlines()
    demand(len(actions)==319 and all(a.startswith("PASS")for a in actions),"settings panel acceptance")
    passed("30 landings, 18 routes, blocked door, 319 controls")
    for tag,expected in [("default","R01 night=True tripod=False cc=True"),("opening","R01 night=False tripod=False cc=True"),("chapel","R06 night=False tripod=True cc=False")]:
        player(tag)
        text=(raw/tag/"launch.txt").read_text(encoding="utf-8-sig")
        demand(expected in text and "size=2560x1600 mode=FullScreenWindow" in text and "ggx=True" in text,tag+" launch")
    passed("Three native-resolution, borderless launches")
    drive={}
    for tag,back,hand,fsr,night in [
            ("moveA",False,False,False,True), ("moveB",True,True,False,True), ("moveFsr",True,True,True,True),
            ("sunA",False,False,False,False), ("sunB",True,True,False,False)]:
        player(tag)
        summary=(raw/tag/"motion.txt").read_text(encoding="utf-8-sig")
        demand("DRIVE 6/6 roomMask=7FFF"in summary and "captures=0" in summary and
               f"hand={hand}" in summary and f"back={back}" in summary and f"fsr={fsr}" in summary and f"night={night}" in summary,tag+" route flags")
        moving=[];entry=[];priming=[];seen=set();peak=0
        for r in csv_in(tag,"motion.csv"):
            v=float(r["interval_ms"]);seen.add(int(r["room"]))
            peak=max(peak,int(r["peak_lights"]))
            if r["phase"]=="0":priming.append(v);continue
            moving.append(v)
            if r["phase"]=="1":entry.append(v)
        demand(seen==set(range(1,16)) and peak==(5 if hand else 4),tag+" coverage or light budget")
        d=dict(motion=summarize(moving),entry=summarize(entry),priming=summarize(priming),gpu=hardware(tag),peak=peak)
        drive[tag]=d
        performance(d["motion"]["low1"]>=60 and d["motion"]["p99"]<=1000/60,
                    f"{tag} failed moving performance, low1={d['motion']['low1']}, p99={d['motion']['p99']}")
        passed(f"{tag} recorded 6 routes, {len(moving)} moving frames, {d['motion']['avg']} FPS")
    player("switch")
    cases=csv_in("switch","switches.csv")
    changes=defaultdict(list)
    for r in cases:changes[int(r["pass"]),int(r["room"])].append(r)
    demand(len(changes)==45 and all(any(r["ready"]=="1" for r in rows)for rows in changes.values()),"reflection queue")
    sw=summarize([float(r["ms"])for r in cases if not(r["pass"]=="1" and r["room"]=="1")])
    remember("试走统计",dict(routes=drive,switches=sw))
    passed("45 inter-room switches including initial load")
    for v,n in [("film",29),("guide",34)]:
        player(v)
        data=csv_in(v,"reel.csv" if v=="film" else "guide.csv")
        demand(len(data)==n,v+" cut list")
        if v=="film":demand(len({r["state"][:3]for r in data})==15,"room reel missing an interior")
    passed("29 cinematic cuts and a 34-second walk recorded in game")

def match_reruns():
    audited=[]
    keys=("room","night","back","dirt","quality","urp_fsr","screen_w","screen_h","urp_render_scale")
    for tag,repeat in [("native","repeat"),("fsr","repeatFsr")]:
        a,b=(csv_in(label,"summary.csv")for label in (tag,repeat))
        demand(len(a)==len(b)==300,repeat+" rows")
        seen=set()
        for x,y in zip(a,b):
            k=tuple(x[i]for i in keys)
            demand(k==tuple(y[i]for i in keys) and k not in seen and x["segment"]==y["segment"],repeat+" mismatched repeat")
            seen.add(k)
            a1,b1=(float(z["mean_fps"])for z in (x,y))
            audited.append(dict(profile=tag,segment=x["segment"],room=x["room"],night=x["night"],back=x["back"],
                dirt=x["dirt"],first_fps=metric(a1),again_fps=metric(b1),change_pct=metric(100*(b1/a1-1)),
                first_low1=metric(x["low_1pct_fps"]),again_low1=metric(y["low_1pct_fps"]),
                first_max=metric(x["max_ms"]),again_max=metric(y["max_ms"]),
                first_switch=metric(x["transition_max_ms"]),again_switch=metric(y["transition_max_ms"])))
        passed(f"{tag} vs {repeat}: 300 matching scenes and render settings")
    write_csv("复测对照.csv",audited)

if __name__=="__main__":
    if args.part in ("image","all"):image_tests()
    if args.part in ("perf","all"):perf_tests()
    if args.part in ("walk","all"):walk_tests()
    for rerun in ["repeat","repeatFsr"]:
        if args.part==rerun or (args.part=="all" and (raw/rerun).is_dir()):
            profiles,memory,cold=fps(rerun)
            remember("单次_"+rerun,dict(profiles=profiles,memory=memory,cold=cold))
    if args.part=="all":
        if all((raw/t).is_dir()for t in ("repeat","repeatFsr")):match_reruns()
        (qa/"回归结果.txt").write_text("".join("PASS "+s+"\n"for s in checks)+"".join("FAIL "+s+"\n"for s in failures),encoding="utf-8")
    if failures:
        raise SystemExit(f"{len(failures)} failed performance goals. Review recorded measurements.")
