#ifndef YUAN_ENVIRONMENT_SURFACE_INCLUDED
#define YUAN_ENVIRONMENT_SURFACE_INCLUDED

// Forward only. Both maps share the same repeat / mip / anisotropic sampler.
// NRA is a linear RGBA texture, never a Unity normal-map import.
TEXTURE2D(_ScanAlbedo); SAMPLER(sampler_ScanAlbedo);
TEXTURE2D(_ScanNRA);
TEXTURE2D(_Fresco); SAMPLER(sampler_Fresco);

struct YScanSample
{
    float3 color;
    float2 slope;
    float2 roughAO;
};

YScanSample YScanPlane(float2 uv, float2 dx, float2 dy, bool turn)
{
    // Oak's long fibres follow U. Turn both the image and its tangent basis
    // on uprights, retaining the original X grain on horizontal boards.
    if (turn)
    {
        uv = float2(uv.y, -uv.x);
        dx = float2(dx.y, -dx.x);
        dy = float2(dy.y, -dy.x);
    }
    YScanSample s;
    s.color = SAMPLE_TEXTURE2D_GRAD(_ScanAlbedo, sampler_ScanAlbedo, uv, dx, dy).rgb;
    float4 nra = SAMPLE_TEXTURE2D_GRAD(_ScanNRA, sampler_ScanAlbedo, uv, dx, dy);
    float2 xy = 2.0 * nra.rg - 1.0;
    if (turn) xy = float2(-xy.y, xy.x);
    // Convert GL tangent normals to slopes before projection. Keep compression
    // errors and eroded cavities near the equator from producing infinite slopes.
    s.slope = xy * rsqrt(max(.16, 1.0 - dot(xy, xy)));
    s.roughAO = nra.ba;
    return s;
}

// R01 only. Stone passes w = positionWS * mirror. Use the actual position
// for the room AND the eye distance, including when viewing the B face.
float YBedroomFinish(float3 positionWS)
{
    float2 radial = positionWS.xz + float2(0, 8.5);
    float3 eye = positionWS - _WorldSpaceCameraPos;
    float wall = (7.8*7.8 - dot(radial, radial)) / (7.8*7.8 - 7.45*7.45);
    float focus = (3.05*3.05 - dot(eye, eye)) / (3.05*3.05 - 1.05*1.05);
    // Keep clear of the well, floor, carpet trims and both bed steps.
    float height = min((positionWS.y - 13.365) / .09, (26.0 - positionWS.y) / .50);
    float fade = smoothstep(0.0, 1.0, min(min(wall, height), focus));
    return fade * saturate(.65 + .35 * (_YQuality - 2.0));
}

// Use the filtered scan itself, before tangent projection and slope limiting.
// roughAO centres are linear channel means in Velvet, Linen and Oak NRA.
// No screen-space noise or second periodic weave over the scanned threads.
void YBedroomFibres(int kind, float fade, float px, float topWeight, float2 roughAO,
                    inout float3 slope, inout float gloss)
{
    UNITY_BRANCH if (kind == 10)
    {
        // A nap lies down together in tufts. Lay it along the hanging folds
        // and slightly across the bolster, with a softer return in the pits.
        float nap = fade * (1.0 - smoothstep(.00065, .00245, px));
        float tuft = clamp(roughAO.y - .892, -.16, .10);
        slope += nap * (1.65 * slope + float3(0, -.52, .19) * tuft);
        gloss += nap * clamp(.32 * (.727 - roughAO.x) + .14 * tuft, -.065, .043);
    }
    else UNITY_BRANCH if (kind == 11)
    {
        // Short flax fibres scatter the light. Preserve both axes of the
        // weave, bringing up the little raised knots rather than the dye.
        float flax = fade * (1.0 - smoothstep(.00036, .00165, px));
        float crest = clamp(roughAO.y - .773, -.22, .22);
        slope *= 1.0 + flax * (.84 + .87 * crest);
        gloss += flax * clamp(.23 * (.718 - roughAO.x) + .12 * crest, -.052, .046);
    }
    else
    {
        // Open pores interrupt the wax. Grain runs along Y on uprights
        // and X on a desk top. Blend the two continuously over carved edges.
        float wood = fade * (1.0 - smoothstep(.00072, .00285, px));
        float pore = saturate((.961 - roughAO.y) * 6.5);
        float3 gain = lerp(float3(1.24,.37,1.52), float3(.37,1.52,1.52), topWeight);
        slope *= 1.0 + wood * gain * (1.0 + .59 * pore);
        gloss += wood * clamp(.68 * (.662 - roughAO.x) - .067 * pore, -.092, .032);
    }
}

// Patchy oxidation between fine burnished strokes. Iron and silver retain
// neutral tarnish. Old copper alloys take a cool tint in the oxide islands.
void YWorkedMetal(float3 p, float3x3 frame, float3 N, bool noble, float bedroom,
                  inout float3 albedo, inout float3 nn, inout float gloss,
                  inout float metal, inout float cavity)
{
    float2 q = float2(p.x + .69*p.z, p.y - .43*p.z + .17*p.x);
    float4 tarnish = YGrain(q * .65) - .5;
    float4 tool = YGrain((q + .003*tarnish.rg) * float2(.68, 5.13)) - .5;
    float px = max(length(ddx(p)), length(ddy(p)));
    float fine = 1.0 - smoothstep(.0011, .0072, px);
    float oxide = smoothstep(.11, .43, tarnish.r + .46*tarnish.g + .31*tarnish.b + .19*tool.r);
    oxide *= noble ? .34 : .93;
    float scratch = smoothstep(.24, .46, tool.g + .31*tool.b) * fine * (1.0-oxide);
    float copper = saturate(4.0*(_A.r-_A.b)) * (noble ? .24 : 1.0);
    float3 scale = lerp(albedo*.53, float3(.038,.111,.085), copper);
    albedo = lerp(albedo, scale, oxide) * (1.0 + .18*scratch + .072*tarnish.g);
    metal *= 1.0 - .73*oxide;
    gloss = saturate(gloss + .14*tarnish.b - .33*oxide + .111*scratch);
    cavity *= 1.0 - .13*oxide;
    float3 along = mul(frame, float3(.17, 1.0, -.43));
    along -= N * dot(N, along);
    // Gilt has no bronze scan in this build. Reuse the two filtered tool
    // fields here, before the zero-scan exit. Break the long highlight with
    // shallow peening and shorter burnisher marks, never additive light.
    UNITY_BRANCH if (bedroom > 0.0)
    {
        float dimple = bedroom * (1.0 - smoothstep(.0015, .0037, px));
        float stroke = bedroom * (1.0 - smoothstep(.00076, .00215, px));
        float3 across = mul(frame, float3(1.0, 0, .69));
        across -= N * dot(N, across);
        nn += across * (.058 * tarnish.b * dimple) + along * (.054 * tool.g * stroke);
        gloss += dimple * (.09 * tarnish.b - .074 * oxide - .58 * max(0.0, gloss - .66))
               - stroke * (.058 * tool.g + .043 * scratch);
    }
    nn = normalize(nn + along * ((.063*tool.g + .035*tool.b)*fine + .044*tarnish.b*oxide));
}

// R01 / Env42. The material instance owns the tag. Coordinates below
// only lay out the brocade on that cloth, in the author's mirrored frame.

float YR01Rub(float2 p, float2 center, float2 invRadius)
{
    float2 q = (p - center) * invRadius;
    float u = saturate(1.0 - dot(q,q));
    return u*u;
}

// X across the weave, Y in leaf repeats, Z width scale, W bound ends.
// Each intersection picks one shuttle. Fold the angle around the well's
// long axis, so neither a seam nor a second metal rim circles the grille.
float4 YR01Loom(float2 p, out float2 along, out float wear)
{
    float x = abs(p.x), s = p.y;
    float side = p.x < 0 ? -1 : 1;
    float2 hub = float2(x, s - 8.50);
    float r = max(.001, length(hub));
    float4 loom;
    UNITY_BRANCH if (s > 11.54 && x < 1.49)
    {
        // The last two shoots curl back together short of the door binding.
        along = float2(0,-1);
        float t = (16.24-s) * (5.0/4.63);
        loom = float4(p.x, t, 1.115, smoothstep(-.005,.045,min(t,5.0-t)));
        wear = .58 * YR01Rub(p, float2(.09,15.33),float2(1.91,.91));
    }
    else UNITY_BRANCH if (s < 6.12)
    {
        along = float2(0,-1);
        float t = (5.524-s) * (4.0/2.524);
        loom = float4(x - 1.624, t, .349, smoothstep(-.025,.05,min(t,4.0-t)));
        wear = .98 * YR01Rub(p,float2(1.495,4.36),float2(2.65,.910))
             + .68 * YR01Rub(p,float2(-1.47,4.53),float2(3.12,1.23));
    }
    else UNITY_BRANCH if (s > 8.62 && x > 1.48 && r > 2.815)
    {
        // Two narrow transverse branches. The upper one reaches the basin
        // and bends south to the lamp. The lower one climbs the cabinet sill.
        bool high = s < 10.235 || p.x > 5.84;
        bool east = p.x > 0;
        float offset, width, t, count;
        if (high)
        {
            float run = x;
            float basin = saturate(1.0-2.3*Ysq(x-4.36));
            offset = s-9.568 + (east ? 0 : .238*basin*basin + .023*smoothstep(5.38,5.87,x));
            width = east ? .421 : .416 + .135*basin;
            along = float2(side,0);
            // The lamp path ends in a quarter turn, with the inside row
            // shortened, not a planar stamp across the elbow.
            if (east && x > 5.66)
            {
                float2 q = float2(x-5.66,10.13-s);
                offset = .562 - length(float2(q.x,max(0.0,q.y)));
                float bend = atan2(q.x,max(0.0,q.y));
                run = 5.66 + .562*bend + max(-q.y,0.0);
                offset -= .063*smoothstep(5.66,6.10,x);
                width = lerp(.421,.291,smoothstep(5.66,5.94,x));
                along = float2(max(0.0,q.y),q.x) / max(.35,.562-offset);
            }
            count = east ? 6.0 : 5.0;
            t = (run-2.675)*(east ? 6.0/4.02 : 5.0/3.264);
        }
        else
        {
            float chair = smoothstep(3.31,4.43,x);
            float lane = 10.905 + (east ? .421*chair : 0);
            offset = s-lane;
            width = east ? .419+.496*smoothstep(3.16,4.81,x)
                         : .246+.196*(1.0-smoothstep(3.42,4.78,x));
            // Splay at the hub. The last repeat follows the angled cupboard.
            float run = x + .69*offset*(1-smoothstep(1.75,2.48,x));
            if (!east) run += .5317*(s-10.90)*smoothstep(4.92,5.74,x);
            count = east ? 5.0 : 7.0;
            t = (run-1.716)*(east ? 5.0/3.78 : 7.0/4.175);
            along = float2(side, east ? 1.7*chair*(1.0-chair) : 0);
        }
        loom = float4(offset, t, width, smoothstep(-.02,.075,min(t,count-t)));
        wear = east ? .94*YR01Rub(p,float2(4.03,11.71),float2(1.91,1.18))
                    + .76*YR01Rub(p,float2(5.78,9.55),float2(1.67,2.70))
                    : .87*YR01Rub(p,float2(-5.18,10.94),float2(1.38,3.42));
    }
    else
    {
        float north = saturate(-hub.y/r);
        float south = saturate(hub.y/r);
        float neck = Ysq(Ysq(north))*north;
        float radius = 2.08 - .20*neck + .20*Ysq(Ysq(south));
        float width = .697 - .32*neck + .146*Ysq(south);
        float t = atan2(x,hub.y) * (8.0/3.14159265);
        loom = float4(r-radius,t,width,1.0-smoothstep(5.98,6.05,t));
        along = float2(side*hub.y*smoothstep(0,.28,x),-x) / r;
        wear = lerp(.42,.78,smoothstep(-.44,.44,p.x)) * saturate(1.0 - 10.0*Ysq(r-2.185));
        wear += .44 * YR01Rub(p,float2(1.54,7.015),float2(2.3,2.1));
    }
    return loom;
}

// Paired split palmettes grow out of the crossing, in the same
// direction as the warp. Keep the two shuttles interlaced in shadow.
float4 YR01Sprig(float4 loom, float px)
{
    float u = loom.x / loom.z;
    float a = frac(loom.y);
    float aa = clamp(px / min(.66,loom.z),.001,.12);
    float phase = sin(3.14159265*loom.y);
    float arch = abs(phase);
    float x = abs(u);
    float low = saturate(-2.8*phase);
    float vine = x - arch*(.425-.155*arch);
    float under = YSBand(vine,.040,aa);
    float crossing = saturate(1.0-5.2*arch)*saturate(.5-241.0*u*phase);
    float thread = YSBand(vine,.009,aa)*(1.0-crossing);
    // Broad split leaves turn off the thin stem. The inner vein is
    // stitched in old gold, the tips dissolve into madder.
    float t = saturate((a-.109)*1.64);
    float leaf = 4.0*t*(1.0-t);
    float edge = x-.133-.409*t-.073*leaf+.081*low*t;
    float width = leaf*(.069+.066*t);
    float blade = saturate(.5+(width-abs(edge))/aa)*smoothstep(.02,.17,leaf);
    float selvage = YSBand(abs(edge)-width,.009,aa)*leaf;
    float split = YSBand(edge+.024*leaf,.009,aa)*leaf;
    float vane = YSBand(edge-.064*leaf,.005,aa)*leaf;
    float pair = x-.27+.165*arch-.065*low;
    float curl = YSBand(pair,.008,aa)*leaf;
    // A long central lancet and two folded wings, separated by ground.
    float q = saturate((a-.19-.104*low)*(1.52+.64*low));
    float petal = 4.0*q*(1-q);
    float bud = x-(.066+.054*q+.054*low)*petal*petal;
    float eye = saturate(.5-bud/aa)*smoothstep(.10,.29,petal);
    float fillet = YSBand(bud,.011,aa)*petal;
    float rush = YSBand(x-.175*arch+.036*petal,.012,aa)*petal;
    float rib = YSBand(x,.008,aa)*petal*petal;
    float dark = .77*under+.38*YSBand(bud,.045,aa)*petal+.37*blade;
    float copper = max(max(thread,.82*selvage),max(split,.78*vane));
    copper = max(copper,max(fillet,.68*curl));
    copper = max(copper,max(.53*rush,.65*rib));
    float reserve = loom.w*(1.0-smoothstep(.57,.681,x));
    return reserve*float4(max(blade,eye),copper,dark,eye);
}

// Keep the plain step field continuous over each bullnose. As the cloth
// descends, accumulated drop is added to radial run. This maps the two
// narrow woven guards onto the returns, never across a tread as a decal.
void YR01Brocade(float3 w, float3 N, float3 mirror, float px, float dye, float2 roughAO,
                  inout float3 albedo, inout float3 nn, inout float gloss, inout float metal)
{
    float2 p = float2(w.x,-w.z);
    float2 along;
    float wear;
    float4 loom = YR01Loom(p,along,wear);
    float2 radial = p-float2(0,4.15);
    float run = length(radial);
    float top = smoothstep(.48,.88,abs(N.y));
    float fold = smoothstep(2.105,2.442,run)*(1.0-smoothstep(2.952,3.174,run))
               * smoothstep(5.30,5.81,p.y)*(1.0-smoothstep(1.843,2.106,abs(p.x)));
    float4 yarn = YR01Sprig(loom,px)*top*(1.0-fold);
    float2 cloth = p;
    float turn = run+13.331-w.y;
    float gutter = 0.0;
    UNITY_BRANCH if (fold > 0)
    {
        float across = abs(turn-2.864)-.255;
        float aa = clamp(1.25*px,.001,.066);
        float cord = YSBand(abs(across)-.041,.0045,aa);
        float peak = abs(frac(p.x*6.28+.5)-.5);
        float chevron = YSBand(abs(across)+.054*peak-.026,.0037,aa);
        cloth.y += fold*(13.331-w.y);
        along = lerp(along,radial/max(.1,run),fold);
        float walked = .94*YR01Rub(float2(p.x-.22-.31*(run-2.40),run),float2(0,2.61),float2(1.70,1.62))
                     + .77*YR01Rub(p,float2(1.49,6.40),float2(2.34,1.53));
        // Tarnish where a foot brushes over the edge. The fold at the
        // back of a tread is darker than the compressed face above it.
        float guard = (1.0-smoothstep(1.25,1.74,abs(p.x))) * fold;
        float shade = 1.0-smoothstep(.007,.076,abs(abs(turn-2.936)-.252));
        gutter = YSBand(across,.057,aa)*guard+1.29*shade*fold;
        yarn.y += max(cord,.69*chevron)*guard*(1.0-.43*walked);
        yarn.x += .29*YSBand(across,.057,aa)*guard;
        wear = lerp(wear,.09+walked,fold);
    }
    // Ground is locally polished where the body turns to the footstool
    // and where the chair meets the habitual reading stance.
    wear += .58*YR01Rub(p,float2(.30,6.19),float2(1.57,2.38));
    float tooth = clamp(.727-roughAO.x+.6*(roughAO.y-.892),-.29,.29);
    float press = saturate(wear*(1.0+.55*dye+.45*tooth))*top;
    float close = (1.0-smoothstep(.0014,.0043,px))*saturate(_YQuality*.5);
    float loss = press*smoothstep(.008,.145,-tooth+.14*dye);
    float3 axis = float3(along.x*mirror.x,0,-along.y);
    float3 view = GetWorldSpaceNormalizeViewDir(w*mirror);
    float brushed = lerp(loom.w*(1.0-smoothstep(.52,.83,abs(loom.x/loom.z))),1.0,fold);
    float nap = dot(axis,view)*(.048-.133*press)*brushed;
    float fine = sin(833.0*cloth.y+232.0*cloth.x+3.9*dye)*close;
    // Tone-on-tone diaper in the ground, derived from the same folded
    // coordinates. Fade the smaller weft before a single pick spans a pixel.
    float2 cell = abs(frac(float2(p.x*5.48,p.y*4.32)+.5)-.5);
    float shape = cell.x+2.0*cell.y*cell.y-.50;
    float trellis = YSBand(abs(shape)-.060,.029,clamp(px*8,.011,.85));
    float ground = (1.0-.78*press)*(.176*trellis-.022)*(1.0-smoothstep(.016,.053,px))*(1.0-.88*fold);
    float weave = clamp(1.0+.78*dye+1.16*tooth+.157*fine,.42,1.52);
    albedo *= 1.0 + ground + nap + .047*fine + .18*yarn.x-.253*yarn.z-.24*gutter;
    albedo *= 1.0 + press*float3(.296,1.32,.712);
    float apron = smoothstep(10.06,11.50,p.y)*(1.0-smoothstep(1.40,2.30,abs(p.x)));
    float strength = (1.0-.42*press-.44*loss)*(1.0-.32*apron);
    float3 fill = lerp(float3(.319,.072,.043),float3(.031,.047,.081),yarn.w);
    albedo = lerp(albedo,fill*weave,.69*yarn.x*strength);
    float spun = yarn.y*strength;
    albedo = lerp(albedo,float3(.512,.288,.105)*weave,.84*spun);
    metal += .21*spun;
    gloss += .117*press+.159*spun+close*(.128*tooth-.094*loss);
    // Env42. Harden only the short turn from tread to riser. Use the
    // developed lengths at the actual fillets, clear of the side binding.
    UNITY_BRANCH if (fold > 0 && turn > 2.47 && turn < 3.26)
    {
        bool upper = turn < 2.86;
        float lip = turn - (upper ? 2.530 : 3.039);
        float heel = turn - (upper ? 2.683 : 3.198);
        float aa = clamp(px,.001,.024);
        float lane = fold * (1.0-smoothstep(1.739,1.841,abs(p.x)));
        float face = lane * smoothstep(-.003-aa,.009+aa,lip) * (1.0-smoothstep(-.037-aa,-.009+aa,heel));
        float packed = saturate(wear*(1.0+.55*dye+.45*tooth));
        float rim = lane * (1.0-smoothstep(.010,.021,abs(lip-.005)));
        float3 corner = lerp(float3(0,1,0),axis,smoothstep(.002-.5*aa,.008+.5*aa,lip));
        nn += .86*rim*(corner-N);
        gloss -= rim*(.081+.037*packed);
        // Redirect the pile down the face. Keep the existing heel shadow.
        float3 down = axis*abs(N.y) - float3(0,abs(dot(N,axis)),0);
        float shift = dot(view,down*(.048-.121*packed)-axis*.048);
        albedo *= 1.0 + face*(shift-.034+.024*packed);
        axis = lerp(axis,down*(1.0-1.92*packed),face);
    }
    // R01. A hand-brushed wool pile lies flat on the stair and at the ewer.
    // Work in the unmirrored cloth frame. The foot of the bed is across
    // the grain. On the west walk the drag curves into the standing turn.
    UNITY_BRANCH if (p.x < 2.0 && p.x > -5.65 && p.y > 5.17 && p.y < 10.28)
    {
        float foot = YR01Rub(float2(p.x+.43*(p.y-6.36),p.y),float2(.12,6.39),float2(1.28,1.08));
        float descent = YR01Rub(p,float2(-1.57,6.32),float2(2.79,.90));
        float2 hub = p-float2(0,8.50);
        float radius = max(.2,length(hub));
        float loop = YR01Rub(float2(radius,p.y),float2(2.21,8.24),float2(2.86,.615))
                   * saturate(-p.x-.36);
        float bend = smoothstep(3.25,4.56,-p.x);
        float crosswise = p.y-9.52+.45*bend;
        float path = YR01Rub(float2(p.x,crosswise),float2(-3.23,0),float2(.694,3.14));
        float2 toe = p-float2(-4.645,9.266);
        float turnIn = toe.y+.675*toe.x-.15*toe.x*toe.x;
        float pivot = YR01Rub(float2(toe.x,turnIn),float2(-.067,.012),float2(1.60,2.60));
        float heel = YR01Rub(p,float2(-4.40,9.039),float2(3.73,3.45));
        float arc = smoothstep(6.94,7.57,p.y);
        float across = smoothstep(2.05,2.69,-p.x)*smoothstep(8.65,9.29,p.y);
        float2 sweep = lerp(float2(-.29,.95),float2(hub.y,-hub.x)/radius,arc);
        sweep = lerp(sweep,float2(-.88,.32-.81*bend),across);
        float turning = saturate(pivot*2.6+heel);
        sweep = lerp(sweep,float2(-.84,.47-.69*toe.x),turning);
        float load = saturate(.77*foot+.90*descent+.69*loop+.86*path+1.24*pivot+.78*heel);
        float fibre = clamp(3.4*dye-4.5*tooth,-1.0,1.0);
        float laid = top*load*clamp(.94+.21*fibre+.41*dye+.35*tooth,.36,1.14);
        float3 stroke = float3(sweep.x*mirror.x,0,-sweep.y);
        float sheen = dot(stroke,view);
        // Broken gold exposes red weft. A compressed patch has a broad
        // directional bloom even when the individual fibres are subpixel.
        float fray = saturate(laid*(.83+.26*fibre+.39*tooth));
        albedo = lerp(albedo,float3(.175,.022,.031)*weave,fray*saturate(2.65*spun+.54*yarn.x));
        albedo *= 1.0+laid*(float3(.31,.81,.46)-.23*sheen+.092*fibre);
        metal *= 1.0-.74*fray;
        gloss += laid*(.137+.044*sheen-.19*spun);
        nn = lerp(nn,N,.57*laid)+stroke*(.109*laid);
        // A narrow dressed arris with a compressed top and a shadow
        // directly beneath the break. No added trim or extra material.
        float edge = turn-(turn<2.86 ? 2.534 : 3.044);
        float hem = fold*(1.0-smoothstep(1.70,1.84,abs(p.x)));
        float a = min(.022,px);
        float ridge = 1.0-smoothstep(.004,.015+a,abs(edge+.015));
        float under = 1.0-smoothstep(.008,.029+a,abs(edge-.023));
        albedo *= 1.0+hem*(ridge*(.24+.14*load)-.24*under);
        gloss += hem*(.058*ridge-.043*under);
    }
    axis -= N*dot(N,axis);
    nn = normalize(nn+axis*brushed*(.034-.104*press+close*(.076*tooth+.026*fine)));
}

// R01 / Env04. A broad directional velvet response follows the tilt of
// the cloth. The only fibre breakup comes from the filtered scan above.
// Paired pieces share pile, never a projected seam or a decorative motif.
void YR01BedPile(float3 w, float3 N, float3 mirror, float px, float dye, float2 roughAO,
                 inout float3 albedo, inout float3 nn, inout float gloss)
{
    float3 eye = _WorldSpaceCameraPos - w*mirror;
    float dist2 = dot(eye, eye);
    float fade = (1.0 - smoothstep(1.96, 13.69, dist2)) * (1.0 - smoothstep(.0026,.008,px));
    UNITY_BRANCH if (fade > 0.0)
    {
        float3 axis;
        float press;
        if (_R01Thread == 2.0)
        {
            // The four gathered falls turn back round the ties. Leave
            // the open valance a continuous field of down-brushed pile.
            axis = float3(0,-1,0);
            press = YR01Rub(float2(abs(w.z+4.15),w.y),float2(1.17,14.49),float2(3.5,3.33));
        }
        else if (_R01Thread == 3.0)
        {
            // Same weft on the roll and throw. The compressed nap follows
            // the bolster belly and the gathered end of the foot cloth.
            axis = float3(.98*mirror.x,0,.20);
            press = .89*YR01Rub(w.xz,float2(-.37,-3.79),float2(2.31,4.17))
                  + .78*YR01Rub(w.xz,float2(.84,-5.03),float2(2.81,3.86));
        }
        else
        {
            // Short pile on the channel back and foot pad. A seated
            // shoulder and a shoe compress different sides of the nap.
            axis = float3(0,-.8,.60);
            press = .61*YR01Rub(w.xy,float2(.33,14.31),float2(2.33,3.11))
                  + .81*YR01Rub(w.xz,float2(.15,-5.84),float2(2.95,4.45));
            fade *= .71;
        }
        axis -= N * dot(N,axis);
        float3 view = eye * rsqrt(max(dist2,1e-6));
        float fine = (1.0 - smoothstep(.00050,.00245,px)) * saturate(.5*_YQuality);
        float broken = clamp(.727-roughAO.x + .53*(roughAO.y-.892),-.23,.23);
        float tuft = fine * (broken + .45*clamp(dye,-.22,.22));
        float sweep = dot(axis,view) * (1.0-1.76*press);
        float grazing = 1.0-saturate(abs(dot(view,N)));
        float lay = .115*sweep + .077*grazing*grazing + .076*press;
        albedo *= 1.0 + fade * (lay + (.48+.26*press)*tuft);
        gloss += fade * (.049*press + .106*tuft - .017*grazing);
        nn = normalize(nn + axis * (fade * (.038-.076*press+.098*tuft)));
    }
}

void YApplyEnvironment(float3 w, float3 N, float3 mirror, float3 obj, float mode,
                       inout float3 albedo, inout float3 nn, inout float gloss,
                       inout float metal, inout float cavity)
{
    int kind = (int)round(mode);
    bool timber = kind == 4 || kind == 13;
    bool alloy = kind == 8 || kind == 16;
    float strength = saturate(_ScanParams.y);
    UNITY_BRANCH if (kind == 9 || (!alloy && strength == 0.0)) return;
    // EnvPalette and legacy LoopBuilder share families, not every finish.
    // Select red velvet, pale linen, dark timber and old gold by linear
    // base colour. Leave mode 6, cords, pearl, brass and bright leaf alone.
    float bedroom = 0.0;
    UNITY_BRANCH if (_YQuality >= 2.0 && w.z > -16.3 && w.y > 13.365)
    {
        UNITY_BRANCH if ((kind == 10 && _A.r > 2.0 * _A.g) || (kind == 11 && _A.r > .45) ||
                         (timber && _A.g < .12) || (kind == 16 && _A.r > .79 && _A.b < .20))
            bedroom = YBedroomFinish(w * mirror);
    }
    float3 p = w;
    float3x3 frame = float3x3(mirror.x,0,0, 0,1,0, 0,0,1);
    UNITY_BRANCH if (timber || alloy)
    {
        // Object-locked grain on the hinged R08 leaves and fittings. Keep the
        // lengths of the three transformed axes, including FBX unit conversion.
        float3x3 axes = transpose((float3x3)GetObjectToWorldMatrix());
        float3 len2 = float3(dot(axes[0],axes[0]), dot(axes[1],axes[1]), dot(axes[2],axes[2]));
        float3 invLen = rsqrt(max(len2, 1e-12));
        frame = transpose(float3x3(axes[0] * invLen.x, axes[1] * invLen.y, axes[2] * invLen.z));
        p = obj * (len2 * invLen) + GetObjectToWorldMatrix()._m03_m13_m23 * mirror;
    }
    UNITY_BRANCH if (alloy)
        YWorkedMetal(p, frame, N, kind == 16, bedroom, albedo, nn, gloss, metal, cavity);
    // R01 wardrobe. The two leaves are fixed open at -33 and +111 degrees
    // on a 62 degree carcass. w already includes the C mirror. Each origin
    // is on the original drop plane, 17.39 mm in front of the shield.
    UNITY_BRANCH if (kind == 16 && abs(w.y-14.302) < .024 && abs(w.x+4.82) < .47)
    {
        bool west = w.x < -4.82;
        float2 d = w.xz - (west ? float2(-5.227179,-11.387622) : float2(-4.409590,-10.415629));
        float2 outward = west ? float2(.484810,-.874620) : float2(.121869,.992546);
        // The free edge is on opposite sides. A curled finger rides up
        // toward it, leaving the high shoulders and recessed rivets dark.
        float across = dot(d,outward.yx * float2(1,-1)) * (west ? -1.0 : 1.0);
        float depth = dot(d,outward);
        float face = saturate(min((depth+.010)*166.667,(.043-depth)*125.0));
        float2 rub = float2((across-.006)*23.0,(w.y-14.292)*30.0);
        float grip = face * Ysq(saturate(1.0-dot(rub,rub)));
        albedo=lerp(albedo,float3(.87,.55,.22),.76*grip);
        gloss=lerp(gloss,.71,grip);
        metal=lerp(metal,.72,.47*grip);
    }
    UNITY_BRANCH if (strength == 0.0) return;
    p *= rcp(max(.04, _ScanParams.x));
    UNITY_BRANCH if ((kind <= 2 || kind == 15) && _YQuality > .5)
    {
        // Bend the tile phase gently over several metres, never the block
        // courses. A continuous field avoids random cell cuts and extra taps
        // on each of the three planes.
        float2 q = float2(p.x + .67*p.z, p.y - .73*p.z);
        float2 cloud = YGrain(q * .032).rg - .5;
        p += float3(.24*cloud.x, .058*cloud.y, -.19*cloud.x + .044*cloud.y);
    }

    // Positive coordinate axes define U and V even on the reverse faces. A
    // constant flat normal maps to exactly zero relief at every blend angle.
    float3 n = mul(N, frame);
    float3 w2 = n*n;
    float3 weight = max(w2*w2*w2 - .0025, 0.0);
    weight *= rcp(max(.001, weight.x + weight.y + weight.z));
    float3 dx = ddx(p), dy = ddy(p);
    float3 color = 0, slope = 0;
    float2 roughAO = 0;
    // Derivatives are computed before any varying branch. Most walls and
    // floors fetch just one pair of maps. No dominant-axis switch on a curve.
    UNITY_BRANCH if (weight.x > 0)
    {
        YScanSample a = YScanPlane(p.zy, dx.zy, dy.zy, timber);
        color += weight.x * a.color;
        roughAO += weight.x * a.roughAO;
        slope.zy += weight.x * a.slope;
    }
    UNITY_BRANCH if (weight.y > 0)
    {
        YScanSample b = YScanPlane(p.xz, dx.xz, dy.xz, false);
        color += weight.y * b.color;
        roughAO += weight.y * b.roughAO;
        slope.xz += weight.y * b.slope;
    }
    UNITY_BRANCH if (weight.z > 0)
    {
        YScanSample c = YScanPlane(p.xy, dx.xy, dy.xy, timber);
        color += weight.z * c.color;
        roughAO += weight.z * c.roughAO;
        slope.xy += weight.z * c.slope;
    }

    // The art-directed tint sets the average value. Compress bright outliers
    // in dark scans and retain local hue variation (especially bronze oxides).
    float3 delta = color / max(.004, _ScanMean.rgb) - 1.0;
    delta /= 1.0 + .32 * abs(delta);
    float value = dot(delta, float3(.2126,.7152,.0722));
    float3 dye = lerp(value.xxx, delta, alloy ? .94 : .72);
    float gilt = kind == 6 ? saturate(metal * 2.0) : 0.0;
    float amount = strength * (1.0 - .73 * gilt);
    albedo *= 1.0 + amount * dye;
    cavity *= lerp(1.0, roughAO.y, .84 * amount);

    // R01. Only the two high Honey scuffs on the fixed open stiles.
    // In the pull frame the Oak plane is 57.5 mm across. As the thin
    // shell sinks into it, lose the pale cast along the existing grain.
    UNITY_BRANCH if (kind == 4 && abs(_A.r-.35) < .002 && abs(w.y-14.328) < .059 && abs(w.x+4.82) < .47)
    {
        bool west = w.x < -4.82;
        float2 d = w.xz - (west ? float2(-5.227179,-11.387622) : float2(-4.409590,-10.415629));
        float2 outward = west ? float2(.484810,-.874620) : float2(.121869,.992546);
        float across = dot(d,outward.yx * float2(1,-1)) * (west ? -1.0 : 1.0);
        float depth = dot(d,outward);
        if (abs(across-.056) < .003 && abs(depth+.041) < .019)
        {
            float reveal = smoothstep(.000025,.00072,across-.0575);
            float warm = reveal * clamp(.79+.34*value,.59,.91);
            albedo *= lerp(float3(.202/.35,.106/.179,1),1.0,warm);
        }
    }
    // Leave the wet surface film, varnish and woven gold legible. The existing
    // weather pass can still settle dirt and burnish the routes afterwards.
    float finish = kind == 7 || kind == 14 || kind == 15 ? saturate((gloss-.34)*2.1) : 0.0;
    float retain = max(.84 * finish, kind == 13 || kind == 16 ? .46 : 0.0);
    gloss = lerp(gloss, 1.0 - roughAO.x, amount * saturate(_ScanParams.w) * (1.0 - retain));

    // Sum gradients on the true tangent plane, not tangent-space RGBs.
    // Sub-pixel relief fades continuously, including along grazing rays.
    float footprint = sqrt(max(dot(dx,dx), dot(dy,dy)));
    float detail = 1.0 - smoothstep(.009, .058, footprint);
    UNITY_BRANCH if (!alloy && bedroom > 0.0)
        YBedroomFibres(kind, bedroom, footprint * max(.04, _ScanParams.x), weight.y, roughAO, slope, gloss);
    slope = mul(frame, slope);
    slope -= N * dot(N, slope);
    slope *= clamp(_ScanParams.z, 0.0, 3.0) * amount * detail * (1.0 - .62 * finish);
    slope *= rsqrt(1.0 + 1.65 * dot(slope,slope));
    nn = normalize(nn + slope);
    // Soften just the narrow highlights where the filtered slopes still vary
    // rapidly within a pixel. Preserve broad, stationary polish.
    float3 sx = ddx(slope), sy = ddy(slope);
    float variance = min(.18, .48 * (dot(sx,sx) + dot(sy,sy)));
    gloss -= variance * smoothstep(.39, .89, gloss);
    // Tags are exact, per-material constants. Other Wine slots, including
    // the crown and the knotted cord, retain their original scan treatment.
    if (_R01Thread == 1.0)
    {
        YR01Brocade(w,N,mirror,footprint * max(.04,_ScanParams.x),value,roughAO,albedo,nn,gloss,metal);
    }
    else if (_R01Thread == 2.0 || _R01Thread == 3.0 || _R01Thread == 4.0)
    {
        YR01BedPile(w,N,mirror,footprint * max(.04,_ScanParams.x),value,roughAO,albedo,nn,gloss);
    }
}

// Fit the whole image inside a uniform reveal. Panel units are measured in
// panel heights so fillets have the same thickness on all four sides.
float2 YFrescoExtent(float2 panel, float aspect)
{
    float2 opening = panel - .046 * min(panel.x, panel.y);
    return float2(aspect, 1.0) * min(opening.x / aspect, opening.y);
}

// A line of small punched eight-point rosettes, only in the wider spandrels.
// Centre the repeat on the panel, fade instead of sparkling when under-resolved.
float YFrescoStars(float2 q, float2 panel, float2 gap, float unit, float aa)
{
    bool sides = gap.x > gap.y;
    float width = max(gap.x, gap.y);
    float2 t = sides ? q.xy : q.yx;
    float2 size = sides ? panel.xy : panel.yx;
    float radius = min(.26 * width, .046 * unit);
    float pitch = size.y / max(3.0, floor(size.y / (.164 * unit) + .5));
    float2 a = abs(float2(abs(t.x) - .5 * (size.x - width), (frac((t.y + .5*size.y) / pitch) - .5) * pitch));
    float hi = max(a.x, a.y), lo = min(a.x, a.y);
    float star = min(hi + 2.2*lo, .707107 * (hi + lo + 2.2*(hi-lo)));
    float mass = saturate(.5 + (.83*radius - star) / (1.8*aa));
    float ring = YSBand(length(a) - radius, .068*radius, aa);
    float fade = smoothstep(.052, .106, width / unit) * smoothstep(1.0, 3.5, radius / aa);
    return (.81 * mass + .58 * ring) * fade;
}

// Crazing is carried by the lime, not the pigment. Sparse, world-varying
// fissures become white chips where the last layer flakes away near the reveal.
float YFineCrack(float2 panelUV,float2 warp,float width)
{
    float2 p=panelUV*float2(18.3,15.4)+.115*warp;
    float2 cell=floor(p),q=frac(p);
    float first=6,second=6;
    [unroll] for(int i=-1;i<=1;i++)[unroll] for(int j=-1;j<=1;j++){
        float2 offset=float2(i,j);
        float2 seed=cell+offset;
        float2 d=offset+.06+.88*float2(HashBay(seed),HashBay(seed+float2(47,3)))-q;
        float t=dot(d,d);
        second=min(second,max(first,t));
        first=min(first,t);
    }
    float fissure=saturate((.017-(second-first))/max(.015,width*14)+.25);
    return fissure*(1-smoothstep(.0012,.007,width));
}

void YApplyFresco(float2 uv, float3 w, inout float3 albedo, inout float gloss, inout float metal)
{
    float2 panel = float2(max(.01, _PanelRatio), 1.0);
    float unit = min(panel.x, panel.y);
    float2 size = YFrescoExtent(panel, max(.001, _FrescoRatio));
    float2 q = (uv - .5) * panel;
    float2 artUV = q / size + .5;  // UV0 bottom left, independent of the world mirror
    float3 paint = SAMPLE_TEXTURE2D_GRAD(_Fresco, sampler_Fresco, saturate(artUV),
                                        ddx(artUV), ddy(artUV)).rgb;
    float2 fw = max(fwidth(q), 1e-6);
    float2 outside = abs(q) - .5 * size;
    float inside = saturate(.5 - outside.x / fw.x) * saturate(.5 - outside.y / fw.y);
    if (_R01Board > 0.5)
    {
        float x = artUV.x, y = 1.0 - artUV.y;
        float row = (_R01Board - 0.5) * 0.25;
        float2 st = (saturate(float2(y,x)) * 2000.0 + 0.5) / 2001.0;
        float2 lr = SAMPLE_TEXTURE2D_LOD(_R01BoardLUT, sampler_R01BoardLUT, float2(st.x,row), 0).rg;
        float2 tb = SAMPLE_TEXTURE2D_LOD(_R01BoardLUT, sampler_R01BoardLUT, float2(st.y,row), 0).ba;
        float4 d = float4(x-lr.x, lr.y-x, y-tb.x, tb.y-y);
        float4 gx = ddx(d), gy = ddy(d);
        float4 px = d * rsqrt(max(gx*gx + gy*gy, 1e-12));
        float sd = min(min(px.x,px.y), min(px.z,px.w));
        inside = min(inside, smoothstep(0.0,1.25,sd));
    }
    float2 rim = .5 * panel - abs(q);
    float aa = max(fw.x, fw.y);
    float inner = max(outside.x, outside.y);
    float outer = min(rim.x, rim.y);
    float gold = YSBand(inner - .0048*unit, .0029*unit, aa)
               + YSBand(inner - .0114*unit, .0012*unit, aa)
               + YSBand(outer - .0055*unit, .0020*unit, aa);
    gold = saturate(gold + YFrescoStars(q, panel, .5*(panel-size), unit, aa));

    // Vary the lime bloom between neighbouring bays without displacing UVs.
    float2 field = q + float2(w.x - .57*w.z, w.y + .29*w.z) * .046;
    float4 lime = YGrain(.71*field) - .5;
    float4 fleck = YGrain(3.12*field) - .5;
    float wear = smoothstep(.19, .53, lime.r + .38*lime.g + .26*fleck.r);
    float chalk = smoothstep(.19, .46, fleck.g + .37*lime.b) * wear;
    float edge = 1.0 - smoothstep(0.0, .049*unit, abs(inner));
    float crack=YFineCrack(field,.29*fleck.gb+lime.rg,aa)*smoothstep(-.17,.28,lime.g+fleck.r*.48);
    float abrasion=smoothstep(.34,.49,lime.r+.45*fleck.g+.14*lime.b);
    float erosion=saturate(.023+.096*wear+(.21+.29*edge)*chalk+
        (.45+.22*wear)*edge*abrasion+.24*crack*edge);
    paint*=1-.31*crack;
    float3 plaster = clamp(_A.rgb, .16, .82);
    float3 blue = float3(.022,.046,.139) * (1.0 + .24*lime.g + .13*fleck.r);
    float3 leaf = float3(.64,.361,.107) * (1.0 + .20*fleck.g - .33*wear);
    float3 band = lerp(blue, leaf, gold);
    // Water gets behind the intonaco along a rib foot. A broken apron of
    // lime crosses the gilt fillet and the painted field in the same mask.
    float tide=1.0-smoothstep(.01,.41,uv.y);
    float limeLoss=smoothstep(.031,.25,.67*lime.r+.44*lime.g+.51*fleck.r+.32*lime.b);
    float chip=(1.0-smoothstep(.002,.041+.061*tide,abs(inner)/unit))*
        saturate(.10*wear+(.119+.55*tide)*limeLoss+.19*crack);
    float trace=(1-smoothstep(.001,.059+.087*tide,outer/unit))*limeLoss;
    // Detached specks stop at the same broken edge on the pigment, gold
    // and lime. The low-frequency runoff is seeded in the bay, never screen space.
    float2 runUV=float2(field.x*1.63, field.y*.42)+lime.rb*.032;
    float4 runoff=YGrain(runUV);
    float seep=smoothstep(.54,.73,.65*runoff.r+.35*runoff.g+.25*fleck.g);
    float spall=(1-smoothstep(.013,.079,tide*.015+abs(inner)/unit))*
                smoothstep(.42,.75,seep+.31*lime.g+.21*fleck.r);
    float age=saturate(chip+trace*(.31+.42*tide)+spall*(.28+.41*tide));
    band*=1-.17*tide*seep-.12*trace;
    float reveal = 1.0 - smoothstep(0.0, .0030*unit + aa, outer);
    band = lerp(band, plaster, saturate(.48*reveal + .21*chalk));

    // Lift the low values of the pigment in linear space, preserving the
    // highlights and composition. No emission or post-light colour overlay.
    if(!R01Interior(w)) paint = lerp(paint, sqrt(saturate(paint)), .31);
    // The final bay has a much darker ground. Recover mid-tone separation
    // on the tempera layer only. The stone, gilt band and ultramarine stay put.
    if (!R01Interior(w) && _PigmentLift>0)
    {
        float y = dot(paint,float3(.2126,.7152,.0722));
        float umber = smoothstep(.004,.105,y)*(1-smoothstep(.25,.72,y));
        float madder = smoothstep(-.015,.18,paint.r-paint.b);
        paint *= 1+_PigmentLift*_YNight*umber*(.34+.43*madder);
    }
    paint = lerp(paint, plaster, erosion);
    float3 tooth = lerp(1.0, clamp(albedo, .52, 1.5), .48);
    tooth*=1-.11*crack+.055*lime.r;
    albedo = _BaseColor.rgb * tooth * lerp(lerp(band, paint, inside),plaster*(.73+.22*lime.g+.21*fleck.r),age);
    float gilding = gold * (1.0 - inside) * (1.0 - .46*wear) * (1-age);
    metal = .36 * gilding;
    gloss = clamp(.64*gloss + .051 - .062*wear + .039*fleck.r, .065, .28) + .18*gilding;
}

float3 YFrescoBounce(float3 irradiance, float2 uv)
{
    // Only scale existing low indirect light. With zero input the result is
    // black. Direct lights, shadows, SSAO and the hand-lamp limit stay in URP.
    float y = dot(irradiance, float3(.2126,.7152,.0722));
    float dim = 1.0 - smoothstep(.034, .25, y);
    float arch=smoothstep(.03,.29,uv.x)*(1-smoothstep(.71,.99,uv.x))*
               smoothstep(.025,.22,uv.y)*(1-smoothstep(.81,.985,uv.y));
    float penumbra=1.0-smoothstep(.055,.47,y);
    return irradiance * ((1.0 + .94 * dim)*(1+.31*arch*penumbra*_YNight));
}

#endif
