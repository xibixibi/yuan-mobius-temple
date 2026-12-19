using System;
using System.IO;
using UnityEngine;

// 非 batchmode 启动核对。保留屏幕叠加 Canvas、Unity 音频和逐帧生命周期。
// 隐藏窗口不操作桌面，所有输入脚本使用本次进程的命令对象。永远不读取玩家存档。
public sealed partial class LoopWalker
{
    string liveFile;
    int liveStep;
    float liveSince;
    double liveStart;
    bool liveStarted;

    void CheckDesktop(float dt)
    {
        if (!liveStarted)
        {
            liveStarted = true;
            liveStart = Time.realtimeSinceStartupAsDouble;
            Check(!Application.isBatchMode && mode == ScreenMode.Title, "普通玩家进程启动");
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(liveFile)));
            testingDisk = true;
            ReadKeys();
        }
        liveSince += dt;
        double elapsed = Time.realtimeSinceStartupAsDouble - liveStart;
        if (elapsed > 52) throw new TimeoutException("桌面启动验证超时。步骤 " + liveStep + " 音频 " + sound?.ClipCount);
        void Advance()
        {
            Debug.Log("DESKTOP " + liveStep + " " + mode + " " + elapsed.ToString("F2") + "s");
            liveSince = 0;
            liveStep++;
        }
        switch (liveStep)
        {
            case 0:
                TitleCamera();
                if (liveSince < .5f || guiFrames < 5 || (sound.ClipCount < 23 && elapsed < 12)) return;
                Check(sound.ClipCount == 23 && sound.BedCount == 6, "播放器音乐和音效初始化");
                Check(guiFrames > 0 && ui.Overlay, "桌面叠加界面");
                Activate("开始旅程");
                Check(mode == ScreenMode.Memory && memory != null, "新游戏过场");
                Advance();
                break;
            case 1:
                UpdateStory(dt);
                if (mode == ScreenMode.Memory) return;
                Check(mode == ScreenMode.Playing && memory == null && room == 0 && capsule.enabled, "自然播放开场后可控制");
                Check(!saveFailed && disk.Load()?.saveReason == "寝殿", "新游戏自动存档");
                Advance();
                break;
            case 2:
                for (int i=0;i<4;i++) Simulate(new Command { move = Vector2.up },dt*.25f);
                if (liveSince < 1.05f) return;
                Check(HorizontalDistance(transform.position,level.rooms[0].Start) > 1 && falls == 0, "可行走");
                OpenBook(0);
                Advance();
                break;
            case 3:
                if (liveSince < .35f) return;
                Check(mode == ScreenMode.Bag, "逐帧行囊");
                CloseBook();
                Show(ScreenMode.Pause);
                Activate("设置");
                Advance();
                break;
            case 4:
                if (liveSince < .25f) return;
                Check(mode == ScreenMode.Options, "设置");
                Activate("返回");
                Activate("返回标题");
                Check(!saveFailed && mode == ScreenMode.Title && disk.Load()?.saveReason == "返回标题", "手动离开存档");
                Check(resume != null && resume.saveReason == "返回标题", "标题按正式入口重读主档");
                Advance();
                break;
            case 5:
                if (liveSince < .4f) return;
                Check(MenuChoices()[0] == "继续旅程", "存在可续玩存档");
                Activate("继续旅程");
                Check(mode == ScreenMode.Playing && shrine == 0 && journey.seconds > 1, "续玩到最近灯龛");
                Advance();
                break;
            case 6:
                Simulate(default,dt);
                if (liveSince < .35f) return;
                string evidence = $"桌面玩家进程　断言 {testChecks}　界面帧 {guiFrames}　{Screen.width} x {Screen.height}\n" +
                    $"音频 {sound.ClipCount} 条　环境层 {sound.BedCount} 条　采样 {AudioSettings.outputSampleRate} Hz\n" +
                    "标题、自然播放回忆、移动、行囊、暂停、设置、回标题、存档续玩通过。程序内静音，无系统输入注入。\n";
                File.WriteAllText(liveFile, evidence);
                Debug.Log("TEMPLE_DESKTOP " + testChecks + " checks");
                Advance();
                Application.Quit();
                break;
        }
    }
}
