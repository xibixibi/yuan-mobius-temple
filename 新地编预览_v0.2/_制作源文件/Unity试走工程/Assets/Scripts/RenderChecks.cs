using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using Timer = System.Diagnostics.Stopwatch;

// 独立 Player 性能测试。每次提交完整 URP 帧后同步读取一个像素，避免只量到 CPU 发指令的时间。
// 数值含同步开销。它与显示器上的帧率分开报告，不统计 PNG 编码、过场加载或窗口等待。
public sealed partial class LoopWalker
{
    const int PrepareFrames = 24, SampleFrames = 120;
    static readonly string[] Views = { "标题", "童鞋", "寝殿", "餐厅", "圣堂", "油灯与墓窖", "镜面圣堂", "溪谷" };
    readonly List<double> gpu = new List<double>(SampleFrames);
    readonly List<double> totalMs = new List<double>(SampleFrames);
    readonly StringBuilder summary = new StringBuilder();
    readonly StringBuilder timings = new StringBuilder();
    static readonly CultureInfo Digits = CultureInfo.InvariantCulture;
    string performanceFile;
    RenderTexture surface;
    RenderPipeline.StandardRequest request;
    Texture2D pixel;
    int phase, stepNo, collections;
    long beginTime;
    float maxBudget;
    bool performanceFailed;

    void BeginRenderSample()
    {
        if (phase >= Views.Length) return;
        if (surface == null)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(performanceFile)));
            int w = Screen.width, h = Screen.height;
            surface = RenderTexture.GetTemporary(w,h,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            request = new RenderPipeline.StandardRequest { destination = surface };
            pixel = new Texture2D(1,1,TextureFormat.RGB24,false);
            float.TryParse(Argument("-templeMaxP95"),NumberStyles.Float,Digits,out maxBudget);
            summary.AppendLine($"Unity {Application.unityVersion}　{SystemInfo.graphicsDeviceName}　{SystemInfo.graphicsDeviceType}　{w} × {h}");
            summary.AppendLine($"逐场景预热 {PrepareFrames} 帧，采样 {SampleFrames} 帧。单位毫秒。含逻辑、界面、渲染和同步读回，不含窗口呈现和载入。");
            summary.AppendLine("场景\t平均\tP50\tP95\tP99\t最慢\t渲染P95\tGC");
            timings.AppendLine("scene,sample,script_ui_render_ms,render_sync_ms");
        }
        if (stepNo == 0)
        {
            gpu.Clear();
            totalMs.Clear();
            switch (phase)
            {
                case 1: BeginStory(); break;
                case 2: SkipStory(); wakeFade = 0; break;
                case 3: ViewAt(new Vector3(2,8,-48),178,0); break;
                case 4: ViewAt(new Vector3(0,8,-84),180,-6); hintLeft = 9; break;
                case 5: book.Pickup("R09-A"); ViewAt(new Vector3(0,-5.5f,-52),180,0); break;
                case 6: NewScenario(true); wakeFade = 0; ViewAt(new Vector3(0,8,-84),180,-8); break;
                case 7: journey.ending = "True"; Show(ScreenMode.Ending); RevealEnding(); break;
            }
        }
        if (stepNo == PrepareFrames) collections = GC.CollectionCount(0);
        beginTime = Timer.GetTimestamp();
        const float dt = 1f / 60f;
        float t = stepNo * dt;
        if (memory != null) { storyTime = t + 2; memory.Step(storyTime, false); }
        else if (valley != null) { storyTime = t + 4.1f; valley.Step(storyTime, false); }
        else if (mode == ScreenMode.Playing)
            Simulate(new Command { look = new Vector2(.22f * Mathf.Cos(t*3), .074f * Mathf.Sin(t*2)) },dt);
        else TitleCamera();
    }

    void MeasureView()
    {
        if (phase >= Views.Length || !surface || !pixel) return;
        Canvas.ForceUpdateCanvases();
        var previous = RenderTexture.active;
        long renderStart = Timer.GetTimestamp();
        RenderPipeline.SubmitRenderRequest(view, request);
        RenderTexture.active = surface;
        pixel.ReadPixels(new Rect(surface.width/2,surface.height/2,1,1),0,0,false);
        RenderTexture.active = previous;
        long end = Timer.GetTimestamp();
        if (stepNo++ < PrepareFrames) return;
        double render = (end - renderStart) * 1000.0 / Timer.Frequency;
        double all = (end - beginTime) * 1000.0 / Timer.Frequency;
        gpu.Add(render);
        totalMs.Add(all);
        if (totalMs.Count != SampleFrames) return;
        int gc = GC.CollectionCount(0) - collections;
        double sum = 0;
        for (int i=0;i<totalMs.Count;i++)
        {
            timings.AppendFormat(Digits,"{0},{1},{2:F4},{3:F4}\n",Views[phase],i,totalMs[i],gpu[i]);
            sum += totalMs[i];
        }
        gpu.Sort();
        totalMs.Sort();
        double Percent(List<double> times, float quantile) => times[Mathf.CeilToInt(times.Count * quantile) - 1];
        double p95 = Percent(totalMs,.95f);
        if (maxBudget > 0 && p95 > maxBudget) performanceFailed = true;
        var line = string.Format(Digits,"{0}\t{1:F2}\t{2:F2}\t{3:F2}\t{4:F2}\t{5:F2}\t{6:F2}\t{7}",
            Views[phase], sum/SampleFrames,Percent(totalMs,.5f),p95,Percent(totalMs,.99f),totalMs[SampleFrames-1],Percent(gpu,.95f),gc);
        summary.AppendLine(line);
        Debug.Log("TEMPLE_RENDER " + line);
        stepNo = 0;
        phase++;
        File.WriteAllText(performanceFile,summary.ToString(),Encoding.UTF8);
        if (phase == Views.Length)
        {
            File.WriteAllText(Path.ChangeExtension(performanceFile,"csv"),timings.ToString(),Encoding.UTF8);
            Application.Quit(performanceFailed ? 4 : 0);
        }
    }

    void EndRenderChecks()
    {
        if (surface) RenderTexture.ReleaseTemporary(surface);
        if (pixel) Destroy(pixel);
    }
}
