"""Blender 后台复核。独立重建并在内存中读取基线，只在本目录输出检查图表。"""
from pathlib import Path
import bpy, math, sys, runpy, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from math import radians, cos, sin, sqrt, pi
HERE=Path(__file__).resolve().parent
D=HERE.parent
S=D.parents[1]
P=S.parent
mod=runpy.run_path(str(D/'build.py'))
LEVEL=runpy.run_path(str(S / 'Blender脚本' / 'src' / 'level_data.py'))
sc=bpy.context.scene
for o in list(sc.objects):
    bpy.data.objects.remove(o,do_unlink=True)
obs=mod['build']()
assert set(obs)==set(sc.objects)
print('5.3 / runtime',bpy.app.version_string,len(obs))

def arrays(me):
    v=np.array([tuple(p.co) for p in me.vertices],dtype=float)
    t=np.array([tuple(q.vertices) for q in me.loop_triangles],dtype=np.int32)
    return v,t


def components(me,verbose=False):
    v,t=arrays(me)
    parent=np.arange(len(v))
    def root(i):
        while i!=parent[i]:
            i=parent[i]
        return i
    for e in me.edges:
        a,b=e.vertices
        parent[root(a)]=root(b)
    sets=np.array([root(i) for i in range(len(v))])
    idx=sets[t[:,0]]
    tree=BVHTree.FromPolygons(v,t,all_triangles=True)
    pairs={(min(i,j),max(i,j)) for i,j in tree.overlap(tree) if i!=j}
    graph={i:{i} for i in set(idx)}
    crosses=set()
    for i,j in pairs:
        x,y=idx[i],idx[j]
        if x==y and not set(t[i])&set(t[j]):
            crosses.add(x)
            if len(crosses)<4:
                print('crossed triangles',tuple(t[i].tolist()),tuple(t[j].tolist()))
        graph[x].add(y)
        graph[y].add(x)
    vols=np.einsum('ij,ij->i',np.cross(v[t[:,0]],v[t[:,1]]),v[t[:,2]])/6
    assert min(np.bincount(idx,weights=vols)[list(graph)])>0
    todo=set(graph)
    pieces=[]
    while todo:
        start=todo.pop()
        visited={start}
        stack=[start]
        while stack:
            for obj in graph[stack.pop()]:
                if obj not in visited:
                    stack.append(obj)
                    visited.add(obj)
                    todo.discard(obj)
        pieces.append(visited)
    print(me.name,'parts',len(graph),'islands',len(pieces),'self crosses',len(crosses))
    if verbose or len(pieces)>1 or crosses:
        for x in sorted(pieces,key=len,reverse=True)[1:]:
            vv=v[np.isin(sets,list(x))]
            print('loose',len(x),vv.min(axis=0).round(3),vv.max(axis=0).round(3))
        for x in crosses:
            print('cross',v[sets==x].min(axis=0).round(3),v[sets==x].max(axis=0).round(3))
    return dict(parts=len(graph),islands=len(pieces),self_crossings=len(crosses),
                triangles=len(t),slots=len(me.materials),instances=me.users,
                min_triangle_m2=min(f.area for f in me.loop_triangles),
                size_m=(v.max(axis=0)-v.min(axis=0)).round(4).tolist())

meshes={o.data.name:o.data for o in obs}
counts={name:components(me) for name,me in meshes.items()}
print(counts)


assert all(k['islands']==1 and k['self_crossings']==0 for k in counts.values())
assert len(obs)==25 and len(meshes)==5
assert obs[-1].name=='R06_C_ThirdPewPrayer' and obs[-1].location==obs[5].location
assert sum('Prayer' in o.name for o in obs)==1
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
report={'Blender':bpy.app.version_string,'meshes':counts,
        'triangles':sum(r['instances']*r['triangles'] for r in counts.values()),
        'slots_with_instances':sum(r['instances']*r['slots'] for r in counts.values())}

def dump(path,content):
    path.write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def bbox(v):
    return v.min(axis=0),v.max(axis=0)


def collision_bounds():
    boxes=[]
    for o,(kind,label,x,y,yaw) in zip(obs,mod['placements']()):
        assert o.name=='R06_C_'+label
        v,_=arrays(o.data)
        lo,hi=bbox(v)
        def add(a,b):
            center=o.matrix_world@Vector((a+b)*.5)
            boxes.append(dict(room='R06',group='C',center=[round(s,6) for s in center],
                              size=(b-a).round(6).tolist(),yaw=yaw))
        if kind=='Pew':
            # 扶手与靠背并一盒，端花上方不额外拦人。跪垫按实高单立低盒。
            add(lo,np.array([hi[0],.386,1.022]))
            add(np.array([-1.085,.343,0]),np.array([1.085,.571,.164]))
        else:
            add(lo,hi)
    return boxes


boxes=collision_bounds()
if 'write' in args:
    dump(D/'colliders.json',boxes)
assert boxes==json.loads((D/'colliders.json').read_text(encoding='utf8'))
report['box_count']=len(boxes)


def clearances():
    # 对两种镜像的路线和碰撞盒做步长不超过10 mm的扫掠，再扣掉半步上界。
    paths={'main':[(x,s) for x,s,z in LEVEL['MAIN_UP'] if 79<=s<=118.2],
           'shortcut':next(p for n,f,p in LEVEL['SHORT'] if n=='走侧廊'),
           'patrol':next(p for n,f,p,_ in LEVEL['PATROL'] if n=='寻神者' and f=='up')}
    paths['patrol']=paths['patrol']+[paths['patrol'][0]]
    paths['runner']=[(0,79),(0,107)]
    paths['branch']=[(1.30,103.2),(6,103.2),(7.15,103.7),(7.7,104.9),(7.7,114.3),
                     (7.1,115.8),(5.6,116.75),(1.6,116.85),(.4,117.3),(0,118)]
    for k,(n,x,s,z) in LEVEL['ITEMS'].items():
        if k.startswith('R06-'):
            paths[k]=[(x,s)]*2
    for j,(_,_,x,s,a) in enumerate(p for p in LEVEL['POSTS'] if 104<p[3]<108 and p[1]=='up'):
        paths['post'+str(j+1)]=[(x,s)]*2
    for j,(code,_,x,s,z) in enumerate(t for t in LEVEL['HIDES'] if t[0]=='R06'):
        paths['hide'+str(j+1)]=[(x,s)]*2
    margins={}
    for mir in (1,-1):
        for tag,pts in paths.items():
            uv=np.concatenate([np.linspace(a,b,1+max(1,math.ceil(math.dist(a,b)*100)))
                               for a,b in zip(pts,pts[1:])])*np.array([mir,-1])
            best=100.
            for box in boxes:
                ang=radians(box['yaw']*mir)
                u=(uv-np.array(box['center'][:2])*[mir,1])@np.array([[cos(ang),-sin(ang)],[sin(ang),cos(ang)]])
                distance=np.maximum(np.abs(u)-np.array(box['size'][:2])*.5,0)
                best=min(best,np.linalg.norm(distance,axis=1).min())
            # 1.462 为基线中毯实测最大半宽，支毯另留折痕余量。
            radius={'runner':1.462,'branch':.72,'R06-B':.05}.get(tag,.30)
            margins[tag]=round(float(best-radius-.005),4)
            assert margins[tag]>0,(tag,best)
        report['front' if mir==1 else 'reverse']=margins.copy()
    print('Clearances',margins)
    return paths


paths=clearances()
# 从工作树模型按名读入；合集不覆盖原场景，所有变动只在内存中。
def surroundings():
    inv=json.loads((D.parent/'00_集成'/'baseline.json').read_text(encoding='utf-8-sig'))['R06']
    replace=json.loads((D/'replace.json').read_text(encoding='utf8'))['R06']
    removed=[n for n in inv if any(n.startswith(k) for k in replace)]
    assert len(removed)==20 and all(n.startswith('圣堂_长椅_') for n in removed)
    keep=[n for n,p in inv.items() if n not in removed and p['min'][2]<9.6
          and not n.startswith(('圣堂_地面','圣堂_门槛'))]
    with bpy.data.libraries.load(str(P/'模型'/'新地编_v0.2.blend'),link=False) as (src,dst):
        assert set(keep)<=set(src.objects)
        dst.objects=keep
    fixtures={}
    tested=0
    all_trees=[]
    for o in obs:
        v,t=arrays(o.data)
        v=v@np.array(o.matrix_world.to_3x3()).T+np.array(o.location)
        all_trees.append((o.name,*bbox(v),BVHTree.FromPolygons(v,t,all_triangles=True)))
    for o in dst.objects:
        M=o.matrix_basis.copy()
        par=o.parent
        while par:
            M=par.matrix_basis@M
            par=par.parent
        o.parent=None
        o.matrix_world=M
        v,t=arrays(o.data)
        v=v@np.array(M.to_3x3()).T+np.array(M.translation)
        lo,hi=bbox(v)
        a,b=bbox(np.array([M@Vector(p) for p in o.bound_box]))
        assert np.max(np.abs(a-inv[o.name]['min']))<.001,(o.name,a,inv[o.name]['min'])
        assert np.max(np.abs(b-inv[o.name]['max']))<.001,(o.name,b,inv[o.name]['max'])
        fixtures[o.name]=o
        tree=None
        for label,l,h,bvh in all_trees:
            if (h<lo).any() or (hi<l).any():
                continue
            if tree is None:
                tree=BVHTree.FromPolygons(v,t,all_triangles=True)
            hits=bvh.overlap(tree)
            assert not hits,(o.name,label,len(hits))
            tested+=1
    for i,(n,l,h,bvh) in enumerate(all_trees):
        for label,a,b,tree in all_trees[i+1:]:
            assert (b<l).any() or (a>h).any() or not bvh.overlap(tree),(label,n)
    report['baseline']={'removed':len(removed),'checked_obstacles':len(keep),
                        'box_candidates_triangle_tested':tested,'triangle_intersections':0}
    print('Existing obstacles',report['baseline'])
    return fixtures

if 'quick' not in args:
    fixtures=surroundings()


sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
import studio05
if 'catalogue' in args:
    studio05.catalogue(HERE,obs)


import fit05
if 'fit' in args:
    results=fit05.audit(obs,arrays)
    report['fit']=results
    report['kneel']=fit05.kneeling(obs,arrays)


if 'detail' in args:
    studio05.catalogue(HERE,obs,True)
if 'posture' in args:
    knees=report.get('kneel') or fit05.kneeling(obs,arrays)
    studio05.posture(HERE,obs,fit05,knees)
    studio05.seated_and_kneeling(HERE,obs,fit05,knees)
if 'slip' in args:
    studio05.catalogue(HERE,obs,'slip')


if 'plan' in args:
    studio05.plan(HERE,obs,paths,fixtures)


def aisle_checks():
    # 站立人偶转向 +X 后，平移穿过整排。包络再扩大至控制器带 skin 的直径。
    # 每段覆盖靠近外端最后一个座位的中心和鞋尖，比较实网格及控制器碰撞盒。
    rows=mod['ROWS']
    envelopes={}
    for h in fit05.HEIGHTS:
        human=fit05.Dummy(h,1.)
        verts=np.array(human.v)
        width=float(np.ptp(verts[:,0]))
        length=float(np.ptp(verts[:,1]))
        assert width<.60
        envelopes[str(h)]=dict(shoulders_m=round(width,4),standing_depth_m=round(length,4))
    summary=[]
    furniture=[]
    for o in list(obs)+list(fixtures.values()):
        if '圣毯' in o.name:
            continue
        v,t=arrays(o.data)
        v=v@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
        furniture.append((o.name,*bbox(v),BVHTree.FromPolygons(v,t,all_triangles=True)))
    for i,s in enumerate(rows):
        lo=s+.264
        hi=rows[i+1]-.571 if i+1<len(rows) else 103.2-.72
        center=(lo+hi)*.5
        if i==0:
            center=86.245  # 将行人留在东侧落地烛台北边
        y=-center
        a=np.array([-4.005,y-.30,8.])
        b=np.array([4.005,y+.30,9.90])
        v=[(x,y,z) for z in (a[2],b[2]) for y in (a[1],b[1]) for x in (a[0],b[0])]
        f=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
        sweep=BVHTree.FromPolygons(v,f)
        for label,l,h,tree in furniture:
            if (h<a).any() or (b<l).any():
                continue
            assert not sweep.overlap(tree),(i,label)
        for q in boxes:
            if q['yaw']==0:
                assert abs(y-q['center'][1])>.3+q['size'][1]/2,(i,q)
        summary.append(dict(row=i+1,center_y_m=round(y,5),depth_to_next_or_runner_m=round(hi-lo,4),
                            controller_margin_one_side_m=round(min(hi-center,center-lo)-.30,5)))
    return dict(widths=envelopes,swept_x_m=[-4.005,4.005],swept_width_m=.6,swept_height_m=1.90,
                rows=summary,intersections=0)


def prayer_check():
    # 签角紧贴板垫的夹缝，按模型分离精度保留极薄间隔。检验站姿和低机位朝向签面时的视线。
    slip=obs[-1]
    assert obs[5].name=='R06_C_Pew_E03' and slip.location==obs[5].location
    v,t=arrays(slip.data)
    q,tri=arrays(obs[5].data)
    tree=BVHTree.FromPolygons(q,tri,all_triangles=True)
    seam=min(tree.find_nearest(Vector(pt))[3] for pt in v)
    assert 0<=seam<.0005,seam
    all_mesh=[]
    for obj in obs[:-1]:
        if obj.location.x<=0 or abs(obj.location.y+89.53)>2:
            continue
        points,indices=arrays(obj.data)
        all_mesh.append(BVHTree.FromPolygons(points+np.array(obj.location),indices,all_triangles=True))
    target=slip.location+Vector((.268,.467,.170))
    offsets=[]
    for eye in [(2.25,-88.61,9.55),(2.57,-88.61,8.95),(3.12,-88.61,9.42)]:
        d=target-Vector(eye)
        assert all(tr.ray_cast(Vector(eye),d.normalized(),d.length)[0] is None for tr in all_mesh),eye
        offsets.append(eye)
    return dict(count=1,object_name=slip.name,eyelet_m=[round(v,4) for v in target],
                nearest_surface_mm=round(seam*1000,4),tested_clear_views=offsets)


def candle_rays():
    # 只检验新增家具是否截断基线可投影烛灯到地毯的线段。
    script=next((S/'Unity试走工程'/'Assets').rglob('RoomLights.cs')).read_text(encoding='utf-8-sig')
    lamps={}
    for line in script.splitlines():
        if 'new(6,' not in line or 'shadow:' not in line:
            continue
        values=line.split(',')
        name=values[1].strip().strip('"')
        x,s,z,r=[float(v.strip().rstrip('f')) for v in values[3:7]]
        lamps[name]=(Vector((x,-s,z)),r)
    assert len(lamps)==2
    rug=fixtures['圣堂_圣毯_01']
    v,t=arrays(rug.data)
    v=v@np.array(rug.matrix_world.to_3x3()).T+np.array(rug.matrix_world.translation)
    targets=np.concatenate([v,v[t].mean(axis=1)])
    nearby=[]
    for o in obs:
        if o.location.y>-100:
            continue
        points,polys=arrays(o.data)
        points=points@np.array(o.matrix_world.to_3x3()).T+np.array(o.location)
        nearby.append(BVHTree.FromPolygons(points,polys,all_triangles=True))
    result={}
    for name,(light,reach) in lamps.items():
        samples=0
        blocked=0
        for xyz in targets:
            ray=Vector(xyz)-light
            if ray.length>reach:
                continue
            samples+=1
            blocked+=any(tree.ray_cast(light,ray.normalized(),ray.length)[0] is not None for tree in nearby)
        result[name]=dict(range_m=reach,targets=samples,intercepted=blocked)
        assert samples>0 and blocked==0,result
    print('Light paths',result)
    return result


if 'fit' in args and 'quick' not in args:
    report['prayer']=prayer_check()
    report['candle_rays']=candle_rays()
    report['lateral']=aisle_checks()
    report['samples']=sum(len(a['stations_local_x_m'])*len(a['frames']) for q in results.values() for a in q)
    report['layout']={'mid_aisle_m':round(2*mod['MID']-counts['R06_Seating_Pew']['size_m'][0],4),
                      'pitch_min_m':min(np.round(np.diff(mod['ROWS']),5)),
                      'cross_aisle_m':round(mod['ROWS'][5]-mod['ROWS'][4]-.835,4),
                      'seat_depth_m':.44,'front_nominal_m':.445,'lean_back_deg':11}
    print('Final',report['triangles'],report['samples'],report['layout'],report['lateral'])
    dump(HERE/'checks.json',report)
