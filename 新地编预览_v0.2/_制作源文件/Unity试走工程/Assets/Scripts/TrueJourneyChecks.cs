using System;
using UnityEngine;

// 从新游戏走完正面。移动、视角、拾取与机关复用正常输入和物理模拟。
public sealed partial class LoopWalker
{
    void TrueJourneyChecks()
    {
        StartJourney();
        falls = 0;
        lastTestRoom = -1;
        var upper = level.Path("一圈上层");
        var lower = level.Path("一圈下层");
        var kitchen = level.Path("头一回绕路");
        var vault = level.Path("奉献库支线");

        void Go(float x, float s, string name)
        {
            WalkTo(new Vector3(x, transform.position.y, -s), true, name);
        }

        void Low(bool low)
        {
            if (crouching != low) Simulate(new Command { toggleCrouch = true }, TickSeconds);
            Check(crouching == low, "调整姿态");
        }

        void Take(string id)
        {
            Vector3 target = book.Position(id);
            Aim(target);
            Check(focus == Focus.Item && item == id && !book.Has(id), "对准 " + id);
            Vector3 delta = target - cam.position;
            if (Physics.Raycast(cam.position, delta.normalized, out var hit, delta.magnitude - .20f,
                                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            {
                var name = hit.collider.name;
                Check(!name.Contains("墙") && !name.Contains("门扇") && !name.Contains("楼板") &&
                      !name.Contains("顶拱") && !name.Contains("基层") && !name.Contains("柱身") &&
                      !name.Contains("地面"), id + " 被遮挡 " + name);
            }
            UseNow();
            Check(book.Has(id), "拾取 " + id);
            report.AppendLine($"{journey.seconds:F1} s　取得 {id}　位置 {transform.position:F2}　察觉 {sentinels.Awareness:F0}");
        }

        void Read(string id, int mask)
        {
            Check(safeRead && book.Has(id) && !book.IsRead(id), "安全翻阅 " + id);
            OpenBook(1);
            Check(book.Read(id) && book.IsRead(id) && book.TruthMask == mask, "记忆册 " + id);
            CloseBook();
            report.AppendLine($"{journey.seconds:F1} s　阅读 {id}　真相掩码 {book.TruthMask}　察觉 {sentinels.Awareness:F1}");
        }

        // 按仪轨沿上层进圣堂，走到锁着的楼梯下口才折返。
        Route(upper, 0, upper.Length - 1, true);
        WalkTo(lower[0], true, "楼梯下口");
        UseNow();
        Check(journey.blocked && !T.unlocked, "首圈门闩");
        Route(upper, upper.Length - 1, 19, true);
        Route(kitchen, 0, 8, true);
        Low(true);
        Go(2.72f, 51.84f, "灶台");
        Take("R09-A");
        Check(book.Lit, "油灯点燃");
        Simulate(new Command { lamp = true }, TickSeconds);
        Check(!book.Lit, "熄灯潜行");
        Route(vault, 1, 2, true);
        Go(-.5f, 47.6f, "北侧碗柜");
        Go(-3.1f, 48.0f, "旧碗柜");
        Take("R09-B");
        Go(0, 47.05f, "奉献库入口");

        // 沿奉献库货架中道取童鞋，绕开西侧活板，原路回厨房。
        Route(vault, 3, 5, true);
        Go(-1.24f, 36.6f, "供品外侧");
        Go(-1.24f, 32.3f, "供桌前");
        Take("R12-B");
        Go(-1.24f, 36.6f, "离开供桌");
        Route(vault, 5, 0, true);
        Low(false);
        Route(kitchen, 8, kitchen.Length - 1, true);

        // 沿杂役院北墙去工具间，不穿晾衣绳。在此脱离追逐后翻阅前两件证物。
        Go(0, 68.9f, "杂役院北门");
        Low(true);
        Go(12.9f, 68.9f, "沿北墙");
        Go(13.7f, 70.4f, "工具间");
        Take("R11-A");
        Read("R09-B", 4);
        Read("R12-B", 12);
        Check(!book.CanTrue, "卷宗尚未到手");
        Go(12.9f, 68.9f, "离开工具间");
        Go(0, 68.9f, "返回中道");
        Low(false);
        Route(lower, 26, 2, true);
        Go(0, 117.18f, "大厅门闩");
        UseNow();
        Check(T.unlocked && journey.stairUnlocked, "大厅开闩");

        Route(lower, 2, 93, true);
        Simulate(new Command { lamp = true }, TickSeconds);
        Check(book.Lit, "墓窖燃灯");
        Go(0, 56.2f, "墓窖北侧");
        Go(4.45f, 56.2f, "东侧石棺");
        Go(6.25f, 55.39f, "棺列缺口");
        Go(7.9f, 55.08f, "卷宗壁龛");
        Take("R15-B");
        Go(6.25f, 55.39f, "离开壁龛");
        Go(4.45f, 56.2f, "东侧石棺");
        Go(0, 56.2f, "墓窖中道");
        Route(lower, 94, 97, true);
        Take("R13-A");
        Aim(TempleLoop.WheelCenter);
        UseNow();
        Check(book.PinInserted, "插销入轴");
        for (int i = 0; i < 201; ++i) Simulate(new Command { press = i == 0, hold = true }, TickSeconds);
        Check(journey.drained && waterCover > 19, "开闸水掩");
        Simulate(new Command { removePin = true }, TickSeconds);
        Check(book.Has("R13-A"), "取回插销");
        report.AppendLine($"{journey.seconds:F1} s　放水并取回插销　剩余水掩 {waterCover:F1} s");
        Route(lower, 98, lower.Length - 1, true);
        Go(0, 7.96f, "出口铁栅");
        Aim(IronBars + Vector3.up * 1.15f);
        Check(focus == Focus.Bars, "对准出口铁栅");
        UseNow();
        Check(journey.grille && book.Has("R11-A"), "撬开铁栅");
        // 在同一结算灯实际检查读卷前后的菜单。仅持有卷宗不能解锁真结局。
        Check(AtLamp && !book.CanTrue && !book.IsRead("R15-B"), "未读卷宗不得结算真结局");
        Aim(FinalLight + Vector3.up * 1.2f);
        UseNow();
        Check(mode == ScreenMode.Settlement && finalChoice && Array.IndexOf(MenuChoices(), "带上童鞋离开") < 0,
              "未读卷宗时不显示真结局选项");
        Activate("暂时离开");
        Check(mode == ScreenMode.Playing, "退出结算后可以继续行动");
        float arrival = journey.seconds;
        for (int i = 0; i < 900 && (!safeRead || sentinels.Awareness >= 30); i++) Simulate(default, TickSeconds);
        report.AppendLine($"{journey.seconds:F1} s　出口铁栅已打开　在终灯等候 {journey.seconds - arrival:F1} s");
        Read("R15-B", 15);
        Check(book.CanTrue && book.Has("R12-B") && book.ReadCount == 3, "童鞋与四条真相齐备");
        Aim(FinalLight + Vector3.up * 1.2f);
        UseNow();
        Check(mode == ScreenMode.Settlement && finalChoice && AtLamp && Array.IndexOf(MenuChoices(), "带上童鞋离开") >= 0,
              "真结局选项出现");
        Activate("带上童鞋离开");
        Check(mode == ScreenMode.Ending && journey.ending == "True", "真结局");
        Check((journey.achieved & (2048|256|128|4|2|1)) == (2048|256|128|4|2|1), "真结局成就与足迹");
        Check(falls == 0 && journey.flips == 0 && journey.captures == 0 && journey.escapes == 0 &&
              journey.visited == (1 << 15) - 1, "十五房连续走通");
        report.AppendLine($"真结局　{journey.seconds:F1} s　15 间房　油灯、撬棍、门闩、水闸、铁栅　失仪 {journey.offences}　被擒 {journey.captures}　翻面 {journey.flips}　跌落 {falls}");
    }
}
