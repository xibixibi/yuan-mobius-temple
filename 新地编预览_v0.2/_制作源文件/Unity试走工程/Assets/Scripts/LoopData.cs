using System;
using UnityEngine;

// 由关卡脚本导出。x 向东，s 是从北端量起的距离，z 是高度，单位米。
[Serializable]
public class RoomD
{
    public string code, name, hook, adj;
    public float s0, s1, hx, z0, z1, x, s, z, yaw;
    public Vector3 Start => new Vector3(x, z, -s);

    public bool Contains(Vector3 p)
    {
        return -p.z >= s0 && -p.z <= s1 && Mathf.Abs(p.x) <= hx && p.y >= z0 && p.y < z1;
    }
}

[Serializable]
public class MarkD
{
    public string kind, label;
    public float x, s, z;
    public Vector3 P => new Vector3(x, z, -s);
}

[Serializable]
public class LightD
{
    public string code, kind;
    public float x, y, z, k;
}

[Serializable]
public class PathD
{
    public string name;
    public float[] p;
    public Vector3[] Points()
    {
        var result = new Vector3[p.Length / 3];
        for (int i = 0; i < result.Length; ++i)
            result[i] = new Vector3(p[i * 3], p[i * 3 + 2], -p[i * 3 + 1]);
        return result;
    }
}

[Serializable]
public class LevelD
{
    public RoomD[] rooms;
    public MarkD[] marks, lamps;
    public LightD[] lights;
    public PathD[] paths;

    public static LevelD Load(TextAsset source)
    {
        var data = JsonUtility.FromJson<LevelD>(source.text);
        if (data.rooms.Length != 15 || data.lamps.Length != 4)
            throw new InvalidOperationException("关卡数据版本与当前场景不匹配。");
        return data;
    }

    public int Where(Vector3 p)
    {
        for (int i = 0; i < rooms.Length; ++i)
            if (rooms[i].Contains(p)) return i;
        return -1;
    }

    public Vector3[] Path(string name) => Array.Find(paths, route => route.name == name).Points();

    public static Vector3 Mirror(Vector3 p, bool reversed) => reversed ? new Vector3(-p.x, p.y, p.z) : p;
}
