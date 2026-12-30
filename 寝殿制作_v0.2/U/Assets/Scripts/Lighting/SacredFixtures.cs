using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

// V0.2 的 LightD 是照明采样点，未必落在烛芯上。按 FBX 实物取样，保留原来的翻面父级。
public sealed class SacredFixtures
{
    readonly TempleLoop temple;
    readonly List<(int room, MeshRenderer renderer, Mesh mesh, bool halo)> parts = new();
    readonly int[] visible = new int[15];
    readonly Material glow;
    readonly List<(MeshFilter filter, Mesh original, Mesh copy)> flames = new();
    const int Metal = 0, Iron = 1, Wax = 2;
    const float Tau = 2 * Mathf.PI;
    static readonly Vector3 Up = Vector3.up;

    public SacredFixtures(TempleLoop t)
    {
        temple = t;
        if (!t || !t.temple) return;
        var shader = Shader.Find("Yuan/WickGlow");
        if (shader && shader.isSupported) glow = new Material(shader) { name = "烛焰近晕" };

        var rooms = t.L?.rooms;
        for (int i = 0; i < visible.Length; i++)
        {
            visible[i] = 1 << i;
            if (rooms == null || i >= rooms.Length) continue;
            for (int j = 0; j < rooms.Length; j++)
                if (rooms[i].adj.Contains(rooms[j].code)) visible[i] |= 1 << j;
        }

        var groups = new Dictionary<Transform, Batch>();
        var islands = new Islands();
        Material gold = null, brass = null, bronze = null, wax = null, iron = null;
        foreach (var r in t.temple.GetComponentsInChildren<MeshRenderer>(true))
        {
            if (!gold || !brass || !bronze || !wax || !iron)
            {
                var mat = r.sharedMaterial;
                if (mat) switch (mat.name)
                {
                    case "旧金": gold = mat; break;
                    case "黄铜": brass = mat; break;
                    case "古铜": bronze = mat; break;
                    case "铁": iron = mat; break;
                    case "蜡": wax = mat; break;
                }
            }

            string n = r.name;
            if (PalaceAssembly.Active && n.StartsWith("寝殿_立烛台")) continue;
            if (PalaceAssembly.Active && glow && n.StartsWith("PC_Wick_"))
            {
                var group = r.transform.parent;
                if (!groups.TryGetValue(group, out var wickBatch))
                    groups.Add(group, wickBatch = new Batch(0));
                wickBatch.Halo(new Bounds(r.transform.localPosition + Up*.027f,new Vector3(.02f,.071f,.02f)));
                continue;
            }
            if (!n.Contains("烛") && !n.Contains("灯") && !n.Contains("铜件石匣")) continue;
            int start = n.IndexOf('_') + 1, end = n.LastIndexOf('_');
            if (start <= 0 || end <= start) continue;
            string part = n.Substring(start, end - start);
            bool flame = part.EndsWith("烛火") || part == "烛丛火" || part == "吊灯火" ||
                         part == "灯火" || part == "灯龛火焰" || part == "提灯火" ||
                         part == "油灯火" || part == "结算灯火" || part == "立烛台火";
            bool candle = part == "桌烛" || part == "壁烛" || part == "棺烛" || part == "祭台烛" ||
                          part == "钟烛" || part == "岛烛" || part == "浮烛" || part == "灯龛蜡烛" ||
                          part == "灯蜡" || part == "立烛台蜡" || part == "吊灯蜡" || part == "烛丛蜡";
            if (!flame && !candle && part != "吊灯" && part != "立烛台" && part != "壁烛托" &&
                part != "灯龛铜灯" && part != "铜件石匣") continue;
            var parent = r.transform.parent;
            if (!parent || !r.TryGetComponent<MeshFilter>(out var filter) || !filter.sharedMesh) continue;
            if (!groups.TryGetValue(parent, out var b))
            {
                string id = parent.name;
                if (id.Length < 3 || id[0] != 'R' || id.Contains("仪轨牌") ||
                    !int.TryParse(id.Substring(1, 2), out int room) || room < 1 || room > 15) continue;
                groups.Add(parent, b = new Batch(room - 1));
            }

            var mesh = filter.sharedMesh;
            var local = parent.worldToLocalMatrix * r.localToWorldMatrix;
            // 大吊灯的链条已有数千个面，整件只需包围盒。FBX 导出已烘焙房间坐标。
            if (part == "吊灯" || part == "灯龛铜灯")
            {
                var box = mesh.bounds;
                var center = local.MultiplyPoint3x4(box.center);
                var ext = local.MultiplyVector(box.extents);
                if (part == "吊灯") b.Chandelier(center - Up * (ext.y - .16f), ext.x - .08f);
                else b.Lantern(center - Up * ext.y, ext.y * 2 / .54f);
                continue;
            }
            if (!mesh.isReadable || (flame && !glow)) continue;
            var pieces = islands.Split(mesh, local);
            if (flame && mesh.subMeshCount == 1)
            {
                // The imported asset can be instanced. Leave its original UVs intact.
                var copy = islands.CandleUV(mesh, local);
                filter.sharedMesh = copy;
                flames.Add((filter, mesh, copy));
            }
            if (part == "立烛台") b.Stand(pieces);
            else if (part == "壁烛托") b.Sconce(pieces);
            else foreach (var box in pieces)
            {
                if (flame) b.Halo(box);
                else if (candle) b.Candle(box, part);
                else if (box.size.y > .035f && box.size.y < .045f && box.size.x > .19f)
                    b.CryptCup(box.center + Up * box.extents.y);
            }
        }
        foreach (var pair in groups)
        {
            int i = pair.Value.room;
            Material trim = i >= 12 ? bronze : gold;
            pair.Value.Bake(this, pair.Key, trim ? trim : brass, iron, wax);
        }
    }

    public void Sync(int room, bool night, bool back, int dirt, int quality)
    {
        int mask = !temple || temple.showAll || room < 0 || room >= visible.Length ? -1 : visible[room];
        foreach (var p in parts)
            if (p.renderer) p.renderer.enabled = (mask & (1 << p.room)) != 0 &&
                (!p.halo || quality > 0 || p.room == room);
    }

    // 状态由共用的 _Y* 全局值驱动。火苗本体已有动态，近晕不再叠一层闪动。
    public void Tick(float time) { }

    public void Dispose()
    {
        foreach (var p in parts)
        {
            if (p.renderer) Object.Destroy(p.renderer.gameObject);
            if (p.mesh) Object.Destroy(p.mesh);
        }
        parts.Clear();
        foreach (var item in flames)
        {
            if (item.filter && item.filter.sharedMesh == item.copy) item.filter.sharedMesh = item.original;
            if (item.copy) Object.Destroy(item.copy);
        }
        flames.Clear();
        if (glow) Object.Destroy(glow);
    }

    // FBX 硬边会复制顶点。先按完全相同的位置合并索引，再分离每根蜡柱、烛泪底池和火焰。
    sealed class Islands
    {
        readonly List<Vector3> vertices = new();
        readonly List<int> triangles = new();
        readonly Dictionary<Vector3, int> welded = new();
        readonly List<Bounds> boxes = new();
        int[] links = new int[0];

        int Root(int i)
        {
            while (links[i] != i) i = links[i] = links[links[i]];
            return i;
        }

        public List<Bounds> Split(Mesh mesh, Matrix4x4 local)
        {
            boxes.Clear();
            welded.Clear();
            mesh.GetVertices(vertices);
            if (vertices.Count > links.Length) links = new int[vertices.Count];
            for (int i = 0; i < vertices.Count; i++)
            {
                if (!welded.TryGetValue(vertices[i], out int j)) welded.Add(vertices[i], j = i);
                links[i] = j;
            }
            mesh.GetTriangles(triangles, 0);
            for (int i = 0; i < triangles.Count; i += 3)
            {
                int a = Root(triangles[i]);
                links[Root(triangles[i + 1])] = a;
                links[Root(triangles[i + 2])] = a;
            }
            for (int i = 0; i < vertices.Count; i++) links[i] = Root(i);
            for (int i = 0; i < vertices.Count; i++)
                if (links[i] == i)
                {
                    links[i] = ~boxes.Count;
                    boxes.Add(new Bounds(local.MultiplyPoint3x4(vertices[i]), Vector3.zero));
                }
            for (int i = 0; i < vertices.Count; i++)
            {
                if (links[i] < 0) continue;
                int index = ~links[links[i]];
                var box = boxes[index];
                box.Encapsulate(local.MultiplyPoint3x4(vertices[i]));
                boxes[index] = box;
            }
            return boxes;
        }

        // Height and phase are per connected flame. Hard normal seams receive
        // exactly the same displacement. A non-flame never gets this tag.
        public Mesh CandleUV(Mesh original, Matrix4x4 local)
        {
            var copy = Object.Instantiate(original);
            copy.name = original.name + "_FlameProfile";
            var profile = new List<Vector4>(vertices.Count);
            for (int i = 0; i < vertices.Count; i++)
            {
                int linked = links[i];
                var box = boxes[linked < 0 ? ~linked : ~links[linked]];
                float h = box.size.y;
                var p = local.MultiplyPoint3x4(vertices[i]);
                float t = Mathf.InverseLerp(box.min.y, box.max.y, p.y);
                float phase = Mathf.Repeat(Vector3.Dot(box.center, new Vector3(3.79f, 11.55f, 5.32f)), Tau);
                profile.Add(h < .043f || h > .54f ? Vector4.zero : new Vector4(t, 0f, phase+8f, h));
            }
            copy.SetUVs(0, profile);
            var bounds = copy.bounds;
            bounds.Expand(.082f);
            copy.bounds = bounds;
            return copy;
        }
    }

    sealed class Batch
    {
        public readonly int room;
        readonly List<Vector3> v = new(), centers = new();
        readonly List<Vector4> uv = new();
        readonly List<int> quads = new();
        readonly List<int>[] faces = { new(), new(), new() };
        public Batch(int i) { room = i; }

        public void Bake(SacredFixtures owner, Transform parent, Material trim, Material iron, Material wax)
        {
            void Attach(Mesh mesh, Material[] materials, bool halo)
            {
                mesh.UploadMeshData(true);
                var go = new GameObject(mesh.name);
                go.transform.SetParent(parent, false);
                go.layer = halo ? HolyAir.Layer : parent.gameObject.layer;
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var r = go.AddComponent<MeshRenderer>();
                r.sharedMaterials = materials;
                r.shadowCastingMode = ShadowCastingMode.Off;
                r.lightProbeUsage = LightProbeUsage.Off;
                r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                owner.parts.Add((room, r, mesh, halo));
            }

            var materials = new List<Material>(3);
            Material[] palette = { trim, iron, wax };
            for (int i = 0; i < 3; i++)
                if (faces[i].Count > 0 && palette[i]) materials.Add(palette[i]);
            if (materials.Count > 0)
            {
                var mesh = new Mesh { name = "灯饰细工" };
                if (v.Count > 65535) mesh.indexFormat = IndexFormat.UInt32;
                mesh.SetVertices(v);
                mesh.subMeshCount = materials.Count;
                for (int i = 0, slot = 0; i < 3; i++)
                    if (faces[i].Count > 0 && palette[i]) mesh.SetTriangles(faces[i], slot++, false);
                mesh.RecalculateBounds();
                mesh.RecalculateNormals();
                Attach(mesh, materials.ToArray(), false);
            }
            if (centers.Count == 0) return;
            var glow = new Mesh { name = "烛焰近晕" };
            glow.SetVertices(centers);
            glow.SetUVs(0, uv);
            glow.SetTriangles(quads, 0);
            var bounds = glow.bounds;
            bounds.Expand(1.90f);
            glow.bounds = bounds;
            Attach(glow, new[] { owner.glow }, true);
        }

        public void Halo(Bounds box)
        {
            float h = box.size.y;
            if (h < .043f || h > .54f) return;
            int j = centers.Count;
            for (int k = 0; k < 4; k++)
            {
                centers.Add(box.center - Up * (.14f * h));
                uv.Add(new Vector4((k & 1) * 2 - 1, (k & 2) - 1, h, box.extents.x));
            }
            Quad(quads, j, j + 1, j + 3, j + 2);
        }

        static void Quad(List<int> list, int a, int b, int c, int d)
        {
            list.Add(a); list.Add(b); list.Add(c);
            list.Add(a); list.Add(c); list.Add(d);
        }

        static Vector3 Radial(float a) => new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));

        void Join(int mat, int a, int b, int n)
        {
            for (int i = 0; i < n; i++)
            {
                int j = (i + 1) % n;
                Quad(faces[mat], a + i, b + i, b + j, a + j);
            }
        }

        void Cap(int mat, int sides, bool upper)
        {
            int j = v.Count - sides;
            for (int i = 1; i + 1 < sides; i++)
            {
                faces[mat].Add(j);
                faces[mat].Add(j + (upper ? i + 1 : i));
                faces[mat].Add(j + (upper ? i : i + 1));
            }
        }

        // 从下往上车削，半径变化处留一道窄斜面承接掠射光。
        void Row(Vector3 center, float radius, int sides, int mat = -1)
        {
            int j = v.Count;
            for (int i = 0; i < sides; i++) v.Add(center + Radial(Tau * i / sides) * radius);
            if (mat >= 0) Join(mat, j - sides, j, sides);
        }

        void Bead(Vector3 p, float r, float width, int n = 12)
        {
            Row(p - Up * width, r - width, n);
            Row(p, r + width * .65f, n, Metal);
            Row(p + Up * width, r - width, n, Metal);
        }

        // 椭圆链环，长轴竖直，相邻两节的环面正交。
        void Link(Vector3 c, Vector3 dir, float k)
        {
            int start = v.Count;
            Vector3 normal = Vector3.Cross(Up, dir);
            for (int i = 0; i < 10; i++)
            {
                float a = Tau * i / 10;
                float x = Mathf.Sin(a), y = Mathf.Cos(a);
                var p = c + k * (.017f * x * dir + .030f * y * Up);
                var edge = (.030f * x * dir + .017f * y * Up).normalized * (.0045f * k);
                v.Add(p + edge); v.Add(p + normal * (.0045f * k));
                v.Add(p - edge); v.Add(p - normal * (.0045f * k));
                if (i > 0) Join(Iron, v.Count - 8, v.Count - 4, 4);
            }
            Join(Iron, v.Count - 4, start, 4);
        }

        void Pendant(Vector3 anchor, Vector3 dir, float k)
        {
            Link(anchor - Up * (.022f * k), dir, k);
            Link(anchor - Up * (.073f * k), Vector3.Cross(Up, dir), k);
            var p = anchor - Up * (.098f * k);
            Row(p - Up * (.104f * k), .001f * k, 6);
            Cap(Metal, 6, false);
            Row(p - Up * (.043f * k), .025f * k, 6, Metal);
            Row(p - Up * (.030f * k), .026f * k, 6, Metal);
            Row(p - Up * (.014f * k), .012f * k, 6, Metal);
            Row(p, .010f * k, 6, Metal);
            Cap(Metal, 6, true);
        }

        public void Chandelier(Vector3 hub, float radius)
        {
            if (radius < .5f || radius > 2.7f) return;
            int n = radius > 2 ? 20 : radius > 1 ? 12 : 8;
            // 错开原有尖饰，短链铆进轮圈下沿。大殿中排比侧廊稍长。
            float k = room == 5 && radius > .7f ? 1.23f : .88f;
            for (int i = 0; i < n; i += 2)
            {
                var dir = Radial((i + .5f) * Tau / n);
                Pendant(hub + radius * dir - Up * .03f, dir, k);
            }
            Bead(hub + Up * 1.50f, .09f, .012f, 14);
            Bead(hub + Up * 1.46f, .08f, .008f, 14);
        }

        public void Stand(List<Bounds> pieces)
        {
            foreach (var tube in pieces)
            {
                if (tube.size.y < 1 || tube.size.x > .29f) continue;
                var p = tube.center + Up * tube.extents.y;
                Bead(p - Up * .028f, .024f, .008f);
                float h = tube.size.y + .16f;
                Bead(p - Up * (.54f * h), .055f, .008f, 16);
                Bead(p - Up * (.17f * h), .055f, .008f, 16);
                foreach (var cup in pieces)
                {
                    if (Mathf.Abs(cup.size.y - .05f) > .004f || cup.size.x < .09f || cup.size.x > .14f) continue;
                    var top = cup.center + Up * cup.extents.y;
                    Bead(top - Up * .005f, top.y > p.y + .02f ? .064f : .054f, .005f);
                    Vector3 arm = top - p;
                    arm.y = 0;
                    if (arm.magnitude < .24f || arm.magnitude > .30f) continue;
                    // 悬在两根斜撑之间，避开原来承托烛杯的弯臂。
                    Vector3 dir = Quaternion.AngleAxis(34, Up) * arm.normalized;
                    Pendant(p + .27f * dir - .10f * Up, dir, .62f);
                }
                break;
            }
        }

        public void Sconce(List<Bounds> pieces)
        {
            Bounds plate = default, cup = default;
            foreach (var box in pieces)
            {
                if (box.size.y > .32f) plate = box;
                if (box.size.x > .15f && box.size.z > .15f && box.size.y < .06f) cup = box;
            }
            var dir = cup.center - plate.center;
            dir.y = 0;
            if (Mathf.Abs(dir.magnitude - .245f) > .004f) return;
            dir.Normalize();
            Bead(cup.center + Up * .019f, .083f, .006f, 14);
            for (int s = -1; s <= 1; s += 2)
            {
                var p = plate.center + dir * .015f + Up * (.126f * s);
                Bead(p, .012f, .011f, 8);
            }
            // 墙板和弯臂之间的锻铁卷耳。
            Link(plate.center + .038f * dir - .030f * Up, dir, 1.45f);
        }

        public void Lantern(Vector3 foot, float k)
        {
            if (k < .9f || k > 2.2f) return;
            Bead(foot + .147f * k * Up, .095f * k, .006f * k, 18);
            Bead(foot + .344f * k * Up, .105f * k, .007f * k, 18);
            Bead(foot + .413f * k * Up, .035f * k, .006f * k, 18);
        }

        public void CryptCup(Vector3 top)
        {
            Bead(top - Up * .008f, .107f, .006f, 14);
            Bead(top - Up * .019f, .103f, .0055f, 14);
        }

        public void Candle(Bounds box, string part)
        {
            float h = box.size.y;
            if (h < .04f || h > .52f) return; // 排除烛丛底部摊开的蜡池
            bool small = part == "桌烛" && room == 3;
            bool turned = small || part == "吊灯蜡" || part == "立烛台蜡";
            float r = Mathf.Max(box.extents.x, box.extents.z) / (turned ? 1.05f : 1.25f);
            if (r < .012f || r > .044f) return;
            Vector3 top = box.center + Up * box.extents.y;
            float a = top.x * 31.17f + top.z * 7.21f;
            float scale = small ? .62f : 1;
            var tip = top + Up * (turned ? .013f * scale : .010f);
            Row(top - Up * (turned ? .006f * scale : .016f), .0024f * scale, 5);
            Row(tip, .0021f * scale, 5, Iron);
            Row(tip + .003f * Radial(a) + .003f * Up, .0005f, 5, Iron);
            Cap(Iron, 5, true);

            if (part == "桌烛" && room == 0)
            {
                // 寝殿桌面 +.76，原蜡柱 +.78，接蜡盘正好嵌在两者之间。
                var basePoint = top - Up * h;
                Row(basePoint - Up * .021f, .034f, 16);
                Row(basePoint - Up * .016f, .037f, 16, Metal);
                Row(basePoint - Up * .012f, .031f, 16, Metal);
                Row(basePoint - Up * .005f, .047f, 16, Metal);
                Row(basePoint + Up * .006f, .049f, 16, Metal);
                Row(basePoint + Up * .007f, .045f, 16, Metal);
                Row(basePoint + Up * .001f, .039f, 16, Metal);
                Row(basePoint + Up * .001f, .024f, 16, Metal);
            }
            if (part == "吊灯蜡") return;
            float length = Mathf.Clamp(h * (.32f + .14f * Mathf.Sin(a)), .019f, .103f);
            Drip(top, Radial(a), r, length);
            if (h > .12f && !small)
                Drip(top, Radial(a + 2.24f), r, Mathf.Min(.047f, h * .21f));
        }

        void Drip(Vector3 top, Vector3 dir, float r, float length)
        {
            // 末端浑圆，背面埋入八边或十二边蜡柱，表面沿柱向下收窄。
            float w = Mathf.Min(.0063f, r * .19f);
            var p = top + dir * (r * .977f);
            Row(p - Up * length - dir * (.13f * r), w * .22f, 5);
            Row(p - Up * (length - w), w, 5, Wax);
            Row(p - Up * (length * .54f), w * .63f, 5, Wax);
            Row(p - Up * .005f - dir * (.05f * r), w * 1.18f, 5, Wax);
            Row(top + dir * (.69f * r) - Up * .002f, w * .56f, 5, Wax);
        }
    }
}
