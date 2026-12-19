using System;
using UnityEngine;

// 开场只取原剧本已发生的一刻，终场回到章末的溪谷。两次过场均不推进关卡时钟。
public sealed partial class LoopWalker
{
    PrologueStill memory;
    EndingVista valley;
    float storyTime;
    bool storyPaused;
    const float MemoryLength = 8.5f, ExitLength = 6;
    string epilogue = "";
    bool InMovie => memory != null || (valley != null && storyTime < ExitLength);

    void BeginStory()
    {
        if (simulation) { StartJourney(); return; }
        ClearStory();
        try
        {
            memory = new PrologueStill(view);
            Show(ScreenMode.Memory);
            sound?.Play("secret");
            memory.Step(0, settings.gentleMotion);
        }
        catch (Exception e)
        {
            Debug.LogException(e);
            StartJourney();
        }
    }

    void RevealEnding()
    {
        epilogue = book.ExtraText;
        if (simulation || journey.ending == "A") return;
        ClearStory();
        try
        {
            valley = new EndingVista(view, journey.ending == "True");
            valley.Step(0, settings.gentleMotion);
        }
        catch (Exception e)
        {
            ClearStory();
            Debug.LogException(e);
        }
    }

    void ClearStory()
    {
        memory?.Dispose();
        memory = null;
        valley?.Dispose();
        valley = null;
        storyTime = 0;
        storyPaused = false;
    }

    void SkipStory()
    {
        if (memory != null) StartJourney();
        else if (valley != null)
        {
            storyTime = ExitLength;
            valley.Step(storyTime, settings.gentleMotion);
        }
    }

    bool UpdateStory(float dt)
    {
        if (mode == ScreenMode.WriteIssue || (memory == null && valley == null)) return false;
        bool intercept = InMovie;
        if (intercept && !automated && (Input.GetKeyDown(KeyCode.Escape) || Input.GetKeyDown(KeyCode.Space) ||
            Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter) || Input.GetKeyDown(KeyCode.E)))
        {
            SkipStory();
            return true;
        }
        if (!storyPaused) storyTime += dt;
        if (memory != null && storyTime >= MemoryLength) SkipStory();
        else
        {
            memory?.Step(storyTime, settings.gentleMotion);
            valley?.Step(storyTime, settings.gentleMotion);
        }
        return intercept;
    }

    void DrawMovie()
    {
        float strip = height * .069f;
        Block(0, 0, width, strip, Color.black);
        Block(0, height - strip, width, strip, Color.black);
        float t = storyTime;
        if (memory != null)
        {
            float alpha = Mathf.Clamp01((t-.55f)*2) * Mathf.Clamp01((7.7f-t)*2);
            float y = height - strip - 90;
            Glow(width*.5f, y + 35, 1020, 158, Alpha(ink, alpha * .82f));
            Center("“鞋是让你走远了还能走回家的。”", y, 1020, 62, 31, Alpha(ivory, alpha), titleFont);
        }
        if (t > .55f)
        {
            var area = Area(width - 287, height - strip - 6, 250, strip + 6);
            Text("空格　跳过", width - 295, height - strip, 246, strip, 17, area.Contains(ui.Mouse) ? ivory : mist,
                TextAnchor.MiddleRight);
            if (ui.Button(area)) SkipStory();
        }
        float fade = 1 - Mathf.Clamp01(t * 1.8f);
        if (memory != null) fade = Mathf.Max(fade, Mathf.InverseLerp(7.7f, MemoryLength, t));
        Block(0, 0, width, height, Alpha(Color.black, fade));
    }

    void DrawValleyEnding()
    {
        float x = Mathf.Max(68, width * .075f);
        float top = height * .5f - 292;
        bool truth = journey.ending == "True";
        Color tone = truth ? gold : silver;
        Paint(shade, 0, 0, Mathf.Min(width, x + 1025), height, Alpha(ink, .97f));
        Paint(shade, 0, 0, 717, height, Alpha(ink, .63f));
        Paint(medallion, x - 15, top - 36, 126, 126, Alpha(tone, .85f));
        Text("第三章　·　逃出神殿", x + 137, top + 5, 540, 53, 22, tone, TextAnchor.MiddleLeft, serif);
        Text(truth ? "脚下的泥土" : "井外的微光", x, top + 108, 630, 90, 54, ivory, TextAnchor.MiddleLeft, titleFont);
        string copy = truth ? "溪水很冷。泥土从脚趾缝里挤出来。\n你把童鞋拢进怀里。远处的灯火依旧亮着。" :
            "你在暗渠外停了很久，第一次听清水流的方向。\n远处的城市，和从寝殿望去时一样亮。";
        Text(copy, x, top + 212, 640, 88, 23, pearl, TextAnchor.MiddleLeft, serif);
        Text(epilogue, x, top + 305, 596, 76, 17, mist, TextAnchor.UpperLeft);
        Text("已读证物 " + book.ReadCount + " / 15　　翻面 " + journey.flips + " 次　　" + Minutes(journey.seconds),
            x, top + 387, 660, 38, 18, tone);
        Rule(x, top + 437, 456, Alpha(tone, .41f));
        MenuList(x, top + 457, 393, 51);
    }
}
