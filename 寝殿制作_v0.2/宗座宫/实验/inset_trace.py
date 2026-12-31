"""Reproject the inset of the R01 left F03 leaf into the recorded torch orbit.
Usage: python -B inset_trace.py TAKE_DIR csv_path. Read original Player frames,
not frames from the lossy side by side MP4. Each grid point remains attached
to the same wood. No correction for gloss, light, JPEG or sample footprint.
"""
from pathlib import Path
import csv
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates


def project(directory):
    x,y=np.meshgrid(np.linspace(-.130,.130,131),np.linspace(.177,.525,175))
    inset=np.vstack([-1.686+x.ravel(),13.338+y.ravel(),np.full(x.size,-3.795606)])
    stream=[]
    for line in (directory/'positions.tsv').read_text('utf-8-sig').splitlines():
        row=line.split()
        if not row or not row[0].startswith('take_chest_hand_'):
            continue
        assert int(row[0][-3:])==len(stream)
        ex,ez,ey,ax,az,ay,fov=map(float,row[1:8])
        eye=np.array([ex,ey,-ez])
        forward=np.array([ax,ay,-az])-eye
        forward/=np.linalg.norm(forward)
        right=np.cross([0.,1.,0.],forward)
        right/=np.linalg.norm(right)
        up=np.cross(forward,right)
        p=inset-eye[:,None]
        with Image.open(directory/(row[0]+'.jpg')) as im:
            w,h=im.size
            z=forward@p
            assert z.min()>0
            scale=.5*h/np.tan(np.deg2rad(fov)*.5)/z
            uv=np.array([(h-1)*.5-(up@p)*scale,(w-1)*.5+(right@p)*scale])
            assert uv.min()>=0 and uv[0].max()<h-1 and uv[1].max()<w-1
            stream.append(map_coordinates(np.asarray(im.convert('L'),dtype='f'),uv,order=1))
    assert len(stream)==120
    return np.stack(stream)


def run(directory,output):
    data=project(directory)
    change=np.diff(data,axis=0)
    # One frame reversal, magnitude limited by the smaller of the two changes.
    rev=np.where(change[1:]*change[:-1]<0,np.minimum(abs(change[1:]),abs(change[:-1])),0)
    results=np.stack([np.mean(data[1:-1],axis=1),np.mean(rev,axis=1),
                      np.mean(rev>32,axis=1)*100,np.mean(rev>64,axis=1)*100],axis=1)
    with output.open('w',encoding='utf8',newline='') as fp:
        writer=csv.writer(fp)
        writer.writerow(['frame','mean_luma','mean_reversal','pct_reversal_gt32','pct_reversal_gt64'])
        for i,vals in enumerate(results):
            writer.writerow([i+1]+[format(v,'.6f') for v in vals])
    print(directory.name,'max',np.max(results,axis=0),'median',np.median(results,axis=0),'peak32',1+np.argmax(results[:,2]))


if __name__=='__main__':
    if len(sys.argv)!=3:
        sys.exit(__doc__)
    run(Path(sys.argv[1]),Path(sys.argv[2]))
