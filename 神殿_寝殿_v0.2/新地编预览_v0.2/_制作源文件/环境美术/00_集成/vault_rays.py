"""DCC overhead leakage test. Cast hemisphere grids through the actual saved visible room sets."""
import sys,math,json,collections,re,csv
import bpy
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:]
dst=Path(args[0])
bpy.ops.wm.open_mainfile(filepath=str(dst/'神殿环境_总装.blend'),load_ui=False)
scene=bpy.context.scene
P=Path(__file__).resolve().parent
U=P.parents[1]/'Unity试走工程'
table=json.loads((U/'Assets/新地编/data.json').read_text(encoding='utf8'))
room={r['code']:r for r in table['rooms']}
cones={}
for c,r in room.items():
    first={c}|set(r['adj'].split())
    masks=first|{e for i in first for e in room[i]['adj'].split()}
    source=(U/'Assets/Scripts/TempleLoop.cs').read_text(encoding='utf8')
    for observer,target in re.findall(r'visible\[(\d+)\]\s*\|=\s*1\s*<<\s*(\d+)',source):
        if int(observer)+1==int(c[1:]):masks.add('R%02d'%(int(target)+1))
    cones[c]=[c]+sorted(masks-{c})
def volume(collection):
    verts=[];faces=[]
    for o in collection.all_objects:
        if o.type!='MESH' or not o.visible_get():continue
        if max(o.dimensions)<.3:continue
        mat=o.matrix_world
        offset=len(verts);mesh=o.data
        verts.extend(mat@v.co for v in mesh.vertices)
        faces.extend(tuple(offset+i for i in t.vertices) for t in mesh.loop_triangles)
    return BVHTree.FromPolygons(verts,faces,all_triangles=True)
trees={coll.name[:3]:volume(coll) for coll in scene.collection.children if coll.name[:3] in room}
def samples():
    points=[]
    for c,r in room.items():points.append((c,'landing',r['x'],-r['s'],r['z']+1.6))
    shots=(U/'Assets/Scripts/Lighting/StudioViews.cs').read_text(encoding='utf-8-sig')
    for j,xyz in enumerate(re.findall(r'new Vector3\(([^)]+)\),\s*new Vector3',shots),1):
        x,z,y=map(float,xyz.replace('f','').split(','))
        points.append((f'R{j:02d}','camera',x,y,z))
    # Densely sample the nave, well rooms, the cross-aisles and changes of level.
    extra={1:[(0,8.5,13),(2.22,8.5,13),(-2.4,5.1,13)],2:[(-3.12,21.5,13)],3:[(0,38,8),(5.2,35,11)],4:[(2.94,51,8),(-3.4,57,8)],5:[(-1.3,72.4,8)],6:[(0,86,8),(0,93,8),(2.5,103,8),(-8.2,95,8),(8.45,84,8),(0,110,9.05),(-1.55,116.5,8),(2.99,100.66,21.52),(2.20,92.72,17.45)],7:[(3.8,124.5,6)],8:[(-6.3,102,0)],9:[(3,48,3.2)],10:[(1.5,60.5,1.6)],11:[(12.6,73.4,0),(-9.8,77,0)],12:[(2.15,34,0)],13:[(4.6,36,-7.8)],14:[(0,9.32,-9),(3.2,20,-9)],15:[(7,57,-5.5)]}
    for n,poses in extra.items():
        for j,(x,s,z) in enumerate(poses):
            points.append((f'R{n:02d}','detail'+str(j),x,-s,z+1.6))
    return points
def course():
    for el in range(0,90):
        pitch=math.radians(el)
        for az in range(0,360):
            yaw=math.radians(az)
            yield az,el,Vector((math.cos(yaw)*math.cos(pitch),math.sin(yaw)*math.cos(pitch),math.sin(pitch)))
    yield 0,90,Vector((0,0,1))
grid=list(course())
dense=[(a,e,Vector((math.cos(math.radians(a))*math.cos(math.radians(e)),math.sin(math.radians(a))*math.cos(math.radians(e)),math.sin(math.radians(e))))) for a in range(360) for e in range(0,90)]+[(0,90,Vector((0,0,1)))]
summary=collections.defaultdict(lambda:[0,0])
with (dst/'抬头检查.csv').open('w',encoding='utf-8-sig',newline='') as out,(dst/'未命中明细.csv').open('w',encoding='utf-8-sig',newline='') as out2:
    tab=csv.writer(out);tab.writerow(['room','sample','x','y','z','rays','open','outside'])
    detail=csv.writer(out2);detail.writerow(['room','sample','x','y','z','azimuth','elevation','occludedBy'])
    for c,tag,*loc in samples():
        orig=Vector(loc);miss=0;outside=0
        rays=dense if c=='R06' else grid
        for az,el,direction in rays:
            if any(trees[i].ray_cast(orig,direction,90)[0] is not None for i in cones[c]):continue
            # Only the two laundry yards are intentionally open to the sky.
            # R10 looks straight out into R11 across its 2.20 m by 3.90 m portal.
            # Count only rays proven to cross both faces within the clear lower doorway.
            exits=False
            if c=='R10' and direction.y<-.01:
                for plane in [-67.0,-67.5,-68.0]:
                    q=orig+direction*((plane-orig.y)/direction.y)
                    if not(abs(q.x)<1.10 and 0<q.z<3.9-.92*(abs(q.x)/1.10)**2):break
                else:exits=True
            # The 5 open arcade bays separate the enclosed southern half
            # of R11 and its open northern yard. They are not roof cracks.
            if c=='R11' and orig.y< -79.4 and direction.y>.01:
                q=orig+direction*((-79-orig.y)/direction.y)
                if min(abs(q.x-u) for u in (-9.6,-4.8,0,4.8,9.6))<2.0 and 0<q.z<5.95:exits=True
            if exits or (c=='R11' and -79.4<=orig.y<=-67.5):outside+=1
            else:
                miss+=1
                obstructions=[(hit[3],n) for n,m in trees.items() if n not in cones[c] and (hit:=m.ray_cast(orig,direction,115))[0] is not None]
                detail.writerow([c,tag,*loc,az,el,min(obstructions)[1] if obstructions else 'Open'])
        tab.writerow([c,tag,*loc,len(rays),miss,outside])
        summary[c][0]+=len(rays);summary[c][1]+=miss
print('HEMISPHERE_RAYS',sum(v[0] for v in summary.values()),'UNEXPECTED',sum(v[1] for v in summary.values()))
print({k:v[1] for k,v in summary.items() if v[1]})
if '--strict' in args:assert not any(v[1] for v in summary.values())
