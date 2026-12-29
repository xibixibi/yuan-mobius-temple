"""Weathered pitched roof backing, gable returns and the hoist crown of the processional stair."""
from math import cos,sin,tau,pi
from mathutils import Vector
import bpy,kit,kit2 as k
def emit(r,n,parts):
    for name,p in parts.items():
        material=bpy.data.materials.get(name) or bpy.data.materials.new(name)
        obj=r+'_S_'+n+name
        kit.put(obj,p.mesh(obj,material,angle=37))
def deck(r,w,a,b,base,top,bays):
    m={s:k.MB() for s in ('Bark','Oak','Bronze','Walnut')}
    # The previous 12 mm expansion joints look into a solid deck rather than empty space.
    slope=(top-base)/w
    for side in (-1,1):
        length=w+.63
        def panel(x0,x1,ya,yb,offset,depth,kind):
            pts=[(x*side,-s,top-slope*x+offset+z) for z in [0,depth] for x,s in [(x0,ya),(x1,ya),(x1,yb),(x0,yb)]]
            m[kind].add(pts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
        panel(0,length,a-.26,b+.26,.255,.13,'Bark')
        # Gable and eave closures. The backing overlaps the actual tops of the plaster walls.
        for y in (a,b):
            panel(0,w+.43,y-.13,y+.13,-.11,.39,'Oak')
            panel(.03,w+.04,y-.08,y+.08,-.151,.05,'Walnut')
        panel(w-.16,w+.25,a-.14,b+.14,-.26,.55,'Oak')
        # Clamps on the original hammer beams where they meet the wall plate.
        for i in range(bays):
            y=-a-(i+.5)*(b-a)/bays
            T=kit.T(side*(w-.24),y,base-.085)
            k.cbox(m['Bronze'],(0,0,0),(.10,.46,.36),.014,T)
            for dy in (-.15,.15):
                for dz in (-.111,.111):k.ball(m['Bronze'],(-side*.05,dy,dz),.021,8,5,M=T)
    k.cbox(m['Oak'],(0,-.5*(a+b),top+.28),(.35,b-a+.65,.34),.037)
    emit(r,'RoofDeck',m)
def crown():
    # Glazed, buttressed iron lantern on top of the 1.8 m opening. A central
    # socket supports the three-chain block. Keep the spiral and light unchanged.
    m={s:k.MB() for s in ('Ashlar','Basalt','Bronze','Gilt','Iron','HoistGlass')}
    M=kit.T(0,-124.5,19.927)
    def ring(n,profile,N=96):
        k.lathe(m[n],profile,N,M)
    ring('Ashlar',[(1.1,-.193),(.92,-.133),(.832,-.055),(.826,.084),(.93,.199),(1.09,.217),(1.145,.053),(1.1,-.193)])
    ring('Basalt',[(1.016,-.152),(.853,-.119),(.784,-.057),(.784,-.036),(.885,-.018),(1.016,-.152)])
    ring('Gilt',[(.82,-.097),(.785,-.073),(.778,-.058),(.785,-.045),(.82,-.097)])
    ring('Bronze',[(.78,-.059),(.75,-.04),(.747,.102),(.81,.148),(.85,.114),(.841,-.052),(.78,-.059)])
    ring('HoistGlass',[(.0,.083),(.798,.083),(.798,.104),(.0,.104)])
    ring('Iron',[(.0,-.16),(.09,-.153),(.107,-.08),(.19,-.045),(.19,.152),(.065,.19),(.0,.19)],48)
    ring('Gilt',[(.11,-.091),(.145,-.084),(.164,-.057),(.115,-.047),(.11,-.091)],48)
    for i in range(12):
        X=M@kit.Rz(tau*i/12)
        k.cbox(m['Bronze'],(.48,0,.01),(.642,.039,.104),.01,X)
        k.cbox(m['Gilt'],(.456,0,-.04),(.59,.009,.011),.003,X)
        k.ball(m['Gilt'],(.715,0,-.034),.029,10,6,M=X)
        k.cbox(m['Iron'],(.72,0,.01),(.134,.085,.079),.012,X)
        k.ball(m['Bronze'],(.998,0,-.162),.045,10,5,M=X)
    emit('R07','HoistCap',m)
def ring_of_hours():
    # Retain the existing roof anchor (z 7.25), independently haul the
    # crown up 34 cm. There is air between the dial and the lower wreath.
    m={n:k.MB() for n in ('Brass','Wax','Flame','Bronze','Gilt')}
    M=kit.T(0,-105.50,6.09)
    R=2.38
    k.chandelier(m['Brass'],m['Wax'],m['Flame'],M,R,20,1.16,.14)
    for r in (R-.020,R+.021):
        for z in (.043,.127):
            k.lathe(m['Gilt'],[(r-.009,z-.008),(r+.009,z-.008),(r+.011,z),
                    (r+.009,z+.008),(r-.009,z+.008),(r-.009,z-.008)],96,M)
    for i in range(20):
        X=M@kit.Rz(tau*(i+.5)/20)
        # Recessed quatrefoil mounts between the candle sockets.
        k.cbox(m['Bronze'],(R-.018,0,.086),(.026,.093,.093),.009,X@kit.T(0,0,.086)@kit.Rx(pi/4)@kit.T(0,0,-.086))
        for j in range(4):
            k.ball(m['Gilt'],(R-.031,.025*cos(tau*j/4),.086+.025*sin(tau*j/4)),.014,7,4,M=X)
    for n,b in m.items():
        material=bpy.data.materials.get(n) or bpy.data.materials.new(n)
        name='R08_C_ClockWreath'+n
        kit.put(name,b.mesh(name,material,angle=45,recalc=n!='Flame'))

def build():
    ring_of_hours()
    deck('R04',10,46,62,14.6,21.2,4)
    deck('R05',6,63,78,12.7,17.3,5)
    crown()
