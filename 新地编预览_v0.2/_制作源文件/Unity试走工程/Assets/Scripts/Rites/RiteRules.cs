using System;
using System.Globalization;
using UnityEngine;

public sealed partial class RiteDirector
{
    // Closed list of observable player actions. Ground, item and NPC state are never changed by a rule.
    enum Rule { Linger, Rush, LookUp, WalkBack, TouchStanding, Loud, HoldLight, Count }
    const int Count = (int)Rule.Count;
    readonly float[] duration = new float[Count], cooldown = new float[Count];
    static readonly float[] times = { 12, 2.4f, 4, 3.2f, 0, 0, 8 };
    static readonly float[] thresholds = { 1, .9f, .8f, .75f };
    static readonly string[] names =
    {
        "铜栅", "浅池", "旧轿", "长桌", "讲案", "跪垫", "下层梯口", "仪轨钟",
        "灶台", "值房", "晾衣绳", "供桌", "闸轮", "木桥", "空棺"
    };
    // Floor coordinates of permanent features, independent of whether the nearby items are still present.
    static readonly Vector3[] features =
    {
        P(0, 8.5f, 13), P(0, 22, 12.4f), P(-5.15f, 31.35f, 13), P(0, 54, 8),
        P(-1.8f, 75.9f, 8), P(3.3f, 88.7f, 8), P(0, 119.9f, 0), P(0, 105.5f, 0),
        P(1.4f, 51.6f, 3.2f), P(-3.4f, 65.6f, 0), P(11.3f, 72.4f, 0), P(0, 28.9f, 0),
        P(-1.3f, 42.2f, -5.5f), P(0, 15.4f, -9), P(5.6f, 52.6f, -5.5f)
    };
    static readonly Rule[] actions = { Rule.Rush, Rule.LookUp, Rule.WalkBack, Rule.TouchStanding, Rule.Loud, Rule.HoldLight };
    int visible;
    Rule hidden;
    Vector3 feature;
    static int Face(int room, bool back) => 2 * room + (back ? 1 : 0);
    static int Bit(Rule r) => 1 << (int)r;
    float Limit(Rule r) => times[(int)r] * thresholds[depth];
    float LoudRadius => 8 * thresholds[depth];

    // A face remembers its own hidden action at all depths. The depth-dependent draw never duplicates it.
    Rule Hidden(int room, bool back)
    {
        int count = room >= 13 ? actions.Length - 1 : actions.Length;
        uint key = unchecked((uint)State.seed + (uint)(room * 17 + (back ? 7 : 0)));
        return actions[(int)(key % count)];
    }

    int Draw(int room, bool back, bool applyRelief = true)
    {
        int face = Face(room, back), key = face * 4 + depth;
        int mask = State.draws[key];
        int count = 0;
        for (int i = 0; i < Count; i++)
            if ((mask & (1 << i)) != 0) count++;
        if ((mask & Bit(Rule.Linger)) == 0 || (mask >> Count) != 0 ||
            (mask & Bit(Hidden(room, back))) != 0 || count != (depth >= 2 ? 3 : 2)) mask = 0;
        if (mask == 0)
        {
            // One room-specific anchor, plus a seeded sample of live, independent actions.
            // Local generator deliberately avoids Unity's global Random state and platform-dependent hashes.
            uint seed = unchecked((uint)(State.seed ^ ((key + 1) * 747796405)));
            var pool = new Rule[actions.Length];
            var secret = Hidden(room, back);
            int n = 0;
            foreach (var rule in actions)
            {
                if (rule == secret) continue;
                // On the first outward journey both portable lights are beyond the upper rooms.
                // The two dark rooms rely on that light. Neither opening room has a loud action.
                bool outward = !back && depth == 0;
                if (rule == Rule.HoldLight && (room >= 13 || (outward && room < 8))) continue;
                if (rule == Rule.Loud && outward && room < 2) continue;
                if (rule == Rule.TouchStanding && outward && room == 0) continue; // First pickups teach basic interaction.
                pool[n++] = rule;
            }
            mask = Bit(Rule.Linger);
            int extra = depth >= 2 ? 2 : 1;
            Rule selected = Rule.Linger;
            for (int i = 0; i < extra; i++)
            {
                seed = unchecked(seed * 1664525u + 1013904223u);
                int which = (int)((seed >> 8) % (uint)n);
                selected = pool[which];
                mask |= Bit(selected);
                pool[which] = pool[--n];
            }
            // The paired room must read differently even when the first random samples coincide.
            if (back && mask == Draw(room, false, false))
                mask = (mask & ~Bit(selected)) | Bit(pool[0]);
            State.draws[key] = mask;
        }
        return applyRelief && State.relieved[face] ? mask & ~Bit(Rule.Linger) : mask;
    }

    string Text(int room, Rule r)
    {
        string time = Limit(r).ToString("0.##", CultureInfo.InvariantCulture) + "秒";
        switch (r)
        {
            case Rule.Linger: return names[room] + "旁勿停满" + time;
            case Rule.Rush: return "忌疾跑满" + time;
            case Rule.LookUp: return "忌仰视满" + time;
            case Rule.WalkBack: return "忌倒行满" + time;
            case Rule.TouchStanding: return "勿站立取物或动机关";
            case Rule.Loud: return "器声勿传" + LoudRadius.ToString("0.#", CultureInfo.InvariantCulture) + "米";
            case Rule.HoldLight: return "忌持灯驻足满" + time;
            default: throw new ArgumentOutOfRangeException(nameof(r));
        }
    }

    public string RulesFor(int room, bool back)
    {
        if (room < 0 || room >= 15) return "";
        int mask = Draw(room, back);
        string text = "";
        for (int i = 0; i < Count; i++)
            if ((mask & (1 << i)) != 0) text += (text == "" ? "" : "\n") + Text(room, (Rule)i);
        return text;
    }

    void RefreshRules()
    {
        visible = Draw(Room, LocalBack);
        hidden = Hidden(Room, LocalBack);
        feature = features[Room];
        if (LocalBack) feature.x = -feature.x;
        Rules = RulesFor(Room, LocalBack);
        if (depth >= 1 && State.known[Face(Room, LocalBack)]) Rules += "\n暗 · " + Text(Room, hidden);
    }

    bool Violates(Rule rule, RiteInput f)
    {
        switch (rule)
        {
            // The tutorial position is beside the bronze grate. Only stepping onto the grate starts its timer.
            case Rule.Linger: return !f.moving && Near(f.position, feature, Room == 0 ? 1.6f : 4);
            case Rule.Rush: return f.moving && f.running;
            case Rule.LookUp: return f.forward.y >= .8f;
            case Rule.WalkBack:
                if (!f.moving || !hasPrevious) return false;
                Vector3 delta = f.position - previous, look = f.forward;
                delta.y = look.y = 0;
                return Vector3.Dot(delta.normalized, look.normalized) < -.7f;
            case Rule.TouchStanding: return f.touched && !f.crouching;
            case Rule.Loud: return f.noise >= LoudRadius;
            case Rule.HoldLight: return f.lit && !f.moving;
            default: return false;
        }
    }

    void Judge(RiteInput f, ref RiteEvent e)
    {
        int face = Face(Room, LocalBack);
        bool unknown = depth >= 1 && !State.known[face];
        int mask = visible | (unknown ? Bit(hidden) : 0);
        int due = 0;
        for (int i = 0; i < Count; i++)
        {
            if ((mask & (1 << i)) == 0) continue;
            var r = (Rule)i;
            cooldown[i] = Mathf.Max(0, cooldown[i] - f.dt);
            if (!Violates(r, f)) duration[i] = 0;
            else
            {
                duration[i] += f.dt;
                if (duration[i] >= Limit(r) - .00001f && cooldown[i] <= .00001f) due |= 1 << i;
            }
        }
        if (due == 0) return;

        // One action can touch a mechanism and make noise in the same frame. Charge it only once.
        // A newly found secret takes priority so that this event never signals the acolyte.
        bool discovered = unknown && (due & Bit(hidden)) != 0;
        Rule broken = hidden;
        for (int i = Count - 1; i >= 0; i--)
        {
            if ((due & (1 << i)) == 0) continue;
            cooldown[i] = 3;
            if (!discovered) broken = (Rule)i;
        }
        // Lingering with a light and lingering beside a landmark count as the same uninterrupted stop.
        if ((due & (Bit(Rule.Linger) | Bit(Rule.HoldLight))) != 0)
            cooldown[(int)Rule.Linger] = cooldown[(int)Rule.HoldLight] = 3;
        Faults++;
        if (discovered)
        {
            State.known[face] = true;
            RefreshRules();
        }
        e.alert = !discovered;
        e.discovered = discovered;
        Highlight = Text(Room, broken);
        highlightTime = 1.5f;
        e.message = (discovered ? "暗规初现 · " : "失仪 · ") + Highlight;
        hold = Progress = 0;
    }
}
