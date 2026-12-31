"""Stonework for the offset chimney in the east bay. Metres, L12 axes.
The plaster is centred on the room, the hearth is offset 535 mm from it.
The last course is scribed to the circular drum, under the actual intrados.
"""
from math import pi
import numpy as np
from shell import pieces
from models import norm
from fresco import R, Y, H, W


def wall_z(x):
    # A 24 mm key in the existing 7.50 m masonry, even on the far cheek.
    return np.sqrt(7.524**2 - (.535 - np.asarray(x))**2) - 6.37


def course(y, w, z, b, joint):
    """A face, two rolls at the corners, two returns and a buried back."""
    a = np.linspace(0, pi/2, 8)
    h = np.linspace(-1., 1., 37)
    x = (w-b)*h
    # Offset the vertical joints between successive stone beds. The joint
    # bottom is continuous with the arrises, including the shaded reveals.
    cuts = np.array([-.34, .34, -.55, .03, .59, -.63, -.2, .2, .63])
    stations = np.array(sorted(set([-1., 1.]+
        [float(j+d) for j in cuts for d in (-.007,-.002,.002,.007)])))
    def channel(q, c):
        if not len(c): return np.zeros_like(q)
        return np.interp(np.min(abs(q[:,None]-np.asarray(c)),axis=1),
                         [0.,.002,.007],[.0022,.0022,0.])
    front = np.column_stack([(w-b)*stations,
                             z + channel(stations, cuts[[[],[0,1],[2,3,4],[5,6,7,8]][joint]])])
    def cheek(s):
        angle = np.column_stack([s*(w-b+b*np.sin(a)),z+b*(1-np.cos(a))])
        # Measured along the return. The bed depth changes on the two sides.
        t = np.array([0.,.332,.334,.338,.340,.526,.530,.534,.538,1.])
        nick = np.zeros_like(t)
        if joint in (1,2):
            j=1 if joint==1 else 5
            nick[j+1:j+3]=.0022
        side = np.column_stack([s*(w-nick),z+b+t*(wall_z(s*w)-z-b)])
        return np.vstack((angle[1:],side[1:]))
    back = np.column_stack([x[::-1]*w/(w-b),wall_z(x[::-1]*w/(w-b))])[1:-1]
    outline = np.vstack((cheek(-1)[::-1],front,cheek(1),back))
    return np.column_stack((outline[:,0],np.full(len(outline),y),outline[:,1]))


def smoke_breast():
    from faience import jade, white, red
    # Rise, half-width, front depth, corner radius, course and next material.
    # Main cyma and ogee, a divided neck, then a coved, pitched saddle.
    steps=[
        (4.500,.755,.165, .033,0,'stone'),
        (4.504,.763,.157, .036,0,'stone'),
        (4.510,.766,.154, .038,0,'stone'),
        (4.524,.766,.154, .038,0,'stone'),
        (4.528,.763,.157, .036,0,'stone'),
        (4.539,.763,.157, .036,0,'stone'),
        (4.545,.768,.152, .039,0,'stone'),
        (4.555,.784,.136, .045,0,'stone'),
        (4.566,.798,.122, .049,0,'stone'),
        (4.577,.805,.115, .051,0,'stone'),
        (4.590,.808,.112, .052,0,'stone'),
        (4.633,.808,.112, .052,0,'stone'),
        (4.638,.811,.109, .053,0,'stone'),
        (4.641,.818,.102, .055,0,'limestone'),
        (4.646,.821,.099, .057,0,white),
        (4.653,.821,.099, .057,0,jade),
        (4.683,.821,.099, .057,0,white),
        (4.690,.821,.099, .057,0,'limestone'),
        (4.694,.825,.095, .058,0,'stone'),
        (4.702,.842,.078, .063,0,'stone'),
        (4.709,.849,.071, .066,0,'stone'),
        (4.717,.851,.069, .067,0,'stone'),
        (4.745,.851,.069, .067,0,'stone'),
        (4.752,.848,.072, .066,0,'stone'),
        (4.758,.841,.079, .063,0,'stone'),
        (4.774,.729,.191, .054,0,'stone'),
        (4.780,.720,.200, .052,0,'stone'),
        (4.792,.715,.205, .052,0,'stone'),
        (4.798,.709,.211, .050,0,'stone'),
        (4.808,.687,.233, .045,0,'stone'),
        (4.819,.677,.243, .044,0,'stone'),
        (4.827,.674,.246, .043,1,'stone'),
        (4.949,.653,.267, .042,1,'stone'),
        (4.952,.650,.270, .041,1,'stone'),
        (4.954,.650,.270, .041,2,'stone'),
        (4.957,.652,.268, .042,2,'stone'),
        (5.076,.631,.289, .041,2,'stone'),
        (5.079,.628,.292, .040,2,'stone'),
        (5.081,.628,.292, .040,0,'stone'),
        (5.086,.635,.285, .042,0,'limestone'),
        (5.090,.637,.283, .042,0,red),
        (5.101,.637,.283, .042,0,'limestone'),
        (5.105,.640,.280, .042,0,'stone'),
        (5.117,.643,.277, .043,0,'stone'),
        (5.126,.650,.270, .047,0,'stone'),
        (5.136,.666,.254, .051,0,'stone'),
        (5.142,.669,.251, .052,0,'stone'),
        (5.166,.669,.251, .052,0,'stone'),
        (5.174,.664,.256, .051,0,'stone'),
        (5.182,.650,.270, .048,3,'stone'),
        (5.199,.629,.302, .046,3,'stone'),
        (5.224,.615,.362, .042,3,'stone'),
        (5.265,.598,.486, .040,3,'stone'),
        (5.349,.559,.768, .036,3,'stone'),
        (5.373,.548,.826, .034,3,'stone'),
        (5.386,.541,.848, .032,3,'stone'),
        (5.399,.535,.876, .030,3,'stone'),
        (5.404,.531,.891, .028,3,'stone'),
        (5.407,.528,.904, .027,0,'stone')]
    layers=np.array([course(*s[:-1]) for s in steps])
    # Check the complete top against the ellipse on the developed drum.
    x,y,z=layers.reshape(-1,3).T
    u=R*np.arctan2(.535-x,6.37+z)
    gap=Y+H*np.sqrt(1.-(u/W)**2)-(13.024+y)
    assert min(gap)>.04
    print('Minimum projected gap below crown, mm', round(1000*min(gap),2))
    # Hinge normal interpolation only across soft turns. Keep true land
    # boundaries at the beads, the recessed joints and the horizontal bed.
    along=np.roll(layers,-1,1)-layers
    up=np.diff(layers,axis=0)
    n=norm(np.cross(up+np.roll(up,-1,1),along[1:]+along[:-1]))
    def soften(a,b):
        return np.where((a*b).sum(axis=-1,keepdims=True)>.904,b,0.)
    for j,(base,top) in enumerate(zip(layers,layers[1:])):
        xyz=np.stack([base,np.roll(base,-1,0),np.roll(top,-1,0),top],axis=1)
        normals=[]
        for ahead,yadj in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            a=n[j]
            b=np.roll(a,-ahead,0)
            v=a+soften(a,b)
            if 0<=j+yadj<len(n):
                c=n[j+yadj]
                v+=soften(a,c)+soften(a,np.roll(c,-ahead,0))
            normals.append(norm(v))
        xyz=xyz.reshape(-1,3)
        ns=np.stack(normals,axis=1).reshape(-1,3)
        f=(np.arange(len(base))[:,None]*4+[0,3,1,1,3,2]).reshape(-1,3)
        pieces.append((steps[j][-1],xyz,ns,xyz[:,:2]+xyz[:,2:]*[.72,.25],f))
    for ring,s in [(layers[0],-1),(layers[-1],1)]:
        center=[0,ring[0,1],.5*(ring[:,2].min()+ring[:,2].max())]
        p=np.vstack([ring,center])
        j=np.arange(len(ring))
        f=np.column_stack([j,(j+1)%len(j),np.full_like(j,len(j))])
        pieces.append(('stone',p,np.tile([0,s,0],(len(p),1)),p[:,::2],f if s<0 else f[:,::-1]))


def mantel_returns():
    """Four stone courses return to the wall either side of the smoke throat."""
    from shell import face
    for side in (-1,1):
        for bottom,top,width in [(2.040,2.084,1.211),(2.084,2.172,1.237),
                                 (2.172,2.212,1.255),(2.212,2.304,1.277)]:
            def loop(h,d):
                # The short nose is housed inside the haunch of the lintel.
                # Rear edge follows the wall sector behind the firebox.
                a=.770
                b=width-d
                x=side*np.array([a,b-.010,b-.003,b,b,b-.003,b-.012,(b+a)*.5,a])
                z=np.array([.191,.191,.198,.205,wall_z(x[4])-.012,
                            wall_z(x[5])-.003,*wall_z(x[6:])])
                return np.column_stack((x,x*0+h,z))
            bands=[loop(h,d) for h,d in [(bottom,.006),(bottom+.002,.003),
                  (bottom+.006,.001),(top-.006,.001),(top-.002,.003),(top,.006)]]
            face('stone',bands[0],[0,-1,0],bands[0][:,::2])
            face('stone',bands[-1],[0,1,0],bands[-1][:,::2])
            for lower,higher in zip(bands,bands[1:]):
                for i in range(len(lower)):
                    q=np.array([lower[i-1],lower[i],higher[i],higher[i-1]])
                    n=norm(np.cross(q[1]-q[0],q[3]-q[0]))*(-side)
                    face('stone',q,n,q[:,:2]+q[:,2:]*[.63,.29])
