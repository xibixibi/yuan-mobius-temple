"""Run from the Unity project, before packaging. All player archives stay local."""
import argparse, hashlib, json, re, sys, subprocess
from pathlib import Path
base=Path(__file__).resolve().parent
def txt(p):
    return (base/p).read_text(encoding="utf-8-sig")
failed=[]
def require(ok,meaning):
    print(('PASS' if ok else 'FAIL')+'   '+meaning)
    if not ok: failed.append(meaning)
def check_files():
    level=json.loads(txt('Assets/新地编/data.json'))
    require(len(level["rooms"])==15 and len(level["lamps"])==4,'15 original rooms and four lamp niches')
    approved={
        "整座神殿.fbx": "043d2ca6983b498fd694115c38a302e407f42f343130d00ce522ebc4cdace8ce",
        "位置点与路线.fbx": "6db26196d1b2a1a14a9b345b1445f7bf873b0c147e02a362156344e65be4a2a8",
        "data.json": "1ef162b6bfce91253f867d06b88f874508813288a88616c821c767122f39693e",
        "colors.json": "eff1fe043e9d7b237a83b8166452ea54d492646c768466714abe630327f5770e"
    }
    root=base.parents[2] if len(base.parents)>2 else base
    repo=(root/'.git').exists() and (root/'新地编预览_v0.2').is_dir()
    if repo:
        reference='b615ae24cc20624248b1f5afb963b6a81c368acd'
        protected=['新地编预览_v0.2/模型','新地编预览_v0.2/试走_Windows','新地编预览_v0.2/_制作源文件/Blender脚本',
                   '新地编预览_v0.2/_制作源文件/Unity试走工程/Assets/新地编/data.json',
                   '新地编预览_v0.2/_制作源文件/Unity试走工程/Assets/新地编/colors.json']
        changes=subprocess.check_output(['git','diff','--name-only','-z',reference,'--',*protected],cwd=root)
        require(not changes,'Approved models, Blender, route data, palette and earlier Player unchanged in Git')
        previous=base.parents[1]/'试走_Windows/新地编_试走_Data/data.unity3d'
        require(previous.exists()and hashlib.sha256(previous.read_bytes()).hexdigest().startswith('70aec5147e'),'Earlier Windows player LFS')
    else:
        print('INFO   Standalone project. Using local source fingerprints. No Git or previous player check.')
    for name,signature in approved.items():
        source_file=base/'Assets/新地编'/name
        if not source_file.exists() and name.endswith('.fbx') and repo:
            source_file=base.parents[1]/'模型/FBX'/name
        require(source_file.is_file() and hashlib.sha256(source_file.read_bytes()).hexdigest()==signature,name+' original SHA-256')
    source='\n'.join(p.read_text(encoding='utf-8-sig') for p in (base/'Assets').rglob('*.cs'))
    require(not re.search(r'LightType\.(Directional|Spot)\b',source),'Point fixtures only, including inspection lamp')
    ranges=[float(v) for v in re.findall(r'\.range\s*=\s*(\d+(?:\.\d*)?)f?\s*;',source)]
    require(all(0<v<=5 for v in ranges),'No literal light radius outside 0..5 m')
    require('ShadowCaster' in txt('Assets/Shaders/Stone.shader') and '_ADDITIONAL_LIGHT_SHADOWS' in txt('Assets/Shaders/Stone.shader'),'Architectural shader casts and receives local shadows')
    require('UpscalingFilterSelection.FSR' in source and 'renderScale' in source,'Separable URP spatial upscaling')
    require(all(s in source for s in ('_YNight','_YGrime','_YuanBack','_YQuality')),'Independent lighting scenario channels')
    require('LightDesk' in source and 'RoomLights' in source and 'HolyAir' in source,'Module integration')
    lights=txt('Assets/Scripts/Lighting/RoomLights.cs')
    ids=[int(x) for x in re.findall(r'new\((\d+), "[^"]+", Source\.',lights)]
    require(len(ids)==60 and all(ids.count(i)==4 for i in range(1,16)),'Exactly four room light anchors per room plus a separate hand lamp')
    require('InteriorProbe' in source and 'ProjectGGX' in txt('Assets/Resources/InteriorProbe.compute'),'Reflection prefilter')
def check_positions(source):
    """Keep the readable lighting plan synchronized with the runtime positions."""
    table=base/"美术/光位表.md"
    if not table.exists():
        print("INFO   No lighting sheet")
        return
    entries=[]
    for line in source.splitlines():
        match=re.match(r'\s*new\((\d+), "([^"]+)", Source\.\w+, (.*)\),?$',line)
        if not match:continue
        room,name,rest=match.groups()
        args=rest.split(", ")
        numeric=tuple(float(t.removesuffix("f"))for t in args[:5])
        params=dict(a.split(": ")for a in args[5:])
        adjacent="R%02d"%int(params['from']) if 'from' in params else "无"
        shadow={"0":"无","1":"中","2":"中","3":"极高"}[params.get("shadow","0")]
        entries.append((int(room),name,numeric,shadow,adjacent))
    documented=[]
    for row in txt(table).splitlines():
        if not row.startswith("| R"):continue
        cells=[c.strip()for c in row.split("|")[1:-1]]
        documented.append((int(cells[0][1:3]),cells[1],tuple(map(float,cells[2:7])),cells[7],cells[8]))
    require(len(entries)==60 and entries==documented,"All source positions, radius, energy, shadow and adjoining-room settings match lighting sheet")
    require(len(entries)==60 and all(0<m[2][3]<=5 and m[2][4]>0 for m in entries),"Point-light range within five metres before clamping")

def scene_assets():
    """Inspect a populated Unity project without loading a Player or modifying assets."""
    scene=base/'Assets/Scenes/神殿环境.unity'
    if not scene.is_file():
        print('INFO   Build the scene first for serialized reference checks')
        return
    content=txt(scene)
    seen={}
    for p in (base/'Assets').rglob('*.meta'):
        guid=re.search(r'(?m)^guid:\s*([a-f0-9]{32})',txt(p))
        if not guid or guid[1] in seen:
            require(False,'Missing or duplicate Unity GUID '+str(p.relative_to(base)))
            continue
        seen[guid[1]]=p.relative_to(base).as_posix()[:-5]
    refs={asset:key for key,asset in seen.items()}
    necessary=['Assets/Scripts/LoopWalker.cs','Assets/Scripts/TempleLoop.cs',
               'Assets/新地编/整座神殿.fbx','Assets/新地编/位置点与路线.fbx','Assets/新地编/data.json']
    require(all(refs.get(p,'MissingGuid') in content for p in necessary),'Scene linked to both FBXs, room data and walk scripts')
    lights=re.findall(r'(?ms)^--- !u!108 [^\n]*\n(.*?)(?=^--- !u!|\Z)',content)
    require(len(lights)==1 and all(re.search(r'(?m)^  '+k+r': '+v+r'$',lights[0]) for k,v in
            [('m_Type','2'),('m_Range',r'4\.5'),('m_Enabled','0')]) and 'm_Sun: {fileID: 0}' in content,
            'Only the unlit 4.5 m handheld point source is serialized in the scene')
    require(all('importLights: 0' in txt(p+'.meta') for p in necessary[2:4]),'No imported FBX lights')
    pipeline=txt('Assets/Settings/PC_RPAsset.asset')
    main='Assets/Settings/PC_Renderer.asset';mirror='Assets/Settings/PC_Reflection.asset'
    order=re.search(r'(?m)^  m_RendererDataList:\n((?:  - .*\n)+)',pipeline)
    require(bool(order) and re.findall(r'guid: ([a-f0-9]{32})',order[1])==[refs.get(main),refs.get(mirror)],
            'Camera and reflection renderer indices')
    require(refs.get('Assets/Scenes/神殿环境.unity','MissingGuid') in txt('ProjectSettings/EditorBuildSettings.asset'),
            'Enabled scene GUID in build settings')
    require(all((base/('Assets/Resources/'+key)).is_file()for key in (
        'InteriorProbe.compute','VaultRadiance.asset','FootTraffic.asset','LimeWash.asset',
        'KeepHolyAir.mat','KeepHolyMote.mat','KeepSky.mat','KeepWickGlow.mat')),
        'Precomputed resources, reflection shader and material dependencies')

def walkcheck(path):
    s=path.read_text(encoding='utf-8-sig')
    require(s.count('落脚 ')==30 and len(re.findall('落脚 .*? 对 在 ',s))==30,'V0.2 landing x 30')
    require(s.count('：走通，')==18 and s.count('：没走通，')==1 and '挡住的是 中枢大厅_门扇' in s,'18 passages plus blocked door')
    require(s.count('翻面，圈数加一，对')==4 and '翻面并回到寝殿，对' in s and '拨不开' not in s and '不对' not in s and '拨不动，对' in s and '拨开了，对' in s,'Mirror, door latch, terminal and respawn')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--walk',type=Path)
    args=ap.parse_args()
    check_files()
    check_positions(txt('Assets/Scripts/Lighting/RoomLights.cs'))
    scene_assets()
    if args.walk: walkcheck(args.walk)
    sys.exit(bool(failed))
