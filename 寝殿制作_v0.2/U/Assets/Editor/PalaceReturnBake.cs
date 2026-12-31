// Retired. Kept as source for the archived build only.
#if YUAN_ARCHIVED_LIGHTING
using System;
using UnityEditor;
using UnityEngine;

internal static partial class BedroomLightBake
{
    // The same solid surfaces that intercepted the first transport pass now
    // return light to the room. Store each source separately for time and flip.
    static void BakeReturn(Vector4[] first,byte[] walls,Vector3[] accents)
    {
        const string path="Assets/Resources/PalaceReturn.asset";
        var points=new Vector3[12];
        for(int i=0;i<points.Length;i++){
            float r=1.48f*Mathf.Sqrt((i+.5f)/points.Length);
            points[i]=new Vector3(r*Mathf.Cos(i*2.39996f),13.07f,-8.5f+r*Mathf.Sin(i*2.39996f));
        }
        var rays=new Vector3[32];
        for(int i=0;i<rays.Length;i++){
            float v=2*(i+.5f)/rays.Length-1;
            float r=Mathf.Sqrt(1-v*v);
            rays[i]=new Vector3(r*Mathf.Cos(i*2.39996f),v,r*Mathf.Sin(i*2.39996f));
        }
        var b=new Vector4[Count];var temp=new Vector4[Count];
        // R/G are sky returned by walnut and red cloth. B is the warm
        // return from pale carved stone, A the red-shifted fire return.
        var pigment=new Vector4[Count];var ping=new Vector4[Count];
        int hits=0,wood=0,silk=0,stone=0;
        for(int z=1;z<Width-1;z++)
        for(int y=1;y<Height-1;y++)
        for(int x=1;x<Width-1;x++){
            int j=x+y*Width+z*Stride;
            if(first[j].w<.025f)continue;
            var p=Min+new Vector3(x+.5f,y+.5f,z+.5f)*Cell;
            float ground=0,sky=0,fire=0,wick=0;
            if(p.y>13.08f)
                foreach(var target in points){
                    var d=target-p;
                    if(!Physics.Raycast(p,d,d.magnitude-.015f))ground+=1f/points.Length;
                }
            // A low discrepancy subset is interleaved across adjacent probes.
            int phase=(x+3*y+z*2)%4;
            for(int k=phase;k<rays.Length;k+=4){
                var dir=rays[k];
                if(!Physics.Raycast(p,dir,out var hit,10.5f))continue;
                var q=(hit.point-dir*.145f-Min)/Cell;
                int a=(int)q.x,c=(int)q.y,d=(int)q.z;
                if((uint)a>=Width||(uint)c>=Height||(uint)d>=Width)continue;
                var seed=first[a+c*Width+d*Stride];
                float f=(.32f+.68f*Mathf.Abs(Vector3.Dot(dir,hit.normal)))*seed.w*.125f;
                int dye=hit.collider is MeshCollider mc?PalaceAssembly.DyeAt(mc.sharedMesh,hit.triangleIndex):0;
                float local=f/(1+.43f*hit.distance*hit.distance);
                if(dye==1){pigment[j].x+=local*seed.y;pigment[j].w+=local*seed.x*.48f;wood++;}
                if(dye==2){pigment[j].y+=local*seed.y;pigment[j].w+=local*seed.x;silk++;}
                if(dye==3){pigment[j].z+=local*seed.x;stone++;}
                sky+=f*seed.y;
                fire+=f*seed.x;
                hits++;
            }
            foreach(var target in accents){
                var d=target-p;float d2=d.sqrMagnitude;
                if(d2>1.96f||Physics.Raycast(p,d,Mathf.Max(.001f,Mathf.Sqrt(d2)-.032f)))continue;
                float falloff=1-d2/1.96f;
                wick+=.092f*falloff*falloff/(.065f+d2);
            }
            b[j]=new Vector4(ground,sky,fire,wick);
        }
        // Filter only across connected cells. A wall, wardrobe door or canopy stops the filter.
        for(int i=0;i<5;i++){
            for(int j=Stride+Width+1;j<Count-Stride-Width-1;j++){
                if(first[j].w<.025f)continue;
                Vector4 sum=2*b[j], dyeSum=2*pigment[j];float count=2;
                for(int k=0;k<6;k++){
                    int neighbour=j+Neighbours[k];
                    if((walls[j]&(1<<k))!=0||first[neighbour].w<.025f)continue;
                    sum+=b[neighbour];dyeSum+=pigment[neighbour];count++;
                }
                temp[j]=sum/count;ping[j]=dyeSum/count;
            }
            (b,temp)=(temp,b);(pigment,ping)=(ping,pigment);
        }
        PalaceAssembly.ForgetStock();
        Debug.Log($"PALACE_STOCK oak={wood} silk={silk} stone={stone}");
        if(wood*1L*silk==0||stone==0)throw new InvalidOperationException("No classified surface hit");
        if(hits==0)throw new InvalidOperationException("Empty secondary transport");
        var pixels=new Color32[Count];
        for(int j=0;j<Count;j++)pixels[j]=new Color(b[j].x,Mathf.Sqrt(b[j].y),Mathf.Sqrt(b[j].z),Mathf.Sqrt(b[j].w));
        Store("PalaceReturn",path,pixels);
        for(int j=0;j<Count;j++){
            var p=pigment[j];
            pixels[j]=new Color(Mathf.Sqrt(p.x),Mathf.Sqrt(p.y),Mathf.Sqrt(p.z),Mathf.Sqrt(p.w));
        }
        Store("PalaceBleed","Assets/Resources/PalaceBleed.asset",pixels);
        Debug.Log($"PALACE_RETURN hits={hits} accents={accents.Length}");
    }
    static void Store(string label,string path,Color32[] pixels){
        var volume=new Texture3D(Width,Height,Width,UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm,
            UnityEngine.Experimental.Rendering.TextureCreationFlags.None){name=label,filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp};
        volume.SetPixels32(pixels);volume.Apply(false,true);
        var prev=AssetDatabase.LoadAssetAtPath<Texture3D>(path);
        if(prev){EditorUtility.CopySerialized(volume,prev);EditorUtility.SetDirty(prev);UnityEngine.Object.DestroyImmediate(volume);}
        else AssetDatabase.CreateAsset(volume,path);
        AssetDatabase.SaveAssets();
    }
}

#endif
