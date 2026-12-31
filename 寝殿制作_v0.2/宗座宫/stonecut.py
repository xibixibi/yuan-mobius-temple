"""R01. Keep the existing wall plinth and recut the eight leaf capitals. Fit new turned
base profiles, jambs, arch and lamp mouldings without editing the source FBX.
The two Blender binary FBX inputs store geometry in metres, reflected in X.
"""
from math import *
from models import norm,base,Rotation
from shell import quad,box,face,pieces,write
from carving import pin,cord
import scipy.sparse as sp
from pathlib import Path
import struct,zlib,numpy as np
def data(path,names):
 raw=Path(path).read_bytes()
 big=struct.unpack_from('<I',raw,23)[0]>=7500
 sz=25 if big else 13
 def nodes(p,end):
  while p<end-sz:
   e,n,l,s=struct.unpack_from('<QQQB' if big else '<IIIB',raw,p)
   if not e:return
   p+=sz
   key=raw[p:p+s].decode()
   p+=s
   yield key,p,l,p+l,e
   p=e
 def arr(p):
  k=chr(raw[p]);cnt,enc,s=struct.unpack_from('<III',raw,p+1)
  d=raw[p+13:p+13+s]
  if enc:d=zlib.decompress(d)
  return np.frombuffer(d,{'f':'<f4','d':'<f8','i':'<i4','l':'<i8'}[k])
 for key,_,_,a,b in nodes(27,len(raw)):
  if key!='Objects':continue
  for kind,p,l,c,d in nodes(a,b):
   if kind!='Geometry':continue
   title=raw[p+14:p+l].split(b'\x00')[0].decode(errors='replace')
   if not any(k in title for k in names):continue
   tex={}
   for k,u,_,i,j in nodes(c,d):
    if k in ('Vertices','PolygonVertexIndex'):tex[k]=arr(u)
    if k in ['LayerElementMaterial','LayerElementNormal']:
     for lbl,q,_,_,_ in nodes(i,j):
      if lbl in ['Materials','Normals']:tex[lbl]=arr(q)
   yield title,tex

def blocks(file,key):
    t=next(v for name,v in data(base/'寝殿制作_v0.2/U/Assets'/file,[key]) if name==key)
    verts=t['Vertices'].reshape(-1,3)*[-1.,1,1]-[0,13,-8.5]
    raw=t['PolygonVertexIndex']
    stop=np.flatnonzero(raw<0)
    idx=np.where(raw<0,~raw,raw)
    nxt=np.roll(idx,-1)
    nxt[stop]=idx[np.r_[0,stop[:-1]+1]]
    _,ids=sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(idx)),(idx,nxt)),shape=(len(verts),len(verts))),directed=False)
    edges=np.r_[0,stop+1]
    for j in np.unique(ids):
        select=ids==j
        remap=np.cumsum(select)-1
        yield verts[select],[remap[idx[edges[k]:edges[k+1]]][::-1] for k in np.flatnonzero(select[idx[stop]])]

def retain(v,faces,mat):
    # Preserve sharp arrises. Average corner normals only across shallow bends.
    tri=np.array([(poly[0],a,b) for poly in faces for a,b in zip(poly[1:-1],poly[2:])])
    pt=v[tri]
    n=np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0])
    valid=np.linalg.norm(n,axis=1)>1.e-10
    tri,n=tri[valid],norm(n[valid])
    groups={}
    for i,inds in enumerate(tri):
        for j in inds:groups.setdefault(j,[]).append(i)
    ns=np.empty((len(tri),3,3))
    for key,inds in groups.items():
        nv=n[inds]
        weighted=norm((nv@nv.T>.795)@nv)
        for i,no in zip(inds,weighted):
            ns[i,np.argmax(tri[i]==key)]=no
    v=v[tri].reshape(-1,3)
    pieces.append((mat,v,ns.reshape(-1,3),v[:,:2],np.arange(len(v)).reshape(-1,3)))

def lathe(x,z,profile,mat='stone',slices=96):
    t=np.linspace(0,2*pi,slices+1)
    cs,sn=np.cos(t),np.sin(t)
    for i,((h,r),(y,s)) in enumerate(zip(profile,profile[1:])):
        def direction(i):
            a,b=profile[i];c,d=profile[i+1]
            return norm(np.array([c-a,b-d]))
        slope=direction(i)
        vs=[];ns=[];uv=[]
        for ht,rad,adj in [(h,r,i-1),(y,s,i+1)]:
            v=slope
            if 0<=adj<len(profile)-1 and np.dot(direction(adj),slope)>.75:
                v=norm(direction(adj)+slope)
            vs.extend(np.stack([x+rad*cs,ht+0*cs,z+rad*sn],1))
            ns.extend(np.stack([v[0]*cs,v[1]+0*cs,v[0]*sn],1))
            uv.extend(np.stack([t*rad,ht+0*cs],1))
        idx=np.arange(slices)[:,None]
        tri=np.vstack([idx+[0,slices+1,1],idx+[1,slices+1,slices+2]])
        pieces.append((mat,np.array(vs),np.array(ns),np.array(uv),tri))

def stonework():
    env='Environment/Models/Env03.fbx'
    for v,f in blocks(env,'R01_S_OpenPlinthAndBases'):
        if np.ptp(v[:,0])>10:retain(v,f,'stone')
    write('Springers')
    # Deep torus, scotia, two fillets and a broad upper bed. A continuous
    # stone surface replaces the projecting arrow-like ornaments on the toe.
    lathe(0,0,[(0,.323),(.062,.323),(.071,.321),(.093,.303),(.098,.302),
        (.107,.302),(.109,.292),(.133,.292),(.144,.289),(.158,.278),(.167,.254),
        (.177,.254),(.178,.273),(.184,.286),(.196,.296),(.211,.3),(.226,.298),
        (.241,.289),(.251,.275),(.256,.252),(.259,.241),(.274,.241),(.277,.232),
        (.291,.222),(.307,.218),(.327,.218),(.343,.221),(.357,.226),(.370,.24),
        (.378,.254),(.383,.271),(.394,.271),(.396,.26),(.416,.26),(.418,.279),
        (.437,.288),(.455,.288),(.469,.28),(.481,.263),(.49,.26),(.512,.26),
        (.515,.271),(.527,.271),(.53,.269),(.533,.265),(.534,.251),(.534,.115)],'stone',128)
    lathe(0,0,[(.508,.186),(.57,.184),(2.04,.175),(4.1,.17),(5.31,.183)],'limestone',72)
    for x,z,r in [(-.158,-.045,.093),(.158,-.045,.093),(0,-.12,.081)]:
        lathe(x,z,[(.523,r*1.07),(.551,r*1.07),(.561,r*1.085),(.574,r*1.073),(.582,r*1.032),
          (.595,r),(2.04,r*.955),(4.1,r*.94),(5.172,r)],'limestone',48)
    from capital import crown
    crown()
    write('AtticBase')

def lamp():
    from atelier import shrine
    shrine()


def portal():
    # Origins at the hinge line. +Z looks into the bedchamber. The jamb
    # recess, solid oak lunette and wall infill continue through the reveal.
    Y=2.40
    def arc(w,H,t):
        a=acos(.29/(w+.29))
        x=(w+.29)*cos(t*a)-.29
        y=Y+(H-Y)*sin(t*a)/sin(a)
        # Ease the meeting arris of the two outer voussoirs. Preserve
        # the clear radius of the wooden lunette and the door stops.
        if H>3.41 and H<3.9:
            slope=(H-Y)*cos(a)/((w+.29)*sin(a)**2)
            width=min(.146,(H-3.41)*2)
            y-=.5*slope*width*max(0,1-x/width)**2
        return x,y
    def section(w,H,z,side,front):
        pts=[(w,0)]
        pts.extend(arc(w,H,t) for t in np.r_[np.linspace(0,.90,46),np.linspace(.91,1,10)])
        return np.array([(side*x,y,z*front) for x,y in pts])
    def strip(p,q,m,forward):
        # The ruled faces are shared along the arc, sharp across the fillets.
        n=norm(np.cross(np.gradient(p,axis=0),q-p))
        if np.dot(n[1],forward)<0:n=-n
        for i in range(len(p)-1):
            quad(m,[p[i],p[i+1],q[i+1],q[i]],[n[i],n[i+1],n[i+1],n[i]])
    for side in (-1,1):
        left=section(1.031,3.40,-.37,side,1)
        right=section(1.031,3.40,.37,side,1)
        strip(left,right,'ArtBayAlabaster',[-side,0,0])
        # A recessed wood stop immediately behind the hinge. Its inner edge
        # must clear the leaf's back corner through the full 82.5 degree swing.
        box('umber',side*1.031,1.299,0,.016,2.598,.111)
        for faceDir in [-1,1]:
            profiles=[(1.031,3.4,.370,'stone'),(1.039,3.410,.393,'stone'),
               (1.054,3.423,.405,'ArtBayAlabaster'),(1.067,3.437,.408,'ArtBayAlabaster'),
               (1.083,3.451,.405,'ArtBayAlabaster'),(1.099,3.463,.394,'ArtBayAlabaster'),
               (1.108,3.472,.377,'ArtBayAlabaster'),(1.115,3.478,.377,'stone'),
               (1.118,3.481,.391,'stone'),(1.148,3.505,.391,'ArtBayVerde'),
               (1.154,3.509,.404,'stone'),(1.177,3.527,.41,'stone'),
               (1.221,3.561,.438,'ArtBayAlabaster'),(1.243,3.578,.448,'ArtBayAlabaster'),
               (1.267,3.595,.451,'ArtBayAlabaster'),(1.292,3.613,.449,'ArtBayAlabaster'),
               (1.305,3.622,.441,'ArtBayAlabaster'),(1.314,3.63,.429,'ArtBayAlabaster'),
               (1.331,3.642,.429,'limestone'),(1.346,3.653,.42,'limestone')]
            last=section(*profiles[0][:3],side,faceDir)
            for w,h,z,m in profiles[1:]:
                p=section(w,h,z,side,faceDir)
                strip(last,p,m,[0,0,faceDir])
                last=p
            inset=section(1.346,3.653,.08,side,faceDir)
            extra=section(1.401,3.944,.08,side,faceDir)
            # Follow the existing cylindrical ashlar reveal. Set behind the
            # arris by 1 mm to avoid duplicate surfaces on the uncut blocks.
            if faceDir>0:
                for edge in (inset,extra):
                    edge[:,2]=7.54-np.sqrt(7.501**2-edge[:,0]**2)
            strip(last,inset,'stone',[side,0,0])
            strip(inset[1:],extra[1:],'PortalCourse' if faceDir>0 else 'stone',[0,0,faceDir])
            # Finish the jamb below the stringcourse.
            for h,H,w,z,m in [(0,.147,.363,.473,'stone'),(.147,.167,.355,.469,'stone'),
                (.167,.197,.336,.462,'ArtBayAlabaster'),(.197,.21,.321,.456,'limestone'),
                (.21,.349,.316,.453,'limestone'),(.349,.375,.329,.466,'stone')]:
                box(m,side*1.191,(h+H)*.5,faceDir*(z+.045)*.5,w,H-h,z-.045)
    from lunette import ogive
    ogive()
    write('SouthPortal')

def install(place,polar,solid):
    for name in ('Springers','NicheTrim'):
        place(name,fix=name=='Springers')
    for a in np.arange(22.5,360,45):
        place('AtticBase',polar(a,7.376,0),a,fix=True)
    place('SouthPortal',(0,0,-7.54),fix=True)
    for letter,sign in [('L',-1),('R',1)]:
        place('Porta'+letter,(sign*.98,.034,-7.54),fix=True,tag='Portal'+letter)
        solid('Reveal',(sign*1.191,.012,-7.54),0,[.318,2.46,.891],fix=True)

if __name__=='__main__':
    stonework()
    lamp()
    portal()
