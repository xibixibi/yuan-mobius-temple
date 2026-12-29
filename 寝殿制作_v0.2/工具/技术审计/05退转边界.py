"""B05b retreatTurn / ND coordinates m, north=-s. Python -B, stdout JSON."""
import sys, math, json, importlib
from pathlib import Path
from collections import Counter, defaultdict
from functools import lru_cache
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
tool=importlib.import_module('退转投毯')
from e14_fbx import records
from e14_geom import require,snap
batch=tool.W/'取证/B05b'
guard=tool.guard
R=.27

def tops(g):
    v=g[b'Vertices']
    p=[(-a,-c,b) for a,b,c in zip(v[::3],v[1::3],v[2::3])]
    idx=g[b'PolygonVertexIndex']
    tri=[]
    edges=Counter()
    for i,j,k in zip(idx[::3],idx[1::3],idx[2::3]):
        require(i>=0 and j>=0 and k<0,'triangles')
        a,b,c=t=p[i],p[j],p[~k]
        if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])>=-1e-12:continue
        tri.append(tool.Patch(t))
        if max(a[0],b[0],c[0])< -5.85 or min(a[0],b[0],c[0])> -4.65:continue
        for u,w in ((a,b),(b,c),(a,c)):
            if max(u[1],w[1])<9.25 and min(u[1],w[1])>8.75:
                edges[tuple(sorted((u,w)))]+=1
    return tool.Mesh(tri),sorted(e for e,n in edges.items() if n==1)

def center(r):
    return (r['x'] if r['face']=='A' else -r['x'],r['s'])

def front(edges,x):
    return min(a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0])
        for a,b in edges if a[0]<=x<=b[0] and b[0]>a[0])

def envelope(runs,edges):
    # Lower side of the planar union of round-ended strips, for all return steps.
    # A strip's lower silhouette is an offset segment plus two radius arcs.
    points=set()
    spans=set()
    for rows in runs.values():
        for r,t in zip(rows,rows[1:]):
            if r['face']!=t['face'] or 'return' not in (r['phase'],t['phase']): continue
            a,b=sorted((center(r),center(t)))
            if a[0]>-4.53 or b[0]<-5.78: continue
            points.update((a,b))
            if a[0]!=b[0]:
                m=(b[1]-a[1])/(b[0]-a[0])
                spans.add((a[0],b[0],a[1],m,math.hypot(1,m)))
    def limit(x,rad):
        value=min(s-math.sqrt(max(0,rad**2-(x-u)**2)) for u,s in points if abs(x-u)<=rad)
        for a,b,s,m,h in spans:
            if a<=x-rad*m/h<=b:
                value=min(value,s+m*(x-a)-rad*h)
        return value
    guard()
    data=[]
    for i in range(-21720,-19519):  # 0.25 mm horizontal
        x=i/4000
        s=front(edges,x)
        data.append((x,s,(s-limit(x,R))*1000,(s-limit(x,R+.01))*1000))
    def band(k):
        rows=[r for r in data if r[k]>0]
        if not rows: return None
        x,s,*_=max(rows,key=lambda r:r[k])
        return dict(x_m=[rows[0][0],rows[-1][0]],peak_xs=[x,round(s,6)],
                    max_shift_north_mm=round(max(r[k] for r in rows),4))
    def profile(r):
        x,s,a,b=r
        return [round(x,6),round(s,6),round(a,3),round(b,3)]
    return dict(signed_max_r280_mm=round(max(t[3] for t in data),5),r270=band(2),r280=band(3),
                profile=[profile(r) for r in data if round(r[0]*4000)%80==0],
                boundary_x_s=[list(map(lambda v:round(v,6),a[:2])) for a,b in edges if -5.395<=a[0]<=-4.90 and a[2]>13.0])

def smooth(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def proposed(p):
    x,s,h=p
    # Additional displacement after current turn_landing(), preserving z.
    return x,s-.036*smooth((x+5.35)/.145)*smooth((-4.95-x)/.173)*smooth((9.55-s)/.33),h

def level(mesh,edges,runs):
    guard()
    @lru_cache(maxsize=100000)
    def covered(p):
        return any(t.has(p) for t in mesh.candidates(p,p))
    def close(p):
        return min((math.dist(p,q),q) for a,b in edges for q in [snap(a[:2],b[:2],p)])
    counts=Counter(ticks=0,center_missing=0,rim_missing=0,rim_ticks=0,air_on_rim_ticks=0)
    rows=[]
    worst=(0,None)
    points=[]
    fine=[]
    disk_only=[]
    disk_air=0
    air=Counter()
    runs_out={}
    for run,trace in runs.items():
        misses=[]
        extra=[]
        for r in trace:
            if r['tick']%60==0: guard()
            counts['ticks']+=1
            x,s=center(r)
            if r['grounded']=='False':air[r['phase']]+=1
            require(r['grounded'] in ('False','True'),'ground flag')
            if not covered((x,s)):
                counts['center_missing']+=1
            bad=[]
            for i,(dx,ds) in enumerate(tool.RIM):
                p=x+(dx if r['face']=='A' else -dx),s+ds
                if covered(p):continue
                d,nearest=close(p)
                require(-5.42<p[0]<-4.88 and 8.99<p[1]<9.21 and d<.05,'miss outside diagnosis area')
                points.append(p)
                bad.append([i,*[round(v,6) for v in (*p,*nearest)],round(1000*d,4)])
                if d>worst[0]:
                    worst=d,dict(run=run,face=r['face'],tick=r['tick'],frame=r['frame'],center_xs=[x,s],point=bad[-1])
            if bad:
                misses.append(r['tick'])
                counts['rim_ticks']+=1
                counts['rim_missing']+=len(bad)
                counts['air_on_rim_ticks']+=int(r['grounded']=='False')
                rows.append(dict(run=run,phase=r['phase'],tick=r['tick'],frame=r['frame'],face=r['face'],
                                 center=[x,s,float(r['y'])],grounded=r['grounded']=='True',points=bad))
            if r['phase']=='return' and -5.56<x<-4.82:
                # A continuous disk needs its centre at least R from the local northern hem.
                d,q=close((x,s))
                if d<R:
                    extra.append(r['tick'])
                    disk_air+=int(r['grounded']=='False')
                    if not bad:
                        disk_only.append(dict(run=run,tick=r['tick'],frame=r['frame'],grounded=r['grounded']=='True',
                            center_xs=[x,s],nearest=q,deficit_mm=round((R-d)*1000,5)))
                    fine.append((R-d,run,r['tick'],q))
        runs_out[run]=dict(missing_ticks=misses,hem_below_radius_ticks=extra)
    guard()
    e=envelope(runs,edges)
    after=[(proposed(a),proposed(b)) for a,b in edges]
    proposed_env=envelope(runs,after)
    peak=max(fine) if fine else (0,None,None,None)
    return dict(counts=counts,all_air_by_phase=air,per_run=runs_out,misses=rows,peak64=worst[1],
                point_bounds_x_s=[[min(v),max(v)] for v in zip(*points)],
                disk_hem=dict(ticks=len(fine),air_ticks=disk_air,disk_only=disk_only,max_deficit_mm=round(1000*peak[0],5),run=peak[1],tick=peak[2],nearest=peak[3]),
                swept_envelope=e,proposed_max_residual_mm=proposed_env['signed_max_r280_mm'],
                proposed_uncovered_r280=proposed_env['r280'])

def main():
    guard()
    folder=batch/'retreatTurn'
    runs,summary,digest=tool.tracks(folder/'capture')
    require(not tool.route_issues(runs,summary,True),'invalid route')
    objs,raw,pins=tool.frozen(batch)
    old=json.loads((folder/'carpet.json').read_text('utf-8-sig'))
    require(old['track_sha256']==digest and old['pins']==pins,'prior capture mismatch')
    geo=records(raw)
    out=dict(batch='B05b',capture='retreatTurn',track_sha256=digest,pins=pins,levels={},
        coordinates='All x,s in canonical face A metres. B reflected x. Blender x,y=(x,-s). North reduces s. Heights unchanged.',
        point_fields=['direction_world_64','x','s','nearest_hem_x','nearest_hem_s','gap_mm'],
        profile_fields=['x','old_s','north_shift_mm_for_270','north_shift_mm_for_280'],
        limits='Upward FBX triangles projected. Radius .27 is a control footprint, not a sole. Air only from grounded. Local hem distance measured to singly incident edges. Return chord sweep at 0.25 mm x spacing [-5.43,-4.88], no interpolation across flips. +10 mm is suggested allowance. Edge-only prediction excludes new retessellation and material distortion.',
        suggested='After turn_landing: y += .036*smooth((x+5.35)/.145)*smooth((-4.95-x)/.173)*smooth((9.55+y)/.33) only on local lip, -5.35<x<-4.95 and -9.55<y<-8.78. smooth=t*t*(3-2*t), t clamped. Recheck both real LODs.')
    for o in objs:
        guard()
        require(o['position']==[0,0,0] and o['rotation']==[0,0,0,1] and o['scale']==[1,1,1],'axis')
        mesh,edges=tops(geo[o['source']])
        result=level(mesh,edges,runs)
        ref=old['levels'][str(o['lod'])]['total']
        result['matches_original64']=all(result['counts'][k]==ref['counts'][j] for k,j in (
            ('ticks','ticks'),('center_missing','center_gap_ticks'),('rim_missing','rim_missing'),('rim_ticks','rim_gap_ticks'))) and (
            abs(result['peak64']['point'][-1]-ref['worst']['rim']['m']*1000)<.001)
        out['levels'][o['lod']]=result
        del mesh
        guard()
    return out

if __name__=='__main__':
    try:
        out=main()
        print(json.dumps(out,allow_nan=False,separators=(',',':')))
    except Exception as exc:
        print(json.dumps(dict(error=str(exc))))
        sys.exit(2)
