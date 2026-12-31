Shader "Yuan/Stone"
{
    Properties
    {
        _A("Linear base", Color)=(.5,.47,.49,1)
        _BaseColor("Tint", Color)=(1,1,1,1)
        _Mode("Material family",Float)=0
        [HideInInspector] _R01Thread("Bedroom textile",Float)=0
        [HideInInspector] _R01Board("Bedroom mural row",Float)=0
        [HideInInspector][NoScaleOffset] _R01BoardLUT("Bedroom mural edges",2D)="white" {}
        _Course("Course",Float)=.46
        _Block("Block",Float)=1.02
        _Joint("Joint",Float)=.012
        _Smooth("Polish",Range(0,1))=.18
        _Metal("Metal",Range(0,1))=0
        _Emit("Emissive kind",Float)=0
        _SafeText("Legible surface",Float)=0
        _WeatherSeal("Protected architectural detail",Float)=0
        _Tint("Warmth",Float)=1
        _Conservation("Waxed or polished stone",Range(0,1))=0
        [NoScaleOffset] _ScanAlbedo("Scan albedo (sRGB)",2D)="white" {}
        [NoScaleOffset] _ScanNRA("Scan GL XY, roughness, AO (linear)",2D)="gray" {}
        _ScanMean("Scan mean RGB (linear)",Vector)=(1,1,1,0)
        _ScanParams("Tile metres, strength, normal, roughness mix",Vector)=(1,0,1,.5)
        [NoScaleOffset] _Fresco("Fresco artwork (sRGB)",2D)="white" {}
        _FrescoRatio("Artwork width / height, 0 disables",Float)=0
        _PanelRatio("Panel width / height",Float)=.72
        _PigmentLift("Dark pigment reflectance",Range(0,1))=0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull("Face culling",Float)=2
    }
    SubShader
    {
        Tags {"RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "UniversalMaterialType"="Lit"}
        Cull [_Cull]
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
        float4 _A,_BaseColor;
        float _Mode,_Course,_Block,_Joint,_Smooth,_Metal,_Emit,_SafeText,_Tint,_WeatherSeal,_Conservation;
        float _FrescoRatio,_PanelRatio,_PigmentLift,_R01Thread;
        float _R01Board;
        float4 _ScanMean,_ScanParams;
        float _Cull;
        CBUFFER_END
        #define Y_WICK_CLOCK 1
        float _YClock;
        struct MeshIn {float3 p:POSITION;float3 n:NORMAL;float4 uv:TEXCOORD0;float2 uv2:TEXCOORD1;};
        float3 TemplePosition(MeshIn v)
        {
            float3 ws=TransformObjectToWorld(v.p);
            UNITY_BRANCH if(_Emit>.5 && _Emit<2.5 && v.uv.z>7.5)
            {
                // Pin the flame to its wick. Breathing and lateral drift are
                // deterministic in photographs, depth and shadow passes.
                float wind=sin(v.uv.z+_YClock*6.7)+.35*sin(v.uv.z*3.1+_YClock*15.1);
                float tilt=sin(v.uv.z*1.37+_YClock*5.1);
                float amp=v.uv.x*v.uv.x*v.uv.w;
                float wick=sin(v.uv.z*8.43);
                float draw=sin(v.uv.z*3.61+_YClock*2.12);
                float2 draft=float2(.079*wind+.077*wick,.063*tilt+.054*draw);
                ws+=float3(draft.x,.043*tilt+.12*wick+.048*draw,draft.y)*amp;
            }
            return ws;
        }
        ENDHLSL
        Pass
        {
            Name "ForwardLit"
            Tags {"LightMode"="UniversalForwardOnly"}
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #pragma multi_compile _ LIGHTMAP_ON
            #pragma multi_compile _ DIRLIGHTMAP_COMBINED
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_ATLAS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "RoomPBR.hlsl"
            #include "ChapelIrradiance.hlsl"
            #include "TempleSurface.hlsl"
            TEXTURE2D(_R01BoardLUT); SAMPLER(sampler_R01BoardLUT);
            #include "EnvironmentSurface.hlsl"
            TEXTURE2D(_YWaterMirror); SAMPLER(sampler_YWaterMirror);
            float4 _YWaterPlane, _YHand;
            struct Vary
            {
                float4 cs:SV_POSITION;
                float3 ws:TEXCOORD0;
                float3 n:TEXCOORD1;
                float3 obj:TEXCOORD2;
                float2 uv:TEXCOORD3;
                float2 lm:TEXCOORD4;
            };
            Vary vert(MeshIn v)
            {
                Vary o=(Vary)0;
                OUTPUT_LIGHTMAP_UV(v.uv2,unity_LightmapST,o.lm);
                o.ws=TemplePosition(v);
                o.cs=TransformWorldToHClip(o.ws);
                o.n=TransformObjectToWorldNormal(v.n);
                o.obj=(_Emit>.5 && _Emit<2.5 && v.uv.z>7.5)?v.uv.xzw:v.p;
                o.uv=v.uv.xy;
                return o;
            }
            half4 frag(Vary i, FRONT_FACE_TYPE face:FRONT_FACE_SEMANTIC):SV_Target
            {
                float3 p=i.ws;
                float3 N=normalize(i.n)*IS_FRONT_VFACE(face,1.0,-1.0);
                float3 V=GetWorldSpaceNormalizeViewDir(p);
                float3 c=_A.rgb*_BaseColor.rgb;
                bool official=R01Interior(p);
                if (_Emit>.5)
                {
                    bool profiled=i.obj.y>7.5 && i.obj.y<14.4 && i.obj.z>=.042 && i.obj.z<=.541 && i.obj.x>=0 && i.obj.x<=1;
                    float freq=_YClock*10+(profiled?i.obj.y:dot(floor(p*2),float3(.33,1.19,2.47)));
                    float beat=sin(freq)*.055+sin(freq*2.2)*.038;
                    float f=pow(saturate(dot(N,V)),3);
                    float3 light=_YFire.rgb*float3(1,.89,.67)*(4.55+7.5*f)*(1+beat);
                    float cluster=(1-smoothstep(1.28,1.91,abs(p.x)))*(1-smoothstep(.51,1.05,abs(p.z+110.94)));
                    float closeCone=(1-smoothstep(1.1,4.4,distance(p,_WorldSpaceCameraPos)))*cluster;
                    light*=1-.63*closeCone*(.68+.32*_YuanBack);
                    if(profiled)
                    {
                        float h=i.obj.x;
                        float seed=sin(i.obj.y*8.43);
                        float lid=smoothstep(.47+.078*seed,.986,h);
                        float mantle=smoothstep(.021,.34,h);
                        float foot=exp2(-95*Ysq(h-.125));
                        float axis=pow(saturate(abs(dot(N,V))),1.44);
                        float heart=axis*(1-smoothstep(.24,.57,h))*(1-smoothstep(.32,.48,abs(h-.12)));
                        float3 edgeTint=lerp(float3(.96,.24,.047),float3(.062,.194,.68),_YuanBack);
                        float3 hotTint=lerp(float3(1.22,.79,.30),float3(.56,.85,1.22),_YuanBack);
                        float3 coreTint=lerp(float3(.32,.29,.68),float3(.19,.23,.51),_YuanBack);
                        float3 flame=lerp(edgeTint,hotTint,saturate(.13+.78*axis+.22*mantle-.51*lid));
                        flame=lerp(flame,coreTint,saturate(.61*foot+.32*heart));
                        flame*=(.86+1.9*mantle+1.8*axis)*(1-.53*lid)*(1-.66*heart)*(1+beat);
                        float rim=smoothstep(.25,.84,axis)*(1-lid);
                        flame*=1-_YuanBack*(.31+.14*seed+.18*(1-rim));
                        light=lerp(light,flame,1-smoothstep(3.92,10.6,distance(p,_WorldSpaceCameraPos)));
                    }
                    if (_Emit>2.5)light=lerp(float3(.046,.49,.51),float3(.56,.05,.025),_YuanBack)*(1.28+.16*sin(_YClock*.62+p.x));
                    if(official){
                        if(!R01SourceVisible(7))clip(-1);
                        return half4(light,1);
                    }
                    return half4(YAir(light,p),1);
                }
                if(!official && _SafeText>.5 && _SafeText<2.5)
                {
                    float3 ink=lerp(float3(.96,.70,.42),float3(.58,.79,.99),_YuanBack);
                    float shade=saturate(.44+.36*abs(N.z)+.41*N.y);
                    float4 grain=YGrain(float2(p.x+p.z*.95,p.y)*1.5);
                    float falloff=.44+.24*shade+.08*sin(p.y*2)+.19*(grain.r-.5);
                    float3 paper=ink*(falloff-.12*saturate(N.y));
                    return half4(c*(_SafeText>1.5 ? max(paper,.12) : ink*.218),1);
                }
                float3 mv=float3(1-2*_YuanBack,1,1);
                float3 normal=N*mv;
                float3 nn=N;
                float gloss=_Smooth;
                float metal=_Metal;
                float cavity=1;
                float3 w=p*mv;
                // TempleSurface converts derivatives of w back to world space itself.
                // Irradiance and weather still use the unmirrored vault coordinates.
                bool mural=_FrescoRatio>0;
                float mode=mural ? 2.0 : _Mode;
                float joint=mural ? 0.0 : _Joint*(1.0-.26*saturate(_ScanParams.y));
                if(mural) c=1;
                TempleSurface(w,N,i.obj,i.uv,mode,_Course,_Block,joint,c,nn,gloss,metal,cavity);
                YApplyEnvironment(w,N,mv,i.obj,mode,c,nn,gloss,metal,cavity);
                UNITY_BRANCH if(mural)
                    YApplyFresco(i.uv,w,c,gloss,metal);
                // Lime-wash and the ultramarine plaster share their substrate
                // across adjacent panels. Project colour clouds in room space,
                // leaving the painted subjects, borders and gilding intact.
                if(_YPalace>.5 && w.y>18.96 && w.z>-16.45 && abs(w.x)<7.93){
                    float2 coat=w.xz+float2(.29,-.14)*w.y;
                    float4 lime=YGrain(coat*.297);
                    float4 tooth=YGrain(coat*3.42+lime.rg*.124);
                    float blue=smoothstep(.009,.049,c.b-c.r)*saturate(1-metal);
                    float veil=(lime.g-.5)*.21+(tooth.b-.5)*.135;
                    if(mural){
                        c=lerp(c,c*float3(1.024,.996,.947),.45+veil);
                        gloss=clamp(gloss+.075*(tooth.g-.5),.074,.51);
                    }else{
                        c*=1+veil*(.35+.65*blue);
                        c+=blue*float3(.003,.005,.010)*(.6+lime.r);
                        gloss=lerp(gloss,.192+veil*.29,blue);
                    }
                    float3 tangent=tooth.rgb-.5;
                    nn=normalize(nn+(tangent-dot(nn,tangent)*nn)*.083*(1-metal));
                }
                float4 fixture=YFittings(p);
                if(_WeatherSeal<.5){
                    float3 under=c;
                    YWeather(w,normal,mode,fixture.g,c,gloss,cavity);
                    c=lerp(c,under,lerp(_Conservation,.57,(float)mural));
                }
                UNITY_BRANCH if(official)
                {
                    SurfaceData roomSurface=(SurfaceData)0;
                    roomSurface.albedo=clamp(c,.001,1);
                    roomSurface.metallic=saturate(metal);
                    roomSurface.smoothness=clamp(gloss,.04,.96);
                    roomSurface.occlusion=saturate(cavity);
                    roomSurface.alpha=1;
                    return RoomPBR(p,i.cs,nn,N,V,i.lm,roomSurface);
                }
                // The remaining rooms still own their previous baked data.
                float3 uvw=(w+normal*.215+float3(18,12,134))/float3(36,44,136);
                float4 baked=SAMPLE_TEXTURE3D_LOD(_YVault,sampler_YVault,uvw,0);
                float3 transfer=YLightAt(w,normal,baked,V,fixture);
                if(mural) transfer=YFrescoBounce(transfer,i.uv);
                if(w.y<1.15 && w.y>-.19 && abs(w.x+10.6)<1.31 && abs(w.z+73.2)<1.31)
                {
                    float2 stone=w.xz+float2(10.60,73.20);
                    float r=length(stone);
                    float mineral=YGrain(stone*1.33+float2(.04,.013)*w.y).r;
                    float salt=smoothstep(.31,.67,mineral+.08*normal.y);
                    float damp=(1-smoothstep(.23,.97,w.y+.41*(mineral-.5)))*(1-smoothstep(1.0,1.31,r));
                    c*=lerp(1,float3(.57,.66,.68),damp);
                    gloss=lerp(gloss,.50+.18*salt,damp);
                    c*=1-.21*salt*(1-smoothstep(.95,1.15,w.y));
                }
                if(_SafeText>2.5)
                {
                    // Weather-sealed vellum still receives the room, its three
                    // oil wicks and the player's shadow. Preserve ink contrast.
                    float2 fibreUV=float2(w.x*.81+w.z*.64,w.y);
                    float4 pulp=YGrain(fibreUV*float2(.65,1.41));
                    float4 ply=YGrain(fibreUV*float2(6.9,1.5)+pulp.rg*.08);
                    float mote=smoothstep(.68,.872,pulp.r*.45+ply.g*.55);
                    float fray=.29*(ply.b-.5)+.22*(pulp.g-.5)-.24*mote;
                    c=lerp(float3(.47,.284,.127),float3(.73,.551,.313),pulp.b)*(1+fray);
                    gloss=.182+.072*ply.r;
                    metal=0;
                    transfer=transfer*.54+lerp(float3(.291,.20,.131),float3(.166,.218,.32),_YuanBack)*(.84+.16*abs(N.z));
                }
                // The low choir stalls and the nave paving receive the same
                // window shaft at different roughnesses. Conserve the narrow
                // highlight at the upper lip, roll off strong bounced amber
                // in the shadow of the turned seat rails and the aisle piers.
                UNITY_BRANCH if(w.z < -82 && w.z > -109.5 && w.y>7.9 && w.y<12 && _YNight < .99) {
                    float low=(1-smoothstep(9.5,12,w.y))*smoothstep(-109.5,-107,w.z)
                             *(1-smoothstep(-85,-82,w.z))*(1-_YNight);
                    float occ=smoothstep(.33,1.75,dot(transfer,float3(.30,.56,.14)))*low;
                    float wood=(mode==4||mode==13)?1:0;
                    float factor=wood>.5? (.62-.115*saturate(normal.y)) : (mode==6?.205:.37);
                    transfer*=1-occ*factor*float3(1.06,.94,.42);
                }
                // Waterline, damp rising through the joints and hand-wear on the central newel.
                if(w.y<-2.5 && w.z<-49 && w.z>-72 && mode<3.5)
                {
                    float r=length(float2(w.x,w.z+60.5));
                    float4 patina=YGrain(w.xz*.41+w.y*float2(.019,-.15));
                    float low=1-smoothstep(-5.25,-4.69,w.y+.204*patina.b-.28*patina.r);
                    float stain=lerp(.20,.92,smoothstep(.19,.68,patina.g*.57+patina.r*.43));
                    float stepwell=1-smoothstep(2.19,2.56,r);
                    c*=1-low*stain*float3(.59,.43,.55);
                    gloss+=low*stain*.145;
                    c*=1-stepwell*(.15+.30*(1-saturate(N.y))+.20*patina.b);
                    c*=1-.46*stepwell*smoothstep(.18,.82,-N.y);
                }
                if(w.y<-5.92 && w.z>-9.27 && w.z<-7.73 && abs(w.x)<1 && mode==16)
                {
                    // The lamp flame stays bright. Patina on the cast brass
                    // breaks up the silhouette of the two hammered surrounds.
                    float4 age=YGrain((w.xy+float2(.33,-.46)*w.z)*1.83);
                    float oxide=smoothstep(.46,.78,age.r*.58+age.b*.42);
                    float oil=saturate(.24+.56*oxide+.17*abs(normal.y));
                    c=lerp(c,c*float3(.36,.57,.65),oil);
                    gloss=lerp(gloss,.24,oxide);
                }
                InputData input=(InputData)0;
                input.positionWS=p;
                input.positionCS=i.cs;
                input.normalWS=nn;
                input.viewDirectionWS=V;
                input.bakedGI=transfer;
                input.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.cs);
                input.shadowMask=half4(1,1,1,1);
                SurfaceData s=(SurfaceData)0;
                s.albedo=clamp(c,.001,1);
                s.metallic=saturate(metal);
                s.smoothness=clamp(gloss,.04,.96);
                s.occlusion=saturate(cavity);
                s.alpha=1;
                half3 col=UniversalFragmentPBR(input,s).rgb;
                // Preserve stone colour and relief beside the oil flame. Roll
                // off only the bright reflected radiance; don't hide the wick.
                if(w.y>12.5 && w.z>-16.5) {
                    float3 q=w-float3(6.48,14.52,-11.12);
                    float localOil=exp2(-.72*dot(q,q));
                    float luminance=dot(col,float3(.2126,.7152,.0722));
                    col*=rcp(1+.98*localOil*max(0,luminance-.206));
                }
                // The lantern has a frosted envelope. At arm's length, the
                // point approximation would otherwise blow out stone relief.
                if(_YHand.w>.5)
                {
                    float3 dp=p-_YHand.xyz;
                    float proximity=1-smoothstep(.24,1.10,dot(dp,dp));
                    float peak=max(col.r,max(col.g,col.b));
                    col*=lerp(1,rcp(1+1.82*max(0,peak-.038)),proximity);
                }
                // Grazing glints in aged gold, whose dark oxides retain some diffuse response.
                float glint=Pow4(1-saturate(dot(V,nn)));
                col+=((.12+.63*glint)*s.metallic*s.albedo*transfer)*cavity;
                if (mode==6 || mode==10 || mode==11)
                {
                    // Retroreflection from velvet strands along a grazing view.
                    float lint=(mode==10 ? .145 : .074) * (1.0-saturate(dot(nn,V)));
                    col+=lint*sqrt(s.albedo)*transfer*cavity*(1-s.metallic);
                }
                if (mode>8.5 && mode<9.5)
                {
                    float edge=pow(saturate(1-dot(nn,V)),2);
                    float ripple=YGrain(float2(w.x*.23,w.z+_YClock*.10)).g-.5;
                    float swim=abs(w.x+ripple*.22);
                    float strip=exp2(-6.0*Ysq(swim-.22))*smoothstep(-.25,.36,ripple);
                    float trim=exp2(-19.0*Ysq(swim-1.13))*smoothstep(-.26,.33,ripple);
                    float well=exp2(-.018*Ysq(w.z+11));
                    float initial=exp2(-.078*Ysq(w.z+22.5))*step(10,w.y);
                    col=col*.59+lerp(float3(.003,.011,.016),float3(.016,.047,.058),edge);
                    col+=_YFire.rgb*(strip*well*.29+trim*initial*.38)*edge;
                    col+=_YAperture.rgb*well*strip*.13*edge;
                    if(_YWaterPlane.x>.5 && abs(p.y-_YWaterPlane.y)<.018 && N.y>.80)
                    {
                        float2 screen=GetNormalizedScreenSpaceUV(i.cs);
                        float2 bias=mul((float3x3)UNITY_MATRIX_V,nn-N).xy;
                        float2 uv=screen+bias*float2(.10,.16)+float2(.004*ripple,.009*ripple);
                        float2 feather=min(screen,1-screen);
                        float valid=smoothstep(0,.048,min(feather.x,feather.y));
                        float2 pixel=_YWaterPlane.zw;
                        half3 mirror=SAMPLE_TEXTURE2D(_YWaterMirror,sampler_YWaterMirror,uv).rgb*.52;
                        mirror+=SAMPLE_TEXTURE2D(_YWaterMirror,sampler_YWaterMirror,uv+pixel*float2(.76,1.35)).rgb*.24;
                        mirror+=SAMPLE_TEXTURE2D(_YWaterMirror,sampler_YWaterMirror,uv-pixel*float2(.76,1.35)).rgb*.24;
                        float fresnel=saturate(.065+.74*edge);
                        half3 body=col*.44+float3(.004,.015,.017);
                        half3 surface=body*(1-fresnel)+min(mirror,3.65)*fresnel*float3(.82,.91,1);
                        col=lerp(col,surface,valid);
                    }
                    if(w.y<0&&w.z<-37)
                    {
                        float2 local=float2(w.x,w.z+41.04);
                        float4 f=YGrain(local*float2(.42,.65)+float2(.0,-_YClock*.17));
                        float4 bubbles=YGrain(local*float2(1.87,2.14)+float2(.08*sin(_YClock),-_YClock*.29));
                        float falls=w.x+.066*sin(4.13*w.x+.67*_YClock)+.082*(f.g-.5);
                        float gather=smoothstep(.17,.81,.5+.23*sin(5.42*falls+.86*sin(3.71*falls)+.16*_YClock)
                                             +.18*sin(13.12*falls+.41)+.09*sin(19.09*falls+.67*_YClock));
                        float front=local.y+.37*(f.r-.5)+.089*sin(w.x*5.24+_YClock*1.67)-.101*gather;
                        float edgeFlow=abs(front)+.12*abs(local.x);
                        float aerated=1-smoothstep(.082,.37+.41*gather,edgeFlow+.23*(bubbles.r-.5));
                        float spread=f.r*.39+bubbles.g*.38+f.b*.23;
                        float bubblesAtFoot=smoothstep(.36,.655,spread+.21*aerated);
                        float wave=sin(front*19-_YClock*6+f.g*6);
                        float foam=exp2(-2.6*Ysq(front))*(.174+.18*wave)*smoothstep(.42,.68,spread);
                        float filigree=exp2(-230*Ysq(spread-.49))*.23*exp2(-1.21*Ysq(front));
                        float mouth=1-smoothstep(1.35,1.98,abs(w.x)+.15*(f.g-.5));
                        float plume=mouth*(aerated*(.21+.72*bubblesAtFoot)*(.65+.63*gather)+foam+filigree);
                        col+=lerp(float3(.247,.396,.444),float3(.159,.246,.337),_YNight)*plume;
                    }
                    if(abs(w.y-13.66)<.015 && abs(w.x-5.08)<.28)
                    {
                        float dep=-w.z;
                        float k=round((dep-(dep<22?19.5:24.5))/1.05);
                        float2 bowl=float2(w.x-5.08,dep-(dep<22?19.5:24.5)-1.05*k);
                        float r=length(bowl);
                        float4 skin=YGrain(w.xz*.831+float2(.03,-.084)*_YClock);
                        float m=sin(82*r-_YClock*1.34+skin.r*4+dep);
                        float lip=smoothstep(.226,.26,r);
                        float dip=length(float2(w.x-5.10,dep-20.50));
                        float align=saturate((w.x-5.10)*5.9-(dep-20.5)*3.01+.38);
                        float meniscus=exp2(-1.95*Ysq(107*(dip-.092)))*(.12+.88*align);
                        float wave=exp2(-27*abs(dip-.116))*sin(132*dip+skin.r*2.1-_YClock*2.4);
                        float2 bank=bowl*(.073*m+lip*2.3)+float2(w.x-5.10,dep-20.50)*(.35*wave+1.48*meniscus);
                        float3 brushed=normalize(float3(.037*(skin.r-.5)+bank.x,1.0,.038*(skin.b-.5)-bank.y));
                        float3 ref=reflect(-V*mv,brushed);
                        float blades=sin(34*ref.x+sin(dep)*3+skin.r*3);
                        float pane=exp2(-212*Ysq(ref.x*.55+ref.z*.83+sin(dep*1.71)*.28))*(.68+.32*blades);
                        float faint=exp2(-96*Ysq(ref.z-.28+sin(dep)*.51));
                        float vermilion=exp2(-4.7*Ysq((r-.246)*30));
                        float phase=.5+.5*sin(1.64*(dep-bowl.y));
                        float3 pool=lerp(float3(.009,.024,.036),float3(.056,.091,.071),.42*skin.r+.58*phase);
                        float band=sin(19*ref.x+5*ref.z+1.8*skin.g+dep);
                        float reflection=smoothstep(.17,.81,band)*(.31+.69*phase)*(.36+.64*skin.b);
                        float3 sky=lerp(float3(.47,.50,.65),float3(.14,.23,.41),_YNight);
                        col=lerp(col,pool*(.32+.57*transfer)+.056*transfer,.63);
                        col+=(_YAperture.rgb*(.28*pane+.112*faint)+_YFire.rgb*vermilion*.089)*(.62+.38*skin.r);
                        col+=sky*(.18*reflection+.051*(.52+.48*wave)*phase+.15*meniscus+.11*pane);
                        col+=float3(.105,.049,.013)*meniscus*(.47+.53*skin.r);
                        col*=1-.41*lip;
                    }
                }
                // Keep brass bright without bleaching a close wall when the
                // inspection lantern brushes a jamb.
                // Preserve the bevel beneath the clustered sanctuary candles.
                if (w.y>9 && w.y<11.1 && abs(w.x)<2 && abs(w.z+110.95)<1.33)
                {
                    float spread=exp2(-1.09*Ysq(abs(w.x)-.96)-1.91*Ysq(w.z+110.94)-1.67*Ysq(w.y-9.92));
                    float peakWax=max(max(col.r,col.g),col.b);
                    col*=1-spread*(.25+.19*_YuanBack)*smoothstep(.19,1.24,peakWax);
                }
                // A gentle toe before the filmic curve keeps the faintly
                // illuminated, oxidised wood readable. Zero light stays black.
                if(w.y>12.51 && w.z>-16.5) {
                    float density=max(0,dot(col,float3(.2126,.7152,.0722)));
                    float toe=rcp(1+55*density);
                    float nearEye=1-smoothstep(1.3,5.2,distance(p,_WorldSpaceCameraPos));
                    float body=saturate(1-abs(normal.y));
                    float joinery=(mode==4 || mode==13 || mode==8 || mode==16) ? 1 : 0;
                    float closeRead=lerp(.52,1.28,nearEye);
                    float materialBias=.135+.41*body+.77*joinery;
                    col*=1+materialBias*toe*toe*closeRead*(1-.9*(float)mural);
                }
                float peak=max(max(col.r,col.g),col.b);
                if(peak>1.15)col*=(1.15+1.84*(peak-1.15)/(peak+.69))/peak;
                return half4(YAir(col,p),1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags {"LightMode"="ShadowCaster"}
            ZWrite On ZTest LEqual ColorMask 0 Cull Off
            HLSLPROGRAM
            #pragma vertex Cast
            #pragma fragment Blank
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightPosition, _LightDirection;
            float4 Cast(MeshIn i):SV_POSITION
            {
                float3 p=TemplePosition(i);
                float3 n=TransformObjectToWorldNormal(i.n);
            #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                float3 L=normalize(_LightPosition-p);
            #else
                float3 L=_LightDirection;
            #endif
                return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(p,n,L)));
            }
            half4 Blank():SV_Target{return 0;}
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask R ZWrite On
            HLSLPROGRAM
            #pragma vertex Depth
            #pragma fragment FragDepth
            float4 Depth(MeshIn i):SV_POSITION{return TransformWorldToHClip(TemplePosition(i));}
            half FragDepth(float4 p:SV_POSITION):SV_Target{return p.z;}
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags {"LightMode"="DepthNormalsOnly"}
            ZWrite On
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex DepthNormal
            #pragma fragment GNormal
            struct G{float4 cs:SV_POSITION;float3 n:TEXCOORD1;};
            G DepthNormal(MeshIn i){G o;o.cs=TransformWorldToHClip(TemplePosition(i));o.n=TransformObjectToWorldNormal(i.n);return o;}
            half4 GNormal(G i, FRONT_FACE_TYPE face:FRONT_FACE_SEMANTIC):SV_Target
            {
                return half4(normalize(i.n)*IS_FRONT_VFACE(face,1.0,-1.0),0);
            }
            ENDHLSL
        }
    }
}
