import bpy,bmesh,mathutils,sys,os,json,math,random,traceback,time
from pathlib import Path
from mathutils import Vector as V,Matrix as M
from math import *
import numpy as np
root=Path(__file__).resolve().parent.parent
os.chdir(root)
design=root.parent/'寝殿设计_R01_宗座宫版'
tau=2*pi
C=bpy.context
D=bpy.data
def spec(c):return json.loads((design/'图册'/(c+'.json')).read_text(encoding='utf-8-sig'))
def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 C.preferences.filepaths.save_version=0
 C.preferences.filepaths.use_file_compression=True
 C.scene.unit_settings.system='METRIC'
 C.scene.unit_settings.length_unit='MILLIMETERS'
 random.seed(353)
def part(n,at=(0,0,0),parent=None):
 global group
 o=D.objects.new(str(n),None);C.collection.objects.link(o)
 o.parent=parent;o.matrix_world=M.Translation(V(at)*.001);o.empty_display_size=.018
 group=o
 return o
colors=dict(bg='BBB0A1',glass='95B3B0',mirror='DFDCD4',ink='38292A',water='87AEAE',ruby='89232A',cream='FFF1C7',plum='482B41',green='738845')
def family(k):
 if k.startswith('T'):return 'weft'
 for key,s in [('wood','walnut umber pear maple ebony amber lime oak'),('hammer','silver chased bronze iron gold brass pewter'),('weft','camel piping flax velvet wine blue indigo sage silk')]:
  if k in s.split():return key
 return 'skin'
def mat(k):
 if k in D.materials:return D.materials[k]
 m=D.materials.new(k);m.use_nodes=True;tree=m.node_tree
 bs=tree.nodes.get('Principled BSDF');i=bs.inputs
 f=family(k)
 metal=f=='hammer' or k=='mirror'
 i['Metallic'].default_value=float(metal)
 i['Roughness'].default_value=dict(iron=.55,brass=.32,silver=.233,bronze=.36,chased=.34,mirror=.052,glass=.125,water=.14,velvet=.82).get(k,dict(wood=.41,skin=.56,weft=.76,hammer=.29)[f])
 if k in ('water','glass'):i['Transmission Weight'].default_value=.69;i['IOR'].default_value=1.47
 if f=='weft':i['Sheen Weight'].default_value=.038
 def tex(name,y):
  t=tree.nodes.new('ShaderNodeTexImage');t.location=(-670,y);t.image=D.images.load(str(root/'材质'/(name+'.png')),check_existing=True);return t
 if (root/'材质'/(k+'.png')).exists():
  t=tex(k,290);tree.links.new(t.outputs['Color'],i['Base Color'])
  t=tex(f+'N',-70);t.image.colorspace_settings.name='Non-Color'
  b=tree.nodes.new('ShaderNodeNormalMap');b.location=(-330,-70);b.inputs['Strength'].default_value=dict(wood=.35,weft=.52,hammer=.48,skin=.42)[f]
  tree.links.new(t.outputs['Color'],b.inputs['Color']);tree.links.new(b.outputs[0],i['Normal'])
 else:i['Base Color'].default_value=tuple((q/255)**2.2 for q in bytes.fromhex(colors[k]))+(1,)
 return m
def obj(name,verts,faces,k='walnut',be=0,axis=0,smooth=False,uv=None,fix=True):
 me=D.meshes.new(name);me.from_pydata([tuple(t*.001 for t in v) for v in verts],[],faces);me.update()
 if fix:
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
 o=D.objects.new(name,me);C.collection.objects.link(o);o.parent=group;o.matrix_parent_inverse=group.matrix_world.inverted()
 keys=[k] if isinstance(k,str) else list(dict.fromkeys(k))
 for a in keys:me.materials.append(mat(a))
 layer=me.uv_layers.new()
 shift=random.uniform(0,.81)
 for p in me.polygons:
  a=0 if isinstance(k,str) else keys.index(k[p.index]);p.material_index=a
  p.use_smooth=smooth if isinstance(smooth,bool) else smooth[p.index]
  if uv is not None:
   for li in p.loop_indices:layer.data[li].uv=uv[p.index][me.loops[li].vertex_index]
   continue
  normal=max(range(3),key=lambda i:abs(p.normal[i]))
  d=axis if isinstance(axis,int) else axis[p.index]
  u=d if normal!=d else (normal+1)%3
  v=3-normal-u
  s=dict(wood=555,weft=153,skin=200,hammer=135)[family(keys[a])]
  for li in p.loop_indices:
   pt=verts[me.loops[li].vertex_index];layer.data[li].uv=(pt[u]/s+shift,pt[v]/s)
 if be:
  b=o.modifiers.new('刨边','BEVEL');b.width=be*.001;b.segments=3;b.harden_normals=True;b.limit_method='ANGLE';b.angle_limit=.48
  o.modifiers.new('面权重','WEIGHTED_NORMAL')
 return o
def link(n,r,cycle=True,caps=True):
 f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(r-1) for i in range(n if cycle else n-1)]
 if caps:f.extend([tuple(reversed(range(n))),tuple(range((r-1)*n,r*n))])
 return f
def box(name,c,d,k='walnut',b=1.2,axis=None):
 return obj(name,[(c[0]+i*d[0]*.5,c[1]+j*d[1]*.5,c[2]+l*d[2]*.5) for l in [-1,1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],link(4,2),k,min(min(d)*.42,b),d.index(max(d)) if axis is None else axis)
def turn(o,c,angle,axis='Z'):
 t=M.Translation(V(c)*.001);o.matrix_world=t@M.Rotation(angle,4,axis)@t.inverted()@o.matrix_world;return o
def solid(name,poly,along,start,end,k='walnut',b=0,axis=0):
 return obj(name,[(x,y,z) if along==2 else (x,z,y) if along==1 else (z,x,y) for z in (start,end) for x,y in poly],link(len(poly),2),k,b,axis)
def beam(name,p,q,w,d,k='walnut',b=1):
 c=(V(p)+V(q))*.5;delta=V(q)-V(p)
 o=box(name,c,(w,d,delta.length),k,b,2)
 t=M.Translation(c*.001);o.matrix_world=t@delta.to_track_quat('Z','Y').to_matrix().to_4x4()@t.inverted()@o.matrix_world;return o
def skin(name,rings,k,closed=True,caps=True,smooth=True,fix=True,scale=None):
 n=len(rings[0]);r=len(rings);f=link(n,r,closed,caps);v=sum([list(a) for a in rings],[])
 s=scale or dict(wood=555,weft=153,skin=200,hammer=135)[family(k if isinstance(k,str) else k[0])]
 grid=np.array(rings);a=np.concatenate((grid,grid[:,:1]),axis=1)
 lengths=np.linalg.norm(np.diff(a,axis=1),axis=2)
 u=np.r_[0,np.cumsum(np.mean(lengths,axis=0))]/s
 w=np.r_[0,np.cumsum(np.mean(np.linalg.norm(np.diff(grid,axis=0),axis=2),axis=1))]/s
 uv=[];sh=[]
 for j in range(r-1):
  for i in range(n if closed else n-1):
   uv.append(dict(zip(f[len(uv)],[(u[i],w[j]),(u[i+1],w[j]),(u[i+1],w[j+1]),(u[i],w[j+1])])));sh.append(smooth)
 if caps:
  for j in [0,r-1]:
   norm=mathutils.geometry.normal([V(t) for t in rings[j]])
   l,m=sorted(range(3),key=lambda i:abs(norm[i]))[:2]
   uv.append({n*j+i:(p[l]/s,p[m]/s) for i,p in enumerate(rings[j])});sh.append(False)
 return obj(name,v,f,k,smooth=sh,uv=uv,fix=fix)
def lathe(name,c,rz,k='walnut',n=48,deform=None):
 rings=[]
 for zindex,(r,z) in enumerate(rz):
  ring=[]
  for i in range(n):
   t=tau*i/n;a,b,h=(r,r,z) if not deform else deform(r,z,t,zindex)
   ring.append((c[0]+a*cos(t),c[1]+b*sin(t),c[2]+h))
  rings.append(ring)
 if abs(rz[0][1]-rz[-1][1])<.001 and min(rz[-1][0],rz[0][0])>0 and abs(rz[0][0]-rz[-1][0])<.28*max(rz[0][0],rz[-1][0]):
  o=skin(name,rings+[rings[0]],k,caps=False)
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0000001);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free()
  return o
 return skin(name,rings,k)
def rod(name,p,q,r,k='bronze',n=20,b=.4):
 delta=V(q)-V(p);l=delta.length;b=min(l*.24,b,r*.45)
 o=lathe(name,p,[(r-b,0),(r,b),(r,l-b),(r-b,l)],k,n)
 t=M.Translation(V(p)*.001);o.matrix_world=t@delta.to_track_quat('Z','Y').to_matrix().to_4x4()@t.inverted()@o.matrix_world;return o
def tube(name,path,r,k,n=10,loop=False):
 path=list(map(V,path));rings=[];ref=None
 for i,p in enumerate(path):
  d=(path[(i+1)%len(path) if loop else min(i+1,len(path)-1)]-path[i-1 if loop else max(i-1,0)]).normalized()
  if ref is None:ref=d.orthogonal().normalized()
  ref=(ref-ref.dot(d)*d).normalized();t=d.cross(ref)
  a=r if isinstance(r,(float,int)) else r[i]
  rings.append([tuple(p+float(a)*(ref*cos(tau*j/n)+t*sin(tau*j/n))) for j in range(n)])
 if loop:rings.append(rings[0])
 o=skin(name,rings,k,caps=not loop)
 if loop:
  me=o.data;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0000002);bm.to_mesh(me);bm.free()
 return o
def oval(name,c,d,k,n=32):
 return lathe(name,c,[(max(.003,cos(t))*d[0],sin(t)*d[2]) for t in np.linspace(-pi/2,pi/2,n//2+1)],k,n,lambda r,z,t,i:(r,r*d[1]/d[0],z))
def curve(pts,count=6):
 a=list(map(V,pts));out=[]
 for i in range(len(a)-1):
  p,q,r,s=a[max(0,i-1)],a[i],a[i+1],a[min(i+2,len(a)-1)]
  for t in (i/count for i in range(count)):out.append(tuple(q+.5*t*((r-p)+t*((2*p-5*q+4*r-s)+t*(3*q-3*r+s-p)))))
 return out+[tuple(a[-1])]
def pad(name,c,d,k='camel',trim='piping',corner=36):
 w,h,z=d;x,y,u=c;corn=min(w*.18,h*.18,corner)
 def outline(inset,f):
  out=[]
  for j in range(4):
   a,b=[(1,1),(-1,1),(-1,-1),(1,-1)][j]
   for i in range(10):
    t=(j+i/9)*pi/2;out.append((a*(w/2-corn)+(corn-inset)*cos(t),b*(h/2-corn)+(corn-inset)*sin(t)))
   for i in range(1,37):
    t=i/37;out.append([(a*(w/2-corn)*(1-2*t),b*(h/2-inset)),(a*(w/2-inset),b*(h/2-corn)*(1-2*t))][j%2])
  return [(x+X,y+Y,u+f*z) for X,Y in out]
 rings=[]
 for a,b in [(.77,-.5),(.43,-.46),(.16,-.35),(.045,-.19),(.02,-.07),(.048,0),(.01,.06),(0,.14),(.09,.27),(.28,.365),(.56,.423),(.83,.456)]:
  rings.append(outline(a*corn,b))
 for t in [.94,.88,.8,.7,.6,.5,.4,.3,.2,.1,.02]:
  rings.append([(x+(X-x)*t,y+(Y-y)*t,u+z*(.5-.042*t**5)) for X,Y,Z in outline(.83*corn,0)])
 # planar grain on top, continuous wrap across the band
 o=skin(name,rings,k)
 for p in o.data.polygons:
  if p.index>=len(rings[0])*9:
   for i in p.loop_indices:
    v=o.data.vertices[o.data.loops[i].vertex_index].co;o.data.uv_layers.active.data[i].uv=(v.x/.153,v.y/.153)
 if trim:tube(name+' · 滚绳',outline(.035*corn,0),min(2.8,z*.045),trim,8,True)
 return o
