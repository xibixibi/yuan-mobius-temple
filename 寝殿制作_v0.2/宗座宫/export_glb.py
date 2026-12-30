"""Generate the local GLB intermediates from tracked Blender files, without saving the scenes."""
import bpy
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]/'寝殿建模_R01_宗座宫版'
requested=set(sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else set()
sources={p.stem:p for p in root.glob('???/???.blend') if p.stem==p.parent.name}
if requested-sources.keys():raise ValueError(requested-sources.keys())
if not sources:raise FileNotFoundError(root)
for code,src in sorted(sources.items()):
    if requested and code not in requested:continue
    dst=src.with_suffix('.glb')
    if not requested and dst.exists():continue
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        if item.type=='MESH':item.modifiers.new('Tri','TRIANGULATE')
    tmp=dst.with_suffix('.pending.glb')
    result=bpy.ops.export_scene.gltf(filepath=str(tmp),export_format='GLB',export_apply=True,
        export_yup=True,export_tangents=True,export_extras=True,export_animations=False)
    if 'FINISHED' not in result:raise RuntimeError(code)
    tmp.replace(dst)
    print('GLB',code,flush=True)
