"""Fit the ferrules, wick cups and load-bearing feet of the existing brass lanterns."""
from math import cos,sin,pi,tau
from collections import defaultdict
from mathutils import Matrix,Vector
from kit import T, Rx, Ry, Rz, put
import kit2 as k
import bpy,bmesh


def _r01_pedestal(m, mount, z, scale):
    """从原龛第二级石面承托旧灯。截面用实尺，接回原底盘时换算到灯具局部。"""
    floor = 13.36
    profile = [
        (.141, 0.), (.151, .008), (.151, .023), (.140, .034),
        (.140, .043), (.112, .066), (.087, .097), (.068, .119),
        (.070, .133), (.058, .148), (.048, .165), (.043, .228),
        (.039, .356), (.043, .422), (.049, .447), (.062, .460),
        (.068, .470), (.068, .483), (.059, .495), (.054, .508),
        (.060, .521), (.079, .539), (.107, .554), (.128, .565),
        (.142, .585),
    ]
    # 两道窄黄铜包箍嵌入铸铜，避开原台阶上的左右烛丛。
    seat = mount @ Matrix.Scale(1/scale, 4) @ T(0, 0, floor-z)
    for radius, height in ((.151, .015), (.068, .476)):
        k.lathe(m['Brass'], [(radius-.002, -.004), (radius+.002, -.0025),
                              (radius+.002, .0025), (radius-.002, .004),
                              (radius-.002, -.004)], 26, seat @ T(0, 0, height))
    return [(radius/scale, (floor+height-z)/scale) for radius, height in profile]


def build():
    stations=[
         ('R01','C',-112,[(6.67572,-11.19717,13.955,.874)]),
         ('R03','S',0,[(0,-28.4328,8.955,.76)]),
         ('R08','C',90,[(-12.089,-105.5,.955,.95)]),
         ('R09','C',0,[(1.45,-51.68,4.06,.42)]),
         ('R11','C',0,[(12,-72.72,1.45,.5),(-2.6,-69.2,1.2,.5),(-8.9,-72,0,.62)]),
         ('R13','C',0,[(4.9,-33,-8.22,.5)]),
         ('R14','C',0,[(0,-8.5,-7.67,1.25)]),
         ('R15','S',-180,[(0,-70.8454,-4.545,.57)])]
    for code,group,revolve,items in stations:
        m=defaultdict(k.MB)
        for x,y,z,h in items:
            s=h/.55;M=T(x,y,z)@Rz(revolve*pi/180)@Matrix.Diagonal((s,s,s,1.))
            r=.059 if code=='R13' else .12 if code=='R14' else .105
            if code!='R09':
                bronze = m['Bronze']
                foot = _r01_pedestal(m, M, z, s) if code=='R01' else [(.011,-.001)]
                k.lathe(bronze,foot+[(r-.004,-.001),(r,.005),(r,.014),(r-.008,.018),
                         (.043,.02),(.041,.026),(.033,.033),(.029,.040),(.024,.051),
                         (.019,.058),(.014,.057),(.01,.031),(.011,.001)],26,M)
                k.lathe(m['Brass'],[(r-.003,.007),(r+.001,.007),(r+.001,.01),(r-.003,.01),(r-.003,.007)],26,M)
                k.lathe(m['Bronze'],[(.008,.15),(.057,.151),(.052,.158),(.026,.161),(.017,.17),
                         (.008,.176),(.006,.161),(.008,.15)],16,M)
            # The bail must connect to lugs, not end at the apex of the dome.
            for side in [-1,1]:
                p=M@Vector((side*.061,0,.372))
                q=M@Vector((side*.075,0,.461))
                k.beam(m['Bronze'],p,q,.015*s,.01*s,.002*s,up=(0,1,0))
                k.ball(m['Brass'],(side*.075,0,.461),.011,10,6,M=M)
                k.ball(m['Bronze'],(side*.070,0,.379),.012,10,6,M=M)
                # Turning pin, peened end and matching dome shoe.
                k.cyl(m['Brass'],M@Vector((side*.075,-.014,.46)),M@Vector((side*.075,.014,.46)),.006*s,10)
            if code=='R14':
                # Raised rolled sleeve encloses the old square iron core.
                # Tangent-normal sections keep the forged ends on the two pins.
                def sleeve(a,b,count,width,deep,stock):
                    curve=[M@Vector((.075*cos(t),0,.460+.075*sin(t)))
                           for t in (a+(b-a)*i/count for i in range(count+1))]
                    prof=[(deep*cos(tau*j/14),width*sin(tau*j/14)) for j in range(14)]
                    k.sweep(m[stock],curve,M.to_3x3()@Vector((0,1,0)),prof)
                sleeve(.002,pi-.002,48,.0108*s,.01025*s,'Bronze')
                sleeve(.985,pi-.985,24,.01295*s,.0118*s,'Bronze')
                for angle in (.115,.966,1.03,pi-1.03,pi-.966,pi-.115):
                    sleeve(angle-.026,angle+.026,4,.0139*s,.0127*s,'Brass')
                # Reeded oil-reservoir. Cast rings align the six window struts.
                for elev,rad in ((.111,.082),(.136,.094),(.345,.105),(.403,.038)):
                    k.lathe(m['Brass'],[(rad-.008,elev-.004),(rad+.002,elev-.003),
                              (rad+.003,elev),(rad+.002,elev+.003),(rad-.008,elev+.004),
                              (rad-.008,elev-.004)],36,M)
                for i in range(18):
                    a=i*tau/18
                    f=lambda d,h: M@Vector((cos(a)*d,sin(a)*d,h))
                    k.cyl(m['Bronze'],f(.032,.063),f(.087,.119),.0036*s,7)
                    k.ball(m['Brass'],(.085*cos(a),.085*sin(a),.12),.0055,8,5,M=M)
            for j in range(6):
                a=tau*j/6
                for base in [.158,.327]:
                    p=T(.083*cos(a),.083*sin(a),base)
                    k.lathe(m['Brass'],[(.005,-.006),(.011,-.005),(.012,0),(.009,.006),
                          (.006,.007),(.005,-.006)],8,M@p)
        for n,b in m.items():
            word=code+'_'+group+'_LanternFerrules'+n
            mat=bpy.data.materials.get(n) or bpy.data.materials.new(n)
            mesh=b.mesh(word,mat,angle=38)
            bm=bmesh.new();bm.from_mesh(mesh)
            bmesh.ops.dissolve_degenerate(bm,dist=.000002,edges=list(bm.edges))
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bm.to_mesh(mesh);bm.free();mesh.update();mesh.calc_loop_triangles()
            assert min(t.area for t in mesh.loop_triangles)>1e-11
            put(word,mesh)
