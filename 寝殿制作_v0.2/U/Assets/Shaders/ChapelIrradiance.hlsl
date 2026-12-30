#ifndef CHAPEL_IRRADIANCE_INCLUDED
#define CHAPEL_IRRADIANCE_INCLUDED
// Linear irradiance and interpolating mask channels from the fixed geometry.
TEXTURE3D(_YTraffic); SAMPLER(sampler_YTraffic);
TEXTURE3D(_YBedroomBounce);
TEXTURE3D(_YPalaceVault);
TEXTURE3D(_YPalaceReturn);
float _YPalace;
TEXTURE3D(_YVault); SAMPLER(sampler_YVault);
TEXTURE2D(_YGrainTex); SAMPLER(sampler_YGrainTex);
float _YQuality, _YuanBack, _YNight, _YGrime;
#ifndef Y_WICK_CLOCK
float _YClock;
#endif
float4 _YFire, _YVaultTint, _YAperture, _YAirColor, _YGreatAxis;
float4 YGrain(float2 uv) {return SAMPLE_TEXTURE2D(_YGrainTex,sampler_YGrainTex,uv);}
float Ysq(float t){return t*t;}
float Mute01(float a,float b,float x){return 1-smoothstep(a,b,x);}
float HashBay(float2 p){
    float3 k=frac(p.xyx*float3(.1031,.1030,.0973));
    k+=dot(k,k.yzx+33.33);return frac((k.x+k.y)*k.z);
}
// The rose and lancets are projected from their architectural centres, across
// surfaces and airborne particles. The indirect grid supplies the visibility.
float3 RoseAt(float2 q)
{
    float r=length(q);
    float a=atan2(q.y,q.x+.00001);
    float arm=abs(sin(a*6));
    float oct=abs(sin(a*4+.31));
    float rings=abs(frac(r*2.6+.17)-.5);
    float w=smoothstep(.08,.31,arm);
    float ctr=lerp(.20,1,smoothstep(.02,.13,abs(r-.23)));
    float core=lerp(.54,1.12,smoothstep(.26,.48,oct));
    float lead=.20+.8*smoothstep(0,.125,rings)*w*ctr;
    float3 spectrum=lerp(float3(.50,.67,1.1),float3(1.15,.54,.21),smoothstep(.1,.8,sin(a*12+floor(r*3.0))));
    float3 tint=lerp(spectrum,float3(1,.89,.70),.4);
    return tint*(core*lead*Mute01(.93,1.07,r));
}
float4 YFittings(float3 p)
{
    // Physical anchor coordinates do not reflect with the contents.
    float3 uvw=(p+float3(18,12,134))/float3(36,44,136);
    return SAMPLE_TEXTURE3D_LOD(_YTraffic,sampler_YTraffic,uvw,0);
}
float3 YOriginalLightAt(float3 w,float3 n,float4 baked,float3 eye,float4 fixture)
{
    float3 giant=saturate(float3((w.y+4.5)/5,(w.y-6.8)/1.8,(w.y-12)/6));
    float underground=1-giant.x;
    float cloister=(1-giant.y)*giant.x;
    float nave=step(-118.5,w.z)*step(w.z,-78.5)*giant.y;
    float daylight=1-_YNight;
    float ash=_YuanBack*(_YGrime*.25);
    float3 base=_YVaultTint.rgb*(.76+.24*n.y);
    base*=1-.37*underground-.20*cloister;
    base+=underground*float3(.002,.017,.023);
    float ambientRoom=lerp(.59,1,baked.a);
    float ember=baked.r*baked.r;
    float skylight=baked.g*baked.g;
    float3 glow=_YFire.rgb*ember*1.78;
    // Aged brass and wax pools return more warmth at grazing angles.
    float high=saturate(n.y*.34+.64);
    float3 along=lerp(float3(1,.59,.265),float3(.265,.49,.94),_YNight);
    along=lerp(along,float3(.55,.68,.97),.68*_YuanBack);
    float3 rim=0;
    float3 bloom=skylight*lerp(float3(.64,.70,1.28),float3(.36,.49,1.0),_YNight);
    bloom*=lerp(1.14,.54,_YNight)*lerp(1,.78,_YuanBack);
    float3 spill=_YAperture.rgb*max(.155,n.y*.82+.29)*baked.b*lerp(1.16,2.52,daylight);
    if(w.y>12 && w.z>-16.5) {
        // Detailed bedroom cache, seven probes per metre. Surface offsets
        // keep taps outside the textile and the sealed joinery. A/B follows
        // the normal as well as the position into the front-side bake.
        float2 radial=float2(w.x,w.z+8.5);
        float rr=length(radial);
        float height=w.y-13;
        float masonry=smoothstep(6.89,7.39,rr)*smoothstep(1.31,1.88,height);
        float bias=lerp(.127,.328,masonry);
        float3 transportUV=(w+n*bias+float3(8,-12.5,16.5))/float3(16,13,16);
        float4 local=SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_YVault,transportUV,0);
        // Suppress angular aliasing of a round stone shell against the
        // Cartesian cells without blurring contact shadows in the furniture.
        if(masonry>.02) {
            float3 offset=float3(n.z,0,-n.x)*(.182/16.0);
            float4 flanks=SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_YVault,transportUV+offset,0)
                         +SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_YVault,transportUV-offset,0);
            local=lerp(local,flanks*.5,masonry*.57);
            local.a=lerp(local.a,.91,masonry*.69);
        }
        float openness=saturate((local.a-.31)*1.59);
        float access=lerp(.49,1.0,openness);
        float directSky=local.b;
        float skyReturn=local.g*local.g;
        float candleReturn=local.r*local.r;
        float3 toward=float3(-radial.x,11.79-height,-radial.y);
        float aperture=saturate(dot(toward*rsqrt(max(.0001,dot(toward,toward))),n));
        float inward=saturate(-dot(radial,n.xz)/max(rr,.05));
        float dome=smoothstep(5.32,7.2,height);
        float3 diffuseSky=lerp(float3(1.0,.824,.671),float3(.39,.55,.88),_YNight);
        diffuseSky=lerp(diffuseSky,float3(.465,.605,.90),_YuanBack*.53);
        float lantern=lerp(.83,1.13,_YNight);
        // Cold, grazing illumination at the ceiling and broad, soft return
        // from pale stone. The furniture can interrupt both components.
        float outsideRing=smoothstep(5.1,7.42,rr);
        base*=access*lerp(.77,1.08,aperture)*(1-.155*outsideRing);
        bloom=diffuseSky*(.17*baked.g+skyReturn*(.53+.36*daylight))*(.29+.71*aperture)*access;
        spill=_YAperture.rgb*baked.b*(.05+.95*aperture)*lerp(1.23,1.11,daylight)*(.27+.73*directSky);
        float3 fireTint=lerp(_YFire.rgb,diffuseSky,.13);
        glow=fireTint*(ember*.83+candleReturn*1.06)*access*lantern;
        float ground=exp2(-.21*Ysq(height-.50));
        float halo=exp2(-1.57*Ysq(rr-1.63));
        float bowl=exp2(-.12*Ysq(height-7.6)-.068*Ysq(rr-5.38));
        float curve=saturate(.74*inward-.57*n.y);
        float wall=exp2(-.047*Ysq(rr-5.9)-.19*Ysq(height-1.55));
        float diffuse=saturate(1.1*directSky+2.3*skyReturn+.83*baked.g);
        rim+=diffuseSky*(ground*halo*.16*(.45+.55*aperture)+
             bowl*(.285+.21*daylight)*(.22+.78*curve)+dome*.052+
             wall*(.136+.09*daylight*(1-.75*masonry))*(.29+.71*inward))*diffuse*access;
        // Secondary colour bleed from the bedding and inner faces. Weight
        // the reflected energy by traced visibility, including the canopy.
        float berth=exp2(-.156*Ysq(height-2.58)-.147*Ysq(w.z+4.52)-.122*Ysq(w.x));
        float hem=exp2(-.41*Ysq(w.z+5.5)-.85*Ysq(height-.70)-.29*Ysq(w.x));
        float retable=exp2(-.069*Ysq(w.x)-.13*Ysq(height-3.84)-.21*Ysq(w.z+1.95));
        // Keep the B04 return strength. Separate its tints before saturation:
        // the foot of the bed sees the oculus, the pillow is under the tester.
        float wickWeight=3.65*local.r+1.85*baked.r;
        float skyWeight=.56*skyReturn;
        float returned=saturate(wickWeight+skyWeight);
        float skyFacing=skyWeight*(1+5*aperture*aperture);
        float3 bedTint=lerp(fireTint,diffuseSky,skyFacing*rcp(max(.001,wickWeight+skyFacing)));
        rim+=bedTint*((.416*berth+.15*hem)*(.61+.39*abs(n.z))+.23*retable*inward)*returned*access;
        // Pick out the upper facets that can see the oculus. Use the traced
        // sky energy for the accent, leaving the wall and canopy underside alone.
        float crown=exp2(-.246*Ysq(height-4.1)-.124*Ysq(w.x)-.12*Ysq(w.z+4.25));
        float facet=smoothstep(.24,.84,aperture)*smoothstep(3.40,3.90,height)*(1-outsideRing);
        rim+=diffuseSky*crown*(directSky*(.22+.45*aperture)+.60*skyReturn*facet)*access;
        // Broad second-bounce illumination of upright joinery. The open
        // room and the solid angle subtended by the eye supply all energy.
        float lining=(1-smoothstep(2.34,4.22,height))*smoothstep(3.1,5.42,rr);
        float collected=(.095+.205*inward)*(.47+.53*aperture)*(.49+.51*access);
        float3 scattered=_YVaultTint.rgb*1.64+diffuseSky*(.14*local.g+.32*skyReturn);
        rim+=scattered*lining*collected*2.34;
        // Work in the fixed cupboard frame after the room flip. Confine the
        // return to the aisle post, clear of the hanging coat and open leaves.
        if(w.x > -6.5 && w.x < -3.7 && w.z > -12 && w.z < -9 && height < 4.22) {
            float2 press=w.xz+float2(5.75,10.90);
            float side=dot(press,float2(.46947,.88295));
            float depth=dot(press,float2(-.88295,.46947));
            float2 pressEnd=w.xz+float2(5.36,10.16);
            float reveal=1-smoothstep(.16,1.21,dot(pressEnd,pressEnd));
            reveal*=smoothstep(.72,.83,side)*smoothstep(-.56,-.27,depth)*smoothstep(.14,.26,height);
            // A softer return wraps the round edge where the cross rails end.
            float lip=.76*saturate(1-abs(n.y))*smoothstep(.27,.35,depth);
            float2 mouth=w.xz+float2(4.82,10.90);
            float across=dot(mouth,float2(.766,-.643));
            float opening=1-smoothstep(.48,.76,dot(mouth,mouth)+6*across*across+1.30*Ysq(height-1.32));
            float facing=max(max(2.35*inward,lip)*reveal,opening*(.24+.90*aperture));
            rim+=diffuseSky*(skyReturn*access*lining*facing);
        }
    }
    if(w.y<7.4 && w.z<-92.5 && w.y>-.6) {
        float2 clock=float2(w.x,w.z+105.5);
        float r=length(clock);
        float face=exp2(-.40*Ysq(r-2.3)-.61*Ysq(w.y-3.24));
        rim+=lerp(_YFire.rgb,along,.27)*face*(.82+.26*daylight);
        rim+=along*(.22+daylight*.14)*exp2(-.29*Ysq(r-4.1)-.36*Ysq(w.y-6));
    }
    if(w.z>-67.5 && w.z<-57.5 && abs(w.x)<4.8 && w.y<7.4 && w.y>-3.2) {
        float beam=exp2(-.35*Ysq(w.z+61.9)-.21*Ysq(w.x+.36));
        rim+=along*(.14+.32*daylight)*beam*high;
    }
    if(w.y>2.6 && w.y<7.4 && w.z<-45.5 && w.z>-57.5){
        float table=exp2(-.16*Ysq(w.z+51.8)-.31*Ysq(w.y-4.42)-.22*Ysq(w.x-1.55));
        rim+=_YFire.rgb*(.34+daylight*.18)*table;
        float prep=exp2(-.18*Ysq(w.y-4.35)-.042*Ysq(w.z+52)-.017*Ysq(w.x));
        rim+=lerp(float3(.28,.31,.47),float3(.35,.39,.68),_YNight)*(.31+.15*daylight)*prep*high;
    }
    if(w.y>-.6 && w.y<6.4 && w.z<-67.5 && w.z>-92.5)
    {
        // The well crosses to the other side with the contents. Catch the
        // cold courtyard bounce on its lip and leave the shaft in shadow.
        float2 local=w.xz+float2(10.60,73.20);
        float radius=length(local);
        float lip=exp2(-6.5*Ysq(radius-.92)-8.5*Ysq(w.y-.88));
        float canopy=exp2(-.32*dot(local,local)-.82*Ysq(w.y-2.72));
        float courtyard=exp2(-.028*Ysq(w.x+10.6)-.033*Ysq(w.z+73.2));
        float3 tint=lerp(float3(.74,.70,.62),float3(.29,.42,.83),_YNight);
        rim+=tint*(.275*lip*(.72+.65*high)+.41*canopy+.12*courtyard*high)*(.84+.36*daylight);
    }
    if(w.y>1.50&&w.y<10&&w.z<-118.5)
    {
        float radius=length(float2(w.x,w.z+124.5));
        rim+=along*.17*exp2(-.77*Ysq(radius-3.67))*max(n.y,0);
    }
    if(w.y<-1 && w.z>-49.2) {
        float shaft=exp2(-.17*Ysq(w.x)-.21*Ysq(w.z+8.5));
        float spillway=exp2(-.28*Ysq(w.x)-.18*Ysq(w.z+41.76)-.32*Ysq(w.y+4.9));
        rim+=along*(shaft*(.52+.48*daylight)+spillway*(.55+.25*daylight));
        float bank=exp2(-.73*Ysq(abs(w.x)-2.24)-.53*Ysq(w.y+8.98));
        float stair=exp2(-.45*Ysq(abs(w.x)-4.72)-.079*Ysq(w.z+36.7));
        float gate=exp2(-.129*Ysq(w.x)-.51*Ysq(w.y+4.23)-.22*Ysq(w.z+42));
        float shimmer=.68+.32*YGrain(w.xz*.37+float2(.0,_YClock*.047)).r;
        float3 cool=lerp(float3(.28,.55,.72),float3(.29,.41,.76),_YuanBack);
        float boards=exp2(-.7*Ysq(w.z+23)-2*Ysq(w.y+8.91))*Mute01(2.6,3.3,abs(w.x));
        float crossing=exp2(-14.0*Ysq(abs(w.z+23)-.83)-3*Ysq(w.y+8.91))*Mute01(2.55,2.95,abs(w.x));
        rim+=cool*(bank*high*.48+stair*high*.27+gate*.52+(.34*boards+.21*crossing)*high)*shimmer;
        glow+=_YFire.rgb*stair*(.09+.21*high)*exp2(-.12*Ysq(w.z+38.9));
        // Water returns a broken ribbon of light to the open repair bays and the iron screens.
        float grate=exp2(-.54*Ysq(abs(w.x)-5.73)-.80*Ysq(w.y+8.19)-.024*Ysq(w.z+22.5));
        float edge=saturate(-sign(w.x)*n.x*.86+n.z*.47+n.y*.54);
        rim+=cool*grate*(.19+.37*edge)*(.70+.42*shimmer);
        glow+=_YFire.rgb*grate*.092*saturate(n.z-.4*n.y);
        // The iron face is flush with the entrance. A narrow, blue return
        // misses the back of the open bay, which sits 90 cm further away.
        float dz=min(abs(w.z+17.6),abs(w.z+25.5));
        if (w.x>0) dz=min(abs(w.z+21.6),abs(w.z+29.2));
        float face=exp2(-175*Ysq(abs(w.x)-6.026))*(1-smoothstep(.54,.62,dz));
        float rail=exp2(-1680*Ysq(w.y+8.42));
        float upright=exp2(-3180*Ysq(dz-.24))*(1-smoothstep(.48,.54,abs(w.y+8.45)));
        rim+=float3(.28,.54,.92)*face*(.087+.47*rail+.39*upright)*(.72+.25*high);
    }
    if(w.y<-1 && w.z<=-49.2 && w.z>-72) {
        float shaft=exp2(-.072*(Ysq(w.x)+Ysq(w.z+60.55)));
        rim+=float3(.34,.58,.95)*shaft*(.223+.121*daylight)*(.78-.34*n.y);
        float r=length(float2(w.x,w.z+60.5));
        float reveal=exp2(-.96*Ysq(r-2.74)-1.3*Ysq(w.y+4.1));
        float tomb=exp2(-.73*Ysq(r-9.03)-.94*Ysq(w.y+4.49));
        rim+=lerp(float3(.72,.47,.29),float3(.27,.43,.79),_YuanBack)
               *(reveal*(.07+.39*saturate(n.x*.71+.21-n.z*.42))+tomb*(.19+.09*high));
        float plinth=exp2(-1.42*Ysq(r-8.64)-9.6*Ysq(w.y+5.20));
        rim+=float3(.34,.48,.69)*plinth*(.18+.33*abs(n.y));
        base*=.76;
    }
    // Rose courtyard of the main sanctuary. The leaded pattern softens away
    // from the window, while other rooms receive their own window masks.
    if(nave>.01 && _YQuality>.5) {
        // Ray from the aisle hits the folded choir seat after reflecting
        // off the lime reveal. Keep each of the three bays independent.
        if(abs(w.x)>8.6 && w.y<12.1)
        {
            float dx=abs(w.x)-10.96;
            float dz=w.x>0 ? w.z+98.5 : abs(w.z+98.5)-6.5;
            float exposure=exp2(-.91*Ysq(dx)-1.11*Ysq(dz)-.80*Ysq(w.y-9.25));
            float bevel=saturate(-sign(w.x)*n.x*.72+n.y*.49+n.z*.21);
            float3 returnTint=lerp(float3(.83,.58,.42),float3(.55,.62,.97),_YNight);
            rim+=returnTint*exposure*(.44+.61*bevel);
        }
        float travel=w.z+118.30;
        float2 ray=w.xy-_YGreatAxis.xy*travel;
        float2 q=(ray-float2(0,21.25))/4.24;
        float3 pattern=RoseAt(q);
        float3 sun=lerp(float3(1.0,.443,.106),float3(.30,.49,1.06),_YNight);
        sun=lerp(sun,float3(.51,.66,1.13),.84*_YuanBack);
        float facing=saturate(-dot(n,normalize(_YGreatAxis.xyz))+.12);
        float centre=exp2(-.046*Ysq(w.x-1.83)-.014*Ysq(w.z+102.6));
        float2 arch=float2(frac((ray.x+4.84)/2.42)*2-1,(ray.y-14.8)/2.32);
        float slot=1-smoothstep(.76,1.04,max(abs(arch.x),abs(arch.y)+.24*arch.x*arch.x));
        float panes=slot*Mute01(4.67,4.98,abs(ray.x))*(.28+.72*smoothstep(.03,.25,abs(arch.x)));
        float3 centreSun=pattern*1.04+float3(.87,.65,.45)*panes*.68;
        // High clerestory light ends at the first solid voxel. The softer
        // response covers the penumbra of benches and small gaps in the tracery.
        float warmWash=exp2(-.14*Ysq(w.x-1.78)-.014*Ysq(w.z+101.1));
        float panel=saturate(.15*travel)*Mute01(21,27,travel);
        float aperture=lerp(.16,1.0,smoothstep(.01,.68,baked.b));
        spill+=sun*centreSun*panel*facing*(1.26+7.21*daylight)*aperture;
        spill+=sun*warmWash*aperture*(.39+daylight*.91)*high;
        float altar=exp2(-.057*Ysq(w.x)-.035*Ysq(w.z+113.2)-.088*Ysq(w.y-10.5));
        float lateral=exp2(-.028*Ysq(abs(w.x)-4.5)-.022*Ysq(w.z+108.5));
        float bounce=(.038+.167*daylight)*lateral*(.32+abs(n.x)*.68);
        spill+=sun*(bounce+centre*(.07+daylight*.28)+(.11+.37*daylight)*altar);
        glow+=_YFire.rgb*altar*(.36-.09*_YNight);
        float woodWash=exp2(-.19*Ysq(abs(w.x)-3.05)-.64*Ysq(w.y-9.0)-.0061*Ysq(w.z+94.9));
        spill+=lerp(float3(.95,.72,.55),float3(.53,.51,.65),_YNight)*woodWash*(.24+.037*daylight)*(.34+.51*abs(n.z)+.36*high);
        float3 cool=lerp(float3(.19,.23,.58),float3(.10,.19,.58),_YNight);
        float pilasters=exp2(-.32*Ysq(abs(w.x)-5.45));
        spill+=cool*pilasters*high*(.14+.36*skylight);
        float flank=exp2(-1.1*Ysq(abs(w.x)-4.5));
        float niche=exp2(-1.31*Ysq((frac((travel+.83)/6.5)-.5)*6.5));
        glow+=_YFire.rgb*flank*niche*(.48*exp2(-1.13*Ysq(w.y-8.84))+.62*exp2(-.76*Ysq(w.y-14.14)));
    }
    // Reflected color from the aisle and wall recesses stays broad. The
    // concave returns pick up both the high facing and side-facing planes.
    float3 slate=lerp(float3(.68,.74,.88),float3(.42,.52,.87),_YNight);
    float3 ochre=lerp(float3(1,.69,.418),float3(.65,.65,.89),_YuanBack);
    float pilaster=.54+.18*n.y+.28*abs(n.x*.82-n.z*.56);
    float3 wallLight=(slate*(.59*fixture.a)+ochre*(.46*fixture.b))*pilaster;
    // East porter's door gives relief to the folded red silk and carrying bars.
    if(w.y>7.4 && w.z>-45.9 && w.z<-28.2) {
        float silk=exp2(-.228*Ysq(w.x-.6)-.107*Ysq(w.z+38.44)-.45*Ysq(w.y-9.6));
        float selvedge=saturate(dot(n,float3(.77,.33,-.54)));
        float rungs=exp2(-.28*Ysq(w.y-9.0)-.19*Ysq(abs(w.x)-1.05)-.052*Ysq(w.z+38.3));
        rim+=(.54+.46*_YNight)*(ochre*silk*(.31+.92*selvedge)+slate*rungs*(.077+.21*high));
    }
    if(w.y>=7.4 && w.z<-46.0 && w.z>-81.2) {
        float aisle=exp2(-.18*Ysq(abs(w.x)-5.4)-.26*Ysq(w.y-9.56));
        rim+=slate*aisle*(.095+.151*abs(n.x))*(.45+.55*_YNight);
    }
    if(w.y<7.7 && w.z<-91) {
        float r=length(w.xz+float2(0,105.5));
        float passage=exp2(-.28*Ysq(r-11.26)-.27*Ysq(w.y-1.69));
        float clerk=exp2(-.18*Ysq(w.x+10.97)-.126*Ysq(w.z+105.46)-.28*Ysq(w.y-1.17));
        rim+=slate*passage*(.127+.184*high)+ochre*clerk*(.218+.26*high);
    }
    if(w.y>2.8 && w.y<7.4 && w.z<-45.5 && w.z>-57.5){
        float stove=exp2(-.108*Ysq(abs(w.x)-4.1)-.32*Ysq(w.y-4.65)-.27*Ysq(w.z+56.45));
        rim+=stove*(slate*(.217+.33*high)+ochre*(.073+.13*abs(n.x)));
    }
    if(w.y<6.2 && w.y>-.6 && w.z<-57.5 && w.z>-67.7){
        float steps=exp2(-.144*Ysq(w.x-.4)-.061*Ysq(w.z+61.7)-.087*Ysq(w.y-2.14));
        rim+=steps*slate*(.127+.125*high);
    }
    if(w.y<0) {
        // Slant light travels back from the water. Wavelets are attenuated
        // as they climb from the water line into the springing stones.
        float river=exp2(-.078*Ysq(w.y+8.45));
        float roughWater=.84+.16*YGrain(w.xz*.07+float2(_YClock*.023,.0)).g;
        float flood=exp2(-.067*Ysq(w.z+2.9)-.24*Ysq(abs(w.x)-2.24));
        float crypt=smoothstep(48.1,51.9,-w.z);
        float shaft=exp2(-.17*(Ysq(w.x)+Ysq(w.z+60.55)));
        float sluice=exp2(-.065*Ysq(w.z+40.65)-.16*Ysq(abs(w.x)-2.69));
        float3 mineral=lerp(float3(.38,.60,.76),float3(.37,.46,.82),_YuanBack);
        rim+=mineral*river*roughWater*(.154+.33*flood+.18*sluice)*(.83-.17*n.y)*(1-crypt);
        rim+=(slate*(.132+.088*abs(n.x))+ochre*.195*shaft*high)*crypt*smoothstep(.55,2,-w.y);
    }
    float3 L=base*ambientRoom+glow+bloom+spill+rim;
    float energy=dot(L,float3(.30,.57,.13));
    // Compress the accent on already-lit bays instead of doubling the candle.
    L+=wallLight*rcp(1+energy*2.84);
    L+=slate*(.077+.092*underground)*(.67+.33*high)*(1-smoothstep(.025,.32,energy));
    float3 luma=dot(L,float3(.2126,.7152,.0722)).xxx;
    return lerp(L,luma,ash*.038);
}
// Paired with YuanBaker.BakePalace. Keep all sampling in the front-side room frame.
float3 YPalaceLightAt(float3 w,float3 n)
{
    float3 radial=w-float3(0,13,-8.5);
    float r=length(radial.xz);
    float3 toSky=float3(-radial.x,11.79-radial.y,-radial.z);
    float3 toward=toSky*rsqrt(max(.0001,dot(toSky,toSky)));
    float3 scale=rcp(float3(16,13,16));
    float3 room=radial+float3(8,.5,8);
    float masonry=smoothstep(6.87,7.35,r)*smoothstep(1.3,1.9,radial.y);
    // Keep all three wall samples on the room side of the cornice.
    // A tangent offset smooths voxel stair-steps around the curved plaster.
    float3 inside=float3(-radial.x,0,-radial.z)/max(.1,r);
    float3 bias=lerp(n*.112,inside*.46+n*.035,masonry);
    float3 uv=(room+bias)*scale;
    float4 cell=SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_LinearClamp,uv,0);
    float4 farField=SAMPLE_TEXTURE3D_LOD(_YPalaceVault,sampler_LinearClamp,(room+.186*n)*scale,0);
    float4 reflected=SAMPLE_TEXTURE3D_LOD(_YPalaceReturn,sampler_LinearClamp,uv,0);
    [branch] if(masonry>.02){
        float3 offset=float3(-inside.z,0,inside.x)*(.178/16.0);
        float4 v=SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_LinearClamp,uv+offset,0)
                +SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_LinearClamp,uv-offset,0);
        float4 b=SAMPLE_TEXTURE3D_LOD(_YPalaceReturn,sampler_LinearClamp,uv+offset,0)
                +SAMPLE_TEXTURE3D_LOD(_YPalaceReturn,sampler_LinearClamp,uv-offset,0);
        cell=lerp(cell,.5*v,.64*masonry);
        reflected=lerp(reflected,.5*b,.64*masonry);
    }
    float openSky=saturate(cell.b*1.2);
    float exposed=saturate((cell.a-.3)*1.62);
    float occlusion=lerp(.27,1,exposed);
    float3 cool=lerp(float3(.089,.102,.161),float3(.036,.05,.095),_YNight);
    float3 shade=cool*occlusion*(.64+.36*farField.a)*(.8+.20*n.y);
    float3 ivory=lerp(float3(1.08,.887,.66),float3(.31,.465,.91),_YNight);
    ivory=lerp(ivory,float3(.53,.68,1.05),_YuanBack*.80);
    float aperture=saturate(dot(n,toward));
    float grazing=aperture*sqrt(aperture);
    float dayGain=lerp(1.15,.37,_YNight);
    float falloff=1-smoothstep(1.42,6.9,r);
    float fromSky=(.82*Ysq(cell.g)+.39*Ysq(farField.g))*(.26+.74*aperture);
    float wash=(.104+.395*falloff)*grazing*openSky;
    float3 skyLight=ivory*dayGain*(fromSky+wash)*occlusion;
    float3 pool=_YAperture.rgb*farField.b*openSky*grazing*lerp(1.01,.52,_YNight);
    float flame=Ysq(farField.r)*.72+Ysq(cell.r)*.86;
    float3 fireLight=_YFire.rgb*flame*occlusion*lerp(.80,.94,_YNight)*(1-.31*masonry);

    // Bounced energy, separate from aperture transmission and the four realtime lights.
    float3 groundRay=-radial+float3(0,.03,0);
    float face=saturate(dot(n,groundRay)*rsqrt(.001+dot(groundRay,groundRay)));
    float upper=smoothstep(3.5,7.8,radial.y);
    float ground=reflected.r*(.13+.87*face)*(.41+.69*upper)*rcp(.81+.013*dot(radial,radial));
    float3 marble=lerp(float3(.93,.75,.59),float3(.31,.395,.71),_YNight);
    marble=lerp(marble,float3(.47,.61,.81),.87*_YuanBack);
    float3 bounce=marble*ground*lerp(1.09,.54,_YNight);
    // The low front of a drape or wood panel can see the lit stone even
    // when the tester blocks its direct view of the glass.
    float low=(1-smoothstep(1.5,3.2,radial.y))*(1-abs(n.y));
    bounce+=marble*reflected.r*face*low*lerp(.127,.21,_YNight);
    bounce+=ivory*Ysq(reflected.g)*lerp(1.54,.69,_YNight);
    bounce+=_YFire.rgb*(Ysq(reflected.b)*1.12+Ysq(reflected.a)*1.3);
    float3 light=shade+skyLight+pool+fireLight+bounce*(.32+.68*occlusion);
    return light*(1-.055*_YGrime)*lerp(1,.865,_YuanBack);
}

float3 YLightAt(float3 w,float3 n,float4 baked,float3 eye,float4 fixture)
{
    float3 result=0;
    [branch] if(_YPalace>.5 && w.y>12.5 && w.z>-16.5 && length(w.xz-float2(0,-8.5))<7.92)
        result=YPalaceLightAt(w,n);
    else
        result=YOriginalLightAt(w,n,baked,eye,fixture);
    return result;
}

void YWeather(float3 p,float3 n,float mode,float moisture,inout float3 c,inout float gloss,inout float cavity)
{
    if (_YGrime<.5 || mode>=18.5 || (mode>8.5&&mode<9.5))return;
    // Two continuous domains, kept independent of the face normal so
    // dampness and dust never jump where a quilt rolls over its piping.
    float2 q=float2(p.x+.67*p.z+.13*p.y,p.y-.36*p.z+.24*p.x);
    float2 grain=float2(p.x-.58*p.z,p.y+.19*p.x+.33*p.z);
    float4 g=YGrain(q*float2(.141,.117)+float2(.02,p.y*.014));
    float4 t=YGrain(grain*float2(.485,.073)+float2(.193,.271));
    bool onDrum=p.y>14.36&&p.y<19.81&&p.z>-16.5&&length(float2(p.x,p.z+8.5))>7.10;
    if(onDrum) {
        // Water enters at the cornice and follows vertically stacked joints.
        // A periodic arc coordinate lets it pass the seam at the south door.
        float arc=atan2(p.x,p.z+8.5)*.159154943;
        float2 drip=float2(arc*17,p.y*.065);
        float2 warp=YGrain(float2(arc*5,p.y*.18)).rg-.5;
        t=YGrain(drip+float2(.114,.21)+warp*.044);
        g=YGrain(float2(arc*4,p.y*.156)+warp*.073);
    }
    float dust=smoothstep(.39,.83,.47*g.r+.36*g.g+.17*g.b);
    float lower=1-smoothstep(.18,1.7,abs(p.y-round(p.y*.2)*5.0));
    float up=saturate(n.y);
    float wall=(1-saturate(abs(n.y)));
    float3 loc=(p+float3(18,12,134))/float3(36,44,136);
    float route=SAMPLE_TEXTURE3D_LOD(_YTraffic,sampler_YTraffic,loc,0).r;
    float worn=smoothstep(.045,.87,route+.105*(t.g-.53))*up;
    float layer=saturate(_YGrime*.25);
    float patch=smoothstep(.49,.77,g.r*.46+g.g*.30+g.b*.25);
    float streak=smoothstep(.5,.77,t.g*.59+t.r*.18+g.g*.27)*wall;
    float amount=0;
    // Each band keeps its footprint at the next stage. No stamps on signage.
    amount+=.39*dust*(.40+.60*up)*(1-.59*worn);
    float rub=saturate(worn*(.39+.61*layer)*(.71+.46*t.b));
    gloss=lerp(gloss,max(gloss,mode>5.5&&mode<6.5?.42:.63),rub);
    c*=1+.18*rub;
    if(_YGrime>=1.5)amount+=.23*patch*(.62+lower*.38)+.13*(1-cavity);
    if(_YGrime>=2.5)amount+=.34*streak+.13*saturate(.5+g.r-up*.59)*patch;
    if(_YGrime>=3.5){
        float salt=Mute01(.025,.18,abs(t.r-.51)+.26*(g.b-.54))*(.4+.6*patch);
        amount+=.19*salt+.13*patch*(1-up*.33);
        c+=float3(.055,.039,.026)*salt*lower;
    }
    if(onDrum) {
        float flow=smoothstep(.48,.72,t.r*.42+t.g*.58);
        float rise=smoothstep(14.56,19.54,p.y+.66*(g.r-.53));
        amount*=.235+.59*flow*(.26+.74*rise);
    }
    float stain=saturate(amount*(1-.41*worn));
    float3 aged=c*lerp(float3(.54,.38,.21),float3(.22,.26,.20),streak);
    int kind=(int)round(mode);
    // The same degree of disrepair is expressed by the actual substrate.
    if(kind==10||kind==11||kind==6){
        float soak=patch*smoothstep(.19,.87,layer);
        stain*=.79+.19*soak;
        aged=c*lerp(float3(.68,.58,.48),float3(.34,.26,.23),soak);
        gloss*=1-.31*layer;
    }else if(kind==4||kind==13){
        float fibre=smoothstep(.60,.78,t.g+.17*g.b);
        aged=c*lerp(float3(.32,.29,.27),float3(.74,.59,.53),fibre);
        gloss*=1-.21*fibre*layer;
    }else if(kind==8||kind==16){
        float alloy=saturate(4.0*(c.r-c.b));
        float oxide=patch*layer*alloy*(kind==16?.28:.75);
        aged=lerp(c*float3(.52,.51,.49),float3(.032,.129,.098),oxide);
        stain*=kind==16?.52:.79;
    }
    float3 substrate=c;
    c=lerp(c,aged,stain);
    c+=float3(.075,.068,.057)*dust*up*(.49+.17*layer)*(1-.78*worn);
    gloss=lerp(gloss,saturate(.145+streak*.43),stain*(1-.62*worn));
    cavity*=1-.19*stain;
    if(moisture>.002) {
        // Tide left in the porous wall under the relief. The front is driven
        // by the same real fixing points in either version of the building.
        float patchiness=.37*(g.r-.5)+.27*(t.g-.5)+.123*(t.b-.5);
        float penumbra=smoothstep(.005,.76,moisture);
        float rise=moisture+.18*layer+patchiness;
        float wet=smoothstep(.27,.9,rise)*penumbra*smoothstep(.28,.79,layer);
        float salt=exp2(-114*Ysq(rise-.52))*penumbra;
        float pores=smoothstep(.32,.67,t.g*.53+g.g*.47);
        float3 wetTint=float3(.46,.305,.32);
        float3 damp=c*wetTint;
        if(p.y>12.5 && p.z>-16.5 && (kind==2 || kind==4 || kind==13)) {
            // Damp and grime occupy some of the same pores on the lower
            // drum. Keep the darker layer there instead of absorbing twice.
            float2 radial=float2(p.x,p.z+8.5);
            float overlap=.50*smoothstep(6.6*6.6,7.0*7.0,dot(radial,radial))*(1-smoothstep(14.2,14.65,p.y));
            damp=lerp(damp,min(c,substrate*wetTint),overlap);
        }
        c=lerp(c,damp,wet*(.54+.42*pores));
        c+=float3(.040,.028,.017)*salt*(.41+.59*pores);
        c+=float3(.014,.009,.004)*penumbra*dust*(1-layer);
        gloss=lerp(gloss,.691+.154*pores,wet);
        cavity*=1-.17*wet;
    }
}
// Exponential air perspective with a light-coloured veil close to the rose.
float3 YAir(float3 rgb,float3 p)
{
    float d=length(GetWorldSpaceViewDir(p));
    float density=_YAirColor.a;
    float factor=min(.55,1-exp2(-density*d*(.37+.018*d)));
    float halo=exp2(-.012*(Ysq(p.y-19.2)+Ysq(p.x)+Ysq(p.z+118.2)));
    float altar=exp2(-.036*Ysq(p.x)-.028*Ysq(p.z+112.25)-.094*Ysq(p.y-10.45));
    float3 veil=_YAirColor.rgb+_YAperture.rgb*halo*.225+(_YFire.rgb*.043+_YAperture.rgb*.027)*altar;
    factor*=1-.25*altar;
    return lerp(rgb,veil,factor);
}
#endif
