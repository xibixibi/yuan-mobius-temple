using System; using System.Collections.Generic; using UnityEngine;
// 关卡数据（和模型、平面图共用一份）。坐标：x 东，s 离北端的距离，z 高；进 Unity 是 (x, z, -s)
[Serializable] public class RoomD { public string code, name, hook, adj; public float s0, s1, hx, z0, z1, x, s, z, yaw; }
[Serializable] public class MarkD { public string kind, label; public float x, s, z; public Vector3 P => new Vector3(x, z, -s); }
[Serializable] public class LightD { public string code, kind; public float x, y, z, k; }
[Serializable] public class PathD { public string name; public float[] p; }
[Serializable] public class LevelD
{
    public RoomD[] rooms; public MarkD[] marks, lamps; public LightD[] lights; public PathD[] paths;
    public static LevelD Load(TextAsset t) => JsonUtility.FromJson<LevelD>(t.text);
    public int Where(Vector3 p) { for (int i = 0; i < rooms.Length; i++) { var r = rooms[i]; if (-p.z >= r.s0 && -p.z <= r.s1 && Mathf.Abs(p.x) <= r.hx && p.y >= r.z0 && p.y < r.z1) return i; } return -1; }
}
