using UnityEngine;

public sealed partial class LoopWalker
{
    void DrawHud()
    {
        if (rites == null) return;
        float cx = width * .5f;
        float cy = height * .5f;
        bool clue = hintLeft > 0 || settings.assist;
        bool expanded = clue || timeInRoom < 7 || rites.InSub || focus == Focus.Sign;
        if (hidden)
        {
            Block(0, 0, width, height, Alpha(ink, .38f));
            Block(0, 0, width, height * .13f, Alpha(ink, .87f));
            Block(0, height * .87f, width, height * .13f, Alpha(ink, .87f));
        }
        if (rites.Smoke) Block(0, 0, width, height, new Color(.45f, .41f, .39f, .10f));
        if (rites.Glare || rites.Dazzled)
        {
            var edge = Alpha(ivory, settings.gentleMotion ? .045f : rites.Dazzled ? .57f : .095f);
            Paint(shade, 0, 0, width * .20f, height, edge);
            FadeRight(width * .8f, 0, width * .20f, height, edge);
        }
        if (book.Screened)
        {
            Paint(shade, 0, 0, width * .38f, height, Alpha(ink, .91f));
            FadeRight(width * .62f, 0, width * .38f, height, Alpha(ink, .91f));
        }
        Paint(shade, 0, 0, 475, expanded ? 221 : 108, Alpha(ink, .68f));
        Paint(sealIcon, 32, 33, 46, 46, Accent);
        Text(level.rooms[room].name, 90, 24, 350, 46, 29, ivory, TextAnchor.MiddleLeft, titleFont);
        string face = rites.InSub ? "子环　" + Mathf.RoundToInt(100 * rites.Amplitude) + "%" :
            (journey.back ? "反面" : "正面") + "　·　" + (journey.circles + 1) + " 圈";
        Text(face, 92, 67, 250, 27, 16, Accent);
        if (expanded)
        {
            Rule(38, 107, 238, Alpha(Accent, .5f));
            Text(rites.Rules, 40, 117, 430, 109, 18, pearl, TextAnchor.UpperLeft);
        }
        if (settings.objectives || clue || rites.InSub)
        {
            FadeRight(width - 575, 0, 575, clue && !rites.InSub ? 158 : 105, Alpha(ink, .70f));
            Text(Objective(), width - 600, 21, 557, 57, 19, ivory, TextAnchor.MiddleRight);
            if (!rites.InSub && !clue)
                Text("Q　查看去向", width - 480, 73, 437, 26, 15, mist, TextAnchor.MiddleRight);
            if (clue && !rites.InSub) DrawHint();
        }
        if (!string.IsNullOrEmpty(rites.Hint) && !rites.InSub)
        {
            Glow(cx, height - 190, 790, 68, Alpha(ink, .93f));
            Center(rites.Hint, height - 211, 930, 40, 19, Accent);
        }
        if (rites.InSub)
        {
            Vector3 target = rites.Goal + Vector3.up * .70f;
            var screen = view.WorldToScreenPoint(target);
            float distance = HorizontalDistance(transform.position, target);
            if (screen.z > 0 && distance > 1)
            {
                float px = Mathf.Clamp(screen.x / unit, 85, width - 85);
                float py = Mathf.Clamp(height - screen.y / unit, 172, height - 236);
                Paint(sealIcon, px - 15, py - 15, 30, 30, silver);
                Text(distance.ToString("0.0") + " 米", px - 60, py + 18, 120, 31, 17, ivory, TextAnchor.MiddleCenter);
            }
            if (rites.Progress > 0) Meter(cx - 128, cy + 95, 256, rites.Progress, silver);
        }
        if (sentinels.Awareness > 1 || sentinels.Status.Length > 0) AwarenessBar(cx);
        bool canInteract = change == Change.None && !rites.Locked;
        if (!hidden)
        {
            bool active = canInteract && focus != Focus.Nothing;
            if (active) Paint(fineRing, cx - 9, cy - 9, 18, 18, Alpha(Accent, .93f));
            Glow(cx, cy, 13, 13, Alpha(ink, .7f));
            Block(cx - 1.6f, cy - 1.6f, 3.2f, 3.2f, ivory);
        }
        if (prompt.Length > 0 && !hidden && canInteract)
        {
            Glow(cx, cy + 76, 750, 88, Alpha(ink, .93f));
            Center("E　" + prompt, cy + 54, 832, 44, 22, ivory, serif);
            if (interactionTime > 0 && interactionLength > 0) Meter(cx - 102, cy + 102, 204, interactionTime / interactionLength, Accent);
        }
        if (canInteract && (hidden || hideLabel.Length > 0))
            Center(hidden ? "藏身中　·　空格 离开" : "空格　躲在" + hideLabel, cy + 104, 720, 47, 18, silver);
        if (rites.Highlight.Length > 0)
        {
            Glow(cx, cy - 78, 740, 85, Alpha(ink, .93f));
            Center("失仪　" + rites.Highlight, cy - 103, 910, 51, 24, coral, serif);
        }
        if (messageLeft > 0 && message.Length > 0)
        {
            float opacity = Mathf.Clamp01(messageLeft * 3);
            Glow(cx, height - 140, 1160, 105, Alpha(ink, .9f * opacity));
            Center(message, height - 170, 1080, 60, 22, Alpha(ivory, opacity), serif);
        }
        DrawVitals();
        if (helpLeft > 0)
        {
            Glow(cx, height - 51, 800, 92, Alpha(ink, .92f));
            Center("WASD 移动　鼠标观察　E 交互　Shift 疾跑　C 切换蹲姿　F1 操作", height - 74, 850, 43, 17, pearl);
        }
        if (savedLeft > 0)
        {
            Text("已记录　" + saveLabel, width - 500, height - 123, 453, 30, 16,
                Alpha(Accent, Mathf.Clamp01(savedLeft * 3)), TextAnchor.MiddleRight);
        }
        if (whiteFade > 0)
        {
            Color tone = settings.gentleMotion ? ink : rites.LocalBack ? new Color(.78f, .89f, 1) : ivory;
            Block(0, 0, width, height, Alpha(tone, whiteFade));
            Paint(medallion, cx - 91, cy - 91, 182, 182, Alpha(settings.gentleMotion ? ivory : ink, whiteFade * .67f));
        }
        if (wakeFade > 0) Block(0, 0, width, height, Alpha(ink, wakeFade));
    }

    void DrawVitals()
    {
        Paint(shade, 0, height - 127, 375, 127, Alpha(ink, .65f));
        for (int i = 0; i < 3; ++i)
        {
            float x = 49 + i * 29;
            bool lit = i < 3 - rites.Faults;
            if (lit)
            {
                Glow(x, height - 75, 52, 63, Alpha(Accent, .23f));
                Paint(ember, x - 12, height - 95, 24, 35, Accent);
                Paint(ember, x - 6, height - 84, 12, 21, ivory);
            }
            else Paint(ember, x - 12, height - 95, 24, 35, Alpha(mist, .35f));
            Block(x - 7, height - 63, 14, 1, lit ? gold : mist);
        }
        string effect = rites.Effects;
        if (waterCover > 0) effect = "水掩 " + Mathf.CeilToInt(waterCover) + " 秒";
        else if (crouching && !hidden) effect = "蹲行　" + effect;
        Text(effect, 139, height - 96, 355, 40, 16, pearl);
        Meter(39, height - 42, 222, stamina * .01f, exhausted ? coral : Accent);
        bool lantern = book.Lit && !book.Moss;
        if (lantern) Glow(width - 162, height - 56, 690, 111, Alpha(ink, .94f));
        FadeRight(width - 464, height - 94, 464, 94, Alpha(ink, lantern ? .92f : .63f));
        string bottom = "Tab 行囊　　J 证物 " + book.EvidenceCount;
        if (lantern) bottom = "灯油 " + Mathf.CeilToInt(book.State.fuel) + " 秒　　" + bottom;
        Text(bottom, width - 550, height - 76, 506, 40, 17, pearl, TextAnchor.MiddleRight);
    }

    void AwarenessBar(float cx)
    {
        Vector3 offset = sentinels.Threat - transform.position;
        float angle = Vector3.SignedAngle(transform.forward, offset, Vector3.up);
        string direction = Mathf.Abs(angle) > 132 ? "身后" : angle < -33 ? "左侧" : angle > 33 ? "右侧" : "前方";
        Color shadeColor = sentinels.Chasing ? coral : gold;
        Glow(cx, 80, 520, 118, Alpha(ink, .87f));
        Center(settings.captions ? direction + "　" + sentinels.Status : sentinels.Status, 31, 470, 46, 20, shadeColor);
        Meter(cx - 100, 84, 200, sentinels.Awareness / 100, shadeColor);
        if (sentinels.Warning > 0) Meter(cx - 100, 92, 200, sentinels.Warning, coral);
    }

    void Meter(float x, float y, float size, float amount, Color color)
    {
        Block(x, y - 1, size, 5, Alpha(ink, .79f));
        Block(x, y, size, 3, Alpha(mist, .32f));
        Block(x, y, size * Mathf.Clamp01(amount), 3, color);
    }

    void DrawHint()
    {
        Vector3 dest = guide.Next(transform.position, room, journey.back, journey.blocked, journey.stairUnlocked,
            LampCollected, book.Has("R12-B"));
        Vector3 delta = dest - transform.position;
        delta.y = 0;
        float angle = Vector3.SignedAngle(transform.forward, delta, Vector3.up);
        float degrees = Mathf.Abs(angle);
        string turn = degrees > 149 ? "转身" : degrees < 8 ? "向前" : angle < 0 ? "向左" : "向右";
        string altitude = guide.Vertical > 0 ? "　上行" : guide.Vertical < 0 ? "　下行" : "";
        string line = guide.AtTarget ? guide.TargetName + "就在附近" : turn + altitude;
        float x = width - 69;
        const float y = 104;
        Text(line, x - 384, y - 18, 346, 35, 18, Accent, TextAnchor.MiddleRight);
        var rect = Area(x - 28, y - 28, 56, 56);
        Glow(x, y, 110, 110, Alpha(ink, .85f));
        Paint(fineRing, x - 28, y - 28, 56, 56, Alpha(Accent, .82f));
        ui.Paint(needle, rect, Accent, false, angle);
        Block(x - 1, y - 1, 2, 2, ivory);
    }

}
