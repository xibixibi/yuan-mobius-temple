using UnityEngine;

// 记录只属于当前旅程。结局互不排斥，继续或读档都能保留；从头开始才清空。
public sealed partial class LoopWalker
{
    static readonly string[] MeritNames = {
        "足迹", "听见水声", "井上的月", "另一条路", "第三环阶", "逆着钟走",
        "补齐的页码", "灯里藏着什么", "无声穿行", "仍在钟内", "井外的微光", "脚下的泥土"
    };
    static readonly string[] MeritDetails = {
        "走进神殿的十五间房", "亲手转动闸轮放水", "第一次抵达结算灯", "解开一处子环",
        "经历三次主环翻面", "用逆解让一间房的仪轨减少",
        "阅读七件增补证物", "点亮记忆册中的四条真相", "从启程到结算，未被擒也未失仪",
        "在仪轨钟前作出抉择", "在月光井前结算", "带着童鞋与真相离开"
    };

    static int CountBits(int value)
    {
        int n = 0;
        for (uint bits = (uint)value; bits != 0; bits &= bits-1) n++;
        return n;
    }

    int ExtraCount()
    {
        int n = 0;
        foreach (var def in RelicBook.All)
            if (def.Evidence && def.Truth == 0 && book.IsRead(def.Id)) n++;
        return n;
    }

    int MeritMask()
    {
        int bits = journey.achieved;
        if ((journey.visited & 32767) == 32767) bits |= 1;
        if (journey.drained) bits |= 2;
        if (journey.reachedLamp) bits |= 4;
        if (journey.escapes > 0) bits |= 8;
        if (journey.Depth == 3) bits |= 16;
        if (journey.secrets > 0) bits |= 32;
        if (ExtraCount() >= 7) bits |= 64;
        if (book.TruthMask == 15) bits |= 128;
        if (journey.ending == "B" || journey.ending == "True")
        {
            if (journey.offences == 0 && journey.captures == 0) bits |= 256;
            bits |= journey.ending == "B" ? 1024 : 2048;
        }
        if (journey.ending == "A") bits |= 512;
        return bits;
    }

    void DrawJournal()
    {
        float x = width*.5f-483, y = height*.5f-354;
        int merit = MeritMask();
        Block(0,0,width,height,Alpha(ink,.93f));
        Paint(medallion,x-23,y-19,119,119,Alpha(Accent,.81f));
        Text("旅程记录",x+110,y,450,72,39,ivory,TextAnchor.MiddleLeft,titleFont);
        Text("成就　" + CountBits(merit) + " / 12",x+625,y+18,332,45,22,Accent,TextAnchor.MiddleRight,serif);
        Rule(x,y+92,966,Alpha(Accent,.6f));
        string details = "房间 " + CountBits(journey.visited) + " / 15　　已读 " + book.ReadCount +
            " / 15　　真相 " + CountBits(book.TruthMask) + " / 4　　失仪 " + journey.offences +
            "　　被擒 " + journey.captures + "　　翻面 " + journey.flips + "　　" + Minutes(journey.seconds);
        Text(details,x,y+103,966,46,19,pearl);
        Rule(x,y+158,966,Alpha(mist,.21f));
        for (int i=0; i<MeritNames.Length;i++)
        {
            bool earned = (merit & (1<<i)) != 0;
            bool secret = !earned && i>=9;
            float left = x + i/6 * 498;
            float top = y+182 + i%6 * 70;
            Paint(earned ? sealIcon : fineRing,left+1,top+7,39,39,earned ? Accent : Alpha(mist,.38f));
            Text(secret ? "尚未抵达" : MeritNames[i],left+57,top-4,395,34,21,earned ? Accent : pearl,TextAnchor.MiddleLeft,serif);
            Text(secret ? "结局　" + (i-8) + " / 3" : MeritDetails[i],left+57,top+29,410,27,16,mist);
        }
        Rule(x,y+616,966,Alpha(mist,.28f));
        MenuList(x,y+635,228,52);
        Text("记录随本次旅程保留，从头开始会清空。",x+265,y+640,695,39,17,mist,TextAnchor.MiddleRight);
    }
}
