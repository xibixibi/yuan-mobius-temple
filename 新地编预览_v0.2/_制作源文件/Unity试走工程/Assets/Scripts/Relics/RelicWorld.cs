using System;
using System.Collections.Generic;
using UnityEngine;
using Object = UnityEngine.Object;

public sealed partial class RelicBook
{
    GameObject world;
    RelicArt art;
    readonly Transform[] props = new Transform[All.Length], sparks = new Transform[All.Length];
    readonly List<Renderer> hidden = new List<Renderer>();
    Transform cook, chalk, snare, paste, unlitLamp;
    RelicRoomDetail kitchen;
    GameObject tableLight;
    // 足迹只在当前房留下短轨迹。使用香炉灰显现，湿灰遮痕或开闸冲掉。
    readonly Transform[] traces = new Transform[26];
    int traceCursor, lastRoom = -1;
    Vector3 lastFoot;
    bool hasFoot;
    Light mossLight;
    Vector3 Mir(Vector3 p) => mainBack ? new Vector3(-p.x, p.y, p.z) : p;

    // 原地编给的是提示点（常在物件中心或家具内部）。按原地编的厘米尺度将模型底面落在桌、床、台阶上。
    static Vector3 Seat(string id, Vector3 p)
    {
        switch (id)
        {
            case "R01-A": p.x = 1.20f; p.z = -5.64f; break;
            case "R01-B": p.y = 14.29f; p.z = -3.28f; break;
            case "R01-C": p.x = -1.27f; p.y = 14.16f; break;
            case "R02-A": p.y = 13.71f; break;
            case "R02-B": p.y = 13.73f; p.z = -24.5f; break;
            case "R02-C": p.y = 13.49f; p.z = -23.04f; break;
            case "R03-A": p.x = -4.28f; p.z = -31.41f; p.y = 13.018f; break;
            case "R03-B": p.z = -30.29f; p.y = 14.1f; break;
            case "R03-C": p.y = 8.02f; break;
            case "R04-A": p.y = 8.929f; break;
            case "R04-B": p.x = -.16f; p.y = 8.822f; p.z = -54.36f; break;
            case "R04-C": p.y = 8.956f; break;
            case "R05-A": p.y = 9.30f; break;
            case "R05-C": p.x = -2.46f; p.z = -77.81f; p.y = 9.13f; break;
            case "R06-A": p.y = 9.08f; break;
            case "R06-B": p.y = 8.47f; break;
            case "R06-C": p.y = 10.13f; break;
            case "R07-A": p.y = .86f; break;
            case "R07-B": p.y = 1.19f; break;
            case "R07-C": p.y = .68f; p.z = -127.25f; break;
            case "R08-A": p.z = -105.26f; p.y = 1.89f; break;
            case "R08-B": p.y = .842f; break;
            case "R08-C": p.y = .024f; p.z = -94.49f; break;
            case "R09-A": p.y = 4.065f; p.x = 1.45f; p.z = -51.68f; break;
            case "R09-B": p.x = -3.52f; p.y = 4.388f; p.z = -46.58f; break;
            case "R09-C": p.y = 3.22f; break;
            case "R10-A": p.y = .04f; p.z = -66.62f; break;
            case "R10-B": p.y = .768f; break;
            case "R10-C": p.y = 1.32f; break;
            case "R11-C": p.y = 1.63f; p.z = -74.23f; break;
            case "R12-A": p.y = .67f; p.z = -29.44f; break;
            case "R12-B": p.x = -.086f; p.y = .228f; p.z = -31.09f; break;
            case "R12-C": p.x = -.25f; p.y = 1.67f; p.z = -28.89f; break;
            case "R13-A": p.y = -5.475f; break;
            case "R13-B": p.y = -8.228f; p.z = -33.44f; break;
            case "R13-C": p.y = -8.06f; break;
            case "R14-A": p.y = -8.975f; break;
            case "R14-B": p.y = -8.975f; p.x = -6.16f; break;
            case "R14-C": p.y = -9.01f; p.x = 2.21f; break;
            case "R15-A": p.y = -4.59f; break;
            case "R15-B": p = new Vector3(9.42f, -4.38f, -55.96f); break;
            case "R15-C": p.x = -4.11f; p.z = -57.7f; p.y = -4.607f; break;
        }
        return p;
    }

    public Vector3 Position(string id)
    {
        var e = Entry(id);
        if (e == null) return Vector3.zero;
        return Mir(e.place == RelicPlace.Placed || e.place == RelicPlace.Wheel ? e.point : origins[index[id]]);
    }

    public bool CanReach(string id)
    {
        return id != null && index.TryGetValue(id, out int i) && Score(i) >= 0;
    }
    public string FindNearby()
    {
        float best = -1;
        string result = null;
        for (int i = 0; i < entries.Length; ++i)
        {
            float score = Score(i);
            if (score <= best) continue;
            best = score;
            result = entries[i].id;
        }
        return result;
    }

    float Score(int i)
    {
        var e = entries[i];
        if (e.room != room || (e.place != RelicPlace.Original && e.place != RelicPlace.Placed)) return -1;
        Vector3 target = Position(e.id), eye = feet + Vector3.up * EyeHeight;
        Vector3 v = target - eye;
        float planar = v.x * v.x + v.z * v.z;
        float reach = HasHook ? 3.95f : HasLeverage ? 3.0f : 2.38f;
        if (planar > reach * reach || Mathf.Abs(v.y) > (HasHook ? 2.85f : 2.03f)) return -1;
        float aim = Vector3.Dot(v.normalized, forward);
        if (planar > .48f && aim < .10f) return -1;
        // 道具可能夹在床帐或旧轿中。门、围墙和楼板仍阻断视线。
        if (Physics.Raycast(eye, v.normalized, out var hit, Mathf.Max(0, v.magnitude - .20f), ~4, QueryTriggerInteraction.Ignore))
        {
            string name = hit.collider.name;
            if (name.Contains("墙") || name.Contains("门扇") || name.Contains("楼板") || name.Contains("顶拱") ||
                name.Contains("基层") || name.Contains("柱身") || name.Contains("地面")) return -1;
        }
        return 4 + 3 * aim - v.magnitude * .50f;
    }

    public string Prompt(string id)
    {
        var e = Entry(id);
        if (e == null) return "";
        if (!Definition(id).Evidence && BagCount >= Capacity) return "行囊已满　·　" + Name(id);
        if (e.place == RelicPlace.Placed) return "收回　" + Name(id);
        if (id == "R09-A") return "从老厨娘手中接过油灯";
        return (Definition(id).Evidence ? "收进证物夹　" : "拾取　") + Name(id);
    }

    public void BuildWorld(Transform temple = null)
    {
        if (world) return;
        world = new GameObject("行囊与证物 · 主环");
        art = new RelicArt();
        if (temple != null)
        {
            foreach (var renderer in temple.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!renderer.enabled) continue;
                string n = renderer.name;
                if (!n.Contains("老厨娘的油灯") && !n.Contains("厨房_油灯火") &&
                    !n.Contains("石阶间_领用单") && !n.Contains("水闸室_浸水麻布")) continue;
                renderer.enabled = false;
                hidden.Add(renderer);
            }
            foreach (var l in temple.GetComponentsInChildren<Light>(true))
            {
                if (!l.gameObject.activeSelf) continue;
                if ((l.transform.localPosition - new Vector3(1.45f,4.45f,-51.68f)).sqrMagnitude < .002f)
                    tableLight = l.gameObject;
            }
        }
        for (int i = 0; i < entries.Length; i++)
        {
            var d = All[i];
            var item = art.Make(d.Id, world.transform);
            item.name = d.Id + " " + d.Name;
            props[i] = item;
            if (d.Id == "R01-C") item.localRotation = Quaternion.Euler(0, 90, 0);
            if (d.Id == "R07-B") item.localRotation = Quaternion.Euler(0, 60, 0);
            if (d.Id == "R03-B") item.localRotation = Quaternion.Euler(0, 17, 0);
            var spark = art.Spark(d.Kind, item);
            sparks[i] = spark;
            float top = item.GetComponent<MeshFilter>().sharedMesh.bounds.max.y;
            spark.localPosition = Vector3.up * (top + .118f);
        }
        cook = art.Make("厨娘", world.transform);
        cook.localPosition = new Vector3(1.54f, 3.218f, -50.42f);
        cook.localRotation = Quaternion.Euler(0, 187f, 0);
        kitchen = art.Kitchen(cook);
        unlitLamp = art.Make("灯盏", world.transform);
        chalk = art.Make("粉笔迹", world.transform);
        snare = art.Make("绊索", world.transform);
        paste = art.Make("皂角", world.transform);
        mossLight = props[index["R14-C"]].gameObject.AddComponent<Light>();
        mossLight.type = LightType.Point;
        mossLight.shadows = LightShadows.None;
        // 原模型未建出这些架上的置物面。以小木架、立柱和石匣补上支承。
        Stand("R07-A", .86f);
        Stand("R07-B", 1.19f);
        Stand("R11-A", .80f);
        Stand("R11-B", 1);
        Stand("R15-B", 1.12f);
        art.Make("伸板", world.transform).localPosition = origins[index["R09-B"]];
        SyncWorld();
    }

    void Stand(string id, float height)
    {
        var stand = art.Make(id == "R15-B" ? "石匣" : "木架", world.transform);
        stand.localPosition = origins[index[id]] - Vector3.up * height;
        stand.localScale = new Vector3(1, height, 1);
    }

    void SyncWorld()
    {
        if (!world) return;
        world.transform.localScale = new Vector3(mainBack ? -1 : 1, 1, 1);
        if (tableLight) tableLight.SetActive(Entry("R09-A").place == RelicPlace.Original);
        kitchen?.LampOnTable(Entry("R09-A").place == RelicPlace.Original);
        unlitLamp.gameObject.SetActive(IsPlaced("R09-A"));
        unlitLamp.localPosition = Entry("R09-A").point;
        for (int i = 0; i < entries.Length; i++)
        {
            var e = entries[i];
            bool original = e.place == RelicPlace.Original;
            bool visible = original || e.place == RelicPlace.Placed || e.place == RelicPlace.Wheel;
            props[i].gameObject.SetActive(visible);
            if (!visible) continue;
            props[i].localPosition = original ? origins[i] : e.point;
            if (e.id == "R09-A")
                props[i].GetComponent<MeshRenderer>().enabled = original;
            if (e.id == "R13-A")
                props[i].localRotation = e.place == RelicPlace.Wheel ? Quaternion.Euler(0,90,0) : Quaternion.identity;
            sparks[i].gameObject.SetActive(e.place != RelicPlace.Wheel);
        }
        chalk.gameObject.SetActive(State.chalk);
        chalk.localPosition = State.chalkPoint;
        foreach (var item in new[]{ snare, paste })
        {
            var e = Entry(item == snare ? "R10-C" : "R02-C");
            item.gameObject.SetActive(e.armed && e.place == RelicPlace.Placed);
            item.localPosition = e.point;
        }
        mossLight.color = localBack ? new Color(1, .15f, .13f) : new Color(.28f, 1, .90f);
        mossLight.range = localBack ? 1.25f : 2f;
        mossLight.intensity = localBack ? 1.1f : 2.5f;
        art.SetBack(localBack);
    }

    void AnimateWorld()
    {
        if (!world) return;
        float t = Time.time;
        kitchen?.Step(room == 8, feet + Vector3.up * EyeHeight);
        for (int i = 0; i < entries.Length; ++i)
        {
            if (!props[i].gameObject.activeSelf) continue;
            bool show = room == entries[i].room && (Position(entries[i].id) - feet).sqrMagnitude < 115f
                && entries[i].place != RelicPlace.Wheel;
            var s = sparks[i];
            if (s.gameObject.activeSelf != show) s.gameObject.SetActive(show);
            if (!show) continue;
            s.localRotation = Quaternion.Euler(0, t * 34 + i * 38, 0);
            Vector3 toEye = feet + Vector3.up * EyeHeight - s.position;
            float distance = toEye.magnitude;
            s.localScale = Vector3.one * (Mathf.Clamp(.7f + .14f * distance, .83f, 1.74f) + .10f * Mathf.Sin(2.6f * t + i));
            if (distance > 1.4f && s.childCount != 0) s.GetChild(0).rotation = Quaternion.LookRotation(toEye);
        }
    }

    public void Dispose()
    {
        if (world) { world.SetActive(false); Object.Destroy(world); }
        world = null;
        if (tableLight) tableLight.SetActive(true);
        tableLight = null;
        kitchen?.Dispose();
        kitchen = null;
        art?.Dispose();
        art = null;
        foreach (var renderer in hidden) if (renderer) renderer.enabled = true;
        hidden.Clear();
    }

    public void ClearTraces()
    {
        hasFoot = false;
        traceCursor = 0;
        foreach (var stamp in traces) if (stamp) stamp.gameObject.SetActive(false);
    }

    void UpdateTraces(float dt)
    {
        if (!world) return;
        if (lastRoom != room || TraceHidden)
        {
            lastRoom = room;
            ClearTraces();
        }
        if (TraceHidden) return;
        for (int i=0; i<traces.Length; ++i)
        {
            bool reveal = i < traceCursor && AshSight;
            if (traces[i] && reveal != traces[i].gameObject.activeSelf) traces[i].gameObject.SetActive(reveal);
        }
        if (dt <= 0 || (hasFoot && (feet-lastFoot).sqrMagnitude < .24f)) return;
        if (!Physics.Raycast(feet+Vector3.up*.24f, Vector3.down, out var hit, .56f, ~4, QueryTriggerInteraction.Ignore)) return;
        Vector3 direction = Vector3.ProjectOnPlane(hasFoot ? feet-lastFoot : forward,hit.normal).normalized;
        if (direction.sqrMagnitude < .5f) return;
        int slot = traceCursor % traces.Length;
        if (!traces[slot]) traces[slot] = art.Make("足迹",world.transform);
        var step = traces[slot];
        float side = traceCursor%2==0 ? 1 : -1;
        step.localPosition = Mir(hit.point+hit.normal*.015f+Vector3.Cross(hit.normal,direction)*side*.083f);
        step.localRotation = Quaternion.LookRotation(Mir(direction),Mir(hit.normal));
        step.localScale = new Vector3(side,1,1);
        step.gameObject.SetActive(AshSight);
        lastFoot = feet;
        hasFoot = true;
        traceCursor++;
    }
}
