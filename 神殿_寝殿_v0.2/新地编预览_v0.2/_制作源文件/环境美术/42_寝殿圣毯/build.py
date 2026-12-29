"""R01 — a single tailored, bound velvet floor cloth. x east, s south, z above 13 m."""
from math import sqrt, hypot, pi, tau, cos, sin, exp, atan2, floor
from pathlib import Path
from random import Random
import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import numpy as np

HERE=Path(__file__).resolve().parent
A=HERE.parent
NAME='R01_C_SanctuaryCloth'
WELL=8.50
BED=4.15
CLEAR=1.354
HALF=2.04
THRESHOLD=16.500
METRES=13.
H=0.0205
DYES={'Wine':(.205,.018,.035),'Cord':(.382,.234,.120),
      'Gilt':(.825,.427,.096),'Linen':(.510,.392,.268)}
FIELD,WHEAT,GOLD,FLAX=range(4)
# Outside of pile, backing. Radius from the bed drum and local elevation.
# The 64-sided substrate slopes .15 -> .17. Layer 00 adds a .170 mosaic,
# .158/.318 inlaid nosings and two .023 projecting metal beads.
# The two upstands follow the outer faces of the gilt beads at r + .023.
# Tight 11-14 mm pile over stone. Long straight verticals, a pressed cove
# and a shallow transition from the tessellated step to its brass nosing.
FOLDS=(
    (2.320,.3305,2.320,.3086),
    (2.351,.3303,2.351,.3094),
    (2.373,.3317,2.373,.3131),
    (2.443,.3318,2.443,.3153),
    (2.503,.3310,2.502,.3137),
    (2.514,.3305,2.509,.3124),
    (2.520,.3293,2.514,.3113),
    (2.526,.3267,2.518,.3089),
    (2.530,.3228,2.521,.3045),
    (2.533,.3174,2.522,.2991),
    (2.534,.3115,2.522,.2930),
    (2.534,.2890,2.520,.2760),
    (2.534,.2090,2.522,.2080),
    (2.534,.1945,2.522,.1850),
    (2.535,.1883,2.523,.1762),
    (2.537,.1850,2.525,.1710),
    (2.541,.1833,2.530,.1685),
    (2.548,.1832,2.542,.1684),
    (2.622,.1841,2.622,.1684),
    (2.669,.1840,2.669,.1684),
    (2.690,.1836,2.690,.1675),
    (2.703,.1802,2.701,.1617),
    (2.719,.1758,2.719,.1555),
    (2.790,.1726,2.790,.1554),
    (2.846,.1722,2.846,.1540),
    (2.870,.1706,2.864,.1500),
    (2.876,.1679,2.868,.1478),
    (2.880,.1638,2.871,.1420),
    (2.883,.1581,2.872,.1363),
    (2.884,.1520,2.872,.1300),
    (2.884,.1230,2.870,.1080),
    (2.884,.0430,2.872,.0410),
    (2.884,.0290,2.872,.0200),
    (2.885,.0232,2.873,.0090),
    (2.887,.0200,2.875,.0030),
    (2.891,.0185,2.880,-.0010),
    (2.898,.0186,2.892,-.0034),
    (2.920,H,2.920,-.0035))
TOP,BASE=FOLDS[0][0],FOLDS[-1][0]


def south(x,r):
    return BED+sqrt(r*r-x*x)


def smooth(v):
    t=max(0.,min(1.,v))
    return t*t*(3-2*t)


def curves(begin,steps):
    """Equal-length stations along the cut edge. Cubic handles preserve tangent joins."""
    path=[begin]
    for a,b,d in steps:
        c=path[-1]
        n=max(12,round(sum(hypot(j[0]-i[0],j[1]-i[1]) for i,j in ((c,a),(a,b),(b,d)))/.009))
        for k in range(1,n+1):
            t=k/n
            u=1-t
            path.append(tuple(u**3*c[i]+3*u*t*(u*a[i]+t*b[i])+t**3*d[i] for i in (0,1)))
    p=np.array(path)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    dist=np.linspace(0,arc[-1],round(arc[-1]/.041)+1)
    xy=np.array([np.interp(dist,arc,p[:,k]) for k in (0,1)]).T
    return [(float(x),float(s),float(t)) for (x,s),t in zip(xy,dist)]


def cut(high):
    # First and last tangent are along s, exactly like the two sides of the drape.
    if high:
        y=south(HALF,TOP)
        return curves((-HALF,y),[
            ((-HALF,4.67),(-2.071,3.845),(-2.041,3.299)),
            ((-2.004,2.629),(-1.191,2.572),(-1.149,3.205)),
            ((-1.104,3.883),(-1.098,4.650),(-1.225,5.354)),
            ((-1.28,5.659),(-1.136,5.77),(-.908,5.740)),
            ((-.672,5.709),(-.615,5.816),(-.606,5.972)),
            ((-.598,6.102),(-.55,6.129),(-.388,6.129)),
            ((-.194,6.129),(.194,6.129),(.388,6.129)),
            ((.55,6.129),(.598,6.102),(.606,5.972)),
            ((.615,5.816),(.672,5.709),(.908,5.740)),
            ((1.136,5.77),(1.28,5.659),(1.225,5.354)),
            ((1.098,4.650),(1.104,3.883),(1.149,3.205)),
            ((1.191,2.572),(2.004,2.629),(2.041,3.299)),
            ((2.071,3.845),(HALF,4.67),(HALF,y))])
    y=south(HALF,BASE)
    # M2, twin wings: two connected walks with a quiet stone recess between them.
    right=curves((HALF,y),[
        ((HALF,6.75),(2.554,7.10),(2.767,7.836)),
        ((2.916,8.35),(2.694,9.085),(3.095,9.103)),
        ((3.614,9.126),(4.183,9.21),(4.89,9.086)),
        ((5.261,9.021),(5.79,8.877),(6.015,9.025)),
        ((6.35,9.245),(6.428,9.791),(6.573,10.174)),
        ((6.726,10.578),(6.209,10.861),(5.94,10.369)),
        ((5.69,9.911),(5.496,9.997),(4.805,10.05)),
        ((4.352,10.085),(3.697,9.983),(3.697,10.246)),
        ((3.697,10.515),(4.537,10.37),(5.067,10.406)),
        ((5.493,10.435),(6.055,11.406),(5.815,11.715)),
        ((5.545,12.062),(4.503,12.445),(4.029,12.230)),
        ((3.555,12.015),(3.276,11.37),(2.492,11.37)),
        ((1.568,11.37),(1.028,11.489),(.986,12.568)),
        # At the door the runner fits between the original jambs.
        ((.95,13.493),(.95,14.866),(.95,15.705)),
        ((.95,16.14),(.985,THRESHOLD),(.656,THRESHOLD)),
        ((.186,THRESHOLD),(-.186,THRESHOLD),(-.656,THRESHOLD)),
        ((-.985,THRESHOLD),(-.95,16.14),(-.95,15.705)),
        ((-.95,14.866),(-.95,13.493),(-.986,12.568)),
        ((-1.028,11.489),(-1.568,11.37),(-2.492,11.37)),
        ((-3.002,11.37),(-3.348,11.38),(-3.973,11.37)),
        ((-4.309,11.365),(-4.34,11.22),(-4.86,11.22))])
    left=curves((-4.86,10.58),[
        ((-4.397,10.58),(-4.289,10.428),(-3.971,10.421)),
        ((-3.807,10.417),(-3.708,10.381),(-3.707,10.242)),
        ((-3.706,9.958),(-4.545,10.135),(-5.055,10.058)),
        ((-5.527,9.987),(-5.973,10.025),(-6.161,9.763)),
        ((-6.405,9.423),(-6.115,8.938),(-5.644,9.025)),
        ((-5.357,9.078),(-5.167,9.204),(-4.938,9.081)),
        ((-4.745,8.977),(-4.739,8.581),(-4.373,8.576)),
        ((-4.051,8.572),(-3.848,9.112),(-3.44,9.111)),
        ((-3.248,9.110),(-3.18,9.107),(-3.095,9.103)),
        ((-2.694,9.085),(-2.916,8.35),(-2.767,7.836)),
        ((-2.554,7.10),(-HALF,6.75),(-HALF,y))])
    # Q06: ease the north edge toward the basin on the original cutting
    # line. t is the unaltered distance from the wardrobe seam in metres.
    # Taper to zero slope at both joins. The woven repeat uses actual chords.
    left=[(x,s-.160*smooth((t-6.79)/.74)*smooth((8.37-t)/.84),t)
          for x,s,t in left]
    return right,left


# Wear belongs to the C geometry, and mirrors with it even at D0. No printed footprints.
LOADS=((1.48,4.16,.235,.64,.0044),(-1.47,4.53,.24,.45,.0030),
       (.84,6.075,.204,.237,.0031),(-.87,6.094,.216,.260,.0025),
       (1.54,7.015,.223,.30,.0033),(-4.92,11.24,.29,.33,.003),
       (-4.26,8.88,.30,.20,.0026),(4.857,11.37,.22,.32,.0037),
       (5.99,10.13,.28,.32,.0023),(.09,15.33,.30,.56,.0021))
CHAIR=[(4.608475+cos(-66*pi/180)*x-sin(-66*pi/180)*y,
       11.526873-sin(-66*pi/180)*x-cos(-66*pi/180)*y)
       for x in (-.219,.219) for y in (-.208,.186)]
def nap(x,s,high):
    r=hypot(x,s-BED)
    taper=smooth(((TOP-r) if high else (r-BASE))/.105)
    t=.00053*sin(5.65*x+2.59*s)+.00032*sin(3.68*x-10.56*s)+.00018*cos(23.6*x+5.2*s)
    if not high:
        # Used arc to the lamp and a shallow crease where the door is pulled.
        # The writing table has two long sled feet. Compress the whole
        # bearing strips without projecting a painted shadow past the wood.
        u=(x-5.25)*.454+(s-11.20)*.891
        v=(x-5.25)*.891-(s-11.20)*.454
        t-=.0071*exp(-((abs(u)-.483)/.148)**2-((v+.027)/.345)**6)
        t-=.0031*exp(-((hypot(x,s-WELL)-2.185)/.205)**2)*smooth(x/1.4)
        if abs(x)<1.01:t+=.0024*exp(-((s-14.681+.163*x+.074*x*x)/.104)**2)*(.23+.69*x*x)
        t+=.0022*exp(-((s-9.37+.42*(x+3.27))/.082)**2-((x+3.27)/.38)**2)
        for u,v in CHAIR:
            t-=.0067*exp(-((x-u)**2+(s-v)**2)/.0046)
    for u,v,w,l,d in LOADS:
        if abs(x-u)<3*w and abs(s-v)<3*l:t-=d*exp(-((x-u)/w)**2-((s-v)/l)**2)
    return (.31 if high else 0.)+H+t*taper


# One bound surface, in millimetres below. The flax backing continues through
# repairs, bends and the ends of both wardrobe tapes. Gold occupies a ridge
# only. Narrowing consumes the sprig first, not the red line or the backing.
def tape(width):
    u=(width-.064)/.068
    a=(0,2.5,5,8,33,34.7,36.1,38,60,61.5,62.5,63.2,64)
    b=(0,3.2,9,15,46,49,54,60,116,120,123,127,132)
    fixed=[.001*(k+(j-k)*u) for k,j in zip(a,b)]
    return fixed[:8]+[fixed[7]+(fixed[8]-fixed[7])*v for v in LEAF[0]]+fixed[8:]


# Stations of a double-lobed leaf. At the root the stems pass on opposite
# sides of the weft. Two lobes grow from a single stalk, then part at the tip.
LEAF=((.31,.34,.44,.56,.66,.69),
      (.165,.21,.33,.67,.79,.835),
      (.16,.20,.38,.46,.55,.60),
      (.22,.26,.32,.37,.71,.78),
      (.18,.25,.48,.53,.86,.92),
      (.095,.16,.46,.58,.90,.966),
      (.034,.11,.33,.67,.87,.943),
      (.162,.177,.211,.777,.806,.828),
      (.31,.34,.44,.56,.66,.69))
TAPE=tape(.132)
CASE=tape(.076)
CROWN=(-.009,-.003,.0008,.0001,.0007,.00155,.0005,-.00025,
       .00016,.00072,.00053,.00042,.00086,.00019,-.00025,.00113,.00048,.00012,0.)
SEW=(FIELD,WHEAT,FIELD,FLAX,GOLD,WHEAT,FIELD,
     FIELD,WHEAT,FLAX,FIELD,FLAX,WHEAT,FIELD,WHEAT,GOLD,FLAX,FIELD)


def stitch(phase,width,wear=False,finish=1.):
    # A pair is counted between successive crossings of the same chirality.
    unit=phase*2
    leaf=floor(unit)
    k=(unit-leaf)*8
    n=min(7,int(k))
    p=[a+(b-a)*(k-n) for a,b in zip(LEAF[n],LEAF[n+1])]
    if leaf%2:p=[1-x for x in reversed(p)]
    d=tape(width)
    for j,(v,w) in enumerate(zip(p,LEAF[0])):
        d[8+j]=d[7]+(w+(v-w)*finish)*(d[14]-d[7])
    yarn=list(SEW)
    if n==1:
        yarn[10]=FIELD
        yarn[9 if leaf%2 else 11]=WHEAT
    elif n==2:
        yarn[10]=FLAX
        yarn[8 if leaf%2 else 12]=WHEAT
    elif n==3:
        yarn[10]=GOLD if not wear else WHEAT
    elif n==7:
        yarn[8:13]=(FIELD,WHEAT,FIELD,WHEAT,FIELD)
    if wear:
        yarn[4]=FLAX
        yarn[15]=WHEAT
    return d,yarn


def binding(points,hole,high,branch):
    # Bound concave and convex elbows before offsetting the selvedge.
    # Shoulder meetings are trimmed over several stations to avoid a mitre spike.
    limits=[]
    for i,(x,s,t) in enumerate(points):
        w=.132
        if hole:
            # Preserve a sliver of red between the two folded lips at the north pinch.
            w=min(.126,.064+.062*smooth(abs(t/points[-1][2]-.5)/.103))
        elif i and i<len(points)-1:
            a,b,_=points[i-1];u,v,_=points[i+1]
            theta=abs(atan2((x-a)*(v-s)-(s-b)*(u-x),(x-a)*(u-x)+(s-b)*(v-s)))
            rho=hypot(u-a,v-b)/max(2*theta,.001)
            w=min(w,.076+.056*smooth((rho-.145)/.27))
        if not (hole or high):
            gap=t if branch else points[-1][2]-t
            # The north runner of 09's table bears 111 mm from this elbow.
            # Narrow the woven return under its heel rather than threading
            # a gold ridge through the timber.
            w=min(w,.100+.032*smooth((hypot(x-5.313,s-10.51)-.054)/.315))
            w=min(w,.076+.056*smooth((gap-.05)/.42))
        limits.append(w)
    if not hole:
        for i in range(1,len(limits)):limits[i]=min(limits[i],limits[i-1]+.006)
        for i in reversed(range(len(limits)-1)):limits[i]=min(limits[i],limits[i+1]+.006)
        if high or not branch:limits[0]=.132
        if high or branch:limits[-1]=.132
    return limits


# Bed recesses, the writing desk and the draped selvedge keep a flat
# flax cord. The wide figured border dies into it before the visible turn.
# Keep the inner cut at its original position; no change to the foot plan.
def flat_binding(d,yarn,amount):
    if amount<=0:return d,yarn,1.
    narrow=d.copy()
    narrow[4]=d[3]+.0105
    narrow[5]=narrow[4]+.002
    narrow[6]=narrow[5]+.003
    narrow[7]=narrow[6]+.003
    # Take the sprigs into the cord before ending them. Do not leave
    # a square end to the broad braid in front of either step.
    for i in range(8,18):
        narrow[i]=narrow[7]+.00085*(i-7)
    d=[a+(b-a)*amount for a,b in zip(d,narrow)]
    yarn=[WHEAT if amount>.18 and k==GOLD else k for k in yarn]
    if amount>.55:yarn[3]=WHEAT
    if amount>.88:
        yarn=[FIELD]*len(yarn)
        yarn[3]=WHEAT
        yarn[5]=FLAX
        yarn[11]=WHEAT
    return d,yarn,1-.78*amount


class Loom:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.m=[]
        self.patch=[]
        self.width=112
        self.cross=[(HALF-TAPE[-1])*(i*2/self.width-1) for i in range(1,self.width)]
        self.backx=[HALF*(i*2/self.width-1) for i in range(1,self.width)]

    def put(self,x,s,z):
        self.v.append((x,-s,METRES+z))
        return len(self.v)-1

    def face(self,ids,mat=FIELD,patch='body'):
        self.f.append(ids)
        self.m.append(mat)
        self.patch.append(patch)

    def bridge(self,row,other,mats,patch):
        assert len(row)==len(other)==len(mats)+1
        for j,mat in enumerate(mats):
            a,b=row[j:j+2]
            c,d=other[j:j+2]
            self.face((a,b,d),mat,patch)
            self.face((a,d,c),mat,patch)

    def border(self,high,hole=False,branch=0):
        if hole:
            length=CLEAR*tau
            n=round(length/.036)
            # Preserve the 150 mm stone reveal except where the two projecting
            # stair lips leave less room than the inner binding itself.
            pts=[]
            for k in range(n):
                a=tau*k/n
                r=1.45-(1.45-CLEAR)*exp(-((a-pi)/.408)**2)
                pts.append((r*sin(a),WELL+r*cos(a),k*length/n))
        else:
            pts=cut(high) if high else cut(False)[branch]
            length=pts[-1][2]
        radius=TOP if high else BASE
        under=FOLDS[0 if high else -1][3]
        rows=[];backs=[];dyes=[]
        limits=binding(pts,hole,high,branch)
        # Change the pick count gently as the turn sharpens. Close with
        # complete repeats and keep the two sides of the junction tangent.
        rhythm=[0.]
        for i in range(len(pts) if hole else len(pts)-1):
            j=(i+1)%len(pts)
            dx,ds=pts[j][0]-pts[i][0],pts[j][1]-pts[i][1]
            rhythm.append(rhythm[-1]+hypot(dx,ds)/(.535+.10*(limits[i]-.064)/.068))
        count=round(rhythm[-1])
        for i,(x,s,t) in enumerate(pts):
            to_case=not (hole or high) and x<-4.62 and s>10.50 and s<11.26
            if to_case and i in (0,len(pts)-1):
                nx,ns=0.,1. if branch else -1.
            elif not hole and i in (0,len(pts)-1):
                nx,ns=(-1 if x>0 else 1),0
            else:
                p=pts[i-1];q=pts[(i+1)%len(pts)]
                nx,ns=p[1]-q[1],q[0]-p[0]
                norm=hypot(nx,ns)
                nx/=norm;ns/=norm
            wear=(high and .55<abs(s-4.12)<.72 and x>0) or (
                not high and x>0 and (abs(s-14.6)<.09 or abs(s-9.25)<.072))
            finish=1. if hole else smooth(min(t,length-t)/.116)
            d,mats=stitch(rhythm[i]*count/rhythm[-1],limits[i],wear,finish)
            blend=0 if hole or to_case else 1-smooth(min(t,length-t)/.46)
            quiet=0.
            if not hole:
                if high:
                    # Only the outer rails carry full brocade. Let the roots
                    # of the posts and the footstool rest in a plain binding.
                    quiet=max(1-smooth((abs(x)-1.22)/.46),1-smooth((min(t,length-t)-.16)/.56))
                elif not to_case:
                    gap=length-t if branch else t
                    quiet=1-smooth((gap-.16)/.56)
                    if x>0:
                        quiet=max(quiet,smooth((x-3.10)/.78)*smooth((s-10.34)/.21))
            d,mats,relief=flat_binding(d,mats,quiet)
            row=[]
            for j,u in enumerate(d):
                a,b=x+u*nx,s+u*ns
                if blend:
                    # The hem terminates on a circular tread, not a straight line.
                    b+=blend*(south(HALF-u,radius)-south(HALF,radius))
                row.append(self.put(a,b,nap(a,b,high)+CROWN[j]*relief))
            rows.append(row)
            backs.append(self.put(x,s,under))
            dyes.append(mats)
        for i in range(len(rows) if hole else len(rows)-1):
            k=(i+1)%len(rows)
            self.bridge(rows[i],rows[k],dyes[i],'hem')
            self.bridge([backs[i],rows[i][0]],[backs[k],rows[k][0]],[FIELD],'wall')
        return rows,backs

    def drape(self):
        # Vary the overhang and radius on each skin. The side walls run
        # around both bends, all the way from the bed to the floor.
        arr=[]
        # A constant hand-bound edge through both returns. No flat motifs
        # projected across the cylindrical face and no separate tip triangles.
        d,trim,relief=flat_binding(TAPE,list(SEW),1.)
        outer=[(u-HALF,h*relief) for u,h in zip(d,CROWN)]
        weave=outer+[(x,0.) for x in self.cross]+[(-x,q) for x,q in reversed(outer)]
        yarn=trim+[FIELD]*self.width+trim[::-1]
        for i,(r,z,rb,zb) in enumerate(FOLDS):
            if i==0:arr.append(self.upper);continue
            if i==len(FOLDS)-1:arr.append(self.lower);continue
            dr=FOLDS[i+1][0]-FOLDS[i-1][0]
            dh=FOLDS[i+1][1]-FOLDS[i-1][1]
            length=hypot(dr,dh)
            top=[]
            for x,q in weave:
                # Pile flattened under the frequent right foot, and a short
                # displaced ridge on the bed side. Keep the risers taut.
                weight=smooth((r-TOP)/.055)*smooth((BASE-r)/.038)*smooth((1.908-abs(x))/.125)
                track=exp(-((x-1.48+.30*(r-2.62))/.212)**2)
                other=exp(-((x+.86)/.224)**2)
                tread=exp(-((r-2.617)/.078)**2)+.74*exp(-((r-2.790)/.058)**2)
                shoulder=exp(-((r-2.454)/.056)**2)
                ridge=exp(-((x-1.195+.62*(r-2.454))/.069)**2)
                q+=weight*(.00018*sin(15*x+8*r)-(.00235*track+.00116*other)*tread
                           +(.00093*ridge-.00185*track)*shoulder)
                top.append(self.put(x,south(x,r-q*dh/length),z+q*dr/length))
            bottom=[self.put(x,south(x,rb),zb) for x in [-HALF]+self.backx+[HALF]]
            arr.append((top,bottom))
        for (top,bot),(next_top,next_bot) in zip(arr,arr[1:]):
            self.bridge(top,next_top,yarn,'fold')
            self.bridge(bot,next_bot,[FIELD]*self.width,'reverse')
            for j in (0,-1):
                self.bridge([bot[j],top[j]],[next_bot[j],next_top[j]],[FIELD],'wall')

    def wardrobe(self,lower,upper,left,right):
        # 09 PRESS is rotated 62 degrees. The approach stays on s=10.90.
        # Fold at the actual lower moulding, not the bounding-box centre.
        n=22
        s0=10.58
        s1=11.22
        gap=.64-2*CASE[-1]
        middle=[s0+CASE[-1]+gap*k/n for k in range(1,n)]
        mid=[self.put(-4.86,s,nap(-4.86,s,False)) for s in middle]
        # Carry the backing under each pick through the swept rear corner;
        # a fan over this concave return would cross the clipped edge.
        support=[s0+d for d in CASE]+middle+[s1-d for d in reversed(CASE)]
        bottom=[self.put(-4.86,s,-.0035) for s in support[1:-1]]
        top=upper+mid+lower[::-1]
        back=[right]+bottom+[left]
        angle=62*pi/180
        def front(s):
            return -5.75+(.3095-cos(angle)*(s-10.9))/sin(angle)
        # East offset from the front of the timber moulding.
        rail=[(.138,H,.138,-.0035),(.061,H,.061,-.0035),
              (.041,.023,.026,-.001),(.026,.032,.009,.004),
              (.019,.047,.003,.033),(.018,.091,.002,.092),
              (.018,.124,-.001,.123),(.012,.148,-.016,.15),
              (.010,.177,-.015,.177),(.006,.193,-.015,.191),
              (.002,.204,-.017,.197),(-.006,.213,-.022,.202),
              (-.018,.218,-.029,.205),(-.036,.219,-.036,.206),
              (-.135,.219,-.135,.206),(-.283,.219,-.283,.206),
              (-.413,.219,-.413,.206),(-.532,.219,-.532,.206)]
        reach=.666
        rail.extend([(-reach+d,.219+h*.63,-reach+d,.206)
                     for d,h in zip(reversed(CASE),reversed(CROWN))])
        # Turn at the cabinet mitres. Keep the crown on the 207 mm timber seat.
        travel=0.
        for i,(dx,z,bx,bz) in enumerate(rail):
            if i:travel+=hypot(dx-rail[i-1][0],z-rail[i-1][1])
            selvedge,yarn=stitch(travel/.585,.076,i==7,smooth((17-i)/3))
            section=[(s0+d,h) for d,h in zip(selvedge,CROWN)]+[(s,0) for s in middle]
            section.extend([(s1-d,h) for d,h in zip(reversed(selvedge),reversed(CROWN))])
            yarn=yarn+[FIELD]*n+yarn[::-1]
            scale=.59 if i>=3 else 1.
            # Keep the clipped rear corner clear of the chips caught in
            # the southern rebate of the wardrobe (09 WardrobeFittings).
            def return_cut(s):
                return .066*smooth((s-11.065)/.153)*smooth((-dx-.413)/.161)
            line=[]
            for s,q in section:
                # Relief points toward the corridor on the upright face.
                t=smooth((i-1)/3)*(1-smooth((i-8)/5))
                v=front(s)+dx+t*q*scale+return_cut(s)
                height=z+(1-t)*scale*q
                line.append(self.put(v,s,height))
            base=[self.put(front(s)+bx+return_cut(s),s,bz) for s in support]
            cols=yarn
            if i>=19:
                band=len(rail)-1-i
                cols=[j if min(k,len(yarn)-1-k)<band else SEW[band] for k,j in enumerate(yarn)]
            self.bridge(top,line,cols,'case')
            self.bridge(back,base,[FIELD]*(len(back)-1),'reverse')
            for k in (0,-1):
                self.bridge([top[k],back[k]],[line[k],base[k]],[FIELD],'wall')
            top,back=line,base
        self.bridge(top,back,[FIELD]*(len(top)-1),'wall')
        return [[i] for i in reversed(mid)],bottom[::-1]

    def panel(self,high):
        edges,back=self.border(high)
        if not high:
            more,back2=self.border(False,branch=1)
            insert,sole=self.wardrobe(edges[-1],more[0],back[-1],back2[0])
            edges+=insert+more
            back+=sole+back2
        r,z,_,h=FOLDS[0 if high else -1]
        center=[self.put(x,south(x,r),z) for x in self.cross]
        backing=[self.put(x,south(x,r),h) for x in self.backx]
        a,b=(0,-1) if high else (-1,0)
        across=(edges[a]+center+edges[b][::-1],[back[a]]+backing+[back[b]])
        if high:self.upper=across
        else:self.lower=across
        rim=[row[-1] for row in edges]+(center[::-1] if high else center)
        under=back+(backing[::-1] if high else backing)
        hole,rev=([],[]) if high else self.border(False,True)
        self.fill(rim,[row[-1] for row in hole],high,False)
        self.fill(under,rev,high,True)

    def fill(self,rim,hole,high,back):
        # One constrained cut. Source face IDs distinguish the well opening;
        # there are no overlapping end caps or hidden duplicate top faces.
        ids=rim+hole
        points=[(self.v[i][0],-self.v[i][1]) for i in ids]
        polygons=[list(range(len(rim)))]
        if hole:polygons.append(list(range(len(rim),len(ids))))
        boundary=len(points)
        if not back:
            rng=Random(4201+high)
            edges=[(points[u],points[v]) for poly in polygons for u,v in zip(poly,poly[1:]+poly[:1])]
            pitch=.084 if high else .101
            s=min(b for a,b in points)+.043
            while s<max(b for a,b in points):
                crossings=sorted(x+(u-x)*(s-y)/(v-y) for (x,y),(u,v) in edges if (y>s)!=(v>s))
                assert not len(crossings)%2
                for a,b in zip(crossings[::2],crossings[1::2]):
                    x=a+.035+rng.random()*pitch
                    while x<b-.035:
                        points.append((x,s))
                        x+=pitch*rng.uniform(.86,1.13)
                s+=pitch*rng.uniform(.87,1.01)
            if not high:
                for x,s in CHAIR:
                    points.append((x,s))
                    for k in range(8):points.append((x+.05*cos(k*pi/4),s+.05*sin(k*pi/4)))
        co,_,faces,sources,_,groups=delaunay_2d_cdt([Vector(p) for p in points],[],polygons,0,.000002)
        assert len(co)==len(points) and all(len(i)==1 for i in sources),('bad cut',high,back,len(co),len(points))
        for x,s in points[boundary:]:ids.append(self.put(x,s,nap(x,s,high)))
        mapping=[ids[ind[0]] for ind in sources]
        for tri,which in zip(faces,groups):
            # Blender's CDT can label a nested, reverse-wound loop as
            # belonging to the exterior face. Its clear disk has no samples.
            inside=hole and all(len(rim)<=sources[v][0]<boundary for v in tri)
            if 0 in which and not inside:
                assert len(tri)==3
                self.face(tuple(mapping[i] for i in tri),FIELD,'reverse' if back else ('bed' if high else 'body'))

    def turn_landing(self):
        # Allow a half-step back on the far side of the prayer turn.
        # Ease the selvedge and its lining together, after cutting, so that
        # no other pick, triangulation, chair impression or fold has to move.
        for i,(x,y,z) in enumerate(self.v):
            if -6.01 < x < -4.86 and -9.64 < y < -8.78:
                # Carry 52 mm of the old return farther east under a turning heel.
                # Both tapers start flat, keeping the old landing at its full width.
                taper=.073*smooth((-5.21-x)/.31)+.052*smooth((-4.86-x)/.33)
                reach=taper*smooth((x+6.01)/.37)
                self.v[i]=(x,y+reach*smooth((9.64+y)/.36),z)

    def mesh(self):
        self.panel(False)
        self.panel(True)
        self.drape()
        self.turn_landing()
        me=bpy.data.meshes.new(NAME)
        for key,color in DYES.items():
            mat=bpy.data.materials.get(key)
            if mat is None:
                mat=bpy.data.materials.new(key);mat.diffuse_color=(*color,1)
            me.materials.append(mat)
        me.from_pydata(self.v,[],self.f)
        me.polygons.foreach_set('material_index',np.array(self.m,dtype=np.int32))
        assert not me.validate(verbose=True)
        bm=bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold for e in bm.edges)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        if bm.calc_volume(signed=True)<0:
            bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
        bm.normal_update()
        assert all(v.is_manifold for v in bm.verts)
        assert all(e.is_contiguous for e in bm.edges)
        assert len(bm.verts)-len(bm.edges)+len(bm.faces)==0
        for f in bm.faces:f.smooth=True
        for e in bm.edges:e.smooth=e.calc_face_angle()<.91
        bm.to_mesh(me);bm.free()
        me.update()
        self.uv(me)
        return me

    def uv(self,me):
        # UV0, one unit per metre. Bias-cut gores on either side of the grille;
        # diagonal wings follow the loom direction at chair and wardrobe.
        layer=me.uv_layers.new(name='NapMetres')
        coords=np.empty((len(me.loops),2),dtype=np.float32)
        for f in me.polygons:
            x,y,z=f.center
            s=-y
            patch=self.patch[f.index]
            a=0.
            if patch in ('body','hem') and s>6.57:
                if x>2.82:a=1.146
                elif x<-2.82:a=-1.205 if s>9.41 else -1.59
                elif s<11.475:
                    a=round(atan2(s-WELL,x)/(pi/4))*pi/4
            c,b=cos(a),sin(a)
            for li in f.loop_indices:
                u,v,h=self.v[me.loops[li].vertex_index]
                v=-v
                if patch=='wall':
                    u,v=(u if abs(f.normal.y)>abs(f.normal.x) else v),h
                elif patch=='case':
                    u-=h-METRES
                elif patch in ('fold','bed','reverse'):
                    v-=h-METRES
                coords[li]=(u*c+v*b,v*c-u*b)
        assert np.isfinite(coords).all()
        layer.data.foreach_set('uv',coords.ravel())
        me.update()


def build():
    assert not bpy.data.objects.get(NAME)
    loom=Loom()
    me=loom.mesh()
    ob=bpy.data.objects.new(NAME,me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    assert len(NAME.encode('ascii'))<55 and 0<len(me.materials)<=8
    assert [mat.name for mat in me.materials]==list(DYES) and not me.validate_material_indices()
    assert 10000<len(me.polygons)<=112000,len(me.polygons)
    points=np.asarray(loom.v)
    assert np.isfinite(points).all()
    assert abs(points[:,0]).max()<7.15 and -16.501<=points[:,1].min() and points[:,1].max()<-2.51
    assert points[:,2].min()>12.994 and points[:,2].max()<13.35
    assert np.min(np.hypot(points[:,0],points[:,1]+WELL))>1.35
    assert all(f.loop_total==3 and f.area>1e-10 and .999<f.normal.length<1.001 for f in me.polygons)
    print(NAME,'verts',len(me.vertices),'triangles',len(me.polygons),'materials',len(me.materials))
    return [ob]

def measure(ob):
    """Read-only audit. Report walking stations in x/s metres, actual pile tops in world Z."""
    import json
    from mathutils.bvhtree import BVHTree
    from math import ceil,dist
    data=json.loads((A.parent/'Unity试走工程'/'Assets'/'新地编'/'data.json').read_text(encoding='utf-8-sig'))
    room=next(i for i in data['rooms'] if i['code']=='R01')
    source=next(i['p'] for i in data['paths'] if i['name']=='一圈上层')
    path=[(x,s) for x,s,z in zip(source[::3],source[1::3],source[2::3]) if s<=16.5 and z==13]
    assert path[0]==(1.5,6.9) and path[-1]==(0,12.4)
    path.extend([(0,16.),(0,16.22)])
    grille=[(round(2.08*sin(k*pi/64),6),round(WELL+2.08*cos(k*pi/64),6)) for k in range(129)]
    routes={'data_R01':path,'bed':[(1.6,3.15),(1.6,4.4),(1.6,5.45),(1.6,7.),(2.15,7.7)],
            'bolster':[(1.55,5.62),(1.49,5.97),(1.23,6.11),(.94,6.19),(.70,6.43),(0,6.45)],
            'cross':[(2,9.6),(3.25,9.6),(4.7,9.6),(5.78,9.45)],
            'join':[(3.25,9.60),(3.25,10.90),(1.25,10.90),(.3,11.4)]}
    for tag,p in list(routes.items()):routes[tag+'_opposite']=[(-x,s) for x,s in p]
    routes.update(case52=[(-3.25,10.9),(-4.10,10.90),(-5.69,10.90),(-5.75,10.90)],
                  desk=[(3.25,10.9),(4.02,10.90),(4.02,11.43),(4.19,11.92)],
                  wash=[(-3.65,9.6),(-4.4,9.07)],ring=grille,threshold=[(0,16.22),(0,16.50)])
    routes['reading_4_6']=[(4.02,10.90),(3.88,11.43),(4.10,11.90)]
    samples={'P':(room['x'],room['s']),'bed51_E':(1.60,4.4),'bed51_W':(-1.60,4.4),
             'hook_A':(1.60,5.45),'cord_B':(1.60,3.15),'drape_C':(-1.60,4.50),
             'bench':(0.,6.45),'W':(-4.40,9.07),'D':(4.02,10.90),'chair_back':(4.19,11.92),
             'F':(5.78,9.45),'F_return':(-5.78,9.45),'wardrobe':(-4.1,10.90),
             'wardrobe_enter':(-5.69,10.9),'hide52':(-5.75,10.9),'jamb':(0.,16.),'R02':(0.,16.50)}
    for n,p in enumerate(routes['reading_4_6'],4):samples['reading_'+str(n)]=p
    for n,p in enumerate(CHAIR):samples['chair_foot_'+str(n+1)]=p
    for n,s in enumerate((5.93,6.075,6.145,6.29,6.445,6.507,6.601)):
        samples['stair_'+str(n+1)]=(1.60,s)
    mesh=ob.data
    verts=[v.co.copy() for v in mesh.vertices]
    faces=[tuple(f.vertices) for f in mesh.polygons]
    result=dict(room='R01',mesh=ob.name,triangles=len(faces),
                units='m | plan [x,s] | station [x,s,pile_z] | Blender [x,-s,z] | Unity [x,z,-s]',
                mirror='B: negate A.x once for each path, station and item. Opposite covers unchanged spawn.',
                source='Assets/新地编/data.json + M2/01',paths_A=routes,
                station_A={},station_B={},checks={},disk_m=.27,spacing_m=.025,
                reading_spacing_m=.020,
                desk_note='desk and chair_back are fabric coverage only. For the measured turn use reading_4_6.',
                ring='centre [0, 8.5], r=2.08. North side uses the bed steps.',
                threshold='Centre only after s=16.22. Ends on the R01/R02 boundary.',
                anchors_A={i['label']:[i['x'],i['s'],round(i['z'],5)] for i in data['marks']
                           if .4<=i['s']<=16.5 and i['z']>=13})
    result['anchors_A']['L']=[6.75,11.35,13.]
    result['lamp_use_distance_m']=round(dist(samples['F'],(6.75,11.35)),5)
    result['projected_area_m2']=round(sum(f.area*max(0.,f.normal.z) for f in mesh.polygons),4)
    for state,sign in (('A',1),('B',-1)):
        tree=BVHTree.FromPolygons([(sign*p.x,p.y,p.z) for p in verts],
                faces if sign==1 else [f[::-1] for f in faces],all_triangles=True)
        if state=='A':
            assert not any(a<b and not set(faces[a]).intersection(faces[b]) for a,b in tree.overlap(tree))
        def probe(x,s):
            v=tree.ray_cast((sign*x,-s,14.),(0,0,-1),1.55)[0]
            if v is None:raise AssertionError(('uncovered',state,sign*x,s))
            return v.z
        for tag,(x,s) in samples.items():
            result['station_'+state][tag]=[round(sign*x,6),round(s,6),round(probe(x,s),6)]
        checked={}
        pattern=[(0,0)]+[(.27*cos(i*tau/32),.27*sin(i*tau/32)) for i in range(32)]
        for tag,points in routes.items():
            count=0
            for a,b in zip(points,points[1:]):
                n=max(1,ceil(dist(a,b)/(.020 if tag=='reading_4_6' else .025)))
                for i in range(n+1):
                    x,s=[(p*(n-i)+q*i)/n for p,q in zip(a,b)]
                    for u,v in (pattern[:1] if tag=='threshold' else pattern):
                        probe(x+u,s+v)
                        count+=1
            checked[tag]=count
        extra=checked['reading_4_6']
        prior=sum(checked.values())-extra
        assert (prior,extra)==(101224,1848)
        result['checks'][state]=dict(rays=checked,misses=0,original=prior,reading=extra,total=prior+extra)
    return result
