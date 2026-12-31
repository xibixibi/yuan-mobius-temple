using System.Collections.Generic; using System.IO; using System.Linq; using System.Text.RegularExpressions; using UnityEditor; using UnityEditor.SceneManagement; using UnityEngine; using UnityEngine.Rendering; using UnityEngine.Rendering.Universal;
class FbxIn : AssetPostprocessor { void OnPreprocessModel() { if (assetPath.Contains("默认导入")) return; var m = (ModelImporter)assetImporter; m.isReadable = !assetPath.Contains("/Environment/Models/"); m.importTangents = ModelImporterTangents.None; m.importAnimation = false; m.importCameras = false; m.importLights = false; m.addCollider = false; m.SetPreBakeCollisionMesh(false,true); m.animationType = ModelImporterAnimationType.None; m.meshCompression = assetPath.Contains("/Environment/") ? ModelImporterMeshCompression.Off : ModelImporterMeshCompression.Low; m.generateSecondaryUV = false; m.swapUVChannels = false; } }
public static class LoopBuilder
{
    const string D = "Assets/新地编/";
    // 这些不挡人（和走查脚本同一份名单）
    static readonly string[] Skip = { "门铁", "火", "烛", "蜡", "灯", "字", "题", "链", "帘", "帐", "毯", "旗", "水", "白沫", "苔", "纸", "书", "巾", "布", "床单", "干草", "玻璃", "徽", "镇纸", "粉笔", "领用单", "匣", "鞋", "铃", "盘", "碗", "杯", "刀", "瓜", "面包", "铜锅", "银针", "绳", "吊", "木夹", "果", "残页", "花格", "旗杆", "供器", "金线", "基层" }, Keep = { "地面", "台阶", "铜栅", "木桥", "平台", "木板桥", "门闩" };
    static Dictionary<string, Material> mats = new Dictionary<string, Material>(); static Dictionary<string, Color> cols = new Dictionary<string, Color>();
    static readonly Dictionary<string,int> family = new()
    {
        ["墙石"]=0, ["暗渠砖"]=0, ["弧墙石"]=1, ["圆室砖"]=1, ["线脚石"]=2, ["整石"]=2, ["拱顶石"]=2, ["砖拱"]=2,
        ["橡木"]=4, ["橡木Z"]=4, ["橡木Y"]=4, ["浅木"]=4, ["梁木"]=4, ["焦木"]=4, ["地石"]=5, ["圣毯"]=6,
        ["湿地石"]=7, ["铁"]=8, ["古铜"]=8, ["暗渠水"]=9, ["水"]=9, ["红绒"]=10, ["床单"]=11, ["麻布"]=11,
        ["麻袋"]=11, ["粗布"]=11, ["陶"]=12, ["黑陶"]=12, ["棺石"]=2, ["院子石"]=14, ["厨房地"]=14, ["潮石"]=15,
        ["旧金"]=16, ["黄铜"]=16, ["红铜"]=16, ["银"]=16
    };
    static Material Mat(string n)
    {
        if(mats.TryGetValue(n,out var cached)) return cached;
        var glass=n.EndsWith("窗")||n=="玫瑰"||n=="星穹";
        bool hearth=n=="炉火",cascade=n=="水帘";
        var m = new Material(Shader.Find(hearth?"Yuan/Hearth":cascade?"Yuan/Cascade":glass?"Yuan/Glass":"Yuan/Stone"));
        Color c=cols.TryGetValue(n,out var col)?col:Color.gray;
        if(glass)
        {
            m.SetFloat("_Mode",n=="星穹"?1:n=="玫瑰"?2:n=="南窗"?3:n=="暖窗"?4:n=="课窗"?5:n=="冷窗"?6:0);
        }
        else if(!hearth&&!cascade)
        {
            int mode=family.TryGetValue(n,out int k)?k:3;
            bool metal=mode==8||mode==16;
            int emissive=n=="火苗"||n=="灯火"?1:n=="磷光"?3:0;
            m.SetColor("_A",mode==9?new Color(.085f,.18f,.208f):c);
            m.SetFloat("_Emit",emissive);
            m.SetFloat("_SafeText",n=="牌面"?3:n=="纸"||n=="粉笔"?2:n=="墨"||n=="朱字"||n=="黑板"?1:0);
            m.SetFloat("_Mode",mode);
            m.SetFloat("_Smooth",mode==9?.92f:mode==7?.59f:mode==16?.52f:mode==8?.42f:mode==4?.29f:mode==5?.36f:.15f);
            m.SetFloat("_Metal",metal?(mode==16?.72f:.61f):0f);
            bool brick=n.Contains("砖");
            m.SetFloat("_Course",brick?.17f:n=="拱顶石"?.34f:mode==2?.62f:.46f);
            m.SetFloat("_Block",brick?.44f:1.02f);
            if(emissive==0&&m.GetFloat("_SafeText")==0) EnvPalette.Layer(m,n,mode);
            m.SetFloat("_Joint",brick?.009f:mode==2?.008f:.013f);
        }
        m.name=n;
        AssetDatabase.CreateAsset(m,D+"材质/"+n+".mat");
        return mats[n]=m;
    }

    static void Configure()
    {
        mats.Clear(); cols.Clear(); EnvPalette.Reset();
        Directory.CreateDirectory("Build");
        var stoneImporter=(ModelImporter)AssetImporter.GetAtPath(D+"整座神殿.fbx");
        if(stoneImporter&&!stoneImporter.HasPreBakeCollisionMesh(false)) {
            stoneImporter.SetPreBakeCollisionMesh(false,true);
            stoneImporter.SaveAndReimport();
        }
        YuanBaker.Prepare();
        var pipe=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Settings/PC_RPAsset.asset");
        GraphicsSettings.defaultRenderPipeline=pipe;
        QualitySettings.SetQualityLevel(1,true);
        QualitySettings.renderPipeline=pipe;
        QualitySettings.realtimeReflectionProbes=true;
        QualitySettings.vSyncCount=0;
        pipe.renderScale=1;
        pipe.supportsCameraDepthTexture=true;
        pipe.shadowDistance=32;
        pipe.additionalLightsShadowmapResolution=4096;
        if(!pipe.reflectionProbeBlending || !pipe.reflectionProbeBoxProjection) throw new System.Exception("PC 管线需要混合与盒投影");
        // Preserve runtime-resolved local effect shaders, even if no fixture is
        // present in the editor preview of the static building.
        foreach (string name in new[]{"HolyAir","HolyMote","WickGlow","Sky"})
        {
            Shader s=Shader.Find("Yuan/"+name);
            if(s==null)throw new System.Exception("Effect missing "+name);
            var m=new Material(s);
            AssetDatabase.CreateAsset(m,"Assets/Resources/Keep"+name+".mat");
        }
        PlayerSettings.enableFrameTimingStats=true;
        PlayerSettings.colorSpace=ColorSpace.Linear;
        PlayerSettings.productName="圆与莫比乌斯环_环境重制";
        PlayerSettings.companyName="Yuan";
        PlayerSettings.defaultIsNativeResolution=true;
        PlayerSettings.defaultScreenWidth=2560;
        PlayerSettings.defaultScreenHeight=1600;
        PlayerSettings.fullScreenMode=FullScreenMode.FullScreenWindow;
        PlayerSettings.stripUnusedMeshComponents=true;
        PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Standalone,ScriptingImplementation.Mono2x);
        PlayerSettings.runInBackground=true;
        PlayerSettings.bakeCollisionMeshes=true;
        EditorUtility.SetDirty(pipe);
        AssetDatabase.SaveAssets();
    }
    [MenuItem("圆环境/生成独立环境场景（请先保存当前工作）")]
    public static void Scene()
    {
        Configure();
        Directory.CreateDirectory(D + "材质"); AssetDatabase.Refresh(); foreach (Match k in Regex.Matches(File.ReadAllText(D + "colors.json"), "\"([^\"]+)\": \\[([^\\]]+)\\]")) { var v = k.Groups[2].Value.Split(',').Select(s => float.Parse(s, System.Globalization.CultureInfo.InvariantCulture)).ToArray(); cols[k.Groups[1].Value] = new Color(v[0], v[1], v[2]).gamma; }
        var rd = AssetDatabase.LoadAssetAtPath<Object>("Assets/Settings/PC_Renderer.asset"); Debug.Log("LOOP renderer " + rd);
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var pf = AssetDatabase.LoadAssetAtPath<GameObject>(D + "整座神殿.fbx"); var go = (GameObject)PrefabUtility.InstantiatePrefab(pf); go.name = "整座神殿"; EnvAssembler.Retire(go); int nc = 0, nr = 0; long tri = 0;
        var log = new System.Text.StringBuilder(); log.Append($"LOOP 根 {go.transform.localEulerAngles} {go.transform.localScale}\n");
        foreach (Transform r in go.transform) { var b = new Bounds(); bool first = true; foreach (var q in r.GetComponentsInChildren<Renderer>()) { if (first) { b = q.bounds; first = false; } else b.Encapsulate(q.bounds); } log.Append($"LOOP {r.name} 旋转{r.localEulerAngles} 东西[{b.min.x:F2},{b.max.x:F2}] 高[{b.min.y:F2},{b.max.y:F2}] 北[{b.max.z:F2},{b.min.z:F2}] 子级 {string.Join(" ", r.Cast<Transform>().Select(t => t.name + "x" + t.localScale.x))}\n"); }
        foreach (var f in go.GetComponentsInChildren<MeshFilter>())
        {
            var mr = f.GetComponent<MeshRenderer>(); mr.sharedMaterials = mr.sharedMaterials.Select(q => Mat(Regex.Replace(q ? q.name : "墙石", @"(\.\d+)?( \(Instance\))?$", ""))).ToArray();
            bool selfLit = mr.sharedMaterials.All(m=>m.shader.name=="Yuan/Glass" || m.shader.name=="Yuan/Hearth" || m.shader.name=="Yuan/Cascade" || m.GetFloat("_Emit")>0 || (m.GetFloat("_SafeText")>0&&m.GetFloat("_SafeText")<3));
            mr.shadowCastingMode=selfLit?ShadowCastingMode.Off:ShadowCastingMode.On;
            mr.receiveShadows=!selfLit;
            mr.lightProbeUsage=LightProbeUsage.Off;
            mr.reflectionProbeUsage=selfLit?ReflectionProbeUsage.Off:ReflectionProbeUsage.BlendProbes;
            nr++; tri += f.sharedMesh.triangles.LongLength / 3; string n = f.name.Contains("_") ? f.name.Substring(f.name.IndexOf('_') + 1) : f.name;
            if (Skip.Any(n.Contains) && !Keep.Any(n.Contains)) continue; f.gameObject.AddComponent<MeshCollider>().sharedMesh = f.sharedMesh; nc++;
        }
        EnvAssembler.Mount(go,false);
        var mk = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(D + "位置点与路线.fbx")); mk.name = "位置点与路线"; foreach (var mr in mk.GetComponentsInChildren<MeshRenderer>()) { mr.sharedMaterials = mr.sharedMaterials.Select(q => { string n = q ? q.name : "路线"; if (mats.TryGetValue(n, out var m)) return m; m = new Material(Shader.Find("Universal Render Pipeline/Unlit")); Color c = n.Contains("金") ? new Color(1, .74f, .28f) : n.Contains("紫") ? new Color(.72f, .46f, 1) : n.Contains("绿") ? new Color(.5f, .95f, .55f) : n.Contains("红") ? new Color(1, .32f, .24f) : new Color(1, .88f, .6f); m.SetColor("_BaseColor", c * 1.6f); AssetDatabase.CreateAsset(m, D + "材质/" + n + ".mat"); mats[n] = m; return m; }).ToArray(); mr.shadowCastingMode = ShadowCastingMode.Off; }
        foreach (var t in mk.GetComponentsInChildren<Transform>().Where(t => t.name.StartsWith("道具_R03-A") || t.name.StartsWith("灯龛_R08") || t.name == "结算灯")) log.Append($"LOOP 位置点 {t.name} {t.position}\n"); foreach (var nme in new[] { "长楼梯间_轿身_01", "长楼梯间_轿身_02", "餐厅_圣毯_01", "寝殿_家具_01" }) { var t = go.GetComponentsInChildren<MeshRenderer>().FirstOrDefault(q => q.name == nme); if (t) log.Append($"LOOP 物件 {nme} 中心 {t.bounds.center}\n"); }
        var sys = new GameObject("翻面与灯光").AddComponent<TempleLoop>(); sys.data = AssetDatabase.LoadAssetAtPath<TextAsset>(D + "data.json"); sys.temple = go.transform; sys.marks = mk.transform; sys.rendererData = rd as ScriptableRendererData;
        var pl = new GameObject("玩家") { layer = 2 }; var cc = pl.AddComponent<CharacterController>(); cc.height = 1.62f; cc.radius = .27f; cc.center = new Vector3(0, .81f, 0); cc.stepOffset = .34f; cc.slopeLimit = 48; cc.skinWidth = .03f;
        var cg = new GameObject("相机") { tag = "MainCamera" }; cg.transform.SetParent(pl.transform, false); cg.transform.localPosition = Vector3.up * 1.5f; var cam = cg.AddComponent<Camera>(); cam.fieldOfView = 66; cam.nearClipPlane = .04f; cam.farClipPlane = 220; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.035f, .05f, .12f); cg.AddComponent<AudioListener>(); var ud = cam.GetUniversalAdditionalCameraData(); ud.renderPostProcessing = true; ud.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
        var tl=new GameObject("便携校灯").AddComponent<Light>();
        tl.transform.SetParent(cg.transform,false);
        tl.transform.localPosition=new Vector3(.1f,-.05f,.20f);
        tl.type=LightType.Point;tl.range=4.5f;tl.intensity=2.50f;tl.color=new Color(1f,.92f,.77f);tl.enabled=false;
        var pr=ScriptableObject.CreateInstance<VolumeProfile>();
        AssetDatabase.CreateAsset(pr,D+"后期.asset");
        var bl=pr.Add<Bloom>(true);bl.intensity.value=.53f; bl.threshold.value=1.02f; bl.scatter.value=.71f;
        pr.Add<Tonemapping>(true).mode.value=TonemappingMode.ACES;
        var ca=pr.Add<ColorAdjustments>(true);ca.postExposure.value=.47f;ca.contrast.value=5;ca.saturation.value=1;
        var vg=pr.Add<Vignette>(true);vg.intensity.value=.205f;vg.smoothness.value=.55f;
        foreach(var c in pr.components)AssetDatabase.AddObjectToAsset(c,pr);
        var vo=new GameObject("摄影调色").AddComponent<Volume>();vo.isGlobal=true;vo.sharedProfile=pr;
        var w = pl.AddComponent<LoopWalker>(); w.cam = cg.transform; w.torch = tl; w.T = sys; w.routes = mk.GetComponentsInChildren<Transform>(true).First(t => t.name == "路线").gameObject;
        Directory.CreateDirectory("Assets/Scenes"); const string S = "Assets/Scenes/神殿环境.unity"; EditorSceneManager.SaveScene(scene, S); AssetDatabase.SaveAssets(); EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(S, true) }; log.Append($"LOOP 物件 {nr} 碰撞 {nc} 三角 {tri}\n"); Debug.Log(log.ToString()); File.WriteAllText("build_log.txt", log.ToString());
    }
    [MenuItem("圆环境/生成场景并打包 Windows")]
    public static void Build()
    {
        // Explicit technical builds also verify the imported, non-readable
        // runtime meshes after a synchronous reimport from the frozen model.
        if(System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-checkBedroomWicks")>=0)
            AssetDatabase.ImportAsset("Assets/Environment/Models/Env09.fbx",
                ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
        PalaceLightBake.CheckReflections(PalaceLightBake.Validate());
        Scene();
        const string scene="Assets/Scenes/神殿环境.unity";
        string target=Path.GetFullPath("Build/Win64/圆与莫比乌斯环_环境重制.exe");
        Directory.CreateDirectory(Path.GetDirectoryName(target));
        var rep=PalaceBuild.BuildPlayer(new BuildPlayerOptions{
            scenes=new[]{scene},locationPathName=target,target=BuildTarget.StandaloneWindows64,
            options=BuildOptions.CompressWithLz4
        });
        foreach(var step in rep.steps)foreach(var msg in step.messages)
            if(msg.type==LogType.Warning || msg.type==LogType.Error)
                Debug.Log("ENVIRONMENT DETAIL "+msg.content);
        Debug.Log($"ENVIRONMENT BUILD {rep.summary.result} errors={rep.summary.totalErrors} warnings={rep.summary.totalWarnings} bytes={rep.summary.totalSize}");
        if(rep.summary.result!=UnityEditor.Build.Reporting.BuildResult.Succeeded || rep.summary.totalErrors>0)
            throw new System.Exception("Windows build failed, see Editor log");
    }
}
