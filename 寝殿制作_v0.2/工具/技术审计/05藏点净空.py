"""python -B 05藏点净空.py B05b  /  B04 (old trace vs ND05, diagnostic only).
One JSON to stdout. Exit 2 = missing/inconsistent evidence. Inspect all findings,
including momentary loss of grounding and model gaps, even on a complete run.
"""
import importlib, json, math, re, sys
from collections import defaultdict
from functools import lru_cache
from itertools import groupby, combinations
from pathlib import Path

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
W=here.parents[1]
flag=W.parent/'环境暂停.flag'
if flag.exists(): raise SystemExit('环境暂停.flag')
sys.path.insert(0,str(here))
audit=importlib.import_module('05一致性')
guard,require,read=audit.guard,audit.require,audit.read
R=.27
EPS=.00001
# Nominal character: Size() anchors the center to height/2. Access does not log radius.
RIG={'Assets/Editor/LoopBuilder.cs':'9a7a0de42ce8cc11ac68e38b46a63aa3bbee0ab9a2a2cbcad11729faaa964e16',
     'Assets/Scripts/LoopWalker.cs':'2e84bb0383da8075aacfbc6434ab0ad858256a56f5c20d3f8562e24990b0bac7',
     'Assets/Scripts/Lighting/BedroomFooting.cs':'6676ed362633d82971a2b0f68a0678c47ae1009b58568c69f683bd28e134334a',
     'Assets/Scripts/Lighting/BedroomAccess.cs':'c008fbd28eadb64b2e8b5ee656744b7ecc172b8b9a314bf27154a0f0a12aab99'}
MARK={'51':(0.,4.4,14.10),'52':(-5.75,10.9,13.8)}

def capsule_distance(p,t):
    """Distance to vertical centerline [lo,hi]. End caps, edges and face crossings."""
    x,z,lo,hi=p
    a,b,c=t
    u,v=b[0]-a[0],b[2]-a[2]
    w,s=c[0]-a[0],c[2]-a[2]
    det=u*s-w*v
    if abs(det)>1.e-16:
        m=((x-a[0])*s-(z-a[2])*w)/det
        n=((z-a[2])*u-(x-a[0])*v)/det
        if m>=0 and n>=0 and m+n<=1 and lo<=a[1]+m*(b[1]-a[1])+n*(c[1]-a[1])<=hi:
            return 0.
    best=math.inf
    if min(a[1],b[1],c[1])<lo: best=audit.surface_gap((x,lo,z),(t,))
    if max(a[1],b[1],c[1])>hi: best=min(best,audit.surface_gap((x,hi,z),(t,)))
    for f,g in ((a,b),(b,c),(c,a)):
        dx,dz=g[0]-f[0],g[2]-f[2]
        den=dx*dx+dz*dz
        if den<1e-26:
            if min(f[1],g[1])<=hi and max(f[1],g[1])>=lo:
                best=min(best,math.hypot(x-f[0],z-f[2]))
            continue
        h=min(1,max(0,((x-f[0])*dx+(z-f[2])*dz)/den))
        if lo<=f[1]+h*(g[1]-f[1])<=hi:
            best=min(best,math.hypot(x-f[0]-h*dx,z-f[2]-h*dz))
    require(math.isfinite(best),'bad triangle')
    return best

def tree(ts):
    axes=list(zip(*(p for tri in ts for p in tri)))
    bounds=tuple((min(a),max(a)) for a in axes)
    if len(ts)<=7: return bounds,ts,None
    k=max(range(3),key=lambda i:bounds[i][1]-bounds[i][0])
    ts.sort(key=lambda tri:sum(p[k] for p in tri))
    j=len(ts)//2
    return bounds,tree(ts[:j]),tree(ts[j:])

def lower(p,bounds):
    x,z,lo,hi=p
    (a,b),(c,d),(e,f)=bounds
    return math.hypot(max(a-x,0.,x-b),max(c-hi,0.,lo-d),max(e-z,0.,z-f))

def nearest(p,node,best=math.inf):
    _,a,b=node
    if b is None:
        return min(best,min(capsule_distance(p,t) for t in a))
    x,y=lower(p,a[0]),lower(p,b[0])
    if x>y: x,y,a,b=y,x,b,a
    if x<best: best=nearest(p,a,best)
    if y<best: best=nearest(p,b,best)
    return best

def textiles(spec,geo,mats,lod):
    q=next(q for q in spec['objects'] if q['name']=='R01_C_WardrobeFittings' and q['lod']==lod)
    require(q['scale']==[1,1,1] and q['rotation'][::2]==[0,0] and q['state']=='C','wardrobe transform')
    angle=2*math.atan2(q['rotation'][1],q['rotation'][3])
    c,s=math.cos(angle),math.sin(angle)
    px,py,pz=q['position']
    g=geo[q['source']]
    slots,ids=mats[q['source']]
    raw=g[b'Vertices']
    pts=[(px-c*x+s*z,py+y,pz+s*x+c*z) for x,y,z in zip(raw[::3],raw[1::3],raw[2::3])]
    def part(i):
        if raw[3*i+2]<-.3535: return 'outer'
        return 'coat' if raw[3*i]>0 else 'fold'
    batches=defaultdict(list)
    vertices=defaultdict(set)
    sizes=defaultdict(set)
    f=[]
    j=0
    for n in g[b'PolygonVertexIndex']:
        f.append(n if n>=0 else ~n)
        if n>=0: continue
        if slots[ids[j]] in ('Linen','Wine'):
            key=part(f[0])
            require(len(f)>=3 and all(part(i)==key for i in f),'ambiguous garment')
            vertices[key].update(f)
            sizes[key].add(len(f))
            # Include all candidate polygon diagonals, so a different DCC triangulation
            # using the same vertices cannot reduce the computed clearance.
            batches[key].extend(combinations([pts[i] for i in f],3))
        f=[]
        j+=1
    require([len(vertices[k]) for k in ('outer','coat','fold')]==([1008,933,185] if lod else [2176,1596,330]),'ND05 partitions')
    trees={k:tree(ts) for k,ts in batches.items()}
    meta={k:dict(vertices=len(vertices[k]),triangle_candidates=len(ts),polygon_sizes=sorted(sizes[k]),
                 min_y=round(trees[k][0][1][0],6)) for k,ts in batches.items()}
    return trees,meta

def groups(path,access,out):
    data=read(path)
    out['trace_hashes'][path.name]=audit.sha(data)
    result=defaultdict(list)
    for r in audit.rows(data):
        require(None not in r and None not in r.values(),'incomplete row')
        name=r['id' if access else 'route']
        key=r['face']+'_'+name
        require(r['face'] in ('A','B'),'bad face')
        seq=result[key]
        r['dir']=r.get('direction',r['phase'])
        r['height']=r.get('height',r.get('capsule'))
        r['radius']=r.get('radius',str(R))
        r['dy']=r.get('dy',r.get('deltaY'))
        for k in ('grounded','crouch'):
            require(r[k] in ('True','False'),'bad bool '+k)
            r[k]=r[k]=='True'
        for k in ('x s y height radius dy dt eyeY '+('targetX targetS markGap markAboveFeet nodeGap fromStart' if access else 'speed gap')).split():
            r[k]=float(r[k])
            require(math.isfinite(r[k]),'nonfinite '+k)
        r['i']=int(r.get('step',r['tick']))
        r['frame']=int(r['frame'])
        require(r['i']==len(seq)+1 and (not seq or r['frame']==seq[-1]['frame']+1),'nonsequential '+key)
        require(abs(r['dt']-(.02 if access else 1/60))<1e-7 and abs(r['radius']-R)<EPS and r['height']>2*R,'body/timing '+key)
        if seq: require(abs(r['y']-seq[-1]['y']-r['dy'])<EPS,'dy '+key)
        r['xA']=r['x'] if r['face']=='A' else -r['x']
        seq.append(r)
    return result

def at(r):
    v=dict(step=r['i'],tick=int(r['tick']),frame=r['frame'],phase=r['phase'],direction=r['dir'],
           xsy=[r['x'],r['s'],r['y']],dy=r['dy'],grounded=r['grounded'],height=r['height'],hit=r['hit'],flags=r['flags'])
    if 'id' in r: v.update(eye_y=r['eyeY'])
    else:
        v.update(node=int(r['node']),speed=r['speed'],file=r['file'],
                 probe_names=[r[k] for k in ('minus','center','plus')],
                 probe_ys=[r[k+'Y'] for k in ('minus','center','plus')])
    return v

def air(seq):
    events=[]
    i=0
    while i<len(seq):
        if seq[i]['grounded']:
            i+=1
            continue
        j=i
        while i<len(seq) and not seq[i]['grounded']: i+=1
        run=seq[j:i]
        events.append(dict(frames=i-j,simulation_ms=round(sum(r['dt'] for r in run)*1000,4),
           samples=[at(r) for r in run],recovery=at(seq[i]) if i<len(seq) else None))
    return dict(spawn_air_frames=sum(r['dir']=='spawn' and not r['grounded'] for r in seq),
                movement_air_frames=sum(r['phase']=='move' and not r['grounded'] for r in seq) if 'route' in seq[0] else None,
                after_spawn=[e for e in events if e['samples'][0]['direction']!='spawn'])

def route(key,seq):
    guard()
    access='id' in seq[0]
    name=key[2:]
    blocks=[(a,list(g)) for a,g in groupby(seq,key=lambda r:r['dir'])]
    order={'51':'spawn in_landing in_stool arrive out_stool out_landing exit',
           '52':'spawn in_ring in_door arrive out_door out_ring exit',
           'Q07_walk':'spawn in','Q07_fast':'spawn in','Q07_wardrobe':'spawn in out'}
    require([d for d,g in blocks]==order[name].split(),'missing stages '+key)
    postures=[]
    endpoints=[]
    for d,g in blocks:
        if access:
            need=24 if d=='spawn' else 16
            require(len(g)>=need,'truncated '+key)
            low=d=='arrive' or name=='51' and d in ('in_stool','out_stool')
        else:
            need=35 if d=='spawn' else 16
            require(len(g)>=need and [r['phase'] for r in g]==['move']*(len(g)-need)+['settle']*need,'truncated '+key)
            low=name=='Q07_wardrobe'
        require(d=='spawn' or len(g)>need,'missing movement '+key+' '+d)
        if not access:
            require(all([int(r['tick']) for r in rows]==list(range(1,len(rows)+1))
                        for _,block in groupby(g,key=lambda r:r['phase']) for rows in [list(block)]),'footing tick gap '+key)
        postures.extend(r['i'] for r in g if r['crouch']!=low or abs(r['height']-(1.02 if low else 1.62))>.001)
        end=g[-1]
        gap=end.get('gap',end.get('nodeGap'))
        endpoints.append(dict(phase=d,step=end['i'],gap_m=gap,grounded=end['grounded'],
                              reached=end['grounded'] and gap<=(.20 if d=='arrive' else .105)))
    res=dict(samples=len(seq),posture_mismatch=postures,ends=endpoints,air=air(seq))
    if access:
        mx,ms,my=MARK[name]
        arrive=dict(blocks)['arrive']
        e=arrive[-1]
        require(all(abs(math.hypot(r['xA']-mx,r['s']-ms)-r['markGap'])<=EPS and
            abs(my-r['y']-r['markAboveFeet'])<=EPS for r in seq),'original mark changed '+key)
        target_ok=all(abs((r['targetX'] if r['face']=='A' else -r['targetX'])-mx)<EPS and abs(r['targetS']-ms)<EPS for r in arrive)
        res.update(original_mark_A_xsy=[mx,ms,my],arrival=at(e),arrival_gap_m=e['markGap'],
            mark_above_feet_m=e['markAboveFeet'],exit_to_origin_m=seq[-1]['fromStart'],
            posture_changes=[at(r) for a,r in zip(seq,seq[1:]) if a['crouch']!=r['crouch']],
            hide_and_return=(target_ok and not postures and e['markGap']<=.20 and .12<=e['markAboveFeet']<=1.42
                and all(v['reached'] for v in endpoints) and seq[-1]['fromStart']<=.105
                and all(r['grounded'] and r['markGap']<=.20 for r in arrive[-16:])))
    return res

def axis(r,height=None):
    return (r['xA'],-r['s'],r['y']+R,r['y']+(height or r['height'])-R)

def clearance(seq,cache):
    # Conservative clearance lower bound under a straight post-Size() translation:
    # at any position one of the two end poses is at most half a step away.
    samples=[]
    widest=[]
    switches=[]
    for i,r in enumerate(seq):
        if i%64==0: guard()
        q=axis(r)
        end=cache(q)
        samples.append((end,i))
        if i:
            old=seq[i-1]
            p=axis(old,r['height'])
            start=cache(p)
            if r['height']!=old['height']:
                switches.append(dict(before_step=r['i'],new_height=r['height'],gap_mm=round(start*1000,3)))
            widest.append((min(start,end)-math.dist(p[:3],q[:3])*.5,i))
    def best(vals):
        d,i=min(vals)
        return dict(mm=round(1000*d,3),at=at(seq[i]))
    return dict(post_move=best(samples),resize_before_move=switches,
        linear_lower_mm=round(1000*min(widest)[0],3),
        possible_overlap_steps=[seq[i]['i'] for d,i in samples if d<=0],
        phases={d:dict(min_mm=round(min(samples[r['i']-1][0] for r in g)*1000,3))
                for d,g in groupby(seq,key=lambda r:r['dir'])})

def main(batch):
    require(re.fullmatch(r'B[0-9]{2}[a-z]?',batch),'expected B05b or B04')
    folder=W/'取证'/batch
    compare=batch.startswith('B04')
    out={'batch':batch,'mode':'B04 trace against ND05 geometry only, not a same-build result' if compare else 'batch trace vs hash-matched ND05 model',
         'trace_hashes':{},'limits':[
           'Coordinates x,s,y in metres. A and B mirrored using C. Ground loss means isGrounded=false after Move. Durations use fixed dt, not wall/display time.',
           'Access radius inferred from LoopBuilder, checked against footing. Vertical segment feet+radius to feet+height-radius. Nominal radius 0.27 m. No skin shrink, solver motion or cloth simulation.',
           'Linen/Wine in WardrobeFittings only. Gaps are axis-to-surface distance minus radius. High LOD includes all triangle choices per polygon. Nonpositive needs review.',
           'Size-before-Move and straight translation lower bounds are reconstructed. Actual solver curve, camera, head clearance checks, gameplay and clipping are not proven.',
           'No Q07 observer camera used for player geometry. Q07_wardrobe stays crouched both ways. #52 attempts immediate standing return.']}
    pins=audit.pins_for(folder/'工程/hashes.csv')
    spec,h,objs,stats,geo,slots=audit.inspect('09',False,{})
    require(h['fbx']=='dc2d04d497b96f70b5feb047df4021e9c436de0d101d98e3ed2b59112acd1a36' and
            h['json']=='857237ce933bf83d379d80e4b348313d39e5a469e55061d2a0a9cce62eadad23','ND05 model drift')
    out['geometry']=h
    out['batch_geometry_matches']=all(pins['Assets/Environment/Models/Env09.'+k]==h[k] for k in h)
    require(compare or out['batch_geometry_matches'],'batch model differs')
    out['rig_hash_differences_vs_B05a']=[k for k in RIG if pins.get(k)!=RIG[k]]
    access=groups(folder/'access/access_ticks.csv',True,out)
    footing=groups(folder/'footing/footing_ticks.csv',False,out)
    traces={**access,**footing}
    keys=[f+'_'+n for f in 'AB' for n in ('51','52','Q07_walk','Q07_fast','Q07_wardrobe')]
    out['routes']={key:route(key,traces[key]) for key in keys}
    out['clothing']={}
    for lod in (0,1):
        guard()
        trees,meta=textiles(spec,geo,slots,lod)
        checks={}
        for part,node in trees.items():
            cache=lru_cache(None)(lambda p:nearest(p,node)-R)
            for key,seq in traces.items():
                row=checks.setdefault(key,{})
                if key[2:] in ('52','Q07_wardrobe'):
                    row[part]=clearance(seq,cache)
                else:
                    row[part]={'sample_box_lower_mm':round(1000*min(lower(axis(r),node[0])-R for r in seq),3)}
            cache.cache_clear()
        out['clothing']['LOD'+str(lod)]=dict(parts=meta,routes=checks)
    guard()
    out['summary']={
        'trace_only_comparison':compare,
        'all_4_original_arrivals_and_returns':all(out['routes'][key]['hide_and_return'] for key in keys if key[2:] in MARK),
        'posture_and_node_checks':all(not v['posture_mismatch'] and all(e['reached'] for e in v['ends']) for v in out['routes'].values()),
        'air_after_spawn_frames':{key:sum(e['frames'] for e in out['routes'][key]['air']['after_spawn']) for key in keys},
        'min_linear_lower_mm':{n:{part:min(data['routes'][face+'_'+n][part]['linear_lower_mm']
               for face in 'AB' for data in out['clothing'].values()) for part in ('coat','fold','outer')}
               for n in ('52','Q07_wardrobe')},
        'other_routes_min_sample_box_lower_mm':min(v['sample_box_lower_mm'] for data in out['clothing'].values()
               for r in data['routes'].values() for v in r.values() if 'sample_box_lower_mm' in v)}
    out['complete']=True
    return out

if __name__=='__main__':
    try:
        require(len(sys.argv)==2,'python -B 05藏点净空.py B05b | B04')
        print(json.dumps(main(sys.argv[1]),allow_nan=False,separators=(',',':')))
    except Exception as e:
        print(json.dumps({'complete':False,'error':str(e)}))
        sys.exit(2)
