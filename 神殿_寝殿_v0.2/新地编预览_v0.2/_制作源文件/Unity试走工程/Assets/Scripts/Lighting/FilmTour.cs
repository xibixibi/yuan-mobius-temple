using System.IO;
using System.Text;
using UnityEngine;

// A camera reel, rendered by the same Windows player as the walk.
// Matching pairs share the final/initial camera pose at each cut.
public partial class LoopWalker
{
    int filmRate;
    Font reelTitle,reelText;
    GUIStyle filmName,filmMeta,filmCount;
    Texture2D lowerShade;
    void BuildReel()
    {
        filmRate=int.TryParse(Option("-filmRate"),out int fps)?Mathf.Clamp(fps,24,60):60;
        cutLength=Mathf.Clamp(int.TryParse(Option("-framesPerShot"),out int n)?n:filmRate*4,4,600);
        Time.captureFramerate=filmRate;
        void Shot(int id,bool night=false,bool back=false,int grime=0)
        {
            takes.Add(new Take(id-1,night,back,grime));
        }
        // The first act establishes the room and the two views of its axis.
        // Keep the matched cuts through the two-hour change and the first flip.
        Shot(1); Shot(1); Shot(1); Shot(1);
        Shot(2); Shot(3); Shot(4); Shot(5);
        Shot(6); Shot(6,true); Shot(6,true); Shot(6,true);
        Shot(6,true); Shot(7,true); Shot(9,true);
        Shot(10,true); Shot(11,true); Shot(8,true); Shot(12,true);
        Shot(15,true); Shot(15,true,true,1); Shot(13,true,true,2);
        Shot(14,true,true,3); Shot(14,true,true,3);
        Shot(1,true,true,4); Shot(1,true,true,4); Shot(6,true,true,4);
        Shot(1); Shot(14,true,false,0);
        var edl=new StringBuilder("shot,first_frame,count,fps,state\n");
        for(int i=0;i<takes.Count;i++)edl.AppendLine($"{i+1},{i*cutLength},{cutLength},{filmRate},{takes[i].label}");
        File.WriteAllText(Path.Combine(saveFolder,"reel.csv"),edl.ToString());
    }
    void PoseFilm()
    {
        float u=frame/(cutLength-1f);
        float s=Mathf.Lerp(u,u*u*(3-2*u),.32f);
        var shot=takes[takeIndex];
        bool firstPair=takeIndex==8||takeIndex==19;
        bool lastPair=takeIndex==9||takeIndex==20;
        float t=firstPair?(s-1)*.65f:lastPair?s*.65f:s-.5f;
        int id=shot.room+1;
        float side=(lastPair?takeIndex-1:takeIndex)%2==0?1:-1;
        float dolly=id==6?1.41f:id==14?1.32f:id==8?1.06f:id==7?.23f:id==4?.32f:.69f;
        float truck=id==7?.17f:id==2?.25f:id==6?.35f:id==3?.45f:.58f;
        float rise=id==6?.27f:id==2?.16f:id==7?.31f:.092f;
        float push=0;
        float swing=id==6?.87f:id==14?1.35f:id==9?4.15f:2.09f;
        float field=0;
        Vector3 eye=centreEye+filmForward*(dolly*t+push)+filmRight*(truck*side*t)+Vector3.up*rise*t;
        Vector3 target=eyeTarget+filmRight*.084f*t;
        cam.position=eye;
        cam.rotation=Quaternion.LookRotation(target-eye)*Quaternion.Euler(t*-.59f,side*t*swing,0);
        view.fieldOfView=filmField+field-t*(id==6?1.16f:2.4f);
        // These cameras are actual world-space paths. Fine inserts move very
        // slowly to keep close foreground edges and relief legible at 60 Hz.
        void Insert(Vector3 a,Vector3 b,Vector3 focus,Vector3 finish,float fov,float endFov)
        {
            float k=u*u*(3-2*u);
            cam.position=Vector3.Lerp(a,b,.34f*u+.66f*k);
            var ray=Vector3.Lerp(focus,finish,k)-cam.position;
            cam.rotation=Quaternion.LookRotation(ray,Vector3.up);
            view.fieldOfView=Mathf.Lerp(fov,endFov,s);
        }
        switch(takeIndex){
            case 0:
                Insert(new(.34f,14.52f,-15.01f),new(-.13f,14.63f,-13.8f),new(.03f,15.48f,-4.4f),new(.0f,16.56f,-4.23f),62,58);break;
            case 1:
                Insert(new(-1.91f,14.76f,-11.24f),new(-.73f,14.73f,-11.46f),new(1.67f,20.73f,-3.88f),new(3.78f,21.8f,-4.69f),43,47);break;
            case 2:
                Insert(new(2.12f,14.85f,-5.04f),new(1.87f,14.71f,-4.66f),new(.05f,14.31f,-3.83f),new(.16f,14.18f,-3.56f),48,45);break;
            case 3:
                Insert(new(3.74f,14.63f,-10.1f),new(4.14f,14.55f,-10.29f),new(5.08f,13.78f,-11.14f),new(5.31f,13.8f,-11.19f),43,39);break;
            case 10:
                Insert(new(-1.28f,9.13f,-90.6f),new(-1.29f,9.12f,-90.23f),new(-2.72f,8.53f,-89.62f),new(-2.73f,8.7f,-89.29f),48,45);break;
            case 11:
                Insert(new(-1.83f,10.63f,-109.71f),new(-2.55f,10.83f,-110.48f),new(-3.14f,11.05f,-114.5f),new(-3.13f,11.41f,-114.45f),38,31);break;
            case 12:
                Insert(new(1.85f,10.61f,-111.46f),new(1.24f,10.79f,-111.81f),new(0,11.04f,-113.77f),new(0,11.64f,-113.72f),69,58);break;
            case 23:
                Insert(new(1.32f,-7.41f,-13.8f),new(.79f,-7.47f,-12.53f),new(0,-7.3f,-8.5f),new(0,-6.95f,-8.5f),55,52);break;
            case 24:
                Insert(new(-1.93f,16.09f,-4.31f),new(-1.61f,16.19f,-3.75f),new(-2.015f,16.09f,-1.78f),new(-2.055f,16.13f,-1.76f),49,41);break;
            case 25:
                Insert(new(2.94f,15.64f,-3.79f),new(3.22f,15.56f,-3.5f),new(3.835f,15.62f,-2.075f),new(3.86f,15.61f,-2.05f),42,35);break;
            case 26:
                Insert(new(-.24f,9.55f,-92.61f),new(.17f,9.61f,-93.83f),new(-.13f,10.89f,-112.9f),new(.04f,11.66f,-112.71f),43,41);break;
            case 27:
                Insert(new(.16f,14.68f,-9.14f),new(.08f,14.68f,-8.71f),new(.02f,23.8f,-8.48f),new(.06f,23.8f,-8.46f),93,80);break;
            case 28:
                Insert(new(.06f,-7.41f,-9.32f),new(-.04f,-7.41f,-9.31f),new(.02f,13,-8.53f),new(0,13,-8.52f),21,12);break;
        }
        S.CaptureTime=4+(frame+takeIndex*cutLength)/(float)filmRate;
    }
    void RollType()
    {
        if(!makingFilm||Event.current.type!=EventType.Repaint||takeIndex>=takes.Count)return;
        if(lowerShade==null)
        {
            reelTitle=Font.CreateDynamicFontFromOSFont(new[]{"SimSun","Microsoft YaHei UI"},40);
            reelText=Font.CreateDynamicFontFromOSFont(new[]{"Microsoft YaHei UI","Microsoft YaHei","SimHei"},24);
            GUIStyle Text(Font face,TextAnchor anchor) => new GUIStyle {font=face,alignment=anchor,
                normal={textColor=Color.white},clipping=TextClipping.Clip,wordWrap=false};
            filmName=Text(reelTitle,TextAnchor.MiddleLeft);
            filmMeta=Text(reelText,TextAnchor.MiddleLeft);
            filmCount=Text(reelText,TextAnchor.MiddleRight);
            lowerShade=new Texture2D(1,128,TextureFormat.RGBA32,false);
            for(int i=0;i<128;i++)
            {
                float t=i/127f;
                lowerShade.SetPixel(0,i,new Color(.008f,.011f,.018f,.73f*(1-t)*(1-t)));
            }
            lowerShade.wrapMode=TextureWrapMode.Clamp;
            lowerShade.Apply(false,true);
        }
        float w=Screen.width,h=Screen.height;
        float scale=h/1080f;
        float u=frame/(cutLength-1f);
        bool title=takeIndex==0;
        float alpha=Mathf.SmoothStep(0,1,Mathf.Clamp01(u/.18f))*Mathf.SmoothStep(0,1,Mathf.Clamp01((1-u)/.14f));
        var shot=takes[takeIndex];
        var old=GUI.color;
        GUI.color=new Color(1,1,1,alpha);
        GUI.DrawTexture(new Rect(0,h*.68f,w,h*.32f),lowerShade);
        filmName.fontSize=Mathf.RoundToInt((title?58:46)*scale);
        filmMeta.fontSize=filmCount.fontSize=Mathf.RoundToInt(21*scale);
        Color type=new(.99f,.946f,.831f,alpha);
        Color brass=new(.92f,.755f,.482f,alpha);
        float left=.048f*w,y=h-(121+10*alpha)*scale;
        GUI.color=brass;
        GUI.DrawTexture(new Rect(left,y+7*scale,3*scale,76*scale),Texture2D.whiteTexture);
        string name=title?"圆 与 莫 比 乌 斯 环":names[shot.room];
        string label=title?"神殿环境重制     /     V0.2      ·      Unity 实机画面":
            $"R{shot.room+1:00}    /    {(shot.night?"深夜":"清晨")}    ·    {(shot.back?"反面":"正面")}    ·    侵蚀 D{shot.dirt}";
        GUI.color=type;
        GUI.Label(new Rect(left+25*scale,y-12*scale,1000*scale,74*scale),name,filmName);
        GUI.color=brass;
        GUI.Label(new Rect(left+26*scale,y+51*scale,1000*scale,41*scale),label,filmMeta);
        GUI.Label(new Rect(w-left-240*scale,y+51*scale,240*scale,41*scale),$"{takeIndex+1:00}  /  {takes.Count:00}",filmCount);
        float fade=title?.88f*(1-Mathf.SmoothStep(0,1,Mathf.Clamp01(u/.175f))):
                    takeIndex==takes.Count-1?Mathf.SmoothStep(0,1,Mathf.Clamp01((u-.76f)/.24f)):0;
        if(fade>0)
        {
            GUI.color=new Color(.003f,.006f,.012f,fade);
            GUI.DrawTexture(new Rect(0,0,w,h),Texture2D.whiteTexture);
        }
        GUI.color=old;
    }
}
