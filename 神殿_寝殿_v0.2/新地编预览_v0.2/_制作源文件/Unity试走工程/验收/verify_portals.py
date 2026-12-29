"""Compare native Unity benchmark views from the same build with (-envNoPortals) and without the diagnostic argument."""
from pathlib import Path
from PIL import Image
import csv, numpy as np, sys
from verify_environment import verify_log

def read(folder):
    verify_log(folder)
    with next(folder.glob('environment*.csv')).open(encoding='utf-8-sig') as f:
        return {r['file']:r for r in csv.DictReader(f)}
def run(original, optimized, out):
    a,b=read(original),read(optimized)
    assert a.keys()==b.keys() and len(a)>=216
    records=[]
    for name,row in a.items():
        other=b[name]
        for k in row.keys()-{'waitFrames','stableFrames'}:
            assert other[k]==row[k],(name,k,row[k],other[k])
        file=original/name
        new=optimized/name
        if file.read_bytes()==new.read_bytes():
            records.append((name,0.,0.,0.,0))
            continue
        with Image.open(file) as im,Image.open(new) as equal:
            rgb=np.asarray(im,dtype=np.int16)
            rgb2=np.asarray(equal,dtype=np.int16)
        delta=np.max(np.abs(rgb-rgb2),axis=2)
        h,w=delta.shape
        tiles=delta.reshape(h//16,16,w//16,16).mean(axis=(1,3))
        records.append((name,float(delta.mean()),float(100*(delta>=8).mean()),float(tiles.max()),int(delta.max())))
    with out.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(('frame','mae_max_channel','changed8_pct','peak_block16','peak_delta'))
        w.writerows(records)
    flags=[r for r in records if r[2]>.02 or r[3]>3 or r[4]>36]
    print('Audited pairs',len(records),'exact decoded',sum(r[-1]==0 for r in records),'review',len(flags))
    for name,e,area,tile,peak in sorted(records,key=lambda r:-r[3])[:12]:
        if peak:print(name,round(e,4),round(area,4),round(tile,2),peak)
    if flags:raise SystemExit(2)
if __name__=='__main__':run(*[Path(p) for p in sys.argv[1:]])
