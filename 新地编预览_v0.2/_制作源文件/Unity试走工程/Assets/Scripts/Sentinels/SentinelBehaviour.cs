using UnityEngine;

public sealed partial class SentinelDirector
{
    static float Duration(SentinelFrame f) => 12 + 2*Mathf.Clamp(f.Depth,0,3) + (f.Hard ? 3 : 0);

    // 可越过本岗的门追到外面约五米，随后回查这一侧。上下层重叠时也计入高度。
    // 被侍祭派出的守卫一路调查，在实际遇见玩家的位置接管临时防区。
    bool OnDuty(Agent a, Vector3 p)
    {
        if (a.Stationary || a.Summoned) return true;
        RoomD room = level.rooms[a.Sector];
        float x = Mathf.Max(0,Mathf.Abs(p.x)-room.hx);
        float s = Mathf.Max(0,Mathf.Max(-p.z-room.s1,room.s0+p.z));
        float y = Mathf.Max(0,Mathf.Max(p.y-room.z1,room.z0-p.y));
        return x*x + s*s + y*y <= 5.4f*5.4f;
    }

    void Search(Agent a, Vector3 target, SentinelFrame f, int sector = -1)
    {
        To(a,Phase.Search);
        a.Inspected = a.Direct = false;
        a.Remaining = Duration(f);
        a.Target = target;
        a.CheckCount = a.CheckIndex = 0;
        float first = float.MaxValue, second = float.MaxValue;
        int room = sector >= 0 ? sector : level.Where(target);
        foreach (var h in hides)
        {
            if (level.Where(h.P) != room || Mathf.Abs(h.P.y-target.y) > 2) continue;
            Vector3 p = Mirror(h.P, room >= 0 && mirrored[room]);
            float d = (p-target).sqrMagnitude;
            if (d >= second) continue;
            if (d < first)
            {
                a.Checks[1] = a.Checks[0]; second = first;
                a.Checks[0] = p; first = d;
            }
            else { a.Checks[1] = p; second = d; }
            a.CheckCount = Mathf.Min(2,a.CheckCount+1);
        }
    }

    void Bell(Agent caller, SentinelFrame f)
    {
        caller.Rang = true;
        To(caller,Phase.Ring);
        caller.Last = f.Feet;
        float closest = float.MaxValue;
        Agent guard = null;
        foreach (Agent other in agents)
        {
            if (other.Type != Kind.Guard || other.Mode == Phase.Chase || other.Mode == Phase.Recognize) continue;
            // 不将隔着地板的下层岗当成同一条通路上的最近守卫。
            if (Mathf.Abs(other.P.y-caller.P.y) > 2) continue;
            float d = (other.P-caller.P).sqrMagnitude;
            if (d < closest) { guard = other; closest = d; }
        }
        if (guard != null)
        {
            guard.Summoned = true;
            Search(guard,caller.Last,f);
        }
    }

    void Recognize(Agent a)
    {
        if (a.Summoned)
        {
            int room = level.Where(a.Last);
            a.Sector = room >= 0 ? room : a.Room;
            a.Summoned = false;
        }
        a.Suspicion = 100;
        a.LostFor = 0;
        if (a.Lockout > 0) To(a,Phase.Chase);
        else
        {
            To(a,Phase.Recognize);
            a.Lockout = 15;
        }
    }

    void Check(Agent a, Vector3 point, Vector3 entrance, bool direct)
    {
        To(a,Phase.Inspect);
        a.Hide = point;
        a.Entrance = walk.Stand(entrance);
        a.Direct = direct;
        a.Inspected = false;
    }

    void Inspect(Agent a, SentinelFrame f, float dt)
    {
        // 未目击进入的检查只能走向已排定的两个点，不能追踪藏起来的玩家。
        if (!a.Inspected)
        {
            if (!Go(a,a.Entrance,a.SurveySpeed,dt,.91f)) return;
            a.Inspected = true;
        }
        Face(a,a.Hide,dt);
        a.CheckTime += dt;
        if (a.CheckTime < Recognition) return;
        bool same = f.Hidden && !f.Safe && Flat(f.HidePoint-a.Hide).sqrMagnitude < 1 &&
            Mathf.Abs(f.HidePoint.y-a.Hide.y) < 1.6f;
        if (same && Vector3.Distance(f.Feet,a.P) <= 2.5f &&
            !Occluded(a.Eye,f.Feet + Vector3.up*(f.Crouch ? .87f : 1.37f)))
        {
            Exposed = true;
            a.Last = f.Feet;
            Recognize(a);
        }
        else if (a.Direct) Search(a,a.Hide,f);
        else
        {
            To(a,Phase.Search);
            a.Target = a.P;
            a.Inspected = false;
        }
    }

    static void Face(Agent a, Vector3 point, float dt)
    {
        Vector3 dir = Flat(point - a.P);
        if (dir.sqrMagnitude < .001f) return;
        float yaw = Mathf.Atan2(a.Forward.x,a.Forward.z)*Mathf.Rad2Deg;
        float target = Mathf.Atan2(dir.x,dir.z)*Mathf.Rad2Deg;
        float angle = Mathf.MoveTowardsAngle(yaw,target,(a.Mode == Phase.Patrol ? 158 : 258)*dt)*Mathf.Deg2Rad;
        a.Forward = new Vector3(Mathf.Sin(angle),0,Mathf.Cos(angle));
    }

    Agent Occupant(Agent a, Vector3 next)
    {
        foreach (Agent b in agents)
        {
            if (a==b || Mathf.Abs(next.y-b.P.y)>1.25f) continue;
            float d = Flat(next-b.P).sqrMagnitude;
            if (d < .68f*.68f && d < Flat(a.P-b.P).sqrMagnitude) return b;
        }
        return null;
    }

    bool Go(Agent a, Vector3 target, float speed, float dt, float radius)
    {
        if ((target-a.P).sqrMagnitude <= radius*radius) return true;
        if (!a.HasPath || (a.Goal-target).sqrMagnitude > .36f && a.Replan <= 0)
        {
            a.Replan = .27f;
            a.Goal = target;
            a.Path.Clear();
            if (walk.Clear(a.P,target)) a.Path.Add(target);
            else walk.Build(a.P,target,a.Path);
            a.HasPath = true;
        }
        int i = a.Path.Count - 1;
        while (i >= 0 && Flat(a.Path[i]-a.P).sqrMagnitude < .0049f) a.Path.RemoveAt(i--);
        if (i < 0)
        {
            if ((a.Goal-target).sqrMagnitude > .03f) a.HasPath = false;
            return true;
        }
        Vector3 waypoint = a.Path[i];
        Vector3 dir = Flat(waypoint - a.P);
        float length = dir.magnitude;
        dir /= length;
        Face(a,waypoint,dt);
        if (a.Pause > 0 || Vector3.Dot(a.Forward,dir) < .52f) return false;
        float distance = Mathf.Min(length,speed*dt);
        Vector3 p = a.P + dir*distance;
        Agent other = Occupant(a,p);
        if (other != null)
        {
            // 同向追逐排在前人身后。迎面相遇时各自靠右，让行也需有地面和净空。
            if (a.Mode==Phase.Chase && other.Mode==Phase.Chase &&
                Vector3.Dot(dir,other.Forward)>.1f) return false;
            Vector3 side = Vector3.Cross(Vector3.up,Flat(other.P-a.P)).normalized;
            if (Vector3.Dot(side,dir)<-.1f) side = -side;
            if (Occupant(a,a.P+side*distance)!=null || !walk.Clear(a.P,a.P+side*.28f))
            {
                side = -side;
                if (Occupant(a,a.P+side*distance)!=null || !walk.Clear(a.P,a.P+side*.28f)) return false;
            }
            dir = side;
            p = a.P + dir*distance;
            if (a.Replan<=0) a.HasPath = false;
        }
        if (!walk.Ground(p,out float ground))
        {
            a.Path.Clear();
            return false;
        }
        // 旧走查数据没采门闩；移动前再以实体宽度扫过目前实际碰撞体。
        if (Physics.CapsuleCast(a.P+Vector3.up*.56f,a.P+Vector3.up*1.47f,.215f,dir,
            distance,Mask,QueryTriggerInteraction.Ignore))
        {
            a.Path.Clear();
            return false;
        }
        p.y = Mathf.MoveTowards(a.P.y,ground,Mathf.Max(distance*1.75f,.035f));
        a.P = p;
        a.Step += distance;
        a.Stride = speed;
        return false;
    }

    void Patrol(Agent a, float dt)
    {
        if (a.Stationary)
        {
            Face(a,a.P+Vector3.forward,dt);
            return;
        }
        var target = a.Waypoint(a.Next);
        if (!Go(a,target,a.PatrolSpeed,dt,.077f)) return;
        a.Waypoints++;
        a.HasPath = false;
        a.Next = (a.Next + a.Direction + a.Route.Length) % a.Route.Length;
        if (a.Route.Length == 2 || a.Seeker || a.Route.Length == 4)
            a.Pause = a.Seeker ? .70f : .30f;
    }

    bool Simulate(Agent a, SentinelFrame f, float dt, bool entered)
    {
        a.Time += dt;
        a.HeardFor += dt;
        a.Pause -= dt; a.NoiseHold -= dt; a.Lockout -= dt; a.Replan -= dt;
        a.Stride = 0;
        if (a.Stun > 0)
        {
            a.Stun -= dt;
            a.LostFor += dt;
            if (a.Stun <= 0) Search(a,a.Last,f);
            return false;
        }
        float distance = Vector3.Distance(f.Feet,a.P);
        bool previouslySeen = a.Seen;
        bool visible = See(a,f,distance,dt);
        if (visible && !OnDuty(a,f.Feet) && !f.Hidden)
        {
            if (a.Mode == Phase.Chase || a.Mode == Phase.Recognize)
                Search(a,a.Last,f,a.Sector);
            visible = a.Lit = false;
            a.CloseLook = a.UnderLamp = 0;
        }
        WhiteLight |= a.Lit;
        bool witnessed = entered && !f.Safe && (visible || (previouslySeen &&
            (f.Feet-a.Last).sqrMagnitude < 4));
        a.Seen = visible && !f.Hidden;
        if (a.Seen)
        {
            a.Last = f.Feet;
            a.LostFor = 0;
            a.Suspicion = Mathf.Min(100,a.Suspicion+Rate(a,f,distance)*dt);
        }
        else
        {
            a.LostFor += dt;
            if (a.LostFor >= Lost)
            {
                a.Suspicion = Mathf.Max(0,a.Suspicion-15*dt);
                a.Rang = false;
            }
        }
        if (f.Safe && !a.Stationary && (a.Mode == Phase.Chase || a.Mode == Phase.Recognize))
        {
            To(a,Phase.Refuge);
            a.Target = f.Feet;
        }
        if (witnessed && !a.Stationary)
        {
            Check(a,f.HidePoint,f.Feet,true);
            a.Remaining = Duration(f);
        }
        if (a.Stationary)
        {
            if (a.Seen && !a.Rang && (f.Violation || a.Suspicion >= 100)) Bell(a,f);
            if (a.Mode == Phase.Ring)
            {
                Face(a,a.Last,dt);
                if (a.Time >= 1.5f) { Calm(a); a.Suspicion = 0; }
            }
            else if (a.Mode == Phase.Curious)
            {
                Face(a,a.Seen ? a.Last : a.Target,dt);
                if (a.LostFor >= Lost && a.HeardFor >= Lost || a.Time > 3) Calm(a);
            }
            else Patrol(a,dt);
            return false;
        }
        if (a.Seen && a.Mode != Phase.Chase && a.Mode != Phase.Recognize)
        {
            if (a.Suspicion >= 100 || a.Mode == Phase.Search || a.Mode == Phase.Inspect)
                Recognize(a);
            else if (a.Suspicion >= 35 && a.Mode != Phase.Curious)
            {
                To(a,Phase.Curious);
                a.Pause = a.Seeker ? .87f : .42f;
            }
            if (a.Mode == Phase.Curious) a.Target = f.Feet;
        }
        switch (a.Mode)
        {
            case Phase.Patrol:
                Patrol(a,dt);
                break;
            case Phase.Curious:
                if (a.LostFor >= Lost && a.HeardFor >= Lost) Calm(a);
                else if (a.Seen && (a.Seeker || distance < 2.1f)) Face(a,a.Target,dt);
                else if (Go(a,a.Target,a.SurveySpeed,dt,1.3f)) Face(a,a.Target,dt);
                break;
            case Phase.Recognize:
                Face(a,a.Last,dt);
                if (a.Time >= Recognition) To(a,Phase.Chase);
                break;
            case Phase.Chase:
                if (a.LostFor >= Lost) { Search(a,a.Last,f); break; }
                if (distance > .94f || !a.Seen) Go(a,a.Last,a.RunSpeed,dt,.82f);
                else Face(a,a.Last,dt);
                if (TryTrip != null && TryTrip(a.P)) { Trip(a); break; }
                bool grab = a.Seen && !f.Safe && distance <= 1.5f && InFrame(a) &&
                    !Occluded(a.P+Vector3.up*1.12f,f.Feet+Vector3.up*(f.Crouch ? .65f : 1.1f));
                a.Grab = grab ? a.Grab+dt : 0;
                if (a.Grab >= Contact) return true;
                break;
            case Phase.Search:
                a.Remaining -= dt;
                if (a.Remaining <= 0) { Calm(a); break; }
                if (Go(a,a.Target,a.SurveySpeed,dt,.75f))
                {
                    if (a.CheckIndex < a.CheckCount)
                    {
                        Vector3 p = a.Checks[a.CheckIndex++];
                        Check(a,p,p-Vector3.up*.8f,false);
                    }
                    else
                    {
                        float angle = a.Time*1.7f;
                        Face(a,a.P+new Vector3(Mathf.Sin(angle),0,Mathf.Cos(angle)),dt);
                    }
                }
                break;
            case Phase.Inspect:
                a.Remaining -= dt;
                if (a.Remaining <= 0 && !a.Inspected) Calm(a);
                else Inspect(a,f,dt);
                break;
            case Phase.Refuge:
                Face(a,a.Target,dt);
                if (a.Time >= 15 || !f.Safe) { Calm(a); a.Suspicion = 0; }
                break;
        }
        return false;
    }

    void Report(Agent a, SentinelFrame f)
    {
        float distance = Vector3.Distance(a.P,f.Feet);
        if (a.Mode == Phase.Chase && a.Stun <= 0) Chasing = true;
        if (distance > 20 || f.Safe && a.Mode != Phase.Refuge) return;
        if (!a.Seen && a.Mode == Phase.Patrol && a.Suspicion <= 0 && !a.Lit) return;
        float score = a.Suspicion;
        if (a.Mode == Phase.Chase) score += 230;
        if (a.Mode == Phase.Recognize || a.Mode == Phase.Inspect && a.Inspected) score += 180;
        if (a.Mode == Phase.Ring) score += 135;
        if (a.Mode == Phase.Curious || a.Mode == Phase.Search || a.Mode == Phase.Refuge) score += 40;
        if (a.Lit) score += 20;
        score += (20-distance)*.4f;
        if (score <= priority) return;
        priority = score;
        Threat = a.P;
        Awareness = a.Suspicion;
        Warning = 0;
        if (a.Stun > 0) { Status = "脚步踉跄，趁机离开"; return; }
        switch (a.Mode)
        {
            case Phase.Recognize:
                Warning = Mathf.Clamp01(a.Time / Recognition);
                Status = a.Seeker ? "寻神者提灯确认" : "守卫正在辨认你";
                break;
            case Phase.Chase:
                Warning = Mathf.Clamp01(a.Grab / Contact);
                Status = a.Grab > 0 ? "快挣脱，拉开距离" :
                    a.Seen ? (a.Seeker ? "寻神者追来，找掩体" : "守卫追来，找掩体") : "已断开视线，保持隐蔽";
                break;
            case Phase.Search: Status = "正在搜索，别出声"; break;
            case Phase.Inspect:
                Warning = Mathf.Clamp01(a.CheckTime / Recognition);
                Status = f.Hidden && Flat(a.Hide-f.HidePoint).sqrMagnitude < 1 ?
                    (a.Inspected ? "正在翻查，马上离开" : "正走向你的藏点") : "正在检查藏点";
                break;
            case Phase.Ring: Status = "侍祭摇铃示警"; break;
            case Phase.Refuge: Status = "灯龛外有人守候"; break;
            case Phase.Curious:
                Status = a.Lit ? "白灯照到你了" : a.Seen ? "有人在打量你" : "有人听见了动静";
                break;
            default:
                Status = a.Lit ? "避开白灯" : !a.Seen ? "保持隐蔽" :
                    a.Stationary ? "侍祭正在注视你" : a.Seeker ? "寻神者望向这里" : "进入守卫视线";
                break;
        }
    }

    public bool Tick(float dt, SentinelFrame f)
    {
        if (disposed || dt <= 0) return false;
        bool caught = false;
        ClearHUD();
        // 大帧按不超过 50ms 的步长推进，防止越过薄掩体和陷阱。
        int steps = Mathf.CeilToInt(dt/.05f);
        float step = dt/steps;
        for (int k=0; k<steps && !caught; k++)
        {
            now += step;
            WhiteLight = false;
            bool entering = f.Hidden && !previouslyHidden;
            for (int i=0; i<agents.Length; i++)
            {
                Agent a = agents[i];
                Phase before = a.Mode;
                caught |= Simulate(a,f,step,entering);
                if (art != null && !camera) continue;
                art?.Animate(i,a,before,now,step,(a.P-f.Feet).sqrMagnitude);
            }
            previouslyHidden = f.Hidden;
            f.Violation = false;
        }
        foreach (Agent a in agents) Report(a,f);
        return caught;
    }
}
