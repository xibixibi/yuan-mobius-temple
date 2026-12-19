using System;
using System.Collections.Generic;
using UnityEngine;

// Feet、HidePoint 均为 Unity 世界坐标；Room 从 0 开始，Depth 为 D。
// Violation 只在失仪当帧置位。脚步和交互经 Noise 传入，半径已应用水掩与回响。
public struct SentinelFrame
{
    public Vector3 Feet, HidePoint;
    public int Room, Depth;
    public float Amplitude;
    public bool Crouch, Running, Safe, Hidden, Disguise, Ritual, Violation;
    public bool Smoke, Dark, Glare, Lamp, WhiteFlame, Shaded, Veil, Hard;
}

// 纯显式时间步。没有 Update、随机数、全局单例和自动注册的事件。
public sealed partial class SentinelDirector : IDisposable
{
    enum Kind { Guard, Seeker, Acolyte }
    enum Phase { Patrol, Curious, Recognize, Chase, Search, Inspect, Ring, Refuge }
    static readonly string[] Roles = { "守卫", "寻神者", "侍祭" };
    static readonly string[] States = { "巡逻", "疑惑", "认出", "追捕", "搜索", "翻查", "摇铃", "守候" };
    const float Recognition = 1.2f, Contact = .6f, Lost = 3f;
    const int Mask = Physics.DefaultRaycastLayers;
    readonly LevelD level;
    readonly Camera camera;
    readonly SentinelWalk walk;
    internal SentinelWalk WalkSurface => walk;
    readonly SentinelPresentation art;
    readonly bool[] mirrored;
    readonly Agent[] agents;
    readonly List<MarkD> hides = new List<MarkD>();
    bool previouslyHidden, disposed;
    float now, priority;
    float volume = .7f;
    bool audioPaused;
    public void SetAudio(float value, bool paused)
    {
        float amount = Mathf.Clamp01(value);
        if (disposed || (Mathf.Approximately(volume,amount) && paused==audioPaused)) return;
        volume = amount;
        audioPaused = paused;
        art?.SetAudio(volume,paused);
    }
    public Func<Vector3,bool> TryTrip;
    public int Count => agents.Length;
    public Vector3 Position(int index) => agents[index].P;
    public Vector3 Forward(int index) => agents[index].Forward;
    public string Role(int index) => Roles[(int)agents[index].Type];
    public string State(int index) => agents[index].Stun > 0 ? "踉跄" : States[(int)agents[index].Mode];
    public float Awareness { get; private set; }
    public float Warning { get; private set; }
    public bool Chasing { get; private set; }
    public bool WhiteLight { get; private set; }
    public bool Exposed { get; private set; }
    public string Status { get; private set; } = "";
    public Vector3 Threat { get; private set; }

    sealed class Agent
    {
        public readonly Kind Type;
        public readonly int Room;
        public readonly Vector3[] Route;
        public readonly float Fraction;
        public readonly List<Vector3> Path = new List<Vector3>(32);
        public readonly Vector3[] Checks = new Vector3[2];
        public readonly string Name;
        public readonly float Range, Reach, Cos, Ear, PatrolSpeed, SurveySpeed, RunSpeed;
        public int Direction, Next, CheckCount, CheckIndex, Sector;
        public Phase Mode;
        public Vector3 P, Forward, Target, Last, Goal, Hide, Entrance;
        public bool Back, Seen, Lit, Direct, Inspected, Rang, HasPath, Summoned;
        public float Suspicion, LostFor, Time, Remaining, Pause, CloseLook, UnderLamp;
        public float Lockout, Grab, Stun, Replan, Step, Stride, Look, NoiseHold, CheckTime, HeardFor;
        public int Waypoints;
        public bool Seeker => Type == Kind.Seeker;
        public bool Stationary => Type == Kind.Acolyte;
        public Vector3 Eye => P + Vector3.up * (Seeker ? 1.79f : Stationary ? 1.44f : 1.59f);
        public Vector3 Waypoint(int i) => Mirror(Route[(i+Route.Length)%Route.Length],Back);

        public Agent(Kind kind, int room, float fraction, params Vector3[] route)
        {
            Type = kind; Room = room; Fraction = fraction; Route = route;
            Name = Roles[(int)kind];
            Range = Seeker ? 8 : Stationary ? 6 : 7;
            Reach = Seeker ? 1.5f : Stationary ? 1.8f : 2;
            Cos = Mathf.Cos((Seeker ? 35 : Stationary ? 60 : 30) * Mathf.Deg2Rad);
            Ear = Seeker ? 1.2f : Stationary ? .8f : 1;
            PatrolSpeed = Seeker ? 1.9f : 1.8f;
            SurveySpeed = Seeker ? 2.7f : 2.4f;
            RunSpeed = Seeker ? 3.8f : 3.5f;
        }

        public void Place(bool back, bool reverse)
        {
            Back = back;
            Direction = reverse ? -1 : 1;
            Mode = Phase.Patrol;
            Sector = Room;
            Summoned = false;
            HeardFor = Lost;
            Path.Clear();
            HasPath = Seen = Lit = Direct = Inspected = Rang = false;
            Suspicion = LostFor = Time = Remaining = Pause = CloseLook = UnderLamp = Lockout = Grab = 0;
            Stun = Replan = Step = Stride = Look = NoiseHold = CheckTime = 0;
            CheckCount = CheckIndex = Next = Waypoints = 0;
            P = Waypoint(0); Forward = Vector3.forward;
            if (Stationary) return;
            int edges = Route.Length == 2 ? 1 : Route.Length;
            float total = 0;
            for (int i=0; i<edges; i++) total += Vector3.Distance(Waypoint(i),Waypoint(i+1));
            float left = total * Fraction;
            for (int i=0; i<edges; i++)
            {
                Vector3 a = Waypoint(i), b = Waypoint(i+1);
                float length = Vector3.Distance(a,b);
                if (left > length && i+1 < edges) { left -= length; continue; }
                P = Vector3.Lerp(a,b,left/length);
                Forward = Flat(b-a).normalized * Direction;
                Next = (reverse ? i : i+1) % Route.Length;
                break;
            }
        }
    }

    static Vector3 Flat(Vector3 v) { v.y = 0; return v; }
    static Vector3 Mirror(Vector3 p, bool back) { if (back) p.x = -p.x; return p; }
    static Vector3 At(float x, float s, float height) => new Vector3(x,height,-s);
    static Vector3[] Ring(float s, float y, float radius)
    {
        var route = new Vector3[24];
        for (int i=0; i<route.Length; i++)
        {
            float a = i * 15 * Mathf.Deg2Rad;
            float r = y < 0 && i == 11 ? 4.12f : radius; // 墓窖北侧，绕开石棺
            route[i] = At(Mathf.Sin(a)*r,s + Mathf.Cos(a)*r,y);
        }
        return route;
    }

    public SentinelDirector(LevelD level, Camera camera, bool visuals = true)
    {
        this.level = level;
        this.camera = camera;
        walk = new SentinelWalk(level);
        mirrored = new bool[level.rooms.Length];
        foreach (var m in level.marks) if (m.kind == "藏点") hides.Add(m);
        // level_data.py / PATROL、POSTS。R03 中庭两侧各收 40cm，R12 沿货架外沿折返。
        var hall = Ring(105.5f,0,9.4f);
        agents = new[]
        {
            new Agent(Kind.Guard,2,.62f, At(2.8f,34.6f,8),At(2.8f,42.4f,8),At(-2.8f,42.4f,8),At(-2.8f,34.6f,8)),
            new Agent(Kind.Guard,3,.30f, At(-4.6f,48.4f,8),At(-4.6f,60,8)),
            new Agent(Kind.Seeker,5,.356f, At(-7.7f,83.2f,8),At(-7.7f,93.5f,8),At(7.7f,93.5f,8),At(7.7f,83.2f,8)),
            new Agent(Kind.Guard,10,.90f, At(-8.4f,73.4f,0),At(12.6f,73.4f,0)),
            new Agent(Kind.Guard,10,.12f, At(4.8f,81.6f,0),At(4.8f,90.2f,0),At(-4.8f,90.2f,0),At(-4.8f,81.6f,0)),
            new Agent(Kind.Guard,7,.16f,hall), new Agent(Kind.Guard,7,.66f,hall),
            new Agent(Kind.Guard,11,.12f, At(1,37.6f,0),At(1,35.5f,0),At(5,35.5f,0),At(5,39.2f,0),At(5,35.5f,0),At(1,35.5f,0)),
            new Agent(Kind.Seeker,13,.78f, At(3.9f,16.6f,-9),At(3.9f,30,-9)),
            new Agent(Kind.Guard,14,.36f,Ring(60.5f,-5.5f,4.9f)),
            new Agent(Kind.Acolyte,3,0,At(5,60.3f,8)),
            new Agent(Kind.Acolyte,5,0,At(3.6f,106.4f,8)),
            new Agent(Kind.Acolyte,5,0,At(-3.6f,106.4f,8))
        };
        if (visuals)
        {
            art = new SentinelPresentation(agents);
            art.SetAudio(volume,false);
        }
        Reset(false);
    }

    void ClearHUD()
    {
        Awareness = Warning = priority = 0;
        Chasing = WhiteLight = Exposed = false;
        Status = "";
        Threat = Vector3.zero;
    }

    public void Reset(bool back)
    {
        now = 0;
        previouslyHidden = false;
        ClearHUD();
        walk.Mirror(-1,back);
        for (int i=0; i<mirrored.Length; i++) mirrored[i] = back;
        for (int i=0; i<agents.Length; i++) Place(i,back,false);
    }

    public void RoomFlip(int room, bool back, bool reverse = false)
    {
        if ((uint)room >= mirrored.Length) return;
        bool moved = mirrored[room] != back;
        previouslyHidden = false;
        ClearHUD();
        walk.Mirror(room,back);
        mirrored[room] = back;
        for (int i=0; i<agents.Length; i++)
        {
            Agent a = agents[i];
            if (a.Room == room) Place(i,back,reverse);
            else if (level.Where(a.P) == room)
            {
                // 追进这间房的外岗也跟随此处地面镜像，随后沿地面走回原岗。
                if (moved) { a.P = Mirror(a.P,true); a.Forward = Mirror(a.Forward,true); }
                Calm(a); a.Suspicion = a.Stun = a.Lockout = 0;
            }
            else a.HasPath = false;
        }
    }

    void Place(int index, bool back, bool reverse)
    {
        Agent a = agents[index];
        a.Place(back,reverse);
        art?.Place(index,a);
    }

    public void Dispose()
    {
        if (disposed) return;
        disposed = true;
        TryTrip = null;
        art?.Dispose();
    }

    static void To(Agent a, Phase mode)
    {
        a.Mode = mode;
        a.Time = a.Grab = a.CheckTime = a.Pause = 0;
        a.HasPath = false;
        a.Path.Clear();
    }

    static void Calm(Agent a)
    {
        To(a,Phase.Patrol);
        a.Sector = a.Room;
        a.Summoned = false;
        a.HeardFor = Lost;
        a.Direct = a.Inspected = false;
        a.CheckCount = 0;
        a.Remaining = 0;
        if (a.Stationary) return;
        float best = float.MaxValue;
        for (int i=0; i<a.Route.Length; i++)
        {
            float d = (a.Waypoint(i) - a.P).sqrMagnitude;
            if (d < best) { a.Next = i; best = d; }
        }
    }

    public void Noise(Vector3 source, float radius)
    {
        if (radius <= 0) return;
        foreach (Agent a in agents)
        {
            if (a.Stun > 0 || a.Mode != Phase.Patrol && a.Mode != Phase.Curious && a.Mode != Phase.Search) continue;
            float r = radius * a.Ear;
            if ((a.P-source).sqrMagnitude > r*r) continue;
            if (!OnDuty(a,source)) continue;
            if (Mathf.Abs(a.P.y-source.y) > 2 && Occluded(a.Eye,source+Vector3.up*.8f)) continue;
            if (a.NoiseHold > 0 && radius < 10 || a.Seen && a.Suspicion >= 35) continue;
            if (a.Mode == Phase.Search && radius < 8) continue;
            if (a.Mode == Phase.Patrol)
            {
                To(a,Phase.Curious);
                a.Pause = a.Seeker ? .72f : .38f;
            }
            a.Target = source;
            a.HeardFor = 0;
            if (radius >= 10) a.NoiseHold = 1.65f;
        }
    }

    public bool Stumble(Vector3 point, float radius = 1)
    {
        foreach (Agent a in agents)
        {
            if (a.Stun > 0 || a.Mode != Phase.Chase || Vector3.Distance(point,a.P) > radius) continue;
            if (Occluded(a.P+Vector3.up*.55f,point+Vector3.up*.55f)) continue;
            Trip(a);
            return true;
        }
        return false;
    }

    static void Trip(Agent a)
    {
        a.Stun = 3;
        a.Grab = 0;
        a.Seen = false;
    }

    // 地编刻意没有给软布加碰撞体。只在视线段跨过布幅时遮断，保留布与布之间的空隙。
    // 对应 rooms_down.py 的杂役院晾衣场，正面坐标 (s, x0, x1)。
    static readonly Vector3[] Sheets = {
        new Vector3(70.2f,7.7f,9.42f),new Vector3(70.2f,9.86f,11.8f),new Vector3(70.2f,12.2f,14.12f),
        new Vector3(72.4f,8,9.26f),new Vector3(72.4f,9.71f,11.08f),new Vector3(72.4f,11.25f,12.5f),
        new Vector3(72.4f,13.05f,14.95f),new Vector3(74.6f,8.3f,9.7f),new Vector3(74.6f,10.21f,11.68f),
        new Vector3(74.6f,11.83f,13.31f)
    };

    bool Occluded(Vector3 from, Vector3 to)
    {
        if (Physics.Linecast(from,to,Mask,QueryTriggerInteraction.Ignore)) return true;
        if (from.y > 0 && from.y < 3 && Mathf.Abs(to.z-from.z) > .001f)
        {
            foreach (Vector3 sheet in Sheets)
            {
                float t = (-sheet.x-from.z)/(to.z-from.z);
                if (t <= 0 || t >= 1) continue;
                Vector3 p = Mirror(Vector3.Lerp(from,to,t),mirrored[10]);
                if (p.x > sheet.y && p.x < sheet.z && p.y > .54f && p.y < 2.36f) return true;
            }
        }
        if (from.y > 8 && from.y < 10.8f && Mathf.Abs(to.x-from.x) > .001f)
        {
            float sign = mirrored[5] ? -1 : 1;
            for (int i=0; i<3; i++)
            {
                float x = sign * (i == 1 ? 10.78f : -10.78f);
                float t = (x-from.x)/(to.x-from.x);
                if (t <= 0 || t >= 1) continue;
                var p = Vector3.Lerp(from,to,t);
                if (Mathf.Abs(p.z + 92 + i*6.5f) < 1.10f && p.y > 8.28f && p.y < 10.28f) return true;
            }
        }
        return false;
    }

    bool InFrame(Agent a)
    {
        if (!camera) return false;
        for (int i=0; i<3; i++)
        {
            Vector3 part = a.P + Vector3.up * (.58f + i*.5f);
            var v = camera.WorldToViewportPoint(part);
            if (v.z > camera.nearClipPlane && v.x > 0 && v.x < 1 && v.y > 0 && v.y < 1 &&
                !Occluded(camera.transform.position,part)) return true;
        }
        return false;
    }

    // 光照只改变发现速度或普通视距，不绕过实体；捕获还会额外检查胸口连线。
    bool See(Agent a, SentinelFrame f, float distance, float dt)
    {
        a.Lit = false;
        bool near = distance <= a.Reach;
        bool sight = !f.Safe && distance <= 12 && Mathf.Abs(a.P.y-f.Feet.y) < 2.6f;
        float dot = sight ? Vector3.Dot(a.Forward,Flat(f.Feet-a.P).normalized) : -1;
        float range = a.Range * (f.Dark ? .5f : 1) * (f.Smoke ? .5f : 1);
        bool beam = a.Seeker && dot >= .9659258f;
        bool violation = a.Stationary && f.Violation && distance <= 8;
        bool visible = sight && (near || beam || violation || (dot >= a.Cos && distance <= range)) &&
            (!f.Veil || near) && !Occluded(a.Eye,f.Feet+Vector3.up*(f.Crouch ? .83f : 1.38f));
        a.Lit = visible && beam && !f.Hidden;
        a.CloseLook = visible && near ? a.CloseLook+dt : 0;
        a.UnderLamp = a.Lit ? a.UnderLamp+dt : 0;
        if (!visible) return false;
        if (f.Disguise && !f.Running && !f.Violation && !f.Ritual && a.Mode != Phase.Chase && a.Mode != Phase.Recognize)
        {
            if (a.Seeker && beam && a.UnderLamp < 1.2f) return false;
            if (!a.Seeker && a.CloseLook < 1.5f) return false;
        }
        return true;
    }

    static float Rate(Agent a, SentinelFrame f, float distance)
    {
        float depth = f.Depth <= 0 ? 1 : f.Depth == 1 ? 1.10f : f.Depth == 2 ? 1.15f : 1.20f;
        float amplitude = f.Amplitude <= 0 ? 1 : .7f + .3f * Mathf.Clamp(f.Amplitude,.55f,1);
        float baseRate = a.Lit ? 40 : distance <= a.Reach ? 39 : 24;
        float motion = f.Running ? 1.58f : f.Crouch ? .50f : 1;
        float light = f.Shaded ? .78f : f.Lamp ? 1.20f : 1;
        if (a.Seeker && f.WhiteFlame) light *= 1.65f;
        if (f.Glare) light *= a.Lit ? 1.48f : 1.22f;
        return baseRate * motion * light * depth * amplitude;
    }
}
