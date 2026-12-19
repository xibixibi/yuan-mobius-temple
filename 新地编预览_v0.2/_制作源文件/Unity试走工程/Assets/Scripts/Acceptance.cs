using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;

// 只有明确的验收命令行参数能到达这里，测试盘与玩家目录隔离。
public sealed partial class LoopWalker
{
    const float TickSeconds = .02f;
    int falls, testChecks, lastTestRoom = -1, testErrors;
    bool testingDisk;
    StringBuilder report;
    string reportFile;

    void RunAcceptance(string target, string suite)
    {
        reportFile = Path.GetFullPath(target);
        Directory.CreateDirectory(Path.GetDirectoryName(reportFile));
        report = new StringBuilder();
        report.AppendLine("圆 · 莫比乌斯环　v0.3　Unity " + Application.unityVersion);
        var watch = System.Diagnostics.Stopwatch.StartNew();
        void Run(string id, Action action)
        {
            if (suite != "all" && suite != id) return;
            try
            {
                report.AppendLine("—— " + id + " ——");
                action();
                report.AppendLine("通过　" + id);
            }
            catch (Exception error)
            {
                testErrors++;
                report.AppendLine("失败　" + id + "　" + error);
            }
            File.WriteAllText(reportFile, report.ToString(), Encoding.UTF8);
        }
        Run("geometry", GeometryChecks);
        Run("systems", SystemChecks);
        Run("subloops", SubloopChecks);
        Run("hazards", HazardChecks);
        Run("recovery", LoopRecoveryChecks);
        Run("audio", ScoreChecks);
        Run("menus", MenuChecks);
        Run("corruption", CorruptionChecks);
        Run("save", SaveChecks);
        Run("circuit", CircuitChecks);
        Run("truth", TrueJourneyChecks);
        Run("guide", GuideChecks);
        Run("cadence", FramePaceChecks);
        Run("endurance", EnduranceChecks);
        Run("exitflow", ExitFlowChecks);
        Run("readback", ReadbackCheck);
        if (testChecks == 0) { testErrors++; report.AppendLine("无有效测试　" + suite); }
        report.AppendLine($"验收结束　断言 {testChecks}　失败 {testErrors}　实耗 {watch.Elapsed.TotalSeconds:F2} 秒");
        File.WriteAllText(reportFile, report.ToString(), Encoding.UTF8);
        Debug.Log("TEMPLE_RESULTS " + testErrors + " failures / " + testChecks + " checks");
        Application.Quit(testErrors == 0 ? 0 : 3);
    }

    void Check(bool condition, string what)
    {
        testChecks++;
        if (!condition) throw new InvalidOperationException(what + "　" + Diagnostic());
    }

    string Diagnostic()
    {
        if (journey == null || rites == null) return "";
        return $"房间 {room + 1}　位置 {transform.position:F2}　圈 {journey.circles}　翻面 {journey.flips}　" +
            $"察觉 {sentinels.Awareness:F1}　{sentinels.Status}　失仪 {rites.Faults}　子环 {rites.InSub}　" +
            $"命中 {collision}　交互 {focus} {item}　提示 {message}";
    }

    void NewScenario(bool back = false)
    {
        StartJourney(new JourneyState { back = back, flips = back ? 1 : 0, settings = settings });
        falls = 0;
        lastTestRoom = -1;
    }

    void SetupAt(Vector3 feet, float yaw = 0)
    {
        Place(feet, yaw);
        SetRoom(level.Where(feet));
        for (int i = 0; i < 25; i++) Walk(default, TickSeconds);
        SyncSystems();
        warmup = 0;
    }

    void GeometryChecks()
    {
        int count = 0;
        foreach (bool back in new[] { false, true })
        {
            NewScenario(back);
            for (int i = 0; i < 15; ++i)
            {
                var def = level.rooms[i];
                SetupAt(T.Mir(def.Start));
                Check(capsule.isGrounded && Mathf.Abs(transform.position.y - def.z) < .25f && room == i,
                    def.name + " 落脚");
                count++;
            }
            for (int anchor = 0; anchor < 4; ++anchor)
            {
                journey.anchor = anchor;
                SpawnAtShrine();
                for (int i = 0; i < 45; i++) Walk(default, TickSeconds);
                Check(capsule.isGrounded && CurrentShrine() == anchor, "灯龛复位 " + anchor);
            }
            SetupAt(new Vector3(0, 0, -119.85f));
            for (int i = 0; i < 55; i++) Walk(new Command { move = Vector2.up }, TickSeconds);
            Check(transform.position.z < -118.46f, "锁门阻挡");
            Simulate(new Command { press = true, hold = true }, TickSeconds);
            Check(!T.unlocked && journey.blocked, "楼梯侧不能开闩");
            SetupAt(new Vector3(0, 0, -117.22f), 180);
            Simulate(default, TickSeconds);
            Simulate(new Command { press = true, hold = true }, TickSeconds);
            Check(T.unlocked && journey.stairUnlocked, "大厅侧开闩");
            for (int i = 0; i < 70; ++i) T.AdvanceDoor(TickSeconds);
            Check(T.Opening == 1, "闩门动画");
            int paths = 0;
            foreach (var path in level.paths)
            {
                var points = path.Points().Select(T.Mir).ToArray();
                SetupAt(points[0]);
                Route(points, 1, points.Length - 1, false);
                Check(Mathf.Abs(transform.position.y - points[points.Length - 1].y) < .30f, path.name + " 终点高差");
                paths++;
                if (path.name == "一圈上层" || path.name == "一圈下层" || path.name == "头一回绕路")
                {
                    Route(points, points.Length - 2, 0, false);
                    Check(Mathf.Abs(transform.position.y - points[0].y) < .30f, path.name + " 折返高差");
                    paths++;
                }
            }
            Check(falls == 0, "几何路线不得依赖失足救援");
            report.AppendLine((back ? "反面" : "正面") + $"　15 落脚　4 灯龛　{paths} 条路线　门闩双向验证");
        }
        Check(count == 30, "所有房间");
    }

    void SystemChecks()
    {
        NewScenario();
        report.AppendLine(RiteTests.Run(level));
        report.AppendLine(RelicBook.SelfTest(level));
        foreach (bool back in new[] { false, true })
        {
            NewScenario(back);
            report.AppendLine(sentinels.SelfTest());
            string result = book.CheckReachability(back);
            report.AppendLine(result);
            Check(result.Contains("45/45"), "45 件道具均须可见、可达、可拾取");
        }
        NewScenario();
        SetupAt(new Vector3(0, 8, -83), 180);
        for (int i = 0; i < 235; i++) Walk(new Command { move = Vector2.up, sprint = true }, TickSeconds);
        Check(exhausted && stamina < 10, "短跑耗尽");
        for (int i = 0; i < 210; ++i) Walk(default, TickSeconds);
        Check(stamina == 100 && !exhausted, "体力恢复");
        for (int i = 0; i < 4; ++i)
        {
            SetupAt(T.Mir(Respawn[i]));
            journey.anchor = i;
            int before = journey.flips;
            for (int k = 0; k < 59; k++) Simulate(new Command { hold = true, press = k == 0 }, TickSeconds);
            Check(change == Change.None && before == journey.flips, "提前松开不翻面");
            Simulate(default, TickSeconds);
            for (int k = 0; k < 60; k++) Simulate(new Command { hold = true, press = k == 0 }, TickSeconds);
            Check(change == Change.Shrine, "灯龛长按 1.2 秒");
            FinishTransition();
            Check(shrine == i && journey.flips == before + 1 && journey.Depth == Mathf.Min(3, i + 1) &&
                stamina == 100 && rites.Faults == 0 && journey.circles == 0, "灯龛翻面复位");
            for (int k = 0; k < 80; k++) Simulate(new Command { hold = true }, TickSeconds);
            Check(change == Change.None && journey.flips == before + 1, "长按不连发");
            Simulate(default, TickSeconds);
        }
        NewScenario();
        SetupAt(new Vector3(-1.35f, -5.5f, -43.04f));
        Aim(book.Position("R13-A"));
        UseNow();
        Check(book.Has("R13-A"), "世界拾取闸轮插销");
        Aim(TempleLoop.WheelCenter);
        UseNow();
        Check(book.PinInserted, "装入插销");
        for (int k = 0; k < 65; ++k) Simulate(new Command { hold = true }, TickSeconds);
        Simulate(default, TickSeconds);
        Check(!journey.drained, "水闸中断归零");
        for (int k = 0; k < 201; ++k) Simulate(new Command { press = k == 0, hold = true }, TickSeconds);
        Check(journey.drained && waterCover > 19, "闸轮长按与水掩");
        Simulate(new Command { removePin = true }, TickSeconds);
        Check(book.Has("R13-A"), "插销可取回");
    }

    void SubloopChecks()
    {
        int cases = 0;
        foreach (bool back in new[] { false, true })
        foreach (int index in RiteTests.Rooms)
        foreach (bool reverse in new[] { false, true })
        {
            NewScenario(back);
            if (index == 3) book.Pickup("R11-A");
            var entry = RiteTests.Approach(index, back);
            SetupAt(entry[0]);
            if (index == 2) Resize(true);
            Route(entry, 1, entry.Length - 1, true, true);
            Check(change == Change.Local && rites.InSub, "越轨未触发 R" + (index + 1));
            FinishTransition();
            Check(T.IsBack(index) != back && journey.back == back, "仅当前房翻面");
            // 子环保留未取物品的主环位置。旧轿翻到另一边时，木楔仍可能刚好就在脚边。
            Check(hideLabel.Length == 0 && item == book.FindNearby() &&
                  (focus != Focus.Item || (book.CanReach(item) && prompt == book.Prompt(item))),
                  "切换完成帧的交互必须与当前位置一致");
            if (index == 2)
                Check(item == "R03-A" && HorizontalDistance(book.Position(item),transform.position) < 1.3f,
                      "木楔原位可达，不能隔房或镜像远取");
            Check(level.rooms.Where((r, n) => n != index && T.IsBack(n) != back).Count() == 0, "局部镜像污染");
            WalkTo(rites.Goal, true, "光印");
            bool kneel = rites.Kneel != reverse;
            if (crouching != kneel) Simulate(new Command { toggleCrouch = true }, TickSeconds);
            for (int i = 0; i < 100 && change == Change.None; ++i) Simulate(default, TickSeconds);
            Check(change == Change.Local && !rites.InSub, "光印解法");
            FinishTransition();
            Check(T.IsBack(index) == back && journey.flips == (back ? 1 : 0) &&
                journey.escapes == 1 && (journey.secrets == 1) == reverse, "主面和减压");
            Check(falls == 0, "子环落点");
            cases++;
        }
        report.AppendLine($"通过 {cases} 组两面子环实机交互");
    }

    void SaveChecks()
    {
        NewScenario();
        testingDisk = true;
        try
        {
            journey.anchor = 2;
            journey.stairUnlocked = true;
            T.Door(true, true);
            book.Pickup("R12-B");
            book.Pickup("R15-B");
            book.Pickup("R02-B");
            book.Pickup("R13-A");
            book.Pickup("R04-C");
            book.Use("R04-C");
            book.Read("R12-B");
            book.Read("R15-B");
            book.Read("R02-B");
            journey.rites.known[5] = true;
            journey.rites.relieved[4] = true;
            BeginTransition(Change.Caught);
            FinishTransition();
            Check(!saveFailed && journey.back && journey.flips == 1 && book.CanTrue, "翻面后真相保留");
            Save("恢复检查");
            var slot = Path.Combine(Path.GetDirectoryName(reportFile), "test-save", "moon-v3.json");
            File.WriteAllText(slot, "{");
            var recovered = disk.Load();
            Check(recovered != null && disk.Recovered && recovered.back && recovered.anchor == 2, "损坏恢复");
            StartJourney(recovered);
            Check(book.CanTrue && book.Has("R13-A") && !book.Has("R04-C") && journey.rites.known[5] &&
                journey.rites.relieved[4] && T.unlocked, "存档内容");
            Save("跨进程检查");
            Check(!saveFailed && disk.Load() != null && !disk.Recovered, "恢复后可写");
            report.AppendLine("单槽写入、覆盖中断恢复、证物与已消耗道具保留");
        }
        finally { testingDisk = false; }
    }

    void ReadbackCheck()
    {
        var state = disk.Load();
        Check(state != null && state.saveReason == "跨进程检查", "探测存档缺失");
        StartJourney(state);
        Check(T.back && T.unlocked && T.Opening == 1 && shrine == 2 && room == 7 &&
            book.CanTrue && book.IsSpent("R04-C") && book.Has("R13-A"), "恢复门、灯龛与证物");
        finalChoice = true;
        Settle(true);
        Check(mode == ScreenMode.Ending && journey.ending == "True", "真结局");
        finalChoice = false;
        Settle(false);
        Check(journey.ending == "A", "提前结局");
        report.AppendLine("存档读取和结局分支通过");
    }

    void CircuitChecks()
    {
        StartJourney();
        falls = 0;
        lastTestRoom = -1;
        var upper = level.Path("一圈上层");
        var lower = level.Path("一圈下层");
        var kitchen = level.Path("头一回绕路");
        Route(upper, 0, upper.Length - 1, true);
        WalkTo(lower[0], true, "锁门前");
        UseNow();
        Check(journey.blocked && !T.unlocked, "确认门闩");
        Route(upper, upper.Length - 1, 19, true);
        Route(kitchen, 0, 8, true);
        WalkTo(new Vector3(2.72f, 3.2f, -51.84f), true, "走到灶台前");
        Aim(book.Position("R09-A"));
        UseNow();
        Check(book.Has("R09-A"), "领取油灯");
        Route(kitchen, 8, kitchen.Length - 1, true);
        Route(lower, 27, 2, true);
        WalkTo(new Vector3(0, 0, -117.18f), true, "门闩");
        UseNow();
        Check(T.unlocked, "开启大门");
        Route(lower, 2, lower.Length - 1, true);
        Check(falls == 0 && journey.flips == 0 && AtLamp, "首圈连续通行");
        UseNow();
        Check(mode == ScreenMode.Settlement && finalChoice, "结算选择");
        report.AppendLine($"正常输入至终灯 {journey.seconds:F1}s　被擒 {journey.captures}　跌落 {falls}　失仪 {journey.offences}");
        Activate("继续下一圈");
        FinishTransition();
        Check(journey.circles == 1 && journey.flips == 1 && room == 0 && journey.back && book.Has("R09-A") &&
            T.unlocked && stamina == 100 && journey.Depth == 1, "继续一圈");
        Route(upper.Select(T.Mir).ToArray(), 0, upper.Length - 1, true);
        Route(lower.Select(T.Mir).ToArray(), 0, lower.Length - 1, true);
        Check(falls == 0 && journey.flips == 1 && AtLamp, "第二圈连续通行");
        UseNow();
        Check(mode == ScreenMode.Settlement && finalChoice, "第二次到达结算灯");
        Activate("结算");
        Check(mode == ScreenMode.Ending && journey.ending == "B", "常规结局");
        report.AppendLine($"完成首圈返程和反面结算，总模拟 {journey.seconds:F1}s，实际到访 {CountBits(journey.visited)} 间房。");
    }

    void Aim(Vector3 target)
    {
        Vector3 delta = target - cam.position;
        float yaw = Mathf.Atan2(delta.x, delta.z) * Mathf.Rad2Deg;
        float tilt = -Mathf.Asin(delta.normalized.y) * Mathf.Rad2Deg;
        Simulate(new Command { look = new Vector2(Mathf.DeltaAngle(transform.eulerAngles.y, yaw), tilt - pitch) }, TickSeconds);
    }

    void UseNow()
    {
        Simulate(new Command { press = true, hold = true }, TickSeconds);
        if (mode == ScreenMode.Playing && change == Change.None) Simulate(default, TickSeconds);
    }

    void FinishTransition()
    {
        for (int i = 0; i < 65 && change != Change.None; i++) Simulate(default, TickSeconds);
        Check(change == Change.None, "翻面锁未解除");
    }

    void Route(Vector3[] points, int from, int to, bool full, bool stopAtSub = false)
    {
        int direction = to >= from ? 1 : -1;
        for (int i = from; ; i += direction)
        {
            WalkTo(points[i], full, "路径点 " + i, stopAtSub);
            if (i == to || (stopAtSub && change == Change.Local)) break;
        }
    }

    void WalkTo(Vector3 target, bool full, string label, bool stopAtSub = false)
    {
        float best = float.MaxValue, stalled = 0;
        for (int step = 0; step < 2400; ++step)
        {
            var d = target - transform.position;
            d.y = 0;
            float distance = d.magnitude;
            if (distance < .145f) return;
            float wanted = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
            var command = new Command {
                move = Vector2.up * Mathf.Clamp01(distance / (TickSeconds * 2.6f)),
                look = new Vector2(Mathf.DeltaAngle(transform.eulerAngles.y, wanted), -pitch)
            };
            if (full) Simulate(command, TickSeconds);
            else Walk(command, TickSeconds);
            if (full && report != null && lastTestRoom != room)
            {
                lastTestRoom = room;
                report.AppendLine($"{journey.seconds:F1} s　{level.rooms[room].name}　{(T.back ? "反" : "正")}　察觉 {sentinels.Awareness:F0}");
            }
            if (stopAtSub && change == Change.Local) return;
            if (change != Change.None || mode != ScreenMode.Playing)
                throw new InvalidOperationException(label + " 意外转场 " + change + "　" + Diagnostic());
            if (distance < best - .02f) { best = distance; stalled = 0; }
            else stalled += TickSeconds;
            if (stalled > 1.6f) break;
        }
        throw new InvalidOperationException(label + " 阻挡，目标 " + target + "　" + Diagnostic());
    }
}
