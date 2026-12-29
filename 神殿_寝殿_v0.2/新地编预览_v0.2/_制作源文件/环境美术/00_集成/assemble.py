"""Assemble a standalone, editable DCC scene + Blender asset library from source, never in place."""
from pathlib import Path
import re,sys,math,json,uuid,collections,csv
import bpy
from mathutils import Vector,Matrix
P=Path(__file__).resolve().parent
A=P.parent
S=A.parent
U=S/'Unity试走工程'
base=S.parent/'模型'/'新地编_v0.2.blend'
target=Path(sys.argv[sys.argv.index('--')+1]).resolve()
target.mkdir(parents=True,exist_ok=True)
data=U/'Assets'/'Environment'
cache=U/'Build'/'ArtSources'
modules=[json.loads(f.read_text(encoding='utf8')) for f in sorted((data/'Models').glob('Env*.json'))]
assert modules
bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False)
D=bpy.data
scene=D.scenes['整座神殿']
bpy.context.window.scene=scene
for s in list(D.scenes):
    if s!=scene:D.scenes.remove(s)
bpy.context.preferences.filepaths.save_version=0
scene.name='神殿 · 环境重制'
for o in list(scene.objects):
    if o.type in ('CAMERA','LIGHT'):D.objects.remove(o,do_unlink=True)
for mod in modules:
    for retired in mod['remove']:
        name=retired['name']
        ob=scene.objects[name]
        assert ob.type=='MESH' and ob.parent.name.startswith(retired['room']+'_') and not ob.children
        D.objects.remove(ob,do_unlink=True)
for name in ['位置点','路线']:
    scene.collection.children[name].hide_viewport=True
    scene.collection.children[name].hide_render=True
D.orphans_purge(do_recursive=True)
roomMap={c.name[:3]:c for c in scene.collection.children if c.name.startswith('R')}
rootColl={}
for code,room in roomMap.items():
    art=D.collections.new(code+' · 精修')
    room.children.link(art);rootColl[code]=art
    for o in room.all_objects:
        if o.type=='EMPTY':o.hide_set(True)
assert len(roomMap)==15
def nums(text):
    return [float(v.strip().removesuffix('f')) for v in text.split(',')]
palette={}
text=(U/'Assets'/'Editor'/'EnvPalette.cs').read_text(encoding='utf-8-sig')
for name,values in re.findall(r'\["(\w+)"\]\s*=\s*new\(([\d.,f\s]+)\)',text):
    mode,r,g,b,*gloss=nums(values)
    palette[name]=(int(mode),(r,g,b),gloss[0] if gloss else .23)
assert 'Midnight' in palette
palette.update({'Oculus':(20,(.22,.35,.48),.74),'HoistGlass':(20,(.19,.26,.43),.73),'Vein':(18,(.112,.014,.019),.59),
    'Membrane':(18,(.21,.028,.036),.67),'Fibre':(18,(.355,.055,.037),.48)})
scan={2:'Limestone',4:'Oak',13:'Oak',5:'Slate',6:'Linen',10:'Velvet',11:'Linen'}
mats={};imgs={}
def image(name):
    if name not in imgs:
        f=data/name
        im=D.images.load(str(f),check_existing=True)
        im.pack();im.filepath='//贴图/'+f.name
        imgs[name]=im
    return imgs[name]
def mat(name):
    if name in mats:return mats[name]
    fresco=name.startswith('Fresco')
    m=D.materials.new('编辑临时_'+name)
    if not m.node_tree:m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.location=(450,200)
    nt.nodes.get('Material Output').location=(780,200)
    k,c,g=palette['Plaster' if fresco else name]
    m.diffuse_color=(*c,1)
    bs.inputs['Base Color'].default_value=(*c,1)
    bs.inputs['Roughness'].default_value=max(.12,1-g)
    if k in {8,16}:bs.inputs['Metallic'].default_value=.81 if k==16 else .61
    if k in {10,11}:bs.inputs['Sheen Weight'].default_value=.37
    if k==20:bs.inputs['Transmission Weight'].default_value=.45
    if name=='Flame':
        bs.inputs['Emission Color'].default_value=(*c,1)
        bs.inputs['Emission Strength'].default_value=3
    def node(t,x,y,label):
        item=nt.nodes.new('ShaderNode'+t);item.location=(x,y);item.label=label
        return item
    link=nt.links.new
    if fresco:
        tex=node('TexImage',-410,240,'木板蛋彩 · 原作全幅')
        tex.image=image('Fresco/'+name+'.jpg')
        w,h=tex.image.size;ratio=w/h;panel=.72
        height=min((panel-.046*panel)/ratio,1-.046*panel)
        scale=(panel/(height*ratio),1/height,1)
        uv=node('TexCoord',-1000,210,'曲面画芯 UV')
        fit=node('Mapping',-760,210,'整幅等比 · 面板比例 0.72')
        fit.inputs['Scale'].default_value=scale
        fit.inputs['Location'].default_value=((1-scale[0])/2,(1-scale[1])/2,0)
        link(uv.outputs['UV'],fit.inputs['Vector'])
        link(fit.outputs['Vector'],tex.inputs['Vector'])
        tex.extension='CLIP'
        blend=node('MixRGB',60,250,'群青与画边')
        blend.inputs[1].default_value=(.022,.046,.139,1)
        link(tex.outputs['Alpha'],blend.inputs[0]);link(tex.outputs['Color'],blend.inputs[2])
        link(blend.outputs[0],bs.inputs['Base Color'])
    elif k in scan:
        surface='Plaster' if name in {'Plaster','Midnight'} else scan[k]
        span={'Oak':1.04,'Velvet':.31,'Linen':.31,'Plaster':2.8,'Limestone':1.65,'Slate':2.35}[surface]
        tc=node('TexCoord',-1150,20,'局部坐标 · 米')
        sc=node('VectorMath',-940,20,'材质重复尺度');sc.operation='SCALE'
        sc.inputs['Scale'].default_value=1/span
        link(tc.outputs['Object'],sc.inputs[0])
        al=node('TexImage',-680,10,surface+' · 扫描固有色')
        al.image=image('Surfaces/'+surface+'_Albedo.jpg')
        al.projection='BOX';al.projection_blend=.3
        link(sc.outputs[0],al.inputs[0])
        tint=node('MixRGB',-195,200,'保留手工配色');tint.blend_type='OVERLAY';tint.inputs[0].default_value=.355
        tint.inputs[1].default_value=(*c,1)
        link(al.outputs['Color'],tint.inputs[2]);link(tint.outputs[0],bs.inputs['Base Color'])
        relief=node('Bump',-115,-100,'微表面 · 预览')
        relief.inputs['Strength'].default_value=.26;relief.inputs['Distance'].default_value=.004
        link(al.outputs['Color'],relief.inputs['Height']);link(relief.outputs['Normal'],bs.inputs['Normal'])
    m['YuanMaterial']=name
    mats[name]=m
    return m
# Preload scan references, including the floor and carpet, even when the base object retained its own shader.
for surface in ['Limestone','Linen','Oak','Plaster','Slate','Velvet']:
    image('Surfaces/'+surface+'_Albedo.jpg').use_fake_user=True
for m in ('Ashlar','Ivory','Marble','Basalt','Verdant','Plaster','Earth','Leather','Ebony','Bark','Bronze','Scarlet','Indigo','Cord','Parchment','Iron','Wax','Midnight','Ink','Honey','Patina','Silver','Copper'):
    mat(m).use_fake_user=True
stateWords={'C':'随面','S':'固定','A':'正面','B':'反面','D2':'潮痕','D3':'纤维','D4':'筋膜'}
groups={}
registry={}
for mod in modules:
    ident=mod['module']
    path=cache/('Env'+ident+'.blend')
    rows=[r for r in mod['objects'] if not r['lod']]
    originals=[r['name'] for r in rows]
    moduleName=next(A.glob(ident+'_*')).name
    with D.libraries.load(str(path),link=False) as (source,loaded):
        assert set(originals)<=set(source.objects)
        loaded.objects=originals
    for obj,r in zip(loaded.objects,rows):
        room=r['room'];state=r['state']
        assert obj.name==r['name'],(obj.name,r['name'])
        assert len(obj.data.materials)==len(r['mats'])
        for idx,n in enumerate(r['mats']):obj.data.materials[idx]=mat(n)
        key=(ident,room,state)
        if key not in groups:
            group=D.collections.new(room+' · '+moduleName+' · '+stateWords[state])
            rootColl[room].children.link(group)
            groups[key]=group
        groups[key].objects.link(obj)
        anchor=scene.objects[room+('_内容_翻面' if state=='C' else '_壳_不动')]
        # Parent transforms in the approved DCC master are identities for a front-side assembly.
        assert (anchor.matrix_world.translation).length<.0001
        obj.parent=anchor
        obj['YuanSource']=ident;obj['YuanRoom']=room;obj['YuanState']=state
        obj['YuanVariant']=stateWords[state]
        obj.hide_render=state in {'B','D2','D3','D4'}
        if obj.hide_render:groups[key].hide_viewport=True;groups[key].hide_render=True
        registry[obj.name]=r
    print('LAYER',ident,len(rows))
bpy.context.view_layer.update()
D.orphans_purge(do_recursive=True)
for name,m in mats.items():
    if D.materials.get(name) and D.materials.get(name)!=m:
        D.materials[name].name='原版_'+name
    m.name=name
# Dedicated point-light preview with exactly the same authored coordinates and limits as the standalone game.
rig=D.collections.new('摄影机与预览光位')
scene.collection.children.link(rig)
prefix=U/'Assets'/'Scripts'/'Lighting'
for n,label,kind,values in re.findall(r'new\((\d+),\s*"([^"]+)",\s*Source\.(\w+),\s*([-\d.,f\s]+)',(prefix/'RoomLights.cs').read_text(encoding='utf8')):
    rc=f'R{int(n):02d}'
    values=values.strip().rstrip(',')
    x,d,z,distance,power=nums(','.join(values.split(',')[:5]))
    light=D.lights.new(rc+' · '+label,'POINT')
    light.shadow_soft_size=.23 if kind=='Window' else .093
    light.energy=power*(31 if kind=='Window' else 14)
    light.use_custom_distance=True;light.cutoff_distance=min(distance,5)
    light.color=(.56,.68,1) if kind=='Window' else (1,.54,.28)
    obj=D.objects.new(light.name,light);rig.objects.link(obj)
    obj.location=(x,-d,z)
    obj['YuanRoom']=rc;obj['YuanSite']=kind;obj.hide_set(True)
assert len(rig.objects)==60,len(rig.objects)
def camera(label,v,t,lens):
    cam=D.cameras.new(label);cam.lens=lens;cam.clip_start=.045;cam.clip_end=175;cam.display_size=.35
    ob=D.objects.new(label,cam);rig.objects.link(ob)
    ob.location=Vector(v)
    ob.rotation_euler=(Vector(t)-Vector(v)).to_track_quat('-Z','Y').to_euler()
    ob['YuanShot']=label
    ob.hide_set(True)
    return ob
def bl(v):
    a,b,c=nums(v)
    return a,c,b
shots=re.findall(r'new Vector3\(([^)]+)\),\s*new Vector3\(([^)]+)\),\s*([\d.]+)f\)',(prefix/'StudioViews.cs').read_text(encoding='utf-8-sig'))
assert len(shots)==15,len(shots)
for j,(eye,aim,lens) in enumerate(shots,1):
    label=roomMap[f'R{j:02d}'].name
    camera(label+' · 对照',bl(eye),bl(aim),float(lens))
camera('R01 · 旋穹',(-.5,-12.85,14.58),(1.85,-5.6,20.58),14)
camera('R06 · 朝圣',(-1.36,-85.8,9.56),(.3,-113.65,13.15),22)
scene.camera=camera('R01 · 入口',(0,-15.03,14.53),(0,-4.15,15.95),15)
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=True
scene.render.filepath='//实拍/'
scene.unit_settings.system='METRIC'
scene['版本']='V0.2 环境美术 · Unity 实机为最终展示'
scene['初始状态']='正面 A，D0。视图显示为实体材质色，切换材质预览可见壁画。'
scene['混合状态']='切换各房间精修下的正面与反面集合，污染集合按 D2 至 D4 叠加。内容镜像请用随附脚本。'
for screen in D.screens:
    for area in screen.areas:
        space=area.spaces.active
        if area.type=='VIEW_3D':
            space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
            space.clip_start=.025;space.clip_end=225
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=3
            space.overlay.show_overlays=False
        if area.type=='FILE_BROWSER' and space.params:space.params.directory=b'//'
bpy.context.view_layer.update()
D.orphans_purge(do_recursive=True)
note=D.texts.new('先读我 · 编辑与复用')
note.write('圆与莫比乌斯环 · 仅环境美术版本\n双击数字小键盘 0 退出或返回相机。切换材质预览看壁画，Unity 实机保留专用曲面老化、点光与动态组织。\n在每房精修集合中切换分组。要镜像、切换正反和污染，请阅读同目录说明并在副本中运行脚本。\n构件库含可拖入的收藏与材质，基线物件、剧情点与行走路线均保留在总装。')
switcher=D.texts.new('状态切换.py')
switcher.write((P/'state_controls.py').read_text(encoding='utf8'))
master=target/'神殿环境_总装.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(master),compress=True,relative_remap=False)
print('SAVED',len(scene.objects),len(registry),len(groups),len(mats),len(imgs))
for col in groups.values():col.hide_viewport=False
bpy.context.view_layer.update()
# Write assets without their level parents. The instancing pivot is the bounding box foot of each group.
lib=target/'构件库'
lib.mkdir(exist_ok=True)
cats={};assets=set();rows=[]
def catalog(path):
    return cats.setdefault(path,str(uuid.uuid5(uuid.NAMESPACE_URL,'yuan-temple-v02/'+path)))
def asset(block,category,caption,tags):
    block.asset_mark();block.asset_data.catalog_id=catalog(category)
    block.asset_data.description=caption[:250]
    block.asset_data.author='圆与莫比乌斯环 · 环境美术'
    for tag in tags:block.asset_data.tags.new(tag)
    assets.add(block)
def save_group(ident,room,word,objects,name):
    col=D.collections.new(name)
    a=Vector((1e4,1e4,1e4));b=-a
    tris=0
    for old in objects:
        matrix=old.matrix_world.copy()
        cp=old.copy();cp.parent=None;cp.matrix_world=matrix;cp.hide_viewport=False;cp.hide_render=False
        cp.name='库_'+old.name
        col.objects.link(cp);tris+=registry[old.name]['tri']
        for corner in old.bound_box:
            pos=matrix@Vector(corner)
            for i in range(3):a[i]=min(a[i],pos[i]);b[i]=max(b[i],pos[i])
    centre=(a+b)*.5;centre.z=a.z;col.instance_offset=centre
    asset(col,'神殿/'+roomMap[room].name,name+' · '+word+' · '+str(tris)+' 三角形',[room,word,ident])
    rows.append([col.name,room,ident,word,len(objects),tris]+[round(x,4) for x in (b-a)])
for (ident,room,st),col in groups.items():
    title=next(A.glob(ident+'_*')).name.split('_',1)[-1]
    save_group(ident,room,stateWords[st],list(col.objects),room+' · '+title+' '+stateWords[st])
counts=collections.Counter(o.data for g in groups.values() for o in g.objects)
for mesh,count in counts.items():
    if count<3:continue
    old=next(o for group in groups.values() for o in group.objects if o.data==mesh)
    if old['YuanState'] not in ['C','S']:continue
    save_group(old['YuanSource'],old['YuanRoom'],'独立单元',[old],old['YuanRoom']+' · '+old.name[6:]+' 单元')
for n,m in mats.items():
    asset(m,'神殿/材质',n+' · 米制实体预览',('材质',n))
with (lib/'blender_assets.cats.txt').open('w',encoding='utf8') as f:
    f.write('VERSION 1\n\n')
    for category,uid in sorted(cats.items()):
        f.write(uid+':'+category+':'+category.replace('/','-')+'\n')
with (lib/'可复用收藏.csv').open('w',encoding='utf-8-sig',newline='') as f:
    table=csv.writer(f);table.writerow(['构件','房间','源组','类型','对象数','三角面','X宽 m','Y深 m','Z高 m'])
    table.writerows(rows)
D.libraries.write(str(lib/'神殿 · 组件与材质.blend'),assets,compress=True,fake_user=True,path_remap='NONE')
print('LIBRARY',len(assets),len(cats))
