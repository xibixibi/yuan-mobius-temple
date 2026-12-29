#ifndef YUAN_SKY_INCLUDED
#define YUAN_SKY_INCLUDED
// The exterior sky is visible from the laundry court. The bedchamber is sealed.
// Smooth the edges of tiny stars over one pixel so pans do not make them pop.
// Soft cloud layer. The two height fields have different wind speeds and
// frequencies. Visibility and forward scattering share a continuous density.
float cloudCover(float2 p, float2 wind)
{
    float4 wide=YGrain(p*.202+wind+.41);
    float4 band=YGrain(p*.367+wind*1.21+.066);
    float4 curl=YGrain(p*.841+wind*1.48+.163);
    float4 fine=YGrain(p*1.643+wind*1.72);
    float mass=dot(wide.rgb-.5,float3(.86,.21,.073))
              +dot(band.rgb-.5,float3(.54,.16,.046))
              +dot(curl.rgb-.5,float3(.24,.10,.033))
              +dot(fine.rgb-.5,float3(.14,.055,.021));
    return smoothstep(-.19,.54,mass);
}
float3 YFirmament(float3 dir, float throughGlass)
{
    float3 d=normalize(dir);
    float altitude=saturate(d.y);
    float2 plane=d.xz/(.35+altitude);
    float3 pole=normalize(float3(-.43,.615,.655));
    float3 east=normalize(cross(float3(0,1,0),pole));
    float3 above=cross(pole,east);
    float2 lunar=float2(dot(d,east),dot(d,above))/.032;
    float lr=length(lunar);
    float disc=(1-smoothstep(.95,1.03,lr))*step(.90,dot(d,pole));
    float halo=exp2(-.030*lr*lr)*step(.0,dot(d,pole));
    float corona=exp2(-.43*lr)*step(.4,dot(d,pole));
    float3 moonTint=lerp(float3(.63,.78,1),float3(.79,.71,1),_YuanBack);
    float2 time=float2(.00057,-.00023)*_YClock;
    float2 cloudRay=plane*float2(1.04,.90);
    float clouds=cloudCover(cloudRay,time);
    float shadow=cloudCover(cloudRay*1.019+float2(-.014,.020),time);
    float rim=saturate(.27+(clouds-shadow)*1.8);
    float3 azure=lerp(float3(.091,.10,.225),float3(.008,.023,.10),smoothstep(.0,.84,altitude));
    float drift=smoothstep(.02,.37,altitude);
    float2 cell=plane*111.0;
    float2 sub=floor(cell);
    float r=HashBay(sub+1.73);
    float2 off=frac(cell)-float2(.17+.66*r,.15+.7*HashBay(sub+12.46));
    float aa=clamp(length(fwidth(cell))*.42,.04,.28);
    float radius=lerp(.020,.088,pow(saturate(r),18));
    float mass=saturate(radius/aa);
    float pin=mass*mass*exp2(-2.1*dot(off,off)/max(.001,aa*aa+radius*radius));
    float3 stars=pin*step(.713,r)*drift*lerp(float3(.42,.59,1),float3(1,.85,.68),HashBay(sub-2))*1.65;
    float4 detail=YGrain(lunar*.22);
    float lunarRock=saturate(.54+1.3*(detail.r-.5)+.40*(detail.g-.5));
    float terminator=saturate(.21+.96*sqrt(saturate(1-lr*lr))+.42*lunar.x);
    float3 night=azure + stars*(1-clouds*.93);
    night+=moonTint*(.119*halo+.46*corona+disc*(.51+.93*terminator+.75*lunarRock));
    float3 cloudTint=lerp(float3(.077,.080,.183),float3(.022,.047,.115),drift);
    float distGlow=pow(saturate(dot(d,pole)),7);
    float3 litNight=cloudTint*(.54+.28*rim)+moonTint*(.11+.68*halo+.29*distGlow)*rim;
    night=lerp(night,litNight,clouds*.85);
    float facing=saturate(dot(d,normalize(float3(-.52,.15,.86))));
    float3 blueDawn=lerp(float3(.92,.52,.29),float3(.15,.32,.68),smoothstep(.05,.69,altitude));
    float3 dawn=blueDawn+float3(1,.58,.27)*(pow(facing,11)*1.1+pow(facing,125)*3.93);
    float3 litCloud=lerp(float3(1.23,.685,.47),float3(.61,.55,.70),drift*.74);
    dawn=lerp(dawn,litCloud*(.54+.47*rim+.32*facing),clouds*.85);
    float3 sky=lerp(dawn,night,_YNight);
    sky=lerp(sky,sky.bgr*float3(.68,.86,1.22),_YuanBack*.41);
    return sky*(1-.25*throughGlass);
}
#endif
