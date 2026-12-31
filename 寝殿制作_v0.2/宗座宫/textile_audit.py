"""Read-only LOD0 inspection. blender -b --factory-startup -P textile_audit.py"""
from pathlib import Path
import bpy, json, re
import numpy as np
from collections import Counter

root = Path(__file__).resolve().parent
models=root.parent/'U'/'Assets'/'Environment'/'Models'
needle = re.compile(r'curtain|cloth|embroid|banner|drape|hanging|tapestr|pillow|rug|carpet|textile|linen|velvet|silk|woven|fringe|fabric|blanket|\bsash|bedd|dorsal|velum|织|布|帘|缎|毯|帷|幔|衾|裙|旗|帐|袍|绒|巾|枕|被褥|床单',re.I)
retired = set()
def inspect(f, names=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=str(f))
    for obj in bpy.data.objects:
        if obj.type!='MESH': continue
        if names is None:
            parent = obj.parent.name if obj.parent else '-'
            if obj.name in retired or parent.startswith('R01'):continue
            if not parent.startswith('R15') and not needle.search(obj.name+' '+' '.join(m.name for m in obj.data.materials if m)):continue
            entry=[parent+'/'+obj.name]
        else:
            entry=names.get(obj.name,[])
            if not entry:continue
        mesh=obj.data
        # Merge split UVs and normal seams at one micron. Count boundaries
        # on the full object before selecting the associated material.
        pos=np.empty((len(mesh.vertices),3),dtype=np.float32)
        mesh.vertices.foreach_get('co',pos.ravel())
        _,ix=np.unique(np.rint(pos*1e6).astype('int64'),axis=0,return_inverse=True)
        ix=ix.ravel()
        face_count=Counter()
        parents={}
        for t in mesh.polygons:
            mat=mesh.materials[t.material_index].name if mesh.materials else '-'
            for a,b in t.edge_keys:
                k=tuple(sorted((ix[a],ix[b])))
                if k[0]==k[1]:continue
                face_count[k]+=1
                parents[k]=mat
        exposed=Counter(parents[k].split('.')[0] for k,v in face_count.items() if v==1)
        for name in entry:
            labels=','.join(m.name.split('.')[0] for m in mesh.materials if m)
            rows.append((f.stem,name,labels,str(len(mesh.polygons)),str(sum(exposed.values())),','.join(f'{k}={v}' for k,v in sorted(exposed.items())) or '—'))
rows=[]
for f in sorted(models.glob('Env*.json')):
    d=json.loads(f.read_text('utf-8-sig'))
    retired.update(obj['name'] for obj in d.get('remove',[]))
    names={}
    for o in d.get('objects',[]):
        if o.get('lod')!=0 or o.get('room')=='R01':continue
        if o.get('room')!='R15' and not needle.search(o['name']+' '+str(o['mats'])):continue
        names.setdefault(o.get('source') or o['node'],[]).append(o['name'])
    if names:inspect(f.with_suffix('.fbx'),names)
inspect(models.parent.parent/'新地编'/'整座神殿.fbx')
with (root/'其他房间织物边界.tsv').open('w',encoding='utf-8-sig') as w:
    print('源件','LOD0 对象','材质','多边形','开边','对应材质和开边数',sep='\t',file=w)
    for row in sorted(rows):print(*row,sep='\t',file=w)
print(len(rows),'candidates inspected')

