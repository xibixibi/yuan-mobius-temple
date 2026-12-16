using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// 神殿结构白模：导入 FBX、生成材质、建场景、打包
public static class TempleBuilder
{
    const string Dir = "Assets/神殿_结构白模", Models = Dir + "/模型", Mats = Dir + "/材质", ScenePath = "Assets/Scenes/神殿_结构白模.unity";
    static readonly Dictionary<string, Color> Pal = new Dictionary<string, Color> {
        { "白模_墙", new Color(.66f,.64f,.60f) }, { "白模_地面", new Color(.46f,.45f,.43f) }, { "白模_楼梯", new Color(.60f,.565f,.515f) }, { "白模_顶", new Color(.56f,.575f,.60f) }, { "白模_木", new Color(.42f,.34f,.26f) },
        { "白模_铁", new Color(.19f,.20f,.22f) }, { "白模_地形", new Color(.445f,.465f,.40f) }, { "白模_水", new Color(.37f,.45f,.49f) }, { "白模_机关", new Color(.85f,.42f,.10f) },
        { "白模_饰", new Color(.71f,.69f,.645f) }, { "白模_玻璃", new Color(.70f,.82f,.90f,.20f) }, { "白模_布", new Color(.74f,.72f,.68f) }, { "白模_地毯", new Color(.30f,.055f,.05f) }, { "白模_守卫", new Color(.62f,.09f,.08f) }, { "白模_人物", new Color(.10f,.45f,.48f) }, { "白模_神子", new Color(.92f,.91f,.88f) }, { "白模_掩体", new Color(.15f,.31f,.60f) }, { "白模_路线", new Color(.90f,.12f,.08f) }, { "白模_岩", new Color(.47f,.465f,.43f) }, { "白模_路", new Color(.61f,.57f,.50f) }, { "白模_远山", new Color(.40f,.42f,.44f) }, { "白模_城", new Color(.27f,.30f,.36f) } };

    [MenuItem("圆/神殿白模：重新建场景")]
    public static void Build()
    {
        if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;      // 手上的场景没存，先问一句
        if (!AssetDatabase.IsValidFolder(Mats)) AssetDatabase.CreateFolder(Dir, "材质");
        var mat = new Dictionary<string, Material>();
        foreach (var kv in Pal)
        {
            string p = Mats + "/" + kv.Key + ".mat"; var m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (m == null) { m = new Material(Shader.Find("Universal Render Pipeline/Lit")); m.SetColor("_BaseColor", kv.Value); m.SetFloat("_Smoothness", kv.Key == "白模_水" ? .88f : kv.Key == "白模_铁" ? .4f : .08f); m.SetFloat("_Metallic", 0); m.enableInstancing = true; if (kv.Key == "白模_玻璃") Glass(m); if (kv.Key == "白模_路线") { m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", kv.Value * .9f); } AssetDatabase.CreateAsset(m, p); }
            mat[kv.Key] = m;
        }
        foreach (var f in Directory.GetFiles(Models, "*.fbx"))
        {
            var mi = (ModelImporter)AssetImporter.GetAtPath(f.Replace('\\', '/')); mi.addCollider = true; mi.importCameras = mi.importLights = mi.importAnimation = false; mi.importNormals = ModelImporterNormals.Calculate; mi.normalSmoothingSource = ModelImporterNormalSmoothingSource.FromAngle; mi.normalSmoothingAngle = 32; mi.normalCalculationMode = ModelImporterNormalCalculationMode.Unweighted; mi.importTangents = ModelImporterTangents.None; mi.animationType = ModelImporterAnimationType.None; mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard; mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
            foreach (var kv in mat) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
            mi.SaveAndReimport();
        }
        var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(Dir + "/神殿清单.json"); var data = JsonUtility.FromJson<TempleWalker.Data>(ta.text); var moving = new HashSet<string>(); foreach (var d in data.doors) moving.Add(d.n);
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var root = new GameObject("神殿").transform; int n = 0;
        foreach (var f in Directory.GetFiles(Models, "*.fbx"))
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(f.Replace('\\', '/')), root);
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>()) { n++; if (!moving.Contains(r.name)) GameObjectUtility.SetStaticEditorFlags(r.gameObject, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ContributeGI); if (r.name.Contains("水面") || r.name.Contains("溪水") || r.name.Contains("土路") || r.name.StartsWith("远景_") || r.name.EndsWith("_路线")) { Object.DestroyImmediate(r.GetComponent<Collider>()); r.shadowCastingMode = ShadowCastingMode.Off; } }
            if (go.name.EndsWith("圣堂残破层")) go.SetActive(false);      // 默认完好；残破层整个是一个开关
        }

        // ---- 光：太阳、天光、每个空间几盏补光灯（白模看形体用，不是最终灯光）
        var sun = new GameObject("太阳").AddComponent<Light>(); sun.type = LightType.Directional; sun.color = new Color(1, .94f, .84f); sun.intensity = 1.5f; sun.shadows = LightShadows.Soft; sun.transform.rotation = Quaternion.Euler(40, -42, 0);
        RenderSettings.sun = sun; new GameObject("天光").AddComponent<TempleAmbient>();
        RenderSettings.fog = true; RenderSettings.fogMode = FogMode.Linear; RenderSettings.fogColor = new Color(.72f, .755f, .80f); RenderSettings.fogStartDistance = 140; RenderSettings.fogEndDistance = 5200;
        var lr = new GameObject("补光灯").transform; int k = 0;
        foreach (var l in data.lamps) { var g = new GameObject($"补光_{++k:000}"); g.transform.SetParent(lr); g.transform.position = new Vector3(l.p[0], l.p[2], l.p[1]); var q = g.AddComponent<Light>(); q.type = LightType.Point; q.range = l.r; q.intensity = l.i; q.color = new Color(1, .955f, .89f); q.shadows = LightShadows.None; }

        var vol = new GameObject("后期").AddComponent<Volume>(); vol.isGlobal = true; string pp = Dir + "/后期配置.asset"; var prof = AssetDatabase.LoadAssetAtPath<VolumeProfile>(pp);
        if (prof == null) { prof = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(prof, pp); var tm = prof.Add<Tonemapping>(true); tm.mode.value = TonemappingMode.Neutral; var ca = prof.Add<ColorAdjustments>(true); ca.postExposure.value = .15f; ca.contrast.value = 12; foreach (var c in prof.components) AssetDatabase.AddObjectToAsset(c, prof); EditorUtility.SetDirty(prof); AssetDatabase.SaveAssets(); }
        vol.sharedProfile = prof;

        // ---- 第一人称
        var pl = new GameObject("玩家_第一人称"); var cc = pl.AddComponent<CharacterController>(); cc.height = 1.62f; cc.radius = .28f; cc.center = new Vector3(0, .81f, 0); cc.stepOffset = .34f; cc.slopeLimit = 50; cc.skinWidth = .03f;
        var cg = new GameObject("相机") { tag = "MainCamera" }; cg.transform.SetParent(pl.transform, false); cg.transform.localPosition = new Vector3(0, 1.5f, 0); var cam = cg.AddComponent<Camera>(); cam.fieldOfView = 68; cam.nearClipPlane = .05f; cam.farClipPlane = 7000; cg.AddComponent<AudioListener>(); var ud = cam.GetUniversalAdditionalCameraData(); ud.renderPostProcessing = true; ud.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
        var tg = new GameObject("手电"); tg.transform.SetParent(cg.transform, false); tg.transform.localPosition = new Vector3(.2f, -.2f, 0); var tl = tg.AddComponent<Light>(); tl.type = LightType.Spot; tl.spotAngle = 70; tl.innerSpotAngle = 30; tl.range = 26; tl.intensity = 18; tl.color = new Color(1, .86f, .66f); tl.shadows = LightShadows.None; tl.enabled = false;
        var w = pl.AddComponent<TempleWalker>(); w.cam = cg.transform; w.list = ta; w.torch = tl; pl.transform.position = new Vector3(-34, 13.05f, 18.2f);

        RenderSettings.skybox = AssetDatabase.GetBuiltinExtraResource<Material>("Default-Skybox.mat"); DynamicGI.UpdateEnvironment();
        Directory.CreateDirectory("Assets/Scenes"); EditorSceneManager.SaveScene(scene, ScenePath); AssetDatabase.SaveAssets();
        Debug.Log($"TEMPLE 场景已建：{n} 个构件，{k} 盏补光灯");
    }

    static void Glass(Material m)
    {
        m.SetFloat("_Surface", 1); m.SetFloat("_Blend", 0); m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha); m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha); m.SetFloat("_SrcBlendAlpha", 1); m.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha); m.SetFloat("_ZWrite", 0); m.SetFloat("_Smoothness", .6f);
        m.SetOverrideTag("RenderType", "Transparent"); m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); m.renderQueue = (int)RenderQueue.Transparent; m.SetShaderPassEnabled("ShadowCaster", false); m.SetShaderPassEnabled("DepthOnly", false);
    }

    // 只在制作工程里打包试走程序时用，会改工程设置，所以不放进菜单
    public static void BuildPlayer()
    {
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Settings/PC_RPAsset.asset"); if (rp) { rp.shadowDistance = 220; rp.msaaSampleCount = 4; EditorUtility.SetDirty(rp); }
        Build(); string o = Path.GetFullPath(Path.Combine(Application.dataPath, "../../../1_双击试走_Windows/神殿_试走.exe")); Directory.CreateDirectory(Path.GetDirectoryName(o));
        PlayerSettings.productName = "神殿_试走"; PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow; PlayerSettings.resizableWindow = true; PlayerSettings.SplashScreen.show = false;
        var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { ScenePath }, locationPathName = o, target = BuildTarget.StandaloneWindows64, options = BuildOptions.None });
        Debug.Log($"TEMPLE 打包 {r.summary.result} 错误 {r.summary.totalErrors} 大小 {r.summary.totalSize / 1048576} MB 用时 {r.summary.totalTime.TotalSeconds:F0} 秒 {o}"); if (r.summary.result != BuildResult.Succeeded) EditorApplication.Exit(3);
    }

    [MenuItem("圆/神殿白模：切换圣堂完好或残破")]
    public static void ToggleRuin()
    {
        Transform ruin = null; var whole = new List<GameObject>();
        foreach (var t in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None)) { if (t.name.EndsWith("圣堂残破层")) ruin = t; else if (t.name.EndsWith("_完好")) whole.Add(t.gameObject); }
        if (ruin == null) { Debug.LogWarning("先打开场景 神殿_结构白模"); return; }
        bool on = !ruin.gameObject.activeSelf; ruin.gameObject.SetActive(on); foreach (var g in whole) g.SetActive(!on);
        UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(ruin.gameObject.scene); Debug.Log($"TEMPLE 圣堂现在是{(on ? "残破" : "完好")}，换掉 {whole.Count} 个完好构件");
    }
    public static void ExportPackage() { AssetDatabase.ExportPackage(new[] { Dir, ScenePath, "Assets/Scripts/TempleWalker.cs", "Assets/Scripts/TempleAmbient.cs", "Assets/Editor/TempleBuilder.cs" }, Path.GetFullPath(Path.Combine(Application.dataPath, "../../../2_Unity工程包/神殿_结构白模.unitypackage")), ExportPackageOptions.Recurse); Debug.Log("TEMPLE 工程包已导出"); }
}
