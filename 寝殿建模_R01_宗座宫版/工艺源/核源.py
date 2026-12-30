from pathlib import Path
import bpy,json
root=Path(__file__).resolve().parent.parent
report={}
for f in sorted(root.glob('???/*.blend')):
 bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
 m=[o for o in bpy.context.scene.objects if o.type=='MESH']
 paths=[im for im in bpy.data.images if im.source=='FILE' and im.filepath]
 report[f.stem]=dict(meshes=len(m),groups=[o.name for o in bpy.context.scene.objects if o.type=='EMPTY'],missingUV=[o.name for o in m if not o.data.uv_layers],broken=[im.name for im in paths if not Path(bpy.path.abspath(im.filepath)).is_file()],absolute=[im.name for im in paths if not im.filepath.startswith('//')],maps=[im.name for im in paths])
(root/'源稿复检.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('SOURCES',len(report),[(c,a['broken'],a['absolute'],a['missingUV']) for c,a in report.items() if a['broken'] or a['absolute'] or a['missingUV'] or not a['meshes']])
