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
    readonly Dictionary<string,Mesh[]> shadowGeometry=new();
    static string Root=>Path.Combine(Application.streamingAssetsPath,"Palace");
    static Vector3 V(float[] p)=>new(p[0],p[1],p[2]);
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
        if(!t.LoadImage(File.ReadAllBytes(file),Application.isPlaying))throw new IOException(file);
        textures.Add(key,t);
        return t;
    }
    // Keep the original colour atlas and relief. _Craft carries the cut,
    // repeats per developed UV and how much of a textile can be gold thread.
    // Scales follow the different pattern layouts in tester / bedding / rug.
    void BindFineFinish(Material m,Finish f)
    {
        void Bind(string map,int cut,float u,float v,float gold=0)
        {
            m.SetTexture("_Micro",LoadTexture(map,true));
            m.SetVector("_Craft",new Vector4(cut,u,v,gold));
        }
        if(f.kind==5)Bind("PoreCut",1,7.2f,4.28f);
        else if(f.kind==3)Bind("CalciteCut",2,6.47f,6.47f);
        else if(f.kind==9||f.kind==10||(f.kind>=13&&f.kind<=15)||f.kind==17||f.kind==18||f.name=="HearthCast")
            Bind("PlanishCut",3,4.9f,4.9f);
        else if(f.kind==1||f.name=="Dais")Bind("PileCut",4,4.15f,4.15f);
        else switch(f.name){
            case "HearthCarve": Bind("CalciteCut",2,10.4f,10.4f);break;
            case "silk": case "piping": Bind("LoomCut",5,3.68f,3.7f);break;
            case "SilkFloss": Bind("LoomCut",5,.55f,.61f);break;
            case "flax": case "camel": Bind("LoomCut",6,2.25f,2.29f);break;
            case "BedArt": Bind("LoomCut",8,21.1f,16.8f,1);break;
            case "T01": Bind("LoomCut",8,4.3f,1.96f,.67f);break;
            case "T02": Bind("LoomCut",8,6.9f,3.8f);break;
            case "T03": Bind("LoomCut",8,1.84f,.85f);break;
            case "T04": Bind("LoomCut",8,14.8f,8.17f,.23f);break;
            case "CourtIntarsia": case "BenchVeneer": Bind("PoreCut",9,4.1f,2.2f);break;
            case "ArtWoodInlay": case "PortalInlay": Bind("PoreCut",9,13.4f,7.8f);break;
            default: if(f.spec[2]>.4f)Bind("LoomCut",7,4.58f,4.61f);break;
        }
    }
    Material Surface(Finish f)
    {
        if(f.name=="PortalCourse"){
            var wall=Resources.FindObjectsOfTypeAll<Material>().FirstOrDefault(x=>x.name=="弧墙石");
            if(wall)return wall;
        }
        if(f.name=="VLTGlass"){
            var pane=new Material(Shader.Find("Yuan/Glass")){name="R01 VLTGlass"};
            pane.SetFloat("_Mode",7);return pane;
        }
        if(f.name=="LivingLight" || f.name=="Windshield"){
            var cover=f.name=="Windshield";
            var vigil=new Material(Shader.Find("Yuan/Vigil")){name="R01 "+f.name,renderQueue=cover?3011:3001};
            vigil.SetFloat("_Pane",cover?1:0);return vigil;
        }
        if(f.name=="fire")return new Material(Shader.Find("Yuan/Hearth"));
        var m=new Material(Shader.Find("Yuan/Palace")){name="R01 "+f.name,enableInstancing=false};
        if(!ColorUtility.TryParseHtmlString("#"+f.color,out var dye))throw new InvalidDataException(f.name);
        m.SetColor("_Dye",dye*Mathf.Max(.01f,f.brightness));
        m.SetVector("_Finish",new Vector4(f.spec[0],f.spec[1],f.spec[2],f.spec[3]));
        m.SetFloat("_Kind",f.kind);
        BindFineFinish(m,f);
        if(f.name=="mirror")m.SetFloat("_Kind",8);
        if(!string.IsNullOrEmpty(f.tex))m.SetTexture("_Albedo",LoadTexture(f.tex,false));
        if(!string.IsNullOrEmpty(f.normal))m.SetTexture("_Relief",LoadTexture(f.normal,true));
        return m;
    }
    (Mesh mesh,Material[] slots) Geometry(string id)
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
            if(!materials.TryGetValue(m,out palette[i]))throw new InvalidDataException(id+" / "+m);
            int len=stream.ReadInt32();
            if(len<3||len>15000000||len%3!=0)throw new InvalidDataException(id);
            var tris=new int[len];Buffer.BlockCopy(stream.ReadBytes(len*4),0,tris,0,len*4);
            mesh.SetTriangles(tris,i,false);
        }
        mesh.RecalculateBounds();
        if(Application.isPlaying){
            if((slots>=3 || count>45000) && id!="P01" && !id.StartsWith("Folio") &&
                !id.StartsWith("Shade") && palette.All(m=>m.shader.name=="Yuan/Palace"))
                shadowGeometry[id]=PointShadowCells.Split(mesh,v,n);
            mesh.UploadMeshData(true);
        }
        library.Add(id,(mesh,palette));
        return (mesh,palette);
    }
    void Mount(TempleLoop world,Plan plan)
    {
        var room=world.temple.Cast<Transform>().Single(t=>t.name.StartsWith("R01_"));
        Transform Parent(string id)
        {
            var g=new GameObject("Palace_"+id).transform;
            g.SetParent(room.Cast<Transform>().Single(t=>t.name.Contains(id)),true);
            return g;
        }
        var shell=Parent("壳");var contents=Parent("内容");
        foreach(var f in plan.finishes)materials[f.name]=Surface(f);
        foreach(var item in plan.items){
            var g=new GameObject("PC_"+item.label);
            var (mesh,slots)=Geometry(item.key);
            var parent=item.fixedShell?shell:contents;
            if(item.key=="Rubric" || item.label.StartsWith("RuleCandle"))
                parent=room.Cast<Transform>().Single(t=>t.name.Contains("仪轨牌"));
            if(item.key.StartsWith("PolarJewel")||item.key.StartsWith("BoundJewel")){
                var inlay=item.key.StartsWith("Polar")?"Inlay_R01_A":"Inlay_R01_B";
                parent=room.GetComponentsInChildren<Transform>(true).Single(t=>t.name==inlay);
            }
            g.transform.SetParent(parent,false);
            var q=item.q;
            g.transform.SetPositionAndRotation(V(item.p),new Quaternion(q[0],q[1],q[2],q[3]));
            g.AddComponent<MeshFilter>().sharedMesh=mesh;
            var r=g.AddComponent<MeshRenderer>();r.sharedMaterials=slots;
            // Ring centres in the source mesh. The front and back of each
            // main door use the same fitting, mirrored across its thickness.
            var touch=item.key switch{
                "PortaL"=>new Vector4(.9005f,1.137f,.082f,.151f),
                "PortaR"=>new Vector4(-.9005f,1.137f,.082f,.151f),
                "Service"=>new Vector4(.497f,.998f,-.139f,.127f),
                "F03"=>new Vector4(-.165f,.361f,-.247f,.083f),
                _=>Vector4.zero
            };
            if(item.imprint is {Length:4} || touch.w>0){
                var block=new MaterialPropertyBlock();
                if(item.imprint is {Length:4} v)block.SetVector("_Imprint",new Vector4(v[0],v[1],v[2],v[3]));
                if(touch.w>0)block.SetVector("_Touch",touch);
                r.SetPropertyBlock(block);
            }
            r.shadowCastingMode=item.unlit?ShadowCastingMode.Off:ShadowCastingMode.On;
            void MountCaster(Mesh part,Material surface)
            {
                var proxy=new GameObject("R01_Cast_"+item.key){layer=g.layer};
                proxy.transform.SetParent(g.transform,false);
                proxy.AddComponent<MeshFilter>().sharedMesh=part;
                var caster=proxy.AddComponent<MeshRenderer>();
                caster.sharedMaterial=surface;
                caster.shadowCastingMode=ShadowCastingMode.ShadowsOnly;
                caster.receiveShadows=false;
                caster.lightProbeUsage=LightProbeUsage.Off;
                caster.reflectionProbeUsage=ReflectionProbeUsage.Off;
                caster.motionVectorGenerationMode=MotionVectorGenerationMode.ForceNoMotion;
                r.shadowCastingMode=ShadowCastingMode.Off;
            }
            // A closed codex has a single opaque silhouette. Do not submit
            // the ornament, leaf edges and all six binding slots to each
            // point-light face. The complete book is still used by the bake.
            if(!item.unlit && (item.key=="P01" || item.key.StartsWith("Folio",StringComparison.Ordinal))){
                var shade=Geometry("Shade"+item.key);
                MountCaster(shade.mesh,shade.slots[0]);
            }else if(!item.unlit && shadowGeometry.TryGetValue(item.key,out var pieces)){
                foreach(var piece in pieces)MountCaster(piece,slots[0]);
            }
            r.lightProbeUsage=LightProbeUsage.Off;
            r.reflectionProbeUsage=ReflectionProbeUsage.BlendProbes;
            r.motionVectorGenerationMode=MotionVectorGenerationMode.ForceNoMotion;
        }
        var west=shell.Find("PC_PortalL");
        var east=shell.Find("PC_PortalR");
        if(west&&east)shell.gameObject.AddComponent<PalacePortal>().Bind(west,east);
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
                // The old carved text is retired, the two physical stops remain live.
                if(id.StartsWith("寝殿_仪轨牌") && r.GetComponent<Collider>()){
                    r.enabled=false;r.forceRenderingOff=true;continue;
                }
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

// Both sides of the threshold remain passable on either face of the temple.
// Hinges always swing away from the approaching walker. This component lives
// on the fixed shell, never on a mirrored transform.
internal sealed class PalacePortal : MonoBehaviour
{
    static PalacePortal active;
    Transform left,right;
    Vector3 origin;
    float angle,direction;
    public float Opening=>Mathf.Abs(angle);

    public void Bind(Transform a,Transform b)
    {
        left=a;right=b;origin=(left.position+right.position)*.5f;
        foreach(var panel in new[]{a,b}){
            var bounds=panel.GetComponent<MeshFilter>().sharedMesh.bounds;
            var contact=panel.gameObject.AddComponent<BoxCollider>();
            contact.center=new Vector3(bounds.center.x,bounds.center.y,0);
            contact.size=new Vector3(bounds.size.x,bounds.size.y,.092f);
        }
        active=this;
    }
    void OnDestroy(){if(active==this)active=null;}
    public static void BeforeMove(Vector3 position,Vector3 velocity,float dt)
    {
        if(active)active.Move(position,velocity,dt);
    }
    void Move(Vector3 position,Vector3 velocity,float dt)
    {
        var p=position-origin;
        bool level=p.y>-.65f && p.y<2.62f;
        float side=Mathf.Abs(p.x),depth=Mathf.Abs(p.z);
        // A backward-facing spawn at the threshold does not open the doors.
        if(direction==0 && level && side<1.21f && depth<1.55f &&
           (p.z*velocity.z<-.016f || depth<.42f))
            direction=p.z>=0?1f:-1f;
        // Hold both wings clear of the full swing envelope until the body
        // has cleared the threshold, even if the walker stops or reverses.
        bool hold=level && depth<1.73f && side<1.58f;
        float goal=hold?direction*82.5f:0;
        float next=Mathf.MoveTowards(angle,goal,Mathf.Max(0,dt)*(goal==0?101:284));
        if(next==0)direction=0;
        if(next==angle)return;
        angle=next;
        left.localRotation=Quaternion.AngleAxis(angle,Vector3.up);
        right.localRotation=Quaternion.AngleAxis(-angle,Vector3.up);
        Physics.SyncTransforms();
    }
}
