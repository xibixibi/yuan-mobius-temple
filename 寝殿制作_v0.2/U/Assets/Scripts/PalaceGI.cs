using UnityEngine.Rendering.Universal;
using System;
using UnityEngine;
using UnityEngine.Rendering;
using System.Collections.Generic;
using System.Linq;

// References to Unity's baked assets. Index order is dawn, night, mirrored dawn,
// mirrored night. Two extra runs isolate diffuse skylight for the grey-room study.
public sealed class PalaceGI : ScriptableObject
{
    [Serializable] public struct Binding {
        public string renderer;
        public Mesh mesh;
        public int index;
        public Vector4 scaleOffset;
    }
    [Serializable] public sealed class Scenario {
        public Texture2D[] maps;
        public Cubemap[] specular;
        public Cubemap[] clay;
        public LightProbes probes;
        public Binding[] receivers;
    }
    public Scenario[] states=new Scenario[6];
    static TempleLoop owner;
    static PalaceGI library;
    static Dictionary<string,MeshRenderer> surfaces;
    static int bound=-1;
    static bool grey;
    static LightmapData[] house;
    static LightProbes original;
    static LightmapsMode lightingMode;
    public static bool Captured => captures.Count>0 && captures.All(c=>c && c.isActiveAndEnabled &&
        c.customBakedTexture && c.customBakedTexture.mipmapCount>1);
    static readonly List<ReflectionProbe> captures=new();
    public static bool Ready => captures.All(p=>!p || !p.isActiveAndEnabled || p.customBakedTexture);
    static bool capturePass;
    public static void CapturePass(bool value)=>capturePass=value;

    static void PlaceProbe(string name,Vector3 eye,Vector3 centre,Vector3 size,int resolution,int priority)
    {
        var item=new GameObject(name);
        item.transform.SetParent(owner.transform,false);
        item.transform.position=eye;
        var probe=item.AddComponent<ReflectionProbe>();
        probe.mode=ReflectionProbeMode.Custom;
        probe.refreshMode=ReflectionProbeRefreshMode.ViaScripting;
        probe.timeSlicingMode=ReflectionProbeTimeSlicingMode.NoTimeSlicing;
        probe.boxProjection=true;
        probe.center=centre-eye;
        probe.size=size;
        probe.importance=priority;
        probe.blendDistance=priority==0?.8f:1.5f;
        probe.hdr=true;
        probe.resolution=resolution;
        probe.nearClipPlane=.075f;probe.farClipPlane=22;
        probe.clearFlags=ReflectionProbeClearFlags.SolidColor;
        probe.backgroundColor=Color.black;
        probe.cullingMask=~((1<<5)|(1<<2));
        captures.Add(probe);
    }
    // Place Unity's probe anchor just off the visible surface of a large
    // assembly. A cabinet AABB centre lies inside opaque wood. A whole
    // crown's centre is in the skylight, metres away from the actual ribs.
    // The anchor follows the object's parent through every reflection/hinge.
    static void PlaceAnchor(MeshRenderer r)
    {
        string id=r.name;
        if(!id.StartsWith("PC_"))return;
        var p=r.bounds.center;
        var axis=new Vector3(0,p.y,-8.5f);
        var outward=(p-axis).normalized;
        bool part(string prefix)=>id.StartsWith("PC_"+prefix,StringComparison.Ordinal);
        if(part("VLTAstrarium"))p=new Vector3(4.74f,21.05f,-8.5f);
        else if(part("VLTCrown"))p=new Vector3(1.67f,23.77f,-8.5f);
        else if(part("F01_"))p=new Vector3(0,15.09f,-5.68f);
        else if(part("F02_"))p.z-=.37f;
        else if(part("D07_"))p.z-=.65f;
        else if(part("BayCarving")||part("HearthRelief")||part("Flue"))p=new Vector3(Mathf.Sign(p.x)*5.66f,16.40f,-7.965f);
        else if(part("Cabinet")||part("WardrobeReturns")||part("Hinge"))p=axis+outward*4.97f;
        else if(part("BookReturns")||part("F08_"))p-=outward*.61f;
        else if(part("F13_")||part("D02_"))p-=outward*.83f;
        else if(part("AtticBase")||part("Join")||part("SouthPortal")||part("Service")||part("Portal")||part("MoonFrame"))
            p=axis+outward*6.36f;
        else if(part("TriptychFrame")||part("NicheTrim")||part("F07_")||part("F11_")||part("F06_"))
            p-=outward*.73f;
        else return;
        var socket=new GameObject("GI anchor").transform;
        socket.SetParent(r.transform,false);
        socket.position=p;
        r.probeAnchor=socket;
    }
    static void Connect(TempleLoop world)
    {
        owner=world;
        library=Resources.Load<PalaceGI>("R01Lightmaps");
        if(!library)throw new InvalidOperationException("R01 needs PalaceLightBake.Bake");
        house=LightmapSettings.lightmaps;
        original=LightmapSettings.lightProbes;
        lightingMode=LightmapSettings.lightmapsMode;
        bound=-1;
        captures.Clear();
        var room=world.temple.Cast<Transform>().Single(t=>t.name.StartsWith("R01_"));
        surfaces=new Dictionary<string,MeshRenderer>();
        foreach(var r in room.GetComponentsInChildren<MeshRenderer>(true)){
            if(!r.enabled || r.shadowCastingMode==ShadowCastingMode.ShadowsOnly)continue;
            if(r.name.StartsWith("PC_")||r.name.StartsWith("R01_S_")||r.name.StartsWith("寝殿_")){
                surfaces.TryAdd(r.name,r);
                r.lightProbeUsage=LightProbeUsage.BlendProbes;
                PlaceAnchor(r);
                r.reflectionProbeUsage=ReflectionProbeUsage.BlendProbes;
                if(r.shadowCastingMode!=ShadowCastingMode.Off && (r.name.Contains("OctopartiteVault")||r.name.Contains("RoundWall")||r.name.Contains("Murals")||
                    r.name.StartsWith("PC_Stories")||r.name.StartsWith("PC_VLTCrown")||r.name.StartsWith("PC_VLTAstrarium")))
                    r.shadowCastingMode=ShadowCastingMode.TwoSided;
                if(r.name.StartsWith("PC_VLTGlass"))r.shadowCastingMode=ShadowCastingMode.Off;
            }
        }
        PlaceProbe("R01 · Nave",new Vector3(0,14.84f,-8.5f),new Vector3(0,18.6f,-8.5f),new Vector3(17,13.8f,17),256,0);
        PlaceProbe("R01 · Hearth",new Vector3(3.58f,14.73f,-8.91f),new Vector3(5.11f,15.1f,-9.16f),new Vector3(6.56f,5.9f,8.9f),128,2);
        PlaceProbe("R01 · Bed",new Vector3(0,14.91f,-5.19f),new Vector3(0,14.8f,-4.12f),new Vector3(5.65f,4.9f,5.15f),128,1);
    }
    public static void Apply(TempleLoop world,bool active,bool night,bool back,int mode)
    {
        Shader.SetGlobalFloat("_R01Official",active?1:0);
        Shader.SetGlobalFloat("_R01Diagnostic",active?mode:13);
        if(!active){
            if(owner==world && bound>=0){
                foreach(var c in captures)c.enabled=false;
                LightmapSettings.lightmapsMode=lightingMode;
                LightmapSettings.lightmaps=house;
                LightmapSettings.lightProbes=original;
                foreach(var pair in library.states[bound].receivers)surfaces[pair.renderer].lightmapIndex=-1;
                bound=-1;
            }
            return;
        }
        if(owner!=world)Connect(world);
        int idx=(mode==2?4:back?2:0)+(night?1:0);
        var refresh=idx!=bound;
        if(refresh){
            var state=library.states[idx];
            if(state?.maps==null||state.maps.Length==0||!state.probes)throw new InvalidOperationException("Empty R01 bake "+idx);
            LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
            LightmapSettings.lightmaps=state.maps.Select(t=>new LightmapData{lightmapColor=t}).ToArray();
            LightmapSettings.lightProbes=state.probes;
            LightProbes.Tetrahedralize();
            foreach(var pair in state.receivers){
                if(!surfaces.TryGetValue(pair.renderer,out var r))throw new InvalidOperationException("Missing GI receiver "+pair.renderer);
                var filter=r.GetComponent<MeshFilter>();
                if(filter.sharedMesh!=pair.mesh)filter.sharedMesh=pair.mesh;
                r.lightmapIndex=pair.index;
                r.lightmapScaleOffset=pair.scaleOffset;
            }
            bound=idx;
            Debug.Log($"NATIVE_GI state={bound} atlas={state.maps.Length} receivers={state.receivers.Length} probes={LightmapSettings.lightProbes.count}");
        }
        refresh |= grey!=(mode==12);
        grey=mode==12;
        for(int j=0;j<captures.Count;j++){
            var probe=captures[j];
            bool enable=mode>=10 && !capturePass;
            bool needs=refresh||!probe.enabled;
            probe.enabled=enable;
            if(!enable || !needs)continue;
            if(j==1){
                var pos=probe.transform.position;pos.x=(back?-1:1)*Mathf.Abs(pos.x);
                probe.transform.position=pos;
                var relative=probe.center;relative.x=(back?-1:1)*Mathf.Abs(relative.x);
                probe.center=relative;
            }
            var table=grey?library.states[idx].clay:library.states[idx].specular;
            probe.customBakedTexture=table?.Length>j?table[j]:null;
            probe.enabled=probe.customBakedTexture;
        }
    }
    // The same preset, shadow maps, UV2, SH and physical light sources as
    // the Player. Save linear scene radiance, no exposure or display pass.
    public static void Export(string directory,int index,bool clay)
    {
        var eye=new GameObject("R01 Reflection Capture");
        var camera=eye.AddComponent<Camera>();
        camera.enabled=false;
        camera.allowHDR=true;
        camera.allowMSAA=false;
        camera.useOcclusionCulling=false;
        camera.aspect=1;camera.fieldOfView=90;
        camera.clearFlags=CameraClearFlags.SolidColor;
        camera.backgroundColor=Color.black;
        var data=camera.GetUniversalAdditionalCameraData();
        data.renderShadows=true; data.renderPostProcessing=false;
        data.antialiasing=AntialiasingMode.None;
        var axes=new[]{Vector3.right,Vector3.left,Vector3.up,Vector3.down,Vector3.forward,Vector3.back};
        for(int j=0;j<captures.Count;j++){
            var probe=captures[j];
            int edge=probe.resolution;
            camera.cullingMask=probe.cullingMask;
            camera.nearClipPlane=probe.nearClipPlane;camera.farClipPlane=probe.farClipPlane;
            var strip=new Texture2D(edge*6,edge,TextureFormat.RGBAHalf,false,true);
            var face=RenderTexture.GetTemporary(edge,edge,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            var request=new RenderPipeline.StandardRequest{destination=face};
            var prev=RenderTexture.active;
            for(int i=0;i<6;i++){
                var up=i==2?Vector3.back:i==3?Vector3.forward:Vector3.up;
                var pos=probe.transform.position;
                if(j==1)pos.x=Mathf.Abs(pos.x)*(index>=2?-1:1);
                eye.transform.SetPositionAndRotation(pos,Quaternion.LookRotation(axes[i],up));
                RenderPipeline.SubmitRenderRequest(camera,request);
                RenderTexture.active=face;
                strip.ReadPixels(new Rect(0,0,edge,edge),edge*i,0,false);
                RenderTexture.active=prev;
            }
            strip.Apply(false);
            string label=clay?"Grey":"Room";
            System.IO.File.WriteAllBytes(System.IO.Path.Combine(directory,$"{label}{index}_{j}.exr"),strip.EncodeToEXR(Texture2D.EXRFlags.CompressZIP));
            Destroy(strip);RenderTexture.ReleaseTemporary(face);
        }
        Destroy(eye);
        Debug.Log($"NATIVE_CUBE state={index} clay={clay} count={captures.Count}");
    }
}
