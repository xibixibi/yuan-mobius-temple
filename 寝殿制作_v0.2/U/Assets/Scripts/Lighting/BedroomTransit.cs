using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

// QA-only continuous walking. One Move per frame, the same Update order as
// normal play. Never snap the lamp clock or set a fixed capture rate here.
public partial class LoopWalker
{
    bool TryBedroomTransit()
    {
        var dir=Option("-bedroomTransit");
        if(dir==null)return false;
        if(string.IsNullOrWhiteSpace(dir)||dir.StartsWith("-",StringComparison.Ordinal) ||
           SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null)
            throw new ArgumentException("A GPU and an empty output folder are required.");
        Directory.CreateDirectory(dir);
        touring=automated=true;
        hud=expanded=showDebug=showMarks=false;
        Application.runInBackground=true;
        StartCoroutine(EnvSession(BedroomTransit(dir)));
        return true;
    }

    IEnumerator BedroomTransit(string dir)
    {
        yield return null;
        // Read private counters only in this explicit diagnostic. Fail if a
        // renderer revision removes one, instead of accepting a default value.
        object Field(object o,string name)=>(o.GetType().GetField(name,
            BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance)
            ?? throw new MissingFieldException(o.GetType().Name,name)).GetValue(o);
        int lampRoom=S.Room;
        var lamps=FindObjectsByType<Light>(FindObjectsInactive.Include);
        using var audit=new StreamWriter(new FileStream(Path.Combine(dir,"transit.csv"),
            FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        audit.WriteLine("run,leg,frame,seconds,dt,x,s,height,grounded,room,back,night,dirt,hand,handPower,environment,shared,cursor,wait,faces,mip,ready,edge,ggx,gainError,lights,photo");
        float Gap(Vector3 p,Vector3 q)=>new Vector2(p.x-q.x,p.z-q.z).magnitude;
        int errors=0,frames=0,finished=0;
        bool prayer=Option("-walkLamp")=="1";
        bool shoot=prayer || Option("-transitVideo")=="1";
        RenderTexture target=null;
        Texture2D photo=null;
        var before=view.targetTexture;
        var request=new RenderPipeline.StandardRequest();
        try
        {
            if(Application.isBatchMode || shoot)
            {
                // Batch players otherwise advance an unrendered loop in tens of
                // microseconds, which cannot reproduce the capsule's contact.
                Application.targetFrameRate=90;
                target=new RenderTexture(1280,720,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
                if(!target.Create())throw new IOException("transit target");
                request.destination=target;
                view.targetTexture=target;
                view.aspect=16f/9f;
                photo=new Texture2D(1280,720,TextureFormat.RGB24,false);
            }
            for(int run=0;run<(prayer?2:shoot?1:4);run++)
            {
                bool back=prayer?run==1:run>=2,hand=!prayer && (run&1)==1;
                if(T.back!=back)T.Flip();
                Jump(0,false);
                DeskAction("torch",hand?1:0);
                S.Set(0,!prayer,0,3,false);
                Size();
                // Start on the actual spawn. Loop around the grille. Walk out
                // and back, reverse in the middle of an exchange, then change
                // time of day, wear and face via the normal desk callbacks.
                var path=new[]{transform.position,V(2.15f,7.7f,13),V(2.2f,8.9f,13),
                    V(1.5f,10.3f,13),V(.3f,11.4f,13),V(0,12.4f,13),V(0,18.09f,13),
                    V(0,15.55f,13),V(0,16.80f,13),V(0,14.80f,13)};
                var home=new[]{V(0,12.4f,13),V(.3f,11.4f,13),V(1.5f,10.3f,13),
                    V(2.2f,8.9f,13),V(2.15f,7.7f,13),V(1.6f,7,13),V(1.6f,4.28f,13.31f)};
                var shrine=new[]{transform.position,V(2.15f,7.7f,13),V(2.2f,8.9f,13),
                    V(2.4f,9.59f,13),V(5.78f,9.45f,13),V(5.78f,9.45f,13),V(2.4f,9.59f,13),
                    V(2.2f,8.9f,13),V(2.15f,7.70f,13),V(1.6f,7,13)};
                int lapAtStart=T.lap;
                bool rightSide=!back;
                double nextPhoto=0;
                for(int leg=0;leg<(prayer?shrine.Length:13+home.Length);leg++)
                {
                    if(leg==10)DeskAction("night",0);
                    if(leg==11)DeskAction("dirt",4);
                    if(leg==12)DeskAction("back",back?0:1);
                    var goal=leg==0?path[0]:T.Mir(leg<13?path[Math.Min(leg,9)]:home[leg-13]);
                    if(prayer && leg>0)
                    {
                        goal=shrine[leg];
                        if(!rightSide)goal.x=-goal.x;
                    }
                    int stable=0;
                    bool holdHere=prayer && (leg==0||leg==4||leg==5||leg==9);
                    double start=Time.realtimeSinceStartupAsDouble;
                    if(!prayer)holdHere=leg==0||leg==6||leg==7||(leg>=9&&leg<13)||leg==12+home.Length;
                    for(;;)
                    {
                        if(Time.realtimeSinceStartupAsDouble-start>12)
                            throw new TimeoutException($"transit run={run} leg={leg} pos={transform.position} hit={hit}");
                        int id=T.L.Where(transform.position);
                        if(id>=0 && id!=room){room=id;T.SetRoom(room);}
                        Vector3 d=goal-transform.position;d.y=0;
                        float dt=Time.deltaTime;
                        bool move=d.magnitude>.045f && leg>0 && (leg<10 || leg>=13);
                        if(prayer && leg==5)
                        {
                            move=false;
                            bool pressing=T.back==back;
                            Use(pressing && hold<=0,pressing);
                            if(T.back!=back)
                            {
                                rightSide=transform.position.x>=0;
                                goal=transform.position;
                            }
                        }
                        if(prayer && leg>=3 && leg<=5)
                        {
                            var aim=V(rightSide?6.75f:-6.75f,11.35f,cam.position.y);
                            transform.rotation=Quaternion.RotateTowards(transform.rotation,Quaternion.LookRotation(aim-cam.position),dt*150);
                        }
                        else if(move && (prayer || leg<=6))
                            transform.rotation=Quaternion.RotateTowards(transform.rotation,
                                Quaternion.LookRotation(d),dt*180);
                        if(!prayer && leg>=7 && leg<=9)
                            transform.rotation=Quaternion.RotateTowards(transform.rotation,Quaternion.identity,dt*160);
                        if(leg>=13)
                            transform.rotation=Quaternion.RotateTowards(transform.rotation,
                                Quaternion.LookRotation(new Vector3(-transform.position.x,0,-4.1f-transform.position.z)),dt*75);
                        Step(move?Vector3.ClampMagnitude(d/Mathf.Max(.0001f,dt),2.6f):Vector3.zero,dt);
                        yield return painted;
                        Vector3 p=transform.position;
                        if(lampRoom!=S.Room){
                            lamps=FindObjectsByType<Light>(FindObjectsInactive.Include);
                            lampRoom=S.Room;
                        }
                        var live=lamps.Where(l=>l!=torch&&l.isActiveAndEnabled&&l.intensity>0).ToArray();
                        // R01 uses Unity probe assets. Legacy counters are inapplicable there.
                        bool official=InPalace();
                        object mirror=official?null:Field(S,"mirrors"),lights=official?null:Field(S,"lights");
                        int faces=official?-1:(int)Field(mirror,"faceIndex");
                        float gain=official?float.NaN:0;
                        if(!official)foreach(object site in (IEnumerable)Field(lights,"live"))
                            gain=Mathf.Max(gain,Mathf.Abs((float)Field(site,"gain")-(float)Field(site,"goal")));
                        bool reflected=InPalace()?S.MirrorEdge>0:faces==6&&S.MirrorEdge==256;
                        if(S.CaptureTime>=0 || (S.Ready && live.Length==0) || !cc.enabled || fly ||
                           torch.enabled!=hand || room!=S.Room || S.Back!=T.back ||
                           !lamps.All(ValidSource) ||
                           (S.Ready && (!reflected||!S.Prefiltered)))errors++;
                        string picture="";
                        if(Application.isBatchMode)RenderPipeline.SubmitRenderRequest(view,request);
                        double now=Time.realtimeSinceStartupAsDouble;
                        if(shoot && now>=nextPhoto)
                        {
                            picture=$"walk_{frames:D6}.jpg";
                            EnvWriteFrame(target,photo,Path.Combine(dir,picture));
                            nextPhoto=now+1.0/30;
                        }
                        var names=string.Join("|",live.Select(l=>FormattableString.Invariant($"{l.name}:{l.intensity:R}")));
                        bool shared=!official&&(bool)Field(lights,"shared");
                        float cursor=official?float.NaN:(float)Field(lights,"cursor"),wait=official?float.NaN:(float)Field(mirror,"lightWait");
                        int mip=official?-1:(int)Field(mirror,"mip");
                        audit.WriteLine(FormattableString.Invariant($"{run},{leg},{Time.frameCount},{now:R},{dt:R},{p.x:R},{-p.z:R},{p.y:R},{cc.isGrounded},{room+1},{S.Back},{S.Night},{S.Dirt},{hand},{(hand?torch.intensity:0):R},{live.Length},{shared},{cursor:R},{wait:R},{faces},{mip},{S.Ready},{S.MirrorEdge},{S.Prefiltered},{gain:R},{names},{picture}"));
                        frames++;
                        bool reached=Gap(p,goal)<.055f;
                        if(prayer && leg==5 && T.back==back)reached=false;
                        stable=reached && S.Ready && cc.isGrounded?stable+1:0;
                        yield return null;
                        if(holdHere?stable>=(leg==12+home.Length?45:8):reached)break;
                    }
                    audit.Flush();
                }
                if(prayer)
                {
                    Use(false,false);
                    if(T.back==back || T.lap!=lapAtStart+1)errors++;
                    Debug.Log($"R01_PRAYER startBack={back} endBack={T.back} laps={T.lap-lapAtStart} exit={transform.position}");
                }
                finished++;
            }
        }
        finally
        {
            if(target){view.targetTexture=before;target.Release();Destroy(target);Destroy(photo);}
        }
        Debug.Log($"R01_TRANSIT runs={finished} frames={frames} errors={errors}");
        if(errors>0)throw new InvalidOperationException("transit checks failed; inspect transit.csv");
    }
}
