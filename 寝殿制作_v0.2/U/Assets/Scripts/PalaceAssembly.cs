using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

// Runtime dressing of the R01 shell. Authored dimensions are metres in this file.
// The reviewed V0.2 scene remains the source of navigation, markers, reversible parents and room links.
public sealed class PalaceAssembly
{
    [Serializable] class Item {public string key,label; public float[] p,q,imprint; public bool fixedShell;public bool unlit; }
    [Serializable] class Contact {public string name;public float[] p,size;public float yaw;public bool fixedShell,round;}
    [Serializable] class Finish {public string name,tex,normal,color;public float[] spec; public float kind;public float brightness;}
    [Serializable] class Plan {public Item[] items;public Contact[] boxes;public Finish[] finishes;public string[] retire;}
    readonly Dictionary<string,Texture2D> textures=new();
    readonly Dictionary<string,Material> materials=new();
    readonly Dictionary<string,(Mesh mesh,Material[] slots)> library=new();
    static string Root=>Path.Combine(Application.streamingAssetsPath,"Palace");
    static Vector3 V(float[] p)=>new(p[0],p[1],p[2]);
    // Preserve the reviewed level and its lamp trigger. Move the brass base,
    // its LODs, wick and ferrules together before the trim and halo are built.
    static void SeatLantern(Transform room)
    {
        foreach(var part in room.GetComponentsInChildren<Transform>(true)){
            var n=part.name;
            if(n.StartsWith("寝殿_灯龛铜灯_",StringComparison.Ordinal) ||
               n.StartsWith("寝殿_灯龛火焰_",StringComparison.Ordinal) ||
               n.StartsWith("R01_C_LanternFerrules",StringComparison.Ordinal))
                part.position+=new Vector3(-.570f,0,.230f);
        }
    }
    public static bool Active {get; private set;}
    public static void Install(TempleLoop world)
    {
        Active=false; Shader.SetGlobalFloat("_YPalace",0);
        var file=Path.Combine(Root,"layout.json");
        if(!File.Exists(file) || Environment.GetCommandLineArgs().Contains("-legacyRoom"))return;
        new PalaceAssembly().Mount(world,JsonUtility.FromJson<Plan>(File.ReadAllText(file)));
        Active=true; Shader.SetGlobalFloat("_YPalace",1);
    }
    Texture2D LoadTexture(string key,bool linear)
    {
        if(string.IsNullOrEmpty(key))return null;
        if(textures.TryGetValue(key,out var t))return t;
        var file=Path.Combine(Root,key+(key.StartsWith("glass")?".jpg":".png"));
        t=new Texture2D(2,2,TextureFormat.RGBA32,true,linear){name="R01 "+key,anisoLevel=8,filterMode=FilterMode.Trilinear};
        if(!t.LoadImage(File.ReadAllBytes(file),true))throw new IOException(file);
        textures.Add(key,t);
        return t;
    }
    Material Surface(Finish f)
    {
        if(f.name=="fire")return new Material(Shader.Find("Yuan/Hearth"));
        var m=new Material(Shader.Find("Yuan/Palace")){name="R01 "+f.name,enableInstancing=false};
        if(!ColorUtility.TryParseHtmlString("#"+f.color,out var dye))throw new InvalidDataException(f.name);
        m.SetColor("_Dye",dye*Mathf.Max(.01f,f.brightness));
        m.SetVector("_Finish",new Vector4(f.spec[0],f.spec[1],f.spec[2],f.spec[3]));
        m.SetFloat("_Kind",f.kind);
        if(f.name=="mirror" && File.Exists(Path.Combine(Root,"glassDay.jpg")) && File.Exists(Path.Combine(Root,"glassNight.jpg"))){
            Shader.SetGlobalTexture("_DressingDay",LoadTexture("glassDay",false));
            Shader.SetGlobalTexture("_DressingNight",LoadTexture("glassNight",false));
            m.SetFloat("_Kind",8);
        }
        if(!string.IsNullOrEmpty(f.tex))m.SetTexture("_Albedo",LoadTexture(f.tex,false));
        if(!string.IsNullOrEmpty(f.normal))m.SetTexture("_Relief",LoadTexture(f.normal,true));
        return m;
    }
    (Mesh mesh,Material[] slots) Geometry(string id,bool trace=false)
    {
        if(library.TryGetValue(id,out var bundle))return bundle;
        using var stream=new BinaryReader(File.OpenRead(Path.Combine(Root,id+".bytes")));
        if(stream.ReadInt32()!=0x524D3034)throw new InvalidDataException(id);
        int count=stream.ReadInt32(),slots=stream.ReadInt32();
        if(count<3 || count>5000000 || slots<1 || slots>128)throw new InvalidDataException(id);
        var raw=new float[count*8];
        Buffer.BlockCopy(stream.ReadBytes(raw.Length*4),0,raw,0,raw.Length*4);
        var v=new Vector3[count];var n=new Vector3[count];var uv=new Vector2[count];
        for(int i=0;i<count;i++){
            int p=i*8;
            v[i]=new Vector3(raw[p],raw[p+1],raw[p+2]);
            n[i]=new Vector3(raw[p+3],raw[p+4],raw[p+5]);
            uv[i]=new Vector2(raw[p+6],raw[p+7]);
        }
        Mesh mesh=new Mesh{name=id,indexFormat=count>65534?IndexFormat.UInt32:IndexFormat.UInt16};
        mesh.vertices=v;mesh.normals=n;mesh.uv=uv;mesh.subMeshCount=slots;
        Material[] palette=new Material[slots];
        for(int i=0;i<slots;++i){
            string m=System.Text.Encoding.UTF8.GetString(stream.ReadBytes(stream.ReadInt32()));
            if(!trace&&!materials.TryGetValue(m,out palette[i]))throw new InvalidDataException(id+" / "+m);
            int len=stream.ReadInt32();
            if(len<3||len>15000000||len%3!=0)throw new InvalidDataException(id);
            var tris=new int[len];Buffer.BlockCopy(stream.ReadBytes(len*4),0,tris,0,len*4);
            mesh.SetTriangles(tris,i,false);
        }
        mesh.RecalculateBounds();if(!trace)mesh.UploadMeshData(true);
        library.Add(id,(mesh,palette));
        return (mesh,palette);
    }
#if UNITY_EDITOR
    // Temporary triangle colliders in the baker's empty scene. No gameplay boxes,
    // LOD duplicates, translucent flame cards, or retired furniture block light.
    public static Vector3[] MountLightGeometry(Transform room)
    {
        var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(Root,"layout.json")));
        SeatLantern(room);
        var data=new PalaceAssembly();
        int old=0,mounted=0;
        long triangles=0;
        foreach(var c in room.GetComponentsInChildren<MeshCollider>(true))
            if(plan.retire.Any(n=>c.name.StartsWith(n,StringComparison.Ordinal))){c.enabled=false;old++;}
        foreach(var item in plan.items)
        {
            if(item.key=="Embers"||item.key=="Wick")continue;
            var mesh=data.Geometry(item.key,true).mesh;
            var g=new GameObject("Bake_"+item.label);
            g.transform.SetParent(room,true);
            var q=item.q;
            g.transform.SetPositionAndRotation(V(item.p),new Quaternion(q[0],q[1],q[2],q[3]));
            g.AddComponent<MeshCollider>().sharedMesh=mesh;
            mounted++;
            for(int i=0;i<mesh.subMeshCount;i++)triangles+=mesh.GetIndexCount(i)/3;
        }
        if(old==0||mounted<1)throw new InvalidDataException("R01 lighting scene did not replace old furnishings");
        // Low table and door wicks contribute baked colour only. The two bed wicks already have light slots.
        var accents=plan.items.Where(i=>i.key=="Wick" && i.p[2]<-8.5f).Select(i=>V(i.p)+Vector3.up*.04f).ToArray();
        Debug.Log($"PALACE_TRACE retired={old} mounted={mounted} triangles={triangles} emissive={accents.Length}");
        return accents;
    }
#endif
    void Mount(TempleLoop world,Plan plan)
    {
        var room=world.temple.Cast<Transform>().Single(t=>t.name.StartsWith("R01_"));
        Transform Parent(string id)
        {
            var g=new GameObject("Palace_"+id).transform;
            g.SetParent(room.Cast<Transform>().Single(t=>t.name.Contains(id)),true);
            return g;
        }
        SeatLantern(room);
        var shell=Parent("壳");var contents=Parent("内容");
        foreach(var f in plan.finishes)materials[f.name]=Surface(f);
        if(File.Exists(Path.Combine(Root,"Contact.png")))Shader.SetGlobalTexture("_PalaceContact",LoadTexture("Contact",true));
        if(File.Exists(Path.Combine(Root,"Supports.png")))Shader.SetGlobalTexture("_PalaceImprint",LoadTexture("Supports",true));
        foreach(var item in plan.items){
            var g=new GameObject("PC_"+item.label);
            var (mesh,slots)=Geometry(item.key);
            g.transform.SetParent(item.fixedShell?shell:contents,false);
            var q=item.q;
            g.transform.SetPositionAndRotation(V(item.p),new Quaternion(q[0],q[1],q[2],q[3]));
            g.AddComponent<MeshFilter>().sharedMesh=mesh;
            var r=g.AddComponent<MeshRenderer>();r.sharedMaterials=slots;
            if(item.imprint is {Length:4} v){
                var block=new MaterialPropertyBlock();
                block.SetVector("_Imprint",new Vector4(v[0],v[1],v[2],v[3]));
                r.SetPropertyBlock(block);
            }
            r.shadowCastingMode=item.unlit?ShadowCastingMode.Off:ShadowCastingMode.On;
            r.lightProbeUsage=LightProbeUsage.Off;
            r.reflectionProbeUsage=ReflectionProbeUsage.BlendProbes;
            r.motionVectorGenerationMode=MotionVectorGenerationMode.ForceNoMotion;
        }
        var left=contents.Find("PC_Hinge0");
        var right=contents.Find("PC_Hinge1");
        if(left&&right)contents.gameObject.AddComponent<PalaceCupboard>().Bind(left,right);
        var rig=world.temple.GetComponent<EnvironmentLayers>();
        var contacts=rig.contacts.ToList();
        foreach(var b in plan.boxes){
            var g=new GameObject("PC_Solid_"+b.name);
            g.transform.SetParent(shell,false);
            g.transform.SetPositionAndRotation(V(b.p),Quaternion.Euler(0,b.yaw,0));
            if(b.round){
                var cylinder=g.AddComponent<CapsuleCollider>();
                cylinder.radius=b.size[0]*.5f;
                cylinder.height=b.size[1];
            }else g.AddComponent<BoxCollider>().size=V(b.size);
            if(!b.fixedShell)contacts.Add(g.transform);
        }
        rig.contacts=contacts.ToArray();
        var old=room.GetComponentsInChildren<MeshRenderer>(true);
        // Use the very same material asset as the other round chambers. It already
        // projects joints by cylindrical arc length, with a 7.5 m radius in R01.
        var ashlar=Resources.FindObjectsOfTypeAll<Material>().FirstOrDefault(m=>m.name=="弧墙石");
        var remapped=new Dictionary<string,Material>();
        foreach(var r in old){
            string id=r.name;
            if(id.StartsWith("PC_"))continue;
            if(plan.retire.Any(x=>id.StartsWith(x,StringComparison.Ordinal))){
                // Deactivate the legacy paired LOD objects together. Physical anchors live separately.
                r.gameObject.SetActive(false);
                continue;
            }
            bool pier=id.Contains("ClusteredPiers")||id.Contains("OpenPlinth");
            if(id.Contains("RoundWall")||id.Contains("CoursedStone")||id.Contains("HoursShoulder")){
                var blocks=r.sharedMaterials;
                for(int slot=0;slot<blocks.Length;slot++){
                    var source=blocks[slot];
                    if(!source || !source.name.Contains("Ashlar"))continue;
                    if(!ashlar){
                        ashlar=new Material(source){name="PC_CoursedStone"};
                        ashlar.SetFloat("_Mode",1);ashlar.SetFloat("_Joint",.013f);
                        ashlar.SetFloat("_Course",.46f);ashlar.SetFloat("_Block",1.02f);
                    }
                    blocks[slot]=ashlar;
                }
                r.sharedMaterials=blocks;
                continue;
            }
            bool crown=id.Contains("Cornice")||id.Contains("CompoundRibs")||id.Contains("Tiercerons")||id.Contains("OculusDrum");
            if(!pier&&!crown)continue;
            var a=r.sharedMaterials;
            for(int j=0;j<a.Length;j++){
                var mat=a[j];
                if(!mat||!mat.HasProperty("_A"))continue;
                var code=(pier?"Pier":"Arch")+mat.name;
                if(!remapped.TryGetValue(code,out var m)){
                    m=new Material(mat){name="PC_"+code};
                    bool pale=pier||mat.name.Contains("Ashlar")||mat.name.Contains("Ivory")||mat.name.Contains("Marble");
                    if(pale||mat.name.Contains("Gilt")||mat.name.Contains("Bronze")){
                        var c=pier?(mat.name.Contains("Marble")?"D7D2C6":"EFE2CE"):pale?"D8C2A6":"BA9065";
                        ColorUtility.TryParseHtmlString("#"+c,out var tint);m.SetColor("_A",tint);
                        m.SetFloat("_Metal",0);m.SetFloat("_Smooth",pier?.39f:.19f);
                        m.SetFloat("_Mode",pier?2:1);m.SetFloat("_Joint",0);
                        m.SetVector("_ScanParams",new Vector4(1,0,0,0));
                    }
                    remapped[code]=m;
                }
                a[j]=m;
            }
            r.sharedMaterials=a;
        }
        foreach(var c in room.GetComponentsInChildren<BoxCollider>(true))
            if(c.name.StartsWith("Contact_09_")||c.name.StartsWith("Contact_04_"))c.enabled=false;
        Physics.SyncTransforms();
        Debug.Log($"PALACE_R01 installed objects={plan.items.Length} unique={library.Count} finishes={materials.Count} contacts={plan.boxes.Length}");
    }
}
