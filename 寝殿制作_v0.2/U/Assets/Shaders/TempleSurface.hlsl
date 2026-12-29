#ifndef YUAN_TEMPLE_SURFACE_INCLUDED
#define YUAN_TEMPLE_SURFACE_INCLUDED

// All distances and relief heights are in metres. YGrain returns four mip-filtered octaves.
float YSBand(float d, float radius, float footprint)
{
    // Box-filter a stripe, including the case where both edges lie in one pixel.
    return saturate(min(2.0 * radius, radius + 0.5 * footprint - abs(d)) / footprint);
}

float YSHash(float2 cell)
{
    float3 f = frac(cell.xyx * float3(.1031, .11369, .13787));
    f += dot(f, f.yzx + 19.19);
    return frac((f.x + f.y) * f.z) - .5;
}

float2 YSPlane(float3 p, float3 an)
{
    return an.y > max(an.x, an.z) ? p.xz : (an.x > an.z ? p.zy : p.xy);
}

float4 YSMineral(float3 p, float3 an, float4 baseNoise)
{
    if (_YQuality < .5) return baseNoise.gbaa;
    p *= .63;
    if (_YQuality < 1.5) return YGrain(YSPlane(p, an)) - .5;
    // Blend across ribs, capitals and curved stone without switching projection mid-face.
    float3 w = an * an;
    w *= w;
    w /= max(w.x + w.y + w.z, .001);
    return YGrain(p.zy + .31) * w.x + YGrain(p.xz) * w.y + YGrain(p.xy - .27) * w.z - .5;
}

// Full circles take a whole number of blocks. Use the designed radius rather than
// the interpolated polygon radius so a wall cannot gain a block between vertices.
float2 YSRoundCourse(float3 p, float block)
{
    float s = -p.z;
    float centerS = s < 25.0 ? 8.5 : (s < 80.0 ? 60.5 : (s < 118.5 ? 105.5 : 124.5));
    float2 q = float2(p.x, centerS - s);
    float r = length(q);
    if (s < 25.0) r = r < 6.9 ? 6.0 : 7.5;
    else if (s < 80.0) r = r < 4.0 ? (p.y < -1.0 ? 2.85 : 2.4) : (r < 9.0 ? 6.6 : 11.0);
    else if (s < 118.5) r = r < 10.0 ? 7.2 : 12.5;
    else r = 5.5;
    float count = max(3.0, floor(6.2831853 * r / block + .5));
    return float2(atan2(q.x, q.y) * .159154943 * count, count);
}

void YSMasonry(float3 p, float3 an, int kind, float course, float block, float jointWidth,
               float px, float4 body, float4 grit, inout float3 albedo,
               inout float smoothness, inout float cavity, inout float height)
{
    // Only a quiet bedding joint on trim. Keep ashlar off caps and moulding profiles.
    float facing = 1.0 - smoothstep(.32, .78, an.y);
    float strength = facing * (kind == 2 ? .38 : 1.0);
    float2 coord = float2(an.x > an.z ? p.z : p.x, p.y);
    bool tunnel = kind == 2 && course < .23 && -p.z > 14.2 && -p.z < 43.4;
    if (tunnel)
    {
        // R14 / R13 barrel vaults. Continue courses over the crown.
        float2 arch = -p.z < 31.6 ? float2(-7.9, 5.2) : float2(-3.2, 2.35);
        coord = float2(p.z, atan2(p.x / 6.0, max(.001, (p.y - arch.x) / arch.y)) * (.5 * (6.0 + arch.y)));
        strength = .84;
    }
    float2 curve = float2(coord.x / block, 0);
    if (kind == 1) curve = YSRoundCourse(p, block);
    float y = (coord.y + .006 * body.b + .002 * grit.g) / course;
    float row = floor(y);
    float x = curve.x + .004 * grit.r / block + frac(.5 * row) + .34 * YSHash(float2(row, 4.7));
    float col = floor(x);
    if (kind == 1) col -= curve.y * floor(col / curve.y);
    float2 edge = (.5 - abs(frac(float2(x, y)) - .5)) * float2(block, course);
    if (kind == 2 && !tunnel) { edge.x = 1.0; col = 0.0; }
    float d = min(edge.x, edge.y);
    float halfGap = jointWidth * clamp(.52 + .22 * grit.r + .23 * grit.g, .32, .79);
    float bevel = min(.022, .065 * course) * (1.0 + .44 * grit.g);
    float seam = YSBand(d, halfGap, px);
    float lip = 1.0 - smoothstep(halfGap * .5, halfGap + bevel, d);
    float lod = 1.0 - smoothstep(.09, .48, px / course);
    float tint = YSHash(float2(col + 2.4, row)) * (1.0 - lip) * lod;
    float rim = 4.0 * lip * (1.0 - lip) * lod;
    albedo *= 1.0 + strength * (float3(.20, .175, .125) * tint + .095 * rim - .32 * seam - .065 * lip * lod);
    cavity *= 1.0 - strength * (.31 * seam + .06 * lip * lod);
    smoothness += strength * (.045 * rim - .105 * seam + .05 * tint);
    height -= strength * (.28 * bevel * lip + .001 * seam) * lod;
}

// Signed cross-track distance, running length. Blend the two tangent frames at
// each mitre over the same quarter-metre neighbourhood used by carpet_run.
void YSBend(inout float2 uv, float2 q, float2 pivot, float2 before, float2 after)
{
    float2 a = normalize(before), b = normalize(after);
    float2 t = b - a, f = q - pivot;
    float nearV = dot(f, a), farV = dot(f, b);
    float du = nearV + farV > 0.0 ? dot(f, float2(t.y, -t.x)) : 0.0;
    if (nearV > 0.0 && farV < 0.0)
    {
        // Round the outside of a turn. The inside follows the intersecting strips.
        float u = dot(f, float2(a.y, -a.x));
        du = sign(u) * length(f) - u;
    }
    float w = saturate(.5 + .5 * (nearV + farV) / (.5 + max(0.0, nearV - farV)));
    uv += float2(du, w * (farV - nearV));
}

// Centre lines from rooms_up, rooms_a and rooms_down. No mesh UV channel required.
float3 YSRunner(float3 p)
{
    float s = -p.z;
    float2 q = float2(p.x, s);
    float2 uv;
    if (s < 25.0) return float3(p.x, 16.0 - s, 1.9);
    if (s < 45.5)
    {
        if (p.y < 5.0) return float3(p.x, 44.1 - s + 3.222 - p.y, 1.5); // R12
        if (s < 36.0)
        {
            uv = q - float2(0, 27.8);
            YSBend(uv, q, float2(0,29.9), float2(0,1), float2(2.2,.45));
            YSBend(uv, q, float2(2.2,30.35), float2(2.2,.45), float2(2.4,.25));
            YSBend(uv, q, float2(4.6,30.6), float2(2.4,.25), float2(.58,.6));
            YSBend(uv, q, float2(5.18,31.2), float2(.58,.6), float2(0,1));
        }
        else
        {
            uv = q - float2(5.18, 40.6);
            uv.y += 16.99304;
            YSBend(uv, q, float2(5.18,40.6), float2(0,1), float2(-.18,1.4));
            YSBend(uv, q, float2(5,42), float2(-.18,1.4), float2(-1.4,1));
            YSBend(uv, q, float2(3.6,43), float2(-1.4,1), float2(-2.4,.7));
            YSBend(uv, q, float2(1.2,43.7), float2(-2.4,.7), float2(-1.1,.7));
            YSBend(uv, q, float2(.1,44.4), float2(-1.1,.7), float2(-.1,.6));
        }
        return float3(uv.x, uv.y + clamp(13.022 - p.y, 0.0, 5.0), 1.7);
    }
    if (s < 62.5)
    {
        if (p.y > 8.5) return float3(p.x, s - 54.1, .5); // table runner
        q.y = 54.1 - abs(s - 54.1);
        uv = q - float2(0, 46);
        YSBend(uv, q, float2(0,46.7), float2(0,1), float2(1,.6));
        YSBend(uv, q, float2(1,47.3), float2(1,.6), float2(1.7,.9));
        YSBend(uv, q, float2(2.7,48.2), float2(1.7,.9), float2(.45,1.6));
        YSBend(uv, q, float2(3.15,49.8), float2(.45,1.6), float2(0,1));
        return float3(uv.x, (uv.y - 9.751806) * (s < 54.1 ? 1.0 : -1.0), 1.6);
    }
    if (s < 78.3) return float3(p.x, s - 63.0, 1.5);
    if (s > 119.0)
    {
        float2 r = float2(p.x, 124.5 - s);
        float a = atan2(r.x, r.y);
        return float3(length(r) - 3.9, (a < -.23 ? a + 6.2831853 : a) * 3.9 + 8.02 - p.y, 1.7);
    }
    if (p.y < 4.0)
    {
        float2 r = float2(p.x, 105.5 - s);
        float radius = length(r);
        if (radius > 4.15) return float3(p.x, s - 93.0, 1.9);
        // 46 complete repeats close the ring around the bell.
        return float3(radius - 3.35, atan2(r.x, r.y) * (46.0 * .46 / 6.2831853), 1.6);
    }
    if (p.x <= 1.45 && s < 112.0)
        return float3(p.x, s - 78.6 + (s > 106.9 ? clamp(p.y - 8.024, 0.0, 1.05) : 0.0), 2.9);
    if (s < 109.0)
    {
        uv = float2(103.2 - s, p.x - 1.3);
        YSBend(uv, q, float2(6,103.2), float2(1,0), float2(1.15,.5));
        YSBend(uv, q, float2(7.15,103.7), float2(1.15,.5), float2(.55,1.2));
        YSBend(uv, q, float2(7.7,104.9), float2(.55,1.2), float2(0,1));
    }
    else
    {
        uv = float2(p.x - 7.7, s - 109.0 + 11.37403);
        YSBend(uv, q, float2(7.7,114.3), float2(0,1), float2(-.6,1.5));
        YSBend(uv, q, float2(7.1,115.8), float2(-.6,1.5), float2(-1.5,.95));
        YSBend(uv, q, float2(5.6,116.75), float2(-1.5,.95), float2(-4,.1));
        YSBend(uv, q, float2(1.6,116.85), float2(-4,.1), float2(-1.2,.45));
        YSBend(uv, q, float2(.4,117.3), float2(-1.2,.45), float2(-.4,.7));
    }
    return float3(uv, 1.4);
}

// A low-contrast damask echo of the banner emblem on the wide R06 runner.
float2 YSSeal(float2 uv, float px)
{
    float2 q = float2(uv.x, (frac(uv.y / 2.76) - .5) * 2.76);
    float r = length(q);
    float k = (q.x * q.x - q.y * q.y) / max(.0001, r * r);
    k = 2.0 * k * k - 1.0;
    float petals = abs(k * (4.0 * k * k - 3.0));
    float braid = YSBand(abs(r - .388) - .023 * petals, .007, px);
    float ring = YSBand(r - .328, .012, px);
    float t = saturate(q.y / .43 + .485);
    float flame = abs(q.x - .043 * t * sin(4.39823 * t)) - .123 * sin(3.141593 * t) * (1.13 - .62 * t);
    float fill = saturate(.5 - flame / px) * saturate(.5 + (.215 - abs(q.y - .00645)) / px);
    float lozenge = YSBand(abs(q.x) + .58 * abs(q.y) - .665, .009, 1.16 * px);
    return float2(.72 * fill + .48 * lozenge + .86 * braid, .33 * ring + .17 * braid);
}

// Woven quatrefoil within a stepped lozenge. Pattern coordinates are in
// metres along the cloth and continue uninterrupted up every tread.
float3 YSDamask(float2 q,float px)
{
    float2 v=q*float2(2.5,2.17);
    float2 a=abs(frac(v+.5)-.5);
    float2 b=.5-a;
    float2 t=dot(a,a)<dot(b,b)?a:b;
    float2 u=float2(max(t.x,t.y),min(t.x,t.y));
    float thread=max(.0004,px*2.4);
    float rosette=length(u-float2(.085,0));
    float inner=YSBand(rosette-.073,.009,thread);
    float outer=YSBand(t.x+t.y-.229,.008,thread);
    float eye=YSBand(length(u)-.032,.014,thread);
    float leaf=1-smoothstep(.075-thread,.075+thread,rosette);
    float cross=YSBand(min(abs(t.x-t.y),abs(u.y))-.018,.006,thread)*
            (1-smoothstep(.045,.134,length(t)));
    float knot=YSBand(length(u-float2(.198,.196))-.05,.01,thread);
    float fade=1-smoothstep(.015,.046,px);
    return float3(inner+.74*outer+.65*knot,leaf,eye+.38*cross)*fade;
}
void YSCarpet(float3 p, float2 fabric, float width, float4 body, float px, float micro, inout float3 albedo,
              inout float smoothness, inout float metallic, inout float height)
{
    float3 run = width < 0 ? float3((fabric.x-.5)*-width,fabric.y,-width) : YSRunner(p);
    float scale = 3.0 / run.z;
    float e = 1.5 - abs(run.x) * scale;
    float v = run.y * (run.z < 1.0 ? 2.0 : 1.0);
    float aa = max(.001, px * scale);
    float4 pile = YGrain(run.xy * float2(1.45, .57)) - .5;

    // kit2.m_carpet: paired rails, opposing 46 cm waves and a pearl at each eye.
    float phase = v / .46;
    float c = abs(e - .23);
    float wave = .062 * abs(sin(6.2831853 * phase));
    float cord = YSBand(c - wave, .016, aa);
    float pearl = YSBand(length(float2(c, (frac(phase * 2.0) - .5) * .23)), .022, aa);
    float rails = YSBand(abs(e - .23) - .135, .014, aa);
    float twist = sin(6.2831853 * (v * 84.0 + e * 14.0)) * micro * (1.0 - smoothstep(.002, .0058, px));
    float trace = YSBand(c - .176, .0045, aa) * (.70 + .24 * twist);
    float gold = max(max(cord, pearl), max(rails, trace));
    float border = 1.0 - smoothstep(.393 - aa, .425 + aa, e);
    // A mitred return at the narrow aisle carpet's exposed end. Follow the
    // nearest selvedge into the corner, turn the rails, then start the braid
    // on the first complete repeat at 23 cm. One gilt palmette in each elbow.
    float edgeGuide=e;
    if(width<0 && width> -2 && run.y<.30){
        float end=run.y*scale;
        edgeGuide=min(e,end);
        float rail=YSBand(abs(edgeGuide-.23)-.135,.014,aa);
        float endFillet=YSBand(abs(edgeGuide-.23)-.176,.0045,aa)*(.72+.14*twist);
        float2 q=float2(e-.229,end-.229);
        float leaf=YSBand(abs(q.x)+abs(q.y)-.105,.013,1.24*aa);
        float bead=YSBand(length(q)-.039,.012,aa);
        float tail=YSBand(q.x,.014,aa)*smoothstep(.071,.102,q.y)*(1-smoothstep(.253,.272,q.y));
        float tie=YSBand(q.y,.012,aa)*smoothstep(.083,.11,q.x);
        float cross=max(max(leaf,bead),max(tail,tie));
        float ribbon=max(cord,pearl)*smoothstep(.216,.234,run.y);
        gold=max(max(rail,endFillet),max(ribbon,cross));
        border=1-smoothstep(.393-aa,.425+aa,edgeGuide);
    }
    // Resolve the thread mass, then the entire border, as each falls below a pixel.
    gold = lerp(gold, border * .315, smoothstep(.042, .22, aa));
    float2 seal = 0;
    if (run.z > 2.5) seal = YSSeal(run.xy, px) * (1.0 - smoothstep(.032, .15, px));
    gold = saturate(gold * (.92 + .09 * twist + .13 * pile.g) + seal.y);
    float3 gilt = lerp(float3(.66,.414,.126), float3(.365,.332,.254), saturate(_YuanBack));
    // Sheared tufts form a broken lozenge at the scale of a shoe. The
    // pattern falls away as a whole before its individual tufts alias.
    float2 cell=abs(frac((run.xy+.002*pile.rg)*float2(6.84,6.10))-.5);
    float diamond=1-smoothstep(.036,.082+aa,abs(cell.x+cell.y-.365));
    float relief=(diamond-.17)*(1-border)*(1-smoothstep(.009,.033,aa));
    float footfall=exp2(-1.37*run.x*run.x)*saturate(.47+body.g+.35*pile.r);
    float nap = .31 * body.r + .24 * pile.r + .16 * pile.g + .26 * pile.a * micro+.103*relief+.074*footfall;
    float3 needle=YSDamask(run.xy+.003*pile.gb,px)*(1-border);
    float damask=.29*needle.x-.22*needle.y+.39*needle.z;
    // Compression, uneven dye uptake and the woven guard at the outer lip.
    float worn=smoothstep(.14,.38,body.g+.47*pile.g)*(.15+.53*footfall);
    float guardBand=YSBand(edgeGuide-.042,.021,aa)+.64*YSBand(edgeGuide-.375,.006,aa);
    gold=saturate(gold*(1-.51*worn)+.23*guardBand);
    albedo *= (1.0 + nap + .24*seal.x - .33*border + damask)*float3(.963,.947,.975);
    albedo *= 1.0+.056*needle.x*float3(.43,1.72,1.23);
    albedo = lerp(albedo,albedo*float3(1.17,1.24,1.31),worn);
    albedo = lerp(albedo, gilt * (1.0 + .24 * pile.g + .14 * twist), gold);
    metallic = lerp(metallic, .49, gold);
    smoothness = lerp(.165 + .08 * pile.r, .56 + .09 * twist, gold);
    height = .0014 * gold + .00073*damask + .00025 * relief + .00082 * pile.g + micro * (.00036 * pile.b + .00016 * pile.a);
}

void YSWater(float3 p, float3 an, float micro, float px, inout float3 albedo,
             inout float smoothness, inout float height)
{
    float2 uv = YSPlane(p, an);
    float t = _YClock;
    float2 flow = an.y > .55 ? float2(.008, .047) : float2(0, .36);
    float4 a = YGrain((uv + flow * t) * float2(.26, .16)) - .5;
    float2 skew = float2(.8 * uv.x - .6 * uv.y, .6 * uv.x + .8 * uv.y);
    float4 b = YGrain(skew * float2(.19, .48) + float2(.012, -.009) * t + .022 * a.rg) - .5;
    float ripple = sin(dot(uv, float2(8.5, 22.0)) + 1.95 * t + 3.0 * a.r);
    float swell = a.r + .62 * b.r + .17 * ripple * (1.0 - smoothstep(.026, .13, px));
    height = .007 * swell + .0018 * a.g + .00085 * b.g + .00034 * b.b * micro;
    albedo *= 1.0 + .13 * swell + .08 * a.g;
    smoothness = clamp(.5 * smoothness + .45 + .037 * b.r, .76, .934);
}

void TempleSurface(float3 p, float3 normalWS, float3 obj, float2 fabric, float mode, float course, float block,
                   float jointWidth, inout float3 albedo, inout float3 nn, inout float smoothness,
                   inout float metallic, inout float cavity)
{
    int kind = (int)round(mode);
    float3 an = abs(normalWS);
    float3 dx = ddx(p), dy = ddy(p);
    float px = max(.0001, sqrt(max(dot(dx, dx), dot(dy, dy))));
    float micro = (1.0 - smoothstep(.0018, .010, px)) * saturate(.25 + .25 * _YQuality);
    float height = 0;

    if (kind == 9)
    {
        YSWater(p, an, micro, px, albedo, smoothness, height);
    }
    else
    {
        // Oblique low frequency colour fields never restart at a course or mesh boundary.
        float2 field = float2(p.x - .51 * p.z + .36 * p.y, p.y + .77 * p.z + .29 * p.x);
        float4 body = YGrain(field * .113) - .5;
        if (kind <= 2 || kind == 5 || kind == 7 || kind == 14 || kind == 15)
        {
            bool floorStone = kind == 5 || kind == 7 || kind == 14;
            float4 grit = YSMineral(p, an, body);
            float vein = (1.0 - smoothstep(.012, .053, abs(body.g + .32 * body.r + .13 * grit.r + .135)))
                         * smoothstep(-.16, .26, body.r) * (1.0 - smoothstep(.007, .035, px));
            float pit = smoothstep(.21, .46, grit.b - .14 * grit.g) * micro;
            float cut = floorStone ? saturate(4.0 * an.y * (1.0 - an.y)) : 0.0;
            float weather = kind == 7 ? .92 : (kind == 15 ? .78 : (kind == 14 ? .59 : 0.0));
            float wet = weather * (.25 + .75 * smoothstep(-.21, .19, body.r - .48 * body.g + .22 * grit.r));
            albedo *= 1.0 + float3(.24,.18,.125) * body.r + .145 * body.g + .115 * grit.r
                      + .085 * grit.g + .12 * grit.a * micro + .092 * vein - .19 * pit + .07 * cut - .18 * wet;
            cavity *= 1.0 - .18 * pit;
            float polish = floorStone ? (kind == 14 ? .24 : .39) : .22;
            smoothness = lerp(.56 * smoothness + .44 * polish + .125 * body.g - .13 * grit.r + .07 * cut,
                              .81 + .075 * grit.r, wet);
            height = (.0038 * body.g + .0019 * body.b + .0014 * grit.g + .00048 * grit.b * micro
                     - .00045 * pit) * (1.0 - .56 * wet) * (kind == 14 ? 1.35 : 1.0);
            if (kind <= 2 && jointWidth > 0.0 && course > .01)
                YSMasonry(p, an, kind, course, max(.05, block), jointWidth, px, body, grit,
                          albedo, smoothness, cavity, height);
        }
        else if (kind == 6)
        {
            YSCarpet(p, fabric, course, body, px, micro, albedo, smoothness, metallic, height);
        }
        else if (kind == 4 || kind == 13)
        {
            // R05 floorboards span X. Use standing grain on doors and panelling.
            float2 st = an.y > .68 ? p.xz : (an.x > an.z ? obj.yz : obj.yx);
            float4 warp = YGrain(st * float2(.09, .26)) - .5;
            st.y += .041 * warp.r + .007 * warp.g;
            float4 fiber = YGrain(st * float2(.092, 1.46)) - .5;
            float latewood = smoothstep(.08, .32, fiber.r + .34 * fiber.g);
            float pore = smoothstep(.19, .45, fiber.b) * micro;
            float varnish = kind == 13 ? 1.0 : 0.0;
            // A hand follows the lip, settles on an arm rest, and polishes
            // only some boards. Give each place its own history of use.
            float touch=0, desktop=0;
            if (p.z < -79 && p.z > -108 && p.y>8.12 && p.y<9.41){
                float place=YGrain(float2(p.x*.56,-p.z*.49)).r-.5;
                float palm=exp2(-86*Ysq(p.y-8.485))+.74*exp2(-54*Ysq(p.y-8.93));
                float routeEnd=exp2(-22*Ysq(abs(p.x)-1.487));
                float palmEnd=routeEnd*exp2(-44*Ysq(p.y-8.73))*(.56+.64*place);
                touch=saturate(palm*(.28+.72*an.y)*saturate(.42+1.42*place+.88*body.g)
                          *smoothstep(-.24,.19,warp.g+.22*place)+palmEnd);
            }
            if(p.z > -16 && p.y > 13.15 && p.y < 16.2){
                float small=exp2(-21*Ysq(p.y-13.83)-1.03*Ysq(p.x-5.23)-1.86*Ysq(p.z+11.16));
                float latch=exp2(-12*Ysq(p.y-14.12)-2.37*Ysq(p.x+5.54)-4.72*Ysq(p.z+11.02));
                desktop=saturate(1.9*small)*an.y;
                touch+=(small+latch)*smoothstep(-.12,.19,fiber.g+.56*body.g+.4*warp.r);
            }
            albedo*=1+float3(.46,.52,.54)*touch;
            float grain = .27 * warp.r + .30 * fiber.g - .265 * (latewood - .21) - .16 * pore;
            albedo *= 1.0 + grain * float3(.86, 1.0, 1.12) * (1.0 - .38 * varnish);
            smoothness = lerp(smoothness, .295 + .285 * varnish, .62) + .14 * warp.g - .06 * latewood + .16*touch;
            smoothness=lerp(smoothness,.297+.115*warp.r+.115*fiber.g+.075*touch-.052*latewood,desktop);
            height = (.00135 * warp.g + .00084 * fiber.r + .00037 * fiber.g - .00018 * pore) * (1.0 - .58 * varnish + .31*desktop);
        }
        else if (kind == 8 || kind == 16)
        {
            float2 st = YSPlane(p, an);
            float4 brush = YGrain(st * float2(.19, 1.8)) - .5;
            float noble = kind == 16 ? 1.0 : 0.0;
            float patina = smoothstep(.06, .37, body.b + .29 * brush.r) * (1.0 - .61 * noble);
            float score = smoothstep(.18, .41, brush.g + .16 * brush.b) * micro;
            albedo *= 1.0 + .13 * body.g + .08 * brush.g - float3(.235,.196,.15) * patina + .11 * score;
            metallic = lerp(metallic, .79 + .125 * noble, .69) - .16 * patina;
            smoothness = lerp(smoothness, .48 + .18 * noble, .64) + .15 * body.b - .21 * patina - .105 * score;
            height = (.00072 * body.b + .00029 * brush.r + .00009 * brush.g - .00012 * score) * (1.0 - .45 * noble);
        }
        else if (kind == 10 || kind == 11)
        {
            float2 st = float2(p.x+.41*p.y-.073*p.z,p.z+.84*p.y+.09*p.x);
            float4 yarn = YGrain(st * float2(1.63, .63)) - .5;
            float coarse = kind == 11 ? 1.0 : 0.0;
            float2 weave = sin(st * (6.2831853 * lerp(302.0, 166.0, coarse)));
            float weft = weave.x * weave.y * (1.0 - smoothstep(.0007, .00165 + .0013 * coarse, px));
            albedo *= 1.0 + .19 * body.g + .17 * yarn.r + .11 * yarn.g + .18 * yarn.a * micro + .105 * weft;
            smoothness = .18 - .085 * coarse + .084 * yarn.r;
            height = (.00074 * yarn.g + .00018 * yarn.b * micro + .000085 * weft) * (1.0 + .54 * coarse);
        }
        else if (kind == 12)
        {
            float4 clay = YGrain(float2(p.x + .63 * p.z, p.y) * float2(.27, 1.24)) - .5;
            float lathe = sin(675.0 * p.y + 2.8 * body.g) * micro;
            albedo *= 1.0 + .195 * body.g + .12 * clay.r + .075 * clay.g + .025 * lathe;
            smoothness = lerp(smoothness, .39, .56) + .135 * body.g + .05 * clay.r;
            height = .0008 * clay.r + .00032 * clay.g + .00008 * lathe;
        }
        else
        {
            // Plain surfaces, including lettering and paper, retain their value contrast.
            albedo *= 1.0 + .035 * body.g + .022 * body.b;
            height = .00024 * body.b;
        }
    }

    // Surface gradient from a single height evaluation. Return the differential
    // basis to world space before combining with the caller's geometric normal.
    float mirrorX = _YuanBack > .5 ? -1.0 : 1.0;
    dx.x *= mirrorX;
    dy.x *= mirrorX;
    float3 a = cross(dy, normalWS), b = cross(normalWS, dx);
    float det = dot(dx, a);
    float3 slope = (ddx(height) * a + ddy(height) * b) * (sign(det) / max(abs(det), 1e-12));
    float fade = (1.0 - smoothstep(.024, .105, px)) * saturate(.48 + .22 * _YQuality);
    nn = normalize(normalWS - slope * (fade * rsqrt(1.0 + 5.0 * dot(slope, slope))));
    smoothness = saturate(smoothness);
    metallic = saturate(metallic);
    cavity = saturate(cavity);
}

#endif
