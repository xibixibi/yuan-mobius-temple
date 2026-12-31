Shader "Yuan/Vigil"
{
    Properties { _Pane("Blown glass",Float)=0 }
    SubShader {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass {
            Tags { "LightMode"="UniversalForward" }
            ZWrite Off Cull Back Blend One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_ATLAS
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #define _SURFACE_TYPE_TRANSPARENT 1
            #define _ALPHAPREMULTIPLY_ON 1
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "RoomPBR.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float _Pane;
            CBUFFER_END
            struct V { float4 cs:SV_POSITION; float3 w:TEXCOORD0; float3 local:TEXCOORD1; float3 n:TEXCOORD2; };
            V Vert(float4 p:POSITION,float3 n:NORMAL) {
                V i;
                i.cs=TransformObjectToHClip(p.xyz); i.w=TransformObjectToWorld(p.xyz);
                i.local=p.xyz; i.n=TransformObjectToWorldNormal(n); return i;
            }
            half4 Frag(V i):SV_Target {
                float3 dir=normalize(i.local-TransformWorldToObject(GetCameraPositionWS()));
                if(_Pane>.5){
                    float3 v=GetWorldSpaceNormalizeViewDir(i.w);
                    float3 N=normalize(i.n);
                    // Standard URP premultiplied dielectric. The moving flame
                    // is visible through it, and the actual probe/light list
                    // supplies its reflections, including the wick point source.
                    float rim=pow(1-saturate(dot(v,N)),5);
                    SurfaceData glass=(SurfaceData)0;
                    glass.albedo=half3(.27,.32,.34);
                    glass.smoothness=.76;
                    glass.occlusion=1;
                    glass.alpha=.042+.62*rim;
                    return RoomPBR(i.w,i.cs,N,N,v,float2(0,0),glass);
                }
                if(!R01SourceVisible(8)) return 0;
                // Front-to-back integration between the actual entry and exit
                // faces of the wick volume. The root stays at the cotton tip.
                float3 p=i.local;
                float3 end=float3(.0725,.095,.0725)*sign(dir)+float3(0,.083,0);
                float3 hit=(end-p)/(dir+1e-7);
                float stepSize=clamp(min(hit.x,min(hit.y,hit.z)),0,.275)/24.;
                float t=_YClock;
                float lengthM=.147+.009*sin(7.3*t)+.005*cos(13.45*t+.5*sin(3.3*t));
                float3 radiance=0;float trans=1;
                [unroll(24)]
                for(int j=0;j<24;j++){
                    float3 s=p+dir*(j+.5)*stepSize;
                    float h=saturate((s.y+.004)/lengthM);
                    float2 bend=float2(sin(5.73*t-3*h+.79*sin(t*2.08)),cos(4.26*t-h*4.6));
                    s.xz-=.017*h*h*bend+.004*h*float2(sin(11*t-h*9),cos(8*t-h*7));
                    float r=length(s.xz);
                    float width=.028*sqrt(saturate(h*4))*(1-h)*(1+.074*sin(14*t-7*h));
                    float x=r/(width+.0023);
                    float edge=smoothstep(.0,.073,h)*(1-smoothstep(.83,1,h));
                    float gas=edge*exp2(-1.77*x*x);
                    float blue=(1-smoothstep(.038,.22,h))*smoothstep(.24,.70,x);
                    float core=(1-smoothstep(.28,1.14,x))*(1-smoothstep(.21,.79,h));
                    float3 heat=lerp(float3(2.22,.49,.061),float3(5.7,3.27,1.18),core);
                    heat=lerp(heat,float3(.31,.56,1.33),blue);
                    float a=1-exp2(-135*gas*stepSize);
                    heat=lerp(heat,heat.bgr*float3(.6,1,1.25),_YuanBack*.75);
                    radiance+=trans*a*heat;
                    trans*=1-a;
                }
                return half4(radiance,1-trans);
            }
            ENDHLSL
        }
    }
}