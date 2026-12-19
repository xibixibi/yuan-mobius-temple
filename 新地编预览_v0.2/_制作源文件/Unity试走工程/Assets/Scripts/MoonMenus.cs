using UnityEngine;

public sealed partial class LoopWalker
{
    static readonly string[] loadedChoices = { "继续旅程", "从头开始", "操作说明", "设置", "退出" };
    static readonly string[] titleChoices = { "开始旅程", "操作说明", "设置", "退出" };
    static readonly string[] pauseChoices = { "继续", "操作说明", "设置", "回到灯龛", "旅程记录", "返回标题", "退出" };
    static readonly string[] restartChoices = { "取消", "从头开始" };
    static readonly string[] rescueChoices = { "取消", "回到灯龛" };
    static readonly string[] clockChoices = { "离开仪轨钟", "提前结算" };
    static readonly string[] completeChoices = { "继续下一圈", "结算", "带上童鞋离开", "暂时离开" };
    static readonly string[] lampChoices = { "继续下一圈", "结算", "暂时离开" };
    static readonly string[] earlyChoices = { "返回标题", "回到灯龛", "退出" };
    static readonly string[] finalChoices = { "返回标题", "再走一圈", "退出" };
    static readonly string[] readChoices = { "重试读取", "退出" };
    static readonly string[] warningChoices = { "重试保存", "取消离开", "放弃未保存进度" };
    static readonly string[] signChoices = { "合上戒文" };
    static readonly string[] backChoices = { "返回" };
    int optionIndex;
    string[] MenuChoices()
    {
        switch (mode)
        {
            case ScreenMode.Title:
                if (resume != null) return loadedChoices;
                return titleChoices;
            case ScreenMode.ReadIssue: return readChoices;
            case ScreenMode.WriteIssue: return warningChoices;
            case ScreenMode.Pause: return pauseChoices;
            case ScreenMode.Inscription: return signChoices;
            case ScreenMode.Confirm: return confirmFromPause ? rescueChoices : restartChoices;
            case ScreenMode.Settlement:
                if (!finalChoice) return clockChoices;
                if (book.CanTrue) return completeChoices;
                return lampChoices;
            case ScreenMode.Ending: return journey.ending == "A" ? earlyChoices : finalChoices;
            default: return backChoices;
        }
    }

    void Activate(string choice)
    {
        sound?.Play("select");
        switch (choice)
        {
            case "继续旅程": StartJourney(resume); break;
            case "开始旅程":
                if (disk.HasData && !automated)
                {
                    confirmFromPause = false;
                    Show(ScreenMode.Confirm);
                }
                else BeginStory();
                break;
            case "从头开始":
                if (mode == ScreenMode.Confirm) BeginStory();
                else { confirmFromPause = false; Show(ScreenMode.Confirm); }
                break;
            case "回到灯龛":
                if (mode != ScreenMode.Confirm && mode != ScreenMode.Ending)
                {
                    confirmFromPause = true;
                    Show(ScreenMode.Confirm);
                }
                else if (change == Change.None && !rites.Locked)
                {
                    Show(ScreenMode.Playing);
                    ReturnToAnchor();
                }
                else Show(ScreenMode.Playing);
                break;
            case "取消": Show(confirmFromPause ? ScreenMode.Pause : ScreenMode.Title); break;
            case "合上戒文":
            case "继续":
            case "暂时离开":
            case "离开仪轨钟": Show(ScreenMode.Playing); break;
            case "返回标题": LeaveGame(false); break;
            case "重试读取": ToTitle(true); break;
            case "重试保存": LeaveGame(requestedExit); break;
            case "取消离开": Show(beforeWarning); break;
            case "放弃未保存进度": LeaveGame(requestedExit, true); break;
            case "设置": previousMenu = mode; optionIndex = 0; dragging = null; Show(ScreenMode.Options); break;
            case "旅程记录": previousMenu = mode; Show(ScreenMode.Journal); break;
            case "操作说明": previousMenu = mode; Show(ScreenMode.Controls); break;
            case "返回":
                if (mode == ScreenMode.Options)
                {
                    settings.Clamp();
                    if ((!automated || testingDisk) && !disk.SaveSettings(settings))
                        Say("设置无法保存。本次调整只在游戏关闭前有效。", 4.5f);
                    if (activeRun) { view.fieldOfView = settings.fieldOfView; UpdateLights(); }
                    else T.Lighting(false, settings.brightness);
                }
                Show(previousMenu);
                break;
            case "继续下一圈":
            case "再走一圈":
                ClearStory();
                journey.ending = "";
                BeginTransition(Change.Continue);
                break;
            case "提前结算":
            case "结算": Settle(false); break;
            case "带上童鞋离开": Settle(true); break;
            case "退出": LeaveGame(true); break;
        }
    }

    void MenuInput()
    {
        if (Input.GetKeyDown(KeyCode.Escape))
        {
            switch (mode)
            {
                case ScreenMode.WriteIssue: Activate("取消离开"); return;
                case ScreenMode.Bag: CloseBook(); return;
                case ScreenMode.Pause:
                case ScreenMode.Inscription: Activate("继续"); return;
                case ScreenMode.Options:
                case ScreenMode.Journal:
                case ScreenMode.Controls: Activate("返回"); return;
                case ScreenMode.Confirm: Activate("取消"); return;
                case ScreenMode.Settlement: Activate("暂时离开"); return;
                case ScreenMode.Ending: Activate("返回标题"); return;
                default: return;
            }
        }
        if (mode == ScreenMode.Journal && Input.GetKeyDown(KeyCode.K)) { Activate("返回"); return; }
        if (mode == ScreenMode.Inscription && (Input.GetKeyDown(KeyCode.E) || Input.GetKeyDown(KeyCode.Space)))
        {
            Activate("合上戒文");
            return;
        }
        if (mode == ScreenMode.Bag)
        {
            if (Input.GetKeyDown(KeyCode.Tab) || Input.GetKeyDown(KeyCode.J) || Input.GetKeyDown(KeyCode.I))
                CloseBook();
            return;
        }
        bool confirm = Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter);
        int delta = 0;
        if (Input.GetKeyDown(KeyCode.S) || Input.GetKeyDown(KeyCode.DownArrow)) delta++;
        if (Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.UpArrow)) delta--;
        if (mode == ScreenMode.Options)
        {
            int adjust = Input.GetKeyDown(KeyCode.D) || Input.GetKeyDown(KeyCode.RightArrow) ? 1 :
                Input.GetKeyDown(KeyCode.A) || Input.GetKeyDown(KeyCode.LeftArrow) ? -1 : 0;
            if (delta != 0 || adjust != 0 || confirm || Input.GetKeyDown(KeyCode.Space))
                OptionInput(delta, adjust, confirm || Input.GetKeyDown(KeyCode.Space));
            return;
        }
        var choices = MenuChoices();
        if (delta != 0)
        {
            int start = Mathf.Max(0, highlighted);
            highlighted = (start + delta + choices.Length) % choices.Length;
            menuHotkey = true;
            sound?.Play("select");
        }
        if (confirm)
            Activate(choices[Mathf.Clamp(highlighted, 0, choices.Length - 1)]);
    }

    void OptionInput(int direction, int adjust, bool confirm)
    {
        menuHotkey = true;
        if (direction != 0) optionIndex = (optionIndex + direction + 11) % 11;
        if (confirm && (optionIndex == 10 || optionIndex < 5)) { Activate("返回"); return; }
        if (adjust == 0 && !confirm) return;
        bool ToggleValue(bool value) => confirm ? !value : adjust > 0;
        switch (optionIndex)
        {
            case 0: settings.volume += adjust * .05f; break;
            case 1: settings.sensitivity += adjust * .1f; break;
            case 2: settings.fieldOfView += adjust; break;
            case 3: settings.brightness += adjust * .05f; break;
            case 4: settings.uiScale += adjust * .05f; break;
            case 5: settings.gentleMotion = ToggleValue(settings.gentleMotion); break;
            case 6: settings.invertY = ToggleValue(settings.invertY); break;
            case 7: settings.objectives = ToggleValue(settings.objectives); break;
            case 8: settings.captions = ToggleValue(settings.captions); break;
            case 9: settings.assist = ToggleValue(settings.assist); break;
        }
        settings.Clamp();
        sound?.Play("select");
    }

    void DrawMenu()
    {
        var mouse = ui.Mouse;
        if ((mouse - lastMouse).sqrMagnitude > .25f) menuHotkey = false;
        lastMouse = mouse;
        if (mode == ScreenMode.WriteIssue || mode == ScreenMode.ReadIssue) { DrawSaveIssue(); return; }
        if (InMovie) { DrawMovie(); return; }
        if (mode == ScreenMode.Ending && valley != null) { DrawValleyEnding(); return; }
        if (mode == ScreenMode.Inscription) { DrawInscription(); return; }
        if (mode == ScreenMode.Journal) { DrawJournal(); return; }
        if (mode == ScreenMode.Options || mode == ScreenMode.Controls)
        {
            DrawPanel(mode == ScreenMode.Options);
            return;
        }
        bool title = mode == ScreenMode.Title;
        bool pause = mode == ScreenMode.Pause;
        bool ending = mode == ScreenMode.Ending;
        bool choosing = mode == ScreenMode.Settlement;
        if (pause || title)
        {
            Block(0, 0, width, height, Alpha(ink, pause ? .50f : .085f));
            Paint(shade, 0, 0, width * .72f, height, Alpha(ink, .98f));
            Paint(shade, 0, 0, width * .53f, height, Alpha(ink, .73f));
            if (title) TitleDust();
            float left = width * .101f;
            float top = height * .5f - 270;
            if (title)
            {
                Paint(medallion, left - 58, top - 64, 262, 262, Alpha(gold, .53f));
                Text("圆", left + 3, top - 24, 140, 151, 112, ivory, TextAnchor.MiddleCenter, titleFont);
                Text("莫 比 乌 斯 环", left + 199, top + 23, 340, 75, 43, ivory, TextAnchor.MiddleLeft, titleFont);
                Rule(left + 202, top + 102, 262, Alpha(gold, .67f));
                if (resume != null)
                {
                    string location = level.lamps[resume.anchor].label;
                    Text(location + "灯龛　·　" + (resume.back ? "反面" : "正面") + "　·　" + Minutes(resume.seconds),
                        left + 8, top + 169, 510, 42, 19, gold);
                }
                else if (disk.HasData && !automated)
                    Text("存档损坏，开始新旅程前会再次确认。", left, top + 162, 500, 37, 18, coral);
            }
            else
            {
                Text(level.rooms[room].name, left, top + 25, 620, 75, 54, ivory, TextAnchor.MiddleLeft, titleFont);
                Text("已暂停　·　" + Minutes(journey.seconds), left, top + 106, 520, 38, 20, Accent);
                Text("最近灯龛　" + level.lamps[journey.anchor].label, left, top + 145, 510, 31, 18, pearl);
            }
            MenuList(left, top + 213, 368, pause ? 48 : 55);
            if (pause) Text(Objective(), left, height - 81, width - left * 2, 40, 19, pearl);
            return;
        }
        Block(0, 0, width, height, Alpha(ink, ending ? .92f : .80f));
        float center = width * .5f, y = height * .5f - 301;
        Glow(center, y + 90, 760, 440, Alpha(Accent, .085f));
        Paint(medallion, center - 68, y - 8, 136, 136, Alpha(Accent, .95f));
        string heading, copy, note = "";
        if (ending)
        {
            switch (journey.ending)
            {
                case "A":
                    heading = "仍在钟内";
                    copy = "仪轨钟又走过一格。\n你松开门闩，听见远处有人把轿子抬了起来。";
                    break;
                case "True":
                    heading = "脚下的泥土";
                    copy = "溪水很冷。泥土从脚趾缝里挤出来。\n你把童鞋拢进怀里。远处的灯火依旧亮着。";
                    break;
                default:
                    heading = "井外的微光";
                    copy = "你在暗渠外停了很久，第一次听清水流的方向。\n远处的城市，和从寝殿望去时一样亮。";
                    break;
            }
            note = "已读证物 " + book.ReadCount + " / 15　　翻面 " + journey.flips + " 次　　" + Minutes(journey.seconds);
        }
        else if (choosing)
        {
            heading = finalChoice ? "月光井" : "仪轨钟";
            copy = finalChoice ? "头顶是寝殿的铜栅。沿井回去，神殿会翻到另一面。\n随身物品、证物和开启的楼梯门都会保留。" :
                "只要钟声响起，他们就会来接你。\n现在归位，旅程会在这里提前结束。";
            if (finalChoice)
                note = book.CanTrue ? "四条真相都已点亮。你的手里还有那双童鞋。" :
                    book.EvidenceCount > book.ReadCount ? "仍有证物未读。暂时离开灯前，待察觉平息后按 J 翻阅。" :
                    (book.Has("R12-B") ? "童鞋已收好。" : "母亲的奉献盘被送往了库房。") + "可以暂时离开，继续寻找证物。";
        }
        else
        {
            heading = confirmFromPause ? "回到灯龛" : "从头开始";
            copy = confirmFromPause ? (rites.InSub ? "仍在子环中。你会回到入口，并计入一次掉回。" : "回到最近的灯龛，保持当前面与行囊。\n需要翻面时，请在灯龛前长按 E。") :
                "新的旅程会替换当前的自动存档。";
        }
        Center(heading, y + 116, 850, 70, 46, ivory, titleFont);
        Center(copy, y + 194, 905, 80, 23, pearl, serif);
        Center(note, y + 279, 1020, 40, 18, Accent);
        Rule(center - 188, y + 339, 376, Alpha(Accent, .41f));
        MenuList(center - 176, y + 361, 352, 53, true);
    }

    void DrawInscription()
    {
        float x = width * .5f, y = height * .5f - 321;
        Block(0, 0, width, height, Alpha(ink, .86f));
        Glow(x, y + 105, 687, 508, Alpha(Accent, .065f));
        Paint(medallion, x - 71, y - 12, 142, 142, Alpha(Accent, .7f));
        Center(level.rooms[room].name, y + 130, 920, 59, 37, ivory, titleFont);
        Center((rites.LocalBack ? "反面" : "正面") + "　·　仪轨", y + 193, 860, 40, 20, Accent, serif);
        Rule(x - 191, y + 247, 382, Alpha(Accent, .38f));
        var lines = rites.Rules.Split('\n');
        float offset = 273 + (4 - lines.Length) * 23;
        for (int i = 0; i < lines.Length; ++i)
            Center(lines[i], y + offset + i * 46, 780, 45, 26, lines[i].StartsWith("暗") ? silver : ivory, serif);
        Rule(x - 191, y + 480, 382, Alpha(Accent, .38f));
        Center("在这间房内每失仪一次，熄灭一枚灯芯。", y + 503, 970, 34, 19, pearl);
        Center(rites.InSub ? "三灯俱灭会掉回子环入口。" : "三灯俱灭，神殿翻面。离开本室可恢复灯芯。",
            y + 538, 970, 32, 19, pearl);
        MenuList(x - 171, y + 598, 342, 54, true);
    }

    static string Minutes(float seconds) => string.Format("{0:00} 分 {1:00} 秒", (int)seconds / 60, (int)seconds % 60);

    void MenuList(float x, float y, float w, float step, bool center = false)
    {
        var choices = MenuChoices();
        for (int i = 0; i < choices.Length; i++)
        {
            if (!menuHotkey && Area(x, y + step * i, w, step - 2).Contains(ui.Mouse))
                highlighted = i;
        }
        for (int i = 0; i < choices.Length; i++)
        {
            bool focused = i == Mathf.Max(0, highlighted);
            if (mode == ScreenMode.Options) focused = menuHotkey ? optionIndex == 10 : Area(x, y, w, step).Contains(ui.Mouse);
            float row = y + step * i;
            if (focused)
            {
                Paint(shade, x - 9, row + 1, w, step - 3, Alpha(Accent, .13f));
                Paint(sealIcon, x + 6, row + step * .5f - 15, 30, 30, Accent);
                if (center) Paint(sealIcon, x + w - 36, row + step * .5f - 15, 30, 30, Accent);
            }
            Text(choices[i], x + 50, row, w - 100, step - 2, focused ? 27 : 24, focused ? ivory : pearl,
                center ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft, serif);
            if (ui.Button(Area(x, row, w, step - 2)))
            {
                Activate(choices[i]);
                return;
            }
        }
    }

    void TitleDust()
    {
        float time = settings.gentleMotion ? 0 : Time.unscaledTime;
        for (int i = 0; i < 66; ++i)
        {
            float x = Mathf.Repeat(.618034f * i, 1) * width + Mathf.Sin(time * .21f + i * 4) * 18;
            float y = Mathf.Repeat(i * .3451f - time * (.006f + i % 5 * .001f), 1) * height;
            float r = i % 6 == 0 ? 6 : 2.6f;
            Glow(x, y, r * 2.5f, r * 2.5f, Alpha(gold, .16f + .12f * Mathf.Sin(time + 8 * i)));
            Block(x, y, r * .46f, r * .46f, Alpha(ivory, .28f));
        }
    }

    void DrawPanel(bool options)
    {
        float x = width * .5f - 425, y = height * .5f - 343;
        Block(0, 0, width, height, Alpha(ink, .88f));
        Paint(sealIcon, x, y + 16, 54, 54, Accent);
        Text(options ? "设置" : "操作说明", x + 77, y, 510, 80, 36, ivory, TextAnchor.MiddleLeft, titleFont);
        Rule(x, y + 94, 850, Alpha(Accent, .66f));
        if (options)
        {
            if (menuHotkey && optionIndex != 10)
            {
                int n = Mathf.Max(0, optionIndex-5);
                float px = x + ((optionIndex >= 5 && n%2 == 1) ? 440 : 0);
                float py = y + (optionIndex < 5 ? 111 + 49*optionIndex : 373 + (n/2)*59);
                Paint(shade, px - 18, py, optionIndex < 5 ? 735 : 412, 45, Alpha(Accent, .16f));
                Paint(sealIcon, px - 49, py + 6, 34, 34, Accent);
            }
            settings.volume = Slider("总音量", settings.volume, 0, 1, x, y + 111);
            settings.sensitivity = Slider("鼠标灵敏度", settings.sensitivity, .5f, 5, x, y + 160);
            settings.fieldOfView = Slider("垂直视野", settings.fieldOfView, 55, 85, x, y + 209);
            settings.brightness = Slider("环境亮度", settings.brightness, .7f, 1.65f, x, y + 258);
            settings.uiScale = Slider("界面大小", settings.uiScale, .85f, 1.25f, x, y + 307);
            settings.gentleMotion = Toggle("减少晃动与闪光", settings.gentleMotion, x, y + 373);
            settings.invertY = Toggle("反转纵向视角", settings.invertY, x + 440, y + 373);
            settings.objectives = Toggle("显示当前目标", settings.objectives, x, y + 432);
            settings.captions = Toggle("声音提示文字", settings.captions, x + 440, y + 432);
            settings.assist = Toggle("持续显示寻路提示", settings.assist, x, y + 491);
            Text("上下选择　左右调整　Esc 返回并保存　·　游玩时按 Q 可临时问路", x, y + 550, 830, 40, 18, mist);
        }
        else
        {
            string[] keys = { "W A S D　·　鼠标", "Shift　·　C", "E　·　长按 E", "空格", "F　·　X", "Tab　·　J　·　B", "Q　·　K　·　F1　·　Esc" };
            string[] values = { "移动与观察。正反面都会保留门的位置。", "短跑与切换蹲姿。蹲行无声，体力耗尽后松开 Shift。", "拾取、交谈或操作。灯龛旁长按 1.2 秒可主动翻面。", "在藏点旁躲藏或离开。被看见躲入时，守卫会检查。", "点亮或熄灭油灯。在闸轮旁按 X 取回插销。", "打开行囊、阅读证物、在灯龛寄存物品。", "问路、查看旅程记录、查看操作说明、暂停或返回。" };
            for (int i = 0; i < keys.Length; i++)
            {
                Text(keys[i], x, y + 115 + 52 * i, 232, 48, 20, Accent);
                Text(values[i], x + 240, y + 115 + 52 * i, 610, 48, 19, pearl);
            }
            Text("三枚灯芯熄灭或被擒，神殿会翻面。走捷径会进入子环，按光印旁的提示选择解法。已读证物和行囊会保留。", x, y + 495, 850, 86, 20, ivory, TextAnchor.MiddleLeft, serif);
        }
        Rule(x, y + 601, 850, Alpha(Accent, .35f));
        MenuList(x, y + 620, 198, 53);
    }

    float Slider(string name, float value, float low, float high, float x, float y)
    {
        Text(name, x, y, 215, 44, 20, pearl);
        var zone = Area(x + 235, y, 488, 44);
        if (ui.PointerDown && zone.Contains(ui.Mouse)) { dragging = name; menuHotkey = false; }
        if (dragging == name && ui.PointerHeld)
            value = Mathf.Lerp(low, high, Mathf.InverseLerp(zone.xMin, zone.xMax, ui.Mouse.x));
        if (!ui.PointerHeld) dragging = null;
        float fraction = Mathf.InverseLerp(low, high, value);
        Block(x + 235, y + 21, 488, 3, Alpha(mist, .3f));
        Block(x + 235, y + 21, 488 * fraction, 3, Accent);
        Paint(fineRing, x + 224 + 488 * fraction, y + 11, 23, 23, ivory);
        Text(value.ToString("0.00"), x + 743, y, 105, 44, 20, Accent, TextAnchor.MiddleRight);
        return value;
    }

    bool Toggle(string name, bool value, float x, float y)
    {
        Text(name, x, y, 295, 44, 20, pearl);
        Text(value ? "开" : "关", x + 296, y, 54, 44, 20, value ? Accent : mist, TextAnchor.MiddleRight);
        Paint(value ? sealIcon : fineRing, x + 367, y + 7, 30, 30, value ? Accent : mist);
        return ui.Button(Area(x, y, 406, 44)) ? !value : value;
    }
}
