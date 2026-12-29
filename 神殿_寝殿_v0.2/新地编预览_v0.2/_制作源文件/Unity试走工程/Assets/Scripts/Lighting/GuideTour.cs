using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;

// An optional, deterministic product walkthrough. This invokes the same
// actions as the panel, advances the physical motor and records the presented
// image. No desktop input injection. No recorded frame is used for benchmarking.
public partial class LoopWalker
{
    bool guiding;
    string guideKey,guideLine;
    GUIStyle keyType,description;
    float guideOpacity=1;
    IEnumerator Guide(string folder)
    {
        touring=guiding=automated=showDebug=true;
        hud=true;expanded=false;fpsDisplay=-1;
        int hz=int.TryParse(Option("-guideRate"),out int fps)?Mathf.Clamp(fps,4,60):60;
        Time.captureFramerate=hz;
        float delta=1f/hz;
        var cues=new StringBuilder("frame,key,instruction,room,night,back,dirt,hand,tripod\n");
        if(T.back)T.Flip();
        torch.enabled=false;
        Jump(4,false);
        Place(V(0,74.5f,8f),180);
        S.Set(4,false,0,3,false);
        inspected=FindObjectsByType<Light>(FindObjectsInactive.Include);
        for(int i=0;i<120;i++)
        {
            Step(Vector3.zero,delta);
            yield return null;
            if(S.Ready && i>38)break;
        }
        if(!S.Ready){AbortProof("导览初始化失败");yield break;}
        int total=hz*34,joined=0;
        for(int k=0;k<total;k++)
        {
            float t=k*delta;
            guideOpacity=Mathf.SmoothStep(0,1,Mathf.Min(t/.48f,(34-t)/.56f));
            bool At(float sec)=>k==Mathf.RoundToInt(sec*hz);
            void Note(string key,string tip){guideKey=key;guideLine=tip;}
            if(At(0))Note("W","穿过授课厅，沿红毯步入主殿");
            if(t<6.5f)
            {
                float v=2.6f*Mathf.SmoothStep(0,1,t*2.4f)*Mathf.SmoothStep(0,1,(6.5f-t)*1.45f);
                float lift=Mathf.SmoothStep(0,1,(t-1.3f)/3.8f);
                cam.localRotation=Quaternion.Euler(3-15*lift,Mathf.Sin(t*.83f)*1.8f,0);
                Step(Vector3.back*v,delta);
                int next=T.L.Where(transform.position);
                if(next>=0&&next!=room){room=next;T.SetRoom(room);joined++;}
            }
            if(At(6.5f))
            {
                if(room!=5||joined!=1||transform.position.z>-86){AbortProof("导览未能走入主殿");yield break;}
                expanded=true;Note("Tab","打开灯光台，选择房间和环境");
            }
            if(At(8.5f)){DeskAction("tripod",1);Note("F4","锁定观景机位，便于比较光影");}
            if(At(10.5f)){DeskAction("night",1);Note("F1","从清晨切换到深夜月光");}
            if(At(11.8f))expanded=false;
            if(At(13f)){DeskAction("back",1);Note("T","翻到反面，观察冷白烛火和镜像陈设");}
            for(int d=1;d<=4;d++)if(At(14.75f+d*.94f))
            {
                DeskAction("dirt",d);Note("[   ]","逐级预览污损     "+d+" / 4");
            }
            if(At(21f)){expanded=true;Note("Tab","任意选房，也可用左右方向键切换");}
            if(At(22.15f)){DeskAction("room",13);Note("R14","在相同环境下查看水面倒影");}
            if(At(23.35f))expanded=false;
            if(At(24.5f)){DeskAction("tripod",0);Note("F4","回到排水暗渠，继续第一人称试走");}
            if(t>=24.5f&&t<29.25f)
            {
                float look=Mathf.SmoothStep(0,1,(t-24.5f)/2.2f);
                cam.localRotation=Quaternion.Euler(6*look,-11*look,0);
                float speed=2.6f*Mathf.SmoothStep(0,1,(t-25f)/.35f)*Mathf.SmoothStep(0,1,(27.95f-t)/.54f);
                Step(Vector3.forward*speed,delta);
            }
            if(At(26.2f)){DeskAction("torch",1);Note("F","打开手持灯，检查石岸和牌面");}
            if(At(29.25f))
            {
                DeskAction("torch",0);DeskAction("dirt",0);DeskAction("back",0);DeskAction("tripod",1);
                Note("H","隐藏界面，按 F5 可保存当前画面");
            }
            if(At(30f))DeskAction("hud",0);
            if(At(32))guideLine=null;
            if(LampCount() is <1 or >5){AbortProof("导览点光预算异常");yield break;}
            yield return painted;
            var tex=ScreenCapture.CaptureScreenshotAsTexture();
            if(!tex){AbortProof("无法记录实机操作");yield break;}
            File.WriteAllBytes(Path.Combine(folder,$"{k:00000}.jpg"),tex.EncodeToJPG(95));
            Destroy(tex);
            if(k%hz==0)cues.AppendLine($"{k},{guideKey},{guideLine},{room+1},{S.Night},{T.back},{S.Dirt},{torch.enabled},{tripod}");
            yield return null;
        }
        File.WriteAllText(Path.Combine(folder,"guide.csv"),cues.ToString(),new UTF8Encoding(false));
        Debug.Log("STUDIO PASS Guide "+total);
        Application.Quit();
    }
    void GuideLabels()
    {
        if(Event.current.type!=EventType.Repaint)return;
        var saved=GUI.color;
        float s=Screen.height/1080f;
        if(!string.IsNullOrEmpty(guideLine))
        {
            if(keyType==null)
            {
                reelText=Font.CreateDynamicFontFromOSFont(new[]{"Microsoft YaHei UI","Microsoft YaHei","SimHei"},32);
                keyType=new GUIStyle{font=reelText,alignment=TextAnchor.MiddleCenter,normal={textColor=Color.white}};
                description=new GUIStyle(keyType){alignment=TextAnchor.MiddleLeft};
            }
            keyType.fontSize=Mathf.RoundToInt(s*28);
            description.fontSize=Mathf.RoundToInt(s*27);
            float w=description.CalcSize(new GUIContent(guideLine)).x+164*s;
            float l=(Screen.width-w)/2,y=Screen.height-132*s;
            GUI.color=new Color(.027f,.052f,.089f,.87f);
            GUI.DrawTexture(new Rect(l,y,w,76*s),Texture2D.whiteTexture);
            GUI.color=new Color(.89f,.756f,.51f,1);
            GUI.DrawTexture(new Rect(l+14*s,y+12*s,95*s,52*s),Texture2D.whiteTexture);
            GUI.color=new Color(.043f,.035f,.031f,1);
            GUI.Label(new Rect(l+14*s,y+12*s,95*s,52*s),guideKey,keyType);
            GUI.color=new Color(1,.951f,.83f,1);
            GUI.Label(new Rect(l+133*s,y,w-140*s,76*s),guideLine,description);
        }
        if(guideOpacity<1)
        {
            GUI.color=new Color(.01f,.023f,.04f,1-guideOpacity);
            GUI.DrawTexture(new Rect(0,0,Screen.width,Screen.height),Texture2D.whiteTexture);
        }
        GUI.color=saved;
    }
}
