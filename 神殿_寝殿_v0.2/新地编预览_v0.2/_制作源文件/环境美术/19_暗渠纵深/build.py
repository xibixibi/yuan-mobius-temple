"""Continue the bores beyond the two original water openings, leaving their mouths and walk unchanged."""
import bpy,kit,kit2 as k
from math import pi,cos,sin,sqrt
def run(room,y0,sign,radius,spring,rise,length):
    materials={p:k.MB() for p in ('Basalt','Iron','Verdant','Bronze','Bark')}
    def arch(a0,a1,d,thick,inset,size,mat,segments=1,flush=False):
        for j in range(segments):
            start=a0+(a1-a0)*j/segments
            end=a0+(a1-a0)*(j+1)/segments
            v=[]
            for z in (d,d+thick):
                for a,r in ((start,inset),(end,inset),(end,inset+size),(start,inset+size)):
                    x=cos(a)*(radius+r)
                    retreat=6-sqrt(max(.01,36-x*x)) if flush and room=='R14' and z==d else 0
                    v.append((x,y0+sign*(z-retreat),spring+sin(a)*(rise+r)))
            materials[mat].add(v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
    start=-.045
    arch(0,pi,start,length+.15,.008,.29,'Basalt',36,True)
    for j,d in enumerate((.32,2.1,4.4,7.0,10.7)):
        if d>length-.5:break
        pieces=23 if room=='R14' else 15
        for i in range(pieces):
            arch(pi*i/pieces+.002,pi*(i+1)/pieces-.002,d,.25,-.135,.188,'Basalt' if i%3 else 'Verdant',2)
        for hand in [-1,1]:
            k.cbox(materials['Verdant'],(hand*(radius-.052),y0+sign*(d+.125),spring-1.55),(.25,.35,3.16),.035)
    for hand in (-1,1):
        extension=1.43 if room=='R14' else .2
        k.box(materials['Basalt'],(hand*(radius+.074),y0+sign*(length-extension)*.5,spring-1.46),(.2,length+extension,2.95))
    # Recessed grate, forged cross-bar, and a real lintel several metres
    # beyond the visible end of the water. The north mouth still reads circularly.
    for i in range(-7,8):
        x=i*.13*radius
        top=spring+rise*sqrt(1-(x/radius)**2)
        k.cbox(materials['Iron'],(x,y0+sign*(length-.48),.5*(top+spring-2)),(.067,.105,top-spring+2.06),.01)
        k.ball(materials['Bronze'],(x,y0+sign*(length-.59),spring+.27),.051,8,4)
    k.cbox(materials['Iron'],(0,y0+sign*(length-.545),spring+.27),(radius*2,.074,.125),.01)
    k.box(materials['Bark'],(0,y0+sign*length,spring+(rise-2.8)*.5),(radius*2+.24,.36,rise+3.02))
    k.box(materials['Basalt'],(0,y0+sign*length*.5,spring-2.8),(radius*2+.36,length+.2,.42))
    for name,m in materials.items():
        ob=room+'_S_Beyond'+name
        kit.put(ob,m.mesh(ob,bpy.data.materials.get(name) or bpy.data.materials.new(name),angle=40))
def build():
    run('R14',-2.5,1,3.22,-9.45,3.22,14.8)
    run('R13',-43.38,-1,1.708,-7.5,1.226,5.65)
