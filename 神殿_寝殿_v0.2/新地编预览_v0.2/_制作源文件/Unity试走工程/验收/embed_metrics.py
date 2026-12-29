"""Insert measured per-scene metrics into the offline gallery. No server or file requests."""
from pathlib import Path
import sys, csv, json, re, math, datetime
root=Path(sys.argv[1]).resolve()
raw=root/"验收"/"实测数据"
target=root/"灯光图鉴.html"
album=target.read_text(encoding="utf-8")
table=[[None]*5 for _ in range(300)]
def verify(ok,what):
    if not ok:raise ValueError(what)
for group in ["levels","native","fsr"]:
    with (raw/group/"summary.csv").open(encoding="utf-8-sig",newline="") as fp:
        for row in csv.DictReader(fp):
            q=int(row["quality"])+(group=="fsr")
            r=int(row["room"][1:])-1
            index=20*r+int(row["night"])*10+int(row["back"])*5+int(row["dirt"])
            verify(0<=index<300 and 0<=q<5 and table[index][q] is None,row["room"])
            verify(row["screen_w"]=="2560"and row["screen_h"]=="1600"and row["steady_frames"]=="200","capture")
            verify(int(row["urp_fsr"])==int(q==4),"FSR")
            metrics=[round(float(row[k]),prec)for k,prec in [
                 ("mean_fps",1),("low_1pct_fps",1),("p99_ms",2),("max_ms",2)]]
            verify(all(x>0 and math.isfinite(x)for x in metrics),"timing")
            table[index][q]=metrics
verify(all(all(profiles)for profiles in table),"missing profile")
log=(raw/"native/run.log").read_text(encoding="utf-8-sig").splitlines()
device=log[1].split(" | ")[3].strip().replace("NVIDIA GeForce ","").replace(" GPU","")
verify("RTX 5070 Laptop" in device,"Different hardware")
stamp=datetime.date.fromisoformat(log[0][:10]).isoformat()
payload=json.dumps(dict(data=table,device=device,stamp=stamp),separators=(",",":"),ensure_ascii=False).replace("<",r"\u003c")
repl='<script id="perfData" type="application/json">'+payload+'</script>'
html,count=re.subn(r'<script id="perfData" type="application/json">.*?</script>',lambda m:repl,album,count=1,flags=re.S)
verify(count==1,"unknown gallery template")
target.write_text(html,encoding="utf-8")
print("Embedded 300 x 5 measured profiles in",target)
