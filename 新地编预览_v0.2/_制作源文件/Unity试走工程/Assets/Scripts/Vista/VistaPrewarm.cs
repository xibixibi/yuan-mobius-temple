using System.Threading.Tasks;
using UnityEngine;

public sealed partial class EndingVista
{
    // 本地蓝图只保存托管数据。两种结局共用几何，天空各自保留原来的逐像素配色。
    // 从标题起一次性准备。只有真正结算时才会在主线程创建纹理、网格与相机资源。
    sealed class Prepared
    {
        public Color32[] ordinary, truth;
        public Surface mountains, town, lit, candles, shore, stream, ribbons, bed;
        public Vector3[] riverbed, gravel;
        public float[] waveA, waveB;
        public Arc[] arcs;
    }

    static readonly object prepareLock = new object();
    static Task<Prepared> preparing;

    public static void Prewarm()
    {
        lock (prepareLock)
            if (preparing == null) preparing = Task.Run(Compute);
    }

    static Prepared PreparedScene()
    {
        Prewarm();
        return preparing.GetAwaiter().GetResult();
    }

    // 该私有构造只提供独立的随机序列和几何缓冲，不接触场景。
    // 除纯数值运算外仅使用 Unity 标注 IsThreadSafe 的 PerlinNoise。
    EndingVista() { }

    static Prepared Compute()
    {
        var data = new Prepared();
        var builder = new EndingVista { land = new Surface(), lit = new Surface() };
        builder.Stars();
        builder.Mountains();
        data.mountains = builder.land;
        builder.land = new Surface();
        builder.Town();
        data.town = builder.land;
        data.lit = builder.lit;
        data.candles = builder.candles;
        builder.land = new Surface();
        builder.Banks();
        data.shore = builder.land;
        builder.ComputeRiver(data);
        data.ordinary = ComputeSky(false);
        data.truth = ComputeSky(true);
        return data;
    }
}
