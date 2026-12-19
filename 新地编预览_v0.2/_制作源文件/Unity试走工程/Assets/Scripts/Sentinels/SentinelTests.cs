using System;
using System.Text;
using UnityEngine;

public sealed partial class SentinelDirector
{
    // 在独立实例上推进真正的状态机；不移动玩家、相机和关卡，不播放测试音效。
    public string SelfTest()
    {
        var lens = new GameObject("监管者验收视口");
        try
        {
            var testCamera = lens.AddComponent<Camera>();
            testCamera.enabled = false;
            using (var test = new SentinelDirector(level,testCamera,false))
                return test.CheckRules(mirrored[3]);
        }
        finally { UnityEngine.Object.Destroy(lens); }
    }

    string CheckRules(bool back)
    {
        var log = new StringBuilder();
        void CheckRule(bool ok, string name)
        {
            if (!ok) throw new InvalidOperationException("监管者验收失败 · " + name);
            log.AppendLine("通过 · " + name);
        }
        CheckRule(Count == 13 && hides.Count == 27 && walk.Count == 89423, "8 守卫、2 寻神者、3 侍祭及 27 藏点、89423 个可达点");
        Vector3 start = Position(1), first = Position(0);
        RoomFlip(3,true);
        CheckRule((Position(1)-Mirror(start,true)).sqrMagnitude < .0001f && Position(0)==first,
            "子环镜像仅改变本室站位");
        Vector3 heading = Forward(1);
        RoomFlip(3,true,true);
        CheckRule(Vector3.Dot(Forward(1),heading) < -.99f, "第五次掉回巡路反向");
        Reset(back);
        bool floor = true;
        foreach (var unit in agents)
        {
            floor &= walk.Ground(unit.P,out _);
            for (int i=0; i<unit.Route.Length; i++)
            {
                var p = unit.Waypoint(i);
                var q = unit.Waypoint(i+1);
                if (!walk.Clear(p,q)) floor &= walk.Build(p,q,unit.Path);
                unit.Path.Clear();
            }
        }
        CheckRule(floor, "巡路首站有地面，所有路段直达或可绕行");
        Agent a = agents[1];
        Vector3 left = At(-3.6f,54,8), right = At(3.6f,54,8);
        bool reach = walk.Build(left,right,a.Path);
        CheckRule(!walk.Clear(left,right) && reach && a.Path.Count > 1, "绕长桌到另一侧，禁止横穿");
        a.Path.Clear();
        Vector3 goal = Mirror(At(3.4f,54,8),back);
        float pathLength = 0;
        for (int i=0;i<450;i++)
        {
            Vector3 before = a.P;
            if (Go(a,goal,a.SurveySpeed,.03f,.44f)) break;
            pathLength += Vector3.Distance(a.P,before);
        }
        CheckRule(pathLength>11 && Vector3.Distance(goal,a.P)<=.45f, "实体绕桌实走，能到达对侧半米内");
        a.Place(back,false);
        CheckRule(Occluded(At(-4,61,9.4f),At(-4,64,9.4f)), "餐厅与授课厅之间的石墙阻断视线");
        CheckRule(Occluded(Mirror(At(12.3f,71.7f,1.4f),back),Mirror(At(12.3f,73.1f,1.4f),back)),
            "晾衣场软布阻断视线但不阻挡行走");
        var f = new SentinelFrame { Feet = a.P + a.Forward, Room=3, Amplitude=1 };
        float baseline = Rate(a,f,1);
        f.Depth=3; f.Hard=true; f.Amplitude=.55f;
        CheckRule(Mathf.Abs(Rate(a,f,1)/baseline - 1.038f)<.001f && Duration(f)==21,
            "D3 察觉增速、55% 环幅及硬解搜索 21 秒");
        f.Depth=0; f.Hard=false; f.Amplitude=1;
        Noise(a.P+Vector3.forward*3.01f,3);
        CheckRule(a.Mode==Phase.Patrol,"3 米外行走不惊动守卫");
        Noise(a.P+Vector3.forward*2.99f,3);
        CheckRule(a.Mode==Phase.Curious && a.Suspicion==0,"脚步引起疑惑，不直接追捕");
        f.Disguise = true;
        for (int i=0; i<29; i++) if (See(a,f,1,.05f))
            throw new InvalidOperationException("粗布衣被提前识破");
        CheckRule(See(a,f,1,.06f),"粗布衣近身 1.5 秒后识破");
        f.Disguise=false; f.Smoke=true;
        var seeker = agents[2];
        Vector3 at = seeker.P;
        seeker.P = Mirror(At(-7.7f,83.2f,8),back);
        seeker.Forward = Vector3.back;
        var smoky = f;
        smoky.Feet = seeker.P + Vector3.back*5;
        CheckRule(See(seeker,smoky,5,.05f) && seeker.Lit,"白灯可穿透烟雾");
        seeker.P = at;
        f.Smoke=false;
        a.Suspicion=99;
        Simulate(a,f,.05f,false);
        for (int i=0; i<23; i++) Simulate(a,f,.05f,false);
        CheckRule(a.Mode==Phase.Recognize && a.Grab==0,"1.2 秒认出演出期间不抓人");
        for (int i=0; i<3 && a.Mode==Phase.Recognize;i++) Simulate(a,f,.05f,false);
        CheckRule(a.Mode==Phase.Chase,"辨认完成后才追捕");
        bool caught = false;
        camera.transform.SetPositionAndRotation(f.Feet+Vector3.up*1.45f,Quaternion.LookRotation(a.Forward));
        for (int i=0;i<16;i++) caught |= Simulate(a,f,.05f,false);
        CheckRule(!caught && a.Grab==0,"屏外持续贴近不计捕获");
        camera.transform.LookAt(a.Eye);
        for (int i=0; i<11; i++) caught |= Simulate(a,f,.05f,false);
        CheckRule(!caught && a.Grab>0,"1.5 米内接触不足 0.6 秒不擒获");
        for (int i=0; i<2; i++) caught |= Simulate(a,f,.05f,false);
        CheckRule(caught,"持续接触触发捕获");
        f.Safe = true;
        for (int i=0; i<305; i++) if (Simulate(a,f,.05f,false))
            throw new InvalidOperationException("灯龛内被抓");
        CheckRule(a.Mode==Phase.Patrol,"灯龛免捕，守候 15 秒后离开");
        Reset(back);
        f.Feet = a.P + a.Forward*.66f;
        f.Safe = false; f.Hidden=true; f.HidePoint=f.Feet;
        Simulate(a,f,.05f,false);
        CheckRule(a.Mode==Phase.Patrol,"未目击且未在搜索时不检查");
        Simulate(a,f,.05f,true);
        CheckRule(a.Mode==Phase.Inspect && !Exposed,"目击入藏后直查");
        for (int i=0;i<20;i++) Simulate(a,f,.05f,false);
        CheckRule(!Exposed,"翻查前摇可提前离开");
        for (int i=0;i<6;i++) Simulate(a,f,.05f,false);
        CheckRule(Exposed && a.Mode==Phase.Recognize, "翻查完成只揭露藏身，不越过认出阶段");
        To(a,Phase.Chase);
        a.LostFor=0;
        f.Hidden=false; f.Feet=level.rooms[0].Start;
        for (int i=0; i<59; i++) Simulate(a,f,.05f,false);
        CheckRule(a.Mode==Phase.Chase, "丢失视线不足 3 秒仍追向最后目击点");
        for (int i=0; i<2; i++) Simulate(a,f,.05f,false);
        CheckRule(a.Mode==Phase.Search && a.CheckCount==2 && a.Remaining>11.9f, "追丢后 D0 搜索 12 秒，仅检查两处");
        To(a,Phase.Chase);
        CheckRule(Stumble(a.P) && a.Stun==3 && !Stumble(a.P), "绊索或皂角仅触发一次，踉跄 3 秒");
        Reset(back);
        Agent caller = agents[10];
        f.Feet = caller.P + caller.Forward*.7f;
        f.Violation=true;
        Simulate(caller,f,.05f,false);
        CheckRule(caller.Mode==Phase.Ring && a.Mode==Phase.Search && a.Summoned && a.Target==f.Feet,
            "侍祭目击失仪后摇铃，调动最近同层守卫调查目击点");
        Reset(back);
        var front = agents[3];
        var rear = agents[4];
        front.P = At(0,95,0);
        rear.P = At(0,94.1f,0);
        front.Forward = rear.Forward = Vector3.back;
        front.Suspicion = rear.Suspicion = 100;
        To(front,Phase.Chase);
        To(rear,Phase.Chase);
        f = new SentinelFrame { Room=7, Feet=At(0,97.1f,0) };
        float nearest = float.MaxValue;
        for (int i=0;i<25;i++)
        {
            Simulate(front,f,.05f,false);
            Simulate(rear,f,.05f,false);
            nearest = Mathf.Min(nearest,Flat(front.P-rear.P).magnitude);
        }
        CheckRule(front.Seen && front.Mode==Phase.Chase && front.P.z < -96,
            "越过本岗门口 4.6 米仍受追捕");
        CheckRule(nearest>=.679f && rear.P.z < -95, "近身同向追捕保持间距，后人不叠进前人");
        f.Feet = At(0,98.3f,0);
        Simulate(front,f,.05f,false);
        CheckRule(front.Mode==Phase.Search && front.Last.z > -98 && front.CheckCount==2,
            "出门超过防区后折回检查本岗藏点");
        for (int i=0;i<80;i++)
        {
            if (i%6==0) Noise(f.Feet,8);
            Simulate(front,f,.05f,false);
        }
        CheckRule(!front.Seen && front.Suspicion<90 && front.Suspicion>80,
            "远去的脚步不会续满目击警戒");
        for (int i=0;i<200;i++) Simulate(front,f,.05f,false);
        CheckRule(front.Mode==Phase.Patrol && front.Suspicion==0,"搜索结束，沿地面回岗");
        return log.ToString();
    }
}
