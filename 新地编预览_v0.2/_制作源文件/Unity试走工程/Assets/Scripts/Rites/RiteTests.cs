using System;
using UnityEngine;

// The same world-space paths are used by the deterministic tests and physical walk checks.
// Coordinates below use the level author's x, distance south, height convention.
public static class RiteTests
{
    public static readonly int[] Rooms = { 1, 2, 3, 5, 10, 11 };

    public static Vector3[] Approach(int room, bool back)
    {
        Vector3 P(float x, float s, float y) => new Vector3(back ? -x : x, y, -s);
        switch (room)
        {
            case 1: return new[] { P(0, 18, 13), P(-3.55f, 18.3f, 13), P(-3.55f, 23, 13) };
            case 2: return new[] { P(0, 29.6f, 13), P(-3, 30.3f, 13), P(-3.95f, 30.9f, 13) };
            case 3: return new[] { P(0, 46.6f, 8), P(-1.1f, 47.2f, 8), P(-4.2f, 46.9f, 8), P(-5.8f, 46.5f, 8), P(-7.1f, 46.8f, 8), P(-7.1f, 47.28f, 8) };
            case 5: return new[] { P(0, 80.8f, 8), P(-3.4f, 80.6f, 8), P(-8.6f, 82.4f, 8), P(-8.6f, 87, 8) };
            case 10: return new[] { P(0, 73.6f, 0), P(8.8f, 73.6f, 0), P(9.2f, 77, 0), P(11.3f, 75.4f, 0), P(11.3f, 70.5f, 0) };
            case 11: return new[] { P(0, 36.6f, 0), P(-1.2f, 35.5f, 0), P(-4.2f, 35.5f, 0), P(-5, 34.6f, 0), P(-5, 31.2f, 0), P(-4.7f, 30.3f, 0), P(-4.7f, 29.6f, 0) };
            default: throw new ArgumentOutOfRangeException(nameof(room));
        }
    }

    // Walk from the corresponding exit into the next room or onto the canal's through path.
    public static Vector3[] Departure(int room, bool back)
    {
        Vector3 P(float x, float s, float y) => new Vector3(back ? -x : x, y, -s);
        switch (room)
        {
            case 1: return new[] { P(0, 29.6f, 13) };
            case 2: return new[] { P(3.2f, 43.2f, 8), P(1.2f, 44.1f, 8), P(0, 45, 8), P(0, 46.6f, 8) };
            case 3: return new[] { P(-4.2f, 54.55f, 3.2f), P(-2.8f, 54.6f, 3.2f), P(-1, 55.3f, 3.2f), P(-.2f, 56.4f, 3.2f), P(0, 58.1f, 3.2f) };
            case 5: return new[] { P(0, 119.7f, 8) };
            case 10: return new[] { P(8, 68.9f, 0), P(0, 68.9f, 0), P(0, 66.6f, 0) };
            case 11: return new[] { P(-3.4f, 23, -9) };
            default: throw new ArgumentOutOfRangeException(nameof(room));
        }
    }

    static void Check(bool ok, string what)
    {
        if (!ok) throw new InvalidOperationException("仪轨验收失败 · " + what);
    }

    static RiteEvent Walk(RiteDirector rites, Vector3[] path, bool crowbar = true, bool crouch = true)
    {
        var f = new RiteInput { dt = .04f, room = rites.Room, moving = true, crouching = crouch, crowbar = crowbar };
        for (int i = 1; i < path.Length; i++)
        {
            var d = path[i] - path[i - 1];
            int count = Mathf.Max(1, Mathf.CeilToInt(d.magnitude / .08f));
            f.forward = d.normalized;
            for (int j = 0; j <= count; j++)
            {
                f.position = path[i - 1] + d * (j / (float)count);
                var e = rites.Tick(f);
                if (e.action != RiteAction.None) return e;
            }
        }
        return default;
    }

    static RiteEvent Enter(RiteDirector rites, int room, bool back, int depth = 2)
    {
        rites.ResetMain(room, back, depth);
        var e = Walk(rites, Approach(room, back));
        Check(e.action == RiteAction.Enter && rites.InSub && rites.LocalBack != back && rites.Faults == 0,
              "越轨 " + room + " 面 " + back);
        return e;
    }

    static void Solve(LevelD level, int room, bool back, bool reverse)
    {
        var rites = new RiteDirector(level);
        var e = Enter(rites, room, back);
        var lines = rites.RulesFor(room, back).Split('\n').Length;
        Check(rites.SpeedScale == .85f && rites.HoldExtra == .3f && rites.SearchExtra == 3, "硬解代价");
        Check(level.Where(e.target) == room && level.Where(rites.Goal) == room, "地标房间 " + room);
        Check(Walk(rites, new[] { e.target, rites.Goal }, true, false).action == RiteAction.None, "提前退出");
        var f = new RiteInput { dt = .1f, room = room, position = rites.Goal, crouching = rites.Kneel != reverse };
        for (int i = 0; i < 17; i++)
        {
            e = rites.Tick(f);
            if (e.action != RiteAction.None) break;
        }
        Check(e.action == (reverse ? RiteAction.Reverse : RiteAction.Hard), "解法 " + room);
        Check(!rites.InSub && rites.LocalBack == back && rites.Faults == 0 && rites.SpeedScale == 1, "主房恢复");
        Check(rites.RulesFor(room, back).Split('\n').Length == lines - (reverse ? 1 : 0), "减压仅本面");
        Check(rites.RulesFor(room, !back).Split('\n').Length == lines, "减压未串面");
        int dest = room == 11 ? 13 : room == 3 ? 8 : room;
        Check(level.Where(e.target) == dest, "落点 " + room);
        for (int i = 0; i < 30; i++)
            Check(rites.Tick(new RiteInput { room = dest, dt = .1f, position = e.target }).action == RiteAction.None, "出口反复入环");
    }

    static void Routes(LevelD level, bool back)
    {
        // The stock western-aisle path is intentionally a shortcut. All other paths must be safe in both directions.
        foreach (var path in level.paths)
        {
            if (path.name == "西侧廊捷径") continue;
            var p = path.p;
            var points = new Vector3[p.Length / 3];
            for (int i = 0; i < points.Length; i++)
                points[i] = new Vector3(back ? -p[i * 3] : p[i * 3], p[i * 3 + 2], -p[i * 3 + 1]);
            for (int direction = 0; direction < 2; direction++)
            {
                var rites = new RiteDirector(level);
                rites.ResetMain(level.Where(points[0]), back, 3);
                for (int i = 1; i < points.Length; i++)
                {
                    var d = points[i] - points[i - 1];
                    int count = Mathf.Max(1, Mathf.CeilToInt(d.magnitude / .08f));
                    for (int j = 1; j <= count; j++)
                    {
                        var pos = points[i - 1] + d * (j / (float)count);
                        var e = rites.Tick(new RiteInput { dt = .04f, position = pos, forward = d.normalized,
                            moving = true, room = level.Where(pos), crowbar = true, crouching = true });
                        if (e.action != RiteAction.None || rites.Faults != 0)
                            throw new InvalidOperationException("主路误触 " + path.name + " · " + pos.x + ", " + pos.y + ", " + pos.z);
                    }
                }
                Array.Reverse(points);
            }
        }
    }

    static void FaultsAndLight(LevelD level)
    {
        var legacy = new RiteState { known = null, relieved = null, dirt = new[] { 9, -1 }, draws = new[] { -1 } };
        var restored = new RiteDirector(level, legacy);
        Check(restored.Dirt == 4 && legacy.dirt[1] == 0 && legacy.known.Length == 30 &&
              legacy.relieved.Length == 30 && restored.Rules.Split('\n').Length == 2, "读档边界");
        restored.ResetMain(99, true, 50);
        Check(restored.Room == 14 && restored.Rules.Split('\n').Length == 3, "环阶封顶");
        var rites = new RiteDirector(level);
        for (int d = 0; d < 4; d++)
        for (int i = 0; i < 15; i++)
        {
            rites.ResetMain(i, false, d);
            string front = rites.RulesFor(i, false);
            string back = rites.RulesFor(i, true);
            Check(front != back && front.Split('\n').Length == (d < 2 ? 2 : 3), "明规条数和反面重抽");
            rites.ResetMain(i, true, d);
            Check(back == rites.Rules && front == rites.RulesFor(i, false), "同面同阶复现");
            rites.Tick(new RiteInput { room = i, smoke = true, dt = .1f });
            int sight = (rites.Glare ? 1 : 0) + (rites.Dark ? 1 : 0) + (rites.Cat ? 1 : 0);
            Check(sight <= 1 && rites.Smoke && sight + (rites.Echo ? 1 : 0) + (rites.Dizzy ? 1 : 0) <= 1, "灯影槽");
        }
        rites.ResetMain(0, false, 0);
        var f = new RiteInput { dt = .1f, room = 0, forward = Vector3.up, position = new Vector3(1.6f, 13, -7) };
        for (int i = 0; i < 55; i++) rites.Tick(f);
        Check(rites.Faults == 0, "D0 暗规关闭");
        rites.ResetMain(0, false, 1);
        RiteEvent e = default;
        for (int i = 0; i < 36; i++) e = rites.Tick(f);
        Check(rites.Faults == 1 && !e.alert && e.discovered && rites.Highlight.Length > 0, "暗规首犯不报岗");
        for (int i = 0; i < 40; i++) rites.Tick(f);
        Check(rites.Faults == 1 && string.IsNullOrEmpty(rites.Highlight), "暗规只计首次");
        rites.ResetMain(0, false, 3);
        Check(rites.Rules.Contains("暗") && rites.Faults == 0, "暗规跨阶保留");
        rites.ResetMain(0, true, 3);
        Check(!rites.Rules.Contains("暗"), "暗规按面独立");

        var secret = new RiteDirector(level);
        secret.ResetMain(0, false, 1);
        f.position = new Vector3(0, 13, -8.5f);
        f.forward = Vector3.forward;
        for (int i = 0; i < 140; i++) secret.Tick(f);
        Check(secret.Faults == 2, "明规累计两次");
        f.position = new Vector3(1.6f, 13, -7);
        f.forward = Vector3.up;
        for (int i = 0; i < 36; i++) e = secret.Tick(f);
        Check(e.discovered && !e.alert && secret.Locked && secret.Faults == 3, "暗规首犯仍触发第三格");

        // At D0 a stop beside the bronze grate is first penalized at 12 s, then every 3 s.
        rites.ResetMain(0, false, 0);
        f.dt = .25f;
        f.forward = Vector3.forward;
        for (int i = 0; i < 120; i++) rites.Tick(f);
        Check(rites.Faults == 0, "寝殿教学落点不计停留");
        f.position = new Vector3(.6f, 13, -8.5f);
        for (int i = 1; i <= 72; i++)
        {
            e = rites.Tick(f);
            Check(rites.Faults == (i < 48 ? 0 : 1 + (i - 48) / 12) && e.action == RiteAction.None, "失仪频率");
        }
        Check(rites.Locked && e.alert && rites.Highlight.Length > 0, "第三次失仪高亮");
        f.room = 1;
        for (int i = 0; i < 5; i++) Check(rites.Tick(f).action == RiteAction.None, "高亮未满不能提前翻面");
        Check(rites.Tick(f).action == RiteAction.MainFlip && rites.Tick(f).action == RiteAction.None, "只结账一次");
        Enter(rites, 1, false, 0);
        f.position = new Vector3(0, 12.4f, -22);
        for (int i = 0; i < 78; i++) e = rites.Tick(f);
        Check(e.action == RiteAction.Drop && rites.Drops == 1 && rites.InSub && rites.Faults == 0, "子环失仪掉回");
        rites.ResetMain(8, false, 0);
        f.room = 8;
        f.position = new Vector3(0, 3.2f, -56);
        f.wet = true;
        for (int i = 0; i < 26; i++) Check(!rites.Tick(f).cough, "湿布蒙面");
        f.wet = false;
        for (int i = 0; i < 24; i++) e = rites.Tick(f);
        Check(e.cough, "烟呛站立六秒");
        rites.ResetMain(0, true, 0);
        f.room = 0;
        f.white = true;
        rites.Tick(f);
        Check(rites.Cat && rites.Dazzled, "猫眼遇强光");
        rites.Tick(f);
        rites.Tick(f);
        Check(!rites.Dazzled, "猫眼眩目半秒");
    }

    public static string Run(LevelD level)
    {
        FaultsAndLight(level);
        for (int face = 0; face < 2; face++)
        {
            bool back = face > 0;
            Routes(level, back);
            foreach (int room in Rooms)
            {
                Solve(level, room, back, false);
                Solve(level, room, back, true);
            }
            var rites = new RiteDirector(level);
            rites.ResetMain(3, back, 0);
            Check(Walk(rites, Approach(3, back), false).action == RiteAction.None, "无撬棍不越轨");
            rites.ResetMain(2, back, 0);
            Check(Walk(rites, Approach(2, back), true, false).action == RiteAction.None, "取轿牌不越轨");
            Enter(rites, 1, back);
            var amps = new[] { .85f, .70f, .55f, .55f, 1 };
            for (int i = 0; i < amps.Length; i++)
            {
                var e = rites.Capture();
                Check(e.action == RiteAction.Drop && e.fifth == (i == 4), "掉回次数");
                Check(rites.InSub && rites.Faults == 0 && Mathf.Abs(rites.Amplitude - amps[i]) < .001f, "环幅");
            }
            Check(rites.PatrolReversed && rites.LocalBack == back && rites.Dirt == 1 && rites.Drops == 0, "第五次翻面");
            Check(rites.Tick(new RiteInput { dt = .1f, room = 0 }).action == RiteAction.Return, "不能走出子环");
        }
        return "仪轨通过 · 明暗规、失仪、灯影、正反面主路往返、六捷径双解、五次掉回";
    }
}
