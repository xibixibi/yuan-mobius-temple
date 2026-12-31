#ifndef Y_ROOM_PBR_INCLUDED
#define Y_ROOM_PBR_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
#include "RoomSurface.hlsl"

// Keep Unity's normal lightmap decoding, probe interpolation, direct-light
// loop, shadow attenuation, SSAO and reflection-probe selection together.
// The renderers own the lightmap index/ST and probe anchor, even after a flip.
half4 RoomPBR(float3 p, float4 cs, float3 n, float3 geometricNormal,
              float3 view, float2 lightmapUV, SurfaceData surface)
{
    if (_R01Diagnostic == 1) return half4(0,0,0,1);
#if !defined(_SURFACE_TYPE_TRANSPARENT)
    if (_R01Diagnostic == 12)
    {
        n = geometricNormal;
        surface.albedo = half3(.35,.35,.35);
        surface.occlusion = 1;
        surface.metallic = 0;
        surface.smoothness = .12;
        surface.clearCoatMask = 0;
    }

#endif
    InputData data = (InputData)0;
    data.positionWS = p;
    data.positionCS = cs;
    data.normalWS = NormalizeNormalPerPixel(n);
    data.viewDirectionWS = view;
    data.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(cs);
#if defined(MAIN_LIGHT_CALCULATE_SHADOWS)
    data.shadowCoord = TransformWorldToShadowCoord(p);
#endif
    // No vertex-SH keyword: SampleSHPixel evaluates the interpolated
    // Light Probe at the final shading normal in non-lightmapped variants.
    data.bakedGI = SAMPLE_GI(lightmapUV, half3(0,0,0), data.normalWS);
    data.shadowMask = SAMPLE_SHADOWMASK(lightmapUV);
    if (_R01Diagnostic == 2 || _R01Diagnostic == 5)
    {
        // Isolate only the baked diffuse term. The full probe cubemap can
        // contain other sources, so it is excluded from both diffuse tests.
        BRDFData brdf;
        InitializeBRDFData(surface, brdf);
        return half4(EnvironmentBRDF(brdf, data.bakedGI, half3(0,0,0), 0) * surface.occlusion, surface.alpha);
    }
    if (_R01Diagnostic >= 3 && _R01Diagnostic <= 9)
    {
        // In URP Lit, material occlusion affects indirect diffuse and
        // specular only. Leave realtime direct light and its shadows intact.
        surface.occlusion = 0;
    }
    return UniversalFragmentPBR(data, surface);
}
#endif
