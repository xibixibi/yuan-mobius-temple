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
    RoomLights lights;
    readonly PalaceLights palaceLights;
    readonly Vector3 defaultTorchPosition;
    readonly Quaternion defaultTorchRotation;
    bool Official=>room==0 && palaceLights!=null;
    int diagnosis=13,appliedMode;
    ReflectionProbe palaceProbe;
    Texture OfficialReflection => !palaceProbe || !palaceProbe.isActiveAndEnabled ? null :
        palaceProbe.mode==ReflectionProbeMode.Realtime ? palaceProbe.realtimeTexture :
        palaceProbe.mode==ReflectionProbeMode.Custom ? palaceProbe.customBakedTexture : palaceProbe.bakedTexture;
    RoomMirrors mirrors;
    readonly WaterMirror water;
    readonly HolyAir air;
    readonly SacredFixtures fixtures;
    readonly PointShadowCells shadowCells;
    readonly UniversalRenderPipelineAsset pipe;
    readonly VolumeProfile grade;
    Texture3D radiance,traffic;
    readonly Texture2D grain;
    int room=-1,dirtyFrame;
    // Retained for the legacy-room preview only.
    float bedroomGainDeadline;
    bool applied,previousTorch;
    public bool Night{get;private set;}
    public int Dirt{get;private set;}
    public int Quality{get;private set;}=-1;
    public bool FSR{get;private set;}
    bool ReflectionsReady=>Official ? PalaceGI.Ready : mirrors!=null && mirrors.Ready;
    public bool Ready=>applied && ReflectionsReady && Time.frameCount>=dirtyFrame+12;
    public Vector2Int WaterResolution=>water.Resolution;
    public int MirrorEdge=>Official ? (OfficialReflection?OfficialReflection.width:0) : mirrors?.Edge??0;
    public bool Prefiltered=>Official ? OfficialReflection && OfficialReflection.mipmapCount>1 : mirrors!=null && mirrors.Prefiltered;
    public int Room=>room;
    public bool Back{get;private set;}
    public bool HasTransfer=>Official ? grain && (LightmapSettings.lightProbes || LightmapSettings.lightmaps.Length>0) :
        radiance && grain && traffic;

    public LightingStudio(TempleLoop t,Camera camera,Light portable)
    {
        world=t;cam=camera;torch=portable;
        layers=t.temple.GetComponent<EnvironmentLayers>();
        cameraData=camera.GetUniversalAdditionalCameraData();
        pipe=GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
        if(pipe==null)throw new InvalidOperationException("需要 URP PC 管线。");
        grain=Resources.Load<Texture2D>("LimeWash");
        if(!grain)throw new InvalidOperationException("缺少 LimeWash 表面微纹理。");
        defaultTorchPosition=torch.transform.localPosition;
        defaultTorchRotation=torch.transform.localRotation;
        if(PalaceAssembly.Active)palaceLights=new PalaceLights(t.transform);
        Shader.SetGlobalTexture("_YGrainTex",grain);
        Shader.SetGlobalVector("_YGreatAxis",HolyAir.Clerestory);
        QualitySettings.realtimeReflectionProbes=true;
        QualitySettings.vSyncCount=0;
        Application.targetFrameRate=-1;
        var volume=UnityEngine.Object.FindAnyObjectByType<Volume>();
        if(volume)grade=volume.profile;
        water=new WaterMirror(camera);
        air=new HolyAir(t);
        fixtures=new SacredFixtures(t);
        shadowCells=new PointShadowCells(t);
        RenderSettings.sun=null;
        RenderSettings.skybox=Resources.Load<Material>("KeepSky");
        cam.clearFlags=CameraClearFlags.Skybox;
        RenderSettings.fog=false;
        RenderSettings.ambientMode=AmbientMode.Flat;
        cam.allowHDR=true;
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
    // Other rooms still use their original artwork. Defer their lookups and
    // legacy probe capture until leaving R01, never require them on startup.
    void PrepareOtherRooms()
    {
        if(lights!=null)return;
        radiance=Resources.Load<Texture3D>("VaultRadiance");
        traffic=Resources.Load<Texture3D>("FootTraffic");
        if(!HasTransfer)throw new InvalidOperationException("缺少其他房间的旧版光照数据。");
        Shader.SetGlobalTexture("_YVault",radiance);
        Shader.SetGlobalTexture("_YTraffic",traffic);
        lights=new RoomLights(world);
        mirrors=new RoomMirrors(world);
    }

    public void Diagnose(int mode)
    {
        if(mode<1 || mode>13)throw new ArgumentOutOfRangeException(nameof(mode));
        if(diagnosis==mode)return;
        diagnosis=mode;
        if(applied && Official)Set(room,Night,Dirt,Quality,FSR);
    }
    public void ForRoom(int id) { if(applied)Set(id,Night,Dirt,Quality,FSR); }
    public void Set(int id,bool night,int dirt,int quality,bool useFSR)
    {
        if((uint)id>=15u)throw new ArgumentOutOfRangeException(nameof(id));
        dirt=Mathf.Clamp(dirt,0,4);quality=Mathf.Clamp(quality,0,3);
        if(applied&&room==id&&Night==night&&Back==world.back&&Dirt==dirt&&Quality==quality&&FSR==useFSR&&previousTorch==torch.enabled&&appliedMode==diagnosis)return;
        appliedMode=diagnosis;
        bool changeQuality=Quality!=quality||FSR!=useFSR;
        if(PalaceAssembly.Active || id!=0 || !applied || room!=0 || CaptureTime>=0)bedroomGainDeadline=0;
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
        bool palace=Official;
        pipe.colorGradingMode=palace?ColorGradingMode.HighDynamicRange:ColorGradingMode.LowDynamicRange;
        if(!palace)PrepareOtherRooms();
        RenderSettings.ambientMode=AmbientMode.Flat;
        RenderSettings.ambientLight=palace ? Color.black : outside.gamma;
        RenderSettings.fogColor=airColor;
        cam.backgroundColor=night?new(.020f,.041f,.106f):new(.59f,.60f,.74f);
        cameraData.renderPostProcessing=!palace || diagnosis!=11;
        torch.type=palace?LightType.Spot:LightType.Point;
        torch.range=palace?5.4f:4.5f;
        torch.color=palace?(Back?new(.838f,.92f,1f):new Color(1f,.91f,.766f)):
                          (Back?new(.81f,.91f,1f):new Color(1f,.88f,.66f));
        torch.shadows=palace?LightShadows.Soft:LightShadows.None;
        if(palace)
        {
            torch.spotAngle=94f; torch.innerSpotAngle=37f;
            torch.shadowNearPlane=.025f;
            torch.shadowBias=.26f; torch.shadowNormalBias=.24f;
            var additional=torch.GetUniversalAdditionalLightData();
            additional.usePipelineSettings=false;
            additional.additionalLightsShadowResolutionTier=Mathf.Clamp(quality-1,0,2);
            additional.softShadowQuality=quality>=3?SoftShadowQuality.High:SoftShadowQuality.Medium;
            if(diagnosis==9)torch.enabled=true;
            else if(diagnosis<10)torch.enabled=false;
            previousTorch=torch.enabled;
        }
        else
            torch.transform.SetLocalPositionAndRotation(defaultTorchPosition,defaultTorchRotation);
        if(grade)
        {
            // Open the toe before ACES, identically for either hour. Keep
            // zero black and don't change the shoulder around wicks.
            if(!grade.TryGet<ShadowsMidtonesHighlights>(out var tone) && palace)
                tone=grade.Add<ShadowsMidtonesHighlights>();
            if(tone){
                tone.active=palace;
                tone.shadows.Override(new Vector4(1f,1f,1f,.185f));
                tone.shadowsStart.Override(0f);
                tone.shadowsEnd.Override(.085f);
            }
            if(grade.TryGet<Tonemapping>(out var tm))tm.mode.value=TonemappingMode.ACES;
            if(grade.TryGet<Vignette>(out var vg))vg.intensity.value=palace?.088f:.205f;
            if(grade.TryGet<Bloom>(out var bl))
            {
                bl.intensity.value=palace ? .164f : (night?.58f:.63f);
                bl.highQualityFiltering.value=quality>=2;
                bl.scatter.value=palace?.493f:.672f;
                bl.threshold.value=palace?1.16f:1.03f;
            }
            if(grade.TryGet<ColorAdjustments>(out var ca))
            {
                ca.postExposure.value=palace?1.22f:(night?.60f:.39f)-.013f*dirt;
                ca.saturation.value=palace?-2:(Back?-5:1)-1.0f*dirt;
                ca.contrast.value=palace ? -6 : (night?6:4);
            }
        }
        lights?.Sync(id,night,Back,dirt,quality,previousTorch);
        air.Sync(id,night,Back,dirt,quality);
        fixtures.Sync(id,night,Back,dirt,quality);
        mirrors?.Sync(id,night,Back,dirt,quality);
        palaceLights?.Sync(palace,night,Back,quality,diagnosis);
        PalaceGI.Apply(world,palace,Night,Back,diagnosis);
        if(palace && (!palaceProbe || !palaceProbe.isActiveAndEnabled))
        {
            palaceProbe=null;
            foreach(var probe in UnityEngine.Object.FindObjectsByType<ReflectionProbe>())
                if(probe.isActiveAndEnabled && probe.bounds.Contains(new Vector3(0,14.8f,-8.5f)))
                {palaceProbe=probe;break;}
        }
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
    // The hand light remains attached to the camera. Pull the source towards
    // the eye when a wall would get between them. Ray tests protect fixture
    // placement only. Occlusion on the receiving surfaces comes from URP.
    void CarryTorch()
    {
        const int mask=~((1<<2)|(1<<5));
        var eye=cam.transform;
        float d=Physics.SphereCast(eye.position,.045f,eye.forward,out var front,1.2f,mask,QueryTriggerInteraction.Ignore)
            ? front.distance+.045f : 1.245f;
        Vector3 offset=new(.087f,-.079f,.046f);
        Vector3 hand=eye.TransformDirection(offset);
        float reach=Physics.SphereCast(eye.position,.033f,hand.normalized,out var side,hand.magnitude,mask,QueryTriggerInteraction.Ignore)
            ? Mathf.Clamp01((side.distance-.005f)/hand.magnitude):1;
        offset*=reach*Mathf.SmoothStep(0,1,Mathf.InverseLerp(.08f,.46f,d));
        torch.transform.SetLocalPositionAndRotation(offset,Quaternion.LookRotation(Vector3.forward*1.55f-offset));
        float gap=Mathf.Max(.06f,d-offset.z);
        float target=Mathf.Min(1.86f,1.72f*gap*gap);
        torch.intensity=CaptureTime>=0 || torch.intensity>target ? target :
            Mathf.Lerp(torch.intensity,target,1-Mathf.Exp(-13*Time.unscaledDeltaTime));
    }

    public void Tick()
    {
        float time=CaptureTime<0?Time.unscaledTime:CaptureTime;
        Shader.SetGlobalFloat(Clock,time);
        if(Official && torch.enabled)CarryTorch();
        var pos=torch.transform.position;
        Shader.SetGlobalVector(Hand,new Vector4(pos.x,pos.y,pos.z,torch.enabled?1:0));
        if(!Official && torch.enabled)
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
        world.TrimOccluded(cam.transform.position,ReflectionsReady);
        shadowCells.Sync();
        if(Official)palaceLights.Tick(time);
        else lights.Tick(time,CaptureTime>=0);
        air.Tick(time);fixtures.Tick(time);
        if(!Official && (CaptureTime>=0 || room!=0 || time>=bedroomGainDeadline))mirrors.Tick();
        water.Tick(room,Quality);
    }
    public void Dispose()
    {
        palaceLights?.Dispose();shadowCells.Dispose();water.Dispose();mirrors?.Dispose();fixtures.Dispose();air.Dispose();lights?.Dispose();
    }
}
