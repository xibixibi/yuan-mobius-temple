using UnityEngine;

// 由 LoopWalker.OnGUI 驱动。选中状态以本次传入的游戏状态为准。
public sealed class LightDesk
{
    const int Width = 404, Height = 638, Margin = 16;
    const string Title = "圆与莫比乌斯环";
    static readonly string[] Codes = {
        "R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08",
        "R09", "R10", "R11", "R12", "R13", "R14", "R15"
    };
    static readonly string[] Times = { "清晨", "深夜" }, Faces = { "正面", "反面" };
    static readonly string[] BedroomFaces = { "正面 A", "反面 B" };
    static readonly string[] Dirt = { "0", "1", "2", "3", "4" };
    static readonly string[] Quality = { "低", "中", "高", "极高" }, Fsr = { "关闭", "质量模式" };

    static readonly Color Ink = new Color32(12, 21, 33, 246), Glass = new Color32(10, 18, 29, 222);
    static readonly Color Cell = new Color32(26, 40, 55, 255), Hover = new Color32(41, 61, 80, 255);
    static readonly Color Active = new Color32(62, 53, 40, 255), OverActive = new Color32(83, 69, 48, 255);
    static readonly Color Paper = new Color32(235, 243, 250, 255), Muted = new Color32(174, 193, 211, 255);
    static readonly Color Gold = new Color32(226, 192, 128, 255), Light = new Color32(255, 226, 172, 255);
    static readonly Color Rule = new Color32(189, 168, 132, 82), Moon = new Color32(181, 204, 255, 255);

    Font font;
    GUIStyle heading, body, nameStyle, note, center, right;
    float scale;
    bool paint;
    int lastFps = -1, argument;
    string fpsText, command;
    bool showingFsr;

    public void Draw(bool expanded, int room, string[] names, bool night, bool back, int dirt,
        int quality, bool fsr, bool torch, bool fly, bool hud, bool tripod, float fps, System.Action<string, int> dispatch)
    {
        paint = Event.current.type == EventType.Repaint;
        if (!expanded && (!hud || !paint)) return;
        Prepare();
        room = Mathf.Clamp(room, 0, Codes.Length - 1);
        quality = Mathf.Clamp(quality, 0, Quality.Length - 1);
        dirt = Mathf.Clamp(dirt, 0, Dirt.Length - 1);
        showingFsr=fsr;
        int rate = Mathf.Max(0, Mathf.RoundToInt(fps));
        if (paint && lastFps != rate)
        {
            lastFps = rate;
            fpsText = fps < 0 ? "实机录制" : rate > 0 ? rate.ToString() + " FPS" : "-- FPS";
        }

        Color tint = GUI.color, content = GUI.contentColor;
        command = null;
        try
        {
            GUI.contentColor = Color.white;
            if (!expanded)
            {
                Status(room, RoomName(names, room), night, back, dirt, quality, torch);
                return;
            }

            bool bedroom = room == 0;
            Fill(0, 0, Width, Height, Ink);
            Crest();
            int captionWidth = bedroom ? 148 : 164;
            Text(46, 8, captionWidth, 28, bedroom ? "R01 寝殿灯光台" : "灯光调试", heading, Paper);
            Text(46, 36, captionWidth, 20, bedroom ? "双烛 · 无侧窗 · 中央天窗" : Title, note, Muted);
            Text(198, 16, 84, 34, fpsText, right, Muted);
            Button(298, 16, 90, 34, "Tab  关闭", "close", 0);
            Fill(16, 65, 372, 1, Rule);

            Text(16, 75, 44, 30, "房间", body, Gold);
            Button(142, 75, 120, 30, tripod ? "F4  继续行走" : bedroom ? "F4  固定机位" : "F4  锁定观景", "tripod", tripod ? 0 : 1, tripod);
            Button(268, 75, 120, 30, "回到房间起点", "reset", 0);
            for (int i = 0; i < Codes.Length; i++)
            {
                int x = 16 + i % 3 * 126, y = 113 + i / 3 * 37;
                bool selected = i == room;
                Button(x, y, 120, 32, null, "room", i, selected);
                Text(x + 7, y, 27, 32, Codes[i], note, selected ? Gold : Muted);
                Text(x + 34, y, 84, 32, RoomName(names, i), nameStyle, selected ? Light : Paper);
            }

            Fill(16, 307, 372, 1, Rule);
            Options(321, "时间", "F1", "night", Times, night ? 1 : 0);
            Options(359, bedroom ? "翻面" : "正反面", "T", "back", bedroom ? BedroomFaces : Faces, back ? 1 : 0);
            Options(397, bedroom ? "污损等级" : "污损", "[ ]", "dirt", Dirt, dirt);
            Options(435, "画质", "F2", "quality", Quality, quality);
            Options(473, "FSR", "F3", "fsr", Fsr, fsr ? 1 : 0);
            Toggle(16, "F", "手持灯", "torch", torch);
            Toggle(142, "V", "飞行", "fly", fly);
            Toggle(268, "H", bedroom ? "提示" : "HUD", "hud", hud);

            Fill(16, 568, 372, 1, Rule);
            if (bedroom)
            {
                Text(16, 579, 282, 22, "[ 减轻污损    ] 加重污损    Esc 收起面板", note, Muted);
                Text(16, 602, 282, 22, tripod ? "固定机位下按 F4 恢复行走" :
                    fly ? "收起面板后，空格上升，左 Ctrl 下降" :
                    "收起面板后，用 WASD 移动，靠近灯龛按住 E", note, Muted);
            }
            else
            {
                Text(16, 579, 80, 22, "WASD  移动", note, Muted);
                Text(99, 579, 64, 22, "鼠标  环视", note, Muted);
                Text(166, 579, 54, 22, "C  蹲下", note, Muted);
                Text(224, 579, 78, 22, "Shift  跑", note, Muted);
                Text(16, 602, 80, 22, "E  机关", note, Muted);
                Text(99, 602, 64, 22, "R  路线", note, Muted);
                Text(166, 602, 54, 22, "M  标记", note, Muted);
                Text(224, 602, 78, 22, "Esc  解锁鼠标", note, Muted);
            }
            Button(306, 584, 82, 35, "退出游戏", "exit", 0);
        }
        finally
        {
            GUI.color = tint;
            GUI.contentColor = content;
        }
        // 完成当次所有控件的事件处理后才交还控制权，避免切房或关闭时改变控件顺序。
        if (command != null) dispatch?.Invoke(command, argument);
    }

    static string RoomName(string[] names, int i) =>
        names != null && i < names.Length ? names[i] ?? "" : "";

    void Status(int room, string name, bool night, bool back, int dirt, int quality, bool torch)
    {
        Fill(0, 0, 352, 62, Glass);
        Fill(0, 0, 2, 62, Gold);
        Text(14, 4, 104, 27, Title, note, Gold);
        Fill(116, 11, 1, 14, Rule);
        Text(128, 4, 30, 27, Codes[room], note, Gold);
        Text(159, 4, room == 0 ? 38 : 98, 27, name, body, Paper);
        if (room == 0)
            Text(199, 4, 58, 27, torch ? "手持灯 开" : "手持灯 关", note, torch ? Light : Muted);
        Text(259, 4, 79, 27, fpsText, right, Paper);
        Text(14, 31, 39, 24, Times[night ? 1 : 0], nameStyle, night ? Moon : Light);
        Text(56, 31, 39, 24, Faces[back ? 1 : 0], nameStyle, Paper);
        Text(98, 31, 30, 24, "污损", nameStyle, Muted);
        Text(129, 31, 18, 24, Dirt[dirt], nameStyle, Paper);
        Text(157, 31, 30, 24, showingFsr ? "FSR" : "原生", nameStyle, showingFsr ? Gold : Muted);
        Text(188, 31, 30, 24, Quality[quality], nameStyle, Paper);
        Fill(224, 36, 1, 14, Rule);
        Text(236, 31, 56, 24, "Tab 面板", note, Paper);
        Text(294, 31, 46, 24, "H 隐藏", note, Muted);
    }

    void Options(int y, string label, string key, string action, string[] labels, int current)
    {
        Text(16, y, 62, 32, label, body, Paper);
        Text(78, y, 26, 32, key, right, Muted);
        float step = 274f / labels.Length;
        for (int i = 0; i < labels.Length; i++)
            Button(120 + i * step, y, step - 6, 32, labels[i], action, i, i == current);
    }

    void Toggle(int x, string key, string label, string action, bool on)
    {
        Button(x, 519, 120, 35, null, action, on ? 0 : 1, on);
        Text(x + 11, 519, 18, 35, key, note, on ? Gold : Muted);
        Text(x + 31, 519, 56, 35, label, body, on ? Light : Paper);
        Text(x + 87, 519, 22, 35, on ? "开" : "关", right, on ? Gold : Muted);
    }

    void Button(float x, int y, float w, int h, string label, string action, int value, bool on = false)
    {
        Rect r = Area(x, y, w, h);
        if (GUI.Button(r, GUIContent.none, GUIStyle.none))
        {
            command = action;
            argument = value;
        }
        if (!paint) return;
        bool over = r.Contains(Event.current.mousePosition);
        GUI.color = on ? (over ? OverActive : Active) : (over ? Hover : Cell);
        GUI.DrawTexture(r, Texture2D.whiteTexture);
        if (on) Fill(x, y, 2, h, Gold);
        if (label != null) Text(x, y, w, h, label, center, on ? Light : Paper);
    }

    void Crest()
    {
        Fill(0, 0, Width, 1, Rule);
        Fill(16, 0, 22, 2, Gold);
        Fill(26, 14, 2, 37, Gold);
        Fill(21, 22, 1, 21, Gold);
        Fill(32, 22, 1, 21, Gold);
        Fill(16, 30, 22, 1, Gold);
    }

    // 鼠标命中和绘制共用取整后的屏幕像素边界，不缩放宿主的 GUI.matrix。
    Rect Area(float x, float y, float w, float h) => Rect.MinMaxRect(
        Mathf.Round((Margin + x) * scale), Mathf.Round((Margin + y) * scale),
        Mathf.Round((Margin + x + w) * scale), Mathf.Round((Margin + y + h) * scale));

    void Fill(float x, int y, float w, int h, Color color)
    {
        if (!paint) return;
        GUI.color = color;
        GUI.DrawTexture(Area(x, y, w, h), Texture2D.whiteTexture);
    }

    void Text(float x, int y, float w, int h, string value, GUIStyle style, Color color)
    {
        if (!paint) return;
        GUI.color = color;
        GUI.Label(Area(x, y, w, h), value, style);
    }

    GUIStyle Style(TextAnchor anchor = TextAnchor.MiddleLeft) => new GUIStyle {
        font = font, alignment = anchor, clipping = TextClipping.Clip, wordWrap = false,
        normal = { textColor = Color.white }
    };

    void Prepare()
    {
        if (heading == null)
        {
            font = Font.CreateDynamicFontFromOSFont(new[] { "Microsoft YaHei", "Microsoft YaHei UI", "SimHei" }, 18);
            heading = Style();
            body = Style();
            nameStyle = Style();
            note = Style();
            center = Style(TextAnchor.MiddleCenter);
            right = Style(TextAnchor.MiddleRight);
        }
        float fit = Mathf.Min(Screen.width / (Width + 2f * Margin), Screen.height / (Height + 2f * Margin));
        float next = Mathf.Min(fit, Mathf.Max(1f, Mathf.Min(Screen.width / 1024f, Screen.height / 900f)));
        if (scale == next) return;
        scale = next;
        heading.fontSize = Mathf.RoundToInt(19 * scale);
        body.fontSize = center.fontSize = Mathf.RoundToInt(14 * scale);
        nameStyle.fontSize = right.fontSize = Mathf.RoundToInt(13 * scale);
        note.fontSize = Mathf.RoundToInt(12 * scale);
    }

    public void Dispose()
    {
        if (font != null) Object.Destroy(font);
        font = null;
        heading = body = nameStyle = note = center = right = null;
        scale = 0;
    }
}
