import bpy, json, sys, os, re
from mathutils import Vector
D=sys.argv[sys.argv.index('--')+1]; inv=json.load(open('out/_inv.json',encoding='utf8'))
def run(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); bpy.context.view_layer.update(); R=[o for o in bpy.data.objects if not o.parent]
    for r in sorted(R,key=lambda o:o.name):
        M=[o for o in r.children_recursive if o.type=='MESH']
        if not M: print('IN',r.name,len(r.children_recursive)); continue
        P=[o.matrix_world@Vector(c) for o in M for c in o.bound_box]; a=[min(p[i] for p in P) for i in range(3)]; b=[max(p[i] for p in P) for i in range(3)]; t=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in M); q=inv.get(r.name); print('IN',r.name,'物件',len(M),'三角',t,'对数',bool(q and q['n']==len(M) and q['tri']==t),[round(v,2) for v in a],[round(v,2) for v in b],'材质',len({s.material.name for o in M for s in o.material_slots if s.material}),'子组',[c.name for c in r.children])
run(os.path.join(D,'整座神殿.fbx')); run(os.path.join(D,'分房间','R09_厨房.fbx'))
