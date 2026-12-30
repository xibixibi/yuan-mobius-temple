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
            Travel("entry",new[]{V(0,15.31f,13),V(0,8.5f,13)});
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
    // All 20 room states with the hand light off, then on. No live input.
    IEnumerator PalaceLightingCheck(string path)
    {
        var lamps=FindObjectsByType<Light>(FindObjectsInactive.Include);
        using var log=new StreamWriter(Path.Combine(path,"light.csv"));
        log.WriteLine("back,night,dirt,hand,environment,projected,maxRange,peak,pass");
        int errors=0;
        for(int i=0;i<40;i++)
        {
            bool mirror=i>=20,night=(i%20)>=10,hand=(i%2)!=0;
            int dirt=(i/2)%5;
            if(mirror!=T.back)T.Flip();
            torch.enabled=hand;
            S.Set(0,night,dirt,3,false);
            int peak=0,stable=0;
            double until=Time.realtimeSinceStartupAsDouble+15;
            do {
                yield return null;
                peak=Math.Max(peak,lamps.Count(l=>l.isActiveAndEnabled&&l.intensity>0));
                stable=S.Ready?stable+1:0;
            } while(stable<3 && Time.realtimeSinceStartupAsDouble<until);
            var lit=lamps.Where(l=>l.isActiveAndEnabled&&l.intensity>0).ToArray();
            var env=lit.Where(l=>l!=torch).ToArray();
            int projected=env.Count(l=>l.shadows==LightShadows.Soft);
            float range=lit.Select(l=>l.range).DefaultIfEmpty().Max();
            bool ok=lit.All(l=>l.type==LightType.Point)&&range<=5.001f && peak<=5 && env.Length==4
                && projected==2 && lit.Contains(torch)==hand && stable>=3 && S.Back==mirror
                && S.Dirt==dirt && S.Night==night && S.Room==0 && S.HasTransfer
                && env.Any(l=>l.name.Contains("主烛")&&l.shadows!=LightShadows.None&&((l.transform.position.x<0)==mirror))
                && env.Any(l=>l.name.Contains("辅烛")&&l.shadows==LightShadows.None);
            log.WriteLine(FormattableString.Invariant($"{mirror},{night},{dirt},{hand},{env.Length},{projected},{range},{peak},{ok}"));
            if(!ok)errors++;
        }
        torch.enabled=false;
        Debug.Log($"PALACE_LIGHT_CHECK checks=40 errors={errors}");
        if(errors>0)throw new InvalidOperationException("Light states failed, see light.csv");
    }
    IEnumerator PalaceFrames(string path)
    {
        yield return null;
        using(var report=new StreamWriter(Path.Combine(path,"room.txt")))
        {
            foreach(Transform r in T.temple)if(r.name.StartsWith("R01"))
            {
                foreach(var m in r.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if(m.name.EndsWith("LOD1"))continue;
                    report.WriteLine($"{m.name} {m.transform.parent.name} {m.bounds.center:F3} {m.bounds.size:F3} {string.Join(",",m.sharedMaterials.Select(t=>t?t.name:"-"))}");
                }
                foreach(var m in r.GetComponentsInChildren<Collider>(true))
                    report.WriteLine($"COL {m.name} {m.enabled} {m.bounds.center:F3} {m.bounds.size:F3}");
            }
        }
        int w=1440,h=900;
        var target=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
        var req=new RenderPipeline.StandardRequest {destination=target};
        var photo=new Texture2D(w,h,TextureFormat.RGB24,false);
        target.Create();view.targetTexture=target;view.aspect=(float)w/h;T.SetRoom(0);
        var poses=new (string name,Vector3 eye,Vector3 aim,float fov)[]{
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
        foreach(var p in poses)
        {
            if(!ids.Contains(p.name))continue;
            if(T.back!=p.name.StartsWith("back",StringComparison.Ordinal))T.Flip();
            S.CaptureTime=4f;
            S.Set(0,p.name.EndsWith("night",StringComparison.OrdinalIgnoreCase),0,3,false);
            cam.SetPositionAndRotation(p.eye,Quaternion.LookRotation(p.aim-p.eye));
            view.fieldOfView=p.fov;
            if(p.name=="closet"){
                double wait=Time.realtimeSinceStartupAsDouble+.37;
                while(Time.realtimeSinceStartupAsDouble<wait)yield return null;
                var hinges=T.temple.GetComponentInChildren<PalaceCupboard>();
                Debug.Log($"PALACE_CLOSET angle={hinges.OpenAngle:F1}");
            }
            int f=0; double until=Time.realtimeSinceStartupAsDouble+28;
            while(f++<3||!S.Ready){if(Time.realtimeSinceStartupAsDouble>until)throw new TimeoutException("R01 light");yield return null;}
            yield return null;
            RenderPipeline.SubmitRenderRequest(view,req);
            EnvWriteFrame(target,photo,Path.Combine(path,p.name+".jpg"));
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
