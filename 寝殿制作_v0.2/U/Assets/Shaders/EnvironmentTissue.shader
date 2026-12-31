Shader "Yuan/EnvironmentTissue"
{
    Properties
    {
        [Enum(Vein,0,Membrane,1,Fibre,2)] _Tissue("Tissue", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "UniversalMaterialType"="Lit" }
        Cull Back
        ZWrite On
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "ChapelIrradiance.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float _Tissue;
        CBUFFER_END

        struct MeshIn
        {
            float3 p : POSITION;
            float3 n : NORMAL;
            float2 track : TEXCOORD0;  // U across the section, V in metres. Negative U marks dry D2.
            float2 bond : TEXCOORD1;   // compliance, then crown or submembrane vessel mask
        };

        // UV1.x pins each endpoint, buried return and membrane perimeter to the masonry.
        float3 TissuePosition(MeshIn v, out float3 normalWS, out float pulse)
        {
            float3 p = TransformObjectToWorld(v.p);
            normalWS = TransformObjectToWorldNormal(v.n);
            // One pressure front followed by a weaker rebound. The wall frame
            // keeps both sides of a fork in phase. D2 is a dry inclusion.
            float origin = p.z > -20 ? 14.67 : (p.z > -110 && p.y > 11.1 ? 11.22 : 9.08);
            float reach = p.y - origin + .22 * sin(1.47 * p.x + .61 * p.z);
            float t = 1.72 * _YClock + .11 * sin(.51 * _YClock) - 3.34 * reach;
            float contraction = Pow4(.5 + .5 * cos(t));
            float rebound = Pow4(.5 + .5 * cos(t - 1.54));
            pulse = (.91 * contraction + .33 * rebound * rebound - .23
                   + .085 * sin(.83 * _YClock - reach)) * step(-.5, v.track.x);
            float amplitude = _Tissue < .5 ? .0049 : (_Tissue < 1.5 ? .0038 : .00094);
            return p + normalWS * (amplitude * pulse * saturate(v.bond.x));
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_ATLAS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "RoomPBR.hlsl"
            float4 _YHand;
            struct Vary
            {
                float4 cs : SV_POSITION;
                float3 ws : TEXCOORD0;
                float3 n : TEXCOORD1;
                float4 track : TEXCOORD2;
            };
            Vary vert(MeshIn v)
            {
                Vary o;
                float pulse;
                o.ws = TissuePosition(v, o.n, pulse);
                o.cs = TransformWorldToHClip(o.ws);
                o.track = float4(v.track, v.bond.y, pulse);
                return o;
            }

            half4 frag(Vary i) : SV_Target
            {
                float3 P = i.ws;
                float3 N = normalize(i.n);
                float3 V = GetWorldSpaceNormalizeViewDir(P);
                float dry = step(i.track.x, -.5);
                float u = saturate(i.track.x + 2 * dry);
                float v = i.track.y;
                float pulse = i.track.w;
                float fibre = step(1.5, _Tissue);
                float film = step(.5, _Tissue) - fibre;
                float fascia = film * (1 - dry);
                float crown = lerp(saturate(i.track.z), sqrt(saturate(4 * u * (1 - u))), fascia);
                float buried = fascia * smoothstep(.12, .96, i.track.z);
                float closeDetail = 1 - smoothstep(.037, .25, fwidth(u) + 4 * fwidth(v));

                // The coarse field is shared across contacts. Longitudinal yarn and
                // collagen striations follow each curved centreline independently.
                float2 stone = float2(P.x + P.z * .72, P.y + P.x * .14);
                float4 mottling = YGrain(stone * float2(.92, .64));
                float2 flow = float2(u * (.19 + .14 * film), v * .7);
                flow.x += .025 * (mottling.r - .5) + .006 * (mottling.g - .5);
                float4 yarn = YGrain(flow);
                float4 pores = .5;
                if (_YQuality > .5)
                    pores = YGrain(float2(1.8 * flow.x + .045 * yarn.r, v * 1.73 + .32 * u));
                float band = smoothstep(.31, .76, yarn.r * .68 + yarn.g * .32);
                float seam = 1 - smoothstep(.018, .089, abs(yarn.r - .50 + .15 * (pores.r - .5)));
                float thread = (seam * .67 + .33 * smoothstep(.55,.84,pores.g)) * closeDetail;
                float pool = saturate(.48 * mottling.r + .26 * mottling.g + .26 * yarn.r);
                // Striae follow the tension between attachment points. Dark
                // capillaries run inside the film, below its continuous wet coat.
                float pressure = saturate(pulse + .20);
                float lateral = u + .071 * (yarn.r - .5) + .014 * (pores.g - .5);
                lateral += .035 * pulse * (2 * u - 1) + .011 * sin(v * 29 + u * 8);
                float crimp = lateral*(4.2 + 3.12*film) + .23*sin(v*10 + 5.7*u)
                            + .29*(pores.r-.5)+.45*(yarn.b-.5)+.17*cos(v*21 - u*4);
                float detail = 1 - smoothstep(.22, .65, fwidth(crimp));
                float cord = .5 + .5 * cos(6.2831853 * crimp);
                float silk = lerp(.24, Pow4(cord) * (.15 + 1.05 * yarn.g), detail);
                float vessel = abs(frac(2.37 * lateral + .22 * sin(11 * v + 2 * u)
                             + .085 * (mottling.r - .5)) - .5);
                float cap = (1 - smoothstep(.013, .049 + .023 * pressure, vessel))
                            * closeDetail * smoothstep(.21, .57, pool);
                float moist = saturate(.32 + .56 * pool + .20 * crown + .13 * pulse);
                float3 blood = lerp(float3(.052,.012,.027), float3(.235,.029,.043), pool);
                blood = lerp(blood, float3(.054,.027,.059), .47 * band);
                blood *= 1 + .18 * pulse + .21 * (yarn.g - .5);
                float3 strand = lerp(float3(.145,.057,.065),float3(.39,.245,.201),band);
                float3 thin = float3(.38,.229,.179);
                float3 dense = lerp(float3(.173,.046,.072),float3(.35,.114,.097),pool);
                float3 tissue = lerp(thin, dense, smoothstep(.12,.85,crown));
                float channel = saturate(.52 * cap + buried * (.62 + .23 * pressure));
                tissue = lerp(tissue, blood, saturate(.11 * band + channel + .13 * thread));
                tissue += float3(.128,.102,.083) * silk * (.48 + .52 * moist);
                float3 color = lerp(lerp(blood, tissue, film), strand, fibre);
                color *= 1 + (.14 * thread + .16 * (pores.b - .5)) * closeDetail;
                // Keep D2 matte. Its irregular mineral streak does not catch the live highlights.
                float3 stain = lerp(float3(.158,.131,.106), float3(.316,.284,.229), pool);
                color = lerp(color, stain * (.91 + .17 * mottling.b), dry);
                float gloss = .565 + .29 * moist + .034 * film - .103 * fibre;
                gloss += .082 * (pores.g - .5) - .044 * thread + .034 * silk;
                gloss = lerp(gloss, .18 + .12 * pool, dry);
                float contact = lerp(.66 + .34 * smoothstep(.04,.78,crown), .92, dry);

                // Surface-gradient bump. No tangent streams are required by the importer.
                float micro = (.000104 * (yarn.g - .5) + .000056 * (pores.b - .5)
                              + .000083 * seam + (.00015 + .00015 * film) * silk)
                              * closeDetail * (1 - dry * .75);
                float3 dx = ddx(P), dy = ddy(P);
                float3 rx = cross(dy, N), ry = cross(N, dx);
                float det = dot(dx, rx);
                float3 grad = (ddx(micro) * rx + ddy(micro) * ry) * sign(det) / max(abs(det),1e-10);
                float3 normal = normalize(N - grad * rsqrt(1 + 24 * dot(grad, grad)));

                // These membranes animate at their attachments. TEXCOORD1
                // stores compliance, so they use Unity Light Probes exclusively.
                UNITY_BRANCH if(R01Interior(P))
                {
                    SurfaceData tissueSurface = (SurfaceData)0;
                    tissueSurface.albedo = color;
                    tissueSurface.alpha = 1;
                    tissueSurface.occlusion = contact;
                    tissueSurface.smoothness = clamp(gloss,.12,.89);
                    return RoomPBR(P,i.cs,normal,N,V,float2(0,0),tissueSurface);
                }

                // Geometry and local grain stay put. Only the irradiance lookup is
                // unmirrored, exactly as in the approved Stone forward pass.
                float3 flip = float3(1 - 2 * _YuanBack, 1, 1);
                float3 w = P * flip;
                float3 facing = N * flip;
                float3 uvw = (w + facing * .215 + float3(18,12,134)) / float3(36,44,136);
                float4 baked = SAMPLE_TEXTURE3D_LOD(_YVault,sampler_YVault,uvw,0);
                float3 indirect = YLightAt(w, facing, baked, V, YFittings(P));
                InputData input = (InputData)0;
                input.positionWS = P;
                input.positionCS = i.cs;
                input.normalWS = normal;
                input.viewDirectionWS = V;
                input.bakedGI = indirect;
                input.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.cs);
                input.shadowMask = half4(1,1,1,1);
                SurfaceData s = (SurfaceData)0;
                s.albedo = color;
                s.alpha = 1;
                s.occlusion = contact;
                s.smoothness = clamp(gloss,.12,.89);
                float3 lit = UniversalFragmentPBR(input,s).rgb;
                // Approximate diffuse transmission through the tensioned film and
                // a narrow wet reflection of the nave openings. Both use the room
                // irradiance, so the shadow side stays subdued at night.
                float3 sky = _YVaultTint.rgb;
                float3 roomLight = max(0, indirect * .72 + sky * .52);
                float energy = dot(roomLight, float3(.32,.5,.18));
                float flux = energy * rcp(1 + 2.1 * energy);
                float3 scatter = lerp(float3(.18,.026,.048),float3(.47,.158,.109),film);
                scatter = lerp(scatter, float3(.21,.091,.075),fibre);
                float through = (.28 + .65 * pressure + .36 * (1 - crown)) * (1 - .73 * film * channel);
                float3 returnLight = scatter * through * flux * (.75 + .5 * pool);

                // An elongated opening has a broad, dim return and a sharper
                // secondary highlight on the curved lip. The moving meniscus
                // is tied to local tension, not to a scrolling colour map.
                float3 R = reflect(-V, normal);
                float nV = saturate(dot(normal,V));
                float rim = Pow4(1 - nV);
                float glintPhase = dot(R, float3(.62,.43,-.41)) + .14 * pulse;
                float aperture = exp2(-66 * Ysq(glintPhase - .245)) + .58 * exp2(-104 * Ysq(glintPhase + .42));
                float edgeU = lateral - (.26 + .082 * pulse + .032 * sin(21 * v));
                float spread = fwidth(edgeU);
                float wetLine = exp2(-Ysq(edgeU) / (.0013 + spread * spread)) * closeDetail;
                float oil = lerp(.14, .72, moist) * (.63 + .37 * yarn.g);
                float ridge = (.23 + .43 * silk + .46 * thread) * aperture;
                float ribbon = wetLine * (.38 + .48 * pressure) * (.54 + .46 * band);
                float meniscus = 4 * buried * (1 - buried) * (.17 + .34 * pressure);
                // Small broken highlights on the wet lip. The broad return stays
                // dim, while tiny facets briefly align under the pressure front.
                float fresnelBand = glintPhase + .082 * (yarn.g - .5);
                float pin = exp2(-390 * Ysq(fresnelBand - .064))
                          + exp2(-355 * Ysq(fresnelBand + .57));
                float flecks = smoothstep(.39, .74, .67 * pores.r + .33 * yarn.g);
                float coat = pin * (.16 + .92 * flecks) * closeDetail * (.42 + .74 * pressure);
                float shine = oil * (.14 * rim + 1.41 * ridge + 1.12 * ribbon + .095 * silk * film + meniscus + coat);
                float3 pearl = lerp(flux.xxx, roomLight * rcp(1 + 2.1 * energy), .51);
                float3 wet = pearl * float3(.98,.92,1.04) * shine * (1 - .58 * fibre);
                lit += (wet + returnLight) * contact * (1 - dry);
                if (_YHand.w > .5)
                {
                    float3 delta = P - _YHand.xyz;
                    float nearLamp = 1 - smoothstep(.24,1.10,dot(delta,delta));
                    float peak = max(lit.r,max(lit.g,lit.b));
                    lit *= lerp(1,rcp(1 + 1.82 * max(0,peak - .038)),nearLamp);
                }
                return half4(YAir(lit,P),1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Cast
            #pragma fragment Blank
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection, _LightPosition;
            float4 Cast(MeshIn v) : SV_POSITION
            {
                float3 n;
                float pulse;
                float3 p = TissuePosition(v, n, pulse);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 L = normalize(_LightPosition - p);
                #else
                    float3 L = _LightDirection;
                #endif
                return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(p,n,L)));
            }
            half4 Blank() : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Depth
            #pragma fragment FragDepth
            float4 Depth(MeshIn v) : SV_POSITION
            {
                float3 n;
                float pulse;
                return TransformWorldToHClip(TissuePosition(v, n, pulse));
            }
            half FragDepth(float4 p : SV_POSITION) : SV_Target { return p.z; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormalsOnly" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex DepthNormal
            #pragma fragment GNormal
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            struct NormalVary { float4 cs : SV_POSITION; float3 n : TEXCOORD0; };
            NormalVary DepthNormal(MeshIn v)
            {
                NormalVary o;
                float pulse;
                o.cs = TransformWorldToHClip(TissuePosition(v, o.n, pulse));
                return o;
            }
            half4 GNormal(NormalVary i) : SV_Target
            {
                float3 n = normalize(i.n);
                #if defined(_GBUFFER_NORMALS_OCT)
                    float2 oct = PackNormalOctQuadEncode(n);
                    return half4(PackFloat2To888(saturate(oct * .5 + .5)),0);
                #else
                    return half4(n,0);
                #endif
            }
            ENDHLSL
        }
    }
}
