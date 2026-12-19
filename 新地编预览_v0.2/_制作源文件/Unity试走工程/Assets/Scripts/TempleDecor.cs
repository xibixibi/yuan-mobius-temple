using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// 运行时才得知抽中的仪轨。把正文直接排进牌面，保留已有的金框与三枚灯芯。
public sealed class TempleDecor : IDisposable
{
    readonly TempleLoop temple;
    readonly Camera camera;
    readonly Transform root, gate, seal, lantern;
    readonly TextMesh[,] columns = new TextMesh[15, 3];
    readonly List<TextMesh> glyphs = new List<TextMesh>();
    readonly bool baked;
    readonly RelicArt held = new RelicArt();
    readonly Material lightInk, metal;
    readonly Mesh ring, bars;
    readonly Light goalLight;
    readonly Font font;
    int facing = -1;
    float clock;

    public TempleDecor(TempleLoop temple, Camera camera, Font serif, Font fallback, Font plaque = null)
    {
        this.temple = temple;
        this.camera = camera;
        baked = plaque;
        font = baked ? plaque : (serif ? serif : fallback);
        root = new GameObject("月光井与出口").transform;
        lightInk = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
        lightInk.SetColor("_BaseColor", new Color(1.05f, 1.58f, 2.15f));
        metal = new Material(Shader.Find("Universal Render Pipeline/Lit"));
        metal.SetColor("_BaseColor", new Color(.25f, .21f, .16f));
        metal.SetFloat("_Metallic", .65f);
        metal.SetFloat("_Smoothness", .42f);
        bars = Grille();
        gate = Ornament("旧铁栅", bars, metal);
        gate.position = new Vector3(0, -9.07f, -6.89f);
        ring = Seal();
        seal = Ornament("子环 · 光印", ring, lightInk);
        goalLight = seal.gameObject.AddComponent<Light>();
        goalLight.type = LightType.Point;
        goalLight.range = 3.5f;
        goalLight.color = new Color(.52f, .85f, 1);
        goalLight.shadows = LightShadows.None;
        lantern = held.Make("R09-A", camera.transform);
        lantern.localScale = Vector3.one * .306f;
        if (!baked) CreateSigns();
        Clear();
    }

    TextMesh CreateInk()
    {
        var label = new GameObject("戒文").AddComponent<TextMesh>();
        label.anchor = TextAnchor.MiddleCenter;
        label.alignment = TextAlignment.Center;
        label.fontSize = baked ? 0 : 60;
        label.font = font;
        label.lineSpacing = .85f;
        label.color = new Color(.006f, .004f, .009f);
        var rend = label.GetComponent<MeshRenderer>();
        rend.sharedMaterial = font.material;
        rend.shadowCastingMode = ShadowCastingMode.Off;
        rend.receiveShadows = false;
        label.gameObject.SetActive(false);
        return label;
    }

    void CreateSigns()
    {
        for (int i = 0; i < 15; ++i)
        for (int col = 0; col < 3; ++col)
        {
            var label = CreateInk();
            label.transform.SetParent(temple.Sign(i), false);
            columns[i,col] = label;
        }
    }

    void DrawBakedSign(int room, string[] lines)
    {
        int cursor = 0;
        var sign = temple.Sign(room);
        for (int col = 0; col < lines.Length; ++col)
        {
            string text = lines[col].Replace(" ", "");
            float x = ((lines.Length-1)*.5f-col)*.185f;
            float line = Mathf.Min(.086f,.77f / Mathf.Max(1,text.Length));
            for (int index=0; index<text.Length; ++index)
            {
                if (cursor == glyphs.Count) glyphs.Add(CreateInk());
                var item = glyphs[cursor++];
                item.transform.SetParent(sign,false);
                item.transform.localRotation = Quaternion.identity;
                item.transform.localScale = Vector3.one;
                item.text = text[index].ToString();
                item.characterSize = .015f;
                item.gameObject.SetActive(true);
                Vector3 center = new Vector3(x,1.107f+((text.Length-1)*.5f-index)*line,-.033f);
                item.transform.localPosition = center;
                var renderer = item.GetComponent<Renderer>();
                float scale = Mathf.Clamp(line / .086f,.5f,1.15f);
                item.transform.localScale = Vector3.one*scale;
                item.transform.localPosition += center - sign.InverseTransformPoint(renderer.bounds.center);
            }
        }
        for (int i=cursor; i<glyphs.Count; ++i) glyphs[i].gameObject.SetActive(false);
    }

    public void Refresh(RiteDirector rites, JourneyState journey)
    {
        int room = rites.Room;
        string[] lines = rites.RulesFor(room, rites.LocalBack).Split('\n');
        if (baked) DrawBakedSign(room,lines);
        else for (int i = 0; i < 15; ++i)
        {
            for (int c = 0; c < 3; ++c)
            {
                var label = columns[i, c];
                bool visible = room == i && c < lines.Length;
                label.gameObject.SetActive(visible);
                if (!visible) continue;
                string s = lines[c].Replace(" ", "");
                label.text = string.Join("\n", s.ToCharArray());
                label.characterSize = Mathf.Min(.012f, .101f / Mathf.Max(1, s.Length));
                label.transform.localPosition = new Vector3(((lines.Length - 1) * .5f - c) * .185f, 1.107f, -.033f);
            }
        }
        seal.gameObject.SetActive(rites.InSub);
        if (rites.InSub) seal.position = rites.Goal + Vector3.up * (room == 1 ? .57f : .18f);
        gate.localPosition = new Vector3(0, journey.grille ? -6.45f : -9.07f, -6.89f);
    }

    public void Step(float dt, RiteDirector rites, JourneyState journey, int room, RelicBook book, float timeInRoom)
    {
        clock += dt;
        if (rites.InSub)
        {
            seal.localEulerAngles = new Vector3(0, clock * 18, 0);
            goalLight.intensity = 2.2f + Mathf.Sin(clock * 3) * .5f;
        }
        if (room == 13 && journey.grille)
            gate.position = Vector3.MoveTowards(gate.position, new Vector3(0, -6.45f, -6.89f), dt * 2);
        bool lit = book.Lit && !book.Moss;
        if (lantern.gameObject.activeSelf != lit) lantern.gameObject.SetActive(lit);
        if (!lit) return;
        if (facing != (book.WhiteFlame ? 1 : 0))
        {
            facing = book.WhiteFlame ? 1 : 0;
            held.SetBack(book.WhiteFlame);
        }
        float h = .40f * Mathf.Tan(.5f * camera.fieldOfView * Mathf.Deg2Rad);
        float lean = journey.settings.gentleMotion ? 0 : Mathf.Sin(clock * 1.83f) * .004f;
        lantern.localPosition = new Vector3(h * Mathf.Min(1.85f, camera.aspect * .78f), -h + .012f + lean, .4f);
        lantern.localRotation = Quaternion.Euler(0, 20, -3 + lean * 200);
    }

    public void Clear()
    {
        foreach (var item in glyphs) if (item) item.gameObject.SetActive(false);
        foreach (var label in columns) if (label) label.gameObject.SetActive(false);
        if (seal) seal.gameObject.SetActive(false);
        if (lantern) lantern.gameObject.SetActive(false);
    }

    Transform Ornament(string name, Mesh mesh, Material mat)
    {
        var go = new GameObject(name);
        go.transform.SetParent(root, false);
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var renderer = go.AddComponent<MeshRenderer>();
        renderer.sharedMaterial = mat;
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        return go.transform;
    }

    static Mesh Grille()
    {
        var points = new List<Vector3>();
        var indices = new List<int>();
        void Rail(Vector3 a, Vector3 b, float radius)
        {
            int first = points.Count;
            var x = Vector3.Cross((b - a).normalized, Vector3.forward);
            for (int i = 0; i < 8; i++)
            {
                float angle = Mathf.PI * i / 4;
                var offset = radius * (x * Mathf.Cos(angle) + Vector3.forward * Mathf.Sin(angle));
                points.Add(a + offset);
                points.Add(b + offset);
                int j = first + i * 2;
                int next = first + (i + 1) % 8 * 2;
                indices.AddRange(new[] { j, j + 1, next, next, j + 1, next + 1 });
            }
        }
        for (int i = -5; i <= 5; i++)
        {
            float x = i * .25f;
            Rail(new Vector3(x, -.16f, 0), new Vector3(x, 3.25f - x * x * .4f, 0), .033f);
        }
        foreach (float y in new[] { .2f, 1.04f, 2.25f })
            Rail(new Vector3(-1.35f, y, 0), new Vector3(1.35f, y, 0), .052f);
        var mesh = new Mesh { name = "十字栅条" };
        mesh.SetVertices(points);
        mesh.SetTriangles(indices, 0);
        mesh.RecalculateNormals();
        return mesh;
    }

    static Mesh Seal()
    {
        var points = new List<Vector3>();
        var indices = new List<int>();
        for (int loop = 0; loop < 3; loop++)
        {
            for (int i = 0; i <= 96; ++i)
            {
                float a = i * Mathf.PI / 48;
                float radius = loop == 0 ? .79f : loop == 1 ? .72f : .47f + .2f * Mathf.Cos(4 * a);
                Vector3 ray = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                int j = points.Count;
                points.Add(ray * radius);
                points.Add(ray * (radius + .013f));
                if (i < 96 && (loop != 1 || i % 4 != 0))
                    indices.AddRange(new[] { j, j + 2, j + 1, j + 1, j + 2, j + 3 });
            }
        }
        var mesh = new Mesh { name = "环中环" };
        mesh.SetVertices(points);
        mesh.SetTriangles(indices, 0);
        mesh.RecalculateNormals();
        return mesh;
    }

    public void Dispose()
    {
        foreach (var item in glyphs) if (item) Object.Destroy(item.gameObject);
        foreach (var label in columns) if (label) Object.Destroy(label.gameObject);
        if (lantern) Object.Destroy(lantern.gameObject);
        if (root) Object.Destroy(root.gameObject);
        held.Dispose();
        Object.Destroy(metal);
        Object.Destroy(lightInk);
        Object.Destroy(ring);
        Object.Destroy(bars);
    }
}
