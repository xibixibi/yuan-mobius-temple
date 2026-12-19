using UnityEngine;

public sealed partial class RiteDirector
{
    // Source: level_data.SHORT. Author coordinates are canonical (front), with s increasing to the south.
    // Use thin crossing bands, not a radius around the nearest item. The R03 sedan is solid and
    // R04 crates seal the foot of the stair, so the tests are at the reachable upper lips.
    static Vector3 P(float x, float s, float y, bool back = false) => new Vector3(back ? -x : x, y, -s);
    static float CanonicalX(Vector3 p, bool back) => back ? -p.x : p.x;
    static bool Near(Vector3 a, Vector3 b, float radius) => (a - b).sqrMagnitude <= radius * radius;
    bool south, aligned, previousKneel;
    Vector3 entry, exit;
    float hold, exitYaw;
    string route, landmark, instruction, retryHint, missedHint;

    // Sweeping between consecutive samples keeps a sprint across a narrow strip detectable at low fps.
    bool Cross(RiteInput f, float x0, float x1, float s0, float s1, float height)
    {
        if (f.safe || f.hidden || !f.moving || Mathf.Abs(f.position.y - height) > .55f) return false;
        float x = CanonicalX(f.position, mainBack), s = -f.position.z;
        if (x >= x0 && x <= x1 && s >= s0 && s <= s1) return true;
        if (!hasPrevious || (previous - f.position).sqrMagnitude > 4f) return false;
        float px = CanonicalX(previous, mainBack), ps = -previous.z;
        float t = 0, end = 1;
        return Cut(px, x - px, x0, x1, ref t, ref end) && Cut(ps, s - ps, s0, s1, ref t, ref end);
    }

    static bool Cut(float origin, float delta, float lo, float hi, ref float t, ref float end)
    {
        if (Mathf.Abs(delta) < .00001f) return origin >= lo && origin <= hi;
        float a = (lo - origin) / delta, b = (hi - origin) / delta;
        t = Mathf.Max(t, Mathf.Min(a, b));
        end = Mathf.Min(end, Mathf.Max(a, b));
        return t <= end;
    }

    bool Shortcut(RiteInput f, out RiteEvent e)
    {
        Hint = "";
        e = default;
        float x = CanonicalX(f.position, mainBack), s = -f.position.z, y = f.position.y;
        bool crossed;
        switch (Room)
        {
            case 1:
                if (Mathf.Abs(x) > 1.55f && s > 17.5f && s < 26.5f)
                    Hint = "前方干路越轨 · 走池中可避开子环";
                crossed = Cross(f, -5.7f, -1.58f, 21.7f, 22.3f, 13) || Cross(f, 1.58f, 5.7f, 21.7f, 22.3f, 13);
                route = "净足所干路";
                landmark = "涉水";
                break;
            case 2:
                if (x < -1.9f && s < 33 && y > 12)
                    Hint = "旧轿底 · 蹲行钻入会越轨，站立可取物";
                crossed = f.crouching && Cross(f, -6.55f, -3.5f, 30.36f, 31.85f, 13);
                route = "旧轿底";
                landmark = "沿阶而下";
                break;
            case 3:
                if (x < -4.3f && s < 48.8f && y > 7.4f)
                    Hint = f.crowbar ? "封箱传菜梯 · 下梯撬箱会越轨" : "木箱堵梯 · 需杂役院撬棍，可走对侧";
                crossed = f.crowbar && Cross(f, -7.85f, -6.4f, 46.92f, 48.1f, 8);
                route = "封箱传菜梯";
                landmark = "沿长桌";
                break;
            case 5:
                if (x < -5.7f && s < 91) Hint = "侧廊越轨 · 红毯通往祭台";
                crossed = Cross(f, -11.9f, -6.7f, 85.3f, 86.1f, 8);
                route = "圣堂侧廊";
                landmark = "沿红毯";
                break;
            case 10:
                if (x > 7 && s < 77.4f) Hint = "穿过中间的床单会越轨";
                crossed = Cross(f, 7.65f, 15, 72.12f, 72.68f, 0);
                route = "晾衣场";
                landmark = "穿过床单";
                break;
            case 11:
                if (x < -3.4f && s < 33) Hint = "踏上活板会越轨 · 解环后直达暗渠";
                crossed = Cross(f, -5.22f, -4.18f, 29.08f, 30.1f, 0);
                route = "奉献库活板";
                landmark = "沿供桌中道";
                break;
            default: return false;
        }
        if (!crossed) return false;
        south = hasPrevious && Mathf.Abs(f.position.z - previous.z) > .0001f ?
            f.position.z < previous.z : f.forward.z <= 0;
        InSub = true;
        PatrolReversed = false;
        Drops = 0;
        e = ToEntry(RiteAction.Enter, "越轨 · " + route);
        return true;
    }

    void SetWaypoints()
    {
        // Local waypoints mirror together with the room. Exits always belong to the main face.
        // Each landing has a straight walk to the seal, independent of held or previously collected items.
        switch (Room)
        {
            case 1:
                entry = P(0, south ? 18 : 26, 13);
                Goal = P(0, south ? 24 : 20, 12.4f);
                exit = P(0, south ? 26 : 18, 13);
                exitYaw = south ? 180 : 0;
                break;
            case 2:
                entry = P(5.2f, 30.7f, 13, LocalBack);
                Goal = P(5.2f, 42, 8, LocalBack);
                exit = P(3.8f, 42.6f, 8, mainBack);
                exitYaw = mainBack ? 120 : -120;
                break;
            case 3:
                entry = P(3.1f, 50, 8, LocalBack);
                Goal = P(3.1f, 57.4f, 8, LocalBack);
                exit = P(-5.4f, 54.8f, 3.2f, mainBack);
                exitYaw = mainBack ? -90 : 90;
                break;
            case 5:
                entry = P(0, south ? 82 : 98, 8);
                Goal = P(0, south ? 98 : 82, 8);
                exit = P(0, south ? 117 : 80.2f, 8);
                exitYaw = south ? 180 : 0;
                break;
            case 10:
                entry = P(11.3f, south ? 69.4f : 75.6f, 0, LocalBack);
                Goal = P(11.3f, south ? 75.3f : 69.7f, 0, LocalBack);
                exit = P(11.3f, south ? 75.7f : 69.4f, 0, mainBack);
                exitYaw = mainBack ? 90 : -90;
                break;
            case 11:
                entry = P(0, 38.4f, 0);
                Goal = P(0, 32.8f, 0);
                exit = P(-3.8f, 29.2f, -9, mainBack);
                exitYaw = 0;
                break;
        }
    }

    RiteEvent ToEntry(RiteAction action, string message)
    {
        SetWaypoints();
        Visit(Room);
        aligned = false;
        string duty = Kneel ? "蹲下" : "站立", contrary = Kneel ? "站立" : "蹲下";
        instruction = landmark + "至光印停 1.5 秒 · " + duty + "硬解 / " + contrary + "逆解";
        retryHint = "已失仪 · 光印前" + contrary + "逆解 / 回环口停 1.5 秒重试";
        missedHint = "未循正路 · " + contrary + "逆解 / " + landmark + "重走";
        Hint = instruction;
        return new RiteEvent { action = action, message = message, target = entry, yaw = Goal.z < entry.z ? 180 : 0 };
    }

    RiteEvent Resolve(RiteInput f)
    {
        // Hard resolution requires the actual central passage, not merely visiting the far side.
        float t = (f.position.z - entry.z) / (Goal.z - entry.z);
        if (t > .32f && t < .68f && Mathf.Abs(f.position.x - Goal.x) < 1.25f &&
            Mathf.Abs(f.position.y - Mathf.Lerp(entry.y, Goal.y, t)) < 1) aligned = true;
        bool atGoal = Near(f.position, Goal, 1.05f);
        bool retry = Faults > 0 && Near(f.position, entry, 1.05f);
        bool hard = f.crouching == Kneel;
        Hint = Faults > 0 ? retryHint : atGoal && !aligned ? missedHint : instruction;
        if (previousKneel != f.crouching) hold = 0;
        previousKneel = f.crouching;
        if (!f.moving && (retry || (atGoal && (!hard || (aligned && Faults == 0))))) hold += f.dt;
        else hold = 0;
        Progress = Mathf.Clamp01(hold / 1.5f);
        if (hold < 1.5f - .00001f) return default;
        if (retry) return ToEntry(RiteAction.Return, "重行此礼 · 失仪清零");

        int key = Face(Room, mainBack);
        bool relievedBefore = State.relieved[key];
        if (!hard) State.relieved[key] = true;
        InSub = PatrolReversed = false;
        Drops = 0;
        Goal = Vector3.zero;
        Visit(Room);
        string message = hard ? "硬解 · 回主环" : relievedBefore ? "逆解 · 此面已减压" : "逆解 · 此房本面永久免除一条明规";
        if (Room == 3) message += " · 撬开木箱抵达厨房";
        if (Room == 11) message += " · 沿活板落入暗渠";
        return new RiteEvent { action = hard ? RiteAction.Hard : RiteAction.Reverse, message = message, target = exit, yaw = exitYaw };
    }
}
