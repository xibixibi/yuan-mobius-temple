using UnityEngine;

public sealed partial class TempleAir
{
    // 子环沿可通行的中道保留两圈不闭合的余光。两侧渐隐，中心和光印始终留白。
    // 轮廓以场景为参照，角色可以穿行其中，也可以绕到侧面看见不同深度。
    partial void Echo(int room, float amplitude, int patina)
    {
        Vector3 a, b;
        float width;
        switch (room)
        {
            case 1: a = V(0, 12.47f, -19); b = V(0, 12.47f, -25); width = 1.56f; break;
            case 2: a = V(5.2f * side, 13, -31.6f); b = V(5.2f * side, 8, -41); width = 1.46f; break;
            case 3: a = V(3.1f * side, 8, -50); b = V(3.1f * side, 8, -57.4f); width = 1.32f; break;
            case 5: a = V(0, 8, -82); b = V(0, 8, -98); width = 1.78f; break;
            case 10: a = V(11.3f * side, 0, -69.5f); b = V(11.3f * side, 0, -75.4f); width = 1.35f; break;
            case 11: a = V(0, 0, -32.8f); b = V(0, 0, -38.4f); width = 1.43f; break;
            default: return;
        }
        for (int n = 0; n < 2; n++)
        {
            Vector3 center = Vector3.Lerp(a, b, n == 0 ? .26f : .74f) + Up * 1.18f;
            float focus = Ease((Mathf.Abs(eye.z - center.z) - .36f) * 1.1f);
            if (focus <= 0) continue;
            for (int arc = 0; arc < 3; arc++)
            {
                float pulse = time * .63f + n * 2.4f + patina * .9f - arc * .32f;
                float lean = amplitude * .28f * Sin(pulse) * side;
                float value = (.74f + .25f * Sin(pulse * 1.7f)) * (.13f + amplitude * .18f) * focus / (1 + arc);
                for (int i = 0; i <= 54; i++)
                {
                    float t = i / 54f;
                    float a0 = Mathf.Lerp(-.71f, Mathf.PI + .71f, t);
                    Vector3 dir = V(Cos(a0), Sin(a0), 0);
                    Vector3 p = center + dir * (width + .07f * arc) + V(0, .2f * dir.y, lean * dir.x + arc * .156f);
                    float light = value * Ease(t * 6) * Ease((1 - t) * 6) * (.67f + .32f * Sin(a0 * 3 - pulse));
                    for (int j = -2; j <= 2; j++)
                    {
                        float delta = j == 0 ? 0 : Mathf.Sign(j) * (Mathf.Abs(j) == 1 ? .018f : .13f);
                        float luma = j == 0 ? light : Mathf.Abs(j) == 1 ? light * .18f : 0;
                        int k = P(p + dir * delta, arc == 2 ? Hue.Iris : Hue.Echo, luma);
                        if (i > 0 && j > -2) Join(k, 5);
                    }
                }
                if (arc != 0) continue;
                int start = count - 55 * 5;
                for (int i = 3; i < 54; i += 3)
                {
                    var s = seeds[n * 63 + i];
                    Vector3 p = points[start + i * 5 + 2].position;
                    Mote(p + East * (.29f * (s.x - .5f)) + North * (.46f * Sin(pulse + s.z * Tau)),
                         Hue.Silver, .017f, value * 2.1f);
                }
            }
        }
    }
}
