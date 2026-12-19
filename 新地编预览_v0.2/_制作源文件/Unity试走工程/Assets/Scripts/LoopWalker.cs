using System;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

// 原脚本的组件名和场景引用也是 v0.2 随附 Unity Player 的序列化入口。
[RequireComponent(typeof(CharacterController))]
public sealed partial class LoopWalker : MonoBehaviour
{
    public Transform cam;
    public Light torch;
    public TempleLoop T;
    public GameObject routes;

    enum ScreenMode { Title, Memory, Confirm, Playing, Inscription, Pause, Options, Controls, Journal, Bag, Settlement, Ending, WriteIssue, ReadIssue, Error }
    enum Change { None, Caught, BrokeRule, Shrine, Continue, Local }
    ScreenMode mode, previousMenu;
    Change change;
    RiteEvent localEvent;
    LevelD level;
    Camera view;
    CharacterController capsule;
    TempleSound sound;
    MoonSave disk;
    FileStream session;
    JourneyState journey, resume;
    TempleSettings settings;
    RelicBook book;
    RiteDirector rites;
    SentinelDirector sentinels;
    TempleDecor decor;
    TempleAir air;
    TempleGuide guide;
    bool simulation, automated, activeRun, saveFailed;
    float transitionLeft, transitionLength, whiteFade, timeInRoom, wakeFade, warmup;
    float messageLeft, savedLeft, helpLeft, hintLeft, playedTime, timeSinceCheckpoint;
    string message = "", saveLabel = "", failure = "";
    int room, shrine = -1, highlighted = -1;
    bool safeRead => shrine >= 0 || hidden || (!sentinels.Chasing && sentinels.Awareness < 35);
    bool inShelter => shrine >= 0 || AtLamp;
    bool AtLamp => room == 13 && transform.position.y < -7.6f && HorizontalDistance(transform.position, FinalLight) < 3.05f;
    static readonly Vector3 FinalLight = new Vector3(0, -9, -8.5f);
    static readonly Vector3[] Respawn = {
        new Vector3(5.8f, 13, -12.5f), new Vector3(0, 8, -30.23f),
        new Vector3(-10.15f, 0, -105.5f), new Vector3(0, -5.5f, -68.55f)
    };
    static readonly float[] RespawnYaw = { -93, 180, 90, 0 };

    static float HorizontalDistance(Vector3 a, Vector3 b)
    {
        a.y = b.y;
        return Vector3.Distance(a, b);
    }

    static string Argument(string key)
    {
        var args = Environment.GetCommandLineArgs();
        int at = Array.IndexOf(args, key);
        return at >= 0 && at + 1 < args.Length ? args[at + 1] : null;
    }

    void Awake()
    {
        try
        {
            string check = Argument("-templeTest") ?? Argument("-walktest");
            captureFolder = Argument("-templeScreens");
            performanceFile = Argument("-templePerf");
            liveFile = Argument("-templeLive");
            if (liveFile != null) { AudioListener.volume = 0; liveJourney = Argument("-templeJourney") == "on"; }
            automated = check != null || captureFolder != null || performanceFile != null || liveFile != null;
            simulation = check != null;
            capsule = GetComponent<CharacterController>();
            view = cam.GetComponent<Camera>();
            SentinelWalk.VerifyData();
            if (!simulation)
            {
                PrologueStill.Prewarm();
                RelicArt.PrewarmKitchen();
                SentinelDirector.Prewarm();
            }
            T.Init();
            level = T.L;
            if (routes) routes.SetActive(false);
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = simulation || performanceFile != null ? -1 : liveJourney ? 60 : 120;
            Application.runInBackground = automated;
            string directory = automated ?
                Path.Combine(Path.GetDirectoryName(Path.GetFullPath(check ?? captureFolder ?? performanceFile ?? liveFile)), liveFile != null ? "test-live" : "test-save") :
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Yuan", "MobiusTemple");
            disk = new MoonSave(directory);
            if (!automated || liveFile != null)
            {
                try { session = disk.AcquireSession(); }
                catch (IOException e)
                {
                    throw new InvalidOperationException("存档正在被占用或无法写入。请关闭其他游戏窗口后重试。\nClose the other game window and try again.", e);
                }
            }
            settings = new TempleSettings();
            if (!simulation)
            {
                PrepareInterface();
                decor = new TempleDecor(T, view, serif, body, bundled?.Plaque);
                air = new TempleAir(view);
                if (!automated || liveFile != null) sound = new TempleSound(cam);
            }
            if (simulation)
            {
                RunAcceptance(check, Argument("-suite") ?? "all");
                enabled = false;
                return;
            }
            if (captureFolder != null) Directory.CreateDirectory(captureFolder);
            ToTitle(true);
            EndingVista.Prewarm();
            if (!automated) Application.wantsToQuit += WantsToQuit;
        }
        catch (Exception exception)
        {
            StartupFailure(exception);
        }
    }

    void StartupFailure(Exception error)
    {
        Debug.LogException(error);
        activeRun = false;
        failure = "神殿未能载入\n" + error.Message;
        if (!(error is InvalidOperationException && error.InnerException is IOException))
            failure += "\n\n请先完整解压游戏文件夹，再重新启动。\nPlease extract the entire game folder before starting the game.";
        if (ui != null) { ui.Begin(); ui.End(); }
        Cursor.lockState = CursorLockMode.None;
        Cursor.visible = true;
        mode = ScreenMode.Error;
        if (automated) Application.Quit(2);
    }

    void ToTitle(bool readSettings = false)
    {
        activeRun = false;
        change = Change.None;
        LeaveSession();
        bool read = !automated || testingDisk;
        resume = read ? disk.Load() : null;
        if (read && readSettings && !disk.ReadBlocked) settings = disk.LoadSettings(resume?.settings);
        if (!simulation) PrologueStill.Prewarm();
        T.SetWorld(false, 0);
        T.Door(false, true);
        T.SetRoom(5);
        T.Lighting(false, settings.brightness);
        torch.enabled = false;
        capsule.enabled = false;
        cam.localPosition = Vector3.zero;
        cam.localRotation = Quaternion.identity;
        TitleCamera();
        Show(read && disk.ReadBlocked ? ScreenMode.ReadIssue : ScreenMode.Title);
    }

    void TitleCamera()
    {
        float drift = settings.gentleMotion ? 0 : Mathf.Sin(Time.unscaledTime * .095f);
        transform.position = new Vector3(3.7f + drift * .27f, 2.45f + 8, -86.5f - drift * .4f);
        transform.rotation = Quaternion.LookRotation(new Vector3(6.8f, 13.7f, -113) - transform.position);
        view.fieldOfView = 58;
    }

    void StartJourney(JourneyState loaded = null)
    {
        try { BeginJourney(loaded); }
        catch (Exception error)
        {
            if (automated) throw;
            StartupFailure(error);
        }
    }

    void BeginJourney(JourneyState loaded)
    {
        LeaveSession();
        journey = loaded ?? new JourneyState();
        journey.settings = settings;
        journey.ending = "";
        journey.subloop = false;
        activeRun = true;
        change = Change.None;
        saveFailed = false;
        wakeFade = 1;
        messageLeft = savedLeft = hintLeft = helpLeft = timeSinceCheckpoint = playedTime = 0;
        whiteFade = 0;
        ResetMotion();
        T.SetWorld(journey.back, journey.flips);
        T.Door(journey.stairUnlocked, true);
        T.Sluice(journey.drained ? 1 : 0, journey.drained);
        book = new RelicBook(level, journey.relics) { Seal = medallion };
        book.OnClose = CloseBook;
        book.OnMessage = text => Say(text, 4);
        book.OnNoise = EmitAction;
        book.OnSuspicion = delta => journey.suspicion = Mathf.Min(100, journey.suspicion + delta);
        book.OnSave = () => Save("行囊");
        if (!simulation) book.BuildWorld(T.temple);
        sentinels = new SentinelDirector(level, view, !simulation) { TryTrip = book.TryTrip };
        guide = new TempleGuide(level, sentinels);
        rites = new RiteDirector(level, journey.rites);
        view.fieldOfView = settings.fieldOfView;
        if (loaded == null) SpawnStart();
        else SpawnAtShrine();
        SyncSystems();
        Show(ScreenMode.Playing);
        if (loaded == null)
        {
            helpLeft = 14;
            Say("冬至前四十一夜。白天，母亲把一双旧鞋放上了奉献盘。", 6.5f);
            Save("寝殿");
        }
        else Say(disk.Recovered ? "已从上次完整记录恢复。" : "灯火还在。", 2.4f);
        sound?.Play("enter");
    }

    void LeaveSession()
    {
        ClearStory();
        book?.Dispose();
        book = null;
        sentinels?.Dispose();
        sentinels = null;
        guide = null;
        rites = null;
        decor?.Clear();
        air?.Clear();
    }

    void Save(string reason)
    {
        if (!activeRun || book == null || rites == null || (automated && !testingDisk)) return;
        journey.achieved = MeritMask();
        journey.room = room;
        journey.subloop = rites.InSub;
        journey.saveReason = reason;
        journey.relics = book.State;
        journey.rites = rites.State;
        journey.settings = settings;
        saveFailed = !disk.Save(journey);
        if (saveFailed) Say("未能写入存档。请检查磁盘空间或文件权限。", 6);
        else
        {
            saveLabel = reason;
            savedLeft = 2.1f;
            timeSinceCheckpoint = 0;
        }
    }

    void SpawnStart()
    {
        journey.anchor = 0;
        Place(T.Mir(level.rooms[0].Start), 180);
        SetRoom(0);
    }

    void SpawnAtShrine()
    {
        int index = journey.anchor;
        Place(T.Mir(Respawn[index]), journey.back ? -RespawnYaw[index] : RespawnYaw[index]);
        SetRoom(level.Where(level.lamps[index].P));
    }

    void SetRoom(int index)
    {
        if (index < 0) return;
        room = index;
        journey.visited |= 1 << room;
        if (room == 8) journey.hasEscapedKitchen = true;
        if (room == 10) journey.enteredCourt = true;
        T.SetRoom(index);
        timeInRoom = 0;
        interactionTime = 0;
    }

    void SyncSystems()
    {
        rites.ResetMain(room, journey.back, journey.Depth);
        shrine = CurrentShrine();
        sentinels.Reset(journey.back);
        TickBook(0);
        UpdateLights();
        decor?.Refresh(rites, journey);
        warmup = 1.5f;
        interactionTime = 0;
        UpdateFocus();
    }

    void Say(string text, float seconds = 3)
    {
        message = text ?? "";
        messageLeft = seconds;
    }

    void Show(ScreenMode target)
    {
        mode = target;
        highlighted = -1;
        if (target != ScreenMode.Playing) interactionTime = 0;
        if (automated) return;
        bool playing = target == ScreenMode.Playing;
        Cursor.lockState = playing ? CursorLockMode.Locked : CursorLockMode.None;
        Cursor.visible = !playing;
    }

    void OpenBook(int page)
    {
        if (rites.Locked || change != Change.None) return;
        TickBook(0);
        book.Open(page);
        Show(ScreenMode.Bag);
    }

    void CloseBook()
    {
        if (mode != ScreenMode.Bag) return;
        Show(ScreenMode.Playing);
        UpdateLights();
        UpdateFocus();
    }

    void Update()
    {
        if (mode == ScreenMode.Error) return;
        if (performanceFile != null || captureFolder != null)
        {
            try
            {
                if (performanceFile != null) BeginRenderSample();
                else CaptureFrame();
            }
            catch (Exception error) { StartupFailure(error); }
            return;
        }
        float dt = Mathf.Min(.1f, Time.unscaledDeltaTime);
        bool playing = mode == ScreenMode.Playing;
        sentinels?.SetAudio(settings.volume, !playing);
        sound?.Tick(dt, activeRun ? room : 5, activeRun && rites.LocalBack, !activeRun, activeRun && !playing,
            sentinels == null ? 0 : sentinels.Awareness * .01f, stamina, settings.volume);
        if (liveFile != null)
        {
            try { if (liveJourney) WalkDesktopCircuit(dt); else CheckDesktop(dt); }
            catch (Exception error) { StartupFailure(error); }
            return;
        }
        if (UpdateStory(dt)) return;
        if (!activeRun) TitleCamera();
        if (!playing) { MenuInput(); return; }
        if (Input.GetKeyDown(KeyCode.Escape) || Cursor.lockState != CursorLockMode.Locked)
        {
            Show(ScreenMode.Pause);
            return;
        }
        if (change == Change.None && !rites.Locked)
        {
            if (Input.GetKeyDown(KeyCode.Tab) || Input.GetKeyDown(KeyCode.I)) { OpenBook(0); return; }
            if (Input.GetKeyDown(KeyCode.J)) { OpenBook(1); return; }
            if (Input.GetKeyDown(KeyCode.B) && shrine >= 0) { OpenBook(3); return; }
            if (Input.GetKeyDown(KeyCode.F1)) { previousMenu = ScreenMode.Pause; Show(ScreenMode.Controls); return; }
            if (Input.GetKeyDown(KeyCode.K)) { previousMenu = ScreenMode.Playing; Show(ScreenMode.Journal); return; }
            if (Input.GetKeyDown(KeyCode.Q)) hintLeft = hintLeft > 0 ? 0 : 9;
        }
        AdvancePlayerFrame(ReadKeys(), dt);
    }

    void AdvancePlayerFrame(Command command, float dt)
    {
        // 限制单个物理步长，避免低帧率下跨过窄触发带或楼梯碰撞。
        int steps = Mathf.Max(1, Mathf.CeilToInt(dt / .025f));
        for (int i = 0; i < steps && mode == ScreenMode.Playing; i++)
        {
            Simulate(command, dt / steps);
            command.ReleaseEdges();
        }
    }

    void OnApplicationFocus(bool focused)
    {
        if (!automated) FocusChanged(focused);
    }

    void FocusChanged(bool focused)
    {
        if (InMovie) storyPaused = !focused;
        if (!focused && mode == ScreenMode.Playing) Show(ScreenMode.Pause);
    }

    void OnDestroy()
    {
        Application.wantsToQuit -= WantsToQuit;
        session?.Dispose();
        session = null;
        LeaveSession();
        decor?.Dispose();
        air?.Dispose();
        sound?.Dispose();
        DisposeInterface();
        EndRenderChecks();
    }
}
