using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public partial class LoopWalker
{
    struct Take
    {
        public int room,dirt,q;
        public bool night,back,fsr,panel;
        public string label;
        public Take(int id,bool night,bool back,int dirt,int quality=3,bool fsr=false,string ui=null)
        {
            room=id;this.dirt=dirt;q=quality;this.night=night;this.back=back;this.fsr=fsr;
            panel=ui!=null;
            label=$"R{id+1:D2}_{(night?"Night":"Dawn")}_{(back?"B":"A")}_D{dirt}_Q{quality}"+(fsr?"_FSR":"")+(ui!=null?"_"+ui:"");
        }
    }
    readonly List<Take> takes=new();
    int takeIndex,stable,frame,beginFrame;
    bool makingFilm, capturing;
    string saveFolder, captureMode;
    double onset;
    int cutLength;
    int rendered;
    Vector3 centreEye, eyeTarget;
    Vector3 filmForward,filmRight;
    float filmField;
    static readonly WaitForEndOfFrame painted=new WaitForEndOfFrame();
    // Deliberately leave Update, physics, GUI and the ordinary launch path
    // untouched. Test the packaged launchers with the visible player's state.
    // Explicit local QA hook. Records only the game's own backbuffer and controller
    // state. It never supplies input, alters the ordinary startup or looks at other apps.
    void TraceLocalEntry()
    {
        string root=Environment.GetEnvironmentVariable("R01_LOCAL_CAPTURE");
        if(string.IsNullOrEmpty(root) || Application.isBatchMode || Application.isEditor)return;
        var parent=Directory.GetParent(Path.GetFullPath(root));
        if(parent?.Parent?.Name!="取证" || parent.Parent.Parent?.Name!="寝殿制作_v0.2" ||
           !Directory.Exists(root) || Directory.GetFileSystemEntries(root).Length!=0)return;
        string stop=Path.Combine(parent.Parent.Parent.Parent.FullName,"环境暂停.flag");
        if(File.Exists(stop))return;
        StartCoroutine(EntryTimeline(root,stop));
    }
    IEnumerator EntryTimeline(string root,string stop)
    {
        var timer=System.Diagnostics.Stopwatch.StartNew();
        string path=Path.Combine(root,"entry.csv");
        using var file=new StreamWriter(new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        file.AutoFlush=true;
        file.WriteLine("build,frame,seconds,realtime,focused,locked,enabled,ground,hud,panel,night,back,dirt,hand,quality,ready,room,x,y,s,yaw,pitch,eyeY,walk,click,hKey,mX,mY,buffer,lit,samples,min,max,image");
        float lastGrab=-1;
        int frames=0,shots=0;
        bool lastLock=false,lastHud=hud,lastGround=false,lastReady=false;
        Vector3 prev=transform.position;
        while(timer.Elapsed.TotalSeconds<105)
        {
            yield return painted;
            if(File.Exists(stop)){Application.Quit(7);yield break;}
            var now=timer.Elapsed.TotalSeconds;
            bool focus=Application.isFocused,locked=Cursor.lockState==CursorLockMode.Locked;
            bool click=focus && Input.GetMouseButtonDown(0),hKey=focus && Input.GetKeyDown(KeyCode.H);
            bool walk=focus && (Input.GetKey(KeyCode.W)||Input.GetKey(KeyCode.S)||Input.GetKey(KeyCode.A)||Input.GetKey(KeyCode.D));
            float mx=locked && focus?Input.GetAxisRaw("Mouse X"):0;
            float my=locked && focus?Input.GetAxisRaw("Mouse Y"):0;
            Vector3 p=transform.position;
            bool moving=(new Vector2(p.x-prev.x,p.z-prev.z)).sqrMagnitude>0.000001f;
            string name="";int count=0,lit=0,lo=255,hi=0;
            bool buffer=!view.targetTexture && view.isActiveAndEnabled && !RenderTexture.active;
            if(shots<350 && (frames<5 || locked!=lastLock || hKey || hud!=lastHud || click ||
               lastGround!=cc.isGrounded || lastReady!=S.Ready || moving || walk || mx!=0 || my!=0 ||
               now-lastGrab>(now<3?.15:1.5)))
            {
                name="screen_"+Time.frameCount.ToString("D6")+".jpg";
                var image=ScreenCapture.CaptureScreenshotAsTexture();
                if(!image)throw new IOException("No backbuffer");
                try
                {
                    var pixels=image.GetPixels32();
                    for(int y=image.height/8;y<image.height*7/8;y+=12)
                    for(int x=image.width/8;x<image.width*7/8;x+=12)
                    {
                        var c=pixels[y*image.width+x];
                        int l=(c.r*54+c.g*183+c.b*19)>>8;
                        if(l>10)lit++;count++;lo=Math.Min(l,lo);hi=Math.Max(hi,l);
                    }
                    if(File.Exists(stop)){Application.Quit(7);yield break;}
                    File.WriteAllBytes(Path.Combine(root,name),image.EncodeToJPG(93));
                    if(hi-lo<=35 || count==0 || lit<count/5 || !buffer)Debug.LogError("INVALID ENTRY IMAGE "+name);
                }
                finally { Destroy(image); }
                lastGrab=(float)now;shots++;
            }
            file.WriteLine(FormattableString.Invariant($"{Application.buildGUID},{Time.frameCount},{now:R},{Time.realtimeSinceStartupAsDouble:R},{focus},{locked},{cc.enabled},{cc.isGrounded},{hud},{expanded},{S.Night},{T.back},{S.Dirt},{torch.enabled},{S.Quality},{S.Ready},{room+1},{p.x:R},{p.y:R},{-p.z:R},{transform.eulerAngles.y:R},{pitch:R},{cam.position.y:R},{walk},{click},{hKey},{mx:R},{my:R},{buffer},{lit},{count},{lo},{hi},{name}"));
            lastGround=cc.isGrounded;lastLock=locked;lastHud=hud;lastReady=S.Ready;prev=p;
            frames++;
        }
    }
    IEnumerator LaunchCheck(string output,int requested)
    {
        Directory.CreateDirectory(output);
        string picture=Path.Combine(output,"launch.jpg");
        if(File.Exists(picture)){AbortProof("请选择新的启动验收目录");yield break;}
        for(int i=0;i<360;i++)
        {
            yield return null;
            if(S.Ready&&i>=120&&fpsDisplay>0)break;
        }
        yield return painted;
        var desktop=Screen.currentResolution;
        if(Option("-screen-width")==null && Option("-screen-height")==null && Option("-screen-fullscreen")==null
            && (Screen.fullScreenMode!=FullScreenMode.FullScreenWindow ||
                Screen.width!=desktop.width || Screen.height!=desktop.height))
        {
            AbortProof($"桌面模式未恢复 {Screen.width}x{Screen.height} {Screen.fullScreenMode} / {desktop.width}x{desktop.height}");yield break;
        }
        if(!S.HasTransfer||!S.Ready||requested!=room||S.Room!=room||T.back||S.Dirt!=0||S.Quality!=3||
           S.FSR||S.Night!=(Option("-hour")!="dawn")||tripod!=(Option("-gallery")=="1")||
           hud!=(Option("-cleanView")!="1")||!view.isActiveAndEnabled||fly||cc.enabled==tripod||
           Application.isBatchMode||view.targetTexture!=null||(!tripod&&!cc.isGrounded))
        {
            AbortProof("启动配置异常");yield break;
        }
        var screen=ScreenCapture.CaptureScreenshotAsTexture();
        if(!screen){AbortProof("启动无回读");yield break;}
        Color32[] pixels=screen.GetPixels32();
        int count=0,lit=0,lo=255,hi=0;
        for(int y=screen.height/6;y<screen.height*5/6;y+=4)
        for(int x=screen.width/6;x<screen.width*5/6;x+=4)
        {
            Color32 pixel=pixels[y*screen.width+x];
            int level=(54*pixel.r+183*pixel.g+19*pixel.b)>>8;
            count++;if(level>10)lit++;
            lo=Math.Min(lo,level);hi=Math.Max(hi,level);
        }
        bool visible=screen.width==Screen.width && screen.height==Screen.height &&
                     count>0 && lit>count/5 && hi-lo>35;
        File.WriteAllBytes(picture,screen.EncodeToJPG(96));Destroy(screen);
        if(!visible){AbortProof("启动画面缺失或无有效层次");yield break;}
        var result=$"R{room+1:00} night={S.Night} tripod={tripod} cc={cc.enabled} size={Screen.width}x{Screen.height} mode={Screen.fullScreenMode} hdrProbe={S.MirrorEdge} ggx={S.Prefiltered} {Application.unityVersion} {SystemInfo.graphicsDeviceName} {SystemInfo.graphicsDeviceType}";
        result+=$" batch={Application.isBatchMode} focused={Application.isFocused} cursor={Cursor.lockState} hud={hud} player={transform.position:F4} yaw={transform.eulerAngles.y:F3} pitch={pitch:F3} fov={view.fieldOfView} grounded={cc.isGrounded} centreLit={lit}/{count} luma={lo}-{hi} build={Application.buildGUID}";
        File.WriteAllText(Path.Combine(output,"launch.txt"),result,new UTF8Encoding(false));
        Debug.Log("STUDIO PASS Launch "+result);
        Application.Quit(0);
    }
    void SetupCapture(string output,bool film)
    {
        makingFilm=film;saveFolder=Path.GetFullPath(output);captureMode=Option("-proofMode")??"quick";
        Directory.CreateDirectory(saveFolder);
        if(File.Exists(Path.Combine(saveFolder,"measure.csv")))throw new IOException("请使用空目录。");
        File.WriteAllText(Path.Combine(saveFolder,"measure.csv"),"name,width,height,active,per_room_max,soft,range,casters,shadowAtlas,scale,settledFrames,position,yaw,pitch,roll,fov,currentLights,hand,ggx,boxFace,waterW,waterH,ssao,shadowTier,shadowDistance,scaledW,scaledH\n",new UTF8Encoding(false));
        Debug.Log($"STUDIO READY {Application.unityVersion} {SystemInfo.graphicsDeviceName} {SystemInfo.graphicsDeviceType} {Screen.width}x{Screen.height}");
        if(film)BuildReel();
        else if(captureMode=="signs"||captureMode=="allSigns"||captureMode=="frontSign")
        {
            bool all=captureMode=="allSigns";
            for(int id=captureMode=="frontSign"?3:0;id<(captureMode=="frontSign"?5:15);id++)
            for(int face=0;face<2;face++)
            for(int day=0;day<(all?2:1);day++)
            for(int g=all?0:4;g<=4;g++)
            for(int lamp=0;lamp<2;lamp++)
            {
                var s=new Take(id,day==0,face==1,g);
                s.label+=lamp==1?"_light":"_sign";takes.Add(s);
            }
        }
        else if(captureMode=="seams")
        {
            T.OpenNow();
            for(int id=0;id<Thresholds.Length;id++)
            for(int time=0;time<2;time++)
            for(int face=0;face<2;face++)
            for(int side=0;side<2;side++)
            {
                var v=Thresholds[id];
                var s=new Take((side==0?v.from:v.to)-1,time==0,face==1,4);
                s.label+=$"_gate{id:00}_{side}";
                takes.Add(s);
            }
        }
        else if(captureMode=="arrival"||captureMode=="banks")
        {
            int[] list=captureMode=="banks"?new[]{1,12,13}:Enumerable.Range(0,15).ToArray();
            foreach(int id in list)
            for(int n=0;n<2;n++)
            for(int b=0;b<2;b++)
                takes.Add(new Take(id,n==1,b==1,4));
        }
        else if(captureMode=="layers")
        {
            for(int k=0;k<4;k++)
            {
                var layer=new Take(5,false,false,0);
                layer.label="Layer"+k;
                takes.Add(layer);
            }
        }
        else if(captureMode=="panel")
        {
            takes.Add(new Take(5,false,false,0,3,false,"desk"));
            takes.Add(new Take(0,true,true,4,2,true,"hud"));
            takes.Add(new Take(13,true,false,2,0,false,"desk"));
        }
        else if(captureMode=="compare")
        {
            foreach(int id in new[]{5,0,14})
            for(int i=0;i<4;i++) takes.Add(new Take(id,id!=5,id==14,2,i));
        }
        else if(captureMode=="pairs")
        {
            for(int id=0;id<15;id++)
            for(int n=0;n<=1;n++)
            for(int up=0;up<=1;up++) takes.Add(new Take(id,n==1,false,2,3,up==1));
        }
        else if(captureMode=="fast")
        {
            foreach(int id in new[]{5,0,14})
            for(int i=0;i<2;i++) takes.Add(new Take(id,i!=0,i!=0,i*4));
        }
        else
        {
            var ids=captureMode=="quick"?new[]{5,0,14,7}:Enumerable.Range(0,15).ToArray();
            foreach(int id in ids)
            for(int t=0;t<2;t++)
            for(int b=0;b<2;b++)
            for(int g=0;g<(captureMode=="all"?5:1);g++)
                takes.Add(new Take(id,t==1,b==1,g));
        }
        BeginTake();
    }
    // Doors sampled at the actual eye height along the six approved routes.
    // At each crossing, hold the pose and change only the residency of the room.
    static readonly (int from,int to,float x,float y,float z,float yaw,float pitch)[] Thresholds=
    {
        (13,14,-3.41f,-7.47f,-31.5f,0,4), (14,13,-3.41f,-7.47f,-31.5f,180,6),
        (8,11,0,1.53f,-92.5f,0,4), (11,8,0,1.53f,-92.5f,180,4),
        (10,11,0,1.53f,-67.5f,180,5), (11,10,0,1.53f,-67.5f,0,5),
        (1,2,0,14.53f,-16.5f,180,4), (2,3,0,14.53f,-27.5f,180,9),
        (3,4,.07f,9.53f,-45.5f,165,3), (4,5,.11f,9.53f,-62.5f,180,3),
        (5,6,0,9.53f,-78.5f,180,-5), (6,7,0,9.53f,-118.5f,174,5),
        (7,8,0,1.53f,-118.5f,0,2), (10,15,.796f,-1.71f,-59.31f,131.3f,18),
        (15,13,0,-3.97f,-49.2f,0,8), (9,10,.03f,4.73f,-57.5f,173,4),
        (9,12,.03f,4.73f,-45.5f,0,6), (4,9,7,8.89f,-48.28f,179,21)
    };
    void BeginTake()
    {
        var s=takes[takeIndex];
        torch.enabled=s.label.EndsWith("_light");
        FrameRoom(s.room,s.night,s.back,s.dirt,s.q,s.fsr);
        if(captureMode=="signs"||captureMode=="allSigns"||captureMode=="frontSign") ReadSign(s.room);
        if(captureMode=="seams")
        {
            var v=Thresholds[takeIndex/8];
            TripodPose(T.Mir(new Vector3(v.x,v.y,v.z)),Quaternion.Euler(v.pitch,T.back?-v.yaw:v.yaw,0),66);
        }
        if(captureMode=="arrival")
        {
            var r=T.L.rooms[s.room];
            TripodPose(T.Mir(V(r.x,r.s,r.z))+Vector3.up*1.50f,Quaternion.Euler(0,T.back?-r.yaw:r.yaw,0),66);
        }
        S.CaptureTime=4;
        if(captureMode=="layers") S.Isolate(takeIndex);
        if(makingFilm)
        {
            StudioViews.Get(s.room,s.back,out centreEye,out eyeTarget,out filmField);
            filmForward=(eyeTarget-centreEye).normalized;
            filmRight=Vector3.Cross(Vector3.up,filmForward).normalized;
        }
        showDebug=s.panel;hud=s.panel;expanded=s.label.EndsWith("_desk");fpsDisplay=-1;
        onset=Time.realtimeSinceStartupAsDouble;
        frame=0;stable=0;beginFrame=Time.frameCount;
    }
    void TripodPose(Vector3 position,Quaternion rotation,float fov)
    {
        transform.SetPositionAndRotation(position,Quaternion.identity);
        cam.localPosition=Vector3.zero;cam.rotation=rotation;
        view.fieldOfView=fov;
    }
    void ReadSign(int id)
    {
        string prefix=$"R{id+1:00}_";
        var signage=T.temple.GetComponentsInChildren<Transform>(true)
            .First(p=>p.name.StartsWith(prefix+"仪轨牌_"));
        var renderers=signage.GetComponentsInChildren<MeshRenderer>(true);
        var panel=renderers.First(r=>r.sharedMaterial.name=="牌面");
        var title=renderers.First(r=>r.name.Contains("仪轨牌题"));
        Vector3 center=panel.bounds.center;
        Vector3 front=Vector3.ProjectOnPlane(title.bounds.center-center,Vector3.up).normalized;
        Vector3 eye=center+front*1.54f+Vector3.up*.125f;
        if(front.sqrMagnitude<.9f)throw new Exception("仪轨牌法向不可判定 "+prefix);
        // Two signs stand inside shallow doorway recesses. Their surface
        // normals extend into the jambs before a 1.54 m reading distance.
        // Move the camera into the open aisle, never the sign or collider.
        if(id==3)eye=T.Mir(V(.20f,46.46f,9.49f));
        if(id==4)eye=T.Mir(V(.02f,63.44f,9.50f));
        if(id==1)eye=T.Mir(V(1.26f,17.53f,14.50f));
        if(captureMode=="frontSign")eye=center+front*.77f;
        TripodPose(eye,Quaternion.LookRotation(center-eye),captureMode=="frontSign"?86:62);
    }
    void RunCapture()
    {
        if(capturing)return;
        if(frame==0&&Time.realtimeSinceStartupAsDouble-onset>22)
        {
            AbortProof("反射未就绪 "+takes[takeIndex].label);
            return;
        }
        if(!S.Ready){stable=0;return;}
        if(++stable<5)return;
        if(makingFilm)PoseFilm();
        capturing=true;StartCoroutine(CapturePresented());
    }
    void AbortProof(string reason)
    {
        Debug.LogError("STUDIO FAIL "+reason);
        enabled=false;Application.Quit(5);
    }
    IEnumerator CapturePresented()
    {
        yield return painted;
        rendered++;CaptureNow();
    }
    void CaptureNow()
    {
        var take=takes[takeIndex];
        Texture2D pic=null;
        try
        {
            if(frame==0)Audit(take);
            pic=ScreenCapture.CaptureScreenshotAsTexture();
            if(pic==null || pic.width<100)throw new Exception("No picture");
            if(frame==0)
            {
                // Even a black JPEG can be tens of kilobytes. Require actual
                // scene contrast before accepting a Windows render.
                float lo=1f,hi=0f;
                for(int y=4;y<pic.height;y+=Mathf.Max(3,pic.height/60))
                for(int x=4;x<pic.width;x+=Mathf.Max(3,pic.width/96))
                {
                    float v=pic.GetPixel(x,y).grayscale;
                    lo=Mathf.Min(lo,v);hi=Mathf.Max(hi,v);
                }
                if((!makingFilm||takeIndex!=0)&&hi-lo<.11f) throw new Exception($"画面无有效明暗层次 {take.label} {lo}~{hi}");
            }
            string name=makingFilm?($"{takeIndex*cutLength+frame:00000}"):take.label;
            byte[] image=pic.EncodeToJPG(makingFilm?95:captureMode=="all"?95:96);
            if(image.Length<2048)throw new Exception("Blank image");
            File.WriteAllBytes(Path.Combine(saveFolder,name+".jpg"),image);
            frame++;
            if(!makingFilm||frame==cutLength)
            {
                takeIndex++;
                if(takeIndex<takes.Count)BeginTake();
                else
                {
                    Debug.Log($"STUDIO PASS {takeIndex} scenes, presented images {rendered}");
                    enabled=false; Application.Quit();
                }
            }
        }
        catch(Exception e){AbortProof(e.ToString());}
        finally{if(pic)Destroy(pic);capturing=false;}
    }
    void Audit(Take t)
    {
        if(!S.Ready||!S.HasTransfer||T.back!=t.back||S.Night!=t.night||S.Quality!=t.q||S.Dirt!=t.dirt||S.Room!=t.room||S.FSR!=t.fsr)
            throw new Exception("环境条件不一致");
        var lights=FindObjectsByType<Light>(FindObjectsInactive.Include);
        var byRoom=new int[15]; int active=0,shadow=0;
        float maxDistance=0;
        foreach(var l in lights)
        {
            if(!ValidSource(l))throw new Exception("光源参数无效 "+l.name+" "+l.range);
            if(!l.isActiveAndEnabled)continue;
            active++;
            if(l.shadows==LightShadows.Soft)
            {
                var extra=l.GetUniversalAdditionalLightData();
                var softness=t.q==3?SoftShadowQuality.High:t.q==2?SoftShadowQuality.Medium:SoftShadowQuality.Low;
                if(!InPalace() && (extra.softShadowQuality!=softness || extra.additionalLightsShadowResolutionTier!=Mathf.Clamp(t.q-1,0,2)))
                    throw new Exception("软阴影档位不符 "+l.name);
                shadow++;
            }
            if(l.type!=LightType.Directional)maxDistance=Mathf.Max(maxDistance,l.range);
            int id=InPalace()&&PalaceSource(l)?0:T.L.Where(l.transform.position);
            if(id<0 && l.name.StartsWith("R"))id=int.Parse(l.name.Substring(1,2))-1;
            if(id<0||id>=15)throw new Exception("未分配房间的灯 "+l.name);
            byRoom[id]++;
        }
        if(byRoom[t.room]<1||active==0)throw new Exception("未找到当前房间光源 "+string.Join(",",byRoom));
        if (t.q==3&&shadow==0)throw new Exception("极高档缺少投影点光 "+t.label);
        int casters=0;
        foreach(var r in T.temple.GetComponentsInChildren<Renderer>())if(r.shadowCastingMode!=ShadowCastingMode.Off)casters++;
        if(casters<150)throw new Exception("缺少投影体");
        var urp=(UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
        if((!t.fsr&&urp.renderScale!=1)||(t.fsr&&(urp.renderScale>.8f||urp.upscalingFilter!=UpscalingFilterSelection.FSR)))throw new Exception("渲染比例错误");
        var ao=T.rendererData.rendererFeatures.FirstOrDefault(f=>f&&f.name.Contains("AmbientOcclusion"));
        if(!ao || ao.isActive!=(t.q>0))throw new Exception("环境光遮蔽状态错误 "+t.label);
        var scaled=Shader.GetGlobalVector("_ScaledScreenParams");
        var water=S.WaterResolution;
        if(InPalace()?S.MirrorEdge<=0:S.MirrorEdge!=(32<<t.q))throw new Exception("反射分辨率不符");
        if((t.q>=2) && (t.room==1 || t.room==12 || t.room==13) && water.x<=0)
            throw new Exception("缺少水面反射 "+t.label);
        if(!InPalace() && (t.q==0)!=(shadow==0))throw new Exception("投影数量与画质不符 "+t.label);
        string row=FormattableString.Invariant($"{t.label},{Screen.width},{Screen.height},{active},{byRoom.Max()},{shadow},{maxDistance:F2},{casters},{urp.additionalLightsShadowmapResolution},{urp.renderScale:F2},{Time.frameCount-beginFrame},\"{cam.position:F3}\",{cam.eulerAngles.y:F2},{cam.eulerAngles.x:F2},{cam.eulerAngles.z:F2},{view.fieldOfView:F3},{byRoom[t.room]},{(torch.enabled?1:0)},{(S.Prefiltered?1:0)},{S.MirrorEdge},{water.x},{water.y},{(ao.isActive?1:0)},{(shadow==0?0:256<<(t.q-1))},{urp.shadowDistance:F0},{scaled.x:F0},{scaled.y:F0}");
        File.AppendAllText(Path.Combine(saveFolder,"measure.csv"),row+"\n");
        Debug.Log("STUDIO SHOT "+row);
    }
}
