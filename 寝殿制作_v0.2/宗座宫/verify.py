"""Independent checks on the 89 approved masters and the exact Unity stream."""
from models import *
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
    assert masters-keys==set('B01 B02 B03 D09 D10 D12 D13 D14 F04 F17 F18 F19 F20 F21'.split())
    assert set('Cabinet Leaf0 Leaf1 Fold Apron Steps Stories'.split())<=keys
    assert all(abs(np.linalg.norm(s['q'])-1)<.00001 for s in items)
    assert all(min(s['size'])>0 for s in plan['boxes'])
    totals={}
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
                totals[k]+=num//3
            assert not f.read(1),k
    if '--release' in sys.argv:
        from seat import check
        check(plan)
        assert len([p for p in items if p.get('imprint')])==12
        assert any(p['key']=='F01' and p.get('imprint') for p in items)
        doors=[p for p in items if p['key']=='Service']
        assert len(doors)==2 and all(p['fixedShell'] for p in doors)
        assert len([p for p in plan['boxes'] if p['name']=='Service' and p['fixedShell']])==2
        assert {'LampBase','LampFoot','Shelf'}<={p['name'] for p in plan['boxes']}
        assert {'Flue','BayCarving','TextileCleats','PanelCleats','SconceCleat','Ledger','Cushion'}<=keys
        assert all(not p['fixedShell'] for p in items if p['key'] in ['Stories','L12','Flue','BayCarving'])
        assert 'R01_S_CoursedStone' in plan['retire']
        for file in ('glassDay.jpg','glassNight.jpg','Contact.png','Supports.png','Field.png','CutStone.png','CutWalnut.png'):
            with Image.open(out/file) as im:
                if file.startswith('glass'):assert im.size==(1440,900)
                im.verify()
        for file in out.iterdir():
            if file.is_file() and file.suffix!='.meta':
                assert (out/(file.name+'.meta')).is_file(),file
    print('Palace OK | masters',len(masters),'| placements',len(items),'| meshes',len(keys),'| colliders',len(plan['boxes']),'| max triangles before culling',sum(totals[s['key']] for s in items))
if __name__=='__main__':check()
