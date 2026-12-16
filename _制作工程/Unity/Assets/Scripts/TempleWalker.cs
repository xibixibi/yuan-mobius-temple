using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
#if !ENABLE_LEGACY_INPUT_MANAGER
using UnityEngine.InputSystem;
#endif

// 神殿结构白模：第一人称试走
// WASD 走 · 鼠标看 · Shift 跑 · 空格跳 · E 开关门 · P 显示或隐藏占位 · R 切换圣堂完好和残破 · Tab 选空间 · 数字 1-9、0 传送 · F1-F6 自动走动线 · F 手电 · 退格键回到上一个落脚点 · H 隐藏文字 · Esc 放开鼠标
[RequireComponent(typeof(CharacterController))]
public class TempleWalker : MonoBehaviour
{
    public TextAsset list;                 // 神殿清单.json：空间、视点、动线
    public Transform cam;
    public Light torch;
    public float walkSpeed = 3.2f, runSpeed = 6.5f, jumpHeight = 0.9f, mouseSensitivity = 0.12f;

    [Serializable] public class Room { public string n; public float x0, x1, y0, y1, z, h; }
    [Serializable] public class View { public string g, n; public float[] p; public float yaw; }
    [Serializable] public class Seg { public float[] p; }
    [Serializable] public class Route { public string n; public Seg[] s; public float[] z; }
    [Serializable] public class Lamp { public float[] p; public float r, i; }
    [Serializable] public class Door { public string n; public float a, u, w; public int g, m, o; public float[] p, v; [NonSerialized] public Transform t; [NonSerialized] public Collider c; [NonSerialized] public bool on; }
    [Serializable] public class Open { public float[] p; }      // x, y, 底, 顶, 半宽, 0 = 东西向的墙 1 = 南北向的墙
    [Serializable] public class Data { public Open[] opens; public Room[] rooms; public Lamp[] lamps; public View[] views; public Route[] routes; public Door[] doors; public View[] places; }

    Data data; CharacterController cc; float pitch, vy; bool hud = true; string place = ""; Vector3 safe; float safeYaw;
    readonly Dictionary<Transform, Door> doorOf = new Dictionary<Transform, Door>(); readonly List<GameObject> marks = new List<GameObject>(); readonly List<Collider> people = new List<Collider>(); readonly List<GameObject> whole = new List<GameObject>(); GameObject ruin; bool showMarks = true, ghost, broken, menu; Door aim;
    int rt = -1, sg, wp; GUIStyle big, small;      // 自动走动线
    string lastHit = "", hudShot, shotDir, keyLog; Vector3 keyFrom; readonly StringBuilder keys = new StringBuilder(); int first; float[] at; bool ruinFirst;

    static Vector3 V(float x, float y, float z) => new Vector3(x, z, y);      // 布局表是 z 朝上，Unity 是 y 朝上

    void Awake()
    {
        cc = GetComponent<CharacterController>(); data = JsonUtility.FromJson<Data>(list.text); Collect();
        var a = Environment.GetCommandLineArgs();
        for (int i = 0; i < a.Length - 1; i++) { if (a[i] == "-walktest") { string o; try { o = WalkTest(); } catch (Exception e) { o = "检查脚本出错 " + e; } File.WriteAllText(a[i + 1], o); Application.Quit(); enabled = false; return; } if (a[i] == "-hudshot") { hudShot = a[i + 1]; } if (a[i] == "-menu") menu = true; if (a[i] == "-ruin") ruinFirst = true; if (a[i] == "-view") first = int.Parse(a[i + 1]); if (a[i] == "-at") at = Array.ConvertAll(a[i + 1].Split(','), q => float.Parse(q, System.Globalization.CultureInfo.InvariantCulture)); if (a[i] == "-keytest") { keyLog = a[i + 1]; keyFrom = new Vector3(0, -999, 0); } if (a[i] == "-shots") shotDir = a[i + 1]; }
        Go(first); if (at != null) Place(V(at[0], at[1], at[2]), at[3]);
    }

    // ---------------------------------------------------------------- 门和占位
    void Collect()
    {
        var by = new Dictionary<string, Door>(); if (data.doors != null) foreach (var d in data.doors) by[d.n] = d;
        foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
        {
            if (by.TryGetValue(r.name, out var d)) { d.t = r.transform; d.c = r.GetComponent<Collider>(); doorOf[r.transform] = d; }
            if (r.name.EndsWith("_完好")) whole.Add(r.gameObject); else if (r.name.EndsWith("_残破")) { ruin = r.transform.parent.gameObject; broken = ruin.activeSelf; }
            if (r.name.EndsWith("_占位") || r.name.EndsWith("_掩体") || r.name.EndsWith("_路线")) { marks.Add(r.gameObject); if (r.name.EndsWith("_占位") && r.TryGetComponent<Collider>(out var c)) people.Add(c); }
        }
    }
    /// 自动走的时候，人物占位和门不挡路；all 为假时只放行机关门（检查用，平常开着的门照样算障碍）
    void Ghost(bool on, bool all) { ghost = on; foreach (var d in doorOf.Values) if (d.c && (all || d.m == 1)) d.c.enabled = !on; foreach (var c in people) c.enabled = !on; }
    void Toggle(Door k) { foreach (var d in doorOf.Values) if (d.g == k.g) { d.on = !d.on; StartCoroutine(Swing(d, d.on ? 1 : -1)); } }
    System.Collections.IEnumerator Swing(Door d, int s) { for (float q = 0; q < 1;) { float e = Mathf.Min(Time.deltaTime / .55f, 1 - q); q += e; d.t.RotateAround(d.t.position, Vector3.up, d.a * e * s); d.t.position += Vector3.up * (d.u * e * s); yield return null; } }

    /// 圣堂完好和残破二选一
    void Ruin(bool on) { broken = on; foreach (var g in whole) g.SetActive(!on); if (ruin) ruin.SetActive(on); Physics.SyncTransforms(); }
    void Menu(bool on) { menu = on; Cursor.lockState = on ? CursorLockMode.None : CursorLockMode.Locked; Cursor.visible = on; }
    void Place(Vector3 feet, float yaw) { cc.enabled = false; transform.SetPositionAndRotation(feet + Vector3.up * .05f, Quaternion.Euler(0, yaw, 0)); cc.enabled = true; Physics.SyncTransforms(); vy = 0; }
    void Go(int i) { if (i < data.views.Length) Go(data.views[i]); }
    void Go(View v) { rt = -1; Place(V(v.p[0], v.p[1], v.p[2]), v.yaw); pitch = 0; cam.localEulerAngles = Vector3.zero; safe = transform.position; safeYaw = v.yaw; }

    // ---------------------------------------------------------------- 键鼠：新旧两种输入都能用
#if ENABLE_LEGACY_INPUT_MANAGER
    static bool Hold(KeyCode k) => Input.GetKey(k);
    static bool Down(KeyCode k) => Input.GetKeyDown(k);
    static bool Click() => Input.GetMouseButtonDown(0);
    static Vector2 Look() => new Vector2(Input.GetAxisRaw("Mouse X"), Input.GetAxisRaw("Mouse Y")) * 20f;
#else
    static Key Map(KeyCode k) { if (k >= KeyCode.Alpha1 && k <= KeyCode.Alpha9) return Key.Digit1 + (k - KeyCode.Alpha1); if (k == KeyCode.Alpha0) return Key.Digit0; return (Key)Enum.Parse(typeof(Key), k.ToString()); }
    static bool Hold(KeyCode k) => Keyboard.current != null && Keyboard.current[Map(k)].isPressed;
    static bool Down(KeyCode k) => Keyboard.current != null && Keyboard.current[Map(k)].wasPressedThisFrame;
    static bool Click() => Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame;
    static Vector2 Look() => Mouse.current != null ? Mouse.current.delta.ReadValue() : Vector2.zero;
#endif

    void Update()
    {
        if (shotDir != null) { if (Time.frameCount == 8) { try { Shots(shotDir); } finally { Application.Quit(); } } return; }
        if (keyLog != null) { if (keyFrom.y < -900) keyFrom = transform.position; foreach (var k in new[] { KeyCode.W, KeyCode.Alpha4, KeyCode.F5, KeyCode.F, KeyCode.E, KeyCode.P, KeyCode.R, KeyCode.Tab, KeyCode.Backspace }) if (Down(k)) keys.Append($"{Time.time:F1} 秒收到 {k}，位置 {transform.position}，{Where()}，对着的门 {(aim != null ? aim.n : "无")}，占位还显示 {marks.FindAll(g => g.activeSelf).Count}，残破层 {(ruin && ruin.activeSelf ? "开" : "关")}，菜单 {(menu ? "开" : "关")}\n"); if (Time.time > 11) { File.WriteAllText(keyLog, $"起点 {keyFrom}\n{keys}终点 {transform.position}，{Where()}\n"); Application.Quit(); } }
        if (ruinFirst && Time.frameCount == 5) Ruin(true);
        if (hudShot != null) { QualitySettings.vSyncCount = 0; if (Time.frameCount == 89) Debug.Log($"TEMPLE 帧率 {89 / Time.unscaledTime:F0}，这一帧 {Time.unscaledDeltaTime * 1000:F1} 毫秒，{Screen.width}x{Screen.height}"); if (Time.frameCount == 90) ScreenCapture.CaptureScreenshot(hudShot); if (Time.frameCount == 130) Application.Quit(); }
        if (Down(KeyCode.Tab)) Menu(!menu);
        if (Click() && !menu) { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
        if (menu && Down(KeyCode.Escape)) Menu(false);
        else if (Down(KeyCode.Escape)) { if (Cursor.lockState != CursorLockMode.Locked && !Application.isEditor) Application.Quit(); Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }
        for (int i = 0; i < 10; i++) if (Down(i == 9 ? KeyCode.Alpha0 : KeyCode.Alpha1 + i)) Go(i);
        for (int i = 0; i < data.routes.Length; i++) if (Down(KeyCode.F1 + i)) { rt = i; sg = 0; StartSeg(); }
        if (Down(KeyCode.F) && torch) torch.enabled = !torch.enabled;
        if (Down(KeyCode.H)) hud = !hud;
        if (Down(KeyCode.P)) { showMarks = !showMarks; foreach (var g in marks) g.SetActive(showMarks); }
        aim = null; if (!ghost && Physics.Raycast(cam.position, cam.forward, out var look, 2.8f)) doorOf.TryGetValue(look.transform, out aim);
        if (aim != null && Down(KeyCode.E)) Toggle(aim);
        if (Down(KeyCode.R)) Ruin(!broken);
        if (Down(KeyCode.Backspace)) { rt = -1; Place(safe, safeYaw); }
        if (Cursor.lockState == CursorLockMode.Locked) { var d = Look() * mouseSensitivity; transform.Rotate(0, d.x, 0); pitch = Mathf.Clamp(pitch - d.y, -88, 88); cam.localEulerAngles = new Vector3(pitch, 0, 0); }

        float x = (Hold(KeyCode.D) ? 1 : 0) - (Hold(KeyCode.A) ? 1 : 0), z = (Hold(KeyCode.W) ? 1 : 0) - (Hold(KeyCode.S) ? 1 : 0);
        if (x != 0 || z != 0) rt = -1;
        if (ghost != rt >= 0) Ghost(rt >= 0, true);
        float sp = Hold(KeyCode.LeftShift) ? runSpeed : walkSpeed; Vector3 mv;
        if (rt >= 0) mv = Follow(sp, Time.deltaTime); else { mv = transform.right * x + transform.forward * z; if (mv.sqrMagnitude > 1) mv.Normalize(); mv *= sp; }
        Step(mv, Down(KeyCode.Space), Time.deltaTime);
        if (transform.position.y < -14f) Place(safe, safeYaw);
        else if (cc.isGrounded && Time.frameCount % 60 == 0) { safe = transform.position; safeYaw = transform.eulerAngles.y; }
        if (Time.frameCount % 10 == 0) place = Where();
    }

    void Step(Vector3 mv, bool jump, float dt)
    {
        if (cc.isGrounded) { if (vy < 0) vy = -3f; if (jump) vy = Mathf.Sqrt(jumpHeight * 2 * 9.81f); }
        vy -= 9.81f * dt; cc.Move((mv + Vector3.up * vy) * dt);
    }
    string Where()
    {
        var p = transform.position; Room b = null; float area = 1e9f;
        foreach (var r in data.rooms) if (p.x > r.x0 && p.x < r.x1 && p.z > r.y0 && p.z < r.y1 && p.y > r.z - 1.2f && p.y < r.z + r.h) { float q = (r.x1 - r.x0) * (r.y1 - r.y0); if (q < area) { area = q; b = r; } }
        return b != null ? b.n : p.y < -5 ? "暗渠、溪谷" : "室外";
    }

    // ---------------------------------------------------------------- 动线
    Vector3 Pt(int s, int i) { var p = data.routes[rt].s[s].p; return new Vector3(p[i * 3], 0, p[i * 3 + 1]); }
    int Count(int s) => data.routes[rt].s[s].p.Length / 3;
    void StartSeg() { var a = Pt(sg, 0); float yaw = 0; if (Count(sg) > 1) { var d = Pt(sg, 1) - a; yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg; } a.y = data.routes[rt].z[sg]; Place(a, yaw); wp = 1; pitch = 0; cam.localEulerAngles = Vector3.zero; }
    Vector3 Follow(float sp, float dt)
    {
        while (wp < Count(sg)) { var d = Pt(sg, wp) - transform.position; d.y = 0; if (d.magnitude < .16f) { wp++; continue; } var dir = d.normalized; transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(dir), 200 * dt); return dir * Mathf.Min(sp, d.magnitude / dt); }
        if (++sg < data.routes[rt].s.Length) StartSeg(); else rt = -1;
        return Vector3.zero;
    }
    void OnControllerColliderHit(ControllerColliderHit h) { if (h.normal.y < .5f) lastHit = h.collider.name; }

    /// 自动试走：不等画面，直接按 0.02 秒一步把每条动线走完，卡住、掉下去都记下来
    string WalkTest()
    {
        var o = new StringBuilder(); int bad = 0; float dt = .02f; Ghost(true, false); Physics.SyncTransforms(); int lost = 0; foreach (var d in data.doors) if (d.t == null) { lost++; o.Append("找不到门 " + d.n + "\n"); } bad += lost; o.Append($"门 {data.doors.Length} 扇，占位 {marks.Count} 件\n");
        for (int pass = 0; pass < 2; pass++) { if (pass == 1) { Ruin(true); o.Append("换成残破的圣堂，再走神子和信众两条\n"); }
        for (rt = 0; rt < (pass == 0 ? data.routes.Length : 2); rt++)
            for (sg = 0; sg < data.routes[rt].s.Length; sg++)
            {
                StartSeg(); for (int i = 0; i < 30; i++) Step(Vector3.zero, false, dt);
                float len = 0, stuck = 0, air = 0, y0 = transform.position.y; var last = transform.position; o.Append($"{data.routes[rt].n}#{sg} 起 {last.x:F1},{last.z:F1},{last.y:F2}");
                int n = Count(sg); bool fail = false; int hz = 0; float airTop = 0;
                for (int w = wp; w < n; w++)
                {
                    stuck = 0; float best = 1e9f;
                    while (true)
                    {
                        var d = Pt(sg, w) - transform.position; d.y = 0; if (d.magnitude < .16f) break;
                        Step(d.normalized * Mathf.Min(walkSpeed, d.magnitude / dt), false, dt); len += new Vector2(transform.position.x - last.x, transform.position.z - last.z).magnitude; last = transform.position;
                        if (cc.isGrounded) { if (air > .25f && airTop - transform.position.y > .6f) { bad++; o.Append($"\n   掉落 {airTop - transform.position.y:F2} 米，在 {last.x:F2},{last.z:F2},{last.y:F2}"); } air = 0; airTop = transform.position.y; } else air += dt;
                        if (d.magnitude < best - .02f) { best = d.magnitude; stuck = 0; } else stuck += dt;
                        if (stuck > 1.5f || transform.position.y < -20) { bad++; fail = true; o.Append($"\n   卡住：去第 {w} 点 {Pt(sg, w).x:F2},{Pt(sg, w).z:F2}，停在 {last.x:F2},{last.z:F2},{last.y:F2}，挡住的是 {lastHit}"); Place(new Vector3(Pt(sg, w).x, Mathf.Max(last.y, -9) + .4f, Pt(sg, w).z), 0); for (int i = 0; i < 30; i++) Step(Vector3.zero, false, dt); break; }
                    }
                    float ez = data.routes[rt].s[sg].p[w * 3 + 2]; if (ez < 900 && Mathf.Abs(ez - transform.position.y) > .5f) { bad++; if (++hz < 4) o.Append($"\n   高度不对：第 {w} 点应为 {ez:F2}，实际 {transform.position.y:F2}"); }
                }
                o.Append($" 止 {transform.position.x:F1},{transform.position.z:F1},{transform.position.y:F2} 全长 {len:F0} 米 {(fail ? "没走通" : "走通")}\n");
            }
        }
        Ruin(false); rt = -1; o.Append(PlaceTest(ref bad)); o.Append(DoorTest(ref bad)); o.Append(FloorTest(ref bad)); o.Append(LeakTest()); o.Append("问题合计 " + bad + "\n"); return o.ToString();
    }
    /// Tab 菜单里的每个落脚点：站得稳，不卡在东西里，不掉下去
    string PlaceTest(ref int bad)
    {
        var o = new StringBuilder(); int ok = 0;
        foreach (var v in data.places) { var a = V(v.p[0], v.p[1], v.p[2]); Place(a, v.yaw); for (int i = 0; i < 60; i++) Step(Vector3.zero, false, .02f); var d = transform.position - a; var b = transform.position; var mv = transform.forward * walkSpeed; for (int i = 0; i < 15; i++) Step(mv, false, .02f); float go = (transform.position - b).magnitude; if (cc.isGrounded && new Vector2(d.x, d.z).magnitude < .12f && Mathf.Abs(d.y) < .25f && go > .5f) ok++; else { bad++; o.Append($"落脚点不对 {v.n}：水平偏 {new Vector2(d.x, d.z).magnitude:F2}，高度差 {d.y:F2}，往前只走了 {go:F2}\n"); } }
        return $"落脚点 {data.places.Length} 个，对的 {ok}\n" + o;
    }
    /// 每扇门：开着的时候门洞是空的，关上的时候门洞被盖住；两种状态都试
    string DoorTest(ref int bad)
    {
        var o = new StringBuilder(); int ok = 0; cc.enabled = false; foreach (var d in doorOf.Values) if (d.c) d.c.enabled = true;
        void Turn(Door k, int s) { foreach (var d in doorOf.Values) if (d.g == k.g) { d.t.RotateAround(d.t.position, Vector3.up, d.a * s); d.t.position += Vector3.up * (d.u * s); } Physics.SyncTransforms(); }
        int Cover(Door k) { int h = 0; var c = V(k.p[0], k.p[1], k.p[2]); var v = V(k.v[0], k.v[1], 0); var x = Vector3.Cross(Vector3.up, v); foreach (float f in new[] { -.33f, -.15f, .15f, .33f }) { foreach (var q in Physics.SphereCastAll(c + Vector3.up * .62f + x * (f * k.w) - v * .95f, .09f, v, 1.9f)) if (doorOf.TryGetValue(q.transform, out var d) && d.g == k.g) { h++; break; } } return h; }
        var seen = new HashSet<int>();
        foreach (var k in data.doors)
        {
            if (k.t == null || !seen.Add(k.g)) continue; int a = Cover(k); Turn(k, 1); int b = Cover(k); Turn(k, -1); int open = k.o == 1 ? a : b, shut = k.o == 1 ? b : a;
            if (open == 0 && (shut == 4 || k.u > 0 && shut > 0)) ok++; else { bad++; o.Append($"门不对 {k.n}：开着挡 {open}/4，关上盖住 {shut}/4\n"); }
        }
        cc.enabled = true; return $"\n门洞检查：{seen.Count} 处，对的 {ok}\n" + o;
    }
    /// 漏缝检查：在每个空间里往四面八方打射线，没有经过任何门窗洞口就跑出去的，列出来人工看
    string LeakTest()
    {
        var o = new StringBuilder("\n漏缝检查（空间：射线数，没经过洞口就跑出去的）\n"); cc.enabled = false; var open = new HashSet<string> { "杂役院", "南广场", "大台阶" }; const int N = 700; const float m = 2.2f;
        foreach (var r in data.rooms)
        {
            if (open.Contains(r.n)) continue; int n = 0, leak = 0; var odd = new Dictionary<string, int>(); var eg = new Dictionary<string, string>();
            float ix = Mathf.Min(1.1f, (r.x1 - r.x0) * .5f), iy = Mathf.Min(1.1f, (r.y1 - r.y0) * .5f); for (float x = r.x0 + ix; x < r.x1 - .3f; x += 2.3f) for (float y = r.y0 + iy; y < r.y1 - .3f; y += 2.3f) foreach (float up in new[] { 1.5f, Mathf.Min(r.h - .4f, 3.6f) })
            {
                var a = new Vector3(x, r.z + up, y); if (Physics.CheckSphere(a, .12f)) continue; Physics.queriesHitBackfaces = true; bool inside = Physics.Raycast(a, new Vector3(.03f, 1, .02f), out var up1, 300) && up1.normal.y > 0 || Physics.Raycast(a, new Vector3(1, .02f, .03f), out var up2, 300) && up2.normal.x > 0; Physics.queriesHitBackfaces = false; if (inside) continue;
                for (int i = 0; i < N; i++)
                {
                    float v = 1 - 2 * (i + .5f) / N, s = Mathf.Sqrt(1 - v * v), g = i * 2.399963f; var d = new Vector3(s * Mathf.Cos(g), v, s * Mathf.Sin(g)); n++; bool hit = Physics.Raycast(a, d, out var h, 4000); var e = hit ? h.point : a + d * 4000;
                    if (hit && e.x > r.x0 - m && e.x < r.x1 + m && e.z > r.y0 - m && e.z < r.y1 + m && e.y > r.z - 1.2f) continue;
                    bool legal = false; foreach (var q in data.opens) { var p = q.p; float den = p[5] < .5f ? d.z : d.x; if (Mathf.Abs(den) < 1e-4f) continue; float t = ((p[5] < .5f ? p[1] - a.z : p[0] - a.x)) / den; if (t <= 0 || t > (e - a).magnitude) continue; var c = a + d * t; if (c.y > p[2] - .6f && c.y < p[3] + .6f && Mathf.Abs(p[5] < .5f ? c.x - p[0] : c.z - p[1]) < p[4] + .6f) { legal = true; break; } }
                    if (legal) continue; leak++; string k = hit ? h.collider.name : "天空"; odd.TryGetValue(k, out int cnt); odd[k] = cnt + 1; if (cnt == 0) eg[k] = $"从 {a.x:F1},{a.z:F1},{a.y:F1} 朝 {d.x:F2},{d.z:F2},{d.y:F2} 到 {e.x:F1},{e.z:F1},{e.y:F1}";
                }
            }
            if (leak == 0) { o.Append($"{r.n}：{n}，0\n"); continue; }
            o.Append($"{r.n}：{n}，{leak}"); var ks = new List<string>(odd.Keys); ks.Sort((a, b) => odd[b].CompareTo(odd[a])); for (int i = 0; i < Mathf.Min(4, ks.Count); i++) o.Append($"\n      {ks[i]} ×{odd[ks[i]]}，{eg[ks[i]]}"); o.Append("\n");
        }
        cc.enabled = true; return o.ToString();
    }
    /// 地面查漏：每个空间按 0.5 米网格往下打线，地面高度不对的列出来
    string FloorTest(ref int bad)
    {
        var o = new StringBuilder("\n地面查漏（空间：取样数，落在地面高度的比例，其余高度）\n"); cc.enabled = false;
        foreach (var r in data.rooms)
        {
            int n = 0, ok = 0; var odd = new Dictionary<string, int>();
            for (float x = r.x0 + .8f; x < r.x1 - .7f; x += .5f) for (float y = r.y0 + .8f; y < r.y1 - .7f; y += .5f)
            {
                n++; string k = "空"; bool solid = false; if (Physics.Raycast(new Vector3(x, r.z + 1.7f, y), Vector3.down, out var h, 60)) { if (Mathf.Abs(h.point.y - r.z) < .1f) { ok++; continue; } k = (Mathf.Round(h.point.y * 2) / 2).ToString("F1") + " " + h.collider.name; }
                if (k == "空") { Physics.queriesHitBackfaces = true; solid = Physics.Raycast(new Vector3(x, r.z + 1.7f, y), Vector3.up, out var u, 60) && u.normal.y > 0; Physics.queriesHitBackfaces = false; if (solid) k = "在实体内"; }
                odd.TryGetValue(k, out int c); odd[k] = c + 1; if (k == "空" || k.Contains("地形")) { bad++; if (c == 0) o.Append($"[{k} 首见 {x:F1},{y:F1}] "); }
            }
            o.Append($"{r.n}：{n}，{100f * ok / Mathf.Max(1, n):F0}%"); var ks = new List<string>(odd.Keys); ks.Sort((a, b) => odd[b].CompareTo(odd[a])); for (int i = 0; i < Mathf.Min(5, ks.Count); i++) o.Append($" | {ks[i]} ×{odd[ks[i]]}"); o.Append("\n");
        }
        cc.enabled = true; return o.ToString();
    }
    /// 每个视点拍一张；第二个参数文件夹里有 cams.txt 就按里面的机位拍（名字 x y z 看向x 看向y 看向z 视角）
    void Shots(string dir)
    {
        Directory.CreateDirectory(dir); var c = cam.GetComponent<Camera>(); var rtx = new RenderTexture(1920, 1080, 24) { antiAliasing = 4 }; var t = new Texture2D(1920, 1080, TextureFormat.RGB24, false); cc.enabled = false; cam.SetParent(null);
        void Snap(string n) { c.targetTexture = rtx; for (int i = 0; i < 3; i++) c.Render(); RenderTexture.active = rtx; t.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0); t.Apply(); File.WriteAllBytes(Path.Combine(dir, n + ".png"), t.EncodeToPNG()); }
        var f = Path.Combine(dir, "cams.txt"); if (File.Exists(f)) { foreach (var l in File.ReadAllLines(f)) { var q = l.Split(' '); if (q.Length < 8) continue; float P(int i) => float.Parse(q[i], System.Globalization.CultureInfo.InvariantCulture); var a = V(P(1), P(2), P(3)); cam.position = a; cam.rotation = Quaternion.LookRotation(V(P(4), P(5), P(6)) - a); c.fieldOfView = P(7); if (torch) torch.enabled = q.Length > 8; Ruin(q[0].Contains("残破")); Snap(q[0]); } return; }
        for (int i = 0; i < data.views.Length; i++) { var v = data.views[i]; cam.SetPositionAndRotation(V(v.p[0], v.p[1], v.p[2] + 1.5f), Quaternion.Euler(0, v.yaw, 0)); Snap($"{i + 1:00}_{v.n}"); }
    }

    void PlaceMenu(float k)
    {
        GUI.color = new Color(0, 0, 0, .72f); GUI.DrawTexture(new Rect(0, 0, Screen.width, Screen.height), Texture2D.whiteTexture); GUI.color = Color.white; var b = new GUIStyle(GUI.skin.button) { fontSize = Mathf.RoundToInt(22 * k) };
        GUI.Label(new Rect(110 * k, 60 * k, 900 * k, 60 * k), "去哪里（Tab 或 Esc 关掉）", big); string g = null; float x = -320 * k, y = 0;
        foreach (var v in data.places) { if (v.g != g) { g = v.g; x += 430 * k; y = 190 * k; GUI.Label(new Rect(x, 140 * k, 380 * k, 40 * k), g, small); } if (GUI.Button(new Rect(x, y, 380 * k, 40 * k), v.n, b)) { Go(v); Menu(false); } y += 47 * k; }
    }
    void OnGUI()
    {
        if (!hud && !menu) return; float k = Screen.height / 1080f; if (small == null) { small = new GUIStyle(GUI.skin.label) { normal = { textColor = Color.white } }; big = new GUIStyle(small); } small.fontSize = Mathf.RoundToInt(20 * k); big.fontSize = Mathf.RoundToInt(34 * k);
        void L(float x, float y, string s, GUIStyle g) { var c = GUI.color; GUI.color = new Color(0, 0, 0, .65f); GUI.Label(new Rect(x + 1.5f, y + 1.5f, Screen.width, 60), s, g); GUI.color = c; GUI.Label(new Rect(x, y, Screen.width, 60), s, g); }
        if (menu) { PlaceMenu(k); return; }
        L(18 * k, 12 * k, place, big); if (rt >= 0) L(18 * k, 56 * k, "自动走：" + data.routes[rt].n + "（按 WASD 停下）", small);
        L(18 * k, Screen.height - 92 * k, "WASD 走 · 鼠标看 · Shift 跑 · 空格跳 · E 开关门 · P 显示或隐藏占位 · R 圣堂完好或残破 · F 手电 · 退格键 退回 · H 隐藏文字 · Esc 放开鼠标，再按一次退出", small);
        L(18 * k, Screen.height - 64 * k, "Tab 选空间  1 寝殿  2 大楼梯  3 餐厅  4 圣堂  5 正门和大台阶  6 纪念厅  7 内部厅  8 杂役院  9 墓窖  0 溪谷出口", small);
        L(18 * k, Screen.height - 36 * k, "自动走动线：F1 神子  F2 信众  F3 神职  F4 送货  F5 逃亡  F6 诱饵", small);
        if (place == "圣堂") L(18 * k, 56 * k, broken ? "残破（R 换回完好）" : "完好（R 换成残破）", small);
        if (aim != null) L(Screen.width * .5f - 60 * k, Screen.height * .56f, aim.m == 1 ? "E  机关门" : "E  开关门", small);
        if (Cursor.lockState != CursorLockMode.Locked) L(Screen.width * .5f - 130 * k, Screen.height * .5f, "点一下画面开始", big);
    }
}
