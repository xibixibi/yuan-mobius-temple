using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

// Windows foreground diagnostic. Observe the ordinary Game camera and the foreground
// client. Never submit a render request, redirect a camera or claim scan-out.
public partial class LoopWalker
{
    bool TryBedroomVisible()
    {
        if(Array.IndexOf(Environment.GetCommandLineArgs(),"-bedroomVisible")<0)return false;
        touring=automated=true;
        hud=expanded=showDebug=showMarks=false;
        Application.runInBackground=true;
        StartCoroutine(EnvSession(VisibleWalk(Option("-bedroomVisible"))));
        return true;
    }

    static class WalkWindow
    {
        [StructLayout(LayoutKind.Sequential)]
        struct Bounds { public int left,top,right,bottom; }
        [StructLayout(LayoutKind.Sequential)]
        struct Origin { public int x,y; }
        [StructLayout(LayoutKind.Sequential)]
        struct DisplayInfo { public int size; public Bounds screen,work; public int flags; }
        [DllImport("kernel32.dll")] public static extern uint GetCurrentProcessId();
        [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
        [DllImport("user32.dll")] static extern int IsWindowVisible(IntPtr hwnd);
        [DllImport("user32.dll")] static extern int IsIconic(IntPtr hwnd);
        [DllImport("user32.dll")] static extern int GetClientRect(IntPtr hwnd,out Bounds rect);
        [DllImport("user32.dll")] static extern int ClientToScreen(IntPtr hwnd,ref Origin point);
        [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr hwnd,uint flags);
        [DllImport("user32.dll",ExactSpelling=true)] static extern int GetMonitorInfoW(IntPtr monitor,ref DisplayInfo info);
        [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr hwnd,uint attr,out int value,uint size);

        public struct Observation
        {
            public IntPtr hwnd;
            public int x,y,width,height;
            public bool focus,uncloaked,contained;
            public bool Valid=>hwnd!=IntPtr.Zero && focus && uncloaked && contained && width==2560 && height==1600;
        }
        public static Observation Read(uint pid)
        {
            var s=new Observation {focus=Application.isFocused};
            IntPtr h=GetForegroundWindow();
            if(h==IntPtr.Zero || GetWindowThreadProcessId(h,out uint owner)==0 || owner!=pid ||
               IsWindowVisible(h)==0 || IsIconic(h)!=0 || GetClientRect(h,out var rect)==0)return s;
            s.hwnd=h;
            s.width=rect.right-rect.left;
            s.height=rect.bottom-rect.top;
            s.uncloaked=DwmGetWindowAttribute(h,14,out int cloak,4)==0 && cloak==0;
            var point=new Origin();
            var monitor=new DisplayInfo{size=Marshal.SizeOf(typeof(DisplayInfo))};
            if(ClientToScreen(h,ref point)==0 ||
               GetMonitorInfoW(MonitorFromWindow(h,0),ref monitor)==0)return s;
            s.x=point.x;s.y=point.y;
            s.contained=s.x>=monitor.screen.left && s.y>=monitor.screen.top &&
                s.x+s.width<=monitor.screen.right && s.y+s.height<=monitor.screen.bottom;
            return s;
        }
    }

    // The QA build calls Unity's own native renderer interface on the render thread.
    // No swap-chain modification, injection, system trace or timer resolution change.
    static class R01Present
    {
        const string Lib="R01Display";
        [DllImport(Lib,ExactSpelling=true,CallingConvention=CallingConvention.Cdecl)]
        public static extern int R01DisplayArmLong(IntPtr hwnd,uint pid,[MarshalAs(UnmanagedType.LPWStr)]string csv,[MarshalAs(UnmanagedType.LPWStr)]string stopFlag);
        [DllImport(Lib,ExactSpelling=true,CallingConvention=CallingConvention.Cdecl)]
        public static extern int R01DisplayArm(IntPtr hwnd,uint pid,[MarshalAs(UnmanagedType.LPWStr)]string csv,[MarshalAs(UnmanagedType.LPWStr)]string stopFlag);
        [DllImport(Lib,ExactSpelling=true,CallingConvention=CallingConvention.Cdecl)]
        public static extern IntPtr R01DisplayEvent();
        [DllImport(Lib,ExactSpelling=true,CallingConvention=CallingConvention.Cdecl)]
        public static extern int R01DisplayStatus();
        [DllImport(Lib,ExactSpelling=true,CallingConvention=CallingConvention.Cdecl)]
        public static extern void R01DisplayStop();
        [DllImport(Lib,ExactSpelling=true,CallingConvention=CallingConvention.Cdecl)]
        public static extern long R01DisplayQpc();
        [DllImport(Lib,ExactSpelling=true,CallingConvention=CallingConvention.Cdecl)]
        public static extern long R01DisplayFrequency();
    }
    struct VisibleSample
    {
        public TourHardware hw;
        public WalkWindow.Observation window;
        public int run,frame,rendered,begins,ends,phase,dirt,node,env;
        public double end,ms;
        public long qpc;
        public float dt,travel,power,maxRange;
        public bool back,night,hand,ready,ground,backbuffer;
        public Vector3 pos;
    }

    IEnumerator VisibleWalk(string dir)
    {
        const int w=2560,h=1600;
        var clock=System.Diagnostics.Stopwatch.StartNew();
        if(Application.isBatchMode || Application.platform!=RuntimePlatform.WindowsPlayer ||
           (SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Direct3D11 && SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Direct3D12) ||
           string.IsNullOrWhiteSpace(dir) || dir.StartsWith("-",StringComparison.Ordinal) ||
           Option("-inspectLaunch")!=null)
            throw new ArgumentException("Visible walk requires the dedicated Windows graphical D3D11 or D3D12 branch");
        dir=Path.GetFullPath(dir);
        string stop=Option("-r01Stop");
        for(var d=new DirectoryInfo(dir);d!=null && string.IsNullOrEmpty(stop);d=d.Parent)
            if(d.Name=="寝殿制作_v0.2" && d.Parent!=null)stop=Path.Combine(d.Parent.FullName,"环境暂停.flag");
        if(string.IsNullOrEmpty(stop)||!Path.IsPathRooted(stop)||Path.GetFileName(stop)!="环境暂停.flag"||
           !Directory.Exists(Path.GetDirectoryName(stop)))throw new ArgumentException("Missing root stop path");
        var protocol=Option("-r01Series");
        bool sustained=protocol=="sustained",series=sustained||protocol=="matrix";
        if(protocol!=null && (!series || Option("-r01Display")!="1" || Option("-r01Calibration")!=null))
            throw new ArgumentException("Invalid R01 series");
        int runCount=sustained?80:series?40:8;
        double targetWalk=sustained?22.65:2.60;
        bool focusLost=false;
        void Focus(bool value){if(!value)focusLost=true;}
        void Guard()
        {
            if(focusLost || Input.GetKeyDown(KeyCode.Escape) || File.Exists(stop) || Directory.Exists(stop))
                throw new OperationCanceledException("Visible walk stopped or lost focus");
            if(clock.Elapsed.TotalSeconds>=(sustained?2140:series?231:65))throw new TimeoutException("Visible walk limit");
        }
        Guard();
        Directory.CreateDirectory(dir);
        if(Directory.GetFileSystemEntries(dir).Length!=0)throw new IOException("Visible folder not empty");
        FileStream Create(string name)
        {
            Guard();
            return new FileStream(Path.Combine(dir,name),FileMode.CreateNew,FileAccess.Write,FileShare.Read);
        }
        void Save(Texture2D image,string name)
        {
            Guard();
            if(!image || image.width!=w || image.height!=h)throw new IOException("Invalid screen size");
            float min=1,max=0;
            for(int y=12;y<h;y+=32)
                for(int x=12;x<w;x+=32)
                {
                    float v=image.GetPixel(x,y).grayscale;
                    min=Mathf.Min(min,v);max=Mathf.Max(max,v);
                }
            if(max-min<.01f)throw new IOException("Flat screen "+name);
            byte[] png=image.EncodeToPNG();
            if(png==null || png.Length==0)throw new IOException("Screen encoding failed");
            using var output=Create(name);
            output.Write(png,0,png.Length);
        }

        QualitySettings.vSyncCount=0;
        Application.targetFrameRate=-1;
        OnDemandRendering.renderFrameInterval=1;
        uint pid=WalkWindow.GetCurrentProcessId();
        routes.SetActive(false);
        S.Set(0,false,0,3,false);
        WalkWindow.Observation initial;
        // Unity may still be creating its window. Never request focus or resize it.
        do
        {
            yield return null;
            Guard();
            initial=WalkWindow.Read(pid);
            if(clock.Elapsed.TotalSeconds>8)
                throw new TimeoutException($"No foreground native client focus={initial.focus} pos={initial.x},{initial.y} size={initial.width}x{initial.height} contained={initial.contained} desktop={Screen.width}x{Screen.height}");
        }while(!initial.Valid || Screen.width!=w || Screen.height!=h);
        var mode=Screen.fullScreenMode;
        if(mode!=FullScreenMode.Windowed && mode!=FullScreenMode.FullScreenWindow)
            throw new InvalidOperationException("Expected a normal or borderless window");
        int begins=0,ends=0,beginFrameId=-1,endFrameId=-1;
        bool cameraError=false;
        bool MainOutput()=>view && view.isActiveAndEnabled && view.cameraType==CameraType.Game &&
            view.targetDisplay==0 && !view.targetTexture && view.cullingMask!=0;
        void Begin(ScriptableRenderContext context,Camera camera)
        {
            if(camera!=view)return;
            if(!MainOutput() || begins!=ends)cameraError=true;
            begins++;beginFrameId=Time.frameCount;
        }
        void End(ScriptableRenderContext context,Camera camera)
        {
            if(camera!=view)return;
            if(!MainOutput() || begins!=ends+1 || beginFrameId!=Time.frameCount)cameraError=true;
            ends++;endFrameId=Time.frameCount;
        }
        var lamps=FindObjectsByType<Light>(FindObjectsInactive.Include);
        var rows=new List<VisibleSample>(sustained?400000:series?32000:16384);
        using var beat=series?new StreamWriter(Create("progress.csv"),new UTF8Encoding(false)){AutoFlush=true}:null;
        beat?.WriteLine("wall,run,phase,frame,total,steady_s,current_s,qpc,dxgi_status");
        double nextBeat=0,activeWalk=0;
        Texture2D first=null,last=null;
        int firstId=-1,lastId=-1,lastFrame=-1,lastRendered=-1;
        bool display=Option("-r01Display")=="1";
        bool calibration=display && Option("-r01Calibration")=="1";
        long measuredBegin=0,frequency=0,probeStart=0,probeEnd=0;
        int probeFrame=0,displayState=0;
        bool armed=false;
        if(display)
        {
            if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Direct3D12)
                throw new InvalidOperationException("DXGI stats require D3D12");
            // Both readbacks are outside the Window/QPC interval. No pauses between runs.
            for(int i=0;i<540 && (!S.Ready||i<12);i++){Guard();yield return null;}
            if(!S.Ready)throw new IOException("Initial camera not ready");
            yield return painted;
            first=ScreenCapture.CaptureScreenshotAsTexture();
            firstId=Time.frameCount;
            frequency=R01Present.R01DisplayFrequency();
            var fn=R01Present.R01DisplayEvent();
            if(frequency<=0||fn==IntPtr.Zero || (series?R01Present.R01DisplayArmLong(initial.hwnd,pid,Path.Combine(dir,"dxgi.csv"),stop):
                R01Present.R01DisplayArm(initial.hwnd,pid,Path.Combine(dir,"dxgi.csv"),stop))!=1)
                throw new InvalidOperationException("DXGI arm failed");
            armed=true;
            GL.IssuePluginEvent(fn,1);
            bool sampling=false;
            double timeout=clock.Elapsed.TotalSeconds+4;
            try
            {
                do
                {
                    yield return null;
                    Guard();
                    displayState=R01Present.R01DisplayStatus();
                    if(displayState<0 || clock.Elapsed.TotalSeconds>timeout)
                        throw new IOException("DXGI bind status "+displayState);
                }while(displayState!=2);
                // Let screenshot cost and outstanding command submission finish first.
                double before=clock.Elapsed.TotalSeconds;
                while(clock.Elapsed.TotalSeconds-before<.4){Guard();yield return null;}
                if(!WalkWindow.Read(pid).Valid || R01Present.R01DisplayStatus()!=2)
                    throw new IOException("DXGI lost client");
                sampling=true;
            }
            finally{if(!sampling)R01Present.R01DisplayStop();}
        }
        if(display)yield return painted;
        double previous=clock.Elapsed.TotalSeconds;
        if(display){measuredBegin=R01Present.R01DisplayQpc();yield return null;}
        var points=new[]{V(2.15f,7.7f,13),V(2.2f,8.9f,13),V(1.5f,10.3f,13),
                         V(.3f,11.4f,13),V(0,12.4f,13)};
        try
        {
            Application.focusChanged+=Focus;
            RenderPipelineManager.beginCameraRendering+=Begin;
            RenderPipelineManager.endCameraRendering+=End;
            using var telemetry=new TourTelemetry();
            for(int run=0;run<runCount;run++)
            {
                Guard();
                int state=series?(run/2)%20:run;
                bool back=(state&2)!=0,night=(state&1)!=0,hand=series?(run&1)!=0:(run&4)!=0;
                double routeWalk=0;
                int direction=1,arrivals=0;
                int dirt=series?state/4:hand?4:0;
                if(T.back!=back)T.Flip();
                Jump(0,false);
                torch.enabled=hand;
                S.Set(0,night,dirt,3,false);
                Size();
                int node=0;
                double start=clock.Elapsed.TotalSeconds,readySince=-1,reachedAt=start;
                bool walking=false;
                while(node<points.Length)
                {
                    Guard();
                    if(calibration && run==3 && node==2 && walking && probeStart==0)
                    {
                        probeFrame=Time.frameCount;
                        probeStart=R01Present.R01DisplayQpc();
                        System.Threading.Thread.Sleep(120);
                        probeEnd=R01Present.R01DisplayQpc();
                    }
                    var p0=transform.position;
                    var goal=T.Mir(points[node]);
                    var delta=goal-p0;
                    delta.y=0;
                    float dt=Time.deltaTime;
                    if(walking && delta.sqrMagnitude>.000001f)
                        transform.rotation=Quaternion.RotateTowards(transform.rotation,
                            Quaternion.LookRotation(delta),dt*180f);
                    Step(walking?Vector3.ClampMagnitude(delta/Mathf.Max(.0001f,dt),2.6f):Vector3.zero,dt);
                    yield return painted;
                    long qpc=display?R01Present.R01DisplayQpc():0;
                    double now=clock.Elapsed.TotalSeconds;
                    Guard();
                    int id=Time.frameCount,renderId=Time.renderedFrameCount;
                    bool buffer=MainOutput() && RenderTexture.active==null;
                    var win=WalkWindow.Read(pid);
                    if(!win.Valid || win.hwnd!=initial.hwnd || mode!=Screen.fullScreenMode ||
                       !buffer || cameraError || begins!=rows.Count+1 || ends!=begins ||
                       beginFrameId!=id || endFrameId!=id || (lastFrame>=0 &&
                       (id!=lastFrame+1 || renderId!=lastRendered+1)) || now<=previous)
                        throw new InvalidOperationException($"Visible chain frame={id}/{lastFrame} render={renderId}/{lastRendered} passes={begins}/{ends} callbacks={beginFrameId}/{endFrameId} buffer={buffer} window={win.Valid} focused={win.focus}");
                    if(now-start>(sustained?32:9) || now-reachedAt>7)throw new TimeoutException($"Visible route blocked run={run} node={node}");
                    var a=telemetry.Sample(this);
                    var p=transform.position;
                    bool ready=S.Ready;
                    if(!ready)readySince=-1;
                    else if(readySince<0)readySince=now;
                    if(a.sw!=w || a.sh!=h || a.cw!=w || a.ch!=h || a.pw!=w || a.ph!=h ||
                       a.scale!=1f || a.quality!=3 || a.fsr!=0 || a.uf!=0 || a.vs!=0 || a.target!=-1 ||
                       a.unityFrame!=id || Time.captureFramerate!=0 || Time.timeScale!=1f ||
                       S.CaptureTime>=0 || !cc.enabled || fly || tripod || T.L.Where(p)!=0 || S.Room!=0 ||
                       T.back!=back || S.Back!=back || S.Dirt!=dirt || S.Night!=night ||
                       torch.isActiveAndEnabled!=hand || (walking && !ready))
                        throw new InvalidOperationException($"Visible state mismatch run={run} frame={id} ready={ready} screen={a.sw}x{a.sh} camera={a.cw}x{a.ch} scaled={a.pw}x{a.ph}");
                    int env=0;
                    float range=0;
                    foreach(var light in lamps)
                    {
                        if(!light || light.type!=LightType.Point || light.range<=0 || light.range>5.0001f)
                            throw new InvalidOperationException("Visible light type or radius");
                        if(!light.isActiveAndEnabled || light.intensity<=0)continue;
                        range=Mathf.Max(range,light.range);
                        if(light!=torch)env++;
                    }
                    if(env>4 || (walking && hand && torch.intensity<=0))
                        throw new InvalidOperationException("Visible light budget");
                    rows.Add(new VisibleSample{
                        qpc=qpc,hw=a,window=win,run=run,frame=id,rendered=renderId,begins=begins,ends=ends,
                        end=now,ms=(now-previous)*1000,dt=dt,phase=walking?2:ready?1:0,
                        ready=ready,back=S.Back,night=S.Night,dirt=S.Dirt,hand=torch.isActiveAndEnabled,
                        power=hand?torch.intensity:0,env=env,maxRange=range,node=node,pos=p,
                        travel=new Vector2(p.x-p0.x,p.z-p0.z).magnitude,ground=cc.isGrounded,backbuffer=buffer});
                    if(series)
                    {
                        int health=R01Present.R01DisplayStatus();
                        if(health!=2 || rows.Count>650000)
                            throw new IOException($"R01 sampler status={health}, n={rows.Count}");
                        // Keep stalls in the raw trace, but never credit a suspended second to walking.
                        if(walking && now-previous<1){activeWalk+=now-previous;routeWalk+=now-previous;}
                        if(now>=nextBeat)
                        {
                            beat.WriteLine(FormattableString.Invariant($"{now:R},{run},{rows[rows.Count-1].phase},{id},{rows.Count},{activeWalk:R},{routeWalk:R},{qpc},{health}"));
                            nextBeat=now+2;
                        }
                    }
                    previous=now;lastFrame=id;lastRendered=renderId;
                    if(walking && new Vector2(goal.x-p.x,goal.z-p.z).magnitude<.09f)
                    {
                        arrivals++;reachedAt=now;
                        if(series && node==points.Length-1)direction=-1;
                        if(series && node==0)direction=1;
                        node+=direction;
                    }
                    if(series && routeWalk>=targetWalk && arrivals>=points.Length)node=points.Length;
                    if(run==0 && ready && firstId<0)
                    {
                        first=ScreenCapture.CaptureScreenshotAsTexture();
                        firstId=id;
                        readySince=clock.Elapsed.TotalSeconds;
                    }
                    if(ready && now-readySince>=.55 && cc.isGrounded)walking=true;
                    if(run==runCount-1 && node==points.Length)
                    {
                        last=ScreenCapture.CaptureScreenshotAsTexture();
                        lastId=id;
                    }
                    else yield return null;
                }
            }
            Guard();
            if(display)
            {
                // Let the final measured submission reach the display statistics.
                RenderPipelineManager.beginCameraRendering-=Begin;
                RenderPipelineManager.endCameraRendering-=End;
                double drain=clock.Elapsed.TotalSeconds;
                while(clock.Elapsed.TotalSeconds-drain<.4){Guard();yield return null;}
                R01Present.R01DisplayStop();
                double timeout=clock.Elapsed.TotalSeconds+5;
                do
                {
                    yield return null;
                    Guard();
                    displayState=R01Present.R01DisplayStatus();
                    if(displayState<0||clock.Elapsed.TotalSeconds>timeout)
                        throw new IOException("DXGI final status "+displayState);
                }while(displayState!=4);
                armed=false;
                using(var map=new StreamWriter(Create("timeline.csv"),new UTF8Encoding(false)))
                {
                    map.WriteLine("frame,run,phase,node,begin_qpc,end_qpc,hz");
                    long t=measuredBegin;
                    foreach(var row in rows)
                    {
                        if((row.frame&1023)==0)Guard();
                        map.WriteLine(FormattableString.Invariant($"{row.frame},{row.run},{row.phase},{row.node},{t},{row.qpc},{frequency}"));
                        t=row.qpc;
                    }
                }
                using var manifest=new StreamWriter(Create("display.txt"),new UTF8Encoding(false));
                var rr=Screen.currentResolution.refreshRateRatio;
                manifest.WriteLine($"pid={pid} hwnd={initial.hwnd} build={Application.buildGUID} hz={frequency} displayNumerator={rr.numerator} displayDenominator={rr.denominator}");
                manifest.WriteLine($"start={measuredBegin} end={rows[rows.Count-1].qpc} calibration={calibration} stallStart={probeStart} stallEnd={probeEnd} stallFrame={probeFrame}");
                manifest.WriteLine("Use real DXGI statistics only. Refresh ratio is informational, never an observed display cadence.");
            }
            Save(first,"first.png");
            Save(last,"last.png");
            using(var csv=new StreamWriter(Create("visible.csv"),new UTF8Encoding(false)))
            {
                csv.WriteLine("run,frame,end_s,interval_ms,dt,phase,ready,back,night,dirt,hand,hand_power,environment,max_range,node,move,x,y,z,travel,grounded,rendered_frame,camera_begins,camera_callbacks,backbuffer,focused,uncloaked,contained,client_x,client_y,client_w,client_h"+TourHardware.Fields);
                foreach(var r in rows)
                {
                    Guard();
                    var v=r.window;
                    csv.WriteLine(FormattableString.Invariant($"{r.run},{r.frame},{r.end:R},{r.ms:R},{r.dt:R},{r.phase},{r.ready},{r.back},{r.night},{r.dirt},{r.hand},{r.power:R},{r.env},{r.maxRange:R},{r.node},{r.phase==2},{r.pos.x:R},{r.pos.y:R},{r.pos.z:R},{r.travel:R},{r.ground},{r.rendered},{r.begins},{r.ends},{r.backbuffer},{v.focus},{v.uncloaked},{v.contained},{v.x},{v.y},{v.width},{v.height}")+r.hw.Csv());
                }
            }
            using(var info=new StreamWriter(Create("visible.txt"),new UTF8Encoding(false)))
            {
                string sessionKind=sustained?"SUSTAINED_VISIBLE":series?"MATRIX_VISIBLE":"SHORT_VISIBLE";
                info.WriteLine($"{sessionKind} build={Application.buildGUID} pid={pid} hwnd={initial.hwnd} mode={mode} batch={Application.isBatchMode} api={SystemInfo.graphicsDeviceType} gpu={SystemInfo.graphicsDeviceName}");
                info.WriteLine($"frames={rows.Count} begins={begins} ends={ends} first_png_frame={firstId} last_png_frame={lastId} lamps={lamps.Length} timer_hz={System.Diagnostics.Stopwatch.Frequency}");
                info.WriteLine("phase 0 transition, 1 warmup, 2 steady walk. End-of-frame wall time. No Present, compositor, occlusion or scan-out verification.");
            }
            Guard();
            if(series)Debug.Log(FormattableString.Invariant($"R01_SERIES kind={protocol} runs={runCount} walk={activeWalk:R}"));
            Debug.Log($"R01_VISIBLE PASS frames={rows.Count} callbacks={ends} pid={pid}");
        }
        finally
        {
            if(armed)R01Present.R01DisplayStop();
            Application.focusChanged-=Focus;
            RenderPipelineManager.beginCameraRendering-=Begin;
            RenderPipelineManager.endCameraRendering-=End;
            if(first)Destroy(first);
            if(last)Destroy(last);
        }
    }
}