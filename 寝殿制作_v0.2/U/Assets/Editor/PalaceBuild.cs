using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;
// The V0.2 scene, probes, project settings and existing prefab links are retained.
// The room layers are attached at Init, including after rebuilding with LoopBuilder.
public static class PalaceBuild
{
    internal static bool RoomBuild { get; private set; }
    internal static BuildReport BuildPlayer(BuildPlayerOptions options)
    {
        RoomBuild=true;
        try { return BuildPipeline.BuildPlayer(options); }
        finally { RoomBuild=false; }
    }
    [MenuItem("圆环境/R01 / 宗座宫寝殿 Windows 试玩")]
    public static void Build()=>Assemble(false);
    // Only this prepass can build when the cubemap set is still empty.
    public static void CapturePlayer()=>Assemble(true);
    static void Assemble(bool capture)
    {
        const string scene="Assets/Scenes/神殿环境.unity";
        const string art="Assets/StreamingAssets/Palace";
        if(!File.Exists(scene) || !Directory.Exists(art))throw new FileNotFoundException("R01 scene or assets missing");
        var lighting=PalaceLightBake.Validate();
        if(!capture)PalaceLightBake.CheckReflections(lighting);
        foreach(string n in new[]{"Palace","Hearth","Vigil"})
        {
            var shader=Shader.Find("Yuan/"+n);
            if(!shader)throw new Exception("Shader missing "+n);
            if(ShaderUtil.ShaderHasError(shader))
                throw new Exception("Shader failed "+n+" "+string.Join(" | ",ShaderUtil.GetShaderMessages(shader).Select(msg=>msg.file+" "+msg.line+" "+msg.message)));
            string path="Assets/Resources/PalaceKeep"+n+".mat";
            if(!AssetDatabase.LoadAssetAtPath<Material>(path))AssetDatabase.CreateAsset(new Material(shader),path);
        }
        AssetDatabase.SaveAssets();
        string exe=Path.GetFullPath("Build/PalaceNative/Game/圆与莫比乌斯环_环境重制.exe");
        Directory.CreateDirectory(Path.GetDirectoryName(exe));
        var r=BuildPlayer(new BuildPlayerOptions{scenes=new[]{scene},locationPathName=exe,target=BuildTarget.StandaloneWindows64,options=BuildOptions.CompressWithLz4});
        Debug.Log($"PALACE_BUILD {r.summary.result} errors={r.summary.totalErrors} warnings={r.summary.totalWarnings} size={r.summary.totalSize}");
        if(r.summary.result!=BuildResult.Succeeded || r.summary.totalErrors!=0)throw new Exception("R01 build failed");
    }
}


// R01 swaps non-directional maps into an otherwise unbaked scene at
// runtime. Only those receivers need the retained LIGHTMAP_ON variants.
// Keep this filtering specific to the one-scene player builds.
public sealed class PalaceVariantFilter : UnityEditor.Build.IPreprocessShaders
{
    public int callbackOrder=>999;
    public void OnProcessShader(Shader shader,UnityEditor.Rendering.ShaderSnippetData pass,
            System.Collections.Generic.IList<UnityEditor.Rendering.ShaderCompilerData> variants)
    {
        if(!PalaceBuild.RoomBuild)return;
        if(shader.name.StartsWith("Hidden/TerrainEngine/")){ variants.Clear();return; }
        var lightmap=new UnityEngine.Rendering.ShaderKeyword("LIGHTMAP_ON");
        var directional=new UnityEngine.Rendering.ShaderKeyword("DIRLIGHTMAP_COMBINED");
        var receiver=shader.name=="Yuan/Palace" || shader.name=="Yuan/Stone";
        for(int i=variants.Count-1;i>=0;--i){
            var set=variants[i].shaderKeywordSet;
            if(set.IsEnabled(directional) || (!receiver && set.IsEnabled(lightmap))) variants.RemoveAt(i);
        }
    }
}
