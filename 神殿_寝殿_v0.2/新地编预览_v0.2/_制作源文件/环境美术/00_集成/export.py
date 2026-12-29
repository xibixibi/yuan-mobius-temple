"""Build one art layer, tag it for the Unity importer, and export its editable .blend and engine FBX."""
import sys,re,json,os,math,hashlib,runpy,traceback
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
P=Path(__file__).resolve().parent
A=P.parent; S=A.parent; U=S/'Unity试走工程'
ID=sys.argv[sys.argv.index('--')+1]
HERE=next(A.glob(ID+'_*/build.py')).parent
sys.path[:0]=[str(HERE),str(P),str(S/'Blender脚本'/'src')]
def read(p,default=None):
    return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else default
base=read(P/'baseline.json')
models=U/'Assets'/'Environment'/'Models'
cache=U/'Build'/'ArtSources'
for folder in [models,cache]:folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
runner=runpy.run_path(str(HERE/'build.py'),run_name='author_'+ID)
runner['build']()
scene=bpy.context.scene
bpy.context.view_layer.update()
nodes=sorted([o for o in scene.objects if o.type=='MESH'],key=lambda o:o.name)
assert nodes, 'Empty asset layer'
info=dict(module=ID,objects=[],remove=[],boxes=read(HERE/'colliders.json',[]))
for room,prefixes in read(HERE/'replace.json',{}).items():
    for prefix in prefixes:
        matches=[x for x in base[room] if x.startswith(prefix)]
        assert matches,(room,prefix)
        for name in matches:info['remove'].append(dict(room=room,name=name))
allowed=set('Ashlar Ivory Marble Basalt Verdant Plaster Midnight Earth Oak Walnut Ebony Honey Bark Leather Gilt BrightGold Bronze Brass Copper Iron Silver Patina Wine Scarlet Indigo Linen Pearl Cord Parchment Ink Wax Flame Runner PassageRunner Oculus HoistGlass Statuary Vein Membrane Fibre'.split())|{f'Fresco{i:02d}' for i in range(1,9)}
def tri(me):return len(me.loops)-2*len(me.polygons)
def bounds(obj):
    return np.array([obj.matrix_world@Vector(v) for v in obj.bound_box],dtype='d')
def save(filepath):
    for s in bpy.data.screens:
        for a in s.areas:
            if a.type=='FILE_BROWSER' and a.spaces.active.params:a.spaces.active.params.directory=b"//"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath),compress=True,copy=True)
# Normals are authored in the DCC. Bake modifiers without collapsing the authors' editable source.
dg=bpy.context.evaluated_depsgraph_get()
for o in nodes:
    if o.modifiers:
        mesh=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg,preserve_all_data_layers=True)
        o.modifiers.clear();o.data=mesh
    if o.parent:
        M=o.matrix_world.copy();o.parent=None;o.matrix_world=M
    if o.matrix_world.to_3x3().determinant()<0:
        M=Matrix.Diagonal((-1,1,1,1))
        o.data=o.data.copy();o.data.transform(M);o.data.flip_normals();o.matrix_world=o.matrix_world@M
    assert re.match('^R(0[1-9]|1[0-5])_(S|C|A|B|D[234])_',o.name),o.name
    assert tri(o.data)>0 and o.data.materials[:],o.name
    for mat in o.data.materials:
        assert mat and mat.name in allowed,(o.name,mat and mat.name)
bpy.context.view_layer.update()
# Close the poles of turned pins and balls before decimation. The source
# tools emit a ring of coincident vertices at radius zero. FBX importers
# disagree on these zero-area faces, so collapse only the zero-length edges.
if ID in ('00','17','18','19','25'):
    for mesh in {o.data for o in nodes}:
        bm=bmesh.new();bm.from_mesh(mesh)
        before=tri(mesh)
        bmesh.ops.dissolve_degenerate(bm,dist=1.5e-6,edges=list(bm.edges))
        bm.normal_update()
        bm.to_mesh(mesh);bm.free();mesh.update()
        if before!=tri(mesh):
            print('Collapsed poles',mesh.name,before,tri(mesh))
    bpy.context.view_layer.update()
# Keep LOD0 editable at true scale. Lower-detail meshes are generated separately for the engine.
scene.name='Env'+ID
save(cache/f'Env{ID}.blend')
originalNames={o:o.name for o in nodes}
lods={}
lowdict={}
if '--no-lod' not in sys.argv:
    for o in list(nodes):
        m=o.data
        if tri(m)<2800 or o.name[4:5] in 'ABD' or any(ma.name.startswith(('Fresco','Oculus','HoistGlass','Flame','Runner','PassageRunner')) for ma in m.materials): continue
        if m not in lowdict:
            lo=o.copy();scene.collection.objects.link(lo)
            # Protect boundaries at high-curvature detail. The authored mesh always remains at arm's length.
            mod=lo.modifiers.new('Distance polish','DECIMATE')
            mod.decimate_type='COLLAPSE';mod.ratio=0.52 if tri(m)<12000 else 0.43
            mod.use_collapse_triangulate=True
            bpy.context.view_layer.update()
            reduced=bpy.data.meshes.new_from_object(lo.evaluated_get(dg),depsgraph=dg)
            bpy.data.objects.remove(lo,do_unlink=True)
            lowdict[m]=reduced if tri(reduced)>0 and tri(reduced)<tri(m)*.83 else None
        if lowdict[m] is None:continue
        lo=o.copy();lo.data=lowdict[m];scene.collection.objects.link(lo)
        lods[lo]=o;nodes.append(lo)
bpy.context.view_layer.update()
# Make one-to-one names even when the original used Blender's .001 suffixes.
terms={o:f'Y{ID}_{k:05d}' for k,o in enumerate(nodes)}
masters={}
for o in nodes:
    name=originalNames[lods.get(o,o)]
    room,state,_=name.split('_',2)
    b=bounds(o)
    assert np.isfinite(b).all(),name
    def unity(v):return [round(float(v[i]),5) for i in (0,2,1)]
    bmin,bmax=b.min(axis=0),b.max(axis=0)
    template=masters.setdefault(o.data,o)
    assert tuple(m.material for m in o.material_slots)==tuple(m.material for m in template.material_slots)
    pos,ori,sca=o.matrix_world.decompose()
    info['objects'].append(dict(name=name,room=room,state=state,node=terms[o],center=unity(.5*(bmax+bmin)),
        source=terms[template],position=unity(pos),rotation=[-ori.x,-ori.z,-ori.y,ori.w],scale=unity(sca),
        size=unity(bmax-bmin),tri=tri(o.data),mats=[m.name for m in o.data.materials],lod=1 if o in lods else 0,main=terms[lods.get(o,o)]))
    o.name=terms[o]
# The old loop uses Unity world +X east,+Y up,+Z north. Keep the same FBX basis transform.
G=Matrix(((-1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1)))
Gi=G.inverted()
for mesh in {o.data for o in nodes}:
    # Unity's FBX ear clipping rejected several strongly folded quads on
    # the hand, altar, damaged wood and cabinet. Pass Blender's explicit
    # triangles to the player. Do this after saving editable .blend files.
    if originalNames[lods.get(masters[mesh],masters[mesh])] in {
        'R06_S_Mensa','R06_S_EastSupplicant','R01_C_WardrobeDoors','R03_C_SplinteredHorse'}:
        before=tri(mesh)
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3],
                              quad_method='BEAUTY',ngon_method='BEAUTY')
        bm.to_mesh(mesh);bm.free()
        mesh.update()
        assert tri(mesh)==before and all(p.loop_total==3 for p in mesh.polygons)
    mesh.transform(G);mesh.update()
for o in nodes:o.matrix_world=G@o.matrix_world@Gi
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
root=bpy.data.objects.new('Layer'+ID,None);scene.collection.objects.link(root);root.select_set(True)
for o in masters.values():
    o.parent=root;o.hide_viewport=False;o.hide_set(False);o.select_set(True)
bpy.context.view_layer.objects.active=root
tmp=cache/f'Env{ID}.fbx'
bpy.ops.export_scene.fbx(filepath=str(tmp),use_selection=True,object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL',use_space_transform=False,bake_space_transform=False,mesh_smooth_type='OFF',use_mesh_modifiers=False,use_custom_props=False,use_tspace=False,path_mode='STRIP',embed_textures=False,bake_anim=False,add_leaf_bones=False)
assert tmp.stat().st_size<100_000_000,'Split this module for source control'
info['sha256']=hashlib.sha256(tmp.read_bytes()).hexdigest()
tmp.replace(models/tmp.name)
(models/f'Env{ID}.json').write_text(json.dumps(info,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print('EXPORTED',ID,'nodes',len(nodes),'lod',len(lods),'tri',sum(q['tri'] for q in info['objects'] if not q['lod']),'removed',len(info['remove']),'colliders',len(info['boxes']),'MB',round((models/tmp.name).stat().st_size/1e6,2))
