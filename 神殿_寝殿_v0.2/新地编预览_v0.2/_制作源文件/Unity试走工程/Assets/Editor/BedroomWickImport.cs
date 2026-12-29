using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// EnvAssembler reuses the imported mesh with Read/Write off. Supply the same
// Stone vertex contract as SacredFixtures.CandleUV before the CPU copy is lost.
sealed class BedroomWickImport : AssetPostprocessor
{
    const string Model = "Assets/Environment/Models/Env09.fbx";
    const string Manifest = "Assets/Environment/Models/Env09.json";
    const string Target = "R01_C_TwinFlames";

#pragma warning disable 0649 // JsonUtility
    [Serializable] sealed class Layer { public string module, sha256; public Entry[] objects; }
    [Serializable] sealed class Entry
    {
        public string name, node, source, room, state;
        public int lod, tri;
        public string[] mats;
        public float[] position, rotation, scale, center, size;
        public string Key => source ?? node;
    }
#pragma warning restore 0649

    static void Require(bool ok, string reason)
    {
        if (!ok) throw new InvalidDataException("R01_WICK_FAIL " + Target + " " + reason);
    }

    void OnPostprocessModel(GameObject root)
    {
        if (assetPath != Model) return;
        try
        {
            context.DependsOnSourceAsset(Manifest);
            var layer = JsonUtility.FromJson<Layer>(File.ReadAllText(Manifest));
            Require(layer?.module == "09" && layer.objects != null, "missing layer 09");
            using (var file = File.OpenRead(assetPath))
            using (var digest = System.Security.Cryptography.SHA256.Create())
            {
                var hash = BitConverter.ToString(digest.ComputeHash(file)).Replace("-", "");
                Require(string.Equals(hash, layer.sha256, StringComparison.OrdinalIgnoreCase),
                        "FBX and manifest hash mismatch");
            }
            var q = layer.objects.Single(e => e.name == Target);
            Require(q.room == "R01" && q.state == "C" && q.lod == 0 &&
                    q.mats?.Length == 1 && q.mats[0] == "Flame" &&
                    !string.IsNullOrEmpty(q.Key) && layer.objects.Count(e => e.Key == q.Key) == 1,
                    "unexpected material, state or shared source");

            var filters = root.GetComponentsInChildren<MeshFilter>(true);
            var mf = filters.Single(f => f.name == q.Key);
            var mesh = mf.sharedMesh;
            Require(mesh != null && filters.Count(f => f.sharedMesh == mesh) == 1 &&
                    !root.GetComponentsInChildren<SkinnedMeshRenderer>(true).Any(r => r.sharedMesh == mesh),
                    "missing or instanced geometry");
            Require(mesh.subMeshCount == 1 && mesh.GetTopology(0) == MeshTopology.Triangles &&
                    mesh.GetIndexCount(0) == 3 * q.tri && q.tri > 0, "manifest topology mismatch");

            // Match EnvAssembler: an explicit instance transform replaces the
            // FBX node transform, including its scale. Never apply both.
            Matrix4x4 world;
            if (q.rotation?.Length == 4)
            {
                var r = q.rotation;
                world = Matrix4x4.TRS(V(q.position), new Quaternion(r[0], r[1], r[2], r[3]), V(q.scale));
            }
            else
            {
                var t = mf.transform;
                world = Matrix4x4.TRS(t.position, t.rotation, t.lossyScale);
            }
            Require((world.MultiplyPoint3x4(mesh.bounds.center) - V(q.center)).magnitude < .018f,
                    "manifest center mismatch");
            Apply(mesh, world, V(q.size).y, q.Key);
        }
        catch (Exception error)
        {
            context.LogImportError("R01_WICK_FAIL " + Model + " " + error.Message);
            throw;
        }
    }

    static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);

    static void Apply(Mesh mesh, Matrix4x4 world, float expectedSpan, string key)
    {
        var points = mesh.vertices;
        var parent = new int[points.Length];
        var seams = new Dictionary<Vector3, int>();
        int Find(int i)
        {
            while (parent[i] != i) { parent[i] = parent[parent[i]]; i = parent[i]; }
            return i;
        }
        // Link coincident corner copies split by normals or UV seams without
        // welding the actual mesh or assuming any particular vertex order.
        for (int i = 0; i < points.Length; i++)
        {
            var local = points[i];
            if (!seams.TryGetValue(local, out int first)) seams.Add(local, first = i);
            parent[i] = first;
            points[i] = world.MultiplyPoint3x4(local);
        }
        var indices = mesh.triangles;
        for (int i = 0; i < indices.Length; i += 3)
        {
            int a = Find(indices[i]);
            parent[Find(indices[i + 1])] = a;
            parent[Find(indices[i + 2])] = a;
        }
        var boxes = new Dictionary<int, Bounds>();
        for (int i = 0; i < points.Length; i++)
        {
            int id = Find(i);
            if (!boxes.TryGetValue(id, out var box)) box = new Bounds(points[i], Vector3.zero);
            box.Encapsulate(points[i]);
            boxes[id] = box;
        }
        Require(boxes.Count == 2, $"expected two flame islands, got {boxes.Count}");
        var pair = boxes.Values.OrderBy(b => b.center.y).ToArray();
        Require(Mathf.Abs(pair.Max(b => b.max.y) - pair.Min(b => b.min.y) - expectedSpan) < .001f,
                "world height mismatch");
        float Phase(Bounds b) => 8f + Mathf.Repeat(Vector3.Dot(b.center,
            new Vector3(3.79f, 11.55f, 5.32f)), 2f * Mathf.PI);
        Require(Mathf.Abs(Phase(pair[0]) - Phase(pair[1])) > .001f, "coincident phases");
        var uv = new List<Vector4>(points.Length);
        for (int i = 0; i < points.Length; i++)
        {
            var b = boxes[Find(i)];
            float h = b.size.y;
            Require(h >= .043f && h <= .54f, "flame outside Stone height range");
            uv.Add(new Vector4(Mathf.InverseLerp(b.min.y, b.max.y, points[i].y), 0f, Phase(b), h));
        }
        int before = mesh.HasVertexAttribute(VertexAttribute.TexCoord0)
            ? mesh.GetVertexAttributeDimension(VertexAttribute.TexCoord0) : 0;
        mesh.SetUVs(0, uv);
        var check = new List<Vector4>();
        mesh.GetUVs(0, check);
        Require(mesh.GetVertexAttributeDimension(VertexAttribute.TexCoord0) == 4 &&
                uv.SequenceEqual(check), "TEXCOORD0 readback mismatch");
        Debug.Log(FormattableString.Invariant($"R01_WICK_PASS {Target} source={key} vertices={points.Length} uv={before}->4 heights={pair[0].size.y:F6},{pair[1].size.y:F6} phases={Phase(pair[0]):F6},{Phase(pair[1]):F6}"));
    }
}
