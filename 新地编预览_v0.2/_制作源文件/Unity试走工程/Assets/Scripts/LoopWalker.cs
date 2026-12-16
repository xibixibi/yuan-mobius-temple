using System; using System.IO; using System.Linq; using System.Text; using UnityEngine; using UnityEngine.Rendering;
// 第一人称试走。速度照机制策划案 v0.2：走 2.6，蹲 1.5，跑 4.2 米每秒
[RequireComponent(typeof(CharacterController))]
public class LoopWalker : MonoBehaviour
{
    public Transform cam; public Light torch; public TempleLoop T; public GameObject routes;
    CharacterController cc; float pitch, vy, hold, msgT, fade; bool hud = true, fly, crouch, showMarks; string hit = "", shots, msg = ""; Vector3 safe; float safeYaw; int room = 0, lampAt = 0; GUIStyle big, small, mid; int shotI = -1, shotF; RenderTexture rt; float shotT, testDt, hsT; string hs, fps = ""; int hsN, hsS;
    static Vector3 V(float x, float s, float z) => new Vector3(x, z, -s);
    void Awake()
    {
        var a = Environment.GetCommandLineArgs(); bool auto = Array.IndexOf(a, "-walktest") > 0 || Array.IndexOf(a, "-shots") > 0; try { cc = GetComponent<CharacterController>(); T.Init(); routes.SetActive(false); Go(0); } catch (Exception e) { Debug.LogException(e); if (auto) Application.Quit(2); enabled = false; return; }
        for (int i = 0; i < a.Length - 1; i++) { if (a[i] == "-walktest") { string o; try { o = Test(); } catch (Exception e) { o = "出错 " + e; } File.WriteAllText(a[i + 1], o); Application.Quit(); enabled = false; return; } if (a[i] == "-hudshot") { hs = a[i + 1]; QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; } if (a[i] == "-shots") { shots = a[i + 1]; T.OpenNow(); hud = false; } }
    }
    void Place(Vector3 p, float yaw) { cc.enabled = false; transform.SetPositionAndRotation(p + Vector3.up * .05f, Quaternion.Euler(0, yaw, 0)); Physics.SyncTransforms(); cc.enabled = !fly; vy = 0; }
    void Go(int i) { var r = T.L.rooms[i]; fly = false; T.showAll = false; var p = T.Mir(V(r.x, r.s, r.z)); float yw = T.back ? -r.yaw : r.yaw; Place(p, yw); pitch = 0; cam.localEulerAngles = Vector3.zero; safe = p; safeYaw = yw; room = i; T.SetRoom(i); }
    void Say(string s, float t = 3.5f) { msg = s; msgT = t; }
    void Size() { float h = crouch ? 1.02f : 1.62f; if (Mathf.Abs(cc.height - h) > .001f) { if (h > cc.height && Physics.CheckCapsule(transform.position + Vector3.up * .9f, transform.position + Vector3.up * 1.36f, .24f, ~4, QueryTriggerInteraction.Ignore)) { crouch = true; return; } cc.height = h; cc.center = Vector3.up * (h / 2); } }
    void Step(Vector3 mv, float dt) { if (cc.isGrounded && vy < 0) vy = -3; vy -= 9.81f * dt; cc.Move((mv + Vector3.up * vy) * dt); }
    bool Free(Vector3 p) => !Physics.CheckCapsule(p + Vector3.up * .55f, p + Vector3.up * 1.3f, .27f, ~4, QueryTriggerInteraction.Ignore);
    void FlipHere(bool rule)
    {
        T.Flip(); if (rule) T.lap++; var p = transform.position; if (!Free(p)) { p.x = -p.x; Place(p, transform.eulerAngles.y); } fade = 1; Say(T.back ? "翻到反面：门和墙没动，屋里的东西左右互换了" : "翻回正面");
    }
    void Use(bool down, bool held)
    {
        var p = transform.position; float s = -p.z; bool door = !T.unlocked && Mathf.Abs(p.x) < 1.6f && p.y < 2 && s > 115.6f && s < 121.5f, end = new Vector2(p.x, s - 8.5f).magnitude < 3.2f && p.y < -7; int lamp = -1; for (int i = 0; i < T.L.lamps.Length; i++) if ((T.Mir(T.L.lamps[i].P) - p).magnitude < 2.4f) lamp = i;
        tip = door ? (s < 118.46f ? "E　拨开门闩" : "门从另一边闩着。得绕到大厅那头去拨") : end ? "E　继续：沿月光井回寝殿，整座神殿翻面" : lamp >= 0 ? "按住 E　在灯龛主动翻面" : "";
        if (door && down) { if (s < 118.46f) { T.Unlock(); Say("门闩拨开了。上下两层从此连成一圈"); } else Say("拨不动。门闩在大厅那一侧"); }
        else if (end && down) { T.Flip(); T.lap++; fade = 1; Go(0); Say($"第 {T.lap} 圈。{(T.back ? "反面：还是这些房间，左右全反了" : "正面")}", 6); }
        else if (lamp >= 0) { hold = held ? hold + (testDt > 0 ? testDt : Time.deltaTime) : 0; if (hold > 1.2f) { hold = -99; FlipHere(true); } }
        if (!held) hold = 0;
    }
    string tip = "";
    void Bye() => Application.Quit();
    void Update()
    {
        if (shots != null) { Shots(); return; }
        if (hs != null)
        {
            hsT += Time.unscaledDeltaTime; hsN++; int[] R_ = { 0, 5, 3, 7, 13 }; if (hsT < .9f) hsN = 0; if (hsT > 2.4f) { fps += $"{T.L.rooms[R_[hsS]].name} {hsN / 1.5f:F0} 帧\n"; ScreenCapture.CaptureScreenshot(Path.Combine(hs, hsS + ".png")); hsS++; hsT = 0; if (hsS >= R_.Length) { File.WriteAllText(Path.Combine(hs, "fps.txt"), fps); hs = null; Invoke(nameof(Bye), .5f); return; } Go(R_[hsS]); if (hsS == 2) { routes.SetActive(true); showMarks = true; } if (hsS == 4) { T.Flip(); Go(R_[hsS]); } }
        }
        bool locked = Cursor.lockState == CursorLockMode.Locked; fade = Mathf.MoveTowards(fade, 0, Time.deltaTime * 1.2f); msgT -= Time.deltaTime;
        if (Input.GetMouseButtonDown(0)) { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
        if (Input.GetKeyDown(KeyCode.Escape)) { if (!locked) Application.Quit(); Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }
        for (int i = 0; i < 10; i++) if (Input.GetKeyDown(i == 9 ? KeyCode.Alpha0 : KeyCode.Alpha1 + i)) Go(i);
        if (Input.GetKeyDown(KeyCode.RightArrow)) Go((room + 1) % T.L.rooms.Length); if (Input.GetKeyDown(KeyCode.LeftArrow)) Go((room + T.L.rooms.Length - 1) % T.L.rooms.Length);
        if (Input.GetKeyDown(KeyCode.F)) torch.enabled = !torch.enabled; if (Input.GetKeyDown(KeyCode.H)) hud = !hud; if (Input.GetKeyDown(KeyCode.C)) crouch = !crouch; if (Input.GetKeyDown(KeyCode.R)) routes.SetActive(!routes.activeSelf); if (Input.GetKeyDown(KeyCode.M)) showMarks = !showMarks;
        if (Input.GetKeyDown(KeyCode.T)) FlipHere(false); if (Input.GetKeyDown(KeyCode.V)) { fly = !fly; cc.enabled = !fly; vy = 0; T.showAll = fly; T.SetRoom(room); } if (Input.GetKeyDown(KeyCode.Backspace)) { fly = false; Place(safe, safeYaw); }
        if (locked) { transform.Rotate(0, Input.GetAxisRaw("Mouse X") * 2.4f, 0); pitch = Mathf.Clamp(pitch - Input.GetAxisRaw("Mouse Y") * 2.4f, -88, 88); cam.localEulerAngles = new Vector3(pitch, 0, 0); }
        float x = (Input.GetKey(KeyCode.D) ? 1 : 0) - (Input.GetKey(KeyCode.A) ? 1 : 0), z = (Input.GetKey(KeyCode.W) ? 1 : 0) - (Input.GetKey(KeyCode.S) ? 1 : 0); bool run = Input.GetKey(KeyCode.LeftShift);
        Use(Input.GetKeyDown(KeyCode.E), Input.GetKey(KeyCode.E)); int w = T.L.Where(transform.position); if (w >= 0 && w != room) { room = w; T.SetRoom(w); }
        Size(); cam.localPosition = Vector3.MoveTowards(cam.localPosition, Vector3.up * (cc.height - .12f), Time.deltaTime * 2.4f);
        if (fly) { float u = (Input.GetKey(KeyCode.Space) ? 1 : 0) - (Input.GetKey(KeyCode.LeftControl) ? 1 : 0); transform.position += (cam.right * x + cam.forward * z + Vector3.up * u) * ((run ? 18 : 7) * Time.deltaTime); return; }
        Step(Vector3.ClampMagnitude(transform.right * x + transform.forward * z, 1) * (crouch ? 1.5f : run ? 4.2f : 2.6f), Time.deltaTime);
        if (transform.position.y < -16) Place(safe, safeYaw); else if (cc.isGrounded && Time.frameCount % 60 == 0) { safe = transform.position; safeYaw = transform.eulerAngles.y; }
    }
    void Shots()
    {
        int n = T.L.rooms.Length; var cm = cam.GetComponent<Camera>(); if (!rt) { rt = new RenderTexture(1600, 900, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); } shotF++; if (Time.time < shotT || shotF < 8) return; shotF = 0; shotT = Time.time + (shotI % 2 == 0 ? .1f : .8f);
        shotI++; int k = shotI / 2; if (shotI % 2 == 0) { if (k >= n * 2) { Application.Quit(); return; } if (k == n) T.Flip(); Go(k % n); cam.localPosition = Vector3.up * 1.5f; cam.localEulerAngles = new Vector3(-4, 0, 0); }
        else { var rq = new RenderPipeline.StandardRequest { destination = rt }; for (int q = 0; q < 3; q++) RenderPipeline.SubmitRenderRequest(cm, rq); RenderTexture.active = rt; var tx = new Texture2D(1600, 900, TextureFormat.RGB24, false); tx.ReadPixels(new Rect(0, 0, 1600, 900), 0, 0); tx.Apply(); File.WriteAllBytes(Path.Combine(shots, $"{k:00}.png"), tx.EncodeToPNG()); Destroy(tx); RenderTexture.active = null; }
    }
    void OnControllerColliderHit(ControllerColliderHit h) { if (h.normal.y < .5f) hit = h.collider.name; }
    string Test()
    {
        var o = new StringBuilder(); const float dt = .02f; var L = T.L;
        string Follow(string n, Vector3[] q, bool rev = false)
        {
            if (rev) q = q.Reverse().ToArray(); q = q.Select(T.Mir).ToArray(); Place(q[0], 0); for (int i = 0; i < 20; i++) Step(Vector3.zero, dt);
            for (int w = 1; w < q.Length; w++)
            {
                float best = 1e9f, stuck = 0; while (true) { var d = q[w] - transform.position; d.y = 0; if (d.magnitude < .16f) break; Step(d.normalized * Mathf.Min(2.6f, d.magnitude / dt), dt); if (d.magnitude < best - .02f) { best = d.magnitude; stuck = 0; } else stuck += dt; if (stuck > 1.5f || transform.position.y < -14) return $"{n}：没走通，停在 x{transform.position.x:F1} s{-transform.position.z:F1} 高{transform.position.y:F1}，第 {w}/{q.Length} 点，挡住的是 {hit}\n"; }
            }
            float dz = transform.position.y - q[q.Length - 1].y; return $"{n}：走通，{q.Length} 点，终点高差 {dz:F2}\n";
        }
        Vector3[] P(string n) { var p = L.paths.First(q => q.name == n).p; var v = new Vector3[p.Length / 3]; for (int i = 0; i < v.Length; i++) v[i] = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]); return v; }
        for (int f = 0; f < 2; f++)
        {
            o.Append(f == 0 ? "== 正面 ==\n" : "== 反面 ==\n"); for (int i = 0; i < L.rooms.Length; i++) { Go(i); for (int k = 0; k < 60; k++) Step(Vector3.zero, dt); bool ok = cc.isGrounded && Mathf.Abs(transform.position.y - L.rooms[i].z) < .25f; o.Append($"落脚 {L.rooms[i].name} {(ok ? "对" : "不对 " + transform.position)} 在 {(L.Where(transform.position) is int w && w >= 0 ? L.rooms[w].name : "外面")}\n"); }
            if (f == 0) o.Append(Follow("门闩没开时从楼梯下来", new[] { V(0, 119.9f, 0), V(0, 117.2f, 0) })); if (f == 0) { Place(V(0, 119.9f, 0), 0); Use(true, true); o.Append($"楼梯那侧按 E：{(T.unlocked ? "开了，不对" : "拨不动，对")}\n"); Place(V(0, 117.3f, 0), 0); Use(true, true); o.Append($"大厅这侧按 E：{(T.unlocked ? "拨开了，对" : "没反应，不对")}\n"); } T.OpenNow();
            foreach (var n in new[] { "一圈上层", "一圈下层", "头一回绕路", "奉献库支线", "西侧廊捷径", "竖井回大厅" }) o.Append(Follow(n, P(n))); foreach (var n in new[] { "一圈上层", "头一回绕路", "一圈下层" }) o.Append(Follow(n + "（倒着走）", P(n), true)); if (f == 0) { var sw = System.Diagnostics.Stopwatch.StartNew(); T.Flip(); o.Append($"翻面用时 {sw.ElapsedMilliseconds} 毫秒\n"); }
        }
        testDt = .02f; for (int i = 0; i < L.lamps.Length; i++) { var lp = T.Mir(L.lamps[i].P); var c = L.lamps[i]; Place(lp, 0); bool b0 = T.back; int l0 = T.lap, n = 0; hold = 0; while (T.back == b0 && n < 200) { Use(n == 0, true); n++; } o.Append($"灯龛 {c.label} 长按 {n * .02f:F2} 秒：{(T.back != b0 && T.lap == l0 + 1 ? "翻面，圈数加一，对" : "没翻，不对")}\n"); }
        { bool b0 = T.back; int l0 = T.lap; Place(V(0, 10.9f, -9), 0); Use(true, true); o.Append($"结算灯按 E：{(T.back != b0 && T.lap == l0 + 1 && room == 0 && transform.position.y > 12 ? "翻面并回到寝殿，对" : "不对 " + transform.position)}\n"); }
        return o.ToString();
    }
    void OnGUI()
    {
        if (fade > 0) { GUI.color = new Color(T.back ? .75f : 1, T.back ? .84f : .9f, T.back ? 1 : .72f, fade * .85f); GUI.DrawTexture(new Rect(0, 0, Screen.width, Screen.height), Texture2D.whiteTexture); GUI.color = Color.white; }
        if (!hud) return; float k = Screen.height / 1080f; if (small == null) { small = new GUIStyle(GUI.skin.label) { wordWrap = false, normal = { textColor = Color.white } }; big = new GUIStyle(small); mid = new GUIStyle(small) { alignment = TextAnchor.MiddleCenter }; } small.fontSize = Mathf.RoundToInt(21 * k); big.fontSize = Mathf.RoundToInt(36 * k); mid.fontSize = Mathf.RoundToInt(30 * k);
        void L_(float x, float y, string s, GUIStyle g, float w = -1, Color? c = null) { var r = new Rect(x, y, w < 0 ? Screen.width : w, 70 * k); GUI.color = new Color(0, 0, 0, .8f); GUI.Label(new Rect(r.x + 1.6f, r.y + 1.6f, r.width, r.height), s, g); GUI.color = c ?? Color.white; GUI.Label(r, s, g); GUI.color = Color.white; }
        if (showMarks) foreach (var m in T.L.marks) { var w = T.Mir(m.P); var d = w - cam.position; if (d.magnitude > 13 || Mathf.Abs(d.y) > 4 || Vector3.Dot(d, cam.forward) < .3f) continue; var q = cam.GetComponent<Camera>().WorldToScreenPoint(w); L_(q.x - 120 * k, Screen.height - q.y - 35 * k, "◆ " + m.label, new GUIStyle(small) { alignment = TextAnchor.MiddleCenter }, 240 * k, m.kind == "藏点" ? new Color(.55f, .8f, 1) : m.kind.EndsWith("A") ? new Color(.5f, .92f, .6f) : m.kind.EndsWith("C") ? new Color(1, .7f, .35f) : m.kind.Contains("灯") ? new Color(1, .84f, .45f) : Color.white); }
        var R = T.L.rooms[room]; L_(20 * k, 12 * k, $"{R.code} {R.name}", big, -1, new Color(1, .90f, .72f)); L_(20 * k, 62 * k, R.hook, small); L_(20 * k, 94 * k, $"第 {T.lap} 圈　{(T.back ? "反面" : "正面")}{(T.unlocked ? "" : "　大楼梯下口的门还闩着")}", small, -1, T.back ? new Color(.76f, .86f, 1) : new Color(1, .82f, .5f)); if (fly) L_(20 * k, 126 * k, "穿墙飞行：空格升，左 Ctrl 降，V 落地", small);
        L_(20 * k, Screen.height - 72 * k, "WASD 走 · 鼠标看 · Shift 跑 · C 蹲 · E 交互 · T 翻面 · R 显示路线 · M 显示道具和藏点 · F 手电 · V 穿墙 · 退格键 退回 · H 隐藏文字 · Esc 退出", small);
        L_(20 * k, Screen.height - 40 * k, "1 寝殿  2 净足所  3 长楼梯  4 餐厅  5 授课厅  6 圣堂  7 大楼梯  8 中枢大厅  9 厨房  0 石阶间   ← → 上一间、下一间", small);
        if (msgT > 0) L_(0, Screen.height * .68f, msg, mid, Screen.width, new Color(1, .93f, .78f)); else if (tip != "") L_(0, Screen.height * .68f, tip, mid, Screen.width); if (hold > 0) { GUI.color = new Color(1, .82f, .45f, .9f); GUI.DrawTexture(new Rect(Screen.width * .5f - 120 * k, Screen.height * .745f, 240 * k * Mathf.Clamp01(hold / 1.2f), 6 * k), Texture2D.whiteTexture); GUI.color = Color.white; }
        if (Cursor.lockState != CursorLockMode.Locked) L_(0, Screen.height * .5f - 35 * k, "点一下画面开始", mid, Screen.width);
    }
}
