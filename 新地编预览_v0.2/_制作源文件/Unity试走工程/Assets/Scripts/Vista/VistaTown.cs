using UnityEngine;

public sealed partial class EndingVista
{
    // A hill, its stepped curtain wall, and buildings following the fall line toward the bridge.
    static float Hill(float x, float z)
    {
        float dx = (x - 24) * .042f, dz = (z - 68) * .032f;
        return -1.6f + 10.2f * Mathf.Exp(-dx * dx - dz * dz) + Fractal(x * .076f, z * .09f) * 1.2f;
    }

    void Block(Vector3 center, Vector3 halfWidth, Vector3 halfDepth, float height, Hue hue, float v)
    {
        Vector3 up = Up * height, left = center - halfWidth, right = center + halfWidth;
        land.Panel(left - halfDepth, halfWidth * 2, up, hue, v * .62f, v);
        land.Panel(left - halfDepth, halfDepth * 2, up, hue, v * .89f, v * 1.4f);
        land.Panel(right - halfDepth, halfDepth * 2, up, hue, v * .49f, v * .73f);
        land.Panel(left - halfDepth + up, halfWidth * 2, halfDepth * 2, hue, v * 1.22f);
    }

    void Window(Vector3 p, Vector3 dx, float height, float heat, bool arched)
    {
        Vector3 up = Up * height;
        if (heat > 0)
        {
            lit.Panel(p - dx * .5f, dx, up, Hue.Lamp, heat, heat * .72f);
            if (arched) lit.Tri(p + up - dx * .5f, p + up + dx * .5f, p + up * 1.26f, Hue.Lamp, heat);
            float size = (.38f + height * .79f) * (.5f + .66f * heat);
            Glow(candles, p + up * .48f - North * .39f, size, size + height * .52f);
        }
        else land.Panel(p - dx * .5f, dx, up, Hue.Tile, .07f);
    }

    void Cottage(Vector3 center, float scale, float yaw)
    {
        Vector3 x = V(Cos(yaw), 0, Sin(yaw)), z = V(-x.z, 0, x.x);
        float w = R(.72f, 1.3f) * scale, d = R(.69f, 1.12f) * scale;
        int floors = random.Next(1, 4);
        float h = floors * .97f * scale;
        float tile = R(.14f, .53f);
        Block(center - Up, x * w, z * d, h + 1, Hue.Wall, R(.27f, .54f));
        Vector3 eaves = center + Up * h;
        float rise = R(.6f, 1.3f) * scale;
        Vector3 peak = eaves + Up * rise;
        bool along = R() < .55f;
        Vector3 run = along ? z * d : x * w, slope = along ? x * w : z * d;
        for (int side = -1; side <= 1; side += 2)
        {
            var end = eaves + run * side;
            land.Tri(end - slope, end + slope, peak + run * side, Hue.Wall, .28f);
            var edge = eaves + slope * (side * 1.12f) - Up * .04f;
            land.Quad(edge - run * 1.12f, edge + run * 1.12f, peak + run * 1.12f, peak - run * 1.12f,
                      Hue.Tile, tile * (side > 0 ? .62f : 1), tile);
        }
        if (R() > .42f) Block(eaves + x * .43f, x * .09f, z * .09f, rise + .25f, Hue.Stone, .25f);

        int panes = w < 1 ? 2 : 3;
        for (int story = 0; story < floors; story++)
        {
            var row = center + Up * ((story + .32f) * .97f * scale) - z * (d + .018f);
            for (int j = 0; j < panes; j++)
            {
                var p = row + x * (w * ((j + .5f) / panes * 1.72f - .86f));
                float glow = R() > .29f ? R(.23f, .92f) : -1;
                Window(p, x * R(.103f, .164f) * scale, .27f * scale, glow, false);
                if (j == 0 || j == panes - 1)
                    land.Panel(row + x * ((j == 0 ? -.94f : .94f) * w) - z * .006f - Up * (.31f * scale),
                               x * .052f, Up * (.97f * scale), Hue.Timber, .19f);
            }
            if (story > 0) land.Panel(row - x * w - Up * (.25f * scale), x * (w * 2), Up * .052f, Hue.Timber, .24f);
            Window(row + z * d - x * (w + .018f), z * (.15f * scale), .26f * scale, R() > .3f ? R(.37f, 1) : -1, false);
        }
    }

    void Taper(Vector3 center, float r, float radiusTop, float h, Hue hue, float value, int sides = 8)
    {
        for (int i = 0; i < sides; i++)
        {
            float a = (i - .5f) * Tau / sides, b = (i + .5f) * Tau / sides;
            Vector3 p = V(Sin(a), 0, -Cos(a)), q = V(Sin(b), 0, -Cos(b));
            float v = value * (.8f + .47f * Cos((a + b) * .5f + .91f));
            land.Quad(center + p * r, center + q * r, center + q * radiusTop + Up * h, center + p * radiusTop + Up * h,
                      hue, v * .69f, v);
        }
    }

    void Turret(Vector3 p, float radius, float height, float roof, bool shrine)
    {
        Vector3 top = p + Up * height;
        Taper(p - Up * 1.5f, radius * 1.06f, radius, height + 1.5f, Hue.Stone, shrine ? .72f : .52f);
        Taper(top - Up * .26f, radius, radius * 1.2f, .26f, Hue.Gold, .62f);
        Taper(top, radius * 1.17f, radius * 1.17f, .31f, Hue.Stone, .55f);
        Taper(top + Up * .26f, radius * 1.33f, radius * .69f, roof * .28f, Hue.Tile, .73f);
        Taper(top + Up * (.25f + roof * .28f), radius * .70f, .018f, roof * .72f, Hue.Tile, .62f);
        var finial = top + Up * (roof + .25f);
        land.Panel(finial - East * .023f, East * .046f, Up * .46f, Hue.Gold, .82f);
        if (shrine)
        {
            lit.Quad(finial + Up * .24f - East * .09f, finial + Up * .45f, finial + Up * .24f + East * .09f,
                     finial + Up * .11f, Hue.Lamp, .77f);
        }
        int levels = Mathf.Max(1, Mathf.FloorToInt(height / 2.15f));
        for (int k = 0; k < levels; k++)
        {
            float y = height - (k + 1) * height / levels + .36f;
            Taper(p + Up * (y - .17f), radius * 1.09f, radius * 1.04f, .10f, Hue.Stone, .64f);
            for (int j = -2; j <= 1; j++)
            {
                float theta = Tau * j / 8;
                Vector3 normal = V(Sin(theta), 0, -Cos(theta)), across = V(Cos(theta), 0, Sin(theta));
                Vector3 pane = p + Up * y + normal * (radius * .99f);
                float warm = k == 0 || R() < .48f ? R(.5f, 1) : -1;
                Window(pane, across * (radius * .22f), Mathf.Min(1.1f, height / levels * .44f), warm, true);
            }
        }
    }

    void Basilica(float x, float z)
    {
        Vector3 basePoint = V(x, Hill(x, z) - .14f, z);
        Block(basePoint - Up * 1.28f, East * 4.9f, North * 3.2f, 5.66f, Hue.Stone, .60f);
        Block(basePoint + Up * 3.3f, East * 3.86f, North * 2.77f, 2.36f, Hue.Stone, .69f);
        var center = basePoint + Up * 5.6f;
        Taper(center, 3.44f, 3.34f, .64f, Hue.Gold, .49f, 16);
        for (int i = 0; i < 7; i++)
        {
            float a = 1.52f * i / 7, b = 1.52f * (i + 1) / 7;
            Taper(center + Up * (.6f + 2.91f * Sin(a)), 3.54f * Cos(a), 3.54f * Cos(b),
                  2.91f * (Sin(b) - Sin(a)), Hue.Tile, .94f, 16);
        }
        Turret(center + Up * 3.03f, .68f, 1.71f, 3.54f, true);
        for (int j = -4; j <= 4; j++)
        {
            Vector3 p = basePoint + East * (j * .87f) - North * 3.23f;
            Block(p - Up * .74f, East * .085f, North * .19f, 5.25f, Hue.Stone, .79f);
            if (j < 4) Window(p + East * .43f + Up * 1.78f, East * .29f, 1.74f, R(.49f, .89f), true);
        }
        Turret(basePoint + V(-4.64f, -.6f, -2.31f), 1.03f, 8.66f, 4.28f, true);
        Turret(basePoint + V(4.64f, -.6f, -2.31f), 1.03f, 8.66f, 4.28f, true);
        Turret(basePoint + V(-2.84f, -.2f, -3.58f), .51f, 5.7f, 2.65f, true);
        Turret(basePoint + V(2.84f, -.2f, -3.58f), .51f, 5.7f, 2.65f, true);
    }

    void Crossing()
    {
        for (int n = -2; n < 2; n++)
        {
            float cx = -2 + n * 4.52f, z = 31.4f + n * .19f;
            float high = 2.88f + .08f * n;
            for (int j = 0; j < 18; j++)
            {
                float a = Mathf.PI * j / 18, b = Mathf.PI * (j + 1) / 18;
                Vector3 edgeA = V(cx + 1.99f * Cos(a), .17f + 2.06f * Sin(a), z);
                Vector3 edgeB = V(cx + 1.99f * Cos(b), .17f + 2.06f * Sin(b), z);
                Vector3 topA = edgeA, topB = edgeB;
                topA.y = topB.y = high;
                land.Quad(edgeA, edgeB, topB, topA, Hue.Stone, .11f, .33f);
                land.Quad(edgeA, edgeB, edgeB + North * 1.2f, edgeA + North * 1.2f, Hue.Stone, .055f);
                land.Quad(edgeA - North * .016f, edgeB - North * .016f, edgeB - North * .018f + Up * .15f,
                          edgeA - North * .018f + Up * .15f, Hue.Stone, R(.34f, .54f));
            }
            var pier = V(cx - 2.25f, -.3f, z);
            Block(pier, East * .34f, North * .30f, high + .5f, Hue.Stone, .31f);
            Block(pier - North * .07f, East * .48f, North * .41f, .84f, Hue.Stone, .32f);
            Block(pier + Up * 1.08f, East * .39f, North * .38f, .14f, Hue.Stone, .41f);
            Block(V(cx, high - .05f, z), East * 2.38f, North * .19f, .23f, Hue.Stone, .52f);
            Block(V(cx, high + .44f, z), East * 2.38f, North * .08f, .065f, Hue.Stone, .27f);
            for (int bar = 0; bar < 16; bar++)
                Block(V(cx - 2.2f + bar * .28f, high + .15f, z), East * .033f, North * .04f, .32f, Hue.Stone, .21f);
            Vector3 lamp = pier + Up * (high + 1.32f) - North * .27f;
            Block(lamp - Up * .98f, East * .05f, North * .05f, .98f, Hue.Timber, .52f);
            Block(lamp - Up * .025f, East * .14f, North * .14f, .048f, Hue.Gold, .6f);
            Window(lamp, East * .14f, .25f, .98f, true);
            Taper(lamp + Up * .26f, .17f, .02f, .18f, Hue.Tile, .24f);
        }
    }

    void Quay()
    {
        // 压住每段坡地的截面。向堤内伸出的石台承接第一排房屋和桥面。
        for (int i = 0; i < 38; i++)
        {
            float x = -8.5f + i * 1.5f;
            float top = Mathf.Max(.13f, Mathf.Max(Hill(x, 34), Hill(x + 1.5f, 34)) + .08f);
            var p = V(x + .75f, -.41f, 34.6f);
            if (x < 4)
            {
                Block(p, East * .76f, North * .92f, top + .41f, Hue.Valley, .35f);
                continue;
            }
            Block(p, East * .75f, North * 2.1f, top + .41f, Hue.Stone, .27f);
            var lip = p + Up * (.41f + top) - North * 2.1f;
            Block(lip, East * .77f, North * .13f, .12f, Hue.Stone, .49f);
            if (i % 2 == 0)
            {
                Block(p - North * 2.1f, East * .15f, North * .23f, top + .74f, Hue.Stone, .39f);
                Block(lip + Up * .29f, East * .18f, North * .26f, .13f, Hue.Stone, .56f);
            }
        }
        // 桥头小堡。塔和堤岸的根部掩入乱石之中。
        Block(V(6.5f, -.5f, 32.8f), East * 1.97f, North * 1.1f, 3.42f, Hue.Stone, .31f);
        Block(V(6.5f, 2.86f, 32.8f), East * 2, North * 1.16f, .2f, Hue.Stone, .62f);
        Turret(V(5.71f, .1f, 31.7f), 1.1f, 4.65f, 2.24f, false);
        for (int i = 0; i < 96; i++)
        {
            float x = R(-4, 32), z = R(31.65f, 32.9f);
            if (x < 4.6f) z += 2;
            Rock(V(x, -.12f, z), R(.21f, .87f), R(.36f, .88f));
        }
    }

    partial void Town()
    {
        for (int j = 0; j <= 32; j++)
        for (int i = 0; i <= 60; i++)
        {
            float x = -16 + 1.5f * i, z = 34 + j * 1.9f;
            int k = land.Add(V(x, Hill(x, z), z), Ink(Hue.Valley, .16f + Fractal(x * .1f, z * .1f) * .38f));
            if (i > 0 && j > 0) { land.Ind(k - 62, k - 61, k); land.Ind(k - 62, k, k - 1); }
        }
        for (int row = 0; row < 11; row++)
        for (int col = 0; col < 20; col++)
        {
            float x = -5 + col * 2.85f + R(-.82f, .82f), z = 37 + row * 3.32f + R(-1, 1);
            float y = Hill(x, z);
            if (y < .53f || z < 38.4f || (z > 54 && x > 13 && x < 28)) continue;
            Cottage(V(x, y - .24f, z), R(.78f, 1.14f), R(-.44f, .44f));
        }
        Basilica(21.6f, 62);
        for (int i = 0; i < 11; i++)
        {
            float x = i * 4.25f + R(-1, 1) + 2, z = R(44, 58);
            float h = R(3.6f, 7.3f);
            if (x > 13 && x < 28) h = R(3.2f, 4.4f);
            Turret(V(x, Hill(x, z), z), R(.53f, 1.06f), h, R(1.5f, 3.6f), false);
        }
        Crossing();
        Quay();
        // A rocky landing and scattered buildings at the foot of the bridge.
        for (int i = 0; i < 44; i++)
        {
            float x = R(-19, -7.4f), z = R(26, 41);
            float h = Mathf.Clamp01((-x - 6) * .12f);
            Rock(V(x, -.7f, z), R(1.3f, 2.8f), h * 1.78f);
            Fir(V(x, .28f, z), R(2.8f, 8.2f) * h + 1, .65f, false);
        }
        Turret(V(-9.13f, 0, 31.15f), .87f, 4.42f, 2.2f, false);
    }
}
