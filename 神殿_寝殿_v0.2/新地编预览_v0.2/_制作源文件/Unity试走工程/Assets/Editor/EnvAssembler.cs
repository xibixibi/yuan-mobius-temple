using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// Each layer is exported in the same global frame as the approved 15-room FBX.
// Named slots, world bounds and the list of superseded meshes make bad imports fail at build time.
static class EnvAssembler
{
    const string Root = "Assets/Environment/Models/";
    [Serializable] class Entry {
        public string name, node, main, room, state, source;
        public int lod, tri;
        public string[] mats;
        public float[] center, size, position, rotation, scale;
    }
    [Serializable] class Remove {public string room, name;}
    [Serializable] class Box {public string room, group; public float[] center,size;public float yaw;}
    [Serializable] class Layer {public string module,sha256;public Entry[] objects;public Remove[] remove;public Box[] boxes;}
    static Vector3 V(float[] p)=>new(p[0],p[1],p[2]);
    static Vector3 Blender(float[] p)=>new(p[0],p[2],p[1]);
    static string[] Paths() => Directory.GetFiles(Root,"Env*.json").Select(p=>p.Replace('\\','/')).OrderBy(p=>p).ToArray();
    static Layer Read(string path) => JsonUtility.FromJson<Layer>(File.ReadAllText(path));
    // A/B ornaments and accretions live on fixed shell parents. Bake from
    // physical position, independent of the movable furniture or gallery poses.
    public static IEnumerable<(Vector3 centre,bool accretion)> WallFittings()
    {
        foreach(var path in Paths())
        foreach(var q in Read(path).objects)
            if(q.lod==0 && (q.state=="D4" || q.state=="A"))
                yield return (V(q.center),q.state=="D4");
    }
    public static void Retire(GameObject temple)
    {
        if(!Directory.Exists(Root))throw new DirectoryNotFoundException(Root);
        var data=Paths();
        if(data.Length==0)throw new InvalidDataException("缺少环境层，需先生成模型。");
        if(PrefabUtility.IsPartOfPrefabInstance(temple))
            PrefabUtility.UnpackPrefabInstance(temple,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
        var retired=new HashSet<string>();
        var previous=temple.GetComponentsInChildren<MeshRenderer>(true).ToDictionary(m=>m.name,m=>m);
        foreach(var path in data)
        foreach(var r in Read(path).remove)
        {
            if(!retired.Add(r.name)||!previous.TryGetValue(r.name,out var piece)||!piece||
               !piece.transform.parent.name.StartsWith(r.room+"_")||piece.transform.childCount!=0||
               r.name.Contains("门闩")||r.name.Contains("灯龛")||r.name.Contains("仪轨牌")||r.name.Contains("门扇"))
                throw new InvalidDataException("旧构件范围错误 "+r.name);
            Object.DestroyImmediate(piece.gameObject);
        }
        // The old bowl and its wick were placed halfway inside a side bay.
        // Its backing is solid now. Bring the pair to the matching Env22
        // bracket before either the transfer bake or the runtime flame rig.
        Vector3 correction=new(-.51949f,0,.20988f);
        foreach(string key in new[]{"寝殿_灯龛铜灯_01","寝殿_灯龛火焰_01"}) {
            if(!previous.TryGetValue(key,out var piece) || !piece || !piece.transform.parent.name.Contains("内容"))
                throw new InvalidDataException("寝殿灯具与翻面组不匹配 "+key);
            var before=piece.bounds.center;
            var delta=new Vector2(before.x,before.z+8.5f);
            if(delta.magnitude<7.56f || delta.magnitude>7.97f)
                throw new InvalidDataException("灯具重复修正或基线位置变动 "+key+" "+before);
            piece.transform.position+=correction;
            Debug.Log($"R01_LAMP {key} {before:F4} -> {piece.bounds.center:F4}");
        }
        Debug.Log("ENVIRONMENT old objects retired="+retired.Count);
    }
    public static void Mount(GameObject temple,bool bake)
    {
        var hubs=new Dictionary<string,Transform>();
        var rooms=temple.transform.Cast<Transform>().ToDictionary(t=>t.name.Substring(0,3));
        Transform Parent(string room,string state)
        {
            var id=room+"_"+state;
            if(hubs.TryGetValue(id,out var old))return old;
            var source=rooms[room].Cast<Transform>().Single(t=>t.name.Contains(state=="C"?"内容":"壳"));
            Transform hub=new GameObject("Inlay_"+id).transform;
            hub.SetParent(source,false);
            hubs.Add(id,hub);
            return hub;
        }
        int count=0,lod=0,boxes=0;
        MeshCollider bedroomWall=null;
        long full=0;
        var groups=new List<GameObject>();
        var codes=new List<int>();
        var mirroredBoxes=new List<Transform>();
        var numbers=new List<string>();
        var manifest=new System.Text.StringBuilder();
        int broken=0;
        var topology=new System.Text.StringBuilder("module,room,mesh,level,fbx,expected,imported,readable\n");
        Directory.CreateDirectory("Build");
        foreach(string path in Paths())
        {
            var data=Read(path);
            numbers.Add(data.module);
            string file=Path.ChangeExtension(path,".fbx");
            var model=AssetDatabase.LoadAssetAtPath<GameObject>(file);
            if(!model)throw new InvalidDataException(file);
            var raw=Object.Instantiate(model);
            var source=raw.GetComponentsInChildren<MeshFilter>(true).ToDictionary(t=>t.name);
            var elements=new Dictionary<string,MeshRenderer>();
            foreach(var q in data.objects.OrderBy(e=>e.lod))
            {
                if(bake&&(q.lod!=0||(q.state!="S"&&q.state!="C")||V(q.size).sqrMagnitude<1.0f||q.name.Contains("_Fine")||q.mats.All(m=>m=="Flame")))continue;
                if(!source.TryGetValue(q.source??q.node,out var mf)||!mf.sharedMesh)
                    throw new InvalidDataException($"无几何 {file} {q.node}");
                var m=mf.sharedMesh;
                if(!bake) {
                    long actual=0;
                    for(int slot=0;slot<m.subMeshCount;slot++)
                        actual+=(long)m.GetIndexCount(slot)/3;
                    topology.AppendLine($"{data.module},{q.room},{q.name},{q.lod},{q.source??q.node},{q.tri},{actual},{m.isReadable}");
                    if(actual!=q.tri || m.isReadable)broken++;
                }
                var obj=new GameObject(q.name+(q.lod>0?"_LOD1":""));
                var t=obj.transform;
                if(q.rotation!=null && q.rotation.Length==4)
                {
                    var a=q.rotation;
                    t.SetPositionAndRotation(V(q.position),new Quaternion(a[0],a[1],a[2],a[3]));
                    t.localScale=V(q.scale);
                }
                else{
                    t.SetPositionAndRotation(mf.transform.position,mf.transform.rotation);
                    t.localScale=mf.transform.lossyScale;
                }
                t.SetParent(Parent(q.room,q.state),true);
                obj.AddComponent<MeshFilter>().sharedMesh=m;
                var r=obj.AddComponent<MeshRenderer>();
                var old=mf.GetComponent<MeshRenderer>().sharedMaterials;
                var slots=old.Select(z=>z?z.name:"").ToArray();
                if(slots.Length!=m.subMeshCount || slots.Any(n=>!q.mats.Contains(n)))
                {
                    if(m.subMeshCount!=q.mats.Length)throw new InvalidDataException("导入材质槽不匹配 "+q.node+" "+q.name+" : "+string.Join(" ",slots));
                    slots=q.mats;
                }
                var diff=(r.bounds.center-V(q.center)).magnitude;
                if(diff>.018f+.005f*V(q.size).magnitude)
                    throw new InvalidDataException($"坐标偏移 {q.name} {r.bounds.center:F3} expected {V(q.center):F3}");
                if(bake){
                    if(!slots.Contains("Oculus")&&!slots.Contains("HoistGlass")&&!slots.Any(s=>s.StartsWith("Fresco")))obj.AddComponent<MeshCollider>().sharedMesh=m;
                    Object.DestroyImmediate(r);
                    continue;
                }
                // Retire removes the old five-window wall including its collision.
                // Keep only the structural core solid. The joint relief may not
                // snag the controller, and the actual arched opening must stay open.
                if(q.name=="R01_S_RoundWall" && q.lod==0) {
                    if(bedroomWall || q.room!="R01" || q.state!="S")
                        throw new InvalidDataException("寝殿圆墙重复或不在固定房壳上");
                    bedroomWall=obj.AddComponent<MeshCollider>();
                    bedroomWall.sharedMesh=m;
                }
                r.sharedMaterials=slots.Select(n=>EnvPalette.ForModel(n,data.module,q.name)).ToArray();
                bool unlit=slots.All(x=>x=="Oculus"||x=="HoistGlass"||x=="Flame");
                r.shadowCastingMode=unlit?ShadowCastingMode.Off:ShadowCastingMode.On;
                r.receiveShadows=!unlit;
                r.lightProbeUsage=LightProbeUsage.Off;
                r.reflectionProbeUsage=unlit?ReflectionProbeUsage.Off:ReflectionProbeUsage.BlendProbes;
                r.motionVectorGenerationMode=MotionVectorGenerationMode.ForceNoMotion;
                if(q.lod==0) {
                    elements.Add(q.node,r);count++;full+=q.tri;
                    manifest.AppendLine($"{data.module},{q.room},{q.state},{q.name},{q.tri},{m.subMeshCount},{diff:F5}");
                }
                else{
                    MeshRenderer primary=elements[q.main];
                    t.SetParent(primary.transform,true);
                    var g=primary.gameObject.AddComponent<LODGroup>();
                    float cut=q.name.Contains("_Fine")?.025f:0f;
                    g.SetLODs(new[]{new LOD(.17f,new Renderer[]{primary}),new LOD(cut,new Renderer[]{r})});
                    g.RecalculateBounds();lod++;
                }
            }
            Object.DestroyImmediate(raw);
            if(bake)continue;
            foreach(var b in data.boxes)
            {
                var o=new GameObject("Contact_"+data.module+"_"+boxes);
                var t=o.transform;
                t.SetParent(Parent(b.room,"S"),false);
                if(b.group=="C")mirroredBoxes.Add(t);
                t.position=Blender(b.center);
                t.rotation=Quaternion.Euler(0,-b.yaw,0);
                o.AddComponent<BoxCollider>().size=Blender(b.size); boxes++;
            }
        }
        if(bake)return;
        if(!bedroomWall)throw new InvalidDataException("寝殿缺少实体圆墙碰撞");
        Physics.SyncTransforms();
        int rays=0;
        foreach(float y in new[]{13.25f,14.63f,16.50f,18.85f}) {
            var origin=new Vector3(0,y,-8.5f);
            for(int degrees=-180;degrees<180;degrees++) {
                float u=degrees*Mathf.Deg2Rad;
                var ray=new Ray(origin,new Vector3(Mathf.Sin(u),0,-Mathf.Cos(u)));
                // Don't classify the few samples grazing jambs or the curved arch.
                bool portal=Mathf.Abs(degrees)<=7 && y<=14.63f;
                if(!portal && Mathf.Abs(degrees)<10 && y<18.8f)continue;
                bool solid=bedroomWall.Raycast(ray,out var hit,8.2f);
                if(portal?solid:(!solid || Mathf.Abs(hit.distance-7.5f)>.04f))
                    throw new InvalidDataException($"寝殿墙体检测失败 yaw={degrees} y={y} blocked={solid} distance={hit.distance}");
                rays++;
            }
        }
        Debug.Log($"R01_SHELL_PASS rays={rays} core={bedroomWall.sharedMesh.name}");
        foreach(var item in hubs){
            string state=item.Key.Substring(4);
            int id=state switch { "A"=>-1,"B"=>-2,"D2"=>2,"D3"=>3,"D4"=>4,_=>0};
            if(id==0)continue;
            groups.Add(item.Value.gameObject);codes.Add(id);
        }
        var rig=temple.AddComponent<EnvironmentLayers>();
        rig.pieces=groups.ToArray();rig.kinds=codes.ToArray();
        rig.contacts=mirroredBoxes.ToArray();
        rig.Apply(false,0);
        File.WriteAllText("Build/EnvironmentTopology.csv",topology.ToString());
        if(broken>0)throw new InvalidDataException($"网格导入有 {broken} 处三角数差异或运行时冗余副本，查阅 Build/EnvironmentTopology.csv");
        File.WriteAllText("Build/EnvironmentObjects.csv","layer,room,state,name,triangles,submeshes,importErrorM\n"+manifest);
        Debug.Log($"ENVIRONMENT layers={string.Join(",",numbers)} meshes={count} lodGroups={lod} contactBoxes={boxes} hiTriangles={full} states={groups.Count}");
    }
}
