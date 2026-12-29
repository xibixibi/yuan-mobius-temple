"""A continuous cut-pile processional runner. Each V unit is a metre of actual draped cloth."""
import bpy,math
from math import sin,cos,pi,tau,exp
from mathutils import Vector
import kit,kit2 as k
def material(n):
    return bpy.data.materials.get(n) or bpy.data.materials.new(n)
def walk_paths():
    # Main carpet is a continuous section folded up six steps. Coordinates
    # describe the upper nap. The underside and two rolled edges are swept too.
    main=[((0,-78.6-i*(106.9-78.6)/320,8.023), (1,0), (0,0,1)) for i in range(321)]
    for j in range(6):
        s=107+.36*j
        z=8+.175*j
        def pt(y,h,angle):
            main.append(((0,-s-y,z+h),(1,0),(0,sin(angle),cos(angle))))
        for t in range(5):
            a=pi*t/8
            pt(-.045+.022*sin(a),.045-.022*cos(a),a)
        pt(-.023,.131,pi/2)
        for t in range(5):
            a=pi*t/8
            pt(.012-.035*cos(a),.163+.035*sin(a),pi/2-a)
        for y in [.078,.171,.276]:pt(y,.198,0)
    for i in range(13):main.append(((0,-109.15-.0875*i,9.073),(1,0),(0,0,1)))
    # A tangential junction with the separate aisle strip. It never lies
    # on top of the processional border. The bend radii exceed the half-width.
    aisle=[]
    def add(x,s,a):aisle.append(((x,-s,8.022),(sin(a),cos(a)),(0,0,1)))
    for i in range(55):add(1.441+i*(6-1.441)/54,103.2,0)
    for i in range(1,30):
        a=pi*.5*i/29;add(6+1.7*sin(a),104.9-1.7*cos(a),a)
    for i in range(1,100):add(7.7,104.9+9.4*i/99,pi*.5)
    for i in range(1,41):
        a=pi*.5*i/40;add(5.25+2.45*cos(a),114.3+2.45*sin(a),pi*.5+a)
    for i in range(1,43):add(5.25-i*3.9/42,116.75,pi)
    for i in range(1,26):
        a=pi*.5*i/25;add(1.35-1.35*sin(a),118.10-1.35*cos(a),pi-a)
    return main,aisle
def weave(path,width,name,mat,main):
    # roll follows the edge cords, a few millimetres higher than the field
    h=width*.5
    edge=[(.0,-.008),(.002,-.003),(.007,.0018),(.012,.0026),(.019,.0002),(.027,-.0007),(.041,.0)]
    left=[(-h+x,z) for x,z in edge]
    right=[(-x,z) for x,z in reversed(left)]
    mid=[((h-.041)*(i/7-1),.0) for i in range(1,14)]
    section=left+mid+right
    # Mirror the seam positions on the reverse, avoiding a long non-planar quad
    # on the underside at each corner or change of pitch.
    caps=[(x,-.017 if abs(x)<h-.003 else -.014) for x,z in reversed(section)]
    contour=section+caps; n=len(contour)
    verts=[];faces=[];uvs=[];d=0
    folds=[(1.14,.19,.16),(6.43,-.28,.13),(11.19,.15,.07),(14.93,.34,.12),(18.2,-.32,.18),(23.45,.26,.10),(26.71,.38,.09)]
    for i,(o,u,w) in enumerate(path):
        p=Vector(o);across=Vector((*u,0));up=Vector(w)
        if i:d+=(p-Vector(path[i-1][0])).length
        onfloor=not main or p.z<8.04
        for j,(x,z) in enumerate(contour):
            f=(x/h)**2
            variation=0
            if onfloor and .18<d<(28.11 if main else 23.5):
                variation=.0009*sin(11*d+x*5)*f+.00075*sin(3*d-x*4)
                for a,t,b in folds:
                    if abs(d-a)>.98:continue
                    variation+=.007*(.23+.77*f)*exp(-((d-a+x*t)/b)**2)
            verts.append(p+across*(x+.0022*f*sin(d*4.15))+up*(z+variation))
            uvs.append((x/width+.5,d))
        if i:
            for j in range(n):
                e=(j+1)%n
                faces.append(((i-1)*n+j,i*n+j,i*n+e,(i-1)*n+e))
    length=len(path)
    for j in range(len(section)-1):
        start=[j,j+1,n-2-j,n-1-j]
        faces.append(tuple(start))
        faces.append(tuple((length-1)*n+x for x in reversed(start)))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces);mesh.materials.append(material(mat))
    uv=mesh.uv_layers.new(name='NapMetres')
    for loop in mesh.loops:uv.data[loop.index].uv=uvs[loop.vertex_index]
    for p in mesh.polygons:p.use_smooth=len(p.vertices)==4
    mesh.update()
    assert min(p.area for p in mesh.polygons)>1e-9
    # The outer wall and the central field connect only at their rounded hems.
    import bmesh
    bm=bmesh.new();bm.from_mesh(mesh)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert bm.calc_volume(signed=True)>0
    bm.free()
    kit.put(name,mesh)
    print(name,'m',round(d,3),'tri',len(mesh.loops)-2*len(mesh.polygons))
def rods():
    metal=k.MB();gold=k.MB();clips=k.MB()
    for j in range(6):
        h=8.057+.175*j;s=106.934+.36*j
        X=kit.T(0,-s,h)@kit.Ry(pi/2)
        k.lathe(metal,[(.0,-1.51),(.015,-1.51),(.015,1.51),(.0,1.51)],16,X)
        for hand in (-1,1):
            root=kit.T(hand*1.487,-s,h)
            k.cbox(clips,(0,.032,0),(.078,.091,.063),.009,root)
            for dx in [-.014,.014]:
                k.ball(gold,(dx,-.014,0),.007,8,5,M=root)
            end=root@kit.Ry(hand*pi/2)
            k.lathe(gold,[(.016,-.069),(.020,-.067),(.020,-.062),(.015,-.059),(.015,-.069)],12,end)
            k.lathe(metal,[(.0,.031),(.022,.032),(.028,.045),(.026,.06),(.018,.068),(.021,.074),(.0,.09)],12,end)
            k.ball(gold,(0,0,.052),.028,10,6,M=end)
    for name,mesh in [('Bronze',metal),('Gilt',gold),('Iron',clips)]:
        kit.put('R06_S_StairTacks'+name,mesh.mesh('Stair'+name,material(name),angle=34))
def build():
    m,b=walk_paths()
    weave(m,2.9,'R06_C_AxialBrocade','Runner',True)
    weave(b,1.4,'R06_C_ClericsBrocade','PassageRunner',False)
    rods()
