#ifndef Y_ROOM_SURFACE_INCLUDED
#define Y_ROOM_SURFACE_INCLUDED
// Non-lighting inputs shared by the original building and R01 materials.
TEXTURE2D(_YGrainTex); SAMPLER(sampler_YGrainTex);
float _YQuality, _YuanBack, _YNight, _YGrime;
#ifndef Y_WICK_CLOCK
float _YClock;
#endif
float4 _YFire;
float4 YGrain(float2 uv) {return SAMPLE_TEXTURE2D(_YGrainTex,sampler_YGrainTex,uv);}
float Ysq(float t){return t*t;}

// Light groups are switched by the scene. The same diagnostic numbers hide
// visible emitters and sampled GI during isolated captures without editing assets.
float _R01Official, _R01Diagnostic;
float4 _R01SkyWindow;
bool R01Interior(float3 p)
{
    // Shared FBX materials can also be seen through the open door. Only
    // switch the room shell and its fittings, not the neighbouring passage.
    return _R01Official > .5 && p.y > 12.45 && p.z > -16.5 && abs(p.x) < 8.1;
}

bool R01SourceVisible(float group)
{
    return _R01Diagnostic < .5 || _R01Diagnostic >= 10 ||
           _R01Diagnostic == 4 || _R01Diagnostic == group;
}
#endif
