using UnityEngine;

public static class StudioViews
{
    // shots.py（R06 取 hero）和 shots_down.py。位置已换成 Unity 世界坐标，单位为米。
    private static readonly (Vector3 eye, Vector3 target, float lensMm)[] Shots =
    {
        (new Vector3( 2.22f, 14.62f, -13.42f), new Vector3(-0.05f, 15.35f,   -5.00f), 18f),   // R01 寝殿
        (new Vector3(-0.85f, 14.62f, -17.90f), new Vector3( 0.55f, 13.85f,  -26.00f), 16f),   // R02 净足所
        (new Vector3(-1.15f,  9.50f, -44.20f), new Vector3( 0.45f, 11.95f,  -33.00f), 16f),   // R03 长楼梯间
        (new Vector3(-0.75f,  9.82f, -46.75f), new Vector3( 0.12f, 10.35f,  -58.00f), 16f),   // R04 餐厅
        (new Vector3(-2.95f,  9.62f, -63.90f), new Vector3( 0.60f, 10.05f,  -75.50f), 18f),   // R05 授课厅
        (new Vector3(-0.94f,  9.48f, -85.36f), new Vector3( 2.57f, 10.55f, -100.00f), 21.5f),   // R06 神位与赐福厅
        (new Vector3( 0.45f,  6.00f,-128.75f), new Vector3(-0.10f,  5.75f, -121.00f), 14f),   // R07 大楼梯间
        (new Vector3(-0.35f,  1.62f,-116.10f), new Vector3( 0.10f,  2.62f, -105.50f), 18f),   // R08 中枢大厅
        (new Vector3(-1.55f,  4.80f, -47.00f), new Vector3( 1.75f,  4.65f,  -56.00f), 16f),   // R09 厨房
        (new Vector3( 0.55f,  1.56f, -66.62f), new Vector3(-0.22f,  1.42f,  -62.00f), 14.5f), // R10 石阶间
        (new Vector3(14.30f,  1.60f, -78.05f), new Vector3( 6.60f,  4.25f,  -70.60f), 15f),   // R11 杂役院
        (new Vector3(-1.15f,  1.40f, -36.10f), new Vector3( 0.22f,  1.72f,  -28.90f), 17f),   // R12 奉献库
        (new Vector3(-3.30f, -7.40f, -32.70f), new Vector3( 1.00f, -6.50f,  -42.60f), 17f),   // R13 水闸室
        (new Vector3(-0.30f, -7.38f, -25.90f), new Vector3( 0.06f, -7.35f,   -8.50f), 19f),   // R14 排水暗渠
        (new Vector3( 3.63985f, -3.88f, -70.08196f), new Vector3(0.45963f, -4.28f, -60.88567f), 17f) // R15 历代墓窖
    };

    public static void Get(int room, bool back, out Vector3 eye, out Vector3 target, out float fov)
    {
        var shot = Shots[room];
        eye = shot.eye;
        target = shot.target;
        // 场景对照锁定相机。即使晾衣场换边也保留同一坐标和镜头。
        // Blender 横向画幅 36 mm，16:9 预览的半画高为 10.125 mm。
        fov = 2f * Mathf.Atan(10.125f / shot.lensMm) * Mathf.Rad2Deg;
    }
}
