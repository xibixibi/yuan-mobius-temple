"""Inlaid side rails and pierced chair backs. All parts follow the originals.
Generate the rigid appliqués here so that remeshing is independent of door motion.
"""
from math import atan2,pi,tau,sin,cos
import numpy as np
from carving import cord,box,pin,quad,pieces,write
from models import norm,Rotation

def mount(start,angle,offset):
    r=Rotation.from_euler('y',angle)
    for i in range(start,len(pieces)):
        m,p,n,u,t=pieces[i]
        pieces[i]=m,r.apply(p)+offset,r.apply(n),u,t

def sides():
    import panelling as p
    p.curved=False
    for book in [False,True]:
        for s in [-1,1]:
            first=len(pieces)
            # Housed ogee frame returns. Depth below the relief is the existing
            # oak carcase. Both long edges of the moulding die into its cheek.
            if book:
                slots=[(.595,.392),(1.563,.518),(2.575,.465)]
            else:slots=[(.671,.433),(1.73,.602)]
            for j,(y,h) in enumerate(slots):
                p.shift=j*.381+s*.114
                w=.107 if book else .43
                p.edging(0,y,w,h-.05,[
                    (-.038,-.0009,'umber'),(-.037,.005,'walnut'),(-.034,.008,'walnut'),
                    (-.032,.0086,'walnut'),(-.027,.0086,'ArtWoodWalnut'),(-.024,.007,'umber'),
                    (-.021,.006,'pear'),(-.019,.006,'umber'),(-.016,.007,'walnut'),
                    (-.013,.009,'walnut'),(-.011,.009,'walnut'),(-.008,.0078,'walnut'),
                    (-.005,.003,'walnut'),(-.002,.001,'umber'),(0,-.0008,'umber')])
                p.medallion(0,y,w*.815,(h-.059)*.74,True,base=.00014,small=book)
            if book:mount(first,-s*pi/2,(s*.416,0,0))
            else:mount(first,-s*(pi/2-atan2(.235752,1.023191)),(s*1.4340468,0,-.09623862))
        write('BookReturns' if book else 'WardrobeReturns')
    p.curved=True

def fretwork():
    """The lower rail and the two staves are the seats of three pierced splats.
    The light inside each cell has a carved lip on both faces and a throated
    return. The webs run right into the upright, with no free rings."""
    import panelling as p
    p.curved=False
    a=np.linspace(0,tau,65)
    c=np.cos(a);s=np.sin(a)
    # Sample the actual inner edge of each arched head. Extend each mortised
    # splat to the rebate and let its upper opening follow the same rise.
    from models import read
    heads=np.vstack([v[t] for i,(_,v,_,_,t) in enumerate(read('F16')) if 7<=i<=12])
    l=heads.reshape(-1,3);r=heads[:,[1,2,0]].reshape(-1,3)
    def crown(cx,w,base):
        def soffit(at):
            test=(l[:,0]<at)&(r[:,0]>=at)&(l[:,1]>base-.018)&(r[:,1]>base-.018)
            g=l[test];u=r[test]-g
            y=g[:,1]+(at-g[:,0])*u[:,1]/u[:,0]
            return max(0.,y.min(initial=base+.095)-base+.0018)
        axis=np.linspace(cx-w,cx+w,61)
        return axis,[soffit(k) for k in axis]
    def cell(x,y,w,h,k,head=None):
        p.shift=(x*4+1)%1.2
        rect=1/np.maximum(abs(c),abs(s))
        hole=(.604+.092*np.cos(4*a)) if k else (.58+.055*np.cos(2*a)-.054*np.cos(4*a))
        def row(r,z):
            xx=x+c*w*r
            yy=y+s*h*r
            if head is not None:
                yy+=np.interp(xx,*head)*np.clip((1+s*r)*.5,0,1)**2
            return p.rows(xx,yy,-.2048+z)
        for side in [-1,1]:
            last=row(rect,side*.0077)
            rim=hole+.16
            for r,z,m in [(rim,.0077,'walnut'),(hole+.118,.0088,'walnut'),
                          (hole+.086,.0092,'walnut'),(hole+.063,.0088,'pear'),
                          (hole+.041,.0075,'walnut'),(hole+.01,.0045,'umber'),
                          (hole,.003,'walnut')]:
                q=row(r,side*z)
                p.sheet(m,[last,q] if side==1 else [q,last])
                last=q
        # Side-grain in the pierced opening.
        st=np.cumsum(np.linalg.norm(np.diff(row(hole,0),axis=0,prepend=row(hole,0)[:1]),axis=1))
        uv=p.rows(16+st*.65,[[.37],[.377]],0)[:,:,:2]
        p.sheet('walnut',[row(hole,.003),row(hole,-.003)],uv)
    for x in [-.1223,0,.1223]:
        n=3 if x==0 else 2
        w=.0559 if x==0 else .0484
        high=.905 if x==0 else .832
        h=(high-.542)/n/2
        head=crown(x,w,high)
        for j in range(n):cell(x,.542+(2*j+1)*h,w,h,j%2,head if j==n-1 else None)
        xx=np.linspace(x-w,x+w,17)
        yy=high+np.interp(xx,*head)
        p.sheet('walnut',p.rows(xx,yy,[[-.2125],[-.1971]]),prefer=[0,1,0])
    p.curved=True
    for s in [-1,1]:
        for y in [.526,.905]:
            pin('bronze',(.194*s,y,.227),(.194*s,y,.233),.008,20,.007)
            pin('bronze',(.194*s,y,.233),(.194*s,y,.235),.007,20,.004)
    write('ChairBack')

def desk():
    import panelling as p
    p.curved=False
    # Recessed stringing in the apron. End-grain flush to the breadboard edges.
    for s in [-1,1]:
        for orient in (0,1):
            i=len(pieces)
            reach=.718 if orient==0 else .287
            for h in [.642,.712]:
                p.rail(-reach,reach,[(h-.005,-.0005,'umber'),(h-.0035,.00056,'umber'),
                    (h-.001,.00064,'walnut'),(h+.00067,.00064,'pear'),
                    (h+.0035,.00064,'walnut'),(h+.005,-.0005,'umber')])
            if orient==0:
                for x in [-.65,-.57,.57,.65]:
                    pin('bronze',(x,.677,0),(x,.677,-.005),.009,24,.008)
                    pin('bronze',(x,.677,-.005),(x,.677,-.0075),.008,24,.005)
                # Fine double stringing with three intarsia lozenges.
                # Use continuous bowed leaves. No row of repeated chevrons.
                for sign in [-1,1]:
                    u=np.linspace(0,1,41)
                    for side in [-1,1]:
                        yy=.677+side*(.003+.009*np.sin(pi*u)**.85)
                        q=p.rows(sign*(.067+.397*u),[yy-.00087,yy+.00087],.00053)
                        p.sheet('pear',q,grain=0,prefer=[0,0,-1])
                    p.medallion(sign*.494,.677,.026,.016,True,.0001,True)
                p.medallion(0,.677,.057,.023,False,.0001,True)
                mount(i,0 if s<0 else pi,(0,0,s*.34))
            else:mount(i,-s*pi/2,(s*.726,0,0))
    p.curved=True
    write('DeskApron')
    fretwork()
    for s in [-1,1]:
        x=.262*s
        for z in [-.177,.161]:
            for u,r,h,m in [(0,.052,.06,'wine'),(-.025,.054,.006,'bronze'),(.025,.054,.006,'bronze')]:
                pin(m,(x,.643,z+u-h/2),(x,.643,z+u+h/2),r,16)
        pin('bronze',(x,.643,.219),(x,.643,.231),.045,18,.037)
        pin('umber',(x,.643,.23),(x,.643,.237),.033,12,.021)
        pin('pear',(x,.643,.237),(x,.643,.24),.014,10,.012)
    write('FaldstoolTrim')

def place_items(plan,place):
    for k,trim in [('Cabinet','WardrobeReturns'),('F08','BookReturns'),('F09','DeskApron'),
                   ('Fold','FaldstoolTrim'),('F16','ChairBack')]:
        for p in [p for p in plan['items'] if p['key']==k]:
            yaw=2*atan2(p['q'][1],p['q'][3])*180/pi
            place(trim,np.array(p['p'])-[0,13,-8.5],yaw)

if __name__=='__main__':
    sides()
    desk()
