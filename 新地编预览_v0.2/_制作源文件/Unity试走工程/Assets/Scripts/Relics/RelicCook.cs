using UnityEngine;

internal sealed partial class RelicArt
{
    void Lamp(bool burning = true)
    {
        Turn(M.Brass, O, new[]{0f,.002f,.117f,.002f,.136f,.015f,.136f,.027f,.117f,.033f,.113f,.048f,
            .124f,.068f,.124f,.082f,.096f,.09f,.041f,.091f,.034f,.116f,0,.118f}, 1, 32);
        Turn(M.Brass, U*.28f, new[]{0f,0,.118f,.001f,.131f,.012f,.115f,.026f,.095f,.032f,.078f,.063f,
            .042f,.084f,.041f,.107f,.057f,.117f,.03f,.128f,0,.129f},1,32);
        foreach (float y in new[]{.021f,.08f,.296f}) Arc(M.Gold,U*y,R*.131f,F*.131f,.0045f);
        for (int i = 0; i < 8; ++i)
        {
            float t = TAU * i/8;
            var radial = R*Mathf.Cos(t) + F*Mathf.Sin(t);
            var side = F*Mathf.Cos(t) - R*Mathf.Sin(t);
            var basePoint = radial*.106f + U*.085f;
            Rod(M.Brass, basePoint, radial*.11f + U*.291f, .006f);
            Rod(M.Gold,basePoint,radial*.107f+U*.139f+side*.041f,.0026f);
            Rod(M.Gold,basePoint,radial*.107f+U*.139f-side*.041f,.0026f);
            Ball(M.Gold,radial*.067f+U*.355f,.011f,.009f,.011f);
            Rod(M.Gold,radial*.108f+U*.279f,radial*.107f+U*.25f+side*.042f,.0025f);
            Rod(M.Gold,radial*.108f+U*.279f,radial*.107f+U*.25f-side*.042f,.0025f);
            Ball(M.Gold,radial*.110f+U*.244f,.009f,.018f,.009f);
            Arc(M.Gold,radial*.106f+U*.198f,side*.014f,U*.026f,.0023f,0,360,16);
        }
        Arc(M.Gold,U*.136f,R*.112f,F*.112f,.0035f);
        Arc(M.Brass,U*.38f,R*.085f,U*.096f,.009f,-12,192);
        Arc(M.Gold,U*.38f,R*.073f,U*.083f,.003f,0,180);
        Arc(M.Gold,U*.318f,R*.101f,F*.101f,.005f);
        Arc(M.Gold,U*.382f,R*.045f,F*.045f,.004f);
        Arc(M.Iron,U*.302f,R*.121f,F*.121f,.004f);
        Arc(M.Brass,U*.104f,R*.049f,F*.049f,.008f);
        for(int i=0; i<16; i++)
        {
            var radial = R*Mathf.Cos(i*TAU/16) + F*Mathf.Sin(i*TAU/16);
            Rod(M.Gold,radial*.116f+U*.307f,radial*.055f+U*.358f,.003f,.0016f);
        }
        Rod(M.Leather,P(-.041f,.468f,0),P(.041f,.468f,0),.014f);
        Rod(M.Ink,U*.106f,U*.142f,.012f);
        if (!burning) return;
        Turn(M.Flame, U*.132f,new[]{0f,0,.024f,.018f,.032f,.047f,.018f,.088f,.007f,.112f,0,.127f},.83f,17);
        Turn(M.Heart, U*.128f,new[]{0f,0,.027f,.017f,.030f,.032f,.015f,.058f,0,.078f},1.13f,17);
    }

    void Cook()
    {
        for(int side=-1;side<=1;side+=2)
        {
            Ball(M.Leather,P(side*.118f,.064f,.052f),.083f,.067f,.156f,20);
            Rod(M.Dress,P(side*.117f,.095f,0),P(side*.117f,.33f,0),.066f,.078f,14);
        }
        Turn(M.Dress,O,new[]{0f,.167f,.337f,.173f,.341f,.202f,.322f,.274f,.268f,.627f,.216f,.852f,.17f,1.019f},
            .78f,80,15,.04f);
    }
    static float Pad(float x,float y)
    {
        float w=Mathf.Max(0,1-x*x-y*y);
        return w*w*w;
    }
    static float FaceWidth(float y)
    {
        float t=Mathf.Clamp(y/.118f,-1,1);
        return .093f*Mathf.Sqrt(1-t*t)*(1+.035f*Mathf.Sin(t*6)-.074f*Mathf.SmoothStep(0,1,-t));
    }
    static float EyeLine(float x)=>-.0074f-.0004f*(x-.035f)/.02f;
    static float Smile(float x)=>-.0654f+.0032f*Mathf.Pow(x/.025f,2)+.00055f*Mathf.Sin(x*210);
    static float FaceZ(float x,float y)
    {
        float ax=Mathf.Abs(x), t=Mathf.Clamp(y/.118f,-1,1);
        float r=x/Mathf.Max(.0001f,FaceWidth(y));
        float round=Mathf.Pow(Mathf.Max(0,1-r*r),.37f);
        float center=.053f*Mathf.SmoothStep(0,1,-t);
        float z=center+(.097f-center*.74f)*Mathf.Sqrt(1-t*t)*round;
        // 眼窝、颧骨、法令纹、鼻翼和下颌由同一张连续曲面放样。
        z+=.007f*Pad((ax-.036f)/.045f,(y-.011f)/.022f);
        z-=.0063f*Pad((ax-.037f)/.032f,(y+.006f)/.021f);
        z+=.005f*Pad((ax-.049f)/.040f,(y+.033f)/.032f);
        z-=.0038f*Pad((ax-.056f)/.021f,(y+.054f)/.025f);
        z+=.0085f*Pad(x/.037f,(y+.088f)/.022f);
        z+=.005f*Pad(x/.033f,(y+.065f)/.016f);
        z+=.014f*Pad(x/.024f,(y+.012f)/.056f);
        z+=.018f*Pad(x/.023f,(y+.033f)/.023f);
        z+=.0063f*Pad((ax-.012f)/.015f,(y+.037f)/.012f);
        z-=.0019f*Pad((ax-.021f+.46f*(y+.044f))/.006f,(y+.053f)/.024f);
        return z;
    }
    static Color32 FaceColour(float u,float v)
    {
        float x=(u-.5f)*.206f, y=(v-.5f)*.244f, ax=Mathf.Abs(x);
        float blush=Pad((ax-.051f)/.041f,(y+.033f)/.034f)+.75f*Pad(x/.026f,(y+.036f)/.021f);
        float sockets=Pad((ax-.037f)/.041f,(y+.003f)/.030f);
        float lower=Pad((ax-.037f)/.029f,(y+.022f)/.011f);
        float side=Mathf.SmoothStep(0,1,(ax-.059f)/.041f);
        float shade=1-.22f*side-.34f*Mathf.SmoothStep(0,1,(y-.021f)/.057f)-.22f*Mathf.SmoothStep(0,1,(-y-.077f)/.035f);
        shade-=.33f*sockets+.16f*lower;
        shade-=.28f*Pad(x/.023f,(y+.043f)/.011f);
        shade-=.126f*Pad((ax-.012f)/.011f,(y+.016f)/.040f);
        shade-=.08f*Pad((ax-.053f)/.019f,(y+.057f)/.027f);
        shade-=.24f*Pad((ax-.021f+.46f*(y+.044f))/.0072f,(y+.056f)/.031f);
        shade-=.16f*Pad((ax-.026f+.31f*(y+.067f))/.0045f,(y+.070f)/.014f);
        shade-=.18f*Pad(x/.023f,(y+.074f)/.007f);
        float furrow=y-.030f+.003f*Mathf.Cos(x*65);
        for(int i=0;i<3;++i)shade-=.094f*Pad(x/.061f,(furrow-.008f*i)/.0013f);
        for(int i=0;i<3;++i)shade-=.161f*Pad((ax-.063f)/.018f,(y+.007f+.004f*i+(.31f*i-.22f)*(ax-.056f))/.0015f);
        float wrinkle=EyeLine(ax)-.015f+.005f*Mathf.Pow((ax-.035f)/.021f,2);
        shade-=.18f*Pad((ax-.036f)/.024f,(y-wrinkle)/.0021f);
        float spot=Mathf.PerlinNoise(123*u,106*v);
        shade+=.05f*(Mathf.PerlinNoise(22*u,27*v)-.55f)+.044f*(spot-.51f);
        if(spot>.74f)shade-=.085f;
        var c=Color.Lerp(Tint(0x926f65),Tint(0x9d594f),blush);
        c=Color.Lerp(c,Tint(0x7c3a32),Pad(x/.032f,(y-Smile(ax))/.009f));
        c*=shade;c.a=1;
        return c;
    }
    static Vector3 OnFace(float x,float y,float lift=.00065f)=>P(x,y,FaceZ(x,y)+lift);

    void Features()
    {
        const int sides=132;
        for(int j=0;j<=102;++j)
        {
            float y=.118f*(j/51f-1);
            for(int i=0;i<sides;i++)
            {
                float a=TAU*i/sides;
                float x=FaceWidth(y)*Mathf.Cos(a);
                float depth=Mathf.Sin(a)<0?.094f*Mathf.Sin(a)*Mathf.Sqrt(Mathf.Max(0,1-y*y/(.118f*.118f))):FaceZ(x,y);
                if(Mathf.Sin(a)<0)depth+=.053f*Mathf.SmoothStep(0,1,-y/.118f);
                vertices.Add(P(x,y,depth));
            }
            if(j>0)Join(complexion,sides);
        }
        for(int s=-1;s<=1;s+=2)
        {
            Ball(skin,P(.091f*s,-.023f,.006f),.016f,.028f,.015f,18);
            Ball(blush,P(.098f*s,-.022f,.015f),.007f,.017f,.006f);
            Ball(crease,OnFace(.0095f*s,-.0392f,.0005f),.0034f,.0013f,.0011f);
            for(int i=0;i<13;i++)
            {
                float a=i/13f;
                float bx=.014f+.043f*a;
                float by=.0088f+.0034f*Mathf.Sin(a*Mathf.PI)-.0047f*a;
                Filament(i%3==0?ash:darkHair,.0016f*(1-.47f*a),.00038f,OnFace(bx*s,by),OnFace((bx+.004f)*s,by+.0018f),OnFace((bx+.009f)*s,by),5);
            }
            for(int i=0;i<10;i++)
            {
                float x=.0024f*i,x2=x+.0024f;
                Rod(crease,OnFace(x*s,Smile(x)),OnFace(x2*s,Smile(x2)),.00094f,.00079f,6);
                Rod(lip,OnFace(x*s,Smile(x)-.0015f),OnFace(x2*s,Smile(x2)-.0015f),.00125f,.00097f,5);
            }
        }
    }

    static Vector3 Lid(int side,float a,float t,float lift)
    {
        float x=(.0358f+.0161f*a)*side;
        float y=EyeLine(Mathf.Abs(x))+(.00074f+.0057f*t)*(1-a*a);
        return OnFace(x,y,lift+.0024f*(1-a*a));
    }
    void EyeLids()
    {
        for(int side=-1;side<=1;side+=2)
        {
            Fabric(whites,24,5,(u,v)=>Lid(side,side*(1-2*u),2*v-1,.0009f));
            for(int k=0;k<18;k++)
            {
                float u=k/9f-1,v=(k+1)/9f-1;
                Rod(lash,Lid(side,u,1,.00115f),Lid(side,v,1,.00115f),.00113f,.00107f,6);
                Rod(blush,Lid(side,u,-1,.00115f),Lid(side,v,-1,.00115f),.00091f,.00081f,6);
                Rod(crease,Lid(side,u,1.58f,.00052f),Lid(side,v,1.58f,.00052f),.00048f,.00038f,5);
            }
        }
    }
    void Irises()
    {
        for(int side=-1;side<=1;side+=2)
        {
            var p=OnFace(side*.0347f,-.0069f,.0043f);
            Ball(brown,p,.0064f,.0057f,.0022f,20);
            Ball(lash,p+F*.0018f,.0041f,.0042f,.0011f,18);
            Ball(M.Glint,p+P(-.0017f,.0019f,.0028f),.00103f,.00107f,.00066f,9);
            Ball(M.Glint,p+P(.0026f,-.002f,.0024f),.00044f,.00048f,.00035f,7);
        }
    }

    void Headscarf()
    {
        Ball(darkHair,P(0,.016f,-.056f),.109f,.117f,.103f,32);
        Ball(ash,P(0,-.039f,-.156f),.072f,.055f,.057f,24);
        for(int i=0;i<12;i++)
        {
            float c=(i-5.5f)/6;
            float w=Mathf.Sqrt(1-c*c);
            Arc(i%3==1?grey:darkHair,P(.067f*c,-.038f,-.156f),U*(w*.054f),F*(w*.056f),.0046f,0,360,26);
        }
        for(int s=-1;s<=1;s+=2)
        {
            Ball(darkHair,P(s*.085f,.025f,.013f),.021f,.061f,.044f,24);
            for(int i=0;i<27;i++)
            {
                float t=i/26f;
                var a=P(s*(.003f+.041f*t),.082f-.009f*t,.073f+.003f*t);
                var b=P(s*(.082f+.034f*t),.045f-.044f*t,.107f-.019f*t);
                var c=P(s*(.098f-.006f*t),.01f-.049f*t,-.041f+.072f*t);
                Filament(i%6==0?grey:i%3==0?darkHair:ash,.0044f,.00073f,a,b,c,14,7);
                Filament(i%5==0?grey:darkHair,.00082f,.00031f,a+F*.0038f,b+P(.005f*s,0,.0068f),c,14,5);
            }
            for(int i=0;i<8;i++)
            {
                float t=i/7f;
                Filament(i%3==0?grey:ash,.0018f,.00023f,
                    P(s*(.054f+.009f*t),.057f,.062f-.006f*t),
                    P(s*(.107f+.012f*t),.006f,.082f),
                    P(s*(.088f+.009f*t),-.033f-.014f*t,.037f-.019f*t),13,5);
            }
        }
        Vector3 Cloth(float a,float t)
        {
            float c=Mathf.Cos(a),s=Mathf.Sin(a);
            float g=t*Mathf.PI*.5f;
            float gather=.0048f*Mathf.Sin(16*a+.53f*t)*Mathf.Sin(t*Mathf.PI)
                +.002f*Mathf.Cos(7*a-.21f);
            float r=Mathf.Cos(g)*(1+gather*7);
            float baseY=.021f+.057f*s-.005f*c;
            float y=Mathf.Lerp(baseY,.146f,Mathf.Sin(g))+.002f*c*r;
            return P(c*.116f*r,y,-.033f-.016f*t+s*.134f*r);
        }
        for(int j=0;j<=20;j++)
        {
            for(int i=0;i<96;i++)vertices.Add(Cloth(TAU*i/96,j/20f));
            if(j>0)Join(cap,96);
        }
        for(int edge=0;edge<2;edge++)
        {
            for(int i=0;i<=104;i++)
            {
                float a=TAU*i/104;
                float h=edge==0?.006f:.106f;
                float radius=edge==0?.0078f:.0026f;
                var center=Cloth(a,h);
                var tangent=(Cloth(a+.005f,h)-Cloth(a-.005f,h)).normalized;
                var across=Vector3.Cross(tangent,U).normalized;
                var upright=Vector3.Cross(across,tangent);
                for(int k=0;k<10;++k)
                    vertices.Add(center+(upright*Mathf.Cos(k*TAU/10)-across*Mathf.Sin(k*TAU/10))*radius);
                if(i>0)Join(edge==0?bib:knit,10);
            }
        }
        for(int i=0;i<104;++i)
        {
            float a=TAU*i/104;
            var lift=P(Mathf.Cos(a)*.0078f,.003f,Mathf.Sin(a)*.0078f);
            Rod(stitch,Cloth(a,.016f)+lift,Cloth(a+.036f,.016f)+lift,.00093f,.00089f,6);
        }
        for(int s=-1;s<=1;s+=2)
            Filament(bib,.016f,.009f,P(0,-.015f,-.167f),P(.049f*s,-.06f,-.18f),P(.059f*s,-.108f,-.168f),9);
    }
}
