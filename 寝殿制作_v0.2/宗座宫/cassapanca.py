"""Curved cassapanca. Measured stations are arc metres at R=6.18.
Veneer occupies the field of a rebated panel, not another surface above it.
A routed moulding is mitred at four common arrises. Similar stepped feet &
fillets in the R01 reference set, Met 193335. See also the bench, Met 470304.
"""
from math import pi,tau
import numpy as np
from bedvelvet import _grid
from joinery import pieces
from seatcloth import pad
from models import read,out,norm
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter

def arc(s,y,r):
    a=np.asarray(s)/6.18
    return np.stack(np.broadcast_arrays(r*np.sin(a),y,r*np.cos(a)-6.485),-1)

def timber(q,dye='walnut',flip=False,phase=.04):
    # Grain fibres follow the long cut; U>=16 is the existing hand-cut UV flag.
    w=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=1),axis=2).mean(0))]
    h=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=2).mean(1))]
    uv=np.stack(np.meshgrid(16.+w*.76,h*1.29+phase),-1)
    _grid(pieces,q,dye,uv,flip)

def plinth():
    # A continuous turned shoe with a scotia cut into the upper half.
    level,inset=np.array([(0,.004),(.004,.0008),(.007,.0),(.018,.0),
                          (.020,.0007),(.023,.003),(.026,.009),(.027,.011),
                          (.029,.012),(.032,.012),(.033,.014),(.035,.019),
                          (.041,.022),(.048,.022),(.052,.021),(.056,.019),
                          (.058,.014),(.060,.008),(.062,.006),(.064,.0055),
                          (.067,.006),(.070,.008),(.072,.012)]).T[:,:,None]
    x=1.511-inset;front=6.145+inset;back=7.0067-inset
    line=np.linspace(-1.,1.,89)[None,:]
    rr=front+(back-front)*np.linspace(0,1,5)[None,:]
    dye=np.full((len(level)-1,1),'umber',dtype='<U12')
    dye[7:10]='walnut';dye[11:16]='walnut'
    for s in [-1,1]:
        timber(arc(x*s,level,rr),dye,s>0)
        timber(arc(x*line,level,front if s<0 else back),dye,s<0)
    for j in [0,-1]:
        timber(arc(x[j]*line,level[j],rr[j][:,None]),'umber',j<0)

def front_panel(l,r,j):
    # Frame turns directly into a fillet of pear and a concave bead,
    # then a stopped shoulder against the inlaid field. No free mouldings.
    h,H=.072,.333
    inset,rad=np.array([(0,6.165),(.002,6.163),(.005,6.162),(.018,6.162),
                        (.020,6.163),(.021,6.1655),(.023,6.166),(.025,6.164),
                        (.028,6.164),(.029,6.165),(.030,6.168),(.032,6.1715),
                        (.035,6.1745),(.039,6.176),(.040,6.176),
                        (.042,6.175),(.044,6.175),(.0455,6.1765),(.046,6.179)]).T[:,:,None]
    m=np.full((len(rad)-1,1),'walnut',dtype='<U12')
    m[4:7]='umber';m[7]='pear';m[8:11]='umber';m[14:17]='umber'
    u,v=np.meshgrid(np.linspace(0,1,29),np.linspace(0,1,4))
    width=r-l-inset*2;height=H-h-inset*2
    a=l+inset+width*u[0]
    b=h+inset+height*v[:,0]
    for edge in [0,-1]:
        timber(arc(a,b[:,edge,None],rad),m,edge==0,.3*j+.41*edge)
        timber(arc(a[:,edge,None],b,rad),m,edge!=0,.42*j+.24*edge)
        # Full-depth rails and a closed back to the carcass.
        rr=np.array([rad[0,0],6.213])[:,None]
        timber(arc(a[0],b[0,edge],rr),'walnut',edge!=0)
        timber(arc(a[0,edge],b[0],rr),'walnut',edge==0)
    timber(arc(a[0],b[0,:,None],6.213),'walnut')
    _grid(pieces,arc(a[-1],b[-1,:,None],rad[-1]),'BenchVeneer',
          np.stack([.002+.996*u,1-(j+.994-.988*v)/3],2),flip=True)

def stud(x,y):
    # Domed heads of the pins through the divider tenons. A turned shoulder
    # reaches into the wood. Centre grid ends with a single fan, no pinholes.
    a=np.linspace(0,tau,25)[None,:]
    r,z=np.array([(.0072,.002),(.0072,-.0006),(.0069,-.0012),(.006,-.0015),
                  (.0055,-.0023),(.0042,-.0031),(.0025,-.0036),(.0006,-.0038)]).T[:,:,None]
    q=arc(x+r*np.cos(a),y+r*np.sin(a),6.161+z)
    _grid(pieces,q,'bronze',flip=True,loop=True)
    center=arc(x,y,6.161+z[-1,0])
    ps=np.vstack([center,q[-1]])
    nn=np.tile([-np.sin(x/6.18),0,-np.cos(x/6.18)],(len(ps),1))
    i=np.arange(1,25)
    pieces.append(('bronze',ps,nn,ps[:,:2],np.stack([0*i,i+1,i],-1)))

def cassapanca():
    # Keep original hinged lids, partitions, stave back and its cap.
    pieces.extend(row for i,row in enumerate(read('F13')) if i==3 or i>=5)
    plinth()
    for j,(l,r) in enumerate([(-1.446,-.5071),(-.4543,.4543),(.5071,1.446)]):
        front_panel(l,r,j)
    for x in [-1.4724,-.4807,.4807,1.4724]:
        for y in [.102,.303]:
            stud(x,y)
    pad('F13')

def _cutwork(j,W=2048,H=512):
    # Full-size cartoon. Shape boundaries are cuts between veneers. Darkening
    # along one cut simulates sand shading before the wood is glued down.
    s=2
    plate=Image.new('L',(W*s,H*s),2)
    D=ImageDraw.Draw(plate)
    def paint(x,y,k):
        D.polygon(list(zip((np.asarray(x)*W*s/850).astype(int),
                           (np.asarray(y)*H*s/169).astype(int))),fill=k)
    def rect(x,y,k):
        paint([x,850-x,850-x,x],[y,y,169-y,169-y],k)
    def circle(x,y,r,k):
        t=np.linspace(0,tau,121)
        paint(x+r*np.cos(t),y+r*np.sin(t),k)
    for b,k in [(2,0),(3.4,6),(5,1),(6,2),(8,0),(9.6,3)]:
        rect(b,b,k)
    def blade(x,y,a,l,w,dye,turn=0):
        t=np.linspace(0,1,37)
        d=.71*np.sin(pi*t)**.85+.33*np.sin(pi*t)**1.58
        def half(k,from_,to_):
            p=np.r_[l*t,l*t[::-1]]
            h=np.r_[d*w*from_+turn*t*t,(d*w*to_+turn*t*t)[::-1]]
            paint(x+p*np.cos(a)-h*np.sin(a),y+p*np.sin(a)+h*np.cos(a),k)
        half(dye,0.,.85);half(dye-1,0.,-1.)
        half(dye+1,-.071,.052)
    # Bookmatched pale and dark veneers at each end of a bound strap.
    for hand in [1,-1]:
        cx=425-hand*342;cy=84.5
        for r,k in [(49,0),(47,5),(44,1),(42,0),(34,4),(32,2),(30,1)]:
            circle(cx,cy,r,k)
        for i,a in enumerate(np.linspace(0,tau,16,endpoint=False)):
            x=cx+37.8*np.cos(a);y=cy+37.8*np.sin(a)
            blade(x,y,a+.91,5.55,2.04,5 if i%2 else 10,2)
        for i,a in enumerate(np.linspace(0,tau,(8,10,8)[j],endpoint=False)):
            blade(cx,cy,a,28.8,7.2,6 if i%2 else 5,1.25)
        for r,k in [(8,0),(6,7),(4,11),(2,5)]:
            circle(cx,cy,r,k)
        # Rams' horns, leaves and tapered stalks drawn into the spandrels.
        for sy in [1,-1]:
            for x0 in (22,132):
                x=425-hand*(425-x0);y=84.5-63*sy
                axis=0 if x0==22 else pi
                if hand<0:axis=pi-axis
                blade(x,y,axis,47,4.,5,-2.5)
                blade(x,y,axis,20,5.,10,sy*hand*20*(1 if x0==22 else -1))
                blade(x,y,sy*pi/2,26,3.,6,3.4)
    def stripe(x,y,w,k):
        dx=np.gradient(x);dy=np.gradient(y)
        d=np.sqrt(dx*dx+dy*dy)
        along=w/np.maximum(1.e-8,d)
        paint(np.r_[x+dy*along,(x-dy*along)[::-1]],np.r_[y-dx*along,(y+dx*along)[::-1]],k)
    # The two crossings share a single depth. Veneer colour alternates at
    # the overpass. Filets keep the over/under legible past the first mip.
    def braid(t):
        x=425+276*np.cos(t);y=84.5+57.8*np.sin(2*t)
        for r,k in [(9.5,0),(8.,6),(6.9,1),(5.55,4),(3.68,5),(2.56,4),(.8,7)]:
            stripe(x,y,r*(1+.073*np.cos(4*t)),k)
    braid(np.linspace(0,tau,701))
    braid(np.linspace(pi*.42,pi*.58,110))
    for side in [-1,1]:
        x0=425+side*183
        # An asymmetrical bouquet of laurel sprigs belongs to each loop.
        for sign in [1,-1]:
            t=np.linspace(0,1,99)
            x=425+side*(87+127*t+13*np.sin(t*3))
            y=84.5+sign*(27*np.sin(2.85*t)*t**.58)
            stripe(x,y,(1.-.72*t)*1.9,10)
            for i in [13,37,66,84]:
                a=np.arctan2(y[i+1]-y[i],x[i+1]-x[i])
                blade(x[i],y[i],a+side*sign*(.25+.06*j),26 if i<63 else 17,4.8,10,
                      side*sign*(7 if i<63 else 3))
            blade(425+side*127,84.5,0 if side>0 else pi,43,6.,6,sign*side*12)
            blade(425+side*253,84.5,pi if side>0 else 0,38,7.,5,sign*side*7.)
        for i,a in enumerate(np.linspace(0,tau,(6,8,6)[j],endpoint=False)):
            blade(x0,84.5,a,17,5.,6 if i%2 else 5,1.7)
        for r,k in [(6,1),(4,7),(2,11)]:circle(x0,84.5,r,k)
    # Walnut, plum, pear, box and tint-dyed sycamore. Each face has its own
    # grain cut. Side panels are paired, with distinct grain and sand shadows.
    palette=np.array([[38,25,22],[59,38,32],[78,47,38],[91,55,40],[125,76,48],
                      [145,95,62],[178,133,87],[203,169,121],[210,184,144],
                      [83,74,49],[109,99,63],[138,69,40],[148,111,71]],np.float32)
    K=np.asarray(plate)
    y,x=np.mgrid[0:H*s,0:W*s].astype('f')/s
    knot=np.sin(.0068*x+.024*y)+.68*np.cos(.036*y-.014*x+j)
    bias=np.array([0.,-.09,.10,.009,-.31,.25,-.17,.43,-.43,.06,-.102,.27,.52],np.float32)
    phase=.88*y+1.2*knot+bias[K]*(x+4*np.cos(.06*y+j))+5.7*j
    wave=.67*np.sin(phase)+.33*np.cos(phase*2.6)+np.cos(phase*.21+2*knot)
    rnd=np.random.default_rng(281+j)
    fuzz=rnd.normal(0,1,size=K.shape).astype('f')
    grain=wave*.038+.046*fuzz+.042*np.sin(phase*.063+1.2*knot)
    ink=np.uint8((K!=np.roll(K,1,0))|(K!=np.roll(K,1,1)))
    shade=gaussian_filter(ink.astype('f'),1.45)
    plate=palette[K]*(1+grain-.61*shade)[...,None]
    # Thin incisions and open pores only. The broad inlay is ground flush.
    dent=gaussian_filter(grain,1.1)-shade*.27
    def shrink(a):
        return np.asarray(Image.fromarray(a).resize((W,H),Image.Resampling.LANCZOS))
    dy,dx=np.gradient(shrink(dent))
    n=norm(np.stack([-dx,dy,np.full_like(dx,.42)],2))
    return shrink(np.uint8(np.clip(plate,0,255))),np.uint8(n*127+128)

def veneers():
    fields=list(zip(*[_cutwork(j) for j in range(3)]))
    for k,imgs in zip(('BenchVeneer','BenchGrain'),fields):
        Image.fromarray(np.vstack(imgs)).save(out/(k+'.png'))
