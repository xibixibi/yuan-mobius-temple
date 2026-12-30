import struct
def bbox(objs):
 dg=C.evaluated_depsgraph_get()
 arr=[]
 for o in objs:
  if o.type!='MESH':continue
  a=o.evaluated_get(dg);vs=a.data.vertices
  if len(vs)==0:continue
  v=np.empty(len(vs)*3,dtype=np.float32);vs.foreach_get('co',v)
  T=np.array(a.matrix_world);arr.append(v.reshape(-1,3)@T[:3,:3].T+T[:3,3])
 p=np.concatenate(arr).astype(float)
 return p.min(0),p.max(0)
def center_dims(code):
 C.view_layer.update()
 objs=list(C.scene.objects);a,b=bbox(objs)
 size=np.array(spec(code)['size'])*.001
 scale=size/(b-a);delta=-(a+b)/2;delta[2]=-a[2]
 T=M.Diagonal((*scale,1))@M.Translation(V(delta))
 if code=='P05':
  outside=part('P05 定尺')
  for o in objs:
   if o.parent is None:o.parent=outside
  outside.matrix_world=T
 else:
  for o in objs:
   if o.parent is None:o.matrix_world=T@o.matrix_world
 C.view_layer.update()
 return scale
def point(o,p,target):
 o.location=p;o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler()
def render(code,out,a,b,detail):
 scene=C.scene;scene.render.engine='CYCLES'
 prefs=C.preferences.addons['cycles'].preferences
 prefs.compute_device_type='OPTIX';prefs.refresh_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 scene.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
 scene.cycles.use_denoising=True;scene.cycles.denoiser='OPTIX' if scene.cycles.device=='GPU' else 'OPENIMAGEDENOISE';scene.cycles.max_bounces=5
 scene.cycles.use_adaptive_sampling=True;scene.render.use_persistent_data=True
 scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
 scene.world=D.worlds.new('studio');scene.world.use_nodes=True
 scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.23,.24,.265,1)
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 mid=(a+b)*.5;l=max(b-a)
 cam=D.objects.new('Lens',D.cameras.new('Lens'));C.collection.objects.link(cam);scene.camera=cam
 cam.data.clip_start=.0001;cam.data.clip_end=200;cam.data.type='ORTHO'
 bpy.ops.mesh.primitive_plane_add(size=l*150,location=(0,0,a[2]-.000075))
 floor=C.object;floor.data.materials.append(mat('bg'))
 def lamp(x,y,z,w,h,p,col):
  data=D.lights.new('Softbox','AREA');o=D.objects.new('Light',data);C.collection.objects.link(o);data.shape='RECTANGLE';data.size=l*w;data.size_y=l*h;data.energy=p*l*l;data.color=col
  point(o,mid+l*np.array([x,y,z]),mid);return o
 key=lamp(-1,-1.15,1.25,1.05,1.65,47,(1,.89,.75))
 lamp(1.4,-.6,.45,.47,1.9,21,(.81,.88,1))
 lamp(.2,1.3,1.7,1.9,.6,58,(1,.87,.7))
 lamp(-.6,.9,.13,.18,1.1,6,(1,.95,.86))
 def shot(s,d,f,center,res,samples):
  scene.cycles.samples=samples;scene.render.resolution_x,scene.render.resolution_y=res
  point(cam,V(center)+V(d).normalized()*l*3,center);cam.data.ortho_scale=l*f
  scene.render.filepath=str(out/(s+'.png'));bpy.ops.render.render(write_still=True)
 if code.startswith('合_'):
  d,s,p,res=detail
  shot(code[2:],d,s,mid+l*np.array(p),res,16)
  return
 shot('全貌',(.48,-1,.39),1.45,mid,(960,860),7)
 if code=='F13':
  gate=next(o for o in scene.objects if o.name=='翻盖0')
  old=gate.matrix_world.copy()
  gate.matrix_world=old@M.Rotation(-.94,4,'X')
  for o in scene.objects:
   if o.parent and o.parent.name=='可取长垫':o.hide_render=True
  shot('中盖',(.28,-1,.83),1.24,mid,(1070,668),8)
  for o in scene.objects:
   if o.parent and o.parent.name=='可取长垫':o.hide_render=False
  gate.matrix_world=old
 if code=='P15':
  floor.hide_render=True
  shot('背嵌',(.21,-.43,-1),1.3,mid,(890,740),7);floor.hide_render=False
 if code=='F17':
  for o in scene.objects:
   if o.parent and o.parent.name.startswith('选配'):o.hide_render=True
  shot('无选配',(.52,-1,.44),1.4,mid,(880,820),6)
  for o in scene.objects:
   if o.parent and o.parent.name.startswith('选配'):o.hide_render=False
 if code=='F04':
  for n,s in [('中左',-1),('中右',1)]:
   o=next(o for o in scene.objects if o.name==n);o.matrix_world=o.matrix_world@M.Rotation(s*1.36,4,'Z')
  shot('双门净空',(.09,-1,.22),1.35,mid,(1000,936),7)
  for n,s in [('中左',-1),('中右',1)]:
   o=next(o for o in scene.objects if o.name==n);o.matrix_world=o.matrix_world@M.Rotation(-s*1.36,4,'Z')
 if code=='F02':
  lid=next(o for o in scene.objects if o.name.startswith('04 '))
  old=lid.matrix_world.copy();lid.matrix_world=old@M.Rotation(-1.14,4,'X')
  shot('掀盖',(.61,-1,.85),1.56,mid+np.array([0,0,.16]),(950,900),8)
  lid.matrix_world=old
 floor.hide_render=True
 for i,d in enumerate([(0,-1,0),(1,0,0),(0,0,1)]):shot(['正','右','俯'][i],d,1.11,mid,(480,480),3)
 dd,off,mag=detail
 point(key,mid+np.array([-1.2,-.46,.58])*l,mid)
 shot('侧光',dd,mag,mid+np.array(off)*l,(912,696),8)
def run(code):
 global group
 reset();out=root/code;out.mkdir(exist_ok=True);config=spec(code)
 print('BEGIN',code,flush=True);part(code);models[code]()
 scale=center_dims(code)
 for o in list(C.scene.objects):
  if o.type=='EMPTY' and not o.children and o.empty_display_type!='CIRCLE':D.objects.remove(o,do_unlink=True)
 C.view_layer.update();a,b=bbox(C.scene.objects)
 for area in C.screen.areas:
  if area.type=='VIEW_3D':
   space=area.spaces.active;space.clip_start=.0004;space.region_3d.view_distance=max(b-a)*1.8;space.region_3d.view_location=(a+b)/2;space.region_3d.view_rotation=V((-.5,1,-.35)).to_track_quat('-Z','Y');space.overlay.show_overlays=False;space.shading.color_type='TEXTURE'
 bpy.ops.wm.save_as_mainfile(filepath=str(out/(code+'.blend')),compress=True,relative_remap=True)
 glb=out/(code+'.glb')
 for o in C.scene.objects:
  if o.type=='MESH':o.modifiers.new('Tri','TRIANGULATE')
 bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_apply=True,export_yup=True,export_tangents=True,export_extras=True,export_animations=False)
 reset();bpy.ops.import_scene.gltf(filepath=str(glb))
 C.view_layer.update();a,b=bbox(C.scene.objects)
 tris=bad=uvbad=0;issues=[];slots=set()
 for o in C.scene.objects:
  if o.type!='MESH':continue
  me=o.data;tris+=len(me.polygons)
  for m in me.materials:slots.add(m.name)
  if not me.uv_layers:uvbad+=1
  if me.validate(verbose=False):bad+=1
  if o.matrix_world.to_3x3().determinant()<0:issues.append(o.name)
 stats=dict(name=config['name'],mm=((b-a)*1000).round(3).tolist(),base=round(a[2]*1000,4),triangles=tris,materials=sorted(slots),images={i.name:i.size[0] for i in D.images if i.size[0]},missingUV=uvbad,invalid=bad,negative=issues,fit=scale.round(5).tolist())
 (out/'检查.json').write_text(json.dumps(stats,default=float,ensure_ascii=False,indent=2),encoding='utf8')
 print('CHECK',code,stats,flush=True)
 render(code,out,a,b,details.get(code,((.28,-1,.32),(0,0,.13),.64)))
 exec((root/'工艺源'/'清点.py').read_text(encoding='utf-8-sig'),{});print('DONE',code,flush=True)
details={'F02':((-.34,-1,.15),(-.093,-.219,.014),.57)}
for file in sorted((root/"工艺源").glob('组*.py')):exec(file.read_text(encoding='utf-8-sig'))
for code in sys.argv[sys.argv.index('--')+1:]:
 try:run(code)
 except Exception:traceback.print_exc()
