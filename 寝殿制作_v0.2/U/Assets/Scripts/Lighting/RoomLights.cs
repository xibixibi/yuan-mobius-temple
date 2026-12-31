using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;

public sealed class RoomLights
{
    enum Source { Candle, Ring, Lamp, Hearth, Wick, Window }

    // 表中房号从 1 起。from 为隔门能看到这盏灯的房号，shadow 为启用阴影的最低画质。
    sealed class Site
    {
        public readonly int room, from, shadow;
        public readonly string name;
        public readonly Vector3 front;
        public readonly Source source;
        public readonly float range, power, phase;
        public Light light;
        public float gain, goal, weight;

        public Site(int room, string label, Source source, float x, float s, float z,
                    float range, float power, int from = 0, int shadow = 0)
        {
            this.room = room;
            name = $"R{room:00}_灯_{label}";
            this.source = source;
            front = new Vector3(x, z, -s);
            this.range = range;
            this.power = power;
            this.from = from;
            this.shadow = shadow;
            phase = x * 1.37f + s * 2.13f + z * .71f;
        }
    }

    // The same definitions drive the player, probe visibility and scattering.
    // Front co-ordinates (x, south, elevation). Lift the source above the rolled wax so the rim cannot shadow the whole candle.
    static Site BedKey()=>new(1,"床帐主烛",Source.Candle,1.686f,3.57f,14.494f,4.42f,2.26f,shadow:2);
    static Site BedFill()=>new(1,"床帐辅烛",Source.Candle,-1.686f,3.57f,14.512f,3.65f,1.40f);
    static Site Niche()=>new(1,"起点灯龛",Source.Lamp,5.86f,10.872f,14.29f,3.80f,.83f);
    static Site Fire()=>new(1,"授课壁炉",Source.Hearth,6.262f,7.963f,13.802f,3.83f,1.46f,shadow:3);
    readonly Site[] sites =
    {
        PalaceAssembly.Active ? BedKey() : new(1, "床帐主烛", Source.Candle, 3.05f, 5.9f, 15.42f, 4.6f, 2.65f, shadow: 2),
        PalaceAssembly.Active ? Niche() : new(1, "起点灯龛", Source.Lamp, 6.48f, 11.12f, 14.52f, 4f, 1.85f, shadow: 3),
        PalaceAssembly.Active ? BedFill() : new(1, "床帐辅烛", Source.Candle, -3.05f, 5.9f, 15.42f, 3.65f, 1.40f),
        PalaceAssembly.Active ? Fire() : new(1, "门牌灯芯", Source.Wick, 1.79f, 13.77f, 15.25f, 2.15f, .42f, from: 2),

        new(2, "北池吊环", Source.Ring, 0, 19.5f, 16.36f, 4.85f, 3.81f, from: 1, shadow: 2),
        new(2, "南池吊环", Source.Ring, 0, 24.5f, 16.36f, 4.85f, 3.23f, from: 3),
        new(2, "池沿烛丛", Source.Candle, 2.17f, 18.2f, 13.66f, 2.65f, .64f, from: 1),
        new(2, "东池窄窗", Source.Window, 4.77f, 24.5f, 15.65f, 4.6f, 3.35f, from: 1),

        new(3, "挑台牌芯", Source.Wick, -2.72f, 28.67f, 15.25f, 2.2f, .45f, from: 2),
        new(3, "毯侧壁烛", Source.Candle, 6.44f, 36.3f, 13.55f, 4.8f, 2.29f, shadow: 2),
        new(3, "下阶烛台", Source.Candle, 2.9f, 43.9f, 10.32f, 4.65f, 2.8f, from: 4),
        new(3, "挑台下灯龛", Source.Lamp, 0, 29.07f, 9.52f, 3.55f, 1.9f),

        new(4, "首席桌烛", Source.Candle, 0, 50.2f, 10.09f, 4.55f, 2.05f, from: 3, shadow: 3),
        new(4, "长桌中烛", Source.Candle, 0, 55.4f, 10.09f, 4.3f, 1.65f),
        new(4, "末席桌烛", Source.Candle, 0, 58f, 10.09f, 4.25f, 1.55f, from: 5),
        new(4, "壁炉", Source.Hearth, 8.8f, 54.1f, 8.92f, 5f, 4.9f, from: 9, shadow: 2),

        new(5, "前排吊环", Source.Ring, 0, 67.2f, 12.25f, 5f, 5.53f, from: 4),
        new(5, "后排吊环", Source.Ring, 0, 72.4f, 12.25f, 5f, 5.9f),
        new(5, "板侧烛台", Source.Candle, -4.3f, 75.9f, 10.41f, 4.1f, 2.1f, from: 6, shadow: 2),
        new(5, "讲台东窗", Source.Window, 5.24f, 76.1f, 10.14f, 4.35f, 2.8f),

        new(6, "入堂烛台", Source.Candle, -1.95f, 84.3f, 10.34f, 4.95f, 3.3f, from: 5),
        new(6, "柱脚烛丛", Source.Candle, 4.5f, 98.4f, 8.82f, 3.8f, 1.35f),
        new(6, "圣毯烛台", Source.Candle, -2.15f, 106.2f, 10.48f, 5f, 3.7f, shadow: 3),
        new(6, "祭阶高烛", Source.Candle, 3.3f, 110.6f, 11.69f, 5f, 4.4f, from: 7, shadow: 2),

        new(7, "上弧壁烛", Source.Candle, 4.28f, 122.03f, 8.9f, 4.4f, 2.2f, from: 6),
        new(7, "莫比乌斯灯", Source.Ring, 0, 124.5f, 7.12f, 5f, 6.1f, shadow: 2),
        new(7, "转折壁烛", Source.Candle, 2.47f, 128.78f, 6.5f, 4.35f, 2.25f),
        new(7, "下弧壁烛", Source.Candle, -4.28f, 122.03f, 2.9f, 4.65f, 1.86f, from: 8),

        new(8, "南门牌芯", Source.Wick, 2.11f, 115.53f, 2.25f, 2.25f, .48f, from: 7),
        new(8, "钟前烛丛", Source.Candle, 2.21f, 107.05f, .92f, 4.2f, 1.9f, shadow: 2),
        new(8, "钟后烛丛", Source.Candle, -2.21f, 103.95f, .92f, 4.1f, 1.5f, from: 11),
        new(8, "外圈灯龛", Source.Lamp, -11.34f, 105.5f, 1.52f, 4.05f, 2.4f),

        new(9, "热灶", Source.Hearth, 4.15f, 55.69f, 4.11f, 4.55f, 2.41f, from: 10, shadow: 2),
        new(9, "案上油灯", Source.Lamp, 1.45f, 51.68f, 4.65f, 3.65f, .95f, shadow: 3),
        new(9, "梯侧壁烛", Source.Candle, 1.75f, 46.53f, 5.69f, 3.95f, 1.75f, from: 4),
        new(9, "库侧壁烛", Source.Candle, -1.75f, 46.53f, 5.69f, 3.75f, 1.4f, from: 12),

        new(10, "梯顶壁烛", Source.Candle, 1.86f, 60.18f, 3.8f, 3.55f, 1.65f, from: 9, shadow: 2),
        new(10, "转台壁烛", Source.Candle, -1.78f, 61.15f, 5.07f, 3.3f, 1.28f, from: 9),
        new(10, "值房壁烛", Source.Candle, -2.07f, 66.46f, 2.59f, 4f, 1.8f, from: 11),
        new(10, "井底壁烛", Source.Candle, -1.54f, 61.58f, -1.1f, 3.6f, 1.4f, from: 15),

        new(11, "桥下吊环", Source.Ring, 0, 85.7f, 4.14f, 5f, 6.15f, from: 8),
        new(11, "晾衣场提灯", Source.Lamp, 12f, 72.89f, 1.88f, 4.85f, 2.55f, shadow: 2),
        new(11, "西院低灯", Source.Lamp, -8.9f, 72f, .73f, 3.65f, 1.24f),
        new(11, "北门壁烛", Source.Candle, -1.75f, 68.54f, 2.78f, 4.3f, 2.1f, from: 10),

        new(12, "梯口吊环", Source.Ring, 0, 39.2f, 4.24f, 5f, 5.6f, from: 9),
        new(12, "货架吊环", Source.Ring, 0, 34f, 4.24f, 5f, 5.25f, shadow: 2),
        new(12, "供桌烛丛", Source.Candle, 0, 29.2f, 2.42f, 4f, 2.1f, from: 14),
        new(12, "供桌北窗", Source.Window, 0, 28.71f, 4.19f, 4.65f, 2.65f),

        new(13, "铁桥壁烛", Source.Candle, -5.44f, 41.8f, -3.11f, 4.75f, 2.7f, from: 15, shadow: 2),
        new(13, "闸轮牌芯", Source.Wick, 2.62f, 41.45f, -3.25f, 2.2f, .44f),
        new(13, "渠边壁烛", Source.Candle, -5.44f, 33.8f, -6.51f, 4.4f, 2.35f, from: 14),
        new(13, "低岸提灯", Source.Lamp, 4.8f, 33f, -7.58f, 3.5f, 1.15f),

        new(14, "来路壁烛", Source.Candle, 5.08f, 27f, -6.31f, 4.45f, 2.1f, from: 13),
        new(14, "牌侧壁烛", Source.Candle, -5.08f, 23f, -6.31f, 4.4f, 1.56f, from: 13),
        new(14, "圆室光井", Source.Window, 0, 8.5f, -3.85f, 5f, 3.2f),
        new(14, "结算灯", Source.Lamp, 0, 8.99f, -6.97f, 4.85f, 3.05f, shadow: 2),

        new(15, "祭灯台", Source.Candle, -4.42f, 57.95f, -3.84f, 4.35f, 1.95f, from: 10, shadow: 2),
        new(15, "北环棺烛", Source.Candle, 4.53f, 54.4f, -4.84f, 3.45f, .93f, from: 13),
        new(15, "南环棺烛", Source.Candle, 6.49f, 64.45f, -4.84f, 3.2f, .78f),
        new(15, "南壁灯龛", Source.Lamp, 0, 70.35f, -3.98f, 3.85f, 1.9f)
    };

    // 当前 4 + 隔门可见的邻室灯 + 上一室正在淡出的灯。手灯独立。
    const int Capacity = 14;
    readonly Stack<Light> pool = new Stack<Light>(Capacity);
    readonly List<Site> live = new List<Site>(Capacity);
    // 仅门槛共用四席。下标对应上表前八行，出寝殿时先让辅烛，最后让门牌或壁炉。
    static readonly (int bedroom, int basin)[] Seats = { (2, 4), (0, 6), (1, 7), (3, 5) };
    const float Fade = .08f, Stagger = .07f, Duration = 2 * Fade + 3 * Stagger;
    readonly Transform eye;
    bool shared;
    float cursor, prelight;
    GameObject root;
    int current, previous, lastDirt, lastQuality;
    bool lastNight, lastBack;
    float lastTime;

    public RoomLights(TempleLoop t)
    {
        var camera = Camera.main; // LoopBuilder 的 MainCamera，仅构造时取一次
        eye = camera ? camera.transform : null;
        root = new GameObject("室内点光源");
        root.transform.SetParent(t.transform, false);
        root.SetActive(false);
        for (int i = 0; i < Capacity; i++)
        {
            var go = new GameObject("待用点光");
            go.transform.SetParent(root.transform, false);
            var l = go.AddComponent<Light>();
            l.enabled = false;
            l.intensity = 0f;
            l.type = LightType.Point;
            l.range = 5f;
            l.shadows = LightShadows.None;
            go.AddComponent<UniversalAdditionalLightData>().usePipelineSettings = false;
            l.shadowNearPlane = .12f;
            l.shadowBias = .45f;
            l.shadowNormalBias = .32f;
            l.shadowStrength = .68f;
            pool.Push(l);
        }
        root.SetActive(true);
    }

    // 颜色交给 Unity 转换，强度直接作用于 URP 的距离平方衰减。
    static Color Tint(Site site, bool night, bool back)
    {
        var source = site.source;
        if (site.room == 1)
        {
            // 寝殿两座床烛共用火色。龛灯比烛焰略白，牌芯不随时段变色。
            if (source == Source.Lamp)
                return back ? new Color32(237, 245, 255, 255) : new Color32(255, 204, 138, 255);
            if (back) return new Color32(212, 230, 255, 255);
            if (source == Source.Hearth) return night ? new Color32(255,148,77,255) : new Color32(255,171,106,255);
            if (source == Source.Wick) return new Color32(255, 219, 176, 255);
            return night ? new Color32(255, 186, 115, 255) : new Color32(255, 199, 138, 255);
        }
        if (source == Source.Window)
            return back ? new Color(.76f, .83f, 1f) :
                   night ? new Color(.66f, .70f, 1f) : new Color(1f, .86f, .65f);
        if (back)
            return source == Source.Lamp ? new Color(.93f, .96f, 1f) : new Color(.83f, .90f, 1f);
        if (source == Source.Hearth) return new Color(1f, .65f, .38f);
        if (source == Source.Wick) return new Color(1f, .86f, .69f);
        if (source == Source.Lamp) return new Color(1f, .80f, .54f);
        return night ? new Color(1f, .73f, .45f) : new Color(1f, .78f, .54f);
    }

    static float Gain(Site site, bool night, bool back, int dirt)
    {
        var source = site.source;
        if (source == Source.Wick) return 1f; // 牌面留足对比度
        if (site.room == 1)
        {
            float fire = back ? (night ? .62f : .51f) : (night ? 1f : .83f);
            return fire * (1f - dirt * .04f);
        }
        if (source == Source.Window)
            return (night ? .36f : 1f) * (back ? .75f : 1f) * (1f - dirt * .085f);
        if(source==Source.Hearth && back) return .30f;
        return (night ? 1f : .83f) * (back ? .62f : 1f) * (1f - dirt * .04f);
    }

    // 净足所侧 s≤17.50 禁用额外灯，至 s=18.00 平滑恢复原预亮。缺相机时保守限席。
    float Prelight(int room)
    {
        if (room != 2) return 1f;
        if (!eye) return 0f;
        float u = Mathf.Clamp01((-eye.position.z - 17.5f) * 2f);
        return u * u * (3f - 2f * u);
    }

    public void Sync(int room, bool night, bool back, int dirt, int quality, bool torch)
    {
        if (!root || (uint)room >= 15u) return;
        // R01 uses the same fixture schedule as its official bake. Never keep
        // the pool's old four-point hand-off running underneath this rig.
        if(room==0 && PalaceAssembly.Active)
        {
            for(int i=live.Count-1;i>=0;i--)Release(i);
            shared=false;current=previous=0;
            return;
        }
        room++; // 接口从 0 起，光位表从 1 起
        prelight = Prelight(room);
        bool limit = room == 1 || (room == 2 && (prelight == 0f ||
                     (room == current && shared && cursor < Duration)));
        if (room == current && limit == shared && night == lastNight && back == lastBack &&
            dirt == lastDirt && quality == lastQuality) return;

        lastNight = night;
        lastBack = back;
        lastDirt = dirt;
        lastQuality = quality;
        Schedule(room, limit);
    }

    void Schedule(int room, bool limit)
    {
        int old = current;
        current = room;
        if (limit)
        {
            previous = 0;
            if (!shared)
            {
                // 从远处进入先清除预亮及余光。跨过门界时从原房四灯开始交接。
                int start = old == 2 || room == 2 ? 2 : 1;
                cursor = start == 1 ? 0f : Duration;
                for (int i = live.Count - 1; i >= 0; i--)
                    if (live[i].room != start) Release(i);
            }
            Exchange(true, !shared);
            shared = true;
            return;
        }

        shared = false;
        bool jump = false;
        if (old != room)
        {
            previous = 0;
            foreach (var s in live)
                if (s.room == room && s.from == old) { previous = old; break; }
            jump = previous == 0;
        }

        // 门区之外沿用原调度。跳房时立即切换，连续过门只保留最近一间的余光。
        for (int i = live.Count - 1; i >= 0; i--)
        {
            var s = live[i];
            if (s.room != current && s.from != current && s.room != previous) Release(i);
        }
        foreach (var s in sites)
        {
            bool here = s.room == current;
            bool near = s.from == current;
            if (!here && !near && !s.light) continue;
            s.weight = 1f;
            Bind(s, here ? 1f : near ? .93f : 0f, jump);
        }
    }

    // 同一时间轴可原路折返。每席出光降到零后才复用，四席的零点错开。
    void Exchange(bool refresh, bool instant)
    {
        for (int i = 0; i < Seats.Length; i++)
        {
            var pair = Seats[i];
            float offset = cursor - (Fade + i * Stagger);
            var next = sites[offset < 0 ? pair.bedroom : pair.basin];
            var prior = sites[offset < 0 ? pair.basin : pair.bedroom];
            if (prior.light) Release(live.IndexOf(prior));

            float u = Mathf.Min(1f, Mathf.Abs(offset) / Fade);
            next.weight = u * u * (3f - 2f * u);
            if (refresh || !next.light) Bind(next, 1f, instant || !next.light);
        }
    }

    void Bind(Site s, float scale, bool instant)
    {
        if (!s.light)
        {
            s.light = pool.Pop();
            live.Add(s);
            s.light.name = s.name;
            s.light.range = s.range;
            s.gain = 0f;
        }

        Vector3 p = s.front;
        if (lastBack && s.source != Source.Window) p.x = -p.x;
        var l = s.light;
        l.transform.position = p;
        l.color = Tint(s, lastNight, lastBack);
        int quality = lastQuality;
        bool hasShadow=s.room==current&&s.shadow!=0&&(quality>=s.shadow || (quality==1&&s.shadow==2));
        l.shadows=hasShadow?LightShadows.Soft:LightShadows.None;
        var data=l.GetUniversalAdditionalLightData();
        data.additionalLightsShadowResolutionTier=Mathf.Clamp(quality-1,0,2);
        data.softShadowQuality=quality>=3?SoftShadowQuality.High:
                               quality==2 ? SoftShadowQuality.Medium : SoftShadowQuality.Low;
        l.shadowBias=quality==3?.27f:.40f;
        l.shadowNormalBias=quality==3?.23f:.33f;
        l.shadowStrength=quality>=2?.78f:.61f;
        s.goal = Gain(s, lastNight, lastBack, lastDirt) * scale;
        if (instant) s.gain = s.goal;
        ApplyPower(s, 1f);
    }

    void ApplyPower(Site s, float flicker)
    {
        float weight = !shared && current == 2 && s.room != 2 ? prelight : s.weight;
        float power = s.power * s.gain * weight * flicker;
        s.light.intensity = power;
        if (s.light.enabled != (power > 0f)) s.light.enabled = power > 0f;
    }

    public void Tick(float time,bool snap=false)
    {
        if (!root) return;
        float dt = Mathf.Max(0f, time - lastTime);
        float step = dt * 3.5f;
        lastTime = time;

        // 同房行走不触发外部 Sync。每帧只读缓存相机，跨限席边界时才重排。
        if (current == 2)
        {
            prelight = Prelight(2);
            if (!shared && prelight == 0f) Schedule(2, true);
        }
        if (shared)
        {
            float target = current == 1 ? 0f : Duration;
            if (cursor != target)
            {
                cursor = snap ? target : Mathf.MoveTowards(cursor, target, Mathf.Min(dt, .05f));
                Exchange(false, false);
            }
            if (current == 2 && cursor == Duration && prelight > 0f) Schedule(2, false);
        }
        for (int i = live.Count - 1; i >= 0; i--)
        {
            var s = live[i];
            s.gain = snap ? s.goal : Mathf.MoveTowards(s.gain, s.goal, step);
            if (s.gain <= 0f && s.goal == 0f) { Release(i); continue; }

            float flicker = 1f;
            if (s.source != Source.Window && s.source != Source.Wick)
            {
                float amplitude = s.source == Source.Hearth ? .043f : s.source == Source.Ring ? .012f : .023f;
                flicker += amplitude * (.64f * Mathf.Sin(8.7f * time + s.phase)
                                      + .36f * Mathf.Sin(17.9f * time - s.phase * 1.6f));
            }
            if(s.source==Source.Hearth && s.room==1)
                {
                float draft=Mathf.Sin(2.37f*time+.36f*Mathf.Sin(time*1.79f));
                flicker=1+.061f*Mathf.Sin(5.71f*time+draft)+.039f*Mathf.Sin(11.83f*time+.85f)+.025f*draft;
                // The point light represents the centre of the tongues. Move the
                // real casting source with the draught by less than a log radius.
                if(PalaceAssembly.Active){
                    Vector3 origin=s.front;
                    if(lastBack)origin.x=-origin.x;
                    s.light.transform.position=origin+new Vector3(0,.019f*(flicker-1)*8,.024f*draft);
                }
            }
            ApplyPower(s, flicker);
        }
    }

    void Release(int i)
    {
        var s = live[i];
        s.light.enabled = false;
        s.light.intensity = 0f;
        s.light.shadows = LightShadows.None;
        pool.Push(s.light);
        s.light = null;
        live.RemoveAt(i);
    }

    public void Dispose()
    {
        if (!root) return;
        root.SetActive(false);
        foreach (var s in live) s.light = null;
        live.Clear();
        pool.Clear();
        if (Application.isPlaying) Object.Destroy(root);
        else Object.DestroyImmediate(root);
        root = null;
    }
}
