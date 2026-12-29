Shader "Yuan/HolyMote"
{
    Properties
    {
        [HideInInspector] _AirGain("Gain",Float)=1
        [HideInInspector] _AirTime("Clock",Float)=0
        [HideInInspector] _AirState("Hour, face, state, quality",Vector)=(0,0,0,3)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-39" }
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            Cull Off ZWrite Off ZTest LEqual
            Blend One One
            ColorMask RGB
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _AirState;
                float _AirTime, _AirGain;
            CBUFFER_END

            struct Input
            {
                float3 pos : POSITION;
                float3 corner : TEXCOORD0;
                float4 seed : TEXCOORD1;
            };
            struct Varyings
            {
                float4 pos : SV_POSITION;
                float3 uvDepth : TEXCOORD0;
                half3 light : TEXCOORD1;
            };

            Varyings Vert(Input v)
            {
                Varyings o;
                float phase = v.seed.x + _AirTime * (.19 + .13 * v.seed.y);
                float3 drift = float3(.17 * sin(phase), .24 * sin(phase * .77 + 3 * v.seed.z),
                                      .14 * cos(phase * .58 + v.seed.x));
                float3 vs = TransformWorldToView(TransformObjectToWorld(v.pos) + drift);
                float z = -vs.z;
                float fade = smoothstep(.65, 1.75, z) * (1 - smoothstep(7, 17, z));
                float keep = .08 + .30 * _AirState.w + .05 * _AirState.z;
                // URP 中间渲染纹理可能翻转投影 Y，像素尺寸始终取正。
                float pixel = 2 * z / max(1, _ScaledScreenParams.y * abs(UNITY_MATRIX_P._m11));
                float radius = .0032 + .0047 * v.seed.y;
                float size = max(radius, pixel * 1.55);
                vs.xy += size * v.corner.xy;
                o.pos = TransformWViewToHClip(vs);
                if (v.corner.z > _AirState.w || v.seed.z > keep || fade <= 0) o.pos = float4(0,0,0,1);
                o.uvDepth = float3(v.corner.xy, z);
                float3 color = lerp(float3(.46,.62,1), float3(1,.72,.36), v.seed.w);
                color = lerp(color, float3(.26,.36,.73), _AirState.x);
                color = lerp(color, float3(.58,.72,.8), _AirState.y);
                float intensity = (.15 + .29 * v.seed.y) * (.76 + .24 * sin(phase * 1.42));
                o.light = color * (intensity * _AirGain * fade * radius / size);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float scene = LinearEyeDepth(SampleSceneDepth(GetNormalizedScreenSpaceUV(i.pos)), _ZBufferParams);
                float a = saturate(1 - dot(i.uvDepth.xy, i.uvDepth.xy));
                return half4(i.light * a * a * a * saturate((scene - i.uvDepth.z) * 12), 0);
            }
            ENDHLSL
        }
    }
}
