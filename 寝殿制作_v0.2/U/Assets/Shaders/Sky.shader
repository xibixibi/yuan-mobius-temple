Shader "Yuan/Sky"
{
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox"
               "RenderPipeline"="UniversalPipeline" }
        Cull Off ZWrite Off ZTest LEqual
        Pass
        {
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "ChapelIrradiance.hlsl"
            #include "Hours.hlsl"
            struct V {float4 pos:SV_POSITION;float3 d:TEXCOORD0;};
            V Vert(float3 p:POSITION)
            {
                V o;
                o.pos=TransformObjectToHClip(p);
                o.d=p;
                return o;
            }
            half4 Frag(V i):SV_Target
            {
                float3 dir=normalize(i.d);
                float3 view=GetCameraPositionWS();
                // The far outlet of the cistern is a continuation into darkness,
                // below both of the occupied floors. Never show the daytime sky there.
                if(view.y<-.65)
                {
                    float horizon=exp2(-44*dir.y*dir.y);
                    float3 mist=lerp(float3(.024,.042,.067),float3(.007,.021,.048),_YNight);
                    float v=YGrain(dir.xy*float2(.89,1.26)+float2(_YClock*.004,0)).r;
                    return half4(mist*(.35+.83*horizon)*(.67+.6*v),1);
                }
                return half4(YFirmament(dir,0),1);
            }
            ENDHLSL
        }
    }
}
