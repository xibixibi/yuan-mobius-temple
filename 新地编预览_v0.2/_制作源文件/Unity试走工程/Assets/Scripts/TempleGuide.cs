using System.Collections.Generic;
using UnityEngine;

// 只给出接下来该朝向的世界位置。导引不控制角色、不碰物理或规则的状态。
// 按原地编折线投影，前瞻一小段弧长；同一井道叠着数层，投影时保留高度。
// 在偏离动线或家具挡住方向时，借用监管者的可达地面网格走回前方的一段。
public sealed class TempleGuide
{
    enum Stop { None, Latch, Lamp, Shoes, Moon }
    sealed class Trail
    {
        readonly List<Vector3> points = new List<Vector3>();
        public readonly Stop End;
        public Trail(Stop end = Stop.None) { End = end; }
        public int Count => points.Count;
        public Vector3 this[int i] => points[i];
        public Trail Via(Vector3 p)
        {
            if (Count == 0 || (points[Count-1]-p).sqrMagnitude > .0001f) points.Add(p);
            return this;
        }
        public Trail Add(Vector3[] source, int first, int last)
        {
            int step = first <= last ? 1 : -1;
            for (int i=first; ; i+=step)
            {
                Via(source[i]);
                if (i == last) return this;
            }
        }
    }

    static Vector3 At(float x, float s, float y) => new Vector3(x,y,-s);
    static readonly Vector3 latch = At(0,118.46f,0), oil = At(1.45f,51.68f,4.065f);
    static readonly Vector3 shoes = At(-.086f,31.09f,.228f), moon = At(0,8.5f,-9);
    readonly LevelD level;
    readonly Trail upper, shortcut, returning, pickLamp, fromKitchen, openLatch, lower, crypt, seekShoes, leaveVault;
    readonly List<Vector3> detour = new List<Vector3>(32);
    readonly bool shared;
    SentinelWalk surface;
    bool? surfaceBack;
    Trail prior;
    Vector3 cachedFrom, cachedPoint;
    bool priorBack, lastSide;
    int priorRoom = -1;
    public bool AtTarget { get; private set; }
    public string TargetName { get; private set; } = "";
    public int Vertical { get; private set; }
    static readonly string[] Names = { "", "门闩", "油灯", "童鞋", "结算灯" };
    int cachedVertical;

    public TempleGuide(LevelD level, SentinelDirector sentinels = null)
    {
        this.level = level;
        surface = sentinels?.WalkSurface;
        shared = surface != null;
        Vector3[] top = level.Path("一圈上层"), low = level.Path("一圈下层");
        Vector3[] under = level.Path("头一回绕路"), branch = level.Path("奉献库支线");
        var stairFoot = At(0,119.65f,0);
        upper = new Trail(Stop.Latch).Add(top,0,top.Length-1).Via(stairFoot);
        shortcut = new Trail().Add(top,0,top.Length-1).Add(low,0,2);
        // 餐厅回程从靠近长楼梯的一头拐向东传菜梯。
        returning = new Trail().Via(stairFoot).Add(top,top.Length-1,19).Add(under,0,8);
        pickLamp = new Trail(Stop.Lamp).Add(under,3,8).Via(At(2.32f,52.65f,3.2f)).Via(At(oil.x,-oil.z,3.2f));
        fromKitchen = new Trail().Add(under,3,under.Length-1).Via(low[27]);
        // 取灯之后只引到中间平台。门闩未开，在竖井走深了也引回中层。
        openLatch = new Trail(Stop.Latch).Add(low,92,2).Via(At(0,117.35f,0));
        lower = new Trail(Stop.Moon).Add(low,1,low.Length-1).Via(moon);
        crypt = new Trail(Stop.Moon).Add(low,93,low.Length-1).Via(moon);
        seekShoes = new Trail(Stop.Shoes).Add(branch,3,6).Via(At(0,31.18f,0));
        leaveVault = new Trail().Via(At(0,31.18f,0)).Add(branch,6,2);
    }

    Trail Select(int room, Vector3 p, bool blocked, bool unlocked, bool lamp, bool foundShoes)
    {
        if (room <= 6)
        {
            if (room >= 3 && blocked && !unlocked) return returning;
            return unlocked ? shortcut : upper;
        }
        if (room == 11) return foundShoes ? leaveVault : seekShoes;
        if (room == 8) return lamp ? fromKitchen : pickLamp;
        if (room == 9 && p.y > .24f) return fromKitchen;
        if (!unlocked && (room == 7 || room == 9 || room == 10)) return openLatch;
        // 已从井道进入墓窖外圈时，接回北侧甬道，避免往井壁里面指。
        if (room == 14 && p.y < -5.1f && Planar2(p,At(0,60.5f,-5.5f)) > 6.25f) return crypt;
        return lower;
    }

    // 在同一侧绕钟或渡渠，走错侧也不要求穿过实体往另一边靠。
    static bool OtherSide(Vector3 p, int room)
    {
        float s = -p.z;
        return room == 3 && s > 48.4f && s < 60.5f && p.x < -1.05f ||
            room == 7 && s > 100f && s < 111f && p.x > .85f ||
            room == 12 && s < 42 && p.x > 2.8f ||
            room == 13 && s > 15.5f && p.x > 1;
    }

    static float Planar2(Vector3 a, Vector3 b)
    {
        float dx = a.x-b.x, dz = a.z-b.z;
        return dx*dx + dz*dz;
    }

    static Vector3 Ahead(Trail route, Vector3 p, out float distance, out float slope)
    {
        int next = 1;
        Vector3 nearest = route[0];
        distance = float.MaxValue;
        for (int i=1; i<route.Count; i++)
        {
            Vector3 a = route[i-1], edge = route[i]-a;
            float t = Mathf.Clamp01(Vector3.Dot(p-a,edge)/edge.sqrMagnitude);
            Vector3 q = a+edge*t;
            float d = (p-q).sqrMagnitude;
            if (d >= distance) continue;
            distance = d;
            nearest = q;
            next = i;
        }
        slope = Along(route,next,nearest,3.5f).y - nearest.y;
        return Along(route,next,nearest,1.04f);
    }

    static Vector3 Along(Trail route, int next, Vector3 nearest, float lead)
    {
        for (int i=next; i<route.Count; i++)
        {
            Vector3 v = route[i]-nearest;
            float len = v.magnitude;
            if (len >= lead) return nearest + v * (lead / len);
            nearest = route[i];
            lead -= len;
        }
        return nearest;
    }

    Vector3 Rejoin(Vector3 from, Vector3 dest, bool back)
    {
        if (!shared)
        {
            if (surface == null) surface = new SentinelWalk(level);
            if (surfaceBack != back)
            {
                surface.Mirror(-1,back);
                surfaceBack = back;
            }
        }
        if (surface.Clear(from,dest)) return dest;
        surface.Build(from,dest,detour);
        if (detour.Count == 0) return dest;
        Vector3 best = detour[detour.Count-1];
        for (int i=detour.Count-1; i>=0; --i)
        {
            Vector3 p = detour[i];
            if (i != detour.Count-1 && !surface.Clear(from,p)) break;
            best = p;
            if (Planar2(p,from) > 1.8f) break;
        }
        return best;
    }

    public Vector3 Next(Vector3 player, int room, bool back, bool blocked, bool unlocked, bool hasLamp, bool hasShoes)
    {
        var local = LevelD.Mirror(player,back);
        var trail = Select(room,local,blocked,unlocked,hasLamp,hasShoes);
        TargetName = Names[(int)trail.End];
        Vertical = 0;
        AtTarget = false;
        switch (trail.End)
        {
            case Stop.Latch:
                AtTarget = Mathf.Abs(local.x)<1.37f && Mathf.Abs(local.y)<.8f && Mathf.Abs(local.z-latch.z)<2.04f;
                if (AtTarget) return latch;
                break;
            case Stop.Lamp:
                AtTarget = Planar2(local,oil)<2.9f && local.y<4.1f;
                if (AtTarget) return LevelD.Mirror(oil,back);
                break;
            case Stop.Shoes:
                AtTarget = Planar2(local,shoes)<2.9f && local.y<.9f;
                if (AtTarget) return LevelD.Mirror(shoes,back);
                break;
            case Stop.Moon:
                AtTarget = room == 13 && Planar2(local,moon)<8.4f;
                if (AtTarget) return moon;
                break;
        }
        bool side = OtherSide(local,room);
        if (trail == prior && room == priorRoom && back == priorBack && lastSide == side &&
            (player-cachedFrom).sqrMagnitude < .0144f && Planar2(player,cachedPoint) > .035f)
        {
            Vertical = cachedVertical;
            return cachedPoint;
        }
        if (side) local.x = -local.x;
        Vector3 target = Ahead(trail,local,out float dist2,out float slope);
        Vector3 world = LevelD.Mirror(target,side^back);
        if (dist2 > 1.55f || dist2 > .16f && Mathf.Abs(world.y-player.y) < .5f &&
            Physics.Linecast(player+Vector3.up*.82f,world+Vector3.up*.82f,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
        {
            world = Rejoin(player,world,back);
            slope = world.y - player.y;
        }
        Vertical = cachedVertical = slope > .72f ? 1 : slope < -.72f ? -1 : 0;
        priorRoom=room;
        priorBack=back;
        lastSide=side;
        prior=trail;
        cachedFrom=player;
        cachedPoint=world;
        return world;
    }
}
