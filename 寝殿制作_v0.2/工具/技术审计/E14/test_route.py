"""E14_01 deterministic in-memory regression cases. No project inputs or filesystem writes."""
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
import audit_route as audit
from e14_geom import Cloth, Contact, Patch
from e14_project import Report, LOCK, FIXED, LAMP, site_score, level_checks, compare_site, contracts


def rectangle(x0,s0,x1,s1):
    return [(x0,s0),(x1,s0),(x1,s1),(x0,s1)]


def circle(r):
    return [(r*math.cos(i*math.tau/72),8.5+r*math.sin(i*math.tau/72)) for i in range(72)]


def simple_data():
    room = dict(code="R01",s0=.4,s1=16.5,z0=12.4,z1=26,hx=8,x=1.6,s=7,z=13,adj="R02")
    level = dict(rooms=[room,dict(code="R02",s0=16.5,adj="R01")],
                 paths=[dict(name="一圈上层",p=[1.5,6.9,13,2.15,7.7,13,2.2,8.9,13,
                    1.5,10.3,13,.3,11.4,13,0,12.4,13,0,18.2,13,5,31,13])],
                 marks=[None]*52, lamps=[dict(kind="灯龛",label="寝殿",x=6.75,s=11.35,z=13)])
    for i,(kind,name,(x,s,z)) in FIXED.items():
        level["marks"][i-1]=dict(kind=kind,label=name,x=x,s=s,z=z)
    return level


def good_surface():
    def piece(outer,z,holes=()):
        return dict(group="C",vertices=outer,holes=holes,z=z)
    patches=[piece(rectangle(-4.5,7,6,12.5),13.02,[circle(1.34)]),
             piece(rectangle(-1,12.5,1,16.5),13.02)]
    a,b = (4.15+math.sqrt(radius**2-1.6**2) for radius in (2.5,2.85))
    for x in (-1.6,1.6):
        for s,t,z in ((3,a,13.33),(a,b,13.17),(b,7,13.02)):
            patches.append(piece(rectangle(x-.2,s,x+.2,t),z))
    return dict(source="内存测试，非工程",axes="x,s,z",room="R01",stage="measured",
                surfaces=patches,stops=dict(desk=(4.02,10.9),cabinet=(-4.1,10.9),care=(-4.4,9.07),
                lamp=(5.78,9.45),bedEast=(1.6,4.4),bedWest=(-1.6,4.4)),
                walks=[[(1.6,3.15),(1.6,7)], [(-1.6,3.15),(-1.6,7),(-2.15,7.7),(-2.2,8.9),
                       (-1.5,10.3),(-.3,11.4),(.3,11.4)], [(2.2,8.9),(5.78,9.45)],
                       [(-2.2,8.9),(-4.4,9.07)],[(-4.1,10.9),(4.02,10.9)],[(.3,11.4),(.3,10.9)]],
                service=[(-1.5,14.6),(-3,13.6)],circuit=circle(1.4)+[(1.4,8.5)])


class RouteTests(unittest.TestCase):
    def test_compliant_both_faces(self):
        rep=Report()
        level=simple_data()
        main=level_checks(rep,level,LOCK)
        self.assertEqual(main[-1],(0,16.5))
        self.assertEqual(len(main),7)
        row=dict(group="S",center=[0,-3,14],size=[.1,.1,.1],yaw=0)
        audit.external(rep,good_surface(),"demo",main,level,{k:[Contact("far",row,k)] for k in "AB"})
        self.assertEqual([c for c in rep.checks if c["status"]!="PASS"],[])
        self.assertEqual(rep.result()["exit"],0)

    def test_submillimetre_gap_and_overlap(self):
        c=Cloth([Patch(rectangle(1,10,2,11),z=13.02),
                 Patch(rectangle(1.3,10,1.55,11),z=13.01),
                 Patch(rectangle(2.0003,10,3,11),z=13.02)])
        status,problem=audit.route_status(c,[(1.1,10.5),(2.0001,10.5),(2.99,10.5)])
        self.assertEqual(status,"FAIL")
        self.assertAlmostEqual(problem["gap"]["length_m"],.0003,places=8)
        self.assertEqual(problem["gap"]["xs"],(2,10.5))

    def test_grille_crossing_and_interior(self):
        p=Patch(rectangle(-2,9.7,2,10.2),z=13)
        self.assertTrue(all(math.dist(v,(0,8.5))>1.3 for v in p.rings[0]))
        self.assertAlmostEqual(p.near_well()[0],1.2)
        self.assertEqual(Patch(rectangle(-3,5,3,12),z=13).near_well()[0],0)
        self.assertGreater(Patch(rectangle(-3,5,3,12),[circle(1.4)],13).near_well()[0],1.3)

    def test_height_mismatch_across_step(self):
        c=Cloth([Patch(rectangle(1.2,4,2.3,7.1),z=13.32)])
        line=[(1.6,4.4),(1.6,7)]
        self.assertIsNone(c.scan(line,projection=True))
        self.assertEqual(audit.route_status(c,line)[0],"FAIL")

    def test_triangle_shared_seam_and_service_stone(self):
        c=Cloth([Patch([(1,10,13),(2,10,13.01),(2,11,13.02)]),
                 Patch([(1,10,13),(1,11,13.01),(2,11,13.02)])])
        self.assertIsNone(c.scan([(1,10),(2,11)]))
        self.assertIsNone(c.scan([(1,10.5),(2,10.5)]))
        self.assertAlmostEqual(c.scan([(0,10.5),(4,10.5)],stone=True)["length_m"],1)

    def test_b_not_mirrored(self):
        doc=good_surface()
        for item in doc["surfaces"]:
            item["group"]="S"
        rep=Report()
        level=simple_data()
        audit.external(rep,doc,"demo",level_checks(rep,level,LOCK),level,{"A":[],"B":[]})
        self.assertEqual([(r["face"],r["status"]) for r in rep.checks
                          if r["object"]=="lamp"],[("A","PASS"),("B","FAIL")])
        self.assertEqual(rep.result()["exit"],1)

    def test_anchor_drift(self):
        level=simple_data()
        level["marks"][45]["z"]=13
        level["lamps"][0]["z"]=14.2
        rep=Report()
        level_checks(rep,level,"changed")
        self.assertEqual([r["id"] for r in rep.checks if r["status"]=="FAIL"],["D00","D03","D04"])

    def test_changed_hold_rule(self):
        rep=Report()
        with patch.object(rep,"read",return_value="if(hold >= 1.1f) { FlipHere(true); }"):
            contracts(rep,Path("mock"))
        self.assertTrue(any(c["id"]=="SRC.NUM" and c["status"]=="FAIL" for c in rep.checks))

    def test_plan_is_not_an_export(self):
        rep=Report()
        level=simple_data()
        doc=good_surface()
        doc["stage"]="plan"
        with patch.object(Path,"read_bytes",side_effect=FileNotFoundError):
            unknown=audit.run(Path("no_input"))
        self.assertEqual(unknown.result()["exit"],2)
        audit.external(rep,doc,"plan",level_checks(rep,level,LOCK),level,{"A":[],"B":[]})
        self.assertTrue(all(c["scope"].startswith("独立方案") for c in rep.checks if c["id"]=="P05"))

    def test_missing_source(self):
        with patch.object(Path,"read_bytes",side_effect=FileNotFoundError):
            rep=audit.run(Path("no_input"))
        self.assertEqual(rep.result()["exit"],2)
        self.assertEqual(rep.checks[0]["status"],"UNKNOWN")

    def test_legacy_exclusion(self):
        rep=Report()
        audit.legacy(rep,rectangle(-.962,9.95,.962,16),[(1.5,6.9),(2.15,7.7),(0.,16.5)],True)
        self.assertEqual([(r["face"],r["actual"]["first_excluded"]["xs"]) for r in rep.checks
                          if r["status"]=="FAIL"],[("A",(1.6,7)),("B",(-1.6,7))])

    def test_contact_once(self):
        row=dict(group="C",center=[-5.5,-10.2,14],size=[1.6,.1,2],yaw=62)
        a,b=[Contact("Env09.boxes[4]/C",row,k) for k in "AB"]
        self.assertEqual((a.yaw,b.yaw),(-62,62))
        self.assertAlmostEqual(a.planar((-4.8,10.7)),b.planar((4.8,10.7)))
        self.assertNotAlmostEqual(a.planar((-4.8,10.7)),b.planar((-4.8,10.7)))

    def test_site_vs_use(self):
        self.assertGreater(site_score(51,(0,4.4,14.1),(0,4.4,12))[0],99)
        self.assertLess(site_score(52,(-5.75,10.9,13.8),(-5.65,10.9,13.207))[0],.2)
        self.assertEqual(site_score(1,(0,0,14.4),(0,0,13)),(0,1.18))
        rep=Report()
        audit.trigger_check(rep,dict(lamp=(5.78,9.45)),LAMP,"A","test")
        self.assertEqual(rep.result()["exit"],0)
        audit.trigger_check(rep,dict(lamp=(5.78,9.45)),FIXED[46][2],"A","test")
        self.assertEqual(rep.result()["exit"],1)

    def test_site_csv_incomplete_and_b_drift(self):
        data="face,id,type,label,tx,ty,tz,endX,endY,endZ,distance,eyeDifference,result,obstacle\n"
        data+="B,52,藏点,藏点 衣柜,-5.75,13.8,-10.9,5.75,13.207,-10.9,0,-.307,PASS,\n"
        rep=Report()
        with patch.object(rep,"read",return_value=data):
            compare_site(rep,Path("test.csv"),simple_data())
        self.assertEqual([r["status"] for r in rep.checks],["FAIL","UNKNOWN"])


if __name__=="__main__":
    audit.guard()
    unittest.main(verbosity=2)
