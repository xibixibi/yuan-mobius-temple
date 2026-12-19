using System;
using UnityEngine;

// Only lasting consequences are restored. A load starts a new visit at the last shrine.
[Serializable]
public sealed class RiteState
{
    public int seed = 7219;
    public bool[] known = new bool[30], relieved = new bool[30];
    public int[] dirt = new int[15];
    // Slots are (2 * room + back) * 4 + D. Zero means this combination has not yet been drawn.
    public int[] draws = new int[120];

    internal void Normalize()
    {
        Array.Resize(ref known, 30);
        Array.Resize(ref relieved, 30);
        Array.Resize(ref dirt, 15);
        Array.Resize(ref draws, 120);
        for (int i = 0; i < dirt.Length; i++) dirt[i] = Mathf.Clamp(dirt[i], 0, 4);
    }
}

public struct RiteInput
{
    public float dt, noise;       // Raw radius of a voluntary action, never NPC sounds or automatic footsteps.
    public int room;              // Zero-based LevelD room index.
    public Vector3 position, forward;
    public bool moving, running, crouching, hidden, safe;
    public bool lit, white, wet, smoke, touched, crowbar;
}

public enum RiteAction { None, MainFlip, Enter, Drop, Reverse, Hard, Return }

public struct RiteEvent
{
    public RiteAction action;
    public string message;
    public bool alert, cough, fifth, discovered;
    public Vector3 target;
    public float yaw;
}

public sealed partial class RiteDirector
{
    public RiteState State { get; }
    public int Room { get; private set; }
    public int Faults { get; private set; }
    public bool InSub { get; private set; }
    public bool PatrolReversed { get; private set; }
    public bool LocalBack => mainBack ^ (InSub && !PatrolReversed);
    public bool Locked => Faults == 3;
    public int Drops { get; private set; }
    public int Dirt => State.dirt[Room];
    public float Amplitude => Drops == 0 ? 1 : Drops == 1 ? .85f : Drops == 2 ? .70f : .55f;
    public float SpeedScale => InSub ? .85f : 1;
    public float HoldScale => Dizzy ? 1.2f : 1;
    public float HoldExtra => InSub ? .3f : 0;
    public float SearchExtra => InSub ? 3 : 0;
    public float DetectionScale => (.70f + .30f * Amplitude) * (Glare ? (white ? 1.48f : 1.22f) : 1);
    public float Progress { get; private set; }
    public string Hint { get; private set; }
    public string Highlight { get; private set; }
    public string Rules { get; private set; }
    public string Effects { get; private set; }
    public Vector3 Goal { get; private set; }
    public bool Kneel => Room == 1 || Room == 3 || Room == 5;

    readonly LevelD level;
    int depth;
    bool mainBack, hasPrevious, flipIssued;
    Vector3 previous;
    float highlightTime;

    public RiteDirector(LevelD level, RiteState state = null)
    {
        this.level = level ?? throw new ArgumentNullException(nameof(level));
        if (level.rooms == null || level.rooms.Length != 15)
            throw new ArgumentException("仪轨表需要 R01 至 R15 的地编数据。", nameof(level));
        State = state ?? new RiteState();
        State.Normalize();
        ResetMain(0, false, 0);
    }

    public void ResetMain(int room, bool back, int depth)
    {
        this.depth = Mathf.Clamp(depth, 0, 3);
        mainBack = back;
        InSub = PatrolReversed = false;
        Drops = 0;
        Goal = Vector3.zero;
        Visit(Mathf.Clamp(room, 0, 14));
    }

    void Visit(int room)
    {
        Room = room;
        hasPrevious = flipIssued = false;
        Faults = 0;
        highlightTime = Progress = hold = coughTime = dazzleTime = 0;
        white = false;
        Highlight = Hint = "";
        Array.Clear(duration, 0, duration.Length);
        Array.Clear(cooldown, 0, cooldown.Length);
        RefreshRules();
        SetEffects(false);
    }

    public RiteEvent Tick(RiteInput f)
    {
        if (f.dt <= 0 || flipIssued) return default;
        if (highlightTime > 0)
        {
            highlightTime -= f.dt;
            if (highlightTime <= .00001f) Highlight = "";
        }
        // Keep the last infraction legible for the entire 1.5 s, even if the player crossed a room boundary.
        if (Locked)
        {
            if (highlightTime > .00001f) return default;
            return Fail("三盏灯芯已灭");
        }

        if (InSub && f.room != Room) return ToEntry(RiteAction.Return, "子环未解 · 回到环口");
        if (f.room < 0 || f.room >= level.rooms.Length)
        {
            hasPrevious = false;
            return default;
        }
        if (f.room != Room) Visit(f.room);
        var e = new RiteEvent();
        if (!InSub && Shortcut(f, out e)) return e;

        SetEffects(f.smoke);
        DazzleAndCough(f, ref e);
        if (f.safe || f.hidden)
        {
            Array.Clear(duration, 0, duration.Length);
            hold = Progress = 0;
            for (int i = 0; i < cooldown.Length; i++) cooldown[i] = Mathf.Max(0, cooldown[i] - f.dt);
        }
        else
        {
            Judge(f, ref e);
            if (InSub && !Locked && !e.alert && !e.discovered)
            {
                var transition = Resolve(f);
                if (transition.action != RiteAction.None) return transition;
            }
        }
        previous = f.position;
        hasPrevious = true;
        return e;
    }

    public RiteEvent Capture()
    {
        if (Locked || flipIssued) return default;
        return Fail("被擒");
    }

    RiteEvent Fail(string reason)
    {
        if (!InSub)
        {
            flipIssued = true;
            return new RiteEvent { action = RiteAction.MainFlip, message = reason + " · 主环翻面" };
        }
        bool fifth = ++Drops == 5;
        if (fifth)
        {
            PatrolReversed = !PatrolReversed;
            Drops = 0;
            State.dirt[Room] = Mathf.Min(4, Dirt + 1);
        }
        var e = ToEntry(RiteAction.Drop, fifth ? "第五次掉回 · 本室翻面，巡路反向" : reason + " · 掉回环口");
        e.fifth = fifth;
        return e;
    }

    // Lighting is deterministic per room and face. Temporary smoke takes one of the two slots.
    [Flags]
    enum LightRule { None = 0, Glare = 1, Dark = 2, Echo = 4, Dizzy = 8, Cat = 16, Smoke = 32 }
    static readonly LightRule[] frontLights =
    {
        LightRule.None, LightRule.Echo, LightRule.Dizzy, LightRule.Glare, LightRule.Echo,
        LightRule.Glare | LightRule.Echo, LightRule.Dizzy, LightRule.Echo, LightRule.Smoke,
        LightRule.Dizzy, LightRule.None, LightRule.Echo, LightRule.Echo, LightRule.Dark | LightRule.Echo, LightRule.Dark
    };
    static readonly LightRule[] backLights =
    {
        LightRule.Cat, LightRule.Dizzy, LightRule.Echo, LightRule.Cat | LightRule.Echo, LightRule.Dizzy,
        LightRule.Cat | LightRule.Echo, LightRule.Dizzy | LightRule.Glare, LightRule.Glare, LightRule.Smoke | LightRule.Cat,
        LightRule.Dark | LightRule.Echo, LightRule.Glare, LightRule.Cat, LightRule.Dizzy, LightRule.Cat | LightRule.Echo,
        LightRule.Cat | LightRule.Dizzy
    };
    LightRule lights;
    bool white;
    float coughTime, dazzleTime;
    public bool Dark => (lights & LightRule.Dark) != 0;
    public bool Glare => (lights & LightRule.Glare) != 0;
    public bool Echo => (lights & LightRule.Echo) != 0;
    public bool Dizzy => (lights & LightRule.Dizzy) != 0;
    public bool Cat => (lights & LightRule.Cat) != 0;
    public bool Smoke => (lights & LightRule.Smoke) != 0;
    public bool Dazzled => dazzleTime > .00001f;

    void SetEffects(bool smoke)
    {
        var next = (LocalBack ? backLights : frontLights)[Room];
        if (smoke)
        {
            const LightRule vision = LightRule.Dark | LightRule.Cat | LightRule.Glare;
            if ((next & vision) != 0) next &= vision;
            next |= LightRule.Smoke;
        }
        if (lights == next && Effects != null) return;
        lights = next;
        Effects = ((Dark ? "失明 " : Glare ? "眩光 " : Cat ? "猫眼 " : "") +
                   (Echo ? "回响 " : Dizzy ? "眩晕 " : "") + (Smoke ? "烟呛" : "")).TrimEnd();
    }

    void DazzleAndCough(RiteInput f, ref RiteEvent e)
    {
        dazzleTime = Mathf.Max(0, dazzleTime - f.dt);
        if (Cat && f.white && !white) dazzleTime = .5f;
        white = f.white;

        if (!Smoke || f.crouching || f.wet || f.safe) coughTime = 0;
        else
        {
            coughTime += f.dt;
            if (coughTime >= 6 - .00001f)
            {
                coughTime -= 6;
                e.cough = true;
                e.message = "烟呛 · 蹲伏或用湿布蒙面";
            }
        }
    }
}
