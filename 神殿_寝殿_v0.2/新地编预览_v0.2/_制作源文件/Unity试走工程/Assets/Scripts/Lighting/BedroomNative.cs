using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

// Short offscreen diagnostic only. No desktop-present or sustained FPS claim.
public partial class LoopWalker
{
    bool TryBedroomNative()
    {
        var path=Option("-bedroomNative");
        if(path==null)return false;
        touring=automated=true;
        hud=expanded=showDebug=showMarks=false;
        Application.runInBackground=true;
        StartCoroutine(EnvSession(NativeWalk(path)));
        return true;
    }

    struct NativeSample
    {
        public TourHardware hw;
        public Vector3 pos;
        public int run,node,frame,submits,callbacks,env,phase,dirt;
        public bool back,night,hand,ready,ground,move;
        public double end,ms,submitMs;
        public float dt,travel,handPower,range;
    }

    IEnumerator NativeWalk(string dir)
    {
        const int w=2560,h=1600;
        var clock=System.Diagnostics.Stopwatch.StartNew();
        if(string.IsNullOrWhiteSpace(dir)||dir.StartsWith("-",StringComparison.Ordinal)||
           SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null)
            throw new ArgumentException("Native walk requires a GPU and empty output folder");
        dir=Path.GetFullPath(dir);
        string stop=Option("-r01Stop");
        for(var d=new DirectoryInfo(dir);d!=null && string.IsNullOrEmpty(stop);d=d.Parent)
            if(d.Name=="寝殿制作_v0.2" && d.Parent!=null)
                stop=Path.Combine(d.Parent.FullName,"环境暂停.flag");
        void Guard()
        {
            if(!string.IsNullOrEmpty(stop)&&(File.Exists(stop)||Directory.Exists(stop)))
                throw new OperationCanceledException("Native walk stopped");
            if(clock.Elapsed.TotalSeconds>=75)throw new TimeoutException("Native walk limit");
        }
        Guard();
        Directory.CreateDirectory(dir);
        if(Directory.GetFileSystemEntries(dir).Length!=0)throw new IOException("Native folder not empty");
        StreamWriter NewFile(string name)
        {
            Guard();
            return new StreamWriter(new FileStream(Path.Combine(dir,name),FileMode.CreateNew,
                FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        }
        QualitySettings.vSyncCount=0;
        Application.targetFrameRate=-1;
        OnDemandRendering.renderFrameInterval=1;
        routes.SetActive(false);
        yield return null;
        Guard();
        var previous=view.targetTexture;
        float oldAspect=view.aspect;
        var target=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB)
            {name="R01 native short",antiAliasing=1,useDynamicScale=false};
        var request=new RenderPipeline.StandardRequest{destination=target};
        var rows=new List<NativeSample>(16384);
        int submits=0,callbacks=0;
        void Drawn(ScriptableRenderContext context,Camera camera)
        {
            if(camera==view)callbacks++;
        }
        bool batch=Application.isBatchMode;
        var lamps=FindObjectsByType<Light>(FindObjectsInactive.Include);
        try
        {
            if(!target.Create())throw new IOException("Native render target failed");
            view.targetTexture=target;
            view.aspect=(float)w/h;
            RenderPipelineManager.endCameraRendering+=Drawn;
            using var telemetry=new TourTelemetry();
            var points=new[]{V(2.15f,7.7f,13),V(2.2f,8.9f,13),V(1.5f,10.3f,13),
                             V(.3f,11.4f,13),V(0,12.4f,13)};
            double last=clock.Elapsed.TotalSeconds;
            int lastFrame=-1;
            for(int run=0;run<8;run++)
            {
                Guard();
                bool back=(run&2)!=0,night=(run&1)!=0,hand=(run&4)!=0;
                int dirt=hand?4:0;
                if(T.back!=back)T.Flip();
                Jump(0,false);
                torch.enabled=hand;
                S.Set(0,night,dirt,3,false);
                Size();
                int node=0;
                double readySince=-1;
                bool walking=false;
                while(node<points.Length)
                {
                    Guard();
                    var p0=transform.position;
                    var delta=T.Mir(points[node])-p0;
                    delta.y=0;
                    float dt=Time.deltaTime;
                    if(walking && delta.sqrMagnitude>.000001f)
                        transform.rotation=Quaternion.RotateTowards(transform.rotation,
                            Quaternion.LookRotation(delta),dt*180f);
                    Step(walking?Vector3.ClampMagnitude(delta/Mathf.Max(.0001f,dt),2.6f):Vector3.zero,dt);
                    yield return painted;
                    Guard();
                    double before=clock.Elapsed.TotalSeconds;
                    if(batch)
                    {
                        RenderPipeline.SubmitRenderRequest(view,request);
                        submits++;
                    }
                    double now=clock.Elapsed.TotalSeconds;
                    var a=telemetry.Sample(this);
                    var p=transform.position;
                    bool ready=S.Ready;
                    if(!ready)readySince=-1;
                    else if(readySince<0)readySince=now;
                    if((lastFrame>=0 && Time.frameCount!=lastFrame+1) ||
                       !target.IsCreated() || view.targetTexture!=target || !view.isActiveAndEnabled ||
                       view.cullingMask==0 || a.cw!=w || a.ch!=h || a.pw!=w || a.ph!=h ||
                       a.scale!=1f || a.quality!=3 || a.fsr!=0 || a.uf!=0 || a.vs!=0 || a.target!=-1 ||
                       Time.captureFramerate!=0 || Time.timeScale!=1f || S.CaptureTime>=0 ||
                       !cc.enabled || fly || tripod || T.L.Where(p)!=0 || S.Room!=0 ||
                       T.back!=back || S.Back!=back || S.Dirt!=dirt || S.Night!=night ||
                       torch.isActiveAndEnabled!=hand || (walking && !ready) || now<=last)
                        throw new InvalidOperationException($"Native state mismatch run={run} frame={Time.frameCount} camera={a.cw}x{a.ch} scaled={a.pw}x{a.ph} ready={ready}");
                    int env=0;
                    float range=0;
                    foreach(var light in lamps)
                    {
                        if(!light || light.type!=LightType.Point || light.range<=0 || light.range>5.0001f)
                            throw new InvalidOperationException("Native light type or range");
                        if(!light.isActiveAndEnabled || light.intensity<=0)continue;
                        range=Mathf.Max(range,light.range);
                        if(light!=torch)env++;
                    }
                    if(env>4 || (walking && hand && torch.intensity<=0))
                        throw new InvalidOperationException("Native light budget");
                    rows.Add(new NativeSample{
                        run=run,frame=Time.frameCount,end=now,ms=(now-last)*1000,dt=dt,
                        submits=submits,callbacks=callbacks,submitMs=batch?(now-before)*1000:0,
                        phase=walking?2:ready?1:0,ready=ready,back=S.Back,night=S.Night,dirt=S.Dirt,
                        hand=torch.isActiveAndEnabled,handPower=hand?torch.intensity:0,env=env,range=range,
                        node=node,move=walking,pos=p,travel=new Vector2(p.x-p0.x,p.z-p0.z).magnitude,
                        ground=cc.isGrounded,hw=a});
                    last=now;
                    lastFrame=Time.frameCount;
                    if(walking && new Vector2(delta.x+p0.x-p.x,delta.z+p0.z-p.z).magnitude<.09f)node++;
                    if(ready && now-readySince>=.55 && cc.isGrounded)walking=true;
                    yield return null;
                }
            }
            Guard();
            if(batch?submits!=rows.Count:callbacks<rows.Count)
                throw new InvalidOperationException("Missing native renders");
            var photo=new Texture2D(w,h,TextureFormat.RGB24,false);
            try { EnvWriteFrame(target,photo,Path.Combine(dir,"last.jpg")); }
            finally { Destroy(photo); }
            using(var output=NewFile("native.csv"))
            {
                output.WriteLine("run,frame,end_s,interval_ms,dt,phase,ready,back,night,dirt,hand,hand_power,environment,max_range,node,move,x,y,z,travel,grounded,submits,camera_callbacks,submit_ms"+TourHardware.Fields);
                foreach(var r in rows)
                {
                    Guard();
                    output.WriteLine(FormattableString.Invariant($"{r.run},{r.frame},{r.end:R},{r.ms:R},{r.dt:R},{r.phase},{r.ready},{r.back},{r.night},{r.dirt},{r.hand},{r.handPower:R},{r.env},{r.range:R},{r.node},{r.move},{r.pos.x:R},{r.pos.y:R},{r.pos.z:R},{r.travel:R},{r.ground},{r.submits},{r.callbacks},{r.submitMs:R}")+r.hw.Csv());
                }
            }
            using(var info=NewFile("native.txt"))
            {
                info.WriteLine($"SHORT_RT_ONLY build={Application.buildGUID} batch={batch} api={SystemInfo.graphicsDeviceType} gpu={SystemInfo.graphicsDeviceName}");
                info.WriteLine($"RT={target.width}x{target.height} format={target.format} frames={rows.Count} submits={submits} camera_callbacks={callbacks} lamps={lamps.Length}");
                info.WriteLine("phase 0 transition, 1 warmup, 2 steady walk. CPU interval between request returns. No presentation.");
            }
            Guard();
            Debug.Log($"R01_NATIVE PASS frames={rows.Count} submits={submits} callbacks={callbacks}");
        }
        finally
        {
            RenderPipelineManager.endCameraRendering-=Drawn;
            view.targetTexture=previous;
            view.aspect=oldAspect;
            target.Release();
            Destroy(target);
        }
    }
}