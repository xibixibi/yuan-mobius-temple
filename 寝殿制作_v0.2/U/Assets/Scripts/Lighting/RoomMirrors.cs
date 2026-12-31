using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// 只保留当前房的一份实时立方图。捕获点独立于投影盒中心，不跟随玩家。
public sealed class RoomMirrors
{
    readonly TempleLoop world;
    readonly RoomD[] rooms;
    ReflectionProbe probe;
    (int room, bool night, bool back, int dirt, int quality) target = (-1, false, false, 0, 0);
    readonly UniversalRenderPipeline.SingleCameraRequest capture=new();
    static readonly Vector3[] Forward={Vector3.right,Vector3.left,Vector3.up,Vector3.down,Vector3.forward,Vector3.back};
    static readonly int Plane=Shader.PropertyToID("_YWaterPlane");
    readonly ComputeShader filter;
    readonly int kernel;
    Cubemap distant;
    Bounds box;
    Camera mirrorEye;
    RenderTexture cube,convolved,scratch;
    const float Rim=.12f, Spread=200f;
    const int FadeFrames=20;
    int earliestFrame, faceIndex, mip, fadeAt;
    // 与 RoomLights.Exchange / Tick 同步。四席交接与增益追赶同时进行。
    const float SeatTime=2*.08f+3*.07f, GainTime=1f/3.5f;
    bool doorRequest;
    float lightWait, lastLightTick;
    int leaveAt=-1;
    float leaveStart;
    // Fade the URP volume weight, not exposure. Zero intensity would mask
    // the fallback environment with black as soon as the volume is active.
    static float InfluenceBorder(float t)
    {
        // Most floors are 0.55 m from the lower face. Unity weights each
        // fragment by its nearest-face distance divided by blendDistance.
        // Ease the inverse so floor highlights don't snap to full weight.
        const float FloorInset=.55f;
        if(t<.80f)
            return 1f/Mathf.SmoothStep(1f/Spread,1f/FloorInset,t/.80f);
        return Mathf.SmoothStep(FloorInset,Rim,(t-.80f)/.20f);
    }
    void Retire()
    {
        probe.gameObject.SetActive(false);
        probe.customBakedTexture=null;
        leaveAt=-1;
    }
    public bool Ready { get; private set; }
    public int Edge=>Ready&&cube?cube.width:0;
    public bool Prefiltered => Ready && convolved && probe.customBakedTexture==convolved;

    public RoomMirrors(TempleLoop t)
    {
        world=t;
        if(SystemInfo.supportsComputeShaders &&
           SystemInfo.SupportsRandomWriteOnRenderTextureFormat(RenderTextureFormat.ARGBHalf) &&
           (SystemInfo.copyTextureSupport & CopyTextureSupport.DifferentTypes)!=0)
        {
            filter=Resources.Load<ComputeShader>("InteriorProbe");
            if(filter)kernel=filter.FindKernel("ProjectGGX");
        }
        rooms = t.L.rooms;
        // The stock sky reflection brightens polished slabs in rooms outside
        // the current projection box. Use the interior's low indirect level.
        distant=new Cubemap(4,TextureFormat.RGBAHalf,true);
        distant.name="廊间环境反射";
        for(int k=0;k<6;k++)
        {
            var texels=new Color[16];
            for(int j=0;j<16;j++)texels[j]=new Color(.039f,.046f,.079f)*(k==2?1.25f:k==3?.53f:1);
            distant.SetPixels(texels,(CubemapFace)k);
        }
        distant.Apply(true,true);
        RenderSettings.defaultReflectionMode=DefaultReflectionMode.Custom;
        RenderSettings.customReflectionTexture=distant;
        var obj = new GameObject("当前房间反射");
        obj.SetActive(false); // 配好手动刷新后再启用，避免默认的 OnAwake 拍摄。
        obj.transform.SetParent(t.transform, true);
        probe = obj.AddComponent<ReflectionProbe>();
        probe.mode=ReflectionProbeMode.Custom;
        probe.boxProjection = true;
        probe.blendDistance = Rim;
        probe.intensity=1f;
        probe.hdr = true;
        probe.nearClipPlane = .08f;
        probe.shadowDistance = 0f;
        probe.cullingMask = ~((1 << 2) | (1 << 5) | (1 << HolyAir.Layer)); // 排除玩家和 UI
        probe.clearFlags = ReflectionProbeClearFlags.Skybox;
    }

    public void Sync(int room, bool night, bool back, int dirt, int quality)
    {
        var next = (room, night, back, Mathf.Clamp(dirt, 0, 4), Mathf.Clamp(quality, 0, 3));
        if (!probe || target == next) return;
        if(room==0 && PalaceAssembly.Active)
        {
            // No procedural fallback gradients, camera or hand-filtered cube
            // in R01. PalaceGI owns Unity's probe components in this room.
            Retire();
            target=next;doorRequest=false;Ready=true;
            RenderSettings.customReflectionTexture=null;
            return;
        }
        RenderSettings.defaultReflectionMode=DefaultReflectionMode.Custom;
        RenderSettings.customReflectionTexture=distant;
        bool sameGain=target.night==night && target.back==back && target.dirt==dirt;
        bool sameLight=sameGain && target.quality==quality;
        if(room!=target.room)
        {
            doorRequest=(target.room==1 && room==0) || (target.room==0 && room==1);
            lightWait=doorRequest ? SeatTime : 0f;
        }
        // 未交付的门区反射若遇翻面等变光，保留交接余量并计入增益追赶时间。
        else if(doorRequest && !sameGain)
            lightWait=Mathf.Max(lightWait,GainTime);
        lastLightTick=-1f;
        target = next;
        Ready=false;
        // Cancel stale requests during rapid switching. Wait for the door,
        // lights and visibility to update before rendering the first face.
        faceIndex=0; mip=1; fadeAt=-1;
        earliestFrame=Time.frameCount+12;
        if(room!=0 && sameLight && probe.gameObject.activeSelf)
        {
            leaveStart=probe.blendDistance;
            leaveAt=Time.frameCount;
        }
        else Retire();
    }

    static void Release(ref RenderTexture texture)
    {
        if(!texture)return;
        texture.Release();
        Object.Destroy(texture);
        texture=null;
    }

    static RenderTexture NewCube(int edge,string label)
    {
        var t=new RenderTexture(edge,edge,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear)
        {
            dimension=TextureDimension.Cube, useMipMap=true, autoGenerateMips=false,
            wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Trilinear,name=label
        };
        if(!t.Create())throw new System.InvalidOperationException(label+" 创建失败");
        return t;
    }

    void Prepare()
    {
        var r = rooms[target.room];
        var eye = Eye(r.code);
        if (target.back) eye.x = -eye.x;

        // 判房边界在墙中，略向内收。R10 旋梯穿入 R15，投影止于墓窖拱顶上方。
        float floor = r.code == "R10" ? -.9f : r.z0;
        box.SetMinMax(new Vector3(-r.hx + .15f, floor + .05f, -r.s1 + .1f),
                      new Vector3( r.hx - .15f, r.z1 - .05f, -r.s0 - .1f));
        bool bedroom=r.code=="R01";
        // 略越过室内石面和天窗玻璃，止于门槛前；井壁下段不接受寝殿反射。
        if(bedroom)box.SetMinMax(new Vector3(-7.68f,12.55f,-16.18f),new Vector3(7.68f,24.98f,-.82f));
        var offset = box.center - eye;
        var reach = box.extents + new Vector3(Mathf.Abs(offset.x), Mathf.Abs(offset.y), Mathf.Abs(offset.z));
        probe.transform.position = eye;
        probe.farClipPlane = bedroom ? 10.45f : reach.magnitude + .5f;
        probe.clearFlags = bedroom ? ReflectionProbeClearFlags.SolidColor : ReflectionProbeClearFlags.Skybox;
        probe.backgroundColor = bedroom ? Color.black : RenderSettings.fogColor;
        probe.resolution = 32 << target.quality;
        if(!mirrorEye)
        {
            var g=new GameObject("反射取景"){hideFlags=HideFlags.HideAndDontSave};
            mirrorEye=g.AddComponent<Camera>();
            mirrorEye.enabled=false;
            mirrorEye.allowHDR=true;mirrorEye.nearClipPlane=.08f;
            mirrorEye.cullingMask=probe.cullingMask;
            mirrorEye.fieldOfView=90;mirrorEye.aspect=1;
            mirrorEye.useOcclusionCulling=false;
            mirrorEye.allowMSAA=false;
            var data=mirrorEye.GetUniversalAdditionalCameraData();
            data.SetRenderer(1);
            data.renderPostProcessing=false;
            data.requiresDepthTexture=false;data.requiresColorTexture=false;
            data.antialiasing=AntialiasingMode.None;
        }
        mirrorEye.transform.position=eye;
        mirrorEye.farClipPlane=probe.farClipPlane;
        // 缝隙和井深不采室外天空，天光只来自实拍的 OculusGlass。
        // 复用同一相机，每次切房恢复对应的清屏方式与阴影设置。
        mirrorEye.clearFlags=bedroom ? CameraClearFlags.SolidColor : CameraClearFlags.Skybox;
        mirrorEye.backgroundColor=probe.backgroundColor;
        mirrorEye.GetUniversalAdditionalCameraData().renderShadows=bedroom && target.quality>=2;
        int edge=probe.resolution;
        if(cube&&cube.width==edge)return;
        Release(ref cube);Release(ref scratch);Release(ref convolved);
        cube=NewCube(edge,"室内实景镜像");
        capture.destination=cube;
        if(filter && target.quality>=2)
        {
            convolved=NewCube(edge,"室内粗糙度反射");
            scratch=new RenderTexture(edge/2,edge/2,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear)
            {
                enableRandomWrite=true,dimension=TextureDimension.Tex2DArray,volumeDepth=6,
                name="镜面反射积分",useMipMap=false,autoGenerateMips=false
            };
            if(!scratch.Create())throw new System.InvalidOperationException("反射积分纹理创建失败");
        }
    }
    void RenderFace()
    {
        // Avoid feeding the main camera's planar reflection back into the cube.
        Shader.SetGlobalVector(Plane,Vector4.zero);
        capture.face=(CubemapFace)faceIndex;
        // 侧面裁至圆墙厚度内，门后 R02 窗光不入镜。上面保留 10.014 m 外的玻璃。
        if(target.room==0)mirrorEye.farClipPlane=faceIndex==2 || faceIndex==3 ? probe.farClipPlane : 7.94f;
        var up=faceIndex==2?Vector3.back:faceIndex==3?Vector3.forward:Vector3.up;
        mirrorEye.transform.rotation=Quaternion.LookRotation(Forward[faceIndex],up);
        RenderPipeline.SubmitRenderRequest(mirrorEye,capture);
        if(++faceIndex==6)
        {
            cube.GenerateMips();
            if(convolved)Graphics.CopyTexture(cube,convolved);
        }
    }
    void FilterLevel()
    {
        int edge=cube.width>>mip;
        filter.SetInt("_Edge",edge);filter.SetInt("_BaseEdge",cube.width);
        filter.SetInt("_Level",mip);
        filter.SetInt("_Samples",mip<2?24:mip<4?48:96);
        filter.SetTexture(kernel,"_VaultSource",cube);
        filter.SetTexture(kernel,"_Faces",scratch);
        int groups=(edge+7)/8;
        filter.Dispatch(kernel,groups,groups,6);
        for(int side=0;side<6;side++)
            Graphics.CopyTexture(scratch,side,0,0,0,edge,edge,convolved,side,mip,0,0);
        mip++;
    }
    public void Tick()
    {
        if(Ready || !probe)return;
        if(leaveAt>=0)
        {
            float t=(Time.frameCount-leaveAt)/10f;
            if(t>=1f)Retire();
            else probe.blendDistance=leaveStart*Mathf.Pow(Spread/leaveStart,t*t);
        }
        if(lightWait>0f)
        {
            // LightingStudio 先调灯池再调这里。固定采样已归位；普通首帧只校时，
            // 不把入门前的时间算进交接。之后与灯池一样按非缩放时钟限步。
            float now=Time.unscaledTime;
            if(world.Studio?.CaptureTime>=0f)lightWait=0f;
            else if(lastLightTick>=0f)
                lightWait=Mathf.MoveTowards(lightWait,0f,Mathf.Clamp(now-lastLightTick,0f,.05f));
            lastLightTick=now;
            if(lightWait>0f)return;
        }
        if(Time.frameCount<earliestFrame)return;
        if(faceIndex==0)Prepare();
        if(faceIndex<6){RenderFace();return;}
        if(convolved && mip<=6 && mip<cube.mipmapCount){FilterLevel();return;}
        if(fadeAt<0)
        {
            var result=convolved?convolved:cube;
            result.IncrementUpdateCount();
            probe.customBakedTexture=result;
            probe.size=box.size;probe.center=box.center-probe.transform.position;
            probe.blendDistance=Spread;
            probe.gameObject.SetActive(true);
            fadeAt=Time.frameCount;
        }
        float amount=Mathf.Clamp01((Time.frameCount-fadeAt)/(float)FadeFrames);
        probe.blendDistance=InfluenceBorder(amount);
        Ready=amount>=1;
        if(Ready)doorRequest=false;
    }

    // Unity 世界坐标 (x, z, -s)，按 data.json 的房号匹配，不依赖层级次序。
    static Vector3 Eye(string code) => code switch
    {
        "R01" => new Vector3(0, 14.8f, -8.5f),   // 铜栅与封闭天窗同轴
        "R02" => new Vector3(0, 14.5f, -22),     // 浅池两盏吊灯之间
        "R03" => new Vector3(0, 12, -35.6f),     // 挑台与旧轿之间
        "R04" => new Vector3(2.9f, 9.7f, -54),   // 长桌旁走道
        "R05" => new Vector3(0, 9.7f, -70.5f),   // 课桌中道
        "R06" => new Vector3(0, 10.2f, -98.5f),  // 中殿红毯
        "R07" => new Vector3(0, 4.4f, -124.5f),  // 螺旋梯内，吊灯下
        "R08" => new Vector3(0, 2, -109.6f),     // 仪轨钟南侧内圈
        "R09" => new Vector3(0, 4.9f, -53.5f),   // 避开案台和吊锅
        "R10" => new Vector3(0, 1.7f, -65.3f),   // 梯井出口小厅
        "R11" => new Vector3(0, 1.9f, -77),      // 桥墩之间
        "R12" => new Vector3(0, 1.9f, -36.5f),   // 货架中道
        "R13" => new Vector3(0, -5.1f, -37.5f),  // 闸轮前水道上方
        "R14" => new Vector3(0, -7.6f, -15.8f),  // 圆室入口外的水面
        "R15" => new Vector3(0, -3.9f, -56),     // 梯井与棺圈之间
        _ => throw new System.ArgumentException(code, nameof(code))
    };

    public void Dispose()
    {
        Ready = false;
        if (!probe) return;
        probe.gameObject.SetActive(false);
        Object.Destroy(probe.gameObject);
        Release(ref cube);Release(ref scratch);Release(ref convolved);
        if(mirrorEye)Object.Destroy(mirrorEye.gameObject);
        if(distant)Object.Destroy(distant);
        probe = null;
    }
}
