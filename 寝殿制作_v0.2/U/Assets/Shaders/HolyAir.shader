Shader "Yuan/HolyAir"
{
    Properties
    {
        [HideInInspector] _AirGain("Gain",Float)=1
        [HideInInspector] _AirTime("Clock",Float)=0
        [HideInInspector] _AirState("Hour, face, state, quality",Vector)=(0,0,0,3)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-40" "DisableBatching"="True" }
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            // 从出口向相机积分。即便出口埋在墙后或相机已进入体积，也只运行一次。
            Cull Front ZWrite Off ZTest Always
            Blend One OneMinusSrcAlpha
            ColorMask RGB
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _AirState; // 夜、反面、污损比例、画质
                float _AirTime, _AirGain;
            CBUFFER_END

            struct Input
            {
                float3 pos : POSITION;
                float4 local : TEXCOORD0;
                float4 info : TEXCOORD1;
                float4 r0 : TEXCOORD2;
                float4 r1 : TEXCOORD3;
                float4 r2 : TEXCOORD4;
            };

            struct Varyings
            {
                float4 pos : SV_POSITION;
                float3 local : TEXCOORD0;
                float4 ray : TEXCOORD1;
                nointerpolation float4 eye : TEXCOORD2;
                nointerpolation float4 axisKind : TEXCOORD3;
                nointerpolation float4 colorPower : TEXCOORD4;
            };

            Varyings Vert(Input v)
            {
                Varyings o;
                float3 world = TransformObjectToWorld(v.pos);
                o.pos = TransformWorldToHClip(world);
                if (v.info.w > _AirState.w) o.pos = float4(0, 0, 0, 1);
                o.local = v.local.xyz;
                o.ray = float4(world - GetCameraPositionWS(), world.y - v.local.w);
                float4 cam = float4(TransformWorldToObject(GetCameraPositionWS()), 1);
                o.eye = float4(dot(cam, v.r0), dot(cam, v.r1), dot(cam, v.r2), v.info.y);
                float kind = v.info.z;
                o.axisKind = float4(TransformObjectToWorldDir(cross(v.r0.xyz, v.r1.xyz)), kind);

                if (kind == 5) // R01 天窗
                {
                    // B 面取 M1 晨 #D9E6FF、夜 #B7C8FF 的线性色比，分别保留原 Y，不重复乘天光增益。
                    float3 dawn = lerp(float3(1,.64,.31), float3(.6249561,.7127059,.9006796), _AirState.y);
                    float3 moon = lerp(float3(.21,.36,.68), float3(.3540958,.4319012,.7477767), _AirState.y);
                    float3 sky = lerp(dawn, moon, _AirState.x);
                    sky = lerp(sky, dot(sky,float3(.21,.72,.07)).xxx, .09 * _AirState.z);
                    o.colorPower = float4(sky, v.info.x * _AirGain * (1 + .075 * _AirState.z));
                    return o;
                }

                float3 c = lerp(float3(.29,.37,.90), float3(1,.46,.131), v.info.y);
                c = lerp(c, float3(.165,.24,.55), _AirState.x);
                if (kind == 2) c = lerp(float3(.34,.53,.92), float3(.42,.56,1), _AirState.x);
                if (kind == 3) c = lerp(float3(.61,.39,.24), float3(.48,.29,.19), _AirState.x);
                if (kind == 4) c = lerp(float3(.20,.37,.46), float3(.13,.23,.37), _AirState.x);
                c = lerp(c, float3(.63,.78,.99) * (kind >= 3 ? .45 : .52), _AirState.y);
                o.colorPower = float4(c, v.info.x * _AirGain * (1 + .09 * _AirState.z));
                return o;
            }

            // 归一化椭圆截面。窗格只调制散射密度，离开窗洞后逐渐散开。
            float Density(float3 p, float kind)
            {
                float t = p.z;
                float r2 = dot(p.xy, p.xy);
                float margin = saturate(1 - r2);
                if (kind == 2)
                    return margin * margin * (.78 + .22 * cos(9 * p.x + 2 * p.y))
                         * smoothstep(0, .02, t) * (1 - smoothstep(.974, 1, t));

                if (kind < 2)
                {
                    if(kind==1)
                    {
                        // R06 only. The pierced stone breaks the broad shaft
                        // into bundles. Conserve the gaps through most of the nave.
                        float2 q=p.xy*float2(1.22,1.155);
                        float beam=1-smoothstep(.62,1.18,dot(q,q));
                        float radius=length(q);
                        float a=atan2(q.y,q.x+.00001);
                        float spoke=smoothstep(.06,.43,abs(sin(6*a)));
                        float petals=.24+.76*spoke*smoothstep(.019,.14,abs(radius-.35));
                        float x=q.x+.017*q.y;
                        float open=.11+.50*smoothstep(.25,.74,abs(cos(x*10-.34)));
                        open+=.85*exp2(-131*(x+.324)*(x+.324))+.75*exp2(-274*(x-.048)*(x-.048));
                        float stripe=.73+.27*cos(x*68+1.86*q.y);
                        float scatter=(.48+.72*petals)*stripe*open;
                        return beam*lerp(scatter,.47,t*.31)*smoothstep(.0,.04,t)*(1-smoothstep(.68,.98,t));
                    }
                    float core = saturate(1 - r2 * (1.36 - .36 * t));
                    float veil = lerp(margin * margin, core * (2 - core), .76);
                    float mullion = .69 + .31 * smoothstep(0, .085, p.x * p.x);
                    float ripple = mullion;
                    float coreRay=exp2(-28*p.x*p.x);
                    float fine=.80+.20*sin(37*p.x+1.52*p.y);
                    return veil * lerp(ripple, 1, .14*t) * (fine+.47*coreRay) * smoothstep(0, .043, t) * (1 - smoothstep(.56, 1, t));
                }

                // 上升的暖烟 / 沿水面缓慢漂移的冷雾。包络在侧壁和两端都归零。
                float flow = t * (kind == 3 ? 8 : 16) - _AirTime * (kind == 3 ? 1.36 : .47);
                float2 curl = sin(float2(flow + p.y * 3, flow * 1.61 + p.x * 4));
                float2 q = p.xy + curl * float2(.26,.18);
                q *= kind == 3 ? float2(1.75 - .64 * t,1.16) : float2(.90,1.43);
                float filaments = .73 + .27 * sin(flow * 2.4 + q.x * 5 + q.y * 2 + curl.y);
                return margin * margin * exp2(-2.9 * dot(q,q)) * filaments
                     * smoothstep(0, .16, t) * (1 - smoothstep(.49, 1, t));
            }

            // 天窗的扩散截面。径向密度和一阶导数都在代理网格之前归零。
            // Projected sun through the single oculus. In the normalised
            // cone the parallel bright rays converge towards the lower end.
            float LitGlass(float3 q)
            {
                float2 s=(q.xy + float2(.305,-.226)*q.z)/max(.36,1-.49*q.z);
                float rr=dot(s,s);
                float hole=1-smoothstep(.48,1.13,rr);
                float along=s.x+.17*s.y;
                float shaft=exp2(-58*pow(abs(along+.37),2))
                          +.68*exp2(-87*pow(abs(along-.344),2));
                float slit=.5+.5*cos(17*along+.41);
                float flicker=.92+.08*sin(_AirTime*.19+q.z*7.25+s.y*3.51);
                return (hole*(.186+.128*slit+.73*shaft)+.096*saturate(1-rr*.39))
                    *flicker*smoothstep(0,.072,q.z)*(1-smoothstep(.961,1,q.z));
            }

            float SkyDensity(float3 q)
            {
                float w = saturate(1 - dot(q.xy, q.xy));
                float feather = w * w * (.61 + .39 * w);
                return feather * smoothstep(0, .085, q.z) * (1 - smoothstep(.87, 1, q.z));
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float raw = SampleSceneDepth(GetNormalizedScreenSpaceUV(i.pos));
                float depth = LinearEyeDepth(raw, _ZBufferParams);
                float exitZ=max(1e-4,-mul((float3x3)UNITY_MATRIX_V,i.ray.xyz).z);
                float3 p = i.eye.xyz;
                float3 d = i.local-p;
                float lo = max(.1,_ProjectionParams.y)/exitZ;
                float hi = min((depth-.025)/exitZ,1.0001);
                if(abs(d.z)>1e-5)
                {
                    float2 ends=float2(-p.z,1-p.z)/d.z;
                    lo=max(lo,min(ends.x,ends.y));
                    hi=min(hi,max(ends.x,ends.y));
                }
                else if(p.z<0||p.z>1) return 0;
                float floorT=1-i.ray.w/(abs(i.ray.y)<1e-5?1e-5:i.ray.y);
                if(i.ray.y>1e-5) lo=max(lo,floorT);
                if(i.ray.y<-1e-5) hi=min(hi,floorT);
                if(hi<=lo) return 0;
                float kind = i.axisKind.w;
                float skyLength = 0;
                [branch] if (kind == 5)
                {
                    // R01 唯一光口。将变半径截面投到单位圆，直线仍是直线。
                    // 弧长换元时的 1/(R0*R1) 同时实现随扩散面积衰减的光通量密度。
                    float3 start = p + d * lo, endPoint = p + d * hi;
                    float spread = i.eye.w;
                    float2 scale = rcp(1 + spread * float2(start.z, endPoint.z));
                    skyLength = (hi - lo) * scale.x * scale.y;
                    p = start * scale.x;
                    d = endPoint * scale.y - p;
                    p.z *= 1 + spread;
                    d.z *= 1 + spread;
                    lo = 0;
                    hi = 1;
                }
                float a = max(dot(d.xy, d.xy), 1e-9);
                float b = dot(p.xy, d.xy);
                float disc = b*b + a * (1 - dot(p.xy, p.xy));
                if (disc <= 0) return 0;
                float root = sqrt(disc);
                lo = max(lo, (-b - root) / a);
                hi = min(hi, (-b + root) / a);
                if (hi <= lo) return 0;
                float3 mid = p + d * (.5 * (lo + hi));
                float3 span = d * (hi - lo);
                [branch] if (kind == 5)
                {
                    // 只积到首个不透明表面。淡入铜栅上方，仰视不附加聚光高亮。
                    float3 h = span * .38729833;
                    float fog = (5 * (SkyDensity(mid - h) + SkyDensity(mid + h)) + 8 * SkyDensity(mid)) / 18;
                    if(i.eye.w<1.4)
                    {
                        float sun=0;
                        [unroll] for(int j=0;j<9;j++)
                            sun+=LitGlass(mid+span*((j+.5)/9-.5));
                        fog=.58*fog+(sun/9)*lerp(2.84,.56,_AirState.x);
                    }
                    float tau = fog * skyLength * (hi - lo) * length(i.ray.xyz) * i.colorPower.a;
                    float light = tau / (1 + 3 * tau) * smoothstep(.28, 1.45, depth);
                    float3 rayTint=i.colorPower.rgb;
                    if(i.eye.w<1.4)rayTint*=lerp(float3(1.09,1.32,1.91),1,_AirState.x+.0);
                    return half4(rayTint*light, 0);
                }
                float density;
                // 高斯求积，不用屏幕噪声或逐帧抖动。
                if(kind==1&&_AirState.w>=2)
                {
                    density=0;
                    [unroll] for(int k=0;k<8;k++)density+=Density(mid+span*((k+.5)/8-.5),1);
                    density*=.125;
                }
                else if (_AirState.w < 2)
                {
                    float3 h = span * .28867513;
                    density = .5 * (Density(mid - h, kind) + Density(mid + h, kind));
                }
                else
                {
                    float3 h = span * .38729833;
                    density = (5 * (Density(mid - h, kind) + Density(mid + h, kind)) + 8 * Density(mid, kind)) / 18;
                }

                float distanceToExit = length(i.ray.xyz);
                float phase = saturate(-dot(i.axisKind.xyz, i.ray.xyz) / max(distanceToExit, .001));
                float scatter = kind >= 3 ? 1 : .61 + .59 * phase * phase * phase * phase;
                // Lower backscatter into a camera looking north from the
                // sanctuary. Keep the fine forward rays seen from the door.
                if(kind<3)scatter*=lerp(.59,1,smoothstep(.0,.71,phase)+_AirState.x*(1-smoothstep(.0,.71,phase)));
                float metres = distanceToExit * (hi - lo);
                float optical = metres * density * scatter * i.colorPower.a;
                optical *= kind==1?lerp(2.92,.85,_AirState.x):kind==0?lerp(1.92,.79,_AirState.x):kind==2?lerp(1.33,.79,_AirState.x):1.08;
                float amount = optical / (1 + optical * (kind == 3 ? 5 : kind==1 ? 1.14 : 2.3));
                amount *= smoothstep(.35, 2.15, depth) * exp2(-.018 * distanceToExit * lo);
                return half4(i.colorPower.rgb * amount, kind >= 3 ? amount : 0);
            }
            ENDHLSL
        }
    }
}
