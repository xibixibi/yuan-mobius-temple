using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

public sealed partial class LoopWalker
{
    void ScoreChecks()
    {
        var cues = new HashSet<string>();
        int loops = 0;
        long samples = 0;
        foreach (var take in TempleScore.Render())
        {
            Check(cues.Add(take.name), "重复音色 " + take.name);
            var data = take.pcm;
            Check(data.Length >= 256 && data.Length % 2 == 0, "立体声 " + take.name);
            samples += data.Length;
            double power = 0;
            float peak = 0;
            for (int i = 0; i < data.Length; i++)
            {
                peak = Math.Max(peak, Math.Abs(data[i]));
                power += data[i] * data[i];
            }
            Check(peak < .98f && power / data.Length > 1e-9, "音色无效 " + take.name);
            if (take.loop) loops++;
        }
        foreach (var id in new[] { "title", "select", "step", "wet", "run", "enter", "error", "breath", "secret",
            "reverse", "ending", "bell", "hide", "latch", "kindle", "pickup", "caught", "sluice" })
            Check(cues.Contains(id), "音频事件未接入 " + id);
        report.AppendLine($"声音 {cues.Count} 条，{loops} 条循环，双声道合计 {samples} 个样本。");
    }

    void MenuChecks()
    {
        NewScenario();
        float time = journey.seconds;
        Show(ScreenMode.Pause);
        Simulate(new Command { move = Vector2.up }, 1);
        Check(time == journey.seconds && mode == ScreenMode.Pause, "暂停冻结时间");
        Activate("旅程记录");
        Check(mode == ScreenMode.Journal && MeritMask() == 0, "新旅程记录");
        Activate("返回");
        Activate("操作说明");
        Check(mode == ScreenMode.Controls && previousMenu == ScreenMode.Pause, "操作说明入口");
        Activate("返回");
        Activate("设置");
        Check(mode == ScreenMode.Options && optionIndex == 0, "设置入口");
        OptionInput(0, -1, false);
        Check(Mathf.Abs(settings.volume-.65f) < .001f, "键盘音量");
        OptionInput(1,0,false);
        OptionInput(1,0,false);
        OptionInput(0,1,false);
        Check(settings.fieldOfView == 69, "键盘视野");
        for (int i=0;i<3;++i) OptionInput(1,0,false);
        OptionInput(0,0,true);
        Check(settings.gentleMotion, "减少晃动");
        for (int i=0;i<4;++i) OptionInput(1,0,false);
        OptionInput(0,1,false);
        Check(settings.assist, "常显指针");
        OptionInput(1,0,false);
        testingDisk = true;
        try { OptionInput(0,0,true); }
        finally { testingDisk = false; }
        var saved = disk.LoadSettings(null);
        Check(mode == ScreenMode.Pause && saved.fieldOfView == 69 && saved.gentleMotion && saved.assist &&
            Mathf.Abs(saved.volume - .65f) < .001f, "设置独立持久化");
        Activate("回到灯龛");
        Check(mode == ScreenMode.Confirm && confirmFromPause, "回灯龛需要确认");
        Activate("取消");
        Check(mode == ScreenMode.Pause && journey.flips == 0, "取消保持原地");
        Activate("继续");
        OpenBook(0);
        Check(mode == ScreenMode.Bag, "行囊入口");
        CloseBook();
        Check(mode == ScreenMode.Playing && !crouching, "合上行囊");
        SetupAt(new Vector3(1.28f,13,-12.9f),151);
        Aim(T.Sign(0).position + Vector3.up*1.1f);
        UseNow();
        Check(mode == ScreenMode.Inscription && rites.Rules.Length > 0, "阅读仪轨牌");
        Activate("合上戒文");
        Check(mode == ScreenMode.Playing, "合上戒文");
        Show(ScreenMode.Pause);
        Activate("返回标题");
        Check(!activeRun && mode == ScreenMode.Title && rites == null && book == null, "标题释放前局");
        settings = new TempleSettings();
        Activate("开始旅程");
        Check(activeRun && mode == ScreenMode.Playing && journey.circles == 0 && !T.back, "从头开始");
        report.AppendLine("标题、设置键盘、说明、暂停、确认、行囊、仪轨牌和重新开始完成。");
    }

    void CorruptionChecks()
    {
        var before = disk;
        string folder = Path.Combine(Path.GetDirectoryName(reportFile), "test-save", "interruption");
        disk = new MoonSave(folder);
        try
        {
            NewScenario();
            var state = journey;
            string slot = Path.Combine(folder,"moon-v3.json");
            state.saveReason = "最后一次完整写入";
            Check(disk.Save(state), "基准存档");
            string json = JsonUtility.ToJson(state);
            state.relics.items[1].id = state.relics.items[0].id;
            Check(!state.Valid() && !disk.Save(state), "重复道具不覆盖好档");
            Check(disk.Load()?.saveReason == "最后一次完整写入", "未损坏好档");
            File.WriteAllText(slot + ".bak", json);
            File.WriteAllText(slot, JsonUtility.ToJson(state));
            Check(disk.Load() != null && disk.Recovered, "语法正确但语义错误的主档回退");
            var broken = JsonUtility.FromJson<JourneyState>(json);
            broken.rites.draws = new int[0];
            Check(!broken.Valid(), "缺少仪轨历史");
            broken = JsonUtility.FromJson<JourneyState>(json);
            broken.relics.items[0].point = new Vector3(float.NaN,0,0);
            Check(!broken.Valid(), "非法坐标");
            var newer = JsonUtility.FromJson<JourneyState>(json);
            newer.saveReason = "中断前的新记录";
            File.WriteAllText(slot + ".new", JsonUtility.ToJson(newer));
            var rescue = disk.Load();
            Check(rescue?.saveReason == newer.saveReason && disk.Recovered, "中断时临时文件优先于备份");
            Check(disk.Save(rescue) && File.ReadAllText(slot + ".bak") == json, "恢复时保留旧的有效备份");
            // 主档内容完好，但云同步程序正独占文件。此时不能悄悄读到旧备份。
            using (new FileStream(slot,FileMode.Open,FileAccess.ReadWrite,FileShare.None))
            {
                Check(disk.Load() == null && !disk.Recovered, "主档被占用时不可载入较旧的备份");
            }
            Check(!disk.Save(JsonUtility.FromJson<JourneyState>(json)), "恢复读取以前禁止覆盖主档");
            Check(disk.Load()?.saveReason == newer.saveReason && !disk.Recovered, "解除读取占用后恢复最新记录");
            File.WriteAllText(slot + ".new", "{");
            Check(disk.Load()?.saveReason == newer.saveReason && !disk.Recovered, "忽略残缺临时文件");
            File.WriteAllText(slot, "{");
            File.WriteAllText(slot+".bak", "{");
            File.WriteAllText(slot+".new", json);
            var single = disk.Load();
            Check(single != null && disk.Recovered, "仅有新记录可恢复");
            using (new FileStream(slot+".write",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            {
                Check(!disk.Save(single) && File.ReadAllText(slot+".new") == json, "再写失败也不可破坏唯一可用记录");
            }
            Check(disk.Save(single) && disk.Load() != null && !disk.Recovered, "解除占用后可重试");
            report.AppendLine("异常道具、残缺规则、非法落点、写入中断和备份保全已验证。");
        }
        finally { disk = before; }
    }
}
