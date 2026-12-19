using System;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// 光束、尘埃和水光都在房间坐标内，受现有场景的深度遮挡。一个动态网格、一张色阶表。
// 没有粒子系统、物理组件或独立计时器。菜单不调用 Step 时，暂停在当前瞬间。
public sealed partial class TempleAir : IDisposable
{
    const float Tau = Mathf.PI * 2;
    // 最大组合为圣堂光束和子环同时出现，含全部浮尘仍少于 5500 个顶点、6900 个三角面。
    const int Capacity = 7168, IndexCapacity = 24576;
    const MeshUpdateFlags Flags = MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontRecalculateBounds;
    static readonly Vector3 Up = Vector3.up, East = Vector3.right, North = Vector3.forward;
    static Vector3 V(float x, float y, float z) => new Vector3(x, y, z);
    static float Sin(float x) => Mathf.Sin(x);
    static float Cos(float x) => Mathf.Cos(x);
    static float Ease(float x) { x = Mathf.Clamp01(x); return x * x * (3 - x * 2); }
    static float Fract(float x) => x - Mathf.Floor(x);

    enum Hue { Dust, Flame, Moon, Silver, Sea, Iris, Amber, Echo }
    [StructLayout(LayoutKind.Sequential)]
    struct Point
    {
        public Vector3 position;
        public Vector2 uv;
    }

    readonly Camera view;
    readonly GameObject air;
    readonly Texture2D palette;
    readonly Material material;
    readonly Mesh mesh;
    readonly Point[] points = new Point[Capacity];
    readonly ushort[] indices = new ushort[IndexCapacity];
    readonly Vector4[] seeds = new Vector4[317];
    int count, faces;
    bool disposed;
    Vector3 eye, right, up, forward;
    float time, exposure, side;

    public TempleAir(Camera camera)
    {
        if (!camera) throw new ArgumentNullException(nameof(camera));
        view = camera;
        air = new GameObject("神殿 · 光尘");
        air.SetActive(false);
        try
        {
            var rng = new System.Random(16033);
            for (int i = 0; i < seeds.Length; i++)
                seeds[i] = new Vector4((float)rng.NextDouble(), (float)rng.NextDouble(),
                                       (float)rng.NextDouble(), (float)rng.NextDouble());
            palette = new Texture2D(512, 8, TextureFormat.RGBAHalf, false, true);
            FillPalette();
            material = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            material.SetTexture("_BaseMap", palette);
            material.SetColor("_BaseColor", new Color(2, 2, 2, 1));
            material.SetFloat("_Surface", 1);
            material.SetFloat("_Blend", 2);
            material.SetFloat("_SrcBlend", (float)BlendMode.One);
            material.SetFloat("_DstBlend", (float)BlendMode.One);
            material.SetFloat("_ZWrite", 0);
            material.SetFloat("_Cull", 0);
            material.SetOverrideTag("RenderType", "Transparent");
            material.renderQueue = 3010;

            mesh = new Mesh { name = "窗光与浮尘" };
            mesh.MarkDynamic();
            mesh.SetVertexBufferParams(Capacity, new VertexAttributeDescriptor(VertexAttribute.Position),
                new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2));
            mesh.SetIndexBufferParams(IndexCapacity, IndexFormat.UInt16);
            mesh.subMeshCount = 1;
            mesh.bounds = new Bounds(V(0, 8, -65), V(42, 46, 136));
            air.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = air.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.receiveShadows = false;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
        }
        catch { Dispose(); throw; }
    }

    void FillPalette()
    {
        Color[] tints = {
            new Color(1, .64f, .29f), new Color(1, .36f, .09f), new Color(.35f, .59f, 1),
            new Color(.65f, .87f, 1), new Color(.18f, .63f, .82f), new Color(.57f, .32f, .85f),
            new Color(1, .55f, .14f), new Color(.26f, .83f, .93f)
        };
        var lut = new Color[512 * 8];
        for (int i = 0; i < tints.Length; ++i)
        for (int j = 0; j < 512; ++j)
        {
            float luma = j / 511f;
            var c = tints[i] * (luma * luma);
            c.a = 1;
            lut[i * 512 + j] = c;
        }
        palette.wrapMode = TextureWrapMode.Clamp;
        palette.SetPixels(lut);
        palette.Apply(false, true);
    }

    int P(Vector3 p, Hue color, float value)
    {
        points[count].position = p;
        points[count].uv = new Vector2(Mathf.Sqrt(Mathf.Clamp01(value * exposure * .5f)) * .998f + .001f,
                                      ((int)color + .5f) * .125f);
        return count++;
    }

    void Tri(int a, int b, int c)
    {
        indices[faces++] = (ushort)a;
        indices[faces++] = (ushort)b;
        indices[faces++] = (ushort)c;
    }

    void Join(int k, int stride)
    {
        Tri(k - stride - 1, k - stride, k);
        Tri(k - stride - 1, k, k - 1);
    }

    // 径向明暗由网格内插。临近相机的颗粒按距离淡去，避免遮住牌面。
    void Spot(Vector3 p, Vector3 a, Vector3 b, Hue tint, float energy, int sides = 6)
    {
        if (energy <= .0001f) return;
        int core = P(p, tint, energy);
        for (int i = 0; i < sides; i++)
        {
            float angle = i * Tau / sides;
            int k = P(p + a * Cos(angle) + b * Sin(angle), tint, 0);
            if (i > 0) Tri(core, k - 1, k);
        }
        Tri(core, core + sides, core + 1);
    }

    void Mote(Vector3 p, Hue tint, float radius, float energy, float stretch = 1)
    {
        Vector3 offset = p - eye;
        float d = Vector3.Dot(offset, forward);
        if (d < .6f || d > 33 || offset.sqrMagnitude > 6.5f * d * d) return;
        float fade = Ease((d - .6f) * 1.2f) * Ease((33 - d) / 10);
        float w = Mathf.Max(radius, d * .0033f);
        Spot(p, right * w, up * (w * stretch), tint, energy * fade, 5);
    }

    public void Step(float dt, int room, bool back, bool subloop, float amplitude, int patina, bool gentleMotion, float brightness)
    {
        if (disposed || !view) return;
        time += Mathf.Clamp(dt, 0, .1f) * (gentleMotion ? .38f : 1);
        exposure = Mathf.Clamp(brightness, 0, 1.65f) * (gentleMotion ? .62f : 1);
        if (exposure < .06f || (!subloop && room != 3 && room != 5 && room != 13))
        {
            Hide();
            return;
        }
        var transform = view.transform;
        eye = transform.position;
        forward = transform.forward;
        right = transform.right;
        up = transform.up;
        count = faces = 0;
        side = back ? -1 : 1;
        if (room == 5) Sanctuary(back);
        if (room == 3) Supper(back);
        if (room == 13) Canal(back);
        if (subloop) Echo(room, Mathf.Clamp(amplitude, .55f, 1), Mathf.Clamp(patina, 0, 6));
        if (faces == 0) { Hide(); return; }
        mesh.SetVertexBufferData(points, 0, 0, count, 0, Flags);
        mesh.SetIndexBufferData(indices, 0, 0, faces, Flags);
        mesh.SetSubMesh(0, new SubMeshDescriptor(0, faces) { vertexCount = count, bounds = mesh.bounds }, Flags);
        if (!air.activeSelf) air.SetActive(true);
    }

    void Hide()
    {
        if (air && air.activeSelf) air.SetActive(false);
    }

    public void Clear()
    {
        Hide();
        time = 0;
    }

    public void Dispose()
    {
        if (disposed) return;
        disposed = true;
        Clear();
        if (air) Object.Destroy(air);
        if (mesh) Object.Destroy(mesh);
        if (material) Object.Destroy(material);
        if (palette) Object.Destroy(palette);
    }

    partial void Sanctuary(bool back);
    partial void Supper(bool back);
    partial void Canal(bool back);
    partial void Echo(int room, float amplitude, int patina);
}
