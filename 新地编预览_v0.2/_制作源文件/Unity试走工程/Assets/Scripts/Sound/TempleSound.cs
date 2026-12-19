using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;

// Music is mixed locally at the listener. None of these aesthetic sounds are physical NPC noise events.
public sealed class TempleSound : IDisposable
{
    readonly Queue<TempleTake> pending = new Queue<TempleTake>();
    readonly Dictionary<string, AudioClip> bank = new Dictionary<string, AudioClip>();
    readonly Dictionary<string, AudioSource> beds = new Dictionary<string, AudioSource>();
    readonly AudioSource[] feet = new AudioSource[2];
    GameObject host;
    AudioSource effects, breathing, music;
    volatile bool stopped;
    volatile string synthesisError;
    int foot;
    float master, closing, respiration, duck;
    bool started, wasMenu, wasPaused;

    internal int ClipCount => bank.Count;
    internal int BedCount => beds.Count;

    public TempleSound(Transform camera)
    {
        if (!camera || Application.isBatchMode || SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null) return;
        try
        {
            if (AudioSettings.outputSampleRate <= 0) return;
            host = new GameObject("殿内声景");
            host.transform.SetParent(camera, false);
            effects = Source(50);
            breathing = Source(85);
            music = Source(75);
            for (int i = 0; i < 2; i++)
            {
                feet[i] = Source(90);
                feet[i].panStereo = i == 0 ? -.12f : .12f;
            }
            Task.Run(Prepare);
        }
        catch (Exception ex) { Disable(ex.Message); }
    }

    AudioSource Source(int priority)
    {
        var a = host.AddComponent<AudioSource>();
        a.playOnAwake = false;
        a.spatialBlend = 0;
        a.volume = 0;
        a.priority = priority;
        return a;
    }

    void Prepare()
    {
        // No Unity APIs on the worker. The queue carries finished interleaved stereo PCM only.
        try
        {
            foreach (var take in TempleScore.Render())
            {
                lock (pending)
                {
                    if (stopped) return;
                    pending.Enqueue(take);
                }
            }
        }
        catch (Exception ex) { synthesisError = ex.Message; }
    }

    void Accept()
    {
        for (int i = 0; i < 3; i++)
        {
            TempleTake next;
            lock (pending)
            {
                if (pending.Count == 0) return;
                next = pending.Dequeue();
            }
            var clip = AudioClip.Create("圆 · " + next.name, next.pcm.Length / 2, 2, TempleTake.Rate, false);
            if (!clip || !clip.SetData(next.pcm, 0))
            {
                if (clip) UnityEngine.Object.Destroy(clip);
                throw new InvalidOperationException("无法写入音频 " + next.name);
            }
            bank.Add(next.name, clip);
            if (next.loop)
            {
                var source = Source(125);
                beds.Add(next.name, source);
                source.clip = clip;
                source.loop = true;
                // Title starts on its first downbeat. The environment layers are deliberately free-running.
                if (next.name != "title") source.Play();
            }
        }
    }

    void Layer(string id, float level, float dt, float speed = 1.65f)
    {
        if (!beds.TryGetValue(id, out var source)) return;
        float target = level * master;
        if (id == "title" && target > .0001f && !source.isPlaying) source.Play();
        source.volume = master <= 0 ? 0 : Mathf.Lerp(source.volume, target, 1 - Mathf.Exp(-dt * speed));
        if (id == "title" && target == 0 && source.volume < .0001f && source.isPlaying) source.Stop();
    }

    void ClearMovement()
    {
        feet[0].Stop();
        feet[1].Stop();
        breathing.Stop();
        foot = 0;
        respiration = 0;
    }

    void ClearSession()
    {
        ClearMovement();
        music.Stop();
        effects.Stop();
        closing = duck = 0;
        foreach (var pair in beds)
            if (pair.Key != "title") pair.Value.volume = 0;
    }

    public void Tick(float dt, int room, bool back, bool menu, bool paused, float danger, float stamina, float volume)
    {
        if (stopped || !host) return;
        try
        {
            if (synthesisError != null) { Disable(synthesisError); return; }
            Accept();
            dt = Mathf.Clamp(dt, 0, .25f);
            master = Mathf.Clamp01(volume);
            if (menu && !wasMenu) ClearSession();
            if (paused && !wasPaused) ClearMovement();
            wasMenu = menu;
            wasPaused = paused;
            danger = Mathf.Clamp01(danger);
            closing = Mathf.Max(0, closing - dt);
            duck = Mathf.Max(0, duck - dt);
            respiration = Mathf.Max(0, respiration - dt);
            float hush = 1 - Mathf.Clamp01(duck) * .62f;
            float world = (menu ? 0 : paused ? .22f : 1) * (closing > 0 ? .15f : hush);
            float water = room == 12 || room == 13 ? .76f : room == 1 ? .38f : room == 14 ? .14f : 0;
            bool hall = room == 5 || room == 7 || room == 14;
            Layer("title", menu && closing <= 0 ? .72f : 0, dt, 3f);
            Layer("stone", world * (back ? .21f : hall ? .69f : .51f), dt);
            Layer("mirror", world * (back ? .63f : 0), dt);
            Layer("water", world * water, dt);
            Layer("embers", world * (room == 8 ? .55f : room == 3 ? .33f : 0), dt);
            Layer("pursuit", paused || menu ? 0 : world * Mathf.SmoothStep(0, .72f, danger), dt, paused ? 10 : 3.2f);
            effects.volume = master * .78f;
            music.volume = master * .85f;
            feet[0].volume = feet[1].volume = master * .66f;
            breathing.volume = master * (paused ? .05f : .35f + .38f * Mathf.Clamp01(1 - stamina / 40));
            started = true;
            if (!paused && !menu && closing <= 0 && stamina < 28 && respiration <= 0) Play("breath");
        }
        catch (Exception ex) { Disable(ex.Message); }
    }

    public void Play(string cue)
    {
        if (stopped || !started || !host || string.IsNullOrEmpty(cue)) return;
        if (cue == "flip") cue = "bell";
        if (!bank.TryGetValue(cue, out var clip)) return;
        try
        {
            switch (cue)
            {
                case "run":
                case "wet":
                case "step":
                    var source = feet[foot & 1];
                    source.pitch = .955f + ((foot++ * 37) % 97) * .001f;
                    source.PlayOneShot(clip);
                    break;
                case "breath":
                    if (respiration > 0) return;
                    breathing.PlayOneShot(clip);
                    respiration = 1.65f;
                    break;
                case "ending":
                    if (closing > 0) return;
                    closing = clip.length;
                    music.PlayOneShot(clip);
                    break;
                default:
                    if (cue == "enter") ClearSession();
                    if (cue == "bell" || cue == "reverse" || cue == "caught" || cue == "enter") duck = 1.6f;
                    effects.PlayOneShot(clip);
                    break;
            }
        }
        catch (Exception ex) { Disable(ex.Message); }
    }

    void Disable(string reason)
    {
        Debug.LogWarning("声景已停用 · " + reason);
        Dispose();
    }

    public void Dispose()
    {
        if (stopped) return;
        stopped = true;
        lock (pending) pending.Clear();
        if (host) UnityEngine.Object.Destroy(host);
        foreach (var clip in bank.Values) if (clip) UnityEngine.Object.Destroy(clip);
        beds.Clear();
        bank.Clear();
    }
}
