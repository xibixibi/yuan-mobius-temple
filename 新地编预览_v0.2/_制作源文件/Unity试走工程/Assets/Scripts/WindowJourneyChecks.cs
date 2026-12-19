using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

// 普通 Windows Player 逐帧行走。只向游戏内提交移动、视角与按键，不挪动坐标，不触碰系统输入。
// 使用正式画布、声部、存盘路径逻辑和帧步进。测试记录与存档均留在报告目录。
public sealed partial class LoopWalker
{
    bool liveJourney;
    double previousFrame;
    int lastRoom = -1, actions, baselineGC, renderedFrames, journeyPictures;
    double pictureAt;
    string pictureName, pictureDir;
    readonly List<float> liveIntervals = new List<float>(32000);

    // 使用寻路箭头和相同的控制器。每个显示帧只产生一次按键前沿。
    bool FollowOneFrame(float dt, Action<string> log = null)
    {
        var next = guide.Next(transform.position,room,journey.back,journey.blocked,journey.stairUnlocked,
                              LampCollected,book.Has("R12-B"));
        var delta = next - transform.position;
        float heading = Mathf.Atan2(delta.x,delta.z)*Mathf.Rad2Deg;
        float turn = Mathf.DeltaAngle(transform.eulerAngles.y,heading);
        var cmd = new Command {
            look = new Vector2(Mathf.Clamp(turn,-245*dt,245*dt),Mathf.Clamp(-pitch,-130*dt,130*dt)),
            move = Mathf.Abs(turn) <= 44 && !guide.AtTarget ? Vector2.up : Vector2.zero
        };
        if (!guide.AtTarget)
        {
            AdvancePlayerFrame(cmd,dt);
            return false;
        }
        if (guide.TargetName == "油灯")
        {
            float tilt = -Mathf.Asin((next-cam.position).normalized.y)*Mathf.Rad2Deg;
            cmd.look.y = Mathf.Clamp(tilt-pitch,-130*dt,130*dt);
            if (Mathf.Abs(turn) > 2 || Mathf.Abs(tilt-pitch) > 2)
            {
                AdvancePlayerFrame(cmd,dt);
                return false;
            }
        }
        cmd.press = cmd.hold = true;
        string expected = actions == 1 ? "油灯" : actions == 3 ? "结算灯" : "门闩";
        Check(guide.TargetName == expected, "按路线顺序抵达 " + expected);
        AdvancePlayerFrame(cmd,dt);
        bool ok = actions == 0 ? journey.blocked && !journey.stairUnlocked :
                  actions == 1 ? book.Has("R09-A") :
                  actions == 2 ? journey.stairUnlocked && T.unlocked :
                  actions == 3 && mode == ScreenMode.Settlement && finalChoice;
        Check(ok, "按 E 完成 " + expected);
        if (log != null)
        {
            string action = actions == 0 ? "查看门闩" : actions == 1 ? "拿到油灯" :
                            actions == 2 ? "拨开门闩" : "触碰结算灯";
            log("E　" + action + "　" + transform.position.ToString("F2"));
        }
        return ++actions == 4;
    }

    void FramePaceChecks()
    {
        foreach (int frequency in new[] { 30,60,144,0 })
        {
            StartJourney();
            actions = falls = 0;
            int frames = 0;
            // 最后一项混合 16–120 Hz，并且周期性模拟一次 100 ms 的长帧。
            while (journey.seconds < 250 && change == Change.None && mode == ScreenMode.Playing && !rites.InSub)
            {
                ++frames;
                float dt = frequency > 0 ? 1f/frequency : frames%97 == 0 ? .1f :
                           frames%7 == 0 ? 1f/16 : frames%3 == 0 ? 1f/30 : 1f/120;
                if (FollowOneFrame(dt)) break;
            }
            string pace = frequency == 0 ? "变帧长含 100 ms" : frequency+" Hz";
            Check(actions==4 && mode==ScreenMode.Settlement && finalChoice && journey.stairUnlocked &&
                  journey.flips==0 && journey.captures==0 && falls==0, pace+" 连续一圈");
            Activate("继续下一圈");
            FinishTransition();
            Check(room==0 && journey.back && journey.circles==1 && journey.flips==1 && book.Has("R09-A") &&
                  T.unlocked && !rites.InSub, pace+" 翻面后保留门闩和油灯");
            report.AppendLine($"{pace}　{frames} 帧　{journey.seconds:F1} 秒　失仪 {journey.offences}　被擒 {journey.captures}　跌落 {falls}");
        }
    }

    void PlanPicture(string name, float after)
    {
        pictureAt = Time.realtimeSinceStartupAsDouble + after;
        pictureName = name;
    }

    // 隐藏窗口时操作系统可能不刷新交换链。显式提交每一帧，定时读回沿途画面。
    void RenderJourneyFrame()
    {
        if (!surface)
        {
            surface = RenderTexture.GetTemporary(Screen.width,Screen.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            request = new RenderPipeline.StandardRequest { destination = surface };
        }
        Canvas.ForceUpdateCanvases();
        RenderPipeline.SubmitRenderRequest(view,request);
        ++renderedFrames;
        if (pictureName == null || Time.realtimeSinceStartupAsDouble < pictureAt) return;
        const int w = 640, h = 360;
        var previous = RenderTexture.active;
        var copy = RenderTexture.GetTemporary(w,h,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
        var preview = new Texture2D(w,h,TextureFormat.RGB24,false);
        try
        {
            Graphics.Blit(surface,copy);
            RenderTexture.active = copy;
            preview.ReadPixels(new Rect(0,0,w,h),0,0,false);
            var bytes = preview.EncodeToJPG(90);
            if (bytes.Length < 5200) throw new InvalidDataException("画面数据不足 " + pictureName);
            File.WriteAllBytes(Path.Combine(pictureDir,$"{journeyPictures:00}_{pictureName}.jpg"),bytes);
            ++journeyPictures;
            pictureName = null;
        }
        finally
        {
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(copy);
            Destroy(preview);
        }
    }

    readonly double[] stagePeaks = new double[7];

    void WalkDesktopCircuit(float dt)
    {
        double now = Time.realtimeSinceStartupAsDouble;
        if (!liveStarted)
        {
            liveStart = now;
            liveStarted = testingDisk = true;
            Check(!Application.isBatchMode && mode == ScreenMode.Title && !ui.Overlay, "须从普通进程标题开始并开启逐帧渲染");
            pictureDir = Path.Combine(Path.GetDirectoryName(Path.GetFullPath(liveFile)),"route");
            Directory.CreateDirectory(pictureDir);
            PlanPicture("标题",.25f);
            File.WriteAllText(liveFile,$"Windows 连续实走　{Application.unityVersion}　{SystemInfo.graphicsDeviceName}　{SystemInfo.graphicsDeviceType}　{Screen.width} × {Screen.height}\n");
        }
        if (previousFrame > 0 && liveStep < stagePeaks.Length)
            stagePeaks[liveStep] = Math.Max(stagePeaks[liveStep], (now-previousFrame)*1000);
        double interval = (now-previousFrame)*1000;
        previousFrame = now;
        double elapsed = now - liveStart;
        if (elapsed > 320) throw new TimeoutException("实走超时 " + Diagnostic());
        liveSince += dt;
        void Log(string value)
        {
            string line = $"{elapsed:F2} 秒　{value}";
            File.AppendAllText(liveFile,line+"\n",Encoding.UTF8);
            Debug.Log("JOURNEY " + line);
        }
        void Next(string text) { Log(text); liveStep++; liveSince = 0; }
        switch (liveStep)
        {
            case 0:
                TitleCamera();
                if (liveSince < .5f || sound.ClipCount < 23 || guiFrames < 5) return;
                settings.assist = true;
                Activate("开始旅程");
                Check(mode == ScreenMode.Memory && InMovie, "开场");
                PlanPicture("回忆",3.6f);
                Next("开始旅程");
                return;
            case 1:
                UpdateStory(dt);
                if (mode == ScreenMode.Memory) return;
                Check(room == 0 && mode == ScreenMode.Playing && !saveFailed && disk.Load()?.saveReason == "寝殿", "寝殿初始记录");
                Next("操作起点");
                baselineGC = GC.CollectionCount(0);
                return;
            case 2:
                if (lastRoom < 0) Log($"入场首帧 {interval:F2} ms");
                else liveIntervals.Add((float)interval);
                if (lastRoom != room)
                {
                    lastRoom = room;
                    PlanPicture(level.rooms[room].name,1.5f);
                    Log(level.rooms[room].name + "　" + transform.position.ToString("F2"));
                }
                if (journey.flips != 0 || falls != 0 || rites.InSub || saveFailed)
                    throw new InvalidOperationException("连续行走中发生非预期翻面、跌落、掉回或存档失败 " + Diagnostic());
                if (FollowOneFrame(dt,Log))
                {
                    Check(journey.captures == 0 && liveIntervals.Count >= 1000 && !saveFailed, "有效首圈");
                    int collections = GC.CollectionCount(0)-baselineGC;
                    liveIntervals.Sort();
                    float Quantile(float value) => liveIntervals[Mathf.CeilToInt(value*liveIntervals.Count)-1];
                    Log($"首圈移动　{journey.seconds:F1} 秒　{CountBits(journey.visited)} 间房　失仪 {journey.offences}　被擒 {journey.captures}　跌落 {falls}");
                    Log($"共 {liveIntervals.Count} 帧　帧间隔毫秒　P50 {Quantile(.5f):F2}　P95 {Quantile(.95f):F2}　P99 {Quantile(.99f):F2}　最大 {Quantile(1):F2}　GC {collections}");
                    Next("抵达月光井");
                }
                return;
            case 3:
                if (liveSince < .9f) return;
                Activate("结算");
                Check(mode == ScreenMode.Ending && InMovie && journey.ending == "B" && disk.Load()?.ending == "B", "结局与存档");
                PlanPicture("溪谷",4.9f);
                Next("结局 B");
                return;
            case 4:
                UpdateStory(dt);
                if (InMovie || liveSince < ExitLength+1) return;
                Activate("再走一圈");
                Check(mode == ScreenMode.Playing && change == Change.Continue, "下一圈");
                PlanPicture("反面寝殿",1.85f);
                Next("继续下一圈");
                return;
            case 5:
                AdvancePlayerFrame(default,dt);
                if (change != Change.None || liveSince < 2) return;
                Check(journey.back && journey.circles == 1 && journey.flips == 1 && room == 0 &&
                      journey.stairUnlocked && book.Has("R09-A") && !saveFailed, "反面保留油灯和门闩");
                FocusChanged(false);
                Activate("返回标题");
                Check(mode == ScreenMode.Title && resume != null && resume.circles == 1, "回标题读盘");
                Activate("继续旅程");
                Check(journey.back && journey.flips == 1 && T.unlocked && book.Has("R09-A") && shrine == 0, "续玩反面");
                Next("反面寝殿　重返标题并续玩通过");
                return;
            case 6:
                AdvancePlayerFrame(default,dt);
                if (liveSince < .6f) return;
                Log($"分段最长帧间隔（毫秒）　回忆 {stagePeaks[1]:F2}　首圈含入场 {stagePeaks[2]:F2}　结局 {stagePeaks[4]:F2}　翻面 {stagePeaks[5]:F2}　续玩 {stagePeaks[6]:F2}");
                Check(renderedFrames >= 1000 && renderedFrames == guiFrames && journeyPictures >= 16, "完整画面提交和沿途采样");
                Log($"通过　断言 {testChecks}　已绘制 {renderedFrames} 帧　沿途画面 {journeyPictures} 张");
                Debug.Log("TEMPLE_JOURNEY " + testChecks + " checks");
                liveStep++;
                Application.Quit();
                return;
        }
    }
}
