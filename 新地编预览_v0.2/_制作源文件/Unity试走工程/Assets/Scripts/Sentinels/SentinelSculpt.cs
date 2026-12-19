using UnityEngine;
using System.Collections.Generic;

// 造型沿用项目人设图 392 的折面单孔兜帽、交领白袍、护臂及笼式铜灯。
// 旋体、织物截面和环形金工共用网格生成器，同一工种共用分关节网格与织物、金属图集。
public sealed partial class SentinelDirector
{
    enum Fabric { Linen, Chalk, Ash, Velvet, Ink, Leather, Wine, Iron, Brass, Gold, Brocade, Fire, White, Beam }
    sealed class Part
    {
        public Mesh Mesh;
        public Material[] Materials;
        public Vector3 Pivot;
    }

    sealed class Sculpt
    {
        readonly Material[] paints;
        readonly List<Vector3> v = new List<Vector3>();
        readonly List<int>[] triangles;
        public Sculpt(Material[] paints)
        {
            this.paints = paints;
            triangles = new List<int>[paints.Length];
            for (int i=0; i<triangles.Length; i++) triangles[i] = new List<int>();
        }
        readonly List<Vector2> tex = new List<Vector2>();
        readonly Dictionary<int, Vector2> stitched = new Dictionary<int, Vector2>();
        public Part Finish(string name, Vector3 pivot)
        {
            // 在共用图集上按工艺合批。同一关节的多种面料只用一次提交。
            for (int i=0; i<v.Count; ++i) tex.Add(Vector2.zero);
            for (int i=0; i<=(int)Fabric.Gold; i++)
            {
                int slot = i >= (int)Iron ? (int)Iron : (int)Linen;
                foreach (int k in triangles[i])
                {
                    Vector3 p = v[k];
                    float x = .5f + p.x*.71f + p.z*.205f;
                    float y = .035f + p.y*.414f + p.z*.034f;
                    tex[k] = new Vector2((i%5 + Mathf.Clamp(x,.03f,.97f))*.2f,
                        (i/5 + Mathf.Clamp(y,.03f,.97f))*.5f);
                }
                if (slot!=i)
                {
                    triangles[slot].AddRange(triangles[i]);
                    triangles[i].Clear();
                }
            }
            foreach (var pair in stitched) tex[pair.Key] = pair.Value;
            stitched.Clear();
            int count = 0;
            for (int i=0; i<triangles.Length; i++) if (triangles[i].Count > 0) count++;
            var m = new Mesh { name = name, subMeshCount = count };
            for (int i=0; i<v.Count; i++) v[i] -= pivot;
            m.SetVertices(v);
            m.SetUVs(0,tex);
            tex.Clear();
            var materials = new Material[count];
            int j = 0;
            for (int i=0; i<triangles.Length; i++) if (triangles[i].Count > 0)
            {
                materials[j] = paints[i];
                m.SetTriangles(triangles[i],j++,false);
                triangles[i].Clear();
            }
            m.RecalculateBounds();
            m.RecalculateNormals();
            v.Clear();
            return new Part { Mesh = m, Materials = materials, Pivot = pivot };
        }
        void Face(Fabric color, int a, int b, int c)
        {
            var t = triangles[(int)color];
            t.Add(a); t.Add(b); t.Add(c);
        }
        void Join(Fabric color, int start, int n, bool closed = true)
        {
            for (int i=0; i < (closed ? n : n-1); i++)
            {
                int a = start+i, b = start+(i+1)%n;
                Face(color,a,b,b+n);
                Face(color,a,b+n,a+n);
            }
        }
        // 截面 (高度，半宽，半深，向前偏移)，可加褶量、前开衩或折面。
        public void Fold(Fabric color, int n, float pleat, float gap, bool angular, params Vector4[] shape)
        {
            int k = 0;
            foreach (Vector4 point in shape)
            {
                int first = v.Count;
                for (int j=0;j<n;j++)
                {
                    float t = gap + 2*(Mathf.PI-gap)*j / (gap > 0 ? n-1 : n);
                    float wave = pleat * (.55f*Mathf.Sin(9*t+.8f*point.x)+.35f*Mathf.Sin(14*t-point.x));
                    float x = Mathf.Sin(t), z = Mathf.Cos(t);
                    float fold = angular ? 1/(Mathf.Abs(x)+Mathf.Abs(z)*.82f) : 1;
                    v.Add(new Vector3((point.y+wave)*x*fold,point.x+wave*.41f,(point.z+wave)*z*fold+point.w));
                }
                if (k++ > 0) Join(color,first-n,n,gap==0);
            }
        }
        // 旋制黄铜/护甲截面 (轴向位置，半径)
        public void Turn(Fabric color, Vector3 org, Vector3 axis, int n, params Vector2[] rings)
        {
            Quaternion q = Quaternion.FromToRotation(Vector3.up,axis);
            int k = 0;
            foreach (Vector2 p in rings)
            {
                for (int j=0;j<n;j++)
                {
                    float t = 2*Mathf.PI*j/n;
                    v.Add(org + q*new Vector3(p.y*Mathf.Sin(t),p.x,p.y*Mathf.Cos(t)));
                }
                if (k++ > 0) Join(color,v.Count-2*n,n);
            }
        }
        public void Rod(Fabric color, Vector3 a, Vector3 b, float r, float top, int n=12)
        {
            float h = (b-a).magnitude;
            Turn(color,a,b-a,n,new Vector2(0,0),new Vector2(.002f,r),new Vector2(h-.002f,top),new Vector2(h,0));
        }
        public void Orb(Fabric color, Vector3 p, float x, float y, float z)
        {
            for (int i=0; i<=8; i++)
            {
                float b = (i/8f-.5f)*Mathf.PI;
                for (int j=0; j<12; j++)
                {
                    float a = j*Mathf.PI/6;
                    v.Add(p + new Vector3(x*Mathf.Sin(a)*Mathf.Cos(b),y*Mathf.Sin(b),z*Mathf.Cos(a)*Mathf.Cos(b)));
                }
                if (i>0) Join(color,v.Count-24,12);
            }
        }
        public void Hoop(Fabric color, Vector3 p, float radius, float thick, float stretch = 1)
        {
            for (int i=0;i<=32;i++)
            {
                float t = i*Mathf.PI/16;
                for (int j=0;j<8;j++)
                {
                    float a = j*Mathf.PI/4, r = radius+thick*Mathf.Cos(a);
                    v.Add(p+new Vector3(r*Mathf.Cos(t),stretch*r*Mathf.Sin(t),-thick*Mathf.Sin(a)));
                }
                if (i>0) Join(color,v.Count-16,8);
            }
        }

        static Vector3 V(float x, float y, float z) => new Vector3(x,y,z);
        static Vector4 S(float y, float x, float z, float offset = 0) => new Vector4(y,x,z,offset);
        static Vector2 R(float h, float r) => new Vector2(h,r);
        const Fabric Linen=Fabric.Linen, Chalk=Fabric.Chalk, Ash=Fabric.Ash, Iron=Fabric.Iron;
        const Fabric Brass=Fabric.Brass, Ink=Fabric.Ink, Velvet=Fabric.Velvet;
        const Fabric Leather=Fabric.Leather, Wine=Fabric.Wine, Gold=Fabric.Gold;
        static readonly Vector3 Hip = V(0,.91f,0), Neck = V(0,1.46f,0);

        // 独立前襟、交叉肩带；在衬布两边加一圈折边。
        void Panel(Fabric cloth, params Vector4[] rows)
        {
            const int n = 17;
            for (int row=0; row<rows.Length; row++)
            {
                Vector4 profile = rows[row];
                int first = v.Count;
                for (int k=0; k<n; k++)
                {
                    float u = 2f*k/(n-1)-1;
                    float folds = .004f*Mathf.Sin(11*u+row*.3f)-u*u*.021f;
                    v.Add(V(profile.x+u*profile.w,profile.y+u*u*.009f,profile.z+folds));
                }
                if (row==0) continue;
                for (int k=0; k<n-1; k++)
                {
                    int i = first+k-n;
                    Face(cloth,i,i+1,i+1+n); Face(cloth,i,i+1+n,i+n);
                }
            }
        }

        // 小径铜丝、绳带及压边。各段共享截面，转角处按前后切线平分。
        void Cord(Fabric color, float radius, params Vector3[] points)
        {
            const int n=6;
            for (int k=0;k<points.Length;k++)
            {
                Vector3 d = (points[Mathf.Min(k+1,points.Length-1)]-points[Mathf.Max(k-1,0)]).normalized;
                Vector3 u=Vector3.Cross(Mathf.Abs(d.z)>.96f ? Vector3.up : Vector3.forward,d).normalized;
                Vector3 b=Vector3.Cross(u,d);
                for(int j=0;j<n;j++)
                {
                    float t=j*(Mathf.PI*2/n);
                    v.Add(points[k]+radius*(u*Mathf.Sin(t)+b*Mathf.Cos(t)));
                }
                if(k>0) Join(color,v.Count-2*n,n);
            }
        }

        void Boss(Fabric metal,Vector3 p,float r)
        {
            Turn(metal,p,Vector3.forward,10,R(-.32f*r,.76f*r),R(0,r),R(.52f*r,.75f*r),R(.67f*r,0));
        }

        void Rosette(Vector3 p,float r,Kind kind)
        {
            Turn(Brass,p,Vector3.forward,24,R(-.019f,.55f*r),R(-.008f,r),R(.001f,r),R(.004f,.84f*r));
            Turn(kind==Kind.Acolyte ? Wine : Velvet,p,Vector3.forward,24,R(0,r*.92f),R(.004f,0));
            Hoop(Gold,p+V(0,0,.004f),r*.92f,.003f);
            var wire=new Vector3[49];
            for(int j=0;j<49;j++)
            {
                float t=j*Mathf.PI/24;
                float petal=(.614f+.164f*Mathf.Cos(t*8))*r;
                wire[j]=p+V(Mathf.Cos(t)*petal,Mathf.Sin(t)*petal,.0048f);
            }
            Cord(Gold,.0024f,wire);
            Boss(Gold,p+V(0,0,.005f),r*.27f);
            Boss(kind==Kind.Seeker ? Chalk : Wine,p+V(0,0,.012f),r*.167f);
        }

        Part Body(Kind kind)
        {
            bool seeker=kind==Kind.Seeker, acolyte=kind==Kind.Acolyte;
            Fabric baseCloth=acolyte ? Velvet : Linen;
            Fabric braid=seeker ? Wine : acolyte ? Velvet : Leather;
            Fold(baseCloth,56,.014f,0,false,S(.827f,.199f,.129f),S(.963f,.176f,.118f),
                S(1.02f,.179f,.127f),S(1.07f,.198f,.138f),S(1.115f,.187f,.14f),
                S(1.155f,.213f,.145f),S(1.30f,.232f,.147f),S(1.41f,.225f,.14f),S(1.462f,.121f,.11f));
            // 皮束带与金属包边的缝线。交领从肩披之下穿出，收在腰带后。
            Panel(braid,new Vector4(-.099f,.99f,.107f,.033f),new Vector4(-.047f,1.091f,.167f,.041f),
                new Vector4(.081f,1.236f,.179f,.047f),new Vector4(.142f,1.34f,.123f,.042f));
            Cord(Brass,.0036f,V(-.137f,1,.138f),V(-.074f,1.106f,.162f),V(.047f,1.24f,.173f));
            Fold(Leather,44,0,0,false,S(.926f,.205f,.154f),S(.943f,.207f,.154f),S(.987f,.197f,.155f),S(1.013f,.191f,.15f));
            Fold(braid,44,0,0,false,S(.942f,.208f,.157f),S(.992f,.2f,.158f));
            Fold(Brass,44,0,0,false,S(.928f,.206f,.156f),S(.935f,.209f,.158f));
            Fold(Brass,44,0,0,false,S(.997f,.198f,.157f),S(1.004f,.196f,.156f));
            for(int side=-1;side<=1;side+=2)
            {
                for(int j=1;j<=3;j++)
                {
                    float a=j*.39f;
                    Boss(Brass,V(side*.202f*Mathf.Sin(a),.966f,.159f*Mathf.Cos(a)),.007f);
                }
            }
            Boss(Brass,V(0,.968f,.175f),.042f);
            Hoop(Gold,V(0,.968f,.189f),.034f,.005f,.75f);
            Boss(Leather,V(0,.968f,.201f),.014f);
            // 双层圆肩短披，内缘留出暗衬；兜帽下是一圈压褶小立领。
            Fold(braid,64,.010f,0,false,S(1.18f,.326f,.206f,-.016f),S(1.22f,.322f,.209f,-.015f),
                S(1.28f,.281f,.165f,-.009f),S(1.388f,.233f,.131f));
            Fold(Brass,64,.010f,0,false,S(1.181f,.328f,.209f,-.016f),S(1.191f,.33f,.212f,-.016f));
            Fold(Chalk,64,.012f,0,false,S(1.222f,.343f,.229f,-.014f),S(1.255f,.333f,.214f,-.008f),
                S(1.324f,.31f,.195f),S(1.414f,.257f,.161f),S(1.446f,.215f,.149f),
                S(1.46f,.171f,.136f),S(1.474f,.095f,.10f));
            Fold(Gold,64,.012f,0,false,S(1.224f,.344f,.231f,-.014f),S(1.232f,.342f,.227f,-.013f));
            Fold(braid,64,.012f,0,false,S(1.253f,.336f,.219f,-.008f),S(1.259f,.334f,.217f,-.007f));
            Fold(Ash,48,.009f,0,false,S(1.41f,.161f,.159f),S(1.44f,.179f,.162f),
                S(1.45f,.17f,.16f),S(1.476f,.176f,.166f),S(1.51f,.108f,.116f));
            for (int s=-1;s<=1;s+=2)
            {
                Vector3 stud=V(s*.166f,1.361f,.151f);
                Cord(Brass,.0042f,stud,V(s*.132f,1.327f,.182f),V(s*.074f,1.301f,.207f),V(0,1.297f,.223f));
                if(seeker||acolyte) Cord(Gold,.003f,stud,V(s*.132f,1.298f,.183f),V(s*.08f,1.27f,.217f),V(0,1.27f,.232f));
                Boss(Brass,stud,.016f); Boss(Gold,stud+V(0,0,.009f),.007f);
            }
            Rosette(V(0,1.298f,.223f),seeker ? .057f : .048f,kind);
            if(seeker||acolyte)
            {
                Cord(Gold,.0045f,V(0,1.263f,.23f),V(0,1.216f,.235f),V(0,1.163f,.21f));
                Boss(Brass,V(0,1.168f,.21f),.012f);
                Rod(Gold,V(0,1.158f,.212f),V(0,1.112f,.195f),.012f,.002f,8);
            }
            // 远处从背面看也能读出职阶。背章沿肩披的弧面铺开。
            int start=v.Count;
            for(int j=0;j<9;j++)
            {
                float t=j/8f;
                for(int k=0;k<11;k++)
                {
                    float u=k/5f-1;
                    float h=1.21f+.218f*t+.041f*Mathf.Abs(u)*(1-t);
                    float z=-.274f+(h-1.21f)*.425f+.012f*u*u;
                    stitched.Add(v.Count,new Vector2(((int)kind+.5f-.457f*u)/3,.016f+.46f*t));
                    v.Add(V(.1f*u,h,z));
                    if(j>0&&k>0)
                    {
                        int b=start+11*j+k;
                        Face(Fabric.Brocade,b-12,b,b-11);
                        Face(Fabric.Brocade,b-12,b-1,b);
                    }
                }
            }
            return Finish("肩披与八叶胸针",Hip);
        }

        Part Skirt(Kind kind)
        {
            bool guard=kind==Kind.Guard, aid=kind==Kind.Acolyte;
            float hem=guard ? .177f : aid ? .083f : .062f;
            float split=guard ? .575f : 0;
            Fabric trim=guard ? Velvet : Wine;
            Fold(aid ? Velvet : Linen,84,.028f,split,false,
                S(hem,.349f,.279f,-.036f),S(hem+.046f,.339f,.275f,-.035f),
                S(.334f,.318f,.251f,-.027f),S(.522f,.301f,.222f,-.009f),
                S(.708f,.265f,.187f),S(.832f,.232f,.153f),S(.946f,.197f,.129f));
            if (guard)
            {
                // 裙片反面有深色衬布，从开衩处能看到弧形内衬。
                Fold(Velvet,40,.01f,split,false,S(.92f,.17f,.112f),S(.68f,.222f,.158f),
                    S(.37f,.269f,.204f,-.03f),S(hem+.018f,.324f,.255f,-.035f));
            }
            Fold(trim,84,.028f,split,false,S(hem,.354f,.286f,-.036f),S(hem+.047f,.344f,.282f,-.035f));
            Fold(Brass,84,.028f,split,false,S(hem+.006f,.355f,.287f,-.036f),S(hem+.014f,.353f,.286f,-.036f));
            Fold(Brass,84,.028f,split,false,S(hem+.042f,.347f,.284f,-.035f),S(hem+.049f,.345f,.282f,-.035f));
            return Finish("褶裙与编金下摆",Hip);
        }

        Part Apron(Kind kind, bool lower)
        {
            const int n=17, rows=15;
            float end=kind==Kind.Guard ? .355f : kind==Kind.Seeker ? .155f : .2f;
            const int hinge=6;
            float yMid=Mathf.Lerp(end,.942f,hinge/(rows-1f));
            float Depth(float y) => .165f+(.942f-y)*.203f+.011f*Mathf.Sin((.942f-y)/(.942f-end)*Mathf.PI);
            int first=lower ? 0 : hinge;
            for (int j=first;j<(lower ? hinge+1 : rows);j++)
            {
                float t=j/(rows-1f);
                for(int i=0;i<n;i++)
                {
                    float u=2f*i/(n-1)-1;
                    float y=Mathf.Lerp(end,.942f,t)+.055f*Mathf.Abs(u)*Mathf.Clamp01(1-t*3);
                    float pleat=Mathf.Min(1,Mathf.Abs(j-hinge)*.39f);
                    float z=Depth(y)+pleat*(-.016f*u*u+.004f*Mathf.Sin(7*u+t*1.33f));
                    stitched.Add(v.Count,new Vector2(((int)kind+.5f+.474f*u)/3,.015f+.97f*t));
                    v.Add(V(u*Mathf.Lerp(.119f,.091f,t),y,z));
                }
                if(j>first) Join(Fabric.Brocade,v.Count-2*n,n,false);
            }
            return Finish(lower ? "垂带下段" : "八叶焰纹织带",lower ? V(0,yMid,Depth(yMid)) : V(0,.942f,.165f));
        }

        Part Hood(Kind kind)
        {
            bool seek = kind == Kind.Seeker, aid = kind == Kind.Acolyte;
            float tip = seek ? 2.037f : aid ? 1.786f : 1.88f;
            Fold(Ink,24,0,0,false,S(1.375f,.078f,.07f),S(1.577f,.126f,.132f),S(1.653f,.1f,.118f));
            // 兜帽向前压出折线，檐边翻回内侧。
            Fold(aid ? Velvet : Chalk,24,0,0,true,S(1.482f,.194f,.163f),S(1.499f,.214f,.177f),
                S(1.54f,.209f,.17f),S(1.64f,.171f,.147f,-.004f),S(tip-.073f,.085f,.072f,-.019f),S(tip,.008f,.008f,-.032f));
            Fold(seek || aid ? Wine : Leather,24,0,0,true,S(1.477f,.198f,.166f),S(1.495f,.216f,.18f),S(1.52f,.216f,.178f));
            Fold(Brass,24,0,0,true,S(1.481f,.206f,.172f),S(1.49f,.218f,.181f));
            Fold(seek ? Gold : Brass,24,0,0,true,S(1.515f,.218f,.181f),S(1.522f,.217f,.179f));
            for(int s=-1;s<=1;s+=2)
            {
                Cord(seek ? Gold : aid ? Brass : Ash,.0028f,V(.152f*s,1.516f,.066f),
                    V(.127f*s,1.64f,.047f),V(.062f*s,tip-.073f,.006f),V(.004f*s,tip-.002f,-.028f));
                Boss(Brass,V(s*.115f,1.503f,.104f),.006f);
            }
            Vector3 eye = V(0,1.623f,.207f);
            Turn(Ink,eye,Vector3.forward,32,R(-.091f,.08f),R(-.034f,.069f),R(-.017f,.065f),R(-.009f,.058f));
            Turn(seek ? Brass : Iron,eye,Vector3.forward,32,R(-.035f,.07f),R(-.024f,.071f),
                R(-.019f,.064f),R(-.009f,.063f),R(.003f,.056f),R(.002f,.046f));
            Orb(Ink,eye,.052f,.052f,.014f);
            Hoop(seek ? Brass : Iron,eye+V(0,0,.003f),.052f,.006f);
            Hoop(Gold,eye+V(0,0,-.005f),.062f,.0024f);
            Hoop(Brass,eye+V(0,0,.006f),.048f,.0018f);
            Orb(seek ? Fabric.White : Fabric.Fire,eye+V(0,0,.014f),.008f,.008f,.004f);
            if (seek)
            {
                Hoop(Brass,V(0,1.72f,-.129f),.246f,.008f,1.35f);
                Hoop(Iron,V(0,1.72f,-.129f),.225f,.0035f,1.35f);
                for (int i=-5; i<=5; i++)
                {
                    Vector3 d = V(Mathf.Sin(i*.314159f),1.35f*Mathf.Cos(i*.314159f),0);
                    Vector3 p=V(0,1.72f,-.129f);
                    Rod(Gold,p+d*.223f,p+d*((i&1)==0 ? .292f : .266f),.008f,.001f,7);
                    Boss(Brass,p+d*.246f,.012f);
                }
            }
            return Finish("单孔折面兜帽",Neck);
        }

        Part Leg(int side, bool calf)
        {
            float x = .105f*side;
            Vector3 hip = V(x,.91f,0), knee = V(x,.48f,.018f), ankle = V(x,.092f,0);
            if (!calf)
            {
                Rod(Velvet,knee,hip,.069f,.066f,16);
                Orb(Leather,knee,.074f,.076f,.074f);
                return Finish("膝",hip);
            }
            Turn(Iron,ankle,knee-ankle,16,R(0,.064f),R(.061f,.058f),R(.226f,.079f),R(.31f,.085f),R(.38f,.081f));
            Rod(Ash,knee-V(0,.065f,0),knee-V(0,.041f,0),.086f,.086f);
            Turn(Leather,ankle,knee-ankle,16,R(.015f,.071f),R(.057f,.065f),R(.091f,.066f));
            Turn(Brass,ankle,knee-ankle,16,R(.083f,.069f),R(.092f,.067f));
            return Finish("胫甲",knee);
        }

        Part Boot(int side)
        {
            float x=.105f*side;
            Orb(Ink,V(x,.037f,.055f),.078f,.037f,.147f);
            Orb(Leather,V(x,.067f,.049f),.074f,.056f,.141f);
            Orb(Iron,V(x,.065f,.134f),.071f,.042f,.074f);
            Rod(Leather,V(x,.078f,.002f),V(x,.136f,.002f),.068f,.064f);
            return Finish("软靴",V(x,.092f,0));
        }

        static Vector3 Wrist(int side) => side < 0 ? V(-.276f,.871f,.106f) : V(.285f,1.135f,.363f);
        Part Sleeve(int side, bool lower, Kind kind)
        {
            Vector3 shoulder = V(side*.215f,1.371f,0);
            Vector3 elbow = V(side*.31f,1.081f,.068f), hand = Wrist(side);
            if (!lower)
            {
                Turn(kind==Kind.Acolyte ? Velvet : Linen,shoulder,elbow-shoulder,22,R(-.042f,.036f),
                    R(-.01f,.088f),R(.036f,.108f),R(.124f,.094f),R(.186f,.092f),R(.196f,.099f),
                    R(.217f,.092f),R(.246f,.107f),R(.261f,.099f),R(.278f,.11f),R(.299f,.098f),R(.322f,.066f));
                Turn(kind==Kind.Guard ? Leather : Wine,shoulder,elbow-shoulder,22,
                    R(.274f,.111f),R(.295f,.103f),R(.309f,.091f));
                Turn(Brass,shoulder,elbow-shoulder,22,R(.273f,.113f),R(.281f,.11f));
                Orb(Ash,elbow,.084f,.08f,.081f);
                return Finish("袍袖",shoulder);
            }
            float l = (hand-elbow).magnitude;
            Turn(Iron,elbow,hand-elbow,16,R(0,.07f),R(.038f,.081f),R(l*.68f,.057f),R(l-.048f,.051f));
            Turn(Leather,elbow,hand-elbow,16,R(.046f,.082f),R(.068f,.082f),R(.078f,.077f));
            Turn(Brass,elbow,hand-elbow,16,R(.036f,.085f),R(.044f,.084f));
            Turn(Brass,elbow,hand-elbow,16,R(l-.079f,.064f),R(l-.068f,.061f));
            Cord(Brass,.004f,elbow+V(side*.081f,.003f,0)+.058f*(hand-elbow).normalized,
                elbow+V(side*.06f,0,0)+(l-.078f)*(hand-elbow).normalized);
            Turn(Chalk,elbow,hand-elbow,16,R(l-.07f,.057f),R(l-.047f,.054f),R(l-.035f,.049f));
            Boss(Gold,elbow+(hand-elbow)*.24f+V(side*.056f,0,.049f),.009f);
            Orb(Leather,hand,.046f,.049f,.06f);
            Orb(Iron,hand+V(side*.022f,.012f,-.003f),.033f,.042f,.048f);
            for(int j=0;j<4;j++)
            {
                float d=j-1.5f;
                Vector3 root=side>0 ? hand+V(d*.019f,-.004f,.042f) : hand+V(-.01f+d*.015f,-.027f,d*.014f);
                Vector3 joint=root+(side>0 ? V(-.004f,-.032f,.011f) : V(.002f,-.036f-.002f*d,.006f));
                Vector3 tip=joint+(side>0 ? V(-.006f,-.012f,-.031f) : V(.022f,-.014f,-.005f));
                Rod(Leather,root,joint,.013f,.011f,7);
                Rod(Leather,joint,tip,.011f,.009f,7);
                Boss(Iron,root+V(0,0,.006f),.01f);
            }
            Orb(Leather,hand+V(-side*.028f,.004f,.025f),.021f,.031f,.028f);
            Rod(Leather,hand+V(-side*.028f,.006f,.032f),hand+V(-side*.01f,-.015f,.052f),.016f,.013f,8);
            return Finish("护腕与手套",elbow);
        }

        Part Implement(Kind kind)
        {
            Vector3 hand = Wrist(1);
            if (kind == Kind.Acolyte)
            {
                Turn(Brass,hand,Vector3.up,24,R(-.223f,.083f),R(-.207f,.089f),R(-.177f,.062f),R(-.123f,.047f),
                    R(-.099f,.025f),R(-.092f,.012f),R(.056f,.013f),R(.073f,.019f),R(.084f,0));
                Turn(Gold,hand,Vector3.up,24,R(-.215f,.09f),R(-.21f,.092f),R(-.205f,.09f));
                Turn(Wine,hand,Vector3.up,24,R(-.183f,.068f),R(-.171f,.063f));
                Turn(Brass,hand,Vector3.up,24,R(-.23f,.078f),R(-.221f,.088f));
                Turn(Gold,hand,Vector3.up,24,R(-.126f,.051f),R(-.118f,.046f));
                Hoop(Brass,hand+V(0,.08f,0),.023f,.004f);
                return Finish("侍祭铜铃",hand);
            }
            bool seek = kind == Kind.Seeker;
            Vector3 core = hand+V(0,seek ? .71f : -.283f,seek ? .239f : 0);
            if (seek)
            {
                Rod(Iron,hand+V(0,-1.026f,0),hand+V(0,1.017f,0),.019f,.017f);
                Turn(Brass,hand,Vector3.up,16,R(-1.047f,0),R(-1.018f,.025f),R(-.956f,.022f),R(-.943f,.029f),R(-.929f,.019f));
                Turn(Leather,hand,Vector3.up,16,R(-.195f,.024f),R(.189f,.023f));
                Turn(Brass,hand,Vector3.up,16,R(.504f,.019f),R(.546f,.035f),R(.567f,.035f),R(.593f,.019f),
                    R(.773f,.018f),R(.871f,.037f),R(.886f,.037f),R(.911f,.019f));
                Cord(Gold,.009f,hand+V(0,.841f,0),hand+V(0,.939f,.044f),
                    hand+V(0,.994f,.115f),hand+V(0,1.021f,.193f));
                Rod(Brass,hand+V(0,1.005f,0),core+V(0,.335f,0),.019f,.014f);
                Rod(Brass,core+V(0,.222f,0),core+V(0,.34f,0),.007f,.007f);
                Orb(Brass,hand+V(0,1.022f,0),.034f,.046f,.034f);
                for (int i=-2; i<=2; i++) Rod(Brass,hand+V(0,.23f*i,0),hand+V(0,.23f*i+.018f,0),.022f,.022f);
            }
            else
            {
                Hoop(Leather,hand+V(0,-.05f,0),.069f,.008f);
                Hoop(Brass,hand+V(0,-.05f,0),.063f,.003f);
            }
            Turn(Brass,core,Vector3.up,24,R(-.226f,0),R(-.196f,.024f),R(-.166f,.063f),R(-.157f,.081f),
                R(-.139f,.087f),R(-.128f,.074f),R(-.121f,.094f),R(-.109f,.094f),R(-.097f,.065f),R(-.096f,.01f));
            Turn(Brass,core,Vector3.up,24,R(.093f,0),R(.098f,.076f),R(.109f,.095f),R(.123f,.094f),
                R(.129f,.081f),R(.17f,.031f),R(.185f,.022f),R(.197f,.026f),R(.206f,0));
            Hoop(Brass,core+V(0,.198f,0),.032f,.005f);
            for (int i=0;i<6;i++)
            {
                float a = i*Mathf.PI/3;
                Vector3 post = core+V(.073f*Mathf.Sin(a),0,.073f*Mathf.Cos(a));
                Rod(Brass,post-V(0,.11f,0),post+V(0,.11f,0),.005f,.005f,8);
                Boss(Brass,post-V(0,.146f,0),.011f);
                Vector3 tangent=V(Mathf.Cos(a),0,-Mathf.Sin(a));
                Cord(Gold,.0034f,post+V(0,.021f,0),post+V(0,.068f,0)+tangent*.012f,
                    post+V(0,.091f,0)+tangent*.036f);
                Cord(Gold,.0034f,post+V(0,.021f,0),post+V(0,.068f,0)-tangent*.012f,
                    post+V(0,.091f,0)-tangent*.036f);
            }
            Turn(Gold,core,Vector3.up,24,R(-.124f,.094f),R(-.117f,.097f));
            Turn(Gold,core,Vector3.up,24,R(.109f,.097f),R(.117f,.096f));
            Turn(Iron,core,Vector3.up,16,R(-.11f,.052f),R(-.072f,.038f),R(-.069f,.024f));
            return Finish(seek ? "执白灯" : "黄铜笼灯",hand);
        }

        Part Wick(Kind kind)
        {
            var hand=Wrist(1);
            if(kind==Kind.Acolyte)
            {
                Rod(Iron,hand-V(0,.158f,0),hand-V(0,.232f,0),.007f,.009f);
                Orb(Iron,hand-V(0,.229f,0),.019f,.024f,.019f);
                return Finish("铃舌",hand-V(0,.158f,0));
            }
            bool seek=kind==Kind.Seeker;
            Vector3 p=hand+(seek ? V(0,.71f,.239f) : V(0,-.283f,0))-V(0,.075f,0);
            const int n=14;
            for(int i=0;i<12;i++)
            {
                float t=i/11f;
                float r=.036f*(1-t*t)*Mathf.Sin(.68f+2.24f*t);
                float x=.013f*Mathf.Sin(t*6.7f)-.004f;
                for(int j=0;j<n;j++)
                    v.Add(p+V(x+r*Mathf.Sin(j*Mathf.PI/7),t*.154f,r*.86f*Mathf.Cos(j*Mathf.PI/7)));
                if(i>0) Join(seek ? Fabric.White : Fabric.Fire,v.Count-2*n,n);
            }
            return Finish("焰",p);
        }

        public Part[] Make(Kind kind) => new[] { Body(kind), Hood(kind),
            Leg(-1,false),Leg(-1,true),Leg(1,false),Leg(1,true),
            Sleeve(-1,false,kind),Sleeve(-1,true,kind),Sleeve(1,false,kind),Sleeve(1,true,kind),Implement(kind),
            Skirt(kind), Boot(-1), Boot(1), Wick(kind), Apron(kind,false), Apron(kind,true) };

        public Part Beam()
        {
            Turn(Fabric.Beam,Vector3.zero,Vector3.up,32,R(-1,.268f),R(1,.004f));
            return Finish("提灯光雾",Vector3.zero);
        }
    }
}
