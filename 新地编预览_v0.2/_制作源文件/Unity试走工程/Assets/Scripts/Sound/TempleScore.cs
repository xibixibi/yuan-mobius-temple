using System;
using System.Collections.Generic;

// Original score. The D–A–F–E figure returns in the mother's lullaby, and in reverse under the other face.
internal static class TempleScore
{
    const double D = 146.832384;
    static double Note(int step) => D * Math.Pow(2, step / 12d);

    internal static IEnumerable<TempleTake> Render()
    {
        var s = new TempleSynth(.36);
        s.Ring(.002, 462, .6, .034);
        s.Ring(.015, 908, .24, .06);
        s.Dust(0, .055, .47, 270, 2800);
        yield return s.Finish("select", .13f, .21f);

        s = new TempleSynth(.58);
        for (int i = 0; i < 2; i++)
        {
            s.Ring(.115 * i, 157 - 35 * i, .7, .041);
            s.Ring(.115 * i, 316 - 70 * i, .2, .052);
            s.Dust(.115 * i, .067, .45, 150, 1900);
        }
        yield return s.Finish("error", .18f, .23f);
        yield return Foot("step");
        yield return Foot("run");
        yield return Foot("wet");

        s = new TempleSynth(3.2);
        s.Bell(.04, D * 2, .35);
        s.Bow(.2, D, .32, 1.3);
        s.Dust(0, 1.8, .58, 70, 750, .35);
        yield return s.Finish("enter", .38f, .88f);

        yield return Lullaby(false);
        yield return Stone(false);

        s = new TempleSynth(5.2);
        s.Bell(.006, D, 1);
        s.Ring(.011, 78, .38, .27);
        s.Dust(0, 1.36, .66, 100, 980, .22);
        yield return s.Finish("bell", .58f, .76f);

        s = new TempleSynth(2.5);
        s.Bell(1.84, D * 1.5, .9);
        s.Dust(1.8, .69, 1.1, 130, 1350, .22);
        s.Reverse();
        s.Ring(.62, D / 2, .54, .42, .024);
        s.Ring(.64, 2 * D, .32, .44, .08);
        yield return s.Finish("reverse", .49f, .82f);

        s = new TempleSynth(1.05);
        s.Dust(0, .25, .66, 400, 1800, .22);
        s.Pluck(.035, Note(14), .58, .2);
        s.Pluck(.092, Note(19), .44, .22);
        yield return s.Finish("pickup", .24f, .32f);

        s = new TempleSynth(2.84);
        s.Pluck(.02, D * 2, .7);
        s.Pluck(.159, Note(19), .53);
        s.Pluck(.394, Note(26), .42);
        s.Bow(.15, Note(10), .17, 1.24);
        yield return s.Finish("secret", .37f, .76f);

        s = new TempleSynth(1.55);
        s.Dust(.05, .62, .94, 380, 2100, .63);
        for (int i = 0; i < 4; i++)
        {
            double a = new[] { .01, .143, .465, .615 }[i];
            s.Dust(a, .073, .77, 180, 3700);
            s.Ring(a, 123 + i * 13, .56, .075);
            s.Ring(a, 614 - i * 21, .24, .11);
            s.Ring(a, 1115 + i * 23, .24, .064);
        }
        s.Ring(.62, 78, .83, .123);
        yield return s.Finish("latch", .48f, .57f);

        s = new TempleSynth(.73);
        s.Dust(.003, .32, .62, 350, 2700, .24);
        s.Dust(.173, .4, .8, 160, 1200, .35);
        yield return s.Finish("hide", .22f, .22f);

        s = new TempleSynth(1.28);
        s.Dust(.01, .065, .8, 1200, 6900);
        s.Dust(.04, .55, 1.1, 90, 940, .28);
        s.Ring(.03, 116, .18, .17);
        s.Pluck(.15, Note(24), .058, .25);
        yield return s.Finish("kindle", .29f, .32f);

        s = new TempleSynth(1.49);
        s.Dust(.04, .42, .36, 430, 1690, .45);
        s.Dust(.5, .87, .62, 330, 1260, .28);
        s.Dust(.56, .68, .33, 108, 552, .33);
        yield return s.Finish("breath", .19f, .08f);

        s = new TempleSynth(2.85);
        for (int i = 0; i < 10; i++)
        {
            s.Ring(.021 * i, 168 - 10 * i, .68, .18, .01);
            s.Ring(.017 * i, 371 + i * 4, .14, .11);
        }
        s.Dust(0, .8, 1.3, 80, 1250, .08);
        s.Bow(.12, Note(-1), .46, 1.22);
        s.Bow(.12, Note(6), .27, 1.12);
        yield return s.Finish("caught", .55f, .72f);

        s = new TempleSynth(4.83);
        for (int i = 0; i < 11; i++)
        {
            double at = .032 + .082 * i + .007 * i * i;
            s.Dust(at, .16, .59, 240, 3300);
            s.Ring(at, 145 - i * 4, .34, .063);
            s.Ring(at, 622 - i * 18, .12, .115);
        }
        s.Dust(.34, 4.36, 1.68, 58, 900, .29);
        s.Dust(.76, 3.31, .37, 660, 3900, .32);
        yield return s.Finish("sluice", .46f, .46f);

        yield return Stone(true);
        yield return Water();
        yield return Fire();
        yield return Pursuit();
        yield return Lullaby(true);
    }

    static TempleTake Foot(string name)
    {
        var s = new TempleSynth(.49);
        bool run = name == "run";
        double toe = run ? .049 : .093;
        s.Ring(0, run ? 86 : 107, .62, .039, .006);
        s.Ring(toe, run ? 155 : 135, .41, .032, .006);
        s.Dust(0, .106, .76, 65, 1170);
        s.Dust(toe, .123, .74, 90, 2120, .13);
        s.Dust(.036, .248, .19, 540, 2800, .4);
        if (name == "wet")
        {
            s.Dust(0, .28, 1.2, 220, 4200, .2);
            for (int i = 0; i < 22; i++)
                s.Ring(.012 + s.Unit() * .218, 560 + s.Unit() * 1990, .065, .014);
        }
        return s.Finish(name, run ? .44f : .32f, .38f);
    }

    static TempleTake Lullaby(bool ending)
    {
        // Eight bars in triple meter. Off-beat replies sit slightly behind the low bowed fifths.
        var s = new TempleSynth(ending ? 19.7 : 26.4, !ending);
        double beat = ending ? .72 : 1.1;
        int[] bass = { -12, -14, -17, -19, -12, -9, -14, -12 };
        int[] tune = { 12, 19, 15, 14, 12, 10, 7, 10, 14, 17, 15, 14, 12, 19, 22, 19, 17, 15, 14, 10, 7, 12 };
        for (int i = 0; i < bass.Length; i++)
        {
            double at = .07 + 3 * i * beat;
            s.Bow(at, Note(bass[i]), .26, 2.42 * beat);
            s.Bow(at + .16, Note(bass[i] + 7), .103, 1.92 * beat);
            s.Pluck(at, Note(bass[i] + 12), .22, 1.4);
            s.Pluck(at + 1.52 * beat, Note(bass[i] + 19), .13, .88);
        }
        for (int i = 0; i < tune.Length; i++)
        {
            double at = .16 + i * beat + (i % 3 == 1 ? .033 : 0);
            double pitch = Note(tune[i]);
            if (ending && i == 17) pitch = Note(16);
            s.Pluck(at, pitch, i % 3 == 0 ? .49 : .32, .97);
            if (i % 3 == 0) s.Bow(at, pitch / 2, .106, 1.77);
            if (i == 3 || i == 12 || i == 18)
                s.Pluck(at + beat * .52, Note(tune[i] + 7), .13);
        }
        if (ending) s.Bell(21 * beat + .19, D, .27);
        return s.Finish(ending ? "ending" : "title", .54f, .83f);
    }

    static TempleTake Stone(bool back)
    {
        var s = new TempleSynth(back ? 18.65 : 21.26, true);
        int[] notes = back ? new[] { -12, -5, -13, -12, -9, -5 } : new[] { -12, -5, -2, -12, -17, -5 };
        for (int i = 0; i < notes.Length; i++)
        {
            s.Bow(3.13 * i, Note(notes[i]), .23, 5.7);
            s.Dust(.32 + 2.94 * i, 5, .83, 54, 248, .5);
        }
        int[] reply = back ? new[] { 14, 15, 19, 12 } : new[] { 12, 19, 15, 14 };
        for (int i = 0; i < 4; i++)
            s.Bow(3.2 + i * 1.49, Note(reply[i]), .042, 2.15);
        if (back) s.Reverse();
        return s.Finish(back ? "mirror" : "stone", .32f, .91f);
    }

    static TempleTake Water()
    {
        var s = new TempleSynth(9.31, true);
        for (int i = 0; i < 13; i++)
        {
            s.Dust(i * .72, 2.31, .59, 110, 1240, .44);
            s.Dust(i * .72, 2.07, .14, 1360, 5100, .5);
        }
        for (int i = 0; i < 55; i++)
        {
            double at = s.Unit() * 10, pitch = 306 + s.Unit() * 712;
            s.Ring(at, pitch, .091, .04);
            s.Ring(at + .016, pitch * 1.34, .054, .071);
        }
        return s.Finish("water", .33f, .55f);
    }

    static TempleTake Fire()
    {
        var s = new TempleSynth(7.77, true);
        for (int i = 0; i < 15; i++) s.Dust(i * .55, 1.82, .86, 52, 337, .54);
        for (int i = 0; i < 103; i++)
            s.Dust(s.Unit() * 8.72, .018 + .088 * s.Unit(), .08 + .42 * s.Unit(), 480, 2900);
        return s.Finish("embers", .34f, .3f);
    }

    static TempleTake Pursuit()
    {
        var s = new TempleSynth(8.16, true);
        for (int i = 0; i < 14; i++)
        {
            double at = i * .68;
            s.Ring(at, 67, .65, .1, .023);
            s.Ring(at + .136, 83, .44, .09, .022);
            s.Dust(at, .26, .56, 58, 490);
            if (i % 3 == 1) s.Ring(at, 173, .13, .11);
        }
        s.Bow(.12, D, .14, 3.3);
        s.Bow(2.64, Note(-1), .14, 4.1);
        s.Bow(5.12, Note(-5), .17, 3.44);
        return s.Finish("pursuit", .38f, .48f);
    }
}
