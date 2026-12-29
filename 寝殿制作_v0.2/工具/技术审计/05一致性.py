"""B04 -> ED_04 / ND_05. Read-only; stdout JSON, exit 1 on drift."""
from pathlib import Path
import csv, hashlib, json, math, struct, sys, zlib
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
W = here.parents[1]
root = W.parent
S = root/'神殿_寝殿_v0.2/新地编预览_v0.2/_制作源文件'
unity = S/'Unity试走工程'
base = W/'取证/B04/工程'
original = W/'取证/T06/对照原件'
sys.path.insert(0, str(here/'E14'))
from e14_fbx import records
from e14_geom import require

def guard():
    if (root/'环境暂停.flag').exists():
        raise SystemExit('环境暂停.flag')

def read(path):
    guard()
    return path.read_bytes()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def rows(data):
    return list(csv.DictReader(data.decode('utf-8-sig').splitlines()))

def materials(data):
    """FBX OO connections supply material order; indices are per polygon."""
    head = struct.Struct('<QQQB' if struct.unpack_from('<I',data,23)[0]>=7500 else '<IIIB')
    def nodes(i,end):
        while i+head.size <= end:
            stop,_,n,m = head.unpack_from(data,i)
            if not stop: break
            p = i+head.size
            require(p+m+n<=stop<=end,'bad FBX boundaries')
            yield data[p:p+m],p+m,p+m+n,stop
            i = stop
    def binding(p):
        require(data[p]==76 and data[p+9]==83,'FBX name')
        length = struct.unpack_from('<I',data,p+10)[0]
        return struct.unpack_from('<q',data,p+1)[0],data[p+14:p+14+length].split(b'\0')[0].decode()
    mats, models, faceids = {},{},{}
    links = defaultdict(list)
    for section,_,start,end in nodes(27,len(data)):
        if section not in (b'Objects',b'Connections'): continue
        for k,i,j,z in nodes(start,end):
            if k==b'C' and data[i:i+7]==b'S\x02\x00\x00\x00OO':
                a,b=struct.unpack_from('<qxq',data,i+8)
                links[b].append(a)
            if k not in (b'Geometry',b'Model',b'Material'): continue
            idx,name=binding(i)
            if k==b'Model': models[idx]=name
            if k==b'Material': mats[idx]=name
            if k==b'Geometry':
                for layer,_,r,t in nodes(j,z):
                    if layer!=b'LayerElementMaterial': continue
                    for key,p,q,_ in nodes(r,t):
                        if key!=b'Materials':continue
                        n,mode,size=struct.unpack_from('<III',data,p+1)
                        require(data[p]==105 and mode in (0,1) and 0<n<6000000 and q==p+13+size,'material format')
                        raw=data[p+13:q]
                        if mode: raw=zlib.decompress(raw)
                        faceids[idx]=struct.unpack('<%di'%n,raw)
    return {name:([mats[k] for k in links[mid] if k in mats],faceids[g])
            for mid,name in models.items() for g in links[mid] if g in faceids}

def surface_gap(p,triangles):
    """Point-to-triangle minimum. LOD vertex spacing is not surface error."""
    def sub(a,b):
        return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
    def dot(a,b):
        return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
    def edge(a,b):
        d=sub(b,a)
        t=max(0,min(1,dot(sub(p,a),d)/max(1e-30,dot(d,d))))
        q=(a[0]+t*d[0],a[1]+t*d[1],a[2]+t*d[2])
        return math.dist(p,q)
    best=math.inf
    for a,b,c in triangles:
        u,v,w=sub(b,a),sub(c,a),sub(p,a)
        uu,vv,uv,uw,vw=dot(u,u),dot(v,v),dot(u,v),dot(u,w),dot(v,w)
        det=uu*vv-uv*uv
        if det>1e-24:
            s,t=(uw*vv-vw*uv)/det,(vw*uu-uw*uv)/det
            if s>=0 and t>=0 and s+t<=1:
                best=min(best,math.sqrt(max(0,dot(w,w)-s*uw-t*vw)))
                continue
        best=min(best,edge(a,b),edge(a,c),edge(b,c))
    return best

def wardrobe(spec,geo,material,refs,head):
    boxes=spec['boxes'][4:7]
    yaw=[q['yaw'] for q in boxes]
    require(yaw==[29,173,62],'collision yaw')
    result={'box_yaw':yaw,'open_from_body':[t-yaw[2] for t in yaw[:2]],
            'step_m':boxes[2]['center'][2]+boxes[2]['size'][2]/2, 'head_y_B04':head}
    def piece(suffix,lod):
        q=next(q for q in spec['objects'] if q['name']=='R01_C_Wardrobe'+suffix and q['lod']==lod)
        require(q['scale']==[1,1,1] and q['rotation'][::2]==[0,0],'non-yaw cabinet')
        theta=2*math.atan2(q['rotation'][1],q['rotation'][3])
        require(abs(math.degrees(theta)+62)<.001,'body orientation')
        c,s=math.cos(theta),math.sin(theta)
        px,py,pz=q['position']
        g=geo[q['source']]
        slots,ids=material[q['source']]
        v=g[b'Vertices']
        world=[(px-c*x+s*z,py+y,pz+s*x+c*z) for x,y,z in zip(v[::3],v[1::3],v[2::3])]
        faces=[]
        f=[]
        for i in g[b'PolygonVertexIndex']:
            f.append(i if i>=0 else ~i)
            if i<0:
                faces.append((slots[ids[len(faces)]],f))
                f=[]
        return world,faces,v
    def rub(p):
        x,y,z=p
        if abs(y-14.302)>=.024 or abs(x+4.82)>=.47: return 0
        west=x < -4.82
        dx,dz=(x+5.227179,z+11.387622) if west else (x+4.409590,z+10.415629)
        ux,uz=(.484810,-.874620) if west else (.121869,.992546)
        across=(dx*uz-dz*ux)*(-1 if west else 1)
        depth=dx*ux+dz*uz
        face=max(0,min(1,(depth+.010)*166.667,(.043-depth)*125))
        return face*max(0,1-((across-.006)*23)**2-((y-14.292)*30)**2)**2
    ref=defaultdict(list)
    for r in refs:
        x,y,z=point=tuple(float(r['A'+k]) for k in 'xyz')
        require((-x,y,z)==tuple(float(r['B'+k]) for k in 'xyz'),'ND mirror mismatch')
        ref[r['part'],r['sample']].append(point)
    for lod in (0,1):
        guard()
        v,faces,raw=piece('Fittings',lod)
        doors,polys,_=piece('Doors',lod)
        case,cfaces,_=piece('Case',lod)
        angles=Counter()
        for _,f in polys:
            for a,b in zip(f,f[1:]+f[:1]):
                x,y,z=[k-j for k,j in zip(doors[a],doors[b])]
                if abs(y)<.003 and math.hypot(x,z)>.45:
                    angles[round(math.degrees(math.atan2(z,x)))%180]+=1
        brass={i for m,f in faces if m=='Brass' for i in f}
        cloth={i for m,f in faces if m in ('Linen','Wine') for i in f}
        roots=list(range(len(v)))
        def find(i):
            while roots[i]!=i:
                roots[i]=roots[roots[i]]
                i=roots[i]
            return i
        for _,f in faces:
            for i in f[1:]:
                roots[find(i)]=find(f[0])
        groups=defaultdict(list)
        for i in cloth:groups[find(i)].append(i)
        # Door sash hangs in front of the cabinet plane. Keep body and two sleeves together.
        inside=[g for g in groups.values() if max(raw[3*i+2] for i in g)>-.3535]
        require(len(inside)==4 and all(min(raw[3*i+2] for i in g)>-.3535 for g in inside),'inside cloth')
        inner=set(i for g in inside for i in g)
        exterior=cloth-inner
        row={'exterior_cloth_vertices':len(exterior),'long_edges':dict(angles.most_common(5))}
        for name,sign in [('coat',-1),('fold',1)]:
            selected=[v[i][1] for i in inner if -raw[3*i]*sign>0]
            row[name]={'vertices':len(selected),'min_y':round(min(selected),6),
                       'clearance_mm':round((min(selected)-max(head.values()))*1000,3)}
        for name in ('sash','lock','post'):
            src=ref[name,'corner' if name=='post' else 'Brass']
            tgt=case if name=='post' else [v[i] for i in brass]
            d=[min(math.dist(p,a) for a in tgt) for p in src]
            r=row[name]={'ref_count':len(src),'max_nearest_mm':round(max(d)*1000,5)}
            if name!='post':
                center=ref[name,'low_center'][0]
                nearest=min(brass,key=lambda i:math.dist(v[i],center))
                ring=find(nearest)
                near=[v[i] for i in brass if find(i)==ring]
                r.update(brass=len(near),hit=sum(rub(p)>0 for p in near),peak=round(max(map(rub,near)),4))
            if lod:
                # The low meshes are pre-triangulated in the FBX, including the ring.
                low=[tuple(case[i] for i in f) for _,f in cfaces] if name=='post' else [
                    tuple(v[i] for i in f) for _,f in faces if find(f[0])==ring]
                require(low and all(len(t)==3 for t in low),'LOD triangles')
                r['max_ref_to_low_surface_mm']=round(1000*max(surface_gap(p,low) for p in src),4)
        row['other_hits']=sum(rub(v[i])>0 for i in brass)-row['sash']['hit']-row['lock']['hit']
        require({k for k,_ in angles.most_common(2)}==set(yaw[:2]),'door long edges')
        require(row['other_hits']==0 and min(row[n]['hit'] for n in ('sash','lock'))>0,'grip mismatch')
        require([(row[n]['hit'],row[n]['brass']) for n in ('sash','lock')]==(
                [(18,18),(14,15)] if lod else [(126,133),(78,85)]),'ED_04 ring regression')
        require(min(row[n]['clearance_mm'] for n in ('coat','fold'))>0,'clothing clearance')
        if not lod:
            require(max(row[n]['max_nearest_mm'] for n in ('sash','lock','post'))<.02,'ND references')
        result['lod'+str(lod)]=row
    return result

def inspect(layer,old,pins):
    p='Assets/Environment/Models/Env'+layer
    src=base if old else unity/'Assets/Environment/Models'
    text=read(src/('Env'+layer+'.json'))
    data=read((original if old else src)/('Env'+layer+'.fbx'))
    spec=json.loads(text)
    hashes={'json':sha(text),'fbx':sha(data)}
    if old:
        require(all(hashes[x]==pins[p+'.'+x] for x in hashes),'B04 pins '+layer)
    require(spec['module']==layer and hashes['fbx']==spec['sha256'],'FBX pair '+layer)
    geo=records(data)
    slots=materials(data)
    def key(o):
        return o['name']+'#'+str(o['lod'])
    names={o['node']:key(o) for o in spec['objects']}
    require(len(names)==len(set(names.values()))==len(spec['objects']),'duplicate node')
    require(set(o['source'] for o in spec['objects'])==set(geo),'FBX sources')
    fingerprints={}
    for code,g in geo.items():
        idx=g[b'PolygonVertexIndex']
        mats,ids=slots[code]
        faces=sum(i<0 for i in idx)
        require(len(ids) in (1,faces) and 0<=min(ids)<=max(ids)<len(mats),'slots '+code)
        fingerprints[code]=(len(idx)-2*faces,sha(struct.pack('<%dd'%len(g[b'Vertices']),*g[b'Vertices'])+
               struct.pack('<%di'%len(idx),*idx)+struct.pack('<%di'%len(ids),*ids)))
    objects={}
    high=[]
    for q in spec['objects']:
        code=q['source']
        tri,digest=fingerprints[code]
        require(q['room']==q['name'][:3] and q['tri']==tri and q['mats']==slots[code][0],key(q)+' metadata')
        obj={**q,'geometry':digest}
        for field in ('node','source','main'):
            obj[field]=names[q[field]]
        objects[key(q)]=obj
        if q['lod']==0 and q['room']=='R01':
            high.append(q)
    stats=[len(high),sum(q['tri'] for q in high),sum(len(q['mats']) for q in high)]
    return spec,hashes,objects,stats,geo,slots

def pins_for(path):
    return {r['file'].replace('\\','/'):r['sha256'].lower() for r in rows(read(path))}

def protected(name,layer):
    return (not name.startswith('R01_') or name.startswith('R01_S_RoundWall#') or
            layer=='09' and name.split('#')[0][6:] not in ('WardrobeCase','WardrobeFittings','Washstand','WritingTable'))

def main(out):
    pins=pins_for(base/'hashes.csv')
    oldsrc=pins_for(base.parent/'source.csv')
    ed=read(W/'部门/ED/核验/ED_04_交付版本.json')
    nd=read(W/'部门/ND/收件/ND_05/ND05_柜端与下弧.csv')
    require(sha(ed)=='2de4de086a4737bffb992155079c72927ac668d6cf14bcf75361caa1369cb090','ED manifest')
    require(sha(nd)=='60145637491e646c390a0966ac9fe0b8f74b6aaf5b7d59177aef35b6c5398d5b','ND sample')
    ed=json.loads(ed)
    files={f['path']:f['sha256'] for f in ed['files']}
    files.update(ed['protected'])
    files['环境美术/09_寝殿日用与环境叙事/build.py']=ed['ND_source_at_check']
    for f in ed['files']:
        k=f['path']
        require(oldsrc.get(k,pins.get(k.split('/',1)[1]))==f['B04'],'B04 source '+k)
    out['source_sha256']={k:sha(read(S/k)) for k in files}
    require(out['source_sha256']==files,'source drift '+str([k for k in files if files[k]!=out['source_sha256'][k]]))
    expected={r['layer']:[r['name_count'],r['high_triangles'],r['slots']] for r in ed['export']}
    expected['09']=[13,119810,64]
    out['layers']={}
    for layer in ('02','04','09','42'):
        guard()
        a,ah,old,oldstats,_,_=inspect(layer,True,pins)
        b,bh,new,newstats,geo,slots=inspect(layer,False,pins)
        added=sorted(new.keys()-old.keys())
        removed=sorted(old.keys()-new.keys())
        changed=sorted(k for k in old.keys()&new.keys() if old[k]!=new[k])
        bad=[k for k in changed if protected(k,layer)]
        outside=[k for k in old if not k.startswith('R01_')]
        ids={q['name']+'#'+str(q['lod']):q['node'] for q in a['objects']}
        renumbered=sum(q['room']!='R01' and ids.get(q['name']+'#'+str(q['lod']))!=q['node'] for q in b['objects'])
        row=out['layers'][layer]=dict(B04=ah,new=bh,B04_high_count_tri_slots=oldstats,high_count_tri_slots=newstats,
              outside_count=len(outside),outside_node_renumbered=renumbered,protected_drift=bad,
              added=added,removed=removed,changed=changed,boxes=len(b['boxes']),
              boxes_equal=a['boxes']==b['boxes'],remove_equal=a['remove']==b['remove'])
        require(not bad and not removed and added==(['R01_S_VineLedgeEast#1','R01_S_VineLedgeWest#1'] if layer=='02' else []),'objects '+layer)
        require(row['boxes_equal'] and row['remove_equal'] and newstats==expected[layer],'layer '+layer)
        if layer=='09':
            ticks=rows(read(base.parent/'access/access_ticks.csv'))
            head={side:max(float(r['y'])+float(r['capsule']) for r in ticks if r['id']=='52' and r['face']==side and r['crouch']=='True') for side in 'AB'}
            out['wardrobe']=wardrobe(b,geo,slots,rows(nd),head)
    guard()

if __name__=='__main__':
    guard()
    out={'ok':False,'scope':'B04 vs current S export; static, no Unity. Cabinet clearance uses B04 #52 crouch only. Grip evaluated at Brass vertices.'}
    try:
        main(out)
        out['ok']=True
    except Exception as exc:
        out['error']=str(exc)
    guard()
    print(json.dumps(out,ensure_ascii=True,indent=2))
    sys.exit(0 if out['ok'] else 1)

