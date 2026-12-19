using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

// 按绘制顺序复用图元和字块。主菜单、游戏与行囊共用坐标系，也可以在验收相机上逐帧绘制。
public sealed class TempleCanvas : IDisposable
{
    readonly Canvas canvas;
    readonly List<RawImage> images = new List<RawImage>();
    readonly List<Text> labels = new List<Text>();
    readonly List<TempleGlyphRun> runs = new List<TempleGlyphRun>();
    int runIndex, usedRuns, glyphMissing, glyphClipped;
    internal Func<TempleCanvas, string, Rect, int, Color, TextAnchor, int> FallbackDraw;
    internal Func<char, bool> FallbackHas;
    readonly bool automated;
    int imageIndex, labelIndex, layer, usedLabels, usedImages;
    Vector2 pressedAt;
    bool clicked, pressed;

    internal bool Overlay => canvas && canvas.renderMode == RenderMode.ScreenSpaceOverlay;
    public Vector2 Mouse { get; private set; }
    public float Scroll { get; private set; }
    public bool PointerDown { get; private set; }
    public bool PointerHeld { get; private set; }
    public int MissingCharacters { get; private set; }
    public int TruncatedLabels { get; private set; }

    public TempleCanvas(Camera camera, bool offscreen, bool isolated = false)
    {
        automated = offscreen || isolated;
        var go = new GameObject("神殿界面", typeof(RectTransform));
        go.layer = 5;
        canvas = go.AddComponent<Canvas>();
        canvas.renderMode = offscreen ? RenderMode.ScreenSpaceCamera : RenderMode.ScreenSpaceOverlay;
        if (offscreen)
        {
            canvas.worldCamera = camera;
            canvas.planeDistance = .065f;
        }
        canvas.pixelPerfect = true;
        canvas.sortingOrder = 100;
    }

    public void Begin()
    {
        Mouse = automated ? new Vector2(-1, -1) : new Vector2(Input.mousePosition.x, Screen.height - Input.mousePosition.y);
        Scroll = automated ? 0 : -Input.mouseScrollDelta.y;
        PointerDown = !automated && Input.GetMouseButtonDown(0);
        PointerHeld = !automated && Input.GetMouseButton(0);
        Poll(!automated && Input.GetMouseButtonUp(0));
    }

    // 验收使用同一套按下和松开判定。不会接管桌面鼠标或向其他应用发送输入。
    internal void TestPointer(Vector2 point, bool down)
    {
        if (!automated) throw new InvalidOperationException("Only available to the offscreen QA player.");
        Mouse = point;
        PointerDown = PointerHeld = down;
        Poll(!down);
    }

    void Poll(bool up)
    {
        if (PointerDown)
        {
            pressedAt = Mouse;
            pressed = true;
        }
        clicked = pressed && up;
        if (!PointerHeld && !PointerDown) pressed = false;
        layer = imageIndex = labelIndex = runIndex = glyphMissing = glyphClipped = 0;
    }

    public void End()
    {
        for (int i = labelIndex; i < usedLabels; ++i) labels[i].gameObject.SetActive(false);
        for (int i = imageIndex; i < usedImages; ++i) images[i].gameObject.SetActive(false);
        for (int i = runIndex; i < usedRuns; ++i) runs[i].gameObject.SetActive(false);
        usedRuns = runIndex;
        usedLabels = labelIndex;
        usedImages = imageIndex;
    }

    public void CheckText()
    {
        MissingCharacters = glyphMissing;
        TruncatedLabels = glyphClipped;
        for (int i = 0; i < usedLabels; ++i)
        {
            var line = labels[i];
            if (line.preferredHeight > line.rectTransform.rect.height + 2) TruncatedLabels++;
            foreach (var c in line.text)
                if (!char.IsWhiteSpace(c) && !line.font.HasCharacter(c)) MissingCharacters++;
        }
    }

    T Create<T>(string name) where T : Graphic
    {
        var node = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer));
        node.layer = 5;
        var rect = (RectTransform)node.transform;
        rect.SetParent(canvas.transform, false);
        rect.pivot = rect.anchorMin = rect.anchorMax = new Vector2(0, 1);
        var graphic = node.AddComponent<T>();
        graphic.raycastTarget = false;
        return graphic;
    }

    void Layout(Graphic element, Rect rect, Color tint)
    {
        if (!element.gameObject.activeSelf) element.gameObject.SetActive(true);
        var tr = element.rectTransform;
        if (tr.GetSiblingIndex() != layer) tr.SetSiblingIndex(layer);
        layer++;
        var pos = new Vector2(Mathf.Round(rect.x), -Mathf.Round(rect.y));
        var size = new Vector2(Mathf.Max(1, Mathf.Round(rect.width)), Mathf.Max(1, Mathf.Round(rect.height)));
        if (tr.anchoredPosition != pos) tr.anchoredPosition = pos;
        if (tr.sizeDelta != size) tr.sizeDelta = size;
        if (element.color != tint) element.color = tint;
    }

    public void Paint(Texture texture, Rect rect, Color color, bool mirror = false, float bearing = 0)
    {
        if (rect.width <= 0 || rect.height <= 0 || color.a <= 0) return;
        if (imageIndex == images.Count) images.Add(Create<RawImage>("光"));
        RawImage image = images[imageIndex++];
        image.texture = texture;
        image.uvRect = mirror ? new Rect(1, 0, -1, 1) : new Rect(0, 0, 1, 1);
        var tr = image.rectTransform;
        bool turned = Mathf.Abs(bearing) > .001f;
        var pivot = turned ? new Vector2(.5f, .5f) : new Vector2(0, 1);
        if (tr.pivot != pivot) tr.pivot = pivot;
        var rotation = turned ? Quaternion.Euler(0, 0, -bearing) : Quaternion.identity;
        if (tr.localRotation != rotation) tr.localRotation = rotation;
        if (turned) rect.position = rect.center;
        Layout(image, rect, color);
    }

    public void Text(string text, Rect rect, Font font, int size, Color color, TextAnchor align)
    {
        if (string.IsNullOrEmpty(text) || color.a <= 0) return;
        if (FallbackDraw != null)
        {
            int required = FallbackDraw(this, text, rect, size, color, align);
            if (automated)
            {
                if (required > rect.height + 2 && glyphClipped++ == 0)
                    Debug.LogWarning($"备用字形高度 {required} / {rect.height}  {text}");
                foreach (char ch in text) if (!char.IsWhiteSpace(ch) && !FallbackHas(ch)) glyphMissing++;
            }
            return;
        }
        if (labelIndex == labels.Count)
        {
            var value = Create<Text>("字");
            value.supportRichText = false;
            value.horizontalOverflow = HorizontalWrapMode.Wrap;
            value.verticalOverflow = VerticalWrapMode.Truncate;
            value.alignByGeometry = false;
            value.resizeTextForBestFit = false;
            labels.Add(value);
        }
        var line = labels[labelIndex++];
        line.font = font;
        line.fontSize = size;
        line.alignment = align;
        line.text = text;
        Layout(line, rect, color);
    }

    public void GlyphRun(Texture atlas, Rect bounds, int key, Func<VertexHelper,bool> build, Color tint)
    {
        if (runIndex == runs.Count) runs.Add(Create<TempleGlyphRun>("字形"));
        var entry = runs[runIndex++];
        Layout(entry,bounds,tint);
        entry.Set(atlas,key,build);
    }

    public bool Button(Rect rect)
    {
        if (!clicked || !rect.Contains(Mouse) || !rect.Contains(pressedAt)) return false;
        clicked = false;
        return true;
    }

    public void Dispose()
    {
        if (canvas) Object.Destroy(canvas.gameObject);
    }
}
