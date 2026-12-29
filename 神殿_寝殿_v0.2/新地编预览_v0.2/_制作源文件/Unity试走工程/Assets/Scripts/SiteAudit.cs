using System;
using System.IO;
using System.Text;
using System.Linq;
using UnityEngine;

// Offline local access probes for the approved marker positions. These probes
// complement the continuous route test; origins are selected near each marker.
public partial class LoopWalker
{
    bool RunSiteCheck(string[] args)
    {
        int a=Array.IndexOf(args,"-siteAudit");
        if (a<0) return false;
        string file=Path.GetFullPath(args[a+1]);
        if (File.Exists(file)) throw new IOException("现场记录已存在");
        var csv=new StringBuilder("face,id,type,label,tx,ty,tz,startX,startY,startZ,endX,endY,endZ,distance,eyeDifference,result,obstacle\n");
        int failed=0, count=0;
        const int mask=~4;
        const float step=.02f;
        T.OpenNow();
        for(int side=0;side<2;side++)
        {
            if(T.back!=(side==1))T.Flip();
            int id=0;
            foreach(var m in T.L.marks)
            {
                id++;
                count++;
                bool hide=m.kind=="藏点";
                bool prop=m.kind.StartsWith("道具",StringComparison.Ordinal);
                Vector3 q=T.Mir(m.P), chosen=Vector3.zero, end=Vector3.zero;
                int spot=T.L.Where(q);
                if(spot>=0)T.SetRoom(spot);
                float best=999, heightError=999;
                string obstacle="";
                crouch=hide;
                // Reset to a known size before testing candidate approaches.
                cc.enabled=false;
                cc.height=hide?1.02f:1.62f;
                cc.center=Vector3.up*(cc.height*.5f);
                float threshold=hide?.20f:prop?1.18f:1.58f;
                float Score(Vector3 p)
                {
                    float distance=Vector2.Distance(new Vector2(p.x,p.z),new Vector2(q.x,q.z));
                    // A climb on top of a desk cannot qualify as hiding under it.
                    float vertical=q.y-p.y;
                    if(hide && (vertical<.12f || vertical>1.42f)) return 100+distance;
                    return distance;
                }
                float[] radii=hide ? new[]{1.56f,2.22f,1.08f} : new[]{1.78f,2.27f};
                foreach(float radius in radii)
                {
                    for(int i=0;i<32 && best>threshold;i++)
                    {
                        float angle=(i*13%32)*Mathf.PI/16;
                        Vector3 probe=q+new Vector3(Mathf.Cos(angle)*radius,.54f,Mathf.Sin(angle)*radius);
                        if(!Physics.Raycast(probe,Vector3.down,out var h,3.35f,mask,QueryTriggerInteraction.Ignore))continue;
                        if(h.normal.y<.63f || Mathf.Abs(h.point.y-q.y)>2.8f || (hide&&q.y-h.point.y<.32f))continue;
                        if(spot>=0 && T.L.Where(h.point+Vector3.up*.56f)!=spot)continue;
                        if(Physics.CheckCapsule(h.point+Vector3.up*.282f,h.point+Vector3.up*(cc.height-.246f),
                                .265f,mask,QueryTriggerInteraction.Ignore))continue;
                        Place(h.point,0);
                        for(int n=0;n<15;n++)Step(Vector3.zero,step);
                        var begin=transform.position;
                        if(!cc.isGrounded || Vector3.Distance(begin,h.point)>.12f)continue;
                        hit="";
                        float prior=99;int blocked=0;
                        for(int n=0;n<123;n++)
                        {
                            Vector3 d=q-transform.position;d.y=0;
                            if(d.magnitude<.060f)break;
                            Step(d.normalized*(hide?1.50f:2.60f),step);
                            if(d.magnitude<prior-.01f){prior=d.magnitude;blocked=0;}
                            else if(++blocked>15)break;
                        }
                        for(int n=0;n<12;n++)Step(Vector3.zero,step);
                        var p=transform.position;
                        if(!cc.isGrounded || (spot>=0 && T.L.Where(p+Vector3.up*.52f)!=spot))continue;
                        float score=Score(p);
                        if(score<best)
                        {
                            best=score;end=p;chosen=begin;obstacle=hit;
                            heightError=q.y-(p.y+(hide?.9f:1.5f));
                        }
                    }
                    if(best<=threshold)break;
                }
                bool ok=best<=threshold;
                if(!ok)failed++;
                csv.AppendLine(FormattableString.Invariant($"{(side==1?"B":"A")},{id},{m.kind},{m.label},{q.x:F3},{q.y:F3},{q.z:F3},{chosen.x:F3},{chosen.y:F3},{chosen.z:F3},{end.x:F3},{end.y:F3},{end.z:F3},{best:F4},{heightError:F3},{(ok?"PASS":"REVIEW")},{obstacle.Replace(',','，')}"));
            }
        }
        File.WriteAllText(file,csv.ToString(),new UTF8Encoding(false));
        Debug.Log($"SITE CHECK total={count} review={failed}");
        enabled=false;
        Application.Quit(count==154?0:2);
        return true;
    }
}
