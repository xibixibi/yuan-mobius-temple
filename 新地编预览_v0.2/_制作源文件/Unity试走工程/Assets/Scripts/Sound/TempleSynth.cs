using System;

internal readonly struct TempleTake
{
    internal const int Rate = 24000;
    internal readonly string name;
    internal readonly float[] pcm;
    internal readonly bool loop;

    internal TempleTake(string name, float[] pcm, bool loop)
    {
        this.name = name;
        this.pcm = pcm;
        this.loop = loop;
    }
}

// Offline synthesis on the worker thread. The dry mono track is the input to a stereo stone-hall response.
internal sealed class TempleSynth
{
    const int Hz = TempleTake.Rate;
    const double Tau = 2 * Math.PI;
    readonly float[] dry;
    readonly int length;
    readonly bool loop;
    uint state = 197715;
    internal TempleSynth(double seconds, bool loop = false)
    {
        this.loop = loop;
        length = (int)(seconds * Hz);
        dry = new float[length + (loop ? Hz : 0)];
    }

    internal double Unit()
    {
        state ^= state << 13;
        state ^= state >> 17;
        state ^= state << 5;
        return state / 4294967296d;
    }

    // Damped modal resonator. Rotate a pair of quadrature components to avoid per-sample transcendentals.
    internal void Ring(double at, double freq, double gain, double decay, double attack = .002, double phase = 0)
    {
        int start = (int)(at * Hz);
        int end = Math.Min(dry.Length, start + (int)(decay * 7 * Hz));
        double omega = freq * Tau / Hz, c = Math.Cos(omega), s = Math.Sin(omega);
        double x = Math.Cos(phase), y = Math.Sin(phase);
        double rate = Math.Exp(-1 / (Hz * decay)), rise = 1 / Math.Max(1, Hz * attack);
        double fade = 0;
        for (int i = start; i < end; i++)
        {
            fade = Math.Min(1, fade + rise);
            dry[i] += (float)(y * gain * fade);
            double x1 = x * c - y * s;
            y = x * s + y * c;
            x = x1;
            gain *= rate;
        }
    }

    // Difference of two low-pass filters gives cloth, wind, moving water and the noise of each impact.
    internal void Dust(double at, double time, double gain, double low, double high, double rise = .06)
    {
        int start = (int)(at * Hz), count = (int)(time * Hz), end = Math.Min(dry.Length, start + count);
        double a = 1 - Math.Exp(-Tau * low / Hz), b = 1 - Math.Exp(-Tau * high / Hz);
        double narrow = 0, wide = 0, env = 0;
        double up = 1 / Math.Max(1, count * rise), down = 1 / Math.Max(1, count * (1 - rise));
        int crest = start + (int)(count * rise);
        for (int i = start; i < end; i++)
        {
            double white = Unit() * 2 - 1;
            narrow += a * (white - narrow);
            wide += b * (white - wide);
            env += i < crest ? up : -down;
            dry[i] += (float)((wide - narrow) * gain * env * env);
        }
    }

    internal void Bell(double at, double f, double gain)
    {
        // A hum below the prime, a minor third, fifth, nominal and short-lived inharmonic crown.
        Ring(at, .5 * f, gain * .30, 1.45, .055);
        Ring(at, f, gain * .78, 1.08, .011);
        Ring(at, f * 1.0028, gain * .33, 1.2, .021, .6);
        Ring(at, f * 1.193, gain * .22, .74);
        Ring(at, f * 1.501, gain * .37, .92);
        Ring(at, f * 2.017, gain * .64, .63, .004);
        Ring(at, f * 2.994, gain * .28, .38);
        Ring(at, f * 4.11, gain * .24, .25);
        Ring(at, f * 5.41, gain * .13, .19);
        Ring(at, f * 6.72, gain * .12, .15);
        Dust(at, .055, gain * .48, 160, 3400);
    }

    internal void Pluck(double at, double f, double gain, double life = .74)
    {
        Ring(at, f, gain, life, .008);
        Ring(at, f * .9984, gain * .42, life * .92, .014, .23);
        Ring(at, 2.001 * f, gain * .46, life * .54, .004);
        Ring(at, 3.004 * f, gain * .25, life * .45);
        Ring(at, 4.011 * f, gain * .14, life * .33);
        Ring(at, 6.037 * f, gain * .065, life * .19);
        Dust(at, .088, gain * .23, 360, 2700);
    }

    internal void Bow(double at, double f, double gain, double span)
    {
        for (int i = 1; i <= 5; i++)
        {
            double g = gain * (i == 1 ? 1 : i == 2 ? .49 : i == 3 ? .34 : .13);
            Ring(at, f * i, g, span * .56, span * .37, Unit() * Tau);
            Ring(at, f * i * 1.0041, g * .7, span * .45, span * .47, Unit() * Tau);
        }
        Dust(at, span, gain * .16, 120, 640, .45);
    }

    internal void Reverse() => Array.Reverse(dry);

    // Four decorrelated, damped feedback delays per side and asymmetric early reflections.
    void Room(float[] stereo, int side, float wet)
    {
        int a = side == 0 ? 509 : 709, b = side == 0 ? 1319 : 1427;
        for (int i = 0; i < dry.Length; i++)
            stereo[2 * i + side] = dry[i] + wet * ((i >= a ? .46f * dry[i - a] : 0) - (i >= b ? .29f * dry[i - b] : 0));
        int[] delays = side == 0 ? new[] { 941, 1259, 1553, 1993 } : new[] { 1051, 1301, 1613, 2111 };
        foreach (var delay in delays)
        {
            var comb = new float[delay];
            float damped = 0;
            for (int i = 0, k = 0; i < dry.Length; i++)
            {
                float y = comb[k];
                damped += .44f * (y - damped);
                comb[k] = dry[i] + .76f * damped;
                stereo[2 * i + side] += y * wet * .22f;
                if (++k == delay) k = 0;
            }
        }
    }

    internal TempleTake Finish(string name, float peak, float wet = .45f)
    {
        var stereo = new float[dry.Length * 2];
        Room(stereo, 0, wet);
        Room(stereo, 1, wet);
        if (loop)
        {
            // Crossfade the extra second into the head. The sample after the final frame is now continuous.
            for (int i = 0; i < Hz; i++)
            {
                float t = i / (float)Hz;
                t = t * t * (3 - 2 * t);
                for (int side = 0; side < 2; side++)
                {
                    int j = i * 2 + side;
                    stereo[j] = stereo[j + 2 * length] * (1 - t) + stereo[j] * t;
                }
            }
            Array.Resize(ref stereo, length * 2);
        }
        else
        {
            // Reversed bells begin on an arbitrary wave phase. Bring every one-shot in from silence.
            for (int i = 0; i < Hz / 250; i++)
            {
                float fade = i / (float)(Hz / 250);
                stereo[i * 2] *= fade;
                stereo[i * 2 + 1] *= fade;
            }
            int end = Math.Min(length / 4, Hz / 12);
            for (int i = 0; i < end; i++)
            {
                float fade = i / (float)end;
                stereo[2 * (length - i - 1)] *= fade;
                stereo[2 * (length - i - 1) + 1] *= fade;
            }
        }
        float max = .0001f;
        foreach (float v in stereo) max = Math.Max(max, Math.Abs(v));
        float factor = peak / max;
        for (int i = 0; i < stereo.Length; i++) stereo[i] *= factor;
        return new TempleTake(name, stereo, loop);
    }
}
