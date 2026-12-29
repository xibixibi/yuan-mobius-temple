using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

// Explicit player QA only. Marks are geometric probes, not gameplay triggers.
public partial class LoopWalker
{
    bool TryBedroomAccess()
    {
        if(Array.IndexOf(Environment.GetCommandLineArgs(),"-bedroomAccess")<0)return false;
        string dir=Option("-bedroomAccess");
        if(string.IsNullOrWhiteSpace(dir)||dir.StartsWith("-",StringComparison.Ordinal))
            throw new ArgumentException("-bedroomAccess requires an output directory");
        string mode=Option("-bedroomAccessFrames");
        if(mode==null && Array.IndexOf(Environment.GetCommandLineArgs(),"-bedroomAccessFrames")>=0 ||
           mode!=null && mode!="0" && mode!="1")
            throw new ArgumentException("-bedroomAccessFrames requires 0 or 1");
        if(mode!="0" && SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null)
            throw new InvalidOperationException("Access photos need a GPU; use -bedroomAccessFrames 0 for trace only");
        Directory.CreateDirectory(dir);
        touring=automated=true;
        hud=expanded=showDebug=showMarks=torch.enabled=false;
        Application.runInBackground=true;
        StartCoroutine(EnvSession(BedroomAccessRoutes(dir)));
        return true;
    }

    IEnumerator BedroomAccessRoutes(string dir)
    {
        yield return null;
        StreamWriter OpenAccess(string name) => new StreamWriter(new FileStream(
            Path.Combine(dir,name),FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        using var trace=OpenAccess("access_ticks.csv");
        using var report=OpenAccess("access.csv");
        report.AutoFlush=true;
        trace.WriteLine("face,id,phase,tick,frame,dt,x,s,y,grounded,crouch,capsule,eyeY,eyeAboveFeet,targetX,targetS,nodeGap,markGap,markAboveFeet,fromStart,deltaY,flags,hit");
        report.WriteLine("face,id,phase,pass,tick,x,s,y,grounded,crouch,eyeY,nodeGap,markGap,markAboveFeet,fromStart,minY,maxY,maxAbsDY,airTicks,lastHit");
        const float dt=.02f; // SiteAudit physics step, exactly one Move per rendered frame.
        float Gap(Vector3 a,Vector3 b)=>new Vector2(a.x-b.x,a.z-b.z).magnitude;
        string Clean(string value)=>(value??"").Replace(',','，').Replace('\r',' ').Replace('\n',' ').Replace('"',' ');
        bool capture=Option("-bedroomAccessFrames")!="0";
        using var photos=capture?OpenAccess("access_frames.csv"):null;
        const int width=960,height=540;
        RenderTexture previous=view.targetTexture,screen=null;
        Texture2D pixels=null;
        Quaternion originalLook=cam.localRotation;
        var request=new RenderPipeline.StandardRequest();
        int errors=0,photoErrors=0,photoCount=0;
        try
        {
            if(capture)
            {
                photos.AutoFlush=true;
                photos.WriteLine("face,id,phase,tick,frame,seconds,moving,crouch,grounded,eyeX,eyeY,eyeZ,qx,qy,qz,qw,vfov,width,height,file,status");
                screen=new RenderTexture(width,height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB)
                    {name="R01 Access",useMipMap=false,antiAliasing=1};
                if(!screen.Create())throw new IOException("Access RT creation failed");
                pixels=new Texture2D(width,height,TextureFormat.RGB24,false);
                view.targetTexture=screen;
                view.aspect=(float)width/height;
                request.destination=screen;
                // Keep the original Place yaw, strafing onto the stool and backing out.
                // Eye and capsule use the same WalkingStep as ordinary input.
                cam.localRotation=Quaternion.Euler(10,0,0);
            }
            for(int side=0;side<2;side++)
            {
                if(T.back!=(side==1))T.Flip();
                T.SetRoom(0);
                S.Set(0,true,0,3,false);
                Physics.SyncTransforms();
                int stable=0;
                double deadline=Time.realtimeSinceStartupAsDouble+40;
                while(stable<EnvStableFrames)
                {
                    yield return null;
                    if(Time.realtimeSinceStartupAsDouble>deadline)throw new TimeoutException("Access face not ready");
                    stable=S.Ready && S.Room==0 && S.Back==(side==1) && T.back==S.Back &&
                        S.Night && S.Dirt==0 && S.Quality==3 && !S.FSR && !torch.enabled ? stable+1:0;
                }
                string face=T.back?"B":"A";
                for(int id=51;id<=52;id++)
                {
                    bool bed=id==51;
                    var mark=T.L.marks.Length>=id?T.L.marks[id-1]:null;
                    if(mark==null || mark.kind!="藏点" || T.L.Where(T.Mir(mark.P))!=0 ||
                        !(mark.label??"").Contains(bed?"床":"柜"))
                    {
                        report.WriteLine($"{face},{id},invalid_mark,0,0,,,,,,,,,,,,,,,");
                        errors++;
                        continue;
                    }
                    Vector3 q=T.Mir(mark.P);
                    // Reach the upper landing clear of the footstool first. The stool
                    // and mattress each rise .32 m; neither is a spawn position.
                    var nodes=bed
                        ? new[]{V(1.6f,7,13),V(1.04f,5.99f,13.31f),V(0,5.96f,13.63f),mark.P}
                        : new[]{V(-.31f,11.15f,13),V(-2.26f,10.9f,13),V(-4.1f,10.9f,13),mark.P};
                    Vector3 origin=T.Mir(nodes[0]);
                    Place(origin,bed?0:(T.back?90:-90));
                    int ticks=0,air=0;
                    float minY=transform.position.y,maxY=minY,peak=0;
                    string lastHit="";
                    bool ok=true;
                    // Fold the same path back onto itself, including the stool on exit.
                    for(int leg=0;leg<=6;leg++)
                    {
                        int index=leg<=3?leg:6-leg;
                        Vector3 target=T.Mir(nodes[index]);
                        bool hide=leg==3;
                        bool low=bed ? leg>=2 && leg<=4 : hide;
                        string phase=leg==0?"spawn":hide?"arrive":leg==6?"exit":
                            (leg<3?"in_":"out_")+(bed?(index==1?"landing":"stool"):(index==1?"ring":"door"));
                        int idle=0,stuck=0;
                        float best=Gap(transform.position,target);
                        int settle=leg==0?24:16;
                        for(int attempt=0;attempt<220;attempt++)
                        {
                            Vector3 before=transform.position;
                            Vector3 d=target-before;
                            d.y=0;
                            bool moving=leg!=0 && d.magnitude>=(hide?.060f:.035f) && stuck<20;
                            crouch=low;
                            Size();
                            hit="";
                            WalkingStep(moving?Vector3.ClampMagnitude(d/dt,crouch?1.5f:2.6f):Vector3.zero,dt);
                            ticks++;
                            Vector3 p=transform.position;
                            float dy=p.y-before.y;
                            minY=Mathf.Min(minY,p.y);
                            maxY=Mathf.Max(maxY,p.y);
                            peak=Mathf.Max(peak,Mathf.Abs(dy));
                            if(!cc.isGrounded)air++;
                            if(!string.IsNullOrEmpty(hit))lastHit=Clean(hit);
                            float gap=Gap(p,target);
                            if(moving)
                            {
                                idle=0;
                                if(gap<best-.01f){best=gap;stuck=0;}else stuck++;
                            }
                            else idle++;
                            trace.WriteLine(FormattableString.Invariant($"{face},{id},{phase},{ticks},{Time.frameCount},{dt:R},{p.x:R},{-p.z:R},{p.y:R},{cc.isGrounded},{crouch},{cc.height:R},{cam.position.y:R},{cam.position.y-p.y:R},{target.x:R},{-target.z:R},{gap:R},{Gap(p,q):R},{q.y-p.y:R},{Gap(p,origin):R},{dy:R},{(int)cc.collisionFlags},{Clean(hit)}"));
                            ok &= cc.enabled && !fly && T.back==(side==1) && T.L.Where(p+Vector3.up*.52f)==0;
                            // Sample the same Move at frame end, then resume on the next Update.
                            if(capture && (ticks%4==0 || idle>=settle || !ok || attempt==219))
                            {
                                int frame=Time.frameCount;
                                Vector3 eye=cam.position;
                                Quaternion look=cam.rotation;
                                string file=$"access_{face}_{id}_{phase}_t{ticks:0000}_f{frame:000000}.jpg";
                                yield return painted;
                                string status="ok";
                                try
                                {
                                    if(Application.isBatchMode)RenderPipeline.SubmitRenderRequest(view,request);
                                    if(frame!=Time.frameCount || (p-transform.position).sqrMagnitude>1e-8f ||
                                       (cam.position-eye).sqrMagnitude>1e-8f || Quaternion.Angle(cam.rotation,look)>.1f ||
                                       view.targetTexture!=screen || view.pixelWidth!=width || view.pixelHeight!=height ||
                                       !S.Ready || !S.HasTransfer || S.Back!=(side==1) || S.Room!=0 ||
                                       !S.Night || S.Dirt!=0 || S.Quality!=3 || S.FSR || torch.enabled)
                                        throw new IOException("Access frame state mismatch");
                                    EnvWriteFrame(screen,pixels,Path.Combine(dir,file));
                                    photoCount++;
                                }
                                catch(IOException e)
                                {
                                    // A black/occluded frame must not suppress the other routes.
                                    status="failed";
                                    photoErrors++;
                                    Debug.LogWarning("ACCESS PHOTO "+file+" "+e.Message);
                                }
                                photos.WriteLine(FormattableString.Invariant($"{face},{id},{phase},{ticks},{frame},{ticks*dt:R},{moving},{crouch},{cc.isGrounded},{eye.x:R},{eye.y:R},{eye.z:R},{look.x:R},{look.y:R},{look.z:R},{look.w:R},{view.fieldOfView:R},{width},{height},{file},{status}"));
                            }
                            yield return null;
                            if(!ok || idle>=settle)break;
                        }
                        Vector3 end=transform.position;
                        float above=q.y-end.y;
                        ok &= idle>=settle && cc.isGrounded && crouch==low &&
                            Mathf.Abs(cc.height-(low?1.02f:1.62f))<.001f;
                        // Identical hiding bounds to SiteAudit. Other nodes use BedroomProof tolerances.
                        ok &= hide ? Gap(end,q)<=.20f && above>=.12f && above<=1.42f
                                   : Gap(end,target)<=.105f && Mathf.Abs(end.y-target.y)<.18f;
                        trace.Flush();
                        report.WriteLine(FormattableString.Invariant($"{face},{id},{phase},{(ok?1:0)},{ticks},{end.x:R},{-end.z:R},{end.y:R},{cc.isGrounded},{crouch},{cam.position.y:R},{Gap(end,target):R},{Gap(end,q):R},{above:R},{Gap(end,origin):R},{minY:R},{maxY:R},{peak:R},{air},{lastHit}"));
                        if(!ok){errors++;break;}
                    }
                }
            }
        }
        finally
        {
            if(capture)
            {
                view.targetTexture=previous;
                view.ResetAspect();
                cam.localRotation=originalLook;
                if(screen){screen.Release();Destroy(screen);}
                if(pixels)Destroy(pixels);
            }
        }
        if(capture)Debug.Log($"R01_ACCESS_PHOTOS frames={photoCount} failed={photoErrors}");
        Debug.Log($"R01_ACCESS routes=4 errors={errors}");
        if(errors!=0)throw new InvalidOperationException($"R01_ACCESS {errors} failed; see access.csv and access_ticks.csv");
        if(photoErrors!=0)throw new InvalidOperationException("Access photo failures; see access_frames.csv");
    }
}
