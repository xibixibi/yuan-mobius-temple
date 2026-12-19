using UnityEngine;

public sealed partial class PrologueStill
{
    // 从鞋底不对称的楦形放样到椭圆鞋口。t=0 是鞋底外缘，t=1 是领口。
    static Vector3 Last(float a,float t,int s)
    {
        float c=Mathf.Cos(a), z=Mathf.Sin(a);
        float bend=t*t*(1.06f-.06f*t);
        float toe=Mathf.Clamp01((.18f-z)*.91f);
        float width=.49f-.057f*z-.037f*Mathf.Sin(2*z+.3f);
        float x=c*(width*(1-bend)+.345f*bend);
        x+=s*(.034f*z+.025f*Mathf.Sin(3*a+.3f)*(1-t));
        float depth=1.04f*z*(1-bend)+(.408f+.496f*z)*bend;
        float height=.118f+t*(.735f+.088f*z-.131f*toe)+.15f*toe*Mathf.Sin(t*2.81f);
        float ripple=.004f*Mathf.Sin(13*a+3*t+s)+.006f*Mathf.Sin(5*a+4*t-.3f);
        return V(x+ripple*c,height+ripple*t,depth+ripple*z);
    }
    static Vector3 WoolNormal(float a,float t,int s)
    {
        var along=Last(a+.01f,t,s)-Last(a-.01f,t,s);
        var up=Last(a,t+.008f,s)-Last(a,t-.008f,s);
        return Vector3.Cross(up,along).normalized;
    }
    static Vector3 StitchPoint(float a,float t,float lift,int s) => Last(a,t,s)+WoolNormal(a,t,s)*lift;

    void MakeShoe(int s)
    {
        const int n=144;
        // 鞋底下沉到盘衬中，边缘包上深色毛线。
        for(int k=0; k<=5;k++)
        {
            float width=k==0?0:k==1?.916f:k==2?.972f:k==3?1.008f:k==4?1.018f:1;
            for(int i=0;i<=n;i++)
            {
                float a=Tau*i/n;
                Vector3 p=Last(a,0,s)*width;
                p.y=k<2?-.012f:k==2?.01f:k==3?.056f:k==4?.092f:.121f;
                p.y+=Mathf.Pow(Mathf.Max(0,-p.z),5)*.017f;
                Add(p,(float)i/n,k*.18f);
            }
            if(k>0) Strip(k>=4?edge:leather,n);
        }
        for(int j=0;j<=32;j++)
        {
            float t=(float)j/32;
            for(int i=0;i<=n;i++)
                Add(Last(Tau*i/n,t,s),(float)i/n,t);
            if(j>0)Strip(j>29 ? creamShadow : wool,n);
        }
        // 包口翻入内里，有可见厚度和留暗的鞋腔。
        for(int j=0;j<=12;j++)
        {
            float q=j/12f;
            for(int i=0;i<=n;++i)
            {
                float a=Tau*i/n;
                var p=Last(a,1,s);
                var outwards=V(Mathf.Cos(a),0,Mathf.Sin(a));
                if(j<4)
                {
                    p-=outwards*.024f*j;
                    p.y+=.022f*Mathf.Sin(j*Mathf.PI/3);
                }
                else
                {
                    var belly=(j-3)/9f;
                    p=Vector3.Lerp(p-outwards*.073f,V(.013f*s,.103f,.41f),Mathf.Pow(belly,4));
                    p.y=Mathf.Lerp(Last(a,1,s).y,.094f,belly);
                }
                Add(p,(float)i/n,1-q);
            }
            if(j>0)Strip(j<4?creamShadow:j<5?edge:shadow,n);
        }
        var wrap=new Vector3[577];
        for(int i=0;i<wrap.Length;i++)
        {
            float a=i*Tau/(wrap.Length-1);
            wrap[i]=StitchPoint(a,0,.009f,s);
        }
        Thread(edge,wrap,.025f,8);
        for(int side=0;side<=1;side++)
        {
            for(int i=0;i<wrap.Length;i++)
            {
                float a=i*Tau/(wrap.Length-1);
                var p=Last(a,0,s);
                p.y=.124f+.011f*Mathf.Sin(70*a+side*Mathf.PI);
                wrap[i]=p+V(Mathf.Cos(a),0,Mathf.Sin(a))*(.018f+.009f*Mathf.Cos(70*a+side*Mathf.PI));
            }
            Thread(side==0?red:wine,wrap,.012f,6);
        }
        // 交错的 V 针，每针独立跨过下层毛圈，局部混入褪色纱。
        var thread=new Vector3[7];
        const int columns=83, rows=12;
        for(int j=0;j<rows;j++)
        {
            float pitch=.885f/rows;
            float t=.023f+j*pitch;
            for(int i=0;i<columns;i++)
            {
                float a=Tau*(i+.16f*Mathf.Sin(j*.82f+s*.37f))/columns;
                float wide=Tau/columns*(.391f+RandomFloat(-.036f,.036f));
                float tall=pitch*RandomFloat(.89f,1.07f);
                float thickness=(.0127f-.0048f*t)*RandomFloat(.87f,1.06f);
                for(int k=0;k<thread.Length;k++)
                {
                    float r=k/3f-1;
                    float turn=r*r;
                    thread[k]=StitchPoint(a+r*wide,t+Mathf.Lerp(turn,Mathf.Abs(r),.42f)*tall,.002f+.003f*Mathf.Cos(r*3.1f),s);
                }
                float tint=RandomFloat(0,1);
                Thread(tint<.14f?wine:tint<.73f?red:ruby,thread,thickness,7,1,WoolNormal(a,t+.02f,s));
            }
        }
        // 两圈麻花包边，中间深色针脚与米白纱交织。
        for(int level=0; level<2; ++level)
        {
            float h=level==0?.906f:.982f;
            for(int k=0;k<3;k++)
            {
                for(int i=0;i<wrap.Length;i++)
                {
                    float a=i*Tau/(wrap.Length-1), angle=a*47+Tau*k/3;
                    var normal=V(Mathf.Cos(a),0,Mathf.Sin(a));
                    var p=Last(a,h,s);
                    wrap[i]=p+normal*((level==0?.016f:-.011f)+.016f*Mathf.Cos(angle))
                        +U*((level==0?-.009f:.021f)+.016f*Mathf.Sin(angle));
                }
                Thread(k==0?amber:creamy,wrap,level==0?.014f:.021f,7);
            }
        }
        var loop=new Vector3[5];
        for(int i=0;i<58;i++)
        {
            float a=Tau*i/58;
            for(int k=0;k<loop.Length;k++)
            {
                float u=k/4f;
                loop[k]=Last(a+.039f*u,.952f+.048f*u,s)+V(.018f*Mathf.Cos(a),.012f, .018f*Mathf.Sin(a));
            }
            Thread(i%3==0?wine:amber,loop,.007f,5);
        }
        // 小菱纹和鞋底缝线。鞋头保留几针从盘边就能看见的浅色补线。
        for(int i=0;i<26;i++)
        {
            float a=(i+.5f)*Tau/26;
            for(int side=-1;side<=1;side+=2)
            {
                for(int j=0;j<=4;j++)
                {
                    float k=j*.5f-1;
                    loop[j]=StitchPoint(a+k*.116f,.791f+.050f*side*(1-Mathf.Abs(k)),.016f,s);
                }
                Thread(i%2==0?amber:creamShadow,loop,.0095f,6,1,WoolNormal(a,.79f,s));
            }
            Bead(amber,StitchPoint(a,.791f,.021f,s),V(.012f,.013f,.012f),7);
        }
        for(int i=0;i<67;i++)
        {
            float a=Tau*i/67;
            for(int j=0;j<5;j++)
            {
                float u=j*.25f;
                var p=Last(a+.028f*u,0,s);
                p.y=.075f+.07f*u;
                loop[j]=p+V(Mathf.Cos(a),0,Mathf.Sin(a))*(.009f+.029f*Mathf.Sin(u*Mathf.PI));
            }
            Thread(creamShadow,loop,.0068f,5);
        }
        for(int i=-3;i<=3;i++)
        {
            float a=-.5f*Mathf.PI+.145f*i;
            for(int j=0;j<loop.Length;j++)
                loop[j]=StitchPoint(a+.007f*j,.535f+j*.021f-.003f*i*i,.018f+.008f*Mathf.Sin(.76f*j),s);
            Thread(amber,loop,.0094f,6,1,WoolNormal(a,.55f,s));
        }
        // 散出的短绒，逆光时能看见旧羊毛的边缘。
        var hair=new Vector3[3];
        for(int i=0;i<4800;i++)
        {
            float a=RandomFloat(0,Tau), t=RandomFloat(.05f,1);
            Vector3 normal=WoolNormal(a,t,s), p=Last(a,t,s);
            var sideways=V(RandomFloat(-.012f,.012f),RandomFloat(-.020f,.023f),RandomFloat(-.012f,.012f));
            float h=RandomFloat(.014f,.033f);
            hair[0]=p+normal*.006f;
            hair[1]=p+normal*(h*.75f)+sideways*.38f;
            hair[2]=p+normal*h+sideways;
            Thread(t>.91f?creamy:i%4==0?lightWool:ruby,hair,RandomFloat(.0012f,.00236f),3,.20f);
        }
        var shoe=Flush(s<0?"左足 · 旧羊毛":"右足 · 旧羊毛");
        shoe.localPosition=Offset(s);
        shoe.localRotation=Quaternion.Euler(0,Yaw(s),0);
    }
}
