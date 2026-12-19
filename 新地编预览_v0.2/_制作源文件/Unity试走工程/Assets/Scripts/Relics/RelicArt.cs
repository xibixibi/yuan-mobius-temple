using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// 按材质合并子网格。每件只有一个渲染器，使用原游戏里的 URP Lit 与通用材质，无碰撞体。
internal sealed partial class RelicArt : IDisposable
{
    enum M { Brass, Gold, Iron, Silver, Oak, Cord, Linen, Paper, Wool, Red, Ink, Clay, Moss,
        Stone, Flame, Glint, Azure, Skin, Coif, Apron, Dress, Hair, Leather, Copper, Rim, Heart }
    readonly List<Material> palette = new List<Material>();
    readonly List<Vector3> vertices = new List<Vector3>();
    readonly Dictionary<M, List<int>> faces = new Dictionary<M, List<int>>();
    readonly Dictionary<string, Mesh> meshes = new Dictionary<string, Mesh>();
    readonly Dictionary<string, Material[]> finishes = new Dictionary<string, Material[]>();
    static readonly Vector3 O = Vector3.zero, U = Vector3.up, R = Vector3.right, F = Vector3.forward;
    static Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
    const float TAU = 2 * Mathf.PI;

    public RelicArt()
    {
        Shader shader = Shader.Find("Universal Render Pipeline/Lit");
        void Add(int hex, float metal = 0, float gloss = .21f, float glow = .045f)
        {
            var c = Tint(hex);
            var m = new Material(shader) { name = "证物 · " + (M)palette.Count };
            m.SetColor("_BaseColor", c);
            m.SetFloat("_Metallic", metal);
            m.SetFloat("_Smoothness", gloss);
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", c * glow);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            palette.Add(m);
        }
        Add(0xce8944, .55f, .54f); Add(0xffca74, .62f, .55f, .14f);
        Add(0x716d75, .63f, .44f); Add(0xcbe1eb, .55f, .65f, .16f);
        Add(0x6e3b27); Add(0xb98053); Add(0xcabc9f); Add(0xe6cc96, 0, .12f, .095f);
        Add(0x29304b); Add(0xb23a32); Add(0x241824); Add(0x9f4934);
        Add(0x4bffe3, 0, .42f, 1.3f); Add(0x948c88);
        Add(0xffb845, .1f, .15f, 4.5f); Add(0xffce83, .12f, .60f, 2.5f);
        Add(0xb5f2ff, .12f, .6f, 2.7f); Add(0xc18463, 0, .17f);
        Add(0xe1caaa); Add(0xb49a77); Add(0x907562); Add(0x483a34); Add(0x513029);
        Add(0x3d2117,.66f,.38f); Add(0x744323,.69f,.49f); Add(0xfff6c4,0,.06f,4f);
        // 近景金属距手持点光不到半米，压低反射。拾取光记应在失明时仍可辨。
        var unlit = Shader.Find("Universal Render Pipeline/Unlit");
        if (unlit)
        {
            foreach (var which in new[]{M.Glint,M.Azure,M.Heart,M.Flame})
            {
                var m = palette[(int)which];
                var color = m.GetColor("_BaseColor");
                m.shader = unlit;
                m.SetColor("_BaseColor",color);
            }
        }
    }

    static Color Tint(int h) => new Color((h >> 16 & 255) / 255f, (h >> 8 & 255) / 255f, (h & 255) / 255f);
    public void SetBack(bool back)
    {
        Color moss = Tint(back ? 0xba2620 : 0x4bffe3);
        palette[(int)M.Moss].SetColor("_BaseColor", moss);
        palette[(int)M.Moss].SetColor("_EmissionColor", moss * (back ? .6f : 1.3f));
        var flame = palette[(int)M.Flame];
        flame.SetColor("_BaseColor", Tint(back ? 0xb8e7ff : 0xffab38));
        if (flame.HasProperty("_EmissionColor"))
            flame.SetColor("_EmissionColor", Tint(back ? 0xe4efff : 0xffb845) * 4.5f);
        palette[(int)M.Heart].SetColor("_BaseColor",Tint(back ? 0xefffff : 0xfff6b9));
    }
    public void Dispose()
    {
        foreach (Mesh mesh in meshes.Values) Object.Destroy(mesh);
        foreach (Material m in palette) Object.Destroy(m);
    }

    // 远处使用原神殿光柱的柔边圆盘，贴近后只留下小光记。沿用深度检测，不会穿墙。
    public Transform Spark(char kind, Transform parent)
    {
        var spark = Make("光记" + kind, parent);
        const string key = "光晕";
        if (!meshes.TryGetValue(key, out var mesh))
        {
            var shader = Shader.Find("Yuan/Beam");
            if (!shader) return spark;
            mesh = new Mesh { name = key };
            mesh.vertices = new[]{P(-.5f,-.5f,0),P(.5f,-.5f,0),P(.5f,.5f,0),P(-.5f,.5f,0)};
            mesh.triangles = new[]{0,1,2,0,2,3};
            mesh.RecalculateBounds();
            mesh.RecalculateNormals();
            meshes.Add(key,mesh);
            var halo = new Material[2];
            for (int k=0; k<2; k++)
            {
                var mat = new Material(shader);
                mat.SetFloat("_Disc",1);
                mat.SetFloat("_Power",.63f);
                mat.SetColor("_Color",Tint(k==0 ? 0xffbc57 : 0x6fcdfd));
                palette.Add(mat);
                halo[k] = mat;
            }
            finishes.Add(key,halo);
        }
        var soft = new GameObject(key);
        soft.transform.SetParent(spark,false);
        soft.transform.localScale = Vector3.one*.37f;
        soft.AddComponent<MeshFilter>().sharedMesh = mesh;
        var renderer = soft.AddComponent<MeshRenderer>();
        renderer.sharedMaterial = finishes[key][kind=='B' ? 1 : 0];
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        return spark;
    }
    public Transform Make(string id, Transform parent)
    {
        if (!meshes.TryGetValue(id, out var mesh))
        {
            vertices.Clear();
            faces.Clear();
            Shape(id);
            if (vertices.Count == 0 || faces.Count == 0)
                throw new InvalidOperationException("缺少道具模型 " + id);
            mesh = new Mesh { name = id };
            mesh.SetVertices(vertices);
            mesh.subMeshCount = faces.Count;
            var mats = new Material[faces.Count];
            int i = 0;
            foreach (var f in faces)
            {
                mesh.SetTriangles(f.Value, i, false);
                mats[i++] = palette[(int)f.Key];
            }
            mesh.RecalculateBounds();
            mesh.RecalculateNormals();
            meshes.Add(id, mesh);
            finishes.Add(id, mats);
        }
        var g = new GameObject(id);
        g.transform.SetParent(parent, false);
        g.AddComponent<MeshFilter>().sharedMesh = mesh;
        var r = g.AddComponent<MeshRenderer>();
        if (id == "R09-A" && parent.GetComponent<Camera>())
        {
            var foreground = (Material[])finishes[id].Clone();
            for (int j = 0; j < foreground.Length; ++j)
            {
                if (foreground[j] == palette[(int)M.Brass]) foreground[j] = palette[(int)M.Copper];
                else if (foreground[j] == palette[(int)M.Gold]) foreground[j] = palette[(int)M.Rim];
            }
            r.sharedMaterials = foreground;
        }
        else r.sharedMaterials = finishes[id];
        r.shadowCastingMode = ShadowCastingMode.Off;
        return g.transform;
    }

    // 顺着轮廓线缝合相邻两层。索引共享使器身的法线在同一圈连续。
    void Join(M m, int n)
    {
        if (!faces.TryGetValue(m, out var t)) faces[m] = t = new List<int>();
        int a = vertices.Count - n * 2;
        for (int i = 0; i < n; ++i)
        {
            int j = (i + 1) % n;
            t.Add(a+i); t.Add(a+i+n); t.Add(a+j+n);
            t.Add(a+i); t.Add(a+j+n); t.Add(a+j);
        }
    }

    void Turn(M m, Vector3 p, float[] ry, float stretch = 1, int n = 20, int pleats = 0, float ripple = 0)
    {
        for (int j = 0; j < ry.Length; j += 2)
        {
            for (int i = 0; i < n; ++i)
            {
                float a = i * TAU / n;
                float r = ry[j] * (1 + ripple * Mathf.Sin(pleats * a));
                vertices.Add(p + P(Mathf.Cos(a) * r, ry[j+1], Mathf.Sin(a) * r * stretch));
            }
            if (j > 0) Join(m, n);
        }
    }

    void Ball(M m, Vector3 p, float x, float y, float z, int n = 12)
    {
        int k = n / 2;
        for (int j = 0; j <= k; ++j)
        {
            float a = Mathf.PI * ((float)j / k - .5f);
            for (int i = 0; i < n; ++i)
            {
                float t = TAU * i / n;
                vertices.Add(p + P(x * Mathf.Cos(a) * Mathf.Cos(t), y * Mathf.Sin(a), z * Mathf.Cos(a) * Mathf.Sin(t)));
            }
            if (j > 0) Join(m, n);
        }
    }

    void Rod(M m, Vector3 a, Vector3 b, float r, float end = -1, int n = 10)
    {
        var up = (b - a).normalized;
        if (up.sqrMagnitude < .5f) return;
        var x = Vector3.Cross(up, Mathf.Abs(up.z) < .9f ? F : U).normalized;
        var z = Vector3.Cross(x, up);
        if (end < 0) end = r;
        for (int j = 0; j < 4; j++)
        {
            Vector3 center = j < 2 ? a : b;
            float width = j == 1 ? r : j == 2 ? end : 0;
            for (int i = 0; i < n; ++i)
            {
                float t = TAU * i / n;
                vertices.Add(center + (x * Mathf.Cos(t) + z * Mathf.Sin(t)) * width);
            }
            if (j > 0) Join(m, n);
        }
    }

    void Arc(M m, Vector3 center, Vector3 x, Vector3 y, float tube, float from = 0, float to = 360, int count = 24)
    {
        var normal = Vector3.Cross(x, y).normalized;
        for (int j = 0; j <= count; ++j)
        {
            float a = Mathf.Lerp(from, to, (float)j/count) * Mathf.Deg2Rad;
            var radial = x * Mathf.Cos(a) + y * Mathf.Sin(a);
            var p = center + radial;
            var tangent = (y * Mathf.Cos(a) - x * Mathf.Sin(a)).normalized;
            var direction = Vector3.Cross(normal, tangent);
            for (int i = 0; i < 7; ++i)
            {
                float t = TAU * i / 7;
                vertices.Add(p + (normal * Mathf.Cos(t) + direction * Mathf.Sin(t)) * tube);
            }
            if (j > 0) Join(m, 7);
        }
    }

    void Box(M m, Vector3 p, float w, float h, float d, float angle = 0)
    {
        float edge = Mathf.Min(.009f, .17f * Mathf.Min(h, Mathf.Min(w, d)));
        var rot = Quaternion.Euler(0, angle, 0);
        for (int j = 0; j < 6; ++j)
        {
            bool cap = j == 0 || j == 5;
            bool slant = j == 1 || j == 4;
            float x = cap ? 0 : w/2 - (slant ? edge : 0);
            float z = cap ? 0 : d/2 - (slant ? edge : 0);
            float y = (h/2 - (cap || slant ? 0 : edge)) * (j < 3 ? -1 : 1);
            float cut = cap ? 0 : edge;
            void V(float u, float v) => vertices.Add(p + rot * P(u, y, v));
            V(x, z-cut); V(x-cut, z); V(-x+cut, z); V(-x, z-cut);
            V(-x, -z+cut); V(-x+cut, -z); V(x-cut, -z); V(x, -z+cut);
            if (j > 0) Join(m, 8);
        }
    }
}
