using System;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

public sealed partial class SentinelDirector
{
    // 仅预计算两张纹理的颜色数组。Unity 材质、贴图及上传全部留在主线程。
    public static void Prewarm() => SentinelPresentation.Prewarm();

    sealed class SentinelPresentation : IDisposable
    {
        const int LoomWidth = 144, LoomHeight = 288;
        const int TrimWidth = 144, TrimHeight = 432;
        static Task<Color32[][]> prepared;
        static Color32[][] PaintCloth() => new[] { LoomPixels(), OrphreyPixels() };
        public static void Prewarm()
        {
            if (prepared == null) prepared = Task.Run(PaintCloth);
        }

        static Color32[][] ClothPixels()
        {
            if (prepared == null) prepared = Task.FromResult(PaintCloth());
            // 如果玩家立即跳过片头，等待的只有纯数组运算，不依赖 Unity 帧循环。
            if (prepared.IsFaulted || prepared.IsCanceled) prepared = Task.FromResult(PaintCloth());
            return prepared.GetAwaiter().GetResult();
        }
        static readonly int[] Parent = { -1,0,-1,2,-1,4,0,6,0,8,9,-1,3,5,10,11,15 };
        sealed class Figure
        {
            public Transform Root, Beam;
            public readonly Transform[] Joint = new Transform[Parent.Length];
            public Light Light, Reflection;
            public AudioSource Sound;
            public float Swing, Raise, Frame, Cycle, Stride, Travel, Lean, Look, Tilt, Turn, Ring;
            public Vector3 Heading;
            public int Foot;
        }

        readonly Figure[] people;
        readonly Material[] palette;
        readonly Part[][] models = new Part[3][];
        readonly Part beam;
        readonly Part shadow;
        readonly Texture2D contact, loom, orphrey;
        readonly Transform parent;
        readonly AudioClip heel, search, identify, bell, trip;

        static Transform Child(string name, Transform parent)
        {
            var t = new GameObject(name).transform;
            if (parent) t.SetParent(parent,false);
            return t;
        }

        static Transform Attach(Part part, Transform parent, Vector3 pivot)
        {
            var t = Child(part.Mesh.name,parent);
            t.localPosition = part.Pivot - pivot;
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = part.Mesh;
            var mr = t.gameObject.AddComponent<MeshRenderer>();
            mr.sharedMaterials = part.Materials;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.lightProbeUsage = LightProbeUsage.Off;
            mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
            return t;
        }

        static Material Cloth(Shader shader, string name, Color color, float metal=0, float emission=0)
        {
            var material = new Material(shader) { name = name };
            material.SetColor("_BaseColor",color);
            material.SetFloat("_Smoothness",metal > 0 ? .54f : .13f);
            material.SetFloat("_Metallic",metal);
            if (emission > 0)
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor",color*emission);
                material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            }
            return material;
        }

        static Material Glow(Shader shader, string name, Color tint)
        {
            var m = new Material(shader) { name = name };
            m.SetColor("_BaseColor",tint);
            return m;
        }

        static Part Shadow(Shader unlit, Texture2D map)
        {
            for (int x=0; x<map.width; x++)
            for (int y=0; y<map.height; y++)
            {
                float u = x*2f/(map.width-1)-1, v = y*2f/(map.height-1)-1;
                float q = Mathf.Clamp01(1-u*u-v*v);
                float c = 1-.54f*q*q;
                map.SetPixel(x,y,new Color(c,c,c,1));
            }
            map.wrapMode = TextureWrapMode.Clamp;
            map.Apply();
            var m = Glow(unlit,"靴底阴影",Color.white);
            m.SetTexture("_BaseMap",map);
            m.SetFloat("_SrcBlend",(float)BlendMode.DstColor);
            m.SetFloat("_DstBlend",(float)BlendMode.Zero);
            m.SetFloat("_ZWrite",0);
            m.renderQueue = 2990;
            var mesh = new Mesh { name = "靴底阴影" };
            mesh.vertices = new[] { new Vector3(-.52f,0,-.40f),new Vector3(-.52f,0,.47f),
                new Vector3(.52f,0,.47f),new Vector3(.52f,0,-.40f) };
            mesh.uv = new[] { Vector2.zero,Vector2.up,Vector2.one,Vector2.right };
            mesh.triangles = new[] { 0,1,2,0,2,3 };
            mesh.RecalculateNormals();
            return new Part { Mesh = mesh, Materials = new[]{m}, Pivot = Vector3.up*.034f };
        }

        static Color32 Patina(Color32 color, float strength)
        {
            return new Color32((byte)Mathf.Clamp(color.r*strength,0,255),
                (byte)Mathf.Clamp(color.g*strength,0,255),(byte)Mathf.Clamp(color.b*strength,0,255),255);
        }

        // 共用十块材质样布，交错经纬、皮面颗粒和拉丝方向各异。远距采样用 mip 抑制闪烁。
        static Color32[] LoomPixels()
        {
            const int w=LoomWidth, h=LoomHeight, width=w*5;
            var dyes = new Color32[] {
                new Color32(201,189,175,255),new Color32(239,233,218,255),
                new Color32(136,128,128,255),new Color32(62,73,104,255),
                new Color32(26,23,32,255),new Color32(98,56,44,255),
                new Color32(137,43,50,255),new Color32(115,127,148,255),
                new Color32(192,131,67,255),new Color32(238,191,110,255)
            };
            var pixels = new Color32[width*h*2];
            uint seed=411;
            for (int i=0;i<dyes.Length;i++)
            for (int y=0;y<h;y++)
            {
                float grain=.026f*Mathf.Sin(y*2.731f)+.017f*Mathf.Sin(y*.716f);
                for (int x=0;x<w;x++)
                {
                    seed=unchecked(seed*1664525u+1013904223u);
                    float fleck=(seed>>24)*(1/255f)-.5f;
                    float twill=((x+y)%4==0 ? -.056f : .008f)+((x-y)&1)*.019f;
                    float tone=i>=7 ? .99f+grain+.067f*fleck : i==5 ? .96f+.23f*fleck :
                         .99f+twill*.58f+.055f*fleck;
                    pixels[(y+i/5*h)*width + x + i%5*w] = Patina(dyes[i],tone);
                }
            }
            return pixels;
        }

        static Texture2D Loom(Color32[] pixels)
        {
            var texture = new Texture2D(LoomWidth*5,LoomHeight*2,TextureFormat.RGBA32,true) {
                name="巡夜 · 经线与锻痕",wrapMode=TextureWrapMode.Clamp
            };
            texture.SetPixels32(pixels); texture.Apply(true,true);
            return texture;
        }

        static float Strand(float distance,float width)
        {
            return Mathf.Clamp01((width-Mathf.Abs(distance))*80+.5f);
        }
        // 织带沿用界面徽印的八瓣玫瑰窗。中央焰心与执灯教团的烛滴呼应。
        static Color32[] OrphreyPixels()
        {
            const int w=TrimWidth,h=TrimHeight;
            var pixels = new Color32[3*w*h];
            Color gold = new Color(.87f,.65f,.35f), ivory=new Color(.91f,.862f,.76f);
            Color wine = new Color(.52f,.132f,.154f), blue=new Color(.185f,.224f,.321f);
            for (int y=0;y<h;y++)
            for (int x=0;x<w;x++)
            {
                float u=2f*(x+.5f)/w-1, ax=Mathf.Abs(u), v=(y+.5f)/h;
                float b=(v-.226f)*5.48f;
                float r=Mathf.Sqrt(u*u+b*b), a=Mathf.Atan2(b,u);
                float petals=.535f+.145f*Mathf.Cos(a*8);
                float rose=Strand(r-.733f,.023f);
                rose=Mathf.Max(rose,Strand(r-petals,.032f));
                rose=Mathf.Max(rose,.76f*Strand(r-(1.07f-petals),.012f));
                if (r<.40f) {
                    float wick=Mathf.Abs(u+.043f*Mathf.Sin(b*10));
                    rose=Mathf.Max(rose,1-Mathf.Clamp01(38*(wick+(b+.01f)*(b+.01f)*1.35f+.19f*b-.134f)));
                }
                float cross=Mathf.Abs(Mathf.Repeat(v*22,1)-.5f);
                float trim=Mathf.Max(Strand(ax-.799f,.021f),Strand(ax-.966f,.018f));
                trim=Mathf.Max(trim,Strand(Mathf.Abs(ax-.884f)+cross*.113f-.048f,.012f));
                trim=Mathf.Max(trim,Strand(v-.06f-.019f*(1-ax),.008f));
                if (b>.71f && b<1.45f) trim=Mathf.Max(trim,Strand(ax+Mathf.Abs(b-1.05f)*.46f-.158f,.015f));
                if (b>1.4f) trim=Mathf.Max(trim,Strand(ax-.023f,.009f));
                float stitch = 1 + ((x+y)%4==0 ? -.111f : .012f) + ((x^y)&1)*.023f;
                for (int i=0;i<3;i++)
                {
                    Color cloth=i==0 ? ivory : i==1 ? wine : blue;
                    Color edge=i==0 ? blue : i==1 ? wine*.68f : wine;
                    Color tint = ax>.795f ? edge : cloth;
                    if(i==0 && r<.73f) tint=blue;
                    Color thread=Color.Lerp(gold,ivory*.94f,(x+y)%3==0 ? .43f : .08f);
                    tint=Color.Lerp(tint,thread,Mathf.Max(trim,rose));
                    pixels[y*w*3+i*w+x]=Patina(tint,stitch);
                }
            }
            return pixels;
        }

        static Texture2D Orphrey(Color32[] pixels)
        {
            var texture=new Texture2D(TrimWidth*3,TrimHeight,TextureFormat.RGBA32,true) {
                name="巡夜 · 八叶焰纹织锦",wrapMode=TextureWrapMode.Clamp,anisoLevel=2
            };
            texture.SetPixels32(pixels); texture.Apply(true,true);
            return texture;
        }

        public SentinelPresentation(Agent[] roster)
        {
            parent = Child("神殿巡夜",null);
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            // 用地编路线已包含的常亮材质画火芯，规避旧版 Player 剔除 Lit 发光变体。
            Shader flat = null;
            foreach (var m in Resources.FindObjectsOfTypeAll<Material>())
                if (m.shader && m.shader.name=="Universal Render Pipeline/Unlit") { flat=m.shader; break; }
            if (flat)
            {
                contact = new Texture2D(32,32,TextureFormat.RGBA32,false);
                shadow = Shadow(flat,contact);
            }
            var fog = new Material(Shader.Find("Yuan/Beam")) { name = "白灯薄雾" };
            fog.SetColor("_Color",new Color(.84f,.91f,1));
            fog.SetFloat("_Power",.135f);
            fog.SetFloat("_Tail",1);
            var cloth = ClothPixels();
            loom = Loom(cloth[0]); orphrey = Orphrey(cloth[1]);
            palette = new Material[(int)Fabric.Beam+1];
            void Weave(Fabric slot,string name, Texture2D map, float metal)
            {
                var mat=Cloth(lit,name,Color.white,metal);
                mat.SetTexture("_BaseMap",map);
                palette[(int)slot]=mat;
            }
            Weave(Fabric.Linen,"细褶亚麻与牛皮",loom,0);
            Weave(Fabric.Iron,"风化铜与铁",loom,.52f);
            Weave(Fabric.Brocade,"八叶织锦",orphrey,.13f);
            palette[(int)Fabric.Fire]=flat ? Glow(flat,"金芯",new Color(3.4f,1.73f,.68f)) :
                Cloth(lit,"金芯",new Color(1,.43f,.078f),0,5.5f);
            palette[(int)Fabric.White]=flat ? Glow(flat,"白芯",new Color(2.3f,2.9f,3.8f)) :
                Cloth(lit,"白芯",new Color(.74f,.88f,1),0,7.8f);
            palette[(int)Fabric.Beam]=fog;
            var builder = new Sculpt(palette);
            for (int i=0; i<3; i++) models[i] = builder.Make((Kind)i);
            beam = builder.Beam();
            heel = Voice("石面落靴",0,.30f);
            search = Voice("扣动灯环",1,.54f);
            identify = Voice("辨认",2,1.20f);
            bell = Voice("侍祭示警",3,2.35f);
            trip = Voice("滑步",4,.55f);
            people = new Figure[roster.Length];
            for (int i=0; i<people.Length; i++)
            {
                Agent a = roster[i];
                var f = people[i] = new Figure();
                f.Root = Child(a.Name+" "+(i+1),parent);
                f.Root.localScale = Vector3.one*(a.Seeker ? 1.085f : a.Stationary ? .905f : 1);
                if (shadow != null) Attach(shadow,f.Root,Vector3.zero);
                Part[] pieces = models[(int)a.Type];
                for (int j=0; j<Parent.Length; j++)
                {
                    int p = Parent[j];
                    Transform owner=p<0 ? f.Root : f.Joint[p];
                    Vector3 anchor=p<0 ? Vector3.zero : pieces[p].Pivot;
                    if (a.Type!=Kind.Guard && j>=2 && j<=5)
                    {
                        // 通长礼服内的腿只需要传递关节姿态，无需画出隐藏的胫甲。
                        f.Joint[j]=Child("袍内关节",owner);
                        f.Joint[j].localPosition=pieces[j].Pivot-anchor;
                    }
                    else f.Joint[j]=Attach(pieces[j],owner,anchor);
                }
                if (!a.Stationary)
                {
                    var lamp = Child("灯芯",f.Joint[10]);
                    lamp.localPosition = a.Seeker ? new Vector3(0,.71f,.239f) : new Vector3(0,-.283f,0);
                    var l = f.Light = lamp.gameObject.AddComponent<Light>();
                    l.type = a.Seeker ? LightType.Spot : LightType.Point;
                    l.shadows = LightShadows.None;
                    l.color = a.Seeker ? new Color(.79f,.9f,1) : new Color(1,.57f,.21f);
                    l.range = a.Seeker ? 12 : 3.5f;
                    l.intensity = a.Seeker ? 52 : .47f;
                    if (a.Seeker)
                    {
                        l.spotAngle = 30;
                        var fill=f.Reflection=Child("白灯反光",lamp).gameObject.AddComponent<Light>();
                        fill.type=LightType.Point;
                        fill.shadows=LightShadows.None;
                        fill.color=new Color(.57f,.78f,1);
                        fill.range=1.7f;
                        fill.intensity=.34f;
                        fill.enabled=false;
                        f.Beam = Attach(beam,lamp,Vector3.zero);
                        f.Beam.localRotation = Quaternion.Euler(-90,0,0);
                    }
                }
                f.Sound = f.Root.gameObject.AddComponent<AudioSource>();
                f.Sound.playOnAwake = false;
                f.Sound.spatialBlend = .89f;
                f.Sound.dopplerLevel = 0;
                f.Sound.rolloffMode = AudioRolloffMode.Linear;
                f.Sound.minDistance = 1.7f;
                f.Sound.maxDistance = 18;
            }
        }

        // 合成靴底双击、黄铜环碰撞与非整数泛音钟。随机源固定，不触及 Unity 的全局随机状态。
        static AudioClip Voice(string title, int type, float duration)
        {
            const int rate = 24000;
            var samples = new float[(int)(rate*duration)];
            var rng = new System.Random(747+type);
            float lp = 0;
            for (int i=0; i<samples.Length; i++)
            {
                float t = i/(float)rate, a = t*Mathf.PI*2;
                lp += .41f*((float)rng.NextDouble()*2-1-lp);
                float w;
                if (type == 0)
                {
                    float second = Mathf.Max(0,t-.064f);
                    w = (lp*.73f+Mathf.Sin(a*(94-71*t))*.33f)*Mathf.Exp(-35*t)
                        + (t>.064f ? (lp*.44f+Mathf.Sin(a*71)*.28f)*Mathf.Exp(-24*second) : 0);
                }
                else if (type == 1)
                    w = (.4f*Mathf.Sin(a*817)+.2f*Mathf.Sin(a*1431)+lp*.48f)*Mathf.Exp(-11*t);
                else if (type == 2)
                    w = (.34f*Mathf.Sin(a*123)+.24f*Mathf.Sin(a*185)+.11f*Mathf.Sin(a*371))*
                        Mathf.Sin(Mathf.PI*t/duration)+.22f*Mathf.Exp(-7*t)*Mathf.Sin(a*739);
                else if (type == 3)
                    w = (.47f*Mathf.Sin(a*730)+.19f*Mathf.Sin(a*737)+.18f*Mathf.Sin(a*1489)
                        +.12f*Mathf.Sin(a*2183))*Mathf.Exp(-2*t);
                else w = (lp+.16f*Mathf.Sin(a*(300-290*t)))*Mathf.Exp(-6*t);
                samples[i] = w * Mathf.Clamp01(t*420) * Mathf.Clamp01((duration-t)*18);
            }
            var clip = AudioClip.Create(title,samples.Length,1,rate,false);
            clip.SetData(samples,0);
            return clip;
        }

        public void SetAudio(float volume, bool paused)
        {
            foreach (var f in people)
            {
                f.Sound.volume = volume;
                if (paused) f.Sound.Pause(); else f.Sound.UnPause();
            }
        }

        public void Place(int i, Agent a)
        {
            Figure f = people[i];
            f.Sound.Stop();
            f.Foot = 0; f.Raise = f.Frame = f.Swing = 0;
            f.Cycle = f.Travel = f.Lean = f.Look = f.Tilt = f.Turn = f.Ring = 0;
            f.Heading = a.Forward; f.Stride = .716f;
            f.Root.SetPositionAndRotation(a.P,Quaternion.LookRotation(a.Forward));
            foreach (var t in f.Joint) t.localRotation = Quaternion.identity;
            if (f.Light) f.Light.enabled = false;
            if (f.Reflection) f.Reflection.enabled=false;
        }

        // IK 只驱动视觉关节。支撑相按根节点的实走距离收脚，抬腿相解两节长度，
        // 靴尖跟着脚踝滚动。落脚长度改变时延续上一帧步相。
        static void Plant(Transform[] q,int side,float phase,float stride,float blend,
            Vector3 hip,bool running,bool covered,float stumble)
        {
            float t = Mathf.Repeat(phase/(2*Mathf.PI) + (side==0 ? 0 : .5f),1);
            float contact = running ? .425f : .546f;
            float swing = Mathf.Clamp01((t-contact)/(1-contact));
            float lift = Mathf.Sin(swing*Mathf.PI)*blend;
            float travel = t<contact ? 1-2*t/contact : 2*(swing*swing*(3-2*swing)) - 1;
            float z = stride*contact*travel*blend;
            if (covered) { z*=.34f; lift*=.22f; }
            float h = hip.y-.092f-lift*(running ? .158f : .092f);
            float length = Mathf.Clamp(Mathf.Sqrt(z*z+h*h),.14f,.8187f);
            float above = Mathf.Acos(Mathf.Clamp((length*length+.03439f)/(.86076f*length),-1,1))*Mathf.Rad2Deg;
            float below = Mathf.Acos(Mathf.Clamp((length*length-.03439f)/(.77684f*length),-1,1))*Mathf.Rad2Deg;
            float tip = lift*(21-33*swing) + stumble*4;
            float thigh = -Mathf.Atan2(z,h)*Mathf.Rad2Deg-above+2.40f;
            float knee = above+below-5.06f;
            int index=2+2*side;
            q[index].localPosition = hip + Vector3.right*(side==0 ? -.105f : .105f);
            q[index].localRotation = Quaternion.Euler(thigh,0,0);
            q[index+1].localRotation = Quaternion.Euler(knee,0,0);
            q[12+side].localRotation = Quaternion.Euler(tip-thigh-knee,side==0 ? -4 : 4,0);
        }

        public void Animate(int index, Agent a, Phase before, float time, float dt, float squared)
        {
            Figure f = people[index];
            bool draw = squared < 42*42;
            if (f.Root.gameObject.activeSelf != draw) f.Root.gameObject.SetActive(draw);
            if (!draw) { f.Travel=a.Step; f.Heading=a.Forward; return; }
            bool fallen = a.Stun > 0;
            if (squared < 18*18)
            {
                if (a.Mode != before)
                {
                    if (a.Mode == Phase.Ring) f.Sound.PlayOneShot(bell,.72f);
                    if (a.Mode == Phase.Curious || a.Mode == Phase.Inspect) f.Sound.PlayOneShot(search,.48f);
                    if (a.Mode == Phase.Recognize) f.Sound.PlayOneShot(identify,.66f);
                }
                if (fallen && a.Stun >= 3) f.Sound.PlayOneShot(trip,.64f);
            }
            bool running = a.Mode==Phase.Chase;
            bool checking = a.Mode==Phase.Inspect && a.Inspected;
            bool confirming = a.Mode==Phase.Recognize;
            bool ringing = a.Mode==Phase.Ring;
            f.Stride=Mathf.MoveTowards(f.Stride,running ? .91f : a.Seeker ? .765f : .716f,dt*.88f);
            f.Cycle+=Mathf.Max(0,a.Step-f.Travel)*Mathf.PI/f.Stride;
            f.Travel=a.Step;
            int foot=Mathf.FloorToInt(f.Cycle/Mathf.PI);
            if (foot!=f.Foot && a.Stride>0 && squared<12*12 && !fallen)
                f.Sound.PlayOneShot(heel,running ? .58f : .32f);
            f.Foot=foot;
            f.Frame-=dt;
            bool distant=squared>17*17;
            if (distant && f.Frame>0) return;
            float delta=distant ? .09f-f.Frame : dt;
            f.Frame=.09f;
            float lift=confirming ? 1 : checking ? .48f : a.Mode==Phase.Curious ? .58f :
                a.Mode==Phase.Search ? .33f : running ? .18f : ringing ? .88f : 0;
            float lean=fallen ? 33 : checking ? 19 : running ? 8 : confirming ? 4 : 0;
            float glance=checking ? Mathf.Sin(a.Time*4.25f)*6 :
                a.Mode==Phase.Search ? Mathf.Sin(a.Time*2.15f)*(a.Stride>0?4:12) :
                a.Mode==Phase.Patrol ? Mathf.Sin(time*1.39f+index)*4 : 0;
            float nod=confirming ? Mathf.Sin(Mathf.Clamp01(a.Time/Recognition)*Mathf.PI) : 0;
            float steering=Vector3.SignedAngle(f.Heading,a.Forward,Vector3.up)/Mathf.Max(delta*250,.001f);
            f.Turn=Mathf.Lerp(f.Turn,Mathf.Clamp(steering,-1,1),delta*8);
            f.Heading=a.Forward;
            f.Raise=Mathf.MoveTowards(f.Raise,fallen ? 0 : lift,delta*2.15f);
            f.Swing=Mathf.MoveTowards(f.Swing,a.Stride>0 && !fallen ? 1 : 0,delta*5);
            f.Lean=Mathf.MoveTowards(f.Lean,lean,delta*82);
            f.Look=Mathf.MoveTowards(f.Look,glance,delta*47);
            f.Tilt=Mathf.MoveTowards(f.Tilt,fallen ? 1 : 0,delta*4);
            f.Ring=Mathf.MoveTowards(f.Ring,ringing ? 1 : 0,delta*7);
            float cycle=f.Cycle;
            float sway=Mathf.Cos(cycle)*f.Swing;
            float weight=Mathf.Sin(cycle)*f.Swing;
            float breath=Mathf.Sin(time*2.46f+index);
            float dip=(.078f+.033f*Mathf.Cos(2*cycle-.18f))*f.Swing;
            float shoulder=Mathf.Sin(cycle+1.13f)*f.Swing;
            float rise=Mathf.SmoothStep(0,1,f.Raise);
            var q=f.Joint;
            f.Root.SetPositionAndRotation(a.P,Quaternion.LookRotation(a.Forward));
            Vector3 hip=new Vector3(-.026f*weight,.91f-dip-.144f*f.Tilt,0);
            q[0].localPosition=hip+Vector3.up*(.0045f*breath);
            q[0].localRotation=Quaternion.Euler(f.Lean+nod*3,shoulder*5-f.Turn*5,-weight*2-f.Turn*3);
            q[1].localRotation=Quaternion.Euler(1.7f*breath-.58f*f.Lean+(checking ? 17 : -3*rise)+nod*6,
                -4*shoulder+f.Look+f.Turn*8,2*nod+weight);
            Plant(q,0,cycle,f.Stride,f.Swing,hip,running,a.Seeker,f.Tilt);
            Plant(q,1,cycle,f.Stride,f.Swing,hip,running,a.Seeker,f.Tilt);
            // 外袍独立于肩背俯仰。腰带带动上端，下端留在踝部，前襟随抬膝离开裙面。
            q[11].localPosition=hip;
            q[11].localScale=new Vector3(1,(hip.y-.15f)/.76f,1+.061f*f.Swing);
            q[11].localRotation=Quaternion.Euler(-1.2f*f.Swing,-2*shoulder,1.28f*weight);
            float flare=3*f.Swing+5*f.Tilt;
            if (a.Type==Kind.Guard)
            {
                // 织带上段随前膝起伏，下段借重力垂下。用裙身局部坐标兼容俯身及转弯。
                for (int k=3;k<=5;k+=2)
                {
                    Vector3 knee=q[11].InverseTransformPoint(q[k].position);
                    Vector3 relative=knee-q[15].localPosition;
                    float z=relative.z, h=-relative.y;
                    float clearance=(Mathf.Atan2(z,h)+Mathf.Asin(Mathf.Min(.94f,.09f/Mathf.Sqrt(z*z+h*h))))*
                        Mathf.Rad2Deg-10f;
                    flare=Mathf.Max(flare,clearance);
                }
            }
            q[15].localRotation=Quaternion.Euler(-flare-.85f-.36f*breath,0,1.6f*weight+1.2f*f.Turn);
            q[16].localRotation=Quaternion.Euler(.53f*flare-2*f.Swing,0,-1.8f*weight);
            q[6].localRotation=Quaternion.Euler(shoulder*(running ? 32 : 20)-rise*12,-4,-7);
            q[7].localRotation=Quaternion.Euler(-8+6*weight-(running ? 32 : 0)-rise*23,0,0);
            float ring=f.Ring*Mathf.Sin(a.Time*19.6f);
            q[8].localRotation=Quaternion.Euler(-5*shoulder-16*rise+5*ring,0,2+4*rise);
            q[9].localRotation=Quaternion.Euler(-22*rise+breath*1.3f+7*ring-4*weight,0,0);
            float swingLag=Mathf.Sin(cycle+.48f)*f.Swing;
            float pendulum=a.Seeker ? 2.7f*swingLag : 7*swingLag+ring*25;
            q[10].rotation=f.Root.rotation*Quaternion.Euler(pendulum,0,1.14f*breath-2.8f*f.Turn);
            if (!f.Light)
            {
                q[14].localRotation=Quaternion.Euler(-24*f.Ring*Mathf.Sin(a.Time*19.6f-.83f),0,0);
                return;
            }
            f.Light.enabled=!fallen && squared < (a.Seeker ? 26*26 : 16*16);
            float flicker=.027f*Mathf.Sin(time*17+index)+.036f*Mathf.Sin(time*9+index);
            q[14].localScale=new Vector3(1-flicker,1+flicker*1.47f,1);
            q[14].localRotation=Quaternion.Euler(-pendulum*.73f,0,flicker*71);
            if (!a.Seeker)
            {
                f.Light.intensity=.404f+rise*.36f+flicker;
                return;
            }
            f.Reflection.enabled=f.Light.enabled && squared<13*13;
            f.Reflection.intensity=.32f+.146f*rise+flicker;
            var lamp = f.Light.transform;
            lamp.rotation = f.Root.rotation*Quaternion.Euler(10,0,0);
            float reach = 12;
            if (Physics.Raycast(lamp.position,lamp.forward,out var hit,12,Mask,QueryTriggerInteraction.Ignore))
                reach = Mathf.Clamp(hit.distance,.18f,12);
            f.Light.range = reach;
            f.Light.intensity = 52+f.Raise*26;
            float length = fallen ? 0 : reach/f.Root.localScale.x;
            f.Beam.localPosition = Vector3.forward*(length*.5f);
            f.Beam.localScale = new Vector3(length,length*.5f,length);
        }

        static void Release(Object resource)
        {
            if (resource) Object.Destroy(resource);
        }

        public void Dispose()
        {
            // 场景卸载可先销毁独立根节点；此时不能再从 Transform 读取 gameObject。
            if (parent)
            {
                var root = parent.gameObject;
                if (root) root.SetActive(false);
                Release(root);
            }
            foreach (var group in models) foreach (var part in group) Release(part.Mesh);
            Release(beam.Mesh);
            if (shadow!=null)
            {
                Release(shadow.Mesh); Release(shadow.Materials[0]); Release(contact);
            }
            foreach (var m in palette) Release(m);
            Release(loom); Release(orphrey);
            Release(heel); Release(search); Release(identify); Release(bell); Release(trip);
        }
    }
}
