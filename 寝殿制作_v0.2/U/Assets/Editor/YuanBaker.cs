using System.IO;
using UnityEditor;
using UnityEngine;

// Retain the material grain generator and existing data used by the other
// rooms. R01 lightmaps and probes are authored in PalaceLightBake.
public static class YuanBaker
{
    const string Root="Assets/Resources/";
    const string Grain=Root+"LimeWash.asset";
    public static void Prepare()
    {
        Directory.CreateDirectory(Root);
        AssetDatabase.Refresh();
        if(!AssetDatabase.LoadAssetAtPath<Texture2D>(Grain)) MakeGrain();
        foreach(var key in new[]{"FootTraffic","VaultRadiance"})
            if(!AssetDatabase.LoadAssetAtPath<Texture3D>(Root+key+".asset"))
                throw new FileNotFoundException("Restore the original non-R01 resource "+key);
        PalaceLightBake.Validate();
    }
    static void Save(Texture tex,string path) {
        var prev=AssetDatabase.LoadAssetAtPath<Texture>(path);
        if(prev){EditorUtility.CopySerialized(tex,prev);EditorUtility.SetDirty(prev);}
        else AssetDatabase.CreateAsset(tex,path);
        AssetDatabase.SaveAssets();
    }
    static void MakeGrain()
    {
        // Periodic multi-frequency field for plaster, grit, fibres and oxidisation.
        const int w=1024;
        var data=new Color32[w*w];
        var rng=new System.Random(271828);
        float[] Grid(int n) {var m=new float[n*n];for(int a=0;a<m.Length;a++)m[a]=(float)rng.NextDouble();return m;}
        var l=Grid(10);var m=Grid(42);var h=Grid(150);
        byte Noise(float[] v,int c,int x,int y) {
            float u=x*(c/(float)w),t=y*(c/(float)w);
            int i=(int)u,j=(int)t,n=(i+1)%c,k=(j+1)%c;
            u-=i;t-=j;u=u*u*(3-2*u);t=t*t*(3-2*t);
            return (byte)(255*((v[j*c+i]*(1-u)+v[j*c+n]*u)*(1-t)+(v[k*c+i]*(1-u)+v[k*c+n]*u)*t));
        }
        for(int y=0;y<w;y++)for(int x=0;x<w;x++)data[y*w+x]=new Color32(Noise(l,10,x,y),Noise(m,42,x,y),Noise(h,150,x,y),(byte)rng.Next(256));
        var texture=new Texture2D(w,w,TextureFormat.RGBA32,true,true){wrapMode=TextureWrapMode.Repeat,filterMode=FilterMode.Trilinear,name="LimeWash",anisoLevel=4};
        texture.SetPixels32(data);texture.Apply(true,true);Save(texture,Grain);
    }
}
