"""Measure local changes in fixed-pose Unity images. Never alter the captures."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from PIL import Image
from verify_environment import verify_log

def records(folder):
    verify_log(folder)
    with next(folder.glob('environment*.csv')).open(encoding='utf-8-sig') as f:
        frames=list(csv.DictReader(f))
    out={}
    for r in frames:
        assert r['hour']=='Night' and int(r['gray'])==0 and int(r['quality'])==3
        case=(r['room'],r['view'],r['face'],int(r['dirt']))
        assert case not in out
        out[case]=(folder/r['file'],tuple(r[k] for k in ['eyeX','eyeY','eyeZ','targetX','targetY','targetZ','qx','qy','qz','qw','verticalFov']))
    return out

def data(file):
    with Image.open(file) as img:
        # Compare in sRGB code values. The centre is the tissue fixing point.
        w,h=img.size
        rgb=np.asarray(img)
        assert rgb.std()>3.5,file
        return rgb[round(.11*h):round(.89*h),round(.22*w):round(.78*w),:].astype('int16')

def diff(a,b):
    delta=np.max(np.abs(a-b),axis=2)
    return float(delta.mean()),float((delta>=5).mean()*100),int(delta.max())

def main(s):
    a,b=records(s.early),records(s.late)
    assert len(a)==len(b)==300 and set(a)==set(b)
    assert all(a[k][1]==b[k][1] for k in a)
    stats=[]; flags=[]
    for index in range(1,16):
        r=f'R{index:02}'
        v,y=('EastLancet','MoonCradle') if index==1 else ('ChoirPier','VesperWings') if index==6 else ('Tissue','Witness')
        front=data(a[r,y,'A',0][0])
        reverse=data(a[r,y,'B',0][0])
        face_delta=diff(front,reverse)
        for face in 'AB':
            old=None
            noise=0
            for d in range(5):
                q=(r,v,face,d)
                current=data(a[q][0]);later=data(b[q][0])
                if d:
                    step=diff(old,current)
                else:step=('',0,0)
                old=current
                motion=diff(current,later)
                if d==0:noise=motion[1]
                if d==4 and (motion[1]-noise<=.02 or motion[2]<9):flags.append((r,face,'temporal',motion,noise))
                if d and step[0]<=.035:flags.append((r,face,'stage',d,step))
                stats.append([r,v,face,d,round(face_delta[0],6),*step,*motion,motion[1]-noise])
    with s.out.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow('room view face soil face_D0_mean step_mean step_5_pct step_max time_mean time_5_pct time_max time_excess_pct'.split())
        w.writerows(stats)
    print('Verified 600 photographs at fixed poses,',len(stats),'series steps.')
    for d in range(5):
        rows=[x for x in stats if x[3]==d]
        print('D'+str(d),'minimum adjacent mean',min(x[5]for x in rows),'median motion %',round(float(np.median([x[-1] for x in rows])),4))
    print('Check',len(flags),'cases by eye:',str(flags[:12]))
    if flags and s.strict:raise SystemExit(1)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['early','late','out']:p.add_argument(k,type=Path)
    p.add_argument('--strict',action='store_true')
    main(p.parse_args())
