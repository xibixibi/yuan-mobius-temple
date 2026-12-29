"""Validate the optional stock V0.2 -shots triplets and measure major edge registration."""
from pathlib import Path
import argparse, csv, hashlib
import numpy as np
from PIL import Image
p=argparse.ArgumentParser()
p.add_argument("root",type=Path,help="comparison folder with 原版, 清晨 and 深夜")
root=p.parse_args().root.resolve()
fingerprints=set()
def photo(kind,key):
    path=root/kind/key
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    with Image.open(path) as im:
        if im.size!=(1600,900) or im.mode!="RGB":raise ValueError(path)
        rgb=np.asarray(im,dtype=np.float32)
    if digest in fingerprints: raise ValueError("duplicate "+str(path))
    fingerprints.add(digest)
    y=rgb[...,0]*.2126+rgb[...,1]*.7152+rgb[...,2]*.0722
    if y.std()<4.5 or np.mean((rgb[...,0]>240)&(rgb[...,1]<20)&(rgb[...,2]>240))>.001:
        raise ValueError("check "+str(path))
    # Average luminance of 4px square cells. Gradient energy is compared on
    # this analytical grid only. Source files are never re-encoded.
    grid=y.reshape(225,4,400,4).mean(axis=(1,3))
    gy,gx=np.gradient(grid)
    r=np.hypot(gx,gy)
    v=np.minimum(r,max(2.,np.percentile(r,96)))
    return y,v
def align(a,b):
    # Estimate offsets of salient edges in a window of +/- 24 original pixels.
    # Large changes in materials can reduce the correlation score.
    x=a[8:-8,8:-8].copy()
    y=b[8:-8,8:-8].copy()
    x-=x.mean()
    y-=y.mean()
    numerator=np.fft.irfft2(np.fft.rfft2(x).conj()*np.fft.rfft2(y),s=x.shape,axes=(0,1))
    v=np.fft.fftshift(numerator)/np.sqrt((x*x).sum()*(y*y).sum())
    cy,cx=(d//2 for d in v.shape)
    roi=v[cy-6:cy+7,cx-6:cx+7]
    dy,dx=np.unravel_index(roi.argmax(),roi.shape)
    return int(dx-6)*4,int(dy-6)*4,round(float(roi[6,6]),4)
output=[]
for k in range(30):
    key=f"{k:02}.png"
    org,edges=photo("原版",key)
    for hour in ("清晨","深夜"):
        new,new_edges=photo(hour,key)
        dx,dy,score=align(edges,new_edges)
        output.append(dict(key=key,room=f"R{k%15+1:02}",face="AB"[k//15],hour=hour,
             old_mean=round(float(org.mean()),3),new_mean=round(float(new.mean()),3),
             zero_lag=score,offset_x=dx,offset_y=dy))
with (root/"原版对照.csv").open("w",encoding="utf-8-sig",newline="") as f:
    writer=csv.DictWriter(f,list(output[0]));writer.writeheader();writer.writerows(output)
no_shift=sum(not (r["offset_x"]or r["offset_y"])for r in output)
print(len(fingerprints),"frames",len(output),"comparisons",no_shift,"no offset on 4px grid")
print("Weakest correlation",min(output,key=lambda r:r["zero_lag"]))
if no_shift<len(output):
    print("Review",[(r["room"],r["face"],r["hour"],r["offset_x"],r["offset_y"])for r in output if r["offset_x"]or r["offset_y"]])
