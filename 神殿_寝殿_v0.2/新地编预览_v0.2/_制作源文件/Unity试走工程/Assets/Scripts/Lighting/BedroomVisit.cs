using System;
using System.IO;
using System.Text;
using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;

public partial class LoopWalker
{
    // A short walk in each direction from the approved daily paths. No
    // teleporting between waypoints, detached camera or presentation lens.
    bool TryBedroomVisit()
    {
        var dir=Option("-bedroomVisit");
        if(string.IsNullOrWhiteSpace(dir))return false;
        if(SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null)throw new InvalidOperationException("visit needs a GPU");
        Directory.CreateDirectory(dir);
        touring=automated=true;
        hud=expanded=showDebug=showMarks=torch.enabled=false;
        Application.runInBackground=true;
        StartCoroutine(EnvSession(BedroomVisit(dir)));
        return true;
    }
    IEnumerator BedroomVisit(string dir)
    {
        yield return null;
        var target=new RenderTexture(2560,1600,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
        var request=new RenderPipeline.StandardRequest{destination=target};
        var pic=new Texture2D(2560,1600,TextureFormat.RGB24,false);
        var previous=view.targetTexture;
        using var table=new StreamWriter(new FileStream(Path.Combine(dir,"visit.csv"),FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
        table.WriteLine("pose,route,node,tick,frame,x,s,y,grounded,gap,mark,markDistance,eyeX,eyeS,eyeY,qx,qy,qz,qw,file");
        const float dt=1f/60f;
        int errors=0,frames=0;
        float Dist(Vector3 a,Vector3 b)=>new Vector2(a.x-b.x,a.z-b.z).magnitude;
        try
        {
            if(!target.Create())throw new IOException("visit target");
            view.targetTexture=target;view.aspect=16f/10f;
            for(int state=0;state<4;state++)
            {
                bool night=state>=2,back=(state&1)==1;
                if(back!=T.back)T.Flip();
                Jump(0,false);Size();
                S.Set(0,night,night?4:0,3,false);
                string pose=(night?"Night4":"Dawn0")+(back?"B":"A");
                double deadline=Time.realtimeSinceStartupAsDouble+12;
                while(!S.Ready)
                {
                    if(Time.realtimeSinceStartupAsDouble>deadline)throw new TimeoutException(pose);
                    yield return null;
                }
                for(int route=0;route<4;route++)
                {
                    string key=route==0?"study":route==1?"cord":route==2?"shade":"care";
                    var points=route==0
                       ? new[]{V(1.6f,7,13),V(2.15f,7.7f,13),V(2.2f,8.9f,13),V(2.4f,9.59f,13),
                            V(3.3f,9.61f,13),V(3.3f,10.90f,13),V(4.02f,10.90f,13),V(3.88f,11.43f,13),
                            V(4.10f,11.90f,13),V(3.88f,11.43f,13),V(4.02f,10.90f,13),V(3.3f,10.90f,13)}
                       : route==1 ? new[]{V(1.6f,7,13),V(1.6f,5.45f,13.31f),V(1.6f,4.18f,13.31f),
                            V(1.53f,3.28f,13.31f),V(1.6f,4.18f,13.31f),V(1.6f,7,13)}
                       : route==2 ? new[]{V(-1.6f,7,13),V(-1.6f,4.50f,13.31f),V(-1.6f,7,13)}
                       : new[]{V(-2.05f,9.605f,13),V(-3.57f,9.43f,13),V(-4.40f,9.07f,13),V(-4.4f,8.96f,13),
                            V(-3.57f,9.43f,13),V(-3.25f,9.60f,13),V(-3.25f,10.90f,13),V(-3.88f,11.07f,13),
                            V(-4.064f,10.90f,13),V(-5.65f,10.9f,13.207f),V(-4.064f,10.90f,13)};
                    crouch=false;Size();cam.localPosition=Vector3.up*1.5f;
                    Place(T.Mir(points[0]),route==0?180:0);
                    for(int i=0;i<35;i++)Step(Vector3.zero,dt);
                    int tick=0;
                    for(int node=1;node<points.Length;node++)
                    {
                        var goal=T.Mir(points[node]);
                        int mark=route==0||route==3?0:route==2?3:node==1?1:2;
                        var aim=T.Mir(mark==0?V(5.36f,11.22f,13.94f):T.L.marks[mark-1].P);
                        if(route==3)aim=T.Mir(node<=4?V(-4.98f,8.52f,13.73f):V(-5.611f,11.293f,14.413f));
                        int rest=0;
                        int wait=route==0 && (node==6 || node==8)?42:mark==2 && node==3?32:12;
                        if(route==3 && (node==3||node==7||node==8))wait=36;
                        for(int attempt=0;attempt<185 && rest<wait;attempt++)
                        {
                            var delta=goal-transform.position;
                            delta.y=0;
                            bool move=delta.magnitude>.015f;
                            crouch=route==3&&node>=9;Size();
                            WalkingStep(move?Vector3.ClampMagnitude(delta/dt,crouch?1.5f:2.6f):Vector3.zero,dt);
                            rest=move?0:rest+1;
                            cam.rotation=Quaternion.RotateTowards(cam.rotation,Quaternion.LookRotation(aim-cam.position),150*dt);
                            tick++;
                            var p=transform.position;
                            var eye=cam.position;
                            var q=cam.rotation;
                            string file="";
                            if(tick%6==0 || rest==wait)
                            {
                                yield return painted;
                                if(Application.isBatchMode)RenderPipeline.SubmitRenderRequest(view,request);
                                if(!cc.enabled||fly||!S.Ready||S.Quality!=3||S.FSR||S.Back!=back||S.Night!=night||S.Dirt!=(night?4:0))
                                    throw new InvalidOperationException("visit state");
                                file=$"{pose}_{key}_{node:00}_{tick:0000}.jpg";
                                EnvWriteFrame(target,pic,Path.Combine(dir,file));frames++;
                            }
                            table.WriteLine(FormattableString.Invariant($"{pose},{key},{node},{tick},{Time.frameCount},{p.x:R},{-p.z:R},{p.y:R},{cc.isGrounded},{Dist(goal,p):R},{mark},{Dist(aim,p):R},{eye.x:R},{-eye.z:R},{eye.y:R},{q.x:R},{q.y:R},{q.z:R},{q.w:R},{file}"));
                            yield return null;
                        }
                        var end=transform.position;
                        bool near=(route==1 && (node==1||node==3)) || (route==2 && node==1);
                        if(rest<wait || !cc.isGrounded || Dist(end,goal)>.105f || Mathf.Abs(end.y-goal.y)>.18f || (near && Dist(aim,end)>1.18f))
                        {
                            Debug.LogError($"R01_VISIT_STOP {pose} {key} node={node} p={end} markGap={Dist(aim,end)} hit={hit}");
                            errors++;break;
                        }
                    }
                    table.Flush();
                }
            }
        }
        finally{view.targetTexture=previous;target.Release();Destroy(target);Destroy(pic);}
        Debug.Log($"R01_VISIT routes=16 errors={errors} frames={frames}");
        if(errors!=0)throw new InvalidOperationException("visit failed");
    }
}
