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
    static Mesh Piece(Vector3[] v,Vector3[] n,List<int> triangles,Vector3Int key)
    {
        var points=new List<Vector3>();
        var normals=new List<Vector3>();
        var local=new Dictionary<int,int>();
        int[] indices=triangles.ToArray();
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
        var piece=new Mesh { name="Shadow cell "+key,
            indexFormat=points.Count>65534 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
        piece.SetVertices(points);piece.SetNormals(normals);
        piece.SetTriangles(indices,0,true);
        piece.UploadMeshData(true);
        return piece;
    }

    // All opaque Palace finishes share Stone's untextured, double-sided
    // ShadowCaster pass. Keep identical vertices/normals/indices, batching
    // across finish boundaries and giving Unity smaller cull bounds.
    public static Mesh[] Split(Mesh mesh,Vector3[] v,Vector3[] n)
    {
        var t=mesh.triangles;
        var cells=new Dictionary<Vector3Int,List<int>>();
        var b=mesh.bounds;
        float width=b.size.magnitude>10f?3.2f:1.35f;
        Vector3 stride=t.Length<120000?Vector3.zero:new Vector3(
            Mathf.Ceil(b.size.x/width)/Mathf.Max(.01f,b.size.x),
            Mathf.Ceil(b.size.y/width)/Mathf.Max(.01f,b.size.y),
            Mathf.Ceil(b.size.z/width)/Mathf.Max(.01f,b.size.z));
        var start=b.min-Vector3.one*.0001f;
        stride*=.9996f;
        for(int i=0;i<t.Length;i+=3){
            Vector3 centroid=(v[t[i]]+v[t[i+1]]+v[t[i+2]])/3f;
            var key=Vector3Int.FloorToInt(Vector3.Scale(centroid-start,stride));
            if(!cells.TryGetValue(key,out var group))cells.Add(key,group=new List<int>());
            group.Add(t[i]);group.Add(t[i+1]);group.Add(t[i+2]);
        }
        var pieces=new List<Mesh>();
        int submitted=0;
        foreach(var cell in cells){
            var part=Piece(v,n,cell.Value,cell.Key);
            submitted+=(int)part.GetIndexCount(0);
            pieces.Add(part);
        }
        if(submitted!=t.Length)throw new InvalidOperationException("Incomplete Palace shadow mesh");
        return pieces.ToArray();
    }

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
                var piece=Piece(v,n,cell.Value,cell.Key);
                after+=cell.Value.Count;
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
