Shader "Yuan/Glass"
{
    Properties { _Mode("Pane family",Float)=0 }
    SubShader
    {
        Tags {"RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "RenderType"="Opaque"}
        Pass
        {
            Name "Lancet"
            Tags {"LightMode"="UniversalForwardOnly"}
            // Original panes are already duplicated in reverse winding.
            Cull Back
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vg
            #pragma fragment fg
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_ATLAS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "ChapelIrradiance.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _Mode;
            CBUFFER_END

            struct Vary
            {
                float4 cs : SV_POSITION;
                float3 p : TEXCOORD0;
                float3 n : TEXCOORD1;
                float2 uv : TEXCOORD2;
                float key : TEXCOORD3;
            };

            Vary vg(float3 v:POSITION, float3 normalOS:NORMAL, float2 cut:TEXCOORD0)
            {
                Vary o;
                float3 p = TransformObjectToWorld(v);
                o.p = p;
                o.cs = TransformWorldToHClip(p);
                // The FBX has coincident front/back faces. Choose the same inward
                // normal on both, including the oblique bays of R01 and R07.
                float3 n = TransformObjectToWorldNormal(normalOS);
                if (_Mode == 7) {
                    // Only the new R01 canopy uses individually cut glass.
                    // Both surfaces and all returns have outward normals.
                    o.n = n;
                    o.uv = cut;
                    o.key = 0;
                    return o;
                }
                float endWall = (_Mode == 3 || p.z < -115) ? 1 : -1;
                float side = abs(n.x) > .05 ? -p.x*n.x : endWall*n.z;
                n *= side < 0 ? -1 : 1;
                o.n = _Mode == 1 ? float3(0,-1,0) : n;
                o.uv = _Mode == 1 ? (p.xz + float2(0,p.z< -118.5?124.5:8.5))*(p.z< -118.5?1.50:1.0)
                                  : float2(dot(p.xz,float2(n.z,-n.x)),p.y);
                // Match the principal window groups in HolyAir.Place. The shell
                // stays put when the contents and their candlelight move.
                float2 source = p.z > -16.5 ? float2(.46,.89) :
                               (p.z > -79 && p.z < -63 ? float2(.98,.18) : float2(-.96,-.28));
                o.key = saturate(dot(-n.xz,source));
                return o;
            }

            struct Pane
            {
                float3 light;   // Linear transmitted colour, before surface losses.
                float seam;     // Unsigned distance to the lead centreline, metres.
                float pixel;    // Footprint normal to the joint, metres.
            };

            // Diamond quarries with a smaller leaded jewel at every fourth joint.
            Pane Lancet(float2 uv, float key, float4 ripple, float4 field)
            {
                Pane g;
                float2 grid = float2(uv.x-uv.y,uv.x+uv.y)*.707107;
                float2 span = max(fwidth(grid),.0001);
                const float pitch = .335;
                float2 tile = (grid + .011*(ripple.rg-.5))/pitch;
                float2 id = floor(tile);
                float2 border = abs(frac(tile+.5)-.5)*pitch;
                g.seam = min(border.x,border.y);
                g.pixel = border.x < border.y ? span.x : span.y;

                float2 parity = frac(floor(tile+.5)*.5);
                float knot = max(border.x,border.y)-.052*(1-smoothstep(.023,.076,g.pixel));
                knot += max(parity.x,parity.y);
                g.seam = max(-knot,min(g.seam,knot));
                float inset = saturate(.5-knot/g.pixel);

                float resolve = 1-smoothstep(.12,.35,max(span.x,span.y));
                float glass = lerp(.5,HashBay(id),resolve);
                float fleck = lerp(.5,HashBay(id+13.54),resolve);
                float jewel = step(.84,glass);
                float3 blue = lerp(float3(.22,.36,.75),float3(.60,.78,.89),fleck);
                float3 gold = lerp(float3(.76,.26,.085),float3(1,.72,.36),fleck);
                float3 dawn = lerp(blue,gold,.16+.66*jewel);
                float3 night = lerp(blue,float3(.52,.35,.50),jewel*.61);
                float2 strength = float2(.59+.55*key,.082+.104*key);
                if (_Mode == 3) // south lancets
                {
                    dawn = lerp(gold,float3(.28,.16,.26),jewel*.76);
                    night = lerp(blue,float3(.55,.37,.31),jewel*.68);
                    strength = float2(1.08,.157);
                }
                if (_Mode == 4) // lit rooms across the yard
                {
                    dawn = gold;
                    night = gold*float3(1,.84,.74);
                    strength = float2(.52,.245);
                }
                if (_Mode == 5) // warm grisaille in the classroom
                    dawn = lerp(blue,gold,.53+.32*key);
                if (_Mode == 6) // cold, less saturated than the nave
                {
                    dawn = lerp(blue,float3(.77,.72,.63),.33+.18*jewel);
                    night = blue*float3(.74,.92,1.05);
                }
                float3 enamel = _Mode == 3 || _Mode == 4 || _Mode == 5
                              ? float3(.13,.22,.46) : float3(.88,.51,.20);
                dawn = lerp(dawn,enamel,inset);
                night = lerp(night,enamel*float3(.80,.86,1),inset);
                float mottle = .55+.60*field.r+.34*(field.g-.5)+.34*(glass-.5);
                g.light = lerp(dawn*strength.x,night*strength.y,_YNight)*mottle;
                return g;
            }

            // R06, aligned to the actual stonework: a quatrefoil, twelve long
            // lobes (heads at .556 R), then twelve offset roundels at .855 R.
            Pane Rose(float2 uv)
            {
                Pane g;
                const float radius = 4.15;
                float2 q = (uv-float2(0,21.25))/radius;
                float r = length(q);
                float sector = atan2(q.y,q.x+.000001)*1.9098593;
                float arc = abs(frac(sector+.5)-.5)*(.523599*r);
                float outerArc = .261799*r-arc;
                float head = length(float2(r-.556,arc));
                float outer = length(float2(r-.855,outerArc));
                // Fold the pattern before measuring joins. Never differentiate
                // the angle, which wraps across the leftmost petal.
                float blade = arc - (.023+.063*smoothstep(.17,.47,r));
                float inset = min(abs(r-.293),min(abs(blade),min(abs(head-.095),abs(head-.048))));
                inset = min(inset, max(arc, r-.47));
                float rim = min(abs(outer-.096),min(abs(outer-.044),arc));
                rim = min(rim,max(abs(r-.855),.108-outer));
                float hub = min(abs(r-.116),abs(r-.047));
                float seam = r < .17 ? hub : (r < .70 ? inset : rim);
                g.seam = radius*min(seam,min(abs(r-.17),abs(r-.70)));
                g.pixel = max(.0001,length(fwidth(uv))*.707107);

                float3 lapis = float3(.046,.101,.31);
                float3 garnet = float3(.365,.046,.048);
                float3 honey = float3(.96,.38,.086);
                float3 pearl = float3(1.17,.79,.40);
                float3 edge = lerp(lapis,garnet,step(.5,frac(sector*.5+.25)));
                float3 petal = blade < 0 ? honey : edge;
                if (r < .293) petal = blade < 0 ? pearl : garnet;
                if (head < .095) petal = head < .048 ? pearl : lapis;
                float3 roundel = outer < .096 ? garnet : lapis;
                if (outer < .044) roundel = honey;
                float3 dye = r < .17 ? (r < .116 ? pearl : honey) : (r < .70 ? petal : roundel);
                float3 moon = dye*float3(.166,.335,.61)+float3(.007,.017,.037);
                float crystal=saturate((.73*dye.r+.15*dye.g-.12)*1.41);
                float polish=.8+.2*saturate(1-abs(r-.39)*1.68);
                // Moonlight catches the pale glass but never the lead came.
                moon+=float3(.071,.131,.25)*crystal*polish*(.68+.42*saturate(1-r));
                g.light=lerp(dye*1.28,moon,_YNight);
                return g;
            }

            // R01 Oculus only. The surrounding dome, metal ring and structural
            // spokes are meshes. The glass carries a narrow honey-coloured rim.
            Pane Oculus(float2 uv)
            {
                Pane g;
                float2 q = abs(uv);
                float r = length(q);
                // Match the twelve divisions and paired curves of RoseLeadwork.
                // Leave the central medallion clear behind the solid Mobius knot.
                float hi = max(q.x,q.y), lo = min(q.x,q.y);
                float spoke = min(lo,abs(.8660254*lo-.5*hi));
                float transverse = min(abs(.9659258*lo-.258819*hi),.707107*(hi-lo));
                float along = sqrt(max(0,r*r-transverse*transverse));
                float t = saturate((along-.557)/.487);
                float leaf = transverse-.127*pow(saturate(sin(3.141593*t)),.79);
                float bezel = min(abs(r-.865),abs(r-.946));
                g.seam = min(bezel,abs(r-.552));
                if (r > .552) g.seam = min(g.seam,min(spoke,abs(leaf)));
                g.pixel = max(.0001,length(fwidth(uv))*.707107);

                float3 opal = lerp(float3(.79,.73,.57),float3(.51,.64,.79),smoothstep(.0,.56,r));
                float3 dye = leaf < 0 ? float3(.39,.52,.77) : float3(.24,.28,.49);
                if (r < .552) dye = opal;
                if (r > .865) dye = r < .946 ? float3(.63,.33,.13) : float3(.105,.16,.32);
                g.light = dye*lerp(float3(.84,.79,.72),float3(.114,.174,.286),_YNight);
                return g;
            }

            float4 VaultAtPane(float3 p)
            {
                float3 uvw = (p+float3(18,12,134))/float3(36,44,136);
                return SAMPLE_TEXTURE3D_LOD(_YVault,sampler_YVault,uvw,0);
            }

            // VLTGlass. Actual H-section cames and bezel cast the shadows.
            // UV.x indexes a colour pot, UV.y varies with each blown sheet.
            // Keep the cut pattern fixed while reflecting the moving room.
            half4 Lantern(Vary i, float3 v, float3 n)
            {
                float2 q = i.p.xz + float2(0,8.5);
                float r = length(q);
                float pixel = max(.0001, length(fwidth(q))*.707107);
                float pot = round(i.uv.x);
                float seed = i.uv.y;
                float2 glassUV = q + seed * float2(.713,1.1);
                float4 sheet = YGrain(glassUV*float2(.208,.126));
                float4 stria = YGrain(glassUV*float2(.74,.233)+.048*sheet.rg);
                float4 colour = YGrain(glassUV*.038+.131);
                float3 drift = float3(sheet.g-.5,0,sheet.r-.5)*.16
                             + float3(stria.g-.5,0,stria.r-.5)*.061;
                float3 N = normalize(n+drift);
                float cosine = saturate(abs(dot(v,N)));
                float F = .042+.958*pow(1-cosine,5);
                float depth = .35 + .25*seed + .52*sheet.g;
                float3 opal = lerp(float3(1.24,1.059,.777),float3(.441,.729,1.04),
                                   smoothstep(.024,.575,r+.032*(sheet.r-.5)));
                // Silver stain on the central crown glass. An eight-cusped
                // grisaille aureole, with a pearl reserve behind the knot.
                float angle = atan2(q.y,q.x+.000001);
                float petal = .5+.5*cos(angle*8);
                float halo = .403 + .095*petal + .003*(sheet.g-.5);
                float width = max(.002,pixel);
                float distanceToPaint = min(abs(r-halo),abs(r-.519));
                float paint = saturate(.5+(.0038-distanceToPaint)/width)*saturate(.0076/width);
                float wash = smoothstep(-.016,.021,r-halo);
                opal *= lerp(1.0, float3(.628,.747,.907), wash);
                opal = lerp(opal,float3(.743,.382,.092),paint*.83);
                float3 tint = pot<.5 ? opal :
                              pot<1.5 ? float3(1.22,.87,.411) :
                              pot<2.5 ? float3(.176,.571,.882) :
                              pot<3.5 ? float3(.036,.112,.403) :
                              pot<4.5 ? float3(1.31,.485,.061) :
                              pot<5.5 ? float3(.623,.063,.076) : float3(.093,.157,.534);
                // Paint fired into the eight amber flames, inside their
                // shared lead outline. Use the pane footprint so narrow
                // lines soften in standing and moving views.
                if (pot==4 && r<.943) {
                    float a = angle-.78539816*round(angle*1.27323954);
                    float2 star = abs(r*float2(cos(a),sin(a))-float2(.799,0));
                    float2 u = star*float2(1,1.37);
                    float major = max(u.x,u.y)+3.9*min(u.x,u.y)-.077;
                    float minor = .707107*(u.x+u.y+4.2*abs(u.x-u.y))-.047;
                    float dist = min(major,minor)*.272;
                    float stain = 1-smoothstep(-width,width,dist);
                    float rim = saturate(.5+(.0022-abs(dist))/width)*saturate(.0044/width);
                    tint = lerp(tint,float3(1.53,1.12,.447),stain);
                    tint = lerp(tint,float3(.433,.131,.039),rim);
                }
                // A thicker rim, a softer illuminated centre, and colour
                // pooling along ripples in a single sheet of pot metal.
                float scatter = .80 + .20*seed + .29*(sheet.r-.42)
                              + .114*(stria.b-.5) + .42*(colour.b-.47);
                float loss = depth*(.15+.45*(1-cosine))+.33*smoothstep(.962,1.07,r);
                tint *= scatter*exp2(-loss*(1.28-.72*saturate(tint)));
                // The exterior is beyond the room shell. Transmit the same
                // incident sky as the scene lights through the fired pigments.
                // This pass has no shadow caster: the lead and stone cast the
                // real opening's shadows. No painted projection on the floor.
                float dust = saturate(.25*_YGrime)*(.17+.23*smoothstep(.47,.82,sheet.g));
                float3 transmitted = R01SourceVisible(3) ? tint*_R01SkyWindow.rgb*(1-dust) : 0;
                float3 reflected = 0;
                if (_R01Diagnostic < .5 || _R01Diagnostic >= 10)
                    reflected = GlossyEnvironmentReflection(reflect(-v,N),i.p,.21+.16*dust,1,
                                                             GetNormalizedScreenSpaceUV(i.cs));
                return half4(lerp(transmitted, reflected, F),1);
            }

            half4 fg(Vary i):SV_Target
            {
                float3 n = normalize(i.n);
                float3 v = GetWorldSpaceNormalizeViewDir(i.p);
                UNITY_BRANCH if (_Mode == 7) return Lantern(i,v,n);
                float4 ripple = YGrain(i.uv*float2(.237,.154));
                float4 field = YGrain(i.uv*float2(.034,.024)+.317);
                Pane g;
                UNITY_BRANCH
                if (_Mode == 1) g = Oculus(i.uv);
                else if (_Mode == 2) g = Rose(i.uv);
                else g = Lancet(i.uv,i.key,ripple,field);

                // Box-filter the strip, preserving its coverage at subpixel widths.
                float width = _Mode == 2 ? .016 : (_Mode == 1 ? .009 : .008);
                float lead = min(saturate((width-g.seam)/g.pixel+.5),2*width/g.pixel);
                float close = 1-smoothstep(.022,.11,g.pixel);
                float edge = (1-smoothstep(width,width+.028,g.seam))*close;
                float bevel = saturate(1-abs(g.seam-width*.67)/(width*.33))*close;

                UNITY_BRANCH if (R01Interior(i.p))
                {
                    float3 transmitted = R01SourceVisible(3) ? g.light * _R01SkyWindow.rgb : 0;
                    float reflected = .04+.96*pow(1-saturate(abs(dot(v,n))),5);
                    float3 probe = 0;
                    if (_R01Diagnostic < .5 || _R01Diagnostic >= 10)
                        probe = GlossyEnvironmentReflection(reflect(-v,n),i.p,.24,1,GetNormalizedScreenSpaceUV(i.cs));
                    return half4(lerp(transmitted*(1-lead),probe,reflected),1);
                }
                // G squared is diffuse window light; B carries the aperture mask. Stay
                // inside the wall, away from the unused outer volume texels.
                float3 inner = i.p+.82*n;
                inner.x *= 1-2*_YuanBack;
                float4 vault = VaultAtPane(inner);
                float opening = .50+.52*Ysq(vault.g)+.25*vault.b+.12*vault.a;
                float sheet = .94+dot(ripple.rgb-.5,float3(.34,.22,.13))+.29*(field.b-.5);
                float dust = saturate(.25*_YGrime)*(.105+.26*edge+.24*smoothstep(.42,.8,field.g));
                float fresnel = Ysq(1-saturate(abs(dot(v,n))));
                float3 glass = g.light*opening*sheet*(1-dust)*(1-.32*edge-.26*fresnel);
                // A cold reverse-side cast keeps the same glass and lead pattern.
                glass = lerp(glass,glass.bgr*float3(.64,.89,1.12),.45*_YuanBack);

                // Reuse the baked candle field along a short reflected ray.
                // The rough sheet breaks up a return without extra point lights.
                float fire = vault.r;
                UNITY_BRANCH
                if (_YQuality >= 2)
                {
                    float3 warp = float3(ripple.g-.5,ripple.r-.5,ripple.b-.5);
                    float3 ray = reflect(-v,normalize(n+.125*warp));
                    float3 hit = i.p+.22*n+2.45*ray;
                    hit.x *= 1-2*_YuanBack;
                    fire = VaultAtPane(hit).r;
                }
                float shimmer = .55+.8*ripple.g+.24*(field.b-.5);
                float3 glint = _YFire.rgb*Ysq(fire)*shimmer*(.061+.097*fresnel);
                float3 room = _YVaultTint.rgb*(.045+.13*fresnel);
                float3 metal = room*(.46+.68*bevel)+glint*(.25+.48*bevel);
                float3 c = lerp(glass+room+glint*(1-dust),metal,lead);
                // HolyAir already adds the visible shaft in front of the rose.
                c = lerp(c,YAir(c,i.p),_Mode == 2 ? .48 : .78);
                return half4(c,1);
            }
            ENDHLSL
        }
        UsePass "Yuan/Stone/DepthOnly"
        UsePass "Yuan/Stone/DepthNormals"
    }
}
