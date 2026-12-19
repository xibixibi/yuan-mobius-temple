using UnityEngine;
using UnityEngine.Rendering;
using System.Collections.Generic;

public sealed partial class PrologueStill
{
    Light key;
    Mesh quad;
    Transform veil;
    Material pool, corona, nimbus, spark;
    struct Wick
    {
        public Transform flame, bloom, glow, haze, waxScatter;
        public float seed;
    }
    struct Mote
    {
        public Transform sprite;
        public Vector3 origin;
        public float seed, width;
    }
    readonly List<Wick> candles=new List<Wick>();
    readonly List<Mote> dust=new List<Mote>();

    Material Glow(string label, int color, float power)
    {
        var m=Keep(new Material(Shader.Find("Yuan/Beam")) { name=label });
        m.SetColor("_Color",Tint(color));
        m.SetFloat("_Power",power);
        m.SetFloat("_Disc",1);
        return m;
    }
    Transform Billboard(Material material)
    {
        var t=Child(material.name);
        t.gameObject.AddComponent<MeshFilter>().sharedMesh=quad;
        var r=t.gameObject.AddComponent<MeshRenderer>();
        r.sharedMaterial=material;
        r.shadowCastingMode=ShadowCastingMode.Off;
        r.receiveShadows=false;
        return t;
    }
    void SetBillboards()
    {
        quad=Keep(new Mesh { name="烛光柔边" });
        quad.vertices=new[]{V(-.5f,-.5f,0),V(-.5f,.5f,0),V(.5f,.5f,0),V(.5f,-.5f,0)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.colors=new[]{Color.white,Color.white,Color.white,Color.white};
        quad.triangles=new[]{0,1,2,0,2,3};
        quad.RecalculateNormals();
        quad.UploadMeshData(true);
        pool=Glow("烛焰",0xffcf87,1.8f);
        corona=Glow("烛光",0xff9d44,.46f);
        nimbus=Glow("暖雾",0xff8737,.073f);
        spark=Glow("浮尘",0xffd39b,.29f);
        // 暗角和镜头共用位姿。画底只压暗桌面，标题及对白由上层界面绘制。
        var overlay=Shader.Find("UI/Default");
        if(!overlay) return;
        var falloff=Map("暗角",192,108,(x,y)=>{
            float u=(x-.5f)*2,v=(y-.58f)*2;
            float sides=Mathf.SmoothStep(0,.87f,(u*u+v*v-.17f)*.62f);
            float lower=Mathf.SmoothStep(0,.94f,(.32f-y)*4.3f);
            byte alpha=(byte)(255*(1-(1-sides)*(1-lower)));
            return new Color32(6,5,12,alpha);
        });
        falloff.wrapMode=TextureWrapMode.Clamp;
        var cover=Keep(new Material(overlay) { name="暗角",renderQueue=3510 });
        cover.mainTexture=falloff;
        veil=Billboard(cover);
    }
    void Candle(float x,float z,float height,float r)
    {
        Vector3 p=V(x,-.25f,z);
        Lathe(brass,p,new[]{0f,0,1.36f*r,0,1.62f*r,.037f,1.68f*r,.071f,1.66f*r,.087f,1.52f*r,.092f,1.35f*r,.055f,0,.042f});
        Lathe(rim,p,new[]{1.652f*r,.064f,1.704f*r,.073f,1.68f*r,.086f,1.64f*r,.09f});
        Lathe(wax,p,new[]{0f,.04f,r*.9f,.04f,r,.07f,r,height-.05f,r*.975f,height-.012f,
            r*.89f,height+.002f,r*.69f,height-.013f,r*.47f,height-.038f,0,height-.052f});
        for(int i=0;i<15;++i)
        {
            float a=(i+RandomFloat(-.2f,.2f))*Tau/15;
            float w=RandomFloat(.010f,.031f);
            float d=RandomFloat(.05f,height*.66f);
            var along=V(Mathf.Cos(a),0,Mathf.Sin(a));
            var drip=p+(r-.004f)*along+U*(height-.022f);
            var end=drip-d*U+Z*RandomFloat(-.007f,.007f);
            Thread(wax,new[]{drip-along*.028f,drip-.012f*along+.004f*U,drip,drip-.024f*U,end},w,9,.54f);
            Bead(wax,end,V(w*.69f,w*.96f,w*.69f),10);
        }
        var wick=p+U*(height-.038f);
        Thread(carbon,new[]{wick,wick+.07f*U,wick+.082f*U-.014f*X},.009f,8);
        Bead(ember,wick+.082f*U-.014f*X,V(.01f,.013f,.01f));
        Flush("奉献烛 · 蜡泪");
        Lathe(fire,Vector3.zero,new[]{0f,0,.029f,.012f,.042f,.038f,.044f,.074f,.037f,.113f,.012f,.181f,0,.225f},.82f,24);
        Lathe(ivory,-Z*.019f,new[]{0f,.01f,.027f,.024f,.033f,.052f,.024f,.094f,0,.162f},.91f,24);
        var flame=Flush("烛芯");
        flame.localPosition=wick+.064f*U;
        candles.Add(new Wick{flame=flame,bloom=Billboard(pool),glow=Billboard(corona),haze=Billboard(nimbus),
            waxScatter=Billboard(corona),seed=RandomFloat(0,Tau)});
    }
    void Face(Transform item,Vector3 p,float width,float height)
    {
        item.localPosition=p;
        item.localRotation=view.transform.rotation;
        item.localScale=V(width,height,1);
    }
    Light Source(Vector3 p, int color, float power, float reach)
    {
        var t=Child("烛照");
        t.localPosition=p;
        var l=t.gameObject.AddComponent<Light>();
        l.type=LightType.Point;
        l.cullingMask=1<<Layer;
        l.shadows=LightShadows.None;
        l.range=reach;
        l.color=Tint(color);
        l.intensity=power;
        return l;
    }
    void SetLights()
    {
        SetBillboards();
        Candle(-2.62f,.58f,.93f,.196f);
        Candle(-2.18f,1.38f,.39f,.146f);
        Candle(2.21f,1.07f,.77f,.191f);
        for(int i=0;i<52;i++)
        {
            var p=V(RandomFloat(-3,3),RandomFloat(.066f,1.65f),RandomFloat(-1.63f,2.39f));
            dust.Add(new Mote{sprite=Billboard(spark),origin=p,seed=RandomFloat(0,Tau),width=RandomFloat(.009f,.026f)});
        }
        key=Source(V(-2.68f,1.32f,.14f),0xffbd72,8.6f,7);
        Source(V(1.82f,1.19f,1.71f),0xffc789,8,5);
        Source(V(.53f,2.45f,-2.65f),0xced4df,5.7f,6);
    }
    void MoveLight(float time,bool gentle)
    {
        float motion=gentle?.22f:1;
        key.intensity=8.6f+motion*(.27f*Mathf.Sin(time*3.31f)+.17f*Mathf.Sin(time*7.82f));
        var back=-view.transform.forward;
        foreach(var candle in candles)
        {
            float f=motion*(Mathf.Sin(time*4+candle.seed)+.47f*Mathf.Sin(time*7.9f+2*candle.seed));
            candle.flame.localRotation=Quaternion.Euler(0,0,5+f*3);
            candle.flame.localScale=V(1,1+.043f*f,1);
            var p=candle.flame.localPosition+U*(.082f+.004f*f)-X*(.008f+.003f*f)+back*.073f;
            Face(candle.bloom,p,.217f,.365f+.026f*f);
            Face(candle.glow,p,.75f+.024f*f,.81f+.015f*f);
            Face(candle.haze,p,2.62f,2.65f+.08f*f);
            Face(candle.waxScatter,p+back*.19f-U*.23f,.52f,.58f);
        }
        foreach(var mote in dust)
        {
            float g=mote.seed+time*.58f;
            var p=mote.origin+motion*V(.065f*Mathf.Sin(g),.017f*time+.023f*Mathf.Sin(g*1.74f),.041f*Mathf.Cos(g));
            float size=mote.width*(.78f+.22f*Mathf.Sin(2*g));
            Face(mote.sprite,p,size,size);
        }
        if(veil)
        {
            float height=.41f*Mathf.Tan(view.fieldOfView*Mathf.Deg2Rad*.5f);
            Face(veil,view.transform.position-Stage-back*.20f,height*view.aspect,height);
        }
    }
}
