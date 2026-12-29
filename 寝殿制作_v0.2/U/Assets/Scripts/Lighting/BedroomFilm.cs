using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

// Continuous takes rendered by the shipping camera and URP. The proof records
// every transform and state. Frame rate here is playback time, not a benchmark.
public partial class LoopWalker
{
    bool TryBedroomFilm()
    {
        var directory=Option("-bedroomFilm");
        if(string.IsNullOrWhiteSpace(directory)) return false;
        int fps=int.TryParse(Option("-reelRate"),out int f)?Mathf.Clamp(f,1,60):60;
        int width=int.TryParse(Option("-reelWidth"),out int w)?Mathf.Clamp(w/16,40,240)*16:1920;
        if(SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null)
            throw new InvalidOperationException("Bedroom film requires the GPU.");
        touring=automated=true;
        hud=expanded=showDebug=showMarks=torch.enabled=false;
        routes.SetActive(false);
        Application.runInBackground=true;
        Directory.CreateDirectory(directory);
        StartCoroutine(EnvSession(Reel(directory,width,fps)));
        return true;
    }
    // Smooth C1 camera rails. Coordinates are measured in the front room;
    // portrait details on the reverse face deliberately use mirrored rails.
    static Vector3 Rail(Vector3 a,Vector3 b,Vector3 c,Vector3 d,float t)
    {
        float s=1-t;
        return s*s*s*a+3*t*s*s*b+3*t*t*s*c+t*t*t*d;
    }
    static void FilmLens(int shot,float u,out Vector3 p,out Vector3 aim,out float field)
    {
        float t=u*(.46f+u*(1.62f-1.08f*u));
        aim=Vector3.zero;
        switch(shot){
            case 0:
                // Rise off the carpet as the two candles frame the crown.
                p=Rail(new(-.02f,14.55f,-15.37f),new(-.01f,14.58f,-13.12f),new(.97f,14.61f,-10.69f),new(2.11f,14.57f,-9.00f),t);
                aim=Rail(new(0,15.27f,-4.39f),new(-.02f,15.79f,-4.32f),new(0,15.61f,-4.31f),new(-.09f,15.52f,-4.31f),t);
                field=Mathf.Lerp(53.5f,59,t);break;
            case 1:
                p=Rail(new(1.94f,14.55f,-9.49f),new(1.68f,14.60f,-10.45f),new(1.19f,14.57f,-10.94f),new(.32f,14.58f,-10.71f),t);
                aim=Rail(new(-.18f,16.45f,-4.35f),new(0,20.38f,-4.10f),new(.46f,22.52f,-5.97f),new(.09f,24.77f,-8.29f),t);
                field=Mathf.Lerp(62,89,t);break;
            case 2:
                p=Vector3.Lerp(new(.54f,14.74f,-10.45f),new(1.80f,14.54f,-9.84f),t);
                aim=Vector3.Lerp(new(.06f,13,-8.65f),new(.32f,13.12f,-8.42f),t);
                field=51;break;
            case 3:
                p=Rail(new(2.51f,14.93f,-4.16f),new(2.26f,14.87f,-4.52f),new(2.20f,14.82f,-5.03f),new(2.24f,14.77f,-5.48f),t);
                aim=Vector3.Lerp(new(.04f,14.19f,-3.75f),new(.28f,14.21f,-3.99f),t);
                field=41;break;
            case 4:
                p=Vector3.Lerp(new(3.76f,14.54f,-10.01f),new(4.30f,14.63f,-10.31f),t);
                aim=Vector3.Lerp(new(5.30f,13.96f,-11.27f),new(5.39f,13.81f,-11.21f),t);
                field=Mathf.Lerp(46,36,t);break;
            case 5:
                p=Vector3.Lerp(new(-4.27f,14.58f,-12.44f),new(-4.94f,14.35f,-12.29f),t);
                aim=Vector3.Lerp(new(-5.31f,14.22f,-11.34f),new(-5.28f,14.28f,-11.385f),t);
                field=44;break;
            case 6:
            case 7:
                p=Vector3.Lerp(new(-2.22f,14.59f,-7.16f),new(-2.15f,14.57f,-8.58f),t);
                aim=Vector3.Lerp(new(-4.98f,14.11f,-10.48f),new(-5.22f,14.08f,-11.12f),t);
                field=58;break;
            case 8:
                p=Vector3.Lerp(new(1.43f,14.07f,-14.73f),new(1.61f,13.95f,-15.07f),t);
                aim=Vector3.Lerp(new(1.62f,13.86f,-15.74f),new(1.65f,13.87f,-15.73f),t);
                field=37;break;
            default:
                p=Rail(new(-1.96f,14.52f,-9.25f),new(-1.63f,14.55f,-11.36f),new(0,14.61f,-11.39f),new(0,14.57f,-14.56f),t);
                aim=Vector3.Lerp(new(.19f,15.62f,-4.48f),new(0,15.90f,-4.61f),t);
                field=Mathf.Lerp(58,60,t);break;
        }
    }

    IEnumerator Reel(string dir,int width,int fps)
    {
        yield return null;
        int height=width/16*9,idx=0;
        var target = new RenderTexture(width,height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB)
            {name="冠下之室 · 摄影",useMipMap=false,antiAliasing=1};
        var request=new RenderPipeline.StandardRequest{destination=target};
        var before=view.targetTexture;
        var photo=new Texture2D(width,height,TextureFormat.RGB24,false);
        int prev=Time.captureFramerate;
        try {
            if(!target.Create())throw new IOException("未创建相机目标");
            Time.captureFramerate=fps;
            view.targetTexture=target;
            view.aspect=(float)width/height;
            using var table=new StreamWriter(new FileStream(Path.Combine(dir,"film.csv"),FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false));
            table.WriteLine("frame,shot,fps,night,back,dirt,time,x,y,z,qx,qy,qz,qw,vfov");
            var lengths=new int[]{6,5,3,4,4,3,2,2,3,5};
            for(int shot=0;shot<lengths.Length;shot++){
                bool night=shot<2 || shot>=6;
                bool back=shot>=7;
                int dirt=shot>=8?4:0;
                FrameRoom(0,night,back,dirt,3,false);
                int n=fps*lengths[shot];
                for(int j=0;j<n;j++){
                    S.CaptureTime=6f+(float)idx/fps;
                    float t=j/(float)Math.Max(1,n-1);
                    if(shot==6)t*=.5f;
                    if(shot==7)t=.5f+.5f*t;
                    FilmLens(shot,t,out var p,out var a,out var angle);
                    var q=Quaternion.LookRotation((a-p).normalized,Vector3.up);
                    TripodPose(p,q,angle);
                    int wait=j==0?9:1;
                    double timeout=Time.realtimeSinceStartupAsDouble+12;
                    do{
                        yield return null;
                        if(Time.realtimeSinceStartupAsDouble>timeout)throw new TimeoutException("reel "+idx);
                        if(!S.Ready)wait=7;
                        else wait--;
                    }while(wait>0);
                    yield return painted;
                    if(Application.isBatchMode)RenderPipeline.SubmitRenderRequest(view,request);
                    if(S.Back!=back||S.Dirt!=dirt||S.Night!=night||S.FSR||S.Quality!=3||torch.enabled||!S.Ready)
                        throw new InvalidOperationException("film settings "+idx);
                    EnvWriteFrame(target,photo,Path.Combine(dir,$"f{idx:D5}.jpg"));
                    table.WriteLine(FormattableString.Invariant($"{idx},{shot},{fps},{night},{back},{dirt},{S.CaptureTime:R},{p.x:R},{p.y:R},{p.z:R},{q.x:R},{q.y:R},{q.z:R},{q.w:R},{angle:R}"));
                    idx++;
                }
                table.Flush();
                Debug.Log($"R01_MOVIE shot={shot} end={idx}");
            }
        }finally{
            Time.captureFramerate=prev;
            view.targetTexture=before;
            target.Release();Destroy(target);Destroy(photo);
        }
        Debug.Log($"R01_MOVIE PASS {idx} frames {width}x{height} {fps} fps");
    }
}
