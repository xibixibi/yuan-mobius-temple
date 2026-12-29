"""Run from a clean Blender process. Check the saved master and the reusable library on disk."""
from pathlib import Path
import bpy,sys,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path(__file__).resolve().parent
A=p.parent
U=A.parent/'Unity试走工程'
dst=Path(sys.argv[sys.argv.index('--')+1])
f=dst/'神殿环境_总装.blend'
assert f.is_file(),f
bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False)
s=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
def require(condition,title):
    if not condition:raise RuntimeError(title)
    print('PASS',title)
require(len(bpy.data.scenes)==1 and s.name=='神殿 · 环境重制','one master, no leftover demo scenes')
require(len([o for o in s.objects if o.type=='EMPTY' and o.parent is None and o.name[:1]=='R' and o.name[1:3].isdigit()])==15,'15 room anchors')
require(len([o for o in s.objects if o.type=='CAMERA' and o.get('YuanShot')])>=15,'player-view camera set')
lights=[o for o in s.objects if o.type=='LIGHT']
require(len(lights)==60 and all(o.data.type=='POINT' and o.data.use_custom_distance and 0<o.data.cutoff_distance<=5 for o in lights),'60 preview anchors, point lights only, no sun')
images=[i for i in bpy.data.images if i.source=='FILE']
require(len(images)>=14 and all(i.packed_file for i in images),'packed art and scan inputs')
base=json.loads((p/'baseline.json').read_text(encoding='utf8'))
defaultVis={o.name:o.visible_get() for o in s.objects}
# Hidden collections are not evaluated by the dependency graph until made visible.
hiddenCols=[c for c in bpy.data.collections if c.hide_viewport and c.name.startswith('R')]
for col in hiddenCols:col.hide_viewport=False
bpy.context.view_layer.update()
total=0;states=0;hidden=0;layers=0;replaced=0
for data in sorted((U/'Assets/Environment/Models').glob('Env*.json')):
    module=json.loads(data.read_text(encoding='utf8'))
    for old in module['remove']:
        assert old['name'] not in s.objects,old
        replaced+=1
    for r in module['objects']:
        if r['lod']:continue
        total+=1
        ob=s.objects[r['name']]
        assert ob.get('YuanSource')==module['module'],ob.name
        assert ob.get('YuanState')==r['state'] and ob.get('YuanRoom')==r['room']
        assert not ob.library and ob.type=='MESH'
        assert len(ob.data.loops)-2*len(ob.data.polygons)==r['tri'],r['name']
        assert [m.name for m in ob.data.materials]==r['mats'],(ob.name,[m.name for m in ob.data.materials],r['mats'])
        assert all(m.node_tree for m in ob.data.materials)
        assert ob.matrix_world.to_3x3().determinant()>0
        if r['state'] in ('B','D2','D3','D4'):
            assert not defaultVis[ob.name] and ob.hide_render,ob.name
            hidden+=1
        else:
            assert defaultVis[ob.name] and not ob.hide_render,ob.name
        if r['state'] not in ('C','S'):states+=1
        corners=[ob.matrix_world@Vector(q) for q in ob.bound_box]
        mid=sum(corners,Vector((0,0,0)))/8
        assert (mid-Vector([r['center'][i] for i in (0,2,1)])).length<.00009,(ob.name,mid,r['center'])
    layers+=1
require(total>0 and states>0 and hidden>0,f'{layers} layers, {total} meshes, {states} state meshes, {hidden} hidden, {replaced} replacements')
for col in hiddenCols:col.hide_viewport=True
bpy.context.view_layer.update()
# Check the actual room surfaces, in all octants. Camera may not see the sky through a missing polygon.
allowed=[o for o in s.collection.children['R01_寝殿'].all_objects if o.type=='MESH' and o.visible_get()]
print('RAY TARGETS',len(allowed))
verts=[];faces=[]
for ob in allowed:
    ex=ob.evaluated_get(dg);me=ex.data
    start=len(verts)
    verts.extend((ob.matrix_world@v.co) for v in me.vertices)
    faces.extend([tuple(i+start for i in f.vertices) for f in me.polygons])
tree=BVHTree.FromPolygons(verts,faces)
del verts,faces
lost=[]
for cx,cy in [(0,-8.5),(-2.3,-10.7),(2.3,-6.6)]:
    for step in range(9):
        elevation=math.radians(20+step*8.75)
        for az in range(0,360,2):
            a=math.radians(az)
            direction=Vector((math.cos(a)*math.cos(elevation),math.sin(a)*math.cos(elevation),math.sin(elevation)))
            hit=tree.ray_cast(Vector((cx,cy,14.62)),direction,23)
            if hit[0] is None:lost.append([cx,cy,step,az])
require(not lost,'4860 upward rays tested. Escaped '+str(len(lost))+', first misses '+str(lost[:9]))
lib=dst/'构件库'
require((lib/'blender_assets.cats.txt').is_file(),'named Blender library catalogs')
items=0
for b in lib.glob('*.blend'):
    with bpy.data.libraries.load(str(b),assets_only=True) as (origin,unused):
        items+=len(origin.collections)+len(origin.materials)
require(items>=layers,'reusable assets: '+str(items))
channel={'__name__':'inspection'}
exec(compile((p/'state_controls.py').read_text(encoding='utf8'),'state_controls.py','exec'),channel)
def read_switch(side,num,light):
    channel['set_state'](side,num,light)
    bpy.context.view_layer.update()
    for o in s.objects:
        state=o.get('YuanState')
        if state:
            expect=state in ('S','C',side) or (state.startswith('D') and int(state[1:])<=num)
            assert (o.visible_get() and not o.hide_render)==expect,o.name
            if state=='C':
                assert (o.matrix_world.to_3x3().determinant()<0)==(side=='B')
snap={o.name:o.matrix_world.copy() for o in s.objects if o.type=='MESH' and o.visible_get()}
for side,num,light in [('B',4,'Night'),('B',0,'Dawn'),('A',3,'Night'),('A',0,'Dawn')]:
    read_switch(side,num,light)
for n,m in snap.items():
    assert max(abs(t) for row in (m-s.objects[n].matrix_world) for t in row)<.00003,n
require(True,'repeated side change, D0/D3/D4, sky preset and original transforms restored')
print('MASTER READY',f.name)
