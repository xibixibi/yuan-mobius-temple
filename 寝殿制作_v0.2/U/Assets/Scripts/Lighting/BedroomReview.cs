using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Stand is the grounded walk camera. Other views are explicitly optical studies.
public partial class LoopWalker
{
    bool TryBedroomReview()
    {
        if(Array.IndexOf(Environment.GetCommandLineArgs(),"-bedroomReview")<0)return false;
        string dir=Option("-bedroomReview");
        if(string.IsNullOrWhiteSpace(dir)||dir.StartsWith("-",StringComparison.Ordinal))
            throw new ArgumentException("-bedroomReview requires a new directory");
        if(Application.isEditor || SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null)
            throw new InvalidOperationException("Review requires a GPU Player");
        Directory.CreateDirectory(dir);
        if(Directory.GetFiles(dir,"*.jpg").Length!=0)throw new IOException("Use a fresh review directory");
        touring=automated=true;
        hud=expanded=showDebug=showMarks=torch.enabled=false;
        Application.runInBackground=true;
        StartCoroutine(EnvSession(BedroomReviewRun(dir)));
        return true;
    }

    IEnumerator BedroomReviewRun(string dir)
    {
        yield return null;
        const int w=2560,h=1600;
        using var log=new StreamWriter(new FileStream(Path.Combine(dir,"review.csv"),FileMode.CreateNew,
            FileAccess.Write,FileShare.Read),new UTF8Encoding(false)){AutoFlush=true};
        log.WriteLine("file,mode,view,frame,hour,face,dirt,clock,quality,fsr,probe,exposure,eyeX,eyeY,eyeZ,aimX,aimY,aimZ,distance,vfov,forcedLod,groups,grounded,footX,footY,footZ,capsule,eyeHeight,support");
        var anchors=EnvLayerViews(1);
        var groups=T.temple.GetComponentsInChildren<LODGroup>(true).Where(g=>
            g.name=="R01_S_ClusteredPiersAndLeafCapitals" || g.name=="R01_S_OpenPlinthAndBases").ToArray();
        var volume=UnityEngine.Object.FindAnyObjectByType<Volume>();
        if(!volume || !volume.profile.TryGet<ColorAdjustments>(out var grade))
            throw new InvalidOperationException("Review needs the studio exposure profile");
        var screen=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB)
            {name="BedroomReview",useMipMap=false,antiAliasing=1};
        var request=new RenderPipeline.StandardRequest{destination=screen};
        var old=view.targetTexture;
        float oldClock=S.CaptureTime,oldFov=view.fieldOfView;
        Vector3 local=cam.localPosition;
        Quaternion look=cam.localRotation;
        Texture2D photo=null;
        int saved=0;
        try
        {
            if(!screen.Create())throw new IOException("Review RT creation failed");
            photo=new Texture2D(w,h,TextureFormat.RGB24,false);
            view.targetTexture=screen;
            view.aspect=(float)w/h;
            T.SetRoom(0);
            crouch=false;
            Place(V(0,15.11f,13),0);
            Size();
            for(int k=0;k<171;k++)
            {
                // 20 standing, 2x52 at 24 Hz, 40 wood distances, 1 reverse and 2x3 pier LOD pairs.
                bool stand=k<20,pulse=k>=20&&k<124,wood=k>=124&&k<164;
                bool night=k>=10,back=stand?k%10>=5:wood;
                int dirt=stand?k%5:k<164?4:3;
                float clock=pulse?3.375f+((k-20)%52)/24f:4f;
                S.CaptureTime=clock;
                if(T.back!=back)T.Flip();
                S.Set(0,night,dirt,3,false);
                int lod=-1;
                EnvView pose;
                if(stand)
                {
                    Physics.SyncTransforms();
                    for(int n=0;n<(k==0?30:3);n++){Size();Step(Vector3.zero,1f/60f);yield return null;}
                    Vector3 feet=transform.position;
                    if(!cc.enabled || fly || crouch || !cc.isGrounded || T.L.Where(feet)!=0 ||
                       Mathf.Abs(cc.height-1.62f)>.001f || Mathf.Abs(feet.x)>.005f ||
                       Mathf.Abs(feet.z+15.11f)>.005f || Mathf.Abs(feet.y-13)>.12f)
                        throw new InvalidOperationException("Door stance invalid "+feet);
                    pose=new EnvView("Stand",feet+Vector3.up*(cc.height-.12f),new Vector3(0,15.7f,-4.75f),66);
                }
                else if(pulse)pose=anchors[(k-20)/52];
                else if(wood)
                {
                    var a=anchors[0];
                    float range=5.2f-(k-124)*.1f;
                    pose=new EnvView("Wood",a.target+(a.eye-a.target).normalized*range,a.target,a.fov);
                }
                else if(k==164)pose=new EnvView("Reverse",V(.12f,14.53f,14.35f),anchors[0].target,66);
                else
                {
                    if(groups.Length!=2 || groups.Any(g=>g.lodCount<2))
                        throw new InvalidOperationException("Pier support LOD groups missing");
                    lod=(k-165)%3==1?1:0;
                    foreach(var g in groups)g.ForceLOD(lod);
                    bool left=k<168;
                    pose=new EnvView(left?"ObliqueL":"ObliqueR",
                        left?V(1.91f,2.58f,13.97f):V(3.07f,2.93f,13.88f),
                        new Vector3(2.744f,13.719f,-1.851f),36);
                }
                cam.SetPositionAndRotation(pose.eye,pose.rotation);
                view.fieldOfView=pose.fov;
                int stable=0;
                double until=Time.realtimeSinceStartupAsDouble+40;
                int wait=stand || k==20 || k==72 || k==124 || k>=164 ? EnvStableFrames:1;
                do
                {
                    yield return null;
                    if(Time.realtimeSinceStartupAsDouble>until)throw new TimeoutException("Review "+k);
                    stable=S.Ready?stable+1:0;
                }while(stable<wait);
                yield return painted;
                if(Application.isBatchMode)RenderPipeline.SubmitRenderRequest(view,request);
                float actual=Shader.GetGlobalFloat("_YClock"),ev=grade.postExposure.value;
                if(!S.Ready || !S.HasTransfer || S.Room!=0 || S.Back!=back || T.back!=back ||
                   S.Night!=night || S.Dirt!=dirt || S.Quality!=3 || S.FSR || torch.enabled ||
                   (InPalace()?S.MirrorEdge<=0:S.MirrorEdge!=256) || Mathf.Abs(actual-clock)>.00001f ||
                   (wood && Mathf.Abs(ev-.548f)>.0001f) || (cam.position-pose.eye).sqrMagnitude>1e-6f ||
                   Quaternion.Angle(cam.rotation,pose.rotation)>.1f || view.pixelWidth!=w || view.pixelHeight!=h ||
                   view.targetTexture!=screen || Mathf.Abs(view.fieldOfView-pose.fov)>.001f)
                    throw new InvalidOperationException("Review state mismatch "+k);
                string face=back?"B":"A",hour=night?"Night":"Dawn";
                string file=$"R01_{k:000}_{pose.key}_{hour}_{face}_D{dirt}.jpg";
                var p=cam.position;
                var aPoint=pose.target;
                string stance=",,,,,,";
                if(stand)
                {
                    Vector3 f=transform.position;
                    string support=Physics.Raycast(f+Vector3.up*.2f,Vector3.down,out var hitFloor,.5f,~4,
                        QueryTriggerInteraction.Ignore)?hitFloor.collider.name.Replace(',',' '):"no_hit";
                    stance=FormattableString.Invariant($"{cc.isGrounded},{f.x:R},{f.y:R},{f.z:R},{cc.height:R},{p.y-f.y:R},{support}");
                }
                EnvWriteFrame(screen,photo,Path.Combine(dir,file));
                string mode=stand?"standing":"observer";
                log.WriteLine(FormattableString.Invariant($"{file},{mode},{pose.key},{Time.frameCount},{hour},{face},{dirt},{actual:R},{S.Quality},{S.FSR},{S.MirrorEdge},{ev:R},{p.x:R},{p.y:R},{p.z:R},{aPoint.x:R},{aPoint.y:R},{aPoint.z:R},{Vector3.Distance(p,aPoint):R},{view.fieldOfView:R},{lod},{groups.Length},{stance}"));
                saved++;
            }
        }
        finally
        {
            foreach(var g in groups)if(g)g.ForceLOD(-1);
            S.CaptureTime=oldClock;
            cam.SetLocalPositionAndRotation(local,look);
            view.fieldOfView=oldFov;
            view.targetTexture=old;
            view.ResetAspect();
            screen.Release();
            Destroy(screen);
            if(photo)Destroy(photo);
        }
        Debug.Log($"R01_REVIEW frames={saved} standing=20");
    }
}
