using System;
using System.IO;
using System.Text;
using UnityEngine;

[Serializable]
public sealed class TempleSettings
{
    public float volume = .7f;
    public float sensitivity = 2.2f;
    public float fieldOfView = 68;
    public float brightness = 1;
    public float uiScale = 1;
    public bool gentleMotion;
    public bool objectives = true;
    public bool invertY;
    public bool captions = true;
    public bool assist;

    public void Clamp()
    {
        // 旧配置被截断或含非法浮点值时，界面必须仍能操作。
        if (float.IsNaN(volume)) volume = .7f;
        if (float.IsNaN(sensitivity)) sensitivity = 2.2f;
        if (float.IsNaN(fieldOfView)) fieldOfView = 68;
        if (float.IsNaN(brightness)) brightness = 1;
        if (float.IsNaN(uiScale)) uiScale = 1;
        volume = Mathf.Clamp01(volume);
        sensitivity = Mathf.Clamp(sensitivity, .5f, 5);
        fieldOfView = Mathf.Clamp(fieldOfView, 55, 85);
        brightness = Mathf.Clamp(brightness, .7f, 1.65f);
        uiScale = Mathf.Clamp(uiScale, .85f, 1.25f);
    }
}

[Serializable]
public sealed class JourneyState
{
    public int version = 3;
    public int flips, circles, anchor, room;
    public int suspicion = 20;
    public int visited;
    public int escapes, captures, offences, secrets, achieved;
    public bool back, stairUnlocked, blocked, drained, grille;
    public bool hasEscapedKitchen, enteredCourt, reachedLamp, subloop;
    public float seconds;
    public string ending;
    public string saveReason;
    public RelicState relics = new RelicState();
    public RiteState rites = new RiteState();
    public TempleSettings settings = new TempleSettings();

    public int Depth => Mathf.Min(flips, 3);
    public bool Visited(int index) => (visited & (1 << index)) != 0;
    public bool Valid()
    {
        static bool TimeValue(float value) => value >= 0 && !float.IsInfinity(value);
        static bool Point(Vector3 point) => point.sqrMagnitude < 40000;
        if (version != 3 || flips < 0 || circles < 0 || circles > flips || back != ((flips & 1) == 1) ||
            anchor < 0 || anchor >= 4 || room < 0 || room >= 15 || suspicion < 20 || suspicion > 100 ||
            settings == null || rites?.known?.Length != 30 || rites.relieved?.Length != 30 || rites.dirt?.Length != 15 ||
            rites.draws?.Length != 120 || relics?.items?.Count != RelicBook.All.Length || !TimeValue(seconds)) return false;
        if (!TimeValue(relics.fuel) || relics.fuel > 600 || !TimeValue(relics.silver) || !TimeValue(relics.smoke) ||
            !TimeValue(relics.ash) || !TimeValue(relics.cloak) || !TimeValue(relics.oil) || !Point(relics.chalkPoint)) return false;
        int bag = 0;
        for (int i = 0; i < relics.items.Count; ++i)
        {
            var e = relics.items[i];
            var def = RelicBook.All[i];
            if (e == null || e.id != def.Id || e.room < 0 || e.room >= 15 ||
                (uint)e.place > (uint)RelicPlace.Wheel || e.count > 2 || e.count < 0 || !Point(e.point)) return false;
            if ((e.place == RelicPlace.Spent) != (e.count == 0)) return false;
            if (e.place == RelicPlace.Wheel && e.id != "R13-A") return false;
            if (e.place == RelicPlace.Carried && !def.Evidence && ++bag > 8) return false;
            if (e.read && (!def.Evidence || e.place != RelicPlace.Carried)) return false;
        }
        return true;
    }
}

// 只有一个可选存档。写入中断或磁盘空间不足时，先前成功的存档仍可读取。
public sealed class MoonSave
{
    readonly string slot;
    readonly string preferences;
    readonly string directory;
    public bool Recovered { get; private set; }
    public bool ReadBlocked { get; private set; }
    public bool HasData => File.Exists(slot) || File.Exists(slot + ".bak") || File.Exists(slot + ".new");

    public MoonSave(string directory)
    {
        this.directory = directory;
        slot = Path.Combine(directory, "moon-v3.json");
        preferences = Path.Combine(directory, "settings-v3.json");
    }

    // 锁的生命周期覆盖整个玩家会话。崩溃时操作系统会释放句柄，遗留空文件不妨碍续玩。
    public FileStream AcquireSession()
    {
        Directory.CreateDirectory(directory);
        return new FileStream(Path.Combine(directory, "moon-v3.session"), FileMode.OpenOrCreate,
                              FileAccess.ReadWrite, FileShare.None);
    }

    T Read<T>(string path, bool progress = false) where T : class
    {
        try
        {
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                if (stream.Length > 2 * 1024 * 1024) return null;
                using (var reader = new StreamReader(stream, Encoding.UTF8))
                    return JsonUtility.FromJson<T>(reader.ReadToEnd());
            }
        }
        catch (Exception e) when (e is FileNotFoundException || e is DirectoryNotFoundException || e is ArgumentException)
        {
            return null;
        }
        catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
        {
            // 同步软件可能短暂占用主档。不能在未读到文件时把它当作坏档，随后用旧记录覆盖。
            if (progress) ReadBlocked = true;
            return null;
        }
    }

    public JourneyState Load()
    {
        Recovered = ReadBlocked = false;
        foreach (string suffix in new[] { "", ".new", ".bak" })
        {
            var state = Read<JourneyState>(slot + suffix, true);
            if (ReadBlocked) return null;
            if (state == null || !state.Valid()) continue;
            Recovered = suffix != "";
            state.settings.Clamp();
            return state;
        }
        return null;
    }

    public TempleSettings LoadSettings(TempleSettings defaults)
    {
        var value = Read<TempleSettings>(preferences) ?? Read<TempleSettings>(preferences + ".new") ??
            Read<TempleSettings>(preferences + ".bak") ??
            defaults ?? new TempleSettings();
        value.Clamp();
        return value;
    }

    public bool Save(JourneyState state)
    {
        if (ReadBlocked || !state.Valid()) return false;
        return Write(slot, JsonUtility.ToJson(state), Recovered);
    }

    public bool SaveSettings(TempleSettings settings)
    {
        settings.Clamp();
        return Write(preferences, JsonUtility.ToJson(settings), false);
    }

    bool Write(string path, string json, bool protectBackup)
    {
        string temp = path + ".new";
        string staging = path + ".write";
        try
        {
            Directory.CreateDirectory(directory);
            byte[] bytes = new UTF8Encoding(false).GetBytes(json);
            using (var stream = new FileStream(staging, FileMode.Create, FileAccess.Write, FileShare.None))
            {
                stream.Write(bytes, 0, bytes.Length);
                stream.Flush(true);
            }
            // .new 可能是上次中断后仅存的有效副本，完整刷盘之前绝不能截断它。
            if (File.Exists(temp)) File.Replace(staging, temp, null);
            else File.Move(staging, temp);
            if (File.Exists(path)) File.Replace(temp, path, protectBackup ? null : path + ".bak");
            else File.Move(temp, path);
            if (path == slot) Recovered = false;
            return true;
        }
        catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is NotSupportedException)
        {
            Debug.LogWarning("写入存档失败　" + e.GetType().Name);
            return false;
        }
    }
}
