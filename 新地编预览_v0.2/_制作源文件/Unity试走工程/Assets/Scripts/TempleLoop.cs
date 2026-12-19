using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

// 所有镜像从模型的原始变换求出。读档、子环退出及多次翻面不会累积旋转误差。
public sealed class TempleLoop : MonoBehaviour
{
    public TextAsset data;
    public Transform temple, marks;
    public bool back;
    public int lap = 1;
    public bool unlocked;
    [HideInInspector] public bool showAll; // v0.2 场景含有这个序列化字段。
    [NonSerialized] public LevelD L;

    sealed class Chamber
    {
        public Transform contents;
        public Transform sign;
        public Vector3 signPosition;
        public Quaternion signRotation;
        public Renderer[] renderers;
        public int[] neighbours;
        public bool mirrored;
        public bool lit;
        public readonly List<Glow> lights = new List<Glow>();
    }

    sealed class Glow
    {
        public Light lamp;
        public Color normal;
        public float intensity;
        public float phase;
        public bool flicker;
    }

    readonly List<Transform> leaves = new List<Transform>();
    readonly List<GameObject> bolts = new List<GameObject>();
    readonly List<Renderer> outflow = new List<Renderer>();
    readonly Color moon = new Color(.58f, .72f, 1);
    Chamber[] rooms;
    Transform wheel;
    float opening;
    float wheelAngle;
    int current = -1;
    float luminance = 1;
    bool blind;
    bool cold;
    public int LeafCount => leaves.Count;
    public float Opening => opening;
    public bool IsBack(int index) => rooms[index].mirrored;
    public Vector3 Mir(Vector3 p) => LevelD.Mirror(p, back);
    public Transform Sign(int index) => rooms[index].sign;
    public Transform Contents(int index) => rooms[index].contents;
    public static readonly Vector3 WheelCenter = new Vector3(0, -3.95f, -41.55f);

    void Awake() => Init();

    public void Init()
    {
        if (L != null) return;
        L = LevelD.Load(data);
        rooms = new Chamber[L.rooms.Length];
        if (marks) marks.gameObject.SetActive(false);
        foreach (Transform root in temple)
        {
            string code = root.name.Substring(0, 3);
            int index = Array.FindIndex(L.rooms, r => r.code == code);
            if (index < 0) continue;
            var room = rooms[index] = new Chamber();
            var definition = L.rooms[index];
            room.neighbours = definition.adj.Split(' ').Select(name => Array.FindIndex(L.rooms, r => r.code == name)).ToArray();
            foreach (Transform child in root)
            {
                if (child.name.Contains("内容")) room.contents = child;
                if (!child.name.Contains("仪轨牌")) continue;
                room.sign = child;
                room.signPosition = child.localPosition;
                room.signRotation = child.localRotation;
            }
            if (!room.contents || !room.sign) throw new InvalidOperationException("房间缺少可翻转分组 " + code);
            room.renderers = root.GetComponentsInChildren<Renderer>(true);
            foreach (var renderer in room.renderers)
            {
                var item = renderer.transform;
                string id = item.name;
                // 模型里的字是地编占位，实际仪轨按面及环阶在运行时排版。
                if (id.Contains("仪轨牌字")) renderer.enabled = false;
                if ((id.StartsWith("中枢大厅_门扇") || id.StartsWith("中枢大厅_门铁件")) &&
                    Mathf.Abs(item.position.z + 118.46f) < .10f) leaves.Add(item);
                if (id.StartsWith("中枢大厅_门闩")) bolts.Add(item.gameObject);
                if (id.StartsWith("水闸室_闸轮")) wheel = item;
                if (id.StartsWith("水闸室_水帘") || id.StartsWith("水闸室_白沫")) outflow.Add(renderer);
            }
            BuildLights(index, root, definition);
        }
        if (rooms.Any(r => r == null) || bolts.Count == 0 || leaves.Count < 2 || !wheel)
            throw new InvalidOperationException("神殿的房间或机关与关卡数据不一致。");
        ApplyAtmosphere();
    }

    void BuildLights(int index, Transform root, RoomD room)
    {
        foreach (var light in L.lights)
        {
            if (light.code != room.code || light.kind == "wick") continue;
            float intensity = light.k;
            float radius;
            switch (light.kind)
            {
                case "chand": radius = 15; intensity *= index == 5 ? 17 : 14; break;
                case "hearth": radius = 14; intensity = 24; break;
                case "lamp": radius = 11; intensity *= 8; break;
                case "cluster": radius = 7; intensity *= 2.4f; break;
                default: radius = 6.5f; intensity *= 2.8f; break;
            }
            var position = new Vector3(light.x, light.z + (light.kind == "candle" ? .15f : 0), light.y);
            Color color = (index == 12 || index == 13) && light.kind == "lamp" ?
                new Color(1, .86f, .62f) : new Color(1, .59f, .28f);
            AddLight(index, rooms[index].contents, position, color, radius, intensity, true);
        }
        float height = Mathf.Min(room.z1 - room.z0, 8);
        int count = Mathf.Max(1, Mathf.RoundToInt((room.s1 - room.s0) / 13));
        bool cool = index == 0 || index == 2 || index == 6 || index == 10 || index >= 12;
        Color fill = cool ? new Color(.53f, .58f, 1) : new Color(1, .75f, .55f);
        if (index == 12 || index == 13) fill = new Color(.36f, .66f, 1);
        float strength = index == 5 ? 13 : (index == 9 || index == 8 || index == 1 ? 4 : 8);
        for (int i = 0; i < count; i++)
        {
            var center = new Vector3(0, room.z0 + height * .62f + .6f, -Mathf.Lerp(room.s0, room.s1, (i + .5f) / count));
            AddLight(index, root, center, fill, 17, strength, false);
        }
    }

    void AddLight(int index, Transform parent, Vector3 pos, Color color, float range, float strength, bool flicker)
    {
        var light = new GameObject(flicker ? "焰光" : "漫反射").AddComponent<Light>();
        light.transform.position = pos;
        light.transform.SetParent(parent, true);
        light.type = LightType.Point;
        light.range = range;
        light.shadows = LightShadows.None;
        light.color = color;
        light.intensity = 0;
        light.enabled = false;
        rooms[index].lights.Add(new Glow {
            lamp = light, intensity = strength, normal = color,
            flicker = flicker, phase = pos.x * .82f + pos.y + pos.z * .57f
        });
    }

    public void SetRoom(int index)
    {
        if (current == index || index < 0 || index >= rooms.Length) return;
        current = index;
        int litMask = 1 << index;
        foreach (int neighbour in rooms[index].neighbours) litMask |= 1 << neighbour;
        int visibleMask = litMask;
        for (int i = 0; i < rooms.Length; ++i)
        {
            rooms[i].lit = (litMask & (1 << i)) != 0;
            if (rooms[i].lit)
                foreach (int other in rooms[i].neighbours) visibleMask |= 1 << other;
        }
        for (int i = 0; i < rooms.Length; ++i)
        {
            bool hidden = !showAll && (visibleMask & (1 << i)) == 0;
            foreach (var renderer in rooms[i].renderers)
                renderer.forceRenderingOff = hidden;
        }
        ApplyAtmosphere();
    }

    public void Lighting(bool dark, float brightness)
    {
        if (blind == dark && Mathf.Abs(luminance - brightness) < .001f) return;
        blind = dark;
        luminance = brightness;
        ApplyAtmosphere();
    }

    void ApplyAtmosphere()
    {
        cold = current < 0 ? back : IsBack(current);
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogDensity = blind ? .055f : .012f;
        RenderSettings.fogColor = blind ? new Color(.009f, .012f, .023f) :
            cold ? new Color(.055f, .070f, .120f) : new Color(.095f, .070f, .085f);
        Shader.SetGlobalFloat("_YuanBack", cold ? 1 : 0);
        float scale = blind ? .045f : luminance;
        Color sky = (cold ? new Color(.085f, .105f, .175f) : new Color(.135f, .110f, .150f)) * scale;
        Color floor = (cold ? new Color(.035f, .045f, .085f) : new Color(.080f, .055f, .050f)) * scale;
        var sh = new SphericalHarmonicsL2();
        sh.AddAmbientLight((sky + floor) * .5f);
        sh.AddDirectionalLight(Vector3.up, sky - floor * .5f, .35f);
        sh.AddDirectionalLight(new Vector3(.8f, 0, .6f), sky * .35f, 1);
        sh.AddDirectionalLight(new Vector3(-.6f, 0, -.8f), sky * .18f, .6f);
        RenderSettings.ambientMode = AmbientMode.Custom;
        RenderSettings.ambientProbe = sh;
    }

    void SetSide(Chamber room, bool reverse)
    {
        if (room.mirrored == reverse) return;
        room.mirrored = reverse;
        room.contents.localScale = new Vector3(reverse ? -1 : 1, 1, 1);
        room.sign.localPosition = LevelD.Mirror(room.signPosition, reverse);
        var rotation = room.signRotation;
        room.sign.localRotation = reverse ? new Quaternion(rotation.x, -rotation.y, -rotation.z, rotation.w) : rotation;
        foreach (var light in room.lights)
            light.lamp.color = reverse ? Color.Lerp(light.normal, moon, .82f) : light.normal;
    }

    public void SetWorld(bool reverse, int loops)
    {
        back = reverse;
        lap = loops + 1;
        foreach (var room in rooms) SetSide(room, reverse);
        ApplyAtmosphere();
        Physics.SyncTransforms();
    }

    public void SetLocal(int index, bool reverse)
    {
        SetSide(rooms[index], reverse);
        ApplyAtmosphere();
        Physics.SyncTransforms();
    }

    public void Door(bool isOpen, bool instant)
    {
        unlocked = isOpen;
        foreach (var bolt in bolts) bolt.SetActive(!isOpen);
        if (instant) Swing(isOpen ? 1 : 0);
        Physics.SyncTransforms();
    }

    void Swing(float fraction)
    {
        opening = fraction;
        float angle = Mathf.SmoothStep(0, 100, fraction);
        foreach (var leaf in leaves)
            leaf.localRotation = Quaternion.Euler(0, leaf.position.x > 0 ? angle : -angle, 0);
        Physics.SyncTransforms();
    }

    public void Sluice(float turn, bool flowing)
    {
        float target = turn * 240;
        if (!Mathf.Approximately(target, wheelAngle))
        {
            wheel.RotateAround(WheelCenter, Vector3.forward, target - wheelAngle);
            wheelAngle = target;
        }
        foreach (var renderer in outflow) renderer.enabled = flowing;
    }

    public void AdvanceDoor(float dt)
    {
        if (unlocked && opening < 1) Swing(Mathf.Min(1, opening + dt * .8f));
    }

    void Update()
    {
        float time = Time.unscaledTime;
        foreach (var room in rooms)
        {
            foreach (var glow in room.lights)
            {
                var source = glow.lamp;
                if (!room.lit && !source.enabled) continue;
                float factor = room.lit && !blind ? luminance * (room.mirrored ? .79f : 1) : 0;
                if (glow.flicker && factor > 0)
                    factor *= 1 + .033f * Mathf.Sin(time * 5.2f + glow.phase) + .016f * Mathf.Sin(time * 13 + glow.phase * 1.7f);
                source.intensity = Mathf.MoveTowards(source.intensity, glow.intensity * factor, glow.intensity * Time.unscaledDeltaTime * 3.2f);
                bool on = source.intensity > .01f;
                if (source.enabled != on) source.enabled = on;
            }
        }
    }
}
