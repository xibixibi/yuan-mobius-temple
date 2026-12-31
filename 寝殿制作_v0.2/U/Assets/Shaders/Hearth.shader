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
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            struct Attributes { float3 position:POSITION;float2 uv:TEXCOORD0;float3 n:NORMAL; };
            struct V {
                float4 pos:SV_POSITION;
                float2 uv:TEXCOORD0;
                float3 w:TEXCOORD1;
                float3 obj:TEXCOORD2;
                float3 n:TEXCOORD3;
            };
            V Vert(Attributes input)
            {
                V o;
                o.uv=input.uv;
                o.n=input.n;
                o.obj=input.position;
                if(input.uv.x<4.0){
                    // Untouched fire assets outside R01 retain their previous UV path.
                    float3 anchor=TransformObjectToWorld(float3(0,0,0));
                    float2 look=GetCameraPositionWS().xz-anchor.xz;
                    float2 side=float2(-look.y,look.x)*rsqrt(max(.001,dot(look,look)));
                    o.w=anchor+float3(side.x*input.position.x,input.position.y,side.y*input.position.x);
                } else {
                    if(input.uv.x>=20.0){
                        // Sparks are individual hot grains. Their first point is down
                        // among the split logs; the plume carries only a few at a time.
                        float seed=input.uv.x-19.0;
                        float k=frac(seed*.7548777);
                        float tick=_YClock*(.274+.206*k)+frac(seed*.3819);
                        float age=frac(tick);
                        float life=.196+.215*frac(k*3.73);
                        float v=saturate(age/life);
                        float key=seed*11.3+floor(tick)*3.5;
                        o.uv.y=smoothstep(.0,.14,v)*(1.-smoothstep(.38,1.,v))*
                               smoothstep(.32,.75,.5+.5*sin(key+3.7));
                        // Lift off the top split or the forward edge of the
                        // lower billet, never out of the stone hearth floor.
                        float crown=step(.45,frac(seed*.623+floor(tick)*.197));
                        float3 centre=float3(.247*sin(key),lerp(.185,.309,crown),
                            lerp(-.134,.002,crown)+.024*cos(key*.79));
                        centre+=float3(.109*v*sin(key+3.74*v)+v*.036,
                            v*(.763-.133*v)*(.71+.23*sin(key*1.7)),.065*v*cos(key+v*4.14));
                        o.obj+=centre;
                    }
                    o.w=TransformObjectToWorld(o.obj);
                }
                o.pos=TransformWorldToHClip(o.w);
                return o;
            }

            // The R01 volume spans the three billets (local y=.13 to .324).
            // No camera-facing geometry is involved. Integrate up to the opaque
            // depth so the andirons, glass and logs cut the flame from any angle.
            float4 airNoise(float2 uv)
            {
                return SAMPLE_TEXTURE2D_LOD(_YGrainTex,sampler_YGrainTex,uv,0);
            }
            half4 combustion(V i)
            {
                float3 ray=i.obj-TransformWorldToObject(GetCameraPositionWS());
                float distanceToFront=max(.0001,length(ray));
                ray/=distanceToFront;
                // Reflection through the back of the loop reverses triangle winding.
                // Select the entering surface by the actual orientation of the ray.
                clip(-dot(ray,i.n)-.00001);
                float3 farWall=lerp(float3(-.458,0.,-.239),float3(.458,1.062,.239),step(0.,ray));
                float3 hit=abs(farWall-i.obj)/max(abs(ray),.00001);
                float travel=min(hit.x,min(hit.y,hit.z));
                float raw=LOAD_TEXTURE2D_X(_CameraDepthTexture,(uint2)i.pos.xy).r;
                if(raw>0 && raw<1){
                    float eyeDepth=max(.0001,-TransformWorldToView(i.w).z);
                    travel=min(travel,distanceToFront*(LinearEyeDepth(raw,_ZBufferParams)/eyeDepth-1.));
                }
                clip(travel-.0005);
                float t=_YClock;
                float pulse=.068*sin(t*5.71)+.047*sin(t*11.83+.85)+.021*sin(t*21.17+1.65);
                // Each stream entrains its neighbours at a different rate.
                // Only the overall pulse is locked to the shadowed hearth light.
                float4 slow=airNoise(float2(.0347*t,.0193*t+.31));
                float4 gust=airNoise(float2(.0671*t+.43,-.0839*t));
                float lean=.142*(slow.r-.5)+.055*(gust.g-.5);
                float drift=.093*(gust.r-.5)+.037*(slow.g-.5);
                float3 height=float3(.81,.72,.91)+pulse*.63
                    +float3(slow.g-.5,slow.r-.5,gust.r-.5)*float3(.31,.42,.33);
                float3 falloff=rcp(height-.205);
                // Preserve the sampling lattice as an opaque edge cuts through
                // a plume. Only its final segment shortens, avoiding slice pops.
                float dt=max(lerp(.034,.0205,saturate(.67*_YQuality)),travel/32.);
                float3 glow=0;
                float trans=1.;
                [loop]
                for(int j=0;j<32;j++){
                    float offset=j*dt;
                    float segment=min(dt,travel-offset);
                    if(segment<=.00001)break;
                    float3 p=i.obj+ray*(offset+.5*segment);
                    float h=p.y;
                    float2 q=p.xz;
                    // Advection along two oblique planes. Changing the second
                    // sample's domain folds a hot sheet without extra samples.
                    float4 a=airNoise(float2(q.x+.51*q.y,h-.27*q.y)*float2(.69,.34)+float2(t*.027,-.305*t));
                    float4 b=airNoise(float2(q.y-.58*q.x,h+.17*q.x)*float2(.85,.45)
                        +float2(.32-.033*t,-.368*t)+.039*(a.rg-.5));
                    float lift=saturate((h-.125)*1.63);
                    float2 bend=(float2(a.r,b.r)-.5)*float2(.196,.136)
                        +(float2(b.g,a.g)-.5)*float2(.060,.036);
                    q+=lift*(bend+float2(lean,drift));
                    // L14 front/back centre depths -.075/+.076, radius .0744.
                    // The upper split rises from .227 to .324. Flame roots
                    // run up either side and join above its crown.
                    float neck=saturate((h-.18)*1.94);
                    float front=lerp(-.145,-.029,neck);
                    float rear=lerp(.147,.012,neck);
                    float2 left=(q-float2(-.184+.129*neck,front))*float2(9.17,14.3);
                    float2 right=(q-float2(.186-.107*neck,rear))*float2(8.66,12.08);
                    float2 crown=(q-float2(.036-.061*neck,-.094+.117*neck))*float2(10.12,13.08);
                    float3 baseHeight=float3(.196,.171,.250);
                    float3 strength=1.-max(0.,h-baseHeight)*falloff;
                    strength-=float3(dot(left,left),dot(right,right),dot(crown,crown));
                    float plume=max(strength.x,max(strength.y,strength.z));
                    float rise=smoothstep(.086,.208,h+.037*(a.g-.5));
                    float strand=.56*(a.r+b.r-1.)+.31*(b.g+a.g-1.);
                    // Smaller fissures stay close to the front split and
                    // flicker out as they touch the taller centre stream.
                    float2 fork=(q-float2(.165-.057*neck,front))*float2(9.65,14.1);
                    float tongue=.83-dot(fork,fork)-max(0.,h-.18)*2.96+.47*(gust.g-.5);
                    float sheet=max(plume,tongue)+strand*(.74+.52*lift)+.057*(a.b-.5);
                    float2 embers=q*float2(3.15,6.25);
                    float bed=.58-dot(embers,embers)-4.3*abs(h-.108)+.86*strand;
                    float heat=lerp(bed,max(sheet,bed),rise);
                    float rim=1.-smoothstep(.80,.995,max(abs(p.x)*2.184,abs(p.z)*4.20));
                    float fade=rim*smoothstep(.004,.093,h)*(1.-smoothstep(.836,1.048,h));
                    // Turbulent ribbons leave an optically thin, fuel-rich centre.
                    // Separate the tongues just above the logs rather than filling
                    // the entire silhouette with a solid yellow mass.
                    heat+=.196*(a.g-b.b)*rise;
                    float rimHeat=smoothstep(.12,.55,heat)*(1.-smoothstep(.59,.98,heat));
                    float cover=smoothstep(-.013,.19,heat)*fade*(.58+.42*rimHeat);
                    float bright=smoothstep(.11,.91,heat+.27*(b.r-.5))*(.85+.15*rimHeat);
                    float frontEdge=saturate(1.-abs(heat-.38)*3.04);
                    float body=smoothstep(.144,.372,h+.059*(a.g+b.g-1.));
                    float density=lerp(2.14,4.67+7.74*bright+4.20*frontEdge,body);
                    float opacity=1.-exp2(-segment*cover*density);
                    float3 fuel=lerp(float3(1.57,.091,.007),float3(4.23,1.01,.076),smoothstep(.032,.56,bright));
                    fuel=lerp(fuel,float3(5.54,3.14,.769),bright*bright*body);
                    fuel=lerp(float3(1.72,.127,.009),fuel,.14+.86*body);
                    float3 blue=lerp(float3(.14,.205,.61),float3(.86,1.38,2.15),bright);
                    glow+=trans*opacity*(.76+.39*a.g+.128*frontEdge)*lerp(fuel,blue,_YuanBack);
                    trans*=1.-opacity;
                    if(trans<.018)break;
                }
                float mask=1.-trans;
                return half4(glow,mask);
            }
            half4 Frag(V i):SV_Target
            {
                if(i.uv.x>4. && !R01SourceVisible(6)) return 0;
                if(i.uv.x>19.5){
                    float energy=i.uv.y*1.21;
                    return half4(lerp(float3(3.7,1.07,.132),float3(.43,.815,1.84),_YuanBack)*energy,energy*.53);
                }
                if(i.uv.x>4.)return combustion(i);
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
