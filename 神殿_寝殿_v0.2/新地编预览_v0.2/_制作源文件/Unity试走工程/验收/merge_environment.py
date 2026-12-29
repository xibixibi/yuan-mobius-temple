"""Join disjoint independent Player runs in a local QA scratch folder.

Hard links preserve original captures, including full-resolution JPG frames.
Use on the same volume. Never run a player or mutate captures in the joined folder.
"""
from pathlib import Path
import os,argparse
def link_tree(src,dst):
    if not src.is_dir() or src.is_symlink(): raise ValueError(src)
    dst.mkdir(parents=True,exist_ok=False)
    for file in src.rglob('*'):
        out=dst/file.relative_to(src)
        if file.is_symlink(): raise ValueError(file)
        if file.is_dir(): out.mkdir(exist_ok=True)
        elif file.is_file():
            out.parent.mkdir(exist_ok=True,parents=True)
            os.link(file,out)
def join(out,parts):
    # A failed or partial job can be kept for diagnosis. Only explicitly
    # selected runs may enter the consolidated review.
    if out.exists():raise FileExistsError(out)
    takes={}
    for d in parts:
        raw=d/'验收/实测数据'
        if not raw.is_dir():raise FileNotFoundError(raw)
        for sub in raw.iterdir():
            if not sub.is_dir():continue
            if sub.name in takes:raise ValueError((sub,takes[sub.name]))
            takes[sub.name]=sub
        for item in ('高清实机','画质对照','影像'):
            if (d/item).is_dir():link_tree(d/item,out/item)
    for name,src in takes.items():
        link_tree(src,out/'验收/实测数据'/name)
    for folder in parts:
        for file in (folder/'验收').iterdir():
            if file.name in ('门槛复核.json','连续过门.csv','影片复核.json'):
                os.link(file,out/'验收'/file.name)
    with (out/'验收/批次.txt').open('x',encoding='utf-8') as f:
        for name,src in sorted(takes.items()):
            f.write(name+'  '+src.parents[2].name+'\n')
    print('Joined',len(takes),'groups from',len(parts),'runs',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('runs',type=Path,nargs='+')
    a=p.parse_args()
    join(a.out,a.runs)
