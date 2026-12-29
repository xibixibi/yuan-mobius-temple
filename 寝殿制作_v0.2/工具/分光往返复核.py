"""Offline M6/M7 audit. Usage: python -B 分光往返复核.py B05 light|dirt"""
import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
W = Path(__file__).resolve().parents[1]
stop = W.parent / "环境暂停.flag"
out = {"ok": False, "errors": [], "errorCount": 0}


def guard():
    if stop.exists():
        raise RuntimeError("环境暂停.flag")


def check(ok, reason):
    if not ok:
        out["errorCount"] += 1
        if len(out["errors"]) < 32:
            out["errors"].append(reason)


def near(a, b):
    return math.isclose(float(a), float(b), abs_tol=0.00011)


def main(version, kind):
    guard()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", version) or kind not in ("light", "dirt"):
        raise ValueError("参数应为版本号及 light 或 dirt")
    from PIL import Image, ImageChops, ImageStat
    base = W / "取证" / version / kind
    folder = base / "capture"
    light = kind == "light"
    n = 252 if light else 352
    out.update(version=version, kind=kind, expected=n,
               limits=["仅核记录和 JPEG。不能证明完整动态、真实性能、玩家可达或主观可辨。",
                       "分光保留原探针与材质等残余。合并通道不能拆为单灯烘焙。",
                       "锁曝光仍有饱和度、受光和材质变化。时序差值不直接证明残影。"])

    def read(name):
        guard()
        with (folder / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    rows, lamps, maps, samples = map(read, ("isolate", "sources", "transport", "probe"))
    files = {p.name for p in folder.glob("*.jpg")}
    indexed = {r["file"] for r in rows}
    out.update(rows=len(rows), jpg=len(files), lamps=len(lamps), probes=len(samples), maps=len(maps),
               missing=sorted(indexed-files)[:10], extra=sorted(files-indexed)[:10])
    check(files == indexed and len(rows) == len(indexed) == n, "图表数量或文件不符")
    log = (base / "player.log").read_text(encoding="utf-8-sig", errors="replace")
    check(f"R01_ISOLATE set={kind} frames={n} expected={n}" in log and "STUDIO FAIL" not in log, "完成日志不符")
    check(len(maps) == (2 if light else 0), "烘焙清单数量")
    if light:
        check({r["binding"] for r in maps} == {"_YVault", "_YBedroomBounce"}, "烘焙清单缺项")
        for m in maps:
            check(all(int(m["nonzero"+c]) > 0 for c in "RGBA"), "体纹理空通道")
    sources = defaultdict(list)
    for l in lamps:
        sources[l["file"]].append(l)
    check(len(lamps) == n*5 and set(sources) == indexed, "灯表不符")
    probe = {(p["series"], int(p["step"]), int(p["frame"])): p for p in samples}
    check(len(probe) == len(samples), "重复探针记录")
    passes = {"All":15, "NoPoints":0, "Point0":1, "Point1":2, "Point2":4, "Point3":8,
              "NoRG":15, "NoSkyGB":15, "NoPointsR":0, "NoPointsRG":0}
    labels = ["床帐主烛", "床帐辅烛", "起点灯龛", "门牌灯芯"]
    groups = defaultdict(dict)
    poses = {}
    pose_delta = ev_delta = 0.0
    for i, r in enumerate(rows):
        guard()
        file, s, v, p = (r[k] for k in ("file", "series", "view", "pass"))
        j, f = int(r["step"]), int(r["frame"])
        d = (0 if j == 0 else 4) if light else 4-abs(4-j)
        hour, face = r["hour"], r["face"]
        hand = light and j == 2
        check(file == f"{i:03}_{s}_s{j}_D{d}_{v}_{p}.jpg" and int(r["dirt"]) == d and
              s.endswith("_"+hour+"_"+face) and r["quality"]=="3" and r["fsr"]=="False"
              and near(r["clock"], 4) and r["hand"] == str(hand), "状态 "+file)
        key = (s, v)
        check((j, p) not in groups[key], "重复 "+file)
        groups[key][j,p] = file
        xyz = [float(r[k]) for k in "eyeX eyeY eyeZ aimX aimY aimZ vfov".split()]
        delta = max(abs(x-y) for x,y in zip(xyz, poses.setdefault(key, xyz)))
        pose_delta = max(pose_delta, delta)
        check(delta < 1e-4 and all(map(math.isfinite, xyz)), "非同位 "+file)
        fixed = .6 if hour == "Night" else .39
        raw = fixed-.013*d
        ev = raw if light or p=="Natural" else fixed
        ev_delta = max(ev_delta, abs(float(r["stackEV"])-ev))
        check(near(r["rawEV"], raw) and near(r["profileEV"], ev) and near(r["stackEV"], ev), "曝光 "+file)
        q = probe.get((s,j,f), {})
        check(all(q.get(k)==r[k] for k in ("ready","edge","ggx","probeLive","probeUpdate","hand","hour","face","dirt")), "探针帧 "+file)
        if p in ("First","Blend"):
            check(q.get("age")==("1" if p=="First" else "28"), "换档时序 "+file)
        else:
            check(r["ready"]==r["ggx"]==r["probeLive"]=="True" and r["edge"]=="256", "未稳定 "+file)
        mask = passes.get(p,15)
        zero = {"NoRG":"RG","NoSkyGB":"GB","NoPointsR":"R","NoPointsRG":"RG"}.get(p,"keep")
        check(int(r["pointMask"])==mask and r["zeroChannels"]==zero and r["apertureMuted"]==str(p=="NoSkyGB"), "分光 "+file)
        ls = sorted(sources[file],key=lambda z:int(z["bit"]))
        check([int(l["bit"]) for l in ls]==[1,2,4,8,16], "灯位 "+file)
        for k,l in enumerate(ls):
            on = bool(mask & (1<<k)) if k<4 else hand
            check(l["enabled"] == str(on) and l["type"]=="Point" and 0<float(l["range"])<=5.001
                  and (not on or float(l["power"])>0) and (k>=4 or l["name"].endswith(labels[k])), "灯态 "+file)
    out.update(maxPoseError=pose_delta, maxEVError=ev_delta, decoded=0, differences={},
               metric="每对为全图和中心320×320的 PIL L 绝对差均值，8位。光源差均与 All 比，Point0–3 与 NoPoints 比。往返依次为 0→4→0 八个相邻差、0/1/2/3 四个同档回程差、各步锁定与原生差、1–8 步初帧及混合帧对稳态差。")
    series = ["M6_Dawn_A","M6_Night_B"] if light else ["M7_"+a+"_"+b for a in ("Dawn","Night") for b in "AB"]
    check({s for s,v in groups}==set(series), "系列缺失")
    for s in series:
        views = ("WallW WallNW WallN WallNE WallE NorthHigh Threshold StepsEast CabinetInside Grille DoorGrain" if light else "DoorGrain PierSeam Grille").split()
        views.append("MarksEast" if s.endswith("_B") else "MarksWest")
        check({v for t,v in groups if s==t}==set(views), "机位 "+s)
        for v in views:
            group = groups[s,v]
            if light:
                expected = {(int(s.endswith("_B")),p) for p in passes}
                if s.endswith("_B"):
                    expected.add((2,"Hand"))
            else:
                expected = {(j,p) for j in range(9) for p in ("Locked","Natural")}
                if v=="Grille":
                    expected.update((j,p) for j in range(1,9) for p in ("First","Blend"))
            check(set(group)==expected, "组合 "+s+" "+v)
            imgs = {}
            for key,file in group.items():
                guard()
                if file not in files:
                    continue
                with Image.open(folder/file) as image:
                    check(image.size==(1600,900) and image.format=="JPEG", "尺寸 "+file)
                    im=image.convert("L")
                    lo,hi=im.getextrema()
                    check(hi-lo>=2, "空画面 "+file)
                    imgs[key]=im
                    out["decoded"]+=1
            if set(imgs)!=expected:
                continue

            def diff(a,b):
                z=ImageChops.difference(imgs[a],imgs[b])
                return [round(ImageStat.Stat(x).mean[0],4) for x in (z,z.crop((640,290,960,610)))]

            if light:
                j=int(s.endswith("_B"))
                data={p:diff((j,"NoPoints" if p.startswith("Point") else "All"),(k,p)) for k,p in sorted(imgs) if p!="All"}
            else:
                def pair(a,b):
                    return diff((a,"Locked"),(b,"Locked"))
                data={"adjacent":[pair(j,j+1) for j in range(8)],"return":[pair(j,8-j) for j in range(4)],
                      "natural":[diff((j,"Locked"),(j,"Natural")) for j in range(9)]}
                if v=="Grille":
                    for p in ("First","Blend"):
                        data[p]=[diff((j,p),(j,"Locked")) for j in range(1,9)]
            out["differences"][s+"/"+v]=data
    guard()
    out["ok"]=out["errorCount"]==0 and out["decoded"]==n


if __name__=="__main__":
    try:
        main(*sys.argv[1:])
    except Exception as exc:
        check(False, type(exc).__name__+": "+str(exc))
    print(json.dumps(out,ensure_ascii=False,allow_nan=False))
    sys.exit(0 if out["ok"] else 1)
