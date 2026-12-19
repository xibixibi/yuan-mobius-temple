using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

public sealed partial class LoopWalker
{
    Font serif, body, titleFont;
    TempleCanvas ui;
    TempleGlyphs bundled;
    string dragging;
    Texture2D shade, aura, medallion, sealIcon, fineRing, ember, needle;
    float unit, width, height;
    readonly Color ink = new Color(.031f, .038f, .073f);
    readonly Color ivory = new Color(1, .958f, .85f);
    readonly Color gold = new Color(.95f, .781f, .48f);
    readonly Color pearl = new Color(.90f, .91f, .94f);
    readonly Color mist = new Color(.69f, .72f, .79f);
    readonly Color silver = new Color(.64f, .86f, 1);
    readonly Color coral = new Color(1, .51f, .33f);
    Color Accent => activeRun && rites.LocalBack ? silver : gold;
    bool confirmFromPause;
    bool menuHotkey;
    Vector2 lastMouse;
    const float Tau = 2 * Mathf.PI;

    void PrepareInterface()
    {
        ui = new TempleCanvas(view, captureFolder != null || performanceFile != null || liveJourney, automated);
        string fonts = Path.Combine(Application.streamingAssetsPath, "Fonts");
        string repertoire = File.ReadAllText(Path.Combine(fonts, "characters.txt"));
        bool HasSystemFonts()
        {
            var available = new HashSet<string>(Font.GetOSInstalledFontNames(), StringComparer.OrdinalIgnoreCase);
            Font Typeface(params string[] options)
            {
                var chosen = new List<string>();
                foreach (string name in options) if (available.Contains(name)) chosen.Add(name);
                chosen.Add("Microsoft YaHei");
                chosen.Add("Arial");
                return Font.CreateDynamicFontFromOSFont(chosen.ToArray(), 32);
            }
            serif = Typeface("Noto Serif SC", "SimSun", "宋体", "Microsoft JhengHei", "Noto Serif CJK SC");
            body = Typeface("Microsoft YaHei UI", "Microsoft YaHei", "微软雅黑", "Noto Sans SC", "Noto Sans CJK SC", "Microsoft JhengHei", "Microsoft JhengHei UI", "DengXian");
            titleFont = Typeface("STZhongsong", "华文中宋", "Noto Serif SC", "SimSun", "Noto Sans SC", "Microsoft JhengHei");
            bool Covers(Font font)
            {
                if (!font) return false;
                foreach (char c in repertoire) if (!char.IsWhiteSpace(c) && !font.HasCharacter(c)) return false;
                return true;
            }
            return Covers(body) && Covers(serif) && Covers(titleFont);
        }
        bool useBundle = Argument("-templeFont") == "bundle";
        if (!useBundle)
        {
            try { useBundle = !HasSystemFonts(); }
            catch (Exception e)
            {
                Debug.LogWarning("无法检查系统字体，改用随包字体。 " + e.GetType().Name);
                useBundle = true;
            }
        }
        if (useBundle)
        {
            bundled = new TempleGlyphs(Path.Combine(fonts, "NotoSansSC-VF.ttf"), repertoire);
            ui.FallbackDraw = bundled.Draw;
            ui.FallbackHas = bundled.Has;
            Debug.Log("TEMPLE_FONT Noto Sans SC / bundled");
        }
        else Debug.Log("TEMPLE_FONT system");
        shade = SoftTexture(256, 1, (x, y) => 1 - Mathf.SmoothStep(0, 1, x));
        aura = SoftTexture(128, 128, (x, y) => Mathf.Pow(Mathf.Clamp01(1 - 4 * ((x - .5f) * (x - .5f) + (y - .5f) * (y - .5f))), 2));
        medallion = MakeMedallion(512, true);
        sealIcon = MakeMedallion(112, false);
        needle = SoftTexture(128, 128, (x, y) => {
            float u = Mathf.Abs(x - .5f);
            float d = Mathf.Min((.96f - y) * .39f - u, y - .32f + u * .78f);
            return Mathf.Clamp01(d * 105) * (x < .5f ? 1f : .71f);
        });
        ember = SoftTexture(64, 96, (x, y) => {
            float a = (x - .5f + .075f * Mathf.Sin(y * 6)) * 2;
            float b = (y - .42f) * 2.35f;
            return Mathf.Clamp01((1 - b * b - a * a * (3 + y * 6)) * 10);
        });
        fineRing = SoftTexture(96, 96, (x, y) =>
            Mathf.Clamp01(1.45f - 95 * Mathf.Abs(Mathf.Sqrt((x - .5f) * (x - .5f) + (y - .5f) * (y - .5f)) - .457f)));
    }

    static Texture2D SoftTexture(int w, int h, Func<float, float, float> opacity)
    {
        var texture = new Texture2D(w, h, TextureFormat.RGBA32, false) {
            wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear
        };
        var pixels = new Color32[w * h];
        for (int y = 0; y < h; ++y)
            for (int x = 0; x < w; ++x)
                pixels[y * w + x] = new Color32(255, 255, 255,
                    (byte)(255 * Mathf.Clamp01(opacity((x + .5f) / w, (y + .5f) / h))));
        texture.SetPixels32(pixels);
        texture.Apply(false, true);
        return texture;
    }

    static Texture2D MakeMedallion(int size, bool detailed)
    {
        return SoftTexture(size, size, (x, y) => {
            x = (x - .5f) * 2;
            y = (y - .5f) * 2;
            float r = Mathf.Sqrt(x * x + y * y);
            float a = Mathf.Atan2(y, x);
            float Line(float distance, float weight) => Mathf.Clamp01((weight - Mathf.Abs(distance)) * size * .5f + .5f);
            float stroke = detailed ? .0065f : .023f;
            float alpha = Line(r - .725f, stroke);
            float petal = .535f + .145f * Mathf.Cos(8 * a);
            alpha = Mathf.Max(alpha, Line(r - petal, stroke * 1.25f));
            if (detailed)
            {
                alpha = Mathf.Max(alpha, .58f * Line(r - .67f, stroke));
                alpha = Mathf.Max(alpha, .83f * Line(r - .78f, stroke * .8f));
                float pin = Mathf.Abs(Mathf.Sin(a * 48));
                if (r > .795f && r < .823f + .025f * Mathf.Cos(12 * a))
                    alpha = Mathf.Max(alpha, .9f * Line(pin, .075f));
                if (r > .715f && r < .986f - .17f * Mathf.Abs(Mathf.Sin(2 * a)))
                    alpha = Mathf.Max(alpha, Line(Mathf.Sin(a * 4), .012f));
                alpha = Mathf.Max(alpha, .64f * Line(r - (.54f - .146f * Mathf.Cos(8 * a)), stroke));
            }
            if (detailed) return alpha;
            float flame = Mathf.Sqrt(x * x + (y + .05f) * (y + .05f));
            float drop = flame - .19f - .079f * Mathf.Sin(a);
            alpha = Mathf.Max(alpha, Line(drop, stroke * 2));
            float diamond = Mathf.Abs(x) + Mathf.Abs(y + .048f) * .64f;
            return Mathf.Max(alpha, Mathf.Clamp01((.078f - diamond) * size));
        });
    }

    void DisposeInterface()
    {
        ui?.Dispose();
        bundled?.Dispose();
        foreach (var texture in new[] { shade, aura, medallion, sealIcon, fineRing, ember, needle })
            if (texture) Destroy(texture);
        if (serif) Destroy(serif);
        if (body) Destroy(body);
        if (titleFont) Destroy(titleFont);
    }

    static Color Alpha(Color value, float alpha)
    {
        value.a = Mathf.Clamp01(alpha);
        return value;
    }

    Rect Area(float x, float y, float w, float h) => new Rect(x * unit, y * unit, w * unit, h * unit);

    void Paint(Texture image, float x, float y, float w, float h, Color color)
    {
        if (w <= 0 || h <= 0 || color.a <= 0) return;
        ui.Paint(image, Area(x, y, w, h), color);
    }

    void Block(float x, float y, float w, float h, Color color) =>
        Paint(Texture2D.whiteTexture, x, y, w, h, color);

    void Rule(float x, float y, float w, Color color) => Block(x, y, w, Mathf.Max(1 / unit, .8f), color);

    void Text(string text, float x, float y, float w, float h, int size, Color color,
        TextAnchor anchor = TextAnchor.MiddleLeft, Font font = null, bool shadow = true)
    {
        if (string.IsNullOrEmpty(text) || color.a <= .001f) return;
        var family = font ? font : body;
        int pixelSize = Mathf.Max(10, Mathf.RoundToInt(size * unit));
        Rect rect = Area(x, y, w, h);
        if (shadow)
            ui.Text(text, new Rect(rect.x + 1, rect.y + 1.5f, rect.width, rect.height), family, pixelSize,
                new Color(0, 0, .012f, .8f * color.a), anchor);
        ui.Text(text, rect, family, pixelSize, color, anchor);
    }

    void Center(string text, float y, float w, float h, int size, Color color, Font type = null) =>
        Text(text, (width - w) * .5f, y, w, h, size, color, TextAnchor.MiddleCenter, type);

    void Glow(float x, float y, float w, float h, Color tint) =>
        Paint(aura, x - w * .5f, y - h * .5f, w, h, tint);

    void FadeRight(float x, float y, float w, float h, Color tint)
    {
        ui.Paint(shade, Area(x, y, w, h), tint, true);
    }

    void LateUpdate()
    {
        if (simulation || mode == ScreenMode.Error || ui == null) return;
        float frame = Mathf.Min(.1f, Time.unscaledDeltaTime);
        if (!activeRun && memory == null) air?.Step(frame,5,false,false,1,0,settings.gentleMotion,settings.brightness);
        if (activeRun && mode == ScreenMode.Playing)
        {
            float light = rites.Dark ? (book.Lit ? .42f : .045f) : settings.brightness;
            air?.Step(frame,room,rites.LocalBack,rites.InSub,rites.Amplitude,journey.flips + rites.Dirt,settings.gentleMotion,light);
        }
        if (dragging != "界面大小" || mode != ScreenMode.Options || unit == 0)
            unit = Mathf.Min(Screen.height / 900f, Screen.width / 1300f) * settings.uiScale;
        unit = Mathf.Min(unit, Mathf.Min(Screen.width / 1170f, Screen.height / 780f));
        unit = Mathf.Max(.1f, unit);
        width = Screen.width / unit;
        height = Screen.height / unit;
        ui.Begin();
        if (mode == ScreenMode.Bag) book.Draw(serif, ui);
        else if (mode == ScreenMode.Playing) DrawHud();
        else DrawMenu();
        if (saveFailed && activeRun && mode == ScreenMode.Ending && !InMovie)
        {
            Block(0,height-52,width,52,Alpha(ink,.95f));
            Center("结局尚未保存。离开时将重试。",height-49,900,44,20,coral);
        }
        ui.End();
        guiFrames++;
        if (performanceFile != null) MeasureView();
        else if (liveJourney && liveStarted)
        {
            try { RenderJourneyFrame(); }
            catch (Exception exception) { StartupFailure(exception); }
        }
    }

    void OnGUI()
    {
        if (mode != ScreenMode.Error) return;
        var notice = new GUIStyle(GUI.skin.label) { fontSize = 20, wordWrap = true };
        if (body) notice.font = body;
        GUI.Box(new Rect(17, 15, Screen.width - 34, Screen.height - 30), "");
        GUI.Label(new Rect(35, 30, Screen.width - 70, Screen.height - 110), failure, notice);
        if (GUI.Button(new Rect(35, Screen.height - 70, 150, 40), "Exit / 退出")) Application.Quit();
    }
}
