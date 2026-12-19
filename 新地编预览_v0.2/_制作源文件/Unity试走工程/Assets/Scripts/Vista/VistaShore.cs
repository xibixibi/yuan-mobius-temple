using UnityEngine;

public sealed partial class EndingVista
{
    static float Bank(float z, int side)
    {
        float center = .09f * z + (.27f + .074f * z) * Sin(z * .42f);
        return center + side * (.98f + .215f * z + .009f * z * z + .35f * Noise(.42f * z, side));
    }

    static float Ground(float outside, float z, int side)
    {
        float rough = Fractal(outside * .37f + side * 14, z * .41f);
        return -.115f + .37f * Ease(outside * 1.8f) + outside * (.23f + .36f * rough) + (rough - .48f) * .69f;
    }

    void Rock(Vector3 center, float r, float thickness)
    {
        const int n = 8;
        float skew = R(0, Tau), longAxis = R(1.02f, 1.65f), albedo = R(.41f, .83f);
        var a = new Vector3[n];
        var b = new Vector3[n];
        for (int i = 0; i < n; i++)
        {
            float theta = Tau * i / n + skew;
            var delta = V(Sin(theta) * longAxis, 0, Cos(theta)) * (r * R(.8f, 1.14f));
            a[i] = center + delta - Up * (r * thickness * .65f);
            b[i] = center + delta * R(.47f, .86f) + Up * (r * thickness * R(.36f, .95f));
        }
        var peak = center + V(-.21f, thickness * 1.05f, .11f) * r;
        for (int i = 0; i < n; i++)
        {
            int j = (i + 1) % n;
            float v = R(.14f, .45f) * albedo;
            land.Quad(a[i], a[j], b[j], b[i], Hue.Rock, .03f, v);
            land.Tri(peak, b[i], b[j], Hue.Rock, albedo * R(.36f, .87f));
        }
    }

    void Grass(Vector3 p, float size)
    {
        for (int b = 0; b < 9; b++)
        {
            var offset = V(R(-.38f, .38f), 0, R(-.25f, .25f)) * size;
            float height = size * R(.52f, 1);
            var tip = p + 1.95f * offset + V(R(-.12f, .12f), 1, 0) * height;
            var bend = p + 1.17f * offset + Up * (height * .61f);
            var w = East * (.019f * size);
            float shade = R(.31f, .92f);
            land.Quad(p + offset - w, p + offset + w, bend + w, bend - w, Hue.Leaf, .12f, shade);
            land.Tri(bend - w, bend + w, tip, Hue.Leaf, shade);
            if (b == 1)
            {
                land.Tri(tip, tip + Up * (.31f * size), tip + V(.04f, .19f, 0) * size, Hue.Rush, R(.4f, .95f));
            }
        }
    }

    partial void Banks()
    {
        for (int side = -1; side <= 1; side += 2)
        {
            for (int i = -7; i < 178; i++)
            for (int j = 0; j < 34; j++)
            {
                float z = .15f + .096f * i + .00096f * i * i;
                float d = j * .09f + .029f * j * j, x = Bank(z, side) + side * d;
                float y = Ground(d, z, side);
                float v = (.06f + Fractal(z * .85f, x * .68f) * .59f) * (d < .45f ? 1 : .57f);
                int k = land.Add(V(x, y, z), Ink(Hue.Mud, v));
                if (i > -7 && j > 0)
                {
                    land.Ind(k - 35, k - 34, k);
                    land.Ind(k - 35, k, k - 1);
                }
            }
            for (int i = 0; i < 325; i++)
            {
                float z = R(1, 42), d = R(.9f, 12f);
                float x = Bank(z, side) + side * d;
                if (side > 0 && x / z < .65f) continue;
                if (Mathf.Abs(x / z) > 1.36f) continue;
                Fir(V(x, Ground(d, z, side) - .27f, z), R(1.7f, 5.8f), R(.48f, .94f), z < 11);
            }
            for (int i = 0; i < 340; i++)
            {
                float z = R(.87f, 26), d = R(-.4f, 2);
                float r = R(.04f, .42f);
                Rock(V(Bank(z, side) + side * d, Ground(d, z, side) - .08f, z), r, R(.38f, 1));
            }
            for (int i = 0; i < 765; i++)
            {
                float z = R(.9f, 20), d = R(.38f, 2.45f);
                float x = Bank(z, side) + d * side;
                Grass(V(x, Ground(d, z, side) - .12f, z), R(.19f, .59f));
            }
        }
        for (int i = 0; i < 75; i++)
        {
            int side = R() < .5f ? 1 : -1;
            float z = R(1.8f, 22);
            float x = Bank(z, side) - R(.12f, 1.16f) * side;
            Rock(V(x, -.035f, z), R(.11f, .53f), R(.35f, .77f));
        }
        Rock(V(-1.24f, -.10f, 5.8f), .65f, .53f);
        Rock(V(1.09f, -.032f, 3.64f), .36f, .59f);
        Rock(V(-.47f, -.035f, 2.2f), .22f, .45f);
        for (int side = -1; side <= 1; side += 2)
        for (int i = 0; i < 54; i++)
        {
            float z = R(-.38f, 1.15f), d = R(-.25f, .78f);
            var p = V(Bank(z, side) + side * d, Ground(d, z, side), z);
            Rock(p - Up * .043f, R(.05f, .23f), R(.29f, .71f));
            if (d > .33f) Grass(p, R(.23f, .37f));
        }
    }
}
