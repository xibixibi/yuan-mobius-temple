"""R01 • The reading alcove. Curved bench rails, inlaid chair and garden hanging.
Regenerate from the intact masters. No accumulation of deformations.
"""
from models import read,norm,np
from math import sin,cos,pi,tau
from passement import knot
from seatcloth import pad
from joinery import pieces,pin,box,quad,write
from tester import seam,surface,patch,VALANCE,bob
from intarsia import slot,A,B

def marquetry(j,x,y,w,h,z):
    l,b,a,c=slot(j)
    uv=[(l/A,1-(b+c)/B),((l+a)/A,1-(b+c)/B),((l+a)/A,1-b/B),(l/A,1-b/B)]
    quad('ArtWoodInlay',[(x+s*w/2,y+t*h/2,z) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))],(0,0,-1),uv)
    for s in (-1,1):
        box('ebony',x+s*w/2,y,z,.014,h+.016,.019)
        box('pear',x+s*(w/2-.008),y,z-.004,.0032,h-.016,.006)
        box('umber',x,y+s*h/2,z,w-.014,.016,.019)
        box('pear',x,y+s*(h/2-.009),z-.004,w-.013,.003,.006)

def reading():
    pieces.extend(list(read('F14'))[:31])
    pad('F14')
    for s in [-1,1]:
        # Pair of urns and a thin string of maple, under rounded sleeves.
        marquetry(16 if s==-1 else 18,s*.139,.813,.215,.526,.269)
        x=s*.316
        for h in [.483,.687,1.111,1.185]:
            pin('bronze',(x,h,.276),(x,h,.263),.017,10,.019)
            pin('brass',(x,h,.263),(x,h,.255),.013,10,.006)
        for z in [-.231,.151]:
            box('umber',s*.32,.634,z,.071,.074,.03)
            box('pear',s*.32,.634,z,.073,.076,.006)
        pin('umber',(s*.32,.634,-.315),(s*.32,.634,-.337),.032,14,.027)
        pin('bronze',(s*.32,.634,-.337),(s*.32,.634,-.345),.016,10,.008)
        box('umber',x,1.224,.297,.082,.021,.086)
        for y,h,r,r1 in [(1.234,.035,.035,.020),(1.268,.036,.021,.036),(1.303,.038,.036,.008)]:
            pin('ArtWoodWalnut',(x,y,.297),(x,y+h,.297),r,14,r1)
    for i in range(-6,7):
        x=i*.046
        pin('bronze',(x,.32,-.33),(x,.32,-.342),.009,9,.0075)
    box('pear',0,.298,-.335,.625,.004,.003)
    box('pear',0,.342,-.335,.625,.004,.003)
    write('F14')

def bench():
    from cassapanca import cassapanca
    cassapanca()
    write('F13')

def footstool():
    pieces.extend(list(read('F15'))[2:])
    pad('F15')
    write('F15')

def student():
    from bedvelvet import _grid
    from passement import fringe
    data=list(read('F16'))
    assert data[15][0]=='velvet' and data[119][0]=='walnut'
    pieces.extend(data[:15]+data[117:])
    pad('F16')
    # A narrow brocaded band turns continuously round the rounded lip of
    # the seat. Old fringe sat inside the solid deck. New inner return is
    # fixed into its vertical edge. Free tips clear the tenons and posts.
    def turn(delta,y):
        rows=[]
        r=.009+delta
        for j,(a,b) in enumerate([(1,-1),(1,1),(-1,1),(-1,-1)]):
            t=np.linspace((j-1)*pi/2,j*pi/2,8)
            rows.append(np.stack([a*.222+r*np.cos(t),np.full_like(t,y),
                                  b*.227-.00275+r*np.sin(t)],1))
        return np.vstack([*rows,rows[0][:1]])
    steps=[(-.002,.335),(.003,.334),(.005,.3345),(.006,.336),
           (.005,.338),(.003,.339),(.003,.340),(.004,.342),
           (.0045,.355),(.004,.357),(.003,.359),(.005,.360),(.0055,.362),
           (.004,.364),(-.002,.365)]
    band=np.stack([turn(*p) for p in steps])
    m=np.array(['silk']*5+['velvet','piping','silk','piping','velvet']+['silk']*4)
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(band[3],axis=0),axis=1))]
    uv=np.stack(np.meshgrid(d, np.linspace(.53,.57,len(steps))),2)*4.5
    _grid(pieces,band,m[:,None],uv,flip=True,loop=True)
    drops=np.linspace(.005,d[-1]+.005,96,endpoint=False)
    drops+=.0012*np.sin(np.arange(len(drops))*1.49)
    fringe(np.stack([np.interp(drops,d,a) for a in band[3].T],1),.043)
    write('F16')

def hanging():
    from bedvelvet import _grid,face_back
    # Sway at the hem. Fade to zero towards the original seventeen loops.
    def hang(p):
        x,y,z=p.T
        k=np.maximum(0,1-y/1.641)
        phase=x*16.95+.96*np.cos(4.42*x+y*1.98)+y*.43
        pleat=.036*np.cos(phase)+.016*np.cos(2*phase+.62)+.018*np.sin(8*x+y)
        return p+np.stack([.009*np.sin(phase)*k,-k*(.012+.017*np.cos(3*x)+.006*np.sin(phase)),(pleat-.065)*k**.8],-1)
    data=list(read('D02'))
    for m,p,n,u,t in data:
        if m in ('T04','silk'):
            dz=.00002
            mat=np.stack([(hang(p+q*dz)-hang(p-q*dz))/(dz*2) for q in np.eye(3)],axis=1)
            n=norm(np.linalg.solve(mat,n[:,:,None])[:,:,0])
            p=hang(p)
        pieces.append((m,p,n,u,t))
    # Fringe follows the actual displaced silk welt, including its bow.
    edge=pieces[0][1]
    order=np.argsort(edge[:,0])
    # Centreline of the 72 hem stations. Interpolate after displacement, so
    # the loop of every drop is actually inside the hem, even at a fold.
    splits=np.flatnonzero(np.diff(edge[order,0])>.012)+1
    stations=np.array([q.mean(0) for q in np.split(edge[order],splits)])
    assert len(stations)==72
    for i,x in enumerate(np.linspace(-1.46,1.46,101)):
        y,z=[np.interp(x,stations[:,0],a) for a in stations[:,1:].T]
        if i%5==0:bob(x,y,z,.072+.004*cos(i))
        else:knot(pieces,x,y,z,.044+.005*sin(i*2.),gold=True)
    # Dressed ends of the actual walnut stave.
    for s in (-1,1):
        for a,b,r,t,m in [(1.55,1.606,.037,.034,'bronze'),(1.605,1.637,.022,.047,'pear'),(1.636,1.69,.047,.008,'umber')]:
            pin(m,(s*a,1.685,-.053),(s*b,1.685,-.053),r,14,t)
        # A pair of drawn-back side drops, lined with indigo.
        def pleat(u,v):
            x=s*(1.483+.334*u-.028*np.sin(pi*v)+.021*np.sin(v*5.6+u))
            y=1.877-1.918*v+.084*v**4*np.cos(u*tau)+.125*v**4
            z=-.115-.091*u-.041*np.cos(17*u+.59*np.cos(5*v))-.023*np.sin(7*u+v*3.76)
            return x,y,z
        u,v=np.meshgrid(np.linspace(0,1,39),np.linspace(0,1,30))
        points=np.stack(pleat(u,v),-1)
        surface('indigo',points,np.stack([u*.92,1-v*4],-1),(0,0,-1))
        for j in (0,3,35,38):seam(points[:,j],.005,'silk')
        seam(points[-1],.007,'camel')
        for x,y,z in points[-1,::6]:bob(x,y+.003,z,.093)
        # The rear socket is folded over the secondary staff. The front
        # facing has its own integral casing. The two staffs do not cross.
        x=points[0,:,0]
        top=np.stack([x,x*0+1.963,-.082-.056*x*x],1)
        surface('indigo',np.stack([top,points[0]]),np.stack([u[:2],v[:2]],2),(0,0,-1))
        face_back(pieces,np.vstack([top[None],points]),[0,0,-1],'blue',.0047,'indigo')
        # Wall socket at each end, outside the cloth. Stepped ferrules close
        # the cut ends of the staff; the forged arm meets the stone return.
        xx=s*1.909
        bend=-.082-.056*xx*xx
        pin('bronze',(xx,1.982,.069),(xx,1.982,bend-.083),.017,20)
        pin('umber',(xx,1.982,.069),(xx,1.982,.185),.061,32,.070)
        for dz,rd in [(0,.027),(-.065,.018)]:
            pin('bronze',(1.887*s,1.982,bend+dz+.004),(1.933*s,1.982,bend+dz-.006),
                rd+.005,20,rd+.001)
    def valance(u,v):
        x=(u-.5)*3.772
        z=-.164-x*x*.056-.010*v*np.cos(89*u)
        y=1.982-.232*v-.043*(.5-.5*np.cos(tau*5*u))*v
        return x,y,z
    p=patch(VALANCE,216,11,valance,(0,0,-1))
    x=p[0,:,0]
    a=np.linspace(pi,0,15)[:,None]
    over=np.stack([x+0*a,1.982+.017*np.sin(a)+0*x,-.147-x*x*.056-.017*np.cos(a)],2)
    _grid(pieces,over,'wine')
    face_back(pieces,np.vstack([over[:-1],p]),[0,0,-1],'velvet',.0031)
    seam(p[-1],.004,'silk',sides=8)
    seam(p[0],.003,'silk',sides=8)
    for e in [0,-1]:seam(p[:,e],.003,'silk',sides=8)
    for x,y,z in p[-1,2::4]:bob(x,y+.001,z,.054+.008*cos(x*18.7))
    for z,r,m in [(-.082,.022,'ArtWoodWalnut'),(-.147,.013,'pear')]:
        seam([(x,1.982,z-x*x*.056) for x in np.linspace(-1.901,1.901,73)],
             r,m,axis=(0,1,0),sides=20)
    write('D02')

if __name__=='__main__':
    from cassapanca import veneers
    veneers()
    reading();bench();hanging();footstool();student()
