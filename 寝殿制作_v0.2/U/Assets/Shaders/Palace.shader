Shader "Yuan/Palace"
{
 Properties {
  [NoScaleOffset] _Albedo("Colour",2D)="white"{}
  [NoScaleOffset] _Relief("Relief",2D)="bump"{}
  _Finish("Metal smooth pile relief",Vector)=(0,.28,0,0)
  _Dye("Tint",Color)=(1,1,1,1)
  _Kind("Surface",Float)=0
  _Cull("Cull",Float)=0
  _Emit("Light",Float)=0
 }
 SubShader {
  Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "UniversalMaterialType"="Lit" }
  Pass {
   Name "ForwardLit"
   Tags {"LightMode"="UniversalForwardOnly"}
   Cull [_Cull]
   HLSLPROGRAM
   #pragma target 4.5
   #pragma vertex Vert
   #pragma fragment Frag
   #pragma multi_compile _ _ADDITIONAL_LIGHTS
   #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
   #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
   #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
   #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
   #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
   #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
   #pragma multi_compile_fragment _ _REFLECTION_PROBE_ATLAS
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
   #include "ChapelIrradiance.hlsl"
   TEXTURE2D(_PalaceContact); SAMPLER(sampler_PalaceContact);
   TEXTURE2D(_Albedo); SAMPLER(sampler_Albedo);
   TEXTURE2D(_Relief); SAMPLER(sampler_Relief);
   CBUFFER_START(UnityPerMaterial)
    float4 _Dye,_Finish;
    float _Kind,_Cull,_Emit;
   CBUFFER_END
   struct In {float3 p:POSITION;float3 n:NORMAL;float2 uv:TEXCOORD0;};
   struct V {float4 cs:SV_POSITION;float3 p:TEXCOORD0;float3 n:TEXCOORD1;float2 uv:TEXCOORD2;};
   V Vert(In i) {
    V o;o.p=TransformObjectToWorld(i.p);o.n=TransformObjectToWorldNormal(i.n);
    o.cs=TransformWorldToHClip(o.p);o.uv=i.uv;return o;
   }
   float3 detail(float3 n,float3 p,float2 uv,float2 d) {
    float3 a=ddx(p),b=ddy(p),a2=cross(b,n),b2=cross(n,a);
    float2 x=ddx(uv),y=ddy(uv);
    float3 u=a2*x.x+b2*y.x,v=a2*x.y+b2*y.y;
    return normalize(n+(d.x*u+d.y*v)*rsqrt(max(1e-15,max(dot(u,u),dot(v,v)))));
   }
   half4 Frag(V i,FRONT_FACE_TYPE face:FRONT_FACE_SEMANTIC):SV_Target {
    float3 p=i.p,N=normalize(i.n)*IS_FRONT_VFACE(face,1.0,-1.0);
    float3 w=p*float3(1-2*_YuanBack,1,1);
    float3 view=GetWorldSpaceNormalizeViewDir(p);
    float2 uv=i.uv;
    float3 color=SAMPLE_TEXTURE2D(_Albedo,sampler_Albedo,uv).rgb*_Dye.rgb;
    float2 tile=uv;
    if(_Kind==1)tile=w.xz*2.6;
    if(_Kind==2)tile=uv*float2(9,4);
    float3 rel=SAMPLE_TEXTURE2D(_Relief,sampler_Relief,tile).rgb;
    float3 normal=detail(N,p,tile,(rel.xy*2-1)*_Finish.w);
    float4 grain=YGrain(w.xz*.46+w.yy*float2(.13,.62));
    if(_Kind==2)color*=.96+.12*grain.g;
    if(_Kind==3)color*=.93+.127*grain.r;
    if(_Kind==4){
     float3 anchor=TransformObjectToWorld(float3(0,0,0));
     float bias=frac(sin(dot(float3(abs(anchor.x),anchor.yz),float3(1.31,1.71,2.17)))*132.26);
     color*=bias<.18 ? float3(.21,.51,.78) : bias<.37 ? float3(.38,.75,.43) :
            bias<.62 ? float3(1.24,1.55,1.38) : bias<.77 ? float3(1.47,.72,.87) : float3(.69,.59,.68);
    }
    if(_Kind==7)return half4(YAir(lerp(color,float3(.58,.72,1),_YuanBack)*lerp(6.0,5.6,_YNight)*(1+.10*sin(8*_YClock+w.x*21)),p),1);
    float3 v=w-float3(0,13,-8.5);
    float3 n=normal*float3(1-2*_YuanBack,1,1);
    float d=length(v.xz);
    float stone=0;
    if(_Kind==1){
     float ring=smoothstep(3.02,3.045,d)*(1-smoothstep(3.61,3.63,d))*smoothstep(.94,.97,abs(v.x));
     stone=max(ring,1-smoothstep(1.22,1.24,d));
     float3 fleck=YGrain(w.xz*.914+grain.rg*.094).rgb;
     float3 fine=YGrain(w.xz*4.7).rgb;
     float fibre=dot(fine-.5,float3(.47,.43,.39));
     float ochre=dot(color,float3(.299,.587,.114));
     float field=smoothstep(3.6,3.63,d)*smoothstep(.94,.97,abs(v.x));
     color=lerp(color,ochre.xxx,lerp(.082,.41,field));
     float dust= .48*(fleck.r-.47)+.51*fibre+.19*(grain.g-.52);
     float3 wool=color*(1+dust)+float3(.048,.021,.013)*saturate(.46+dust);
     float3 marble=color*(.92+.24*grain.g+.16*(fine.g-.46));
     marble*=.80+.2*smoothstep(.0,.047,abs(fleck.g+grain.r*.28-.598));
     color=lerp(wool,marble,stone);
     normal=normalize(lerp(normal,N,stone*.83));
    }
    float3 indirect=YPalaceLightAt(w,n);
    float wear=saturate(_YGrime*.19)*smoothstep(.28,.75,grain.x);
    color=lerp(color,color*float3(.54,.36,.31),wear);
    InputData input=(InputData)0;
    input.positionWS=p;input.positionCS=i.cs;input.normalWS=normal;input.viewDirectionWS=view;
    input.bakedGI=indirect;input.shadowMask=half4(1,1,1,1);
    input.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.cs);
    SurfaceData s=(SurfaceData)0;
    s.albedo=clamp(color,.001,1);s.alpha=1;
    s.smoothness=clamp(_Finish.y+.058*(grain.x-.5)-wear*.16,.02,.96);
    s.smoothness=lerp(s.smoothness,.61,stone);
    s.metallic=_Finish.x;s.occlusion=1;
    float3 col=UniversalFragmentPBR(input,s).rgb;
    // Preserve grain and stitch detail on dark furnishings in indirect light.
    float shade=dot(col,float3(.2126,.7152,.0722));
    col*=1+(.31+.49*_YNight)*(1-stone)*rcp(1+62*shade);
    float grazing=1-saturate(dot(normal,view));
    col+=_Finish.z*(.05+.21*grazing*grazing)*sqrt(s.albedo)*indirect;
    if(s.metallic>.15) {
     float3 r=reflect(-view,normal)*float3(1-2*_YuanBack,1,1);
     float3 up=normalize(float3(-v.x,11.79-v.y,-v.z));
     float3 probe=(w+.08*n+float3(8,-12.5,16.5))/float3(16,13,16);
     float4 sampled=SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_LinearClamp,probe,0);
     float opening=saturate(dot(r,up));
     float glint=pow(opening,84)*sampled.b;
     // Project the reflected ray on the real circular wall. Pale piers
     // alternate with darker timber and break up the silver's broad highlight.
     float a=max(.0001,dot(r.xz,r.xz)), b=dot(r.xz,v.xz);
     float t=(-b+sqrt(max(0,b*b+a*(52.42-dot(v.xz,v.xz)))))/a;
     float3 hit=v+t*r;
     float pier=abs(cos(4*atan2(hit.x,hit.z)));
     float arc=1-smoothstep(.082,.29,pier);
     float band=smoothstep(1.25,1.76,hit.y)*(1-smoothstep(3.54,4.24,hit.y));
     float rim=arc*smoothstep(.19,.74,hit.y)*(1-smoothstep(5.2,6.1,hit.y));
     float facingWall=saturate(sampled.g*2.3+.09);
     float sparkle=(.31*band+.79*rim)*facingWall*s.smoothness;
     float edgeLight=sampled.g*(.11+.52*smoothstep(.64,.91,r.y)+.17*grazing);
     float3 silver=lerp(float3(.96,.89,.76),float3(.25,.365,.65),_YNight);
     col+=s.metallic*sqrt(s.albedo)*(.29*indirect+silver*(2.42*glint+edgeLight+sparkle));
    }
    if((_Kind==1 || _Kind==2) && v.y < .35){
     float ao=SAMPLE_TEXTURE2D(_PalaceContact,sampler_PalaceContact,v.xz/16+.5).r;
     col*=lerp(float3(.13,.084,.054),1,ao);
    }
    return half4(YAir(col,p),1);
   }
   ENDHLSL
  }
  UsePass "Yuan/Stone/ShadowCaster"
  UsePass "Yuan/Stone/DepthOnly"
  UsePass "Yuan/Stone/DepthNormals"
 }
}
