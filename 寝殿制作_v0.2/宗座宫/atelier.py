"""R01. The joiner works in metres, +Z towards the wall. Each painted panel
occupies an opening in the frame. No colour layer shares its depth buffer."""
from math import *
import numpy as np
from models import Rotation, norm, write_mesh
from shell import pieces,quad,face,write

W='ArtWoodWalnut'; D='umber'; P='pear'; G='brass'; A='ArtBayAlabaster'
def move(i,p,rot=0):
    r=Rotation.from_euler('y',rot,degrees=True)
    for j in range(i,len(pieces)):
        m,v,n,u,f=pieces[j]
        pieces[j]=(m,r.apply(v)+p,r.apply(n),u,f)

def wood(m,xyz,normal,along):
    cross=(along+1)%3
    if np.ptp(np.asarray(xyz)[:,cross])<.00001:cross=(along-1)%3
    quad(m,xyz,normal,[(16+v[along]*.8,v[cross]*1.28) for v in xyz])

def rail(m,x,z,path,bevel=.002,vertical=False):
    # Run the cutter around the whole board, including the four eased arrises.
    def band(row):
        y,w,d=row[:3]; a=w*.5; b=d*.5;r=min(bevel,a*.35,b*.35)
        return np.array([(x+i*(a-r+r*cos(t)),y,z+k*(b-r+r*sin(t)))
             for i,k in [(1,-1),(1,1),(-1,1),(-1,-1)]
             for t in np.linspace(0,pi/2,4)[::(k*i)]])
    rings=[band(row) for row in path]
    for j,(p,q) in enumerate(zip(rings,rings[1:])):
        for k in range(len(p)):
            c=k-1; pts=[p[c],p[k],q[k],q[c]]
            v=np.cross(p[k]-p[c],q[k]-p[k])
            if np.linalg.norm(v)<1e-12:continue
            along=1 if vertical else (0 if abs(p[k,0]-p[c,0])>=abs(p[k,2]-p[c,2]) else 2)
            wood(path[j][3] if len(path[j])==4 else m,pts,-norm(v),along)
    for p,sy in ((rings[0],-1),(rings[-1],1)):
        face(m,p,[0,sy,0],[(16+.77*a,1.22*c) for a,b,c in p])
def board(m,x,y,z,w,h,d,b=.0025,vertical=False):
    b=min(b,.3*min(w,h,d))
    rail(m,x,z,[(y-h/2,w-b*2,d-b*2),(y-h/2+b,w,d),(y+h/2-b,w,d),(y+h/2,w-b*2,d-b*2)],b,vertical)

def sheet(mat,x,y,w,h,z,crop=(0,0,1,1)):
    a,b,c,d=crop
    quad(mat,[(x-w/2,y-h/2,z),(x+w/2,y-h/2,z),(x+w/2,y+h/2,z),(x-w/2,y+h/2,z)],(0,0,-1),[(a,b),(c,b),(c,d),(a,d)])

def frame(x,y,w,h,z,s=1,main=W,edge=P):
    # s scales an ogee and fillet in mm. 4 mitres are shared by all courses.
    shape=[(0,1,main),(0,-2,main),(1,-3.5,edge),(3.8,-4.4,edge),(4.7,-5,main),
        (5,-7,main),(7,-10,main),(9,-11,main),(13,-11,main),(15,-10,main),
        (16,-7.4,main),(17.4,-6,main),(22,-5,main),(23,-4,main),(23,3,main)]
    for a,b in zip(shape,shape[1:]):
        def ring(row):
            dx,dy,_=row
            return np.array([[x+i*(w/2+dx*s*.001),y+j*(h/2+dx*s*.001),z+dy*s*.001] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        p=ring(a);q=ring(b)
        for k in range(4):
            pts=[p[k-1],p[k],q[k],q[k-1]]
            n=norm(np.cross(p[k]-p[k-1],q[k]-p[k]))
            wood(a[2],pts,n,1-k%2)

def patch(mat,xyz,sign=1,grain=False):
    # Tangents on the parametric surface, not per-triangle faceted normals.
    i,j=xyz.shape[:2]
    u,v=np.indices((i,j));f=(u*j+v)[:-1,:-1].ravel()
    faces=np.vstack([np.stack([f,f+j,f+j+1],1),np.stack([f,f+j+1,f+1],1)])
    n=norm(np.cross(*np.gradient(xyz,axis=(0,1))).reshape(-1,3))*sign
    p=xyz.reshape(-1,3)
    uv=np.column_stack([p[:,1]*.88+16,p[:,0]*1.25+p[:,2]*.86]) if grain else np.stack([u/(i-1),v/(j-1)],-1).reshape(-1,2)
    if sign<0:faces=faces[:,::-1]
    pieces.append((mat,p,n,uv,faces))

def spun(m,x,y,z,prof,count=56,ribs=0,depth=.0,axis=1):
    a=np.linspace(0,tau,count+1)[None,:]
    r=np.array([v[1] for v in prof])[:,None]
    b=np.array([v[0] for v in prof])[:,None]+a*0
    r=r*(1-depth*(.5+.5*np.cos(a*ribs))**1.5*np.sin(np.linspace(0,pi,len(r))[:,None])**2) if ribs else r+a*0
    p=r*np.sin(a);q=r*np.cos(a)
    xyz=np.stack([p+x,b+y,q+z] if axis==1 else [p+x,q+y,z-b],2)
    patch(m,xyz,-1,m in (W,D,P))
    for idx,sg in [(0,-1),(-1,1)]:
        face(m,xyz[idx,:-1],[0,sg,0] if axis==1 else [0,0,-sg],np.stack([p[idx,:-1],q[idx,:-1]],1))

def ringpull(x,y,z,k=1):
    spun('bronze',x,y,z,[(-.004,.014*k),(.002,.015*k),(.003,.014*k),(.004,.009*k),(.006,.006*k),(.012,.0055*k),(.013,.004*k)],40,axis=2)
    t,v=np.meshgrid(np.linspace(0,tau,61),np.linspace(0,tau,11),indexing='ij')
    radius=k*(.021+.00185*np.cos(v)*(1.1-.24*np.cos(t)))
    patch(G,np.stack([x+radius*np.sin(t),y+radius*np.cos(t)-.021*k,z-.009-.00185*k*np.sin(v)],2),1)

def chest():
    rail(D,0,0,[(0,.549,.522),(.004,.556,.53),(.022,.556,.53),(.029,.543,.518),(.031,.532,.506),(.036,.524,.5),(.043,.524,.5),(.048,.535,.507),(.051,.536,.511),(.055,.535,.508),(.059,.516,.48),(.073,.499,.46)],.005)
    board(W,0,.35,.028,.501,.568,.449)
    for i in [-1,1]:
        j=len(pieces)
        frame(0,.345,.306,.441,-.249,1.08)
        move(j,[0,0,.036],-90*i)
        board(W,.225*i,.355,-.203,.069,.579,.094,.004,True)
        spun(D,.225*i,0,-.243,[(.061,.033),(.084,.033),(.088,.03),(.095,.024),(.101,.024),(.107,.028),(.112,.026),(.124,.019),(.507,.018),(.57,.017),(.579,.021),(.582,.023),(.587,.023),(.591,.02),(.598,.02),(.616,.03),(.622,.032),(.642,.032)],48)
        for h in [.102,.588]:spun(P,.225*i,h,-.243,[(0,.023),(.002,.025),(.006,.025),(.008,.022)],48)
    board(W,0,.35,-.208,.373,.54,.033,.003,True)
    sheet('CourtIntarsia',0,.351,.303,.402,-.225606,(.321,.092,.68,.979))
    frame(0,.351,.303,.402,-.225606,1.12)
    ringpull(-.165,.379,-.238,.87)
    rail(W,0,0,[(.622,.516,.493),(.629,.519,.497),(.636,.537,.51),(.642,.537,.51),(.647,.521,.499,D),(.66,.521,.499),(.662,.525,.503,P),(.666,.525,.503),(.671,.531,.51),(.681,.572,.535),(.686,.586,.546),(.692,.59,.55),(.707,.59,.55),(.71,.587,.547),(.711,.582,.542)],.005)
    write('F03')

def octagon(path):
    # Continuous solid core and mitred, book-matched veneer on the drum.
    ca=cos(pi/8)
    def rim(row):
        y,r=row[:2]
        return np.array([(r*sin(t),y,-r*cos(t)) for t in np.arange(8)*pi/4+pi/8])
    for lo,hi in zip(path,path[1:]):
        p,q=rim(lo),rim(hi)
        for j in range(8):
            pts=[p[j-1],p[j],q[j],q[j-1]]
            n=norm(np.cross(q[j]-p[j],p[j]-p[j-1]))
            m=lo[2] if len(lo)>2 else W
            if m=='CourtIntarsia':
                l,r=[(.018,.967),(.01,.394),(.287,.715),(.605,.998)][j%4]
                quad(m,pts,n,[(l,.023),(r,.023),(r,.971),(l,.971)])
            else:
                v=(lo[0]+lo[1]*.65)*1.35; t=v+np.linalg.norm(q[j]-p[j])*1.35
                b=16+.3*j;w=.8*np.linalg.norm(p[j]-p[j-1])
                quad(m,pts,n,[(b,v),(b+w,v),(b+w,t),(b,t)])
    for row,sy in [(path[0],-1),(path[-1],1)]:
        p=rim(row);face(W,p,[0,sy,0],[(16+x,z*1.18) for x,y,z in p])
def tavola():
    octagon([(0,.289),(.004,.296),(.014,.296),(.018,.291,D),(.023,.289),(.027,.292),(.031,.292),(.036,.277),(.04,.266),(.043,.264),(.049,.264),(.052,.258),(.055,.241),(.063,.21),(.068,.196)])
    spun(D,0,0,0,[(.065,.171),(.07,.176),(.075,.176),(.081,.167),(.086,.147),(.095,.128),(.106,.117),(.115,.109),(.125,.11),(.133,.121),(.137,.123),(.143,.118),(.146,.107),(.16,.1)],96)
    spun(W,0,0,0,[(.145,.103),(.15,.124),(.16,.139),(.178,.15),(.189,.149),(.204,.142),(.226,.12),(.25,.091),(.263,.081),(.276,.08),(.28,.085),(.29,.096)],192,24,.09)
    spun(D,0,0,0,[(.279,.084),(.284,.094),(.292,.099),(.298,.098),(.304,.093),(.31,.093),(.317,.105),(.329,.135),(.341,.18),(.344,.185),(.349,.187)],96)
    octagon([(.347,.203),(.352,.222),(.358,.235),(.366,.315),(.371,.384),(.375,.412),(.38,.415),(.383,.443),(.389,.456),(.394,.457),(.398,.45,D),(.404,.45),(.408,.457,P),(.412,.457),(.415,.449,'CourtIntarsia'),(.508,.449,P),(.511,.457),(.515,.457),(.517,.454,D),(.522,.454),(.527,.467),(.53,.486),(.534,.49),(.555,.49),(.558,.487),(.56,.48)])
    write('F10')

def archivolt(y,profile,full=False):
    angle=np.linspace(0,tau if full else pi,145)
    for (r,z,m),(r1,z1,_) in zip(profile,profile[1:]):
        t=angle[:,None];rs=np.array([r,r1]);zs=np.array([z,z1])
        p=np.stack([np.cos(t)*rs,y+np.sin(t)*rs,t*0+zs],2)
        patch(m,p,1,m in (W,D,P))

def lunette(y,r,z,b,m):
    theta=np.linspace(0,pi,97)
    for d,sign in ((z,-1),(b,1)):
        p=np.stack([r*np.cos(theta),y+r*np.sin(theta),theta*0+d],1)
        face(m,p,[0,0,sign],np.stack([16+p[:,0]*.77,p[:,1]*1.38],1))
    archivolt(y,[(r,b,m),(r,z,m)])
    quad(m,[(-r,y,z),(-r,y,b),(r,y,b),(r,y,z)],(0,-1,0))

def triptych():
    bottom=-.012
    for k,(x,width,u,v) in enumerate([(-.280,.181,.003,.244),(0,.372,.244,.754),(.280,.181,.754,.997)]):
        board(W,x,.221,.005,width,.466,.03,.002,True)
        sheet('GardenTriptych',x,.221,width-.024,.441,-.011,(u,.005,v,.995))
        frame(x,.221,width-.024,.441,-.011,.508,D,'gold')
    for side in (-1,1):
        x=.1878*side
        for h in (.072,.371):
            for i in range(3):
                spun(G,x,h+i*.01,-.013,[(-.0049,.0034),(-.0041,.0041),(.0041,.0041),(.0049,.0034)],20)
    write('D03')
    board(W,0,.215,.216,1.144,.763,.389,.005)
    frame(0,.225,.759,.507,.019,1.14,W,D)
    for side in (-1,1):
        x=.483*side
        # One rebated pilaster per jamb, with stopped hollow flutes.
        board(W,x,.215,.011,.151,.735,.092,.004,True)
        a,b=np.meshgrid(np.linspace(-1,1,97),np.linspace(0,1,51),indexing='ij')
        flute=(.5+.5*np.cos(5*pi*a))**1.3
        fade=np.clip((.49-np.abs(b-.5))*18,0,1)
        patch(W,np.stack([x+.067*a,-.063+.56*b,-.048+.011*flute*fade*(2-fade)],2),-1,True)
        for side2 in (-1,1):board(D,x+side2*.07,.213,-.04,.007,.563,.022,.001,True)
        rail(W,x,.001,[(-.148,.181,.148),(-.097,.181,.148),(-.094,.176,.144),(-.088,.164,.128,D),(-.082,.157,.113),(-.077,.161,.117),(-.07,.166,.122),(-.065,.162,.12),(-.058,.151,.108)])
        rail(W,x,.001,[(.489,.154,.105),(.494,.161,.12),(.499,.164,.126),(.506,.155,.117),(.52,.166,.128),(.532,.193,.151),(.539,.201,.162),(.555,.202,.164)])
    rail(W,0,.15,[(-.241,1.16,.435),(-.234,1.18,.449),(-.222,1.18,.449,D),(-.216,1.151,.427),(-.207,1.151,.427),(-.186,1.239,.492),(-.18,1.266,.528),(-.176,1.27,.536),(-.142,1.27,.536),(-.138,1.264,.531)])
    board(W,0,-.029,-.004,.808,.034,.182)
    rail(W,0,.15,[(.545,1.163,.447),(.559,1.171,.469),(.569,1.213,.498),(.575,1.23,.511,D),(.591,1.23,.511,P),(.595,1.233,.514),(.602,1.272,.535),(.616,1.31,.562),(.626,1.315,.565),(.633,1.309,.559)])
    lunette(.631,.554,.021,.36,W)
    archivolt(.631,[(.439,.024,D),(.443,.009,D),(.447,.006,P),(.456,.006,P),(.46,.011,W),(.466,.012,W),(.478,-.005,W),(.486,-.01,W),(.493,-.011,W),(.499,-.007,D),(.51,.005,D),(.52,.006,W),(.54,-.011,W),(.552,-.011,W),(.558,-.005,W),(.558,.029,W)])
    # Undercut lobes in a single scalloped rosette around a spun boss.
    cy=.857
    archivolt(cy,[(.134,.02,G),(.139,.005,'MaiolicaBlu'),(.164,.005,P),(.168,-.001,W),(.177,-.003,W),(.183,.002,D),(.186,.022,W)],True)
    a,b=np.meshgrid(np.linspace(0,tau,217),np.linspace(.023,.136,33),indexing='ij')
    lobe=(.5+.5*np.cos(a*12+.31*np.sin(b*24)))**.66
    rz=.011-.032*np.sin(pi*b/.136)**.85*(.22+.78*lobe)+.004*np.cos(24*a)*lobe
    patch('ArtBayAlabaster',np.stack([b*np.cos(a),cy+b*np.sin(a),rz],2),1)
    spun(G,0,cy,0,[(-.022,.031),(.011,.034),(.015,.033),(.019,.026),(.022,.021),(.027,.016),(.031,.007)],64,axis=2)
    write('TriptychFrame')

def flame():
    # A single wick tip, not a camera-facing billboard.
    h=np.linspace(0,1,22)[:,None];t=np.linspace(0,tau,33)[None,:]
    r=.0118*(.001+np.sin(pi*h**.684)**.79)*(1.16-.85*h)
    patch('OilLight',np.stack([r*np.sin(t)+.004*h*h,.061*h+t*0,r*np.cos(t)+.003*np.sin(h*5)],2),-1)
    m,p,n,uv,f=pieces[-1]
    pieces[-1]=m,p,n,uv[:,::-1].copy(),f
    write('OilWick')

def votives():
    # Two groups of five. Every wick is laid out from the same seat and
    # hollow as its pool of beeswax. Keep 24 mm free even at the pilaster.
    for s in [-1,1]:
        for j,(x,z,r,h) in enumerate([(.334,6.907,.033,.16),(.526,6.926,.037,.197),
                (.433,6.852,.031,.116),(.328,6.769,.032,.078),(.514,6.75,.028,.096)]):
            yield s*x,z,r,.368+h+(.014*sin(1.23*j+2*s))

def candlework():
    for i,(x,z,r,y) in enumerate(votives()):
        spun('bronze',x,0,z,[(.36,r+.011),(.362,r+.012),(.365,r+.016),(.368,r+.018),
             (.372,r+.018),(.374,r+.016),(.3743,r+.014),(.372,r+.012),(.368,r+.006)],44)
        a,t=np.meshgrid(np.linspace(0,tau,57),np.linspace(0,1,13),indexing='ij')
        scallop=.0056*np.sin(3*a+i)+.0023*np.cos(5*a+.25*i)
        crest=y+scallop
        drip=np.exp(-61*(1.-np.cos(2*a+.85*i+1.32)))*np.exp(-12*(t-.8)**2)
        radius=r*(.981+.016*np.sin(4*a+t*2+i)+.092*drip)
        xz=lambda rr,b:np.stack([x+rr*np.sin(a),b,z+rr*np.cos(a)],2)
        patch('wax',xz(radius,.3678+t*(crest-.3678)),1)
        inner=r*(1.-.965*t)
        crown=(1.-t)*radius[:,-1:]+t*inner
        basin=y-.009+(.009+scallop)*np.exp(-21*t*t)+.0016*np.sin(6*t)
        patch('wax',xz(crown,basin),1)
        spun('ink',x,0,z,[(y-.012,.0022),(y+.005,.00195),(y+.007,.0013)],12)

def lights(place):
    for i,(x,z,r,y) in enumerate(votives()):
        place('OilWick',Rotation.from_euler('y',112,degrees=True).apply([x,y+.002,z]),31*i,no=True,tag='Vigil'+str(i))

def shrine():
    # Hood set off the existing column. Old candle pans reseated on the new
    # mensa. The front socket and pickup threshold remain at the authored axis.
    rail(A,0,7.065,[(.018,1.492,1.1),(.141,1.492,1.1),(.16,1.464,1.082),(.18,1.457,1.05),(.201,1.446,.77),(.227,1.414,.738),(.245,1.406,.714),(.294,1.406,.714),(.306,1.426,.738),(.319,1.448,.762),(.353,1.448,.762),(.36,1.432,.75)],.012)
    for s in (-1,1):
        # Side returns keyed into the adjacent circular wainscot.
        board(A,s*.671,1.238,7.152,.135,1.762,.61,.005,True)
        rail('limestone',s*.68,7.339,[(.331,.252,.355),(.455,.252,.355),(.472,.221,.347),(.501,.212,.343),(1.563,.212,.343),(1.586,.221,.348),(1.601,.238,.354),(1.621,.238,.354),(1.628,.208,.345),(1.657,.116,.31)],.006,True)
        for h,profile in [(0,[(.358,.155,.256),(.504,.155,.256),(.518,.137,.234),(.529,.129,.22),(.534,.121,.21)]),
                         (1,[(1.895,.118,.21),(1.912,.137,.213),(1.921,.144,.223),(1.944,.151,.234),(1.967,.155,.25),(2.006,.155,.25)])]:
            rail(A,s*.66,6.869,profile,.006)
        spun('limestone',s*.664,0,6.824,[(.525,.066),(.538,.071),(.551,.069),(.567,.057),(.576,.053),(.584,.056),(.593,.056),(.605,.051),(1.832,.046),(1.843,.05),(1.855,.053),(1.868,.048),(1.889,.055),(1.909,.07),(1.918,.071)],72)
    # Single curved carved back, arch returns behind the reveals.
    for z,sg in ((7.083,-1),(7.455,1)):
        x,y=np.meshgrid(np.linspace(-.626,.626,41),[.329,2.011],indexing='ij')
        patch(A,np.stack([x,y,z-.062*x*x],2),sg)
    lunette(2.007,.704,7.055,7.432,A)
    archivolt(2.003,[(.563,7.124,A),(.563,6.804,A),(.569,6.781,A),(.582,6.773,'limestone'),
        (.598,6.771,'limestone'),(.609,6.78,A),(.614,6.789,A),(.635,6.789,'ArtBayVerde'),(.653,6.789,A),(.666,6.785,A),(.673,6.777,A),(.69,6.77,A),(.701,6.772,A),(.712,6.782,A),(.725,6.807,A),(.735,6.84,A),(.735,7.363,A)])
    # Fan shell cut into the soffit, draped to a single crown.
    a,b=np.meshgrid(np.linspace(0,pi,209),np.linspace(.006,.568,22),indexing='ij')
    depth=7.046-.199*np.power(b/.57,2.3)-.037*np.sin(b*pi/.575)*(.5+.5*np.cos(30*a))
    patch(A,np.stack([b*np.cos(a),2.007+b*np.sin(a),depth],2),1)
    board('limestone',0,1.992,6.986,1.17,.039,.15,.004)
    # A brass drop picked out against the shell at the old icon's axis.
    archivolt(2.228,[(.112,7.021,G),(.115,6.934,G),(.12,6.929,G),(.126,6.929,G),(.13,6.933,G),(.13,7.016,G)],True)
    a,h=np.meshgrid(np.linspace(0,tau,65),np.linspace(0,1,28),indexing='ij')
    radius=.053*np.sin(pi*h**.658)**.88+.0003
    patch(G,np.stack([radius*np.sin(a)+.021*np.sin(h*6.28),2.138+.178*h+a*0,6.982+radius*np.cos(a)*1.18],2),1)
    candlework()
    move(0,[0,0,0],112)
    write('NicheTrim')

if __name__=='__main__':
    chest();tavola();triptych();flame();shrine()
