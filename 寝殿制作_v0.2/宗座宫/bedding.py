"""The dressed F01 in the F01 local frame (metres). Recut from immutable GLBs.
The canopy poles and the header stay separate. A single filled tick supports
the folded sheet and the original nine-knot cord. No collision geometry here.
"""
import numpy as np
from math import pi, tau
from models import read, write_mesh, norm
from refine import warp, linen, feather, brocade
from joinery import pieces, pin, box


def cloth_surface(mat, p, side):
    from tester import surface
    # Arc-length texture coordinates. Avoid stretching the cloth through a turn.
    u=np.linalg.norm(np.diff(p, axis=1), axis=2).mean(0).cumsum()
    v=np.linalg.norm(np.diff(p, axis=0), axis=2).mean(1).cumsum()
    uv=np.stack(np.meshgrid(np.r_[0,u],np.r_[0,v]),-1)
    surface(mat,p,uv,side)


from spindle import turned
from bedlinen import ticking
from bedvelvet import side_drapes, front_drapes, face_back

def side_rails():
    # Laid profiles on the existing longitudinal rails. The cap runs under the
    # pleated sheet and the lower bead joins both adjacent turned posts.
    for side in [-1,1]:
        for m,x,y,w,h in [('walnut',.981,.528,.091,.060),('umber',1.071,.481,.021,.050),
                          ('walnut',1.059,.328,.018,.246),('pear',1.077,.473,.014,.009),
                          ('pear',1.066,.222,.012,.009),('umber',1.065,.204,.027,.025)]:
            box(m,x*side,y,.019,w,h,2.66)
        for m,x,y,r in [('walnut',1.074,.503,.017),('pear',1.074,.518,.006),('walnut',1.073,.213,.011)]:
            pin(m,(x*side,y,-1.331),(x*side,y,1.364),r,10)
        for z in [-1.257,-.460,.414,1.286]:
            box('umber',1.069*side,.337,z,.016,.238,.034)
            for y in [.254,.416]:
                pin('bronze',(1.070*side,y,z),(1.085*side,y,z),.012,10,.007)


def roof_cover():
    from tester import seam
    # A separate pitched cover is tensioned over the outer frame. The old
    # flat slab and the side fabric that used to cross the beams are omitted.
    x,z=np.meshgrid(np.linspace(-1.041,1.041,43),np.linspace(-1.334,1.373,57))
    tension=(1-(x/1.041)**2)*(1-((z-.0195)/1.3535)**2)
    y=2.936+.036*tension+.004*np.sin(14*x+3*z)*np.sin(6*x-4*z)*tension
    cloth=np.stack([x,y,z],-1)
    cloth_surface('wine',cloth,[0,1,0])
    face_back(pieces,cloth,[0,1,0],'velvet',.0055)
    for edge in (cloth[0],cloth[-1],cloth[:,0],cloth[:,-1]):
        seam(edge,.006,'silk',[0,1,0])
    for s in [-1,1]:
        for x0,y,r,m in [(1.044,2.945,.013,'umber'),(1.067,2.947,.010,'pear'),(1.085,2.949,.014,'walnut')]:
            pin(m,(s*x0,y,-1.31),(s*x0,y,1.359),r,12)
        for z0,y,r,m in [(1.348,2.945,.013,'umber'),(1.371,2.947,.010,'pear')]:
            pin(m,(-1.035,y,.0195+s*z0),(1.035,y,.0195+s*z0),r,12)
        # Wood mounts and the short exposed rod at the rear half of each side.
        for z0 in [.023,1.238]:
            box('walnut',s*1.093,2.819,z0,.125,.061,.036)
            pin('bronze',(s*1.131,2.771,z0),(s*1.131,2.821,z0),.012,8)
        pin('walnut',(s*1.131,2.772,-.007),(s*1.131,2.772,1.26),.012,10)
        # Side valance is now suspended on a second, outboard rod BELOW
        # the beam. The wood above stays readable even at a grazing angle.
        for z0 in [-1.237,.006,1.236]:
            box('walnut',s*1.122,2.832,z0,.170,.033,.028)
            pin('bronze',(s*1.203,2.797,z0),(s*1.203,2.826,z0),.010,8)
        pin('walnut',(s*1.203,2.796,-1.255),(s*1.203,2.796,1.265),.012,24)
        u,v=np.meshgrid(np.linspace(0,1,177),np.linspace(0,1,7))
        zr=2.492*u-1.241
        shift=.0185*np.exp(-11*v)+.012*np.sin(38*pi*u+.41*v+.65*np.sin(13*u))*np.sqrt(v)
        shift+=v*(.005*np.cos(49*u+v)-.004*np.sin(21*u+.4*s))
        yr=2.781-v*(.138+.048*np.sin(3*pi*u)**2+.009*np.cos(38*pi*u))
        sides=np.stack([s*(1.203+shift),yr,zr],-1)
        assert sides[:,:,1].max()<2.82 and abs(sides[:,:,0]).min()>1.181
        # Continuous folded rod pocket. The former piping cut halfway
        # through the underside of the rod at every peak of the pleat.
        theta,zp=np.meshgrid(np.linspace(pi,0,15),zr[0],indexing='ij')
        loop=np.stack([s*(1.203+.0185*np.cos(theta)),2.796+.0185*np.sin(theta),zp],-1)
        tail=sides[0].copy()
        tail[:,0]=s*1.1845
        curtain=np.vstack([tail[None],loop,sides])
        cloth_surface('velvet',curtain,[s,0,0])
        face_back(pieces,curtain,[s,0,0],'wine',.0039,'silk')
        for edge,r,m in [(sides[-1],.004,'silk'),(sides[-2],.002,'piping')]:
            seam(edge,r,m,[1,0,0])
    # The reverse curtain and its top welt finish below the rear timber.
    pin('walnut',(-1.014,2.785,1.278),(1.014,2.785,1.278),.021,12)
    for s in [-1,1]:
        box('walnut',s*.961,2.835,1.314,.045,.11,.112)
    # Front heading and rings sit against a solid timber return. The
    # front pelmet has its own back rail over the lower curtain rod.
    box('walnut',0,2.898,-1.405,2.016,.076,.076)
    pin('umber',(-1.049,2.918,-1.470),(1.049,2.918,-1.470),.011,20)
    for s in (-1,1):
        # Return the casing rod to the wooden tester on both sides of
        # the textile. The front curtain uses the inner lower rod.
        pin('bronze',(s*1.038,2.918,-1.470),(s*1.038,2.918,-1.383),.009,12)
        pin('bronze',(s*1.038,2.918,-1.462),(s*1.038,2.918,-1.478),.014,16,.012)
    pin('walnut',(-1.043,2.777,-1.423),(1.043,2.777,-1.423),.016,12)
    for s in [-1,1]:
        for x0 in [.561,.918]:
            pin('bronze',(s*x0,2.777,-1.423),(s*x0,2.866,-1.423),.0085,8)
        # A narrow lipped track protects the curtain rod from above.
        box('walnut',s*1.145,2.838,.011,.126,.025,2.518)
        pin('pear',(s*1.207,2.84,-1.241),(s*1.207,2.84,1.263),.006,8)
        for z0 in [-1.241,1.263]:
            pin('umber',(s*1.206,2.84,z0),(s*1.09,2.84,z0),.008,8)

def recut():
    # Rebuild the frame from the unmodified Blender export every time.
    assert not pieces
    side_drapes()
    src=list(read('F01'))
    assert len(src)==165 and src[29][0]=='wine' and src[101][0]=='flax'
    body=[]
    for i,part in enumerate(src):
        if i>=153 or 30<=i<=62 or i==64 or 66<=i<=102 or 106<=i<=115 or 118<=i<=135:
            continue
        m,p,n,uv,t=part
        if i==29:
            # Pleated back now hangs from the underside of its own rear rod.
            p[:,1]=.821+(p[:,1]-.831)*.973
            n[:]=norm(n/[1,.973,1])
        if 103<=i<=105:part=warp(part,linen)
        if 136<=i<=142:
            part=warp(part,brocade)
            # Settle the foot rug over the single tick.
            part[1][:,1]-=.010
        if 143<=i<=152:part=warp(part,feather)
        body.append(part)
    body.extend(front_drapes())
    for x in [-1.061,1.061]:
        for z in [-1.342,1.381]:
            turned(x,z)
    ticking()
    side_rails()
    roof_cover()
    write_mesh('F01',body+pieces)
    pieces.clear()
    from seat import mesh
    mesh.cache_clear()

