Shader "Yuan/WickGlow"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent"
               "Queue"="Transparent+4" "DisableBatching"="True" }
        Pass
        {
            Name "WickGlow"
            Tags { "LightMode"="SRPDefaultUnlit" }
            Blend One One
            ZWrite Off
            ZTest LEqual
            Cull Off
            ColorMask RGB

            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            float _YQuality, _YuanBack, _YNight, _YGrime;

            struct Attributes
            {
                float3 center : POSITION;
                float4 corner : TEXCOORD0; // xy 朝向镜头的四角，zw 原火焰高度与半径（米）
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half3 tint : TEXCOORD1;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                float3 ws = TransformObjectToWorld(v.center);
                float3 p = TransformWorldToView(ws);
                float depth = -p.z;
                float4 clipPos = TransformWViewToHClip(p);
                float h = v.corner.z;
                float px = 2*depth/max(_ScaledScreenParams.y*abs(UNITY_MATRIX_P._m11),1);
                float radius = max(px * 4.8, min(.81, h * 4.05));
                float reach = 26 + 7 * _YQuality;
                float visibility = smoothstep(.12, .55, depth) * (1 - smoothstep(reach * .56, reach, depth));

                // 先检查焰心是否被遮住，防止光圈从墙角探出。容许火焰自身写入深度。
                float2 uv = .5 + .5 * clipPos.xy * float2(1, _ProjectionParams.x) / max(.0001, clipPos.w);
                uint2 pixel = (uint2)min(saturate(uv) * _ScaledScreenParams.xy, _ScaledScreenParams.xy - 1);
                float raw = LOAD_TEXTURE2D_X(_CameraDepthTexture, pixel).r;
                if (raw > 0 && raw < 1)
                {
                    float gap = depth - LinearEyeDepth(raw, _ZBufferParams) - v.corner.w;
                    visibility *= 1 - smoothstep(.008, .035, gap);
                }
                half3 amber = lerp(half3(1,.34,.058), half3(1,.385,.087), saturate(_YNight));
                half3 tint = lerp(amber, half3(.68,.82,1), saturate(_YuanBack));
                float strength = (1.42 + .14 * _YNight) * (1 - .045 * clamp(_YGrime, 0, 4));
                float nearEye = (1-smoothstep(.9,3.8,depth))*lerp(.38,.56,_YuanBack);
                // A cluster shares the halo budget on the sanctuary mensa.
                float cluster=(1-smoothstep(1.25,1.87,abs(ws.x)))*(1-smoothstep(.48,1.02,abs(ws.z+110.94)));
                float density=cluster*(1-smoothstep(1.0,5.4,depth))*(.7+.3*_YuanBack);
                radius *= (1-.57*nearEye)*(1-.39*density);
                strength *= 1-.64*density;
                o.tint = tint * ((1-.72*nearEye) * strength * visibility * clamp(h * 10, .65, 1.45));
                o.uv = v.corner.xy;
                p.xy += o.uv * float2(.91, 1.08) * (visibility > 0 ? radius : 0);
                o.positionCS = TransformWViewToHClip(p);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half r2 = dot(i.uv, i.uv);
                half edge = saturate(1 - r2);
                half haze = (.97h * exp2(-138 * r2) + .188h * exp2(-23 * r2) + .034h * exp2(-3.15h * r2)) * edge * edge;
                return half4(i.tint * haze, 0);
            }
            ENDHLSL
        }
    }
}
