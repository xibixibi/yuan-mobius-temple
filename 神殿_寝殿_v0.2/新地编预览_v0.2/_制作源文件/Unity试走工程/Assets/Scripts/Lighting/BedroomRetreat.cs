using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

public partial class LoopWalker
{
    bool TryBedroomRetreat()
    {
        if(Array.IndexOf(Environment.GetCommandLineArgs(),"-bedroomRetreat")<0)return false;
        string dir=Option("-bedroomRetreat");
        if(string.IsNullOrWhiteSpace(dir)||dir.StartsWith("-",StringComparison.Ordinal)||
           SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null||Application.isEditor)
            throw new ArgumentException("Retreat requires a GPU Player and an empty output directory");
        dir=Path.GetFullPath(dir);
        Directory.CreateDirectory(dir);
        if(Directory.GetFileSystemEntries(dir).Length!=0)throw new IOException("Retreat directory not empty");
        // Keep ordinary OnGUI active. Offscreen camera images inherently omit IMGUI.
        touring=true;
        automated=expanded=showDebug=showMarks=torch.enabled=false;
        hud=Option("-cleanView")!="1";sampleEntry=Option("-bedroomGuide")=="1";
        Application.runInBackground=true;
        StartCoroutine(EnvSession(BedroomRetreatRun(dir)));
        return true;
    }

    IEnumerator BedroomRetreatRun(string dir)
    {
        string stop=Option("-r01Stop");
        for(var d=new DirectoryInfo(dir);d!=null && string.IsNullOrEmpty(stop);d=d.Parent)
            if(d.Name=="寝殿制作_v0.2" && d.Parent!=null)stop=Path.Combine(d.Parent.FullName,"环境暂停.flag");
        double begin=Time.realtimeSinceStartupAsDouble;
        void Guard()
        {
            if(!string.IsNullOrEmpty(stop)&&(File.Exists(stop)||Directory.Exists(stop)))
                throw new OperationCanceledException("Retreat stopped");
            if(Time.realtimeSinceStartupAsDouble-begin>210)throw new TimeoutException("Retreat time budget");
        }
        Guard();
        yield return null;
        if(Option("-retreatNative")=="1")
        {
            while(!WalkWindow.Read(WalkWindow.GetCurrentProcessId()).Valid || !Application.isFocused)
            {
                Guard();if(Time.realtimeSinceStartupAsDouble-begin>9)throw new IOException("Retreat no foreground");
                yield return null;
            }
        }
        StreamWriter NewLog(string name)=>new StreamWriter(new FileStream(Path.Combine(dir,name),
            FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        using var log=NewLog("retreat.csv");
        using var runs=NewLog("retreat_runs.csv");
        runs.AutoFlush=true;
        log.WriteLine("run,phase,tick,frame,seconds,dt,face,night,dirt,lap,eHeld,hold,sHeld,x,y,z,s,eyeX,eyeY,eyeZ,forwardX,forwardY,forwardZ,yaw,turnDeg,grounded,flags,hit,ready,edge,fade,hud,hudAlpha,source,backM,sideM,flipShift,meanY8,width,height,hint,file");
        runs.WriteLine("run,startFace,night,dirt,immediate,standX,standY,standZ,lap0,lap1,flipFrame,firstS,firstBackM,backM,sideM,maxDrift,turnError,ringGap,shots,pass,failure");
        bool batch=Application.isBatchMode,halfStep=Option("-retreatStep")=="short";
        // Separate invocation and output directory. Never mix with the eight reference tracks.
        bool turnFeet=Option("-retreatGroup")=="turnFeet";
        if(turnFeet && (!halfStep || sampleEntry || hud || batch))
            throw new ArgumentException("turnFeet requires a clean unguided window and -retreatStep short");
        int routeCount=turnFeet?4:8;
        bool recover=halfStep&&!turnFeet;
        string source=batch?"sceneRT":"window";
        bool full=!batch && Option("-retreatNative")=="1";
        var pending=new System.Collections.Generic.List<(string path,Texture2D tex)>();
        void WriteImage(string path,Texture2D tex)
        {
            Guard();
            using var fs=new FileStream(path,FileMode.CreateNew,FileAccess.Write);
            byte[] jpg=tex.EncodeToJPG(94);
            fs.Write(jpg,0,jpg.Length);
        }
        void FlushImages()
        {
            foreach(var item in pending){WriteImage(item.path,item.tex);Destroy(item.tex);}
            pending.Clear();
        }
        string[] phases={"spawn","arc","ring","junction","approach","aim","holdE","observe","backS",
            "still","turn","look","retrace","return","ringEnd","finish"};
        float Gap(Vector3 a,Vector3 b)=>new Vector2(a.x-b.x,a.z-b.z).magnitude;
        var old=view.targetTexture;
        RenderTexture rtQA=null;
        Texture2D pixels=null;
        var request=new RenderPipeline.StandardRequest();
        int errors=0,count=0;
        try
        {
            Application.targetFrameRate=90;
            if(batch)
            {
                rtQA=new RenderTexture(1280,720,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
                if(!rtQA.Create())throw new IOException("Retreat target failed");
                request.destination=rtQA;
                view.targetTexture=rtQA;
                view.aspect=16f/9;
                pixels=new Texture2D(1280,720,TextureFormat.RGB24,false);
                Debug.Log("RETREAT sceneRT omits IMGUI. Use non-batch window for actual HUD overlay.");
            }
            for(int run=0;run<routeCount;run++)
            {
                Guard();
                bool back=(run&1)!=0,immediate=!turnFeet&&(run&2)!=0,night=run>=(turnFeet?2:4);
                int dirt=night?4:0;
                if(T.back!=back)T.Flip();
                Jump(0,false);
                S.Set(0,night,dirt,3,false);
                returnHintUntil=0;int lap0=T.lap,flipFrame=-1,firstS=-1,tick=0,shots=0;
                // Capture the ORIGINAL side once. Never remirror the way home after Use.
                Vector3 arc=T.Mir(V(2.15f,7.7f,13)),ring=T.Mir(V(2.2f,8.9f,13)),
                    junction=T.Mir(V(2.4f,9.59f,13)),station=back?V(-5.775136f,9.450126f,13):V(5.74119234f,9.451121f,13),
                    shrine=T.Mir(V(6.75f,11.35f,13)),at=station,heading=Vector3.zero;
                float backM=0,sideM=0,firstBack=0,drift=0,turnError=0,elapsed=0;
                string failure="";
                void Fail(string why){if(!failure.Contains(why+"|"))failure+=why+"|";}
                for(int serial=0;serial<phases.Length+(recover?1:0);serial++)
                {
                    bool retrace=recover&&serial==10;
                    int leg=recover&&serial>=10?serial-1:serial;
                    if(turnFeet && leg==12)continue;
                    string phase=retrace?"recover":turnFeet&&leg==8?"backTurn":turnFeet&&leg==9?"feet":phases[leg];
                    if(leg==7 && immediate)continue;
                    Vector3 goal=leg==1?arc:leg==2||leg==14?ring:leg==3||leg==13?junction:leg==4?station:at;
                    bool walk=retrace||(leg>=1&&leg<=4)||(leg>=12&&leg<=14);
                    float age=0,next=0;
                    int stable=0;
                    bool abort=false;
                    double start=Time.realtimeSinceStartupAsDouble;
                    for(int n=0;;n++)
                    {
                        Guard();
                        if(Time.realtimeSinceStartupAsDouble-start>12 || n>=2400)
                            {Fail("timeout_"+phases[leg]);abort=true;break;}
                        float dt=Time.deltaTime;
                        if(dt<=0 || testDt!=0 || S.CaptureTime>=0)throw new InvalidOperationException("Retreat clock");
                        Vector3 before=transform.position;
                        Quaternion prior=transform.rotation;
                        fade=Mathf.MoveTowards(fade,0,dt*1.2f);
                        msgT-=dt;
                        Vector3 d=goal-before;
                        d.y=0;
                        Vector3 aim=leg>=3 && leg<=5?shrine-before:
                            leg==10 || (turnFeet && leg==8)?junction-before:walk && leg!=12 && !retrace?d:Vector3.zero;
                        aim.y=0;
                        if(aim.sqrMagnitude>.0001f)
                            transform.rotation=Quaternion.RotateTowards(prior,Quaternion.LookRotation(aim),dt*(leg==10?105:150));
                        float turn=Quaternion.Angle(prior,transform.rotation);
                        if(turnFeet)
                        {
                            // Same pitch axis and range as mouse look. Keep the controller's eye height.
                            pitch=Mathf.MoveTowards(pitch,leg==9?82f:0f,125f*dt);
                            cam.localEulerAngles=new Vector3(pitch,0,0);
                        }
                        bool press=leg==6,reverse=leg==8;
                        bool was=T.back;
                        Use(press && n==0,press);
                        bool flipped=was!=T.back;
                        float shift=Gap(before,transform.position);
                        if(flipped)
                        {
                            flipFrame=Time.frameCount;
                            if(!press || T.lap!=lap0+1 || shift>.005f)Fail("flip_shift_or_lap");
                        }
                        Size();
                        Vector3 mv=reverse?-transform.forward*2.6f:
                            walk && d.magnitude>.003f?Vector3.ClampMagnitude(d/dt,2.6f):Vector3.zero;
                        hit="";
                        WalkingStep(mv,dt);
                        age+=dt; elapsed+=dt; tick++;
                        yield return painted;
                        if(batch)RenderPipeline.SubmitRenderRequest(view,request);
                        Vector3 p=transform.position,eye=cam.position,f=cam.forward;
                        if(!cc.enabled || fly || crouch || T.L.Where(p)!=0 || S.Room!=0 || S.Back!=T.back ||
                           S.Night!=night || S.Dirt!=dirt || torch.enabled || Mathf.Sign(p.x)!=(back?-1:1) ||
                           (!sampleEntry && BedroomHint()!="") || guiding || expanded || showMarks || showDebug)
                            Fail("controller_or_state");
                        if(leg==5 && n==0){at=p;heading=transform.forward;}
                        if(leg==5)heading=transform.forward;
                        if(leg>=6 && leg<=(turnFeet?7:9))turnError=Mathf.Max(turnError,Vector3.Angle(heading,transform.forward));
                        if(leg>=6 && leg<=7)drift=Mathf.Max(drift,Gap(at,p));
                        if(leg==8 || leg==9 && !retrace)
                        {
                            backM=Vector3.Dot(at-p,heading);
                            sideM=Vector3.Dot(p-at,Vector3.Cross(Vector3.up,heading));
                            if(firstS<0)
                            {
                                firstS=Time.frameCount;
                                firstBack=Vector3.Dot(before-p,heading);
                                if(firstBack<=0 || (immediate && firstS!=flipFrame+1))Fail("first_S");
                            }
                        }
                        stable=cc.isGrounded && S.Ready?stable+1:0;
                        bool done=walk?Gap(p,goal)<.005f:
                            leg==0||leg==15?stable>=8:
                            leg==5?stable>=8 && Vector3.Angle(transform.forward,aim)<.15f:
                            leg==6?flipped:leg==7?age>=1.0f:
                            leg==8?(turnFeet?backM>=.10f || age>=.15f:halfStep?(backM>=.25f||age>=.25f):age>=.25f):leg==9?age>=(turnFeet?.95f:.75f):
                            leg==10?Vector3.Angle(transform.forward,aim)<.15f:age>=.35f;
                        if(full && (Screen.width!=2560 || Screen.height!=1600 || view.pixelWidth!=2560 || view.pixelHeight!=1600 ||
                           !Application.isFocused || !WalkWindow.Read(WalkWindow.GetCurrentProcessId()).Valid || S.Quality!=3 || S.FSR ||
                           Input.GetKeyDown(KeyCode.Escape)))throw new IOException("Native retreat lost client or quality");
                        if(full && leg==9 && pending.Count>0)FlushImages();
                        string file="",luma="";
                        if((age>=next || flipped || done || (reverse && n==0)) && shots<160)
                        {
                            next=age+(leg>=6 && leg<=10?.085f:.24f);
                            file=$"r{run}_{phase}_{tick:0000}_f{Time.frameCount:000000}.jpg";
                            string path=Path.Combine(dir,file);
                            Texture2D tex=batch?pixels:ScreenCapture.CaptureScreenshotAsTexture();
                            if(!tex)throw new IOException("Retreat capture missing");
                            try
                            {
                                if(batch)EnvWriteFrame(rtQA,tex,path);
                                float sum=0,lo=1,hi=0;
                                for(int y=0;y<18;y++)for(int x=0;x<32;x++)
                                {
                                    float v=tex.GetPixel((2*x+1)*tex.width/64,(2*y+1)*tex.height/36).grayscale;
                                    sum+=v;lo=Mathf.Min(lo,v);hi=Mathf.Max(hi,v);
                                }
                                luma=FormattableString.Invariant($"{sum*255/576:F3}");
                                if(!batch)
                                {
                                    if(hi-lo<.005f)Fail("flat_window");
                                    // Avoid adding a JPEG encode to the next S input or its sampling interval.
                                    if(full && ((flipped && immediate) || (leg==7 && done) || reverse))
                                    {
                                        if(pending.Count>=8)throw new IOException("Retreat image queue overflow");
                                        pending.Add((path,tex));tex=null;
                                    }
                                    else WriteImage(path,tex);
                                }
                            }
                            finally{if(!batch && tex)Destroy(tex);}
                            shots++;count++;
                        }
                        float alpha=hud?fade*.85f:0;
                        string obstacle=(hit??"").Replace(',','，').Replace('\n',' ').Replace('\r',' ');
                        log.WriteLine(FormattableString.Invariant($"{run},{phase},{tick},{Time.frameCount},{elapsed:R},{dt:R},{(T.back?"B":"A")},{night},{dirt},{T.lap},{press},{hold:R},{reverse},{p.x:R},{p.y:R},{p.z:R},{-p.z:R},{eye.x:R},{eye.y:R},{eye.z:R},{f.x:R},{f.y:R},{f.z:R},{transform.eulerAngles.y:R},{turn:R},{cc.isGrounded},{(int)cc.collisionFlags},{obstacle},{S.Ready},{S.MirrorEdge},{fade:R},{hud},{alpha:R},{source},{backM:R},{sideM:R},{shift:R},{luma},{view.pixelWidth},{view.pixelHeight},{(batch?"":BedroomHint())},{file}"));
                        yield return null;
                        if(done)break;
                    }
                    log.Flush();
                    if(abort)break;
                }
                if(drift>.01f || turnError>.2f || Gap(at,station)>.01f)Fail("pose");
                if(flipFrame<0 || T.back==back || T.lap!=lap0+1)Fail("E");
                if(turnFeet){if(backM<.10f||backM>.22f||Mathf.Abs(sideM)>.06f)Fail("turn_step");}
                else if(halfStep){if(backM<.25f||backM>.38f||Mathf.Abs(sideM)>.012f)Fail("half_step");}else if(backM<.55f)Fail("short_S");
                if(Gap(transform.position,ring)>.055f || !cc.isGrounded || !S.Ready)Fail("return");
                if(shots>=160)Fail("shot_cap");
                if(failure!="")errors++;
                runs.WriteLine(FormattableString.Invariant($"{run},{(back?"B":"A")},{night},{dirt},{immediate},{at.x:R},{at.y:R},{at.z:R},{lap0},{T.lap},{flipFrame},{firstS},{firstBack:R},{backM:R},{sideM:R},{drift:R},{turnError:R},{Gap(transform.position,ring):R},{shots},{(failure==""?1:0)},{failure}"));
            }
        }
        finally
        {
            if(rtQA){view.targetTexture=old;view.ResetAspect();rtQA.Release();Destroy(rtQA);}
            foreach(var item in pending)if(item.tex)Destroy(item.tex);
            if(pixels)Destroy(pixels);
        }
        Debug.Log($"R01_RETREAT runs={routeCount} frames={count} errors={errors} source={source} halfStep={halfStep} group={(turnFeet?"turnFeet":"reference")} guide={sampleEntry} torch={torch.enabled}");
        if(errors>0)throw new InvalidOperationException("Retreat checks failed; see retreat_runs.csv");
    }
}
