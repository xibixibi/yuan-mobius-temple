using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object=UnityEngine.Object;

public static partial class PalaceLightBake
{
    const string Dir="Assets/PalaceLighting", SetPath="Assets/Resources/R01Lightmaps.asset";
    const string RoomScene="Assets/Scenes/神殿环境.unity";
    static bool IsEmitter(string id) => id.StartsWith("PC_Vigil") || id.StartsWith("PC_Wick") || id.StartsWith("PC_VLTGlass") ||
        id.StartsWith("PC_VotiveGlass") || id.StartsWith("PC_LivingWick") || id.StartsWith("PC_RuleCandle") ||
        id.StartsWith("PC_Embers") || id.StartsWith("PC_OilWick") || id.Contains("Wick") || id.Contains("烛焰");
    static bool Door(string id) => id=="PC_Hinge0" || id=="PC_Hinge1" || id=="PC_PortalL" || id=="PC_PortalR";
    static bool Surface(string id) => id.StartsWith("PC_") || id.StartsWith("R01_S_") || id.StartsWith("寝殿_");
    // Lightmap islands have to fit at the selected world resolution.
    // Compact carved pieces often have >1000 charts in a 70 px footprint.
    // They still occlude and contribute to GI, but are probe receivers.
    static bool Atlas(string id,Mesh m) =>
        id.StartsWith("R01_S_RoundWall") || id.Contains("OctopartiteVault") ||
        id.StartsWith("R01_S_Murals") || id.StartsWith("寝殿_地面石板") || id.StartsWith("寝殿_床阶") ||
        id.StartsWith("PC_Apron_") || id.StartsWith("PC_Steps_") || id.StartsWith("PC_Stories_") ||
        id.StartsWith("PC_BedArt_") || id.StartsWith("PC_ArtBayLavabo_") || id.StartsWith("PC_L12_") ||
        id.StartsWith("PC_F05_") || id.StartsWith("PC_ArtBaySpecchio_");
    static float ScaleFor(string id){
        if(id.StartsWith("PC_BedArt_")||id.StartsWith("PC_F05_"))return 3.1f;
        if(id.StartsWith("PC_Stories_"))return 2.05f;
        if(id.StartsWith("PC_L12_")||id.StartsWith("PC_ArtBay"))return 2.35f;
        if(id.Contains("地面石板"))return 1.55f;
        if(id.Contains("Murals"))return 1.45f;
        return 1.20f;
    }
    static float Gutter(string id){
        if(id.Contains("床阶") || id.Contains("Steps"))return .04f;
        if(id.Contains("Murals"))return .018f;
        if(id.StartsWith("PC_") && !id.Contains("Apron"))return .014f;
        return .010f;
    }
    static T Keep<T>(T value,string path) where T:Object
    {
        var prior=AssetDatabase.LoadAssetAtPath<T>(path);
        if(!prior){AssetDatabase.CreateAsset(value,path);return value;}
        EditorUtility.CopySerialized(value,prior);
        EditorUtility.SetDirty(prior);
        Object.DestroyImmediate(value);
        return prior;
    }
    static readonly Dictionary<string,Material> paint=new();
    static Material Diffuse(Material source)
    {
        string label=source?source.name:"masonry";
        if(paint.TryGetValue(label,out var result))return result;
        var m=new Material(Shader.Find("Universal Render Pipeline/Lit")) {name=label};
        Color c=new Color(.63f,.61f,.57f);
        if(source){
            foreach(var prop in new[]{"_Dye","_A","_BaseColor","_Color"})
                if(source.HasProperty(prop)){c=source.GetColor(prop);break;}
            if(source.HasProperty("_Albedo") && source.GetTexture("_Albedo") is Texture2D t && t.isReadable){
                var sample=t.GetPixel(0,0,t.mipmapCount-1);
                c*=sample.gamma;
            }
        }
        if(label.Contains("Indigo")||label.Contains("Vault"))c=new Color(.15f,.21f,.37f);
        if(label.Contains("Gilt")||label.Contains("gold")||label.Contains("Bronze"))c=new Color(.41f,.29f,.15f);
        c.r=Mathf.Clamp(c.r,.065f,.82f);c.g=Mathf.Clamp(c.g,.065f,.82f);c.b=Mathf.Clamp(c.b,.065f,.82f);c.a=1;
        m.SetColor("_BaseColor",c);
        m.SetFloat("_Smoothness",.18f);
        m.doubleSidedGI=true;
        return paint[label]=Keep(m,Dir+"/Surfaces/"+label.Replace("/","_")+".mat");
    }
    public static void Migrate(){
        RetireVolumes();
        Prepare();
    }
    static readonly Dictionary<Mesh,Mesh> cache=new();
    static Mesh Persist(Mesh m,string id,bool atlas)
    {
        if(cache.TryGetValue(m,out var prior))return prior;
        string path=Dir+"/Mesh/"+id+".asset";
        if(Environment.GetCommandLineArgs().Contains("-reuseUV") && AssetDatabase.LoadAssetAtPath<Mesh>(path) is Mesh existing && (!atlas||existing.HasVertexAttribute(VertexAttribute.TexCoord1)))return cache[m]=existing;
        var copy=Object.Instantiate(m);
        copy.name=m.name;
        if(atlas){
            Debug.Log($"GI_UNWRAP {id} {copy.vertexCount} {copy.bounds.size}");
            if(copy.indexFormat==IndexFormat.UInt16 && copy.vertexCount>20000){
                int n=m.subMeshCount;
                copy.indexFormat=IndexFormat.UInt32;
                copy.subMeshCount=n;
                for(int i=0;i<n;i++)copy.SetTriangles(m.GetTriangles(i),i);
            }
            UnwrapParam.SetDefaults(out var up);
            up.hardAngle=78;up.packMargin=Gutter(id);up.angleError=.12f;up.areaError=.16f;
            if(!Unwrapping.GenerateSecondaryUVSet(copy,up)){Debug.LogWarning("PROBE_FALLBACK "+id);return cache[m]=Keep(copy,path);}
            var uv=copy.uv2;
            if(uv.Length!=copy.vertexCount || uv.Any(p=>!float.IsFinite(p.x+p.y)))throw new Exception("Bad UV2 "+id);
        }
        return cache[m]=Keep(copy,path);
    }
    [MenuItem("圆环境/R01 / 1 准备静态照明场景")]
    public static void Prepare()
    {
        Directory.CreateDirectory(Dir+"/Mesh");Directory.CreateDirectory(Dir+"/Surfaces");
        AssetDatabase.Refresh();
        paint.Clear();cache.Clear();
        var source=EditorSceneManager.OpenScene(RoomScene,OpenSceneMode.Single);
        var temple=Object.FindAnyObjectByType<TempleLoop>();
        temple.Init();
        var room=temple.temple.Cast<Transform>().Single(t=>t.name.StartsWith("R01_"));
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
        SceneManager.SetActiveScene(scene);
        Transform Group(string label)=>new GameObject(label).transform;
        var shell=Group("Architecture");
        var furniture=Group("Furniture");
        var tablet=Group("Lectern");
        var skip=new HashSet<Renderer>(room.GetComponentsInChildren<LODGroup>(true).SelectMany(t=>t.GetLODs().Skip(1)).SelectMany(l=>l.renderers));
        var names=new HashSet<string>();int mapped=0;
        var review=new List<string>();
        foreach(var r in room.GetComponentsInChildren<MeshRenderer>()){
            var id=r.name;
            if(!r.enabled || !Surface(id) || IsEmitter(id)|| Door(id) || skip.Contains(r) || r.shadowCastingMode==ShadowCastingMode.ShadowsOnly)continue;
            var original=r.GetComponent<MeshFilter>().sharedMesh;
            if(!original || !names.Add(id))continue;
            bool mappedHere=Atlas(id,original);
            var item=new GameObject(id);
            var parent=r.transform.parent.name;
            var branch=parent.Contains("内容")||parent.EndsWith("_C")?furniture:parent.Contains("仪轨牌")?tablet:shell;
            item.transform.SetParent(branch,false);
            item.transform.SetPositionAndRotation(r.transform.position,r.transform.rotation);
            item.transform.localScale=r.transform.lossyScale;
            var mesh=Persist(original,id,mappedHere);
            mappedHere &= mesh.HasVertexAttribute(VertexAttribute.TexCoord1);
            item.AddComponent<MeshFilter>().sharedMesh=mesh;
            var dest=item.AddComponent<MeshRenderer>();
            dest.sharedMaterials=r.sharedMaterials.Select(Diffuse).ToArray();
            GameObjectUtility.SetStaticEditorFlags(item,StaticEditorFlags.ContributeGI | StaticEditorFlags.ReflectionProbeStatic);
            dest.receiveGI=mappedHere?ReceiveGI.Lightmaps:ReceiveGI.LightProbes;
            dest.scaleInLightmap=mappedHere?ScaleFor(id):0;
            dest.stitchLightmapSeams=mappedHere;
            dest.shadowCastingMode=ShadowCastingMode.TwoSided;
            if(mappedHere)mapped++;
            review.Add($"{id}\t{branch.name}\t{dest.receiveGI}\t{mesh.vertexCount}\t{r.bounds.size}\t{r.sharedMaterial?.shader.name}\t{mesh.name}");
        }
        EditorSceneManager.CloseScene(source,true);
        var probes=Group("Interior probes").gameObject.AddComponent<LightProbeGroup>();
        var pts=new List<Vector3>();
        foreach(float y in new[]{13.13f,13.54f,14.04f,14.60f,15.21f,16.05f,16.92f,18.06f,19.26f,20.54f,21.86f,23.16f,24.32f}){
            var radius=y<19.3f?7.21f:7.12f*Mathf.Sqrt(Mathf.Max(.035f,1-Mathf.Pow((y-19.3f)/5.68f,2)));
            int n=Mathf.CeilToInt(radius/(y<17?.88f:1.22f));
            for(int j=0;j<=n;j++){
                int number=j==0?1:Mathf.RoundToInt(j*2*Mathf.PI);
                for(int i=0;i<number;i++){
                    float a=(i+.25f*j)*(Mathf.PI*2/number);
                    pts.Add(new Vector3(Mathf.Cos(a)*radius*j/n,y,-8.5f+Mathf.Sin(a)*radius*j/n));
                }
            }
        }
        probes.probePositions=pts.ToArray();
        EditorSceneManager.SaveScene(scene,Dir+"/Chamber.unity");
        AssetDatabase.SaveAssets();
        File.WriteAllLines("Build/PalaceReceivers.tsv",review);
        Debug.Log($"NATIVE_GI Prepared contributors={names.Count} maps={mapped} probes={pts.Count}");
    }
}
