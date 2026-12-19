using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// 独立的城外溪谷。所有尺寸和光色都在局部坐标系中生成，不写入关卡、存盘或物理系统。
public sealed partial class EndingVista : IDisposable
{
    const int DistanceLayer = 29, ShoreLayer = 30;
    const float Tau = Mathf.PI * 2;
    static readonly Vector3 Origin = new Vector3(480, 88, 520);
    static readonly Vector3 Up = Vector3.up, East = Vector3.right, North = Vector3.forward;
    readonly Camera view;
    readonly bool truth;
    readonly Transform root;
    readonly Vector3 localPosition;
    readonly Quaternion localRotation;
    readonly float fieldOfView, nearClip, farClip;
    readonly int mask;
    readonly bool fog, occlusion;
    readonly List<Object> resources = new List<Object>();
    readonly System.Random random = new System.Random(342712);
    Material solid, lights;
    Surface land, lit;
    bool closed, reflected;

    static Vector3 V(float x, float y, float z) => new Vector3(x, y, z);
    float R(float lo = 0, float hi = 1) => Mathf.LerpUnclamped(lo, hi, (float)random.NextDouble());
    static float Sin(float v) => Mathf.Sin(v);
    static float Cos(float v) => Mathf.Cos(v);
    static float Ease(float v) { v = Mathf.Clamp01(v); return v * v * (3 - 2 * v); }
    static Color RGB(int code) => new Color((code >> 16 & 255) / 255f, (code >> 8 & 255) / 255f, (code & 255) / 255f);
    T Keep<T>(T obj) where T : Object { resources.Add(obj); return obj; }

    public EndingVista(Camera camera, bool truth)
    {
        if (!camera) throw new ArgumentNullException(nameof(camera));
        var data = PreparedScene();
        view = camera;
        this.truth = truth;
        localPosition = camera.transform.localPosition;
        localRotation = camera.transform.localRotation;
        nearClip = camera.nearClipPlane;
        farClip = camera.farClipPlane;
        fieldOfView = camera.fieldOfView;
        mask = camera.cullingMask;
        occlusion = camera.useOcclusionCulling;
        fog = RenderSettings.fog;
        root = new GameObject("城外溪谷").transform;
        root.position = Origin;
        try
        {
            view.cullingMask = (1 << DistanceLayer) | (1 << ShoreLayer) | (mask & (1 << 5));
            view.useOcclusionCulling = false;
            view.nearClipPlane = .03f;
            view.farClipPlane = 420;
            RenderSettings.fog = false;
            MakePalette();
            Sky(truth ? data.truth : data.ordinary);
            Upload("蓝岭", data.mountains, solid, DistanceLayer);
            Lamps(data.candles);
            Upload("山城", data.town, solid, DistanceLayer);
            Upload("山城 · 灯火", data.lit, lights, DistanceLayer);
            Upload("溪岸", data.shore, solid, ShoreLayer);
            River(data);
            Pose(0, false);
        }
        catch
        {
            Dispose();
            throw;
        }
    }

    void Pose(float elapsed, bool gentle)
    {
        float t = gentle ? 1 : Ease(elapsed / 5);
        float ratio = Mathf.Clamp(view.aspect, .95f, 2.6f);
        float narrow = Mathf.Clamp01((1.65f - ratio) / .62f);
        view.fieldOfView = Mathf.Lerp(51, 45, t) + 6 * narrow;
        Vector3 position = V(Mathf.Lerp(-.22f, 0, t), Mathf.Lerp(.87f, 1.62f, t), Mathf.Lerp(-.64f, 0, t));
        float yaw = Mathf.Lerp(-3.2f, 0, t) + 4.7f * narrow;
        view.transform.SetPositionAndRotation(Origin + position, Quaternion.Euler(Mathf.Lerp(24, -2.2f, t), yaw, 0));
    }

    public void Step(float elapsed, bool gentleMotion)
    {
        if (closed || !view) return;
        Pose(Mathf.Max(0, elapsed), gentleMotion);
        if (!reflected && Time.frameCount > 0)
        {
            reflected = true;
            Reflect();
        }
        Flow(elapsed, gentleMotion);
    }

    public void Dispose()
    {
        if (closed) return;
        closed = true;
        if (view)
        {
            view.cullingMask = mask;
            view.useOcclusionCulling = occlusion;
            view.nearClipPlane = nearClip;
            view.farClipPlane = farClip;
            view.fieldOfView = fieldOfView;
            view.transform.localPosition = localPosition;
            view.transform.localRotation = localRotation;
        }
        RenderSettings.fog = fog;
        if (root)
        {
            root.gameObject.SetActive(false);
            Object.Destroy(root.gameObject);
        }
        foreach (var resource in resources)
        {
            if (!resource) continue;
            if (resource is RenderTexture rt) rt.Release();
            Object.Destroy(resource);
        }
        resources.Clear();
    }

    enum Hue { Far, Ridge, Valley, Pine, Stone, Tile, Gold, Wall, Timber, Rock, Mud, Leaf, Rush, Foam, Lamp, Silver }
    const int Rows = 16;
    static Vector2 Ink(Hue hue, float luma) => new Vector2(.002f + .996f * Mathf.Clamp01(luma), ((int)hue + .5f) / Rows);

    Material Paint(Texture map, Color tint)
    {
        var m = Keep(new Material(Shader.Find("Universal Render Pipeline/Unlit")));
        m.SetColor("_BaseColor", tint);
        m.SetTexture("_BaseMap", map);
        m.SetFloat("_Cull", 0);
        return m;
    }

    void MakePalette()
    {
        int[] shade = { 0x2e405a, 0x1c3046, 0x152738, 0x0a1a26, 0x22263a, 0x141c30, 0x4f3027, 0x292a3a,
                        0x101620, 0x101c27, 0x111821, 0x0b1c21, 0x29302b, 0x2a445c, 0x87331b, 0x3e627c };
        int[] light = { 0x90a6c6, 0x6684a4, 0x476b81, 0x344d56, 0x8291a1, 0x546c83, 0xd2995e, 0xaa937d,
                        0x50545a, 0x83929e, 0x5c5655, 0x43634e, 0xa4a673, 0xaccbd0, 0xffcc75, 0xcde4ff };
        var colors = new Color32[256 * Rows];
        for (int i = 0; i < Rows; i++)
        for (int j = 0; j < 256; j++)
            colors[i * 256 + j] = Color.Lerp(RGB(shade[i]), RGB(light[i]), j / 255f);
        var swatch = Keep(new Texture2D(256, Rows, TextureFormat.RGBA32, false, false));
        swatch.wrapMode = TextureWrapMode.Clamp;
        swatch.SetPixels32(colors);
        swatch.Apply(false, true);
        solid = Paint(swatch, Color.white);
        lights = Paint(swatch, truth ? new Color(2.25f, 1.85f, 1.3f) : new Color(2, 1.61f, 1.22f));
    }

    // One material samples a continuous ramp per row. Interpolating U gives baked gradients even
    // though the existing URP unlit shader does not expose a vertex colour multiplier.
    sealed class Surface
    {
        public readonly List<Vector3> points = new List<Vector3>();
        public readonly List<Vector2> tex = new List<Vector2>();
        public readonly List<int> indices = new List<int>();

        public int Add(Vector3 p, Vector2 uv)
        {
            int k = points.Count;
            points.Add(p);
            tex.Add(uv);
            return k;
        }
        public void Ind(int a, int b, int c)
        {
            indices.Add(a); indices.Add(b); indices.Add(c);
        }
        public void Tri(Vector3 a, Vector3 b, Vector3 c, Hue hue, float val)
        {
            Vector2 uv = Ink(hue, val);
            Ind(Add(a, uv), Add(b, uv), Add(c, uv));
        }
        public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Hue hue, float val, float top = -1)
        {
            Vector2 u = Ink(hue, val), v = top < 0 ? u : Ink(hue, top);
            int i = Add(a, u);
            Add(b, u); Add(c, v); Add(d, v);
            Ind(i, i + 1, i + 2); Ind(i, i + 2, i + 3);
        }
        public void Panel(Vector3 origin, Vector3 across, Vector3 rise, Hue hue, float val, float top = -1)
        {
            Quad(origin, origin + across, origin + across + rise, origin + rise, hue, val, top);
        }
    }

    Mesh Upload(string name, Surface data, Material mat, int layer, bool moving = false)
    {
        var go = new GameObject(name);
        go.layer = layer;
        go.transform.SetParent(root, false);
        var mesh = Keep(new Mesh { name = name, indexFormat = data.points.Count > 65534 ? IndexFormat.UInt32 : IndexFormat.UInt16 });
        if (moving) mesh.MarkDynamic();
        mesh.SetVertices(data.points);
        mesh.SetUVs(0, data.tex);
        mesh.SetTriangles(data.indices, 0);
        mesh.RecalculateBounds();
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var render = go.AddComponent<MeshRenderer>();
        render.sharedMaterial = mat;
        render.receiveShadows = false;
        render.shadowCastingMode = ShadowCastingMode.Off;
        render.lightProbeUsage = LightProbeUsage.Off;
        render.reflectionProbeUsage = ReflectionProbeUsage.Off;
        return mesh;
    }

    partial void Mountains();
    partial void Town();
    partial void Banks();
    partial void Reflect();
    partial void Flow(float elapsed, bool gentleMotion);
}
