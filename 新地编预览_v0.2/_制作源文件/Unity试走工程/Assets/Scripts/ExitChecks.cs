using System.IO;
using UnityEngine;

public sealed partial class LoopWalker
{
    void ExitFlowChecks()
    {
        var normal = disk;
        string folder = Path.Combine(Path.GetDirectoryName(reportFile),"test-save","exitflow");
        disk = new MoonSave(folder);
        try
        {
            using (disk.AcquireSession())
            {
                bool denied = false;
                try { using (new MoonSave(folder).AcquireSession()) {} }
                catch (IOException) { denied = true; }
                Check(denied, "同一存档不能打开第二个可写会话");
            }
            using (disk.AcquireSession()) Check(true,"退出后旧锁不阻断新会话");
            testingDisk = true;

            StartJourney();
            book.Pickup("R09-A");
            Check(book.Drop("R09-A") && LampCollected, "放下灯后已领状态保留");
            SetupAt(new Vector3(2.72f,3.2f,-51.84f));
            Check(!Objective().Contains("接过") && Objective().Contains("南面"),"放下油灯不得指向空灶台");
            FollowHint("放下油灯也能按 Q 出厨房",9,"",false);
            book.Pickup("R09-A");
            SetupAt(Respawn[0]);
            Check(book.Store("R09-A") && LampCollected, "寄存不重置油灯引导");
            SetupAt(new Vector3(2.72f,3.2f,-51.84f));
            Check(Objective().Contains("寄存"),"告知玩家灯的去向");
            FollowHint("寄存油灯也能按 Q 出厨房",9,"",false);

            SetupAt(new Vector3(0,-9,-10.7f));
            Simulate(default,TickSeconds);
            UseNow();
            Check(mode == ScreenMode.Settlement && finalChoice, "触碰结算灯");
            Activate("继续下一圈");
            Simulate(default,TickSeconds);
            FocusChanged(false);
            Check(mode == ScreenMode.Pause && change == Change.Continue, "在主环白场内失焦自动暂停");
            Activate("返回标题");
            var record = disk.Load();
            Check(mode == ScreenMode.Title && record != null && record.circles == 1 &&
                record.back && record.flips == 1 && record.anchor == 0, "离开前完成下一圈结算");
            StartJourney(record);
            Check(book.IsStored("R09-A") && shrine == 0 && journey.back, "再开档不丢存放状态");
            SetupAt(new Vector3(0,13,-8.5f));
            for (int i=0;i<1250 && !rites.Locked;++i) Simulate(default,TickSeconds);
            Check(rites.Locked && change == Change.None, "失仪进入锁定");
            FocusChanged(false);
            Activate("返回标题");
            record = disk.Load();
            Check(record.flips == 2 && !record.back && record.offences >= 3, "失焦不能跳过待处理失仪");
            StartJourney(record);
            BeginTransition(Change.Caught);
            FocusChanged(false);
            Check(PrepareToLeave(true) && disk.Load().flips == 3, "被擒时关窗仍须结账");

            StartJourney();
            string blocked = Path.Combine(folder,"moon-v3.json.write");
            using (new FileStream(blocked,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            {
                finalChoice = true;
                Settle(false);
                Check(saveFailed && mode == ScreenMode.Ending, "结局保存失败仍可查看");
                Activate("返回标题");
                Check(mode == ScreenMode.WriteIssue && activeRun,"写入失败需要明确处理");
                Activate("取消离开");
                Check(mode == ScreenMode.Ending,"取消不丢当前结局");
                Activate("返回标题");
            }
            Activate("重试保存");
            record = disk.Load();
            Check(record != null && record.ending == "B" && (record.achieved & 1024) != 0 &&
                mode == ScreenMode.Title,"重试成功后结局保留");
            using (new FileStream(Path.Combine(folder,"moon-v3.json"),FileMode.Open,FileAccess.ReadWrite,FileShare.None))
            {
                ToTitle(true);
                Check(mode == ScreenMode.ReadIssue && resume == null && disk.ReadBlocked &&
                      MenuChoices().Length == 2 && MenuChoices()[0] == "重试读取", "读取被占用，只能重试或离开");
                Activate("重试读取");
                Check(mode == ScreenMode.ReadIssue && !disk.Save(record), "占用未解除时禁止写入或开始新旅程");
            }
            Activate("重试读取");
            Check(!disk.ReadBlocked && mode == ScreenMode.Title && resume?.ending == "B" &&
                  MenuChoices()[0] == "继续旅程", "重试后仍能看到最新结局");
            report.AppendLine("单档会话互斥、主档独占与解除、油灯寄存及放下、失焦翻面、失仪、被擒、结局写入失败与重试通过。");
        }
        finally
        {
            testingDisk = false;
            disk = normal;
        }
    }
}
