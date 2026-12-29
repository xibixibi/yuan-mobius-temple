"""Hood moulds and damp-resistant tie bars. Blender coordinates, metres."""
from collections import defaultdict
from math import pi, sin, cos, tau
import bpy, bmesh
import kit, kit2 as k
from kit import T, Ry, Rx, Rz
from mathutils import Vector

def finish(label,group):
    for name,part in group.items():
        mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mesh=part.mesh(label+name,mat,angle=37)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.dissolve_degenerate(bm,dist=0.000001,edges=list(bm.edges))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        assert not any(not e.is_manifold for e in bm.edges), name
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.calc_loop_triangles()
        assert min(t.area for t in mesh.loop_triangles)>1e-11, name
        kit.put(label+name,mesh)

def sleeve(g,point,axis,r,length,n=14):
    x=Vector(point); v=Vector(axis).normalized()
    k.cyl(g,x-.5*length*v,x+.5*length*v,r,n)

def studs(g,x,y,z,normal,r=.021):
    v=Vector(normal).normalized()
    p=Vector((x,y,z))
    sleeve(g['Iron'],p,v,r*1.3,.017,10)
    sleeve(g['Bronze'],p+v*.012,v,r,.021,6)

def bows(room,y,foot,w,spring,rise,side):
    # The radial joint at each voussoir shares the true two-centred arch.
    # No part of the new casing narrows the previous archway.
    g=defaultdict(k.MB)
    blocks='Basalt' if room=='R13' else 'Verdant'
    A=k.arch2d(w,rise,12)
    z=foot+spring
    p=[Vector((x,y,z+h)) for x,h in A]
    def rim(offset):
        return [Vector((x*(1+2*offset/w),y,z+h*(1+offset/rise))) for x,h in A]
    def voussoirs(inner,outer,depth,mat):
        lo,hi=rim(inner),rim(outer)
        for i in range(len(p)-1):
            at=[lo[i].lerp(lo[i+1],.014),lo[i].lerp(lo[i+1],.986),
                hi[i].lerp(hi[i+1],.986),hi[i].lerp(hi[i+1],.014)]
            c=sum(at,Vector((0,0,0)))*.25
            pts=[tuple(c+fac*(v-c)+Vector((0,side*d,0)))
                 for d,fac in ((-.012,1),(depth-.009,1),(depth,.944)) for v in at]
            fs=[(0,3,2,1),(8,9,10,11)]
            for b in (0,4):
                for h in range(4):
                    j=(h+1)%4
                    fs.append((b+h,b+j,b+j+4,b+h+4))
            g['Ashlar' if i in (5,18) else mat].add(pts,fs)
    voussoirs(.014,.197,.224,blocks)
    # A continuous mould behind the leading arris, recessed bronze astragal.
    for off,d,r,m in ((.058,.237,.026,'Ashlar'),(.095,.232,.015,'Bronze'),(.17,.224,.023,'Basalt')):
        path=[Vector((-w*.5-off,y,foot+.06))]+rim(off)+[Vector((w*.5+off,y,foot+.06))]
        v=[q+Vector((0,d*side,0)) for q in path]
        k.sweep(g[m],v,(0,1,0),[(r*cos(i*tau/8),r*sin(i*tau/8)) for i in range(8)],out=(0,y,z))
    for i in (1,4,8,11,12,15,19,22):
        x,yy,zz=rim(.133)[i].lerp(rim(.133)[i+1],.5)
        studs(g,x,yy+side*.225,zz,(0,side,0),.016)
    for s in (-1,1):
        x=s*(w/2+.106)
        heights=(.014,.172,.299,.918,1.551,spring-.224,spring-.162,spring-.086,spring)
        for i,(a,b) in enumerate(zip(heights,heights[1:])):
            cols=(.226,.211,.174,.18,.174,.225,.246,.253)
            dx=cols[i]
            depth=.239 if i in (2,3,4) else (.288 if i in (0,7) else .262)
            mat=blocks if i in (0,2,3,4,6) else 'Ashlar'
            k.cbox(g[mat],(x,y+side*(depth*.5-.011),foot+(a+b)*.5),(dx,depth+.022,b-a-.002),.008)
        for dz in (.134,.284,spring-.131,spring-.076):
            k.cbox(g['Bronze'],(x,y+side*.15,foot+dz),(.226,.276,.016),.004)
        for j in (-1,0,1):
            studs(g,x+j*.069,y+side*.287,z-.039,(0,side,0),.016)
    keystone=T(0,y+side*.155,z+rise+.068)@Ry(pi/4)
    k.cbox(g['Basalt'],(0,0,0),(.182,.309,.182),.01,keystone)
    k.cbox(g['Bronze'],(0,side*.156,0),(.121,.023,.121),.006,keystone)
    sleeve(g['Brass'],(0,y+side*.33,z+rise+.068),(0,1,0),.048,.025,12)
    sleeve(g[blocks],(0,y+side*.344,z+rise+.068),(0,1,0),.03,.009,12)
    finish(room+'_S_CollectorArch_',g)

def stays():
    # Tension bars tie the masonry shoulders. Both bars clear human passage
    # and avoid the moving gate mechanism at the far end of the gallery.
    g=defaultdict(k.MB)
    for yy in (-35.2,-38.2):
        z=-3.345
        k.cyl(g['Iron'],(-5.91,yy,z),(5.91,yy,z),.029,12)
        for sign in (-1,1):
            start=sign*5.78
            k.cbox(g['Basalt'],(sign*5.866,yy,z+.062),(.238,.62,.461),.033)
            k.cbox(g['Iron'],(sign*5.735,yy,z+.018),(.043,.486,.353),.012)
            for t in (-1,1):
                for q in (-1,1):
                    studs(g,sign*5.707,yy+t*.177,z+.018+q*.124,(-sign,0,0),.033)
            for radius,x,width,m in ((.11,5.692,.055,'Bronze'),(.082,5.611,.119,'Iron'),
                    (.074,5.535,.046,'Bronze'),(.057,5.481,.073,'Iron'),
                    (.056,2.405,.222,'Iron'),(.064,2.304,.034,'Bronze'),(.064,2.506,.034,'Bronze')):
                sleeve(g[m],(sign*x,yy,z),(1,0,0),radius,width,8)
            # The double cheek brackets seat in the ashlar behind the plates.
            for t in (-1,1):
                k.beam(g['Iron'],(sign*5.738,yy+t*.104,z+.041),
                       (sign*5.203,yy+t*.024,z+.021),.032,.055,.004)
                sleeve(g['Bronze'],(sign*5.216,yy+t*.026,z+.021),(1,0,0),.043,.038,8)
        k.cbox(g['Iron'],(0,yy,z+.018),(.246,.146,.143),.019)
        k.cyl(g['Iron'],(0,yy,z+.024),(0,yy,-.76),.022,10)
        for height in (-3.17,-3.13,-2.405,-1.285,-1.215):
            sleeve(g['Bronze'],(0,yy,height),(0,0,1),.041,.034,10)
        for s in (-1,1):
            studs(g,0,yy+s*.074,z+.023,(0,s,0),.035)
        k.cbox(g['Basalt'],(0,yy,-1.012),(.446,.607,.334),.046)
        k.cbox(g['Iron'],(0,yy,-1.167),(.358,.521,.082),.014)
        for i in (-1,1):
            for j in (-1,1):
                studs(g,.12*i,yy+.178*j,-1.21,(0,0,-1),.024)
    finish('R13_S_ArchTie_',g)

def build():
    bows('R10',-63.9,0,1.8,2.1,1.1,-1)
    bows('R13',-43.0,-5.5,2.2,2.3,1.1,1)
    stays()
