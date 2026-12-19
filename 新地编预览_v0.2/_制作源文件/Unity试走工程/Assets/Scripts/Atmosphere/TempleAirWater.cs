using UnityEngine;

public sealed partial class TempleAir
{
    void Drop(Vector3 impact, float period, float offset, float height, float phase)
    {
        float t = Mathf.Repeat(time + offset, period);
        float duration = Mathf.Sqrt(height * .204f);
        if (t < duration)
        {
            float y = height - 4.90f * t * t;
            Mote(impact + Up * y, Hue.Silver, .011f, .59f, 1.5f + t * 2.1f);
            return;
        }
        t -= duration;
        for (int line = 0; line < 2; line++)
        {
            float age = t - line * .21f;
            if (age <= 0 || age >= 1.78f) continue;
            float fade = Ease(age * 6) * Ease((1.78f - age) * .74f);
            float r = .054f + age * .51f;
            for (int i = 0; i <= 32; i++)
            {
                float a = Tau * i / 32;
                Vector3 ray = V(Cos(a), 0, Sin(a));
                float reflection = .53f + .44f * Cos(2 * a + phase) + .085f * Sin(7 * a + time);
                float value = reflection * fade * (line > 0 ? .22f : .46f);
                float d = r * (1 + .037f * Sin(5 * a + time + phase));
                Vector3 crest = impact + ray * d;
                for (int j = -1; j <= 1; j++)
                {
                    int k = P(crest + ray * (j * .024f), Hue.Silver, j == 0 ? value : 0);
                    if (i > 0 && j > -1) Join(k, 3);
                }
            }
        }
    }

    partial void Canal(bool back)
    {
        Vector3 aperture = V(0, -1.75f, -8.5f);
        Vector3 island = V(0, -8.85f, -8.5f);
        Shaft(aperture, island, 1.09f, 1.81f, Hue.Moon, .108f);
        Shaft(aperture + East * .37f, island + East * .63f, .24f, .51f, Hue.Silver, .039f);
        Shaft(aperture - East * .27f, island - East * .39f, .15f, .3f, Hue.Moon, .064f);
        for (int i = 0; i < 62; i++)
        {
            var s = seeds[i];
            float t = Fract(s.y + time * (.029f + .028f * s.w));
            float a = s.z * Tau + .29f * Sin(time * .67f + i);
            Vector3 p = aperture + V(Cos(a) * s.x, -6.72f * t, Sin(a) * s.x);
            Mote(p, Hue.Silver, .014f, (.21f + .55f * s.w) * Ease(t * 4) * Ease((1 - t) * 5), 1.42f);
        }
        // 水面 -9.45 米。井心是实心石岛，水珠落在桥外的水带上。
        for (int i = 0; i < 15; i++)
        {
            var s = seeds[i + 65];
            float x = (i % 2 == 0 ? 1 : -1) * side;
            Vector3 impact = i < 9 ? V(x * (.17f + s.x * .9f), -9.429f, -16.95f - 1.49f * i) :
                V(x * (2.95f + .96f * s.x), -9.429f, -7.2f - s.y * 4.52f);
            Drop(impact, 3.34f + s.w * 2.29f, i * 1.37f + s.y * .72f, i < 9 ? 5.54f : 4.8f, s.z * Tau);
            Vector3 p = impact + V(.36f * Sin(s.z * 6 + time * .18f), .38f + s.w * .27f, s.w * .43f);
            Spot(p, right * (1.38f + s.y), Up * (.52f + .31f * s.z), back ? Hue.Moon : Hue.Sea,
                 (.012f + .006f * Sin(i + time * .56f)) * Ease((Vector3.Distance(p, eye) - 1) / 2), 13);
        }
    }
}
