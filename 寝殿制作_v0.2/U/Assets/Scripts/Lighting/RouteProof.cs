using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Unity.Profiling;

// Runs inside the Windows build only when explicitly requested. Walk the same
// data paths as the physics regression, driving the real character controller.
// Rendered runs and disk readbacks are separated so JPEG encoding cannot
// contaminate the frame-time measurements.
public partial class LoopWalker
{

    // Capture the actual settings in the sampled frame, not the command line.
    // Store plain values; serialisation and formatting happen after the last step.
    struct TourHardware
    {
        public int unityFrame, quality, fsr, sw, sh, cw, ch, dw, dh, uf, vs, target, pw, ph;
        public float scale;
        public ulong? stamp;
        public double? cpu, gpu;
        public long? draws, triangles, batches;
        public const string Fields=",quality,fsr_requested,screen_w,screen_h,camera_w,camera_h,desktop_w,desktop_h,urp_render_scale,urp_fsr,vsync,target_fps,scaled_w,scaled_h,unity_frame,timing_frame_start,cpu_latest_ms,gpu_latest_ms,draw_calls,rendered_triangles,batches";
        public string Csv()=>FormattableString.Invariant($",{quality},{fsr},{sw},{sh},{cw},{ch},{dw},{dh},{scale:R},{uf},{vs},{target},{pw},{ph},{unityFrame},{stamp},{cpu:R},{gpu:R},{draws},{triangles},{batches}");
    }
    sealed class TourTelemetry : IDisposable
    {
        readonly FrameTiming[] timings = new FrameTiming[1];
        readonly bool enabled = FrameTimingManager.IsFeatureEnabled();
        ulong previous;
        ProfilerRecorder draws,batches,triangles;
        static ProfilerRecorder Counter(string name)
        {
            try { return ProfilerRecorder.StartNew(ProfilerCategory.Render,name); }
            catch(ArgumentException) { return default; }
            catch(InvalidOperationException) { return default; }
        }
        static long? Read(ProfilerRecorder m)=>m.Valid && m.Count>0 && m.LastValue>0 ? (long?)m.LastValue:null;
        public TourTelemetry()
        {
            draws=Counter("Draw Calls Count");
            batches=Counter("Batches Count");
            triangles=Counter("Triangles Count");
            if(enabled)FrameTimingManager.CaptureFrameTimings();
        }
        public void Dispose()
        {
            if(draws.Valid)draws.Dispose();
            if(batches.Valid)batches.Dispose();
            if(triangles.Valid)triangles.Dispose();
        }
        public TourHardware Sample(LoopWalker l)
        {
            var cam=l.view;
            var desktop=Screen.currentResolution;
            var urp=GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            var a=new TourHardware
            {
                unityFrame=Time.frameCount, quality=l.S.Quality, fsr=l.S.FSR?1:0,
                sw=Screen.width, sh=Screen.height, cw=cam.pixelWidth, ch=cam.pixelHeight,
                dw=desktop.width, dh=desktop.height, scale=urp?urp.renderScale:-1f,
                uf=urp&&urp.upscalingFilter==UpscalingFilterSelection.FSR?1:0,
                vs=QualitySettings.vSyncCount, target=Application.targetFrameRate,
                pw=cam.scaledPixelWidth,ph=cam.scaledPixelHeight,
                draws=Read(draws), triangles=Read(triangles),batches=Read(batches)
            };
            if(enabled)
            {
                if(FrameTimingManager.GetLatestTimings(1,timings)>0 && timings[0].frameStartTimestamp>previous)
                {
                    var t=timings[0];
                    a.stamp=previous=t.frameStartTimestamp;
                    if(t.cpuFrameTime>0 && !double.IsInfinity(t.cpuFrameTime))a.cpu=t.cpuFrameTime;
                    if(t.gpuFrameTime>0 && !double.IsInfinity(t.gpuFrameTime))a.gpu=t.gpuFrameTime;
                }
                FrameTimingManager.CaptureFrameTimings();
            }
            return a;
        }
    }

    struct TourSample
    {
        public float ms,x,y,z,angle;
        public TourHardware hw;
        public int route,room,index,phase,limit,gc;
    }
    void StartDrive(string folder)
    {
        if(Application.isBatchMode || string.IsNullOrEmpty(folder))throw new InvalidOperationException("需要 Windows 图形窗口。");
        automated=true;hud=false;
        Directory.CreateDirectory(folder);
        if(File.Exists(Path.Combine(folder,"motion.csv")))throw new IOException("请选择新目录");
        if(Option("-guide")=="1")StartCoroutine(Guide(folder));
        else if(Option("-controls")=="1")StartCoroutine(ControlsTest(folder));
        else StartCoroutine(Option("-switches")=="1"?TransitionTest(folder):Drive(folder));
    }
    bool touring;
    readonly int[] roomCounts=new int[15];
    Light[] inspected;
    int inspectedRoom=-1;
    int LampCount()
    {
        // The other rooms construct their lamp pool lazily on the first exit.
        if(inspectedRoom!=S.Room){
            inspected=FindObjectsByType<Light>(FindObjectsInactive.Include);
            inspectedRoom=S.Room;
        }
        Array.Clear(roomCounts,0,roomCounts.Length);
        int most=0;
        foreach(Light l in inspected)
        {
            if(!ValidSource(l))return -1;
            if(!l.isActiveAndEnabled)continue;
            int r=InPalace()&&PalaceSource(l)?0:T.L.Where(l.transform.position);
            if(r<0&&l==torch)r=room;
            if(r<0)return -2;
            most=Math.Max(most,++roomCounts[r]);
        }
        return most;
    }
    IEnumerator ControlsTest(string folder)
    {
        touring=true;
        int checks=0;
        var lines=new StringBuilder();
        string failure=null;
        void Check(bool ok,string what)
        {
            checks++;
            if(!ok&&failure==null)failure=what;
            lines.AppendLine((ok?"PASS ":"FAIL ")+what);
        }
        inspected=FindObjectsByType<Light>(FindObjectsInactive.Include);
        Check(cc.enabled&&!fly&&!tripod&&room==0,"初始行走");
        DeskAction("torch",0);
        DeskAction("hud",0);Check(!hud,"隐藏 HUD");
        DeskAction("hud",1);Check(hud,"恢复 HUD");
        DeskAction("room",5);
        Vector3 entry=transform.position;
        DeskAction("tripod",1);
        Check(tripod&&!cc.enabled&&room==5,"观景模式");
        DeskAction("tripod",0);
        Check(!tripod&&cc.enabled&&(transform.position-entry).sqrMagnitude<.001f,"观景返回原位");
        DeskAction("tripod",1);
        for(int id=0;id<15;id++)
        {
            DeskAction("room",id);
            StudioViews.Get(id,false,out Vector3 eye,out Vector3 aim,out float lens);
            Quaternion rot=Quaternion.LookRotation(aim-eye);
            for(int b=0;b<2;b++)
            {
                DeskAction("back",b);
                for(int t=0;t<2;t++)
                {
                    DeskAction("night",t);
                    for(int d=0;d<5;d++)
                    {
                        DeskAction("dirt",d);
                        DeskAction("torch",(d+id+b+t)%2);
                        yield return null;
                        Check(S.Room==id&&S.Night==(t==1)&&T.back==(b==1)&&S.Back==T.back&&S.Dirt==d
                            &&tripod&&!cc.enabled&&torch.enabled==((d+id+b+t)%2==1)
                            &&(cam.position-eye).sqrMagnitude<.00001f&&Quaternion.Angle(cam.rotation,rot)<.09f
                            &&Mathf.Abs(view.fieldOfView-lens)<.001f&&LampCount()>=1,
                            $"R{id+1:00} B{b} N{t} D{d}");
                    }
                }
            }
        }
        DeskAction("dirt",-1);Check(S.Dirt==0,"污损下限");
        DeskAction("dirt",5);Check(S.Dirt==4,"污损上限");
        for(int q=0;q<4;q++)
        for(int u=0;u<2;u++)
        {
            DeskAction("quality",q);DeskAction("fsr",u);
            int count=0;
            do {yield return null;}while(!S.Ready&&++count<160);
            Check(S.Ready&&S.Quality==q&&S.FSR==(u==1),$"Q{q} FSR{u} 反射就绪");
        }
        DeskAction("back",0);DeskAction("room",0);DeskAction("reset",1);
        Check(!tripod&&cc.enabled&&!fly&&room==0&&T.L.Where(transform.position)==0,"回落起点");
        DeskAction("fly",1);Check(fly&&!cc.enabled&&T.showAll,"飞行");
        DeskAction("fly",0);Check(!fly&&cc.enabled&&!T.showAll,"结束飞行");
        DeskAction("room",-1);DeskAction("room",15);Check(room==0,"房号边界");
        File.WriteAllText(Path.Combine(folder,"controls.txt"),lines.ToString(),new UTF8Encoding(false));
        if(failure==null){Debug.Log("STUDIO PASS Controls "+checks);Application.Quit();}
        else AbortProof("控制回归失败 "+failure);
    }
    IEnumerator TransitionTest(string folder)
    {
        touring=true;
        using var telemetry=new TourTelemetry();
        var profile=new List<TourSample>(18000);
        int total=0;
        int frames=int.TryParse(Option("-switchFrames"),out int n)?Mathf.Clamp(n,24,110):48;
        for(int pass=0;pass<3;pass++)
        for(int id=0;id<15;id++)
        {
            float e0=Time.realtimeSinceStartup;
            FrameRoom(id,pass!=1,pass==1,4,3,false);
            double begin=Time.realtimeSinceStartupAsDouble;
            for(int k=0;k<frames;k++)
            {
                yield return null;
                double now=Time.realtimeSinceStartupAsDouble;
                profile.Add(new TourSample{hw=telemetry.Sample(this),route=pass+1,room=id+1,index=k,phase=S.Ready?2:1,
                    ms=(float)((now-begin)*1000),x=(Time.realtimeSinceStartup-e0)});
                begin=now;
            }
            total++;
        }
        using(var file=new StreamWriter(Path.Combine(folder,"switches.csv"),false,new UTF8Encoding(false)))
        {
            file.WriteLine("pass,room,frame,ready,ms,since_start"+TourHardware.Fields);
            foreach(var s in profile)
                file.WriteLine(FormattableString.Invariant($"{s.route},{s.room},{s.index},{s.phase-1},{s.ms:F4},{s.x:F4}")+s.hw.Csv());
        }
        Debug.Log("STUDIO PASS Switches "+total);Application.Quit();
    }
    IEnumerator Drive(string folder)
    {
        touring=true;
        var started=Time.realtimeSinceStartupAsDouble;
        bool pictures=Option("-driveShots")=="1";
        int first=0,segments=6;
        bool invert=Option("-driveBack")=="1",night=Option("-hour")!="dawn";
        bool fsr=Option("-driveFsr")=="1";
        float speed=Option("-driveWalk")=="1"?2.60f:4.20f;
        if(Option("-driveShort")=="1")segments=2;
        using var telemetry=new TourTelemetry();
        var samples=new List<TourSample>(64000);
        int mask=0,photos=0,peak=0,closed=0;
        string issue="";
        // The locked door is tested separately from both approaches in -walktest.
        T.OpenNow();
        if(invert!=T.back)T.Flip();
        torch.enabled=Option("-hand")!="0";
        inspected=FindObjectsByType<Light>(FindObjectsInactive.Include);
        var shots=new StringBuilder("image,segment,room,index,x,y,z\n");
        for(int path=first;path<segments&&issue=="";path++)
        {
            var raw=T.L.paths[path].p;
            var pts=new Vector3[raw.Length/3];
            for(int j=0;j<pts.Length;j++)pts[j]=T.Mir(V(raw[3*j],raw[3*j+1],raw[3*j+2]));
            int i=1;
            float yaw=Quaternion.LookRotation(pts[1]-pts[0]).eulerAngles.y;
            tripod=false;fly=false;Place(pts[0],yaw);
            cam.localPosition=Vector3.up*1.50f;cam.localRotation=Quaternion.identity;view.fieldOfView=66;
            room=T.L.Where(transform.position);
            if(room<0){issue="路径起点在房间以外 "+path;break;}
            T.SetRoom(room);
            S.Set(room,night,4,3,fsr);
            float best=9999,stuck=0,dist=0,age=0,entry=0;
            bool primed=false;
            var old=Time.realtimeSinceStartupAsDouble;
            int prevGC=GC.CollectionCount(0);
            while(i<pts.Length)
            {
                yield return null;
                double now=Time.realtimeSinceStartupAsDouble;
                if(now-started>650){issue="超时";break;}
                float ms=(float)(now-old)*1000;old=now;
                float dt=Mathf.Min(ms*.001f,.045f);
                bool warm=age<.95f || (!primed&&!S.Ready);
                age+=dt;entry+=dt;
                if(!warm)primed=true;
                var pos=transform.position;
                int r=T.L.Where(pos);
                if(r>=0&&r!=room){room=r;T.SetRoom(r);entry=0;}
                mask|=1<<room;
                int count=LampCount();
                if(count<=0){issue="实走光源数量或类型异常 "+count+" R"+(room+1);break;}
                peak=Mathf.Max(count,peak);
                int gc=GC.CollectionCount(0);
                samples.Add(new TourSample{hw=telemetry.Sample(this),ms=ms,x=pos.x,y=pos.y,z=pos.z,angle=yaw,route=path+1,room=room+1,
                    index=i,phase=warm?0:entry<.4f?1:2,limit=count,gc=gc-prevGC});
                prevGC=gc;
                if(warm){Step(Vector3.zero,dt);continue;}
                Vector3 d=pts[i]-pos;
                d.y=0;
                if(d.sqrMagnitude<.16f*.16f)
                {
                    i++;best=9999;stuck=0;
                    continue;
                }
                if(d.magnitude<best-.02f){best=d.magnitude;stuck=0;}else stuck+=dt;
                if(stuck>1.75f||pos.y< -14){issue=$"未通过 路线 {path+1} 点 {i} {pos} {hit}";break;}
                Vector3 aim=d;
                if(i+1<pts.Length && d.magnitude<1.3f)
                    aim+=Vector3.ProjectOnPlane(pts[i+1]-pts[i],Vector3.up).normalized*(1.3f-d.magnitude)*.86f;
                if(aim.sqrMagnitude>.001f)
                    yaw=Mathf.MoveTowardsAngle(yaw,Quaternion.LookRotation(aim).eulerAngles.y,dt*185f);
                transform.rotation=Quaternion.Euler(0,yaw,0);
                float slope=Mathf.Clamp((pos.y-pts[Math.Min(pts.Length-1,i+1)].y)*13,-15,16);
                cam.localRotation=Quaternion.Slerp(cam.localRotation,Quaternion.Euler(4+slope,0,0),dt*8f);
                float step=Mathf.Min(speed,d.magnitude/Mathf.Max(.001f,dt));
                Step(d.normalized*step,dt);
                dist+=step*dt;
                if(pictures && dist>=2.45f)
                {
                    dist=0;
                    yield return painted;
                    string label=$"{photos++:000}_R{room+1:00}.jpg";
                    Texture2D t=ScreenCapture.CaptureScreenshotAsTexture();
                    File.WriteAllBytes(Path.Combine(folder,label),t.EncodeToJPG(92));
                    Destroy(t);
                    shots.AppendLine(FormattableString.Invariant($"{label},{path+1},{room+1},{i},{pos.x:F2},{pos.y:F2},{pos.z:F2}"));
                    old=Time.realtimeSinceStartupAsDouble;
                }
            }
            if(issue=="")closed++;
        }
        using(var file=new StreamWriter(Path.Combine(folder,"motion.csv"),false,new UTF8Encoding(false)))
        {
            file.WriteLine("route,room,node,phase,interval_ms,peak_lights,gc,x,y,z,yaw"+TourHardware.Fields);
            foreach(var s in samples)
                file.WriteLine(FormattableString.Invariant($"{s.route},{s.room},{s.index},{s.phase},{s.ms:F4},{s.limit},{s.gc},{s.x:F3},{s.y:F3},{s.z:F3},{s.angle:F1}")+s.hw.Csv());
        }
        if(pictures)File.WriteAllText(Path.Combine(folder,"pictures.csv"),shots.ToString());
        if(segments==6&&mask!=0x7fff&&issue.Length==0)issue=$"路径未进入全部房间 mask={mask:X4}";
        string state=$"DRIVE {closed}/{segments} roomMask={mask:X4} hand={torch.enabled} max={peak} frames={samples.Count} captures={photos} back={invert} night={night} fsr={fsr}";
        File.WriteAllText(Path.Combine(folder,"motion.txt"),state+"\n"+issue,new UTF8Encoding(false));
        if(issue.Length==0) {Debug.Log("STUDIO PASS "+state);Application.Quit(0);}
        else AbortProof(state+" "+issue);
    }
}
