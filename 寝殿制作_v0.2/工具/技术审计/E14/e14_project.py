"""Only data is read from the V0.2 source tree. No Unity or asset scripts are imported."""
from pathlib import Path
import csv
import hashlib
import io
import json
import math
import re

from e14_geom import (BODY, EPS, STEP, Contact, Patch, dist, flip, lerp, margin_hits,
                      require, segments, support, vector)

LOCK = "1ef162b6bfce91253f867d06b88f874508813288a88616c821c767122f39693e"
FIXED = {
    1: ("道具A", "R01-A 床帐铜钩", (1.15, 5.45, 14.4)),
    2: ("道具B", "R01-B 九节记岁绳", (.5, 3.15, 14.1)),
    3: ("道具C", "R01-C 遮光帐布", (-1.2, 4.5, 14.6)),
    46: ("灯龛", "灯龛", (6.75, 11.35, 14.2)),
    51: ("藏点", "藏点 床帐内", (0., 4.4, 14.1)),
    52: ("藏点", "藏点 衣柜", (-5.75, 10.9, 13.8)),
}
SPAWN = (1.6, 7., 13.)
LAMP = (6.75, 11.35, 13.)
RUG = "寝殿_圣毯_01"
DATA = "U/Assets/新地编/data.json"
BASE = "A/00_集成/baseline.json"
MODELS = "U/Assets/Environment/Models/"
RULES = "W/M1/技术拆解.md §3、U/Verify-Lighting.py §approved"
INPUT_ERRORS = (OSError, KeyError, ValueError, TypeError, IndexError, StopIteration,
                UnicodeError, OverflowError, csv.Error, ArithmeticError)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reject_const(value):
    raise ValueError("非有限数值 "+value)


class Report:
    def __init__(self):
        self.inputs = {}
        self.checks = []

    def read(self, path, label, mode="json"):
        data = path.read_bytes()
        self.inputs[label] = digest(data)
        if mode == "hash":
            return self.inputs[label]
        raw = data.decode("utf-8-sig")
        if mode == "json":
            return json.loads(raw, parse_constant=reject_const)
        return raw

    def add(self, code, obj, expected, actual, status, basis, face="-", scope="工程"):
        if isinstance(status, bool):
            status = "PASS" if status else "FAIL"
        require(status in ("PASS", "FAIL", "UNKNOWN"), "未知状态")
        self.checks.append(dict(id=code, object=obj, face=face, scope=scope, expected=expected,
                                actual=actual, status=status, basis=basis))

    def missing(self, obj, error, scope="工程"):
        why = type(error).__name__
        if not isinstance(error, OSError):
            why += " "+str(error)[:180]
        self.add("IN.ERR", obj, "存在、可读且格式正确", why, "UNKNOWN", obj, scope=scope)

    def result(self):
        counts = {s: sum(c["status"] == s for c in self.checks) for s in ("PASS", "FAIL", "UNKNOWN")}
        code = 1 if counts["FAIL"] else 2 if counts["UNKNOWN"] or not counts["PASS"] else 0
        return dict(role="TD/E14_01", axes="地编 (x,s,z) 米", inputs=self.inputs,
                    counts=counts, exit=code, checks=self.checks,
                    runtime_pending=["Player 双向走路、步阶/皮肤、柜内与床内蹲行、翻后原地避障",
                                     "灯龛按键、门闩与结算、晨夜×AB×D0–4。静态共享几何不计为实测轮次"])


def xyz(d):
    return vector([d[k] for k in ("x", "s", "z")], 3)


def clipped(raw, room):
    """The first contiguous in-room portion only. Clip across the exact exit plane."""
    require(len(raw) >= 6 and len(raw) % 3 == 0, "路径坐标未成三元组")
    points = [vector(raw[i:i+3], 3) for i in range(0, len(raw), 3)]
    limits = ((-room["hx"], room["hx"]), (room["s0"], room["s1"]), (room["z0"], room["z1"]))
    require(all(lo <= x <= hi for x, (lo, hi) in zip(points[0], limits))
            and points[0][2] < room["z1"], "一圈上层首点不在 R01")
    route = [points[0]]
    for a, b in segments(points):
        t = 1.
        for x, y, (lo, hi) in zip(a, b, limits):
            if y < lo or y > hi:
                t = min(t, ((lo if y < lo else hi)-x)/(y-x))
        if t > EPS:
            route.append(tuple(x+t*(y-x) for x, y in zip(a, b)))
        if t < 1-EPS:
            break
    return route


def level_checks(rep, level, sha):
    rep.add("D00", DATA, LOCK, sha, sha == LOCK, RULES)
    r, r2 = level["rooms"][:2]
    pos = xyz(r)
    rep.add("D01", "R01 落脚 A / B", [SPAWN, flip(SPAWN, -1)], [pos, flip(pos, -1)],
            dist(pos, SPAWN) < 1e-5 and r["code"] == "R01", RULES)
    expected = ("R01", "R02", 16.5, 16.5, "R02", True)
    fact = (r["code"], r2["code"], r["s1"], r2["s0"], r["adj"], "R01" in r2["adj"].split())
    rep.add("D02", "R01↔R02 分界与邻接", expected, fact, fact == expected, DATA+" · rooms")
    for i, (kind, label, locked) in FIXED.items():
        m = level["marks"][i-1]
        actual = xyz(m)
        rep.add("D03", f"marks #{i} {label}", [kind, label, locked],
                [m["kind"], m["label"], actual],
                (kind, label) == (m["kind"], m["label"]) and dist(locked, actual) <= 1e-5, RULES)
    lamp = level["lamps"][0]
    rep.add("D04", "lamps[0] 寝殿交互点（独立于 mark #46）", LAMP, xyz(lamp),
            lamp["label"] == "寝殿" and lamp["kind"] == "灯龛" and dist(xyz(lamp), LAMP) < 1e-5,
            DATA+" · lamps，LoopWalker.Use")
    path = next(p for p in level["paths"] if p["name"] == "一圈上层")
    route = clipped(path["p"], r)
    rep.add("D05", "一圈上层 R01 截段", "同层，门轴至 s=16.5", route,
            all(abs(p[2]-13) < 1e-5 for p in route) and dist(route[-1], (0,16.5,13)) < 1e-5,
            DATA+" · paths，LoopData.Where")
    return [p[:2] for p in route]


# Whitespace and comments are ignored. Unrecognised rewrites require human review.
CONTRACT = {
    "Scripts/LoopData": ("newVector3(x,z,-s)", "-p.z>=r.s0&&-p.z<=r.s1", "p.y>=r.z0&&p.y<r.z1"),
    "Scripts/LoopWalker": ("T.Mir(V(r.x,r.s,r.z))", "q=q.Select(T.Mir).ToArray()",
        "newVector3(x,z,-s)", "crouch?1.02f:1.62f", "(T.Mir(T.L.lamps[i].P)-p).magnitude<2.4f",
        "hold=held?hold+(testDt>0?testDt:Time.deltaTime):0", "if(hold>1.2f){hold=-99;FlipHere(true);}",
        "if(!held)hold=0", "if(rule)T.lap++", "if(!Free(p)){p.x=-p.x;", "Use(Input.GetKeyDown(KeyCode.E),Input.GetKey(KeyCode.E))",
        "!T.unlocked&&Mathf.Abs(p.x)<1.6f&&p.y<2&&s>115.6f&&s<121.5f", "if(s<118.46f){T.Unlock();",
        "newVector2(p.x,s-8.5f).magnitude<3.2f&&p.y<-7", "elseif(end&&down){T.Flip();T.lap++;fade=1;Go(0);"),
    "Scripts/SiteAudit": ("T.Mir(m.P)", "cc.height=hide?1.02f:1.62f", "threshold=hide?.20f:prop?1.18f:1.58f",
        "vertical<.12f||vertical>1.42f", "q.y-h.point.y<.32f", "Mathf.Abs(h.point.y-q.y)>2.8f",
        "h.normal.y<.63f", "boolok=best<=threshold"),
    "Scripts/TempleLoop": ("foreach(varcincontent)", "s.x=-s.x;c.localScale=s", "s.x=-s.x;marks.localScale=s",
        "environment.PoseContacts(back)", "back?newVector3(-p.x,p.y,p.z):p", "Physics.SyncTransforms()"),
    "Scripts/EnvironmentLayers": ("if(back==reversed)return", "newVector3(-pos.x,pos.y,pos.z)",
        "newQuaternion(q.x,-q.y,-q.z,q.w)"),
    "Editor/LoopBuilder": ("cc.height=1.62f", "cc.radius=.27f", "cc.stepOffset=.34f",
        "EnvAssembler.Retire(go)", "EnvAssembler.Mount(go,false)", "AddComponent<MeshCollider>()"),
    "Editor/EnvAssembler": ('state=="C"?"内容":"壳"', 'Parent(b.room,"S")', 'if(b.group=="C")mirroredBoxes.Add(t)',
        "Blender(b.center)", "Quaternion.Euler(0,-b.yaw,0)", "size=Blender(b.size)", "new(p[0],p[2],p[1])")
}


NUMERIC = {
    "Scripts/LoopWalker": [
        (r"\(T\.Mir\(T\.L\.lamps\[i\]\.P\)-p\)\.magnitude([<>]=?)([.\d]+)f", ("<",2.4)),
        (r"if\(hold([<>]=?)([.\d]+)f\)", (">",1.2)),
        (r"if\(s([<>]=?)([.\d]+)f\)\{T\.Unlock\(", ("<",118.46)),
    ],
    "Scripts/SiteAudit": [
        (r"threshold=hide\?([.\d]+)f:prop\?([.\d]+)f:([.\d]+)f", (.20,1.18,1.58)),
        (r"vertical<([.\d]+)f\|\|vertical>([.\d]+)f", (.12,1.42)),
    ],
    "Editor/LoopBuilder": [(r"cc\.height=([.\d]+)f;cc\.radius=([.\d]+)f;",(1.62,.27)),
                           (r"cc\.stepOffset=([.\d]+)f;",(.34,))],
}


def contracts(rep, u):
    for name, tokens in CONTRACT.items():
        label = "U/Assets/"+name+".cs"
        try:
            raw = rep.read(u/"Assets"/(name+".cs"), label, "text")
            code = re.sub(r"\s+", "", re.sub(r"//[^\n]*|/\*.*?\*/", "", raw, flags=re.S))
            absent = [t for t in tokens if t not in code]
            for pattern,expected in NUMERIC.get(name,()):
                match = re.search(pattern,code)
                if match:
                    got = tuple(float(x) if x[0] in ".0123456789" else x for x in match.groups())
                    if got!=expected:
                        rep.add("SRC.NUM",name,expected,got,False,label)
            rep.add("SRC", name, "锁定的坐标/控制器/机关片段仍可定位",
                    absent or f"{len(tokens)} 项匹配", "UNKNOWN" if absent else "PASS", label)
        except INPUT_ERRORS as error:
            rep.missing(label, error)


def validate_base(rep, base):
    b = base["R01"]
    for name, expected in (("寝殿_床阶_01", [(-2.85,-7,13), (2.85,-1.30,13.31)]),
                           ("寝殿_门套_01", [(-1.1522,-16.4,13), (1.1522,-15.6,16.9566)])):
        actual = [vector(b[name][k], 3) for k in ("min", "max")]
        rep.add("G01", name+" Blender 界", expected, actual, all(
            dist(x,y)<.0002 for x,y in zip(expected,actual)) and b[name]["group"]=="R01_壳_不动", BASE)
    for num, x in enumerate((-1.1, 1.1), 1):
        name = "寝殿_门扇_0"+str(num)
        v = vector(b[name]["location"], 3)
        expected = (x,-15.98,13)
        rep.add("G02", name+" Blender 转轴", expected, v,
                dist(v,expected) < .0002 and b[name]["group"]=="R01_壳_不动", BASE)
    old = b[RUG]
    x0, y0, z0 = vector(old["min"], 3)
    x1, y1, z1 = vector(old["max"], 3)
    require(x1>x0 and y1>y0 and z1>=z0, "旧毯界异常")
    return [(x0,-y1),(x1,-y1),(x1,-y0),(x0,-y0)]


def layers(rep, a, u, base):
    """Only Env*.json can retire an old mesh. A pending replace.json does not."""
    m = u/"Assets/Environment/Models"
    boxes, rugs, removed, contents = [], [], {}, {}
    files = sorted(m.glob("Env*.json"))
    valid = bool(files)
    for file in files:
        label = MODELS+file.name
        try:
            data = rep.read(file, label)
            module = data["module"]
            require(file.stem == "Env"+module and module not in contents, "层编号不符")
            actual = [r["name"] for r in data["remove"] if r["room"]=="R01"]
            contacts = [(i,b) for i,b in enumerate(data["boxes"]) if b["room"]=="R01"]
            objects = [obj for obj in data["objects"] if obj["room"]=="R01" and obj["lod"]==0]
            contents[module] = (sorted(actual), [b for _,b in contacts])
            if not (actual or contacts or objects):
                continue
            for name in actual:
                ok = name in base["R01"] and name not in removed and not any(
                    s in name for s in ("灯龛","门闩","门扇","仪轨牌","门套","床阶"))
                if not ok:
                    rep.add("G03", name, "唯一且不移除保护件", [removed.get(name), module], False, label)
                    valid = False
                removed[name] = module
            for i,b in contacts:
                key = f"Env{module}.boxes[{i}]/{b['group']}"
                Contact(key, b, "A")
                boxes.append((key,b))
            for obj in objects:
                name = obj["name"]
                require(name.startswith("R01_"+obj["state"]+"_"), "挂接名与 state 冲突")
                center, size = vector(obj["center"],3), vector(obj["size"],3)
                # Exported object bounds are already Unity axes. Never count a bed curtain.
                if (module=="42" or re.search(r"Carpet|SanctuaryCloth|FloorRug|Runner", name, re.I)) and center[1]-size[1]/2 < 13.4:
                    rugs.append(dict(name=name, state=obj["state"], sha=data["sha256"],
                                     center=center, size=size, module=module))
            fbx = file.with_suffix(".fbx")
            sha = rep.read(fbx, MODELS+fbx.name, "hash")
            if sha != data["sha256"]:
                rep.add("G04", fbx.name, data["sha256"], sha, "UNKNOWN", label)
                valid = False
        except INPUT_ERRORS as error:
            rep.missing(label, error)
            valid = False
    expected = {}
    for category in ("replace", "colliders"):
        for file in sorted(a.glob("[0-9][0-9]_*/"+category+".json")):
            key = file.parent.name[:2]
            label = "A/"+file.relative_to(a).as_posix()
            try:
                data = rep.read(file, label)
                if category == "replace":
                    for prefix in data.get("R01", []):
                        names = [k for k in base["R01"] if k.startswith(prefix)]
                        require(names and prefix, "失效移除前缀 "+prefix)
                        expected.setdefault(key, [[],[]])[0].extend(names)
                else:
                    rows = [b for b in data if b["room"]=="R01"]
                    if rows:
                        expected.setdefault(key, [[],[]])[1].extend(rows)
            except INPUT_ERRORS as error:
                rep.missing(label,error)
                valid = False
    for key in sorted(set(expected) | {k for k,v in contents.items() if any(v)}):
        names, colliders = expected.get(key, [[],[]])
        old, contacts = contents.get(key, ([],[]))
        same = sorted(names)==old and contacts==colliders
        rep.add("G05", "Env"+key+" R01 源清单/导出", dict(remove=sorted(names),boxes=len(colliders)),
                dict(remove=old,boxes=len(contacts),exists=key in contents, boxes_match=contacts==colliders),
                "PASS" if same else "UNKNOWN", f"A/{key}_*/replace.json、colliders.json ↔ {MODELS}Env{key}.json")
    require(files, "缺少 Env*.json")
    rep.add("G06", "有效 R01 导出", "导出清单可解析且所涉 FBX 指纹一致",
            dict(manifests=len(files), boxes=len(boxes), retired_by=removed.get(RUG), rugs=rugs),
            "PASS" if valid else "UNKNOWN", MODELS+"Env*.json，EnvAssembler.Retire/Mount")
    return boxes, rugs, removed, valid


def site_score(index, q, p):
    d = dist(q[:2], p[:2])
    vertical = q[2]-p[2]
    threshold = .20 if index in (51,52) else 1.58 if index == 46 else 1.18
    if index in (51,52) and not .12 <= vertical <= 1.42:
        d += 100
    return d, threshold


def interact(rep, level, boxes, face):
    k = 1 if face=="A" else -1
    for index, (_, label, _) in FIXED.items():
        q = flip(xyz(level["marks"][index-1]), k)
        hide = index in (51,52)
        h = 1.02 if hide else 1.62
        _, limit = site_score(index, q, q)
        # Nearest centre first. Endpoint feasibility is not a swept route.
        possible, nearest = None, {}
        for i in range(math.ceil(limit/.05)+1):
            r = min(limit, i*.05)
            for j in range(32 if i else 1):
                angle = math.tau*j/32
                p = (q[0]+k*r*math.cos(angle), q[1]+r*math.sin(angle))
                if dist((0,8.5),p) > 7.50-BODY:
                    continue
                foot = support(p,boxes)
                score, _ = site_score(index,q,(*p,foot))
                obstacles = margin_hits(p,h,boxes)
                for name, penetration in obstacles:
                    nearest[name] = min(nearest.get(name,0), penetration)
                if score <= limit+EPS and not obstacles:
                    possible = dict(foot=(*p,foot),distance=score,dz=q[2]-foot)
                    break
            if possible:
                break
        rep.add("I01", f"#{index} {label} 静态候选",
                dict(max_distance=limit, dz=[.12,1.42] if hide else "无终点高差硬限", height=h),
                dict(mark=q, candidate=possible, suspect_boxes_m=nearest),
                "PASS" if possible else "UNKNOWN",
                "SiteAudit.Score 和 Env*.boxes，起点射线/法线/动态落地未测", face)


def compare_site(rep, path, level):
    ref = "site/"+path.name
    raw = rep.read(path,ref,"text")
    seen = set()
    for line,row in enumerate(csv.DictReader(io.StringIO(raw), strict=True),2):
        i, face = int(row["id"]), row["face"]
        if i not in FIXED:
            continue
        require(face in ("A","B") and (face,i) not in seen, "SiteAudit 面别或 ID 重复")
        seen.add((face,i))
        m = level["marks"][i-1]
        expected = flip(xyz(m),1 if face=="A" else -1)
        q = vector((float(row["tx"]),-float(row["tz"]),float(row["ty"])),3)
        p = vector((float(row["endX"]),-float(row["endZ"]),float(row["endY"])),3)
        score, threshold = site_score(i,expected,p)
        measured = float(row["distance"])
        eye = float(row["eyeDifference"])
        vector((measured,eye))
        mark_ok = dist(q,expected)<.001 and m["kind"]==row["type"] and m["label"]==row["label"]
        match = (abs(score-measured)<.0011 and
                 abs(eye-(expected[2]-p[2]-(.9 if i in (51,52) else 1.5)))<.0011)
        result = row["result"]
        status = ("FAIL" if not mark_ok or measured > threshold or result!="PASS" else
                  "PASS" if match else "UNKNOWN")
        rep.add("CSV", f"#{i} {m['label']}", dict(mark=expected,limit=threshold),
                dict(mark=q,end=p,result=result,score=score,reported=measured,obstacle=row["obstacle"]),
                status, f"{ref}:{line} 与 SiteAudit.Score，非灯龛 E 键",face,"外部记录")
    rep.add("CSV.N", "A/B × 6", 12, len(seen), "PASS" if len(seen)==12 else "UNKNOWN", ref)

