"""Reproduce R01 moving asset inspections via the shipped Windows player.

write <new folder> creates positions.tsv for -palaceProof <folder> -palaceViews none.
compare <before folder> <after folder> checks clocks and compares aligned pillars.
Use 1440 x 900. This is not a realtime FPS test.
"""
import argparse
from pathlib import Path
import re, numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
def measure(section):
    d=Path(section);rows=[r.split() for r in (d/'positions.tsv').read_text().splitlines()]
    def point(v):return np.array([v[0],v[2],-v[1]])
    def unit(v):return v/np.linalg.norm(v)
    for key,sign in [('chest',1),('chest_hand',-1)]:
        xx,yy=np.meshgrid(np.linspace(.074,.0885,11),np.linspace(.294,.404,63))
        # Compare the original column footprints and an adjacent interior wood strip.
        xy=np.array([np.concatenate([xx,-xx,xx+.04,-xx-.04])+sign*1.686,13.338+np.tile(yy,(4,1)),np.full((252,11),-3.795606)]).reshape(3,-1)
        track=[]
        for frame in range(120):
            name='take_%s_%03d'%(key,frame)
            v=list(map(float,next(row[1:] for row in rows if row[0]==name)))
            pos,aim=point(v[:3]),point(v[3:6])
            f=unit(aim-pos);r=unit(np.cross([0,1,0],f));up=np.cross(f,r)
            x,y,z=np.stack([r,up,f])@(xy-pos[:,None])
            g=450/np.tan(np.deg2rad(v[6])/2)/z
            coords=np.array([449.5-y*g,719.5+x*g])
            assert coords.min()>0 and coords[0].max()<900 and coords[1].max()<1440
            im=np.asarray(Image.open(d/(name+'.jpg')).convert('L'),dtype=float)
            track.append(map_coordinates(im,coords,order=1).reshape(4,-1))
        a=np.stack(track)
        e=np.abs(np.diff(a,axis=0))
        for label,v in [('pillars',e[:,:2]),('control',e[:,2:])]:
            print(section,key,label,'abs.mean, p95, p99,>24%,max fraction >24%, pairs>10%',np.round([v.mean(), *np.percentile(v,[95,99]),(v>24).mean()*100,(v>24).mean((1,2)).max()*100, ((v>24).mean((1,2))>.10).sum()],4),flush=True)
    flame=[];small=[]
    for i in range(120):
        img=np.array(Image.open(d/('take_coals_night_%03d.jpg'%i)).convert('L'),float)
        flame.append(img[250:602,410:1030]); small.append(img[10:170,105:305])
    for label,reg in [('fire',flame),('wall',small)]:
        e=abs(np.diff(reg,axis=0))
        print(section,label,np.round([e.mean(),np.median(e.mean((1,2))),np.min(e.mean((1,2))),np.max(e.mean((1,2)))],4))

def poses():
    from math import pi,cos,sin
    lines=[]
    def take(name,e,a,f,n):lines.append("take_"+name+("_%03d "%n)+" ".join(str(round(x,6)) for x in (*e,*a,f,13,0)))
    for name in ('chest','chest_hand','hearth','coals_night','oil_night'):
     for i in range(120):
      t=i/119
      if 'chest' in name:
       # Smooth travelling approach on the right; follow the left pair with the hand lamp.
       s=1 if name=='chest' else -1
       take(name,(s*(1.686+.416*cos(pi*t)),4.705-.251*sin(pi*t),14.18+.17*cos(pi*t)),(s*1.686,3.796,13.706),54,i)
      if name=='hearth':take(name,(4.538+.46*sin(pi*t),7.404+t*1.15,14.065-.313*sin(t*pi)),(6.537,7.965,13.792),52,i)
      if name=='coals_night':take(name,(5.075,7.848,13.825),(6.51,7.965,13.704),43,i)
      if name=='oil_night':take(name,(1.46+.711*t,14.903,15.268-.19*t),(1.986,15.417,15.162),48,i)
    
    return lines

def check(d):
    assert (d/'positions.tsv').read_text().splitlines()==poses(),d
    log=(d/'player.log').read_text(encoding='utf8',errors='replace')
    take=re.findall('R01_TAKE (.*)',log)
    assert len(take)==600 and 'PALACE_PROOF_OK' in log
    for i,(row,camera) in enumerate(zip(take,poses())):
        assert row.split()[0]==camera.split()[0]
        assert abs(float(row.split('t=')[1].split()[0])-(4+(i%120)/30))<.0001
        assert ('hand=True' in row)==('chest_hand_' in row)
    return take

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='op',required=True)
    sub.add_parser('write').add_argument('folder',type=Path)
    two=sub.add_parser('compare')
    two.add_argument('before',type=Path)
    two.add_argument('after',type=Path)
    args=p.parse_args()
    if args.op=='write':
        args.folder.mkdir(parents=True,exist_ok=False)
        (args.folder/'positions.tsv').write_text('\n'.join(poses()),encoding='utf8')
    else:
        assert check(args.before)==check(args.after)
        for name in [args.before,args.after]:measure(name)
