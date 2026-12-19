using UnityEngine;

public sealed partial class RelicBook
{
    public bool Disguised => Active("R11-C");
    public bool Shaded => Active("R01-C") || (Active("R13-C") && !State.masked && !localBack);
    public bool WhiteFlame => Active("R09-A") && (localBack || State.silver > 0);
    public bool Moss => Active("R14-C");
    public bool Lit => Active("R09-A") || Moss;
    public bool Screened => Active("R07-C");
    public bool Smoke => State.smokeRoom == room && State.smoke > 0;
    public bool Masked => Active("R13-C") && State.masked && !localBack;
    public bool TraceHidden => State.cloak > 0;
    public bool AshSight => State.traceRoom == room && State.ash > 0;
    public bool SilentDoor => State.oilRoom == room && State.oil > 0;
    public float MoveScale => (Has("R12-A") ? .88f : 1f) * (Screened ? localBack ? .62f : .78f : 1f);
    public string ToolId => Has(State.tool) ? State.tool : "";
    public bool Inspected => ToolId == "R04-A";
    public bool HasHook => ToolId == "R01-A" || ToolId == "R02-A" || ToolId == "R06-A" ||
        ToolId == "R07-A" || ToolId == "R08-A" || ToolId == "R14-A";
    public bool HasLeverage => ToolId == "R01-A" || ToolId == "R03-A" || ToolId == "R04-A" ||
        ToolId == "R05-A" || ToolId == "R08-A" || ToolId == "R10-A" || ToolId == "R11-A" ||
        ToolId == "R12-A" || ToolId == "R13-A" || ToolId == "R15-A" || (ToolId == "R13-C" && localBack);
    public bool BellWorks => !localBack && Has("R12-C");

    public bool ToggleLamp()
    {
        if (!Has("R09-A")) return Say("还没有油灯。");
        var lamp = Entry("R09-A");
        if (!lamp.active && State.fuel <= 0)
        {
            if (!atLamp) return Say("请到灯龛添油，或用长明灯油壶。");
            State.fuel = 300;
        }
        lamp.active = !lamp.active;
        if (lamp.active) Entry("R14-C").active = false;
        return Commit(lamp.active ? (WhiteFlame ? "油灯燃起了白焰。" : "油灯亮了。") : "熄灭了油灯。");
    }

    // 只改自己这一端的触发状态。监管者负责约三秒踉跄与恢复，不造成伤害。
    public bool TryTrip(Vector3 guard)
    {
        return CheckTrap("R10-C", guard, 1.05f) || CheckTrap("R02-C", guard, .85f);
    }
    bool CheckTrap(string id, Vector3 guard, float radius)
    {
        var e = Entry(id);
        if (e.place != RelicPlace.Placed || !e.armed) return false;
        Vector3 d = guard - Position(id);
        if (Mathf.Abs(d.y) > 1.35f || d.x*d.x + d.z*d.z > radius*radius) return false;
        e.armed = false;
        return Commit(Name(id) + "绊住了追兵。可以回去收取。");
    }

    string Verb(RelicDef d, bool alternate)
    {
        string id = d.Id;
        if (alternate)
        {
            switch (id)
            {
                case "R02-A": return State.water ? "倒水" : "舀水";
                case "R02-C": case "R08-C": return "润滑门轴";
                case "R05-A": case "R12-C": return "掷出";
                case "R09-C": return "混水遮痕";
                case "R10-A": return "叩击";
                case "R13-C": return localBack ? "" : "裹灯";
                case "R09-A": return atLamp ? "灯龛添油" : "";
                default: return "";
            }
        }
        switch (id)
        {
            case "R01-C": return Active(id) ? "解下帐布" : "遮光";
            case "R02-C": return localBack && !State.warmed ? "握暖" : "抹在地上";
            case "R03-C": return "掷出";
            case "R04-C": return "撒入火中";
            case "R05-C": return State.chalk && State.chalkRoom == room ? "擦去记号" : "做记号";
            case "R06-C": return "显出足迹";
            case "R07-C": return Active(id) ? "收帘" : "展开轿帘";
            case "R08-C": return "添油";
            case "R09-A": return Active(id) ? "熄灯" : "点灯";
            case "R09-C": return "扬灰";
            case "R10-C": return "布设绊索";
            case "R11-C": return Active(id) ? "脱下" : "穿上";
            case "R12-C": return "摇铃";
            case "R13-C": if (!localBack) return Active(id) ? "解下" : "蒙口鼻"; break;
            case "R14-C": return Active(id) ? "收起" : "手持磷光";
            case "R15-C": return "抹灯芯";
        }
        return ToolId == id ? "收起工具" : "拿在手中";
    }

    public bool Use(string id, bool alternate = false)
    {
        if (!Has(id) || Definition(id).Evidence) return false;
        var e = Entry(id);
        string verb = Verb(Definition(id), alternate);
        if (verb == "") return false;
        if (id == "R02-C" && localBack && !State.warmed)
        {
            State.warmed = true;
            return Commit("掌心的热意化开了皂角膏。");
        }
        if (alternate)
        {
            switch (id)
            {
                case "R02-A":
                    if (!State.water && room != 1 && room != 12 && room != 13)
                        return Say("在净足所、水闸室或暗渠可以舀水。");
                    State.water = !State.water;
                    return Commit(State.water ? "铜杓里盛了水。" : "倒出了杓里的水。");
                case "R02-C": case "R08-C":
                    State.oil = 45;
                    State.oilRoom = room;
                    State.warmed = false;
                    return Commit("本室门轴已润滑，开门声减轻。");
                case "R05-A": case "R12-C":
                    if (id == "R12-C" && !BellWorks) return Say("反面的铃舌不响。");
                    return Place(id, true, false);
                case "R09-C":
                    if (!(Has("R02-A") && State.water) && !Has("R13-C") && room != 1 && room != 12 && room != 13)
                        return Say("需要水、湿布，或盛了水的铜杓。");
                    if (Has("R02-A")) State.water = false;
                    State.cloak = 40;
                    return Consume(e, "湿灰遮住了脚印与气味。");
                case "R10-A":
                    OnNoise?.Invoke(feet, 10);
                    return Say("铁钎叩在石面上。", true);
                case "R13-C":
                    State.masked = false;
                    e.active = true;
                    return Commit("浸水麻布裹住了灯光。");
                case "R09-A":
                    State.fuel = 300;
                    return Commit("在灯龛添满了灯油。");
            }
        }
        switch (id)
        {
            case "R01-C": case "R07-C": case "R11-C": case "R14-C":
                e.active = !e.active;
                if (e.active && id == "R14-C") Entry("R09-A").active = false;
                return Commit(verb + "　·　" + Name(id));
            case "R02-C": case "R10-C": return Place(id, false, true);
            case "R03-C": return Place(id, true, false);
            case "R04-C":
                if (!NearFire()) return Say("靠近火光，或先点亮油灯。");
                return MakeSmoke(e, 14);
            case "R05-C":
                State.chalk = !State.chalk || State.chalkRoom != room;
                if (State.chalk)
                {
                    State.chalkPoint = Mir(Landing(false));
                    State.chalkRoom = room;
                }
                return Commit(State.chalk ? "石面上留下了一道红痕。" : "擦去了红痕。");
            case "R06-C":
                State.ash = 30;
                State.traceRoom = room;
                return Consume(e, localBack ? "旧日的足迹在灰里浮现。" : "灰里显出了足迹。");
            case "R08-C":
                if (!Has("R09-A")) return Say("要先找到油灯。");
                if (State.fuel >= 600) return Say("油灯已经添满。");
                State.fuel = Mathf.Min(600, State.fuel + 240);
                return Commit("添过油，灯火又能多亮一阵。");
            case "R09-A": return ToggleLamp();
            case "R09-C": return MakeSmoke(e, 8);
            case "R12-C":
                if (!BellWorks) return Say("反面的铃舌不响。");
                OnNoise?.Invoke(feet, 18);
                return Say("供铃响了。", true);
            case "R13-C":
                if (localBack) break;
                e.active = !e.active;
                State.masked = e.active;
                return Commit(e.active ? "用湿布蒙住了口鼻。" : "解下了湿布。");
            case "R15-C":
                if (!Active("R09-A")) return Say("要先点亮油灯。");
                State.silver += 25;
                return Consume(e, "白焰照出银痕，也更容易引来寻神者。");
        }
        State.tool = ToolId == id ? "" : id;
        if (ToolId == "") return Commit("收起了" + Name(id) + "。");
        if (Inspected && Active("R09-A"))
            return Commit(WhiteFlame ? "银针挑起了灯芯里的银粉。" : "灯芯里没有显眼的银粉。");
        return Commit(Name(id) + (HasHook ? "　·　可以钩取远处物件" : "　·　可以撬取缝隙里的物件"));
    }

    bool NearFire()
    {
        if (Active("R09-A") || atLamp) return true;
        if (level.lights == null || room < 0 || room >= level.rooms.Length) return false;
        foreach (var l in level.lights)
        {
            if (l.code != level.rooms[room].code || l.kind == "chand") continue;
            var p = new Vector3(localBack ? -l.x : l.x, l.z, l.y);
            if ((p - (feet + Vector3.up)).sqrMagnitude < 7.84f) return true;
        }
        return false;
    }

    bool Consume(RelicEntry e, string message)
    {
        if (!Definition(e.id).Limited || e.count <= 0) return false;
        if (--e.count == 0)
        {
            PutAway(e);
            e.place = RelicPlace.Spent;
        }
        return Commit(message);
    }

    bool MakeSmoke(RelicEntry e, float seconds)
    {
        State.smokeRoom = room;
        State.smoke = seconds;
        return Consume(e, "烟雾弥漫，双方视距减半。");
    }

    public bool Drop(string id) => Place(id, false, false);
    bool Place(string id, bool thrown, bool trap)
    {
        if (!Has(id) || Definition(id).Evidence || room < 0 || room >= level.rooms.Length) return false;
        var e = Entry(id);
        var p = Landing(thrown);
        PutAway(e);
        e.place = RelicPlace.Placed;
        e.room = room;
        e.point = Mir(p);
        e.armed = trap;
        if (thrown) OnNoise?.Invoke(p, id == "R12-C" ? 18 : id == "R05-A" ? 12 : 10);
        return Commit((thrown ? "掷出" : trap ? "布下" : "放下") + "　" + Name(id) + "　·　可以收回");
    }

    // 避开墙体，向最近可落脚处回退，避免把有限物件丢到下一层或穿过门。
    Vector3 Landing(bool thrown)
    {
        var dir = Vector3.ProjectOnPlane(forward, Vector3.up).normalized;
        var start = feet + Vector3.up * .8f;
        float length = thrown ? 6.5f : .8f;
        if (world != null && Physics.Raycast(start, dir, out var wall, length, ~4, QueryTriggerInteraction.Ignore))
            length = Mathf.Max(0, wall.distance - .25f);
        for (float d = length; d > 0; d -= .32f)
        {
            var p = start + dir * d;
            if (world != null)
            {
                if (!Physics.Raycast(p, Vector3.down, out var hit, 1.65f, ~4, QueryTriggerInteraction.Ignore)
                    || hit.normal.y < .58f) continue;
                p = hit.point;
            }
            else p.y = feet.y;
            if (level.Where(p) == room) return p + Vector3.up * .018f;
        }
        return feet + Vector3.up * .025f;
    }
}
