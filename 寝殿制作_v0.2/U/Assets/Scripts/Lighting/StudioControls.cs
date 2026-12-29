using System;
using UnityEngine;
public partial class LoopWalker
{
    LightDesk desk;
    Camera view;
    BenchCapture bench;
    Action<string,int> sendToDesk;
    string[] names;
    bool automated,expanded,tripod,resumeLock,showDebug;
    float fpsDisplay,averageTime;
    int averageCount;
    LightingStudio S=>T.Studio;
    static string Option(string name)
    {
        var a=Environment.GetCommandLineArgs();
        int i=Array.IndexOf(a,name);return i>=0&&i+1<a.Length?a[i+1]:null;
    }
    void OnDestroy()
    {
        desk?.Dispose();
        if(reelTitle)Destroy(reelTitle);if(reelText)Destroy(reelText);if(lowerShade)Destroy(lowerShade);
        if (rt) rt.Release();
    }
    void Lock(bool on)
    {
        Cursor.lockState=on?CursorLockMode.Locked:CursorLockMode.None;
        Cursor.visible=!on;
    }
    void OpenPanel(bool on)
    {
        if(on)resumeLock=Cursor.lockState==CursorLockMode.Locked;
        expanded=on;Lock(!on&&resumeLock);
    }
    void QuickSettings()
    {
        if(Input.GetKeyDown(KeyCode.F2))DeskAction("quality",(S.Quality+1)%4);
        if(Input.GetKeyDown(KeyCode.F3))DeskAction("fsr",S.FSR?0:1);
        if(Input.GetKeyDown(KeyCode.LeftBracket))DeskAction("dirt",S.Dirt-1);
        if(Input.GetKeyDown(KeyCode.RightBracket))DeskAction("dirt",S.Dirt+1);
        if(Input.GetKeyDown(KeyCode.F5)&&!automated)
        {
            string path=System.IO.Path.Combine(Application.persistentDataPath,"留影");
            System.IO.Directory.CreateDirectory(path);
            string file=System.IO.Path.Combine(path,$"R{room+1:00}_{DateTime.Now:yyyyMMdd_HHmmss_fff}.png");
            ScreenCapture.CaptureScreenshot(file);
            Debug.Log("已请求保存截图 "+file);
        }
    }
    int walkingRoom=-1;
    bool walkingFace,walkingCrouch;
    Vector3 walkingPosition,localEye;
    Quaternion bodyDirection,headDirection;
    void Viewpoint(bool on)
    {
        if(on==tripod)return;
        if(on)
        {
            walkingRoom=fly?-1:room;
            walkingFace=T.back;walkingCrouch=crouch;
            walkingPosition=transform.position;bodyDirection=transform.rotation;
            localEye=cam.localPosition;headDirection=cam.localRotation;
            Tripod(room);
            return;
        }
        // A mirrored prop may occupy the old footprint. A different room or
        // mirrored side therefore resumes at that room's tested landing.
        if(walkingRoom!=room||walkingFace!=T.back){Jump(room,false);return;}
        tripod=false;fly=false;crouch=walkingCrouch;vy=0;
        transform.SetPositionAndRotation(walkingPosition,bodyDirection);
        cam.localPosition=localEye;cam.localRotation=headDirection;
        view.fieldOfView=66;cc.enabled=true;walkingRoom=-1;
        Physics.SyncTransforms();
    }
    void Jump(int id,bool preserve=true)
    {
        if((uint)id>=15)return;
        if(preserve&&tripod){Tripod(id);return;}
        walkingRoom=-1;tripod=false;fly=false;hold=0;fade=0;crouch=false;tip=msg="";
        cam.localPosition=Vector3.up*1.50f;
        view.fieldOfView=66;
        Go(id);
    }
    void Tripod(int id)
    {
        cc.enabled=false;room=id;fly=false;vy=0;hold=0;fade=0;
        T.showAll=false;T.SetRoom(id);
        StudioViews.Get(id,T.back,out Vector3 eye,out Vector3 target,out float fov);
        transform.SetPositionAndRotation(eye,Quaternion.identity);
        cam.localPosition=Vector3.zero;
        cam.rotation=Quaternion.LookRotation(target-eye,Vector3.up);
        view.fieldOfView=fov;
        tripod=true;
    }
    void DeskAction(string key,int v)
    {
        bool on=v>0;
        switch(key)
        {
            case "night":S.Set(room,on,S.Dirt,S.Quality,S.FSR);break;
            case "quality":S.Set(room,S.Night,S.Dirt,v,S.FSR);break;
            case "fsr":S.Set(room,S.Night,S.Dirt,S.Quality,on);break;
            case "dirt":S.Set(room,S.Night,v,S.Quality,S.FSR);break;
            case "room":Jump(v);break;
            case "reset":Jump(room,false);break;
            case "tripod":Viewpoint(on);break;
            case "back":
                if(T.back!=on)
                {
                    if(tripod) {T.Flip();Tripod(room);}
                    else if(fly) T.Flip();
                    else {FlipHere(false);fade=0;}
                }
                break;
            case "torch":torch.enabled=on;S.ForRoom(room);break;
            case "hud":hud=on;break;
            case "fly":
                if(tripod)Jump(room,false);
                if(!on&&!Free(transform.position)) {Jump(room,false);break;}
                fly=on;cc.enabled=!on;vy=0;T.showAll=fly;T.SetRoom(room);break;
            case "close":OpenPanel(false);break;
            case "exit":Application.Quit();break;
        }
    }
    void FrameRoom(int id,bool night,bool back,int dirt,int quality,bool fsr)
    {
        if(T.back!=back)T.Flip();
        Tripod(id);
        S.Set(id,night,dirt,quality,fsr);
    }
}
