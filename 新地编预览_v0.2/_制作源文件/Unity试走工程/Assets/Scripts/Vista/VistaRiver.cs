using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

public sealed partial class EndingVista
{
    // Water is a real triangulated surface. A single offscreen view below the waterline
    // captures the mountains and town, without drawing the UI or sampling the water itself.
    const int Columns = 161, RowsWater = 144;
    const float Span = 1.86f, Slope = 1.41f;
    Mesh water;
    Material waterMaterial;
    RenderTexture reflection;
    Vector3[] riverbed;
    Vector2[] uv;
    float[] waveA, waveB;
    float lastTime = -1;
    bool lastGentle;
    Mesh wakes;
    const int ArcSteps = 21;
    struct Arc
    {
        public Vector3 center;
        public float radius, start, sweep, phase;
    }
    readonly Arc[] arcs = new Arc[33];
    readonly Vector3[] crests = new Vector3[33 * ArcSteps * 2];
    readonly Vector2[] intensity = new Vector2[33 * ArcSteps * 2];
    Mesh shoal;
    Vector3[] gravel, refracted;

    // 俯视时可以透过浅水看见细卵石。水越深，溪底越隐入倒影中。
    Surface Shallows()
    {
        var bed = new Surface();
        for (int j = 0; j < 23; j++)
        for (int i = 0; i < 35; i++)
        {
            float x = (i - 17 + R(-.37f, .37f)) * .088f;
            float z = (j - .5f + R(-.4f, .4f)) * .071f;
            float fade = Ease((1.53f - z) / 1.44f);
            float shade = fade * R(.32f, 1);
            float radius = R(.017f, .048f);
            float skew = R(-.7f, .7f);
            Vector3 p = V(x, .001f, z);
            Hue hue = R() < .38f ? Hue.Mud : Hue.Rock;
            int core = bed.Add(p - North * radius * .32f, Ink(hue, shade));
            for (int k = 0; k < 8; k++)
            {
                float a = Tau * k / 8 + skew;
                float r = radius * R(.82f, 1.15f);
                var edge = p + V(Cos(a) * 1.25f + Sin(a) * skew, 0, Sin(a) * .82f) * r;
                bed.Add(edge, Ink(hue, shade * R(.11f, .54f)));
                if (k > 0) bed.Ind(core, core + k, core + k + 1);
            }
            bed.Ind(core, core + 8, core + 1);
        }
        return bed;
    }

    void Refract(float time)
    {
        for (int i = 0; i < gravel.Length; i++)
        {
            var p = gravel[i];
            float tilt = .009f * Sin(time * 1.84f + p.z * 23 - p.x * 6);
            refracted[i] = p + V(tilt, 0, .006f * Sin(p.z * 12 + p.x * 14 + time));
        }
        shoal.vertices = refracted;
    }

    Surface Eddies()
    {
        var ribbons = new Surface();
        Vector3[] stones = { V(-.47f, .004f, 2.2f), V(1.09f, .005f, 3.64f), V(-1.24f, .006f, 5.8f) };
        float[] extent = { .206f, .38f, .69f };
        for (int n = 0; n < arcs.Length; n++)
        {
            int stone = n % 3;
            arcs[n] = new Arc { center = stones[stone], radius = extent[stone] * R(.87f, 1.26f),
                                start = R(0, Tau), sweep = R(.49f, 2.18f), phase = R(0, 8) };
            for (int i = 0; i < ArcSteps; i++)
            {
                int k = ribbons.Add(stones[stone], Vector2.zero);
                ribbons.Add(stones[stone], Vector2.zero);
                if (i == 0) continue;
                ribbons.Ind(k - 2, k - 1, k);
                ribbons.Ind(k - 1, k, k + 1);
            }
        }
        return ribbons;
    }

    void Swirl(float time)
    {
        int k = 0;
        foreach (var arc in arcs)
        {
            float t = Mathf.Repeat(arc.phase + time * .18f, 1);
            float r = arc.radius * (1 + t * .86f);
            float light = Sin(t * Mathf.PI);
            for (int i = 0; i < ArcSteps; i++)
            {
                float w = i / (float)(ArcSteps - 1);
                float a = arc.start + arc.sweep * w + .09f * Sin(time * .6f + arc.phase);
                Vector3 dir = V(1.24f * Cos(a), 0, Sin(a));
                float delta = .024f * Sin(a * 10 + time) + .027f * Sin(a * 7 + arc.phase);
                Vector3 p = arc.center + dir * (r * (1 + delta)) - North * (t * t * .14f);
                float envelope = light * Sin(w * Mathf.PI);
                crests[k] = p;
                crests[k + 1] = p + dir * (.008f * envelope);
                intensity[k] = new Vector2((.27f + delta * 2) * envelope, .5f);
                intensity[k + 1] = new Vector2(.09f * envelope, .5f);
                k += 2;
            }
        }
        wakes.vertices = crests;
        wakes.uv = intensity;
    }

    void ComputeRiver(Prepared data)
    {
        var surface = new Surface();
        for (int j = 0; j < RowsWater; j++)
        for (int i = 0; i < Columns; i++)
        {
            float k = j / (float)(RowsWater - 1);
            float z = -.14f + k * (6.4f + 15 * k + 45 * k * k);
            float x = (2 * i / (float)(Columns - 1) - 1) * (z * 1.54f + 2.3f);
            int n = surface.Add(V(x, 0, z), Vector2.zero);
            if (j > 0 && i > 0)
            {
                surface.Ind(n - Columns - 1, n - Columns, n);
                surface.Ind(n - Columns - 1, n, n - 1);
            }
        }
        data.stream = surface;
        data.waveA = new float[surface.points.Count];
        data.waveB = new float[surface.points.Count];
        data.riverbed = surface.points.ToArray();
        for (int i = 0; i < data.riverbed.Length; i++)
        {
            var p = data.riverbed[i];
            data.waveA[i] = p.z * 9.2f + p.x * 1.9f + Noise(p.x * 3, p.z) * 6;
            data.waveB[i] = p.z * 21.7f - p.x * 3.1f + Noise(p.x, p.z * 4) * 7;
        }
        data.ribbons = Eddies();
        data.arcs = arcs;
        data.bed = Shallows();
        data.gravel = data.bed.points.ToArray();
    }

    void River(Prepared data)
    {
        waveA = data.waveA;
        waveB = data.waveB;
        riverbed = data.riverbed;
        uv = new Vector2[riverbed.Length];
        data.arcs.CopyTo(arcs, 0);
        gravel = data.gravel;
        refracted = new Vector3[gravel.Length];
        waterMaterial = Paint(Texture2D.whiteTexture, RGB(0x20394e));
        water = Upload("溪流", data.stream, waterMaterial, ShoreLayer, true);
        wakes = Upload("石边的细浪", data.ribbons, GlowMaterial(RGB(0x6684a1)), ShoreLayer, true);
        Material tint = Additive(Paint(solid.GetTexture("_BaseMap"), RGB(0x526e7c)));
        shoal = Upload("浅滩", data.bed, tint, ShoreLayer, true);
    }

    partial void Reflect()
    {
        var other = new GameObject("月与城的倒影");
        var active = RenderTexture.active;
        try
        {
            var mirror = other.AddComponent<Camera>();
            mirror.enabled = false;
            mirror.transform.SetPositionAndRotation(Origin + V(0, -1.62f, 0), Quaternion.identity);
            mirror.clearFlags = CameraClearFlags.SolidColor;
            mirror.backgroundColor = RGB(0x345076);
            mirror.nearClipPlane = .1f;
            mirror.farClipPlane = 420;
            mirror.fieldOfView = Mathf.Atan(Slope) * 2 * Mathf.Rad2Deg;
            mirror.aspect = Span / Slope;
            mirror.cullingMask = 1 << DistanceLayer;
            mirror.useOcclusionCulling = false;
            reflection = Keep(new RenderTexture(2048, 1024, 24, RenderTextureFormat.ARGBHalf));
            reflection.wrapMode = TextureWrapMode.Clamp;
            reflection.Create();
            RenderPipeline.SubmitRenderRequest(mirror, new RenderPipeline.StandardRequest { destination = reflection });
            waterMaterial.SetTexture("_BaseMap", reflection);
            waterMaterial.SetColor("_BaseColor", new Color(.56f, .73f, .83f));
        }
        finally
        {
            RenderTexture.active = active;
            Object.Destroy(other);
        }
    }

    partial void Flow(float elapsed, bool gentleMotion)
    {
        // 抬头时每帧按视点重新投影。静止后水纹约每秒更新三十次。
        if (lastGentle == gentleMotion && (elapsed == lastTime ||
            ((gentleMotion || elapsed > 5.04f) && Mathf.Abs(elapsed - lastTime) < .026f))) return;
        lastTime = elapsed;
        lastGentle = gentleMotion;
        var eye = view.transform.position - Origin;
        float a = elapsed * (gentleMotion ? .54f : 1.28f);
        Swirl(a);
        Flicker(a);
        if (eye.y < 1.48f) Refract(a);
        for (int i = 0; i < uv.Length; i++)
        {
            var p = riverbed[i];
            float inv = 1 / Mathf.Max(.15f, p.z - eye.z);
            float small = Sin(waveA[i] + a), broad = Sin(waveB[i] + a * 1.84f);
            float ripple = small * .011f + broad * .014f + .007f * Sin(a * .7f + p.z * 2.18f);
            float s = (p.x - eye.x) * inv + ripple * .4f;
            float v = eye.y * inv + ripple;
            uv[i] = new Vector2(.5f + s / (2 * Span), .5f + v / (2 * Slope));
        }
        water.uv = uv;
    }
}
