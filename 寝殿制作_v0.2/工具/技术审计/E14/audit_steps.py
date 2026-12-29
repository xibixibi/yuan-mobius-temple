"""E14_02. Offline evidence reader, metres in (x,s,z). No files generated."""
import argparse
import csv
import io
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
from e14_fbx import records, surfaces
from e14_geom import (BED, BODY, EPS, HIGH, LOW, RADIUS, STEP, WELL, Cloth, Contact,
                      Patch, dist, lerp, require, segments, snap, vector)
from e14_project import FIXED, LOCK, digest, reject_const

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / "神殿_寝殿_v0.2/新地编预览_v0.2/_制作源文件"
U = SOURCE / "Unity试走工程"
STOP = ROOT / "环境暂停.flag"
OLD = "942c388a396887c9ef85f87c29e916e9fcf7bb1bfbf4f4402d6231cb3df6e71a"
NEW = "06314fb0d704aa9579831c1a8cbcfc95152bbd067e0d0db8b2c93cd7370243e6"
# Snapshot anchors for batches inspected here. hashes.csv doesn't cover QA.
PINS = {
    "B02": ("9ed5d94d08aab679b1d6644c5bafab82cca64abe6a36e4bffbd8d9b37c5d975a",
            "56aebef6769980182fc537905a27fc331e02f02fc287fc2444ae3b2552057398",
            "0e6fd5f754f390ef186370efcb31f720ddc723c56ff1c8b37fd879404e50618a", None),
    "B03": ("50dce3e1bad5bba90d569e2f86adf2f89bdec4ff6162f0c13751c9c0afe85813",
            "efcc62e63214b06f7699266f24792bc0550b5e7e53c002d9ef18398699535b96",
            "8ac39b7287f1d9caa4fa21a8dc7d6716596589fdaeee1cd7a11fec698c4314f4",
            "c0dbc50a13a6fcb44c2dc75c2e089b155c06f2eea56b50679002a5e02815a891")
}
STAIR = "043d2ca6983b498fd694115c38a302e407f42f343130d00ce522ebc4cdace8ce"
# Reference centrelines transcribed from footsteps.json; no live A-mesh heights.
BED_PATH = [(1.6,3.15),(1.6,4.4),(1.6,5.45),(1.6,7),(2.15,7.7)]
LINES = dict(bed=BED_PATH,bed_opposite=[(-x,s) for x,s in BED_PATH],
             case52=[(-3.25,10.9),(-4.1,10.9),(-5.69,10.9),(-5.75,10.9)],
             ring=[(round(2.08*math.sin(i*math.tau/128),6),
                    round(8.5+2.08*math.cos(i*math.tau/128),6)) for i in range(129)])
DOOR = 16.5
HEIGHT = 1.02
HEADER = "face,route,node,tick,x,s,height,crouch,grounded"
SITE = "face,id,type,label,tx,ty,tz,startX,startY,startZ,endX,endY,endZ,distance,eyeDifference,result,obstacle"
ROUTES = {
    "main": [(1.6,4.25),(1.6,7),(2.15,7.7),(2.2,8.9),(1.5,10.3),(.3,11.4),(0,12.4),(0,15.94),(0,16.8)],
    "bed_east": [(1.6,7),(1.6,4.18)],
    "bed_west": [(-1.6,4.18),(-1.6,7),(-2.1,8.55),(-2.05,9.62),(-4.4,9.07)],
    "reading": [(2.2,8.9),(2.4,9.59),(3.3,9.61),(3.3,10.9),(4.02,10.9),(3.88,11.43),(4.1,11.9)],
    "prayer": [(2.2,8.9),(2.4,9.59),(5.78,9.45)],
    "west_arc": [(-1.6,7),(-2.15,7.7),(-2.2,8.92),(-1.55,10.21),(-.31,11.16),(0,12.4)],
    "wardrobe_path": [(-.31,11.15),(-2.26,10.9),(-4.1,10.9)],
    "wardrobe": [(-4.1,10.9),(-5.69,10.9),(-4.1,10.9)]
}


def guard():
    if STOP.exists():
        raise SystemExit("环境暂停.flag")


def table(data, header):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    require(reader.fieldnames == header.split(","), "CSV 表头不符 "+header)
    rows = list(reader)
    require(rows and all(None not in r and None not in r.values() for r in rows), "空表/列错位")
    return rows


def parse(data):
    return json.loads(data.decode("utf-8-sig"), parse_constant=reject_const)


def canonical(face, x, s, z):
    require(face in ("A", "B"), "面别")
    return vector((x if face=="A" else -x, s, z), 3)


def zone(p):
    x,s,z = p
    if abs(x)>8 or s<.4 or not 12.4<=z<26:
        return "OUT"
    return "R01" if s<=DOOR else "BEYOND"


def check_stair(raw):
    v = records(raw)["寝殿_床阶_01"][b"Vertices"]
    require(len(v)==64*6*3, "原床阶环数变化")
    profile = [(0,13),(2.85,13),(2.85,13.15),(2.5,13.17),(2.5,13.31),(0,13.31)]
    for k, (x,z,s) in enumerate(zip(v[::3],v[1::3],v[2::3])):
        r,h = profile[k%6]
        angle = k//6 * math.tau/64
        require(dist((-x,-s,z),(r*math.cos(angle),4.15-r*math.sin(angle),h)) < 2e-6,
                "原床阶截面改变")
    return dict(sectors=64, radius_height=profile)


def hide_margin(foot):
    d = FIXED[51][2][2]-foot
    return min(d-.12, 1.42-d)


def platform_width(s):
    # Horizontal chord of the verified upper 64-gon.
    poly = [(2.5*math.cos(i*math.tau/64),BED[1]+2.5*math.sin(i*math.tau/64)) for i in range(65)]
    return 2*max(lerp(a,b,(s-a[1])/(b[1]-a[1]))[0] for a,b in segments(poly)
                 if min(a[1],b[1])<=s<=max(a[1],b[1]))


def bed_check(boxes):
    """Centre-line projections on adjacent treads, never a dynamic climb proof."""
    bed, stool, *others = boxes
    require(all(abs(o.yaw)<EPS for o in boxes), "Env04 旋转盒需复核")
    def edges(o):
        x,s = o.center
        a,b = o.half
        return x-a,x+a,s-b,s+b
    xl,xr,back,front = edges(bed)
    left,right,rear,nose = edges(stool)
    _,s0,z = FIXED[51][2]
    start = 6.45
    top_end = BED[1]+2.50
    steps = [stool.top-13.31, bed.top-stool.top]
    unsupported = max(0.,rear-front,nose-top_end)
    issues = []
    if unsupported>EPS or not back<=s0<front<nose<=start<=top_end:
        issues.append("non-adjacent")
    if min(-xl,xr,-left,right)<BODY or min(right,xr)-max(left,xl)<2*BODY:
        issues.append("lateral-footprint")
    if any(d<=0 or d>STEP+EPS for d in steps):
        issues.append("step")
    if hide_margin(bed.top)<-EPS:
        issues.append("target")
    tread = []
    for title,lo,hi,h,w in [
            ("platform",nose,top_end,13.31,platform_width(start)), ("stool",front,nose,stool.top,right-left),
            ("bed",back,front,bed.top,xr-xl)]:
        travel_lo,travel_hi = max(s0,lo),min(start,hi)
        width = w
        overhead = []
        for o in others:
            l,r,b,f = edges(o)
            if f<travel_lo-BODY or b>travel_hi+BODY or o.top<=h+EPS:
                continue
            side = max(l,-r,0.)
            if side<BODY and o.bottom>=h+HEIGHT:
                overhead.append(o.bottom-h-HEIGHT)
            if o.bottom<h+HEIGHT and o.top>h:
                width = min(width if width is not None else math.inf,2*side)
                if side<BODY:
                    issues.append("obstacle "+o.name)
        # Minimum head sphere to all seven boxes throughout this centre segment.
        def head_clearance(o):
            at = min(travel_hi,max(travel_lo,o.center[1]))
            y = h+HEIGHT-BODY
            return math.hypot(o.planar((0,at)),max(0.,y-o.top,o.bottom-y))-BODY
        gap = min(head_clearance(o) for o in boxes)
        if gap < -EPS:
            issues.append("head "+title)
        tread.append(dict(head_sphere_margin=gap,name=title,s_rear=lo,s_front=hi,travel=[travel_hi,travel_lo],
                          width=w,clear_centered_width=width,depth=hi-lo,top=h,
                          depth_minus_diameter=hi-lo-2*BODY,head=h+HEIGHT,
                          head_margin_to_known_box=min(overhead,default=None),
                          lateral_margin=width/2-BODY if width is not None else None))
    # At the actual hiding point, test all non-supports. A riser on the approach
    # is allowed only as the immediate next step, never as a non-adjacent jump.
    if any(o.margin((0.,s0),bed.top,HEIGHT)<-EPS for o in boxes):
        issues.append("at-target")
    if bed.margin((0.,start),13.31,HEIGHT)<-EPS or stool.margin((0.,start),13.31,HEIGHT)<-EPS:
        issues.append("approach")
    # A full shoe disk can overhang a lip. Require at least one supported
    # centre clear of the next riser, both on entry and on return.
    centers = [(nose+BODY,min(start,top_end)),(front+BODY,nose),(s0,front)]
    if any(l>r+EPS for l,r in centers):
        issues.append("no-landing")
    return dict(center_s_clear_of_riser=centers,
                stool_full_disk_interval=[front+BODY,nose-BODY],
                platform_chord_at_stool=platform_width(nose) if BED[1]<=nose<=top_end else None,
                static="REVIEW" if issues else "CANDIDATE", blockers=issues,
                tread=tread, raw_stool_rear=rear, overlap=front-rear, unsupported=unsupported,
                rise=steps, reserve=[STEP-d for d in steps], reverse_drop=steps[::-1],
                feet_to_mark=z-bed.top, lower_margin=hide_margin(bed.top),
                max_foot=z-.12, start_s=start, target_s=s0, rear_margin=s0-back-BODY,
                at_target_capsule_min=min((o.margin((0,s0),bed.top,HEIGHT) for o in others),default=None),
                full_stool_footprint=nose-front>=2*BODY-EPS, dynamic_return="UNMEASURED")


def site(rows):
    if rows is None:
        return dict(status="UNMEASURED", R01=[])
    seen, review, result = set(), [], []
    for r in rows:
        f,i = r["face"],int(r["id"])
        require(f in ("A","B") and 1<=i<=77 and (f,i) not in seen, "SiteAudit ID 或面别")
        seen.add((f,i))
        require(r["result"] in ("PASS","REVIEW"), "SiteAudit 状态")
        if r["result"]=="REVIEW":
            review.append((f,i))
        if i not in FIXED:
            continue
        kind,label,q = FIXED[i]
        def point(prefix):
            return canonical(f,float(r[prefix+"X"]),-float(r[prefix+"Z"]),float(r[prefix+"Y"]))
        t = canonical(f,float(r["tx"]),-float(r["tz"]),float(r["ty"]))
        require(dist(q,t)<.001 and (r["type"],r["label"])==(kind,label), "SiteAudit 目标错位")
        p = point("end")
        h = q[2]-p[2]
        d = dist(p[:2],q[:2])
        hidden = i in (51,52)
        limit = .20 if hidden else (1.58 if i==46 else 1.18)
        score = float(r["distance"])
        eye = float(r["eyeDifference"])
        require(math.isfinite(score) and math.isfinite(eye), "SiteAudit 数值")
        rounded = hidden and min(abs(h-.12),abs(h-1.42))<=.00051
        penalty = 100 if hidden and (h<.12-EPS or h>1.42+EPS) else 0
        possible = (0,100) if rounded else (penalty,)
        ok = (any(abs(score-d-v)<=.0008 for v in possible)
              and abs(eye-(h-(.9 if hidden else 1.5)))<.0011
              and (abs(score-limit)<=.000051 or (score<=limit)==(r["result"]=="PASS")))
        result.append(dict(face=f,id=i,begin=point("start"),end=p,vertical=h,feet_lower_margin=round(h-.12,6) if hidden else None,
                           planar=d,score=score,limit=limit,rounding_edge=rounded or abs(score-limit)<=.000051,
                           consistent=ok,result=r["result"],obstacle=r["obstacle"]))
    require(len(result)==12, "SiteAudit 缺 R01 点")
    valid = len(seen)==154 and all(r["consistent"] and r["result"]=="PASS" for r in result)
    return dict(status="PASS" if valid else "REVIEW",rows=len(rows),REVIEW=review,R01=result)


XYZ = r"\(\s*([+.\d-]+)\s+([+.\d-]+)\s+([+.\d-]+)\s*\)"
OBS = re.compile(XYZ+r"\s+target\s+"+XYZ+r"\s+ticks\s+(\d+)")


def endpoints(rows, proof):
    require(proof in (OLD,NEW), "未知 BedroomProof 版本，需核对采样规则")
    expected = [(f,r,j) for f in "AB" for r,v in ROUTES.items()
                if proof==NEW or r not in ("west_arc","wardrobe_path") for j in range(1,len(v))]
    actual = []
    for row in rows:
        m = OBS.fullmatch(row["observed"])
        if not m:
            require(" ticks " not in row["observed"] and not (row["check"].rpartition("_")[0] in ROUTES
                    and row["check"].rpartition("_")[2].isdigit()),
                    "无法解析路线终点")
            continue
        route,_,node = row["check"].rpartition("_")
        f,j = row["face"],int(node)
        x,y,n,tx,ty,tn,ticks = map(float,m.groups())
        p = canonical(f,x,-n,y)
        q = canonical(f,tx,-tn,ty)
        require((f,route,j) in expected and dist(q[:2],ROUTES[route][j])<.001, "路线版本或镜像不符")
        require(1<=ticks<=221, "尝试次数异常")
        actual.append(dict(key=(f,route,j),p=p,ticks=int(ticks)-1,zone=zone(p),
                           reached=row["pass"]=="1" and dist(p[:2],q[:2])<=.106 and abs(y-ty)<.181))
    require([r["key"] for r in actual]==expected, "QA 面别、顺序、节点或数量不符")
    return actual


def speed(route):
    return (1.5 if route=="wardrobe" else 2.6)/60


def follow(a,b):
    """Settling is not recorded between nodes. Never draw over a discontinuity."""
    return (a["key"]==b["key"] and a["tick"]+1==b["tick"]
            and dist(a["p"][:2],b["p"][:2])<=speed(a["key"][1])+.001
            and abs(a["p"][2]-b["p"][2])<=STEP+EPS)


def trace(rows,qa):
    if rows is None:
        return None,["walked.csv 缺证"]
    result,issues = [],[]
    expected = [(r["key"],k) for r in qa for k in range(1,r["ticks"]+1)]
    ends = {r["key"]:r for r in qa}
    for i,r in enumerate(rows,2):
        f,name,j,t = r["face"],r["route"],int(r["node"]),int(r["tick"])
        key = (f,name,j)
        require(key in ends and t>=1 and r["crouch"] in ("True","False")
                and r["grounded"] in ("True","False"), "walked 行错误 "+str(i))
        p = canonical(f,*[float(r[k]) for k in ("x","s","height")])
        row = dict(key=key,tick=t,p=p,grounded=r["grounded"]=="True",zone=zone(p))
        if (r["crouch"]=="True")!=(name=="wardrobe"):
            issues.append(["crouch",i])
        if result and result[-1]["key"]==key and not follow(result[-1],row):
            issues.append(["discontinuity",i])
        if t==1:
            start = ROUTES[name][0] if j==1 else ends[(f,name,j-1)]["p"][:2]
            if dist(p[:2],start)>speed(name)+.002:
                issues.append(["start",i])
        if t==ends[key]["ticks"] and dist(p[:2],ends[key]["p"][:2])>.002:
            issues.append(["end",i])
        result.append(row)
    got = [(r["key"],r["tick"]) for r in result]
    if got!=expected:
        issues.append(dict(expected=len(expected),actual=len(got),missing=list((Counter(expected)-Counter(got)).elements())[:12],
                           extra=list((Counter(got)-Counter(expected)).elements())[:12],order=got!=expected))
    return result,issues


def tag(r):
    return "/".join(map(str,(*r["key"],r.get("tick","end"))))


def bounds(lst):
    return [min(lst),max(lst)] if lst else None


def door_clip(a,b):
    """R01 portion of a valid main_8 chord, without reassigning its R02 sample."""
    if min(a[1],b[1])>DOOR:
        return None
    if max(a[1],b[1])<=DOOR:
        return a,b
    p = lerp(a,b,(DOOR-a[1])/(b[1]-a[1]))
    return (a,p) if a[1]<=DOOR else (p,b)


def split_trace(rows):
    runs,doors = [],[]
    current = None
    for a,b in segments(rows):
        if not follow(a,b) or "OUT" in (a["zone"],b["zone"]):
            current = None
            continue
        chord = door_clip(a["p"][:2],b["p"][:2])
        if not chord:
            current = None
            continue
        l,r = chord
        if a["zone"]!=b["zone"]:
            doors.append(dict(id=tag(b),xs=l if a["zone"]=="BEYOND" else r))
        if current is None or current["path"][-1]!=l:
            current = dict(path=[l],ids=[],air=[])
            runs.append(current)
        current["path"].append(r)
        current["ids"].append(tag(b))
        current["air"].append(not (a["grounded"] and b["grounded"]))
    return runs,doors


def overview(rows,runs=()):
    unplanned = [tag(r) for r in rows if r["zone"]=="OUT" or
                 (r["zone"]=="BEYOND" and (r["key"][1:]!=("main",8) or abs(r["p"][0])>1.10-BODY))]
    inside = [r for r in rows if r["zone"]=="R01"]
    distances = [(dist(WELL,r["p"][:2]),tag(r)) for r in inside]
    total,n,air = 0.,0,0.
    for run in runs:
        for k,(a,b) in enumerate(segments(run["path"])):
            distances.append((dist(WELL,snap(a,b,WELL)),run["ids"][k]))
            n += 1
            total += dist(a,b)
            if run["air"][k]:
                air += dist(a,b)
    d,key = min(distances) if distances else (0,None)
    return dict(rows=len(rows),zones=Counter(r["zone"] for r in rows),unplanned=unplanned,
                by_face_route=Counter("/".join(r["key"][:2]) for r in rows),chords=n,
                length=total,air_related_length=air,nearest_to_well=key,well_center_margin=d-RADIUS,
                well_body_margin=d-RADIUS-BODY,not_grounded=[r for r in rows if r.get("grounded") is False])


class Mesh(Cloth):
    @staticmethod
    def cells(bounds):
        a,b = (range(math.floor(10*(lo-EPS)),math.floor(10*(hi+EPS))+1) for lo,hi in bounds)
        return ((x,s) for x in a for s in b)


def heights(mesh,p):
    values = []
    for z in sorted(mesh.at(p)[1]):
        if not values or z-values[-1]>.0001:
            values.append(z)
        else:
            values[-1] = z
    return values


def real_floor(p,case):
    """64-gon radial coordinate, then the low cabinet sill. Not a CC solver."""
    x,s = p[0],p[1]-BED[1]
    half = math.pi/64
    angle = math.atan2(s,x)%(2*half)-half
    rho = math.hypot(x,s)*math.cos(angle)/math.cos(half)
    z = 13.31 if rho<=2.50 else (13.15+.02*(2.85-rho)/.35 if rho<=2.85 else 13.)
    options = [(abs(rho-r)*math.cos(half),name,lo,hi) for r,name,lo,hi in
               [(2.5,"bed.inner",13.17,13.31),(2.85,"bed.outer",13.,13.15)]]
    if case:
        if case.planar(p)<EPS:
            z = case.top
        d = min(dist(p,snap(a,b,p)) for a,b in segments(case.outline))
        options.append((d,"case52",case.bottom,case.top))
    return z,min(options)


RIMS = {r:[(r*math.cos(i*math.tau/64),BED[1]+r*math.sin(i*math.tau/64))
           for i in range(65)] for r in (2.5,2.85)}


def ball_support(p,floor,case):
    """Conservative support estimate using the centre and both real polygon rims.
    A sloping tread's tangent correction is omitted (<0.45 mm here). No skin bias.
    """
    candidates = [(floor,"center")]
    def add(d,h,label):
        if d<BODY:
            candidates.append((h+math.sqrt(BODY**2-d**2)-BODY,label))
    radius = dist(p,BED)
    for r,h in ((2.50,13.31),(2.85,13.15)):
        if h>floor and radius<r+BODY:
            add(min(dist(p,snap(a,b,p)) for a,b in segments(RIMS[r])),h,"rim"+str(r))
    if case and case.top>floor:
        add(case.planar(p),case.top,"case52")
    return max(candidates)


def sample(mesh,p,case):
    z,edge = real_floor(p,case)
    d,label,lo,hi = edge
    values = heights(mesh,p)
    if not values:
        kind = "NO_XY"
    elif LOW-EPS<=values[-1]-z<=HIGH+EPS:
        kind = "ON_LEVEL"
    elif d<=.06 and lo+LOW<=values[-1]<=hi+HIGH:
        kind = "LIP_CANDIDATE"
    else:
        kind = "OFF_LEVEL"
    return dict(xs=p,floor=z,layers=values,kind=kind,edge=label,edge_m=d)


def point_scan(mesh,rows,case,ends=False):
    counts,examples,by_route = Counter(),[],{}
    delta,above,normal,residuals = [],[],[],[]
    supports = Counter()
    for r in rows:
        if r["zone"]!="R01":
            continue
        p = r["p"]
        v = sample(mesh,p[:2],case)
        values = v["layers"]
        dz = p[2]-v["floor"]
        support,label = ball_support(p[:2],v["floor"],case)
        residual = p[2]-support
        residuals.append(residual)
        supports[label] += 1
        v.update(support=support,support_source=label,cc_support=residual)
        flag = v["kind"]
        grounded = r.get("grounded")
        counts[flag] += 1
        above.append(dz)
        v.update(id=tag(r),cc=p[2],cc_floor=dz,grounded=grounded)
        route = "/".join(r["key"][:2])
        count = by_route.setdefault(route,Counter())
        count[flag] += 1
        if values:
            diff = p[2]-values[-1]
            delta.append(diff)
            v["cc_top"] = diff
            if len(values)>1:
                counts["multi"] += 1
                count["multi"] += 1
            if flag=="ON_LEVEL" and len(values)==1 and v["edge_m"]>BODY:
                normal.append(diff)
            if abs(diff)>.06:
                counts["cc_top_alert"] += 1
        if grounded is False:
            counts["air"] += 1
        if not LOW<=residual<=HIGH:
            counts["unexplained_cc"] += 1
            counts["suspended_candidate" if residual>HIGH else "below_surface"] += 1
        if abs(dz)>.06:
            counts["cc_floor_alert"] += 1
            counts["near_riser" if v["edge_m"]<=BODY else "away_from_riser"] += 1
        if (ends or grounded is False or flag!="ON_LEVEL" or len(values)>1 or abs(dz)>.06
                or not LOW<=residual<=HIGH or (values and abs(v["cc_top"])>.06)):
            examples.append(v)
    return dict(counts=counts,cc_minus_top=bounds(delta),away_single_cc_top=bounds(normal),
                cc_minus_floor=bounds(above),cc_minus_support=bounds(residuals),supports=supports,
                per_route=by_route,details=examples)


def scan_runs(mesh,runs):
    gaps,strict = [],[]
    for run in runs:
        if not any(dist(a,b)>EPS for a,b in segments(run["path"])):
            continue
        for target,projection in ((gaps,True),(strict,False)):
            g = mesh.scan(run["path"],projection=projection)
            if g:
                i = g["segment"]-1
                g.update(to=run["ids"][i],touches_air=run["air"][i])
                target.append(g)
    return dict(first_gap=gaps[0] if gaps else None,missing_length=sum(g["total_m"] for g in gaps),
                count=sum(g["count"] for g in gaps),runs_with_gaps=gaps,nominal_height_exceptions=strict)


def section(mesh,path,case):
    # Exact projected triangle union first. Then sample the old height failures
    # at <= 2 mm with shoulders, without relaxing the projection test.
    failures,offset = [],0.
    for a,b in segments(path):
        n = dist(a,b)
        spans = [[0.,0.]]+mesh.intervals(a,b)+[[1.,1.]]
        for u,v in segments(spans):
            l,h = u[1],v[0]
            if (h-l)*n<=EPS:
                continue
            count = math.ceil((h-l)*n/.002)
            samples = [sample(mesh,lerp(a,b,l+(h-l)*(i+.5)/count),case) for i in range(count)]
            levels = [z for s in samples for z in s["layers"]]
            failures.append(dict(start=lerp(a,b,l),end=lerp(a,b,h),offset=offset+l*n,length=(h-l)*n,
                                 kinds=Counter(r["kind"] for r in samples),heights=bounds(levels),
                                 multi=sum(len(s["layers"])>1 for s in samples),
                                 max_edge_m=max(s["edge_m"] for s in samples),
                                 profile=[sample(mesh,lerp(a,b,t),case) for t in
                                          (max(0,l-.01/n),l,(l+h)/2,h,min(1,h+.01/n))]))
        offset += n
    return dict(length=offset,projection_gap=mesh.scan(path,projection=True),
                strict=mesh.scan(path),sections=failures)


def audit(batch):
    guard()
    batch = batch.resolve(strict=True)
    inputs = {}
    result = dict(role="TD/E14_02",batch=batch.name,inputs=inputs,failures=[],pending=[],lod={})
    fail,pending = result["failures"],result["pending"]

    def read(key,source=None,sha=None):
        guard()
        path = source if source is not None else batch/key
        if source is None:
            require(path.resolve().is_relative_to(batch), "证据文件跨批次")
        raw = path.read_bytes()
        inputs[key] = digest(raw)
        require(sha is None or sha==inputs[key],key+" 哈希不符")
        return raw

    manifest = table(read("工程/hashes.csv"),"file,bytes,sha256")
    index = {r["file"].replace("\\","/"):r for r in manifest}
    require(len(index)==len(manifest), "工程清单重名")
    assembly = read("assembly.sha256").decode("utf-8-sig").strip().lower()
    require(re.fullmatch("[0-9a-f]{64}",assembly), "assembly.sha256")
    result["assembly_declared"] = assembly
    proof = index["Assets/Scripts/Lighting/BedroomProof.cs"]["sha256"].lower()
    result["proof_declared"] = proof

    def bound(key,source=None):
        meta = index[key]
        name = "U/"+key if source else "工程/"+Path(key).name
        expected = meta["sha256"].lower()
        if source:
            mirror = ROOT/"寝殿制作_v0.2/U"/key
            if source.is_file():
                data = read(name,source)
                if inputs[name]==expected:
                    require(len(data)==int(meta["bytes"]),key+" 长度不符")
                    return data
            name,source = "W/U/"+key,mirror
        data = read(name,source,expected)
        require(len(data)==int(meta["bytes"]),key+" 长度不符")
        return data

    qa = table(read("verify/qa.csv"),"check,face,pass,observed")
    logged = read("verify/player.log").decode("utf-8-sig",errors="replace")
    counts = re.findall(r"R01_AUDIT checks=(\d+) errors=(\d+)",logged)
    bad = [(r["face"],r["check"]) for r in qa if r["pass"]!="1"]
    result["qa"] = dict(rows=len(qa),failed=bad,log=counts)
    if counts!=[(str(len(qa)),str(len(bad)))] or bad:
        fail.append("QA 或日志不符")
    ends = endpoints(qa,proof)
    walked = "verify/walked.csv"
    raw_rows = table(read(walked),HEADER) if (batch/walked).exists() else None
    pins = PINS.get(batch.name.upper())
    actual = (inputs["工程/hashes.csv"],assembly,inputs["verify/qa.csv"],inputs.get(walked))
    if pins is not None:
        if pins[:3]!=actual[:3] or (raw_rows is not None and pins[3]!=actual[3]):
            fail.append("批次指纹不符，禁止签收")
        result["anchor"] = "match" if actual==pins else "incomplete_or_mismatch"
    else:
        result["anchor"] = "unregistered"
        pending.append("无独立批次指纹，核对签收来源")
    if raw_rows is not None and proof!=NEW:
        fail.append("旧版没有 walked 写出逻辑")
    rows,issues = trace(raw_rows,ends)
    runs,doors = split_trace(rows or [])
    result["endpoints"] = dict(overview(ends),points=ends)
    if (not all(r["reached"] for r in ends) or result["endpoints"]["unplanned"] or
            result["endpoints"]["zones"]["BEYOND"]!=2 or result["endpoints"]["well_body_margin"]<0):
        fail.append("终点或门界异常")
    if rows is None:
        pending.extend(issues)
        result["trace"] = dict(status="UNMEASURED")
    else:
        summary = overview(rows,runs)
        result["trace"] = dict(summary,issues=issues,runs=len(runs),doors=doors,
                               max_abs_dh=max((abs(a["p"][2]-b["p"][2]) for a,b in segments(rows)
                                               if follow(a,b)),default=None))
        if (issues or summary["unplanned"] or summary["well_body_margin"]<0 or len(doors)!=2
                or any(abs(d["xs"][0])>1.10-BODY or "/main/8/" not in d["id"] for d in doors)):
            fail.append("步序、压栅或门界异常")
        if summary["not_grounded"]:
            pending.append("有未落地样本，复看原步序")
        result["trace"]["status"] = "REVIEW" if issues or summary["not_grounded"] else "RECORDED"
    # Only a SiteAudit table in the selected batch is eligible. Do not borrow a
    # previous player's output or pick one of two ambiguous candidates.
    sites = []
    for path in sorted(batch.rglob("*.csv")):
        guard()
        require(path.resolve().is_relative_to(batch), "跨批次 CSV")
        with path.open("rb") as stream:
            header = stream.readline(512).decode("utf-8-sig",errors="replace").strip()
        if header.startswith("face,id,type,label,tx") or "siteaudit" in path.name.lower():
            sites.append(path.relative_to(batch).as_posix())
    require(len(sites)<=1, "多份 SiteAudit，须核批次")
    result["site"] = site(table(read(sites[0]),SITE) if sites else None)
    if sites:
        sitefile = sites[0]
        sitelog = (Path(sitefile).parent/"player.log").as_posix()
        if batch.name.upper()=="B03" and inputs[sitefile]!="12546143d13c55ba87ff6d2369bbf2fbc5c23b4a1b9f783abd552fdb4e7b6890":
            fail.append("B03 SiteAudit 指纹不符")
        if (batch/sitelog).is_file():
            content = read(sitelog).decode("utf-8-sig",errors="replace")
            marker = re.findall(r"SITE CHECK total=(\d+) review=(\d+)",content)
            result["site"]["log"] = marker
            if marker!=[(str(result["site"]["rows"]),str(len(result["site"]["REVIEW"])))]:
                fail.append("SiteAudit 与日志不符")
        else:
            pending.append("SiteAudit 日志未到")
    if not sites:
        pending.append("同批 SiteAudit 12 条未测")
    elif result["site"]["status"]!="PASS":
        fail.append("SiteAudit 不完整、R01 REVIEW 或回算异常")
    pending.append("#51 连续上床、落脚高度及反向退出未证")

    models = "Assets/Environment/Models/"
    env = {}
    for num in ("04","09","42"):
        env[num] = parse(bound(models+"Env"+num+".json"))
        require(env[num]["module"]==num and env[num]["sha256"].lower()==
                index[models+"Env"+num+".fbx"]["sha256"].lower(), "模型指纹不一致 "+num)
    for name in ("Assets/Editor/LoopBuilder.cs","Assets/Scripts/SiteAudit.cs"):
        source = bound(name,U/name).decode("utf-8-sig")
        compact = "".join(source.split())
        tokens = (["cc.stepOffset=.34f","cc.radius=.27f","cc.skinWidth=.03f"] if "LoopBuilder" in name
                  else ["hide?1.02f:1.62f","vertical<.12f||vertical>1.42f","hide?.20f:prop?1.18f:1.58f"])
        require(all(v in compact for v in tokens),name+" 门槛需复核")
    if proof==NEW:
        name = "Assets/Scripts/Lighting/BedroomProof.cs"
        bound(name,U/name)
    data = parse(read("U/data.json",U/"Assets/新地编/data.json",LOCK))
    require(data["rooms"][0]["s1"]==DOOR and all(
        dist(q,tuple(data["marks"][i-1][k] for k in ("x","s","z")))<EPS
        for i,(_,_,q) in FIXED.items()),"原地编标记")
    result["stair"] = check_stair(read("U/整座神殿.fbx",U/"Assets/新地编/整座神殿.fbx",STAIR))
    boxes = {key:[Contact(key+"."+str(i),r,"A") for i,r in enumerate(env[key]["boxes"])
                  if r["room"]=="R01"] for key in ("04","09")}
    require(len(boxes["04"])==7 and all(r["group"]=="S" for r in env["04"]["boxes"]),
            "床结构变更")
    result["bed51"] = bed_check(boxes["04"])
    if result["bed51"]["blockers"]:
        fail.append("床内静态路径异常")
    case = boxes["09"][6]
    require(abs(case.top-13.207)<EPS and case.planar((-5.75,10.9))<=EPS, "柜底变更")
    result["reference_lines"] = LINES
    raw = bound(models+"Env42.fbx",U/models/"Env42.fbx")
    objects = env["42"]["objects"]
    require(sorted(o["lod"] for o in objects)==[0,1] and all(
        o["room"]=="R01" and o["state"]=="C" for o in objects), "毯面版本不符")
    for obj in objects:
        guard()
        triangles,near = surfaces(raw,obj,env["42"]["sha256"].lower())
        mesh = Mesh([Patch(t) for t in triangles],boxes["09"])
        label = "LOD"+str(obj["lod"])
        sections = {k:section(mesh,line,case) for k,line in LINES.items()}
        level = dict(tri=obj["tri"],upper=len(triangles),cloth_well_margin=near[0]-RADIUS,
                     closest=near[1:],endpoints=point_scan(mesh,ends,case,True),sections=sections)
        if near[0]<RADIUS-EPS or level["endpoints"]["counts"]["NO_XY"]:
            fail.append(label+" 压栅或端点投影缺失")
        if any(r["projection_gap"] for r in sections.values()):
            fail.append(label+" 参考线缺毯")
        if rows:
            level["trace"] = dict(point_scan(mesh,rows,case),**scan_runs(mesh,runs))
            if level["trace"]["counts"]["NO_XY"] or level["trace"]["count"]:
                fail.append(label+" 移动点或线段有投影缺口")
            if level["trace"]["counts"]["unexplained_cc"]:
                pending.append(label+" 局部高低面不能解释脚高，查悬空或穿面")
            if level["trace"]["counts"]["OFF_LEVEL"]:
                pending.append(label+" 毯面与对应支承高度不符")
        if any(r["strict"] for r in sections.values()):
            pending.append(label+" 严格高程例外见截面")
        result["lod"][label] = level
        del mesh,triangles
    guard()
    result["exit"] = 1 if fail else 2 if pending else 0
    return result


def main():
    guard()
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence",type=Path,metavar="BATCH")
    group.add_argument("--self-test",action="store_true")
    cli.add_argument("--json",action="store_true")
    args = cli.parse_args()
    if args.self_test:
        import test_steps
        result = test_steps.run()
    else:
        try:
            result = audit(args.evidence)
        except (OSError,KeyError,IndexError,TypeError,ValueError,ArithmeticError,csv.Error) as exc:
            result = dict(exit=2 if isinstance(exc,OSError) else 1,error=type(exc).__name__,
                          reason="缺文件或不可读" if isinstance(exc,OSError) else str(exc)[:180])
    guard()
    if args.json or "lod" not in result:
        print(json.dumps(result,ensure_ascii=False,allow_nan=False))
    else:
        print(result["batch"],"QA",result["qa"]["rows"],"终点",dict(result["endpoints"]["zones"]),
              "步迹",result["trace"].get("zones","未测"),"床",result["bed51"]["static"],
              "SiteAudit",result["site"]["status"])
        for key,row in result["lod"].items():
            print(key,"栅边净距",round(row["cloth_well_margin"],6),
                  "终点",dict(row["endpoints"]["counts"]),"步迹缺毯米",row.get("trace",{}).get("missing_length","未测"))
        print("异常",result["failures"],"待核",result["pending"])
    return result["exit"]


if __name__=="__main__":
    sys.exit(main())
