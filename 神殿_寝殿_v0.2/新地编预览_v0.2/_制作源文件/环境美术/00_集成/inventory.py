"""Read the saved front assembly in Blender without touching the approved files."""
from pathlib import Path
import bpy,json
from mathutils import Vector
P=Path(__file__).resolve().parent
S=P.parents[1]
bpy.ops.wm.open_mainfile(filepath=str(S.parent/'模型'/'新地编_v0.2.blend'),load_ui=False)
bpy.context.window.scene=bpy.data.scenes['整座神殿']
bpy.context.view_layer.update()
out={}
for root in sorted(bpy.context.scene.objects,key=lambda r:r.name):
    if root.parent or not root.name.startswith('R') or not root.name[1:3].isdigit():continue
    room=root.name[:3]; obs={}
    for o in sorted(root.children_recursive,key=lambda t:t.name):
        if o.type!='MESH': continue
        world=[o.matrix_world@Vector(i) for i in o.bound_box]
        obs[o.name]=dict(group=o.parent.name,location=[round(e,4) for e in o.matrix_world.translation],min=[round(min(i),4) for i in zip(*world)],max=[round(max(i),4) for i in zip(*world)],tri=sum(len(p.vertices)-2 for p in o.data.polygons),mat=[m.name for m in o.data.materials if m])
    out[room]=obs
    print(room,root.name,len(obs),sum(q['tri'] for q in obs.values()))
assert len(out)==15
(P/'baseline.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf-8')
