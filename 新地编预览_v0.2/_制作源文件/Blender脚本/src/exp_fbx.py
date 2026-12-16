# 导出第二步：从 .blend 导 FBX（每间房一份、整座一份、位置点与路线一份）
# 用法: blender -b 新地编.blend --factory-startup --python exp_fbx.py -- 输出文件夹
import bpy, bmesh, sys, os, math, re, json, time
import numpy as np
from mathutils import Matrix
OUT = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); say = lambda *a: print('FBX %5.0fs' % (time.time() - t0), *a, flush=True)
sc = bpy.data.scenes['整座神殿']
try: bpy.context.window.scene = sc
except Exception: pass
for s in list(bpy.data.scenes):
    if s != sc: bpy.data.scenes.remove(s)
bpy.data.orphans_purge(do_recursive=True); say('scene', bpy.context.scene.name, len(bpy.data.objects))
# 材质：程序纹理进不了 FBX，换成同名纯色
METAL = ('黄铜', '旧金', '古铜', '红铜', '银', '铁'); GLOW = dict(火苗=((1, .55, .18), 6), 灯火=((1, .62, .25), 6), 炉火=((1, .38, .10), 5), 磷光=((.30, 1, .72), 2), 冷窗=(None, 1.6), 彩窗=(None, 1.6), 南窗=(None, 2.2), 课窗=(None, 1.8), 暖窗=(None, 2), 玫瑰=(None, 2.2), 星穹=(None, .35), 水帘=((.25, .85, .95), 1.2))
for m in bpy.data.materials:
    c = tuple(m.diffuse_color)[:3]; nt = m.node_tree; nt.nodes.clear(); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(b.outputs[0], o.inputs[0]); n = m.name
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .38 if n in METAL else (.15 if '水' in n else .85); b.inputs['Metallic'].default_value = .75 if n in METAL else 0
    if n in GLOW: e, p = GLOW[n]; b.inputs['Emission Color'].default_value = (*(e or c), 1); b.inputs['Emission Strength'].default_value = p
    if n.startswith('路线_'): b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = 1.0
# 标了“双面”的面补一层背面
nd = 0
for me in bpy.data.meshes:
    at = me.attributes.get('双面')
    if not at: continue
    v = np.empty(len(me.polygons), np.int32); at.data.foreach_get('value', v)
    if v.any():
        bm = bmesh.new(); bm.from_mesh(me); ly = bm.faces.layers.int['双面']; F = [f for f in bm.faces if f[ly]]; g = bmesh.ops.duplicate(bm, geom=F); bmesh.ops.reverse_faces(bm, faces=[q for q in g['geom'] if isinstance(q, bmesh.types.BMFace)]); bm.to_mesh(me); bm.free(); nd += len(F)
    me.attributes.remove(me.attributes['双面'])
say('double-sided faces', nd)
# 路线：曲线转网格
dg = bpy.context.evaluated_depsgraph_get()
for o in [o for o in sc.objects if o.type == 'CURVE']:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); n = o.name; mt = o.data.materials[0]; q = bpy.data.objects.new(n + '_', me); sc.collection.objects.link(q); q.matrix_world = o.matrix_world; bpy.data.objects.remove(o, do_unlink=True); q.name = n
    if not len(me.materials): me.materials.append(mt)
pr = bpy.data.objects['位置点']; rr = bpy.data.objects.new('路线', None); sc.collection.objects.link(rr)
for o in list(sc.objects):
    if o.type == 'MESH' and not o.parent: o.parent = rr
# 坐标自己换好再导：导出器的“烘焙坐标”在三层父子关系下会多转 90 度。
# 东、北、高 -> FBX 的 (-东, 高, 北)；Unity 读入时 X 取反，正好 东=+X、高=+Y、北=+Z，所有旋转归零
w = bpy.data.objects['排水暗渠_渠口外水面_01']
for v in w.data.vertices:
    if v.co.y > 20: v.co.x *= 14 / 30; v.co.y = 12
bpy.context.view_layer.update(); G = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); Gi = G.inverted(); roots = [o for o in sc.objects if not o.parent and o.type == 'EMPTY']; LOC = {}
for o in sc.objects: LOC[o.name] = (o.parent.matrix_world.inverted() @ o.matrix_world) if o.parent else o.matrix_world.copy()
for me in {o.data for o in sc.objects if o.type == 'MESH'}: me.transform(G); me.update()
for o in sc.objects: o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = G @ LOC[o.name] @ Gi
bpy.context.view_layer.update(); say('roots', [o.name for o in roots])


def tree(o): return [o] + [q for c in o.children for q in tree(c)]
def export(path, rts):
    for o in sc.objects: o.select_set(False)
    L = [q for r in rts for q in tree(r)]
    for o in L: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = rts[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'EMPTY', 'MESH'}, axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', use_space_transform=False, bake_space_transform=False, mesh_smooth_type='OFF', use_mesh_modifiers=False, use_custom_props=False, use_tspace=False, path_mode='STRIP', embed_textures=False, bake_anim=False, add_leaf_bones=False)
    say(os.path.basename(path), len(L), '%.1f MB' % (os.path.getsize(path) / 1048576))


RM = sorted([o for o in roots if re.match(r'R\d\d_', o.name)], key=lambda o: o.name); os.makedirs(os.path.join(OUT, '分房间'), exist_ok=True)
for o in RM: export(os.path.join(OUT, '分房间', o.name + '.fbx'), [o])
export(os.path.join(OUT, '位置点与路线.fbx'), [pr, rr]); export(os.path.join(OUT, '整座神殿.fbx'), RM)
# 记一份清单，回头对数
inv = {o.name: dict(n=sum(1 for q in tree(o) if q.type == 'MESH'), tri=sum(sum(len(p.vertices) - 2 for p in q.data.polygons) for q in tree(o) if q.type == 'MESH')) for o in RM}; json.dump(inv, open('out/_inv.json', 'w', encoding='utf8'), ensure_ascii=False); say('INV', inv); say('DONE')
