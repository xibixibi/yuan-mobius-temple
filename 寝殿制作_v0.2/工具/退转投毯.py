"""python -B 退转投毯.py B05a [retreat|retreatTurn]
stdout JSON. Exit 0=sampled coverage, 1=observed gap/source run failure,
2=bad evidence or stop. No writes. Distances are planar, not sole contacts.
"""
import csv
import hashlib
import io
import json
import math
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import groupby
from pathlib import Path

sys.dont_write_bytecode = True
W = Path(__file__).resolve().parents[1]
STOP = W.parent / "环境暂停.flag"
if STOP.exists():
    raise SystemExit("STOP")
sys.path.insert(0, str(W / "工具/技术审计/E14"))
from audit_steps import Mesh, Patch, surfaces
from e14_geom import snap, require

RIM = [(.27*math.cos(i*math.tau/64), .27*math.sin(i*math.tau/64)) for i in range(64)]
NAME = "R01_C_SanctuaryCloth"


def guard():
    require(not STOP.exists(), "STOP")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    guard()
    data = path.read_bytes()
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True))
    require(rows and all(None not in r and None not in r.values() for r in rows),
            "empty or broken CSV: " + path.name)
    return rows, sha(data)


def frozen(batch):
    folder = batch / "工程"
    rows, _ = read(folder / "hashes.csv")
    pins = {r["file"].replace("\\", "/"): r["sha256"].lower() for r in rows}
    require(len(pins) == len(rows), "duplicate freeze pin")
    key = "Assets/Environment/Models/Env42"
    data = (folder / "Env42.json").read_bytes()
    spec = json.loads(data.decode("utf-8-sig"))
    digest = pins[key + ".fbx"]
    require(sha(data) == pins[key+".json"] and spec["sha256"].lower() == digest,
            "Env42 manifest/hash mismatch")
    assembly = (batch / "assembly.sha256").read_text(encoding="utf-8-sig").strip().lower()
    require([h for k,h in pins.items() if k.endswith("/Assembly-CSharp.dll")] == [assembly],
            "assembly mismatch")
    objects = sorted(spec["objects"], key=lambda r: r["lod"])
    require(spec["module"] == "42" and [o["lod"] for o in objects] == [0,1] and
            len({o["source"] for o in objects}) == 2 and
            all(o["name"] == NAME and o["state"] == "C" and o["room"] == "R01"
                and o["main"] == objects[0]["node"] for o in objects), "unexpected carpet pair")
    topo, _ = read(folder / "EnvironmentTopology.csv")
    actual = [(int(r["level"]), r["fbx"], int(r["expected"]), int(r["imported"]))
              for r in topo if r["module"] == "42" and r["room"] == "R01" and r["mesh"] == NAME]
    require(sorted(actual) == [(o["lod"],o["source"],o["tri"],o["tri"]) for o in objects],
            "imported Env42 topology mismatch")
    source = W.parent / "神殿_寝殿_v0.2/新地编预览_v0.2/_制作源文件/Unity试走工程"
    for path in (folder/"Env42.fbx", source/(key+".fbx")):
        if path.is_file():
            raw = path.read_bytes()
            if sha(raw) == digest:
                return objects, raw, dict(fbx=digest, manifest=sha(data), assembly=assembly)
    raise ValueError("No matching frozen Env42.fbx in batch or source project")


def tracks(folder):
    rows, digest = read(folder / "retreat.csv")
    runs = defaultdict(list)
    for r in rows:
        key = int(r["run"])
        r["tick"],r["frame"] = int(r["tick"]),int(r["frame"])
        for k in ("x","s","z","backM"):
            r[k] = float(r[k])
            require(math.isfinite(r[k]), "invalid position")
        require(r["face"] in ("A","B") and r["phase"] and abs(r["s"]+r["z"]) < .0001,
                "bad face, phase or axis")
        require(r["tick"] == len(runs[key])+1 and
                (not runs[key] or runs[key][-1]["frame"]+1 == r["frame"]), "missing or duplicate tick/frame")
        runs[key].append(r)
    summary = {}
    if (folder / "retreat_runs.csv").exists():
        meta, _ = read(folder/"retreat_runs.csv")
        summary = {int(r["run"]):r for r in meta}
        require(len(summary) == len(meta) and set(summary) == set(runs), "run summary mismatch")
    return runs, summary, digest


def projector(raw, obj, digest):
    guard()
    triangles, _ = surfaces(raw, obj, digest)
    guard()
    mesh = Mesh([Patch(t) for t in triangles])
    guard()

    # For a point outside every top triangle the closest point is on an edge.
    # Expand until the closest distance is bounded by the searched square.
    def distance(p):
        radius = .04
        while radius <= 64:
            x,s = p
            near = min((math.dist(p, snap(a,b,p))
                        for t in mesh.candidates((x-radius,s-radius),(x+radius,s+radius))
                        for a,b in t.edges), default=math.inf)
            if near <= radius:
                return near
            radius *= 2
        raise ValueError("point beyond carpet search domain")

    def gap(x,s):
        p = x,s
        if any(t.has(p) for t in mesh.candidates(p,p)):
            return 0.
        return distance(p)

    @lru_cache(maxsize=20000)
    def sample(face,x,s):
        sign = 1 if face=="A" else -1
        center = gap(sign*x,s)
        rim = [gap(sign*(x+dx),s+ds) for dx,ds in RIM]
        return center, [(i,d) for i,d in enumerate(rim) if d > 0]
    return sample


def location(r):
    return dict(tick=r["tick"],frame=r["frame"],face=r["face"],x=r["x"],s=r["s"],backM=r["backM"])


def segment(rows, test):
    counts = Counter(ticks=len(rows), center_gap_ticks=0, rim_gap_ticks=0,
                     rim_samples=64*len(rows), rim_missing=0)
    worst = {}
    misses = []
    for j,r in enumerate(rows):
        if j%32 == 0:
            guard()
        center,rim = test(r)
        if not (center or rim):
            continue
        counts.update(center_gap_ticks=int(center>0),rim_gap_ticks=int(bool(rim)),rim_missing=len(rim))
        mask = sum(1 << i for i,_ in rim)
        # Run-length encode identical consecutive misses, never discard a failed tick.
        token = [r["tick"],r["tick"],bool(center),f"{mask:016x}"]
        if misses and misses[-1][1]+1 == r["tick"] and misses[-1][2:] == token[2:]:
            misses[-1][1] = r["tick"]
        else:
            misses.append(token)
        if center and center > worst.get("center",{}).get("m",0):
            worst["center"] = dict(location(r),m=center)
        if rim:
            k,d = max(rim,key=lambda pair:pair[1])
            if d > worst.get("rim",{}).get("m",0):
                worst["rim"] = dict(location(r),m=d,dir=k,
                                    point=[r["x"]+RIM[k][0],r["s"]+RIM[k][1]])
    return dict(run=int(rows[0]["run"]),phase=rows[0]["phase"],face=rows[0]["face"],
                ticks=[rows[0]["tick"],rows[-1]["tick"]],counts=dict(counts),
                worst=worst,misses=misses)


def totals(parts):
    counts = Counter()
    worst = {}
    for part in parts:
        counts.update(part["counts"])
        for key,x in part["worst"].items():
            if key not in worst or x["m"] > worst[key]["m"]:
                worst[key] = dict(x,phase=part["phase"],run=part["run"])
    return dict(counts=dict(counts),worst=worst)


def boundary(rows, test, reverse="backS"):
    # Only bracket observed transitions. No extrapolation past the actual path.
    data = []
    for phase,group in groupby(rows,key=lambda r:r["phase"]):
        if phase != reverse:
            continue
        seq = list(group)
        before = seq[0]["tick"]-2
        prev = rows[before] if before>=0 and rows[before]["face"]==seq[0]["face"] else None
        item = dict(phase=phase,ticks=[seq[0]["tick"],seq[-1]["tick"]],max_back_m=max(r["backM"] for r in seq))
        for k,field in enumerate(("center","rim")):
            i = next((i for i,r in enumerate(seq) if test(r)[k]),None)
            if i is None:
                item[field] = dict(last_sample_ok=location(seq[-1]), first_miss=None)
                continue
            a,b = seq[i-1] if i else prev,seq[i]
            info = dict(first_miss=location(b),last_sample_ok=None)
            if a and not test(a)[k]:
                info["last_sample_ok"] = location(a)
                lo,hi = 0.,1.
                for _ in range(16):
                    t = (lo+hi)*.5
                    point = dict(face=b["face"],x=a["x"]+(b["x"]-a["x"])*t,
                                 s=a["s"]+(b["s"]-a["s"])*t)
                    if test(point)[k]:
                        hi = t
                    else:
                        lo = t
                info["linear_crossing_m"] = round(a["backM"]+(b["backM"]-a["backM"])*hi,6)
            item[field] = info
        data.append(item)
    return data


def route_issues(runs,summary,turn):
    """A missing or mislabeled track cannot pass on a subset of its samples."""
    issues=[]
    n=4 if turn else 8
    if list(runs)!=list(range(n)) or set(summary)!=set(runs):
        issues.append(f"expected {n} ordered runs with summaries")
    for run,rows in runs.items():
        guard()
        meta=summary.get(run,{})
        if meta.get("pass")!="1" or meta.get("failure"):
            issues.append(f"run {run}: {meta.get('failure') or 'source failure'}")
        faces=[k for k,_ in groupby(r["face"] for r in rows)]
        expected="BA" if run%2 else "AB"
        night=run>=n//2
        immediate=not turn and bool(run&2)
        if ("".join(faces)!=expected or meta.get("startFace")!=expected[0] or
                meta.get("immediate")!=str(immediate) or
                any(r["night"]!=str(night) or r["dirt"]!=("4" if night else "0") for r in rows)):
            issues.append(f"run {run}: face, time, dirt or immediate mismatch")
        phases=[k for k,_ in groupby(r["phase"] for r in rows)]
        path="spawn arc ring junction approach aim holdE".split()
        if not immediate:
            path.append("observe")
        if turn:
            path.extend(("backTurn","feet","turn","look"))
        else:
            path.extend(("backS","still"))
            # Older long regressions lack the short step's recovery leg.
            if "recover" in phases:
                path.append("recover")
            path.extend(("turn","look","retrace"))
        path.extend(("return","ringEnd","finish"))
        if phases!=path:
            issues.append(f"run {run}: incomplete or mixed phase sequence")
        reverse="backTurn" if turn else "backS"
        if any(r["sHeld"]!=str(r["phase"]==reverse) or
               (r["phase"] in (reverse,"feet","return","ringEnd","finish") and r["face"]!=expected[1])
               for r in rows):
            issues.append(f"run {run}: reverse input or post-flip face mismatch")
    return issues


def main(args):
    guard()
    require(len(args) in (1,2),"usage: python -B 退转投毯.py B05a [retreat|retreatTurn]")
    group=args[1] if len(args)>1 else "retreat"
    require(group in ("retreat","retreatTurn","retreatLong","retreatHUD"),"invalid group")
    turn=group=="retreatTurn"
    reverse="backTurn" if turn else "backS"
    root = (W/"取证").resolve()
    batch = (root/args[0]).resolve()
    folder = batch/group/"capture"
    require(batch.parent == root and folder.resolve()==folder,"invalid evidence path")
    runs,summary,digest = tracks(folder)
    objects,raw,pins = frozen(batch)
    issues = route_issues(runs,summary,turn)
    out = dict(batch=batch.name,group=group,folder=str(folder.relative_to(batch)),pins=pins,track_sha256=digest,
               ticks=sum(map(len,runs.values())),issues=issues,rule="World (x,s=-z), metres. Center + 64 points r=.27. Bit i from +x toward +s. "
               "misses=[tick0,tick1 inclusive,center_missing,rim_hex]. m=nearest projected top triangle. "
               "linear_crossing_m interpolates between recorded centers, not a measured step or shoe contact. "
               f"Boundary only for {reverse}. backM is projected onto the initial heading. "
               "Stationary ticks counted as recorded. Return includes return, ringEnd and finish.",
               levels={})
    for obj in objects:
        sample = projector(raw,obj,pins["fbx"])
        def test(r):
            return sample(r["face"],r["x"],r["s"])
        level = dict(triangles=obj["tri"],runs={},phases={})
        out["levels"][obj["lod"]] = level
        sums = defaultdict(Counter)
        for run,rows in runs.items():
            guard()
            parts = [segment(list(g),test) for _,g in groupby(rows,lambda r:(r["phase"],r["face"]))]
            for part in parts:
                sums[part["phase"]].update(part["counts"])
            level["runs"][run] = dict(start=rows[0]["face"],end=rows[-1]["face"],
                                     night=rows[0]["night"],dirt=rows[0]["dirt"],
                                     immediate=summary.get(run,{}).get("immediate"),
                                     total=totals(parts),
                                     boundary=boundary(rows,test,reverse),segments=parts)
        level["return_path"] = totals(p for r in level["runs"].values() for p in r["segments"]
                                      if p["phase"] in ("return","ringEnd","finish"))
        level["total"] = totals(p for r in level["runs"].values() for p in r["segments"])
        require(level["total"]["counts"]["ticks"] == out["ticks"] and
                level["total"]["counts"]["rim_samples"] == 64*out["ticks"], "incomplete coverage")
        level["phases"] = sums
        level["gap"] = any(c["center_gap_ticks"] or c["rim_missing"] for c in sums.values())
        del sample
        guard()
    out["pass"] = not issues and not any(l["gap"] for l in out["levels"].values())
    return out


if __name__ == "__main__":
    try:
        result = main(sys.argv[1:])
        guard()
        print(json.dumps(result,allow_nan=False,separators=(",",":")))
        sys.exit(0 if result["pass"] else 1)
    except (ValueError,KeyError,TypeError,OSError,csv.Error,IndexError) as e:
        print(json.dumps({"error":str(e),"pass":False}))
        sys.exit(2)
