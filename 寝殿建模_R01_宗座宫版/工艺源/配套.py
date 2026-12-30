from pathlib import Path
exec((Path(__file__).resolve().parent/'出件.py').read_text(encoding='utf-8-sig'))
dest=root/'配套'
dest.mkdir(exist_ok=True)
def add(c,x=0,y=0,z=0,ang=0,rot='Z'):
 old=set(C.scene.objects)
 bpy.ops.import_scene.gltf(filepath=str(root/c/(c+'.glb')))
 C.view_layer.update()
 new=set(C.scene.objects)-old
 for o in new:
  if not o.parent:o.matrix_world=M.Translation(V((x,y,z))*.001)@M.Rotation(ang,4,rot)@o.matrix_world
 C.view_layer.update()
 return new
def take(name,d=(.36,-1,.32),s=1.24,p=(0,0,0),res=(1080,1060)):
 C.view_layer.update();a,b=bbox(C.scene.objects)
 render('合_'+name,dest,a,b,(d,s,p,res))
reset();add('L01');add('L02',z=188)
take('L01_L02',(.34,-1,.17),1.18,res=(880,1120))
reset();add('S03');add('B04',5.11,4.66,100)
take('S03_B04',(.11,-1,.38),1.24,res=(1060,1210))
reset();add('L12');add('L10',0,285,220);add('L11',0,-210,220);add('L15',0,590,220)
for j in range(2):add('L14',0,188+196*j,374)
take('L12_炉膛',(.28,-1,.24),.714,(0,0,-.261),res=(1190,940))
def reading(x=0,y=0,z=0):
 rack=add('P05',x,y,z)
 o=next(o for o in rack if o.type=='MESH' and o.name.startswith('读板'))
 points=[o.matrix_world@pt.co for pt in o.data.vertices]
 norm=(o.matrix_world.to_3x3().inverted().transposed()@V((0,0,1))).normalized()
 a=atan2(-norm.y,norm.z)
 v=V((0,cos(a),sin(a)))
 height=max(norm.dot(p) for p in points)
 lip=next(o for o in rack if o.type=='MESH' and o.name.startswith('止书唇'))
 edge=max(v.dot(lip.matrix_world@p.co) for p in lip.data.vertices)
 pos=norm*(height+.0001)+v*(edge+.1601)+V((x/1000,0,0))
 print('READ',degrees(a),list(pos),flush=True);add('P02',*(pos*1000),a,'X')
reset();reading();take('P05_P02',(.36,-1,.82),1.37,res=(1190,940))
reset();add('F09');add('F16',-320,632,0);chairs=add('F17',306,668,0)
for o in chairs:
 if o.parent and o.parent.name.startswith('选配'):o.hide_render=True
prior=set(C.scene.objects);reading(-296,52,770)
for o in set(C.scene.objects)-prior:
 if not o.parent:turn(o,(-296,52,770),pi)
add('P01',344,-53,770,-.14);add('L01',-655,-203,770);add('L02',-655,-203,958)
add('P04',156,0,770);add('P08',323,178,770)
take('F09_并坐',(-.71,-1,.77),1.76,res=(1350,970))
