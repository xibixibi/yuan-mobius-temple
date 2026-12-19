using System;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// 厨房只调整造型与姿态。交互点、碰撞和照明都留在原位置。
internal sealed class RelicRoomDetail : IDisposable
{
    internal Transform stand, chest, head, eyes, iris, sleeve, arm;
    internal Texture2D faceColour, weave;
    internal Vector3 rest;
    bool initial, waiting;
    float attention, look, tilt=13f, elapsed=2;
    int frame=-1;

    internal void LampOnTable(bool onTable)
    {
        if(initial && waiting && !onTable)elapsed=0;
        initial=true;
        waiting=onTable;
    }

    internal void Step(bool inKitchen, Vector3 eye)
    {
        if(!inKitchen || !stand || (eye-stand.position).sqrMagnitude>76f)
        {
            elapsed=2;
            return;
        }
        if(frame==Time.frameCount)return;
        frame=Time.frameCount;
        float dt=Mathf.Min(.08f,Time.deltaTime);
        float t=Time.time;
        elapsed+=dt;
        // 在厨娘的局部坐标中求视线，连同父级的主环镜像一起换向。
        Vector3 gaze=stand.InverseTransformPoint(eye)-new Vector3(0,1.456f,.09f);
        float distance=gaze.magnitude;
        float front=Mathf.SmoothStep(0,1,(gaze.z/Mathf.Max(.1f,distance)+.16f)*2.7f);
        float near=Mathf.SmoothStep(0,1,(5.1f-distance)*.49f)*front;
        float smooth=1-Mathf.Exp(-dt*4.6f);
        attention=Mathf.Lerp(attention,near,smooth);
        float azimuth=Mathf.Atan2(gaze.x,gaze.z)*Mathf.Rad2Deg;
        float pitch=-Mathf.Atan2(gaze.y,new Vector2(gaze.x,gaze.z).magnitude)*Mathf.Rad2Deg;
        look=Mathf.Lerp(look,Mathf.Clamp(azimuth,-24,24)*attention,smooth);
        tilt=Mathf.Lerp(tilt,Mathf.Lerp(13f,Mathf.Clamp(pitch,-7,10),attention),smooth);
        float breath=Mathf.Sin(t*1.54f)+.21f*Mathf.Sin(2.88f*t);
        // 灯在案台近沿。手掌先朝外摊开，再随着轻轻一点头收回。
        float send=Mathf.SmoothStep(0,1,elapsed/.23f)*Mathf.SmoothStep(1,0,(elapsed-.26f)/.67f);
        float nod=Mathf.SmoothStep(0,1,elapsed/.43f)*Mathf.SmoothStep(1,0,(elapsed-.44f)/.62f);
        float draw=waiting?0:Mathf.SmoothStep(0,1,(elapsed-.39f)/.7f);
        chest.localPosition=rest+Vector3.up*(.0027f*breath-.006f*send);
        chest.localRotation=Quaternion.Euler(.6f+.34f*breath+2.9f*send,look*.16f,-.7f+.23f*breath);
        head.localRotation=Quaternion.Euler(tilt+3f*nod-.24f*breath,look*.82f,1.2f-.039f*look);
        float phase=Mathf.Repeat(t+.6f,4.73f);
        float blink=Mathf.SmoothStep(0,1,phase/.078f)*Mathf.SmoothStep(1,0,(phase-.078f)/.11f);
        eyes.localScale=new Vector3(1,Mathf.Lerp(.62f,.88f,attention)*(1-.94f*blink),1);
        iris.localPosition=new Vector3(.00145f*Mathf.Clamp((azimuth-look)*.053f,-1,1)*attention,0,0);
        sleeve.localRotation=Quaternion.Euler(-5.4f*attention-11f*send+8.5f*draw,-3f*send,0);
        arm.localRotation=Quaternion.Euler(2.7f*attention+5.1f*send+2.2f*draw,8f*send,6f*attention+8f*send-11f*draw);
    }

    public void Dispose()
    {
        if(faceColour) Object.Destroy(faceColour);
        if(weave) Object.Destroy(weave);
    }
}

internal sealed partial class RelicArt
{
    M blouse, bib, cap, stitch, complexion, skin, knit, grey, ash, darkHair, crease, lip, whites, brown, lash, blush;
    static readonly Vector3 Waist=P(0,1.014f,0), Face=P(0,1.467f,.071f);
    static readonly Vector3 Shoulder=P(-.178f,1.227f,.014f), Elbow=P(-.237f,1.009f,.137f);
    M Dye(string name,int hex,Texture2D fabric=null,float gloss=.115f)
    {
        M id=(M)palette.Count;
        var m=new Material(Shader.Find("Universal Render Pipeline/Lit")) { name="厨娘 · "+name };
        m.SetColor("_BaseColor",Tint(hex));
        if(fabric)m.SetTexture("_BaseMap",fabric);
        m.SetFloat("_Smoothness",gloss);
        palette.Add(m);
        return id;
    }

    // 固定种子的像素可以跨旅程复用。后台只做数值运算，创建原生材质和网格仍在主线程。
    static Task<(Color32[] weave,Color32[] face)> cloth;
    internal static void PrewarmKitchen()
    {
        if (cloth == null) cloth = Task.Run(CookPixels);
    }

    static (Color32[] weave,Color32[] face) CookPixels()
    {
        var rng=new System.Random(16);
        var fabric=Raster(192,192,(u,v)=>{
            float grain=(float)rng.NextDouble();
            float warp=Mathf.Sin(TAU*68*u)*Mathf.Sin(TAU*64*v);
            byte tone=(byte)Mathf.Clamp(218+15*warp+15*grain+25*Mathf.PerlinNoise(u*8,v*8),0,255);
            return new Color32(tone,tone,tone,255);
        });
        return (fabric,Raster(224,256,FaceColour));
    }

    static Color32[] Raster(int w,int h,Func<float,float,Color32> compute)
    {
        var colors=new Color32[w*h];
        for(int j=0;j<h;++j)
            for(int i=0;i<w;++i)colors[j*w+i]=compute((i+.5f)/w,(j+.5f)/h);
        return colors;
    }

    static Texture2D Textile(string name,int w,int h,Color32[] colors)
    {
        var map=new Texture2D(w,h,TextureFormat.RGBA32,true){name=name,filterMode=FilterMode.Trilinear,anisoLevel=4};
        map.SetPixels32(colors);
        map.Apply(true,true);
        return map;
    }
    Transform Cut(string name,Transform parent,Vector3 pivot,Vector3 local,Action make,bool faceMap=false)
    {
        vertices.Clear();faces.Clear();
        make();
        var uv=new Vector2[vertices.Count];
        for(int i=0;i<vertices.Count;++i)
        {
            var p=vertices[i];
            uv[i]=faceMap ? new Vector2(.5f+p.x/.206f,.5f+p.y/.244f)
                : new Vector2(p.x*2.44f+p.z*1.53f,p.y*2.5f+p.z*.49f);
            vertices[i]=p-pivot;
        }
        var mesh=new Mesh{name=name};
        if(vertices.Count>=65000)mesh.indexFormat=IndexFormat.UInt32;
        mesh.SetVertices(vertices);
        mesh.uv=uv;
        mesh.subMeshCount=faces.Count;
        var materials=new Material[faces.Count];
        int index=0;
        foreach(var pair in faces)
        {
            mesh.SetTriangles(pair.Value,index,false);
            materials[index++]=palette[(int)pair.Key];
        }
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
        mesh.UploadMeshData(true);
        meshes.Add("厨房 · "+name,mesh);
        var obj=new GameObject(name);
        obj.transform.SetParent(parent,false);
        obj.transform.localPosition=local;
        obj.AddComponent<MeshFilter>().sharedMesh=mesh;
        var renderer=obj.AddComponent<MeshRenderer>();
        renderer.shadowCastingMode=ShadowCastingMode.Off;
        renderer.sharedMaterials=materials;
        vertices.Clear();
        faces.Clear();
        return obj.transform;
    }

    internal RelicRoomDetail Kitchen(Transform stand)
    {
        var actor=new RelicRoomDetail{stand=stand,rest=Waist};
        if (cloth == null || cloth.IsFaulted || cloth.IsCanceled) cloth = Task.FromResult(CookPixels());
        var pixels = cloth.GetAwaiter().GetResult();
        actor.weave=Textile("粗棉布",192,192,pixels.weave);
        actor.faceColour=Textile("脸部明暗",224,256,pixels.face);
        actor.faceColour.wrapMode=TextureWrapMode.Clamp;
        blouse=Dye("暖灰布裙",0x6b615f,actor.weave);
        bib=Dye("围裙",0x9c9087,actor.weave);
        cap=Dye("软布巾",0xb2aaa0,actor.weave);
        knit=Dye("亚麻收边",0x786357,actor.weave);
        stitch=Dye("本色捻线",0xe0c59e);
        grey=Dye("银丝",0x928f99);
        ash=Dye("花白鬓发",0x625b62);
        darkHair=Dye("挽髻",0x393238);
        crease=Dye("褶影",0x503032);
        lip=Dye("唇色",0x82413d);
        whites=Dye("眼白",0x756965,null,.09f);
        brown=Dye("眼珠",0x4b3028,null,.36f);
        lash=Dye("眼睫",0x2a2023);
        skin=Dye("手",0x896556);
        blush=Dye("血色",0x995b50);
        complexion=Dye("面容",0xffffff,actor.faceColour);
        Cut("旧围裙",stand,O,O,Apron);
        actor.chest=Cut("衣襟",stand,Waist,Waist,Blouse);
        actor.sleeve=Cut("卷起的袖子",actor.chest,Shoulder,Shoulder-Waist,()=>Sleeve(Shoulder,Elbow));
        actor.arm=Cut("递灯",actor.sleeve,Elbow,Elbow-Shoulder,()=>Forearm(Elbow,P(-.157f,.936f,.378f),false));
        actor.head=Cut("神情",actor.chest,O,Face-Waist,Features,true);
        Cut("绾髻与布巾",actor.head,O,O,Headscarf);
        var center=P(0,-.009f,0);
        actor.eyes=Cut("眼睑",actor.head,center,center,EyeLids);
        actor.iris=Cut("烛影",actor.eyes,center,O,Irises);
        return actor;
    }

    void Filament(M dye,float start,float end,Vector3 a,Vector3 b,Vector3 c,int steps=8,int n=6)
    {
        var x=O;
        for(int j=0;j<=steps;j++)
        {
            float t=(float)j/steps;
            Vector3 p=(1-t)*(1-t)*a+2*(1-t)*t*b+t*t*c;
            var along=Vector3.Lerp(b-a,c-b,t).normalized;
            if(j==0)x=Mathf.Abs(along.y)<.85f?U:R;
            var z=Vector3.Cross(x,along).normalized;
            x=Vector3.Cross(along,z);
            float r=Mathf.Lerp(start,end,t);
            for(int k=0;k<n;k++)
            {
                float theta=TAU*k/n;
                vertices.Add(p+(x*Mathf.Cos(theta)+z*Mathf.Sin(theta))*r);
            }
            if(j>0)Join(dye,n);
        }
    }

    void Fabric(M dye,int cols,int rows,Func<float,float,Vector3> sample)
    {
        if(!faces.TryGetValue(dye,out var indices))faces.Add(dye,indices=new System.Collections.Generic.List<int>());
        for(int j=0;j<=rows;++j)
        {
            for(int i=0;i<=cols;++i)
            {
                vertices.Add(sample((float)i/cols,(float)j/rows));
                if(i==0||j==0)continue;
                int d=vertices.Count-1,b=d-cols-1,a=b-1;
                indices.Add(a);indices.Add(d);indices.Add(b);
                indices.Add(a);indices.Add(d-1);indices.Add(d);
            }
        }
    }

    void Apron()
    {
        Vector3 Napron(float a,float t)
        {
            float q=1-t;
            float radius=.18f+.148f*q+.014f*Mathf.Sin(t*Mathf.PI);
            float f=(1-2*a)*(1.06f+.19f*t);
            float fold=(.014f-.007f*t)*Mathf.Sin(f*15+q*.92f)+.005f*Mathf.Sin(f*28-.57f*t);
            radius+=fold+.013f;
            return P(Mathf.Sin(f)*radius,.26f+.763f*t+.010f*q*Mathf.Cos(6*f),.014f+Mathf.Cos(f)*radius*.806f);
        }
        Fabric(bib,60,28,Napron);
        for(int i=0;i<2;i++)
        {
            float t=.025f+.018f*i;
            Fabric(i==0?knit:cap,60,2,(u,v)=>Napron(u,t+.009f*v)+F*.0012f);
        }
        for(int i=0;i<51;i++)
            Rod(stitch,Napron(i/51f,.057f)+F*.0016f,Napron((i+.58f)/51,.057f)+F*.0016f,.0013f,.0013f,5);
        for(int j=0;j<2;j++)
        {
            float a=j;
            for(int i=0;i<36;i++)
                Rod(knit,Napron(a,i/36f),Napron(a,(i+1f)/36f),.0024f,.0024f,6);
        }
        Turn(bib,O,new[]{.187f,.984f,.199f,.994f,.205f,1.028f,.196f,1.044f},.988f,48,19,.024f);
        for(int i=0;i<2;i++)Arc(knit,U*(.999f+.036f*i),R*.204f,F*.201f,.003f,0,360,60);
        for(int i=0;i<18;i++)
        {
            float a=(i-9)*.092f;
            Rod(stitch,P(.207f*Mathf.Sin(a),1.026f,.207f*Mathf.Cos(a)),
                P(.207f*Mathf.Sin(a+.045f),1.026f,.207f*Mathf.Cos(a+.045f)),.0014f,.0014f,5);
        }
        for(int i=0;i<4;i++)
        {
            var knot=P(.073f+i*.009f,1.021f,.204f);
            Filament(i==1?knit:bib,.013f,.003f,knot,P(.075f+i*.02f,.951f,.216f),P(.095f+i*.037f,.837f,.166f));
        }
    }

    void Blouse()
    {
        Turn(blouse,O,new[]{.172f,.985f,.177f,1.015f,.202f,1.068f,.201f,1.106f,.214f,1.172f,
            .206f,1.225f,.191f,1.269f,.16f,1.293f,.096f,1.316f,.059f,1.316f},.799f,64,15,.029f);
        // 围裙的肩带有双道包边，沿胸口贴住衣面。
        Vector3 Strap(int side,float u,float v)
        {
            float x=.063f+.068f*v+(.021f-.042f*u);
            float y=1.021f+.278f*v;
            float z=.167f+.015f*Mathf.Sin(v*2.25f)-.096f*Mathf.Pow(v,5);
            return P(side*x,y,z-.39f*(.021f-.042f*u));
        }
        for(int s=-1;s<=1;s+=2)
        {
            Fabric(bib,5,28,(u,v)=>Strap(s,s<0?1-u:u,v));
            for(int k=0;k<=1;k++)
            {
                for(int i=0;i<24;i++)
                    Rod(knit,Strap(s,k,i/24f),Strap(s,k,(i+1)/24f),.0017f,.0017f,5);
                for(int i=0;i<19;i++)
                    Rod(stitch,Strap(s,.12f+.76f*k,i/19f)+F*.001f,
                        Strap(s,.12f+.76f*k,(i+.49f)/19)+F*.001f,.0011f,.0011f,5);
            }
        }
        for(int i=0;i<4;i++)
        {
            float y=1.073f+i*.055f;
            float z=.164f+.012f*Mathf.Sin(i*1.22f)-.014f*i/3;
            Ball(darkHair,P(0,y,z),.0074f,.0074f,.0049f);
            Rod(knit,P(-.002f,y,z+.0045f),P(.002f,y,z+.0045f),.0012f);
        }
        Turn(skin,P(0,1.30f,.024f),new[]{.078f,0f,.064f,.023f,.056f,.049f,.061f,.079f,.066f,.10f},1.05f,28);
        Turn(bib,P(0,1.286f,.031f),new[]{.142f,.006f,.137f,.018f,.115f,.028f,.087f,.045f,.064f,.055f},.91f,60,18,.018f);
        Arc(knit,P(0,1.293f,.031f),R*.142f,F*.129f,.0034f,0,360,60);
        Arc(cap,P(0,1.331f,.031f),R*.086f,F*.081f,.0042f,0,360,60);
        var shoulder=P(.177f,1.229f,.014f);
        var elbow=P(.237f,1.009f,.103f);
        Sleeve(shoulder,elbow);
        Forearm(elbow,P(.128f,1.045f,.218f),true);
    }
    void Sleeve(Vector3 from,Vector3 to)
    {
        int first=vertices.Count;
        Turn(blouse,O,new[]{0f,-.064f,.043f,-.058f,.075f,-.035f,.091f,.001f,.095f,.052f,.087f,.123f,
            .092f,.153f,.087f,.168f,.09f,.178f,.088f,.186f,.084f,.207f,.083f,.24f,.077f,.264f,.061f,.282f,0,.299f},
            1.09f,42,9,.045f);
        var rot=Quaternion.FromToRotation(U,to-from);
        for(int i=first;i<vertices.Count;i++)vertices[i]=from+rot*vertices[i];
        Ball(blouse,to,.078f,.081f,.078f,20);
    }
    void Forearm(Vector3 elbow,Vector3 wrist,bool holding)
    {
        Vector3 Along(float t)=>Vector3.Lerp(elbow,wrist,t);
        Rod(blouse,elbow,Along(.52f),.082f,.067f,22);
        for(int i=0;i<3;i++)
            Rod(i==1?bib:knit,Along(.30f+.079f*i),Along(.385f+.079f*i),.074f,.078f,24);
        Rod(cap,Along(.52f),Along(.57f),.075f,.069f,24);
        var outward=holding?P(-.19f,-.15f,.03f):P(.09f,.013f,.28f);
        var end=wrist+outward.normalized*.021f;
        Filament(skin,.05f,.027f,Along(.55f),wrist,end,14,20);
        Ball(skin,wrist,.028f,.027f,.030f,18);
        if(holding)
        {
            Ball(skin,wrist+P(-.023f,-.016f,.005f),.047f,.032f,.025f,20);
            for(int i=0;i<4;i++)
            {
                Vector3 p=wrist+P(-.052f+.0142f*i,-.023f,.012f);
                var tip=p+P(-.007f,-.052f+.003f*i,-.025f);
                Filament(skin,.0095f,.0066f,p,p+P(-.017f,-.035f,.017f),tip);
                Ball(skin,tip,.0068f,.0064f,.0069f);
            }
            Filament(skin,.013f,.009f,wrist+P(-.018f,.007f,.005f),wrist+P(-.053f,.008f,0),wrist+P(-.078f,-.023f,-.011f));
        }
        else
        {
            var mid=wrist+P(.018f,.003f,.038f);
            var start=vertices.Count;
            Ball(skin,mid,.043f,.023f,.064f,22);
            var rot=Quaternion.Euler(-6,16,12);
            for(int i=start;i<vertices.Count;++i)vertices[i]=mid+rot*(vertices[i]-mid);
            for(int i=0;i<4;i++)
            {
                var a=mid+rot*P((i-1.5f)*.0187f,0,.036f);
                var tip=a+rot*P((i-1.8f)*.0042f,.009f,.075f-.007f*Mathf.Abs(i-1));
                Filament(skin,.0108f,.0076f,a,a+rot*P(.002f,-.005f,.046f),tip,8,10);
                Ball(skin,tip,.0075f,.0074f,.0075f,15);
                Ball(blush,tip+rot*P(0,-.0058f,-.0036f),.0046f,.0011f,.0061f);
            }
            Filament(skin,.016f,.009f,wrist+P(.022f,.007f,.022f),mid+P(.048f,.017f,-.012f),mid+P(.055f,.031f,.025f));
            Ball(skin,mid+P(.055f,.031f,.025f),.009f,.009f,.009f);
        }
    }
}
