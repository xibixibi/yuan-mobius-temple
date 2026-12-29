"""E14_01. Read-only R01 route, protection and interaction audit. Python 3.10+."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys
import unittest
import io

sys.dont_write_bytecode = True
from e14_geom import (BED, BODY, EPS, RADIUS, STEP, WELL, Cloth, Contact, Patch, cuts,
                      dist, flip, inside, lerp, margin_hits, require, segments, sign,
                      snap, support, vector)
from e14_project import (BASE, DATA, FIXED, INPUT_ERRORS, LAMP, MODELS, RUG, SPAWN,
                         Report, compare_site, contracts, digest, interact, layers,
                         level_checks, site_score, validate_base, xyz)
from e14_layout import custom_layout, custom_patches, from_plan, path, reflection, svg_plan
from e14_fbx import surfaces

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
W = ROOT/"寝殿制作_v0.2"
SOURCE = ROOT/"神殿_寝殿_v0.2/新地编预览_v0.2/_制作源文件"
LAYOUTS = W/"M2/布局"
FOOT = "A/42_寝殿圣毯/footsteps.json"
ACTIVE = "当前导出"


def guard():
    if (ROOT/"环境暂停.flag").exists():
        raise InterruptedError("环境暂停.flag")


def show(rep, as_json):
    result = rep.result()
    if as_json:
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    else:
        print("E14_01 · R01 · 地编 (x,s,z) 米", result["counts"])
        for item in result["checks"]:
            fields = [item[k] for k in ("status","scope","face","id","object")]
            print(" ".join(fields), "期望", item["expected"], "实得", item["actual"], "据", item["basis"])
        print("实机待测", " / ".join(result["runtime_pending"]))
    return result["exit"]


def contacts(rep, rows):
    sides = {f:[Contact(n,r,f) for n,r in rows] for f in "AB"}
    results = []
    for (label,raw), a, b in zip(rows,sides["A"],sides["B"]):
        k = -1 if raw["group"]=="C" else 1
        require(dist(flip(a.center,k),b.center)<EPS and abs(a.yaw*k-b.yaw)<EPS, "盒反射异常")
        results.append([label, (*a.center,a.yaw), (*b.center,b.yaw)])
    rep.add("I00", "S/C 碰撞盒 · A/B 的 (x,s,平面角°)", "S 固定、C 反射中心与角度一次",
            results, "PASS" if rows else "UNKNOWN", "EnvAssembler.Mount / EnvironmentLayers.PoseContacts")
    return sides


def legacy(rep, outer, route, active, plan=None):
    """Exclusions only, never positive coverage from bounding boxes."""
    scope = ACTIVE if active else "对照·已移除旧直毯"
    for face,k in zip("AB",(1,-1)):
        c = Cloth([Patch([flip(p,k) for p in outer])])
        p = flip(SPAWN[:2],k)
        gap = c.scan([p]+[flip(q,k) for q in route])
        outside = not c.at(p)[0]
        rep.add("OLD", RUG, "旧毯不能覆盖出生" if not active else "正常落脚连续铺毯",
                dict(spawn=(*p,13), outside=outside, bound=outer, first_excluded=gap),
                ("FAIL" if gap or outside else "UNKNOWN") if active else outside, BASE,face,scope)
        if active:
            if plan:
                for name,p in reflection(plan,face)["stops"].items():
                    rep.add("OLD.P",name,"脚位有毯面",dict(xs=p, bound=outer),
                            "UNKNOWN" if c.at(p)[0] else "FAIL", BASE+" 对 M2/01",face,scope)
            rep.add("OLD.U", RUG, "格栅、环路、净宽、裸石与界内覆盖需实面",
                    "旧界只能排除", "UNKNOWN", BASE,face,scope)


def schedule(rep, doc, plan, obj):
    require(doc["room"]=="R01" and doc["mesh"]==obj["name"]
            and doc["triangles"]==obj["tri"] and "plan [x,s]" in doc["units"],
            "footsteps 对象、面数或坐标系不同步")
    st = doc["station_A"]
    back = doc["station_B"]
    require(set(st)==set(back),"A/B 站位数量或名称不同")
    mismatch = [key for key,pt in st.items() if dist(flip(vector(pt,3),-1),vector(back[key],3))>.00002]
    rep.add("M01","station_B","X 取反一次，s 与 z 不变", mismatch or len(st), not mismatch,FOOT,"B")
    for key, expected in [(v[1],v[2]) for v in FIXED.values()]+[("L",LAMP)]:
        val = vector(doc["anchors_A"][key],3)
        rep.add("M02",key,expected,val,dist(val,expected)<.00001,FOOT+" ↔ "+DATA,"A")
    names = {"lamp":"F","afterFlip":"F_return","desk":"D","cabinet":"wardrobe","care":"W",
             "bedEast":"bed51_E","bedWest":"bed51_W"}
    stops = {key:vector(st[tag],3)[:2] for key,tag in names.items()}
    for name, target in (("P",SPAWN[:2]),("jamb",(0.,16.)),("R02",(0.,16.5))):
        pt = vector(st[name],3)[:2]
        rep.add("M03",name,target,pt,dist(pt,target)<1e-5,FOOT+" ↔ "+DATA,"A")
    paths = {name:path(v) for name,v in doc["paths_A"].items()}
    circuit = paths.pop("ring")
    require({"bed","bed_opposite","cross","join","wash","case52","desk","threshold"}<=paths.keys(),
            "缺主路、两侧踏面或日用支路")
    return dict(stops=stops, walks=list(paths.values()),names=list(paths),
                circuit=circuit,declared=True,service=plan["service"] if plan else [])


def stations(rep, doc, cloth, face):
    s = doc["station_"+face]
    issues = []
    for name,v in s.items():
        x,y,z = vector(v,3)
        values = cloth.at((x,y))[1]
        if not any(h is not None and abs(h-z)<=.001 for h in values):
            issues.append(dict(name=name,xyz=v,z_found=values[:4]))
    rep.add("M04","站位对实网格", "LOD0 高程差 ≤1 mm",
            dict(count=len(s),different=issues[:5]), "UNKNOWN" if issues else "PASS", FOOT+" ↔ Env42.fbx",face,ACTIVE)
    for key,i in (("hook_A",1),("cord_B",2),("drape_C",3),("hide52",52)):
        p = vector(s[key],3)
        marker = flip(FIXED[i][2],1 if face=="A" else -1)
        score,limit = site_score(i,marker,p)
        rep.add("M05",key+" 对 #"+str(i), f"静态终点分数 ≤ {limit}", dict(foot=p,score=score),
                score<=limit, FOOT+" / SiteAudit.Score",face,ACTIVE)


def trigger_check(rep, stops, lamp, face, scope):
    p = stops["lamp"]
    # The CharacterController uses a foot transform, not the camera or hand.
    foot = (*p,support(p))
    d = dist(foot,lamp)
    rep.add("I02","灯前 F → lamps[0]","三维距离 <2.40，按住 E 累计 >1.2 s",
            dict(foot=foot,lamp=lamp,distance=d,hold_runtime="待测"), d<2.4,
            "LoopWalker.Use / FlipHere；松开清零，翻后非必移位",face,scope)
    if "afterFlip" in stops:
        rep.add("I03","原地翻面 F′",flip(p,-1),stops["afterFlip"],
                dist(stops["afterFlip"],flip(p,-1))<1e-5, "LoopWalker.FlipHere",face,scope)


def risk(pathline, boxes, crouch=False):
    first = {}
    last = None
    for a,b in segments(pathline):
        steps = max(1,math.ceil(dist(a,b)/.025))
        for j in range(steps+1):
            p = lerp(a,b,j/steps)
            z = support(p,boxes)
            if last is not None and abs(z-last)>STEP+EPS:
                first.setdefault("stepOffset", (p,last,z))
            last = z
            for name,margin in margin_hits(p,1.02 if crouch else 1.62,boxes):
                if name not in first or margin < first[name][1]:
                    first[name]=(p,margin)
    return first


def route_status(cloth, line):
    gap = cloth.scan(line)
    if gap is None:
        return "PASS", None
    projected = cloth.scan(line,projection=True)
    if projected:
        return "FAIL",dict(kind="投影缺毯",gap=projected)
    definite = cloth.scan(line,relaxed=True)
    if definite:
        return "FAIL",dict(kind="支承高程不符",gap=definite)
    return "UNKNOWN",dict(kind="阶鼻/柜沿折面待验",gap=gap)


def join_paths(cloth, lines, stops):
    """Construct a witness network. Failed short links do not prove disconnection."""
    groups = [list(line) for line in lines] + [[pt] for pt in stops.values()]
    parent = list(range(len(groups)))
    def find(i):
        while parent[i]!=i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    # Intersections, then the shortest segment between every pair of polylines.
    def nearest(left,right):
        for a,b in segments(left):
            for c,d in segments(right):
                if next(cuts(a,b,c,d),None) is not None:
                    return 0.,a,a
        options = [(dist(p,q),p,q) for l,r in ((left,right),(right,left))
                   for p in l for a,b in segments(r) for q in [snap(a,b,p)]]
        return min(options) if options else (dist(left[0],right[0]),left[0],right[0])

    edges = []
    for i,line in enumerate(groups):
        for j in range(i):
            edges.append((*nearest(line,groups[j]),i,j))
    count = len(groups)
    for length,p,q,i,j in sorted(edges):
        if find(i)==find(j):
            continue
        if length<EPS or cloth.scan([p,q],relaxed=True) is None:
            parent[find(i)] = find(j)
            count -= 1
            if count==1:
                break
    missing = [i for i in range(len(groups)) if find(i)!=find(0)]
    return dict(linked=len(groups)-len(missing),total=len(groups),unlinked=missing)


def check_face(rep, cloth, main, plan, face, scope, ref, boxes, lamp, names=None, flat=False):
    k = 1 if face=="A" else -1
    def add(code,obj,exp,got,status):
        rep.add(code,obj,exp,got,status,ref,face,scope)
    # Use the exported upper surfaces only. Test edges and interior, including holes.
    radius,near = min(p.near_well() for p in cloth.patches)
    add("P01","栅保护圈","距 (0,8.5) ≥1.30 m",
        dict(min_radius=radius,nearest=near,margin=radius-RADIUS), radius>=RADIUS-EPS)
    route = [flip(p,k) for p in main]
    start = flip(SPAWN[:2],k)
    crossing = next(i for i,p in enumerate(route) if p[1]>=16.)
    require(crossing>0,"路线缺门槛前段")
    a,b = route[crossing-1:crossing+1]
    door = lerp(a,b,(16.-a[1])/(b[1]-a[1]))
    lines = {"落脚接主线":[start,route[0]], "一圈上层至门槛":route[:crossing]+[door]}
    if not flat:
        lines["门槛至分房"] = [door]+route[crossing:]
    else:
        end_s = max(p[1] for patch in cloth.patches for p in patch.rings[0])
        add("P02","方案止点","标注至门槛 s=16（不外推至分房）",end_s,abs(end_s-16)<EPS)
    stops = dict(spawn=start,door=door)
    if not flat:
        stops["boundary"]=route[-1]
    if plan:
        stops.update(plan["stops"])
        trigger_check(rep,plan["stops"],lamp,face,scope)
        for i,walk in enumerate(plan["walks"]):
            lines[names[i] if names else "支路"+str(i+1)] = walk
        lines["环线"] = plan["circuit"]
    else:
        add("P03","日用落脚与环线","实尺路线及站位","未提供","UNKNOWN")
    statuses = []
    for name,point in stops.items():
        ok, values = cloth.at(point)
        add("P04",name,"脚下毯面"+("投影" if flat else "与高程"),dict(xs=point,foot_z=cloth.foot(point),
            surface_z=values[:5]),ok)
        statuses.append("PASS" if ok else "FAIL")
    risks = {}
    for name,line in lines.items():
        status, gap = route_status(cloth,line)
        if name=="环线":
            closed = dist(line[0],line[-1])<1e-5 and inside(WELL,line)==1
            if not closed:
                status,gap = "FAIL","非闭合绕栅路径"
            if status=="FAIL" and not plan["declared"]:
                status = "UNKNOWN"
        actual = dict(segments=len(line)-1,length_m=sum(dist(a,b) for a,b in segments(line)),first=gap)
        add("P05",name,"连续覆盖，按支承面分段" if not flat else "连续平面投影",actual,status)
        statuses.append(status)
        if boxes:
            for key, info in risk(line,boxes,"case52" in name).items():
                risks.setdefault(key,(name,*info))
    if plan:
        network = join_paths(cloth,list(lines.values()),stops)
        network["projection_connected"] = not network["unlinked"] and all(v!="FAIL" for v in statuses)
        connected = not network["unlinked"] and all(v=="PASS" for v in statuses)
        add("P06","闭环、主路与落脚连通","实面连续且有可追踪连接",network,"PASS" if connected else "UNKNOWN")
        if plan["service"]:
            gap = cloth.scan(plan["service"],stone=True)
            add("P07","服务石路","整条中心线裸石，无毯投影",gap or plan["service"],gap is None)
            if boxes:
                for key, info in risk(plan["service"],boxes).items():
                    risks.setdefault(key,("服务石路",*info))
        else:
            add("P07","服务石路","需裸石动线","缺线","UNKNOWN")
    if not flat:
        add("I04","胶囊余量风险","半径 .27，站 1.62、蹲 1.02、步高 .34，盒采样 25 mm",
            risks or "采样未见相交","UNKNOWN" if risks or not boxes else "PASS")


def layouts(rep, folder, route, level):
    selected = None
    for f in sorted(folder.glob("R01_*.svg")):
        label = "W/M2/布局/"+f.name
        scope = "平面方案 "+f.stem
        try:
            plan = svg_plan(rep.read(f,label,"text"))
            if f.name.startswith("R01_01_"):
                selected = plan
            for face,k in zip("AB",(1,-1)):
                cloth = Cloth(from_plan(plan,face))
                view = reflection(plan,face)
                check_face(rep,cloth,route,view,face,scope,label,[],flip(xyz(level["lamps"][0]),k),flat=True)
        except INPUT_ERRORS as error:
            rep.missing(label,error,scope)
    if not selected:
        rep.add("IN.M2","M2/01 布局","米制 SVG 与服务石路","未找到或未解析","UNKNOWN","W/M2/布局")
    return selected


def external(rep, doc, ref, route, level, boxes):
    plan = custom_layout(doc)
    for face,k in zip("AB",(1,-1)):
        scope = "独立"+("实尺" if doc["stage"]=="measured" else "方案")+" "+ref
        cloth = Cloth(custom_patches(doc,face),boxes[face])
        check_face(rep,cloth,route,reflection(plan,face),face,scope,
                   ref+" · "+doc["source"],boxes[face],flip(xyz(level["lamps"][0]),k))


def model(rep, s, route, level, boxes, plan, rugs, removed):
    require(len(rugs)==1 and rugs[0]["module"]=="42" and removed.get(RUG)=="42",
            "未能确定唯一的 R01 圣毯，需核对有效移除与实尺文件")
    folder = s/"Unity试走工程/Assets/Environment/Models"
    label = MODELS+"Env42.fbx"
    metadata = (folder/"Env42.json").read_bytes()
    doc = json.loads(metadata.decode("utf-8-sig"))
    require(digest(metadata)==rep.inputs[MODELS+"Env42.json"],
            "取样过程中清单变化")
    objects = [o for o in doc["objects"] if o["room"]=="R01" and o["name"]==rugs[0]["name"]]
    primary = next(o for o in objects if o["lod"]==0)
    rep.add("FBX.0","圣毯挂接组","R01_C，沿 X 镜像一次",primary["state"],primary["state"]=="C",label)
    root = s/"环境美术/42_寝殿圣毯"
    auxiliary = None
    source_sha = rep.read(root/"build.py","A/42_寝殿圣毯/build.py","hash")
    rep.add("FBX.S","源脚本关联","导出记录的来源指纹与当前 build.py 相符",
            dict(script=source_sha,recorded=doc.get("build_sha256")),
            "PASS" if source_sha==doc.get("build_sha256") else "UNKNOWN",label+" 与 A/42_寝殿圣毯/build.py")
    try:
        steps = rep.read(root/"footsteps.json",FOOT)
        plan = schedule(rep,steps,plan,primary)
        auxiliary = steps
    except INPUT_ERRORS as error:
        rep.missing(FOOT,error)
    raw = (folder/"Env42.fbx").read_bytes()
    for obj in objects:
        guard()
        triangles,nearest = surfaces(raw,obj,doc["sha256"])
        scope = ACTIVE+" LOD"+str(obj["lod"])
        ref = label+" · "+obj["node"]+" / "+(FOOT if auxiliary else "M2/01")
        rep.add("FBX.1",obj["node"],"清单三角数、世界界及 SHA256 一致",
                dict(total=obj["tri"],upper=len(triangles),sha256=doc["sha256"]),
                True,label,scope=scope)
        for face,k in zip("AB",(1,-1)):
            guard()
            factor = sign(obj["state"],face)
            rep.add("FBX.2","含底布和竖边的全三角投影","距栅心 ≥1.30 m",
                    dict(radius=nearest[0],xs=flip(nearest[1],factor),triangle_zero_based=nearest[2]),
                    nearest[0]>=RADIUS-EPS,ref,face,scope)
            patches = [Patch([flip(p,factor) for p in tri]) for tri in triangles]
            cloth = Cloth(patches,boxes[face])
            view = reflection(plan,face) if plan else None
            if auxiliary and obj["lod"]==0:
                stations(rep,auxiliary,cloth,face)
            check_face(rep,cloth,route,view,face,scope,ref,boxes[face],flip(xyz(level["lamps"][0]),k),
                       names=plan.get("names") if plan else None)
            del cloth, patches
            guard()
    require(digest((folder/"Env42.fbx").read_bytes())==doc["sha256"] and
            metadata==(folder/"Env42.json").read_bytes() and digest((root/"build.py").read_bytes())==source_sha,
            "复核期间圣毯已更换")


def run(s, layout_dir=None, extra=(), site=None):
    rep = Report()
    guard()
    a,u = s/"环境美术",s/"Unity试走工程"
    try:
        level = rep.read(u/"Assets/新地编/data.json",DATA)
        route = level_checks(rep,level,rep.inputs[DATA])
    except INPUT_ERRORS as error:
        rep.missing(DATA,error)
        return rep
    contracts(rep,u)
    if site:
        try:
            compare_site(rep,site,level)
        except INPUT_ERRORS as error:
            rep.missing("site/"+site.name,error)
    plan = layouts(rep,layout_dir,route,level) if layout_dir else None
    boxes = {"A":[],"B":[]}
    try:
        base = rep.read(a/"00_集成/baseline.json",BASE)
        outer = validate_base(rep,base)
        rows,rugs,removed,valid = layers(rep,a,u,base)
        boxes = contacts(rep,rows)
        for face in "AB":
            interact(rep,level,boxes[face],face)
        if valid and RUG not in removed and not rugs:
            legacy(rep,outer,route,True,plan)
        elif valid and RUG in removed:
            legacy(rep,outer,route,False)
        if rugs and valid and RUG in removed:
            try:
                model(rep,s,route,level,boxes,plan,rugs,removed)
            except INPUT_ERRORS as error:
                rep.missing(MODELS+"Env42",error)
        else:
            rep.add("P00","有效实尺面","唯一导出、正确移除、实尺上表面",
                    dict(active_old=RUG not in removed, candidates=len(rugs),valid=valid),
                    "UNKNOWN", MODELS+"Env*.json")
            if valid and RUG not in removed and rugs:
                rep.add("P00.D","旧新毯共存","移除旧毯",RUG,"FAIL",MODELS+"Env*.json")
    except INPUT_ERRORS as error:
        rep.missing(BASE+" / "+MODELS,error)
    for f in extra:
        guard()
        ref = "extra/"+f.name
        try:
            external(rep,rep.read(f,ref),ref,route,level,boxes)
        except INPUT_ERRORS as error:
            rep.missing(ref,error,ref)
    guard()
    return rep


def selftest():
    import test_route
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_route)
    result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    rep = Report()
    rep.add("TEST","内存反例","所有断言成立",dict(count=result.testsRun,output=stream.getvalue()),
            result.wasSuccessful() and result.testsRun>=7,"E14/test_route.py")
    return rep


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,help="S 的只读副本，含环境美术与 Unity试走工程")
    parser.add_argument("--layouts",type=Path,help="M2/布局 的只读副本")
    parser.add_argument("--surface",type=Path,action="append",default=[],help="额外独立实尺 JSON，可多次指定")
    parser.add_argument("--site",type=Path,help="既有 -siteAudit CSV")
    parser.add_argument("--json",action="store_true",help="仅 stdout JSON")
    parser.add_argument("--self-test",action="store_true",help="只跑内存用例")
    args = parser.parse_args(argv)
    try:
        guard()
        layout_dir = args.layouts if args.layouts else (None if args.source else LAYOUTS)
        rep = selftest() if args.self_test else run(args.source or SOURCE,layout_dir,args.surface,args.site)
        guard()
    except InterruptedError:
        rep = Report()
        rep.add("STOP","环境暂停.flag","无暂停标记","已暂停","UNKNOWN","项目根")
    return show(rep,args.json)


if __name__=="__main__":
    raise SystemExit(main())
