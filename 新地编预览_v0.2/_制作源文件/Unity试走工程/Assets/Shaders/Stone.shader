Shader "Yuan/Stone"
{
    // 世界坐标算出来的石缝：不用贴图、不用 UV，白模也看得出尺度
    Properties
    {
        _A ("A", Color) = (.46, .40, .39, 1)
        _B ("B", Color) = (.31, .29, .35, 1)
        _Course ("Course", Float) = .46
        _Block ("Block", Float) = 1.02
        _Joint ("Joint", Float) = .012
        _Mode ("Mode 0 wall 1 round 2 rows 3 plain 4 wood", Float) = 0
        _Smooth ("Smooth", Range(0, 1)) = .12
        _Metal ("Metal", Range(0, 1)) = 0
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
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _A, _B; float _Course, _Block, _Joint, _Mode, _Smooth, _Metal;
            CBUFFER_END
            struct A2V { float4 p : POSITION; float3 n : NORMAL; };
            struct V2F { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float fog : TEXCOORD2; float4 obj : TEXCOORD3; };
            float h1(float2 p) { p = frac(p * float2(.1031, .1030)); p += dot(p, p.yx + 33.33); return frac((p.x + p.y) * p.x); }
            float h3(float3 p) { p = frac(p * .1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
            float noise(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(lerp(h3(i), h3(i + float3(1, 0, 0)), f.x), lerp(h3(i + float3(0, 1, 0)), h3(i + float3(1, 1, 0)), f.x), f.y), lerp(lerp(h3(i + float3(0, 0, 1)), h3(i + float3(1, 0, 1)), f.x), lerp(h3(i + float3(0, 1, 1)), h3(i + float3(1, 1, 1)), f.x), f.y), f.z); }
            V2F vert(A2V v) { V2F o; o.ws = TransformObjectToWorld(v.p.xyz); o.cs = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(v.n); o.fog = ComputeFogFactor(o.cs.z); o.obj = v.p; return o; }
            half4 frag(V2F i, bool ff : SV_IsFrontFace) : SV_Target
            {
                float3 p = i.ws, n = normalize(i.n) * (ff ? 1 : -1); float3 c = lerp(_A.rgb, _B.rgb, saturate(noise(p * 1.7) * 1.2 - .1)); float3 nn = n; float nz = noise(p * 6.3) * .6 + noise(p * 17.0) * .4;
                if (_Mode < 2.5 && abs(n.y) < .72)
                {
                    float y = p.y / _Course, row = floor(y), fy = y - row, u = abs(n.x) > abs(n.z) ? p.z : p.x, dv = min(fy, 1 - fy) * _Course, du = 1, id = row * 7.13;
                    if (_Mode > .5 && _Mode < 1.5)
                    {
                        float2 q = p.z > -20 ? float2(0, -8.5) : (p.z > -80 ? float2(0, -60.5) : (p.z > -118.8 ? float2(0, -105.5) : float2(0, -124.5))); float R = length(p.xz - q); u = atan2(p.x - q.x, p.z - q.y) * max(1, floor(R * 2 + .5) * .5);
                    }
                    if (_Mode < 1.5) { float w = u / _Block + .5 * frac(row * .5) * 2 + h1(float2(row, 3.7)) * .35, k = floor(w), fu = w - k; du = min(fu, 1 - fu) * _Block; id += k * 3.31; }
                    float e = min(dv, du), j = smoothstep(_Joint * .5, _Joint * 1.5, e); c = lerp(_A.rgb, _B.rgb, saturate(h1(float2(id, row)) * .85 + (nz - .5) * .5)); c *= lerp(.42, 1, j) * lerp(.86, 1, smoothstep(.0, .05, e));
                    float b = 1 - smoothstep(.0, .022, dv); nn = normalize(n + float3(0, (fy > .5 ? 1 : -1) * b * .55, 0));
                }
                if (_Mode > 3.5) { float g = noise(float3(p.x * 3, p.y * 3, p.z * 3) * float3(1, 1, 1)) * .5 + noise(p * 14) * .5; c = lerp(_A.rgb, _B.rgb, g); }
                c *= .88 + .24 * nz;
                InputData d = (InputData)0; d.positionWS = p; d.positionCS = i.cs; d.normalWS = nn; d.viewDirectionWS = GetWorldSpaceNormalizeViewDir(p); d.fogCoord = InitializeInputDataFog(float4(p, 1), i.fog); d.bakedGI = SampleSH(nn); d.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.cs); d.shadowMask = half4(1, 1, 1, 1);
                SurfaceData s = (SurfaceData)0; s.albedo = c; s.metallic = _Metal; s.smoothness = _Smooth * (.7 + .6 * nz); s.occlusion = 1; s.alpha = 1;
                half4 o = UniversalFragmentPBR(d, s); o.rgb = MixFog(o.rgb, d.fogCoord); return half4(o.rgb, 1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}
