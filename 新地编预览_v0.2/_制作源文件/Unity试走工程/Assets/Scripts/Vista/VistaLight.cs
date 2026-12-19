using UnityEngine;
using UnityEngine.Rendering;

public sealed partial class EndingVista
{
    readonly Surface candles = new Surface();
    Material lanternMist;
    Color lamplight;
    Texture2D haloTexture;

    void Glow(Surface surface, Vector3 center, float width, float height)
    {
        int i = surface.Add(center - East * width - Up * height, Vector2.zero);
        surface.Add(center + East * width - Up * height, Vector2.right);
        surface.Add(center + East * width + Up * height, Vector2.one);
        surface.Add(center - East * width + Up * height, Vector2.up);
        surface.Ind(i, i + 1, i + 2);
        surface.Ind(i, i + 2, i + 3);
    }

    Material GlowMaterial(Color color)
    {
        if (!haloTexture)
        {
            const int n = 128;
            var pixels = new Color32[n * n];
            for (int i = 0; i < n * n; i++)
            {
                float x = (i % n + .5f) * 2 / n - 1, y = (i / n + .5f) * 2 / n - 1;
                float r = Mathf.Sqrt(x * x + y * y);
                float alpha = Mathf.Pow(Mathf.Clamp01(1 - r), 2.35f);
                pixels[i] = new Color(alpha, alpha, alpha, 1);
            }
            haloTexture = Keep(new Texture2D(n, n, TextureFormat.RGBA32, false, true));
            haloTexture.SetPixels32(pixels);
            haloTexture.Apply(false, true);
        }
        return Additive(Paint(haloTexture, color));
    }

    static Material Additive(Material m)
    {
        m.SetFloat("_Surface", 1);
        m.SetFloat("_Blend", 2);
        m.SetFloat("_SrcBlend", (float)BlendMode.One);
        m.SetFloat("_DstBlend", (float)BlendMode.One);
        m.SetFloat("_ZWrite", 0);
        m.SetOverrideTag("RenderType", "Transparent");
        m.renderQueue = 3010;
        return m;
    }

    void Lamps(Surface windows)
    {
        lamplight = truth ? RGB(0xb15d23) : RGB(0x9d4f16);
        lanternMist = GlowMaterial(lamplight);
        Upload("暖窗", windows, lanternMist, DistanceLayer);
    }

    void Flicker(float time)
    {
        float light = 1 + .036f * Sin(2.61f * time) + .025f * Sin(4.81f * time);
        lanternMist.SetColor("_BaseColor", lamplight * light);
    }
}
