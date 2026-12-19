using System.Collections.Generic; using System.IO; using System.Linq; using System.Text.RegularExpressions; using UnityEditor; using UnityEditor.SceneManagement; using UnityEngine; using UnityEngine.Rendering; using UnityEngine.Rendering.Universal;
class FbxIn : AssetPostprocessor { void OnPreprocessModel() { if (assetPath.Contains("默认导入")) return; var m = (ModelImporter)assetImporter; m.isReadable = true; m.importTangents = ModelImporterTangents.None; m.importAnimation = false; m.importCameras = false; m.importLights = false; m.addCollider = false; m.animationType = ModelImporterAnimationType.None; m.meshCompression = ModelImporterMeshCompression.Low; m.generateSecondaryUV = false; m.swapUVChannels = false; } }
public static class LoopBuilder
{
    const string D = "Assets/新地编/";
    // 这些不挡人（和走查脚本同一份名单）
    static readonly string[] Skip = { "门铁", "火", "烛", "蜡", "灯", "字", "题", "链", "帘", "帐", "毯", "旗", "水", "白沫", "苔", "纸", "书", "巾", "布", "床单", "干草", "玻璃", "徽", "镇纸", "粉笔", "领用单", "匣", "鞋", "铃", "盘", "碗", "杯", "刀", "瓜", "面包", "铜锅", "银针", "绳", "吊", "木夹", "果", "残页", "花格", "旗杆", "供器", "金线", "基层" }, Keep = { "地面", "台阶", "铜栅", "木桥", "平台", "木板桥", "门闩" };
    static Dictionary<string, Material> mats = new Dictionary<string, Material>(); static Dictionary<string, Color> cols = new Dictionary<string, Color>();
    static readonly string[] Metal = { "黄铜", "旧金", "古铜", "红铜", "银", "铁" };
    static Material Mat(string n)
    {
        if (mats.TryGetValue(n, out var m)) return m; Color c = cols.TryGetValue(n, out var q) ? q : Color.gray; bool glow = false; Color e = Color.black; float smooth = .1f; int mode = -1; float course = .46f, block = 1.02f, joint = .012f;
        switch (n)
        {
            case "火苗": case "灯火": glow = true; e = new Color(1, .52f, .16f) * 7; break; case "炉火": glow = true; e = new Color(1, .36f, .08f) * 6; break; case "磷光": glow = true; e = new Color(.2f, 1, .65f) * 2; break; case "水帘": glow = true; e = new Color(.16f, .62f, .72f) * 1.1f; break; 
            case "墙石": mode = 0; break; case "弧墙石": mode = 1; break; case "线脚石": case "整石": case "潮石": mode = 2; course = .62f; joint = .008f; break; case "拱顶石": mode = 2; course = .34f; break; case "暗渠砖": mode = 0; course = .17f; block = .44f; break; case "圆室砖": mode = 1; course = .17f; block = .44f; break; case "砖拱": mode = 2; course = .17f; break;
            case "橡木": case "橡木Z": case "橡木Y": case "梁木": case "浅木": mode = 4; smooth = .22f; break;
            default: mode = Metal.Contains(n) ? -1 : 3; smooth = n.Contains("湿") || n.Contains("院子") || n.Contains("水") ? .55f : .12f; break;
        }
        if (n.EndsWith("窗") || n == "玫瑰" || n == "星穹")
        {
            m = new Material(Shader.Find("Yuan/Glass")); void G(Color a, Color b, Color d, float pw, float cell) { m.SetColor("_A", a); m.SetColor("_B", b); m.SetColor("_C", d); m.SetFloat("_Power", pw); m.SetFloat("_Cell", cell); }
            if (n == "南窗" || n == "玫瑰") G(new Color(1, .72f, .36f), new Color(1, .50f, .26f), new Color(1, .90f, .66f), n == "玫瑰" ? 4.2f : 3.4f, .42f); else if (n == "课窗") G(new Color(1, .90f, .72f), new Color(.92f, .86f, .80f), new Color(1, .95f, .84f), 2.4f, .30f); else if (n == "暖窗") G(new Color(1, .70f, .34f), new Color(1, .52f, .30f), new Color(1, .86f, .60f), 2.4f, .32f); else if (n == "星穹") { G(new Color(.012f, .026f, .13f).gamma, new Color(.006f, .012f, .06f).gamma, new Color(.8f, .88f, 1), 1.3f, 1); m.SetFloat("_Mode", 1); } else G(new Color(.50f, .60f, 1), new Color(.80f, .62f, .95f), new Color(.88f, .90f, 1), 1.7f, .34f);
        }
        else if (mode >= 0) { m = new Material(Shader.Find("Yuan/Stone")); m.SetColor("_A", c * 1.16f); m.SetColor("_B", c * new Color(.72f, .74f, .86f)); m.SetFloat("_Mode", mode); m.SetFloat("_Course", course); m.SetFloat("_Block", block); m.SetFloat("_Joint", joint); m.SetFloat("_Smooth", smooth); if (n.Contains("水")) { m.SetColor("_A", new Color(.02f, .07f, .085f)); m.SetColor("_B", new Color(.015f, .05f, .07f)); m.SetFloat("_Smooth", .92f); } }
        else { m = new Material(Shader.Find("Universal Render Pipeline/Lit")); m.SetColor("_BaseColor", c); bool me = Metal.Contains(n); m.SetFloat("_Metallic", me ? .45f : 0); m.SetFloat("_Smoothness", me ? .5f : .1f); if (me) m.SetColor("_BaseColor", c * .62f); if (glow) { m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", e); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; } }
        m.name = n; AssetDatabase.CreateAsset(m, D + "材质/" + n + ".mat"); mats[n] = m; return m;
    }
    const string S = "Assets/Scenes/圆与莫比乌斯环.unity";

    [MenuItem("圆/重建可玩原型场景")]
    public static void MakeScene()
    {
        mats.Clear();
        cols.Clear();
        foreach (var model in new[] { "整座神殿.fbx", "位置点与路线.fbx" })
        {
            if (File.Exists(D + model)) continue;
            string source = Path.GetFullPath(Path.Combine("..", "..", "模型", "FBX", model));
            if (!File.Exists(source) || new FileInfo(source).Length < 1024)
                throw new FileNotFoundException("请先获取项目内的 FBX 资源。", source);
            File.Copy(source, D + model);
        }
        Directory.CreateDirectory(D + "材质"); AssetDatabase.Refresh(); foreach (Match k in Regex.Matches(File.ReadAllText(D + "colors.json"), "\"([^\"]+)\": \\[([^\\]]+)\\]")) { var v = k.Groups[2].Value.Split(',').Select(s => float.Parse(s, System.Globalization.CultureInfo.InvariantCulture)).ToArray(); cols[k.Groups[1].Value] = new Color(v[0], v[1], v[2]).gamma; }
        var rd = AssetDatabase.LoadAssetAtPath<Object>("Assets/Settings/PC_Renderer.asset"); Debug.Log("LOOP renderer " + rd);
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var pf = AssetDatabase.LoadAssetAtPath<GameObject>(D + "整座神殿.fbx"); var go = (GameObject)PrefabUtility.InstantiatePrefab(pf); go.name = "整座神殿"; int nc = 0, nr = 0; long tri = 0;
        var log = new System.Text.StringBuilder(); log.Append($"LOOP 根 {go.transform.localEulerAngles} {go.transform.localScale}\n");
        foreach (Transform r in go.transform) { var b = new Bounds(); bool first = true; foreach (var q in r.GetComponentsInChildren<Renderer>()) { if (first) { b = q.bounds; first = false; } else b.Encapsulate(q.bounds); } log.Append($"LOOP {r.name} 旋转{r.localEulerAngles} 东西[{b.min.x:F2},{b.max.x:F2}] 高[{b.min.y:F2},{b.max.y:F2}] 北[{b.max.z:F2},{b.min.z:F2}] 子级 {string.Join(" ", r.Cast<Transform>().Select(t => t.name + "x" + t.localScale.x))}\n"); }
        { // 不改任何设置、直接拖进去会怎样
            var q0 = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/默认导入/R04_餐厅.fbx"); if (q0) { var t0 = (GameObject)PrefabUtility.InstantiatePrefab(q0); var b = new Bounds(); bool first = true; foreach (var q in t0.GetComponentsInChildren<Renderer>()) { if (first) { b = q.bounds; first = false; } else b.Encapsulate(q.bounds); } log.Append($"LOOP 默认导入 R04 旋转{t0.transform.localEulerAngles} 缩放{t0.transform.localScale} 东西[{b.min.x:F2},{b.max.x:F2}] 高[{b.min.y:F2},{b.max.y:F2}] 北[{b.max.z:F2},{b.min.z:F2}]\n"); foreach (var t in t0.GetComponentsInChildren<Transform>().Take(6)) log.Append($"   {t.name} 位置{t.localPosition} 旋转{t.localEulerAngles} 缩放{t.localScale}\n"); Object.DestroyImmediate(t0); }
        }
        foreach (var f in go.GetComponentsInChildren<MeshFilter>())
        {
            var mr = f.GetComponent<MeshRenderer>(); mr.sharedMaterials = mr.sharedMaterials.Select(q => Mat(Regex.Replace(q ? q.name : "墙石", @"(\.\d+)?( \(Instance\))?$", ""))).ToArray(); mr.shadowCastingMode = ShadowCastingMode.Off; mr.lightProbeUsage = LightProbeUsage.Off; mr.reflectionProbeUsage = ReflectionProbeUsage.Off; nr++; tri += f.sharedMesh.triangles.LongLength / 3; string n = f.name.Contains("_") ? f.name.Substring(f.name.IndexOf('_') + 1) : f.name;
            if (Skip.Any(n.Contains) && !Keep.Any(n.Contains)) continue; f.gameObject.AddComponent<MeshCollider>().sharedMesh = f.sharedMesh; nc++;
        }
        var mk = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(D + "位置点与路线.fbx")); mk.name = "位置点与路线"; foreach (var mr in mk.GetComponentsInChildren<MeshRenderer>()) { mr.sharedMaterials = mr.sharedMaterials.Select(q => { string n = q ? q.name : "路线"; if (mats.TryGetValue(n, out var m)) return m; m = new Material(Shader.Find("Universal Render Pipeline/Unlit")); Color c = n.Contains("金") ? new Color(1, .74f, .28f) : n.Contains("紫") ? new Color(.72f, .46f, 1) : n.Contains("绿") ? new Color(.5f, .95f, .55f) : n.Contains("红") ? new Color(1, .32f, .24f) : new Color(1, .88f, .6f); m.SetColor("_BaseColor", c * 1.6f); AssetDatabase.CreateAsset(m, D + "材质/" + n + ".mat"); mats[n] = m; return m; }).ToArray(); mr.shadowCastingMode = ShadowCastingMode.Off; }
        foreach (var t in mk.GetComponentsInChildren<Transform>().Where(t => t.name.StartsWith("道具_R03-A") || t.name.StartsWith("灯龛_R08") || t.name == "结算灯")) log.Append($"LOOP 位置点 {t.name} {t.position}\n"); foreach (var nme in new[] { "长楼梯间_轿身_01", "长楼梯间_轿身_02", "餐厅_圣毯_01", "寝殿_家具_01" }) { var t = go.GetComponentsInChildren<MeshRenderer>().FirstOrDefault(q => q.name == nme); if (t) log.Append($"LOOP 物件 {nme} 中心 {t.bounds.center}\n"); }
        void Beam(string nm, Vector3 a, Vector3 b, float wide, Color col, float pw, float tail) { var o = GameObject.CreatePrimitive(PrimitiveType.Cylinder); o.name = nm; Object.DestroyImmediate(o.GetComponent<Collider>()); o.transform.position = (a + b) / 2; o.transform.up = (a - b).normalized; o.transform.localScale = new Vector3(wide, (a - b).magnitude / 2, wide); var m = new Material(Shader.Find("Yuan/Beam")); m.SetColor("_Color", col); m.SetFloat("_Power", pw); m.SetFloat("_Tail", tail); AssetDatabase.CreateAsset(m, D + "材质/" + nm + ".mat"); var r = o.GetComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off; }
        Beam("光柱_月光井", new Vector3(0, 26, -8.5f), new Vector3(0, -9, -8.5f), 2.0f, new Color(.55f, .74f, 1), .30f, 0); { var m = new Material(Shader.Find("Yuan/Beam")); m.SetColor("_Color", new Color(1, .72f, .40f)); m.SetFloat("_Power", .085f); m.SetFloat("_Disc", 1); AssetDatabase.CreateAsset(m, D + "材质/光柱_玫瑰窗.mat"); var par = new GameObject("光柱_玫瑰窗").transform; for (int i = 0; i < 18; i++) { float t = i / 17f; var qd = GameObject.CreatePrimitive(PrimitiveType.Quad); qd.name = "片" + i; Object.DestroyImmediate(qd.GetComponent<Collider>()); qd.transform.SetParent(par); qd.transform.position = new Vector3(0, Mathf.Lerp(20.5f, 10.5f, t), Mathf.Lerp(-117.2f, -93, t)); float wd = Mathf.Lerp(5.5f, 11, t); qd.transform.localScale = new Vector3(wd, wd * 1.05f, 1); var qr = qd.GetComponent<MeshRenderer>(); qr.sharedMaterial = m; qr.shadowCastingMode = ShadowCastingMode.Off; } }
        var sys = new GameObject("翻面与灯光").AddComponent<TempleLoop>(); sys.data = AssetDatabase.LoadAssetAtPath<TextAsset>(D + "data.json"); sys.temple = go.transform; sys.marks = mk.transform;
        var pl = new GameObject("玩家") { layer = 2 }; var cc = pl.AddComponent<CharacterController>(); cc.height = 1.62f; cc.radius = .27f; cc.center = new Vector3(0, .81f, 0); cc.stepOffset = .34f; cc.slopeLimit = 48; cc.skinWidth = .03f;
        var cg = new GameObject("相机") { tag = "MainCamera" }; cg.transform.SetParent(pl.transform, false); cg.transform.localPosition = Vector3.up * 1.5f; var cam = cg.AddComponent<Camera>(); cam.fieldOfView = 66; cam.nearClipPlane = .04f; cam.farClipPlane = 220; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.035f, .05f, .12f); cg.AddComponent<AudioListener>(); var ud = cam.GetUniversalAdditionalCameraData(); ud.renderPostProcessing = true; ud.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
        var tl = new GameObject("手电").AddComponent<Light>(); tl.transform.SetParent(cg.transform, false); tl.type = LightType.Spot; tl.spotAngle = 70; tl.range = 26; tl.intensity = 60; tl.enabled = false;
        var pr = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(pr, D + "后期.asset"); var bl = pr.Add<Bloom>(true); bl.intensity.value = .75f; bl.threshold.value = 1.0f; bl.scatter.value = .72f; var tm = pr.Add<Tonemapping>(true); tm.mode.value = TonemappingMode.ACES; var ca = pr.Add<ColorAdjustments>(true); ca.postExposure.value = .60f; ca.contrast.value = 6; ca.saturation.value = 4; var vg = pr.Add<Vignette>(true); vg.intensity.value = .26f; foreach (var c in pr.components) AssetDatabase.AddObjectToAsset(c, pr); var vo = new GameObject("后期").AddComponent<Volume>(); vo.isGlobal = true; vo.sharedProfile = pr;
        var w = pl.AddComponent<LoopWalker>(); w.cam = cg.transform; w.torch = tl; w.T = sys; w.routes = mk.GetComponentsInChildren<Transform>(true).First(t => t.name == "路线").gameObject;
        Directory.CreateDirectory("Assets/Scenes"); if (!EditorSceneManager.SaveScene(scene, S)) throw new IOException("场景写入失败"); AssetDatabase.SaveAssets(); EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(S, true) }; log.Append($"LOOP 物件 {nr} 碰撞 {nc} 三角 {tri}\n"); Debug.Log(log.ToString()); File.WriteAllText("build_log.txt", log.ToString());
        PlayerSettings.productName = "圆与莫比乌斯环"; PlayerSettings.bundleVersion = "0.3.0"; PlayerSettings.companyName = "Yuan"; PlayerSettings.defaultScreenWidth = 1920; PlayerSettings.defaultScreenHeight = 1080; PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow; PlayerSettings.stripUnusedMeshComponents = true; PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x); PlayerSettings.runInBackground = true; PlayerSettings.bakeCollisionMeshes = true;
    }

    [MenuItem("圆/打包 Windows 可玩原型")]
    public static void Build()
    {
        MakeScene();
        var options = System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-templeFast") >= 0
            ? BuildOptions.CompressWithLz4 : BuildOptions.CompressWithLz4HC;
        string o = Path.GetFullPath("Build/EditorWindows/圆与莫比乌斯环.exe"); var rp = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { S }, locationPathName = o, target = BuildTarget.StandaloneWindows64, options = options }); Debug.Log($"LOOP 打包 {rp.summary.result} 错误 {rp.summary.totalErrors}"); File.AppendAllText("build_log.txt", $"打包 {rp.summary.result} 错误 {rp.summary.totalErrors}\n"); if (rp.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) throw new System.Exception("Windows 打包失败");
    }
}
