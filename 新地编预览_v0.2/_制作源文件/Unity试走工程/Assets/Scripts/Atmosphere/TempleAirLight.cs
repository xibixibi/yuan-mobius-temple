using UnityEngine;

public sealed partial class TempleAir
{
    // 以窗口和落点为固定端点，截面始终沿视线与光路的法向展开。
    // 在光柱内看向端点时逐渐淡去，避免视线转轴处翻折。
    void Shaft(Vector3 source, Vector3 end, float head, float tail, Hue hue, float intensity)
    {
        Vector3 path = end - source;
        Vector3 edge = Vector3.Cross(path.normalized, eye - source);
        float distance = edge.magnitude;
        float amount = intensity * Ease(distance / (tail * .87f + .44f));
        if (amount < .0004f) return;
        edge /= distance;
        for (int j = 0; j <= 8; j++)
        {
            float t = j * .125f;
            float r = Mathf.Lerp(head, tail, t);
            float bloom = Ease(t * 8) * Ease((1 - t) * 4.5f) * (1.22f - .53f * t);
            Vector3 p = source + path * t;
            float energy = amount * bloom * Ease((Vector3.Distance(p, eye) - .3f) * .6f);
            for (int i = 0; i < 7; i++)
            {
                float c = (i - 3) / 3f;
                int k = P(p + edge * (c * r), hue, energy * (1 - c * c) * (1 - c * c));
                if (i > 0 && j > 0) Join(k, 7);
            }
        }
    }

    partial void Sanctuary(bool back)
    {
        // 玫瑰窗半径 4.15 米，窗心离地 13.25 米。十二瓣花格的色光在圣毯上铺开。
        Vector3 rose = V(0, 21.25f, -117.88f);
        Vector3 direction = V(-.036f * side, -1, 1.51f);
        Vector3 target = rose + direction * (rose.y - 8.046f);
        Hue main = back ? Hue.Moon : Hue.Silver;
        Shaft(rose, target, 3.87f, 4.6f, main, .025f);
        Spot(target, East * 3.9f, North * 6.6f, main, .078f, 24);
        for (int i = 0; i < 12; i++)
        {
            float a = (i + .5f) * Tau / 12;
            Vector3 spoke = V(Cos(a) * side, Sin(a), 0);
            Vector3 source = rose + spoke * 2.68f;
            Vector3 end = source + direction * (source.y - 8.046f);
            Hue color = back ? (i % 3 == 0 ? Hue.Iris : Hue.Moon) :
                (i % 3 == 0 ? Hue.Amber : i % 3 == 1 ? Hue.Iris : Hue.Moon);
            float strength = i % 3 == 0 ? .023f : .015f;
            Shaft(source, end, .42f, 1.25f, color, strength);
            if (i % 2 == 0)
                Shaft(source + Up * .34f, end + North * .52f, .13f, .47f, main, .009f);
            Vector3 petal = (end - target) * .36f;
            Vector3 across = V(-spoke.y * side, 0, spoke.x * side * 1.51f) * .59f;
            Spot(end - petal * .3f, petal, across, color, .222f, 12);
            Spot(end + petal * .22f, petal * .26f, across * .6f, main, .11f, 10);
        }

        for (int i = 0; i < 181; i++)
        {
            Vector4 s = seeds[i];
            float phase = s.x * Tau;
            float t = Fract(s.y + time * (.008f + s.w * .013f));
            Vector3 p = rose + V(Cos(phase), Sin(phase), 0) * (3.8f * Mathf.Sqrt(s.z));
            p += direction * (t * (p.y - 8.4f));
            p += V(.28f * Sin(time * .6f + i), .18f * Cos(i * .5f + time * .77f), .14f * Sin(time + phase));
            float light = (.48f + .94f * s.w) * Ease(t * 5) * Ease((1 - t) * 5);
            Mote(p, !back && i % 4 == 0 ? Hue.Dust : main, .024f, light, back ? 1.65f : 1);
        }
        // 高窗的斜光穿过中殿。窗扇在正反面换边，光路也一同翻转。
        for (int n = 0; n < 2; n++)
        {
            Vector3 window = V(5.1f * side, 20.94f, -95.25f - n * 6.5f);
            Vector3 floor = V(-3.48f * side, 8.04f, window.z + 3.04f);
            Hue rim = back ? Hue.Moon : Hue.Dust;
            Shaft(window, floor, 1.16f, 1.96f, rim, .043f);
            Shaft(window + North * .39f, floor + North * .39f, .28f, .43f, main, .029f);
            Shaft(window - North * .33f, floor - North * .33f, .23f, .36f, rim, .031f);
            for (int i = 0; i < 53; i++)
            {
                Vector4 s = seeds[188 + i + n * 53];
                float t = Fract(s.w + time * (.014f + .018f * s.x));
                Vector3 p = Vector3.Lerp(window, floor, t);
                p += V(s.y * 1.78f - .89f + .22f * Sin(time * .6f + i), .18f * Cos(i + time), s.z * 2.05f - 1.025f);
                Mote(p, i % 4 == 0 ? main : rim, .018f, (.35f + 1.12f * s.x) * Ease(t * 4) * Ease((1 - t) * 8),
                     back ? 1.77f : 1.1f);
            }
        }
    }

    partial void Supper(bool back)
    {
        Hue warm = back ? Hue.Moon : Hue.Flame;
        Hue dust = back ? Hue.Silver : Hue.Dust;
        for (int n = 0; n < 4; n++)
        {
            Vector3 flame = V(0, 9.76f, -50.2f - 2.6f * n);
            float fade = Ease((Vector3.Distance(eye, flame) - .32f) * 1.4f);
            float breath = .98f + .046f * Sin(time * 2.4f + n) + .027f * Cos(time * 3.79f - n);
            Spot(flame, right * .62f, up * .46f, warm, .32f * fade * breath, 12);
            Spot(flame + Up * .29f, right * .72f, up * 1.14f, warm, .038f * fade, 12);
            for (int j = 0; j < 29; j++)
            {
                int i = 29 * n + j;
                Vector4 s = seeds[i];
                float t = Fract(s.x + time * (.043f + .055f * s.w));
                float span = .74f + t * 1.8f;
                float x = (s.y - .5f) * span + .14f * Sin(time * .71f + 11 * s.z);
                float z = (s.z - .5f) * span + .13f * Cos(time * .92f - i);
                Vector3 p = flame + V(x, (back ? 1 - t : t) * (1.6f + 1.2f * s.w), z);
                float brightness = (.25f + .96f * s.w) * Ease(t * 6) * Ease((1 - t) * 4);
                Mote(p, dust, .009f + s.y * .01f, brightness, back ? 1.67f : 1.15f);
            }
        }
    }
}
