"""Read-only. python -B 06退转净距.py B06a [B05b]. Exit 0=covered, 1=gap, 2=evidence error."""
import importlib, json, math, re, sys
from pathlib import Path
from collections import Counter
from functools import lru_cache
from itertools import groupby

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
old=importlib.import_module('05退转边界')
tool=old.tool
guard,require,center=old.guard,old.require,old.center
from e14_geom import cuts, snap, lerp

R=.270
EPS=1e-8

def orient(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])

def clip(a,b,face):
    # Triangle edges are clockwise in (x,s). Only a triangle reaching into
    # the exposed (left) half plane can hide a nonzero subinterval of AB.
    if max(orient(a,b,c) for c,d in face.edges)<=1e-13: return None
    lo,hi=0.,1.
    for c,d in face.edges:
        v,w=orient(c,d,a),orient(c,d,b)
        if min(v,w)>1e-13:return None
        if v>1e-13:lo=max(lo,v/(v-w))
        if w>1e-13:hi=min(hi,v/(v-w))
        if lo>=hi:return None
    return lo,hi

def outline(mesh,patches):
    directed=set(e for t in patches for e in t.edges)
    out=[]
    for i,(a,b) in enumerate(sorted(directed)):
        if i%5000==0:guard()
        if (b,a) in directed:continue
        hidden=[]
        for t in mesh.candidates(a,b):
            q=clip(a,b,t)
            if q: hidden.append(q)
        start=0.
        for lo,hi in sorted(hidden)+[(1.,1.)]:
            if lo>start and (lo-start)*math.dist(a,b)>1e-9:
                out.append((lerp(a,b,start),lerp(a,b,lo)))
            start=max(start,hi)
    require(out,'no projected boundary')
    return out

def bvh(edges):
    box=tuple((min(v),max(v)) for v in zip(*(p for ab in edges for p in ab)))
    if len(edges)<=6:return box,edges,None
    i=max((0,1),key=lambda j:box[j][1]-box[j][0])
    edges.sort(key=lambda ab:ab[0][i]+ab[1][i])
    k=len(edges)//2
    return box,bvh(edges[:k]),bvh(edges[k:])

def nearest(a,b,tree):
    # Segment distance, including line-line intersections and closest endpoints.
    x0,x1=sorted((a[0],b[0]))
    s0,s1=sorted((a[1],b[1]))
    def bound(node):
        (l,r),(n,s)=node[0]
        return math.hypot(max(0,l-x1,x0-r),max(0,n-s1,s0-s))
    best=(math.inf,None,None)
    def visit(node):
        nonlocal best
        _,u,v=node
        if v is not None:
            f,g=bound(u),bound(v)
            if f>g:u,v,f,g=v,u,g,f
            if f<best[0]:visit(u)
            if g<best[0]:visit(v)
            return
        for c,d in u:
            if a==b:
                q=snap(c,d,a)
                best=min(best,(math.dist(a,q),a,q))
                continue
            hit=next(cuts(a,b,c,d),None)
            if hit is not None:
                p=lerp(a,b,hit)
                best=(0.,p,p)
                return
            for p,q in ((a,snap(c,d,a)),(b,snap(c,d,b)),(snap(a,b,c),c),(snap(a,b,d),d)):
                best=min(best,(math.dist(p,q),p,q))
    visit(tree)
    return best

def location(r):
    return dict(run=int(r['run']),tick=r['tick'],frame=r['frame'],face=r['face'],phase=r['phase'],
                canonical_xs=center(r),grounded=r['grounded']=='True')

def world(r):
    return (r['x'],r['s'],float(r['y']))

def mm(x):
    return round(x*1000,5)

def read_track(folder):
    guard()
    runs,summary,digest=tool.tracks(folder/'retreatTurn/capture')
    issues=tool.route_issues(runs,summary,True)
    require(not issues,str(issues))
    for i,rows in runs.items():
        require(all(r['grounded'] in ('True','False') and math.isfinite(float(r['y'])) for r in rows),'bad track')
    return runs,summary,digest

def history(folder,track):
    data=(folder/'retreatTurn/boundary.json').read_bytes()
    require(tool.sha(data)=='54c6d9ade4ddcf1a8b18aa894a1b4bb6bc4749d96dc975abe85f7452adb57f65','B05b reference changed')
    ref=json.loads(data)
    require(ref['track_sha256']==track[2],'B05b trace changed')
    picks=[{(int(run),tick) for run,m in entry['per_run'].items() for tick in m['hem_below_radius_ticks']}
           for entry in ref['levels'].values()]
    require(len(picks)==2 and picks[0]==picks[1] and len(picks[0])==43,'B05b cohort identity')
    return ref,picks[0]

def stand(meta):
    return (float(meta['standX']),-float(meta['standZ']),float(meta['standY']))

def point_check(mesh,edges):
    tree=bvh(edges)
    @lru_cache(maxsize=40000)
    def inside(p):
        return any(t.has(p) for t in mesh.candidates(p,p))
    @lru_cache(maxsize=30000)
    def test(a,b):
        d,p,q=nearest(a,b,tree)
        safe=inside(a) and inside(b)
        if safe and d<EPS and a!=b:
            # Separate tangency from an actual centreline excursion.
            params=sorted({0.,1.}|{t for u,v in edges for t in cuts(a,b,u,v)})
            safe=all(inside(lerp(a,b,(u+v)/2)) for u,v in zip(params,params[1:]))
        return safe,(d if safe else -d)-R,p,q
    return test,inside

def summary(values):
    if not values:return dict(n=0)
    worst=min(values,key=lambda r:r['margin_mm'])
    failed=[p for p in values if p['margin_mm']<-1e-5]
    return dict(n=len(values),center_out=sum(not p['center_in'] for p in values),
                below_270=len(failed),under_10mm_margin=sum(p['margin_mm']<10 for p in values),
                worst=worst,failed_by_phase=dict(Counter(p['phase'] for p in failed)),
                air_among_failed=sum(not p['grounded'] for p in failed))

def score(track,baseline,current,cohort,test,inside,is_history):
    runs,meta,digest=track
    full,spans,old43,adjacent,local,localspans=[],[],[],[],[],[]
    byrun={}
    rim_missing,rim_ticks,rim_samples=0,0,0
    def metric(r,part):
        ok,margin,p,q=part
        return dict(**location(r),center_in=ok,margin_mm=mm(margin),nearest_axis_xs=p,nearest_edge_xs=q)
    for run,rows in runs.items():
        guard()
        index=len(full)
        start=len(spans)
        prev=None
        switches=[]
        for r in rows:
            if r['tick']%128==0:guard()
            p=center(r)
            v=metric(r,test(p,p))
            full.append(v)
            k=(run,r['tick'])
            original=is_history and k in cohort
            zone=r['phase']=='return' and -5.56<p[0]<-4.82
            if zone:local.append(v)
            if original or v['margin_mm']<=10:
                n=sum(not inside((p[0]+dx,p[1]+ds)) for dx,ds in tool.RIM)
                rim_samples+=64
                rim_missing+=n
                rim_ticks+=int(n>0)
                v['missing_64']=n
            if original:
                require(r['phase']=='return','B05b cohort phase')
                closest=min((math.dist(p,center(t)),t['tick']) for t in current[0][run]
                            if t['phase']=='return' and t['face']==r['face'])
                old43.append(dict(v,nearest_new_tick=closest[1],new_path_sample_delta_mm=mm(closest[0])))
            if prev is not None:
                if prev['face']==r['face']:
                    a=center(prev)
                    u=metric(r,test(a,p))
                    u.update(from_tick=prev['tick'],from_phase=prev['phase'],from_grounded=prev['grounded']=='True')
                    spans.append(u)
                    if 'return' in (r['phase'],prev['phase']) and min(a[0],p[0])<-4.82 and max(a[0],p[0])>-5.56:
                        localspans.append(u)
                    if original or (is_history and (run,prev['tick']) in cohort):adjacent.append(u)
                else:
                    require(r['frame']==int(meta[run]['flipFrame']),'flip metadata')
                    switches.append(dict(pre=full[-2],post=v,world_shift_mm=mm(math.dist(world(prev),world(r))),
                        pre_to_declared_stand_mm=mm(math.dist(world(prev),stand(meta[run])))))
            prev=r
        require(len(switches)==1,'expected one flip')
        byrun[run]=dict(disk=summary(full[index:]),sweep=summary(spans[start:]),
            stand_world_xsy=stand(meta[run]),vs_B05b_stand_mm=mm(math.dist(stand(meta[run]),stand(baseline[1][run]))),
            flip=switches[0],back_m=float(meta[run]['backM']),ring_gap_m=float(meta[run]['ringGap']))
    require(len(spans)==len(full)-2*len(runs),'sweep accounting')
    result=dict(track_sha256=digest,by_run=byrun,disk=summary(full),sweep=summary(spans),
                stationary_spans=sum(v['nearest_axis_xs']==v['canonical_xs'] and
                  center(runs[v['run']][v['from_tick']-1])==v['canonical_xs'] for v in spans),
                local_return_disk=summary(local),local_return_sweep=summary(localspans),
                near_rim64_samples=rim_samples,missing64_points=rim_missing,missing64_ticks=rim_ticks,
                all_air_by_phase=dict(Counter(v['phase'] for v in full if not v['grounded'])),
                failed_disks=[v for v in full if v['margin_mm']<-1e-5],
                failed_spans=[v for v in spans if v['margin_mm']<-1e-5])
    if is_history:
        require(len(old43)==len(cohort),'incomplete history selection')
        result['B05b_43']=dict(disk=summary(old43),adjacent_sweep=summary(adjacent),samples=old43)
    return result

def neighborhood(edges,ref,baseline,inside):
    # The old local swath is diagnostic only. Global disk and segment tests
    # above have no dependency on a missed sample or the old border shape.
    lip=[(a,b) if a[0]<b[0] else (b,a) for a,b in edges
         if max(a[0],b[0])>=-5.45 and min(a[0],b[0])<=-4.86
         and 8.70<=min(a[1],b[1]) and max(a[1],b[1])<=9.30]
    profile=[]
    for x,s,*_ in ref['swept_envelope']['profile']:
        try:
            now=old.front(lip,x)
        except ValueError:
            return dict(continuous_profile=False,missing_station_x=x,samples=profile)
        profile.append([x,s,round(now,7),mm(s-now),inside((x,now-.0001)),inside((x,now+.0001))])
    try:
        sweep=old.envelope(baseline[0],[(a+(13.,),b+(13.,)) for a,b in lip])
    except ValueError:
        return dict(continuous_profile=False,samples=profile)
    return dict(continuous_profile=True,samples=profile,edge_side_checks=all(not v[-2] and v[-1] for v in profile),
                historical_sweep_x_grid_270=sweep['r270'],historical_sweep_x_grid_280=sweep['r280'],
                max_signed_additional_north_shift_for_280_mm=sweep['signed_max_r280_mm'])

def main(args):
    guard()
    require(len(args) in (1,2) and re.fullmatch('B[0-9]{2}[a-z]?',args[0]) and
            (len(args)==1 or args[1]=='B05b'),'python -B 06退转净距.py B06a [B05b]')
    batch=tool.W/'取证'/args[0]
    baseline=read_track(old.batch)
    ref,cohort=history(old.batch,baseline)
    current=baseline if batch==old.batch else read_track(batch)
    objs,raw,pins=tool.frozen(batch)
    geo=old.records(raw)
    out=dict(batch=batch.name,pins=pins,history='B05b',history_pins=ref['pins'],self_control=batch==old.batch,
        levels={},rule=[
          'Both tracks projected onto TARGET Env42. Historical 43 are selected solely from frozen B05b. Historical reprojection is not new gameplay.',
          'Metres x,s=-z, mirror B x to A. Stand x,s,y is unmirrored. Each flip checks both postures, never sweeps through mirror space.',
          'Nearest projected boundary of the union of upward triangles. Margin = distance to hem minus 270 mm if center inside. For outside centers a negative flag, not repair depth.',
          'Sweep = same-face segment to all exposed edges, including stationary pairs. Center crossing checked separately. Grounding comes only from recorded end frames.',
          '10 mm is reported separately as advisory. 64-point diagnostic applies at <=10 mm margin and at historical 43, no inference of shoe contacts or solver curve.',
          'Neighborhood profile [x,old_s,new_s,north_delta_mm,north_0.1mm_in,south_0.1mm_in]. Historical x-grid 0.25 mm uses original return chords.'])
    for o in objs:
        guard()
        require(o['position']==[0,0,0] and o['rotation']==[0,0,0,1] and o['scale']==[1,1,1],'unexpected Env42 transform')
        g=geo[o['source']]
        require(len(g[b'PolygonVertexIndex'])==3*o['tri'],'Env42 triangle count')
        mesh,_=old.tops(g)
        edges=outline(mesh,mesh.patches)
        test,inside=point_check(mesh,edges)
        level=dict(boundary_segments=len(edges),top_triangles=len(mesh.patches))
        level['actual']=score(current,baseline,current,cohort,test,inside,False)
        guard()
        level['historical']=score(baseline,baseline,current,cohort,test,inside,True)
        level['neighborhood']=neighborhood(edges,ref['levels'][str(o['lod'])],baseline,inside)
        out['levels'][o['lod']]=level
        del mesh,edges,test,inside
    alltests=[level[k][m] for level in out['levels'].values() for k in ('actual','historical') for m in ('disk','sweep')]
    out['covered_270']=all(not v['below_270'] and not v['center_out'] for v in alltests)
    out['all_10mm_reserve']=all(not v['under_10mm_margin'] for v in alltests)
    out['neighborhood_verified']=all(level['neighborhood'].get('edge_side_checks',False) for level in out['levels'].values())
    guard()
    return out

if __name__=='__main__':
    try:
        result=main(sys.argv[1:])
        print(json.dumps(result,allow_nan=False,separators=(',',':')))
        sys.exit(0 if result['covered_270'] else 1)
    except Exception as exc:
        print(json.dumps({'error':str(exc),'complete':False}))
        sys.exit(2)
