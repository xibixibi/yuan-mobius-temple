using System;
using UnityEngine;

public sealed partial class LoopWalker
{
    // 每项只在准备阶段摆放角色。响应阶段完全经过正式 Update 也调用的 Simulate。
    void HazardChecks()
    {
        foreach (bool back in new[] { false, true })
        {
            NewScenario(back);
            SetupAt(new Vector3(0,13,-8.5f),180);
            book.Pickup("R01-B");
            int n = journey.flips;
            for (int i=0; i<1250 && !rites.Locked; ++i) Simulate(default, TickSeconds);
            Check(rites.Locked && journey.offences == 3 && change == Change.None && rites.Highlight.Length > 0,
                "停留违例三次高亮");
            int count = 0;
            while (count < 85 && change == Change.None) { Simulate(default, TickSeconds); count++; }
            Check(count == 75 && change == Change.BrokeRule, "第三次失仪应高亮 1.5 秒再翻面 " + count);
            FinishTransition();
            Check(journey.flips == n + 1 && journey.back != back && shrine == 0 && rites.Faults == 0 &&
                book.Has("R01-B") && journey.captures == 0 && stamina == 100, "失仪返回与物品保留");

            NewScenario(back);
            SetupAt(T.Mir(new Vector3(-4.6f,8,-54.1f)), 0);
            journey.anchor = 1;
            book.Pickup("R09-B");
            float highest = 0;
            for (int step=0; step<1500 && change == Change.None; step++)
            {
                // 始终留在巡逻线上，主动回头面对正在接近的守卫。
                float look = 0;
                if (sentinels.Awareness > 1)
                {
                    var delta = sentinels.Threat - transform.position;
                    look = Mathf.DeltaAngle(transform.eulerAngles.y, Mathf.Atan2(delta.x, delta.z) * Mathf.Rad2Deg);
                }
                Simulate(new Command { look = new Vector2(look, -pitch) }, TickSeconds);
                highest = Mathf.Max(highest, sentinels.Awareness);
            }
            Check(change == Change.Caught && highest >= 99 && journey.captures == 1, "保持目视触发被擒");
            FinishTransition();
            Check(shrine == 1 && journey.flips == n + 1 && room == 2 && sentinels.Awareness < 1 &&
                journey.back != back && book.Has("R09-B") && stamina == 100 && !hidden, "被擒结账顺序");
            for (int i=0; i<1000; ++i) Simulate(default, TickSeconds);
            Check(change == Change.None && journey.captures == 1 && shrine == 1, "灯龛中二十秒安全");

            NewScenario(back);
            SetupAt(T.Mir(new Vector3(-4.35f,13,-10.9f)));
            Simulate(default, TickSeconds);
            Check(hideLabel.Length > 0 && !hidden, "藏点可用");
            Simulate(new Command { hide = true }, TickSeconds);
            Vector3 old = transform.position;
            for (int i=0;i<50;i++) Simulate(new Command { move=Vector2.up }, TickSeconds);
            Check(hidden && crouching && safeRead && HorizontalDistance(old,transform.position) < .02f, "藏身中禁止移动");
            Simulate(new Command { hide = true }, TickSeconds);
            Check(!hidden && change == Change.None, "主动离开藏点");

            NewScenario(back);
            SetupAt(T.Mir(new Vector3(0,0,-117.2f)), 180);
            UseNow();
            Check(T.unlocked, "大厅侧拨闩");
            WalkTo(new Vector3(0,0,-108.42f), true, "回仪轨钟");
            Aim(ClockCenter + Vector3.up * 1.4f);
            Check(focus == Focus.Clock, "早退结算钟可交互");
            UseNow();
            Check(mode == ScreenMode.Settlement && !finalChoice, "非最终结算");
            Activate("离开仪轨钟");
            Check(mode == ScreenMode.Playing && journey.flips == n, "可反悔");
            UseNow();
            Activate("提前结算");
            Check(mode == ScreenMode.Ending && journey.ending == "A" &&
                Array.IndexOf(MenuChoices(), "再走一圈") == -1, "提前结算不得跳圈");
            Activate("回到灯龛");
            Check(mode == ScreenMode.Playing && journey.circles == 0 && journey.flips == n && T.unlocked &&
                shrine >= 0, "返回原面灯龛，不能在非灯龛免费翻面");
            report.AppendLine((back ? "反面" : "正面") + "　失仪锁定、被擒、圣域、藏身、提前结算和返回均通过");
        }
    }

    void LoopRecoveryChecks()
    {
        int completed = 0;
        foreach (bool back in new[] { false, true })
        foreach (int i in RiteTests.Rooms)
        {
            NewScenario(back);
            if (i == 3) book.Pickup("R11-A");
            book.Pickup("R01-B");
            var entry = RiteTests.Approach(i, back);
            SetupAt(entry[0]);
            if (i == 2) Resize(true);
            Route(entry,1,entry.Length-1,true,true);
            FinishTransition();
            Check(rites.InSub && rites.Room == i, "触发子环 " + i);
            int before = journey.flips;
            for (int fall=1; fall<=5; fall++)
            {
                Show(ScreenMode.Pause);
                Activate("回到灯龛");
                Check(mode == ScreenMode.Confirm, "掉回必须确认");
                Activate("回到灯龛");
                Check(change == Change.Local && localEvent.action == RiteAction.Drop && localEvent.fifth == (fall == 5),
                    "房间掉回 " + fall);
                FinishTransition();
                Check(rites.InSub && journey.flips == before && journey.back == back && stamina == 100 &&
                    rites.Faults == 0 && rites.Drops == fall % 5 && book.Has("R01-B"), "子环掉回保留状态");
                Check(T.IsBack(i) == (fall == 5 ? back : !back) && rites.Dirt == (fall == 5 ? 1 : 0), "第五次恢复主面并附着污迹");
            }
            WalkTo(rites.Goal,true,"第五次掉回后抵达光印");
            if (crouching == rites.Kneel) Simulate(new Command { toggleCrouch = true }, TickSeconds);
            for (int j=0;j<100 && change==Change.None;++j) Simulate(default, TickSeconds);
            Check(change == Change.Local && localEvent.action == RiteAction.Reverse, "低环幅后可走反规");
            FinishTransition();
            Check(!rites.InSub && T.IsBack(i) == back && journey.secrets == 1 && falls == 0 && journey.flips == before,
                "重置子环后安全退出");
            completed++;
        }
        report.AppendLine($"五次连续掉回后反规离开 {completed} 组，含正反两面。");
    }
}
