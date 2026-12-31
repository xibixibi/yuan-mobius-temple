using System;
using System.IO;
using System.Linq;
using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;

// Offscreen verification of the playable camera. Never takes input focus.
public partial class LoopWalker
{
    bool TryPalaceProof()
    {
        var path=Option("-palaceProof");
        if(string.IsNullOrEmpty(path))return false;
        touring=automated=true;
        hud=expanded=showDebug=showMarks=torch.enabled=false;
        Application.runInBackground=true;
        Directory.CreateDirectory(path);
        StartCoroutine(EnvSession(PalaceFrames(path)));
        return true;
    }
    void CheckPalaceWalk()
    {
        const float dt=.02f;
        fly=false;
        cam.localPosition=Vector3.up*1.5f;
        void Travel(string id,Vector3[] nodes,bool hide=false)
        {
            Place(T.Mir(nodes[0]),0);
            for(int l=0;l<=2*(nodes.Length-1);l++)
            {
                int j=Mathf.Min(l,2*(nodes.Length-1)-l);
                var target=T.Mir(nodes[j]);
                crouch=hide&&j>=(id=="bed"?2:nodes.Length-1);
                Size();
                hit="";
                for(int i=0;i<260;i++)
                {
                    Vector3 delta=target-transform.position;
                    delta.y=0;
                    if(delta.magnitude<.032f)break;
                    WalkingStep(Vector3.ClampMagnitude(delta/dt,crouch?1.5f:2.6f),dt);
                }
                for(int k=0;k<18;k++)WalkingStep(Vector3.zero,dt);
                var offset=target-transform.position;
                var gap=new Vector2(offset.x,offset.z).magnitude;
                bool end=j==nodes.Length-1;
                bool ok=cc.isGrounded&&gap<.105f&&(!hide||!end||(offset.y>=.12f&&offset.y<=1.42f));
                if(!ok||end||l==2*(nodes.Length-1))Debug.Log($"PALACE_WALK {T.back} {id} leg={l} ok={ok} pos={transform.position:F3} target={target:F3} last={hit}");
                if(!ok)break;
            }
        }
        for(int side=0;side<2;side++)
        {
            if(T.back!=(side==1))T.Flip();
            T.SetRoom(0);
            Physics.SyncTransforms();
            var gate=T.temple.GetComponentInChildren<PalacePortal>();
            if(gate){
                Travel("portal",new[]{V(0,13.6f,13),V(0,16.04f,13),V(0,18.36f,13)});
                for(int i=0;i<52;i++)WalkingStep(Vector3.zero,dt);
                Debug.Log($"PALACE_DOOR {T.back} closed={gate.Opening<.1f} degrees={gate.Opening:F2}");
            }
            Travel("entry",new[]{V(0,15.31f,13),V(0,8.5f,13)});
            if(PalaceAssembly.Active){
            Travel("rubric",new[]{V(.63f,11.83f,13),V(1.416f,12.994f,13)});
            Place(T.Mir(V(1.416f,12.994f,13)),0);
            for(int j=0;j<24;j++)WalkingStep(Vector3.zero,dt);
            var oldRotation=cam.localRotation;
            var oldPosition=cam.localPosition;
            float oldFade=fade;fade=0;room=0;
            cam.localPosition=Vector3.up*1.5f;
            cam.LookAt(T.Mir(V(1.95f,14.10f,14.289f)));
            bool prompt=Readable(true) && cc.isGrounded;
            bool accepted=HandleRubric(true,false,true) && reading;
            var lockBefore=Cursor.lockState;
            bool closed=HandleRubric(!T.back,T.back,true) && !reading && lockBefore==Cursor.lockState;
            cam.Rotate(0,120,0,Space.World);
            bool away=!HandleRubric(true,false,true) && !reading && !withinRead;
            cam.localPosition=oldPosition;cam.localRotation=oldRotation;fade=oldFade;
            Debug.Log($"PALACE_READ_WALK {T.back} groundedAim={prompt} open={accepted} close={closed} away={away}");
            if(!prompt||!accepted||!closed||!away)throw new Exception("R01 player aim or sign trigger");
            }
            Travel("bed",new[]{V(1.6f,7,13),V(1.04f,5.99f,13.31f),V(0,5.96f,13.63f),T.L.marks[50].P},true);
            Travel("wardrobe",new[]{V(-.31f,11.15f,13),V(-2.26f,10.9f,13),V(-4.1f,10.9f,13),T.L.marks[51].P},true);
            Travel("lamp",new[]{V(.6f,11.45f,13),V(3.19f,11.45f,13),T.L.lamps.OrderBy(l=>(l.P-V(5.5f,11,13)).sqrMagnitude).First().P+new Vector3(-1.25f,0,.21f)});
            var before=T.back;
            int laps=T.lap;
            Place(T.Mir(V(5.5f,11.14f,13)),0);
            testDt=.02f;
            Use(false,false);
            for(int k=0;k<75&&T.back==before;k++)Use(k==0,true);
            Debug.Log($"PALACE_LAMP {before} ok={T.back!=before && T.lap==laps+1}");
            testDt=0;
        }
    }
    static bool ValidSource(Light lamp)
    {
        bool Finite(float v)=>!float.IsInfinity(v)&&!float.IsNaN(v);
        if(!lamp)return false;
        if(!lamp.isActiveAndEnabled)return true;
        var pos=lamp.transform.position;
        var c=lamp.color;
        return Finite(lamp.intensity)&&lamp.intensity>=0 && Finite(c.r)&&Finite(c.g)&&Finite(c.b)
            && Finite(pos.x)&&Finite(pos.y)&&Finite(pos.z)
            && (lamp.type==LightType.Directional || (Finite(lamp.range)&&lamp.range>0));
    }
    static bool InPalace()=>PalaceAssembly.Active && Shader.GetGlobalFloat("_R01Official")>.5f;
    static bool PalaceSource(Light lamp)=>lamp.name.StartsWith("R01_灯_",StringComparison.Ordinal);
    static string SourceClass(Light lamp)
    {
        foreach(string key in new[]{"Sky","Hearth","Candle","Vigil"})
            if(lamp.name.StartsWith("R01_灯_"+key,StringComparison.Ordinal))return key;
        return "unassigned";
    }

    // Compare the actual enabled families. Count, range and type are measurements.
    // The sampler never supplies light to make a missing contribution visible.
    bool ValidLayer(int mode,Light[] live,bool hand)
    {
        if(!live.All(ValidSource) || live.Contains(torch)!=hand)return false;
        if(!PalaceAssembly.Active)return true;
        var scene=live.Where(l=>l!=torch).ToArray();
        if(!InPalace() || !scene.All(PalaceSource))return false;
        var groups=scene.Select(SourceClass).Distinct().ToArray();
        if(groups.Contains("unassigned"))return false;
        if(mode==1||mode==2||mode==5||mode==9)return groups.Length==0;
        string only=mode switch {3=>"Sky",6=>"Hearth",7=>"Candle",8=>"Vigil",_=>null};
        if(only!=null)return groups.Length==1&&groups[0]==only;
        return groups.Contains("Sky")&&groups.Contains("Hearth")&&groups.Contains("Candle")&&groups.Contains("Vigil");
    }

    // Run all twenty combinations of face, hour and soil with and without
    // the handheld source. Capture each actual source, not just aggregate counts.
    IEnumerator PalaceLightingCheck(string path)
    {
        using var log=new StreamWriter(Path.Combine(path,"light.csv"));
        using var sources=new StreamWriter(Path.Combine(path,"sources.csv"));
        log.WriteLine("back,night,dirt,hand,environment,projected,maxRange,peak,pass,lightmaps,lightProbes,reflections,reflectionEdge,prefiltered,changeCpuMs,readyMs");
        sources.WriteLine("back,night,dirt,hand,name,type,x,y,z,dirX,dirY,dirZ,r,g,b,intensity,range,shadows,strength,bias,normalBias,nearPlane");
        int errors=0;
        S.Diagnose(13);
        for(int i=0;i<40;i++)
        {
            bool mirror=i>=20,night=(i%20)>=10,hand=(i%2)!=0;
            int dirt=(i/2)%5;
            double start=Time.realtimeSinceStartupAsDouble;
            if(mirror!=T.back)T.Flip();
            torch.enabled=hand;
            S.Set(0,night,dirt,3,false);
            double change=(Time.realtimeSinceStartupAsDouble-start)*1000;
            int peak=0,stable=0;
            var lamps=FindObjectsByType<Light>(FindObjectsInactive.Include);
            do {
                yield return null;
                peak=Math.Max(peak,lamps.Count(l=>l&&l.isActiveAndEnabled&&l.intensity>0));
                stable=S.Ready?stable+1:0;
            } while(stable<3 && Time.realtimeSinceStartupAsDouble<start+25);
            double ready=(Time.realtimeSinceStartupAsDouble-start)*1000;
            var lit=FindObjectsByType<Light>().Where(l=>l.isActiveAndEnabled&&l.intensity>0).ToArray();
            var env=lit.Where(l=>l!=torch).ToArray();
            int projected=env.Count(l=>l.shadows!=LightShadows.None);
            float range=lit.Where(l=>l.type!=LightType.Directional).Select(l=>l.range).DefaultIfEmpty().Max();
            int maps=LightmapSettings.lightmaps.Length, probes=LightmapSettings.lightProbes?.count??0;
            var reflections=FindObjectsByType<ReflectionProbe>().Where(r=>r.isActiveAndEnabled).ToArray();
            bool ok=stable>=3 && S.Back==mirror && S.Dirt==dirt && S.Night==night && S.Room==0
                && S.HasTransfer && projected>0 && ValidLayer(13,lit,hand) && lamps.All(ValidSource);
            if(PalaceAssembly.Active)
            {
                bool Matches(Light l)=>l.shadows!=LightShadows.None&&((l.transform.position.x<0)==mirror);
                ok &= env.Any(l=>SourceClass(l)=="Hearth"&&Matches(l))
                   && env.Any(l=>SourceClass(l)=="Vigil"&&Matches(l))
                   && env.Any(l=>SourceClass(l)=="Sky"&&l.shadows!=LightShadows.None&&l.transform.forward.y<0)
                   && (!hand || torch.shadows!=LightShadows.None) && (maps>0||probes>0)
                   && reflections.Length>0 && S.MirrorEdge>0 && S.Prefiltered && PalaceGI.Captured;
            }
            foreach(var l in lit){
                var t=l.transform;
                var p=t.position;var f=t.forward;var c=l.color;
                sources.WriteLine(FormattableString.Invariant($"{mirror},{night},{dirt},{hand},{l.name.Replace(',','_')},{l.type},{p.x:F5},{p.y:F5},{p.z:F5},{f.x:F5},{f.y:F5},{f.z:F5},{c.r:F4},{c.g:F4},{c.b:F4},{l.intensity:F6},{l.range},{l.shadows},{l.shadowStrength},{l.shadowBias},{l.shadowNormalBias},{l.shadowNearPlane}"));
            }
            log.WriteLine(FormattableString.Invariant($"{mirror},{night},{dirt},{hand},{env.Length},{projected},{range},{peak},{ok},{maps},{probes},{reflections.Length},{S.MirrorEdge},{S.Prefiltered},{change:F4},{ready:F4}"));
            if(!ok)errors++;
        }
        torch.enabled=false;
        Debug.Log($"PALACE_LIGHT_CHECK checks=40 errors={errors}");
        if(errors>0)throw new InvalidOperationException("Light states failed, see light.csv and sources.csv");
    }

    // Time real frame submissions across one state edge at a time. No image
    // readback, JPEG encoding, log formatting or disk writes inside this loop.
    IEnumerator PalaceChanges(string path, RenderPipeline.StandardRequest request)
    {
        var stages=new (bool back,bool night,bool hand)[]{
            (false,false,false),(false,true,false),(true,true,false),(true,false,false),
            (false,false,false),(false,false,true),(false,false,false)
        };
        const int count=55;
        var frames=new (double cpu,double interval,bool ready,bool reflectionReady,TourHardware data)[stages.Length,count];
        S.CaptureTime=-1;
        torch.enabled=false;
        if(T.back)T.Flip();
        S.Diagnose(13);
        T.SetRoom(0);
        S.Set(0,false,0,3,false);
        Vector3 origin=V(0,14.69f,14.53f);
        cam.SetPositionAndRotation(origin,Quaternion.LookRotation(V(0,5,15.94f)-origin));
        view.fieldOfView=71;
        using(var stats=new TourTelemetry()){
            for(int stage=0;stage<stages.Length;stage++){
                var target=stages[stage];
                double start=Time.realtimeSinceStartupAsDouble;
                if(T.back!=target.back)T.Flip();
                torch.enabled=target.hand;
                S.Set(0,target.night,0,3,false);
                double cost=(Time.realtimeSinceStartupAsDouble-start)*1000;
                for(int f=0;f<count;f++){
                    yield return null; // Tick the new state before drawing it.
                    RenderPipeline.SubmitRenderRequest(view,request);
                    double now=Time.realtimeSinceStartupAsDouble;
                    frames[stage,f]=(f==0?cost:0,(now-start)*1000,S.Ready,PalaceGI.Ready,stats.Sample(this));
                    start=now;
                }
                if(S.Back!=target.back||S.Night!=target.night||torch.isActiveAndEnabled!=target.hand)
                    throw new InvalidOperationException("R01 edge mismatch "+stage);
            }
        }
        using var log=new StreamWriter(Path.Combine(path,"transitions.csv"));
        log.WriteLine("stage,frame,back,night,hand,changeCpuMs,intervalMs,ready,reflectionReady"+TourHardware.Fields);
        for(int stage=0;stage<stages.Length;stage++){
            var target=stages[stage];
            for(int f=0;f<count;f++){
                var r=frames[stage,f];
                log.WriteLine(FormattableString.Invariant($"{stage},{f},{target.back},{target.night},{target.hand},{r.cpu:F5},{r.interval:F5},{r.ready},{r.reflectionReady}")+r.data.Csv());
            }
        }
    }
    IEnumerator PalaceFrames(string path)
    {
        yield return null;
        using(var report=new StreamWriter(Path.Combine(path,"room.txt")))
        {
            foreach(Transform r in T.temple)if(r.name.StartsWith("R01"))
            {
                var meshes=r.GetComponentsInChildren<MeshRenderer>(true);
                string[] replaced={"R01_C_Rubric","寝殿_仪轨牌","寝殿_灯芯","寝殿_灯龛铜灯","寝殿_灯龛火焰","R01_C_LanternFerrules","R01_S_Oculus","R01_S_RoseLeadwork","R01_S_StellarCartography","R01_S_HoursShoulder"};
                var live=meshes.Where(m=>m.enabled && m.gameObject.activeInHierarchy).ToArray();
                var survivors=live.Where(m=>replaced.Any(p=>m.name.StartsWith(p,StringComparison.Ordinal))).ToArray();
                var names=new[]{"PC_VLTGlass","PC_VLTCrown","PC_VLTAstrarium_","PC_Rubric","PC_Votive_","PC_LivingWick_"};
                var current=names.Select(k=>live.Count(m=>m.name.StartsWith(k,StringComparison.Ordinal))).ToArray();
                Debug.Log($"R01_MOUNT legacy={string.Join(",",survivors.Select(m=>m.name))} mounted={string.Join(",",current)}");
                if(PalaceAssembly.Active && (survivors.Length>0 || current.Any(k=>k!=1)))
                    throw new InvalidOperationException("Duplicate or missing R01 installation");
                foreach(var m in meshes)
                {
                    if(m.name.EndsWith("LOD1"))continue;
                    report.WriteLine($"{m.name} {m.transform.parent.name} {m.bounds.center:F3} {m.bounds.size:F3} {string.Join(",",m.sharedMaterials.Select(t=>t?t.name:"-"))}");
                }
                foreach(var m in r.GetComponentsInChildren<Collider>(true))
                    report.WriteLine($"COL {m.name} {m.enabled} {m.bounds.center:F3} {m.bounds.size:F3}");
            }
        }
        int w=2560,h=1600;
        // Trace a lower size only by explicit opt-in, never inferred from the desktop.
        if(Option("-palaceSize")=="1440"){w=1440;h=900;}
        var target=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
        var req=new RenderPipeline.StandardRequest {destination=target};
        var photo=new Texture2D(w,h,TextureFormat.RGB24,false);
        target.useDynamicScale=false;target.Create();view.targetTexture=target;view.aspect=(float)w/h;T.SetRoom(0);
        var poses=new (string name,Vector3 eye,Vector3 aim,float fov)[]{
            // Look out from the convex dressing mirror. The reflected direction, not
            // the eye UV, selects a point on this wide field when the player moves.
            ("glassDay",V(-6.858f,8.5f,14.554f),V(0,8.5f,14.554f),113),
            ("glassNight",V(-6.858f,8.5f,14.554f),V(0,8.5f,14.554f),113),
            ("comb",V(-4.91f,8.6f,14.44f),V(-6.7f,8.48f,14.26f),57),
            ("work",V(-1.53f,11.74f,14.63f),V(-4.32f,13.97f,14.14f),65),
            ("sill",V(1.54f,10.26f,14.62f),V(5.64f,13.52f,14.51f),62),
            ("beyond",V(.08f,17.44f,14.52f),V(3.78f,21.73f,14.82f),72),
            ("threshold",V(.04f,13.75f,14.56f),V(.96f,16.89f,14.9f),69),
            ("flue",V(2.06f,7.64f,14.56f),V(6.37f,7.97f,15.77f),62),
            ("backflue",V(-2.06f,7.64f,14.56f),V(-6.37f,7.97f,15.77f),62),
            ("bindings",V(4.82f,9.22f,14.58f),V(6.7f,9.5f,14.63f),53),
            ("feet",V(2.44f,9.93f,13.33f),V(4.76f,9.44f,13.37f),54),
            ("sideboard",V(-1.34f,12.55f,14.33f),V(-3.43f,14.2f,14.16f),51),
            ("chest",V(.43f,7.66f,14.26f),V(0,5.94f,13.56f),47),
            ("linen",V(-3.8f,4.43f,14.3f),V(-4.48f,4,14.00f),60),
            ("lamp",V(2.75f,13.69f,14.8f),V(3.72f,14.56f,14.86f),69),
            ("inlay",V(-4.19f,8.91f,14.45f),V(-5.79f,10.31f,14.47f),58),
            ("entry",V(0,15.31f,14.55f),V(0,5,15.361f),71),
            ("west",V(.2f,9.3f,14.5f),V(-6,8.7f,14.55f),67),
            ("east",V(1.0f,10.2f,14.5f),V(6.05f,8.35f,14.7f),69),
            ("bed",V(.11f,8.16f,14.5f),V(0,3.9f,14.5f),64),
            ("door",V(-1.1f,6.6f,14.5f),V(0,14.6f,14.35f),65),
            ("ceiling",V(0,10.3f,14.5f),V(.01f,8.5f,22),83),
            ("study",V(2.71f,8.69f,14.53f),V(4.46f,9.79f,13.99f),61),
            ("wash",V(-3.33f,6.92f,14.55f),V(-4.48f,4,14.26f),55),
            ("cover",V(.15f,6.21f,15.32f),V(.23f,4.24f,14.17f),66),
            ("detail",V(3.78f,9.87f,14.4f),V(4.53f,9.83f,13.87f),58),
            ("supper",V(1.73f,6.92f,14.57f),V(4.08f,4.01f,14.16f),64),
            ("closet",V(-4.59f,10.41f,14.44f),V(-5.85f,10.93f,14.29f),75),
            ("night",V(0,15.31f,14.55f),V(0,5,15.361f),71),
            ("bednight",V(.2f,8.65f,14.5f),V(0,3.96f,14.6f),66),
            ("deskNight",V(2.71f,8.69f,14.53f),V(4.46f,9.79f,13.99f),61),
            ("backnight",V(0,15.31f,14.55f),V(0,5,15.361f),71),
            ("back",V(0,15.31f,14.55f),V(0,5,15.361f),71)
        };
        var ids=(Option("-palaceViews")??"entry,west,east,bed,door,ceiling,night").Split(',');
        // Optional numeric routes recorded in the proof output folder. Standard
        // views are rendered directly. Routes use the actual controller and stop
        // at real obstructions, including those added since the original shot.
        var routeFile=Path.Combine(path,"positions.tsv");
        var routes=File.Exists(routeFile) ? File.ReadAllLines(routeFile) : Array.Empty<string>();
        var recorded=routes.Where(row=>row.Length>0).Select(row=>{
            var s=row.Split(new[]{' ', '\t'},StringSplitOptions.RemoveEmptyEntries);
            if(s.Length<10 || s[0]!=Path.GetFileName(s[0]) || (s.Length!=10 && (s.Length<13 || s.Length%2==0)))throw new InvalidDataException(row);
            float F(int k)=>float.Parse(s[k],System.Globalization.CultureInfo.InvariantCulture);
            return (name:s[0],eye:V(F(1),F(2),F(3)),aim:V(F(4),F(5),F(6)),fov:F(7),floor:F(8),grime:(int)F(9),steps:s.Skip(10).Select(x=>float.Parse(x,System.Globalization.CultureInfo.InvariantCulture)).ToArray());
        }).ToArray();
        var standard=poses.Where(p=>ids.Contains(p.name)).Select(p=>
            (p.name,p.eye,p.aim,p.fov,floor:13f,grime:0,steps:Array.Empty<float>()));
        using var states=new StreamWriter(Path.Combine(path,"modes.csv"));
        states.WriteLine("view,mode,frame,night,back,hand,ready,dirt,clock,width,height,scaledWidth,scaledHeight,exposureEv,post,hdr,lights,shadows,maps,probes,reflections,probeEdge,layerPass");
        if(ids.Contains("captureGI")){
            PalaceGI.CapturePass(true);
            for(int i=0;i<6;i++){
                int index=i%4;
                if(T.back!=(index>=2))T.Flip();
                S.Diagnose(i>=4?12:13);
                S.Set(0,index%2==1,0,3,false);
                S.CaptureTime=4;
                PalaceGI.Apply(T,true,index%2==1,index>=2,i>=4?12:13);
                for(int j=0;j<5;j++)yield return null;
                PalaceGI.Export(path,index,i>=4);
            }
            PalaceGI.CapturePass(false);
        }
        foreach(var p in standard.Concat(recorded))
        {
            bool verso=p.name.StartsWith("take_verso_",StringComparison.Ordinal);
            bool edge=p.name.StartsWith("take_switch_",StringComparison.Ordinal);
            int mode=p.name.StartsWith("diag",StringComparison.Ordinal)?int.Parse(p.name.Substring(4,2)):13;
            S.Diagnose(mode);
            // Deterministic continuous takes. Every sample advances the game
            // clock and renders a new frame with its own eye position.
            int filmFrame=-1;
            if(p.name.StartsWith("take_",StringComparison.Ordinal) &&
               !int.TryParse(p.name.Substring(p.name.LastIndexOf('_')+1),out filmFrame))
                throw new InvalidDataException(p.name);
            bool back=edge?filmFrame>=60:(verso||p.name.StartsWith("back",StringComparison.Ordinal));
            bool night=edge?filmFrame>=30 && filmFrame<90:
                p.name.EndsWith("night",StringComparison.OrdinalIgnoreCase)||(filmFrame>=0 && p.name.Contains("_night_"));
            if(T.back!=back)T.Flip();
            S.CaptureTime=4f+Mathf.Max(0,filmFrame)/30f;
            // A named inspection shot can use the actual player's handheld light.
            torch.enabled=p.name.IndexOf("_hand",StringComparison.OrdinalIgnoreCase)>=0;
            int roomIndex=p.name=="beyond"?1:0;
            T.SetRoom(roomIndex);
            if(filmFrame<=0||edge)S.Set(roomIndex,night,p.grime,3,false);
            Vector3 eyePt=p.eye;
            if(p.steps.Length>=3){
                fly=false;room=0;
                crouch=p.eye.y-p.floor<1.12f;
                Place(V(p.steps[0],p.steps[1],p.steps[2]),0);Size();
                cam.localPosition=Vector3.up*(cc.height-.12f);
                for(int j=0;j<16;j++) WalkingStep(Vector3.zero,.02f);
                Vector3 begun=transform.position;
                for(int i=3;i<=p.steps.Length;i+=2){
                    Vector3 dest=i==p.steps.Length?p.eye:V(p.steps[i],p.steps[i+1],p.floor);
                    float speed=crouch?1.5f:2.6f;
                    for(int j=0;j<168;j++){
                        var dir=dest-transform.position;dir.y=0;
                        if(dir.magnitude<.006f)break;
                        var start=transform.position;
                        WalkingStep(Vector3.ClampMagnitude(dir/.02f,speed),.02f);
                        if(j>8 && Vector3.Distance(start,transform.position)<.00002f)break;
                    }
                }
                for(int j=0;j<40;j++)WalkingStep(Vector3.zero,.02f);
                eyePt=cam.position;
                Debug.Log($"WALKING {p.name} from={begun:F3} to={transform.position:F3} eye={eyePt:F3} ground={cc.isGrounded} crouch={crouch}");
            }
            cam.SetPositionAndRotation(eyePt,Quaternion.LookRotation(p.aim-eyePt));
            view.fieldOfView=p.fov;
            if(verso || p.name.StartsWith("take_rite_")){
                room=0;fly=false;tripod=false;expanded=false;fade=0;
                Physics.SyncTransforms();
                if(filmFrame==27){
                    fly=true;
                    if(HandleRubric(true,false,true)||reading||withinRead)throw new Exception("Flight stole Space");
                    fly=false;
                }
                bool consume=HandleRubric(filmFrame==30 || (verso && filmFrame==100),!verso && filmFrame==100,true);
                if(reading!=(filmFrame>=30 && filmFrame<100) || consume!=(filmFrame>=30 && filmFrame<=100) ||
                   ((filmFrame==0 || filmFrame==119)&&withinRead) || (filmFrame==29&&!withinRead))
                    throw new Exception($"R01 reader {p.name} reading={reading} promptRange={withinRead} consume={consume}");
                Canvas.ForceUpdateCanvases();
                if(filmFrame==0||filmFrame==29||filmFrame==30||filmFrame==100||filmFrame==119)
                    Debug.Log($"R01_READER {p.name} back={T.back} reading={reading} near={withinRead} consume={consume}");
            }
            if(p.name=="closet"||p.name.IndexOf("case",StringComparison.OrdinalIgnoreCase)>=0||p.name.Contains("hinge")){
                double wait=Time.realtimeSinceStartupAsDouble+.45;
                while(Time.realtimeSinceStartupAsDouble<wait)yield return null;
                var hinges=T.temple.GetComponentInChildren<PalaceCupboard>();
                Debug.Log($"PALACE_CLOSET angle={hinges.OpenAngle:F1}");
            }
            int f=0; double until=Time.realtimeSinceStartupAsDouble+28;
            // Do not wait out transient frames of the actual live state change.
            while((!edge||filmFrame<=0) && (f++<(filmFrame>0?0:3)||!S.Ready)){if(Time.realtimeSinceStartupAsDouble>until)throw new TimeoutException("R01 light");yield return null;}
            yield return null;
            Physics.SyncTransforms();
            if(p.steps.Length>0)foreach(var cupboard in T.temple.GetComponentsInChildren<PalaceCupboard>()){
                foreach(string leaf in new[]{"PC_Hinge0","PC_Hinge1"}){
                    var l=cupboard.transform.Find(leaf);var io=l.InverseTransformPoint(eyePt);
                    if(io.magnitude<2.5f){
                        Debug.Log($"HINGE {p.name} {leaf} eyeLocal={io:F4}");
                        float x=leaf=="PC_Hinge0"?io.x:-io.x;
                        if(x>-.006f && x<.603f && io.y>.197f && io.y<2.425f && io.z>-.014f && io.z<.098f)
                            Debug.LogError($"PALACE_CLIP {p.name} inside {leaf}");
                    }
                }
            }
            if(p.name.StartsWith("sample_",StringComparison.Ordinal)) {
                var planes=GeometryUtility.CalculateFrustumPlanes(view);
                int slots=0,models=0,triangles=0;
                foreach(Transform root in T.temple)if(root.name.StartsWith("R01"))
                foreach(var r in root.GetComponentsInChildren<MeshRenderer>()) {
                    if(!r.enabled||r.shadowCastingMode==ShadowCastingMode.ShadowsOnly||!GeometryUtility.TestPlanesAABB(planes,r.bounds))continue;
                    var mf=r.GetComponent<MeshFilter>();
                    if(!mf||!mf.sharedMesh)continue;
                    var mesh=mf.sharedMesh;
                    models++;slots+=mesh.subMeshCount;
                    for(int k=0;k<mesh.subMeshCount;k++)triangles+=(int)(mesh.GetIndexCount(k)/3);
                }
                Debug.Log($"R01_VIEW {p.name} meshes={models} slots={slots} triangles={triangles} hand={torch.enabled}");
            }
            if(filmFrame>=0){
                float clock=Shader.GetGlobalFloat("_YClock");
                if(Mathf.Abs(clock-S.CaptureTime)>.001f)throw new InvalidOperationException("Film clock "+p.name);
                Debug.Log($"R01_TAKE {p.name} t={clock:F4} eye={eyePt:F5} hand={torch.enabled}");
            }
            // Isolate repeatable GPU submissions from encoding, disk IO and scene switches.
            if(p.name.StartsWith("perf_",StringComparison.Ordinal)){
                if(!File.Exists(Path.Combine(path,"session.txt"))){
                    File.WriteAllText(Path.Combine(path,"session.txt"),FormattableString.Invariant($"{Time.realtimeSinceStartupAsDouble:F5}"));
                }
                const int skip=42, count=150;
                var frames=new TourHardware[count];
                var dt=new double[count];
                using(var stats=new TourTelemetry()){
                    double prev=Time.realtimeSinceStartupAsDouble;
                    for(int n=-skip;n<count;n++){
                        S.CaptureTime=4+(n+skip)/60f;
                        if(p.name.StartsWith("perf_move",StringComparison.Ordinal)){
                            float t=Mathf.Max(n,0)/(count-1f);
                            float a=2*Mathf.PI*t;
                            float yaw=(.24f+.38f*Mathf.Sin(a));
                            var track=V(1.87f+1.41f*Mathf.Sin(a),8.5f+1.6f*Mathf.Cos(a),14.53f-.6f*Mathf.Pow(Mathf.Sin(a),2));
                            var watch=V(6.26f,7.965f+1.7f*yaw,14.7f+.88f*Mathf.Sin(2*a));
                            cam.SetPositionAndRotation(track,Quaternion.LookRotation(watch-track));
                        }
                        yield return null;
                        RenderPipeline.SubmitRenderRequest(view,req);
                        double now=Time.realtimeSinceStartupAsDouble;
                        var hw=stats.Sample(this);
                        if(n>=0){frames[n]=hw; dt[n]=(now-prev)*1000;}
                        prev=now;
                    }
                }
                using(var output=new StreamWriter(Path.Combine(path,p.name+".csv"))){
                    output.WriteLine("frame,interval"+TourHardware.Fields);
                    for(int i=0;i<count;i++)output.WriteLine(FormattableString.Invariant($"{i},{dt[i]:F5}")+frames[i].Csv());
                }
                var src=Resources.FindObjectsOfTypeAll<Texture>();
                var lights=UnityEngine.Object.FindObjectsByType<Light>();
                Debug.Log($"R01_PROFILE {p.name} gpu={SystemInfo.graphicsDeviceName} cpu={SystemInfo.processorType} textures={src.Length} textureBytes={Texture.currentTextureMemory} textureFull={Texture.totalTextureMemory} lights={lights.Count(x=>x.enabled)} shadows={lights.Count(x=>x.enabled&&x.shadows!=LightShadows.None)} probes={UnityEngine.Object.FindObjectsByType<ReflectionProbe>().Length} particles={UnityEngine.Object.FindObjectsByType<ParticleSystem>().Length} t={Time.realtimeSinceStartupAsDouble:F3}");
            }
            RenderPipeline.SubmitRenderRequest(view,req);
            // A source-only frame may legitimately be black when occluded.
            EnvWriteFrame(target,photo,Path.Combine(path,p.name+".jpg"),mode<=9);
            var actual=FindObjectsByType<Light>().Where(l=>l.isActiveAndEnabled&&l.intensity>0).ToArray();
            int projected=actual.Count(l=>l.shadows!=LightShadows.None);
            var urpCamera=view.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
            var colour=VolumeManager.instance.stack.GetComponent<UnityEngine.Rendering.Universal.ColorAdjustments>();
            float exposure=colour!=null?colour.postExposure.value:float.NaN;
            bool post=urpCamera&&urpCamera.renderPostProcessing;
            bool hand=p.name.IndexOf("_hand",StringComparison.OrdinalIgnoreCase)>=0;
            bool layer=roomIndex!=0||ValidLayer(mode,actual,hand);
            bool correct=layer && S.Back==back && S.Night==night && S.Dirt==p.grime &&
                view.scaledPixelWidth==w && view.scaledPixelHeight==h && post==(mode!=11);
            int probes=LightmapSettings.lightProbes?.count??0;
            int reflections=FindObjectsByType<ReflectionProbe>().Count(r=>r.isActiveAndEnabled);
            states.WriteLine(FormattableString.Invariant($"{p.name},{mode},{Time.frameCount},{S.Night},{S.Back},{torch.enabled},{S.Ready},{S.Dirt},{Shader.GetGlobalFloat("_YClock")},{w},{h},{view.scaledPixelWidth},{view.scaledPixelHeight},{exposure},{post},{view.allowHDR},{actual.Length},{projected},{LightmapSettings.lightmaps.Length},{probes},{reflections},{S.MirrorEdge},{correct}"));
            if(!correct)Debug.LogWarning($"PALACE_LAYER_MISMATCH {p.name} expected={mode} visible={string.Join(",",actual.Select(x=>x.name))}");
        }
        S.Diagnose(13);
        if(ids.Contains("transitions")){
            var edges=PalaceChanges(path,req);
            while(edges.MoveNext())yield return edges.Current;
        }
        view.targetTexture=null;target.Release();Destroy(target);Destroy(photo);
        if(ids.Contains("lights")){
            var audit=PalaceLightingCheck(path);
            while(audit.MoveNext())yield return audit.Current;
        }
        if(ids.Contains("walk")) CheckPalaceWalk();
        Debug.Log("PALACE_PROOF_OK");
    }
}
