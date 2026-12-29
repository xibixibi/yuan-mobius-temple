using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

// The retained stone floor is a single 24 x 39 metre FBX. A cubemap face
// covering one candle used to resubmit the entire floor. Preserve every
// original triangle and normal, only grouping the shadow draw by position.
sealed class PointShadowCells : IDisposable
{
    readonly List<(MeshRenderer parent, MeshRenderer part, Mesh mesh)> chunks = new();
    readonly List<MeshRenderer> owners = new();
    public PointShadowCells(TempleLoop world)
    {
        if (Array.IndexOf(Environment.GetCommandLineArgs(), "-wholeShadows") >= 0) return;
        int count=0;
        foreach (var r in world.temple.GetComponentsInChildren<MeshRenderer>(true))
        {
            if (!r.name.StartsWith("圣堂_",StringComparison.Ordinal)) continue;
            if (r.shadowCastingMode != ShadowCastingMode.On || r.GetComponentInParent<LODGroup>()) continue;
            var filter=r.GetComponent<MeshFilter>();
            var mesh=filter ? filter.sharedMesh : null;
            if (!mesh || !mesh.isReadable || mesh.subMeshCount!=1 || mesh.GetIndexCount(0)<60000) continue;
            if (r.bounds.size.sqrMagnitude<144 || !r.sharedMaterial || r.sharedMaterial.shader.name!="Yuan/Stone") continue;
            var v=mesh.vertices;
            var n=mesh.normals;
            if (v.Length!=n.Length || mesh.GetTopology(0)!=MeshTopology.Triangles) continue;
            var t=mesh.triangles;
            var cells = new Dictionary<Vector3Int,List<int>>();
            var mx=r.localToWorldMatrix;
            for(int i=0;i<t.Length;i+=3)
            {
                var center=mx.MultiplyPoint3x4((v[t[i]]+v[t[i+1]]+v[t[i+2]])*(1f/3f));
                var key=Vector3Int.FloorToInt(center*.2222222f);
                if(!cells.TryGetValue(key,out var list))
                    cells.Add(key,list=new List<int>());
                list.Add(t[i]);list.Add(t[i+1]);list.Add(t[i+2]);
            }
            if(cells.Count<3)continue;
            int after=0;
            foreach (var cell in cells)
            {
                var points=new List<Vector3>();
                var normals=new List<Vector3>();
                var local=new Dictionary<int,int>();
                int[] indices=cell.Value.ToArray();
                for(int j=0;j<indices.Length;j++)
                {
                    int k=indices[j];
                    if(!local.TryGetValue(k,out int slot))
                    {
                        slot=points.Count;
                        local.Add(k,slot);
                        points.Add(v[k]);normals.Add(n[k]);
                    }
                    indices[j]=slot;
                }
                var piece=new Mesh { name="Shadow cell "+cell.Key,
                    indexFormat=points.Count>65534 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                piece.SetVertices(points);piece.SetNormals(normals);
                piece.SetTriangles(indices,0,true);
                piece.UploadMeshData(true);
                after+=indices.Length;
                var go = new GameObject("承影区域 "+cell.Key) { layer=r.gameObject.layer };
                go.transform.SetParent(r.transform,false);
                go.AddComponent<MeshFilter>().sharedMesh=piece;
                var part=go.AddComponent<MeshRenderer>();
                part.sharedMaterial=r.sharedMaterial;
                part.renderingLayerMask=r.renderingLayerMask;
                part.shadowCastingMode=ShadowCastingMode.ShadowsOnly;
                part.receiveShadows=false;
                part.lightProbeUsage=LightProbeUsage.Off;
                part.reflectionProbeUsage=ReflectionProbeUsage.Off;
                part.motionVectorGenerationMode=MotionVectorGenerationMode.ForceNoMotion;
                chunks.Add((r,part,piece));
            }
            if(after!=t.Length)throw new InvalidOperationException("分区阴影索引数量不符");
            owners.Add(r);
            r.shadowCastingMode=ShadowCastingMode.Off;
            count+=after/3;
        }
        Debug.Log($"ENV SHADOW whole={owners.Count} cells={chunks.Count} triangles={count}");
    }

    public void Sync()
    {
        foreach(var p in chunks)
        {
            bool hide=!p.parent.enabled || p.parent.forceRenderingOff;
            if(p.part.forceRenderingOff!=hide)p.part.forceRenderingOff=hide;
        }
    }
    public void Dispose()
    {
        foreach(var owner in owners)
            if(owner)owner.shadowCastingMode=ShadowCastingMode.On;
        foreach(var p in chunks)
        {
            if(p.part)UnityEngine.Object.Destroy(p.part.gameObject);
            if(p.mesh)UnityEngine.Object.Destroy(p.mesh);
        }
        chunks.Clear();
        owners.Clear();
    }
}
