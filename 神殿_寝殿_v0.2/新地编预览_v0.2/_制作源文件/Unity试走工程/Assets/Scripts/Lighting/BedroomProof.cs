using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;

// Explicit QA entry point only. Use the actual player, capsule, solid meshes
// and active point lights. No ghost controller or screen-space collision checks.
public partial class LoopWalker
{
    bool TryBedroomProof()
    {
        string dir=Option("-bedroomProof");
        if(string.IsNullOrWhiteSpace(dir))return false;
        touring=automated=true;
        hud=expanded=showDebug=showMarks=torch.enabled=false;
        Application.runInBackground=true;
        Directory.CreateDirectory(dir);
        StartCoroutine(EnvSession(InspectBedroom(dir)));
        return true;
    }

    IEnumerator InspectBedroom(string dir)
    {
        yield return null;
        using var log=new StreamWriter(new FileStream(Path.Combine(dir,"qa.csv"),FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false)){AutoFlush=true};
        log.WriteLine("check,face,pass,observed");
        using var feet=new StreamWriter(new FileStream(Path.Combine(dir,"walked.csv"),FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        feet.WriteLine("face,route,node,tick,x,s,height,crouch,grounded");
        int errors=0,total=0;
        void Check(string key,bool ok,string value)
        {
            log.WriteLine($"{key},{(T.back?"B":"A")},{(ok?1:0)},{value.Replace(',',' ')}");
            total++;
            if(!ok)errors++;
        }
        var walls=FindObjectsByType<MeshCollider>(FindObjectsInactive.Include).Where(m=>m.name=="R01_S_RoundWall").ToArray();
        Check("solid_core",walls.Length==1,walls.Length.ToString());
        var renderers=FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include);
        string[] old={"寝殿_圆墙_01","R01_S_CarvedReveal","R01_S_LancetGlassBack","R01_S_FineSaddleCames","寝殿_窗玻璃","寝殿_窗花格"};
        var ghosts=renderers.Where(r=>old.Any(k=>r.name.StartsWith(k,StringComparison.Ordinal))).Select(r=>r.name).ToArray();
        Check("retired",ghosts.Length==0,string.Join(" ",ghosts));
        var lamps=FindObjectsByType<Light>(FindObjectsInactive.Include);
        Check("points_only",lamps.Length!=0 && lamps.All(l=>l.type==LightType.Point && l.range>0 && l.range<=5.001f),lamps.Length.ToString());
        var blockers=QueryTriggerInteraction.Ignore;
        const float dt=1f/60f;
        for(int side=0;side<2;side++)
        {
            if(T.back!=(side==1))T.Flip();
            Jump(0,false);
            Physics.SyncTransforms();
            if(walls.Length==1) {
                int sample=0,bad=0;
                for(int deg=-180;deg<180;deg++) {
                    float a=deg*Mathf.Deg2Rad;
                    if(Mathf.Abs(deg)==8||Mathf.Abs(deg)==9)continue;
                    foreach(float h in new[]{13.20f,14.55f,18.7f}) {
                        var ray=new Ray(new Vector3(0,h,-8.5f),new Vector3(Mathf.Sin(a),0,-Mathf.Cos(a)));
                        bool hit=walls[0].Raycast(ray,out var x,8.1f);
                        bool door=Mathf.Abs(deg)<8 && h<16;
                        if(door?hit:(!hit||Mathf.Abs(x.distance-7.50f)>.04f))bad++;
                        sample++;
                    }
                }
                Check("wall_and_door",bad==0,$"{sample} rays bad {bad}");
            }
            // Downward test over the collar. The real grating may intercept a ray.
            int blocked=0;
            for(int i=0;i<24;i++){
                float a=i*Mathf.PI/12;
                var origin=new Vector3(.8f*Mathf.Sin(a),14,-8.5f+.8f*Mathf.Cos(a));
                if(Physics.Raycast(origin,Vector3.down,out var hit,1.5f,~4,blockers) && hit.collider.name.Contains("毯"))blocked++;
            }
            Check("grille",blocked==0,blocked.ToString());
            for(int lightState=0;lightState<20;lightState++) {
                bool night=(lightState&1)!=0;
                int dirt=lightState/4;
                torch.enabled=(lightState&2)!=0;
                S.Set(0,night,dirt,3,false);
                double end=Time.realtimeSinceStartupAsDouble+25;
                int stable=0,peak=0;
                while(stable<9 && Time.realtimeSinceStartupAsDouble<end) {
                    yield return null;
                    int now=lamps.Count(l=>l.isActiveAndEnabled&&l.intensity>0);
                    peak=Math.Max(peak,now);
                    if(S.Ready)stable++;else stable=0;
                }
                var live=lamps.Where(l=>l.isActiveAndEnabled&&l.intensity>0).ToArray();
                int soft=live.Count(l=>l.shadows==LightShadows.Soft);
                Check($"lights_{(night?"night":"dawn")}_D{dirt}_hand{(torch.enabled?1:0)}",
                    peak<=5 && live.Length==(torch.enabled?5:4) && soft>0 && stable>=9 && S.Room==0 && S.Night==night && S.Dirt==dirt && S.Back==T.back,
                    $"live {live.Length} peak {peak} soft {soft} ready {stable} "+string.Join(" ",live.Select(l=>l.name)));
            }
            torch.enabled=false;
            S.Set(0,true,0,3,false);
            void Walk(string key,bool low,params Vector3[] route)
            {
                var pts=route.Select(T.Mir).ToArray();
                crouch=low;
                Place(pts[0],0);
                Size();
                for(int f=0;f<35;f++)Step(Vector3.zero,dt);
                for(int j=1;j<pts.Length;j++){
                    var target=pts[j];
                    int attempts=0;
                    while(attempts++<220){
                        Vector3 d=target-transform.position;
                        d.y=0;
                        if(d.magnitude<.045f)break;
                        Step(Vector3.ClampMagnitude(d/dt,low?1.5f:2.6f),dt);
                        Vector3 p=transform.position;
                        feet.WriteLine(FormattableString.Invariant($"{(T.back?"B":"A")},{key},{j},{attempts},{p.x:R},{-p.z:R},{p.y:R},{low},{cc.isGrounded}"));
                    }
                    for(int f=0;f<16;f++)Step(Vector3.zero,dt);
                    var gap=transform.position-target;
                    bool ok=new Vector2(gap.x,gap.z).magnitude<=.105f && Mathf.Abs(gap.y)<.18f && cc.enabled && !fly;
                    Check(key+"_"+j,ok,$"{transform.position:F3} target {target:F3} ticks {attempts}");
                    if(!ok)break;
                }
            }
            Walk("main",false,V(1.6f,4.25f,13.31f),V(1.6f,7,13),V(2.15f,7.7f,13),V(2.20f,8.90f,13),V(1.50f,10.30f,13),V(.3f,11.4f,13),V(0,12.4f,13),V(0,15.94f,13),V(0,16.8f,13));
            Walk("bed_east",false,V(1.6f,7,13),V(1.6f,4.18f,13.31f));
            Walk("bed_west",false,V(-1.6f,4.18f,13.31f),V(-1.6f,7,13),V(-2.1f,8.55f,13),V(-2.05f,9.62f,13),V(-4.40f,9.07f,13));
            Walk("reading",false,V(2.2f,8.9f,13),V(2.4f,9.59f,13),V(3.3f,9.61f,13),V(3.3f,10.9f,13),V(4.02f,10.9f,13),V(3.88f,11.43f,13),V(4.10f,11.90f,13));
            Walk("prayer",false,V(2.2f,8.9f,13),V(2.4f,9.59f,13),V(5.78f,9.45f,13));
            Check("prayer_use",T.L.lamps.Any(l=>Vector3.Distance(T.Mir(l.P),transform.position)<2.4f),transform.position.ToString("F3"));
            Walk("west_arc",false,V(-1.60f,7,13),V(-2.15f,7.70f,13),V(-2.2f,8.92f,13),V(-1.55f,10.21f,13),V(-.31f,11.16f,13),V(0,12.4f,13));
            Walk("wardrobe_path",false,V(-.31f,11.15f,13),V(-2.26f,10.90f,13),V(-4.1f,10.90f,13));
            Walk("wardrobe",true,V(-4.1f,10.90f,13),V(-5.69f,10.9f,13.207f),V(-4.1f,10.90f,13));
            crouch=false;Jump(0,false);Size();
            yield return null;
        }
        log.Flush();
        Debug.Log($"R01_AUDIT checks={total} errors={errors}");
        if(errors>0)throw new InvalidOperationException($"R01_AUDIT {errors} failed; see qa.csv");
    }
}
