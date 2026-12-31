using System;
using System.Collections;
using System.IO;
using System.Reflection;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

public partial class LoopWalker
{
    // Explicit diagnostic only. The caller wraps this in EnvSession for fail-closed Player exit.
    IEnumerator BedroomCycle(string dir)
    {
        if(Option("-bedroomCycle")!=dir || string.IsNullOrWhiteSpace(dir) || dir.StartsWith("-") ||
           Application.isEditor || Application.isBatchMode || Application.platform!=RuntimePlatform.WindowsPlayer ||
           SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Direct3D12)
            throw new ArgumentException("Cycle requires the explicit Windows D3D12 Player route");
        string stop=Option("-r01Stop");
        dir=Path.GetFullPath(dir);
        for(var d=new DirectoryInfo(dir);d!=null && string.IsNullOrEmpty(stop);d=d.Parent)
            if(d.Name=="寝殿制作_v0.2" && d.Parent!=null)stop=Path.Combine(d.Parent.FullName,"环境暂停.flag");
        if(string.IsNullOrEmpty(stop)||!Path.IsPathRooted(stop)||Path.GetFileName(stop)!="环境暂停.flag"||
           !Directory.Exists(Path.GetDirectoryName(stop)))throw new ArgumentException("Cycle stop path");
        var clock=System.Diagnostics.Stopwatch.StartNew();
        uint pid=WalkWindow.GetCurrentProcessId();
        IntPtr hwnd=IntPtr.Zero;
        bool lost=false;
        void Focus(bool value){if(!value)lost=true;}
        void Guard()
        {
            if(lost || Input.GetKeyDown(KeyCode.Escape) || File.Exists(stop) || Directory.Exists(stop))
                throw new OperationCanceledException("Cycle stopped");
            if(clock.Elapsed.TotalSeconds>85)throw new TimeoutException("Cycle deadline");
            if(hwnd!=IntPtr.Zero)
            {
                var w=WalkWindow.Read(pid);
                if(!w.Valid || w.hwnd!=hwnd)throw new IOException("Cycle lost foreground client");
            }
        }
        Guard();
        Directory.CreateDirectory(dir);
        if(Directory.GetFileSystemEntries(dir).Length!=0)throw new IOException("Cycle folder not empty");
        touring=automated=true;
        hud=expanded=showDebug=showMarks=sampleEntry=torch.enabled=false;
        Application.runInBackground=true;
        // Awake already used ordinary Go(0). Do not reseat or mirror this observer.
        if(room!=0 || T.back || !cc.enabled || fly || tripod || crouch)throw new IOException("Cycle initial state");
        S.Set(0,false,0,3,false);
        view.fieldOfView=66;
        Size();
        do
        {
            yield return null;
            Guard();
            WalkingStep(Vector3.zero,Time.deltaTime);
            var w=WalkWindow.Read(pid);
            if(clock.Elapsed.TotalSeconds>12)throw new TimeoutException("Cycle startup");
            if(w.Valid && S.Ready && cc.isGrounded && Screen.width==2560 && Screen.height==1600)hwnd=w.hwnd;
        }while(hwnd==IntPtr.Zero);
        object Field(object o,string name)=>(o.GetType().GetField(name,
            BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Public)
            ?? throw new MissingFieldException(o.GetType().Name,name)).GetValue(o);
        object mirrors=Field(S,"mirrors"),lights=Field(S,"lights");
        var lamps=FindObjectsByType<Light>(FindObjectsInactive.Include);
        var home=transform.position;
        var arc=V(2.15f,7.7f,13);
        var ring=V(2.2f,8.9f,13);
        var fixedYaw=Quaternion.Euler(0,160,0);
        var steps=new (string action,int value)[]{
            ("aim",0),("base",0),("back",1),("back",0),("night",1),("torch",1),
            ("back",1),("torch",0),("torch",1),("back",0),("torch",0),("night",0),
            ("arc",0),("ring",0),("spin",0),("reverse",0),("home",0),("look",0)};
        int pictures=0,total=0,last=-1,lastRendered=-1,draw=-1;
        bool back=false,night=false,hand=false;
        void End(ScriptableRenderContext context,Camera camera)
        {
            if(camera==view)draw=Time.frameCount;
        }
        using var telemetry=new TourTelemetry();
        using var file=new StreamWriter(new FileStream(Path.Combine(dir,"cycle.csv"),FileMode.CreateNew,
            FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        file.WriteLine("stage,action,value,tick,frame,rendered,seconds,dt,x,y,z,yaw,eyeX,eyeY,eyeZ,fx,fy,fz,grounded,back,night,dirt,hand,power,environment,gainError,wait,faces,mip,fadeAt,ready,edge,ggx,clock,lap,hud,focused,doorX,doorY,doorZ,nicheX,nicheY,nicheZ,mark,file"+TourHardware.Fields);
        Application.focusChanged+=Focus;
        RenderPipelineManager.endCameraRendering+=End;
        try
        {
            for(int stage=0;stage<steps.Length;stage++)
            {
                string action=steps[stage].action;
                int value=steps[stage].value;
                double start=clock.Elapsed.TotalSeconds,next=0;
                bool move=action=="arc"||action=="ring"||action=="reverse"||action=="home";
                bool fixedPoint=stage>=1&&stage<=11;
                bool arrived=false;
                int stable=0;
                var goal=action=="ring"?ring:action=="home"?home:arc;
                for(int tick=0;;tick++)
                {
                    yield return null;
                    Guard();
                    if(clock.Elapsed.TotalSeconds-start>9 || tick>=4000)throw new TimeoutException("Cycle "+action);
                    if(tick==0 && (action=="back"||action=="night"||action=="torch"))
                    {
                        if(action=="back")back=value==1;
                        if(action=="night")night=value==1;
                        if(action=="torch")hand=value==1;
                        DeskAction(action,value);
                    }
                    float dt=Time.deltaTime;
                    if(dt<=0 || testDt!=0 || Time.timeScale!=1 || Time.captureFramerate!=0 || S.CaptureTime>=0)
                        throw new IOException("Cycle clock");
                    Vector3 d=goal-transform.position;d.y=0;
                    Quaternion aim=action=="spin"?Quaternion.LookRotation((arc-ring).normalized):
                        move && d.sqrMagnitude>.000001f?Quaternion.LookRotation(d):fixedYaw;
                    if(!fixedPoint)transform.rotation=Quaternion.RotateTowards(transform.rotation,aim,dt*350);
                    WalkingStep(move?Vector3.ClampMagnitude(d/dt,2.6f):Vector3.zero,dt);
                    yield return painted;
                    double now=clock.Elapsed.TotalSeconds;
                    Guard();
                    int frame=Time.frameCount,rendered=Time.renderedFrameCount;
                    var a=telemetry.Sample(this);
                    var p=transform.position;
                    var eye=cam.position;
                    var f=cam.forward;
                    if((last>=0&&(frame!=last+1||rendered!=lastRendered+1)) || draw!=frame || view.targetTexture ||
                       view.cameraType!=CameraType.Game || view.targetDisplay!=0 || RenderTexture.active ||
                       a.sw!=2560 || a.sh!=1600 || a.cw!=2560 || a.ch!=1600 || a.pw!=2560 || a.ph!=1600 ||
                       a.scale!=1f || a.uf!=0 || a.fsr!=0 || a.quality!=3 || hud || sampleEntry || expanded ||
                       T.L.Where(p)!=0 || S.Room!=0 || T.back!=back || S.Back!=back || S.Night!=night ||
                       S.Dirt!=0 || torch.isActiveAndEnabled!=hand || !cc.enabled || fly || crouch || tripod)
                        throw new IOException("Cycle camera, room or state "+frame);
                    if(fixedPoint && (Vector3.Distance(p,home)>.005f || Quaternion.Angle(transform.rotation,fixedYaw)>.1f))
                        throw new IOException("Cycle pose drift");
                    last=frame;lastRendered=rendered;total++;
                    int env=0;
                    foreach(var l in lamps)
                        if(l!=torch && l.isActiveAndEnabled && l.intensity>0)env++;
                    if(S.Ready && env==0)throw new IOException("Missing environment sources");
                    bool official=InPalace();
                    float gain=official?float.NaN:0;
                    if(!official)foreach(object site in (IEnumerable)Field(lights,"live"))
                        gain=Mathf.Max(gain,Mathf.Abs((float)Field(site,"gain")-(float)Field(site,"goal")));
                    int faces=official?-1:(int)Field(mirrors,"faceIndex"),mip=official?-1:(int)Field(mirrors,"mip"),fadeAt=official?-1:(int)Field(mirrors,"fadeAt");
                    float wait=official?float.NaN:(float)Field(mirrors,"lightWait");
                    bool settled=S.Ready && S.Prefiltered && (InPalace()?S.MirrorEdge>0:faces==6 && S.MirrorEdge==256) &&
                        (official || gain<.001f) && cc.isGrounded && (!hand || torch.intensity>0);
                    stable=settled?stable+1:0;
                    Vector3 delta=goal-p;delta.y=0;
                    bool at=move?delta.magnitude<.008f:Quaternion.Angle(transform.rotation,aim)<.1f;
                    if(at && !arrived){arrived=true;next=now;}
                    bool done=move?at:at&&stable>=10&&now-start>=.42;
                    string mark=tick==0?"start":done?"stable":!official && fixedPoint && frame-fadeAt==10?"blend":
                        fixedPoint && stable==1?"ready":fixedPoint && tick==3?"early":
                        !fixedPoint && now>=next?"motion":"";
                    if(move && done)mark="arrive";
                    string name="";
                    if(mark!="")
                    {
                        next=now+.12;
                        name=$"c{stage:00}_{action}_{mark}_f{frame:000000}.jpg";
                        Texture2D tex=ScreenCapture.CaptureScreenshotAsTexture();
                        try
                        {
                            if(!tex || tex.width!=2560 || tex.height!=1600)throw new IOException("Cycle readback");
                            byte[] bytes=tex.EncodeToJPG(96);
                            Guard();
                            using var dest=new FileStream(Path.Combine(dir,name),FileMode.CreateNew,FileAccess.Write);
                            dest.Write(bytes,0,bytes.Length);
                        }
                        finally{if(tex)Destroy(tex);}
                        pictures++;
                    }
                    // Project fixed A-side light coordinates only as review aids, with no visibility claim.
                    var door=view.WorldToViewportPoint(V(1.79f,13.77f,15.25f));
                    var niche=view.WorldToViewportPoint(V(6.48f,11.12f,14.52f));
                    float power=hand?torch.intensity:0;
                    float shaderClock=Shader.GetGlobalFloat("_YClock");
                    file.WriteLine(FormattableString.Invariant($"{stage},{action},{value},{tick},{frame},{rendered},{now:R},{dt:R},{p.x:R},{p.y:R},{p.z:R},{transform.eulerAngles.y:R},{eye.x:R},{eye.y:R},{eye.z:R},{f.x:R},{f.y:R},{f.z:R},{cc.isGrounded},{back},{night},{S.Dirt},{hand},{power:R},{env},{gain:R},{wait:R},{faces},{mip},{fadeAt},{S.Ready},{S.MirrorEdge},{S.Prefiltered},{shaderClock:R},{T.lap},{hud},{Application.isFocused},{door.x:R},{door.y:R},{door.z:R},{niche.x:R},{niche.y:R},{niche.z:R},{mark},{name}")+a.Csv());
                    if(done){file.Flush();break;}
                }
            }
            Guard();
            Debug.Log($"R01_CYCLE frames={total} pictures={pictures} stages={steps.Length} pid={pid} build={Application.buildGUID} api={SystemInfo.graphicsDeviceType}");
        }
        finally
        {
            Application.focusChanged-=Focus;
            RenderPipelineManager.endCameraRendering-=End;
        }
    }
}
