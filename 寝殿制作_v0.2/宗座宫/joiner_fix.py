"""Replace the two F06 false fronts and the bent rods on the three F07 leaves.
Run after refine.py and intarsia.py. All dimensions in metres; -Z faces out.
"""
from joinery import box, quad, pin, pieces, face, write_mesh, read, out, norm
import numpy as np
import struct
from math import pi, cos, sin, tau


def knuckle(pivot,side,z):
    """Compact inset brass butt hinge, anchored to the door stile on two pins."""
    x,y,_=pivot
    for u,w,h,d in ((.017,.036,.073,.0045),(.024,.029,.063,.006)):
        box('bronze',x+side*u,y,z-d*.5,w,h,d+.002)
    for k in (-1,1):
        at=x+side*.025
        pin('bronze',(at,y+k*.021,z-.006),(at,y+k*.021,z-.009),.005,12,.004)
        pin('brass',(x,y+k*.018,z-.004),(x,y+k*.037,z-.004),.008,16)
        pin('bronze',(x,y+k*.037,z-.004),(x,y+k*.04,z-.004),.0085,16,.006)
    pin('bronze',(x,y-.018,z-.004),(x,y+.018,z-.004),.008,16)


def pull(x, y, z):
    """A cast bail with two flanged brass bosses and peened inner nuts."""
    for s in (-1, 1):
        a = x+s*.066
        for m, r, R, p, q in [('bronze', .020, .021, -.001, .0025),
                              ('brass', .019, .017, .0025, .005),
                              ('bronze', .014, .010, .005, .009),
                              ('brass', .01, .0075, .009, .023),
                              ('brass', .0075, .011, .023, .03),
                              ('bronze', .011, .008, .03, .036)]:
            pin(m, (a, y, z-p), (a, y, z-q), r, 20, R)
        for k in range(6):
            t = tau*k/6
            p = [a+.015*sin(t),y+.015*cos(t),z-.0048]
            pin('bronze', p, (p[0], p[1], z-.0062), .00165, 8, .0011)
        pin('iron', (a,y,z+.027), (a,y,z+.032), .007, 6)
    # The shoulders blend into the two bosses, with a gap for the fingers.
    def vertex(t, angle):
        a = .066*t
        b = y-.013*(1-t*t)
        d = z-.032-.011*(1-t*t)
        forward = norm(np.array([.066, .026*t, .022*t]))
        up = norm(np.cross([0,0,1], forward))
        n = cos(angle)*up+sin(angle)*np.cross(forward, up)
        r = .0061+.0018*cos(pi*t)+.0024*np.exp(-((abs(t)-.73)/.046)**2)
        return np.array([x+a,b,d])+r*n, n
    for i in range(40):
        for j in range(12):
            v, n = zip(*(vertex(k/20-1, tau*l/12)
                         for k,l in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]))
            quad('bronze' if i in (5, 34) else 'brass', v, n)


def drawer(x, extension):
    # Fixed carcass mortised under the worktop. The original rear stretcher
    # begins at Z=.2636 and the innermost point of the front legs is |X|=.6785.
    def plank(m, l, r, low, high, front, back):
        box(m, x+(l+r)/2, (low+high)/2, (front+back)/2,
            r-l, high-low, back-front)
    plank('ArtWoodWalnut', -.202, .202, .607, .625, -.384, .2633)
    plank('umber', -.184, .184, .625, .771, .241, .2633)
    for s in (-1,1):
        # Side cheeks, two wooden runners below the drawer, upper kickers.
        for m, l, r, a, b in [('ArtWoodWalnut', .184, .202, .625, .771),
                               ('umber', .151, .184, .625, .638),
                               ('umber', .160, .184, .753, .768)]:
            l, r = sorted([l*s,r*s])
            plank(m,l,r,a,b,-.384,.241)
        pin('pear', (x+s*.193, .618, -.385), (x+s*.193, .618, .262), .0035, 10)
        for d in (-.32,.18):
            pin('umber', (x+s*.19,.608,d), (x+s*.19,.605,d), .0045, 12)
    # A recessed back, two side boards and a bottom captured above the runners.
    f = -.414-extension
    b = .234-extension
    plank('walnut', -.182, .182, .631, .765, f, f+.028)
    plank('walnut', -.161, .161, .638, .748, b-.016, b)
    plank('pear', -.162, .162, .642, .654, f+.028, b-.016)
    for s in (-1,1):
        l,r = sorted((s*.161,s*.179))
        plank('walnut', l, r, .638, .748, f+.028,b)
        for i in range(3):
            # End-grain pins visible on the sides of the slightly open drawer.
            yy=.658+i*.034
            pin('umber', (x+s*.178, yy, f+.038),
                (x+s*.1794, yy, f+.038), .0036, 10)
    from intarsia import surround
    surround(x,.698,f,.349,.119)
    plank('ArtWoodWalnut', -.156,.156,.656,.74,f-.0015,f+.0005)
    pull(x,.701,f-.0015)


def dressing():
    # Preserve the player's exact mirror, tabletop, frame and turned legs.
    # The replacement lies wholly inside this empty joinery bay. Filtering
    # whole triangles keeps repeated builds idempotent, including after refine.
    body=[]
    with (out/'F06.bytes').open('rb') as f:
        magic,count,slots=struct.unpack('<iii',f.read(12))
        assert magic==0x524D3034
        v=np.fromfile(f,'<f4',count*8).reshape(-1,8)
        x,y,z=v[:,:3].T
        bay=((abs(x)>.260)&(abs(x)<.677)&(y>.596)&(y<.7711)&
             ((y<.7709)|(z>-.385))&
             (z<.2635)&(z>-.487))
        for i in range(slots):
            m=f.read(struct.unpack('<i',f.read(4))[0]).decode()
            t=np.fromfile(f,'<i4',struct.unpack('<i',f.read(4))[0]).reshape(-1,3)
            inside=bay[t]
            assert not (inside.any(1)^inside.all(1)).any(), m
            keep=t[~inside.all(1)]
            if not len(keep):
                continue
            idx,inv=np.unique(keep.ravel(),return_inverse=True)
            p=v[idx]
            body.append((m,p[:,:3],p[:,3:6],p[:,6:8],inv.reshape(-1,3)))
    drawer(-.474,.019)
    drawer(.474,0)
    write_mesh('F06',body+pieces)
    pieces.clear()


def service():
    from intarsia import artdoor
    body=list(read('F07',lambda path:not path[0].startswith('门扇')))
    for j in range(3):
        body.extend(artdoor('F07','门扇'+str(j+1),j))
    write_mesh('F07',[('ArtWoodWalnut' if m=='walnut' else m,p,n,u,t)
                      for m,p,n,u,t in body])


if __name__=='__main__':
    dressing()
    service()

