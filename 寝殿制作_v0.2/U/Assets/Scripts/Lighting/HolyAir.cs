using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

// 每间至多两批。透视相机单独提交，反射探针不复用主相机深度。
public sealed class HolyAir
{
    sealed class Batch
    {
        public Mesh air, dust;
        public MeshRenderer veil, pollen;
        public float applied=-1;
        public float gain, target;
    }

    public const int Layer=28;
    // A fixed local aperture in the R06 clerestory. The voxel occlusion pass,
    // the atmosphere and the surface projection must trace the same axis.
    public static readonly Vector3 Clerestory=new(.136f,-.69f,1f);
    readonly GameObject root;
    readonly Batch[] batches = new Batch[16]; // 15 只供暗渠，寝殿天窗独立为 0
    readonly int[] neighbours = new int[15];
    readonly Material air, dust;
    readonly MaterialPropertyBlock props = new MaterialPropertyBlock();
    static readonly int State = Shader.PropertyToID("_AirState"), Clock = Shader.PropertyToID("_AirTime"),
                        Gain = Shader.PropertyToID("_AirGain");
    int quality, current = -1;
    bool mirrored, disposed;
    Vector4 state = Vector4.one * -1;

    public HolyAir(TempleLoop t)
    {
        var shader = Shader.Find("Yuan/HolyAir");
        if (!shader) { Debug.LogWarning("找不到 Yuan/HolyAir，局部雾光未启用。"); return; }
        air = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
        shader = Shader.Find("Yuan/HolyMote");
        if (shader) dust = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
        var level = t.L;
        for (int i = 0; i < neighbours.Length; i++)
            foreach (string code in level.rooms[i].adj.Split(' '))
                for (int j = 0; j < neighbours.Length; j++)
                    if (level.rooms[j].code == code) neighbours[i] |= 1 << j;

        var builder = new Builder();
        root=new GameObject("窗下散射与浮尘");
        root.transform.SetParent(t.transform,false);
        for(int i=0;i<batches.Length;i++)
        {
            if(i==0 && PalaceAssembly.Active)continue;
            Batch b=batches[i]=builder.Build(i,level,dust!=null);
            if(b==null)continue;
            b.veil=Make(b.air,air);
            if(b.dust)b.pollen=Make(b.dust,dust);
        }
    }

    MeshRenderer Make(Mesh mesh,Material mat)
    {
        var go=new GameObject(mesh.name){layer=Layer};
        go.transform.SetParent(root.transform,false);
        go.AddComponent<MeshFilter>().sharedMesh=mesh;
        var r=go.AddComponent<MeshRenderer>();
        r.sharedMaterial=mat;
        r.shadowCastingMode=ShadowCastingMode.Off;
        r.receiveShadows=false;
        r.lightProbeUsage=LightProbeUsage.Off;
        r.reflectionProbeUsage=ReflectionProbeUsage.Off;
        r.motionVectorGenerationMode=MotionVectorGenerationMode.ForceNoMotion;
        r.enabled=false;
        return r;
    }

    public void Sync(int room, bool night, bool back, int dirt, int quality)
    {
        if (disposed || !air || (uint)room >= 15) return;
        var next = new Vector4(night ? 1 : 0, back ? 1 : 0, Mathf.Clamp(dirt, 0, 4) * .25f,
                               Mathf.Clamp(quality, 0, 3));
        if (next != state)
        {
            state = next;
            mirrored = back;
            this.quality = (int)state.w;
            air.SetVector(State, state);
            if (dust) dust.SetVector(State, state);
            foreach(var b in batches) if(b!=null) b.applied=-1;
        }
        if (room == current) return;
        bool jump = current < 0 || (neighbours[current] & (1 << room)) == 0;
        int near = neighbours[room];
        for (int i = 0; i < batches.Length; i++)
        {
            var b = batches[i];
            if (b == null) continue;
            int mask = 1 << (i == 15 ? 13 : i);
            b.target = (mask & (1 << room)) != 0 ? 1f : (mask & near) != 0 ? .58f : 0f;
            if(room==0 && PalaceAssembly.Active)b.target=0;
            if (jump || (room==0 && PalaceAssembly.Active)) b.gain = b.target;
        }
        current = room;
    }

    public void Tick(float time)
    {
        if (disposed || !air) return;
        air.SetFloat(Clock, time);
        if (dust) dust.SetFloat(Clock, time);
        float step = Time.deltaTime * 1.65f;
        for (int i=0;i<batches.Length;i++)
        {
            var b=batches[i];
            if(b==null)continue;
            b.gain=PreviewFixed ? b.target : Mathf.MoveTowards(b.gain,b.target,step);
            float value=TestingMuted ? 0:b.gain;
            if(value==b.applied)continue;
            b.applied=value;
            props.SetFloat(Gain,value);
            var shift=i==8&&mirrored ? Vector3.left*(2*b.air.bounds.center.x) : Vector3.zero;
            b.veil.transform.position=shift;
            b.veil.transform.localScale=i==5&&mirrored ? new Vector3(-1,1,1):Vector3.one;
            b.veil.SetPropertyBlock(props);
            b.veil.enabled=value>0;
            if(b.pollen)
            {
                b.pollen.transform.position=shift;
                b.pollen.transform.localScale=b.veil.transform.localScale;
                if (i == 0) props.SetFloat(Gain, value*.52f);
                b.pollen.SetPropertyBlock(props);
                b.pollen.enabled=quality>0&&value>0;
            }
        }
    }
    public bool TestingMuted { get; set; }
    public bool PreviewFixed { get; set; }

    public void Dispose()
    {
        if (disposed) return;
        disposed = true;
        Release(root);
        foreach (var b in batches)
            if (b != null) { Release(b.air); Release(b.dust); }
        Release(air);
        Release(dust);
    }

    static void Release(Object o)
    {
        if (!o) return;
        if (Application.isPlaying) Object.Destroy(o);
        else Object.DestroyImmediate(o);
    }

    sealed class Builder
    {
        readonly List<Vector3> points = new List<Vector3>(), motes = new List<Vector3>();
        readonly List<Vector4> local = new List<Vector4>();
        float floor;
        readonly List<Vector4> data = new List<Vector4>(), seeds = new List<Vector4>(), corners = new List<Vector4>();
        readonly List<Vector4>[] rows = { new List<Vector4>(), new List<Vector4>(), new List<Vector4>() };
        readonly List<int> faces = new List<int>(), quads = new List<int>();
        readonly System.Random random = new System.Random(2147);
        const int Skylight = 5;
        static float SkySpread => PalaceAssembly.Active ? 1.04f : 2.25f; // 光束到达地面时增加的窗半径数

        // 坐标系的前两列为窗平面半轴，第三列为斜射方向。逆矩阵只在建网时计算。
        // kind: 0 窗，1 玫瑰，2 暗渠光井，3 炊烟，4 水汽，5 寝殿天窗。
        void Volume(Vector3 start, Vector3 u, Vector3 v, Vector3 dir, float power, float warmth,
                    int count, int kind = 0, int tier = 0)
        {
            int first = points.Count;
            var m = Matrix4x4.identity;
            m.SetColumn(0, u); m.SetColumn(1, v); m.SetColumn(2, dir);
            m.SetColumn(3, new Vector4(start.x, start.y, start.z, 1));
            var inv = m.inverse;
            bool sky = kind == Skylight;
            var info = new Vector4(power, sky ? SkySpread : warmth, kind, tier);
            // 外切八棱柱，端面与侧面全部朝外，着色时只画出口面。
            for (int k = 0; k < 16; k++)
            {
                float a = ((k & 7) + .5f) * Mathf.PI / 4;
                var p = new Vector3(Mathf.Cos(a) * 1.0824f, Mathf.Sin(a) * 1.0824f, k >> 3);
                if (sky && k >= 8) { p.x *= 1 + SkySpread; p.y *= 1 + SkySpread; }
                points.Add(m.MultiplyPoint3x4(p));
                local.Add(new Vector4(p.x, p.y, p.z, floor)); data.Add(info);
                for (int j = 0; j < 3; j++) rows[j].Add(inv.GetRow(j));
            }
            for (int k = 0; k < 8; k++)
            {
                int a = first + k, b = first + ((k + 1) & 7);
                Tri(a, b, a + 8); Tri(b, b + 8, a + 8);
                if (k > 0 && k < 7) { Tri(first, b, a); Tri(first + 8, a + 8, b + 8); }
            }
            var sampler = sky ? new System.Random(10479) : random;

            // Use a private sequence for the extra suspended dust. Do not
            // perturb the lights, windows or motes of any other room.
            var extra=new System.Random(52703);
            int total=sky && PalaceAssembly.Active ? count+175 : count;
            for (int k = 0; k < total; k++)
            {
                float Rand() => (float)(k<count ? sampler : extra).NextDouble();
                float a = Rand() * 2 * Mathf.PI, r = Mathf.Sqrt(Rand()) * .72f;
                float t = sky ? .045f + .90f * Rand() : .08f + .77f * Rand();
                // 内收半径并留出上下余量，让 HolyMote 的漂移始终在天窗下方。
                if (sky) r *= .86f * (1 + SkySpread * t);
                var p = m.MultiplyPoint3x4(new Vector3(Mathf.Cos(a) * r, Mathf.Sin(a) * r, t));
                if (p.y < floor + .3f || (kind == 2 && p.y > -2 && p.y < 13.3f)) continue;
                var seed = new Vector4(Rand() * 6.28f, Rand(), Rand(), warmth);
                if (sky) seed.y = .035f + .28f * seed.y * seed.y;
                if (sky && k>=count){
                    var localXZ=new Vector2(p.x+.65f*t,p.z+8.5f-.48f*t);
                    seed.y*=Mathf.Exp(-localXZ.sqrMagnitude*.77f);
                    seed.y+=.045f;
                }
                int n = motes.Count;
                for (int j = 0; j < 4; j++)
                {
                    motes.Add(p); seeds.Add(seed);
                    corners.Add(new Vector4((j & 1) * 2 - 1, (j & 2) - 1, tier, 0));
                }
                quads.Add(n); quads.Add(n + 1); quads.Add(n + 2);
                quads.Add(n + 2); quads.Add(n + 1); quads.Add(n + 3);
            }
        }

        void Tri(int a, int b, int c) { faces.Add(a); faces.Add(b); faces.Add(c); }

        void Window(Vector3 center, Vector3 ray, float width, float height, float power,
                    float warmth, int count, int tier = 0, int kind = 0)
        {
            var side = Vector3.Cross(Vector3.up, ray).normalized;
            Volume(center, side * (width * .62f), Vector3.up * (height * .59f), ray,
                   power, warmth, count, kind, tier);
        }

        void Round(float s, float radius, float degrees, float y, float width, float height, float drop)
        {
            float a = degrees * Mathf.Deg2Rad;
            var radial = new Vector3(-Mathf.Sin(a), 0, Mathf.Cos(a));
            Window(new Vector3(0, y, -s) + radial * (radius + .19f),
                   -radial * (radius * .94f) + Vector3.down * drop, width, height, .024f, .07f, 13);
        }

        void Place(int index, LevelD level)
        {
            // rooms_up / rooms_a：只取主受光面，窗台和尖拱之间的光心略低于几何中心。
            switch (index)
            {
                case 0:
                    // 保持后续房间原有的浮尘序列。旧版取过 26 个位置、23 个种子，各三次。
                    for (int i = 0; i < (26 + 23) * 3; i++) random.NextDouble();
                    Volume(new Vector3(0, 24.79f, -8.5f), Vector3.right * 1.04f, Vector3.forward * 1.04f,
                           Vector3.down * (24.79f - floor), .035f, .94f, 72, Skylight);
                    break;
                case 1:
                    foreach (float s in new[] { 19.5f, 24.5f })
                        Window(new Vector3(-5.72f, 16.2f, -s), new Vector3(5.3f, -3.6f, -.4f), 1.3f, 2.3f, .029f, .10f, 14);
                    break;
                case 2:
                    for (int j = 0; j < 3; j++)
                        Window(new Vector3(-7.22f, 15.42f, -34.3f - 4 * j), new Vector3(8, -6, 1.6f), 1.9f, 5.1f, .021f, .09f, 22);
                    Window(new Vector3(0, 16.95f, -45.22f), new Vector3(-.6f, -6, 10), 3.4f, 6.3f, .014f, .92f, 22, 1);
                    break;
                case 3:
                    foreach (float s in new[] { 48.6f, 59.4f })
                        Window(new Vector3(-10.22f, 12.8f, -s), new Vector3(6, -5.8f, 2.1f), 1.7f, 3, .026f, .11f, 18);
                    Window(new Vector3(0, 16.1f, -62.22f), new Vector3(-.68f, -8, 14), 2.8f, 4.4f, .022f, 1, 43);
                    break;
                case 4:
                    for (int j = 0; j < 5; j++)
                        Window(new Vector3(6.22f, 10.67f, -64.9f - 2.8f * j), new Vector3(-6.4f, -3.2f, -1.12f),
                               1.5f, 3.25f, .025f, .86f, 17, j % 2);
                    break;
                case 5:
                    // 光从玫瑰窗穿过侧廊，约在 (+2.61, 8, -99.10) 落上长毯边缘。
                    var sun = Clerestory;
                    Window(new Vector3(0, 21.25f, -118.30f), sun * 25, 8.3f, 8.3f, .026f, .96f, 345, 0, 1);
                    for (int j = 0; j < 4; j++)
                        Window(new Vector3(-3.63f + 2.42f * j, 14.56f, -118.30f), sun * 16,
                               2.06f, 4.35f, .013f, .83f, 64);
                    for (int side = -1; side <= 1; side += 2)
                    {
                        Window(new Vector3(8.9f * side, 13.06f, -118.30f), sun * 12, 2, 4.3f, .015f, .28f, 16, 1);
                        for (int j = 0; j < 6; j++)
                        {
                            float z = -82.25f - 6.5f * j;
                            Window(new Vector3(12.29f * side, 12.54f, z), new Vector3(-6 * side, -4.5f, .7f),
                                   2.5f, 5.2f, .012f, .03f, 12, 1 + j % 2);
                            Window(new Vector3(5.64f * side, 20.64f, z), new Vector3(-5 * side, -5, .6f),
                                   2.5f, 4.75f, .009f, .05f, 5, 2);
                        }
                    }
                    break;
                case 6:
                    Round(124.5f, 5.5f, 130, 9.55f, 1.05f, 3.15f, 4.3f);
                    Round(124.5f, 5.5f, 100, 3.75f, 1.05f, 3.15f, 3.25f);
                    break;
                case 8:
                    // rooms_down：越过吊锅，从拱口向前，再沿灶罩外侧升起。只用已点火的大灶。
                    foreach (var l in level.lights)
                    {
                        if (l.code != "R09" || l.kind != "hearth") continue;
                        var p = new Vector3(l.x, l.z + .32f, l.y - .25f);
                        Volume(p, Vector3.right * .57f, Vector3.back * .36f, new Vector3(0, 1.15f, .76f), .30f, 0, 0, 3);
                        Volume(p + new Vector3(0, .61f, .65f), Vector3.right * .78f, Vector3.back * .34f,
                               new Vector3(0, 1.94f, .36f), .14f, 0, 0, 3);
                        break;
                    }
                    break;
                case 10:
                    for (int side = -1; side <= 1; side += 2)
                        Window(new Vector3(side * 11.2f, 1.9f, -67.8f), new Vector3(.1f, -1.75f, -3.3f), 1.1f, 1.8f, .021f, .94f, 9, 1);
                    break;
                case 11:
                    Window(new Vector3(0, 4.42f, -27.78f), new Vector3(.4f, -3.4f, -7.4f), 1.7f, 1.85f, .026f, .07f, 21);
                    break;
                case 12:
                    // 闸下水面 -9.45，渠半宽 2.2，上平台北缘 s=40.4。
                    Volume(new Vector3(0, -9.13f, -41.4f), Vector3.right * 2.19f, Vector3.up * .66f,
                           new Vector3(0, -.19f, 9.3f), .049f, 0, 0, 4);
                    Volume(new Vector3(-.36f, -8.92f, -40.96f), Vector3.right * 1.38f, Vector3.up * .86f,
                           new Vector3(.62f, -.25f, 3.6f), .048f, 0, 0, 4, 1);
                    break;
                case 13:
                    Volume(new Vector3(0, -9.17f, -31.35f), Vector3.right * 2.10f, Vector3.up * .46f,
                           new Vector3(0, .08f, 15.8f), .021f, 0, 0, 4);
                    break;
                case 15:
                    Volume(new Vector3(0, 24.65f, -8.5f), Vector3.right * 1.04f, Vector3.forward * 1.04f,
                           Vector3.down * 34.3f, .042f, .04f, 130, 2);
                    break;
            }
        }

        public Batch Build(int index, LevelD level, bool withDust)
        {
            // 限制在受光楼层，避免从下一层仰看时见到穿过楼板的尾部。
            floor = index < 2 ? 13 : index < 6 ? 8 : index == 8 ? 3.2f : index >= 12 ? -9.45f : 0;
            Place(index, level);
            if (points.Count == 0) return null;
            var mesh = new Mesh { name = "局部雾光_" + index, hideFlags = HideFlags.HideAndDontSave };
            mesh.SetVertices(points); mesh.SetUVs(0, local); mesh.SetUVs(1, data);
            for (int j = 0; j < 3; j++) { mesh.SetUVs(2 + j, rows[j]); rows[j].Clear(); }
            mesh.SetTriangles(faces, 0);
            mesh.UploadMeshData(true);
            points.Clear(); local.Clear(); data.Clear(); faces.Clear();
            var batch = new Batch { air = mesh };
            if (withDust && motes.Count > 0)
            {
                var d = new Mesh { name = "浮尘_" + index, hideFlags = HideFlags.HideAndDontSave };
                d.SetVertices(motes); d.SetUVs(0, corners); d.SetUVs(1, seeds); d.SetTriangles(quads, 0);
                var bounds = d.bounds; bounds.Expand(.8f); d.bounds = bounds;
                d.UploadMeshData(true);
                batch.dust = d;
            }
            motes.Clear(); corners.Clear(); seeds.Clear(); quads.Clear();
            return batch;
        }
    }
}
