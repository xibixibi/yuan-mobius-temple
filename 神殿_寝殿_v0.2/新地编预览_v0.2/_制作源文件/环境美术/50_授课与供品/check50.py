"""Blender 后台复验。只读本组和基线，清空当前后台工厂场景，不保存或导出。"""
from pathlib import Path
import bpy, math, json, sys, runpy
from mathutils import Vector
assert bpy.app.background and not bpy.data.filepath
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob,do_unlink=True)
m=runpy.run_path(str(root/'build.py'))
m['build']()
bpy.context.view_layer.update()
obs=list(bpy.context.scene.objects)
for r in ('R05','R12'):
    local=[o for o in obs if o.name.startswith(r+'_')]
    if not local: continue
    library={o.data for o in local}
    print(r,len(local),'objects',len(library),'meshes', sum(len(o.data.loop_triangles) for o in local),'triangles',sum(len(me.loop_triangles) for me in library),'unique triangles')
    for ob in local:
        if ob.data.users==1 or ob.name.endswith(('W11','01','01L')):
            print(ob.name,len(ob.data.loop_triangles),len(ob.data.materials))


# 净空均以原 level_data 的导航点和角色半径检查。可选参数 --boxes 只刷新本组清单。
def boxes50():
    out=[]
    def box(center,size,yaw=0,group='C'):
        out.append(dict(room=room,group=group,center=[round(v,5) for v in center],
                        size=list(size),yaw=round(yaw,4)))
    room='R05'
    for key,x,y,a,v in m['desk_plan']():
        if v!=3:
            box((x-.213*math.sin(a),y+.213*math.cos(a),8.364),(1.636,.916,.728),math.degrees(a))
        else:
            box((x+.395,y,8.36),(.786,.49,.72))
            box((x-.738,y,8.36),(.13,.48,.72))
            box((x-.331,y+.262,8.893),(.665,.05,.63))
            box((x,y+.525,8.203),(1.56,.331,.406))
    for s in (-1,1): box((s*3.9,-63.249,9.455),(2.985,.43,2.91))
    box((-1.99,-75.91,8.654),(1.595,.618,.948))
    box((0,-76.45,8.09),(9.6,2.6,.18),group='S')
    room='R12'
    for name,x,y,a,v in m['shelf_plan']():
        h=1.887 if v>=4 else 2.457
        box((x,y,h/2),(2.28 if v>=4 else 2.39,.626,h),a)
    for i,(x,y,z,a) in enumerate(m['crates']()):
        h=1.168 if i==0 else .584
        box((x,y,z+h/2),(.831,.654,h),math.degrees(a))
    for x,y in m['BARRELS']: box((x,y,.46),(.556,.556,.92))
    for x,y in m['BAGS']: box((x,y,.398),(.489,.453,.796))
    for i,(w,d) in enumerate(((4.6,3.3),(3.8,2.55),(3.,1.8))):
        box((0,-28-d/2,.11+.22*i),(w,d,.22),group='S')
    box((0,-28.625,1.116),(1.414,.951,.912),group='S')
    for x in (-1.225,1.225): box((x,-28.62,1.113),(.154,.902,.906),group='S')
    box((0,-28.62,1.609),(2.879,1.127,.102),group='S')
    return out

boxes=boxes50()
target=root/'colliders.json'
if '--boxes' in sys.argv:
    target.write_text('[\n  '+',\n  '.join(json.dumps(b,separators=(',',':')) for b in boxes)+'\n]\n','utf-8')
assert json.loads(target.read_text('utf-8'))==boxes
print('colliders',len(boxes))


from mathutils.bvhtree import BVHTree
from mathutils import Matrix
from math import hypot, sin, cos, radians, ceil
from collections import Counter
base=json.loads((root.parent/'00_集成'/'baseline.json').read_text('utf-8-sig'))
level=runpy.run_path(str(root.parents[1]/'Blender脚本'/'src'/'level_data.py'))
remove=json.loads((root/'replace.json').read_text('utf-8'))
for r,keys in remove.items():
    assert len(set(keys))==len(keys)
    for key in keys:
        assert [k for k in base[r] if k.startswith(key)]==[key]
        assert all(p not in key for p in ('板书','牌','活板','灯','烛','台阶','门','地板','地面','圣毯'))
    print('baseline matches',r,len(keys),'boxes',sum(q['room']==r for q in boxes))
text=[v for k,v in base['R05'].items() if '板书' in k]
assert len(text)==8
for v in text:
    for p in [v['min'],v['max']]:
        assert abs(abs(p[0])-3.55)<1.39 and 9.23<p[2]<10.67 and p[1]>-77.915
print('original text: minimum free gap',round(min(p['min'][1]+77.915 for p in text),5))

# 实际三角表面最近点，按源网格建树，翻面以矩阵求逆，避免仅凭物件包围盒判定。
objects={o.name:o for o in obs}
trees={}
for o in obs:
    a=o.data
    if a not in trees:
        trees[a]=BVHTree.FromPolygons([v.co for v in a.vertices],[tuple(t.vertices) for t in a.loop_triangles],all_triangles=True)
def mirrored(o,side):
    return side if o.name[4]=='C' else 1

def geometry(o,side):
    matrix=Matrix.Diagonal((float(mirrored(o,side)),1.,1.,1.)) @ o.matrix_world
    return trees[o.data],matrix.inverted()

def dist(ob,side,p):
    tree,inv=geometry(ob,side)
    return tree.find_nearest(inv@Vector(p))[3]

def line(points,step):
    for a,b in zip(points,points[1:]):
        n=ceil(hypot(b[0]-a[0],b[1]-a[1])/step)
        for k in range(n):
            yield (a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n)
    yield tuple(points[-1][:2])

def plan_clear(r,side,x,y):
    best=999.
    for q in boxes:
        cx,cy,cz=q['center']
        if q['room']!=r or (r=='R05' and q['group']=='S'):continue # 脚下的原讲台
        w,h,d=q['size']
        a=radians(q['yaw'])
        u=x*(side if q['group']=='C' else 1)-cx
        v=y-cy
        gap=hypot(max(0,abs(u*cos(a)+v*sin(a))-w/2),max(0,abs(-u*sin(a)+v*cos(a))-h/2))
        best=min(best,gap)
    return best

def check_route(r,tag,path,side):
    clearance=min(plan_clear(r,side,side*x,-s) for x,s in line(path,.025))
    print('path',side,tag,round(clearance,4))
    assert clearance>.30,(tag,side,clearance)

def capsule(r,path,side,z,height):
    # 沿藏点入口 20 mm 采样，胶囊轴 25 mm 采样，实测到三角网格面的最近距离。
    # 仅排除重新补回的讲台通行面。
    nearby=[]
    for o in obs:
        if not o.name.startswith(r+'_') or o.name.endswith('_Dais'):continue
        tree,inv=geometry(o,side)
        bounds=[o.matrix_world@Vector(p) for p in o.bound_box]
        xs=[p.x*mirrored(o,side) for p in bounds]
        ys=[p.y for p in bounds]
        nearby.append((tree,inv,min(xs)-.55,max(xs)+.55,min(ys)-.55,max(ys)+.55,o.name))
    best=(.55,'>.55')
    for x,s in line(path,.02):
        x,y=side*x,-s
        for tree,inv,x0,x1,y0,y1,name in nearby:
            if x<x0 or x>x1 or y<y0 or y>y1:continue
            n=ceil((height-.54)/.025)
            for i in range(n+1):
                p=inv@Vector((x,y,z+.27+(height-.54)*i/n))
                d=tree.find_nearest(p,best[0])[3]
                if d is not None and d<best[0]:best=(d,name)
    assert best[0]>.30,(path,best)
    return round(best[0],4)

targets={'R05-A':'FineBrassWeight','R05-B':'FineExercises_3','R05-C':'FineRedChalk',
         'R12-A':'CopperPress','R12-B':'Mother_1_3','R12-C':'OfferingBell'}
for side in (1,-1):
    for key,title in targets.items():
        item,x,s,z=level['ITEMS'][key]
        o=objects[key[:3]+'_C_'+title]
        d=dist(o,side,(side*x,-s,z))
        print('anchor',side,item,round(d,4))
        assert d<.025
    pairs=[o for o in obs if '_Wool_' in o.name or '_Mother_' in o.name]
    coords={(round(o.location.x*mirrored(o,side),4),round(o.location.y,4)) for o in pairs}
    assert len(coords)==len(pairs)==16
    assert sorted(Counter(o.data for o in pairs).values())==[1,3,3,3,3,3]
    # 每脚至少四个落底点，底面不跨出麻垫；在局部中缝处检查左右脚分离。
    gaps=[]
    for shoe in pairs:
        mat=shoe.matrix_world.to_3x3()
        a=shoe.data
        contact=[mat@v.co for v in a.vertices if v.co.z<.0001]
        assert min(v.co.z for v in a.vertices)>=-1e-6
        assert all(sum(1 for v in contact if v.x*s>0)>=4 for s in (-1,1))
        assert all(abs(v.x)<.151 and abs(v.y)<.134 and abs(v.x)+abs(v.y)<.261 for v in contact),shoe.name
        assert not any(a.vertices[i].co.x*a.vertices[j].co.x<0 for i,j in (e.vertices for e in a.edges)),shoe.name
        gaps.append(min(abs(v.co.x) for v in a.vertices))
    print('shoe sole contact',side,len(pairs),'min half-gap',round(min(gaps),5))
    assert sum('Mother_' in o.name for o in pairs)==1
    assert Counter(round(o.location.z,4) for o in pairs)=={.2213:6,.4413:6,.6613:4}
    assert coords=={(round(x,4),round(y,4)) for _,_,_,x,y,*_ in m['shoe_layout']()}
    # 物件离原烛台、活板和仪轨牌的矩形保守检查
    for r,tag,x,s,size in [('R05','LecternLamp',-4.3,75.9,.4),('R05','Sign',1.35,64.1,.52),
                          ('R12','Hatch',-4.7,29.6,.79),('R12','Sign',1.95,38.4,.55)]:
        gap=plan_clear(r,side,x*side,-s)
        assert gap>size,(tag,side,gap)
    check_route('R05','center',[p for p in level['MAIN_UP'] if 61<=p[1]<=79],side)
    check_route('R12','branch',level['BRANCH_LOW'],side)
    check_route('R12','hatch',next(p for k,_,p in level['SHORT'] if k=='活板'),side)
    patrol=next(p for k,f,p,_ in level['PATROL'] if f=='low' and p[0]==(2.,35.5))
    check_route('R12','patrol',patrol+patrol[:1],side)
    for r,name,x,s,z in level['HIDES']:
        if r not in ('R05','R12'):continue
        start=(0.,s) if '讲案' in name else (x,66.57) if '课桌' in name else (math.copysign(4.1,x),35.5)
        path=[start,(x,s)]
        check_route(r,name,path,side)
        print('mesh gap',side,name,capsule(r,path,side,z,1.02 if '课桌' in name else 1.62))
    # 烛群最大蜡半径，加上每根蜡烛在墙面方向的最远散布；铜杯或铃不穿原灯焰。
    for x in (-.95,.95):
        for tag in ('R12_C_SealedRegister','R12_C_OfferingBell'):
            assert min(dist(objects[tag],side,(x,-28.67,z)) for z in (1.76,1.83,1.94,2.06))>.269
print('PASS | module 50 | two sides | coordinates in m')
