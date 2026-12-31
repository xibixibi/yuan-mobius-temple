using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

// Windows Player only. The regular walk and the lighting proof suite keep their own launch paths.
public partial class LoopWalker
{
    const int EnvStableFrames = 8;
    const int EnvJpegQuality = 97;

    bool TryEnvironmentProof(string[] args)
    {
        if (Array.IndexOf(args, "-envProof") < 0) return false;

        string Arg(string key, string fallback)
        {
            int i = Array.IndexOf(args, key);
            if (i < 0) return fallback;
            if (i + 1 >= args.Length || string.IsNullOrWhiteSpace(args[i+1]) || args[i+1].StartsWith("-"))
                throw new ArgumentException("缺少参数值 " + key);
            return args[i+1];
        }

        string folder = Path.GetFullPath(Arg("-envProof", null));
        string set = Arg("-envSet", "duo").ToLowerInvariant();
        string gray = Arg("-envGray", "0");
        if (set != "duo" && set != "all" && set != "layers" && set != "detail" && set != "shell" && set != "bedroom")
            throw new ArgumentException("-envSet duo、all、layers、detail、shell 或 bedroom");
        float seconds = 4f;
        if (Array.IndexOf(args, "-envTime") >= 0)
        {
            if (set != "layers") throw new ArgumentException("-envTime 仅适用于 -envSet layers");
            if (!float.TryParse(Arg("-envTime", null), NumberStyles.Float, CultureInfo.InvariantCulture,
                out seconds) || float.IsInfinity(seconds) || float.IsNaN(seconds) || seconds < 0)
                throw new ArgumentException("-envTime 需要有限的非负秒数");
        }
        if (gray != "0" && gray != "1") throw new ArgumentException("-envGray 0 或 1");
        if (!int.TryParse(Arg("-envSize", "1600"), out int width) || width < 16 ||
            width % 16 != 0 || width > SystemInfo.maxTextureSize)
            throw new ArgumentException("-envSize 需要设备支持的正整数宽度，16 的倍数");
        if (Application.isEditor || SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null)
            throw new InvalidOperationException("环境验收需要启用图形设备的独立 Player");

        // RouteProof already gates Update with touring. automated suppresses OnGUI.
        touring = automated = true;
        hud = expanded = showDebug = showMarks = torch.enabled = false;
        routes.SetActive(false);
        Application.runInBackground = true;
        S.CaptureTime = seconds;
        var extra = ReadLayerCameras(Arg("-envAnchors", null));
        if (extra.Count > 0 && set != "layers") throw new ArgumentException("扩展表需 -envSet layers");
        var rooms = new HashSet<int>();
        foreach (string key in Arg("-envRooms", "").Split(','))
        {
            if (key.Length == 0) continue;
            if (!int.TryParse(key, out int id) || id < 1 || id > 15)
                throw new ArgumentException("需用逗号分隔 1 到 15 的房间编号");
            rooms.Add(id);
        }
        StartCoroutine(EnvSession(EnvPhotos(folder, set, width, gray == "1", seconds, extra, rooms)));
        return true;
    }

    // Exceptions thrown *after* a yield must also terminate an unattended Player.
    IEnumerator EnvSession(IEnumerator photos)
    {
        while (true)
        {
            try
            {
                if (!photos.MoveNext()) break;
            }
            catch (Exception e)
            {
                AbortProof("ENV FAIL " + e);
                yield break;
            }
            yield return photos.Current;
        }
        enabled = false;
        Application.Quit(0);
    }

    readonly struct EnvView
    {
        public readonly string key;
        public readonly Vector3 eye, target;
        public readonly Quaternion rotation;
        public readonly float fov;

        public EnvView(string key, Vector3 eye, Vector3 target, float fov)
        {
            this.key = key;
            this.eye = eye;
            this.target = target;
            this.fov = fov;
            Vector3 axis = (target - eye).normalized;
            // Give both vertical shots a non-collinear up vector. +X stays screen right.
            Vector3 up = axis.y > .9999f ? Vector3.back : axis.y < -.9999f ? Vector3.forward : Vector3.up;
            rotation = Quaternion.LookRotation(axis, up);
        }
    }

    // Unity world metres, vertical FOV. Generate once per room, outside the state loop.
    // Never mirror the camera, including the desk and wardrobe close-ups.
    static List<EnvView> EnvViews(int number)
    {
        StudioViews.Get(number - 1, false, out var eye, out var target, out var fov);
        var list = new List<EnvView> { new EnvView("Studio", eye, target, fov) };
        void Add(string key, float x, float y, float z, float tx, float ty, float tz, float angle)
        {
            list.Add(new EnvView(key, new Vector3(x,y,z), new Vector3(tx,ty,tz), angle));
        }
        switch (number)
        {
            case 1:
                Add("Entry", 0, 14.53f, -15.03f,   0, 15.67f, -4.15f,   65);
                Add("Dome", 0, 14.15f, -8.5f,   0, 24.5f, -8.5f,   122);
                Add("Oculus", 0, 14.15f, -8.5f,   0, 24.5f, -8.5f,   36);
                Add("Vault", -0.5f, 14.58f, -12.85f,   1.85f, 20.58f, -5.6f,   72);
                Add("DrumMasonry", 2.42f, 14.88f, -6.8f,   5.29f, 16.82f, -3.19f,   58);
                Add("Bed", 1.45f, 14.53f, -9.48f,   0, 15.42f, -4.18f,   61);
                Add("Pillows", 2.26f, 14.94f, -4.45f,   0.15f, 14.13f, -3.81f,   49);
                Add("Curtain", -2.02f, 14.41f, -6.14f,   -0.94f, 14.54f, -5.42f,   51);
                Add("DeskEast", 3.06f, 14.7f, -9.54f,   5.23f, 13.82f, -11.23f,   48);
                Add("Writing", 4.04f, 14.64f, -10.2f,   5.25f, 13.79f, -11.2f,   40);
                Add("CabinetWest", -2.95f, 14.5f, -9.64f,   -5.44f, 14.26f, -10.95f,   59);
                Add("CabinetDetail", -4.1f, 14.56f, -11.82f,   -5.58f, 14.26f, -10.97f,   42);
                Add("WritingWest", -4.04f, 14.64f, -10.2f,   -5.25f, 13.79f, -11.2f,   40);
                Add("Grille", 0.52f, 14.96f, -10.5f,   0, 13, -8.5f,   58);
                break;
            case 2:
                Add("PoolEdge", -1.86f, 13.62f, -24.91f,   0.45f, 12.87f, -21.32f,   49);
                Add("Basins", 3.27f, 14.38f, -21.35f,   5.04f, 13.73f, -19.75f,   48);
                break;
            case 3:
                Add("Landing", 0.2f, 14.71f, -31.86f,   0, 10.36f, -38.82f,   66);
                Add("Sedan", 2.56f, 9.44f, -41.45f,   0, 9.54f, -38.44f,   53);
                break;
            case 4:
                Add("Tableware", 2.03f, 9.43f, -51.02f,   -0.32f, 8.81f, -52.81f,   41);
                Add("Hearth", 4.58f, 9.54f, -56.08f,   9.12f, 9.54f, -54.1f,   53);
                break;
            case 5:
                Add("Lectern", -0.6f, 9.56f, -73.76f,   -2.78f, 9.63f, -76.99f,   49);
                Add("Desks", 0.08f, 9.72f, -75.62f,   1.83f, 8.73f, -69.43f,   56);
                break;
            case 6:
                Add("NorthDoor", 0, 9.53f, -80.6f,   0, 12.95f, -108.6f,   67);
                Add("Ceremonial", 1.38f, 9.28f, -83.37f,   3.68f, 8.75f, -81.94f,   47);
                Add("PewBack", 1.07f, 9.08f, -93.61f,   2.82f, 8.57f, -95.12f,   44);
                Add("PewEnd", -0.89f, 8.77f, -92.99f,   -2.18f, 8.62f, -92.56f,   53);
                Add("PewFront", 1.27f, 8.97f, -90.47f,   2.62f, 8.56f, -89.49f,   45);
                Add("CrossAisle", 0, 9.53f, -93.5f,   0, 11.06f, -112.56f,   38);
                Add("Choir", 1.43f, 9.31f, -103.42f,   3.62f, 8.84f, -104.96f,   52);
                Add("ChoirDetail", -2.05f, 9.12f, -104.45f,   -3.64f, 8.91f, -105.13f,   47);
                Add("Altar", 0, 9.56f, -104.76f,   0, 10.89f, -112.93f,   48);
                Add("Mensa", -1.91f, 10.34f, -108.97f,   -0.1f, 9.94f, -110.89f,   42);
                Add("Throne", 1.75f, 10.71f, -111.65f,   0, 11.22f, -113.77f,   73);
                Add("Statues", -1.89f, 10.65f, -109.3f,   -3.16f, 11.08f, -114.58f,   49);
                Add("Arcade", 8.35f, 9.56f, -87.36f,   5.44f, 11.34f, -100.18f,   68);
                Add("Capital", 1.46f, 9.77f, -101.88f,   5.56f, 14.62f, -104.99f,   51);
                Add("Clerestory", -2.7f, 10.02f, -92.45f,   5.61f, 20.64f, -95.25f,   50);
                Add("Rose", 0, 10.65f, -103.12f,   0, 21.18f, -118.26f,   34);
                Add("Return", 0, 10.62f, -109.57f,   0, 13.63f, -84.78f,   61);
                break;
            case 7:
                Add("Spiral", 0.53f, 9.68f, -122.58f,   -0.53f, 5.26f, -125.47f,   74);
                Add("Ring", 0.17f, 1.58f, -122.39f,   0, 6.31f, -124.5f,   48);
                break;
            case 8:
                Add("Dial", 1.91f, 1.63f, -109.39f,   0, 3.08f, -105.48f,   53);
                Add("OuterRing", -8.67f, 1.62f, -110.8f,   -11.55f, 1.65f, -105.49f,   54);
                break;
            case 9:
                Add("Stove", 4.14f, 4.61f, -53.36f,   4.17f, 4.37f, -56.32f,   58);
                Add("Prep", 2.94f, 4.87f, -52.94f,   0.78f, 4.09f, -51.36f,   49);
                break;
            case 10:
                Add("Stairwell", 0.04f, 4.72f, -58.69f,   1.44f, 1.95f, -60.31f,   68);
                Add("Watch", -0.74f, 1.61f, -66.34f,   -3.37f, 1.08f, -65.39f,   58);
                break;
            case 11:
                Add("Well", -8.36f, 1.48f, -75.49f,   -10.63f, 1.02f, -73.19f,   54);
                Add("Bridge", 0.21f, 1.52f, -79.4f,   -0.55f, 3.94f, -85.69f,   68);
                break;
            case 12:
                Add("Shoes", 0.16f, .945f, -32.17f,   -0.34f, 0.327f, -30.32f,   46);
                Add("Stores", 0.42f, 1.61f, -32.13f,   4.7f, 1.15f, -38.05f,   56);
                break;
            case 13:
                Add("Wheel", -1.53f, -3.88f, -38.13f,   0, -3.96f, -41.51f,   54);
                Add("Spillway", 2.91f, -8.1f, -37.69f,   0.11f, -8.75f, -41.57f,   45);
                break;
            case 14:
                Add("Bridge", 3.32f, -7.65f, -19.78f,   0, -8.92f, -23.05f,   53);
                Add("Lantern", 0.74f, -7.42f, -12.6f,   0, -7.11f, -8.5f,   56);
                break;
            case 15:
                Add("Sarcophagus", 2.23f, -4.11f, -55.24f,   3.58f, -4.83f, -52.28f,   48);
                Add("Niche", -4.83f, -3.88f, -65.17f,   0, -4.22f, -70.52f,   61);
                break;
        }
        return list;
    }

    // Fixed architectural anchors, independent of the mirrored furnishings. D0 and D1
    // intentionally look at the same bare surface where D2..4 will accumulate.
    static List<EnvView> EnvLayerViews(int number)
    {
        if (number == 1) return new List<EnvView>
        {
            // Fixed surfaces. A/B reverses the furniture only.
            new EnvView("DoorGrain", new Vector3(1.42f,14.05f,-14.76f), new Vector3(1.651f,13.877f,-15.735f), 41),
            new EnvView("PierSeam", new Vector3(2.41f,13.94f,-2.78f), new Vector3(2.732f,13.703f,-1.869f), 42)
        };
        if (number == 6) return new List<EnvView>
        {
            // Face the exposed flute at s=92 along its own normal, then the west oath seal.
            new EnvView("ChoirPier", new Vector3(4.22f,9.97f,-90.27f), new Vector3(4.92f,9.97f,-91.82f), 61),
            new EnvView("VesperWings", new Vector3(-3.25f,11.63f,-101.8f), new Vector3(-3.25f,11.63f,-105), 48)
        };
        throw new ArgumentOutOfRangeException(nameof(number));
    }

    static List<EnvView> EnvDetailViews(int number)
    {
        var views = new List<EnvView>();
        void Add(string key, float x, float y, float z, float tx, float ty, float tz, float angle)
        {
            views.Add(new EnvView(key, new Vector3(x,y,z), new Vector3(tx,ty,tz), angle));
        }
        switch (number)
        {
            case 1:
                // 直下全栅及偏轴孔内。第二条射线从双环的一侧穿过，避开中心铜条。
                Add("WellDown", 0, 14.66f, -8.5f,   0, -8.84f, -8.5f,   82);
                Add("SlotDown", 0.285f, 14.66f, -8.5f,   0.285f, -8.84f, -8.5f,   21);
                // 正北为 01，顺时针每 45° 一幅。逐对看肋间画面及门侧两幅的下缘。
                Add("Fresco01to02", -0.64f, 14.62f, -10.05f,   2.22f, 21.24f, -3.14f,   32);
                Add("Fresco03to04", -1.55f, 14.62f, -7.86f,   5.36f, 21.24f, -10.72f,   32);
                Add("Fresco05to06", 0.64f, 14.62f, -6.95f,   -2.22f, 21.24f, -13.86f,   32);
                Add("Fresco07to08", 1.55f, 14.62f, -9.14f,   -5.36f, 21.24f, -6.28f,   32);
                Add("MortarJoint", 3.69f, 14.97f, -5.99f,   5.41f, 16.61f, -3.09f,   68);
                // 两侧分开拍，保留寝具翻面后的受力和被沿差异。
                Add("PillowEast", 1.68f, 14.62f, -4.13f,   0.46f, 14.08f, -3.32f,   45);
                Add("PillowWest", -1.68f, 14.62f, -4.13f,   -0.46f, 14.08f, -3.32f,   45);
                Add("QuiltEast", 1.82f, 14.37f, -4.72f,   0.65f, 13.96f, -4.17f,   42);
                Add("QuiltWest", -1.82f, 14.37f, -4.72f,   -0.65f, 13.96f, -4.17f,   42);
                // 柜门与案头各保留一对对称机位，翻面时相机不随家具移动。
                Add("PullWest", -5.04179f, 14.355f, -11.8355f,   -5.22718f, 14.326f, -11.38762f,   27);
                Add("PullEast", 5.04179f, 14.355f, -11.8355f,   5.22718f, 14.326f, -11.38762f,   27);
                Add("PrimerEast", 4.58f, 14.42f, -10.85f,   5.11f, 13.79f, -11.1f,   53);
                Add("PrimerWest", -4.58f, 14.42f, -10.85f,   -5.11f, 13.79f, -11.1f,   53);
                Add("HoursEast", 4.13f, 14.68f, -5.26f,   6.33f, 16.43f, -4.85f,  51);
                Add("HoursWest", -4.13f, 14.68f, -5.26f,   -6.33f, 16.43f, -4.85f,  51);
                Add("MarksWest", -4.9471f, 14.37f, -12.2827f, -5.27661f, 14.278f, -11.3871f, 48f);
                Add("MarksEast", 4.9471f, 14.37f, -12.2827f, 5.27661f, 14.278f, -11.3871f, 48f);
                Add("EscutcheonWest", -4.716287f, 14.34f, -12.111279f, -5.262618f, 14.277f, -11.37938f, 48f);
                Add("EscutcheonEast", 4.716287f, 14.34f, -12.111279f, 5.262618f, 14.277f, -11.37938f, 48f);
                Add("CareWest",-3.50f,14.53f,-9.47f,-4.77f,13.83f,-8.468f,41f);
                Add("CareEast",3.50f,14.53f,-9.47f,4.77f,13.83f,-8.468f,41f);
                Add("HangerWest",-4.25f,14.43f,-10.90f,-5.96f,14.55f,-11.207f,50f);
                Add("HangerEast",4.25f,14.43f,-10.90f,5.96f,14.55f,-11.207f,50f);
                Add("MoonClock",-1.66f,14.81f,-4,-2.075f,15.875f,-1.779f,36);
                Add("Paths",.01f,22.94f,-8.55f,.01f,13,-8.55f,83);
                Add("StepsWest",-2.46f,14.52f,-7.93f,-1.55f,13.20f,-5.91f,54);
                Add("StepsEast",2.46f,14.52f,-7.93f,1.55f,13.20f,-5.91f,54);
                Add("AlcoveEast",4.99f,14.51f,-9.59f,6.68f,14.4f,-11.19f,51);
                Add("AlcoveWest",-4.99f,14.51f,-9.59f,-6.68f,14.4f,-11.19f,51);
                Add("ValanceAnchor",-2.34f,14.47f,-4.51f,-1.20f,14.60f,-4.5f,41);
                Add("ValanceReverse",2.34f,14.47f,-4.51f,1.20f,14.60f,-4.5f,41);
                Add("CrownPearls",-.35f,14.82f,-7.53f,.04f,17.32f,-4.27f,34);
                Add("Mantle",-1.14f,14.65f,-11.71f,.25f,16.42f,-3.52f,47);
                break;
            case 2:
                Add("Dipper", 4.379f, 14.055f, -20.793f, 5.084f, 13.673f, -20.53f, 42f);
                break;
            case 4:
                Add("RunnerHem", .733f, 8.628f, -47.94f, 0, 8.602f, -48.809f, 46f);
                Add("RunnerFar", -.766f, 8.832f, -60.04f, 0, 8.565f, -59.428f, 51f);
                Add("RunnerFront", .61f, 8.97f, -47.69f, 0, 8.56f, -48.77f, 44f);
                break;
            case 6:
                // 略高于人眼看第二、三排，再分别看排距、跪垫与第三排座前。
                Add("RowsTwoThree", 0.74f, 10.10f, -89.97f,   2.76f, 8.57f, -88.33f,   53);
                Add("KneeClearance", 1.19f, 9.36f, -89.05f,   2.53f, 8.48f, -88.47f,   51);
                Add("ThirdSeat", 2.61f, 9.21f, -90.33f,   3.29f, 8.48f, -89.65f,   51);
                Add("ChairsAndDoor", 0, 9.84f, -85.57f,   0, 9.15f, -81.6f,   74);
                // 两跨柱头的旗布交接，以及吊链顶端与垂挂全段。
                Add("FlagStone", 1.71f, 13.03f, -102.68f,   4.81f, 14.42f, -105,   49);
                Add("BannerEdge", -2.7f, 14.52f, -96.4f,   -4.75f, 14.76f, -98.5f,   43);
                Add("UpperChain", 2.99f, 23.12f, -100.66f,   4.55f, 24.75f, -101.75f,   29);
                Add("ChainDrop", 2.20f, 19.05f, -92.72f,   -4.55f, 19.16f, -95.25f,   90);
                // 复用中横道视线做六状态对照，再从祭桌上方和侧面确认空座。
                Add("SeatFromAisle", 0, 9.53f, -93.5f,   0, 11.06f, -112.56f,   38);
                Add("SeatAxis", 0, 12.95f, -110.59f,   0, 11.33f, -113.37f,   84);
                Add("SeatProfile", 3.56f, 10.4f, -111.78f,   0, 11, -113.5f,   83);
                Add("StoneHands", 2.01f, 11.51f, -112.51f,   2.69f, 11.43f, -113.68f,   37);
                Add("AltarEdge", -0.55f, 10.67f, -109.84f,   -0.99f, 10.13f, -110.86f,   49);
                Add("RoseAndLancets", 0.33f, 10.98f, -99.27f,   0, 18.44f, -118.2f,   42);
                Add("CarpetEdge", 0.28f, 8.84f, -102.14f,   1.39f, 8.02f, -103.15f,   48);
                Add("PrayerBooks", 2.39f, 9.29f, -94.06f,   2.675f, 8.74f, -94.81f,  44);
                Add("Cantor", -2.34f, 9.21f, -94.09f,   -2.67f, 8.74f, -94.82f,  41);
                Add("Shrift", 9.435f, 8.9f, -98.86f, 10.40358f, 9.03796f, -98.65306f, 62f);
                Add("ShriftMirror", -9.435f, 8.9f, -98.86f, -10.40358f, 9.03796f, -98.65306f, 62f);
                break;
            case 14:
                // 灯南 0.82 m，避开灯芯和铜环。两镜共轴，先看井口再辨地栅。
                Add("WellMouth", 0, -7.41f, -9.32f,   0, 13, -8.5f,   35);
                Add("GrilleBelow", 0, -7.41f, -9.32f,   0, 13, -8.5f,   10);
                Add("BridgeWest", -3.32f, -7.65f, -19.78f, 0f, -8.92f, -23.05f, 53f);
                Add("Pier", 1.68f, -7.48f, -9.19f, 2.15f, -8.27f, -3.12f, 57f);
                Add("Bail", -1.09f, -7.23f, -9.43f, 0f, -6.69f, -8.5f, 32f);
                Add("Alcove", 3.94f, -8.05f, -18.06f, 6f, -8.015f, -17.60f, 61f);
                break;
            case 8:
                Add("HideTable", 8.48f, 0.83f, -105.02f, 11.58f, 0.893f, -104.49f, 38.49f);
                break;
            case 10:
                Add("WatchEast", 0.74f, 1.61f, -66.34f, 3.37f, 1.08f, -65.39f, 58f);
                break;
            case 11:
                Add("WellEast", 8.36f, 1.48f, -75.49f, 10.63f, 1.02f, -73.19f, 54f);
                break;
            case 12:
                Add("Offering", 0.36f, 1.58f, -32.47f, -0.36f, 0.43f, -30.4f, 56f);
                break;
            case 15:
                Add("Newel", 1.62f, -4.01f, -64.25f, 0, -4.17f, -60.47f, 60);
                Add("Slab", 2.11f, -3.947f, -52.455f, 3.139f, -4.66f, -51.996f, 34.11f);
                Add("UnderTomb", -8.45f, -4.61f, -65.75f, -8.71f, -4.6f, -63.23f, 49.43f);
                break;
            default:
                throw new ArgumentOutOfRangeException(nameof(number));
        }
        return views;
    }

    static List<EnvView> BedroomViews(bool shell)
    {
        var views = new List<EnvView>();
        void Lens(string key, Vector3 from, Vector3 to, float fov)
            => views.Add(new EnvView(key,from,to,fov));
        Lens("Threshold",new(0,14.59f,-15.11f),new(0,15.7f,-4.75f),56);
        Lens("Crown",new(-1.51f,14.56f,-10.32f),new(.18f,16.46f,-4.89f),65);
        Lens("Foot",new(1.59f,14.62f,-5.02f),new(.78f,13.20f,-9.28f),65);
        if(!shell) {
            views.AddRange(EnvLayerViews(1));
            return views;
        }
        Lens("Vault",new(0,14.56f,-8.5f),new(0,24.8f,-8.5f),117);
        Lens("Cage",new(0,15.4f,-8.5f),new(0,13,-8.5f),84);
        Lens("Skylight",new(0,14.8f,-8.5f),new(0,24.8f,-8.5f),24);
        Lens("BedToDoor",new(-1.64f,14.82f,-4.22f),new(0,14.5f,-13),66);
        Lens("AllPaths",new(.01f,22.94f,-8.55f),new(.01f,13,-8.55f),83);
        string[] names={"W","NW","N","NE","E"};
        for(int i=0;i<5;i++){
            float arc=(i-2)*Mathf.PI*.25f;
            var centre=new Vector3(0,16.33f,-8.5f);
            var dir=new Vector3(Mathf.Sin(arc),0,Mathf.Cos(arc));
            var tangent=new Vector3(dir.z,0,-dir.x);
            Lens("Wall"+names[i],centre-dir*.38f,centre+dir*7.51f,56);
            Lens("Joint"+names[i],centre+dir*1.68f+tangent*(i==1?-3:3),centre+dir*7.51f,60);
            Lens("Outside"+names[i],centre+dir*14+tangent*1.25f,centre+dir*8,64);
        }
        return views;
    }

    static IEnumerable<(bool night, bool back, int dirt)> EnvStates(string set)
    {
        if (set == "shell") { yield return (false,false,0); yield break; }
        if (set == "bedroom") {
            for(int k=0;k<20;k++) yield return (k>=10,k%10>=5,k%5);
            yield break;
        }
        if (set == "layers")
        {
            for (int pass = 0; pass < 10; pass++) yield return (true, pass >= 5, pass % 5);
            yield break;
        }
        yield return (false, false, 0); // Dawn A D0
        yield return (true,  false, 0); // Night A D0
        yield return (true,  true,  4); // Night B D4
        if (set != "detail") yield break;
        yield return (false, true,  0); // Dawn B D0
        yield return (true,  true,  0); // Night B D0
        yield return (true,  false, 4); // Night A D4
    }

    // Additional fixed cameras are supplied only to the external proof runner. Their
    // keys are whitelisted and never taken directly from a filesystem path.
    static Dictionary<int, List<EnvView>> ReadLayerCameras(string path)
    {
        var output = new Dictionary<int,List<EnvView>>();
        if (string.IsNullOrEmpty(path)) return output;
        using var reader = new StreamReader(path, Encoding.UTF8, true);
        if (reader.ReadLine() != "room,view,ex,ey,ez,ax,ay,az,vfov,title")
            throw new InvalidDataException("扩展镜头表的列不正确");
        string line;
        while ((line = reader.ReadLine()) != null)
        {
            var a = line.Split(',');
            if (a.Length != 10 || a[0].Length != 3 || a[0][0] != 'R'
                || !int.TryParse(a[0].Substring(1), NumberStyles.None, CultureInfo.InvariantCulture, out int n)
                || n < 2 || n > 15 || n == 6 || (a[1] != "Tissue" && a[1] != "Witness"))
                throw new InvalidDataException(line);
            float Number(int i)
            {
                float v = float.Parse(a[i], CultureInfo.InvariantCulture);
                if (!(Mathf.Abs(v) < 1000)) throw new InvalidDataException(line);
                return v;
            }
            var eye = new Vector3(Number(2), Number(3), Number(4));
            var aim = new Vector3(Number(5), Number(6), Number(7));
            float angle = Number(8);
            if (angle < 5 || angle > 120 || (aim - eye).magnitude < .12f)
                throw new InvalidDataException(line);
            if (!output.TryGetValue(n, out var list)) output.Add(n, list = new List<EnvView>());
            if (list.Exists(v => v.key == a[1])) throw new InvalidDataException(line);
            list.Add(new EnvView(a[1], eye, aim, angle));
        }
        if (output.Count != 13) throw new InvalidDataException("扩展表应为其余 13 间房");
        foreach (var room in output)
            if (room.Value.Count != 2) throw new InvalidDataException("一间房需两个扩展镜头");
        return output;
    }

    IEnumerator EnvPhotos(string folder, string set, int width, bool gray, float seconds,
        Dictionary<int,List<EnvView>> extra, HashSet<int> rooms)
    {
        Directory.CreateDirectory(folder);
        bool layers = set == "layers";
        bool detail = set == "detail";
        string clock = seconds.ToString("R", CultureInfo.InvariantCulture);
        string stamp = layers ? "_T" + clock.Replace('.', 'p') + (gray ? "_Gray" : "") : "";
        string logPath = Path.Combine(folder, "environment" + stamp + ".csv");
        if (File.Exists(logPath) || Directory.GetFiles(folder, "*" + stamp + ".jpg").Length != 0)
            throw new IOException("环境验收目录已有对应的图片或镜头记录，请另选目录或时刻");

        // Let runtime fixtures and all Start methods finish before touching material slots.
        yield return null;
        if (gray) EnvGray();
        int height = width / 16 * 9;
        int surfaceSamples=1;
        if (int.TryParse(Option("-envAA"),out int countQA) && (countQA==2||countQA==4))
            surfaceSamples=countQA;
        var target = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB)
        {
            name = "环境验收", useMipMap = false, antiAliasing = surfaceSamples
        };
        var request = new RenderPipeline.StandardRequest { destination = target };
        RenderTexture previous = view.targetTexture;
        Texture2D photo = null;
        int count = 0;
        try
        {
            if (!target.Create()) throw new IOException("无法创建环境验收渲染目标");
            photo = new Texture2D(width, height, TextureFormat.RGB24, false);
            // The actual walking camera drives URP, the room probe and the planar water camera.
            // The independent target avoids desktop scaling, screen overlays and HUD capture.
            view.targetTexture = target;
            view.aspect = (float)width / height;
            using var csv = new StreamWriter(new FileStream(logPath, FileMode.CreateNew, FileAccess.Write,
                FileShare.Read), new UTF8Encoding(false)) { AutoFlush = true };
            csv.WriteLine("file,room,view,hour,face,dirt,gray,width,height,eyeX,eyeY,eyeZ,targetX,targetY,targetZ,qx,qy,qz,qw,verticalFov,quality,fsr,probeEdge,ggx,waterWidth,waterHeight,softLights,waitFrames,stableFrames"
                + (layers ? ",captureSeconds" : ""));
            for (int number = 1; number <= 15; number++)
            {
                if (rooms.Count != 0 && !rooms.Contains(number)) continue;
                if (set != "all" && number != 1 && number != 6 && !(detail && (number==2 || number==4 || number==8 || number==10 || number==11 || number==12 || number==14 || number==15))
                    && !extra.ContainsKey(number)) continue;
                int id = number - 1;
                bool bedroom = set=="bedroom" || set=="shell";
                if(bedroom && number!=1)continue;
                var views = bedroom ? BedroomViews(set=="shell") : extra.TryGetValue(number, out var add) ? add : detail ? EnvDetailViews(number) : layers ? EnvLayerViews(number) : EnvViews(number);
                // Reuse the room's stationary probe within each state. Water follows every pose.
                foreach (var (night, back, dirt) in EnvStates(set))
                {
                    string hour = night ? "Night" : "Dawn", face = back ? "B" : "A";
                    FrameRoom(id, night, back, dirt, 3, false);
                    for (int index = 0; index < views.Count; index++)
                    {
                        var shot = views[index];
                        string key = $"R{number:00}_{index:00}_{shot.key}";
                        string file = $"{key}_{hour}_{face}_D{dirt}" + (layers ? stamp : gray ? "_Gray" : "") + ".jpg";
                        TripodPose(shot.eye, shot.rotation, shot.fov);
                        int start = Time.frameCount, settled = 0;
                        double timeout = Time.realtimeSinceStartupAsDouble + 60;
                        do
                        {
                            // A move just after a capture must get a fresh LateUpdate before sampling.
                            yield return null;
                            if (Time.realtimeSinceStartupAsDouble > timeout)
                                throw new TimeoutException("反射或阴影超时 " + file);
                            settled = S.Ready ? settled + 1 : 0;
                        } while (settled < EnvStableFrames);
                        yield return painted;
                        if (Application.isBatchMode) RenderPipeline.SubmitRenderRequest(view, request);

                        if (layers && (S.CaptureTime != seconds || Shader.GetGlobalFloat("_YClock") != seconds))
                            throw new InvalidOperationException("组织动画时刻偏移 " + file);
                        Vector2Int water = S.WaterResolution;
                        if (!S.Ready || !S.HasTransfer || S.Room != id || S.Night != night ||
                            S.Back != back || T.back != back || S.Dirt != dirt || S.Quality != 3 ||
                            S.FSR || torch.enabled || (InPalace()?S.MirrorEdge<=0:S.MirrorEdge!=256) ||
                            ((number == 2 || number == 13 || number == 14) && (water.x <= 0 || water.y <= 0)))
                            throw new InvalidOperationException("灯光或反射状态错误 " + file);

                        Vector3 p = cam.position, a = shot.target;
                        Quaternion q = cam.rotation;
                        if ((p - shot.eye).sqrMagnitude > .000001f || Quaternion.Angle(q, shot.rotation) > .1f ||
                            Mathf.Abs(view.fieldOfView - shot.fov) > .001f || view.targetTexture != target ||
                            view.pixelWidth != width || view.pixelHeight != height)
                            throw new InvalidOperationException("相机偏移或尺寸错误 " + file);

                        int soft = 0;
                        foreach (var light in FindObjectsByType<Light>(FindObjectsInactive.Exclude))
                            if (light.isActiveAndEnabled && light.shadows == LightShadows.Soft && light.intensity > 0) soft++;
                        if (soft == 0) throw new InvalidOperationException("缺少软阴影灯 " + file);

                        EnvWriteFrame(target, photo, Path.Combine(folder, file));
                        csv.WriteLine(FormattableString.Invariant($"{file},R{number:00},{shot.key},{hour},{face},{dirt},{(gray?1:0)},{width},{height},{p.x:R},{p.y:R},{p.z:R},{a.x:R},{a.y:R},{a.z:R},{q.x:R},{q.y:R},{q.z:R},{q.w:R},{view.fieldOfView:R},{S.Quality},0,{S.MirrorEdge},{(S.Prefiltered?1:0)},{water.x},{water.y},{soft},{Time.frameCount-start},{settled}")
                            + (layers ? "," + clock : ""));
                        count++;
                        Debug.Log("ENV SHOT " + file);
                    }
                }
            }
        }
        finally
        {
            view.targetTexture = previous;
            view.ResetAspect();
            target.Release();
            Destroy(target);
            if (photo) Destroy(photo);
        }
        Debug.Log($"ENV PASS {count} frames {width}x{height} gray={gray}");
    }

    static void EnvWriteFrame(RenderTexture target, Texture2D photo, string path, bool allowDark=false)
    {
        RenderTexture old = RenderTexture.active;
        try
        {
            RenderTexture.active = target;
            photo.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0, false);
        }
        finally { RenderTexture.active = old; }

        float low = 1, high = 0;
        for (int y = 0; y < photo.height; y += Mathf.Max(1, photo.height / 48))
        for (int x = 0; x < photo.width; x += Mathf.Max(1, photo.width / 80))
        {
            float v = photo.GetPixel(x, y).grayscale;
            low = Mathf.Min(v, low);
            high = Mathf.Max(v, high);
        }
        if (!allowDark && high - low < .01f) throw new IOException("画面近乎纯色 " + path);
        byte[] bytes = photo.EncodeToJPG(EnvJpegQuality);
        if (bytes == null || bytes.Length == 0) throw new IOException("JPG 编码失败 " + path);
        using var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write);
        file.Write(bytes, 0, bytes.Length);
    }

    // The two assemblies share T.temple. Include inactive face/dirt groups, LODs and
    // individual submeshes. Replacing the slot avoids mutating an asset or losing a renderer block.
    void EnvGray()
    {
        Shader stone = Shader.Find("Yuan/Stone");
        if (!stone || !stone.isSupported) throw new InvalidOperationException("灰模缺少 Yuan/Stone");
        var plain = new Dictionary<int, Material>();
        var masks = new Dictionary<Material, Material>();
        int solids = 0, alpha = 0, effects = 0;
        foreach (var r in T.temple.GetComponentsInChildren<MeshRenderer>(true))
        {
            Material[] slots = r.sharedMaterials;
            for (int i = 0; i < slots.Length; i++)
            {
                Material source = slots[i];
                if (!source || !source.shader) throw new InvalidDataException("缺材质 " + r.name);
                string shader = source.shader.name;
                // These are procedural light, flame and falling water passes, not solid cards.
                if (shader == "Yuan/WickGlow" || shader == "Yuan/Hearth" || shader == "Yuan/Cascade" ||
                    shader == "Yuan/Beam" || shader == "Yuan/HolyAir" || shader == "Yuan/HolyMote")
                {
                    effects++;
                    continue;
                }
                if (source.renderQueue > (int)RenderQueue.GeometryLast ||
                    source.GetTag("RenderType", false) == "TransparentCutout" ||
                    source.IsKeywordEnabled("_ALPHATEST_ON") ||
                    (source.HasProperty("_AlphaClip") && source.GetFloat("_AlphaClip") > .5f))
                {
                    // Preserve the shader's discard, depth and blend behaviour, including its alpha map.
                    if (!masks.TryGetValue(source, out Material masked))
                    {
                        masked = new Material(source);
                        foreach (string prop in new[] { "_BaseColor", "_Color", "_A" })
                        {
                            if (!masked.HasProperty(prop)) continue;
                            Color tint = Color.gray;
                            tint.a = source.GetColor(prop).a;
                            masked.SetColor(prop, tint);
                        }
                        if (masked.HasProperty("_EmissionColor")) masked.SetColor("_EmissionColor", Color.black);
                        masks.Add(source, masked);
                    }
                    slots[i] = masked;
                    alpha++;
                    continue;
                }

                int cull = source.HasProperty("_Cull") ? Mathf.RoundToInt(source.GetFloat("_Cull"))
                    : shader == "Yuan/Glass" ? (int)CullMode.Off : (int)CullMode.Back;
                if (!plain.TryGetValue(cull, out Material gray))
                {
                    // An untextured, non-metallic family of the same URP PBR shader. New material
                    // defaults disable scans, frescoes, text, emissive surfaces and water treatment.
                    gray = new Material(stone) { name = "环境中灰_" + cull };
                    gray.SetColor("_A", Color.gray);
                    gray.SetColor("_BaseColor", Color.white);
                    gray.SetFloat("_Mode", 3);
                    gray.SetFloat("_Joint", 0);
                    gray.SetFloat("_Smooth", .18f);
                    gray.SetFloat("_Metal", 0);
                    gray.SetFloat("_WeatherSeal", 1);
                    if (gray.HasProperty("_Cull")) gray.SetFloat("_Cull", cull);
                    plain.Add(cull, gray);
                }
                slots[i] = gray;
                solids++;
            }
            r.sharedMaterials = slots;
        }
        if (solids == 0) throw new InvalidOperationException("无可验收模型");
        Debug.Log($"ENV GRAY slots={solids} alpha={alpha} effects={effects}");
    }
}
