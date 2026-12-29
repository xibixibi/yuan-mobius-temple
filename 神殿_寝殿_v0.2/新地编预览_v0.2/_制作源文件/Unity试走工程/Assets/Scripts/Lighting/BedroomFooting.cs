using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

// Opt-in Q06/Q07 review. The player has no visible feet. Only the camera child
// moves to the observation pose; do not use TripodPose, which moves the parent.
public partial class LoopWalker
{
    bool TryBedroomFooting()
    {
        if(Array.IndexOf(Environment.GetCommandLineArgs(),"-bedroomFooting")<0)return false;
        string dir=Option("-bedroomFooting");
        if(string.IsNullOrWhiteSpace(dir)||dir.StartsWith("-",StringComparison.Ordinal))
            throw new ArgumentException("-bedroomFooting requires an output directory");
        if(Application.isEditor || SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null ||
           cam==transform || cam!=view.transform || !cam.IsChildOf(transform))
            throw new InvalidOperationException("Footing needs Player GPU and a child camera");
        Directory.CreateDirectory(dir);
        if(Directory.GetFiles(dir,"*.jpg").Length!=0)throw new IOException("Use a fresh footing directory");
        touring=automated=true;
        hud=expanded=showDebug=showMarks=torch.enabled=false;
        Application.runInBackground=true;
        StartCoroutine(EnvSession(BedroomFootingRun(dir)));
        return true;
    }

    IEnumerator BedroomFootingRun(string dir)
    {
        yield return null;
        const float dt=1f/60f;
        const int w=960,h=540;
        string[] routesQA={"Q06_direct","Q06_via","Q07_walk","Q07_fast","Q07_wardrobe"};
        float[] bands={3.10f,3.32f,3.48f,3.57f,3.72f,3.88f,4.03f,4.30f};
        float Gap(Vector3 p,Vector3 q)=>new Vector2(p.x-q.x,p.z-q.z).magnitude;
        string Clean(string v)=>(v??"").Replace(',','，').Replace('"',' ').Replace('\r',' ').Replace('\n',' ');
        // First solid under a probe, not a material classifier or a foot contact.
        string Probe(Vector3 foot)
        {
            if(!Physics.Raycast(foot+Vector3.up*.45f,Vector3.down,out var r,1.1f,~4,QueryTriggerInteraction.Ignore))
                return ",,";
            return FormattableString.Invariant($"{Clean(r.collider.name)},{r.point.y:R},{r.normal.y:R}");
        }
        StreamWriter Log(string file)=>new StreamWriter(new FileStream(Path.Combine(dir,file),
            FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        using var ticks=Log("footing_ticks.csv");
        using var summary=Log("footing.csv");
        summary.AutoFlush=true;
        ticks.WriteLine("face,route,node,direction,phase,tick,step,frame,dt,speed,x,s,y,dy,grounded,crouch,height,radius,flags,hit,gap,center,centerY,centerNormalY,minus,minusY,minusNormalY,plus,plusY,plusNormalY,observer,eyeX,eyeS,eyeY,qx,qy,qz,qw,vfov,baseU,baseV,file");
        summary.WriteLine("face,route,node,direction,pass,moves,airMoves,x,s,y,targetX,targetS,targetY,gap,grounded,frames");
        int errors=0,shots=0;
        long bytes=0;
        RenderTexture previous=view.targetTexture;
        Vector3 local=cam.localPosition;
        Quaternion rot=cam.localRotation;
        float fov=view.fieldOfView;
        var target=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB)
            {name="R01 Footing",useMipMap=false,antiAliasing=1};
        var request=new RenderPipeline.StandardRequest{destination=target};
        Texture2D photo=null;
        try
        {
            if(!target.Create())throw new IOException("Footing RT creation failed");
            photo=new Texture2D(w,h,TextureFormat.RGB24,false);
            view.targetTexture=target;
            view.aspect=(float)w/h;
            for(int side=0;side<2;side++)
            {
                bool back=side==1;
                string face=back?"B":"A";
                if(T.back!=back)T.Flip();
                T.SetRoom(0);
                S.Set(0,true,0,3,false);
                Physics.SyncTransforms();
                int stable=0;
                double timeout=Time.realtimeSinceStartupAsDouble+40;
                while(stable<EnvStableFrames)
                {
                    yield return null;
                    if(Time.realtimeSinceStartupAsDouble>timeout)throw new TimeoutException("Footing lighting");
                    stable=S.Ready?stable+1:0;
                }
                for(int route=0;route<routesQA.Length;route++)
                {
                    string key=routesQA[route];
                    bool care=route<2,via=route==1,ward=route==4;
                    float speed=ward?1.5f:route==3?4.2f:2.6f;
                    string observer=care?"lookDown":ward?"lowWard":"lowStep";
                    // Replay BedroomProof's full bed_west lead-in. Do not round the
                    // actual junction to the design point when stepping backwards.
                    Vector3 joint=V(-2.05f,9.62f,13),mid=V(-3.57f,9.43f,13),end=V(-4.4f,9.07f,13);
                    Vector3[] path=care
                        ? new[]{V(-1.6f,4.18f,13.31f),V(-1.6f,7,13),V(-2.1f,8.55f,13),joint,end,joint}
                        : ward?new[]{V(-4.1f,10.9f,13),V(-5.69f,10.9f,13.207f),V(-4.1f,10.9f,13)}
                        : new[]{V(1.6f,4.25f,13.31f),V(1.6f,7,13)};
                    if(via)path=new[]{path[0],path[1],path[2],joint,mid,end,mid,joint};
                    for(int j=0;j<path.Length;j++)path[j]=T.Mir(path[j]);
                    crouch=ward;
                    Place(path[0],0);
                    int sequence=0,turn=via?5:care?4:1;
                    for(int node=0;node<path.Length;node++)
                    {
                        bool retreat=node>turn;
                        string direction=node==0?"spawn":care&&node<4?"lead":retreat?"out":"in";
                        Vector3 goal=path[node];
                        float epsilon=via&&(node==4||node==6)?.005f:.045f;
                        int moves=0,air=0,rest=0,frames=0;
                        int settle=node==0?35:16;
                        while(rest<settle)
                        {
                            Vector3 before=transform.position;
                            Vector3 delta=goal-before;
                            delta.y=0;
                            bool moving=node>0 && rest==0 && moves<220 && delta.magnitude>=epsilon;
                            crouch=ward;
                            Size();
                            hit="";
                            Step(moving?Vector3.ClampMagnitude(delta/dt,speed):Vector3.zero,dt);
                            int frame=Time.frameCount;
                            Vector3 p=transform.position;
                            sequence++;
                            if(moving){moves++;if(!cc.isGrounded)air++;}else rest++;
                            if(!cc.enabled || fly || crouch!=ward || T.back!=back)
                                throw new InvalidOperationException("Footing controller or face changed");
                            float x=Mathf.Abs(p.x);
                            bool capture=false;
                            if(moving && care && node>=4)
                            {
                                float prior=Mathf.Abs(before.x);
                                foreach(float band in bands)
                                    if(retreat?prior>band && x<=band:prior<band && x>=band)capture=true;
                                if(!via && node==4 && moves==36)capture=true;
                            }
                            if(moving && !care)
                                capture=ward?x>=5.18f && x<=5.51f:-p.z>=6.14f && -p.z<=6.88f;
                            // The child camera alone is repositioned. Q06 is at standing
                            // eye height looking down; fixed low views preserve world Y.
                            Vector3 eye=care?p+Vector3.up*1.5f:T.Mir(ward?V(-4.35f,11.73f,13.36f):V(2.64f,6.60f,13.47f));
                            Vector3 aim=care?p+T.Mir(new Vector3(-.16f,0,.04f)):
                                T.Mir(ward?V(-5.32f,10.9f,13.16f):V(1.6f,6.48f,13.16f));
                            Quaternion rotation=Quaternion.LookRotation(aim-eye,Vector3.up);
                            cam.SetPositionAndRotation(eye,rotation);
                            view.fieldOfView=care?46:42;
                            Vector3 uv=view.WorldToViewportPoint(p);
                            string file="";
                            if(capture)
                            {
                                if(frames>=24 || shots>=208 || bytes>=96L*1024*1024)
                                    throw new IOException("Footing evidence limit reached");
                                file=$"{key}_{face}_{direction}_n{node:00}_t{moves:000}_f{frame:000000}.jpg";
                                yield return painted;
                                if(Application.isBatchMode)RenderPipeline.SubmitRenderRequest(view,request);
                                if(frame!=Time.frameCount || (p-transform.position).sqrMagnitude>1e-8f ||
                                   (cam.position-eye).sqrMagnitude>1e-8f || Quaternion.Angle(cam.rotation,rotation)>.1f ||
                                   view.targetTexture!=target || view.pixelWidth!=w || view.pixelHeight!=h ||
                                   !S.Ready || !S.HasTransfer || S.Room!=0 || S.Back!=back || !S.Night ||
                                   S.Dirt!=0 || S.Quality!=3 || S.FSR || torch.enabled)
                                    throw new InvalidOperationException("Footing sync/state mismatch "+file);
                                string full=Path.Combine(dir,file);
                                EnvWriteFrame(target,photo,full);
                                bytes+=new FileInfo(full).Length;
                                frames++;shots++;
                            }
                            Vector3 axis=care?new Vector3(.04f,0,.16f).normalized:ward?Vector3.left:Vector3.back;
                            Vector3 offset=T.Mir(axis)*.20f;
                            string phase=moving?"move":"settle";
                            int tick=moving?moves:rest;
                            ticks.WriteLine(FormattableString.Invariant($"{face},{key},{node},{direction},{phase},{tick},{sequence},{frame},{dt:R},{(moving?speed:0):R},{p.x:R},{-p.z:R},{p.y:R},{p.y-before.y:R},{cc.isGrounded},{crouch},{cc.height:R},{cc.radius:R},{(int)cc.collisionFlags},{Clean(hit)},{Gap(p,goal):R},{Probe(p)},{Probe(p-offset)},{Probe(p+offset)},{observer},{eye.x:R},{-eye.z:R},{eye.y:R},{rotation.x:R},{rotation.y:R},{rotation.z:R},{rotation.w:R},{view.fieldOfView:R},{uv.x:R},{uv.y:R},{file}"));
                            yield return null;
                        }
                        Vector3 actual=transform.position;
                        if(care&&node==3)path[path.Length-1]=actual;
                        bool needsFrames=care?node>=4:node>0;
                        bool ok=cc.isGrounded && Gap(actual,goal)<=.105f && Mathf.Abs(actual.y-goal.y)<.18f &&
                            (!needsFrames||frames>0) && T.L.Where(actual+Vector3.up*.52f)==0;
                        ticks.Flush();
                        summary.WriteLine(FormattableString.Invariant($"{face},{key},{node},{direction},{(ok?1:0)},{moves},{air},{actual.x:R},{-actual.z:R},{actual.y:R},{goal.x:R},{-goal.z:R},{goal.y:R},{Gap(actual,goal):R},{cc.isGrounded},{frames}"));
                        if(!ok){errors++;break;}
                    }
                }
            }
        }
        finally
        {
            view.targetTexture=previous;
            view.ResetAspect();
            view.fieldOfView=fov;
            cam.SetLocalPositionAndRotation(local,rot);
            target.Release();
            Destroy(target);
            if(photo)Destroy(photo);
        }
        Debug.Log($"R01_FOOTING routes=10 errors={errors} frames={shots} jpgBytes={bytes}");
        if(errors!=0)throw new InvalidOperationException("Footing route failed; see footing.csv");
    }
}
