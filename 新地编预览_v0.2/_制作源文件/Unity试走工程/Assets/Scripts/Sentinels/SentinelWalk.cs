using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

// 原地编 chk_walk.py 生成的 out/walk.npz / seen，仅保留从寝殿能走到的采样点。
// SWG1 + little-endian uint32 点数，随后沿 X 行程编码。生成步骤：
// 按 (round(z*100), round(s*5), round(x*5)) 排序，将同高度、同行的相邻 X 合并，
// 每段写 <hHbb 即厘米高、行号、起止列(均包含)。0.2m 格，保留同列多楼层。
// A* 使用复用的索引堆。普通巡逻走直线，遇到隔断、空洞、跨层才规划折路。
internal sealed class SentinelWalk
{
    const int Width = 169, Height = 656, Offset = 84;
    struct Node
    {
        public int X, S, Y, Next, Room, Version, Cost, Rank, Parent, Slot;
        public byte Clearance;
        public Vector3 P => new Vector3(X * .2f, Y * .01f, -S * .2f);
    }

    readonly Node[] nodes;
    readonly int[] top = new int[Width * Height], heap;
    readonly bool[] faces;
    int version, count;
    public int Count => nodes.Length - 1;

    static byte[] source;
    public static void VerifyData()
    {
        if (source != null) return;
        var file = Path.Combine(Application.streamingAssetsPath, "SentinelWalk.bytes");
        var info = new FileInfo(file);
        if (!info.Exists || info.Length < 14 || (info.Length - 8) % 6 != 0 || info.Length > 2 * 1024 * 1024)
            throw new InvalidDataException("缺少可用的 SentinelWalk.bytes。请重新解压完整的游戏目录。");
        var data = File.ReadAllBytes(file);
        using (var reader = new BinaryReader(new MemoryStream(data)))
        {
            if (reader.ReadUInt32() != 0x31475753) throw new InvalidDataException("巡路地面版本不符");
            int n = reader.ReadInt32();
            if (n < 1 || n > 300000) throw new InvalidDataException("巡路采样点数异常");
            while (reader.BaseStream.Position < data.Length)
            {
                int y = reader.ReadInt16(), s = reader.ReadUInt16(), from = reader.ReadSByte(), to = reader.ReadSByte();
                if (from > to || from < -Offset || to >= Width - Offset || s >= Height || y < -1300 || y > 1800)
                    throw new InvalidDataException("巡路地面超出场景范围");
                n -= to - from + 1;
            }
            if (n != 0) throw new InvalidDataException("巡路采样不完整");
        }
        source = data;
    }

    public SentinelWalk(LevelD level)
    {
        faces = new bool[level.rooms.Length];
        VerifyData();
        byte[] raw = source;
        using (var reader = new BinaryReader(new MemoryStream(raw)))
        {
            if (reader.ReadUInt32() != 0x31475753) throw new InvalidDataException("巡路地面版本不符");
            int n = reader.ReadInt32();
            if (n < 1 || n > 300000) throw new InvalidDataException("巡路采样点数异常");
            nodes = new Node[n+1];
            heap = new int[n+1];
            int i = 0;
            while (reader.BaseStream.Position < raw.Length)
            {
                int y = reader.ReadInt16(), s = reader.ReadUInt16(), from = reader.ReadSByte(), to = reader.ReadSByte();
                for (int x = from; x <= to; x++)
                {
                    ref Node node = ref nodes[++i];
                    node.X = x; node.S = s; node.Y = y;
                    node.Room = level.Where(node.P);
                    Link(i);
                }
            }
            if (i != n) throw new InvalidDataException("巡路采样不完整");
        }
    }

    void Link(int i)
    {
        ref Node n = ref nodes[i];
        n.Clearance = 0;
        int pos = n.S * Width + n.X + Offset;
        n.Next = top[pos];
        top[pos] = i;
    }

    public void Mirror(int room, bool back)
    {
        if (room >= 0 && faces[room] == back) return;
        Array.Clear(top, 0, top.Length);
        for (int i=1; i<nodes.Length; i++)
        {
            ref Node n = ref nodes[i];
            if (n.Room >= 0 && (room < 0 || room == n.Room) && faces[n.Room] != back)
                n.X = -n.X;
            Link(i);
        }
        for (int i=0; i<faces.Length; i++) if (room < 0 || room == i) faces[i] = back;
    }

    // 踩过石缝的辅助采样偶尔会落到基层。原始 Y 仅供台阶连通性判断。
    static Vector3 Position(Node n)
    {
        Vector3 p = n.P;
        float floor = n.Room == 13 ? -9 : n.Room == 14 ? -5.5f :
            n.Room == 7 || n.Room == 10 || n.Room == 11 ? 0 : 8;
        if (p.y < floor && p.y > floor - .16f) p.y = floor;
        return p;
    }

    int Cell(int x, int s, int y, int tolerance = 36)
    {
        if ((uint)(x+Offset) >= Width || (uint)s >= Height) return 0;
        int pick = 0, best = tolerance + 1;
        for (int i = top[s * Width + x + Offset]; i > 0; i = nodes[i].Next)
        {
            int d = Math.Abs(nodes[i].Y - y);
            if (d < best) { pick = i; best = d; }
        }
        return pick;
    }

    // 旧走查只在三个离散高度打水平射线。椅面、板车车轴会落在两个高度之间。
    // 规划折路时按需复核真实胶囊净空，结果沿用至下次翻面，门闩附近除外。
    bool Fits(int i)
    {
        if (i == 0) return false;
        ref Node n = ref nodes[i];
        if (n.Clearance != 0) return n.Clearance == 1;
        Vector3 p = Position(n);
        bool free = !Physics.CheckCapsule(p + Vector3.up*.56f,p + Vector3.up*1.47f,.246f,
            Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
        if (Mathf.Abs(p.z+118.5f)>2 || p.y>2) n.Clearance = free ? (byte)1 : (byte)2;
        return free;
    }

    int Nearest(Vector3 p, int radius)
    {
        int x = Mathf.RoundToInt(p.x * 5), s = Mathf.RoundToInt(-p.z * 5), y = Mathf.RoundToInt(p.y * 100);
        int pick = Cell(x,s,y,24);
        if (Fits(pick)) return pick;
        pick = 0;
        float best = float.MaxValue;
        for (int j = -radius; j <= radius; ++j)
        for (int i = -radius; i <= radius; ++i)
        {
            int node = Cell(x+i, s+j, y, 110);
            if (node == 0) continue;
            Vector3 d = nodes[node].P - p;
            float rank = d.sqrMagnitude + d.y * d.y;
            if (rank < best && Fits(node)) { pick = node; best = rank; }
        }
        return pick;
    }

    public Vector3 Stand(Vector3 point)
    {
        int i = Nearest(point, 11);
        return i > 0 ? Position(nodes[i]) : point;
    }

    public bool Ground(Vector3 p, out float height)
    {
        int i = Cell(Mathf.RoundToInt(p.x*5), Mathf.RoundToInt(-p.z*5), Mathf.RoundToInt(p.y*100));
        height = i > 0 ? Position(nodes[i]).y : p.y;
        return i > 0;
    }

    public bool Clear(Vector3 a, Vector3 b)
    {
        Vector3 d = b - a;
        int n = Mathf.CeilToInt(Mathf.Max(Mathf.Abs(d.x),Mathf.Abs(d.z)) * 7.5f);
        if (n == 0) return Mathf.Abs(d.y) < .36f;
        for (int i = 1; i <= n; i++)
        {
            Vector3 p = a + d * (i/(float)n);
            if (!Fits(Cell(Mathf.RoundToInt(p.x*5), Mathf.RoundToInt(-p.z*5), Mathf.RoundToInt(p.y*100)))) return false;
        }
        return true;
    }

    int Estimate(int a, int b)
    {
        int dx = Math.Abs(nodes[a].X - nodes[b].X);
        int ds = Math.Abs(nodes[a].S - nodes[b].S);
        return 10 * Math.Max(dx,ds) + 4 * Math.Min(dx,ds) + Math.Abs(nodes[a].Y - nodes[b].Y)/6;
    }

    void Put(int slot, int id)
    {
        heap[slot] = id;
        nodes[id].Slot = slot;
    }

    void Offer(int id, int parent, int cost, int goal)
    {
        ref Node n = ref nodes[id];
        if (n.Version == version && (n.Slot == 0 || cost >= n.Cost)) return;
        int slot = n.Version == version ? n.Slot : ++count;
        n.Version = version;
        n.Cost = cost;
        n.Rank = cost + Estimate(id,goal);
        n.Parent = parent;
        while (slot > 1 && nodes[heap[slot / 2]].Rank > n.Rank)
        {
            Put(slot,heap[slot / 2]);
            slot /= 2;
        }
        Put(slot,id);
    }

    int Pop()
    {
        int result = heap[1], last = heap[count--], slot = 1;
        while (slot*2 <= count)
        {
            int k = slot*2;
            if (k < count && nodes[heap[k+1]].Rank < nodes[heap[k]].Rank) ++k;
            if (nodes[heap[k]].Rank >= nodes[last].Rank) break;
            Put(slot,heap[k]);
            slot = k;
        }
        if (count > 0) Put(slot,last);
        nodes[result].Slot = 0;
        return result;
    }

    // 输出逆序拐点，从列表尾部开始走。目标不可达时只走到最近可达处。
    public bool Build(Vector3 origin, Vector3 goal, List<Vector3> corners)
    {
        corners.Clear();
        int start = Nearest(origin,4), end = Nearest(goal,10);
        if (start == 0 || end == 0) return false;
        version++;
        count = 0;
        Offer(start,0,0,end);
        int best = start;
        for (int it=0; count > 0 && it < 6000; it++)
        {
            int id = Pop();
            if (Estimate(id,end) < Estimate(best,end)) best = id;
            if (id == end) break;
            ref Node n = ref nodes[id];
            for (int dx=-1; dx<=1; dx++)
            for (int ds=-1; ds<=1; ds++)
            {
                if (dx == 0 && ds == 0) continue;
                int k = Cell(n.X+dx,n.S+ds,n.Y);
                if (!Fits(k)) continue;
                bool diagonal = dx != 0 && ds != 0;
                if (diagonal && (!Fits(Cell(n.X+dx,n.S,n.Y)) || !Fits(Cell(n.X,n.S+ds,n.Y)))) continue;
                Offer(k,id, n.Cost + (diagonal ? 14 : 10) + Math.Abs(nodes[k].Y - n.Y) / 6, end);
            }
        }
        int last = -1;
        for (int id=best; id!=start; id = nodes[id].Parent)
        {
            ref Node n = ref nodes[id];
            ref Node prev = ref nodes[n.Parent];
            int dir = (n.X-prev.X+1)*3 + n.S-prev.S+1;
            if (dir != last || Math.Abs(prev.Y - n.Y) > 15) corners.Add(Position(n));
            last = dir;
        }
        return best == end;
    }
}
