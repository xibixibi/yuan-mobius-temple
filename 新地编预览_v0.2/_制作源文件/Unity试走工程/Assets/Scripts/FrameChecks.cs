using System;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

public sealed partial class LoopWalker
{
    string captureFolder;
    int frameStage, captureCount, guiFrames;
    float frameStart;
    bool screenshotIssued;
    int failedLayouts;
    bool stoppedChecking;
    static readonly string[] shots = { "标题", "醒来", "暂停", "设置", "行囊", "长桌", "守卫", "圣堂", "门闩", "厨房", "持灯", "水闸", "暗渠", "终灯", "反面", "子环", "结局", "戒文", "去向", "记忆", "溪谷", "余韵", "钟声", "操作", "存档", "细读", "三阶", "警戒", "藏身", "抉择", "确认", "记录", "写入失败", "卷宗", "记忆册", "结局附记", "读取被占用" };

    void CaptureFrame()
    {
        if (stoppedChecking) return;
        if (frameStart == 0) frameStart = Time.realtimeSinceStartup;
        captureCount++;
        if (frameStage >= shots.Length)
        {
            stoppedChecking = true;
            int checks = testChecks;
            PointerChecks();
            string line = $"界面交互 {testChecks-checks}　画面 {shots.Length}　布局异常 {failedLayouts}　{Screen.width} x {Screen.height}　" +
                SystemInfo.graphicsDeviceName;
            Debug.Log("TEMPLE_SCREEN " + line);
            File.WriteAllText(Path.Combine(captureFolder, "render.txt"), line + "\n");
            Application.Quit(failedLayouts == 0 ? 0 : 5);
            return;
        }
        float elapsed = Time.realtimeSinceStartup - frameStart;
        if (!screenshotIssued && elapsed >= .54f)
        {
            string file = Path.Combine(captureFolder, $"{frameStage:00}_{shots[frameStage]}.png");
            Canvas.ForceUpdateCanvases();
            ui.CheckText();
            Debug.Log($"LAYOUT {frameStage} missing={ui.MissingCharacters} clipped={ui.TruncatedLabels}");
            if (ui.MissingCharacters + ui.TruncatedLabels > 0) failedLayouts++;
            RenderWorld(file);
            Debug.Log($"FRAME {frameStage} gui={guiFrames} {Screen.width} x {Screen.height} {shots[frameStage]}");
            screenshotIssued = true;
            return;
        }
        if (!screenshotIssued || elapsed < .66f) return;
        screenshotIssued = false;
        frameStage++;
        frameStart = Time.realtimeSinceStartup;
        switch (frameStage)
        {
            case 1: StartJourney(); wakeFade = 0; break;
            case 2: Show(ScreenMode.Pause); break;
            case 3: Activate("设置"); break;
            case 4: Activate("返回"); OpenBook(0); break;
            case 5: CloseBook(); ViewAt(new Vector3(0, 8, -46.6f), 180, 0); break;
            case 6: ViewAt(new Vector3(2.5f, 8, -50), 180, 4); break;
            case 7: ViewAt(new Vector3(0, 8, -84), 180, -9); break;
            case 8: ViewAt(new Vector3(0, 0, -120.2f), 0, 1); break;
            case 9: ViewAt(new Vector3(2.6f, 3.2f, -53.8f), -27, 9); break;
            case 10: book.Pickup("R09-A"); ViewAt(new Vector3(0, -5.5f, -52), 180, 0); break;
            case 11: ViewAt(level.Path("一圈下层")[95], 0, 9); break;
            case 12: ViewAt(new Vector3(-3.4f, -9, -20), 12, -2); break;
            case 13: ViewAt(new Vector3(0, -9, -10.85f), 0, 0); finalChoice = true; Show(ScreenMode.Settlement); break;
            case 14: NewScenario(true); wakeFade = 0; ViewAt(new Vector3(0, 8, -84), 180, -8); break;
            case 15:
                ViewAt(new Vector3(0, 13, -18), 180, 0);
                var path = RiteTests.Approach(1, true);
                Route(path, 1, path.Length - 1, true, true);
                FinishTransition();
                whiteFade = 0;
                break;
            case 16: finalChoice = true; Settle(false); storyTime = 6.5f; valley?.Step(storyTime, false); break;
            case 17:
                NewScenario();
                wakeFade = 0;
                ViewAt(new Vector3(1.28f, 13, -12.9f), 151, 16);
                break;
            case 18:
                ViewAt(new Vector3(1.46f, 8, -46.9f), 178, 0);
                hintLeft = 8;
                break;
            case 19:
                ToTitle(); BeginStory(); storyTime = 4.2f; memory?.Step(storyTime, false); break;
            case 20:
                SkipStory();
                finalChoice = true;
                journey.ending = "True";
                Show(ScreenMode.Ending);
                RevealEnding();
                storyTime = 5.5f;
                valley?.Step(storyTime, false); break;
            case 21:
                storyTime = 7;
                valley?.Step(storyTime, false); break;
            case 22:
                NewScenario();
                ViewAt(new Vector3(0, 0, -108.42f), 0, -9);
                finalChoice = false;
                Settle(false); break;
            case 23:
                ToTitle(); Activate("操作说明"); break;
            case 24:
                Activate("返回"); resume = new JourneyState { anchor = 1, seconds = 159.4f }; break;
            case 25:
                NewScenario();
                ViewAt(new Vector3(1.28f,13,-12.9f),151,16);
                UseNow();
                if (mode != ScreenMode.Inscription) throw new InvalidOperationException("细读仪轨未触发");
                break;
            case 26:
                Activate("合上戒文");
                StartJourney(new JourneyState { back = true, flips = 3, anchor = 2, circles = 2 });
                journey.rites.known[11] = true;
                settings.uiScale = 1.25f;
                wakeFade = 0;
                ViewAt(new Vector3(0,8,-84),180,-8);
                hintLeft = 9;
                break;
            case 27:
                NewScenario();
                wakeFade = 0;
                ViewAt(new Vector3(-4.6f,8,-54.1f),0,2);
                warmup = 0;
                for (int j = 0; j < 700 && sentinels.Awareness < 80; j++) Simulate(default,TickSeconds);
                break;
            case 28:
                NewScenario();
                wakeFade = 0;
                ViewAt(new Vector3(-4.35f,13,-10.9f),270,3);
                Simulate(new Command { hide = true }, TickSeconds);
                break;
            case 29:
                NewScenario();
                ViewAt(new Vector3(0,-9,-10.85f),0,0);
                foreach (var id in new[] { "R12-B", "R09-B", "R15-B" }) { book.Pickup(id); book.Read(id); }
                finalChoice = true;
                Show(ScreenMode.Settlement);
                break;
            case 30:
                Activate("暂时离开");
                Show(ScreenMode.Pause);
                Activate("回到灯龛"); break;
            case 31:
                Activate("取消");
                Activate("旅程记录"); break;
            case 32:
                beforeWarning = ScreenMode.Pause;
                Show(ScreenMode.WriteIssue); break;
            case 33:
                Activate("取消离开");
                Show(ScreenMode.Playing);
                foreach (var def in RelicBook.All)
                    if (def.Evidence) { book.Pickup(def.Id); book.Read(def.Id); }
                OpenBook(1); break;
            case 34: OpenBook(2); break;
            case 35:
                CloseBook();
                finalChoice = true;
                Settle(true);
                storyTime = 7.2f;
                valley?.Step(storyTime,false);
                break;
            case 36: ToTitle(); Show(ScreenMode.ReadIssue); break;
        }
    }

    void PointerChecks()
    {
        // 几何命中测试以设计坐标计算，覆盖按下拖走、越界松开和正常单击。
        void Mouse(float x, float y, bool down)
        {
            ui.TestPointer(new Vector2(x * unit, y * unit), down);
            DrawMenu();
            ui.End();
        }
        void Click(float x, float y) { Mouse(x,y,true); Mouse(x,y,false); }
        ReadKeys(); // 即使没有输入也会校验 Input Manager 的两个鼠标轴。
        ToTitle();
        float x = width * .101f + 108, y = height * .5f - 30;
        Mouse(x,y,true); Mouse(width-12,16,false);
        Check(mode == ScreenMode.Title, "拖出菜单不得点击");
        Click(x, y + 55);
        Check(mode == ScreenMode.Controls, "鼠标查看操作");
        Click(width * .5f - 333, height * .5f + 306);
        Check(mode == ScreenMode.Title, "操作返回标题");
        Click(x, y + 110);
        Check(mode == ScreenMode.Options, "进入设置");
        Click(width*.5f + 54, height*.5f - 210);
        Check(Mathf.Abs(settings.volume-.5f) < .01f, "音量滑轨");
        Click(width*.5f - 244, height*.5f + 49);
        Check(settings.gentleMotion, "减少晃动开关");
        Click(width * .5f - 333, height * .5f + 306);
        Check(mode == ScreenMode.Title, "设置返回标题");
        Click(x, y);
        Check(mode == ScreenMode.Memory && memory != null && !activeRun, "点击开始进入回忆");
        storyTime = 1;
        Click(width-100,height-19);
        Check(mode == ScreenMode.Playing && memory == null && activeRun && room == 0 &&
            Mathf.Abs(view.fieldOfView-settings.fieldOfView) < .01f, "鼠标跳过后恢复相机并进入寝殿");
        Show(ScreenMode.Pause);
        Click(x,y+144);
        Check(mode == ScreenMode.Confirm, "暂停页回灯龛确认");
        Click(width*.5f, height*.5f + 84);
        Check(mode == ScreenMode.Pause && !journey.back, "取消回灯龛");
        Click(x,y);
        Check(mode == ScreenMode.Playing, "恢复游玩");
        finalChoice = true;
        Settle(false);
        SkipStory();
        Click(width*.075f + 130, height*.5f + 239);
        Check(change == Change.Continue && mode == ScreenMode.Playing && valley == null, "结算点击再走一圈");
        FinishTransition();
        Check(journey.circles == 1 && journey.back && room == 0, "镜面复位");
        ToTitle();
        Check(mode == ScreenMode.Title && view.fieldOfView == 58 && valley == null, "标题相机复位");
    }

    void ViewAt(Vector3 p, float yaw, float tilt)
    {
        Place(p, yaw);
        SetRoom(level.Where(p));
        pitch = tilt;
        cam.localEulerAngles = new Vector3(tilt, 0, 0);
        SyncSystems();
        messageLeft = helpLeft = savedLeft = 0;
        decor?.Step(.01f, rites, journey, room, book, 1);
    }

    void RenderWorld(string path)
    {
        int w = Screen.width, h = Screen.height;
        var target = RenderTexture.GetTemporary(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var previous = RenderTexture.active;
        var image = new Texture2D(w, h, TextureFormat.RGB24, false);
        try
        {
            var request = new RenderPipeline.StandardRequest { destination = target };
            for (int i = 0; i < 3; i++) RenderPipeline.SubmitRenderRequest(view, request);
            RenderTexture.active = target;
            image.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            image.Apply();
            File.WriteAllBytes(path, image.EncodeToPNG());
            if (frameStage == 0 || frameStage == 7 || frameStage == 9 || frameStage == 19 || frameStage == 27)
            {
                var gallery = Path.Combine(captureFolder, "gallery");
                Directory.CreateDirectory(gallery);
                File.WriteAllBytes(Path.Combine(gallery, $"{frameStage:00}.jpg"), image.EncodeToJPG(93));
            }
        }
        finally
        {
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(target);
            Destroy(image);
        }
    }
}
