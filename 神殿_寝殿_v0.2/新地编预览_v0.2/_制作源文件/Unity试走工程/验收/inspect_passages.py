"""Check the optional instrumented copy without retouching a frame."""
import argparse, csv, json
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
ap=argparse.ArgumentParser()
ap.add_argument("root",type=Path,help="Result folder of 复测.ps1 -Suite Passages")
root=ap.parse_args().root.resolve()
qa=root/"验收"
shots=qa/"实测数据"/"passages"
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
log=(shots/"player.log").read_text(encoding="utf-8-sig",errors="replace")
check("STUDIO PASS PassageAudit 28" in log and "STUDIO FAIL" not in log and "Exception:" not in log,"Player")
groups=defaultdict(list)
with (shots/"passages.csv").open(encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        check(0<int(row["lights"])<=4,"unexpected number of point lights")
        groups[int(row["caseId"])].append(row)
check(set(groups)==set(range(28)),"incomplete passage study")
def lum(img):
    with Image.open(shots/img) as im:
        check(im.size==(896,560),img)
        a=np.asarray(im,dtype=np.float32)
    return a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722
def rnd(x):
    return round(float(x),4)
def measure(x,y,k,r):
    err=y-x;gap=np.abs(err)
    # Mean signed change of a 1/16 by 1/10 screen tile. Useful to locate a
    # coherent shift in floor highlights, distinct from the full-screen mean.
    tile=err.reshape(10,56,16,56).mean(axis=(1,3))
    return dict(batch=k,frame=int(r["frame"]),room=r["room"],image=r["shot"],ready=int(r["reflectionReady"]),
        mean_delta=rnd(err.mean()),mae=rnd(gap.mean()),over35_pct=rnd((gap>35).mean()*100),
        max_tile=rnd(np.abs(tile).max()),floor_delta=rnd(err[330:,145:750].mean()))
frame_rows=[];studies=[];stairs=[]
for k,group in sorted(groups.items()):
    entry=group[0];end=group[-1]
    check(all(r["shot"]==f'S{k:02}_{int(r["frame"]):04}.jpg' for r in group),"Unexpected name")
    if k>=24:
        # Stair shots are deliberately spaced. Do not treat them as adjacent frames.
        ys=[float(r["y"])for r in group]
        check(ys[0]>ys[-1]+.5,"missing descent")
        for r in group:
            v=lum(r['shot'])
            check(rnd(v.std())>4,"blank stair frame")
        stairs.append(dict(batch=k,frames=len(group),start=entry["room"],end=end["room"],
                        drop=rnd(ys[0]-ys[-1]),samples=[group[x]["shot"] for x in [0,len(group)//2,-1]]))
        continue
    fixed=k%2==1
    check(len(group)==(94 if fixed else 150) and all(int(r["frame"])==i for i,r in enumerate(group)),f"frames {k}")
    check(all(int(r["fixed"])==int(fixed) for r in group),"camera type")
    if fixed:
        check(len({tuple(row[key] for key in ("x","y","z","yaw","pitch")) for row in group})==1,"locked camera")
    changes=[i for i in range(1,len(group)) if group[i]["room"]!=group[i-1]["room"]]
    check(len(changes)==1 and entry["room"]==entry["from"] and end["room"]==end["to"],f"room transition {k}")
    check(end["reflectionReady"]=="1","reflection queue did not settle")
    switch=changes[0]
    base=lum(entry["shot"]);metrics=[];prev=base
    for row in group[1:]:
        current=lum(row["shot"])
        metrics.append(measure(prev,current,k,row))
        prev=current
    def high(field):
        return max(metrics,key=lambda x:abs(x[field]))
    stats=dict(batch=k,locked=fixed,start=entry["from"],end=entry["to"],handoff=switch,
        peak=high("mae"),bias=high("mean_delta"),floor=high("floor_delta"),
        area=high("over35_pct"),transition=metrics[switch-1],endpoints=measure(base,prev,k,end),
        tile=high("max_tile"))
    studies.append(stats)
    frame_rows.extend(metrics)
    print(k,entry["from"]+"->"+entry["to"],"maxMAE",stats["peak"]["mae"],
          "maxBias",stats["bias"]["mean_delta"],">35",stats["area"]["over35_pct"],
          "switch",switch,"stepMAE",stats["transition"]["mae"],flush=True)
with (qa/"连续过门.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,list(frame_rows[0]));w.writeheader();w.writerows(frame_rows)
result=dict(shots=sum(map(len,groups.values())),frames=len(frame_rows),stairs=stairs,cases=studies)
for flag,name in [(True,"fixed"),(False,"moving")]:
    picked=[v for v in studies if v["locked"]==flag]
    def envelope(key,score):
        return max((a[key]for a in picked),key=lambda r:abs(r[score]))
    result[name]=dict(mae=envelope("peak","mae"),drift=envelope("bias","mean_delta"),
        area=envelope("area","over35_pct"),tile=envelope("tile","max_tile"),
        floor=envelope("floor","floor_delta"),switch=envelope("transition","mae"))
(qa/"门槛复核.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
# These are large luminance jumps between successive images, not comparisons
# of the initial room with the fully faded result in the other room.
check(result["fixed"]["mae"]["mae"]<3 and result["fixed"]["area"]["over35_pct"]<1.5,
      "Review the fixed-camera frames before accepting")
check(abs(result["moving"]["drift"]["mean_delta"])<5,"Review whole-frame flashes")
print("PASS",result["shots"],"captures,",len(frame_rows),"adjacent pairs, 4 descents")
