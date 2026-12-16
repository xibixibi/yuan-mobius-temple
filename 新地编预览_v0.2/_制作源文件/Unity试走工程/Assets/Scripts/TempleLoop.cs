using System.Collections.Generic; using System.Linq; using UnityEngine; using UnityEngine.Rendering;
// 整座神殿的翻面、门闩、灯光。翻面 = 每间房的“内容”沿中轴镜像，墙和门不动，仪轨牌只挪位置、字不翻
public class TempleLoop : MonoBehaviour
{
    public TextAsset data; public Transform temple, marks; public bool back; public int lap = 1; public bool unlocked; [System.NonSerialized] public LevelD L;
    readonly List<Transform> content = new List<Transform>(), signs = new List<Transform>(); readonly Dictionary<string, List<Light>> lights = new Dictionary<string, List<Light>>(); readonly Dictionary<Light, float> power = new Dictionary<Light, float>(); readonly List<Transform> leaves = new List<Transform>(); readonly List<GameObject> bar = new List<GameObject>(); readonly Dictionary<Light, Color> col = new Dictionary<Light, Color>(); HashSet<string> near = new HashSet<string>(); float open;
    static readonly Color Amber = new Color(1, .60f, .30f), Moon = new Color(.60f, .72f, 1);
    public void Init()
    {
        if (L != null) return; L = LevelD.Load(data);
        foreach (Transform room in temple)
        {
            string code = room.name.Substring(0, 3); lights[code] = new List<Light>(); Transform c = null;
            foreach (Transform g in room) { if (g.name.Contains("内容")) { content.Add(g); c = g; } else if (g.name.Contains("仪轨牌")) signs.Add(g); }
            foreach (var d in L.lights.Where(q => q.code == code && q.kind != "wick"))
            {
                var o = new GameObject("灯_" + d.kind); o.transform.position = new Vector3(d.x, d.z + (d.kind == "candle" ? .15f : 0), d.y); o.transform.SetParent(c, true); var l = o.AddComponent<Light>(); l.type = LightType.Point; l.shadows = LightShadows.None;
                float p = d.k; switch (d.kind) { case "chand": l.range = 15; p *= code == "R06" ? 17 : 14; break; case "hearth": l.range = 14; p = 24; break; case "lamp": l.range = 11; p *= 8; break; case "cluster": l.range = 7; p *= 2.4f; break; default: l.range = 6.5f; p *= 2.8f; break; }
                bool cold = code == "R13" || code == "R14"; l.color = cold && d.kind == "lamp" ? new Color(1, .86f, .62f) : Amber; col[l] = l.color; power[l] = p; l.intensity = 0; l.enabled = false; lights[code].Add(l);
            }
            Vector3 mid = new Vector3(0, 0, 0); var r = L.rooms.First(q => q.code == code); float h = Mathf.Min(r.z1 - r.z0, 8); int n = Mathf.Max(1, Mathf.RoundToInt((r.s1 - r.s0) / 13));
            for (int i = 0; i < n; i++)
            {
                var o = new GameObject("补光"); o.transform.position = new Vector3(0, r.z0 + h * .62f + .6f, -(r.s0 + (r.s1 - r.s0) * (i + .5f) / n)); o.transform.SetParent(room, true); var l = o.AddComponent<Light>(); l.type = LightType.Point; l.shadows = LightShadows.None; l.range = 17; bool cool = code == "R01" || code == "R03" || code == "R07" || code == "R13" || code == "R14" || code == "R15" || code == "R11";
                l.color = cool ? (code == "R13" || code == "R14" ? new Color(.36f, .66f, 1) : new Color(.56f, .58f, 1)) : new Color(1, .74f, .52f); col[l] = l.color; power[l] = code == "R06" ? 13 : (code == "R10" || code == "R09" || code == "R02" ? 4 : 8); l.intensity = 0; l.enabled = false; lights[code].Add(l);
            }
        }
        foreach (var t in temple.GetComponentsInChildren<Transform>(true)) { if (t.name.StartsWith("中枢大厅_门扇") || t.name.StartsWith("中枢大厅_门铁件")) if (Mathf.Abs(-t.position.z - 118.46f) < .1f) leaves.Add(t); if (t.name.StartsWith("中枢大厅_门闩")) bar.Add(t.gameObject); }
        Look();
    }
    void Awake() { Init(); }
    void Look()
    {
        RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogDensity = .011f; RenderSettings.fogColor = back ? new Color(.055f, .070f, .120f) : new Color(.095f, .070f, .085f);
        Shader.SetGlobalFloat("_YuanBack", back ? 1 : 0); Color sky = back ? new Color(.085f, .105f, .175f) : new Color(.135f, .110f, .150f), gr = back ? new Color(.035f, .045f, .085f) : new Color(.080f, .055f, .050f); var sh = new SphericalHarmonicsL2(); sh.AddAmbientLight((sky + gr) * .5f); sh.AddDirectionalLight(Vector3.up, sky - gr * .5f, .35f); sh.AddDirectionalLight(new Vector3(.8f, 0, .6f), sky * .35f, 1); sh.AddDirectionalLight(new Vector3(-.6f, 0, -.8f), sky * .18f, .6f); RenderSettings.ambientMode = AmbientMode.Custom; RenderSettings.ambientProbe = sh;
        foreach (var kv in col) kv.Key.color = back ? Color.Lerp(kv.Value, Moon, .82f) : kv.Value;
    }
    public void Flip()
    {
        back = !back; foreach (var c in content) { var s = c.localScale; s.x = -s.x; c.localScale = s; }
        foreach (var t in signs) { var p = t.localPosition; p.x = -p.x; t.localPosition = p; var q = t.localRotation; t.localRotation = new Quaternion(q.x, -q.y, -q.z, q.w); }
        if (marks) { var s = marks.localScale; s.x = -s.x; marks.localScale = s; }
        Look(); Physics.SyncTransforms();
    }
    public Vector3 Mir(Vector3 p) => back ? new Vector3(-p.x, p.y, p.z) : p;
    public void Unlock() { if (unlocked) return; unlocked = true; foreach (var g in bar) g.SetActive(false); }
    public bool showAll; readonly Dictionary<string, Renderer[]> rends = new Dictionary<string, Renderer[]>();
    public void SetRoom(int i)
    {
        if (i < 0) return; near = new HashSet<string>(L.rooms[i].adj.Split(' ')) { L.rooms[i].code }; var see = new HashSet<string>(near); foreach (var c in near) foreach (var q in L.rooms.First(r => r.code == c).adj.Split(' ')) see.Add(q);
        if (rends.Count == 0) foreach (Transform t in temple) rends[t.name.Substring(0, 3)] = t.GetComponentsInChildren<Renderer>(true); foreach (var kv in rends) { bool off = !showAll && !see.Contains(kv.Key); foreach (var r in kv.Value) r.forceRenderingOff = off; }     // 隔两间以外的不画
    }
    void Update()
    {
        foreach (var kv in lights) { bool on = near.Contains(kv.Key); foreach (var l in kv.Value) { l.intensity = Mathf.MoveTowards(l.intensity, on ? power[l] * (back ? .75f : 1) : 0, power[l] * Time.deltaTime * 2.5f); l.enabled = l.intensity > .01f; } }
        if (unlocked && open < 1) { float o = Mathf.Min(1, open + Time.deltaTime * .8f), a = (o - open) * 100; open = o; foreach (var t in leaves) t.RotateAround(t.position, Vector3.up, t.position.x > 0 ? a : -a); Physics.SyncTransforms(); }
    }
    public void OpenNow() { Unlock(); if (open < 1) { float a = (1 - open) * 100; open = 1; foreach (var t in leaves) t.RotateAround(t.position, Vector3.up, t.position.x > 0 ? a : -a); } Physics.SyncTransforms(); }
}
