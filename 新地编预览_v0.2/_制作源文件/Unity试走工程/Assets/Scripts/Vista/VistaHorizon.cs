using UnityEngine;

public sealed partial class EndingVista
{
    static float Noise(float x, float z) => Mathf.PerlinNoise(17.31f + x, 83.23f + z);
    static float Fractal(float x, float y)
    {
        return Noise(x, y) * .50f + Noise(x * 2.1f, y * 2.1f) * .27f +
               Noise(x * 4.3f, y * 4.3f) * .15f + Noise(x * 8.7f, y * 8.7f) * .08f;
    }

    const int SkyWidth = 1856, SkyHeight = 512;
    const float SkySpan = 3.6f, SkyBottom = -.15f, SkyExtent = .995f;
    const float moonX = .037f, moonY = .298f;

    static Color32[] ComputeSky(bool truth)
    {
        // The sky is sampled in ray-slope coordinates. A broad halo and translucent,
        // stretched cloud bands break the edge of the moon without a second light source.
        const int w = SkyWidth, h = SkyHeight;
        const float span = SkySpan, bottom = SkyBottom, height = SkyExtent;
        var pixels = new Color32[w * h];
        Color upper = RGB(0x101d3a), lower = RGB(truth ? 0xd1a58e : 0x97acc8);
        Color middle = RGB(truth ? 0x586b95 : 0x496b99), veil = RGB(0xccdaeb);
        // 低频的云层在半分辨率上生成，月缘和星点保留全部细节。
        const int samples = w / 2 + 1;
        var density = new float[samples * (h / 2 + 1)];
        for (int j = 0; j <= h; j += 2)
        for (int i = 0; i <= w; i += 2)
        {
            float x = span * (i / (float)(w - 1) - .5f), y = bottom + height * j / (h - 1);
            float fold = Noise(x * 2, y * 7) * .042f;
            density[j / 2 * samples + i / 2] = Fractal(2.68f * x, 19 * (y + fold)) + Fractal(6 * x, y * 45) * .25f;
        }
        for (int j = 0; j < h; j++)
        {
            float y = bottom + height * j / (h - 1);
            float vertical = Mathf.Max(0, y);
            Color horizon = Color.Lerp(lower, middle, Ease(vertical * 4.4f));
            horizon = Color.Lerp(horizon, upper, Ease((vertical - .08f) * 1.85f));
            for (int i = 0; i < w; i++)
            {
                float x = span * (i / (float)(w - 1) - .5f);
                float r2 = (x - moonX) * (x - moonX) + (y - moonY) * (y - moonY);
                float haze = .28f / (1 + 55 * r2) + .28f / (1 + 480 * r2);
                Color color = Color.Lerp(horizon, veil, haze);
                int cell = j / 2 * samples + i / 2;
                float u = .5f * (i & 1);
                float cloud = Mathf.LerpUnclamped(
                    Mathf.LerpUnclamped(density[cell], density[cell + 1], u),
                    Mathf.LerpUnclamped(density[cell + samples], density[cell + samples + 1], u),
                    .5f * (j & 1));
                float stratus = Ease((cloud - .58f) * 3.8f) * .5f;
                color = Color.Lerp(color, horizon * .53f, stratus);
                color += veil * (.085f * Ease((cloud - .49f) * 8.4f) * (1 - stratus * 2));
                color += veil * (.148f / (1 + 1200 * r2));
                if (r2 < .00134f)
                {
                    float m = Noise(80 * x, 84 * y);
                    color = Color.Lerp(color, RGB(0xfff4d6) * (1.02f - stratus * .21f - .09f * m), Ease((.00134f - r2) * 11000));
                }
                pixels[j * w + i] = color;
            }
        }
        return pixels;
    }

    void Sky(Color32[] pixels)
    {
        const float span = SkySpan, bottom = SkyBottom, height = SkyExtent, z = 280;
        var map = Keep(new Texture2D(SkyWidth, SkyHeight, TextureFormat.RGBA32, false, false));
        map.SetPixels32(pixels);
        map.wrapMode = TextureWrapMode.Clamp;
        map.Apply(false, true);
        var sky = new Surface();
        sky.Add(V(-span * .5f, bottom, 1) * z, Vector2.zero);
        sky.Add(V(span * .5f, bottom, 1) * z, Vector2.right);
        sky.Add(V(span * .5f, bottom + height, 1) * z, Vector2.one);
        sky.Add(V(-span * .5f, bottom + height, 1) * z, Vector2.up);
        sky.Ind(0, 1, 2);
        sky.Ind(0, 2, 3);
        // 低机位起身时还能看见天顶在脚下的倒影。
        sky.Add(V(-span * .5f, 1.57f, 1) * z, Vector2.up);
        sky.Add(V(span * .5f, 1.57f, 1) * z, Vector2.one);
        sky.Ind(3, 2, 5);
        sky.Ind(3, 5, 4);
        Upload("云隙与月", sky, Paint(map, Color.white), DistanceLayer);
    }

    void Stars()
    {
        for (int i = 0; i < 840; i++)
        {
            float x = R(-1.25f, 1.25f), y = R(.125f, .65f);
            if (Mathf.Abs(x - moonX) < .115f && Mathf.Abs(y - moonY) < .1f) continue;
            float radius = R(.036f, .14f) * (i % 23 == 0 ? 1.6f : 1);
            float energy = R(.03f, .68f);
            Vector3 center = V(x, y, 1) * 265;
            land.Quad(center + Up * radius, center + East * radius, center - Up * radius, center - East * radius, Hue.Silver, energy);
        }
    }

    static float Crest(float angle, int n)
    {
        float high = .16f * Mathf.Exp(-Mathf.Pow((angle + .42f) / .29f, 2)) +
                     .14f * Mathf.Exp(-Mathf.Pow((angle - .78f) / .31f, 2));
        float irregular = Fractal(angle * 6.2f + n * 23, 7.4f * n);
        return (.095f + high + .215f * (irregular - .43f)) * (1 - .14f * n) +
               .026f * Sin(11 * angle + 2.8f * n);
    }

    partial void Mountains()
    {
        for (int n = 0; n < 4; n++)
        {
            float depth = 221 - n * 43;
            Hue color = n == 0 ? Hue.Far : n == 1 ? Hue.Ridge : Hue.Valley;
            for (int j = 0; j <= 10; j++)
            for (int i = 0; i <= 370; i++)
            {
                float t = j / 10f, a = (i - 185) * .0086f;
                float top = Crest(a, n);
                float ridge = Fractal(a * 11 + t * .9f, 26 + n * 7 + t * 1.3f);
                float z = depth + (1 - t) * (ridge - .72f) * 43;
                float val = (.33f + ridge * .45f + (1 - t) * .25f) * (n == 3 ? .57f : 1);
                float altitude = Mathf.Lerp(-.03f, top, t) * depth;
                var p = V(a * depth, altitude, z);
                int k = land.Add(p, Ink(color, val));
                if (j > 0 && i > 0)
                {
                    land.Ind(k - 372, k - 371, k);
                    land.Ind(k - 372, k, k - 1);
                }
            }
            if (n == 3)
            {
                int start = land.points.Count - 371;
                for (int i = 0; i < 370; i++) Fir(land.points[start + i] - Up * .55f, R(.9f, 3.31f), .64f, false);
            }
        }
    }

    // Irregular radial tiers of branches. Close trees use forked drooping boughs.
    void Fir(Vector3 foot, float height, float shade, bool close)
    {
        float width = height * R(.105f, .19f);
        Vector3 spine = Up * height + East * R(-.045f, .045f) * height;
        land.Panel(foot - East * (.05f * width), East * (.10f * width), spine * .91f, Hue.Timber, .16f);
        int count = close ? 58 : 19;
        for (int i = 0; i < count; i++)
        {
            float t = i / (float)count;
            Vector3 center = foot + spine * (.94f - t * .82f);
            float a = i * 2.398f, radius = width * (.1f + t) * R(.7f, 1.22f);
            Vector3 delta = V(Sin(a), -.59f + .24f * t, Cos(a)) * radius;
            Vector3 side = V(delta.z, 0, -delta.x) * (close ? .23f : .32f);
            Vector3 end = center + delta;
            float val = shade * R(.4f, 1.18f);
            land.Tri(center + Up * (.082f * height), end + side, end - side, Hue.Pine, val);
            land.Tri(center + Up * (.082f * height), end, center - Up * (.075f * height), Hue.Pine, val * .8f);
            if (!close) continue;
            for (int k = 0; k < 5; k++)
            {
                var along = center + delta * (.24f + k * .14f);
                var tip = along + delta * .24f + side * (k % 2 == 0 ? 1 : -1) - Up * R(.05f, .3f);
                land.Tri(along + Up * (.057f * height), tip, along - Up * (.013f * height), Hue.Pine, val * R(.75f, 1.5f));
            }
        }
    }
}
