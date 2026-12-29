"""E13_01. Run with python -B. Inputs are data only, including the C# and Python sources."""
import sys
sys.dont_write_bytecode = True

import argparse
import ast
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import re
import unittest

import shell_geometry as geo
import shell_lights as lighting

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DEFAULT = ROOT/'神殿_寝殿_v0.2'/'新地编预览_v0.2'/'_制作源文件'
A = Path('环境美术')
U = Path('Unity试走工程')
MODELS = U/'Assets/Environment/Models'
BASE = A/'00_集成/baseline.json'
ORIGINAL = U/'Assets/新地编/整座神殿.fbx'
WALL = '寝殿_圆墙_01'
NEW = 'R01_S_RoundWall'
GRATE = '寝殿_地心铜栅_01'
OLD = {WALL} | {'寝殿_%s_%02d'%(part,i) for part in ('窗玻璃','窗花格') for i in range(1,6)}
SIDE = re.compile(r'CarvedReveal|LancetGlassBack|FineSaddleCames|SideGlass|WindowGlass|窗玻璃|窗花格',re.I)
PENDING = ['Unity 实际导入、门槛与固定碰撞、不同 LOD 可见墙缝、井道双向实景和污损挂件贴合',
           '重烘后核窗形残光与探针，逐帧记录稳态/双向过门/跳房/翻面/手灯下启用且有强度的灯']
ERRORS = (ValueError, OSError, KeyError, IndexError, TypeError, AttributeError, OverflowError,
          SyntaxError, geo.struct.error, geo.zlib.error, ZeroDivisionError)


def stopped():
    return (ROOT/'环境暂停.flag').exists()


def no_duplicates(pairs):
    data = {}
    for key,value in pairs:
        if key in data:
            raise ValueError('重复 JSON 键 '+key)
        data[key] = value
    return data


def finite_number(text):
    n = float(text)
    geo.need(math.isfinite(n),'非有限数值')
    return n


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def explain(exc):
    if isinstance(exc, OSError):
        return type(exc).__name__
    return type(exc).__name__+' '+str(exc)[:140]


def outcome(rows):
    counts = Counter(x['status'] for x in rows)
    return 1 if counts['FAIL'] else 2 if counts['UNKNOWN'] or not rows else 0


class Audit:
    def __init__(self, src):
        self.src = src
        self.rows, self.fingerprints, self.stats = [], {}, {}
        self.orig, self.layers, self.authors = {}, {}, {}
        self.trust = set()
        self.code = {}

    def put(self, ident, obj, expect, actual, ok, basis):
        status = 'UNKNOWN' if ok is None else 'PASS' if ok else 'FAIL'
        self.rows.append(dict(id=ident, object=obj, expected=expect, actual=actual,
                              status=status, basis=str(basis).replace('\\','/')))

    def guard(self, ident, label, fn, *args):
        if stopped():
            raise InterruptedError('STOP')
        try:
            return fn(*args)
        except InterruptedError:
            raise
        except ERRORS as e:
            self.put(ident, str(label), '完整可解析的输入', explain(e), None, label)
            return None

    def load(self, rel, binary=False):
        path = self.src/rel
        key = rel.as_posix()
        before = path.stat()
        self.stats[key] = (before.st_size,before.st_mtime_ns)
        if binary:
            value = digest(path)
            self.fingerprints[key] = value
            return value
        data = path.read_bytes()
        self.fingerprints[key] = hashlib.sha256(data).hexdigest()
        raw = data.decode('utf-8-sig')
        if rel.suffix == '.json':
            return json.loads(raw,object_pairs_hook=no_duplicates,parse_float=finite_number,
                              parse_constant=lambda s:geo.need(False,'非有限数字 '+s))
        return raw

    def finish(self):
        changed = []
        for key,stamp in self.stats.items():
            try:
                st = (self.src/key).stat()
                if (st.st_size,st.st_mtime_ns) != stamp:
                    changed.append(key)
            except OSError:
                changed.append(key)
        if changed:
            self.put('IO.CHANGE','审计时输入发生变化','同一快照',changed,None,'请重跑')
        return result(self.rows,self.fingerprints,PENDING)


def result(rows,files,pending):
    summary = {k:sum(r['status']==k for r in rows) for k in ('PASS','FAIL','UNKNOWN')}
    return dict(job='E13_01',role='TD/E13',inputs_sha256=files,checks=rows,summary=summary,
                exit_code=outcome(rows),runtime_pending=pending)


def expand(base, replacements):
    pairs,errors = [],[]
    for room,prefixes in replacements.items():
        if room not in base or not isinstance(prefixes,list):
            errors.append([room,'错房或前缀表格式错误'])
            continue
        for prefix in prefixes:
            names = [n for n in base[room] if prefix and n.startswith(prefix)]
            if not names:
                errors.append([room,prefix,'无匹配'])
            pairs.extend((room,n) for n in names)
    return pairs,errors


def retire(base, pairs):
    issues,seen = [],set()
    for room,name in pairs:
        record = base.get(room,{}).get(name)
        if name in seen:
            issues.append([room,name,'重复移除'])
        if record is None or not record['group'].startswith(room+'_'):
            issues.append([room,name,'错房或缺件'])
        elif any(word in name for word in ('门闩','灯龛','仪轨牌','门扇')):
            issues.append([room,name,'禁止移除'])
        else:
            seen.add(name)
    return set(base['R01'])-seen, issues


def stale_windows(objects):
    index = {q['node']:q for q in objects}
    bad,attachments,broken = [],[],[]
    for q in objects:
        source = index.get(q.get('source') or q['node'])
        main = index.get(q['main'])
        if not source or not main or main['lod'] or (q['lod'] and main['room']!=q['room']):
            broken.append(q['node'])
        if (not q['name'].startswith(q['room']+'_'+q['state']+'_') or
            q['lod'] not in (0,1) or q['tri']<=0 or not q['mats']):
            broken.append(q['node'])
        if q['room'] != 'R01':
            continue
        if re.search(r'EastLancet|WestReveal',q['name']) and q['state'] in ('D2','D3','D4'):
            attachments.append(q['name'])
        for piece in (q,source,main):
            if not piece:
                continue
            name = piece['name']
            if SIDE.search(name) or any(s in ('冷窗','彩窗','暖窗','课窗','南窗','玻璃','Glass','星穹')
                                        for s in piece['mats']):
                bad.append([q['node'],q['name'],q['lod'],name])
                break
    return bad,attachments,broken


def source_module(a, folder):
    mid = folder.name.split('_')[0]
    rel = folder.relative_to(a.src)
    replacements = a.load(rel/'replace.json') if (folder/'replace.json').exists() else {}
    pairs,issues = expand(a.orig,replacements)
    boxes = a.load(rel/'colliders.json') if (folder/'colliders.json').exists() else []
    a.authors[mid] = pairs,boxes,issues
    if mid=='02':
        tree = ast.parse(a.load(rel/'build.py'))
        names = [n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str)]
        hit = [n for n in names if n.startswith('R01_') and SIDE.search(n)]
        a.put('A.SOURCE.WALL','02 设计源','含固定墙命名，无旧侧窗生成名',
              {'wall':NEW in names,'window_literals':hit},
              True if NEW in names and not hit else None,rel/'build.py')


def load_layer(a, path):
    rel = path.relative_to(a.src)
    layer = a.load(rel)
    mid = path.stem[3:]
    geo.need(mid and layer['module']==mid and isinstance(layer['objects'],list)
             and layer['objects'] and isinstance(layer['remove'],list)
             and isinstance(layer['boxes'],list),'模块编号、对象表或退役/碰撞表异常')
    a.layers[mid] = layer
    fbx = rel.with_suffix('.fbx')
    sha = a.load(fbx,binary=True)
    if sha.lower()!=layer['sha256'].lower():
        a.put('A.HASH.'+mid,fbx.as_posix(),layer['sha256'],sha,False,rel)
        return
    with (a.src/fbx).open('rb') as f, geo.mmap.mmap(f.fileno(),0,access=geo.mmap.ACCESS_READ) as data:
        raw = geo.Binary(data)
        entries = layer['objects']
        refs = {q.get('source') or q['node'] for q in entries}
        missing = sorted(refs-set(raw.index))
        for name in refs.intersection(raw.index):
            links = raw.meshes[raw.index[name]]
            if len(links)!=1 or links[0] not in raw.geo:
                missing.append(name+' 无唯一几何')
        extra = sorted(set(raw.index)-refs)
        if missing or extra:
            a.put('A.FBX.'+mid,path.stem,'source 与 FBX 模型集合一致',
                  {'missing':missing,'extra':extra},False,fbx)
            return
    a.trust.add(mid)


def assembly(a):
    a.orig = a.load(BASE)
    geo.need(all(isinstance(a.orig['R%02d'%i],dict) for i in range(1,16)),'房表缺失')
    owners = Counter(n for names in a.orig.values() for n in names)
    duplicate = [n for n,v in owners.items() if v>1]
    missing = sorted(OLD-set(a.orig['R01']))
    a.put('A.BASE','基线 15 房','全局原件唯一，旧墙、玻璃、花格共 11 件有据',
          {'duplicates':duplicate,'absent':missing},False if duplicate else None if missing else True,BASE)
    folders = sorted(p for p in (a.src/A).glob('[0-9][0-9]_*') if any(
        (p/name).is_file() for name in ('build.py','replace.json','colliders.json')))
    paths = sorted((a.src/MODELS).glob('Env*.json'))
    for f in folders:
        if f.name[:2] in a.authors:
            a.put('A.ID',f.name,'唯一模块号','重复',False,A)
        a.guard('IO.DESIGN',f.relative_to(a.src),source_module,a,f)
    for p in paths:
        a.guard('IO.ENV',p.relative_to(a.src),load_layer,a,p)
    extra = sorted(p.name for p in (a.src/MODELS).glob('Env*.fbx') if not p.with_suffix('.json').exists())
    no_export = sorted(a.authors.keys()-a.layers.keys())
    no_source = sorted(a.layers.keys()-a.authors.keys())
    a.put('A.PAIRS','源与导出','模块成对，有 JSON 与 FBX',
          {'not_exported':no_export,'no_source':no_source,'orphan_fbx':extra},
          True if a.layers and not (extra or no_export or no_source) else None,MODELS)
    a.put('A.HASH','导出源模型','全部 FBX 的 SHA256、source 连接与 JSON 匹配',
          {'json':len(paths),'verified':len(a.trust),'unverified':sorted(p.stem for p in paths if p.stem[3:] not in a.trust)},
          True if paths and len(paths)==len(a.trust) else None,MODELS)
    # No source hash in the exporter. A later build.py is a review flag, never proof of a bad mesh.
    newer = []
    for f in folders:
        layer = f.name[:2]
        if layer not in a.layers:
            continue
        if not any(q.get('room')=='R01' for q in a.layers[layer]['objects']):
            continue
        design = (f/'build.py').relative_to(a.src)
        a.load(design,binary=True)
        if (f/'build.py').stat().st_mtime_ns > (a.src/MODELS/('Env'+layer+'.json')).stat().st_mtime_ns:
            newer.append(design.as_posix())
    a.put('A.FRESH','R01 制作源时间','制作脚本无晚于其清单的修改',
          {'newer_than_json':newer},None if newer or not folders else True,'A/*/build.py 与 Env*.json 修改时刻')
    a.design, a.exported, issues = [],[],[]
    bad,attachments,broken = [],[],[]
    drift = {}
    for mid in sorted(a.layers.keys()|a.authors.keys()):
        authored,boxes,errs = a.authors.get(mid,([],[],[]))
        issues.extend([[mid,*e] for e in errs])
        a.design.extend(authored)
        layer = a.layers.get(mid,{})
        removed = [(r['room'],r['name']) for r in layer.get('remove',[])]
        a.exported.extend(removed)
        if mid in a.layers and (Counter(removed)!=Counter(authored) or layer['boxes']!=boxes):
            drift[mid] = {'missing':list((Counter(authored)-Counter(removed)).elements()),
                          'stale':list((Counter(removed)-Counter(authored)).elements()),
                          'box_change':layer['boxes']!=boxes}
        objects = layer.get('objects',[])
        hits,attach,errors = stale_windows(objects)
        bad.extend(hits)
        attachments.extend(attach)
        broken.extend(errors)
        if len({q['node'] for q in objects}) != len(objects):
            broken.append(mid+' 重复 node')
    a.put('A.PREFIX','replace.json','每个前缀在原房有匹配',issues,
          not issues if a.authors else None,'A/*/replace.json + A/00_集成/export.py')
    for tag, pairs, complete in [('DESIGN',a.design,len(folders)==len(a.authors) and bool(folders)),
                                  ('EXPORT',a.exported,len(paths)==len(a.layers) and bool(paths))]:
        net,errors = retire(a.orig,pairs)
        if tag=='EXPORT':
            a.net = net
        a.put('A.RETIRE.'+tag,tag,'无重退、错房或受保护件',
              {'count':len(pairs),'issues':errors},False if errors else True if complete else None,
              'EnvAssembler.Retire + baseline.json')
        old = sorted(net & OLD)
        ok = None if not complete or missing else not old
        a.put('A.WINDOWS.'+tag,tag+' R01','当前整墙替换方案下退役 11 个旧件',
              {'remaining':old,'retired':len(OLD-set(missing))-len(old),
               'net_count':len(net),'net_originals':sorted(net)},ok,
              'A/*/replace.json' if tag=='DESIGN' else 'Env*.json/remove')
    a.put('A.SYNC','逐模块移除与碰撞','设计源和导出一致',drift,False if drift else
          None if no_source or no_export or not paths else True,'replace.json + colliders.json ↔ Env*.json')
    a.put('A.REFS','节点与 LOD 引用','同层 source、main 可解析，名称与房号状态一致',broken,
          not broken if paths else None,MODELS)
    a.put('A.RESIDUE','R01 主件、LOD 与共享几何','无旧侧玻璃、窗套或鞍形铅框',
          {'primary':sum(h[2]==0 for h in bad),'lod':sum(h[2]!=0 for h in bad),'objects':bad},
          False if bad else True if len(a.trust)==len(paths) and paths and not broken else None,MODELS)
    a.put('A.FITTINGS','东/西污损件','单列 D2–D4，贴合另验',
          {'EastLancet/WestReveal':attachments,'R01_D2-D4':[q['name'] for q in
           a.layers.get('11',{}).get('objects',[]) if q['room']=='R01' and q['state'].startswith('D')]},
          True if '11' in a.layers else None,'Env11.json')

def near(seq,target,tol=.005):
    return len(seq)==len(target) and all(abs(x-y)<=tol for x,y in zip(seq,target))


def r01_objects(a):
    return [(mid,q) for mid,l in a.layers.items() for q in l['objects'] if q['room']=='R01']


def mounts(a, entries):
    by_layer = defaultdict(list)
    for mid,q in entries:
        geo.need(mid in a.trust, 'Env'+mid+' 未验证')
        by_layer[mid].append((q['node'],q.get('source') or q['node'],q))
    faces = {}
    for mid,req in by_layer.items():
        faces.update(geo.load_meshes(a.src/MODELS/('Env'+mid+'.fbx'),req))
    return faces


def wall(a):
    items = [(m,q) for m,q in r01_objects(a) if q['name']==NEW]
    mains = [q for m,q in items if q['lod']==0]
    ok = len(mains)==1 and all(q['state']=='S' for m,q in items)
    a.put('W.CORE',NEW,'唯一固定 S 主体，LOD 同属固定层',
          [[m,q['node'],q['state'],q['lod']] for m,q in items],ok if items else None,MODELS)
    if WALL in a.net:
        original = geo.load_meshes(a.src/ORIGINAL,[(WALL,WALL,None)])
        check_wall(a,WALL,original[WALL],ORIGINAL)
    if not items and WALL not in a.net:
        a.put('W.GEOM','原五孔、南门','替代实体墙的截面与开口','未识别承重墙，不能由退役推定封墙',None,MODELS)
    for mid,q in items:
        mesh = mounts(a,[(mid,q)])[q['node']]
        check_wall(a,q['node'],mesh,'Env'+mid+'.fbx / '+q['name']+' LOD'+str(q['lod']))


def check_wall(a,key,faces,basis):
    c,s = geo.extent(faces)
    closed = geo.closed_edges(faces)
    bays,door = geo.wall_samples(faces)
    a.put('W.DIM.'+key,key,'XZ(0,-8.5) 高12.70–19.60 外径16，闭壳',
          {'center':c,'size':s,'closed':closed},near(c,[0,16.15,-8.5],.015)
          and near(s,[16,6.9,16],.025) and closed,basis)
    a.put('W.SECTION.'+key,key,'北起向东为正，五处截面均穿过 7.50/8.00 两壁',
          bays,all(not v['bad'] for v in bays.values()),basis)
    a.put('W.DOOR.'+key,key,'南门净空 15 线无遮挡',{'blocked':door},not door,basis)


def box_evidence(boxes):
    fixed = []
    for b in boxes:
        if b['room']!='R01' or b['group']!='S':
            continue
        x,z,y = b['center']   # Blender x,y,z -> Unity x,z,y
        w,d,h = b['size']
        angle = math.radians(b['yaw'])
        if 7 <= math.hypot(x,z+8.5) <= 8.5 and min(w,d,h)>0:
            fixed.append((x,z,y,w/2,d/2,h/2,math.cos(angle),math.sin(angle)))
    def contains(x,z,y):
        return any(abs(y-c)<=h and abs((x-a)*co+(z-b)*si)<=w and abs((z-b)*co-(x-a)*si)<=d
                   for a,b,c,w,d,h,co,si in fixed)
    def hit(deg,y):
        t = math.radians(deg)
        return any(contains(r*math.sin(t),r*math.cos(t)-8.5,y) for r in (7.51,7.6,7.75,7.9,8.0))
    gaps = [j for j in range(-170,171) if not all(hit(j,h) for h in (13.25,14.51))]
    blocked = [j for j in range(173,188) if any(hit(j,h) for h in (13.25,14.51))]
    return len(fixed),len(gaps),blocked


def collider_path(src, boxes):
    # Never accept the shared baking path as a live MeshCollider.
    start = src.find('if(bake){')
    split = src.find('continue;}',start)
    if start<0 or split<0:
        return None,{'unknown':'未识别烘焙分支'}
    live = src[split+10:]
    mesh = re.search(r'if\(q\.name=="R01_S_RoundWall"&&q\.lod==0\)\{([^{}]+)\}',live)
    solid = bool(mesh and 'obj.AddComponent<MeshCollider>()' in mesh[1] and '.sharedMesh=m;' in mesh[1])
    count,gaps,door = box_evidence(boxes)
    box = 'foreach(varbindata.boxes)' in live and 'AddComponent<BoxCollider>()' in live
    evidence = {'runtimeMesh':solid,'S_boxes':count,'box_gap_angles':gaps if count else None,'box_door_blocked':door,
                'bakeMesh':'AddComponent<MeshCollider>()' in src[start:split]}
    if door:
        return False,evidence
    if solid or (box and count and not gaps):
        return True,evidence
    return (None if 'Collider' in live and not box and not mesh else False),evidence


def contacts(a):
    src = a.code['EnvAssembler']
    loop = a.code['LoopBuilder']
    boxes = [b for l in a.layers.values() for b in l['boxes']]
    state,proof = collider_path(src,boxes)
    active = any(q['name']==NEW and q['lod']==0 and q['state']=='S' and mid in a.trust
                 for mid,q in r01_objects(a))
    proof['exportedWall'] = active
    proof['retiredOld'] = WALL not in a.net
    wiring = 'EnvAssembler.Retire(go);' in loop and 'EnvAssembler.Mount(go,false);' in loop
    proof['wired'] = wiring
    a.put('W.COLLIDER','新墙运行时碰撞','固定 S 主模专用碰撞或全圈 S boxes，南门留空',
          proof,False if state is False or (proof['runtimeMesh'] and not active and WALL not in a.net and '02' in a.trust)
          else True if state and wiring and active and WALL not in a.net else None,
          'EnvAssembler.Mount(false) + LoopBuilder.Scene + Env*.json/boxes')


def contract(a):
    source = ast.parse(a.load(A/'00_集成/export.py'))
    prefix = any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
                 and n.func.attr=='startswith' and len(n.args)==1
                 and isinstance(n.args[0],ast.Name) and n.args[0].id=='prefix'
                 for n in ast.walk(source))
    live = a.code['EnvAssembler']
    retire_body = live.split('publicstaticvoidRetire(')[-1].split('publicstaticvoidMount(')[0]
    guard = ['foreach(varrinRead(path).remove)', '!retired.Add(r.name)',
             'piece.transform.parent.name.StartsWith(r.room+"_")',
             'piece.transform.childCount!=0','Object.DestroyImmediate(piece.gameObject);']
    missing = [x for x in guard if x not in retire_body]
    a.put('A.CONTRACT','清单执行路径','源码仍按前缀展开，Retire 按房间检查并销毁旧件',
          {'prefix':prefix,'unrecognized':missing},True if prefix and not missing else None,
          'A/00_集成/export.py + EnvAssembler.cs')


def door(a):
    old = a.orig['R01']
    names = ['寝殿_门套_01','寝殿_门扇_01','寝殿_门扇_02']
    r = old[names[0]]
    s = [-(r['min'][1]+r['max'][1])/2]+[-old[n]['location'][1] for n in names[1:]]
    s.extend([a.rooms['R01']['s1'],a.rooms['R02']['s0']])
    a.put('W.PORTAL','南门及 R02 界','门套 16，两扇合页 15.98，分房 16.5',
          s,near(s,[16,15.98,15.98,16.5,16.5],.01) and all(n in a.net and '壳' in old[n]['group'] for n in names),
          'baseline.json/min,max,location + data.json/rooms')


def vision(a):
    adj = [a.rooms[k]['adj'].split() for k in ('R01','R14')]
    src = a.code['TempleLoop']
    flags = ['visible[0]|=1<<13;' in src,'visible[13]|=1<<0;' in src]
    extra = re.search(r'links\[(?:0\]\|=1<<13|13\]\|=1<<0);',src)
    a.put('G.SIGHT','R01 ↔ R14','双向 visible，adj 和 links 无直连',
          {'adj':adj,'visible':flags,'extra_link':bool(extra)},
          False if extra or 'R14' in adj[0] or 'R01' in adj[1] else
          all(flags) if 'visible[i]' in src and 'links[i]' in src else None,
          'data.json/rooms + TempleLoop.CacheRooms')


def aligned(q):
    return q['state']=='S' and near(q['center'],[0,24.802,-8.5]) and near(q['size'],[2.166,.024,2.166])


def oculus(a):
    objs = [(m,q) for m,q in r01_objects(a) if 'Oculus' in q['mats'] and q['lod']==0]
    ok = len(objs)==1 and objs[0][0]=='03' and aligned(objs[0][1])
    a.put('G.OCULUS','Env03/Oculus','唯一 S 主件，轴 (0,-8.5)，净口半径 1.04，玻璃厚 0.024',
          [[m,q['name'],q['center'],q['size']] for m,q in objs],ok if '03' in a.layers else None,MODELS)
    if len(objs)!=1:
        a.put('G.CLOSED','Oculus','217 根垂线与闭壳','主件缺失或不唯一',None,MODELS)
        return
    q = objs[0][1]
    faces = mounts(a,objs)[q['node']]
    c,size = geo.extent(faces)
    data = geo.glass_samples(faces)
    a.put('G.CLOSED',q['name'],'双面穿过玻璃且无开边',
          dict(data,center=c,size=size),data['closed'] and data['miss']==0 and near(c,q['center'])
          and near(size,q['size']),'Env03.fbx + JSON 实例变换')


def grate(a):
    old = a.orig['R01']
    baseline = [n for n in (GRATE,'寝殿_地面基层_01','寝殿_地面石板_01') if n in a.net]
    entries = [(m,q) for m,q in r01_objects(a) if m=='00' and q['name'].startswith('R01_S_Grille') and not q['lod']]
    valid = all(near([q['center'][0],q['center'][2]],[0,-8.5]) and max(q['size'][0::2])<=2.605
                and 12.45<=q['center'][1]<=13.08 and q['state']=='S' for m,q in entries)
    a.put('G.PARTS','Env00 地栅','保留原件及六个同轴固定分件，按整体外径保护',
          {'original':GRATE in baseline,'parts':[[q['name'],q['size'][0],q['mats']] for m,q in entries]},
          len(entries)==6 and valid and GRATE in baseline and '壳' in old[GRATE]['group'] if '00' in a.layers else None,MODELS)
    if GRATE not in baseline:
        raise ValueError('铜栅本体缺失')
    basefaces = geo.load_meshes(a.src/ORIGINAL,[(n,n,None) for n in baseline])
    c,size = geo.extent(basefaces[GRATE])
    a.put('G.AXIS',GRATE,'中心 XZ=(0,-8.5)，外径 2.60，地坪 13',[c,size],
          near(c,[0,12.981,-8.5]) and near(size,[2.60,.082,2.60]),ORIGINAL)
    # Include all current R01 LOD0 meshes intersecting the test slab, not just the ironwork.
    slab = []
    for m,q in r01_objects(a):
        x,y,z = q['center']
        w,h,d = q['size']
        if not q['lod'] and abs(x)<=w*.5+1.02 and abs(z+8.5)<=d*.5+1.02 and y+h*.5>=12.35 and y-h*.5<=13.15:
            slab.append((m,q))
    mesh = mounts(a,slab)
    all_faces = [f for batch in (*basefaces.values(),*mesh.values()) for f in batch]
    actual_parts = []
    for mid,q in entries:
        if q['node'] not in mesh:
            actual_parts.append([q['name'],'无相交网格'])
            continue
        center,size = geo.extent(mesh[q['node']])
        if not near(center,q['center']) or not near(size,q['size']) or max(size[0::2])>2.605:
            actual_parts.append([q['name'],center,size])
    a.put('G.PARTS.FBX','Env00 分件实体','实际包围与清单偏差 ≤5 mm，最大外径 ≤2.605 m',
          actual_parts,not actual_parts if entries else None,'Env00.fbx/JSON')
    probe = geo.grate_samples(all_faces)
    a.put('G.SLOTS','栅缝垂直截面','0.62–1.02 m 环带十二扇区各有通缝',
          dict(probe,meshes=[q['name'] for m,q in slab]),all(probe['by_30deg']) if entries else None,
          '原铜栅、基层、地板和 R01 包围盒与探测带相交的 LOD0')

def source_files(a):
    for key in ('EnvAssembler','YuanBaker','LoopBuilder','TempleLoop','RoomLights','HolyAir','LightingStudio'):
        folder = 'Editor' if key in ('EnvAssembler','YuanBaker','LoopBuilder') else (
                 'Scripts' if key=='TempleLoop' else 'Scripts/Lighting')
        rel = U/'Assets'/folder/(key+'.cs')
        raw = a.guard('IO.CODE',rel,a.load,rel)
        if raw is not None:
            a.code[key] = lighting.compact(raw)
    for path in sorted((a.src/U/'Assets/Scripts').rglob('*.cs')):
        if path.stem not in a.code:
            rel = path.relative_to(a.src)
            src = a.guard('IO.CODE',rel,a.load,rel)
            if src:
                a.code[path.stem] = lighting.compact(src)
    a.data = a.load(U/'Assets/新地编/data.json')
    a.rooms = {q['code']:q for q in a.data['rooms']}
    geo.need(len(a.rooms)==15 and a.data['rooms'][0]['code']=='R01' and a.data['rooms'][13]['code']=='R14',
             '房号次序错误')


def run(src):
    a = Audit(src)
    if not src.is_dir():
        a.put('IO.ROOT','_制作源文件','存在的 S 目录','无法读取',None,'--input')
        return a.finish()
    a.guard('IO.ASSEMBLY',BASE,assembly,a)
    a.guard('IO.ORIGINAL',ORIGINAL,a.load,ORIGINAL,True)
    a.guard('IO.SOURCES',U/'Assets/新地编/data.json',source_files,a)
    for key,fn,label in [
        ('A.CONTRACT',contract,'export.py + EnvAssembler.cs'),('W.GEOM',wall,'Env02.fbx / 原始 FBX'),('W.PORTAL',door,'baseline + data'),
        ('W.COLLIDER',contacts,'EnvAssembler + LoopBuilder'),('G.SIGHT',vision,'TempleLoop + data'),
        ('G.CLOSED',oculus,'Env03 + Oculus'),('G.SLOTS',grate,'Env00 + 原始地栅'),
        ('L.PLAN',lighting.lights,'RoomLights + LightingStudio'),
        ('L.AIR',lighting.air,'HolyAir'),('L.BAKE',lighting.bake,'YuanBaker + data'),
        ('L.RETURN',lighting.residual,'R01 表面光'),('L.BOUNDS',lighting.bounds,lighting.B)]:
        a.guard(key,label,fn,a)
    return a.finish()


def self_test():
    import test_shell
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_shell)
    stream = io.StringIO()
    outcome_ = unittest.TextTestRunner(stream=stream,verbosity=1).run(suite)
    ok = outcome_.wasSuccessful() and outcome_.testsRun>0
    return result([dict(id='TEST',object='内存样例',expected='全部通过',actual={
        'count':outcome_.testsRun,'errors':[str(t) for t,_ in outcome_.errors+outcome_.failures]},
        status='PASS' if ok else 'FAIL',basis='test_shell.py')],{},[])


def main():
    parser = argparse.ArgumentParser(description='E13_01 封墙、井轴与灯位静态审计，仅读 S')
    parser.add_argument('--input','--source',dest='src',type=Path,default=DEFAULT,help='只读 _制作源文件 目录副本')
    parser.add_argument('--json',action='store_true',help='标准输出仅返回一个 JSON')
    parser.add_argument('--self-test',action='store_true',help='只运行内存反例')
    args = parser.parse_args()
    try:
        if stopped():
            raise InterruptedError()
        doc = self_test() if args.self_test else run(args.src)
        if stopped():
            raise InterruptedError()
    except InterruptedError:
        doc = result([dict(id='STOP',object='环境暂停.flag',expected='无停工标志',actual='已停工',
                           status='UNKNOWN',basis='开工与边界.md')],{},[])
    if args.json:
        print(json.dumps(doc,ensure_ascii=False,allow_nan=False))
    else:
        print('TD/E13 · E13_01', '内存自测' if args.self_test else '_制作源文件 / 只读')
        for r in doc['checks']:
            actual = json.dumps(r['actual'],ensure_ascii=False)
            print(f"{r['status']:7} {r['id']}  {r['object']} | 期望 {r['expected']} | 实得 {actual[:380]} | {r['basis']}")
        print(doc['summary'],'退出码',doc['exit_code'])
        for item in doc['runtime_pending']:
            print('实机待测',item)
    return doc['exit_code']


if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
