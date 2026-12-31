"""Independent checks on the 89 approved masters and the exact Unity stream."""
from models import *
def verify_panels(key,tri,paint):
    # Intersect near-coplanar triangles in their own plane with a separating
    # axis test. A shared mitre is legal. A second surface across the picture
    # isn't, even if its exporter silently changed the diagonal or the vertex IDs.
    lo,hi=tri.min(1),tri.max(1)
    for j in paint:
        p=tri[j];ids=np.where(((lo<=hi[j]+.00004)&(hi>=lo[j]-.00004)).all(1))[0]
        ids=ids[ids!=j]
        if not len(ids):continue
        edges=np.roll(p,-1,axis=0)-p
        n=norm(np.cross(edges[0],edges[1]))
        q=tri[ids]
        keep=np.abs((q-p[0])@n).max(1)<.00004
        if not keep.any():continue
        q=q[keep]
        axes=norm(np.cross(n,np.concatenate((np.broadcast_to(edges,q.shape),np.roll(q,-1,axis=1)-q),axis=1)))
        a=axes@p.T;b=axes@q.transpose(0,2,1)
        widths=np.minimum(a.max(2),b.max(2))-np.maximum(a.min(2),b.min(2))
        if np.any(widths.min(1)>.00001):
            raise ValueError(f'{key} coplanar veneer overlap at {p.mean(0)}')

def veneer_audit():
    for key in 'F03 D03 F05 F07 F10 F13 F14 Leaf0 Leaf1 Cabinet'.split():
        tris=[];paint=[];count=0
        with (out/(key+'.bytes')).open('rb') as f:
            _,nv,n=struct.unpack('<iii',f.read(12))
            v=np.fromfile(f,dtype='<f4',count=nv*8).reshape(-1,8)[:,:3].astype(float)
            for _ in range(n):
                m=f.read(struct.unpack('<i',f.read(4))[0]).decode()
                idx=np.fromfile(f,dtype='<i4',count=struct.unpack('<i',f.read(4))[0]).reshape(-1,3)
                if m in ('CourtIntarsia','ArtWoodInlay','BenchVeneer','GardenTriptych'):
                    paint.extend(range(count,count+len(idx)))
                count+=len(idx)
                tris.append(idx)
        assert paint and (key!='F03' or len(paint)==2),key
        verify_panels(key,v[np.vstack(tris)],paint)
    print('Veneer overlap checks: 10 meshes')

def check():
    masters={p.stem for p in (design/'图册').glob('???.json')}
    assert len(masters)==89,len(masters)
    mesh=json.loads((source/'网格复检.json').read_text('utf-8-sig'))
    native=json.loads((source/'源稿复检.json').read_text('utf-8-sig'))
    assert masters==set(mesh)==set(native)
    for k in sorted(masters):
        folder=source/k
        files=[k+'.blend','检查.json']
        if '--previews' in sys.argv:files.extend([k+'.glb','正.png','右.png','俯.png','全貌.png','侧光.png'])
        for f in files:
            assert (folder/f).stat().st_size>0,(k,f)
        binary=out/(k+'.bytes')
        assert binary.stat().st_size>12,k
        if '--previews' in sys.argv:assert binary.stat().st_mtime >= (folder/(k+'.glb')).stat().st_mtime,k
        ref=json.loads((design/'图册'/(k+'.json')).read_text('utf-8-sig'))
        x=mesh[k]
        assert max(abs(np.array(ref['size'])-np.array(x['mm'])))<.01,k
        assert not any(x[m] for m in ('zeroUV','negative','nonfinite','normals','tiny','dup')),k
        assert not any(native[k][m] for m in ('broken','absolute','missingUV')),k
    plan=json.loads((out/'layout.json').read_text('utf8'))
    finishes={m['name'] for m in plan['finishes']}
    for m in plan['finishes']:
        for k in ['tex','normal']:
            if m[k]:assert (out/(m[k]+'.png')).stat().st_size>0,m
    items=plan['items']
    assert len(set(s['label'] for s in items))==len(items)
    keys=set(s['key'] for s in items)
    assert masters-keys==set('B01 B02 B03 D01 D09 D10 D12 D13 D14 F04 F17 F18 F19 F20 F21 L02'.split())
    # Only three independently burned versions of the original L02 are mounted.
    from scriptorium import BURN
    for i,h in enumerate(BURN):
        taper,=[s for s in items if s['key']=='ShortTaper'+str(i)]
        top=np.asarray(taper['p'])+[0,.178-h,0]
        assert min(np.linalg.norm(w['p']-top) for w in items if w['key']=='Wick')<.00001
    dome,=[s for s in items if s['key']=='VLTAstrarium']
    assert dome['fixedShell'] and np.allclose(dome['p'],[0,13,-8.5])
    assert all('R01_S_'+k in plan['retire'] for k in ('CompoundRibs','QuatrefoilTiercerons','RebatedFrames','StellarCartography'))
    # One object per new assembly. LOD and inlay renderers were independent
    # in the previous release. Rebuilds must suppress both groups.
    required=['VLTCrown','VLTGlass','Rubric','Votive','LivingWick','VotiveGlass','LampFoot','Flue']
    unique={k:next(s for s in items if s['key']==k) for k in required}
    assert all(sum(s['key']==k for s in items)==1 for k in required)
    assert all(unique[k]['fixedShell'] for k in ['VLTCrown','VLTGlass'])
    assert all(unique[k]['unlit'] for k in ['VLTGlass','VotiveGlass','LivingWick'])
    assert unique['Rubric']['label']=='Rubric'
    assert sum(i['label'].startswith('RuleCandle') for i in items)==3
    assert {'R01_C_Rubric','R01_C_LanternFerrules','R01_S_HoursShoulder','R01_S_OculusGlass','R01_S_OculusDrum',
            'R01_S_RoseLeadwork','寝殿_灯龛铜灯_','寝殿_灯龛火焰_','寝殿_灯芯','寝殿_仪轨牌'}<=set(plan['retire'])
    book=json.loads((out/'R01Rubric.json').read_text('utf8'))
    assert book['id']=='R01' and len(book['lines'])==2 and [k['id'] for k in book['slots']]==['R01-01','R01-02']
    assert {'RiteField','Cloisonne','LivingLight','VotiveBronze','Windshield','VLTGlass'}<=finishes
    assert next(k for k in plan['finishes'] if k['name']=='kiln')['normal']=='KilnN'
    from seat import mesh as read_vertices
    def vertical(k):
        xyz,_=read_vertices(k)
        return xyz[:,1]+unique[k]['p'][1]
    assert abs(vertical('LampFoot').max()-vertical('Votive').min()-.001)<.00001
    assert np.allclose(np.subtract(unique['LivingWick']['p'],unique['Votive']['p']),[0,.81,0])
    assert 'FolioRecto' in finishes
    from seat import mesh as geometry
    for k in keys:
        if k=='P01' or k.startswith('Folio'):
            body,_=geometry(k)
            cast,tris=geometry('Shade'+k)
            assert len(tris)<3000 and np.allclose(body.min(0),cast.min(0),atol=.000002)
            assert np.allclose(body.max(0),cast.max(0),atol=.000002)
    for k in ['FolioRecto','PoreCut','LoomCut','CalciteCut','PlanishCut','PileCut','HearthBarkN']:
        with Image.open(out/(k+'.png')) as check:check.verify()
    assert set('Cabinet Leaf0 Leaf1 Fold Apron Steps Stories'.split())<=keys
    assert all(abs(np.linalg.norm(s['q'])-1)<.00001 for s in items)
    assert all(min(s['size'])>0 for s in plan['boxes'])
    detail='WardrobeReturns BookReturns DeskApron ChairBack FaldstoolTrim BedArt ArtBayLavabo ArtBaySpecchio HearthRelief TriptychFrame D02 F13 F14'.split()
    structure=set('Stories AtticBase Springers NicheTrim SouthPortal PortaL PortaR Service F06 F07 F01 D07'.split())
    structure.update('Join0 Join1 Join2 Join3 Join4 Join5 L09 L10 L11 L12 L13 L14 L15 Embers F08'.split())
    structure.update('F03 F10 D03 OilWick MoonFrame PolarJewel PolarJewelWest BoundJewel BoundJewelWest SconceCleat L04'.split())
    totals={}
    slots={}
    for k in sorted(keys):
        with (out/(k+'.bytes')).open('rb') as f:
            magic,n,sl=struct.unpack('<iii',f.read(12))
            assert magic==0x524D3034 and 3<=n<=5000000 and 1<=sl<=128,k
            v=np.fromfile(f,dtype='<f4',count=n*8).reshape((-1,8))
            assert np.isfinite(v).all() and len(v)==n,k
            totals[k]=0
            for _ in range(sl):
                name=f.read(struct.unpack('<i',f.read(4))[0]).decode()
                assert name in finishes,(k,name)
                num=struct.unpack('<i',f.read(4))[0]
                idx=np.fromfile(f,dtype='<i4',count=num)
                assert num%3==0 and len(idx)==num and idx.min()>=0 and idx.max()<n,k
                if (k in detail or k in structure) and '--release' in sys.argv:
                    tri=v[idx.reshape(-1,3)]
                    p=tri[:,:,:3]
                    cross=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
                    assert np.all((cross*tri[:,:,3:6].mean(1)).sum(1)>0),(k,name)
                slots.setdefault(k,set()).add(name)
                totals[k]+=num//3
            assert not f.read(1),k
    if '--release' in sys.argv:
        from seat import check,mesh
        check(plan)
        veneer_audit()
        assert set(detail)|structure<=keys
        assert not {'BannerRod','D01'} & keys
        assert len([o for o in items if o['key']=='AtticBase' and o['fixedShell']])==8
        for hand,side in [('L',-1),('R',1)]:
            leaf,=[o for o in items if o['key']=='Porta'+hand]
            assert leaf['fixedShell'] and leaf['label']=='Portal'+hand
            assert np.allclose(leaf['p'],[.98*side,13.034,-16.04])
            assert 'PortalInlay' in slots[leaf['key']]
            # The meeting stiles fit inside the pivot radius even at the
            # first fraction of a degree. Check relief against both reveals.
            xyz,_=mesh(leaf['key'])
            x,z=np.abs(xyz[:,0]),np.abs(xyz[:,2])
            assert .979 < np.hypot(x,z).max() < .98
            code=(base/'寝殿制作_v0.2/U/Assets/Scripts/PalaceAssembly.cs').read_text('utf-8-sig')
            import re
            opening=float(re.search(r'hold\?direction\*([.0-9]+)f:',code).group(1))
            for a in np.linspace(0,np.deg2rad(opening),61):
                along=x*np.sin(a)+z*np.cos(a)
                span=.98-x*np.cos(a)+z*np.sin(a)
                assert span[along<.057].max()<1.023
                assert span[along<.452].max()<1.031
            assert .98-(x*np.cos(a)+z*np.sin(a)).max()>.715
        assert {'bronze','brass','iron'}.isdisjoint(slots['ArtBayLavabo'])
        assert all(not p['fixedShell'] for p in items if p['key'] in detail)
        # The applied panels must travel with their host, including both bookcases.
        def anchors(key):
            return sorted([i['p']+i['q'] for i in items if i['key']==key])
        for trim,host in zip(detail[:6]+detail[8:10],['Cabinet','F08','F09','F16','Fold','F01','L12','D03']):
            assert np.allclose(anchors(trim),anchors(host),atol=.000002,rtol=0),(trim,host)
        assert all('ArtWoodInlay' in slots[k] for k in ('Leaf0','Leaf1','Cabinet','F05','F07','F14'))
        assert {'T04','BedArt'}<=slots['D02'] and 'Dais' in slots['Steps']
        lamps=[p for p in items if p['key']=='Wick' and p['label'].startswith('GlassWick')]
        assert len(lamps)==2
        for wick in lamps:
            x,y,z=wick['p']
            assert abs(y-14.803)<.001 and abs(np.hypot(x,z+8.5)-6.691)<.001
        assert len([p for p in items if p.get('imprint')])==12
        assert any(p['key']=='F01' and p.get('imprint') for p in items)
        doors=[p for p in items if p['key']=='Service']
        assert len(doors)==2 and all(p['fixedShell'] for p in doors)
        assert len([p for p in plan['boxes'] if p['name']=='Service' and p['fixedShell']])==2
        assert {'LampBase','LampFoot','Shelf'}<={p['name'] for p in plan['boxes']}
        assert {'Flue','BayCarving','TextileCleats','PanelCleats','SconceCleat','Ledger','Cushion'}<=keys
        assert all(not p['fixedShell'] for p in items if p['key'] in ['Stories','L12','Flue','BayCarving'])
        assert 'R01_S_CoursedStone' in plan['retire']
        assert all(('R01_S_CurvedWainscot%02d'%i) in plan['retire'] for i in range(1,9))
        assert sum(x['key'].startswith('Join') and x['fixedShell'] for x in items)==8
        assert all('CourtIntarsia' in slots[k] for k in ('F03','F10'))
        assert 'GardenTriptych' in slots['D03']
        assert 'FolioRecto' in slots['P02'] and 'ink' not in slots['P02']
        assert all('wax' in slots['ShortTaper'+str(i)] for i in range(3))
        assert len([p for p in items if p['key']=='OilWick' and not p['label'].startswith('Vigil')])==2
        assert len([p for p in items if p['key']=='OilWick' and p['label'].startswith('Vigil')])==10
        assert 'HearthBark' in finishes and 'HearthCast' in finishes
        assert 'HearthBark' in slots['L14']
        assert {'ArtBayVerde','ArtBayRosso'}<=slots['HearthRelief']
        for file in ('glassDay.jpg','glassNight.jpg','Contact.png','Supports.png','Field.png','CutStone.png','CutWalnut.png','Dais.png','BedArt.png','ArtWoodInlay.png','ArtWoodRelief.png','ArtWoodWalnut.png','ArtBayAlabaster.png','ArtBayVerde.png','ArtBayRosso.png','PortalInlay.png','PortalRelief.png'):
            with Image.open(out/file) as im:
                if file.startswith('glass'):assert im.size==(1440,900)
                im.verify()
        for file in out.iterdir():
            if file.is_file() and file.suffix!='.meta':
                assert (out/(file.name+'.meta')).is_file(),file
    print('Palace OK | masters',len(masters),'| placements',len(items),'| meshes',len(keys),'| colliders',len(plan['boxes']),'| max triangles before culling',sum(totals[s['key']] for s in items))
if __name__=='__main__':check()
