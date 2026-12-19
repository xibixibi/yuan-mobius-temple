using System;
using System.Collections.Generic;
using UnityEngine;

// 地点互斥，一个 id 只能在一处。位置一律以主环正面保存，子环只影响解读和使用。
public enum RelicPlace { Original, Carried, Stored, Placed, Spent, Wheel }

[Serializable]
public sealed class RelicEntry
{
    public string id;
    public RelicPlace place;
    public bool read, backRead, active, armed;
    public Vector3 point;
    public int room, count;
}

[Serializable]
public sealed class RelicState
{
    public List<RelicEntry> items = new List<RelicEntry>();
    public string tool;
    public bool water, warmed, masked, chalk;
    public Vector3 chalkPoint;
    public int chalkRoom, smokeRoom, traceRoom, oilRoom;
    public float fuel = 300, silver, smoke, ash, cloak, oil;
}

public sealed partial class RelicBook : IDisposable
{
    const int Capacity = 8;
    readonly LevelD level;
    readonly Dictionary<string, int> index = new Dictionary<string, int>(StringComparer.Ordinal);
    readonly Vector3[] origins = new Vector3[All.Length];
    readonly RelicEntry[] entries = new RelicEntry[All.Length];
    Vector3 feet, forward = Vector3.forward;
    int room, suspicion;
    bool mainBack, localBack, atLamp, safe;
    string notice = "";

    public RelicState State { get; }
    public Action OnSave, OnClose;
    public Action<string> OnMessage;
    public Action<int> OnSuspicion;
    public Action<Vector3, float> OnNoise;
    public float EyeHeight = 1.46f;

    public RelicBook(LevelD level, RelicState state = null)
    {
        this.level = level ?? throw new ArgumentNullException(nameof(level));
        State = state ?? new RelicState();
        var previous = State.items;
        State.items = new List<RelicEntry>(All.Length);
        for (int i = 0; i < All.Length; ++i)
        {
            var def = All[i];
            index.Add(def.Id, i);
            var mark = Array.Find(level.marks, m => m.label != null &&
                m.label.StartsWith(def.Id + " ", StringComparison.Ordinal));
            if (mark == null) throw new ArgumentException("缺失道具坐标 " + def.Id);
            origins[i] = Seat(def.Id, mark.P);
            var e = previous?.Find(it => it != null && it.id == def.Id);
            if (e == null)
                e = new RelicEntry { id = def.Id, count = def.Id == "R15-C" ? 2 : 1, room = def.Room };
            if (e.place != RelicPlace.Spent && e.count <= 0) e.count = 1;
            entries[i] = e;
            State.items.Add(e);
        }
    }

    RelicEntry Entry(string id) => id != null && index.TryGetValue(id, out int i) ? entries[i] : null;
    public bool Has(string id) => Entry(id)?.place == RelicPlace.Carried;
    public bool IsRead(string id) => Entry(id)?.read == true;
    public bool IsStored(string id) => Entry(id)?.place == RelicPlace.Stored;
    public bool IsSpent(string id) => Entry(id)?.place == RelicPlace.Spent;
    public bool IsPlaced(string id) => Entry(id)?.place == RelicPlace.Placed;
    public bool Active(string id) => Has(id) && Entry(id).active;
    public int BagCount => Count(RelicPlace.Carried, false);
    public int EvidenceCount => Count(RelicPlace.Carried, true);
    public int StoredCount => Count(RelicPlace.Stored, false);
    public int ReadCount => Count(RelicPlace.Carried, true, true);

    int Count(RelicPlace place, bool evidence, bool read = false)
    {
        int count = 0;
        for (int i = 0; i < entries.Length; ++i)
            if (entries[i].place == place && All[i].Evidence == evidence && (!read || entries[i].read))
                ++count;
        return count;
    }

    public int TruthMask
    {
        get
        {
            int mask = 0;
            for (int i = 0; i < entries.Length; ++i)
                if (entries[i].read) mask |= All[i].Truth;
            return mask;
        }
    }

    public bool CanTrue => TruthMask == 15 && Has("R12-B");
    public string Ending(bool final, bool chooseTrue) => !final ? "A" : chooseTrue && CanTrue ? "True" : "B";
    public string ExtraText
    {
        get
        {
            var names = new List<string>();
            for (int i = 0; i < entries.Length; i++)
                if (All[i].Evidence && All[i].Truth == 0 && entries[i].read) names.Add(All[i].Name);
            return names.Count == 0 ? "" : "记忆册里还留着" + string.Join("、", names) + "。";
        }
    }

    public void Tick(float dt, int room, bool mainBack, bool localBack, Vector3 feet,
        Vector3 forward, bool atLamp, bool safe, int suspicion)
    {
        bool changed = room != this.room || mainBack != this.mainBack || localBack != this.localBack;
        this.room = room;
        this.mainBack = mainBack;
        this.localBack = localBack;
        this.feet = feet;
        this.forward = forward;
        this.atLamp = atLamp;
        this.safe = safe;
        this.suspicion = suspicion;
        if (dt > 0)
        {
            if (Active("R09-A"))
            {
                State.fuel = Mathf.Max(0, State.fuel - dt);
                if (State.fuel <= 0)
                {
                    Entry("R09-A").active = false;
                    Say("油尽了。可到灯龛添油，或用长明灯油壶。");
                }
            }
            State.silver = Mathf.Max(0, State.silver - dt);
            State.smoke = Mathf.Max(0, State.smoke - dt);
            State.ash = Mathf.Max(0, State.ash - dt);
            State.cloak = Mathf.Max(0, State.cloak - dt);
            State.oil = Mathf.Max(0, State.oil - dt);
        }
        if (!localBack) State.warmed = false;
        if (changed) SyncWorld();
        UpdateTraces(dt);
        AnimateWorld();
    }

    bool Say(string message, bool ok = false)
    {
        notice = message;
        OnMessage?.Invoke(message);
        return ok;
    }
    bool Commit(string message)
    {
        SyncWorld();
        Say(message);
        OnSave?.Invoke();
        return true;
    }

    public bool Interact(string id) => CanReach(id) && Pickup(id);

    // 由脚本授予或验收调用。正常世界交互统一走 Interact。
    public bool Pickup(string id)
    {
        var e = Entry(id);
        if (e == null || (e.place != RelicPlace.Original && e.place != RelicPlace.Placed)) return false;
        var d = Definition(id);
        if (!d.Evidence && BagCount >= Capacity) return Say("行囊已满。放下一件物品，或到灯龛寄存。");
        bool fromCook = e.place == RelicPlace.Original && id == "R09-A";
        bool placed = e.place == RelicPlace.Placed;
        e.place = RelicPlace.Carried;
        e.armed = false;
        if (fromCook)
        {
            e.active = true;
            Entry("R14-C").active = false;
            return Commit("老厨娘递来油灯。上一任神位者叫艾莉娅，十七岁。");
        }
        if (d.Evidence) return Commit("收入证物夹　" + d.Name + "　·　安全时可翻阅");
        return Commit((placed ? "收回　" : "拾得　") + d.Name);
    }

    public bool Read(string id)
    {
        var e = Entry(id);
        var d = Definition(id);
        if (d == null || !d.Evidence || !Has(id)) return false;
        if (!safe) return Say("等身边安静下来，再翻阅证物。");
        bool fresh = !e.read;
        bool note = !e.backRead && d.Note.Length > 0 && localBack;
        if (!fresh && !note) return false;
        int before = TruthMask;
        e.read = true;
        if (note) e.backRead = true;
        int increase = fresh ? Mathf.Min(d.Doubt, Mathf.Max(0,100-suspicion)) : 0;
        if (fresh)
        {
            suspicion += increase;
            OnSuspicion?.Invoke(increase);
        }
        var summary = note && !fresh ? "反面附记已归档" : "已收入记忆册";
        if (increase > 0) summary += "　·　疑心 +" + increase;
        if (TruthMask != before) summary += "　·　想起了新的往事";
        return Commit(summary);
    }

    void PutAway(RelicEntry e)
    {
        if (State.tool == e.id) State.tool = "";
        if (e.id == "R13-C") State.masked = false;
        if (e.id == "R02-C") State.warmed = false;
        e.active = false;
        e.armed = false;
    }
    public bool Store(string id)
    {
        if (!atLamp) return Say("只能在灯龛寄存。");
        if (!Has(id) || Definition(id).Evidence) return false;
        var e = Entry(id);
        PutAway(e);
        e.place = RelicPlace.Stored;
        return Commit("已寄存　" + Name(id));
    }
    public bool Withdraw(string id)
    {
        if (!atLamp) return Say("只能在灯龛取回。");
        if (!IsStored(id)) return false;
        if (BagCount >= Capacity) return Say("行囊已满。先寄存一件物品。");
        Entry(id).place = RelicPlace.Carried;
        return Commit("已取回　" + Name(id));
    }

    public bool PinInserted => Entry("R13-A").place == RelicPlace.Wheel;
    public bool InsertPin(Vector3 wheel)
    {
        if (!Has("R13-A")) return Say("轴孔里缺一根插销。");
        var e = Entry("R13-A");
        PutAway(e);
        e.place = RelicPlace.Wheel;
        e.point = Mir(wheel);
        e.room = 12;
        return Commit("闸轮插销已就位。");
    }
    public bool RetrievePin()
    {
        if (!PinInserted) return false;
        if (BagCount >= Capacity) return Say("行囊已满，插销仍在轴孔内。");
        Entry("R13-A").place = RelicPlace.Carried;
        return Commit("取回了闸轮插销。");
    }
}
