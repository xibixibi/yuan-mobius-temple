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
    [MenuItem("圆环境/R01 / 宗座宫寝殿 Windows 试玩")]
    public static void Build()
    {
        const string scene="Assets/Scenes/神殿环境.unity";
        const string art="Assets/StreamingAssets/Palace";
        if(!File.Exists(scene) || !Directory.Exists(art))throw new FileNotFoundException("R01 scene or assets missing");
        foreach(string volume in new[]{"PalaceBounce","PalaceVault","PalaceReturn"})
            if(!AssetDatabase.LoadAssetAtPath<Texture3D>("Assets/Resources/"+volume+".asset"))
                throw new FileNotFoundException("Missing "+volume+"; run YuanBaker.BakePalace");
        foreach(string n in new[]{"Palace","Hearth"})
        {
            var shader=Shader.Find("Yuan/"+n);
            if(!shader || ShaderUtil.ShaderHasError(shader))throw new Exception("Shader missing/failed "+n);
            string path="Assets/Resources/PalaceKeep"+n+".mat";
            if(!AssetDatabase.LoadAssetAtPath<Material>(path))AssetDatabase.CreateAsset(new Material(shader),path);
        }
        AssetDatabase.SaveAssets();
        string exe=Path.GetFullPath("Build/PalaceNative/Game/圆与莫比乌斯环_环境重制.exe");
        Directory.CreateDirectory(Path.GetDirectoryName(exe));
        var r=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{scene},locationPathName=exe,target=BuildTarget.StandaloneWindows64,options=BuildOptions.CompressWithLz4});
        Debug.Log($"PALACE_BUILD {r.summary.result} errors={r.summary.totalErrors} warnings={r.summary.totalWarnings} size={r.summary.totalSize}");
        if(r.summary.result!=BuildResult.Succeeded || r.summary.totalErrors!=0)throw new Exception("R01 build failed");
    }
}
