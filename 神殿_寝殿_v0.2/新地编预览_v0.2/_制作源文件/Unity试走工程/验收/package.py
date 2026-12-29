"""Build or verify self-contained local deliverables. Only reads approved input trees."""
import argparse, hashlib, re, zipfile
from pathlib import Path, PurePosixPath
from html.parser import HTMLParser
from urllib.parse import unquote
from collections import Counter

p=argparse.ArgumentParser()
p.add_argument("root",type=Path)
p.add_argument("part",choices=("win","project","show","checksums"))
p.add_argument("--verify",action="store_true")
p.add_argument("--extract-new",type=Path)
a=p.parse_args()
root=a.root.resolve()
names={"win":"Yuan_Lighting_v0.2_Win64.zip","project":"Yuan_Lighting_v0.2_Unity.zip","show":"Yuan_Lighting_v0.2_Showcase.zip"}
def demand(ok,note):
    if not ok:raise RuntimeError(note)
def fingerprint(f):
    h=hashlib.sha256()
    with f.open("rb")as s:
        for block in iter(lambda:s.read(1024*1024),b""):h.update(block)
    return h.hexdigest()
def verify_name(arc):
    rel=PurePosixPath(arc)
    demand(not rel.is_absolute() and '..' not in rel.parts and not re.search(r'[\\:*?"<>|]',arc),arc)
def safe_input(src):
    src=src.resolve(strict=True)
    demand(src.is_file() and src.is_relative_to(root),str(src))
    relative=src.relative_to(root)
    demand(not any(x in ("Build","Temp","Library","Logs","obj","UserSettings",".git",".vs","__pycache__") for x in relative.parts),str(src))
    demand(not any("DoNotShip" in x or "BackUpThisFolder" in x for x in relative.parts),str(src))
    demand(src.suffix.lower() not in (".pdb",".sln",".user",".pyc",".dmp",".log",".bak",".tmp"),str(src))
    return src
if a.part=="checksums":
    target=root/"SHA256SUMS.txt"
    lines=[]
    for f in list(names.values())+["灯光图鉴.html","影像/灯光巡礼.mp4","影像/操作示范.mp4","验收/灯光验收报告.pdf"]:
        lines.append(fingerprint(root/f)+"  "+f)
    content="\n".join(lines)+"\n"
    if a.verify:demand(target.read_text(encoding="utf-8-sig")==content,"SHA256SUMS disagrees")
    else:target.write_text(content,encoding="utf-8")
    print(content)
    raise SystemExit
files={}
def register(f):
    checked=safe_input(f)
    key=checked.relative_to(root).as_posix()
    if a.part=="show":key="灯光开发版_v0.2/"+key
    verify_name(key)
    files[key]=checked
def bundle(rel):
    d=(root/rel)
    if d.is_file():register(d)
    else:
        demand(d.is_dir(),f"Missing {d}")
        for f in sorted(d.rglob("*")):
            if f.is_file():register(f)
class ReportAssets(HTMLParser):
    def handle_starttag(self,tag,attrs):
        if tag=="img":
            ref=unquote(dict(attrs)["src"])
            register(root/"验收"/ref)

if a.part in ("win","show"):
    for item in ["圆与莫比乌斯环_灯光.exe","圆与莫比乌斯环_灯光_Data/Managed/Assembly-CSharp.dll",
                 "圆与莫比乌斯环_灯光_Data/data.unity3d","UnityPlayer.dll","01 清晨主殿.cmd","02 清晨试走.cmd","03 窗口试走.cmd","启动说明.txt"]:
        demand((root/"Windows"/item).is_file(),item)
    bundle("Windows")
if a.part=="project":
    for item in ["Assets","Packages","ProjectSettings","美术","验收","开发版入口","Build-Lighting.ps1","Verify-Lighting.py","README.md"]:
        bundle("Unity工程/"+item)
    for item in ["Assets/Scenes/神殿灯光.unity","Assets/Resources/VaultRadiance.asset","Assets/Resources/LimeWash.asset",
        "Assets/Resources/FootTraffic.asset","Assets/Scripts/Lighting/LightingStudio.cs","Assets/Resources/InteriorProbe.compute",
        "Assets/新地编/整座神殿.fbx","Assets/新地编/位置点与路线.fbx","Packages/packages-lock.json"]:
        demand("Unity工程/"+item in files,item)
    demand(not any(k.endswith("Assets/Scripts/Lighting/PassageAudit.cs") for k in files),"QA instrumentation in Assets")
    for k,v in files.items():
        if k.startswith("Unity工程/Assets/") and not k.endswith(".meta"):
            demand(k+".meta" in files,"missing Unity GUID "+str(v))
        if k.endswith(".fbx"):demand(v.stat().st_size>250000,"LFS pointer "+str(v))
if a.part=="show":
    for item in ["先看这里.txt","灯光图鉴.html","高清实机","画质对照","影像/灯光巡礼.mp4","影像/操作示范.mp4",
        "验收/灯光验收报告.html","验收/灯光验收报告.pdf","验收/逐房帧率.csv","验收/超分画面对照.csv","验收/回归结果.txt","验收/试玩包构建.json","验收/单次_repeat.json",
        "验收/试走统计.json","验收/性能统计.json","验收/画面检查.csv","验收/门槛同机位.csv","验收/连续过门.csv","验收/门槛复核.json"]:
        bundle(item)
    ReportAssets().feed((root/"验收/灯光验收报告.html").read_text(encoding="utf-8-sig"))
    for group in ["原版","清晨","深夜"]:
        for i in range(30):register(root/"原版对照"/group/f"{i:02}.png")
    bundle("原版对照/原版对照.csv")
    for folder,count in [("高清实机",300),("高清实机/索引",15),("画质对照",60),("画质对照/四档",12)]:
        demand(len(list((root/folder).glob("*.jpg")))==count,folder)
    for optional in ["图鉴预览.jpg","验收/工程解压重建.json","验收/单次_repeatFsr.json","验收/画面统计.json","验收/影片复核.json","验收/实测数据/film/reel.csv","验收/实测数据/guide/guide.csv","验收/无缓存复核构建.json","验收/复测对照.csv","验收/返工记录","验收/实测数据/passages/S26_0208.jpg","验收/实测数据/passages/S27_0224.jpg"]:
        if (root/optional).exists():bundle(optional)
    for f in (root/"验收").glob("超时帧_*.csv"):register(f)
demand(len({k.casefold()for k in files})==len(files),"duplicate path")
dst=root/names[a.part]
if not a.verify:
    demand(not dst.exists(),str(dst)+" already exists")
    with zipfile.ZipFile(dst,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for member,f in sorted(files.items()):
            ext=f.suffix.lower()
            method=zipfile.ZIP_STORED if ext in (".mp4",".jpg",".jpeg",".png",".pdf") else zipfile.ZIP_DEFLATED
            z.write(f,member,compress_type=method)
output=a.extract_new.resolve() if a.extract_new else None
if output:
    demand(not output.exists(),"Extraction requires a fresh directory")
    output.mkdir(parents=True,exist_ok=False)
with zipfile.ZipFile(dst,"r") as z:
    demand(set(z.namelist())==set(files) and len(z.infolist())==len(files),"archive inventory")
    for entry in z.infolist():
        member=entry.filename
        verify_name(member)
        f=files[member];demand(entry.file_size==f.stat().st_size,"size differs "+member)
        # Reading through EOF performs the ZIP CRC check. Check bytes against the source too.
        digest=hashlib.sha256()
        with z.open(entry) as src:
            for buf in iter(lambda:src.read(1024*1024),b""):digest.update(buf)
        demand(digest.hexdigest()==fingerprint(f),"hash differs "+member)
        if output:
            extracted=Path(z.extract(entry,output)).resolve()
            demand(extracted.is_relative_to(output) and fingerprint(extracted)==digest.hexdigest(),"extraction "+member)
print("PASS",dst.name,len(files),"files",dst.stat().st_size,"bytes",fingerprint(dst),flush=True)
