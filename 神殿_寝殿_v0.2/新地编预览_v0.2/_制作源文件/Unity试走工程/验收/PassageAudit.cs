using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;

// Optional instrumentation for an independent QA copy only. Keep this outside
// Assets in the game project. The launch flag does not exist in the retail walk.
public partial class LoopWalker
{
    string passageFolder;
    readonly StringBuilder traces=new StringBuilder("shot,caseId,frame,fixed,from,to,room,x,y,z,yaw,pitch,lights,reflectionReady\n");
    const int AuditRate=90;
    const float Quantum=1f/AuditRate;
    bool failedAudit;
    IEnumerator Start()
    {
        passageFolder=Option("-passageAudit");
        if(string.IsNullOrEmpty(passageFolder))yield break;
        touring=automated=true;hud=false;
        Directory.CreateDirectory(passageFolder);
        Time.captureFramerate=AuditRate;
        S.CaptureTime=-1;
        T.OpenNow();
        torch.enabled=false;
        inspected=FindObjectsByType<Light>(FindObjectsInactive.Include);
        int test=0;
        var studies=new[]{
            (2,false,false), (2,false,true), (3,false,false), (3,false,true),
            (10,false,false), (10,false,true), (9,true,false), (9,true,true),
            (0,true,false), (1,true,false), (4,true,false), (5,true,false)
        };
        foreach(var (door,night,flip) in studies)
        {
            foreach(bool still in new[]{false,true})
            {
                yield return Approach(test++,door,night,flip,still);
                if(failedAudit)yield break;
            }
        }
        foreach(int path in new[]{1,2})foreach(bool reverse in new[]{false,true})
        {
            yield return Descent(test++,path,reverse);
            if(failedAudit)yield break;
        }
        File.WriteAllText(Path.Combine(passageFolder,"passages.csv"),traces.ToString(),new UTF8Encoding(false));
        Debug.Log("STUDIO PASS PassageAudit "+test);
        Application.Quit();
    }
    void AuditFail(string reason){failedAudit=true;AbortProof(reason);}
    void ReadCrossing(int batch,int k,bool still,int i,int j)
    {
        var tex=ScreenCapture.CaptureScreenshotAsTexture();
        if(!tex){AuditFail("无图形帧");return;}
        var label=$"S{batch:00}_{k:0000}.jpg";
        File.WriteAllBytes(Path.Combine(passageFolder,label),tex.EncodeToJPG(93));
        Destroy(tex);
        Vector3 p=cam.position;
        int count=LampCount();
        if(count<1||count>5)AuditFail("门槛灯组异常 "+count);
        traces.AppendLine(FormattableString.Invariant($"{label},{batch},{k},{(still?1:0)},{i},{j},{room+1},{p.x:F4},{p.y:F4},{p.z:F4},{cam.eulerAngles.y:F3},{cam.eulerAngles.x:F3},{count},{(S.Ready?1:0)}"));
    }
    IEnumerator Approach(int batch,int id,bool night,bool flip,bool still)
    {
        var x=Thresholds[id];
        if(T.back!=flip)T.Flip();
        var centre=T.Mir(new Vector3(x.x,x.y,x.z));
        float yaw=flip?-x.yaw:x.yaw;
        var direction=Quaternion.Euler(0,yaw,0)*Vector3.forward;
        var pos=centre-Vector3.up*1.53f-direction*1.04f;
        room=x.from-1;fly=false;tripod=still;
        T.SetRoom(room);S.Set(room,night,4,3,false);
        if(still)
        {
            cc.enabled=false;
            TripodPose(centre,Quaternion.Euler(x.pitch,yaw,0),66);
        }
        else
        {
            Place(pos,yaw);cam.localPosition=Vector3.up*1.50f;
            cam.localRotation=Quaternion.Euler(x.pitch,0,0);view.fieldOfView=66;
        }
        for(int n=0;n<78;n++)
        {
            if(!still)Step(Vector3.zero,Quantum);
            yield return null;
        }
        int hops=0;
        if(!still&&T.L.Where(transform.position)!=room)
        {
            AuditFail($"起点错误 {batch} {room+1} {transform.position}");yield break;
        }
        for(int k=0;k<(still?94:150);k++)
        {
            if(!still)Step(direction*1.30f,Quantum);
            var next=still?(k>=15?x.to:x.from)-1:T.L.Where(transform.position);
            if(next>=0&&room!=next){room=next;T.SetRoom(room);hops++;}
            yield return painted;
            ReadCrossing(batch,k,still,x.from,x.to);
            yield return null;
        }
        if(hops!=1||room!=x.to-1||!S.Ready)
        {
            AuditFail($"交接回归失败 {batch} {room+1} {hops} {transform.position}");
            yield break;
        }
        Debug.Log($"PASSAGE {batch} gate={id} night={night} back={flip} tripod={still}");
    }
    IEnumerator Descent(int batch,int path,bool reverse)
    {
        if(T.back!=reverse)T.Flip();
        var raw=T.L.paths[path].p;
        int lo=path==1?28:11,hi=path==1?93:29;
        var marks=new Vector3[hi-lo+1];
        for(int j=lo;j<=hi;j++)marks[j-lo]=T.Mir(V(raw[3*j],raw[3*j+1],raw[3*j+2]));
        var pos=marks[0];
        float yaw=Quaternion.LookRotation(marks[1]-pos).eulerAngles.y;
        room=T.L.Where(pos+Vector3.up*.03f);
        if(room<0){AuditFail("梯顶不在房内");yield break;}
        int top=room+1;
        fly=tripod=false;Place(pos,yaw);T.SetRoom(room);S.Set(room,true,4,3,false);
        cam.localPosition=Vector3.up*1.5f;view.fieldOfView=66;
        cam.localRotation=Quaternion.Euler(32,0,0);
        for(int i=0;i<78;i++){Step(Vector3.zero,Quantum);yield return null;}
        int at=1,frame=0;
        float pitch=32;
        while(at<marks.Length)
        {
            pos=transform.position;
            Vector3 d=marks[at]-pos;d.y=0;
            if(d.magnitude<.104f){at++;continue;}
            Vector3 ahead=marks[at];
            int lead=at;
            while(lead<marks.Length-1 && Vector3.ProjectOnPlane(ahead-pos,Vector3.up).magnitude<.92f)
                ahead=marks[++lead];
            Vector3 aim=ahead-pos;aim.y=0;
            if(aim.sqrMagnitude>.001f)yaw=Mathf.MoveTowardsAngle(yaw,Quaternion.LookRotation(aim).eulerAngles.y,195*Quantum);
            transform.rotation=Quaternion.Euler(0,yaw,0);
            pitch=Mathf.MoveTowards(pitch,Mathf.Clamp(28+(pos.y-ahead.y)*15,26,47),Quantum*35);
            cam.localRotation=Quaternion.Euler(pitch,0,0);
            Step(d.normalized*1.45f,Quantum);
            int current=T.L.Where(transform.position);
            if(current>=0&&current!=room){room=current;T.SetRoom(room);}
            if(frame%16==0)
            {
                yield return painted;
                ReadCrossing(batch,frame,false,top,room+1);
            }
            if(++frame>2200){AuditFail("梯级阻挡 "+batch+" "+at+" "+hit);yield break;}
            yield return null;
        }
        for(int k=0;k<18;k++){Step(Vector3.zero,Quantum);yield return null;}
        yield return painted;
        ReadCrossing(batch,frame,false,top,room+1);
        if(Mathf.Abs(transform.position.y-marks[marks.Length-1].y)>.32f){AuditFail("楼梯未落底 "+batch);yield break;}
        Debug.Log($"PASSAGE {batch} stairs={path} mirror={reverse} end={transform.position}");
        yield return null;
    }
}
