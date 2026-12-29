"""Synthetic E14_02 regression fixtures. No files, player, or project data."""
import io
import unittest

import audit_steps as a


def box(name,s,depth,width,lo,hi,x=0):
    return a.Contact(name,dict(group="S",center=[x,-s,(lo+hi)/2],
                              size=[width,depth,hi-lo],yaw=0),"A")


def bed(s=5.83,width=1.12,x=0,top=13.63,depth=.53):
    return [box("bed",4.15,2.84,2.12,13.31,13.95),
            box("pad",s,depth,width,13.31,top,x)]


def strip(lo,hi,h=13.02):
    return a.Patch([(lo,7),(hi,7),(hi,8),(lo,8)],z=h)


def tick(t,x,face="A",node=1,ground=True):
    return dict(face=face,route="main",node=str(node),tick=str(t),x=str(x),s="4.25",
                height="13.34",crouch="False",grounded=str(ground))


def fake_qa(face="A"):
    return [dict(key=(face,"main",1),ticks=3,p=(1.7,4.25,13.34))]


def fake_site():
    rows = []
    for face in "AB":
        for i in range(1,78):
            row = dict(face=face,id=str(i),result="PASS")
            if i in a.FIXED:
                kind,name,(x,s,h) = a.FIXED[i]
                x *= 1 if face=="A" else -1
                v = .12 if i==51 else .5
                row.update(type=kind,label=name,tx=x,tz=-s,ty=h,
                           startX=x,startY=h-v,startZ=-s,endX=x,endY=h-v,endZ=-s,
                           eyeDifference=v-(.9 if i in (51,52) else 1.5),
                           distance="0",obstacle="")
            rows.append(row)
    return rows


class TestSteps(unittest.TestCase):
    def test_connected(self):
        res = a.bed_check(bed())
        self.assertEqual(res["static"],"CANDIDATE")
        for v in res["rise"]+res["reverse_drop"]:
            self.assertAlmostEqual(v,.32)
        self.assertFalse(res["full_stool_footprint"])
        self.assertAlmostEqual(res["tread"][1]["depth_minus_diameter"],-.015)
        self.assertAlmostEqual(res["lower_margin"],.03)
        self.assertEqual(res["dynamic_return"],"UNMEASURED")

    def test_high(self):
        self.assertIn("step",a.bed_check(bed(top=13.67))["blockers"])

    def test_island(self):
        self.assertIn("non-adjacent",a.bed_check(bed(s=5.90))["blockers"])
        self.assertIn("lateral-footprint",a.bed_check(bed(x=.4))["blockers"])

    def test_bad_landing_and_head(self):
        self.assertIn("no-landing",a.bed_check(bed(s=5.65,depth=.18))["blockers"])
        overhead = box("beam",4.6,.2,1.,14.87,15.)
        self.assertIn("head bed",a.bed_check(bed()+[overhead])["blockers"])

    def test_score_boundary(self):
        self.assertAlmostEqual(a.hide_margin(13.98),0)
        self.assertLess(a.hide_margin(13.9801),0)
        self.assertGreater(a.hide_margin(13.9799),0)

    def test_site(self):
        rows = fake_site()
        result = a.site(rows)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(sum(p["rounding_edge"] for p in result["R01"]),2)
        rows[50]["result"] = "REVIEW"
        self.assertEqual(a.site(rows)["status"],"REVIEW")
        self.assertEqual(a.site(rows)["REVIEW"],[("A",51)])
        self.assertEqual(a.site(None)["status"],"UNMEASURED")
        with self.assertRaises(ValueError):
            a.site(rows+[rows[1]])

    def test_mirror(self):
        rows = [tick(i,-x,"B") for i,x in enumerate([1.63,1.66,1.70],1)]
        got,issues = a.trace(rows,fake_qa("B"))
        self.assertFalse(issues)
        self.assertEqual(got[-1]["p"],(1.7,4.25,13.34))
        for r in rows:
            r["x"] = str(-float(r["x"]))
        self.assertTrue(a.trace(rows,fake_qa("B"))[1])

    def test_observed_not_target(self):
        rows = []
        for f in "AB":
            for name,path in a.ROUTES.items():
                for j,(x,s) in enumerate(path[1:],1):
                    x *= 1 if f=="A" else -1
                    obs = f"({x}  13.035  {-s+.02}) target ({x}  13.000  {-s}) ticks 4"
                    rows.append({"check":name+"_"+str(j),"face":f,"observed":obs,"pass":"1"})
        ends = a.endpoints(rows,a.NEW)
        self.assertEqual(len(ends),60)
        self.assertEqual(ends[30]["p"],(1.6,6.98,13.035))
        with self.assertRaises(ValueError):
            a.endpoints(rows[:-1],a.NEW)

    def test_cut(self):
        mesh = a.Mesh([strip(0,.499),strip(.501,1)])
        run = dict(path=[(.48,7.5),(.52,7.5)],ids=["A/test/1/9"],air=[False])
        g = a.scan_runs(mesh,[run])
        self.assertAlmostEqual(g["first_gap"]["xs"][0],.499)
        self.assertAlmostEqual(g["missing_length"],.002)
        self.assertEqual(a.sample(mesh,(.5,7.5),None)["kind"],"NO_XY")

    def test_fold_does_not_hide_gap(self):
        mesh = a.Mesh([strip(0,.1,13.15),strip(0,.1,13.03),strip(.102,.2,13.15)])
        hit = a.sample(mesh,(.06,7.005),None)
        self.assertEqual(hit["kind"],"LIP_CANDIDATE")
        self.assertEqual(len(hit["layers"]),2)
        self.assertAlmostEqual(mesh.scan([(0,7.005),(.2,7.005)],projection=True)["total_m"],.002)
        self.assertEqual(a.sample(mesh,(.05,7.5),None)["kind"],"OFF_LEVEL")

    def test_missing_tick(self):
        rows,issues = a.trace([tick(1,1.63),tick(3,1.66)],fake_qa())
        self.assertTrue(issues)
        self.assertEqual(a.split_trace(rows)[0],[])

    def test_reset(self):
        rows,_ = a.trace([tick(1,1.63),tick(2,1.66),tick(1,1.63)],fake_qa())
        self.assertEqual(len(a.split_trace(rows)[0][0]["ids"]),1)
        rows[-1].update(key=("A","bed_east",1),tick=3)
        self.assertFalse(a.follow(rows[1],rows[-1]))
        rows[-1].update(key=("A","main",2))
        self.assertFalse(a.follow(rows[1],rows[-1]))

    def test_airborne_and_unsupported(self):
        mesh = a.Mesh([strip(0,2)])
        points = [dict(key=("A","test",1),tick=1,grounded=False,p=(1.,7.5,14.),zone="R01")]
        c = a.point_scan(mesh,points,None)["counts"]
        self.assertEqual((c["air"],c["NO_XY"],c["unexplained_cc"]),(1,0,1))

    def test_adjacent_rim(self):
        p = 1.6,6.33
        z,near = a.real_floor(p,None)
        self.assertEqual(near[1],"bed.outer")
        support,label = a.ball_support(p,z,None)
        self.assertEqual(label,"rim2.5")
        self.assertGreater(13.2432089-z,.06)
        self.assertAlmostEqual(13.2432089-support,.03,delta=.001)

    def test_limits(self):
        self.assertEqual(a.zone((0,16.5,13.)),"R01")
        self.assertEqual(a.zone((0,16.51,13.)),"BEYOND")
        self.assertEqual(a.zone((9,15,13.)),"OUT")
        self.assertEqual(a.door_clip((0,16.49),(0,16.51))[1],(0,16.5))
        r = dict(key=("B","reading",1),p=(0,16.51,13.),zone="BEYOND")
        self.assertTrue(a.overview([r])["unplanned"])
        self.assertLess(a.overview([dict(r,p=(1.40,8.5,13.),zone="R01")])["well_body_margin"],0)

    def test_no_trace_file(self):
        self.assertIsNone(a.trace(None,fake_qa())[0])
        self.assertTrue(a.trace(None,fake_qa())[1])

    def test_malformed(self):
        with self.assertRaises(ValueError):
            a.trace([tick(1,float("nan"))],fake_qa())
        with self.assertRaises(ValueError):
            a.table(b"face,route\nA,main",a.HEADER)


def run():
    a.guard()
    buf = io.StringIO()
    res = unittest.TextTestRunner(stream=buf).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestSteps))
    return dict(synthetic=True,tests=res.testsRun,exit=0 if res.wasSuccessful() else 1,
                failures=len(res.failures),errors=len(res.errors),detail=buf.getvalue())


if __name__=="__main__":
    unittest.main()
