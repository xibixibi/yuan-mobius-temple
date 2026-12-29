"""31 · 在全新的 Blender 后台进程内核对原作与新增实体。只读基线，无保存与渲染。"""
import json
import runpy
from collections import Counter
from pathlib import Path
from math import tan, radians, sqrt
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
A = HERE.parent
BASE = A.parent.parent/'模型'/'新地编_v0.2.blend'
WALLS = ('中殿墙','侧墙','北墙','南墙')
VAULTS = ('中殿拱顶','侧廊拱顶')
RIBS = ('中殿拱肋','侧廊拱肋','连拱线脚')
EYES = ('高窗玻璃','侧窗玻璃','北圆窗玻璃','玫瑰窗玻璃','联窗玻璃','侧端窗玻璃')
FRAMES = ('高窗花格','侧窗花格','北圆窗花格','玫瑰窗花格')
BAYS = [-82.25-6.5*i for i in range(6)]


def read_original():
    inventory = json.loads((A/'00_集成'/'baseline.json').read_text(encoding='utf-8-sig'))['R06']
    types = WALLS+VAULTS+RIBS+EYES+FRAMES+('吊灯',)
    with bpy.data.libraries.load(str(BASE),link=False) as (data, result):
        result.objects = [name for name in data.objects if name in inventory and name.split('_')[1] in types]
    bpy.context.view_layer.update()
    q = []
    for o in result.objects:
        info = inventory[o.name]
        # 只读取无缩放父组下的局部变换，核对总装清单避免在单元原点测试。
        mx = o.matrix_basis.copy()
        coords = [mx@v.co for v in o.data.vertices]
        assert all(abs(v-w)<.001 for v,w in zip(map(min,zip(*coords)),info['min'])), (o.name,mx)
        q.append((o.name.split('_')[1],o,mx))
    print('Read',Counter(o[0] for o in q),flush=True)
    return q


class Tree:
    def __init__(self,items,kinds=None):
        v,tri,who=[],[],[]
        for kind,o,M in items:
            if kinds and kind not in kinds:
                continue
            base=len(v)
            v.extend(M@x.co for x in o.data.vertices)
            for face in o.data.loop_triangles:
                if face.area>1e-11:
                    tri.append(tuple(base+k for k in face.vertices))
                    who.append(o.name)
        self.bvh = BVHTree.FromPolygons(v,tri,all_triangles=True)
        self.who = who
        self.tri = tri if all(k=='new' for k,_,_ in items) else None

    def hit(self,eye,direction):
        p,n,i,d = self.bvh.ray_cast(eye,direction,80.)
        return self.who[i] if p is not None else None


def camera(eye,target,fov,w,h):
    eye=V(eye)
    forward=(V(target)-eye).normalized()
    east=forward.cross(V((0,0,1))).normalized()
    up=east.cross(forward)
    step=tan(radians(fov*.5))*2/h
    return lambda x,y: (eye, (forward+east*((x+.5-w/2)*step)+up*((h/2-y-.5)*step)).normalized())


# S3 environment.csv。位置已从 Unity 换回 Blender 世界坐标。
SHOTS = (
    ('UpperChain',camera((2.99,-100.66,23.12),(4.55,-101.75,24.75),29,1600,900),(408,650,730,820)),
    ('ChainDrop',camera((2.2,-92.72,19.05),(-4.55,-95.25,19.16),90,1600,900),(0,0,1600,285)),
    ('Clerestory',camera((-2.7,-92.45,10.02),(5.61,-95.25,20.64),50,1920,1080),(0,0,1920,515)),
    ('Grey',camera((-2.7,-92.45,10.02),(5.61,-95.25,20.64),50,1280,720),(0,0,1280,343))
)


def camera_gaps(scene,fix):
    """按截图像素中心发射射线，记录旧图位置及新增实体上的第一命中面。"""
    for name,ray,(x0,y0,x1,y1) in SHOTS:
        holes=[]
        after=0
        for y in range(y0,y1):
            for x in range(x0,x1):
                origin,unit=ray(x,y)
                if scene.hit(origin,unit) is None:
                    holes.append((x,y))
                    p,n,_,_ = fix.bvh.ray_cast(origin,unit)
                    if p is None or n.dot(unit)>=0:
                        after+=1
        print(name,'rays',(x1-x0)*(y1-y0),'misses',len(holes),
              'bounds',[(min(q),max(q)) for q in zip(*holes)],'remaining',after,flush=True)
        assert not after
        if name=='UpperChain':
            assert len(holes)>4000


def survey(fabric,fix):
    """去掉所有装饰、灯链、肋条，只测原墙、穹腹、玻璃和新承拱石。"""
    def check(tag,pairs):
        count,old,remain = 0,0,[]
        for eye,direction in pairs:
            count+=1
            if fabric.hit(eye,direction) is None:
                old+=1
                p,n,_,_ = fix.bvh.ray_cast(eye,direction)
                if p is None or n.dot(direction)>=0:
                    remain.append(tuple(eye))
        print(tag,'rays',count,'old',old,'remaining',len(remain),'sample',remain[:2],flush=True)
        assert not remain,tag

    up=V((0,0,1))
    def wall_tops():
        for side in (-1,1):
            for c in BAYS:
                eye=V((side*2.95,c,23.12))
                for i in range(-45,46):
                    for j in range(48):
                        aim=V((side*5.18,c+i*.02,24.559+j*.01))
                        yield eye,(aim-eye).normalized()
    check('12 clerestory heads',wall_tops())

    def seams():
        for side in (-1,1):
            for c in BAYS:
                for i in range(324):
                    for x in (5.1799,5.1801,6.0199,6.0201,6.025,6.030,6.035,6.0399,6.0401,11.9999):
                        yield V((side*x,c+(i+.5)*6.5/324-3.25,10.02)),up
    check('24 wall junctions + 12 aisle heels',seams())

    def web():
        for c in BAYS:
            for x0,x1 in [(-12,-6.04),(-5.18,5.18),(6.04,12)]:
                for i in range(109):
                    x=x0+(x1-x0)*(i+.35)/109
                    for j in range(71):
                        yield V((x,c-3.25+6.5*(j+.72)/71,10.02)),up
                # 穹腹拼合于两条对角线和四条半脊。沿各条线双侧取样。
                for k in range(1,161):
                    t=k/161
                    x=x0+(x1-x0)*t
                    y=6.5*t-3.25
                    for eps in (-.00015,.00015):
                        for xx,yy in [(x,c+eps),(x,c+y+eps),(x,c-y+eps),
                                      ((x0+x1)/2+eps,c+y)]:
                            yield V((xx,yy,10.02)),up
        for i in range(7):
            for x in range(-239,240):
                for eps in (-.00015,.00015):
                    y=-79-i*6.5+eps
                    if -118<y<-79:
                        yield V((.05*x,y,10.02)),up
    check('18 webs, groins, ridges and cross arches',web())

    for wall in (-79.,-118.):
        eye=V((-.15,wall+(5. if wall==-118. else -5.),13.5))
        check('end '+str(wall),((eye,(V((i*.05,wall,15.21+j*.05))-eye).normalized())
                                 for i in range(-239,240) for j in range(242)))


def apertures(original,fix):
    """直接检查墙面法向上每扇净窗及两端圆窗。另验玻璃、原花格和吊链三角面。"""
    windows=Tree(original,EYES)
    before,after=0,0
    for side in (-1,1):
        unit=V((side,0,0))
        for c in BAYS:
            for start,low,high in [(4.0,18.6,23.35),(10.,10.3,15.5)]:
                for i in range(-30,31):
                    for j in range(68):
                        eye=V((side*start,c+.04*i,low+(j+.5)*(high-low)/68))
                        if windows.hit(eye,unit):
                            before+=1
                            if not fix.hit(eye,unit):
                                after+=1
    for y0,z0,r,side in [(-79,22.2,2.6,1),(-118,21.25,4.15,-1)]:
        unit=V((0,side,0))
        for i in range(-56,57):
            for j in range(-56,57):
                eye=V((r*i/56,y0-side*1.5,z0+r*j/56))
                if windows.hit(eye,unit):
                    before+=1
                    if not fix.hit(eye,unit):
                        after+=1
    print('Glass clear',after,'/',before,flush=True)
    assert before==after and before>90000
    for names in (EYES,FRAMES,('吊灯',)):
        source = Tree(original,names)
        contact = source.bvh.overlap(fix.bvh)
        print(names[0],'intersections',len(contact),Counter((source.who[i],fix.who[j]) for i,j in contact))
        assert not contact

    # 若总装已生成 02，只读其构件。保留柱头与起拱石之间的结构接触。
    arch = A.parent/'Unity试走工程'/'Build'/'ArtSources'/'Env02.blend'
    if arch.is_file():
        with bpy.data.libraries.load(str(arch),link=False) as (src,dst):
            dst.objects=[n for n in src.objects if n.startswith('R06_S_')]
        contact02=Tree([('02',o,o.matrix_basis.copy()) for o in dst.objects if o and o.type=='MESH'])
        overlaps=contact02.bvh.overlap(fix.bvh)
        print('02 contacts',Counter(contact02.who[i] for i,j in overlaps),flush=True)
        assert not any('Clerestory' in contact02.who[i] or 'Rose' in contact02.who[i] for i,j in overlaps)


def individual(fix,fabric):
    # 共享顶点属同一块石头。实体之间须相互嵌接，同一实体内部不应有自交。
    links = {}
    def root(i):
        while i in links:
            i=links[i]
        return i

    for a,b,c in fix.tri:
        for i,j in ((a,b),(b,c)):
            u,v = root(i),root(j)
            if u!=v:
                links[max(u,v)]=min(u,v)
    labels=[root(f[0]) for f in fix.tri]
    joined={i:set() for i in labels}
    for i,j in fix.bvh.overlap(fix.bvh):
        c,d=labels[i],labels[j]
        if c==d:
            assert set(fix.tri[i]).intersection(fix.tri[j]), (fix.who[i],i,j)
        else:
            joined[c].add(d)
            joined[d].add(c)
    backed={labels[i] for i,j in fix.bvh.overlap(fabric.bvh)}
    pending=list(backed)
    while pending:
        i=pending.pop()
        for j in joined[i]-backed:
            pending.append(j)
            backed.add(j)
    loose=set(labels)-backed
    print('Bonded solids',len(backed),'out of',len(joined),'loose',len(loose),flush=True)
    assert not loose,Counter(fix.who[labels.index(k)] for k in loose)


def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    runpy.run_path(str(HERE/'build.py'),run_name='author_31')['build']()
    bpy.context.view_layer.update()
    parts=[('new',o,o.matrix_world.copy()) for o in bpy.context.scene.objects]
    original=read_original()
    scene=Tree(original,WALLS+VAULTS+RIBS+EYES+FRAMES)
    fix=Tree(parts)
    fabric=Tree(original,WALLS+VAULTS+EYES)
    bedding=Tree([x for x in parts if 'Saddles' in x[1].name or 'Heel' in x[1].name])
    apertures(original,fix)
    individual(fix,fabric)
    survey(fabric,bedding)
    camera_gaps(scene,fix)
    print('PASS R06 / 31',flush=True)


if __name__=='__main__':
    run()
