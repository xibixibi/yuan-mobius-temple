"""python -B 06藏点净空.py B06a
Read only after export + freeze + capture. JSON stdout. 0=checked #52, 1=review, 2=bad evidence.
"""
import importlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
old=importlib.import_module('05藏点净空')
audit=old.audit
read,require,guard=audit.read,audit.require,audit.guard
ND06='5d208a2840f0eb2edf968e039579f049a176050ed1f9eafa59f78caf8b22a36a'
key='Assets/Environment/Models/Env09'
prefix='R01_C_Wardrobe'
baseline=old.W/'取证/B05b/工程'

def frozen(folder,out):
    f=folder/'工程'
    pins=audit.pins_for(f/'hashes.csv')
    source=audit.pins_for(folder/'source.csv')
    require(source['环境美术/09_寝殿日用与环境叙事/build.py']==ND06,'09 source differs from ND_06')
    assembly=read(folder/'assembly.sha256').decode('utf-8-sig').strip().lower()
    require([v for k,v in pins.items() if k.endswith('/Assembly-CSharp.dll')]==[assembly],'assembly drift')
    data=read(f/'Env09.json')
    spec=json.loads(data)
    digest=pins[key+'.fbx']
    require(spec['module']=='09' and audit.sha(data)==pins[key+'.json'] and spec['sha256'].lower()==digest,
            'Env09 JSON / FBX pins disagree')
    oldpins=audit.pins_for(baseline/'hashes.csv')
    before=read(baseline/'Env09.json')
    require(audit.sha(before)==oldpins[key+'.json'] and oldpins[key+'.fbx']!=digest,'stale or invalid 09 export')
    old09=json.loads(before)
    out['pins']=dict(source=ND06,json=audit.sha(data),fbx=digest,assembly=assembly,
        rig_drift_vs_B05b=[k for k in old.RIG if pins.get(k)!=oldpins.get(k)])
    out['boxes_equal_B05b']=spec['boxes']==old09['boxes']
    out['remove_equal_B05b']=spec['remove']==old09['remove']
    objs=[q for q in spec['objects'] if q['name'].startswith(prefix)]
    topology=audit.rows(read(f/'EnvironmentTopology.csv'))
    imported=sorted((r['mesh'],int(r['level']),r['fbx'],int(r['expected']),int(r['imported']))
           for r in topology if r['module']=='09' and r['room']=='R01' and r['mesh'].startswith(prefix))
    require(imported==sorted((o['name'],o['lod'],o['source'],o['tri'],o['tri']) for o in objs),
            'Unity imported topology drift')
    out['imported']=imported
    for p in (f/'Env09.fbx',audit.unity/(key+'.fbx')):
        if p.is_file():
            data=read(p)
            if audit.sha(data)==digest:
                out['fbx_location']='frozen copy' if p.parent==f else 'hash-matched export'
                break
    else:
        raise ValueError('No hash-matched Env09.fbx in freeze or S export')
    geo=audit.records(data)
    mats=audit.materials(data)
    for q in objs:
        g=geo[q['source']]
        slots,ids=mats[q['source']]
        idx=g[b'PolygonVertexIndex']
        count=sum(i<0 for i in idx)
        require(q['room']=='R01' and q['state']=='C' and len(idx)-2*count==q['tri']
            and slots==q['mats'] and len(ids) in (1,count) and min(ids)>=0 and max(ids)<len(slots),
            'FBX topology / materials mismatch '+q['source'])
    return objs,geo,mats

def region(local,materials):
    # Cabinet coordinates in metres. Disjoint cloth regions from the current
    # shell bounds; each disconnected stitch/lining/trim is measured in situ.
    (x0,x1),(y0,y1),(z0,z1)=[(min(a),max(a)) for a in zip(*local)]
    if x0>.49 and x1<.92 and y0>.25 and y1<.42 and z0>1.28 and z1<1.67:
        return 'corner'
    if not materials.intersection({'Wine','Linen'}):return None
    if y1<-.35:return 'outer'
    if y0>-.35 and x1<0:return 'coat'
    if y0>-.35 and x0>0:return 'fold'
    return 'unresolved'

def textiles(objs,geo,mats,lod):
    selected=[o for o in objs if o['lod']==lod and o['name']==prefix+'Fittings']
    require(len(selected)==1,'WardrobeFittings LOD '+str(lod))
    obj=selected[0]
    require(obj['scale']==[1,1,1] and obj['rotation'][::2]==[0,0],'cabinet is not rigid yaw')
    yaw=2*math.atan2(obj['rotation'][1],obj['rotation'][3])
    require(abs(math.degrees(yaw)+62)<.001 and math.dist(obj['position'],(-5.75,13,-10.9))<.0001,
            'wardrobe moved from #52')
    px,py,pz=obj['position']
    co,si=math.cos(yaw),math.sin(yaw)
    g=geo[obj['source']]
    raw=g[b'Vertices']
    slots,ids=mats[obj['source']]
    local=[(-x,z,y) for x,y,z in zip(raw[::3],raw[1::3],raw[2::3])]
    world=[(px+co*x+si*y,py+z,pz-si*x+co*y) for x,y,z in local]
    roots=list(range(len(local)))
    def root(i):
        while roots[i]!=i:
            roots[i]=roots[roots[i]]
            i=roots[i]
        return i
    faces=[]
    face=[]
    for k in g[b'PolygonVertexIndex']:
        i=k if k>=0 else ~k
        require(i<len(roots),'FBX vertex index')
        if face:roots[root(i)]=root(face[0])
        face.append(i)
        if k<0:
            require(len(face)>=3,'degenerate face')
            faces.append((slots[ids[0 if len(ids)==1 else len(faces)]],face))
            face=[]
    require(not face,'truncated FBX polygon')
    shells=defaultdict(list)
    for m,f in faces:shells[root(f[0])].append((m,f))
    triangles=defaultdict(list)
    counts=defaultdict(Counter)
    vertices=defaultdict(set)
    pieces=Counter()
    for group in shells.values():
        used={i for m,f in group for i in f}
        name=region([local[i] for i in used],{m for m,f in group})
        if not name:continue
        pieces[name]+=1
        vertices[name].update(used)
        for m,f in group:
            counts[name][m]+=1
            # Any triangulation on these polygon vertices is contained in the union.
            triangles[name].extend(combinations([world[i] for i in f],3))
    require(triangles and sum(c['Wine']+c['Linen'] for c in counts.values())==
            sum(m in ('Wine','Linen') for m,f in faces),'unaccounted textiles')
    trees={n:old.tree(ts) for n,ts in triangles.items()}
    info={n:dict(material_faces=counts[n],components=pieces[n],vertices=len(vertices[n]),
                 triangle_candidates=len(ts),min_world_y=round(trees[n][0][1][0],6),
                 local_bounds=[(round(min(a),6),round(max(a),6)) for a in zip(*(local[i] for i in vertices[n]))])
          for n,ts in triangles.items()}
    return trees,info

def main(batch):
    guard()
    require(re.fullmatch(r'B[0-9]{2}[a-z]?',batch),'expected B06a')
    folder=old.W/'取证'/batch
    out=dict(batch=batch,trace_hashes={},limits=[
        'Static projection of ND_06 geometry onto recorded movement. No runtime cloth, solver trajectory, eye clipping or gameplay proof.',
        'Controller feet x,s,y in metres. B mirrored to A. Nominal radius 270 mm inferred for access, checked on footing where present. No skin subtraction.',
        'Gaps in mm are axis-to-surface distances less radius. Size-before-Move is reconstructed. Linear lower bound subtracts half a chord, a nonpositive bound alone does not establish contact.',
        'WardrobeFittings cloth-bearing components include attached trim. Corner region includes its fasteners. High polygons use all possible vertex triangles. Case and doors are topology checks only.',
        'Access #52 is crouch-in then stand-out. Q07_wardrobe is a separate fully crouched check when available.'])
    objs,geo,mats=frozen(folder,out)
    data=old.groups(folder/'access/access_ticks.csv',True,out)
    keys=[face+'_52' for face in 'AB']
    fp=folder/'footing/footing_ticks.csv'
    out['footing_available']=fp.is_file()
    if fp.is_file():
        data.update(old.groups(fp,False,out))
        keys.extend(face+'_Q07_wardrobe' for face in 'AB')
    require(all(data.get(k) for k in keys),'missing A or B trace')
    out['routes']={k:old.route(k,data[k]) for k in keys}
    out['clothing']={}
    warnings=[]
    for lod in (0,1):
        guard()
        trees,parts=textiles(objs,geo,mats,lod)
        if 'unresolved' in trees:warnings.append('unresolved textile measured LOD'+str(lod))
        for label in ('coat','fold','outer','corner'):
            if label not in trees:warnings.append('feature not identified '+label+' LOD'+str(lod))
        if not lod and not parts.get('fold',{}).get('material_faces',{}).get('Linen'):
            warnings.append('fold lining not identified in high LOD')
        checks={k:{} for k in keys}
        for part,node in trees.items():
            cache=lru_cache(None)(lambda axis:old.nearest(axis,node)-old.R)
            for k in keys:
                checks[k][part]=old.clearance(data[k],cache)
            cache.cache_clear()
        out['clothing']['LOD'+str(lod)]=dict(parts=parts,routes=checks)
    routes=out['routes']
    out['summary']=dict(
        marks_reached_and_exited=all(routes[f+'_52']['hide_and_return'] for f in 'AB'),
        posture_and_nodes=all(not row['posture_mismatch'] and all(e['reached'] for e in row['ends'])
                              for row in routes.values()),
        after_spawn_air_frames={k:sum(e['frames'] for e in routes[k]['air']['after_spawn']) for k in keys},
        min_linear_lower_mm={k:{part:min(l['routes'][k][part]['linear_lower_mm'] for l in out['clothing'].values()
                               if part in l['routes'][k]) for part in sorted(set().union(
                               *(l['routes'][k].keys() for l in out['clothing'].values())))} for k in keys})
    if not out['boxes_equal_B05b'] or not out['remove_equal_B05b']:warnings.append('09 contacts or removal changed')
    if out['pins']['rig_drift_vs_B05b']:warnings.append('review changed controller or recorder against B05b')
    if not out['summary']['marks_reached_and_exited'] or not out['summary']['posture_and_nodes']:
        warnings.append('route or posture')
    if min(v for r in out['summary']['min_linear_lower_mm'].values() for v in r.values())<=0:
        warnings.append('nonpositive conservative gap')
    out['review']=warnings
    out['complete']=True
    guard()
    return out

if __name__=='__main__':
    try:
        require(len(sys.argv)==2,'python -B 06藏点净空.py B06a')
        result=main(sys.argv[1])
        print(json.dumps(result,allow_nan=False,separators=(',',':')))
        sys.exit(1 if result['review'] else 0)
    except Exception as exc:
        print(json.dumps(dict(complete=False,error=str(exc))))
        sys.exit(2)
