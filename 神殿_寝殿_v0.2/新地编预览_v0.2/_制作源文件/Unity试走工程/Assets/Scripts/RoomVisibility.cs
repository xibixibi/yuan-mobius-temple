using System;
using UnityEngine;

// Conservative portal bounds for the audited V0.2 shell. The authored room
// mask is authoritative. This second pass only removes renderers which cannot
// project through an intervening opening, whatever direction the player faces.
public partial class TempleLoop
{
    struct Door
    {
        public float s, y, half;
        public Door(float station, float floor, float radius=1.55f)
        { s=station; y=floor; half=radius; }
    }

    static readonly Door[] Upper={
        default,new(16.5f,13),new(27.5f,13),new(45.5f,8),
        new(62.5f,8),new(78.5f,8),new(118.5f,8)
    };
    static Door Gate(int a,int b)
    {
        if(a<=7&&b<=7)return Upper[a<b?a:a-1];
        if(a==7&&(b==8||b==11))return new(118.5f,0);
        if(a==8&&b==7)return new(118.5f,0);
        if(a==8&&(b==10||b==11))return new(92.5f,0);
        if(a==11&&(b==7||b==8))return new(92.5f,0);
        if(a==11&&(b==10||b==9||b==15))return new(67.5f,0);
        if(a==10&&(b==8||b==11))return new(67.5f,0);
        if(a==10&&(b==4||b==9||b==12))return new(57.5f,3.2f);
        if(a==9&&(b==10||b==11||b==15))return new(57.5f,3.2f);
        if(a==9&&(b==12||b==14))return new(45.5f,3.2f);
        if(a==12&&(b==4||b==9||b==10))return new(45.5f,3.2f);
        if(a==15&&(b==13||b==14))return new(49.2f,-5.5f);
        if(a==13&&(b==15||b==10))return new(43,-5.5f);
        if(a==3&&b==9)return Upper[3];
        if(a==5&&b==9)return Upper[4];
        return default;
    }
    static bool Beyond(float low,float high,float t0,float t1,float left,float right)
    {
        return low*(low<0?t1:t0)>right || high*(high>0?t1:t0)<left;
    }
    static bool Hidden(Door gate,int a,int b,Vector3 eye,Bounds box)
    {
        Vector3 low=box.min,high=box.max;
        if(a==6&&b==8)return high.y<7.24f;
        if(a==8&&b==6)return low.y>7.60f;
        if(a==1&&b==14 || a==14&&b==1)
        {
            // Both ends of the well are narrow. Clip at the far end. No
            // culling of the shaft, the grille, or either part of its curb.
            float plane=a==1?-1.52f:12.85f;
            float t=Mathf.Abs(plane-eye.y);
            float h0=a==1?eye.y-high.y:low.y-eye.y;
            if(t<1.4f||h0<t+.30f)return false;
            float t0=t/(h0+box.size.y),t1=t/h0;
            bool x=Beyond(low.x-eye.x,high.x-eye.x,t0,t1,-1.58f-eye.x,1.58f-eye.x);
            bool z=Beyond(low.z-eye.z,high.z-eye.z,t0,t1,-10.1f-eye.z,-6.9f-eye.z);
            return x||z;
        }
        if(gate.s==0)return false;
        float signed=gate.s+eye.z,depth=Mathf.Abs(signed);
        if(depth<1.45f)return false;
        float front=signed>0?eye.z-high.z:low.z-eye.z;
        if(front<depth+.16f)return false;
        // Nearest returns can still cast through the door even when the
        // camera cannot see them. Point-light range never exceeds 5 m.
        if(front<depth+5.2f&&low.x<6.5f&&high.x>-6.5f&&low.y<gate.y+9&&high.y>gate.y-5)return false;
        float tn=depth/(front+box.size.z),tf=depth/front;
        if(Beyond(low.x-eye.x,high.x-eye.x,tn,tf,-gate.half-eye.x,gate.half-eye.x))return true;
        // Water reflections have another eye height. Use horizontal clipping
        // only in these rooms, including the gate above the waterfall.
        if(a==2||a==13||a==14)return false;
        return Beyond(low.y-eye.y,high.y-eye.y,tn,tf,gate.y-.42f-eye.y,gate.y+4.57f-eye.y);
    }
    readonly Bounds[][] shellBounds=new Bounds[15][];
    readonly bool[][] shellOff=new bool[15][];
    Vector3 clippedFrom;
    int clippedRoom=-1;
    bool clipDirty=true,rebuildBounds=true;
    bool skipPortals;

    void PrepareVisibility()
    {
        skipPortals=Array.IndexOf(Environment.GetCommandLineArgs(),"-envNoPortals")>=0;
        for(int j=0;j<15;j++)
        {
            if(pieces[j]==null)continue;
            shellBounds[j]=new Bounds[pieces[j].Length];
            shellOff[j]=new bool[pieces[j].Length];
        }
    }
    public void TrimOccluded(Vector3 eye,bool ready)
    {
        if(skipPortals || previousMask<0)return;
        int selected=showAll||!ready?-1:currentRoom;
        if(!clipDirty && selected==clippedRoom &&
                (selected<0 || (clippedFrom-eye).sqrMagnitude<.0144f))return;
        for(int j=0;j<15;j++)
        {
            if(pieces[j]==null)continue;
            if(rebuildBounds)
                for(int k=0;k<pieces[j].Length;k++)shellBounds[j][k]=pieces[j][k].bounds;
            if((previousMask&(1<<j))==0)continue;
            var gate=selected<0||selected==j?default:Gate(selected+1,j+1);
            for(int k=0;k<pieces[j].Length;k++)
            {
                bool clip=selected>=0&&j!=selected&&Hidden(gate,selected+1,j+1,eye,shellBounds[j][k]);
                if(shellOff[j][k]==clip && !clipDirty)continue;
                pieces[j][k].forceRenderingOff=clip;
                shellOff[j][k]=clip;
            }
        }
        clipDirty=rebuildBounds=false;
        clippedFrom=eye;
        clippedRoom=selected;
    }
}
