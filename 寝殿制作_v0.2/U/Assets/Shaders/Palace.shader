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
  [HideInInspector] _Imprint("Local receiving plane",Vector)=(0,0,0,0)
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
   TEXTURE2D(_DressingDay); TEXTURE2D(_DressingNight);
   TEXTURE2D(_PalaceImprint);
   TEXTURE2D(_PalaceContact); SAMPLER(sampler_PalaceContact);
   TEXTURE2D(_Albedo); SAMPLER(sampler_Albedo);
   TEXTURE2D(_Relief); SAMPLER(sampler_Relief);
   CBUFFER_START(UnityPerMaterial)
    float4 _Dye,_Finish,_Imprint;
    float _Kind,_Cull,_Emit;
   CBUFFER_END
   struct In {float3 p:POSITION;float3 n:NORMAL;float2 uv:TEXCOORD0;};
   struct V {float4 cs:SV_POSITION;float3 p:TEXCOORD0;float3 n:TEXCOORD1;float2 uv:TEXCOORD2;float3 local:TEXCOORD3;float3 geom:TEXCOORD4;};
   V Vert(In i) {
    V o;o.p=TransformObjectToWorld(i.p);o.n=TransformObjectToWorldNormal(i.n);
    o.local=i.p;o.geom=i.n;o.cs=TransformWorldToHClip(o.p);o.uv=i.uv;return o;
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
    float3 obj=i.local,an=abs(i.geom);
    bool wood=_Kind==5, rock=_Kind==3;
    float2 plane=an.y>max(an.x,an.z)?obj.xz:(an.x>an.z?obj.zy:obj.xy);
    if(wood||rock){
     // World scale is continuous across the bevel. Avoid blowing up each UV island's end grain.
     uv=rock?plane*.68:plane*float2(.69,1.12);
     if(wood && an.y<.65 && obj.y>.12)uv=plane.yx*float2(.64,1.27)+.174;
    }
    float3 color=SAMPLE_TEXTURE2D(_Albedo,sampler_Albedo,uv).rgb*_Dye.rgb;
    float2 tile=uv;
    if(_Kind==1)tile=w.xz*2.6;
    if(_Kind==2)tile=plane*3.74;
    float4 rel=SAMPLE_TEXTURE2D(_Relief,sampler_Relief,tile);
    float3 normal=detail(N,p,tile,(rel.xy*2-1)*_Finish.w);
    float patina=0;
    if(wood || rock) {
     float m=rel.b-.5;
     float stain=YGrain(float2(dot(w.xz,float2(1.36,.57)),w.y*1.1)+w.z*.63).r-.5;
     color*=max(.28,1+m*(wood?1.63:1.24)+.158*stain);
     if(wood)color*=float3(1.09,1.13,1.135)+float3(-.14,.14,.24)*m;
     patina=.61*(rel.a-.5)+.12*stain;
    }
    float4 grain=YGrain(w.xz*.46+w.yy*float2(.13,.62));
    if(_Kind==2)color*=.96+.12*grain.g;
    if(rock){
     // Firebox shadow: soot feathers into the voussoirs but does not affect freestanding stone.
     float inside=smoothstep(5.96,6.41,w.x)*(1-smoothstep(6.91,7.16,w.x))*(1-smoothstep(.72,1.04,abs(w.z+7.965)));
     float smoke=inside*(1-smoothstep(14.76,15.23,w.y+grain.g*.15));
     color*=1-.38*smoke;
     color*=.952+.105*grain.r;
    }
    if(_Kind==4){
     float3 anchor=TransformObjectToWorld(float3(0,0,0));
     float bias=frac(sin(dot(float3(abs(anchor.x),anchor.yz),float3(1.31,1.71,2.17)))*132.26);
     color*=bias<.18 ? float3(.21,.51,.78) : bias<.37 ? float3(.38,.75,.43) :
            bias<.62 ? float3(1.24,1.55,1.38) : bias<.77 ? float3(1.47,.72,.87) : float3(.69,.59,.68);
    }
    if(_Finish.z>.4){
     float cloth=YGrain(plane*5.3+float2(.65,.13)).g-.5;
     float tuft=dot(rel.xy-.5,float2(.42,.25));
     color*=.981+.16*cloth+tuft;
    }
    if(_Kind==6){
     float2 brick=floor(float2((obj.x+.775)/.245+.5*fmod(floor((obj.y-.222)/.121),2),(obj.y-.222)/.121));
     float key=frac(sin(dot(brick,float2(13.67,9.018)))*4335.19);
     float ash=smoothstep(.31,1.49,obj.y+.31*grain.r+.09*key);
     float faceClay=1+.25*(key-.5)+.67*(rel.b-.5);
     color*=faceClay*lerp(float3(.85,.74,.61),float3(.19,.24,.26),ash);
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
    s.smoothness=clamp(_Finish.y+patina+.081*(grain.x-.5)-wear*.16,.02,.96);
    s.smoothness=lerp(s.smoothness,.61,stone);
    bool workedSilver=_Kind==9 || _Kind==10;
    if(workedSilver) {
     // Chased recesses hold oxide while rolled lips polish with use.
     float chase=saturate((_Kind==10?.49:.12)+.58*(.49-rel.b)+.19*(grain.r-.5));
     float lip=smoothstep(.52,.92,abs(i.geom.y));
     float brush=YGrain(float2(dot(obj.xz,float2(2.3,1.7)),obj.y*15.1)).g;
     s.smoothness=clamp(s.smoothness+.097*lip-.15*chase+.088*(brush-.5),.48,.92);
     s.albedo*=lerp(float3(.98,.965,.93),float3(.53,.50,.465),chase);
    }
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
     if(workedSilver){
      // Soft reflected architecture, with local stone counter and dark
      // wainscot below the horizon. The windows are above, never at eye level.
      float low=smoothstep(-.36,.35,r.y);
      float rough=1-s.smoothness;
      float sky=pow(opening,lerp(8.,58.,s.smoothness*s.smoothness))*sampled.b;
      float wallWash=smoothstep(.29,2.38,hit.y)*(1-smoothstep(3.09,6.9,hit.y));
      float pilaster=1-smoothstep(.04,.52+rough,pier);
      float3 ash=lerp(float3(.295,.269,.238),silver,low);
      float3 bounced=lerp(float3(.55,.53,.49),float3(.29,.28,.26),low)*indirect;
      // Retain the cool silver body and a broad reflected oculus.
      float yLight=dot(col,float3(.2126,.7152,.0722));
      col=lerp(col,yLight*float3(.955,.994,1.064),.61*(1-.65*_YNight));
      float3 skylight=lerp(float3(.86,.95,1.10),float3(.23,.32,.58),_YNight);
      float arch=facingWall*(.096*wallWash+.192*pilaster*wallWash);
      col+=s.metallic*sqrt(s.albedo)*(bounced+ash*(.42*edgeLight+.086*grazing*sampled.g)+skylight*(1.84*sky+arch+.17*pow(saturate(r.y),3.)*sampled.g));
     }else col+=s.metallic*sqrt(s.albedo)*(.29*indirect+silver*(2.42*glint+edgeLight+sparkle));
     if(_Kind==8){
      // Project the reflected ray through a 113 degree lens, 16:10. The plate
      // is convex, so the curved surface carries a changing, reduced image.
      float2 shift=float2(-r.z*.625,r.y)*(.33094/max(.1,r.x));
      float aperture=(1-smoothstep(.41,.499,max(abs(shift.x),abs(shift.y))))*smoothstep(.06,.18,r.x);
      float2 focus=saturate(.5+shift);
      float3 lit=SAMPLE_TEXTURE2D_LOD(_DressingDay,sampler_LinearClamp,focus,1.45).rgb;
      float3 dim=SAMPLE_TEXTURE2D_LOD(_DressingNight,sampler_LinearClamp,focus,1.45).rgb;
      float3 image=lerp(lit,dim,_YNight);
      image=lerp(image,image.bgr*float3(.66,.85,1),.58*_YuanBack);
      float polish=(.83+grain.r*.17)*(1-.55*wear);
      col=lerp(col,col*.094+image*polish+.026*indirect,aperture);
     }
    }
    if((_Kind==1 || _Kind==2) && v.y < .35){
     float ao=SAMPLE_TEXTURE2D(_PalaceContact,sampler_PalaceContact,v.xz/16+.5).r;
     col*=lerp(float3(.13,.084,.054),1,ao);
    }
    if(_Imprint.x>0){
     float2 st=(clamp(obj.xz/_Imprint.x+.5,.005,.995)+_Imprint.zw)*.25;
     float ao=SAMPLE_TEXTURE2D(_PalaceImprint,sampler_LinearClamp,st).r;
     float planeWeight=(1-smoothstep(.006,.039,abs(obj.y-_Imprint.y)))*smoothstep(.3,.85,N.y);
     col*=lerp(1,ao,planeWeight);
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
