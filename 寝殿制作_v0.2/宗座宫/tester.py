"""Bed tester, dorsal hanging and cassone slip, F01 frame in metres.
The local REV04 T01 velvet (Met 219394) and T05 white vine (470306)
supply the split fruit and leaf punches. The axial flame, side trees,
suspended blossoms and blue overhead garden are composed for this bed.
Run after refine.py. Recut F01 and D07 from source and retain the original collision volumes.
"""
import subprocess
from pathlib import Path
from math import pi, tau, sin, cos
import numpy as np
from PIL import Image
from models import out, design, norm, write_mesh
from joinery import pin, box, pieces

# Centre x, centre y, width, height in the local embroiderer's cartoon.
BACK=(459,482,894,938)
SKY=(1484,688,1086,1352)
SEAT=(459,1180,894,384)
VALANCE=(1018,1459,2008,116)
W,H=2048,1536

def textiles():
    a=[]
    put=a.append
    def open_group(x,y,r=0,sx=1,sy=None,opacity=1):
        put(f'<g transform="translate({x} {y}) rotate({r}) scale({sx} {sx if sy is None else sy})" opacity="{opacity}">')
    def close():put('</g>')
    def use(m,x,y,r=0,sx=1,sy=None):
        put(f'<use xlink:href="#{m}" transform="translate({x} {y}) rotate({r}) scale({sx} {sx if sy is None else sy})"/>')
    def path(d,c='none',s='none',w=1):
        put(f'<path d="{d}" fill="{c}" stroke="{s}" stroke-width="{w}"/>')
    def dot(x,y,r,c,s='none',w=1):
        put(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{s}" stroke-width="{w}"/>')
    def rect(w,h,c,s='none',thick=1):
        put(f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" fill="{c}" stroke="{s}" stroke-width="{thick}"/>')
    def stem(d,t=6):
        for c,w in [('#381f28',t+2.8),('#bc875c',t),('#f1d7a2',t*.32)]:
            path(d,'none',c,w)

    put(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W*1.5}" height="{H*1.5}" viewBox="0 0 {W} {H}" stroke-linecap="round" stroke-linejoin="round"><defs>')
    for name in ['T01','T05']:
        src=(design/'纹样'/(name+'.svg')).read_text('utf8')
        put(src.split('<defs>',1)[1].split('</defs>',1)[0])
    for key,colors in [('wine',('#a34249','#7d2335','#501427')),('stone',('#526c87','#354e70','#1f304e')),
                       ('sea',('#718882','#40605b','#213f45')),('honey',('#f1ddb0','#d0a16a','#916042'))]:
        put(f'<radialGradient id="{key}" r="69%"><stop stop-color="{colors[0]}"/><stop offset=".72" stop-color="{colors[1]}"/><stop offset="1" stop-color="{colors[2]}"/></radialGradient>')
    put('<g id="spark">')
    path('M0 -14 Q1 -1 8 0 Q1 1 0 14 Q-1 1 -8 0 Q-1 -1 0 -14','#d9b57a')
    dot(0,0,1.9,'#fff0cf')
    close()
    put('<g id="lily">')
    for i in range(5):
        open_group(0,0,i*72)
        path('M0 0 C-10 -7 -17 -22 -2 -24 L1 -29 C14 -25 11 -8 0 0Z','#e4cab0','#583d36',1.2)
        path('M0 0 L-4 -17 Q3 -7 3 -21Z','#b78877')
        close()
    dot(0,0,5.5,'#e8ba61','#713629',2.5)
    close()
    # A turn of the flowering stem, carrying buds on one side and fruit on the other.
    put('<g id="scroll">')
    stem('M0 0 C85 -29 162 -78 150 -160 C138 -236 36 -250 27 -176 C21 -130 77 -119 84 -154 Q89 -178 68 -179',5)
    path('M23 -9 Q130 -64 135 -120 Q106 -62 18 -12Z','#896144')
    for j,(x,y,r,sc) in enumerate([(11,-4,34,.74),(81,-43,97,.81),(128,-85,5,.76),(150,-164,42,.7),(115,-211,-55,.73),(43,-210,-74,.56),(35,-146,167,.51)]):
        use('T05a'+str([2,1,3,0,1,0,2][j]),x,y,r,sc)
    use('T05spray',116,-72,-30,1.2)
    use('lily',67,-176,14,.92)
    use('T05rosette',91,-49,13,.52)
    close()
    put('<g id="clover">')
    for r in [0,90,180,270]:
        open_group(0,0,r)
        path('M0 -2 C-5 -6 -10 -14 0 -19 C10 -14 5 -6 0 -2Z','#d6ad79','#774032',1.7)
        close()
    dot(0,0,3,'#f6deb4')
    close()
    put('<g id="flame">')
    # One white flame, as on D01. Deliberately no heraldic crown or royal cipher.
    path('M-5 104 C-86 78 -86 23 -60 -29 Q-59 9 -36 17 C-60 -52 18 -67 -7 -128 C39 -88 48 -46 30 -1 Q57 -19 56 -52 C108 19 64 91 -5 104Z','#f3e5c8','#a06c4b',4)
    path('M-1 97 Q-57 57 -53 19 Q-40 47 -22 44 C-42 -12 12 -23 10 -82 C38 -20 -2 0 18 37 Q48 28 56 -2 Q69 62 -1 97Z','#cfaa74')
    path('M-3 90 Q-35 60 -20 23 Q-21 50 -8 48 C-17 31 4 10 -2 -17 Q26 13 12 55 Q32 45 38 26 Q39 76 -3 90Z','#fff1cc')
    close()
    put('</defs>')

    def panel(spec,color):
        x,y,w,h=spec
        open_group(x,y)
        rect(w+10,h+10,color)
        # Narrow double selvedge, a field of woven rosettes and a mitred inner line.
        for margin,c,k in [(8,'#c4915e',4),(14,'#e8d2a4',1.8),(22,'#341e2b',6),
                           (25,'#a37651',2),(54,'#af8056',4),(60,'#efd7ab',1.7),(64,'#8b5139',1.5)]:
            rect(w-2*margin,h-2*margin,'none',c,k)
        for angle in range(0,360,90):
            span,depth=(w,h) if angle%180==0 else (h,w)
            put(f'<g transform="rotate({angle}) translate(0 {-depth/2+39})">')
            count=round((span-78)/52)
            for j in range(count):
                pos=(span-78)*(j/count-.5)
                if j:use('clover',pos,0,45 if j%2 else 0,.64)
                else:use('T05rosette',pos,0,0,.59)
                use('spark',pos+(span-78)/count/2,0,90,.86)
            close()

    panel(BACK,'url(#wine)')
    # The pointed orchard. Slack branches wrap around the flame, keeping the
    # quiet centre legible across the room and clear of both pale pillows.
    mand='M0 -314 C37 -244 179 -197 184 -34 C188 108 79 159 0 238 C-79 159 -188 108 -184 -34 C-179 -197 -37 -244 0 -314Z'
    path(mand,'url(#stone)','#3c1727',31)
    for c,k in [('#b37b52',22),('#70403d',14),('#dcc499',8),('#b37847',2)]:
        path(mand,'none',c,k)
    open_group(0,-3,0,.89,.916);path(mand,'none','#bd9a74',2.8);close()
    for s in [-1,1]:
        open_group(0,0,0,s,1)
        stem('M-24 316 C9 248 167 231 248 86 C386 -161 96 -223 51 -313 C4 -401 177 -415 161 -317 Q155 -286 126 -295',8)
        use('scroll',68,268,14,1.16)
        use('scroll',349,86,-14,-.76,.839)
        use('scroll',56,-345,108,.91,.99)
        stem('M264 42 C318 136 359 345 174 350 C53 353 60 233 131 241 C178 244 170 302 136 290',5)
        use('T05a2',273,106,60,1.07)
        use('T05a1',313,226,17,-.97,1.29)
        use('T05a3',243,337,-9,1.07)
        use('T01fruit',141,216,0,.432)
        use('T01fruit',277,-379,0,.87)
        use('T05rosette',124,-307,-7,.76)
        use('T05rosette',247,97,-18,.92)
        use('lily',324,-23,13,.73)
        use('T05spray',213,-246,-18,1.09)
        use('T05a0',10,213,27,.84)
        use('T05a2',76,160,54,.57)
        for x,y,k in [(68,-163,.49),(121,-83,.7),(134,-7,.6),(99,70,.74),(74,118,.45),(38,-165,.46)]:
            use('spark',x,y,0,k)
        close()
    for j in range(32):
        open_group(0,-25,j*11.25)
        length=126 if j%2==0 else 111
        path(f'M0 -87 Q-3 -93 0 {-length} Q3 -93 0 -87','#cba675')
        close()
    use('flame',0,-25,0,.78)
    use('spark',0,-197,0,1.38)
    use('T05rosette',0,-317,0,.99)
    use('T05rosette',0,247,0,1.18)
    use('T01fruit',0,236,0,.685)
    close()

    panel(SKY,'url(#stone)')
    # Closely spaced stars against the vault, a central silk rosette, and
    # four curling spandrels with a denser spray at each end of the long axis.
    rng=np.random.default_rng(1436)
    for _ in range(177):
        x,y=rng.uniform([-458,-590],[458,590])
        if x*x+y*y>331**2:
            use('spark',round(x),round(y),0,rng.uniform(.25,.56))
    for angle in (0,180):
        open_group(0,0,angle)
        for s in [-1,1]:
            open_group(0,0,0,s,1)
            use('scroll',411,-538,-164,1.10,1.15)
            use('scroll',424,-128,-31,-1.11,.98)
            use('scroll',6,-300,16,1.24,1.06)
            stem('M123 -574 Q212 -611 310 -546 Q385 -504 378 -406 Q377 -336 352 -281',4)
            use('T05a1',214,-566,83,1)
            use('T05a3',315,-551,143,.88)
            use('T05a2',404,-539,-69,1.02)
            use('lily',133,-577,0,.8)
            use('lily',380,-407,0,1.04)
            close()
        use('T01fruit',0,-609,0,.89)
        use('T05rosette',0,-336,0,.93)
        close()
    for rad,c,edge,w in [(324,'url(#sea)','#bd9062',7),(315,'none','#f2d9a5',2),(280,'url(#stone)','#bf8855',4),(264,'none','#b59467',2)]:
        dot(0,0,rad,c,edge,w)
    for j in range(24):
        open_group(0,0,j*15)
        use('T05rosette' if j%3==0 else 'clover',0,-298,0,.60 if j%3==0 else .80)
        use('spark',19,-297,80,.75)
        close()
    for j in range(8):
        open_group(0,0,45*j)
        path('M0 -53 Q-94 -170 0 -261 Q94 -170 0 -53Z','url(#wine)' if j%2==0 else 'url(#sea)','#d5b68a',3.5)
        for s in [-1,1]:
            open_group(0,0,0,s,1)
            path('M0 -61 C-7 -127 -44 -177 0 -253 Q-19 -171 0 -61','#ba9169')
            use('T05a'+str(2 if j%2 else 0),-7,-78,-13,.75,.98)
            close()
        use('lily',0,-177,0,1.02)
        use('spark',0,-224,0,.95)
        use('T05a0',76,-182,27,.73,.8)
        close()
    dot(0,0,76,'url(#wine)','#e7c393',5)
    use('T05rosette',0,0,0,1.91)
    close()

    panel(SEAT,'#cfaa7d')
    rect(832,330,'none','#794437',4)
    rect(818,311,'none','#856049',4)
    rect(746,242,'none','#a77c57',2)
    for s in [-1,1]:
        open_group(0,0,0,s,1,.77)
        use('scroll',344,47,-61,.602,.775)
        use('scroll',32,72,12,.69,.71)
        close()
    use('T05rosette',0,0,0,1.46)
    close()
    x,y,w,h=VALANCE
    open_group(x,y)
    rect(w+12,h+10,'url(#wine)')
    for s in [-1,1]:
        for k,c in [(49,'#be855a'),(42,'#e5bf94'),(38,'#58222e')]:
            path(f'M-1004 {s*k} h2008','none',c,2)
    for i in range(-7,8):
        open_group(i*133,0)
        use('T05rosette' if i%2 else 'lily',0,0,0,.85 if i%2 else 1.04)
        for s in [-1,1]:use('T05a'+str(2 if i%2 else 0),s*18,0,s*78,.47,.52)
        close()
    close()
    put('</svg>')
    node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    cmd="require(process.argv[1]+'/node_modules/sharp')(require('fs').readFileSync(0)).removeAlpha().raw().toBuffer().then(b=>process.stdout.write(b))"
    raw=subprocess.run([str(node/'bin/node.exe'),'-e',cmd,str(node)],input=''.join(a).encode(),stdout=subprocess.PIPE,check=True).stdout
    # Slightly uneven silk weft and matte pile instead of flat solid colour.
    rgb=np.frombuffer(raw,np.uint8).reshape(2304,3072,3).copy()
    yy,xx=np.indices((2304,3072),dtype=np.float32)
    weave=.025*np.cos(2.46*xx+.48*np.sin(1.3*yy))+.042*np.sin(2.91*yy+xx*.16)
    weave+=rng.normal(0,.025,weave.shape).astype(np.float32)
    for plane in np.moveaxis(rgb,2,0):
        v=plane.astype(np.float32)
        shade=.29*(np.roll(v,1,0)-np.roll(v,-1,0))+.13*(np.roll(v,1,1)-np.roll(v,-1,1))
        plane[:]=np.clip(v*(1+weave)+shade,0,255).astype(np.uint8)
    Image.fromarray(rgb).save(out/'BedArt.png',compress_level=1)


def surface(m,p,uv,front):
    """Continuous cloth tangents and shared normals through the pleats."""
    q=np.array(p)
    n=norm(np.cross(np.gradient(q,axis=1),np.gradient(q,axis=0)))
    indices=np.arange(q.shape[0]*q.shape[1]).reshape(q.shape[:2])
    row=indices[:-1,:-1].ravel()
    faces=np.vstack([row[:,None]+np.array(tri) for tri in
                     [(0,1,q.shape[1]),(1,q.shape[1]+1,q.shape[1])]])
    if np.dot(n.mean((0,1)),front)<0:
        n=-n
        faces=faces[:,::-1]
    pieces.append((m,q.reshape(-1,3),n.reshape(-1,3),uv.reshape(-1,2),faces))

def patch(spec,nu,nv,fn,facing):
    u,v=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(0,1,nv+1))
    x,y,w,h=spec
    uv=np.stack([(x+(u-.5)*w)/W,1-(y+(v-.5)*h)/H],-1)
    points=np.stack(fn(u,v),-1)
    surface('BedArt',points,uv,facing)
    return points

def seam(points,r,mat='silk',axis=(0,0,1),sides=6):
    """Piping on a curved cut edge. Tuck the ends under neighbouring trim."""
    p=np.array(points)
    t=norm(np.gradient(p,axis=0))
    a=norm(np.cross(t,axis))
    b=np.cross(t,a)
    angle=np.linspace(0,tau,sides+1)
    n=a[:,None]*np.cos(angle)[None,:,None]+b[:,None]*np.sin(angle)[None,:,None]
    v=p[:,None]+r*n
    uv=np.stack(np.meshgrid(np.linspace(0,.07,sides+1),np.linspace(0,1,len(p))),-1)
    i=np.arange(len(p)*(sides+1)).reshape(-1,sides+1)[:-1,:-1].ravel()
    f=np.vstack([i[:,None]+np.array(tri) for tri in [(0,1,sides+1),(1,sides+2,sides+1)]])
    pieces.append((mat,v.reshape(-1,3),n.reshape(-1,3),uv.reshape(-1,2),f))

def borders(p,normal,radius,mat):
    for edge in (p[0],p[-1],p[:,0],p[:,-1]):
        seam(edge,radius,mat,normal)

def bob(x,y,z,length):
    from passement import knot
    knot(pieces,x,y,z,length,dense=length>.068)


def roof():
    # The padded lining is sewn to the inner four beam faces. Keep a shallow
    # sag and short tension folds rather than a slack bowed triangle.
    def canopy(u,v):
        x=(u-.5)*2.034
        z=1.339-2.638*v
        hang=np.sin(pi*u)*np.sin(pi*v)
        tension=np.sin(39*u+9*v)+np.sin(37*v-6*u)
        y=2.889-.044*hang+.008*tension*hang*(1-hang)
        return x,y,z
    cloth=patch(SKY,40,48,canopy,[0,-1,0])
    from bedvelvet import face_back
    face_back(pieces,cloth,[0,-1,0],'indigo',.005,'indigo')
    borders(cloth,[0,-1,0],.009,'silk')
    assert abs(cloth[:,:,0]).max()>=1.015 and cloth[:,:,2].min()<=-1.296
    assert cloth[:,:,2].max()>=1.335 and 2.83<cloth[:,:,1].min()<2.917
    # A twin walnut and pale pear reveal binds all four edges into the beams.
    for s in [-1,1]:
        for m,x,y,r in [('walnut',1.010,2.867,.014),('pear',1.004,2.857,.005)]:
            pin(m,(x*s,y,-1.301),(x*s,y,1.341),r,10)
        for y,r,m in [(2.866,.014,'walnut'),(2.853,.005,'pear')]:
            z=(-1.289 if s<0 else 1.329)
            pin(m,(-1.021,y,z),(1.021,y,z),r,10)

def dorsal():
    # A narrow dorsal in front of the original pleated lining. The top is
    # furled over a rod suspended from the timber rail behind the two pillows.
    def panel(u,v):
        x=(u-.5)*1.684
        t=np.sin(u*10*pi+v*1.9)+.47*np.sin(u*18*pi-v*.83)
        z=1.214+.016*t*(.42+.56*v)+.003*np.sin(18*v+u*16)
        y=2.791-1.791*v-.009*(np.sin(u*6*pi)**2)*v
        return x,y,z
    cloth=patch(BACK,76,32,panel,[0,0,-1])
    from bedvelvet import face_back
    face_back(pieces,cloth,[0,0,-1],'velvet',.0047)
    borders(cloth,[0,0,-1],.0063,'piping')
    assert cloth[:,:,2].min()>1.182 and cloth[:,:,2].max()<1.245
    assert cloth[:,:,1].min()>.978
    for s in [-1,1]:
        x=.835*s
        box('walnut',x,2.858,1.272,.045,.067,.152)
        pin('bronze',(x,2.80,1.214),(x,2.866,1.214),.011)
        pin('pear',(.861*s,2.807,1.214),(.886*s,2.807,1.214),.030,12,.018)
    pin('walnut',(-.872,2.807,1.214),(.872,2.807,1.214),.019,12)
    for j in np.linspace(1,75,13).astype(int):
        x,y,z=cloth[0,j]
        # Bronze mounting loops are sheathed in strips of wine velvet.
        pin('wine',(x-.016,2.807,1.214),(x+.016,2.807,1.214),.024,10)
        assert np.hypot(y-2.807,z-1.214)<.024
    for j in range(0,77,4):
        x,y,z=cloth[-1,j]
        bob(x,y+.004,z,.051 if j%8 else .074)

def pelmet():
    """One embroidered, turned and faced valance on an independent top
    staff. A plain drop runs between the straight heading and the curved
    flower band, continuous even at the bottom of the central scallop."""
    from bedvelvet import _grid
    us=np.linspace(0,1,181)
    x=2.052*(us-.5)
    swag=np.sin(3*pi*us)**2
    crease=np.sin(36*pi*us+.44*np.cos(9*us))+.35*np.sin(71*pi*us)
    def line(y,z):
        return np.column_stack([x,y+0*x,z+0*x])
    # The doubled casing runs over the 11 mm outer stave. Its inside is
    # 12.4 mm off axis, and the wooden lower staff retains the front drape.
    a=np.linspace(pi,0,19)
    wrap=[line(2.888,-1.4566)]
    for t in a:
        wrap.append(line(2.918+.0134*np.sin(t),-1.470-.0134*np.cos(t)))
    wrap.append(line(2.905,-1.4834))
    for t in (.13,.36,.68,.88,1.):
        drop=.022+.064*swag+.005*np.sin(9*pi*us)
        wrap.append(line(2.905-t*drop,-1.4834-t*(.013*swag+.005*crease)))
    wrap=np.array(wrap)
    v,u=np.meshgrid(np.linspace(0,1,10),us,indexing='ij')
    drape=.122+.013*swag+.003*np.sin(29*u)
    front=np.stack([x+0*v,wrap[-1,:,1]-drape*v,wrap[-1,:,2]-.008*v-
                    .004*np.sin(v*pi)*(1+np.sin(22*u))+.003*v*crease],-1)
    assert front[:,:,2].max() < -1.472 and front[:,:,1].min() > 2.665
    x0,y0,w,h=VALANCE
    atlas=np.stack([(x0+(u-.5)*w)/W,1-(y0+(v-.5)*h)/H],-1)
    _grid(pieces,front,'BedArt',atlas)
    _grid(pieces,wrap,'wine')
    # Closed hem, selvages and second face. Across the curved fold the
    # thickness follows the normal of the fabric, not a constant depth.
    cut=np.concatenate([wrap[:-1],front])
    grad=norm(np.gradient(cut,axis=0))
    pad=np.linspace(.00185,.0056,len(cut)-19)
    allowance=np.r_[np.full(19,.00185),pad]
    back=cut+np.stack([0*grad[...,0],grad[...,2],-grad[...,1]],-1)*allowance[:,None,None]
    _grid(pieces,back,'velvet',flip=True)
    for end in (0,-1):
        _grid(pieces,np.stack([cut[:,end],back[:,end]]),'wine',flip=end==0)
        _grid(pieces,np.stack([cut[end],back[end]]),'wine',flip=end==-1)
    for curve,r,dye in ((front[0],.0038,'silk'),(front[-1],.0042,'piping'),
                        (wrap[-6],.0022,'silk')):
        seam(curve,r,dye,[0,1,0],8)
    for side in (0,-1):
        seam(front[:,side],.0029,'silk')
    for j in range(1,181,5):
        p=front[-1,j]
        a=j/180
        length=.059+.008*np.sin(7.1*j)+.008*np.cos(27*a)+.049*swag[j]**10
        bob(p[0],p[1]+.0019,p[2],length)


def cassone():
    # Fit a thin damask slip to the *actual* F02 cushion instead of drawing
    # a rectangle through it. Its edge braid turns down into the cushion.
    from seat import envelopes
    from scipy.ndimage import map_coordinates
    plane=np.array([[-.501,.52,-.216],[.501,.52,-.216],[.501,.52,.216],[-.501,.52,.216]])
    origin,step,gap=envelopes({},dict(key='F02'),.475,.50,290,(plane,np.array([[0,1,2],[2,3,0]])))
    assert np.isfinite(gap[1:-1,1:-1]).all()
    def cover(u,v):
        x,z=.986*(u-.5),.418*(.5-v)
        ij=np.stack([(x-origin[0])/step,(z-origin[1])/step])
        support=.52-map_coordinates(gap,ij,order=1)
        return x,support+.003+.0017*np.sin(pi*v)*np.sin(pi*u),z-1.76
    cloth=patch(SEAT,48,24,cover,[0,1,0])
    assert cloth[:,:,1].min()>.490 and cloth[:,:,1].max()<.502
    from bedvelvet import face_back
    face_back(pieces,cloth,[0,1,0],'camel',.0032,'camel')
    borders(cloth,[0,1,0],.004,'piping')
    for sign in [-1,1]:
        x=sign*.511
        # Cast stiles outside the inlaid city. Carrying handles hang from
        # two forged pins on each end and stay within the lid overhang.
        for y in [.150,.358]:
            pin('bronze',(x,y,-2.000),(x,y,-2.010),.019,12,.022)
            pin('brass',(x,y,-2.010),(x,y,-2.016),.010,8,.006)
        box('umber',x,.254,-2.003,.013,.187,.004)
        for end in [-1,1]:
            z=-1.76+.095*end
            pin('bronze',(.531*sign,.301,z),(.544*sign,.301,z),.028,12,.022)
            pin('brass',(.543*sign,.301,z),(.554*sign,.301,z),.010)
        theta=np.linspace(0,pi,20)
        path=np.stack([sign*(.55+.002*np.sin(theta)),.301-.082*np.sin(theta),-1.76+.095*np.cos(theta)],-1)
        seam(path,.006,'bronze',[1,0,0],8)
    # Twin fillets meet the carved feet but avoid the perspective picture.
    for y in (.097,.418):
        pin('pear',(-.544,y,-2.018 if y<.1 else -2.024),(.544,y,-2.018 if y<.1 else -2.024),.0045,8)

def back_rail():
    """Scalloped spalliera under the rear hanging, housed between the posts.
    The rising rail is a closed solid with an eased cap, not a board sticking
    up behind the canopy. The darker lower rail continues the side moulding.
    """
    from bedding import cloth_surface
    x=np.linspace(-.997,.997,101)
    # Rise slightly over the central flower, then return into the two posts.
    h=.892+.144*np.exp(-(x/.385)**2)+.064*(x/.997)**6
    h+=.019*np.exp(-((abs(x)-.533)/.135)**2)
    y0=.488+0*x
    def line(y,z):return np.stack([x,y,z+0*x],-1)
    profile=[line(y0,1.312),line(y0,1.406),line(h-.017,1.406),
             line(h,1.395),line(h,1.324),line(h-.017,1.312)]
    from shell import face
    for j,direction in enumerate([(0,-1,0),(0,0,1),(0,1,1),(0,1,0),(0,1,-1),(0,0,-1)]):
        cloth_surface('walnut',np.stack([profile[j],profile[(j+1)%6]]),direction)
    for i,sign in [(0,-1),(-1,1)]:
        p=np.array([q[i] for q in profile])
        face('walnut',p,(sign,0,0),p[:,1:3])
    for dim,z,r,m in [(.016,1.405,.014,'umber'),(.039,1.405,.007,'pear'),(.062,1.406,.008,'walnut'),(.081,1.406,.0035,'pear')]:
        seam(line(h-dim,z),r,m,(0,0,1),8)
    for y,r,m in [(.534,.025,'umber'),(.562,.007,'pear'),(.575,.009,'walnut')]:
        pin(m,(-.989,y,1.409),(.989,y,1.409),r,12)
    for sign in [-1,1]:
        for end in [.276,.889]:
            box('umber',end*sign,.686,1.407,.029,.220,.014)
            box('pear',end*sign,.687,1.416,.008,.220,.005)
        for y in [.606,.777]:
            box('umber',sign*.582,y,1.408,.576,.017,.012)
            box('pear',sign*.582,y,1.416,.576,.005,.005)
        # Bent shoots and divided blades fitted between the two stiles.
        w=np.linspace(.302,.862,49)
        z=1.409+np.zeros_like(w)
        seam(np.stack([sign*w,.690+.032*np.sin(4*pi*(w-.302)/.56),z],-1),.0055,'pear')
        for j in range(7):
            t=.321+.071*j
            s=1 if j%2 else -1
            u,v=np.meshgrid(np.linspace(-1,1,5),np.linspace(0,1,10))
            xq=sign*(t+.068*v-.016*u*(.015+np.sin(pi*v)))
            yq=.690+.032*np.sin(4*pi*(t-.302)/.56)
            yq=yq+s*(.043*v+.012*(u+.6)*(.015+np.sin(v*pi)))
            zq=1.405+.008*(1-u*u)*np.sin(pi*v)
            surface('pear',np.stack([xq,yq,zq],-1),np.stack([u*.022,v*.069],-1),[0,0,1])
    for j in range(8):
        a=tau*j/8
        u,v=np.meshgrid(np.linspace(-1,1,5),np.linspace(0,1,9))
        theta=a+u*(.025+.248*np.sin(pi*v))+.167*np.sin(pi*v)
        r=.033+(.141 if j%2==0 else .098)*v
        q=np.stack([r*np.cos(theta),.756+r*np.sin(theta),1.405+.012*(1-u*u)*np.sin(v*pi)],-1)
        surface('pear' if j%2 else 'walnut',q,np.stack([u*.038,v*.162],-1),[0,0,1])
    pin('umber',(0,.756,1.404),(0,.756,1.431),.045,16,.038)
    pin('pear',(0,.756,1.427),(0,.756,1.439),.029,12,.018)

def build():
    assert not pieces, 'Finish the previous mesh before generating the tester'
    from bedding import recut
    from passement import floss
    floss()
    recut()
    roof()
    dorsal()
    pelmet()
    cassone()
    back_rail()
    for material,v,n,uv,t in pieces:
        p=v[np.asarray(t)]
        area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
        assert area.min()>1e-10 and np.linalg.norm(n,axis=-1).min()>.99,material
    write_mesh('BedArt',pieces)
    pieces.clear()
    if not (out/"BedArt.png").is_file(): textiles()

def place_items(place):
    place('BedArt',(0,.338,4.35))

if __name__=='__main__':
    build()

