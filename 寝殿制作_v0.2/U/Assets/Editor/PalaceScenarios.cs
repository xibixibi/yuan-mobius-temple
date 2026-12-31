using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

public static partial class PalaceLightBake
{
    // The render mesh keeps its procedural surface shader. For Unity's Meta
    // pass use the diffuse reflectance of each material slot in linear space.
    [Serializable] class Finish { public string name,tex,color;public float brightness; }
    [Serializable] class Library {public Finish[] finishes;}
    // One-off migration of the retired R01 volumes. Keep GUIDs and the
    // original data outside Resources so the Player cannot load them.
    public static void RetireVolumes()
    {
        Validate();
        if(!AssetDatabase.IsValidFolder(Dir+"/Retired"))AssetDatabase.CreateFolder(Dir,"Retired");
        foreach(var volume in new[]{"PalaceBounce","PalaceVault","PalaceReturn","PalaceBleed"}){
            var path="Assets/Resources/"+volume+".asset";
            if(!File.Exists(path))continue;
            var error=AssetDatabase.MoveAsset(path,Dir+"/Retired/"+volume+".asset");
            if(error.Length>0)throw new Exception(error);
        }
    }
    public static void CheckReflections(PalaceGI data)
    {
        for(int i=0;i<4;i++){
            var state=data.states[i];
            if(state.specular?.Length!=3 || state.specular.Any(c=>!c || c.mipmapCount<2) ||
                (i<2 && (state.clay?.Length!=3 || state.clay.Any(c=>!c || c.mipmapCount<2))))
                throw new Exception("R01 needs six sets of filtered HDR captures. Run PalaceLightBake.ImportReflections.");
        }
    }
    [MenuItem("圆环境/R01 / 3 导入试拍反射")]
    public static void ImportReflections()
    {
        Validate();
        string folder=Flag("-capturePath","Build/R01Capture");
        string target=Dir+"/Reflections";
        if(!AssetDatabase.IsValidFolder(target))AssetDatabase.CreateFolder(Dir,"Reflections");
        for(int i=0;i<6;i++){
            string prefix=(i<4?"Room":"Grey")+(i%4)+"_";
            var textures=new Cubemap[3];
            for(int j=0;j<textures.Length;j++){
                string file=prefix+j+".exr", path=target+"/"+file;
                File.Copy(Path.Combine(folder,file),path,true);
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
                var importer=(TextureImporter)AssetImporter.GetAtPath(path);
                var settings=new TextureImporterSettings();
                importer.ReadTextureSettings(settings);
                settings.textureShape=TextureImporterShape.TextureCube;
                settings.generateCubemap=TextureImporterGenerateCubemap.FullCubemap;
                settings.cubemapConvolution=TextureImporterCubemapConvolution.Specular;
                settings.sRGBTexture=false;
                settings.mipmapEnabled=true;
                settings.readable=false;
                importer.SetTextureSettings(settings);
                importer.textureCompression=TextureImporterCompression.Uncompressed;
                importer.filterMode=FilterMode.Trilinear;
                importer.wrapMode=TextureWrapMode.Clamp;
                importer.npotScale=TextureImporterNPOTScale.None;
                importer.SaveAndReimport();
                var cube=AssetDatabase.LoadAssetAtPath<Cubemap>(path);
                if(!cube||cube.width!=(j==0?256:128)||cube.mipmapCount<2)throw new Exception("Invalid reflection strip "+path);
                textures[j]=cube;
            }
            var data=AssetDatabase.LoadAssetAtPath<PalaceGI>(SetPath);
            if(i<4)data.states[i].specular=textures;
            else data.states[i%4].clay=textures;
            EditorUtility.SetDirty(data);AssetDatabase.SaveAssets();
            Debug.Log($"NATIVE_CUBE imported {prefix} {textures[0].format} mips={textures[0].mipmapCount}");
        }
        CheckReflections(Validate());
    }
    static void Palette(){
        string art="Assets/StreamingAssets/Palace/";
        var finishes=JsonUtility.FromJson<Library>(File.ReadAllText(art+"layout.json")).finishes;
        foreach(var f in finishes){
            var mat=AssetDatabase.LoadAssetAtPath<Material>(Dir+"/Surfaces/R01 "+f.name+".mat");
            if(!mat||!ColorUtility.TryParseHtmlString("#"+f.color,out var tint))continue;
            var c=tint.linear;
            if(!string.IsNullOrEmpty(f.tex)){
                var tex=new Texture2D(2,2,TextureFormat.RGBA32,true,false);
                if(!tex.LoadImage(File.ReadAllBytes(art+f.tex+".png")))throw new Exception(f.tex);
                int mip=Math.Max(0,tex.mipmapCount-6);
                var pixels=tex.GetPixels32(mip);var sum=Color.black;
                foreach(Color32 pixel in pixels)sum+=((Color)pixel).linear;
                c*=sum/pixels.Length;
                Object.DestroyImmediate(tex);
            }
            c*=Mathf.Clamp(f.brightness,.5f,1.1f);
            if(f.name.Contains("Bronze")||f.name.Contains("Burnish")||f.name=="gold")c*=.21f;
            c.r=Mathf.Clamp(c.r,.004f,.78f);c.g=Mathf.Clamp(c.g,.004f,.78f);c.b=Mathf.Clamp(c.b,.004f,.78f);c.a=1;
            mat.SetColor("_BaseColor",c.gamma);
            EditorUtility.SetDirty(mat);
        }
        AssetDatabase.SaveAssets();
    }
    // Diagnostic only. Unity 6000.6 writes overlapPixelIndex per atlas
    // as a counted list of uints. Do not rely on this for binding.
    static void ReportCoverage(string key,Texture2D[] maps)
    {
        var folder="Temp/LightBakerOutput";
        if(!Directory.Exists(folder))return;
        long total=0, pixels=0;int visited=0;
        foreach(var map in maps)pixels+=(long)map.width*map.height;
        foreach(string path in Directory.GetFiles(folder,"overlapPixelIndex*.uint",SearchOption.AllDirectories)){
            try{
                using var bytes=File.OpenRead(path);
                if(bytes.Length<8)continue;
                using var r=new BinaryReader(bytes);
                long n=r.ReadInt64();
                if(n<0 || bytes.Length!=8+n*4)continue;
                total+=n;visited++;
            }catch(IOException){continue;}
        }
        if(visited==maps.Length)
            Debug.Log($"NATIVE_UV {key} pixels={pixels} overlapping={total} fraction={total/(double)pixels:F6}");
    }
    static string Flag(string key,string fallback){
        var args=Environment.GetCommandLineArgs();
        var i=Array.IndexOf(args,key);
        return i>=0&&i+1<args.Length?args[i+1]:fallback;
    }
    static readonly string[] names={"Dawn","Night","ReverseDawn","ReverseNight","SkyDawn","SkyNight"};
    public static PalaceGI Validate()
    {
        var data=AssetDatabase.LoadAssetAtPath<PalaceGI>(SetPath);
        if(!data || data.states.Length!=6)throw new Exception("Run PalaceLightBake.Bake first");
        foreach(var state in data.states)
            if(state==null||state.maps==null||state.maps.Length<1||state.maps.Any(t=>!t)||!state.probes||state.probes.count<1||
                state.receivers.Length<1||state.receivers.Any(x=>!x.mesh||x.index<0||x.index>=state.maps.Length||!x.mesh.HasVertexAttribute(VertexAttribute.TexCoord1)))
                throw new Exception("Missing Unity lightmaps or probe set at "+SetPath);
        var ids=data.states[0].receivers.Select(r=>r.renderer).ToArray();
        if(ids.Distinct().Count()!=ids.Length || data.states.Any(s=>!s.receivers.Select(r=>r.renderer).SequenceEqual(ids)) ||
            data.states.Select(s=>s.probes).Distinct().Count()!=data.states.Length ||
            data.states.Select(s=>s.maps[0]).Distinct().Count()!=data.states.Length)
            throw new Exception("R01 scenarios have inconsistent receivers or duplicate bakes");
        return data;
    }
    [MenuItem("圆环境/R01 / 2 烘焙晨夜与翻面")]
    public static void Bake()
    {
        var data=AssetDatabase.LoadAssetAtPath<PalaceGI>(SetPath);
        if(!data){
            data=ScriptableObject.CreateInstance<PalaceGI>();
            AssetDatabase.CreateAsset(data,SetPath);
        }
        Palette();
        foreach(int i in Flag("-cases","0,1,2,3,4,5").Split(',').Select(int.Parse)){
            EditorUtility.UnloadUnusedAssetsImmediate();
            var stamp=DateTime.UtcNow;
            var scene=EditorSceneManager.OpenScene(Dir+"/Chamber.unity");
            bool reverse=i==2||i==3, night=i%2!=0, skyOnly=i>=4;
            string key=names[i];
            if(reverse){
                GameObject.Find("Furniture").transform.localScale=new Vector3(-1,1,1);
                foreach(Transform leg in GameObject.Find("Lectern").transform){
                    var p=leg.position;var q=leg.rotation;
                    leg.SetPositionAndRotation(new Vector3(-p.x,p.y,p.z),new Quaternion(q.x,-q.y,-q.z,q.w));
                }
            }
            foreach(var r in Object.FindObjectsByType<MeshRenderer>())
                if(IsEmitter(r.name))r.gameObject.SetActive(false);
            RenderSettings.skybox=null;
            RenderSettings.ambientMode=AmbientMode.Flat;
            RenderSettings.ambientLight=Color.black;
            var hub=new GameObject("Mixed direct sources").transform;
            if(!skyOnly){
                var lights=PalaceLights.Create(hub,night,reverse);
                foreach(var l in lights){
                    l.lightmapBakeType=LightmapBakeType.Mixed;
                    l.bounceIntensity=1;
                }
                RenderSettings.sun=lights[0];
            }
            // The glazed aperture sees a diffuse sky in addition to the direct
            // sun/moon. A baked disc occupies its clear opening, facing inward.
            var fill=new GameObject("Oculus · diffuse sky").AddComponent<Light>();
            fill.type=LightType.Disc;
            fill.lightmapBakeType=LightmapBakeType.Baked;
            fill.range=28;
            fill.areaSize=new Vector2(.97f,.97f);
            fill.intensity=night?24f:135f;
            fill.color=night?new Color(.61f,.74f,1f):new Color(.843f,.913f,1f);
            fill.shadows=LightShadows.Soft;
            fill.transform.SetPositionAndRotation(new Vector3(0,24.71f,-8.5f),Quaternion.Euler(90,0,0));
            var set=new LightingSettings();
            set.name="URP · Baked Indirect";
            set.realtimeGI=false;
            set.bakedGI=true;
            set.mixedBakeMode=MixedLightingMode.IndirectOnly;
            set.lightmapper=LightingSettings.Lightmapper.UnityComputeGPU;
            set.directionalityMode=LightmapsMode.NonDirectional;
            set.lightmapCompression=LightmapCompression.None;
            set.lightmapResolution=int.Parse(Flag("-density","19"));
            set.lightmapMaxSize=2048;
            set.lightmapPadding=4;
            set.directSampleCount=64;
            set.indirectSampleCount=int.Parse(Flag("-paths","256"));
            set.environmentSampleCount=64;
            set.maxBounces=4;
            set.lightProbeSampleCountMultiplier=3;
            set.indirectScale=1.46f;
            set.albedoBoost=1;
            set.filteringMode=LightingSettings.FilterMode.Auto;
            set.ao=false;
            Lightmapping.lightingSettings=Keep(set,Dir+"/R01.lighting");
            if(!EditorSceneManager.SaveScene(scene,Dir+"/"+key+".unity"))throw new Exception("Save scenario");
            Debug.Log($"NATIVE_GI start {key} {Lightmapping.lightingSettings.lightmapper}");
            if(!Lightmapping.Bake())throw new Exception("Failed to start Unity lightmapping");
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            var maps=LightmapSettings.lightmaps.Select(x=>x.lightmapColor).ToArray();
            ReportCoverage(key,maps);
            var probes=LightmapSettings.lightProbes;
            Debug.Log($"NATIVE_GI generated {key} atlas={maps.Length} probes={(probes?probes.count:0)} probePath={AssetDatabase.GetAssetPath(probes)}");
            if(!probes||probes.count==0||maps.Length==0)throw new Exception("Empty baked data");
            var targets=Object.FindObjectsByType<MeshRenderer>().Where(r=>r.lightmapIndex>=0&&r.lightmapIndex<maps.Length)
                 .Select(r=>new PalaceGI.Binding{renderer=r.name,mesh=r.GetComponent<MeshFilter>().sharedMesh,index=r.lightmapIndex,scaleOffset=r.lightmapScaleOffset})
                 .OrderBy(m=>m.renderer).ToArray();
            if(targets.Length==0)throw new Exception("No lightmapped surfaces");
            var native=Object.Instantiate(probes);
            native.name=key+" probes";
            var saved=Keep(native,Dir+"/"+key+"Probes.asset");
            data=AssetDatabase.LoadAssetAtPath<PalaceGI>(SetPath);
            data.states[i]=new PalaceGI.Scenario{maps=maps,probes=saved,receivers=targets};
            EditorUtility.SetDirty(data);
            AssetDatabase.SaveAssets();
            Debug.Log($"NATIVE_GI saved {key} surfaces={targets.Length} atlases={string.Join(",",maps.Select(t=>t.width+"x"+t.height))} sec={(DateTime.UtcNow-stamp).TotalSeconds:F2}");
        }
        if(Flag("-cases","")=="")Validate();
    }
}