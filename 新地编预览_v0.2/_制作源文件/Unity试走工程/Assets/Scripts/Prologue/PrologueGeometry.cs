using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

public sealed partial class PrologueStill
{
    readonly List<Vector3> positions = new List<Vector3>(98000);
    readonly List<Vector2> uv = new List<Vector2>(98000);
    readonly Dictionary<Material,List<int>> triangles = new Dictionary<Material,List<int>>();
    struct Yarn
    {
        public int first, last;
        public Vector3 normal;
    }
    readonly List<Yarn> pile=new List<Yarn>();
    readonly List<Vector3> normals=new List<Vector3>();

    void Add(Vector3 p, float u, float v) { positions.Add(p); uv.Add(new Vector2(u,v)); }
    List<int> Surface(Material mat)
    {
        if (!triangles.TryGetValue(mat, out var indices)) triangles.Add(mat,indices=new List<int>());
        return indices;
    }
    // 两层各自复制首点以展开连续的纹理坐标。
    void Strip(Material mat, int sides)
    {
        int width = sides+1;
        int a = positions.Count-width*2;
        var ix = Surface(mat);
        for (int i=0; i<sides; i++,a++)
        {
            ix.Add(a); ix.Add(a+width); ix.Add(a+width+1);
            ix.Add(a); ix.Add(a+width+1); ix.Add(a+1);
        }
    }

    Transform Flush(string name)
    {
        var m = Keep(new Mesh { name = name, indexFormat = positions.Count>=65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 });
        m.SetVertices(positions);
        m.SetUVs(0,uv);
        m.subMeshCount = triangles.Count;
        Material[] mats = new Material[triangles.Count];
        int i=0;
        foreach (var pair in triangles)
        {
            m.SetTriangles(pair.Value,i,false);
            mats[i++]=pair.Key;
        }
        m.RecalculateNormals();
        if(pile.Count>0)
        {
            // 毛线由多股短纤维构成，按织面修正光照法线，减少针脚背光时的硬边。
            m.GetNormals(normals);
            foreach(var strand in pile)
                for(int p=strand.first;p<strand.last;++p)
                    normals[p]=(normals[p]+strand.normal*.69f).normalized;
            m.SetNormals(normals);
            pile.Clear();
            normals.Clear();
        }
        m.RecalculateBounds();
        var o = Child(name);
        o.gameObject.AddComponent<MeshFilter>().sharedMesh=m;
        var renderer=o.gameObject.AddComponent<MeshRenderer>();
        renderer.sharedMaterials=mats;
        renderer.shadowCastingMode=ShadowCastingMode.Off;
        m.UploadMeshData(true);
        positions.Clear();
        uv.Clear();
        triangles.Clear();
        return o;
    }

    void Lathe(Material mat, Vector3 center, float[] profile, float stretch=1, int n=64)
    {
        for (int j=0; j<profile.Length; j+=2)
        {
            for (int i=0; i<=n; i++)
            {
                float f=(float)i/n, a=f*Tau;
                Add(center+V(profile[j]*Mathf.Cos(a),profile[j+1],profile[j]*stretch*Mathf.Sin(a)), f*4, profile[j+1]+profile[j]);
            }
            if (j>0) Strip(mat,n);
        }
    }

    void Bead(Material mat, Vector3 center, Vector3 size, int sides=10)
    {
        int rings=sides/2;
        for (int j=0; j<=rings; j++)
        {
            float t=(float)j/rings;
            float p=Mathf.PI*(t-.5f), c=Mathf.Cos(p);
            for(int i=0;i<=sides;i++)
            {
                float u=(float)i/sides, a=u*Tau;
                Add(center+V(size.x*c*Mathf.Cos(a),size.y*Mathf.Sin(p),size.z*c*Mathf.Sin(a)),u,t);
            }
            if (j>0) Strip(mat,sides);
        }
    }

    // 按路径平移截面，避免弯到垂直方向时织线突然扭转。
    void Thread(Material mat, Vector3[] path, float radius, int sides = 6, float tip = 1,Vector3 felt=default)
    {
        int first=positions.Count;
        Vector3 cross = Vector3.zero;
        for(int i=0;i<path.Length;++i)
        {
            Vector3 tangent=(path[Mathf.Min(path.Length-1,i+1)] - path[Mathf.Max(0,i-1)]).normalized;
            if (i == 0) cross = Mathf.Abs(tangent.y) < .88f ? U : X;
            Vector3 lateral = Vector3.Cross(cross,tangent).normalized;
            cross = Vector3.Cross(tangent,lateral);
            float r = i==path.Length-1 ? radius*tip : radius;
            for(int k=0;k<=sides;++k)
            {
                float f=(float)k/sides;
                float a=f*Tau;
                Add(path[i]+r*(cross*Mathf.Cos(a)+lateral*Mathf.Sin(a)),f,.21f*i);
            }
            if(i>0) Strip(mat,sides);
        }
        if(felt.sqrMagnitude>.05f) pile.Add(new Yarn{first=first,last=positions.Count,normal=felt});
    }

    void Hoop(Material mat, float x, float z, float y, float r)
    {
        var points = new Vector3[193];
        for (int i=0;i<points.Length;++i)
        {
            float a=i*Tau/(points.Length-1);
            points[i]=V(x*Mathf.Cos(a),y,z*Mathf.Sin(a));
        }
        Thread(mat,points,r,8);
    }

    Texture2D Map(string name,int width,int height,System.Func<float,float,Color32> color)
    {
        return Upload(name,width,height,Pixels(width,height,color));
    }

    static Color32[] Pixels(int width,int height,System.Func<float,float,Color32> color)
    {
        var rgba = new Color32[width*height];
        for(int y=0;y<height;y++)
            for (int x=0;x<width;x++)
                rgba[y*width+x]=color((x+.5f)/width,(y+.5f)/height);
        return rgba;
    }

    Texture2D Upload(string name,int width,int height,Color32[] rgba)
    {
        var result = Keep(new Texture2D(width,height,TextureFormat.RGBA32,true) {
            name = name, wrapMode = TextureWrapMode.Repeat, anisoLevel = 4, filterMode = FilterMode.Trilinear });
        result.SetPixels32(rgba);
        result.Apply(true,true);
        return result;
    }
    static Color32 Gray(float intensity)
    {
        byte b=(byte)Mathf.Clamp(intensity*255,0,255);
        return new Color32(b,b,b,255);
    }
}
