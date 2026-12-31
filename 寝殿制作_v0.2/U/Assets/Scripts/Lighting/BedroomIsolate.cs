using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.Experimental.Rendering;

// Diagnostic player only. Material/texture assets are never written. Point masks
// apply for one submitted camera render AFTER the ordinary light scheduler ran.
public partial class LoopWalker
{
    bool TryBedroomIsolate()
    {
        if(Array.IndexOf(Environment.GetCommandLineArgs(),"-bedroomIsolate")<0)return false;
        string dir=Option("-bedroomIsolate"),set=Option("-isolateSet")??"all";
        if(string.IsNullOrWhiteSpace(dir)||dir.StartsWith("-",StringComparison.Ordinal)||
           Application.isEditor || SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null ||
           (set!="all" && set!="light" && set!="dirt"))
            throw new ArgumentException("-bedroomIsolate <new directory> [-isolateSet all|light|dirt] requires a GPU Player");
        dir=Path.GetFullPath(dir);
        Directory.CreateDirectory(dir);
        if(Directory.GetFileSystemEntries(dir).Length!=0)throw new IOException("Isolate directory not empty");
        touring=automated=true;
        hud=expanded=showDebug=showMarks=torch.enabled=false;
        Application.runInBackground=true;
        if(PalaceAssembly.Active){
            // The old four-bit masks address channels in legacy radiance volumes.
            // Modern R01 uses the same reversible diagnostics as -palaceProof.
            var rows=new List<string>();
            foreach(var hour in new[]{"day","night"})
            {
                if(set!="dirt")for(int mode=1;mode<=13;mode++){
                    string marker=mode==9?"hand":"";
                    rows.Add($"diag{mode:D2}_entry_{marker}{hour} 0 15.31 14.53 0 5 15.3414 71 13 0");
                    rows.Add($"diag{mode:D2}_beddoor_{marker}{hour} 0 4.4 14.858 0 15.31 15.14 71 13.93 0");
                }
                if(set!="light")foreach(var face in new[]{"front","back"})for(int dirt=0;dirt<=4;dirt++)
                    rows.Add($"{face}_dirt{dirt}_{hour} 0 15.31 14.53 0 5 15.3414 71 13 {dirt}");
            }
            File.WriteAllLines(Path.Combine(dir,"positions.tsv"),rows);
            StartCoroutine(EnvSession(PalaceFrames(dir)));
        } else StartCoroutine(EnvSession(BedroomIsolation(dir,set)));
        return true;
    }

    IEnumerator BedroomIsolation(string dir,string set)
    {
        string stop=Option("-r01Stop");
        for(var d=new DirectoryInfo(dir);d!=null && string.IsNullOrEmpty(stop);d=d.Parent)
            if(d.Name=="寝殿制作_v0.2" && d.Parent!=null)stop=Path.Combine(d.Parent.FullName,"环境暂停.flag");
        double begin=Time.realtimeSinceStartupAsDouble;
        void Guard()
        {
            if(!string.IsNullOrEmpty(stop)&&(File.Exists(stop)||Directory.Exists(stop)))
                throw new OperationCanceledException("Isolate stopped");
            if(Time.realtimeSinceStartupAsDouble-begin>300)throw new TimeoutException("Isolate time limit");
        }
        Guard();
        yield return null;
        StreamWriter Log(string name)=>new StreamWriter(new FileStream(Path.Combine(dir,name),
            FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false)){AutoFlush=true};
        using var csv=Log("isolate.csv");
        using var probes=Log("probe.csv");
        using var maps=Log("transport.csv");
        using var lights=Log("sources.csv");
        csv.WriteLine("file,series,step,view,pass,frame,hour,face,dirt,clock,eyeX,eyeY,eyeZ,aimX,aimY,aimZ,vfov,rawEV,profileEV,stackEV,saturation,pointMask,zeroChannels,apertureMuted,hand,ready,edge,ggx,probeLive,probeUpdate,quality,fsr");
        probes.WriteLine("series,step,frame,age,hour,face,dirt,hand,ready,edge,ggx,probeLive,probeUpdate,blendDistance");
        lights.WriteLine("file,bit,name,enabled,type,x,y,z,range,power,shadows");
        maps.WriteLine("binding,name,width,height,depth,format,nonzeroR,nonzeroG,nonzeroB,nonzeroA");
        var volume=UnityEngine.Object.FindAnyObjectByType<Volume>();
        if(!volume || !volume.profile.TryGet<ColorAdjustments>(out var grade) ||
           !grade.postExposure.overrideState)throw new InvalidOperationException("Missing active EV override");
        var probe=FindObjectsByType<ReflectionProbe>(FindObjectsInactive.Include).Single(p=>p.name=="当前房间反射");
        var all=FindObjectsByType<Light>(FindObjectsInactive.Include);
        string[] keys={"_YVault","_YBedroomBounce"};
        string[] channels={"keep","RG","GB","R"};
        var copies=new Texture3D[2,4];
        for(int i=0;i<2;i++)
            copies[i,0]=Shader.GetGlobalTexture(keys[i]) as Texture3D ?? throw new IOException("Missing "+keys[i]);
        // Bakes call Apply(false,true). Read their exact linear GPU bytes, including
        // alpha visibility. Failing readback never silently becomes a black volume.
        void Prepare(int index)
        {
            var src=copies[index,0];
            if(src.graphicsFormat!=GraphicsFormat.R8G8B8A8_UNorm || src.mipmapCount!=1 ||
               !SystemInfo.supportsAsyncGPUReadback)throw new IOException("Unsupported transport "+keys[index]);
            var read=AsyncGPUReadback.Request(src,0);
            read.WaitForCompletion();
            if(read.hasError)throw new IOException("Transport readback failed "+keys[index]);
            var raw=new Color32[src.width*src.height*src.depth];
            int written=0,r=0,g=0,b=0,a=0;
            for(int layer=0;layer<read.layerCount;layer++)
            {
                var data=read.GetData<Color32>(layer);
                for(int n=0;n<data.Length;n++)
                {
                    var c=data[n];
                    raw[written++]=c;
                    if(c.r!=0)r++;if(c.g!=0)g++;if(c.b!=0)b++;if(c.a!=0)a++;
                }
            }
            if(written!=raw.Length || r==0 || g==0 || b==0 || a==0)
                throw new IOException("Invalid transport data "+keys[index]);
            maps.WriteLine($"{keys[index]},{src.name},{src.width},{src.height},{src.depth},{src.graphicsFormat},{r},{g},{b},{a}");
            for(int j=1;j<4;j++)
            {
                Guard();
                var tex=new Texture3D(src.width,src.height,src.depth,src.graphicsFormat,TextureCreationFlags.None)
                    {name=src.name+"_mute"+channels[j],filterMode=src.filterMode,wrapMode=src.wrapMode};
                copies[index,j]=tex;
                var px=new Color32[raw.Length];
                for(int n=0;n<px.Length;n++)
                {
                    var c=raw[n];
                    if(j==1 || j==3)c.r=0;
                    if(j==1 || j==2)c.g=0;
                    if(j==2)c.b=0;
                    px[n]=c;
                }
                tex.SetPixels32(px);
                tex.Apply(false,true);
            }
        }
        const int width=1600,height=900;
        var target=new RenderTexture(width,height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB)
            {name="R01 isolation",antiAliasing=1,useMipMap=false};
        var request=new RenderPipeline.StandardRequest{destination=target};
        var previous=view.targetTexture;
        float priorClock=S.CaptureTime,priorEV=grade.postExposure.value;
        Texture2D photo=null;
        int count=0;
        string[] ids={"床帐主烛","床帐辅烛","起点灯龛","门牌灯芯"};
        var shell=BedroomViews(true);
        var details=EnvDetailViews(1);
        var anchors=EnvLayerViews(1);
        var metal=EnvViews(1).Single(p=>p.key=="Grille");
        var wall=shell.Where(p=>p.key=="WallW"||p.key=="WallNW"||p.key=="WallN"||
            p.key=="WallNE"||p.key=="WallE").ToList();
        if(wall.Count!=5)throw new IOException("Five legacy views required");
        int ProbeVersion()=>probe.customBakedTexture?(int)probe.customBakedTexture.updateCount:-1;
        try
        {
            if(set!="dirt"){Prepare(0);Prepare(1);}
            if(!target.Create())throw new IOException("Isolate target failed");
            photo=new Texture2D(width,height,TextureFormat.RGB24,false);
            view.targetTexture=target;
            view.aspect=(float)width/height;
            S.CaptureTime=4;
            // A sequence is a fresh lighting state. Keep the reflection camera on
            // the grille across the transition and through the first settled image.
            for(int sequence=0;sequence<39;sequence++)
            {
                bool light=sequence<3;
                if(light && set=="dirt" || !light && set=="light")continue;
                int combo=light?0:(sequence-3)/9;
                int step=light?sequence:(sequence-3)%9;
                bool night=light?sequence!=0:combo>=2;
                bool back=light?sequence!=0:(combo&1)!=0;
                bool hand=light && sequence==2;
                int dirt=light?(night?4:0):4-Math.Abs(4-step);
                string hour=night?"Night":"Dawn",face=back?"B":"A";
                string series=(light?"M6":"M7")+"_"+hour+"_"+face;
                Guard();
                torch.enabled=hand;
                FrameRoom(0,night,back,dirt,3,false);
                float rawEV=grade.postExposure.value;
                float fixedEV=night?.6f:.39f;
                if(!light)grade.postExposure.value=fixedEV;
                var marks=details.Single(p=>p.key==(back?"MarksEast":"MarksWest"));
                var views=new List<EnvView>();
                if(light)
                {
                    views.AddRange(wall);
                    views.Add(new EnvView("NorthHigh",V(0,4.7f,18.1f),V(0,1,17.6f),58));
                    views.Add(shell.Single(p=>p.key=="Threshold"));
                    views.Add(details.Single(p=>p.key=="StepsEast"));
                    views.Add(new EnvView("CabinetInside",T.Mir(V(-4.064f,10.9f,13.93f)),T.Mir(V(-5.75f,10.9f,14.07f)),58));
                    views.Add(metal);
                    views.Add(marks);
                    views.Add(anchors[0]);
                }
                else views.AddRange(new[]{metal,anchors[0],marks,anchors[1]});
                int start=Time.frameCount;
                double deadline=Time.realtimeSinceStartupAsDouble+35;
                foreach(var pose in views)
                {
                    TripodPose(pose.eye,pose.rotation,pose.fov);
                    int stable=0;
                    int need=pose.key==views[0].key?EnvStableFrames:3;
                    while(stable<need)
                    {
                        yield return null;
                        yield return painted;
                        Guard();
                        if(Time.realtimeSinceStartupAsDouble>deadline)throw new TimeoutException(series+" "+step);
                        int age=Time.frameCount-start;
                        stable=S.Ready?stable+1:0;
                        bool live=probe.isActiveAndEnabled;
                        probes.WriteLine(FormattableString.Invariant($"{series},{step},{Time.frameCount},{age},{hour},{face},{dirt},{hand},{S.Ready},{S.MirrorEdge},{S.Prefiltered},{live},{ProbeVersion()},{probe.blendDistance:R}"));
                        bool early=!light && step>0 && pose.key==metal.key && (age==1||age==28);
                        if(stable<need && !early)continue;
                        if(!S.HasTransfer || S.Room!=0 || S.Back!=back || T.back!=back || S.Night!=night ||
                           S.Dirt!=dirt || S.Quality!=3 || S.FSR || torch.enabled!=hand ||
                           Mathf.Abs(Shader.GetGlobalFloat("_YClock")-4)>.0001f ||
                           (cam.position-pose.eye).sqrMagnitude>.000001f || Quaternion.Angle(cam.rotation,pose.rotation)>.1f ||
                           view.pixelWidth!=width || view.pixelHeight!=height ||
                           (!early && (!live || !S.Prefiltered || S.MirrorEdge!=256)))
                            throw new InvalidOperationException("Isolate state mismatch "+series+" "+pose.key);
                        var active=all.Where(l=>l.isActiveAndEnabled && l.intensity>0).ToArray();
                        if(!active.All(ValidSource) || active.Contains(torch)!=hand)
                            throw new InvalidOperationException("Invalid legacy light state");
                        var points=ids.Select(id=>active.Single(l=>l.name=="R01_灯_"+id)).ToArray();
                        void Shot(string pass,int bits=15,int cut=0)
                        {
                            Guard();
                            var sky=Shader.GetGlobalVector("_YAperture");
                            try
                            {
                                for(int i=0;i<4;i++)points[i].enabled=(bits&(1<<i))!=0;
                                for(int i=0;i<2;i++)Shader.SetGlobalTexture(keys[i],copies[i,cut]);
                                if(cut==2)Shader.SetGlobalVector("_YAperture",Vector4.zero);
                                string file=$"{count:000}_{series}_s{step}_D{dirt}_{pose.key}_{pass}.jpg";
                                RenderPipeline.SubmitRenderRequest(view,request);
                                var stack=VolumeManager.instance.stack.GetComponent<ColorAdjustments>();
                                float applied=stack.postExposure.value,ev=grade.postExposure.value;
                                if(Mathf.Abs(applied-ev)>.0001f || (!light && pass!="Natural" && Mathf.Abs(ev-fixedEV)>.0001f))
                                    throw new InvalidOperationException("Exposure not applied "+file);
                                EnvWriteFrame(target,photo,Path.Combine(dir,file));
                                Vector3 e=cam.position,t=pose.target;
                                csv.WriteLine(FormattableString.Invariant($"{file},{series},{step},{pose.key},{pass},{Time.frameCount},{hour},{face},{dirt},4,{e.x:R},{e.y:R},{e.z:R},{t.x:R},{t.y:R},{t.z:R},{view.fieldOfView:R},{rawEV:R},{ev:R},{applied:R},{grade.saturation.value:R},{bits},{channels[cut]},{cut==2},{hand},{S.Ready},{S.MirrorEdge},{S.Prefiltered},{live},{ProbeVersion()},{S.Quality},{S.FSR}"));
                                for(int j=0;j<=4;j++)
                                {
                                    var l=j<4?points[j]:torch;
                                    Vector3 v=l.transform.position;
                                    lights.WriteLine(FormattableString.Invariant($"{file},{1<<j},{l.name},{l.isActiveAndEnabled},{l.type},{v.x:R},{v.y:R},{v.z:R},{l.range:R},{l.intensity:R},{l.shadows}"));
                                }
                                count++;
                            }
                            finally
                            {
                                for(int i=0;i<4;i++)points[i].enabled=true;
                                for(int i=0;i<2;i++)Shader.SetGlobalTexture(keys[i],copies[i,0]);
                                Shader.SetGlobalVector("_YAperture",sky);
                            }
                        }
                        if(early){Shot(age==1?"First":"Blend");continue;}
                        if(light)
                        {
                            Shot(hand?"Hand":"All");
                            if(hand)continue;
                            Shot("NoPoints",0);
                            for(int j=0;j<4;j++)Shot("Point"+j,1<<j);
                            Shot("NoRG",15,1);
                            Shot("NoSkyGB",15,2);
                            Shot("NoPointsR",0,3);
                            Shot("NoPointsRG",0,1);
                        }
                        else
                        {
                            Shot("Locked");
                            grade.postExposure.value=rawEV;
                            Shot("Natural");
                            grade.postExposure.value=fixedEV;
                        }
                    }
                }
                grade.postExposure.value=rawEV;
            }
        }
        finally
        {
            grade.postExposure.value=priorEV;
            S.CaptureTime=priorClock;
            view.targetTexture=previous;
            view.ResetAspect();
            target.Release();
            Destroy(target);
            if(photo)Destroy(photo);
            for(int i=0;i<2;i++)for(int j=1;j<4;j++)if(copies[i,j])Destroy(copies[i,j]);
        }
        int expected=(set=="dirt"?0:252)+(set=="light"?0:352);
        Debug.Log($"R01_ISOLATE set={set} frames={count} expected={expected}");
        if(count!=expected)throw new InvalidOperationException("Incomplete isolation series");
    }
}
