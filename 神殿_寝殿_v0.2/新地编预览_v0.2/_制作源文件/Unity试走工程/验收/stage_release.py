"""Local, reproducible release staging for the V0.2 Unity environment."""
from pathlib import Path
from argparse import ArgumentParser
from hashlib import sha256
import csv,json,shutil,re,zipfile,sys,os
U=Path(__file__).resolve().parents[1]
S=U.parent
A=S/'环境美术'
EXE='圆与莫比乌斯环_环境重制'
def digest(file):
    with file.open('rb') as f:
        h=sha256()
        for chunk in iter(lambda:f.read(2<<20),b''):h.update(chunk)
        return h.hexdigest()
def put(f,g):
    assert f.is_file() and not f.is_symlink(),f
    g.parent.mkdir(exist_ok=True,parents=True)
    if g.exists():
        if g.stat().st_size!=f.stat().st_size or digest(f)!=digest(g):raise FileExistsError(g)
        return
    shutil.copy2(f,g)
def ignore(p):
    return (p.name.startswith('.') or p.name in ('__pycache__','Temp','Logs','MemoryCaptures','Library','UserSettings','本地预览_不入库')
            or p.name.endswith(('.blend1','.blend2','.bak','.pyc','.log.tmp','.tmp','.suo','.csproj','.pdb','.ipch'))
            or 'BackUpThisFolder' in p.name or 'DoNotShip' in p.name)
def tree(f,g):
    assert f.is_dir() and not f.is_symlink(),f
    for p in f.iterdir():
        if not ignore(p):
            (tree if p.is_dir() else put)(p,g/p.name)
def hash_tree(d,target):
    with target.open('x',encoding='utf-8',newline='\n') as out:
        for f in sorted(p for p in d.rglob('*') if p.is_file() and p!=target):
            out.write(f'{digest(f)}  {f.relative_to(d).as_posix()}\n')
def zip_tree(folder,target):
    files=sorted(p for p in folder.rglob('*') if p.is_file())
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        for f in files:
            raw=f.suffix.lower() in ('.jpg','.png','.fbx','.mp4','.zip','.blend','.unity3d')
            z.write(f,f.relative_to(folder.parent).as_posix(),compress_type=zipfile.ZIP_STORED if raw else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        assert len(z.infolist())==len(files) and z.testzip() is None
        assert not any('BackUpThisFolder' in n or '..' in Path(n).parts for n in z.namelist())
    with target.with_suffix(target.suffix+'.sha256').open('x',encoding='utf-8') as txt:
        txt.write(digest(target)+'  '+target.name+'\n')
    print('ZIP verified',target.name,len(files),target.stat().st_size,flush=True)
def build_info(stage):
    file=sorted((stage/'Build').glob('Env-*.log'),key=lambda f:f.stat().st_mtime)[-1]
    text=file.read_text('utf-8',errors='replace')
    ok=re.findall('ENVIRONMENT BUILD Succeeded errors=0 warnings=0 bytes=([0-9]+)',text)
    m=re.findall(r'ENVIRONMENT layers=([0-9,]+) meshes=([0-9]+) lodGroups=([0-9]+) contactBoxes=([0-9]+) hiTriangles=([0-9]+) states=([0-9]+)',text)
    assert len(m)==1 and len(ok)==1,file
    if re.search(r"has been discarded|Shader error|is self-intersecting|not readable",text,re.I):
        raise ValueError('Inspect all model and shader imports: '+str(file))
    with (stage/'Build/EnvironmentTopology.csv').open(encoding='utf-8-sig') as stream:
        top=list(csv.DictReader(stream))
    assert len(top)==int(m[0][1])+int(m[0][2])
    assert all(r['expected']==r['imported'] and r['readable']=='False' for r in top)
    stats=dict(zip(['meshes','lod','boxes','triangles','states'],map(int,m[0][1:])))
    stats.update(modules=m[0][0].split(','),bytes=int(ok[0]),log=file.name,hash=digest(file))
    return stats
def stage_player(stage,dest):
    win=stage/'Build/Win64'; out=dest/'Windows试玩'
    info=build_info(stage)
    tree(win,out)
    for rel in (EXE+'.exe','UnityPlayer.dll',EXE+'_Data/Managed/Assembly-CSharp.dll','D3D12/D3D12Core.dll','01 清晨主殿.cmd','02 清晨试走.cmd','03 窗口试走.cmd','04 四倍抗锯齿.cmd'):
        fn=out/rel
        assert fn.is_file() and fn.stat().st_size>0,fn
    assert not any('BackUpThisFolder' in p.name for p in out.iterdir())
    for p in out.glob('*.cmd'):assert EXE+'.exe' in p.read_text('utf-8-sig')
    put(out/'启动说明.txt',dest/'使用说明.txt')
    qa=dest/'验收';qa.mkdir(exist_ok=True,parents=True)
    (qa/'构建标识.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf-8')
    for f in ('EnvironmentObjects.csv','EnvironmentTopology.csv'):
        put(stage/'Build'/f,qa/f)
    hash_tree(out,qa/'Windows文件.sha256')
    zip_tree(out,dest/'圆与莫比乌斯环_v0.2_环境试玩_Win64.zip')
def stage_source(stage,dest,assembly):
    root=dest/'工程';art=root/'_制作源文件/环境美术';project=root/'_制作源文件/Unity试走工程'
    for part in ('Assets','ProjectSettings','Packages'):
        tree(stage/part,project/part)
    for part in ('开发版入口','美术','验收'):tree(U/part,project/part)
    for name in ('README.md','Build-Environment.ps1','Build-Lighting.ps1','Verify-Lighting.py'):put(U/name,project/name)
    for p in (U/'Assets').rglob('*'):
        if p.is_file() and not ignore(p):
            rel=p.relative_to(U)
            assert (project/rel).is_file(),rel
            if p.suffix!='.meta':assert digest(project/rel)==digest(p),rel
    for sub in ('Scenes/神殿环境.unity','新地编/整座神殿.fbx','新地编/位置点与路线.fbx','Resources/VaultRadiance.asset','Resources/FootTraffic.asset'):
        assert (project/'Assets'/sub).stat().st_size>3000,sub
    tree(S/'Blender脚本',art.parent/'Blender脚本')
    put(S.parent/'模型/新地编_v0.2.blend',root/'模型/新地编_v0.2.blend')
    tree(A,art)
    for f in (U/'Build/ArtSources').glob('Env*.blend'):put(f,project/'Build/ArtSources'/f.name)
    tree(assembly,root/'Blender总装')
    models=sorted((project/'Assets/Environment/Models').glob('Env*.json'))
    assert len(models)==len(list((project/'Build/ArtSources').glob('Env*.blend')))
    for j in models:
        data=json.loads(j.read_text('utf-8'))
        assert digest(j.with_suffix('.fbx'))==data['sha256']
        assert (project/'Build/ArtSources'/j.with_suffix('.blend').name).stat().st_size>1000
    assert (root/'Blender总装/神殿环境_总装.blend').is_file()
    assert (root/'Blender总装/构件库/神殿 · 组件与材质.blend').is_file()
    for f in (A/'00_集成').glob('打开工程*.md'):put(f,root/f.name)
    print('Source verified',len(models),'environment meshes and scenes | files',sum(p.is_file() for p in root.rglob('*')))
    hash_tree(root,dest/'验收/源工程文件.sha256')
    zip_tree(root,dest/'圆与莫比乌斯环_v0.2_工程与构件库.zip')
def main():
    p=ArgumentParser()
    p.add_argument('step',choices=['player','source','seal'])
    p.add_argument('stage',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--assembly',type=Path)
    q=p.parse_args()
    if q.step=='player':stage_player(q.stage,q.dest)
    if q.step=='source':stage_source(q.stage,q.dest,q.assembly)
    if q.step=='seal':hash_tree(q.dest,q.dest/'交付文件.sha256')
if __name__=='__main__':main()
