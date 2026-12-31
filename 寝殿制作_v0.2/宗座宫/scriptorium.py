"""Author the open codex, quill and burned tapers from their source GLBs.
The leaf carries abstract pen ductus, not a new readable text or a quest mark.
The companion illumination and the backs of the original quires are retained.
"""
from math import sin, cos, pi
import random
from PIL import Image, ImageDraw
import numpy as np
from models import read, write_mesh, out
from refine import warp


def manuscript():
    rng = random.Random(1729)
    scale=2
    page=Image.new("RGB",(1024*scale,1536*scale),"#dcc499")
    d=ImageDraw.Draw(page)
    gold="#b68734"; blue="#233d61"; red="#943831"; green="#53633f"; umber="#513325"
    def pt(p):return tuple(round(scale*x) for x in p)
    def ink(path,c,w):d.line(list(map(pt,path)),fill=c,width=max(1,round(scale*w)),joint="curve")
    def shape(p,c):d.polygon(list(map(pt,p)),fill=c)
    def disk(x,y,r,c):d.ellipse([pt((x-r,y-r)),pt((x+r,y+r))],fill=c)
    def cubic(p,q,r,s):
        return [tuple(a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+e*t**3 for a,b,c,e in zip(p,q,r,s)) for t in np.linspace(0,1,22)]
    def leaf(x,y,a,l,c):
        def transform(i,j):return (x+l*(i*cos(a)-j*sin(a)),y+l*(i*sin(a)+j*cos(a)))
        p,q,t=[transform(*v) for v in [(0,0),(.73,.03),(1,-.19)]]
        shape(cubic(p,transform(.44,-.38),transform(.57,.13),t)+cubic(t,transform(.69,.3),transform(.34,.34),p),c)
        ink([p,q],gold,max(1,l*.039))
    def rose(x,y,r,c):
        for j in range(8):
            a=j*pi/4
            leaf(x,y,a,r,c if j%2 else gold)
        disk(x,y,r*.32,umber);disk(x,y,r*.236,gold);disk(x-.7,y-1,r*.123,"#fcde91")
    for i,col in [(0,umber),(3,gold),(10,blue),(16,gold)]:
        d.rectangle([pt((81+i,103+i)),pt((931-i,1427-i))],outline=col,width=scale*(3 if i==3 else 1))
    for x in [135,511,890]:
        ink([(x,156),(x,1376)],"#af7754",1)
    for y in (126,1405):
        for side in [-1,1]:
            arc=cubic((507,y),(507+side*118,y-54),(507+side*272,y+51),(507+side*391,y))
            ink(arc,umber,4);ink(arc,gold,2)
            for j,(x,v) in enumerate(arc[2:-1:2]):
                leaf(x,v,(0 if side==1 else pi)+(-1)**j*.69,23+j%3*4,[blue,red,green][j%3])
        rose(507,y,27,red)
    for j in range(7):
        y=182+j*174
        x=897
        st=cubic((x,y),(x-53,y+82),(x+74,y+110),(x,y+174))
        ink(st,green,3)
        for a,(px,py) in enumerate(st[3::4]):leaf(px,py,2.46 if a%2 else .94,26+5*(a%2),blue if a%2 else green)
        rose(x,y,23,blue if j%2 else red)
    # A squared pen, with grouped minims, half uncials, pen lifts, rubrics
    # and ornamented drops. No glyph alphabet or borrowed manuscript page.
    for col,base in enumerate([158,539]):
        for j in range(31):
            y=199+j*38
            small=j%11
            x=base+(62 if small<=1 else 0)
            if not small:
                d.rectangle([pt((base,y-22)),pt((base+54,y+41))],fill=red if col else blue,outline=gold,width=5*scale)
                rose(base+27,y+8,25,green)
            ink([(x,y+2),(base+320,y+2)],"#c8a982",.8)
            c=red if j in [0,10,21] else rng.choice(["#513124","#443026","#50382e"])
            stop=rng.randint(196,275) if small==10 or j==30 else 319
            while x<base+stop-12:
                for _ in range(rng.randrange(3,10)):
                    if x>base+stop-10:break
                    a=rng.randrange(7); h=rng.uniform(10,15); w=rng.uniform(5,8)
                    r=y+rng.uniform(-1.0,.9)
                    if a in [2,4]:ink([(x+3,r-h-7),(x+1,r-3)],c,2.65)
                    ink([(x-2,r-h+3),(x+2,r-h),(x+4,r-h+3),(x+2,r-3),(x+4,r),(x+w+2,r-3)],c,3.3)
                    if a==0:ink([(x+3,r-h+5),(x+w,r-h),(x+w+4,r-10),(x+w,r-2)],c,2.8);x+=w
                    if a==6:ink([(x+4,r-5),(x+5,r+5),(x-3,r+8)],c,1.9)
                    if a==1:ink([(x,r-h-4),(x+8,r-h-6)],c,2)
                    x+=w+1
                x+=rng.uniform(8,15)
    for x in [100,912]:
        for y in [123,1407]:rose(x,y,36,blue)
    # Age at the gutter and the two most exposed corners. Hair-side mottling.
    v,u=np.mgrid[0:1:1536j,0:1:1024j]
    def nap(n):
        t=np.random.default_rng(n).normal(0,1,(n,n)).astype('f4')
        return np.asarray(Image.fromarray(t).resize((1024,1536),Image.Resampling.BICUBIC))
    size=page.resize((1024,1536),Image.Resampling.LANCZOS)
    shade=1-.184*np.exp(-u*21)-.066*u**12-.078*(2*v-1)**14+.012*nap(14)+.014*nap(160)+.014*nap(816)
    rgb=np.asarray(size)*shade[:,:,None]
    Image.fromarray(np.clip(rgb,0,255).astype('u1')).save(out/'FolioRecto.png')


def leaf_turn(x,y,z):
    # A slight cockle in the fore-edge, easing to zero at the leather.
    def bell(t):return np.exp(-t*t)
    curl=.0036*bell((x-.228)*27)*bell((z+.118)*24)
    curl+=.0013*bell((x-.18)*12)*np.sin(z*31-8*x)
    return np.stack([x,y+curl*np.clip((y-.010)*49,0,1),z],-1)


def plumage(x,y,z):
    # Keep the slit nib and the part seated in its tray exactly stationary.
    # Roll the vane as the shaft emerges from the rest.
    t=np.clip((y-.112)/.088,0,1)
    a=t*t*(3-2*t)*1.17
    i=x+.011
    j=z+.0055
    return np.stack([i*np.cos(a)+j*np.sin(a)-.011,y,j*np.cos(a)-i*np.sin(a)-.0055],-1)


BURN=(.019,.037,.008)

def main():
    manuscript()
    parts=list(read('P02'))
    assert parts[52][0]=='parchment' and parts[53][0]=='T05'
    page=[]
    for j,part in enumerate(parts):
        if 9<=j<=51:continue
        if j==52:part=('FolioRecto',*part[1:])
        page.append(warp(part,leaf_turn))
    write_mesh('P02',page)
    write_mesh('P03',[warp(t,plumage) for t in read('P03')])
    for k,h in enumerate(BURN):
        def melt(x,y,z):
            # Compress the unburned shank only. Keep lip, cooled wax trails,
            # charred thread and flame socket together at every burn length.
            t=np.clip((y-.053)/.082,0,1)
            return np.stack([x,y-h*t,z],-1)
        write_mesh('ShortTaper'+str(k),[warp(t,melt) for t in read('L02')])
if __name__=='__main__':main()
