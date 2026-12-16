# -*- coding: utf-8 -*-
"""把 .blend 现在的样子导出给 Unity，不重搭。拖完滑杆、存盘，双击 只导出到Unity.bat。
用法：blender -b 神殿_结构白模.blend --python 导出.py -- <FBX 文件夹>"""
import bpy, math, os, re, sys
from mathutils import Matrix

def run(out):
    vl = bpy.context.view_layer; cols = sorted((c for c in vl.layer_collection.children if re.match(r"(?!00)\d\d_", c.name)), key=lambda c: c.name); os.makedirs(out, exist_ok=True)
    for c in cols: c.hide_viewport = False; c.collection.hide_viewport = False
    for o in bpy.data.objects: o.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ o.matrix_world      # Unity 读 FBX 会绕竖轴转 180 度，导出前先转回来，进 Unity 后东是 +X、北是 +Z
    vl.update()
    for c in cols:
        bpy.ops.object.select_all(action='DESELECT')
        for o in c.collection.objects: o.hide_set(False); o.select_set(True)
        p = os.path.join(out, f"{c.name}.fbx"); bpy.ops.export_scene.fbx(filepath=p, use_selection=True, use_mesh_modifiers=True, axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, use_triangles=True, mesh_smooth_type='FACE', object_types={'MESH'}, add_leaf_bones=False, bake_anim=False)
        print(f"导出 {c.name}: {len(c.collection.objects)} 个物体, {os.path.getsize(p)/1024:.0f} KB")

if __name__ == "__main__": run(sys.argv[sys.argv.index("--") + 1])
