Shader "Yuan/Glass"
{
    // 彩窗（碎片加铅条）和星空，都是算出来的，不用贴图。翻到反面时整体转成月光色
    Properties
    {
        _A ("A", Color) = (.35, .45, .95, 1)
        _B ("B", Color) = (.80, .60, .90, 1)
        _C ("C", Color) = (.92, .90, 1, 1)
        _Power ("Power", Float) = 1.5
        _Cell ("Cell", Float) = .34
        _Mode ("0 glass 1 star", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vert
            #pragma fragment frag
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _A, _B, _C; float _Power, _Cell, _Mode;
            CBUFFER_END
            float _YuanBack;
            struct A2V { float4 p : POSITION; float3 n : NORMAL; };
            struct V2F { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float fog : TEXCOORD2; };
            float2 h2(float2 p) { float3 q = frac(p.xyx * float3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy); }
            V2F vert(A2V v) { V2F o; o.ws = TransformObjectToWorld(v.p.xyz); o.cs = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(v.n); o.fog = ComputeFogFactor(o.cs.z); return o; }
            half4 frag(V2F i) : SV_Target
            {
                float3 p = i.ws, n = normalize(i.n), c;
                if (_Mode < .5)
                {
                    float2 uv = float2(abs(n.x) > abs(n.z) ? p.z : p.x, p.y) / _Cell, g = floor(uv), f = frac(uv); float d1 = 9, d2 = 9; float2 id = 0;
                    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float2 o = float2(x, y), q = o + .15 + .7 * h2(g + o) - f; float d = length(q); if (d < d1) { d2 = d1; d1 = d; id = g + o; } else if (d < d2) d2 = d; }
                    float2 r = h2(id + 7.7); c = r.x < .42 ? _A.rgb : (r.x < .72 ? _B.rgb : _C.rgb); c *= .65 + .7 * r.y; float lum = dot(c, float3(.3, .59, .11)); c = lerp(c, lum * float3(.72, .88, 1.35), .72 * _YuanBack); c *= lerp(.05, 1, smoothstep(.035, .085, d2 - d1)) * _Power;
                }
                else
                {
                    float3 d = normalize(p - float3(0, 14, -8.5)); float2 uv = float2(atan2(d.x, d.z) * 17, d.y * 30), g = floor(uv), r = h2(g); float s = length(frac(uv) - .2 - .6 * r); c = lerp(_A.rgb, _B.rgb, saturate(d.y)) + step(.62, r.x) * exp(-s * s * 900) * _C.rgb * (1 + 3 * r.y); c *= _Power;
                }
                return half4(MixFog(c, InitializeInputDataFog(float4(p, 1), i.fog)), 1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}
