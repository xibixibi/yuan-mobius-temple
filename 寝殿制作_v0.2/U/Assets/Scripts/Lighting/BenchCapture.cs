using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using static System.FormattableString;

// LoopWalker 在 Update 的独占测试分支调用 Tick。每个间隔归给开始它的那一帧。
public sealed class BenchCapture
{
    const int Warmup = 30, Samples = 200, TimeoutSeconds = 60;
    struct Shot
    {
        public int room, dirt, quality;
        public bool night, back, fsr;
    }
    struct Frame
    {
        public int number, gc;
        public double end, ms;
        public long? allocated;
        public ulong? stamp;
        public double? cpu, gpu;
    }

    readonly List<Shot> shots = new List<Shot>(300);
    readonly List<Frame> frames = new List<Frame>(1024);
    readonly double[] sorted = new double[Samples];
    readonly FrameTiming[] timings = new FrameTiming[1];
    readonly Action<int, bool, bool, int, int, bool> apply;
    readonly Func<bool> ready;
    readonly Camera cam;
    StreamWriter summary, raw, log;
    ProfilerRecorder allocations;
    Quaternion pose;
    bool active, timingEnabled;
    int index = -1, warmStart, lastFrame, lastGC, slowTotal;
    double start, last, totalMs;
    ulong lastStamp;

    public BenchCapture(string folder, Action<int, bool, bool, int, int, bool> apply, Func<bool> ready, Camera cam)
    {
        this.apply = apply;
        this.ready = ready;
        this.cam = cam;
        var args = Environment.GetCommandLineArgs();
        int flag = Array.IndexOf(args, "-benchStudio");
        if (flag < 1 || Application.platform != RuntimePlatform.WindowsPlayer) return;
        try
        {
            if (Application.isBatchMode || SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null ||
                flag + 1 >= args.Length || string.IsNullOrWhiteSpace(folder) || !cam || apply == null || ready == null)
                throw new ArgumentException("BenchCapture requires a rendered Windows Player, output folder, camera and callbacks.");
            bool Enabled(string key) { int i = Array.IndexOf(args, key); return i > 0 && i + 1 < args.Length && args[i + 1] == "1"; }
            bool all = Enabled("-benchAll"), quick = Enabled("-benchQuick");
            bool fsrSet=Enabled("-benchFSRAll"), presets=Enabled("-benchPresets");
            if(fsrSet && presets) throw new ArgumentException("Choose one sample group.");
            all|=fsrSet||presets;
            if (all && quick) throw new ArgumentException("Conflicting benchmark modes.");
            Plan(all, quick,fsrSet,presets);
            Directory.CreateDirectory(folder);
            StreamWriter Open(string name) => new StreamWriter(new FileStream(Path.Combine(folder, name),
                FileMode.CreateNew, FileAccess.Write, FileShare.Read), new UTF8Encoding(false));
            log = Open("run.log");
            summary = Open("summary.csv");
            raw = Open("frames.csv");
            Application.runInBackground = true;
            timingEnabled = FrameTimingManager.IsFeatureEnabled();
            try { allocations = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Allocated In Frame"); }
            catch (Exception ex) { log.WriteLine($"GC Allocated In Frame unavailable: {ex.Message}"); }
            log.WriteLine(Invariant($"{DateTime.UtcNow:O} mode={(fsrSet?"fsr":presets?"tiers":all?"all":quick?"quick":"default")} segments={shots.Count} warmup={Warmup} samples={Samples} frame_timing={timingEnabled}"));
            log.WriteLine($"Unity {Application.unityVersion} | {SystemInfo.operatingSystem} | {SystemInfo.processorType} | {SystemInfo.graphicsDeviceName} | {SystemInfo.graphicsDeviceVersion}");
            summary.WriteLine("segment,room,night,back,dirt,quality,fsr_requested,screen_w,screen_h,camera_w,camera_h,desktop_w,desktop_h,urp_render_scale,urp_fsr,vsync,target_fps,transition_frames,transition_ms,transition_max_ms,warmup_frames,warmup_ms,steady_frames,steady_ms,mean_fps,low_1pct_fps,p50_ms,p95_ms,p99_ms,max_ms,below_60_pct,gc0_count,gc_alloc_bytes,alloc_n,cpu_mean_ms,cpu_n,gpu_mean_ms,gpu_n");
            raw.WriteLine("segment,unity_frame,phase,end_realtime_s,interval_ms,gc0_count,gc_alloc_bytes,timing_frame_start,cpu_latest_ms,gpu_latest_ms");
            log.Flush();
            active = true;
        }
        catch (Exception ex) { Finish(2, ex.ToString()); }
    }

    void Plan(bool all, bool quick,bool fsrSet,bool presets)
    {
        void Add(int room, int state, int dirt, int q, bool fsr) => shots.Add(new Shot {
            room = room, night = (state & 1) != 0, back = (state & 2) != 0, dirt = dirt, quality = q, fsr = fsr
        });
        void Focus(int q, bool fsr)
        {
            Add(0, 0, 4, q, fsr);
            Add(5, 1, 4, q, fsr);
            Add(14, 3, 4, q, fsr);
            if (quick) Add(7, 2, 4, q, fsr);
        }
        for (int pass = 0; pass < (presets ? 3 : all ? 1 : 2); pass++)
        {
            if (quick) { Focus(3, pass == 1); continue; }
            for (int room = 0; room < 15; room++)
                for (int state = 0; state < 4; state++)
                    for (int dirt = all ? 0 : 4; dirt <= 4; dirt++)
                        Add(room, state, dirt, presets?pass:3, fsrSet||(!all&&pass==1));
        }
        if (!all && !quick) for (int q = 0; q < 3; q++) Focus(q, false);
    }

    void Next()
    {
        if (++index == shots.Count)
        {
            int n = index * Samples;
            Finish(0, Invariant($"segments={index} steady_frames={n} mean_fps={1000 * n / totalMs:F3} below_60_pct={100.0 * slowTotal / n:F3}"));
            return;
        }
        var s = shots[index];
        frames.Clear();
        warmStart = -1;
        lastFrame = Time.frameCount;
        lastGC = GC.CollectionCount(0);
        start = last = Time.realtimeSinceStartupAsDouble;
        apply(s.room, s.night, s.back, s.dirt, s.quality, s.fsr);
        QualitySettings.vSyncCount = 0;
        Application.targetFrameRate = -1;
        OnDemandRendering.renderFrameInterval = 1;
        if (timingEnabled) FrameTimingManager.CaptureFrameTimings();
    }

    public void Tick()
    {
        if (!active) return;
        try
        {
            if (index < 0) { Next(); return; }
            double now = Time.realtimeSinceStartupAsDouble;
            int gc = GC.CollectionCount(0);
            var f = new Frame { number = lastFrame, end = now, ms = (now - last) * 1000, gc = gc - lastGC };
            if (f.ms <= 0) throw new InvalidOperationException("Non-positive Update interval.");
            last = now;
            lastGC = gc;
            lastFrame = Time.frameCount;
            if (allocations.Valid && allocations.Count > 0 && allocations.LastValue >= 0)
                f.allocated = allocations.LastValue;
            if (timingEnabled && FrameTimingManager.GetLatestTimings(1, timings) > 0)
            {
                var t = timings[0];
                if (t.frameStartTimestamp > lastStamp)
                {
                    f.stamp = lastStamp = t.frameStartTimestamp;
                    if (t.cpuFrameTime > 0 && !double.IsInfinity(t.cpuFrameTime)) f.cpu = t.cpuFrameTime;
                    if (t.gpuFrameTime > 0 && !double.IsInfinity(t.gpuFrameTime)) f.gpu = t.gpuFrameTime;
                }
            }
            frames.Add(f);
            bool stable = ready();
            if (!stable)
            {
                if (warmStart >= 0) cam.transform.localRotation = pose;
                warmStart = -1;
            }
            if (warmStart < 0)
            {
                if (now - start >= TimeoutSeconds)
                {
                    WriteFrames(frames.Count);
                    Finish(3, Invariant($"ready timeout segment={index + 1} room=R{shots[index].room + 1:D2} elapsed_s={now - start:F3}"));
                    return;
                }
                if (stable)
                {
                    warmStart = frames.Count;
                    if (frames.Capacity < warmStart + Warmup + Samples) frames.Capacity = warmStart + Warmup + Samples;
                    pose = cam.transform.localRotation;
                }
            }
            if (warmStart >= 0)
            {
                if (frames.Count == warmStart + Warmup + Samples)
                {
                    cam.transform.localRotation = pose;
                    Report();
                    Next();
                    return;
                }
                // 固定镜头光心，仅绕初始朝向缓慢摆动。
                float t = (float)(now - frames[warmStart - 1].end);
                cam.transform.localRotation = pose * Quaternion.Euler(.24f * Mathf.Sin(1.7f * t), .65f * Mathf.Sin(1.1f * t), 0);
            }
            if (timingEnabled) FrameTimingManager.CaptureFrameTimings();
        }
        catch (Exception ex) { Finish(2, ex.ToString()); }
    }

    void WriteFrames(int firstWarm)
    {
        for (int i = 0; i < frames.Count; i++)
        {
            var f = frames[i];
            string phase = i < firstWarm ? "transition" : i < firstWarm + Warmup ? "warmup" : "steady";
            raw.WriteLine(Invariant($"{index + 1},{f.number},{phase},{f.end:R},{f.ms:R},{f.gc},{f.allocated},{f.stamp},{f.cpu:R},{f.gpu:R}"));
        }
        raw.Flush();
    }

    void Report()
    {
        var s = shots[index];
        var desktop = Screen.currentResolution;
        var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
        int? fsr = urp ? Convert.ToInt32(urp.upscalingFilter == UpscalingFilterSelection.FSR) : (int?)null;
        double transitionMax = 0, ms = 0, cpu = 0, gpu = 0, tail = 0;
        int gc = 0, slow = 0, cpuN = 0, gpuN = 0, allocN = 0;
        long allocated = 0;
        int first = warmStart + Warmup;
        double transition = (frames[warmStart - 1].end - start) * 1000;
        double warm = (frames[first - 1].end - frames[warmStart - 1].end) * 1000;
        for (int i = 0; i < warmStart; i++) transitionMax = Math.Max(transitionMax, frames[i].ms);
        for (int i = 0; i < Samples; i++)
        {
            var f = frames[first + i];
            sorted[i] = f.ms;
            ms += f.ms;
            if (f.ms > 1000.0 / 60) slow++;
            gc += f.gc;
            if (f.allocated.HasValue) { allocated += f.allocated.Value; allocN++; }
            if (f.cpu.HasValue) { cpu += f.cpu.Value; cpuN++; }
            if (f.gpu.HasValue) { gpu += f.gpu.Value; gpuN++; }
        }
        Array.Sort(sorted);
        const int worst = Samples / 100;
        for (int i = 0; i < worst; i++) tail += sorted[Samples - i - 1];
        double P(int p) => sorted[(Samples * p + 99) / 100 - 1];
        double fps = 1000 * Samples / ms, low = 1000 * worst / tail;
        double? Mean(double sum, int n) => n > 0 ? sum / n : (double?)null;
        long? bytes = allocN > 0 ? allocated : (long?)null;
        string key = Invariant($"{index + 1},R{s.room + 1:D2},{(s.night ? 1 : 0)},{(s.back ? 1 : 0)},{s.dirt},{s.quality},{(s.fsr ? 1 : 0)}");
        WriteFrames(warmStart);
        summary.Write(key);
        summary.Write(Invariant($",{Screen.width},{Screen.height},{cam.pixelWidth},{cam.pixelHeight},{desktop.width},{desktop.height},{urp?.renderScale:R},{fsr},{QualitySettings.vSyncCount},{Application.targetFrameRate}"));
        summary.Write(Invariant($",{warmStart},{transition:R},{transitionMax:R},{Warmup},{warm:R},{Samples},{ms:R},{fps:R},{low:R},{P(50):R},{P(95):R},{P(99):R},{P(100):R}"));
        summary.WriteLine(Invariant($",{100.0 * slow / Samples:R},{gc},{bytes},{allocN},{Mean(cpu,cpuN):R},{cpuN},{Mean(gpu,gpuN):R},{gpuN}"));
        summary.Flush();
        totalMs += ms;
        slowTotal += slow;
        log.WriteLine(Invariant($"{key} mean_fps={fps:F2} low_1pct_fps={low:F2} p99_ms={P(99):F3} below_60={slow}/{Samples}"));
        log.Flush();
    }

    void Finish(int code, string reason)
    {
        active = false;
        try
        {
            if (allocations.Valid) allocations.Dispose();
            raw?.Dispose();
            summary?.Dispose();
            log?.WriteLine(Invariant($"{DateTime.UtcNow:O} exit={code} {reason}"));
            log?.Dispose();
            if (code != 0) Debug.LogError(reason);
        }
        catch (Exception ex) { code = 2; Debug.LogException(ex); }
        finally { Application.Quit(code); }
    }
}
