"""R01 passementerie. Sewn suspension, knotted neck and separate sheaves.
Wrappings and free ends have distinct fibre directions and real silhouette
breaks. Two-sided ribbon clusters share one atlas across the tester, alcove
textiles, tiebacks and student's seat. Dimensions in the local piece frame.
"""
import numpy as np
from models import norm, out
from math import pi,tau
from PIL import Image
from scipy.ndimage import gaussian_filter

def floss():
    # Four differently dyed warp ribbons per sheet. Gaps between yarns are
    # shaded within a sheaf. Only individual locks separate in silhouette.
    n=512
    rng=np.random.default_rng(1975)
    y,x=np.mgrid[0:n,0:n]/n
    local=(x*4)%1
    u=local+.0028*np.sin(y*tau*1.9+local*11)+.0041*np.sin(y*tau*4+x*18)
    y0=y+.035*np.sin(x*tau*7)
    spin=np.cos(u*tau*22.+.44*np.cos(y*tau*5-u*37))
    glint=np.cos(u*tau*31.+.43*np.sin(y0*tau*16+u*18))
    variation=gaussian_filter(rng.normal(size=(n,n)),(26,1.3),mode='wrap')
    noise=rng.normal(size=(n,n))
    tones=np.array([[154,45,40],[190,132,63],[116,71,33],[199,157,93]])
    plate=tones[np.floor(x*4).astype(int)]
    nap=.89+.11*spin+.04*glint+.059*noise+variation*.93+.048*np.cos(u*tau*4.+np.sin(y*tau))
    img=plate*nap[...,None]+np.maximum(0,glint+.6*spin-1.)[...,None]*[17.,14.,10.]
    depth=.56*spin+.17*glint+.14*noise+.75*variation
    dz,dx=np.gradient(depth)
    N=norm(np.stack([-dx,dz,np.ones_like(dx)*1.44],2))
    for key,a in [('SilkFloss',img),('SilkTwist',N*127+128)]:
        Image.fromarray(np.uint8(np.clip(a,0,255))).save(out/(key+'.png'))

def _silk(parts,p,uv,loop=False):
    from bedvelvet import _grid
    _grid(parts,p,'SilkFloss',uv,loop=loop)

def knot(parts,x,y,z,length,gold=False,dense=False):
    seed=int(round((abs(x)*233+abs(y)*139+abs(z)*71+length*17)*10000))
    rand=np.random.default_rng(seed)
    m=10 if dense else 8
    # The suspension thread bites into the facing at its upper stitch.
    # Spherical padded head, shallow waist under a narrow rolled binding.
    f=np.linspace(0,tau,m+1)[None,:]
    h,r=np.array([(0.,.020),(.079,.023),(.113,.052),(.161,.082),
                   (.203,.083),(.25,.055),(.269,.047),(.278,.066),
                   (.326,.068),(.341,.054),(.357,.060)]).T[:,:,None]
    swell=r*(1+.055*np.cos(5*f+h*21))
    def head(p):
        return np.stack([x+length*swell[p]*np.cos(f),y-length*h[p]+0*f,
                         z+length*swell[p]*np.sin(f)],2)
    for lower,upper,dye,twist in [(0,2,2 if gold else 0,.72),(2,6,1 if gold else 3,.46),
                                   (6,9,2 if gold else 0,1.8),(9,10,1 if gold else 2,1.)]:
        p=slice(lower,upper+1)
        # Axial U for a circumferential winding, diagonal across the head.
        u=(h[p]-h[lower])/(h[upper]-h[lower])
        tex=np.stack([.25*(dye+.125+.75*u)+.011*np.sin(f*3),f*twist/tau+u*.20],2)
        _silk(parts,head(p),tex,True)
    # Three internal hanks and separate outer folds. The line breaks and
    # free tips are actual surfaces, visible even in silhouette from below.
    n=13 if dense else 9
    steps=np.array([.0,.22,.62,.96,1.])[:,None] if dense else np.array([0.,.35,.86,1.])[:,None]
    for i in range(n):
        angle=tau*i/(n-3)+rand.uniform(-.10,.1)+seed*.031
        inside=i>=n-3
        pitch=rand.uniform(-.17,.17)
        a=angle+pitch*steps
        dist=(.019 if inside else .047)+(.029 if inside else rand.uniform(.045,.079))*steps**.71
        drift=rand.uniform(-.012,.012)*np.sin(steps*4.2)
        curl=rand.uniform(-.012,.012)
        depth=dist+drift
        side=np.array([-.5,0.,.5])[None,:]
        width=(.062+.061*steps) if inside else (.050+.034*steps)
        width*=rand.uniform(.92,1.12)
        width[-1]*=rand.uniform(.58,.95)
        body=depth+.015*(1-4*side**2)
        dx=side*width
        drop=rand.uniform(.578,.701)+rand.uniform(-.033,.033)*side
        tip=np.array([[0.,rand.uniform(.004,.032),0.]])*steps**4
        sway=.016*np.sin(seed)*steps**2+curl*steps
        xyz=np.stack([x+length*(body*np.cos(a)-dx*np.sin(a)+sway),
                      y-length*(.322+steps*drop+tip),
                      z+length*(body*np.sin(a)+dx*np.cos(a)+.018*steps)],2)
        dye=(2 if inside else (1 if i%3 else 3)) if gold else (0 if i%7!=4 or inside else 2)
        # Never interpolate between the adjacent dyed skeins.
        tex=np.stack([.25*(dye+.47+side*.56+rand.uniform(-.15,.15))+steps*.009,
                      .73*steps+.17+side*.009],2)
        _silk(parts,xyz,tex)

def fringe(p, length=.041):
    # A couched narrow band is tucked into the apron. Each drop is gathered
    # independently at the lower cord. Avoid equal angular/length steps.
    from joinery import pieces
    cross=np.asarray(p)
    n=len(cross)
    for j,(x,y,z) in enumerate(cross):
        a=j/n
        g=.12*np.cos(4*pi*a)-.049*np.sin(j*1.14)+.068*np.cos(1.9+j*2.422)
        knot(pieces,x,y,z,length*(1+g),gold=True)
