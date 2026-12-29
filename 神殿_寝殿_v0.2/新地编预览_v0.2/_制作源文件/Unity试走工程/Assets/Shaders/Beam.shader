Shader "Yuan/Beam"
{
    // 光柱：圆筒加法混合，越靠边越淡，离近了也淡出
    Properties { _Color ("Color", Color) = (.5, .7, 1, 1) _Power ("Power", Float) = .2 _Tail ("Tail", Float) = 1 _Disc ("Disc", Float) = 0 }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Blend One One ZWrite Off Cull Off ZTest LEqual
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _Color; float _Power, _Tail, _Disc;
            CBUFFER_END
            float _YuanBack;
            struct A2V { float4 p : POSITION; float3 n : NORMAL; };
            struct V2F { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float y : TEXCOORD2; float2 q : TEXCOORD3; };
            V2F vert(A2V v) { V2F o; o.ws = TransformObjectToWorld(v.p.xyz); o.cs = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(v.n); o.y = v.p.y * .5 + .5; o.q = v.p.xy * 2; return o; }
            half4 frag(V2F i, bool ff : SV_IsFrontFace) : SV_Target
            {
                float3 v = _WorldSpaceCameraPos - i.ws; float d = length(v); float e = saturate(abs(dot(normalize(i.n), v / d))); float a = ff && _Disc < .5 ? 0 : e * e * e * lerp(1, saturate(i.y * 1.25), _Tail) * saturate((d - .6) * .16) * _Power; a *= saturate((length(_WorldSpaceCameraPos.xz - float2(unity_ObjectToWorld._m03, unity_ObjectToWorld._m23)) - 1.3) * .3); if (_Disc > .5) { float k = saturate(1 - dot(i.q, i.q)); a = k * k * saturate((d - 1.5) * .25) * _Power; } float3 c = _Color.rgb; float l = dot(c, float3(.3, .59, .11)); c = lerp(c, l * float3(.72, .90, 1.35), .8 * _YuanBack); return half4(c * a, 1);
            }
            ENDHLSL
        }
    }
}
