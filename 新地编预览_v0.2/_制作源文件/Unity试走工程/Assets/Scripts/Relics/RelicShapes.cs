using UnityEngine;

internal sealed partial class RelicArt
{
    void Shape(string id)
    {
        switch (id)
        {
            case "光记A": case "光记B": case "光记C":
                var mat = id == "光记B" ? M.Azure : M.Glint;
                Turn(mat, O, new[]{ 0f,-.069f, .021f,0, 0,.069f }, 1, 5);
                Rod(mat, -.042f*R, O, 0, .011f, 5);
                Rod(mat, O, .042f*R, .011f, 0, 5);
                if (id == "光记B") Arc(mat, O, .044f*R, .081f*U, .002f);
                break;
            case "R01-A":
                Arc(M.Brass, .126f*U, .062f*R, .085f*U, .014f, 135, 384);
                Rod(M.Brass, P(-.044f,.184f,0), P(.036f,.335f,0), .014f, .010f);
                Arc(M.Gold, P(.028f,.35f,0), R*.029f, U*.026f, .008f);
                Ball(M.Gold, P(.055f,.163f,0), .016f, .022f, .016f);
                break;
            case "R01-B":
                for (int i = 0; i < 9; i++)
                {
                    float a = 20 + i * 36f;
                    var knot = P(.176f*Mathf.Cos(a*Mathf.Deg2Rad), .022f, .085f*Mathf.Sin(a*Mathf.Deg2Rad));
                    Ball(M.Oak, knot, .019f, .017f, .020f);
                    Arc(M.Cord, knot, R*.016f, U*.016f, .005f, 0, 360, 10);
                }
                Arc(M.Oak, U*.019f, R*.176f, F*.085f, .009f, 4, 326, 40);
                for (int i = -2; i <= 2; i++)
                    Rod(M.Cord, P(.175f,.018f,.006f), P(.23f,.013f,.011f*i), .003f, .001f);
                break;
            case "R01-C": case "R07-C":
                Drapery(id == "R01-C" ? M.Wool : M.Red, id == "R01-C" ? .48f : .7f, .8f);
                break;
            case "R02-A":
                Bowl(M.Brass);
                Rod(M.Brass, R*.084f + U*.061f, R*.50f + U*.13f, .014f, .02f);
                Arc(M.Gold, R*.52f + U*.134f, R*.025f, F*.022f, .008f);
                break;
            case "R02-B": case "R13-C":
                var cloth = id == "R02-B" ? M.Linen : M.Apron;
                for (int i = 0; i < 3; i++) Box(cloth, U*(.013f+.022f*i), .33f, .027f, .245f, -2+i);
                for (int i = 0; i < 9; i++) Box(M.Cord, P(.11f, .071f, -.10f+.024f*i), .005f, .003f, .016f);
                break;
            case "R02-C": case "R06-C": case "R09-C": case "R15-C":
                var jar = id == "R15-C" ? M.Silver : id == "R06-C" ? M.Brass : M.Clay;
                Turn(jar, O, new[]{ 0f,.001f, .09f,.001f, .114f,.055f, .102f,.116f, .116f,.12f, .115f,.135f, .10f,.13f, .091f,.10f, 0,.08f });
                Arc(M.Gold, U*.048f, R*.113f, F*.113f, .004f);
                Ball(id == "R15-C" ? M.Azure : id == "R02-C" ? M.Oak : M.Stone, U*.114f, .101f, .024f, .101f);
                if (id == "R06-C") Rod(M.Silver, U*.108f, P(.19f,.21f,.02f), .012f, .008f);
                if (id == "R09-C") for (int i = 0; i < 4; i++) Box(M.Ink, P(-.06f+.036f*i,.14f,0), .04f, .01f, .055f, i*25f);
                break;
            case "R03-A":
                for (int i = 0; i < 14; i++)
                {
                    var h = .009f + i*.009f;
                    Box(M.Cord, P(i*.022f-.14f,h*.5f,0), .023f, h, .15f);
                }
                Box(M.Oak, P(.16f,.067f,0), .034f, .134f, .16f);
                break;
            case "R03-B": case "R07-B":
                Box(M.Oak, U*.165f, .213f, .32f, .032f);
                Box(M.Brass, U*.165f + F*.014f, .19f, .297f, .007f);
                Box(M.Leather, U*.165f + F*.019f, .173f, .28f, .006f);
                Arc(M.Cord, U*.353f, R*.054f, U*.075f, .007f);
                for (int i = 0; i < 7; i++) Box(M.Gold, P(0,.08f+i*.028f,.024f), i%3 == 0 ? .10f : .064f, .007f, .004f);
                Box(M.Red, P(-.045f,.059f,.025f), .029f, .024f, .004f);
                break;
            case "R03-C":
                Box(M.Stone, U*.053f, .365f, .105f, .33f);
                Box(M.Stone, U*.106f, .33f, .011f, .295f);
                Rod(M.Iron, P(-.158f,.112f,.069f), P(.011f,.112f,.012f), .004f);
                Rod(M.Iron, P(.01f,.112f,.012f), P(.05f,.112f,-.038f), .004f,.001f);
                break;
            case "R04-A":
                Box(M.Oak, U*.025f, .386f, .05f, .116f);
                Box(M.Red, U*.053f, .35f, .008f, .092f);
                Rod(M.Silver, P(-.131f,.065f,0), P(.16f,.066f,0), .008f, .001f);
                Arc(M.Silver, P(-.139f,.068f,0), R*.022f, F*.013f, .005f);
                break;
            case "R04-B": case "R08-B": case "R10-B": case "R13-B": case "R14-B":
                Letter(id == "R14-B");
                break;
            case "R04-C":
                Turn(M.Linen, O, new[]{0f,0, .095f,.012f, .104f,.09f, .043f,.175f, .038f,.19f, .072f,.23f, .057f,.229f, 0,.19f}, .88f, 32, 8, .11f);
                Arc(M.Red, U*.181f, R*.047f, F*.043f, .008f);
                for (int i = 0; i < 9; i++) Ball(M.Ink, P(-.045f+i*.011f,.214f,.013f*Mathf.Sin(i)), .01f,.01f,.01f);
                break;
            case "R05-A": case "R12-A":
                bool heavy = id == "R12-A";
                float w = heavy ? .26f : .37f, z = heavy ? .26f : .095f;
                Box(M.Brass, U*.044f, w, .085f, z);
                Box(M.Gold, U*.09f, w-.018f, .016f, z-.018f);
                Box(M.Brass, U*.10f, w-.040f, .012f, z-.036f);
                if (heavy) Arc(M.Gold, U*.128f, .054f*R, .061f*U, .016f);
                else for (int i = -2; i <= 2; i++) Box(M.Oak, P(.05f*i,.108f,0), .02f,.004f,.021f,45f);
                break;
            case "R05-B": case "R11-B":
                Box(M.Leather, U*.007f, .31f,.014f,.395f);
                Box(M.Paper, U*.046f, .29f,.07f,.38f);
                Box(id == "R05-B" ? M.Wool : M.Leather, U*.085f, .31f,.016f,.395f);
                Box(M.Paper, P(.075f,.095f,0), .076f,.006f,.27f);
                for (int i = 0; i < 6; i++)
                {
                    Box(M.Ink, P(.074f,.099f,-.085f+.033f*i), .035f,.003f,.016f);
                    Rod(M.Cord, P(-.157f,.096f,-.15f+.06f*i), P(-.115f,.096f,-.15f+.06f*i), .005f);
                }
                if (id == "R11-B") Arc(M.Red, P(.071f,.102f,.03f), R*.052f, F*.067f, .006f);
                break;
            case "R05-C":
                Rod(M.Red, P(-.105f,.021f,0), P(.105f,.021f,0), .019f,.017f);
                Rod(M.Coif, P(-.068f,.021f,0), P(-.031f,.021f,0), .02f);
                break;
            case "R06-A":
                for (int s = -1; s <= 1; s+=2)
                {
                    Arc(M.Silver, P(-.199f,.019f,.064f*s), R*.072f, F*.042f, .01f);
                    Rod(M.Silver, P(-.135f,.018f,.048f*s), P(.258f,.019f,-.044f*s), .014f, .006f);
                }
                Ball(M.Gold, P(.065f,.037f,0), .019f,.01f,.019f);
                break;
            case "R06-B":
                Box(M.Paper, U*.009f,.15f,.013f,.353f);
                Arc(M.Red, P(0,.017f,.196f), R*.041f,F*.076f,.005f);
                for (int i = 0; i < 8; i++) Box(M.Oak,P(.018f,.017f,.11f-i*.026f), .041f,.003f,.011f);
                Box(M.Red,P(-.038f,.017f,-.122f),.033f,.003f,.033f);
                break;
            case "R07-A": case "R10-C":
                bool tall = id == "R10-C";
                for (int i = 0; i < 5; i++)
                    Arc(i%2 == 0 ? M.Cord : M.Oak, (tall ? F : U)*(.023f+.023f*i) + (tall ? U*.24f : O),
                        R*(tall ? .11f : .193f), tall ? U*.229f : F*.146f, .016f);
                Rod(M.Red, tall ? P(.103f,.246f,0) : P(.188f,.005f,0), tall ? P(.103f,.246f,.13f) : P(.188f,.14f,0), .023f);
                break;
            case "R08-A":
                Rod(M.Brass, O, U*.73f, .019f,.012f);
                Arc(M.Gold, U*.13f, R*.057f, U*.057f,.011f);
                Turn(M.Gold, U*.605f, new[]{0f,0,.065f,.043f,0,.18f},.3f, 6);
                break;
            case "R08-C":
                Turn(M.Brass,O,new[]{0f,0, .112f,.006f,.13f,.14f,.084f,.205f,.051f,.22f,.051f,.282f,0,.29f});
                Arc(M.Gold, U*.196f, R*.10f, F*.10f,.005f);
                Arc(M.Brass, P(-.105f,.156f,0), R*.094f,U*.103f,.015f,56,302);
                Rod(M.Gold,P(.106f,.096f,0), P(.256f,.246f,0), .037f,.013f);
                Rod(M.Oak,U*.273f,U*.313f,.037f);
                break;
            case "R09-A": Lamp(); break;
            case "灯盏": Lamp(false); break;
            case "R09-B":
                Bowl(M.Oak);
                Arc(M.Cord, U*.078f, R*.139f,F*.139f,.004f);
                break;
            case "R10-A": case "R11-A": case "R14-A":
                bool upright = id != "R14-A";
                var axis = upright ? U : R;
                var basePt = upright ? O : P(-.47f,.043f,0);
                Rod(M.Iron,basePt,basePt+axis*.91f,.021f,.028f);
                Rod(M.Silver,basePt+axis*.79f,basePt+axis*.814f,.031f);
                Rod(M.Leather,basePt+axis*.11f,basePt+axis*.32f,.027f);
                if (id == "R10-A") Rod(M.Silver,U*.91f,U*1.12f,.027f,0);
                else Arc(M.Iron,basePt+axis*.91f+(upright ? R : F)*.09f, (upright ? -R : -F)*.09f,axis*.095f,.025f,0,id == "R14-A" ? 200 : 118);
                break;
            case "R11-C":
                Drapery(M.Apron,.46f,.64f);
                for (int s = -1; s <= 1; s+=2)
                    Rod(M.Apron,P(s*.18f,.548f,0),P(s*.43f,.385f,0),.107f,.093f);
                Arc(M.Linen,U*.595f+F*.042f,R*.081f,U*.084f,.017f,180,360);
                Rod(M.Cord,P(-.52f,.665f,0),P(.52f,.665f,0),.007f);
                break;
            case "R12-B":
                for (int s = -1; s <= 1; s+=2)
                {
                    var x = R*.071f*s;
                    Ball(M.Leather, x+U*.022f, .065f,.021f,.13f);
                    Ball(M.Red, x+U*.049f-F*.036f, .063f,.044f,.096f);
                    Turn(M.Red, x+F*.049f,new[]{0f,.02f,.054f,.023f,.058f,.107f,.045f,.105f,.041f,.051f,0,.05f},1.22f);
                    Arc(M.Linen,x+P(0,.105f,.049f),R*.051f,F*.062f,.009f);
                    for (int i = 0; i < 6; i++) Rod(M.Cord,x+P(-.034f+i*.013f,.087f,-.063f), x+P(-.032f+i*.013f,.096f,-.031f),.0027f);
                }
                break;
            case "R12-C":
                Turn(M.Brass,O,new[]{.12f,0,.134f,0,.132f,.015f,.11f,.028f,.081f,.142f,.06f,.17f,.018f,.184f,.018f,.31f,0,.318f});
                Arc(M.Gold,U*.05f,R*.105f,F*.105f,.007f);
                Ball(M.Gold,U*.31f,.032f,.035f,.032f);
                break;
            case "R13-A":
                Rod(M.Brass,R*-.186f+U*.05f,R*.146f+U*.05f,.034f);
                Rod(M.Gold,R*.135f+U*.05f,R*.178f+U*.05f,.057f);
                Arc(M.Iron,P(.218f,.048f,0),R*.059f,F*.054f,.012f);
                break;
            case "R14-C":
                Ball(M.Wool, P(0,.005f,0), .078f,.037f,.147f);
                for (int i = 0; i < 18; ++i)
                {
                    float depth = -.119f + .014f*i;
                    float x = Mathf.Cos(i*4.75f)*.043f;
                    float h = .048f + .044f*Mathf.Sin(i*.909f);
                    Rod(M.Moss,P(x,.013f,depth),P(x*1.34f,h+.047f,depth+.011f),.009f,.003f);
                    Ball(M.Moss,P(x*1.34f,h+.048f,depth+.011f),.018f,.017f,.02f,8);
                }
                break;
            case "R15-A":
                Turn(M.Brass,O,new[]{0f,0,.042f,0,.043f,.105f,.101f,.135f,.108f,.16f,.086f,.186f,0,.19f});
                for (int i = 0; i < 6; i++) Arc(M.Gold,U*(.01f+i*.015f),R*.043f,F*.043f,.004f);
                Arc(M.Gold,U*.19f,R*.061f,F*.061f,.007f);
                break;
            case "R15-B":
                for (int i = 0; i < 3; i++)
                {
                    var offset = P(0, i == 2 ? .124f : .049f, (i-1)*.091f+(i == 2 ? -.136f : .046f));
                    Rod(M.Paper, -R*.206f+offset,R*.206f+offset,.046f,.046f,18);
                    for (int k = -1; k <= 1; k+=2)
                    {
                        Arc(M.Red,offset+R*.104f*k,U*.047f,F*.047f,.009f);
                        Arc(M.Cord,offset+R*.207f*k,U*.026f,F*.026f,.005f);
                    }
                }
                Ball(M.Red, U*.17f,.039f,.015f,.039f);
                break;
            case "伸板":
                Box(M.Oak,P(0,-.02f,0),.44f,.04f,.35f);
                break;
            case "木架": case "石匣":
                var surface = id == "木架" ? M.Oak : M.Stone;
                Box(surface,P(0,.04f,0),.59f,.077f,.43f);
                Box(surface,P(0,.51f,0),.48f,.91f,.34f);
                Box(surface,P(0,.961f,0),.60f,.076f,.46f);
                Box(M.Brass,P(0,.916f,0),.51f,.026f,.37f);
                break;
            case "绊索":
                Rod(M.Cord,P(-.91f,.115f,0),P(.91f,.115f,0),.012f);
                for (int s = -1; s <= 1; s+=2) Rod(M.Oak,R*s*.92f, R*s*.92f+U*.16f,.023f);
                break;
            case "皂角": Ball(M.Clay, U*.012f, .48f,.01f,.36f); break;
            case "粉笔迹":
                Arc(M.Red, U*.016f,R*.20f,F*.20f,.013f);
                Rod(M.Red,P(-.12f,.015f,.12f),P(.12f,.015f,-.12f),.012f);
                break;
            case "足迹":
                Ball(M.Linen, P(0,.005f,-.072f), .028f,.005f,.039f, 9);
                Ball(M.Linen, P(.012f,.005f,-.012f), .016f,.005f,.052f, 9);
                Ball(M.Linen, P(.004f,.005f,.036f), .037f,.005f,.039f, 9);
                for (int i=0; i<5; ++i)
                    Ball(M.Linen,P(-.022f+.014f*i,.005f,.089f-.004f*i),.010f-.001f*i,.005f,.013f-.001f*i,8);
                break;
            case "厨娘": Cook(); break;
        }
    }

    void Bowl(M m) => Turn(m,O,new[]{0f,.003f,.075f,.003f,.098f,.019f,.139f,.078f,.145f,.109f,.135f,.11f,.127f,.085f,.085f,.036f,0,.028f});

    void Drapery(M cloth, float width, float height)
    {
        for (int i = 0; i <= 20; ++i)
        {
            float x = (i/20f-.5f)*width, z = Mathf.Cos(i*1.63f)*.026f;
            float y = .048f+.03f*Mathf.Sin(i*2.36f);
            var bottom = P(x,y,z);
            Rod(cloth,bottom,P(x*.85f,height,z*.45f),width*.051f,width*.04f,8);
            Rod(M.Cord,bottom+U*.033f,bottom+U*.052f,width*.053f);
        }
        Rod(M.Cord,P(-width*.5f,height,0), P(width*.5f,height,0), .013f);
    }

    void Letter(bool map)
    {
        for (int i = 0; i < 3; ++i) Box(M.Paper,U*(.005f+i*.007f),.30f,.009f,.386f, i*3-6);
        for (int i = 0; i < 7; ++i)
        {
            if (map)
                Rod(M.Wool,P(.055f*Mathf.Sin(i),.026f,-.17f+.047f*i),P(.055f*Mathf.Sin(i+1),.026f,-.123f+.047f*i),.004f);
            else for (int k = 0; k < 5; k++)
                Box(M.Hair,P(-.103f+.034f*i,.025f,.127f-k*.058f),.008f,.003f,.036f+.012f*Mathf.Sin(17*i+k));
        }
        Box(M.Red,P(-.085f,.028f,-.145f),.043f,.005f,.04f,-4);
        Rod(M.Paper,P(.138f,.035f,-.19f),P(.138f,.035f,.19f),.021f);
    }
}
