using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// The room's physical pose, hour, weathering and quality remain independent.
// The development controls never advance a game state or persist a save.
public sealed class LightingStudio : IDisposable
{
    static readonly int Hand=Shader.PropertyToID("_YHand");
    static readonly int Clock=Shader.PropertyToID("_YClock");
    static readonly int[] Atlas={1024,2048,2048,4096};
    static readonly float[] Distance={12,18,24,32};
    readonly TempleLoop world;
    readonly EnvironmentLayers layers;
    readonly Camera cam;
    readonly UniversalAdditionalCameraData cameraData;
    readonly Light torch;
    readonly RoomLights lights;
    readonly RoomMirrors mirrors;
    readonly WaterMirror water;
    readonly HolyAir air;
    readonly SacredFixtures fixtures;
    readonly PointShadowCells shadowCells;
    readonly UniversalRenderPipelineAsset pipe;
    readonly VolumeProfile grade;
    readonly Texture3D radiance,traffic,bedroom;
    readonly Texture2D grain;
    int room=-1,dirtyFrame;
    // Same-room state changes also ramp the four lamps. In real time the
    // probe's 12-frame minimum alone is insufficient at high refresh rates.
    float bedroomGainDeadline;
    bool applied,previousTorch;
    public bool Night{get;private set;}
    public int Dirt{get;private set;}
    public int Quality{get;private set;}=-1;
    public bool FSR{get;private set;}
    public bool Ready=>applied&&mirrors.Ready&&Time.frameCount>=dirtyFrame+12;
    public Vector2Int WaterResolution=>water.Resolution;
    public int MirrorEdge=>mirrors.Edge;
    public bool Prefiltered=>mirrors.Prefiltered;
    public int Room=>room;
    public bool Back{get;private set;}
    public bool HasTransfer=>radiance&&grain&&traffic&&bedroom;

    public LightingStudio(TempleLoop t,Camera camera,Light portable)
    {
        world=t;cam=camera;torch=portable;
        layers=t.temple.GetComponent<EnvironmentLayers>();
        cameraData=camera.GetUniversalAdditionalCameraData();
        pipe=GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
        if(pipe==null)throw new InvalidOperationException("需要 URP PC 管线。");
        radiance=Resources.Load<Texture3D>("VaultRadiance");
        grain=Resources.Load<Texture2D>("LimeWash");
        traffic=Resources.Load<Texture3D>("FootTraffic");
        bedroom=Resources.Load<Texture3D>(PalaceAssembly.Active?"PalaceBounce":"BedroomBounce");
        if(PalaceAssembly.Active)
        {
            var palaceVault=Resources.Load<Texture3D>("PalaceVault");
            if(!palaceVault)throw new InvalidOperationException("R01 缺少宗座宫辐照体，请运行 YuanBaker.BakePalace");
            Shader.SetGlobalTexture("_YPalaceVault",palaceVault);
            var returned=Resources.Load<Texture3D>("PalaceReturn");
            if(!returned)throw new InvalidOperationException("R01 缺少二次反射，请运行 YuanBaker.BakePalace");
            Shader.SetGlobalTexture("_YPalaceReturn",returned);
        }
        if(!HasTransfer)throw new InvalidOperationException("缺少离线辐照体或表面纹理。请重建灯光资源。");
        Shader.SetGlobalTexture("_YVault",radiance);
        Shader.SetGlobalTexture("_YTraffic",traffic);
        Shader.SetGlobalTexture("_YBedroomBounce",bedroom);
        Shader.SetGlobalTexture("_YGrainTex",grain);
        Shader.SetGlobalVector("_YGreatAxis",HolyAir.Clerestory);
        QualitySettings.realtimeReflectionProbes=true;
        QualitySettings.vSyncCount=0;
        Application.targetFrameRate=-1;
        var volume=UnityEngine.Object.FindAnyObjectByType<Volume>();
        if(volume)grade=volume.profile;
        lights=new RoomLights(t);
        mirrors=new RoomMirrors(t);
        water=new WaterMirror(camera);
        air=new HolyAir(t);
        fixtures=new SacredFixtures(t);
        shadowCells=new PointShadowCells(t);
        RenderSettings.sun=null;
        RenderSettings.skybox=Resources.Load<Material>("KeepSky");
        cam.clearFlags=CameraClearFlags.Skybox;
        RenderSettings.fog=false;
        RenderSettings.ambientMode=AmbientMode.Flat;
        cameraData.requiresDepthTexture=true;
        cameraData.renderPostProcessing=true;
        // Keep native resolution and SMAA High. Supersample polygon edges only on explicit request.
        int edgeCount=1;
        var args=Environment.GetCommandLineArgs();
        int arg=Array.IndexOf(args,"-edgeSamples");
        if(arg>=0 && arg+1<args.Length && int.TryParse(args[arg+1],out int request)
           && (request==1||request==2||request==4))edgeCount=request;
        pipe.msaaSampleCount=edgeCount;
        cam.allowMSAA=edgeCount>1;
        if (cameraData.scriptableRenderer is UniversalRenderer renderer)
        {
            var prime=Array.IndexOf(args,"-depthPrime")>=0;
            renderer.depthPrimingMode=prime?DepthPrimingMode.Forced:DepthPrimingMode.Disabled;
            Debug.Log($"ENV Z priming={renderer.depthPrimingMode}");
        }
        Debug.Log($"ENV SAMPLE output samples={edgeCount} allowMSAA={cam.allowMSAA} filmSmoothing=HighSMAA");
    }
    public void ForRoom(int id) { if(applied)Set(id,Night,Dirt,Quality,FSR); }
    public void Set(int id,bool night,int dirt,int quality,bool useFSR)
    {
        if((uint)id>=15u)throw new ArgumentOutOfRangeException(nameof(id));
        dirt=Mathf.Clamp(dirt,0,4);quality=Mathf.Clamp(quality,0,3);
        if(applied&&room==id&&Night==night&&Back==world.back&&Dirt==dirt&&Quality==quality&&FSR==useFSR&&previousTorch==torch.enabled)return;
        bool changeQuality=Quality!=quality||FSR!=useFSR;
        if(id!=0 || !applied || room!=0 || CaptureTime>=0)bedroomGainDeadline=0;
        else if(Night!=night || Back!=world.back || Dirt!=dirt)
            bedroomGainDeadline=Time.unscaledTime+1f/3.5f;
        room=id;Night=night;Dirt=dirt;Quality=quality;FSR=useFSR;
        Back=world.back;previousTorch=torch.enabled;
        if(layers)layers.Apply(Back,Dirt);
        dirtyFrame=Time.frameCount;
        if(changeQuality)
        {
            pipe.upscalingFilter=useFSR?UpscalingFilterSelection.FSR:UpscalingFilterSelection.Auto;
            pipe.renderScale=useFSR?.77f:1f;
            pipe.fsrOverrideSharpness=true;
            pipe.fsrSharpness=.74f;
            pipe.shadowDistance=Distance[quality];
            pipe.additionalLightsShadowmapResolution=Atlas[quality];
            QualitySettings.anisotropicFiltering=quality>=2?AnisotropicFiltering.ForceEnable:AnisotropicFiltering.Enable;
            cameraData.antialiasing=quality>=1?AntialiasingMode.SubpixelMorphologicalAntiAliasing:AntialiasingMode.FastApproximateAntialiasing;
            cameraData.antialiasingQuality=quality>=3?AntialiasingQuality.High:quality==2?AntialiasingQuality.Medium:AntialiasingQuality.Low;
            if(world.rendererData)
                foreach(var feature in world.rendererData.rendererFeatures)
                    if(feature && feature.name.Contains("AmbientOcclusion")) feature.SetActive(quality>0);
        }
        var outside=night?new Color(.049f,.073f,.160f):new Color(.080f,.090f,.171f);
        Color fire=night?new(1.24f,.54f,.173f):new(1.08f,.52f,.212f);
        Color sun=night?new(.19f,.35f,.93f):new(1.55f,.884f,.365f);
        Color airColor=night?new(.047f,.062f,.158f,.0114f):new(.168f,.121f,.161f,.0108f);
        if(Back)
        {
            float loss=Dirt*.25f;
            fire=Color.Lerp(new(.63f,.86f,1.13f),new(.62f,.63f,1.23f),loss);
            sun=Color.Lerp(sun,night?new(.37f,.41f,.95f):new(.65f,.85f,1.2f),.64f+.20f*loss);
            outside=Color.Lerp(outside,new(.082f,.079f,.178f),.46f+.31f*loss);
            airColor=Color.Lerp(airColor,night?new(.089f,.073f,.168f,.014f):new(.151f,.157f,.237f,.014f),.78f);
        }
        Shader.SetGlobalFloat("_YuanBack",Back?1:0);
        Shader.SetGlobalFloat("_YNight",night?1:0);
        Shader.SetGlobalFloat("_YGrime",dirt);
        Shader.SetGlobalFloat("_YQuality",quality);
        Shader.SetGlobalVector("_YVaultTint",outside);
        Shader.SetGlobalVector("_YFire",fire);
        Shader.SetGlobalVector("_YAperture",sun);
        Shader.SetGlobalVector("_YAirColor",airColor);
        RenderSettings.ambientLight=outside.gamma;
        RenderSettings.fogColor=airColor;
        cam.backgroundColor=night?new(.020f,.041f,.106f):new(.59f,.60f,.74f);
        torch.type=LightType.Point;
        torch.range=4.5f;
        torch.color=Back?new(.81f,.91f,1f):new(1f,.88f,.66f);
        if(grade)
        {
            if(grade.TryGet<Bloom>(out var bl))
            {
                bl.intensity.value=night?.58f:.63f;
                bl.highQualityFiltering.value=quality>=2;
                bl.scatter.value=.672f;
                bl.threshold.value=1.03f;
            }
            if(grade.TryGet<ColorAdjustments>(out var ca))
            {
                ca.postExposure.value=(night?.60f:.39f)-.013f*dirt;
                ca.saturation.value=(Back?-5:1)-1.0f*dirt;
                ca.contrast.value=night?6:4;
            }
        }
        lights.Sync(id,night,Back,dirt,quality,previousTorch);
        air.Sync(id,night,Back,dirt,quality);
        fixtures.Sync(id,night,Back,dirt,quality);
        mirrors.Sync(id,night,Back,dirt,quality);
        applied=true;
    }

    public float CaptureTime = -1;
    public void Isolate(int kind)
    {
        air.TestingMuted=kind==1;
        cameraData.renderPostProcessing=kind!=2;
        foreach(var r in world.temple.GetComponentsInChildren<MeshRenderer>())
            if(r.GetComponent<MeshFilter>().sharedMesh.name=="烛焰近晕") r.forceRenderingOff=kind==3;
        Debug.Log($"STUDIO layer={kind} hdr={cam.allowHDR} volume={grade!=null} post={cameraData.renderPostProcessing}");
    }
    public void Tick()
    {
        float time=CaptureTime<0?Time.unscaledTime:CaptureTime;
        Shader.SetGlobalFloat(Clock,time);
        var pos=torch.transform.position;
        Shader.SetGlobalVector(Hand,new Vector4(pos.x,pos.y,pos.z,torch.enabled?1:0));
        if(torch.enabled)
        {
            // Adapt to a wall at arm's length, without ever increasing range.
            int mask=~((1<<2)|(1<<5));
            var eye=cam.transform;
            float Probe(Vector3 dir,float cap)
            {
                return Physics.SphereCast(eye.position,.073f,dir,out RaycastHit hit,cap,mask,QueryTriggerInteraction.Ignore)
                    ?hit.distance+.073f:cap+.073f;
            }
            float d=Probe(eye.forward,1.42f);
            float flank=Mathf.Min(Probe(eye.right,1.15f),Probe(-eye.right,1.15f));
            flank=Mathf.Min(flank,Mathf.Min(Probe((eye.forward+eye.right).normalized,1.15f),
                                             Probe((eye.forward-eye.right).normalized,1.15f)));
            if(Physics.CheckSphere(eye.position,.087f,mask,QueryTriggerInteraction.Ignore))flank=.07f;
            float target=Mathf.Lerp(.028f,2.50f,Mathf.SmoothStep(0,1,Mathf.Clamp01(d/1.42f)));
            target=Mathf.Min(target,.026f+1.89f*flank*flank);
            torch.intensity=CaptureTime>=0?target:Mathf.Lerp(torch.intensity,target,1-Mathf.Exp(-22*Time.unscaledDeltaTime));
        }
        air.PreviewFixed=CaptureTime>=0;
        world.TrimOccluded(cam.transform.position,mirrors.Ready);
        shadowCells.Sync();
        lights.Tick(time,CaptureTime>=0);air.Tick(time);fixtures.Tick(time);
        if(CaptureTime>=0 || room!=0 || time>=bedroomGainDeadline)mirrors.Tick();
        water.Tick(room,Quality);
    }
    public void Dispose()
    {
        shadowCells.Dispose();water.Dispose();mirrors.Dispose();fixtures.Dispose();air.Dispose();lights.Dispose();
    }
}
