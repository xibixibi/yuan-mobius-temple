#ifndef R01_HEARTH_SURFACE
#define R01_HEARTH_SURFACE
// fireclay.py develops every fired brick in its own plane. The U offset
// carries a stable firing batch, including both through-bricks at a corner.
void HearthClay(float3 p,float4 grain,float4 relief,float2 uv,
                inout float3 color,inout float patina)
{
    float mortar=step(uv.x,-4.);
    float key=frac(floor(uv.x*.25)*.618034+.213);
    float side=smoothstep(.733,.760,abs(p.x));
    float2 plane=float2(lerp(p.x,p.z-.62,side),p.y);
    float4 scale=YGrain(plane*float2(.171,.123)+float2(.277,.13));
    float4 grit=YGrain(plane*float2(1.23,.921)+.37);
    float fleck=.16*(scale.g-.5)+.081*(grit.r-.5)+.049*(relief.b-.5);
    float age=lerp(.68,1.17,key);
    float3 fired=lerp(float3(.75,.83,.98),float3(1.16,.88,.72),key);
    color*=age*fired*(.70+.59*relief.b);
    float3 lime=float3(.203,.173,.142)*(.72+.49*relief.b+.16*(grit.r-.5));
    color=lerp(color,lime,mortar);

    // Heat bleaches masonry around the log bed. Carbon streams separate
    // above the andirons, then converge at the throat and follow the soffit.
    float rise=smoothstep(.38,1.67,p.y);
    float draft=p.x+.91*fleck+.048*rise;
    float track=1.-smoothstep(.063,.259+.281*rise,abs(abs(draft)-lerp(.23,.039,rise)));
    float corner=smoothstep(.48,.615,p.z)*smoothstep(.55,.76,abs(p.x));
    float plume=lerp(track,.15+.39*smoothstep(.20,.63,p.z),side);
    float heat=(1.-smoothstep(.32,.91,length(float2(draft,(p.y-.48)*1.04))+fleck))*(1.-mortar);
    float dust=1.-smoothstep(.221,.353,p.y+fleck*.61);
    float soot=smoothstep(.57,1.64,p.y+.52*plume+fleck*1.73);
    soot*=.53+.47*max(plume,smoothstep(1.24,1.72,p.y));
    soot=saturate(soot+corner*(.13+.16*rise)+mortar*.046);
    float3 carbon=float3(.023,.021,.019)*(.52+.61*relief.b+.46*scale.r+.39*fleck);
    color=lerp(color,color*float3(.98,1.25,1.47)+float3(.023,.026,.028),heat);
    color=lerp(color,carbon,soot);
    color=lerp(color,float3(.144,.129,.113),saturate(dust*(.45+.56*grain.r)+mortar*.05));
    patina+=.24*(relief.a-.49)-.043*soot-.042*mortar;
}

// Dedicated stamp on the four kinds of hearth iron. Other ironwork uses
// the ordinary palace finish. Abrasion follows the cutting edge or jaw,
// finger polish follows the grip, and the throat of the hook stays bright.
void HearthIron(float3 p,float2 uv,inout float3 color,inout float patina,inout float metal)
{
    if(uv.x<63.)return;
    float stamp=floor(uv.x+.5);
    float shovel=1.-step(.5,abs(stamp-64.));
    float tongs=1.-step(.5,abs(stamp-65.));
    float poker=1.-step(.5,abs(stamp-66.));
    float rack=1.-step(.5,abs(stamp-67.));
    float h=p.y+.704*poker;
    float2 iron=p.xy+p.zz*float2(.56,.32);
    float4 hammer=YGrain(iron*float2(4.3,2.4)+.17);
    float4 scuff=YGrain(iron*float2(3.2,4.84)-.13);
    float grain=(hammer.r-.5)*.77+(scuff.g-.5)*.45;
    float handle=1.-smoothstep(.038,.104,abs(h-(.536-.02*tongs+.021*poker)));
    float eye=1.-smoothstep(.001,.011,abs(h-(.692-.042*tongs+.079*poker)));
    float hook=rack*(1.-smoothstep(.001,.014,length(p.yz-float2(.067,-.041))));
    float hinge=tongs*(1.-smoothstep(.008,.017,length(p.xy-float2(-.007,.356))));
    float held=saturate(.85*handle+.72*eye+.61*hinge+.76*hook);
    float rake=shovel*(.012*pow(saturate(abs(p.x)/.086),4.));
    float edge=h-rake+.0044*grain;
    float hot=(1.-rack)*(1.-smoothstep(.012,.181+.058*shovel,edge+.095*grain));
    float scale=hot*(.72+.38*grain);
    float ash=hot*shovel*smoothstep(.43,.76,.67*hammer.g+.33*scuff.g+.105*abs(p.x)/.081);
    float rubbed=(1.-smoothstep(.0011,.008,edge))*(1.-rack);
    rubbed=max(rubbed,tongs*(1.-smoothstep(.006,.027,edge)));
    float streak=smoothstep(.71,.96,scuff.g);
    rubbed=saturate(rubbed+.12*hot*streak+.13*held*streak);
    // The fine hammer relief comes from the existing PlanishCut texture.
    float steel=.84+.49*grain;
    color=lerp(color,float3(.096,.104,.115)*steel,.72);
    color=lerp(color,float3(.168,.155,.134)*steel,held);
    color=lerp(color,float3(.074,.053,.047),saturate((.24-grain)*.85)*(1.-held));
    color=lerp(color,float3(.036,.038,.047)*steel,scale);
    color=lerp(color,float3(.014,.013,.012),hot*smoothstep(.055,.71,hammer.r));
    color=lerp(color,float3(.082,.075,.069),ash*.46);
    color=lerp(color,float3(.184,.175,.168)*steel,rubbed*.83);
    patina+=.14*held+.107*rubbed-.142*scale-.18*ash+.073*grain;
    metal=saturate(metal+.19*held-.48*scale-.31*ash+.32*rubbed);
}

// hearthfit.bark packs three 448px split faces, a 384px hearth bed and
// a 320px end-grain row. Use the object pivot so even the two contact
// lines of the upper billet stay on the same UV island as the rest of it.
float2 HearthBarkUV(float3 w,float2 uv)
{
    float3 pivot=TransformObjectToWorld(float3(0,0,0));
    if(pivot.y<13.35){
        float2 bed=float2(-w.z-7.965,w.x-6.655);
        float2 st=saturate(.5+bed*float2(.83,2.42));
        return float2(st.x,(1352.+368.*st.y)/2048.);
    }
    float logIndex=pivot.y>13.45?2.:step(6.655,abs(pivot.x));
    if(uv.y>.66){
        float u=(uv.x-.5)*1.95+.5;
        float v=.213+2.47*(uv.y-.72);
        return float2((logIndex+u)/3.,(1728.+320.*v)/2048.);
    }
    float arc=(uv.y-.05)/.55;
    return float2(uv.x,(logIndex*448.+18.+412.*arc)/2048.);
}

// Colour comes from the low temperature wood and ash. Only deep fractures
// carry incandescent energy. Their albedo alpha stores the hot aperture.
float3 HearthCoal(float3 w,float core)
{
    float3 d=w-float3(6.655,13.268,-7.965);
    float2 st=float2(d.z-.26*d.x,d.y+.84*d.x);
    float4 draft=YGrain(st*float2(.65,.40)+_YClock*float2(.017,-.052));
    float heart=1.-smoothstep(.153,.453,abs(d.z)+.24*abs(d.x));
    float air=saturate(.18+.72*draft.r+.28*draft.g);
    float bed=1.-smoothstep(.043,.107,d.y);
    float glow=saturate(core*(.34+.77*heart)*(.54+.76*air+.16*bed));
    float3 ember=lerp(float3(.49,.018,.002),float3(2.72,.26,.012),smoothstep(.045,.69,glow));
    ember=lerp(ember,float3(4.7,1.32,.128),smoothstep(.62,.99,glow));
    return glow*lerp(ember,float3(.17,.36,.87)*(.47+.8*glow),_YuanBack);
}
#endif
