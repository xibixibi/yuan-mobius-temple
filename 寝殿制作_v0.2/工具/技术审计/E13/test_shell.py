"""In-memory examples for E13. These tests do not import any files from the inspected project."""
import math
from pathlib import Path
import unittest
from unittest.mock import patch

import audit_shell as s
import shell_geometry as g
import shell_lights as l


def entry(name='R01_S_RoundWall',node='N',src='N',lod=0,main='N'):
    room,state = name.split('_')[:2]
    return dict(name=name,room=room,state=state,source=src,main=main,node=node,
                lod=lod,mats=['Ivory'],tri=100)


def code():
    values = [f'new(1,"{label}",Source.{kind},{x}f,{d}f,{z}f,{r}f,{power}f)'
              for label,(kind,x,d,z,r,power) in l.REF.items()]
    values += ['new(2,"北池吊环",Source.Ring,0,19.5f,16.36f,4.85f,3.81f,from:1)',
               'new(2,"东池窄窗",Source.Window,4.77f,24.5f,15.65f,4.6f,3.35f,from:1)',
               'new(2,"池沿烛丛",Source.Candle,2.17f,18.2f,13.66f,2.65f,.64f,from:1)',
               'new(2,"南池吊环",Source.Ring,0,24.5f,16.36f,4.85f,3.23f,from:3)']
    return 'Site[]sites={'+','.join(values)+'};'


def box(x0,x1,y0,y1,z0,z1):
    vertices = [(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    return [[vertices[i] for i in face] for face in
            [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]]


def chamber(gap=False,door_open=True):
    pts = []
    for i in range(-170,171):
        t = math.radians(i)
        pts.append([(r*math.sin(t),h,r*math.cos(t)-8.5)
                    for r,h in [(7.5,12.7),(8,12.7),(8,19.6),(7.5,19.6)]])
    polygons = [pts[0],pts[-1]]
    for i,(prev,nxt) in enumerate(zip(pts,pts[1:])):
        if gap and 210<=i<220:
            continue
        for j in range(4):
            polygons.append([prev[j-1],prev[j],nxt[j],nxt[j-1]])
    if not door_open:
        polygons += box(-1,1,13,16,-16.5,-16)
    return polygons


class Assembly(unittest.TestCase):
    def setUp(self):
        self.base = {'R01':{n:{'group':'R01_壳'} for n in s.OLD|{s.GRATE}},'R02':{}}
        self.full = {'R01':[s.WALL,'寝殿_窗花格_','寝殿_窗玻璃_']}

    def test_correct_net(self):
        pairs,issues = s.expand(self.base,self.full)
        self.assertEqual((len(pairs),issues),(11,[]))
        self.assertEqual(s.retire(self.base,pairs),({s.GRATE},[]))

    def test_missing_pane_remains(self):
        pairs,_ = s.expand(self.base,self.full)
        pairs.remove(('R01','寝殿_窗玻璃_05'))
        net,errs = s.retire(self.base,pairs)
        self.assertEqual(net&s.OLD,{'寝殿_窗玻璃_05'})
        self.assertFalse(errs)

    def test_old_net_and_new_art(self):
        a = s.Audit(Path('.'))
        a.net = set(self.base['R01'])
        a.layers = {'02':{'objects':[entry('R01_S_CarvedReveal01')]}}
        self.assertEqual(len(a.net&s.OLD),11)
        self.assertEqual(len(s.stale_windows(a.layers['02']['objects'])[0]),1)

    def test_overlap_wrong_room_unknown_prefix(self):
        pairs,_ = s.expand(self.base,self.full)
        pairs += [('R01',s.WALL),('R02',s.GRATE)]
        self.assertEqual(len(s.retire(self.base,pairs)[1]),2)
        self.assertTrue(s.expand(self.base,{'R02':['寝殿_窗玻璃_']})[1])

    def test_lod_and_source(self):
        main = entry()
        lod = entry('R01_S_FineSaddleCames01','L','L',1)
        master = entry('R06_S_LancetGlassBack01','M','M',main='M')
        linked = entry('R01_S_Pillar','X','M',main='X')
        bad,_,_ = s.stale_windows([main,lod,master,linked])
        self.assertEqual([b[0] for b in bad],['L','X'])

    def test_legal_names(self):
        examples = ['R06_S_CarvedReveal03','R07_S_LancetGlassBack04',
                    'R01_S_RoseLeadwork','R01_D2_EastLancetFibre','R01_D4_WestRevealVein']
        bad,hangers,refs = s.stale_windows([entry(k,k,k,main=k) for k in examples])
        self.assertFalse(bad or refs)
        self.assertEqual(len(hangers),2)

    def test_bake_only_is_not_live(self):
        bake = 'if(bake){obj.AddComponent<MeshCollider>().sharedMesh=m;continue;}'
        boxes = 'foreach(varbindata.boxes){o.AddComponent<BoxCollider>();}'
        live = 'if(q.name=="R01_S_RoundWall"&&q.lod==0){bedroomWall=obj.AddComponent<MeshCollider>();bedroomWall.sharedMesh=m;}'
        self.assertTrue(s.collider_path(bake+live+boxes,[])[0])
        self.assertFalse(s.collider_path(bake+boxes,[])[0])
        self.assertFalse(s.collider_path(bake+boxes,[dict(room='R01',group='C')])[0])

    def test_fixed_arc_boxes(self):
        boxes = []
        for deg in range(-170,171,2):
            t = math.radians(deg)
            boxes.append(dict(room='R01',group='S',center=[7.75*math.sin(t),-8.5+7.75*math.cos(t),14],
                              size=[.32,.50,2.4],yaw=-deg))
        self.assertEqual(s.box_evidence(boxes)[1:],(0,[]))
        boxes.append(dict(room='R01',group='S',center=[0,-16.25,14],size=[2.3,.5,2.4],yaw=0))
        self.assertTrue(s.box_evidence(boxes)[2])


class Geometry(unittest.TestCase):
    def test_wall_and_portal(self):
        faces = chamber()
        self.assertTrue(g.closed_edges(faces))
        bays,door = g.wall_samples(faces)
        self.assertEqual(sum(x['bad'] for x in bays.values()),0)
        self.assertFalse(door)
        self.assertTrue(g.wall_samples(chamber(door_open=False))[1])

    def test_hole_despite_same_bounds(self):
        ref,bad = chamber(),chamber(gap=True)
        self.assertEqual(g.extent(ref),g.extent(bad))
        self.assertGreater(g.wall_samples(bad)[0][45]['bad'],0)

    def test_shifted_oculus(self):
        q = dict(center=[0,24.802,-8.5],size=[2.166,.024,2.166],state='S')
        self.assertTrue(s.aligned(q))
        q['center'][0] += .04
        self.assertFalse(s.aligned(q))

    def test_glass_needs_both_sides(self):
        pane = box(-1.08,1.08,24.79,24.814,-9.58,-7.42)
        self.assertEqual(g.glass_samples(pane)['miss'],0)
        pane.pop(3)
        self.assertEqual(g.glass_samples(pane)['miss'],217)
        self.assertFalse(g.glass_samples(pane)['closed'])

    def test_blocked_slots(self):
        self.assertEqual(g.grate_samples(box(-1.3,1.3,12.92,13.0,-9.8,-7.2))['open'],0)
        self.assertTrue(all(g.grate_samples(box(-.1,.1,12.9,13,-8.6,-8.4))['by_30deg']))

    def test_instance_transform(self):
        f = g.transform_for(dict(position=[0,13,-8.5],scale=[2,1,1],rotation=[0,0,0,1]))
        self.assertEqual(f(-.5,1,0),(-1,14,-8.5))


class Lighting(unittest.TestCase):
    def test_legal_r02_window(self):
        entries = l.table(code())
        self.assertEqual(l.plan(entries),l.REF)
        self.assertEqual([q['room'] for q in entries if q['kind']=='Window'],[2])
        self.assertFalse(l.bad_ranges(entries))

    def test_window_back_in_r01(self):
        self.assertNotEqual(l.plan(l.table(code().replace('Source.Candle','Source.Window',1))),l.REF)

    def test_out_of_range_unclamped(self):
        for value in ('5.01','0','-.1'):
            self.assertTrue(l.bad_ranges(l.table(code().replace('4.6f',value+'f',1))))

    def test_prelight_and_fade(self):
        src = ('boolhere=s.room==current;boolnear=s.from==current;here?1f:near?.93f:0f;'
               'l.enabled=s.gain>0f;Mathf.MoveTowards(s.gain,s.goal,step);s.room!=previous)Release(i);')
        state,result = l.schedule(src,l.table(code()))
        self.assertIs(state,False)
        self.assertEqual((result['R01'],result['R02_to_R01']),(7,8))

    def test_duplicate_seat_and_unrecognized(self):
        items = l.table(code())
        self.assertIsNone(l.schedule('constintCapacity=4;',items)[0])
        self.assertIs(l.schedule('Seats={(0,4),(0,5),(2,6),(3,7)};',items)[0],False)

    def test_complete_room_column(self):
        text = '\n'.join(f'{i} 冷窗 名称' for i in range(10,16))
        self.assertEqual(l.read_bounds(text)[1],[])
        self.assertEqual(l.read_bounds(text+'\n1 冷窗 旧片')[1],['1 冷窗 旧片'])
        self.assertRaises(ValueError,l.read_bounds,'invalid')

    def test_spot_and_directional(self):
        for mode in ('Spot','Directional'):
            a = s.Audit(Path('.'))
            a.code = {'RoomLights':'l.type=LightType.'+mode+';'}
            l.hand(a,a.code['RoomLights'],'','')
            self.assertEqual(a.rows[0]['status'],'FAIL')


class Interface(unittest.TestCase):
    def test_exit_status(self):
        self.assertEqual(s.outcome([dict(status='PASS')]),0)
        self.assertEqual(s.outcome([dict(status='UNKNOWN')]),2)
        self.assertEqual(s.outcome([dict(status='UNKNOWN'),dict(status='FAIL')]),1)

    def test_missing_input(self):
        with patch.object(Path,'is_dir',return_value=False):
            self.assertEqual(s.run(Path('missing'))['exit_code'],2)

    def test_malformed_input(self):
        with self.assertRaises(ValueError):
            s.no_duplicates([('R01',[]),('R01',[])])
        with self.assertRaises(ValueError):
            g.Binary(b'not a binary FBX')


if __name__=='__main__':
    unittest.main()
