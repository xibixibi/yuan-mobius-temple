"""Fifteen paired stands. Symmetric trim follows the stand, so its writing is never reflected."""
import bpy, bmesh, kit, kit2 as k
from math import sin,cos,tau,pi,radians
from mathutils import Vector
from collections import defaultdict
from kit import T,Rz,Rx,Ry

def belt(b,M,r,z,width,depth,n=24):
    k.lathe(b,[(r-.008,z-width/2),(r+depth*.61,z-width/2),(r+depth,z-width*.28),
         (r+depth,z+width*.28),(r+depth*.61,z+width*.5),(r-.008,z+width*.5),
         (r-.008,z-width/2)],n,M)

def stand():
    g=defaultdict(k.MB)
    m=k.I4
    # Low plinth, turned ebony, ferrules at each end, gothic armature and finials.
    belt(g['Bronze'],m,.283,.033,.031,.021)
    belt(g['Brass'],m,.218,.061,.012,.025)
    k.lathe(g['Walnut'],[(.052,.121),(.068,.139),(.068,.155),(.062,.181),(.052,.272),
               (.056,.315),(.067,.338),(.065,.353),(.047,.359),(.047,.134),(.052,.121)],12)
    belt(g['Bronze'],m,.062,.153,.032,.014,16)
    belt(g['Bronze'],m,.063,.343,.037,.012,16)
    k.lathe(g['Bronze'],[(.025,.409),(.069,.413),(.075,.442),(.047,.454),(.046,.531),
            (.085,.556),(.113,.563),(.114,.595),(.027,.598),(.025,.409)],16)
    for side in (-1,1):
        f=T(side*.385,-.029,0)
        k.lathe(g['Walnut'],[(.022,.581),(.037,.605),(.032,.715),(.026,.757),
             (.024,1.387),(.029,1.50),(.035,1.614),(.010,1.626)],10,f)
        for z in (.641,.726,1.513,1.612):
            belt(g['Brass'],f,.032,z,.031,.011,10)
        # The curving stays fasten to the bar below the leaf instead of
        # bearing off the ornamental board itself.
        pt=lambda x,h:Vector((side*x,0,h))
        pts=[pt(.048,.439),pt(.143,.460),pt(.218,.494),pt(.27,.532),pt(.298,.594)]
        for p,q in zip(pts,pts[1:]):k.beam(g['Bronze'],p,q,.026,.027,.004)
        for y in (-1,1):
            k.cbox(g['Bronze'],(side*.306,y*.031,1.080),(.007,.023,.802),.002)
            for z in (.695,1.468):
                k.cbox(g['Brass'],(side*.306,y*.036,z),(.043,.02,.043),.005,m)
        for z in (.644,.724,1.514,1.61):
            k.ball(g['Brass'],(side*.385,-.074,z),.013,8,4,(1,.66,1))
    k.cbox(g['Bronze'],(0,0,.596),(.89,.122,.072),.014)
    k.cbox(g['Brass'],(0,-.065,.611),(.889,.02,.016),.004)
    k.cbox(g['Walnut'],(0,.04,.681),(.724,.055,.076),.008)
    k.cbox(g['Walnut'],(0,.04,1.529),(.724,.055,.077),.008)
    for h in [.669,1.485]:
        k.cbox(g['Bronze'],(0,-.025,h),(.610,.014,.009),.002)
        k.cbox(g['Brass'],(0,-.040,h),(.058,.025,.028),.005)
    # An archivolt on both sides, stepped so the silhouette retains its lead edge.
    for y in (-.035,.035):
        path=[Vector((x,y,1.62+z)) for x,z in k.arch2d(.76,.456,15)]
        k.sweep(g['Bronze'],path,Vector((0,1,0)),
             [(-.036,-.017),(.026,-.017),(.034,-.009),(.034,.006),(.025,.021),
              (-.022,.021),(-.036,.011)],out=Vector((0,0,1.26)))
        path=[Vector((x,y*.84,1.62+z)) for x,z in k.arch2d(.618,.383,14)]
        k.sweep(g['Brass'],path,Vector((0,1,0)),
             [(-.007,-.013),(.006,-.013),(.006,.013),(-.007,.013)],out=Vector((0,0,1.23)))
    for i in (-1,0,1):
        x=.17*i
        h=1.62+k.arch_z(.78,.46,x)
        f=T(x,0,h-.015)
        k.lathe(g['Bronze'],[(.022,0),(.033,.023),(.034,.044),(.054,.06),(.052,.072),(.014,.069)],12,f)
    return g

def build():
    model=stand()
    # All original name panels, wicks and pivot offsets are preserved.
    places=[(1.95,-14.1,13,pi+.45),(2.75,-18.1,13,pi+.75),(-2.9,-29,13,pi-.5),
      (1.95,-46.75,8,pi+.5),(1.35,-64.1,8,pi+.5),(2.28,-84.45,8,pi+.72),
      (1.75,-120.6,0,pi+.4),(1.95,-115.2,0,.45),(1.55,-55.7,3.2,.5),
      (1.75,-64.6,0,.35),(1.95,-89.6,0,.4),(1.95,-38.4,0,.35),
      (2.5,-41.1,-5.5,.35),(-3.15,-21.6,-9,.1),(1.75,-55.6,-5.5,.25)]
    meshes={}
    for mat,b in model.items():
        name='LecternMetal'+mat
        mesh=b.mesh(name,bpy.data.materials.get(mat) or bpy.data.materials.new(mat),angle=36)
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.dissolve_degenerate(bm,dist=.000002,edges=list(bm.edges))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh);bm.free();mesh.update();mesh.calc_loop_triangles()
        assert min(t.area for t in mesh.loop_triangles)>1e-11,name
        meshes[mat]=mesh
    for i,(x,y,z,a) in enumerate(places):
        for mat,mesh in meshes.items():
            kit.put('R%02d_C_Rubric'% (i+1)+mat,mesh,T(x,y,z)@Rz(a))
