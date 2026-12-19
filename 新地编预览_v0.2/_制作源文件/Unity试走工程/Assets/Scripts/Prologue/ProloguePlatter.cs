using UnityEngine;

public sealed partial class PrologueStill
{
    Material wool, red, ruby, wine, lightWool, edge, leather, shadow, creamy, creamShadow, amber;
    Material rim, brass, flat, pad, darkTable, wax, carbon, ivory, fire, ember;
    Shader lit, solid;
    Material Finish(string name, int color, Texture map=null,float gloss=.07f,float metal=0,bool unlit=false)
    {
        var m = Keep(new Material(unlit ? solid : lit){name = name});
        m.SetColor("_BaseColor",Tint(color));
        if (map) m.SetTexture("_BaseMap",map);
        if (!unlit)
        {
            m.SetFloat("_Smoothness",gloss);
            m.SetFloat("_Metallic",metal);
        }
        return m;
    }
    static Vector3 Offset(int s) => V(s*.626f,0,-s*.215f);
    static float Yaw(int s) => s == -1 ? 32f : 24f;

    sealed class Swatches
    {
        public readonly System.Random random=new System.Random(1709);
        public Color32[] fibres,cloth,metal,velvet,wood,beeswax;
    }

    static System.Threading.Tasks.Task<Swatches> pending;

    // 由主线程在启动时调用。后台仅生成像素，PerlinNoise 由 Unity 标为线程安全。
    // 沿用同一随机序列，纹理之后的针脚和烛火也与同步创建时一致。
    public static void Prewarm()
    {
        if(pending==null) pending=System.Threading.Tasks.Task.Run(PaintSwatches);
    }

    static Swatches PaintSwatches()
    {
        var data=new Swatches();
        float RandomFloat(float min,float max)=>min+(max-min)*(float)data.random.NextDouble();
        data.fibres=Pixels(256,256,(x,y)=>{
            float stripe = .068f*Mathf.Sin(Tau*(x*21+y*5+Mathf.Sin(y*Tau)*.17f));
            float speck = .022f*Mathf.Sin(Tau*(x*39-y*17));
            return Gray(RandomFloat(.71f,1.02f)+stripe+speck);
        });
        data.cloth=Pixels(512,128,(u,v)=>{
            float low=Mathf.SmoothStep(.40f,1,Mathf.Clamp01(v*4));
            float faded=Mathf.PerlinNoise(u*24,v*9);
            float nap=Mathf.Sin((u*103 + Mathf.Sin(v*58)*.13f)*Tau);
            return Gray(low*(.58f+faded*.35f+nap*.045f+RandomFloat(-.09f,.09f)));
        });
        data.metal=Pixels(256,256,(x,y)=>Gray(.66f+.34f*Mathf.PerlinNoise(x*12,y*8)
            +.036f*Mathf.Sin(y*Tau*73)+RandomFloat(-.055f,.055f)));
        float sa=Mathf.Sin(Yaw(-1)*Mathf.Deg2Rad), ca=Mathf.Cos(Yaw(-1)*Mathf.Deg2Rad);
        float sb=Mathf.Sin(Yaw(1)*Mathf.Deg2Rad), cb=Mathf.Cos(Yaw(1)*Mathf.Deg2Rad);
        float Shade(float dx,float dz,float cos,float sin)
        {
            float x=(dx*cos-dz*sin)/.528f;
            float y=(dx*sin+dz*cos)/1.078f;
            float r=Mathf.Sqrt(x*x+y*y);
            return .15f+.58f*Mathf.SmoothStep(0,1,(r-.87f)*3.1f)+.27f*Mathf.SmoothStep(0,1,(r-1.02f)*1.29f);
        }
        data.velvet=Pixels(512,384,(u,v)=>{
            float x=(u-.5f)*4.4f, z=(v-.5f)*3.42f;
            float weave=Mathf.Sin(u*Tau*167)*Mathf.Sin(v*Tau*188);
            float dim=Shade(x+.626f,z-.215f,ca,sa)*Shade(x-.626f,z+.215f,cb,sb);
            float folds = Mathf.Sin(z*12+x*7+.56f*Mathf.Sin(z*13));
            return Gray(dim*(RandomFloat(.72f,.96f)+.045f*weave+.063f*folds));
        });
        data.wood=Pixels(512,256,(u,v)=>{
            float x=(u-.5f)*12, z=(v-.5f)*10;
            float ring=Mathf.Sqrt(x*x/5.71f+z*z/3.27f);
            float d=Mathf.SmoothStep(.08f,.95f,(ring-.76f)*2);
            float grain=Mathf.PerlinNoise(u*5,v*64);
            float line=Mathf.Sin((v*46+Mathf.Sin(16*u+grain))*Tau);
            float pool=Mathf.SmoothStep(.11f,.83f,(z+3.3f)*.74f)*Mathf.SmoothStep(.04f,1,(3.4f-z)*.56f);
            return Gray(d*pool*(.46f+.45f*grain+line*.042f+RandomFloat(-.07f,.07f)));
        });
        data.beeswax=Pixels(128,128,(x,y)=>Gray(.83f+.17f*Mathf.PerlinNoise(x*7,y*4)));

        return data;
    }

    void PrepareMaterials()
    {
        lit=Shader.Find("Universal Render Pipeline/Lit");
        solid=Shader.Find("Universal Render Pipeline/Unlit");
        var work=pending;
        pending=null;
        var data=work==null ? PaintSwatches() : work.GetAwaiter().GetResult();
        rng=data.random;
        var fibres=Upload("起绒",256,256,data.fibres);
        var cloth=Upload("褪色羊毛",512,128,data.cloth);
        wool=Finish("绒底",0x986365,cloth);
        red=Finish("绛纱",0x9e6059,fibres);
        ruby=Finish("浅绛",0xab7169,fibres);
        wine=Finish("暗绛",0x8a504b,fibres);
        lightWool=Finish("绒毛",0xd59f88,fibres);
        edge=Finish("暗线",0x643838,fibres);
        leather=Finish("鞋底",0x411f22,cloth);
        shadow=Finish("内衬",0x341a25,cloth);
        creamy=Finish("本色羊毛",0xe9d0a6,fibres);
        creamShadow=Finish("旧棉线",0xa9825e,cloth);
        amber=Finish("赭黄绣线",0xd9a268,fibres);
        var metal=Upload("旧铜",256,256,data.metal);
        rim=Finish("铜沿",0xcf9359,metal,.43f,.67f);
        brass=Finish("奉献盘",0x835633,metal,.36f,.6f);
        flat=Finish("錾花",0x433337,metal,.33f,.68f);
        var velvet=Upload("丝绒衬布",512,384,data.velvet);
        pad=Finish("盘衬",0x324151,velvet,.08f);
        var wood=Upload("暗木纹",512,256,data.wood);
        darkTable=Finish("祭桌",0x453437,wood);
        var beeswax=Upload("蜂蜡",128,128,data.beeswax);
        wax=Finish("烛泪",0xae7957,beeswax,.18f);
        carbon=Finish("烛芯",0x25181a);
        ivory=Finish("烛心",0xffefbf,null,0,0,true);
        fire=Finish("烛光",0xffb75d,null,0,0,true);
        ember=Finish("余烬",0xf4af62,null,0,0,true);
    }

    void MakeTray()
    {
        // 桌面和盘衬的接触暗部按两只鞋的位置烘在纹理内，避开运行时阴影开销。
        Add(V(-12,-.25f,-5),-.5f,0); Add(V(-12,-.25f,5),-.5f,1);
        Add(V(12,-.25f,5),1.5f,1); Add(V(12,-.25f,-5),1.5f,0);
        Add(V(-12,-.25f,16),-.5f,1); Add(V(12,-.25f,16),1.5f,1);
        Surface(darkTable).AddRange(new[]{0,1,2,0,2,3,1,4,5,1,5,2});
        Lathe(brass,Vector3.zero,new[]{0f,-.245f,1.69f,-.245f,1.94f,-.22f,2.11f,-.147f,
            2.23f,-.084f,2.34f,-.038f,2.405f,.002f,2.427f,.048f,2.423f,.071f,
            2.387f,.088f,2.366f,.065f,2.34f,.04f,2.08f,.028f,2f,.021f,1.9f,-.044f,0,-.049f},.776f,180);
        Hoop(rim,2.394f,1.859f,.078f,.026f);
        Hoop(flat,2.291f,1.778f,.044f,.018f);
        Hoop(rim,2.314f,1.796f,.05f,.009f);
        Hoop(rim,2.205f,1.711f,.045f,.007f);
        Hoop(rim,2.087f,1.618f,.039f,.014f);
        Hoop(brass,1.986f,1.543f,.016f,.012f);
        for(int i=0;i<128;i++)
        {
            float a=Tau*i/128;
            Bead(i%4==0 ? rim : brass,V(2.35f*Mathf.Cos(a),.057f,1.823f*Mathf.Sin(a)),V(.024f,.021f,.024f),8);
        }
        var p=new Vector3[577];
        for(int side=-1;side<=1;side+=2)
        {
            for(int j=0;j<p.Length;j++)
            {
                float a=Tau*j/(p.Length-1), r=2.144f+side*.04f*Mathf.Cos(48*a);
                p[j]=V(r*Mathf.Cos(a),.039f,.776f*r*Mathf.Sin(a));
            }
            Thread(rim,p,.007f,5);
        }
        for(int i=0;i<48;i++)
        {
            float a=Tau*i/48;
            Bead(rim,V(2.144f*Mathf.Cos(a),.039f,1.664f*Mathf.Sin(a)),V(.015f,.012f,.015f),8);
        }
        // 由外向内逐环铺衬布，盘沿留出雕花的位置。
        for(int j=0;j<=32;j++)
        {
            float r=2.02f*(1-j/32f);
            for(int i=0;i<=160;i++)
            {
                float a=i*Tau/160, x=r*Mathf.Cos(a), z=r*.776f*Mathf.Sin(a);
                float y=(.005f*Mathf.Sin(8*x+6*z)+.003f*Mathf.Sin(19*z+4*x))*(r/2)-.006f;
                if (j==0) y=-.025f;
                Add(V(x,y,z),x/4.4f+.5f,z/3.42f+.5f);
            }
            if (j>0) Strip(pad,160);
        }
        Flush("奉献盘 · 暗纹与丝绒");
    }
}
