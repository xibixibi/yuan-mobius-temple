"""Measure short light/dark reversals at fixed locations on the R01 votive.
Run python -B vigil_trace.py OLD_TAKE_DIR CSV [NEW_TAKE_DIR].
Requires positions.tsv + unscaled 120-frame Player JPG sequences in each.
OLD is the Env22 version. NEW is the Votive version. Front-facing samples
only. Surface profiles are sampled analytically from Env22 and votive.py,
not recovered from a depth buffer. Their sampled heights shift with the new
turning. Sample the same azimuth and relative band height for each version,
keeping only those three-frame runs on screen for both versions. Unlike a screen bounding box, each probe follows one material point
in a three-frame neighbourhood. A reversal can come from ordinary aliasing,
reflections, lighting or JPEG as well as actual depth conflict. Check video.
"""
from pathlib import Path
import csv
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

TAKES=('foot','cross','orbit')
ZONES=('plate','base','slope','cup')
N=360
# Physical height ranges on the bands, in mm above each version's plinth.
# The common plate annulus (radius 179 to 185 mm) is outside the foot.
# Other probes follow changed contours at homologous locations.
OLD={
 'plate': (0,0,None),
 'base': (10,20,[(10,151),(11,151),(12.5,153),(17.5,153),(19,151),(20,151)]),
 'slope':(52,104,[(43,140),(66,112),(97,87),(119,68)]),
 'cup':(604,613,[(604,166.85),(606.12,166.85),(606.13,168.44),(610.89,168.44),(610.90,166.85),(613,166.85)])}
NEW={
 'plate':(0,0,None),
 'base':(8,18,[(8,172),(9,172),(11,170),(14,168),(15,164),(18,161)]),
 'slope':(52,104,[(46,147,1),(54,135,4),(64,117,7),(79,97,8),(98,80,7),(115,70,5)]),
 'cup':(564,573,[(562,150),(565,153),(568,153),(571,154),(574,152)])}


def probes(modern):
    # Blender XY -> Unity X,-Z. Env22 revolve=-112; local +X has bearing -22.
    origin=(6.106,13.359,-10.967) if modern else (6.10572,13.360,-10.96717)
    a=np.deg2rad(np.arange(N))
    sin,cos=np.sin(a),np.cos(a)
    pitch=np.pi/(144 if modern else 26)
    local=a-np.deg2rad(112 if modern else -22)
    fac=np.cos(pitch)/np.cos((local%(pitch*2))-pitch)
    rings=[]
    for key,(lo,hi,path) in (NEW if modern else OLD).items():
        if key=='plate':
            z=np.zeros(7)
            radius=np.broadcast_to(np.arange(179,186)[:,None],(7,N))
            centre=(6.106,origin[1],-10.967)
        else:
            centre=origin
            z=np.linspace(lo,hi,11 if key!='slope' else 27)
            row=np.array(path).T
            radius=np.interp(z,*row[:2])[:,None]*fac
            if len(row)>2:
                radius-=np.interp(z,row[0],row[2])[:,None]*(.5+.5*np.cos(local*12))**1.75
        for h,r in zip(z,radius):
            rings.append(np.array([centre[0]+.001*r*sin,centre[1]+.001*h+0*sin,centre[2]+.001*r*cos]))
    return np.stack(rings,axis=1).reshape(3,-1),np.array([sin,cos])


def route(directory,take):
    records=[]
    for line in (directory/'positions.tsv').read_text('utf-8-sig').splitlines():
        row=line.split()
        if row and row[0].startswith('take_'+take+'_'):
            assert row[0]==f'take_{take}_{len(records):03d}'
            records.append((row[0],list(map(float,row[1:8]))))
    assert len(records)==120, (take,len(records))
    return records


def measure(directory,records,modern):
    xyz,bearing=probes(modern)
    stream=[]
    for name,(ex,ez,ey,ax,az,ay,fov) in records:
        eye=np.array([ex,ey,-ez])
        forward=np.array([ax,ay,-az])-eye
        forward/=np.linalg.norm(forward)
        right=np.cross([0.,1.,0.],forward)
        right/=np.linalg.norm(right)
        up=np.cross(forward,right)
        p=xyz-eye[:,None]
        def dot(v):
            return v[0]*p[0]+v[1]*p[1]+v[2]*p[2]
        with Image.open(directory/(name+'.jpg')) as im:
            w,h=im.size
            assert (w,h)==(1440,900)
            depth=dot(forward)
            assert depth.min()>0
            scale=.5*h/np.tan(np.deg2rad(fov)*.5)/depth
            uv=np.array([(h-1)*.5-dot(up)*scale,(w-1)*.5+dot(right)*scale])
            # Keep the central +/- 45 degrees, omit silhouettes and cropping.
            head=eye[[0,2]]-np.array([6.106,-10.967])
            valid=np.tile((head@bearing)>np.linalg.norm(head)*np.cos(np.pi/4),xyz.shape[1]//N)
            valid&=(uv[0]>3)&(uv[1]>3)&(uv[0]<h-4)&(uv[1]<w-4)
            result=np.full(len(valid),np.nan,dtype='f')
            result[valid]=map_coordinates(np.asarray(im.convert('L'),dtype='f'),uv[:,valid],order=1)
            stream.append(result)
    samples=np.stack(stream).reshape(len(stream),-1,N)
    return dict(zip(ZONES,np.split(samples,[7,18,45],axis=1)))


def metrics(stream):
    # A pair of changes in opposite directions, e.g. [51,93,56] scores 37.
    delta=np.diff(stream,axis=0)
    valid=np.isfinite(delta[1:]*delta[:-1])
    rev=np.where(delta[1:]*delta[:-1]<0,np.minimum(abs(delta[1:]),abs(delta[:-1])),0)
    return rev,valid


def run(old,output,new=None):
    with output.open('w',encoding='utf8',newline='') as fp:
        writer=csv.writer(fp)
        writer.writerow(['take','region','version','frame','probes','mean_reversal','q999_reversal','max_reversal','n_gt16','n_gt32',
                         'peak_x','peak_y','peak_z','prev_luma','current_luma','next_luma'])
        for take in TAKES:
            records=route(old,take)
            streams=[measure(old,records,False)]
            if new:
                assert records==route(new,take),'camera path changed'
                streams.append(measure(new,records,True))
            positions=[]
            for i in range(len(streams)):
                raw=probes(i==1)[0].reshape(3,-1,N)
                positions.append(dict(zip(ZONES,np.split(raw,[7,18,45],axis=1))))
            for key in ZONES:
                results=[metrics(samples[key]) for samples in streams]
                mask=np.logical_and.reduce([valid for _,valid in results])
                for index,(rev,_) in enumerate(results):
                    version=('old','new')[index]
                    for j,(r,m) in enumerate(zip(rev,mask)):
                        q=r[m]
                        if len(q):
                            h,k=np.unravel_index(np.where(m,r,-1).argmax(),r.shape)
                            pos=positions[index][key][:,h,k]
                            luma=streams[index][key][j:j+3,h,k]
                            writer.writerow([take,key,version,j+1,len(q),q.mean(),np.quantile(q,.999),q.max(),
                                             np.sum(q>16),np.sum(q>32),*pos,*luma])
                    u=rev[mask]
                    if u.size:
                        peak=1+(rev*mask).max(axis=(1,2)).argmax()
                        print(f'{take}/{key} {version} n={u.size} mean={u.mean():.2f} p99.9={np.quantile(u,.999):.1f} peak={u.max():.1f}@{peak} >16={np.mean(u>16)*100:.3f}% >32={np.mean(u>32)*100:.3f}%')
                    else:print(take,key,version,'not visible')


if __name__=='__main__':
    if len(sys.argv) not in (3,4):
        sys.exit(__doc__)
    run(*map(Path,sys.argv[1:]))

