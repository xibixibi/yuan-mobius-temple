"""python -B 同点往返.py B06a [--save] [--html]. Read the Player's single cycle, never synthesize missing frames."""
import argparse
import csv
import hashlib
import html
import io
import json
import math
import os
import re
import sys
from itertools import groupby
from pathlib import Path

W = Path(__file__).resolve().parents[1]
STEPS = ("aim0 base0 back1 back0 night1 torch1 back1 torch0 torch1 back0 torch0 night0 "
         "arc0 ring0 spin0 reverse0 home0 look0").split()
MOTION = {"arc", "ring", "reverse", "home"}


def guard():
    try:
        os.lstat(W.parent / "环境暂停.flag")
    except FileNotFoundError:
        return
    raise SystemExit("STOP")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def raw(path):
    guard()
    require(path.is_file() and path.resolve() == path, "missing or redirected " + path.name)
    return path.read_bytes()


def jpeg(data):
    # Validate the JPEG framing and the SOF dimensions. No decoder or pixel judgment here.
    require(data[:2] == b'\xff\xd8' and data[-2:] == b'\xff\xd9', "incomplete JPEG")
    pos = 2
    while pos + 9 < len(data):
        require(data[pos] == 255, "JPEG marker")
        code = data[pos+1]
        size = int.from_bytes(data[pos+2:pos+4], 'big')
        require(size >= 2 and pos+2+size <= len(data), "JPEG length")
        if code in (192, 193, 194):
            require(int.from_bytes(data[pos+5:pos+7], 'big') == 1600 and
                    int.from_bytes(data[pos+7:pos+9], 'big') == 2560, "JPEG dimensions")
            return
        if code == 218:
            break
        pos += 2 + size
    raise ValueError("missing JPEG SOF")


def num(row, *keys):
    values = tuple(float(row[key]) for key in keys)
    require(all(map(math.isfinite, values)), "nonfinite measurement")
    return values


def position(row):
    return num(row, "x","y","z")


def wrap(degrees):
    return (degrees+180)%360-180


def delta(a,b):
    return abs(wrap(float(b["yaw"])-float(a["yaw"])))


def yaw_evidence(prev, row, action, anchor, dt):
    # The nominal angular step selects the quaternion interpolation fraction.
    # Compare with the normalized chord in the yaw plane, independently of the
    # measured endpoint. Only a short, same-direction unfinished turn qualifies.
    start=float(prev["yaw"])
    measured=wrap(float(row["yaw"])-start)
    budget=350*dt
    excess=abs(measured)-budget
    if excess<=.001:
        return None
    result=dict(frame=int(row["frame"]),action=action,dt_s=dt,measured_deg=measured,
                budget_deg=budget,excess_deg=excess,within_original=excess<=.02,
                matches_nlerp=False)
    if action in MOTION:
        x,z=num(prev,"x","z")
        tx,tz={"arc":(2.15,-7.7),"ring":(2.2,-8.9),"reverse":(2.15,-7.7),
               "home":(anchor[0],anchor[2])}[action]
        if math.hypot(tx-x,tz-z)<=.001:
            return result
        target=math.degrees(math.atan2(tx-x,tz-z))
    elif action=="spin":
        target=math.degrees(math.atan2(2.15-2.2,-7.7+8.9))
    elif action in ("aim","look"):
        target=160.
    else:
        return result
    remaining=wrap(target-start)
    if not (budget<abs(measured)<abs(remaining)<=45 and remaining*measured>0):
        return result
    t=budget/abs(remaining)
    half=math.radians(remaining)/2
    predicted=math.degrees(2*math.atan2(t*math.sin(half),1-t+t*math.cos(half)))
    residual=abs(measured-predicted)
    errors=[]
    for endpoint in (prev,row):
        fx,fy,fz=num(endpoint,"fx","fy","fz")
        if abs(fy)>.0001 or abs(math.hypot(fx,fz)-1)>.0001:
            return result
        errors.append(abs(wrap(math.degrees(math.atan2(fx,fz))-float(endpoint["yaw"]))))
    result.update(target_deg=target,remaining_deg=remaining,fraction=t,prediction_deg=predicted,
                  residual_deg=residual,forward_error_deg=max(errors),
                  matches_nlerp=max(residual,*errors)<=.0005)
    return result


def settled(r):
    return (r["grounded"] == r["ggx"] == r["ready"] == "True" and
            r["edge"] == "256" and r["faces"] == "6" and float(r["gainError"]) < .001 and
            (r["hand"] == "False" or float(r["power"]) > 0))


def verify(version, group="cycle"):
    guard()
    require(re.fullmatch(r"[A-Z]\d{2}[A-Za-z0-9_-]*", version), "version")
    require(re.fullmatch(r"[a-z][A-Za-z0-9]*",group), "group")
    root = W/"取证"/version/group
    cap = root/"capture" if (root/"capture").is_dir() else root
    data = raw(cap/"cycle.csv")
    stream = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    rows = list(stream)
    require(rows and len(stream.fieldnames)==len(set(stream.fieldnames)) and
            all(None not in r and None not in r.values() for r in rows), "CSV structure")
    log = raw(root/"player.log")
    text = log.decode("utf-8-sig")
    complete = re.findall(r"^R01_CYCLE frames=(\d+) pictures=(\d+) stages=(\d+) pid=(\d+) build=(\S+) api=Direct3D12\s*$",
                          text, re.M)
    require(len(complete)==1 and not re.search(r"ENV FAIL|Exception:|Crash!!!",text), "missing clean cycle completion")
    n, photos, total, pid, build = complete[0]
    status = root/"status.txt"
    if status.exists():
        fields = dict(re.findall(r"(\w+)=(\S+)", raw(status).decode("utf-8-sig")))
        require(fields.get("pid")==pid and fields.get("exit")=="0" and
                fields.get("protocol","cycle")=="cycle", "Player exit, PID or protocol mismatch")
    parts = [(k,list(g)) for k,g in groupby(rows,lambda r:int(r["stage"]))]
    require(len(rows)==int(n) and len(STEPS)==int(total) and
            [k for k,_ in parts]==list(range(len(STEPS))), "missing or repeated stages")
    fixed = parts[1][1][0]
    anchor = position(fixed)
    require(math.dist((anchor[0],anchor[2]),(1.6,-7.0)) < .01 and abs(float(fixed["yaw"])-160)<.1,
            "wrong observation point")
    state = dict(back=False, night=False, hand=False)
    prev = None
    records, images = [], {}
    yaw_notes = []
    max_drift = max_eye = max_dir = distance = spin = peak_speed = 0.
    for stage,part in parts:
        guard()
        action, value = STEPS[stage][:-1], STEPS[stage][-1]
        point = 1 <= stage <= 11
        switch = action in ("night","back")
        if action in ("night","back","torch"):
            state["hand" if action=="torch" else action] = value=="1"
        shots = []
        first = part[0]
        for tick,r in enumerate(part):
            if tick%100==0:
                guard()
            f = int(r["frame"])
            check = f"stage {stage} F{f}"
            require((r["action"],r["value"],int(r["tick"]))==(action,value,tick), check+" action")
            t,dt,clock,power,wait,gain = num(r,"seconds","dt","clock","power","wait","gainError")
            require(t>0 and dt>0 and wait>=0 and gain>=0 and r["unity_frame"]==r["frame"], check+" clock")
            require(r["focused"]=="True" and r["hud"]=="False" and r["quality"]=="3" and
                    r["fsr_requested"]==r["urp_fsr"]=="0" and float(r["urp_render_scale"])==1 and
                    all(r[k+"_w"]=="2560" and r[k+"_h"]=="1600" for k in ("screen","scaled","camera")),check+" viewport")
            require(all(r[k]==str(v) for k,v in state.items()) and r["lap"]==fixed["lap"] and
                    r["dirt"]=="0" and int(r["environment"]) in range(5) and
                    (power>0 if state["hand"] else power==0),check+" lamp/room state")
            p = position(r)
            if prev:
                require(f==int(prev["frame"])+1 and int(r["rendered"])==int(prev["rendered"])+1 and
                        t>float(prev["seconds"]) and clock>=float(prev["clock"]),check+" discontinuity")
                yaw = delta(prev,r)
                detail=yaw_evidence(prev,r,action,anchor,dt)
                if detail:
                    require(detail["within_original"] or detail["matches_nlerp"],
                            check+" yaw limit "+json.dumps(detail,allow_nan=False))
                    yaw_notes.append(detail)
                if action=="spin":
                    spin+=yaw
                    peak_speed=max(peak_speed,yaw/dt)
                step=math.dist((p[0],p[2]),(float(prev["x"]),float(prev["z"])))
                require(step<=2.6*dt+.003,check+" displacement")
                if action in MOTION:
                    distance+=step
            if point:
                max_drift=max(max_drift,math.dist(anchor,p))
                max_eye=max(max_eye,math.dist(num(fixed,"eyeX","eyeY","eyeZ"),num(r,"eyeX","eyeY","eyeZ")))
                max_dir=max(max_dir,math.dist(num(fixed,"fx","fy","fz"),num(r,"fx","fy","fz")))
                require(r["grounded"]=="True" and abs(float(r["eyeY"])-p[1]-1.5)<.01 and
                        max_drift<=.005 and max_eye<=.005 and max_dir<.001,check+" observer moved")
                for name in ("door","niche"):
                    x,y,z=num(r,name+"X",name+"Y",name+"Z")
                    require(0<x<1 and 0<y<1 and z>0,check+" A reference outside viewport")
            if r["ready"]=="True":
                require(r["ggx"]=="True" and r["faces"]=="6" and r["edge"]=="256",check+" probe")
            mark,name = r["mark"],r["file"]
            require(bool(mark)==bool(name),check+" missing screenshot")
            if name:
                require(mark in {"start","early","blend","ready","stable","arrive","motion"} and
                        name==f"c{stage:02}_{action}_{mark}_f{f:06}.jpg" and name not in images,check+" shot id")
                pixels=raw(cap/name)
                jpeg(pixels)
                images[name]=sha(pixels)
                shots.append(dict(mark=mark,frame=f,seconds=t,file=name,hand_power=power))
            prev=r
        tail=part[-1]
        require(first["mark"]=="start" and tail["mark"]==("arrive" if action in MOTION else "stable"),
                f"stage {stage} boundary images")
        if action not in MOTION:
            require(len(part)>=10 and all(map(settled,part[-10:])),f"stage {stage} stability")
        if point:
            require(part[3]["mark"]=="early" and int(tail["environment"])==4,f"stage {stage} early or lights")
        if switch or action=="torch":
            require(first["ready"]=="False" and any(r["mark"]=="ready" and settled(r) for r in part),
                    f"stage {stage} readiness recovery")
        if switch:
            require(int(first["faces"])==0 and int(first["fadeAt"])<0 and
                    {int(r["faces"]) for r in part}==set(range(7)) and
                    any(r["mark"]=="blend" and int(r["frame"])-int(r["fadeAt"])==10
                        and r["ready"]=="False" for r in part),f"stage {stage} rebuild/blend")
        ready=next((r for r in part if settled(r)),None)
        records.append(dict(stage=stage,action=action,value=int(value),frames=len(part),**state,
                            start=int(first["frame"]),end=int(tail["frame"]),
                            ready_frame=int(ready["frame"]) if ready else None,shots=shots))
    require(len(images)==int(photos) and set(images)=={p.name for p in cap.glob("*.jpg")},"picture set")
    require(distance>3.5 and spin>150 and peak_speed>250 and math.dist(position(prev),anchor)<.015 and
            delta(fixed,prev)<.1,"walk, rapid turn or home pose")
    guard()
    return root,cap,dict(version=version,group=group,build=build,pid=int(pid),exit_verified=status.exists(),
        frames=len(rows),pictures=len(images),
        seconds=float(prev["seconds"])-float(rows[0]["seconds"]),position_m=anchor,
        max_position_drift_m=max_drift,max_eye_drift_m=max_eye,max_forward_delta=max_dir,
        travel_m=distance,turn_deg=spin,peak_turn_deg_s=peak_speed,stages=records,
        yaw_audit=dict(nominal_deg_s=350,original_slack_deg=.02,report_above_deg=.001,
                       basis="保留名义角步超额。超过原容差时，仅接受剩余角不超过 45°、朝目标同向未到位、归一化四元数线性插值及两端前向量误差均不超过 0.0005° 的样本。",
                       observations=yaw_notes),
        sha256=dict(csv=sha(data),log=sha(log),images=images),
        limits="控制器专项输入，切态走调试台回调。窗口图像回读影响时钟。A 面光源投影只核视野，门牌正字、旧龛残像和明暗恢复需人工审图。")


def sheet(root,cap,report):
    blocks=[]
    labels=dict(start="当帧",early="早期",blend="探针混合",ready="就绪",stable="稳定",motion="动作",arrive="到达")
    for s in report["stages"]:
        title=f'{s["stage"]:02}　{s["action"]}　'+("夜" if s["night"] else "晨")+(" B" if s["back"] else " A")+("　手灯开" if s["hand"] else "　手灯关")
        cards=[]
        for shot in s["shots"]:
            href=(cap/shot["file"]).relative_to(root).as_posix()
            cards.append(f'<a href="{href}"><img alt="F{shot["frame"]}" loading="lazy" src="{href}">'
                         f'{labels[shot["mark"]]} · F{shot["frame"]} · {shot["seconds"]:.3f} s</a>')
        blocks.append("<h2>"+html.escape(title)+"</h2><section>"+"".join(cards)+"</section>")
    return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<title>同点往返</title><style>body{background:#171714;color:#e6dece;margin:4%;font:16px/1.6 sans-serif}'
            'section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:1rem}'
            'img{display:block;width:100%}a{color:#dac399;text-decoration:none}h2{margin-top:2rem;font-size:1.15rem}</style>'
            '<h1>'+html.escape(report["version"])+'　同点往返</h1><p>'+html.escape(report["limits"])+'</p>'+"".join(blocks)+"</html>")


if __name__=="__main__":
    guard()
    p=argparse.ArgumentParser()
    p.add_argument("version")
    p.add_argument("--name",default="cycle")
    p.add_argument("--save",action="store_true")
    p.add_argument("--html",action="store_true")
    args=p.parse_args()
    try:
        root,cap,report=verify(args.version,args.name)
        files={}
        if args.save:
            files["cycle.json"]=json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)
        if args.html:
            files["cycle.html"]=sheet(root,cap,report)
        require(all(not (root/name).exists() for name in files),"preserve existing reports")
        for name,body in files.items():
            guard()
            with (root/name).open("x",encoding="utf-8") as fp:
                fp.write(body)
        guard()
        print(json.dumps(report,ensure_ascii=False,allow_nan=False))
    except (ValueError,TypeError,OSError,KeyError,IndexError,csv.Error) as exc:
        print(json.dumps({"error":str(exc)},ensure_ascii=False))
        sys.exit(2)
