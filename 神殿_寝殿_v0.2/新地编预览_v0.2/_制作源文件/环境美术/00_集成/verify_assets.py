"""Check replacement coverage, physical placement, exported groups and mesh slots. Run in CPython."""
from pathlib import Path
import argparse,hashlib,math,json,unittest
P=Path(__file__).resolve().parent
S=P.parents[1]
U=S/'Unity试走工程'
def load(f):return json.loads(f.read_text(encoding="utf-8-sig"))
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
base=load(P/'baseline.json')
models=U/'Assets'/'Environment'/'Models'
modules={p.stem[3:]:load(p) for p in models.glob('Env*.json')}
rows=[(m,q) for m,r in modules.items() for q in r['objects']]
class Assembly(unittest.TestCase):
    def test_base_fingerprint_and_room_count(self):
        self.assertEqual(len(base),15)
        self.assertEqual(digest(U/'Assets/新地编/data.json'),'1ef162b6bfce91253f867d06b88f874508813288a88616c821c767122f39693e')
        self.assertEqual(digest(U/'Assets/新地编/colors.json'),'eff1fe043e9d7b237a83b8166452ea54d492646c768466714abe630327f5770e')
    def test_no_duplicate_or_missing_mesh_placements(self):
        self.assertTrue(rows,'No exported meshes')
        seen=set()
        for m,q in rows:
            self.assertNotIn(q['node'],seen)
            seen.add(q['node'])
            self.assertTrue(q['mats'] and q['tri']>0 and all(q['mats']),q['name'])
            self.assertTrue(all(math.isfinite(v) for v in q['center']+q['size']))
            self.assertTrue(q['room'] in base,q)
            self.assertIn(q['state'],['A','B','C','S','D2','D3','D4'])
            self.assertGreater(max(q['size']),.0001)
        replaced=set()
        for mid,r in modules.items():
            f=models/('Env'+mid+'.fbx')
            self.assertEqual(digest(f),r["sha256"])
            for part in r['remove']:
                token=(part['room'],part['name'])
                self.assertNotIn(token,replaced)
                replaced.add(token)
                self.assertIn(token[1],base[token[0]])
                self.assertFalse(any(s in token[1] for s in ['门闩','门扇','仪轨牌','结算灯','灯龛']))
            for x in r["boxes"]:
                self.assertEqual(len(x["size"]),3)
                self.assertGreater(min(x["size"]),0)
    def test_lunar_grille_remains_open_on_axis(self):
        objects=[q for m,q in rows if m=="00" and q['room']=='R01']
        self.assertTrue(objects,'Missing bronze grille refinements')
        self.assertTrue({'Gilt','Bronze'} <= {n for q in objects for n in q['mats']})
        self.assertTrue(all(abs(q['center'][1]-13)<.5 for q in objects if 'Grille' in q['name']))
    def test_open_well_has_bidirectional_sight_without_new_door(self):
        rooms=load(U/'Assets/新地编/data.json')['rooms']
        self.assertFalse('R14' in rooms[0]['adj'].split())
        self.assertIn('光井',' '.join(base['R14'].keys()))
        visibility=(U/'Assets/Scripts/TempleLoop.cs').read_text(encoding='utf8').replace(' ','')
        self.assertIn('visible[0]|=1<<13;',visibility)
        self.assertIn('visible[13]|=1<<0;',visibility)
    def test_roof_has_solid_masonry_and_sealed_oculus(self):
        x=[q for m,q in rows if q['room']=='R01' and m=="03" and not q.get('lod')]
        self.assertTrue(any('Oculus' in q['mats'] for q in x),'Open skylight')
        self.assertGreaterEqual(len({n for q in x for n in q['mats'] if n.startswith('Fresco')}),4)
        self.assertTrue(any('星穹' in q['name'] for q in modules['03']['remove']))
        for q in x:
            if q['mats']==['Oculus']:
                self.assertGreater(q['center'][1],22)
                self.assertLess(abs(q['center'][2]+8.5),1.2)
    def test_bed_and_pews_have_new_seated_geometry(self):
        self.assertTrue('04' in modules and '05' in modules)
        self.assertEqual(sum('长椅' in r['name'] for r in modules['05']['remove']),20)
        self.assertGreaterEqual(len(modules['05']['boxes']),20)
        for q in modules['05']['boxes']:
            self.assertGreater(abs(q['center'][0])-.5*min(q['size'][0],q['size'][1]),1.46)
        self.assertTrue(any(q['name']=='寝殿_床_01' for q in modules['04']['remove']))
    def test_independent_variations(self):
        for code in (base.keys() if full else ('R01','R06')):
            self.assertTrue({'B','A','D3','D4'}<={q['state'] for _,q in rows if q['room']==code},code)
    def test_room_upgrade(self):
        for code in (base.keys() if full else ('R01','R06')):
            primary=[q for m,q in rows if q['room']==code and q['state'] in {'C','S'} and not q['lod']]
            self.assertGreater(sum(o['tri'] for o in primary),8000,code)
if __name__=='__main__':
    import sys
    full='--full' in sys.argv
    if full:sys.argv.remove('--full')
    unittest.main(verbosity=2)
