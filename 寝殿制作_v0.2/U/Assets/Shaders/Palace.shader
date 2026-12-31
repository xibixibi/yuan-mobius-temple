Shader "Yuan/Palace"
{
 Properties {
  [NoScaleOffset] _Albedo("Colour",2D)="white"{}
  [NoScaleOffset] _Relief("Relief",2D)="bump"{}
  [NoScaleOffset] _Micro("Fine cut",2D)="gray"{}
  _Craft("Cut repeats thread",Vector)=(0,1,1,0)
  _Finish("Metal smooth pile relief",Vector)=(0,.28,0,0)
  _Dye("Tint",Color)=(1,1,1,1)
  _Kind("Surface",Float)=0
  _Cull("Cull",Float)=0
  _Emit("Light",Float)=0
  [HideInInspector] _Imprint("Local receiving plane",Vector)=(0,0,0,0)
  [HideInInspector] _Touch("Pull centre and radius",Vector)=(0,0,0,0)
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
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
   #include "RoomPBR.hlsl"
   #include "HearthSurface.hlsl"
   TEXTURE2D(_Albedo); SAMPLER(sampler_Albedo);
   TEXTURE2D(_Relief); SAMPLER(sampler_Relief);
   CBUFFER_START(UnityPerMaterial)
    float4 _Dye,_Finish,_Imprint,_Craft,_Touch;
    float _Kind,_Cull,_Emit;
   CBUFFER_END
   #include "PalaceFinish.hlsl"
   struct In {float3 p:POSITION;float3 n:NORMAL;float2 uv:TEXCOORD0;float2 uv2:TEXCOORD1;};
   struct V {float4 cs:SV_POSITION;float3 p:TEXCOORD0;float3 n:TEXCOORD1;float2 uv:TEXCOORD2;float3 local:TEXCOORD3;float3 geom:TEXCOORD4;float2 lm:TEXCOORD5;};
   // Use the same unflipped wick coordinates and beat as PalaceLights.
   // The small height offset is the mean distance from wick tip to flame.
   float WickPhase() {
    float3 base=TransformObjectToWorld(float3(0,0,0));
    base.x*=1-2*_YuanBack;
    base.y+=_Kind==16?.039:.05;
    return dot(base,float3(11.9,7.6,18.5));
   }
   float WickFlux() {
    float phase=WickPhase();
    return 1+.024*sin(8.7*_YClock+phase)+.011*sin(16.7*_YClock-.41*phase);
   }
   V Vert(In i) {
    if(_Kind==16){
     float h=saturate(i.uv.y),phase=_YClock*8.7+WickPhase();
     i.p.xz+=h*h*float2(.006*sin(phase-h*1.9)+.003*sin(phase*1.74),.004*cos(phase*.56+h));
     i.p.y*=1+.073*sin(phase*1.26)+.039*cos(phase*2.31);
    }
    V o=(V)0;
    OUTPUT_LIGHTMAP_UV(i.uv2,unity_LightmapST,o.lm);
    o.p=TransformObjectToWorld(i.p);o.n=TransformObjectToWorldNormal(i.n);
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
    if(_Kind==12)uv=HearthBarkUV(w,uv);
    float3 obj=i.local,an=abs(i.geom);
    bool wood=_Kind==5, rock=_Kind==3;
    float2 plane=an.y>max(an.x,an.z)?obj.xz:(an.x>an.z?obj.zy:obj.xy);
    if(wood||rock){
     // Legacy solids use planar mapping. A joiner can instead tag a whole
     // island with U>=14: +U follows the fibres, +V crosses them.
     // Do this per island, never select a new axis mid-way round its bevel.
     uv=rock?plane*.68:plane*float2(.69,1.12);
     if(wood && an.y<.65)uv=plane.yx*float2(.64,1.27)+.174;
     if(wood && i.uv.x>=14)uv=i.uv-float2(16,0);
     if(rock && i.uv.x>=30)uv=(i.uv-float2(32,0))*.68;
     // Give repeated castings and boards a different cut without changing
     // the UV direction or restarting the grain at a mitre.
     float3 origin=TransformObjectToWorld(float3(0,0,0));
     origin.x*=1-2*_YuanBack;
     uv+=frac(origin.xz*float2(.291,.467)+origin.zx*float2(.138,.219));
    }
    float3 color=SAMPLE_TEXTURE2D(_Albedo,sampler_Albedo,uv).rgb*_Dye.rgb;
    float2 tile=uv;
    if(_Kind==1)tile=w.xz*2.6;
    if(_Kind==2)tile=_Craft.x==4?obj.xz*3.74:uv*_Craft.yz*.72;
    // Follow the developed intonaco across the curved bay. Retain the
    // original fresco atlas as pigment, adding only the mineral surface.
    if(_Kind==11)tile=uv*float2(6.75,9.28);
    if((_Kind>=13 && _Kind<=15)||_Kind==17||_Kind==18)tile=(obj.xy+obj.zz*float2(.56,.35))*2.51;
    float4 rel=SAMPLE_TEXTURE2D(_Relief,sampler_Relief,tile);
    float3 normal=detail(N,p,tile,(rel.xy*2-1)*_Finish.w);
    float patina=0;
    if(wood || rock) {
     float m=rel.b-.5;
     float stain=YGrain(float2(dot(w.xz,float2(1.36,.57)),w.y*1.1)+w.z*.63).r-.5;
     color*=max(.28,1+m*(wood?1.63:1.24)+.158*stain);
     if(wood)color*=float3(1.025,1.14,1.155)+float3(-.14,.14,.24)*m;
     patina=.61*(rel.a-.5)+.12*stain;
    }
    float4 grain=YGrain(w.xz*.46+w.yy*float2(.13,.62));
    if(_Kind==2)color*=.96+.12*grain.g;
    if(_Kind==11){
     float tooth=YGrain(tile*2.21).g-.5;
     color*=1+.37*(rel.b-.5)+.124*tooth+.084*(grain.g-.5);
     patina=.19*(rel.a-.5);
    }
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
     float cloth=YGrain(tile*1.37+float2(.65,.13)).g-.5;
     float tuft=dot(rel.xy-.5,float2(.42,.25));
     color*=.981+.16*cloth+tuft;
    }
    if(_Kind==6)HearthClay(obj,grain,rel,i.uv,color,patina);
    if(_Kind==17||_Kind==18){
     // Edge bands are burnished after assembly. Recessed shoulders face down
     // and keep a warm umber deposit. No world-space copper stain mask.
     float score=YGrain(float2(dot(obj.xz,float2(1.43,2.1)),obj.y*34)).r-.5;
     float recess=saturate(-N.y*.88+.16*(grain.g-.5));
     float rubbed=_Kind==18?.93:smoothstep(.45,.99,N.y)*.48;
     color*=1+.115*score+.14*(rel.g-.5);
     color*=lerp(1.,float3(.47,.34,.30),recess*(1.-.67*rubbed));
     patina=.033*rubbed+.054*score-.087*recess;
     // Broad polished transition on the rounded die edge. No subpixel
     // foil, overlay, or extra silhouette at either rolled lip.
     if(_Kind==17 && obj.y<.58 && dot(obj.xz,obj.xz)>.014){
        float y=min(abs(obj.y-.0125),abs(obj.y-.568));
        float roll=1-smoothstep(.001,.007+fwidth(obj.y),y);
        color=lerp(color,float3(.61,.305,.093),roll*.68);
        patina-=.09+.085*roll;
     }
    }
    if(_Kind==20){
     // Two intertwined fillets fired into the enamel bands on the vessel.
     float a=atan2(obj.x,obj.z);
     float band=obj.y>.9?1.052:.756;
     float lines=abs(abs(obj.y-band)-.00335*abs(sin(a*12)));
     float aa=max(fwidth(lines)*.62,.00024);
     float cut=1-smoothstep(.00069-aa,.00069+aa,lines);
     color=lerp(color,float3(.74,.38,.116),cut*.92);
     patina=.055*cut;
    }
    if(_Kind==19)patina=.13*(rel.r-.5)+.048*(grain.g-.5);
    if(_Kind>=13 && _Kind<=15){
     // Rolled, burnished or blued metal. Alloys read by value, with
     // a coherent finish even at the UV poles of small forged parts.
     bool gilt=_Kind==14 && _Finish.y>.64;
     float3 tint=_Kind==13?float3(.443,.207,.069):(_Kind==14?float3(.646,.368,.133):float3(.099,.086,.076));
     if(gilt)tint=float3(.838,.538,.154);
     float bruise=saturate(.76*grain.r+.24*grain.b);
     float brush=YGrain((obj.xy+obj.zz*float2(.56,.29))*float2(1.2,5.7)).g;
     float scale=smoothstep(.50,.85,.53*brush+.47*grain.x);
     color=tint*(.81+.45*bruise+.13*(brush-.5))*(1-(gilt?.065:.23)*scale);
     patina=.14*(brush-.5)-(gilt?.047:.13)*scale-.065*(1-bruise);
    }
    if(_Kind==16){
     float h=saturate(uv.y),core=abs(dot(view,N));
     float light=.82*(.5+.61*core);
     float3 edge=lerp(float3(.31,.32,.82),float3(1,.25,.027),smoothstep(.02,.25,h));
     float3 c=lerp(edge,float3(1,.777,.29),smoothstep(.13,.65,core)*(1-smoothstep(.52,1.,h)));
     if(!R01SourceVisible(7))clip(-1);
     c=lerp(c,c.bgr*float3(.59,.89,1.18),_YuanBack);
     return half4(c*(4.2+4.6*light)*(1-.62*h*h)*WickFlux(),1);
    }
    if(_Kind==7){
     if(!R01SourceVisible(7))clip(-1);
     return half4(lerp(color,float3(.58,.72,1),_YuanBack)*5.8*WickFlux(),1);
    }
    float3 v=w-float3(0,13,-8.5);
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
     color=lerp(color,ochre.xxx,lerp(.054,.146,field));
     float dust= .26*(fleck.r-.47)+.365*fibre+.106*(grain.g-.52);
     float3 wool=color*(1+dust)+float3(.048,.021,.013)*saturate(.46+dust);
     float3 marble=color*(.92+.24*grain.g+.16*(fine.g-.46));
     marble*=.80+.2*smoothstep(.0,.047,abs(fleck.g+grain.r*.28-.598));
     color=lerp(wool,marble,stone);
     // Dyed, clipped pile stands slightly proud of the ground cloth.
     // Soften the slope in the distance as the small motifs collapse.
     const float2 thread=float2(.00024414,0);
     float2 sizeInTexels=fwidth(uv)*4096;
     float density=rcp(1+.43*max(sizeInTexels.x,sizeInTexels.y));
     float3 across=SAMPLE_TEXTURE2D(_Albedo,sampler_Albedo,uv-thread.xy).rgb
                  -SAMPLE_TEXTURE2D(_Albedo,sampler_Albedo,uv+thread.xy).rgb;
     float3 along=SAMPLE_TEXTURE2D(_Albedo,sampler_Albedo,uv-thread.yx).rgb
                 -SAMPLE_TEXTURE2D(_Albedo,sampler_Albedo,uv+thread.yx).rgb;
     float3 dyeWeight=float3(.38,.5,.12);
     float2 raised=float2(dot(across,dyeWeight),dot(along,dyeWeight));
     normal=detail(normal,p,uv,raised*density*.72);
     normal=normalize(lerp(normal,N,stone*.83));
    }
    float wear=saturate(_YGrime*.19)*smoothstep(.28,.75,grain.x);
    YFinish finish=YFineFinish(p,obj,v,N,view,uv,rel,grain,stone,normal,color,patina);
    if(_Kind==15)HearthIron(obj,i.uv,color,patina,finish.metal);
    color=lerp(color,color*float3(.54,.36,.31),wear);
    SurfaceData s=(SurfaceData)0;
    s.albedo=clamp(color,.001,1);s.alpha=1;
    s.smoothness=clamp(_Finish.y+patina+.081*(grain.x-.5)-wear*.16,.02,.96);
    s.smoothness=lerp(s.smoothness,.603+.114*(grain.g-.5)-wear*.11,stone);
    bool workedSilver=_Kind==9 || _Kind==10;
    if(workedSilver) {
     // Chased recesses hold oxide while rolled lips polish with use.
     float chase=saturate((_Kind==10?.39:.068)+.27*(grain.r-.5));
     float lip=smoothstep(.52,.92,abs(i.geom.y));
     float brush=YGrain(float2(dot(obj.xz,float2(2.3,1.7)),obj.y*15.1)).g;
     s.smoothness=clamp(s.smoothness+.097*lip-.15*chase+.088*(brush-.5),.48,.92);
     s.albedo*=lerp(float3(.98,.965,.93),float3(.53,.50,.465),chase);
    }
    if(_Craft.x==3)s.smoothness=YFinishSmoothness(s.smoothness,normal);
    s.metallic=finish.metal;s.occlusion=finish.occlusion;
    // Yarn lay changes the roughness of the surface; any visible
    // grazing highlight must come from an actual light or probe.
    s.smoothness=clamp(s.smoothness+.08*finish.nap,.02,.96);
    if(_Kind==12 && R01SourceVisible(6))
     s.emission=HearthCoal(w,SAMPLE_TEXTURE2D(_Albedo,sampler_Albedo,uv).a);
    return RoomPBR(p,i.cs,normal,N,view,i.lm,s);
   }
   ENDHLSL
  }
  UsePass "Yuan/Stone/ShadowCaster"
  UsePass "Yuan/Stone/DepthOnly"
  UsePass "Yuan/Stone/DepthNormals"
 }
}
