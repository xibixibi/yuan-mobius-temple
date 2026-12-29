Shader "Yuan/Cascade"
{
    SubShader
    {
        Tags {"RenderPipeline"="UniversalPipeline" "Queue"="Transparent-45" "RenderType"="Transparent"}
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            Cull Off ZWrite Off ZTest LEqual
            Blend One OneMinusSrcAlpha
            ColorMask RGB
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "ChapelIrradiance.hlsl"
            struct V {float4 cs:SV_POSITION;float3 p:TEXCOORD0;float3 n:TEXCOORD1;};
            V Vert(float3 p:POSITION,float3 n:NORMAL)
            {
                V o;
                o.p=TransformObjectToWorld(p);
                float fall=saturate((-8.05-o.p.y)*.705);
                float flow=_YClock*4.6;
                float fringe=smoothstep(1.06,1.60,abs(o.p.x));
                float crossFlow=sin(4.31*o.p.x+.32*flow)+.57*sin(2.61*o.p.x-.19*flow);
                float bend=o.p.x+.077*crossFlow;
                float braid=sin(15.7*bend+4*fall-flow)+.53*cos(7.41*bend+flow*.74+5*fall);
                o.p.z+=fall*(.048+.05*fringe)*braid;
                o.p.x+=fall*(.015+.036*fringe)*sin(10.1*bend-flow*.64);
                o.p.y-=.126*fall*fall;
                o.cs=TransformWorldToHClip(o.p);
                o.n=TransformObjectToWorldNormal(n);
                return o;
            }
            half4 Frag(V i):SV_Target
            {
                // Follow the original parabolic surface. Noise moves faster
                // below the lip, preserving coherent streamlets across the bend.
                float3 p=i.p;
                float travel=max(0,p.z+42.50);
                float drop=max(0,-8.05-p.y);
                float phase=travel*.34+sqrt(drop)*.61-_YClock*1.62;
                float4 wav=YGrain(float2(p.x*.27,phase*.13));
                // The stones of the weir disturb the sheet before it falls.
                float4 ridge=YGrain(float2(p.x*.43,.38+.014*sin(.7*_YClock)));
                // Broad streams over the worn weir alternate with thinner,
                // perforated sheets. Their width persists from lip to pool.
                float s=p.x+.066*sin(4.13*p.x+.67*_YClock)+.086*(ridge.g-.5);
                float channel=.5+.23*sin(5.42*s+.86*sin(3.71*s)+.16*_YClock)
                              +.18*sin(13.12*s+.41)+.09*sin(19.09*s+.67*_YClock);
                float gather=smoothstep(.22,.83,channel);
                float tongue=smoothstep(.27,.69,ridge.g*.53+ridge.r*.47)*.41+gather*.59;
                float2 path=float2(s*.80+.047*wav.g+.037*wav.r+.056*ridge.g,phase*.177);
                float4 flow=YGrain(path);
                float4 water=YGrain(path*float2(1.72,1.31)+float2(.035,-_YClock*.094));
                float crest=smoothstep(.32,.82,flow.g*.24+flow.r*.45+water.r*.31);
                float strands=crest*crest*(.23+.71*water.g)*(.23+1.49*tongue);
                float foam=smoothstep(.80,1.27,drop+.38*(wav.g-.45)+.29*(gather-.48));
                float ends=smoothstep(1.21,1.56,abs(p.x));
                float lip=exp2(-(4.6+7.9*ridge.b)*Ysq(travel-.34-.25*ridge.g))
                         *smoothstep(.32,.73,wav.g)*(.25+1.07*tongue);
                float facing=saturate(dot(normalize(i.n),GetWorldSpaceNormalizeViewDir(p)));
                float fresnel=pow(1-facing,4);
                float3 base=lerp(float3(.004,.019,.029),float3(.019,.058,.091),wav.r);
                float3 tint=lerp(float3(.48,.79,.86),float3(.38,.55,.82),_YuanBack);
                float broken=foam*(.13+.71*water.g)*(.58+.86*gather)+ends*.14;
                float3 shimmer=tint*(.032+.081*fresnel+strands*.23+broken*.27+lip*.11);
                float alpha=saturate(.19+.25*tongue+strands*.46+.26*foam-.14*ends);
                alpha*=1-.34*(1-gather)*smoothstep(.06,1.1,drop)*smoothstep(.34,.61,flow.g);
                float mist=lerp(.67,1,smoothstep(.28,.56,water.b));
                alpha*=lerp(1,mist,foam)*(1-ends*smoothstep(.38,.74,flow.r)*.96);
                float3 radiance=(base+shimmer)*(1-.23*_YNight);
                return half4(YAir(radiance,p)*alpha,alpha);
            }
            ENDHLSL
        }
    }
}
