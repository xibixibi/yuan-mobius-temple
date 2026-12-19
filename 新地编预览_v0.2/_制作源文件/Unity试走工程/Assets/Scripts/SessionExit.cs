using UnityEngine;

public sealed partial class LoopWalker
{
    ScreenMode beforeWarning;
    bool requestedExit, leaving;

    // 玩家切出窗口时可以立刻暂停。此时离开游戏仍须兑现已经做出的结算选择和失败结果。
    bool PrepareToLeave(bool quitting)
    {
        if (leaving || !activeRun || rites == null || book == null) return true;
        var old = mode == ScreenMode.WriteIssue ? beforeWarning : mode;
        if (rites.Locked && change == Change.None)
            HandleRule(rites.Tick(new RiteInput { room = room, dt = 1.51f }));
        if (change != Change.None)
            AdvanceTransition(transitionLeft + .01f);
        if (mode != old) Show(old);
        Save(old == ScreenMode.Ending ? "结局" : quitting ? "离开" : "返回标题");
        if (!saveFailed) return true;
        beforeWarning = old;
        requestedExit = quitting;
        Show(ScreenMode.WriteIssue);
        return false;
    }

    void LeaveGame(bool quitting, bool abandon = false)
    {
        if (!abandon && !PrepareToLeave(quitting)) return;
        if (quitting)
        {
            leaving = true;
            Application.Quit();
        }
        else ToTitle();
    }

    bool WantsToQuit() => automated || leaving || PrepareToLeave(true);

    void DrawSaveIssue()
    {
        bool reading = mode == ScreenMode.ReadIssue;
        float y = height*.5f - 241;
        Block(0,0,width,height,Alpha(ink,.91f));
        Paint(sealIcon,width*.5f-39,y,78,78,coral);
        Center(reading ? "暂时无法读取旅程" : "这一次进度还没有保存",y+91,970,67,36,ivory,titleFont);
        Center(reading ? "存档可能正在同步，或当前没有读取权限。\n原有记录已保留。请稍候重试，或先退出游戏。" :
            "请检查剩余磁盘空间和存档目录的写入权限，再试一次。\n直接离开会丢失上次成功存档之后的进度。",
            y+182,954,88,22,pearl);
        Rule(width*.5f-196,y+298,392,Alpha(coral,.5f));
        MenuList(width*.5f-195,y+325,390,54,true);
    }
}
