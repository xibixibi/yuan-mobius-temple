Shader "Yuan/Hearth"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent"
               "Queue"="Transparent+12" "DisableBatching"="True" }
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            Blend One OneMinusSrcAlpha
            ZWrite Off ZTest LEqual Cull Off ColorMask RGB
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "ChapelIrradiance.hlsl"
            struct Attributes { float3 position:POSITION;float2 uv:TEXCOORD0; };
            struct V { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; float3 w:TEXCOORD1; };
            V Vert(Attributes input)
            {
                V o;
                // The flame rotates around its own wick, never the camera pivot.
                float3 anchor=TransformObjectToWorld(float3(0,0,0));
                float2 look=GetCameraPositionWS().xz-anchor.xz;
                float2 side=float2(-look.y,look.x)*rsqrt(max(.001,dot(look,look)));
                o.w=anchor+float3(side.x*input.position.x,input.position.y,side.y*input.position.x);
                o.pos=TransformWorldToHClip(o.w);
                o.uv=input.uv;
                return o;
            }
            // Five layers of the original hearth. Let the kettle and billets
            // show between tongues of fire, even on the inverted side.
            half4 Frag(V i):SV_Target
            {
                float2 uv=saturate(i.uv);
                float h=uv.y;
                float tangent=uv.x*2-1;
                float time=_YClock*(1-.14*_YuanBack);
                float3 baseWS=TransformObjectToWorld(float3(0,0,0));
                float2 p=float2(abs(baseWS.x)*.81+baseWS.z*.64+.448*tangent,.08*baseWS.z);
                float2 rising=float2(p.x*.39,p.y+h*.164-time*.31);
                float4 heat=YGrain(rising);
                float4 flame=YGrain(float2(p.x*.91,.284*h-time*.373)+float2(heat.g*.018,p.y));
                float lean=.21*sin(time*3.12+p.x*5.0)+.51*(heat.g-.5);
                float edge=abs(tangent+h*lean+.29*(flame.b-.5));
                float width=1-smoothstep(.05,1.02,edge);
                float top=width*clamp(.63+1.18*(heat.r-.45)+.85*(flame.r-.5)+.29*(heat.g-.5),.14,.997);
                float fraction=h/max(.023,top);
                float core=1-smoothstep(.05,.77,fraction);
                float dim=smoothstep(-.07,.24,top-h)*smoothstep(.01,.14,h)*(1-smoothstep(.76,1,h));
                float rim=1-smoothstep(.44,.973,abs(tangent));
                float opacity=dim*(.63+.49*flame.g)*rim;
                opacity*=1-smoothstep(.81,.96,abs(tangent));
                float3 orange=lerp(float3(.77,.092,.006),float3(3.42,1.09,.18),core);
                float3 ghost=lerp(float3(.116,.225,.56),float3(1.02,1.48,1.92),core);
                float3 light=lerp(orange,ghost,_YuanBack)*(.74+.42*heat.g);
                return half4(YAir(light,i.w)*opacity,opacity);
            }
            ENDHLSL
        }
    }
}
