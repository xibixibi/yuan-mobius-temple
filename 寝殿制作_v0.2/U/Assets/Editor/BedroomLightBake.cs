// Retired. Kept as source for the archived build only.
#if YUAN_ARCHIVED_LIGHTING
using System;
using System.IO;
using System.Threading.Tasks;
using UnityEditor;
using UnityEngine;

// Extra probes for R01 only, sampled against the same solid meshes as YuanBaker.
// The four channels hold linear transport weights, not finished colours. Room,
// day, face and pollution may change without re-baking or recapturing a cubemap.
internal static partial class BedroomLightBake
{
    const int Width=112, Height=91, Stride=Width*Height, Count=Stride*Width;
    const float Cell=1f/7f;
    internal const string PathName="Assets/Resources/BedroomBounce.asset";
    static readonly Vector3 Min=new(-8,12.5f,-16.5f);
    static readonly int[] Neighbours={-1,1,-Width,Width,-Stride,Stride};
    static readonly Vector3[] Axes={Vector3.right,Vector3.up,Vector3.forward};
    static readonly Vector3[] Disc=Glass();
    static Vector3[] Glass()
    {
        var points=new Vector3[12];
        for(int i=0;i<6;i++) {
            float angle=(i+.287f)*2.3999632f;
            float r=Mathf.Sqrt((i+.5f)/6f)*1.014f;
            points[2*i]=new(r*Mathf.Cos(angle),24.788f,-8.5f+r*Mathf.Sin(angle));
            var point=points[2*i];
            point.x=-point.x;
            points[2*i+1]=point;
        }
        return points;
    }

    // Jacobi steps end at the actual mesh boundaries, so two probes only a
    // palm apart on the inside and outside of the cabinet cannot share energy.
    public static void Bake((Vector3 point,float range,float power)[] sources,string destination=PathName,Vector3[] accents=null)
    {
        var timer=System.Diagnostics.Stopwatch.StartNew();
        if(!Physics.queriesHitBackfaces||sources.Length!=4)
            throw new InvalidDataException("卧室传输需要双面遮蔽和四组实际灯芯");
        var channel=new Vector4[Count];
        var walls=new byte[Count];
        var surface=new bool[Count];
        var small=Vector3.one*Cell*.87f;
        int populated=0,receivers=0,lit=0;
        for(int z=1;z<Width-1;z++)
        for(int y=1;y<Height-1;y++)
        for(int x=1;x<Width-1;x++) {
            int id=x+y*Width+z*Stride;
            Vector3 p=Min+new Vector3(x+.5f,y+.5f,z+.5f)*Cell;
            float dz=p.z+8.5f;
            float r2=p.x*p.x+dz*dz;
            if(r2>58.5f || p.y>24.935f || (p.y<12.93f && r2>1.66f))continue;
            populated++;
            for(int ax=0;ax<3;ax++){
                if(!Physics.Raycast(p,Axes[ax],Cell,~0,QueryTriggerInteraction.Ignore))continue;
                walls[id]|=(byte)(2<<(2*ax));
                walls[id+Neighbours[2*ax+1]]|=(byte)(1<<(2*ax));
            }
            bool near=Physics.CheckBox(p,small,Quaternion.identity,~0,QueryTriggerInteraction.Ignore);
            // Stagger rays in the interior. All surface probes get the full
            // sample set, including soft shadows from the four flame clusters.
            if(!near && ((x^z^y)&1)>0)continue;
            surface[id]=near;
            if(near)receivers++;
            float fire=0;
            for(int light=0;light<sources.Length;light++){
                var f=sources[light];
                var delta=f.point-p;
                float d=delta.magnitude;
                if(d>=f.range || d<.04f)continue;
                int hits=0,taps=near?3:1;
                for(int t=0;t<taps;t++){
                    var d1=delta+Vector3.right*(t==0?0:t==1?.095f:-.095f)+Vector3.up*(t==0?.02f:-.045f);
                    if(!Physics.Raycast(p,d1,Mathf.Max(0,d1.magnitude-.095f),~0,QueryTriggerInteraction.Ignore))hits++;
                }
                float m=d/f.range;
                float taper=1-m*m*m*m;
                fire+=taper*taper*f.power*hits/(taps*(.81f+d*d));
            }
            if(fire>.01f)lit++;
            int sky=0;
            int samples=near?Disc.Length:3;
            for(int t=0;t<samples;t++) {
                var ray=Disc[near?t:((3*t+x+z*2)%Disc.Length)]-p;
                if(ray.y>0&&!Physics.Raycast(p,ray,Mathf.Max(.001f,ray.magnitude-.002f),~0,QueryTriggerInteraction.Ignore))sky++;
            }
            float height=Mathf.Max(.01f,24.79f-p.y);
            float wide=height/Mathf.Sqrt(r2+height*height);
            float visible=sky/(float)samples;
            float skylight=visible*wide/(1+.014f*(r2+height*height));
            // Accessibility is strictly local. Distances grow continuously
            // toward a contact, avoiding an ambient halo on adjacent walls.
            float clear=1;
            if(near){
                for(int a=0;a<3;a++)
                for(int sign=-1;sign<=1;sign+=2){
                    if(Physics.Raycast(p,Axes[a]*sign,out var result,.62f,~0,QueryTriggerInteraction.Ignore))
                        clear-=.204f*Mathf.Pow(1-result.distance/.62f,1.32f);
                }
            }
            channel[id]=new Vector4(fire/(1+.72f*fire),skylight,visible,Mathf.Clamp01(clear));
        }
        if(receivers<5000 || lit<800)
            throw new InvalidDataException($"R01 亚米级光路取样不足 samples={receivers} lit={lit}");
        var a0=channel;
        var buffer=new Vector4[Count];
        var a1=buffer;
        var a2=new Vector4[Count];
        for(int pass=0;pass<9;pass++){
            Parallel.For(1,Width-1,z=>{
                for(int y=1;y<Height-1;y++)
                for(int x=1;x<Width-1;x++){
                    int j=x+y*Width+z*Stride;
                    var v=a0[j]*1.75f;
                    float n=1.75f;
                    int mask=walls[j];
                    for(int h=0;h<6;h++){
                        if((mask&(1<<h))!=0)continue;
                        int q=j+Neighbours[h];
                        if(a0[q].w<=0 && !surface[q])continue;
                        v+=a0[q];
                        n++;
                    }
                    v/=n;
                    if(surface[j]) {
                        var seed=channel[j];
                        v.x=Mathf.Lerp(v.x,seed.x,.12f);
                        v.y=Mathf.Lerp(v.y,seed.y,.08f);
                        v.z=Mathf.Lerp(v.z,seed.z,.20f);
                        v.w=Mathf.Lerp(v.w,seed.w,.48f);
                    }
                    a1[j]=v;
                }
            });
            a0=a1;
            a1=(a0==a2)?buffer:a2;
        }
        if(accents!=null)BakeReturn(a0,walls,accents);
        var pixels=new Color32[Count];
        for(int i=0;i<Count;i++){
            Vector4 sample=a0[i];
            pixels[i]=new Color(Mathf.Sqrt(sample.x),Mathf.Sqrt(sample.y),sample.z,sample.w);
        }
        var volume=new Texture3D(Width,Height,Width,UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm,
            UnityEngine.Experimental.Rendering.TextureCreationFlags.None) {
            name=Path.GetFileNameWithoutExtension(destination),filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp
        };
        volume.SetPixels32(pixels);
        volume.Apply(false,true);
        var prior=AssetDatabase.LoadAssetAtPath<Texture3D>(destination);
        if(prior){EditorUtility.CopySerialized(volume,prior);EditorUtility.SetDirty(prior);UnityEngine.Object.DestroyImmediate(volume);}
        else AssetDatabase.CreateAsset(volume,destination);
        AssetDatabase.SaveAssets();
        Debug.Log($"R01_BOUNCE samples={populated} near={receivers} lit={lit} seconds={timer.Elapsed.TotalSeconds:F1}");
    }
}

#endif
