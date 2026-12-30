using System.Collections.Generic; using System.Linq; using UnityEngine; using UnityEngine.Rendering;
// 整座神殿的翻面、门闩、灯光。翻面 = 每间房的“内容”沿中轴镜像，墙和门不动，仪轨牌只挪位置、字不翻
public partial class TempleLoop : MonoBehaviour
{
    public TextAsset data; public Transform temple, marks; public bool back; public int lap = 1; public bool unlocked; [System.NonSerialized] public LevelD L;
    readonly List<Transform> content = new(), signs = new(), leaves = new();
    readonly List<GameObject> bar = new();
    float open;
    public UnityEngine.Rendering.Universal.ScriptableRendererData rendererData;
    public LightingStudio Studio { get; private set; }
    int currentRoom;
    EnvironmentLayers environment;
    public void Connect(Camera camera, Light torch)
    {
        if (Studio != null) return;
        var guard=new MaterialPropertyBlock();
        guard.SetFloat("_WeatherSeal",1);
        foreach(var piece in temple.GetComponentsInChildren<MeshRenderer>(true))
        {
            string id=piece.name;
            if(id.Contains("门框") || id.Contains("门闩") || id.Contains("门套") ||
                id.Contains("门楣") || id.Contains("门拱") || id.Contains("仪轨牌"))
                piece.SetPropertyBlock(guard);
        }
        Studio = new LightingStudio(this, camera, torch);
        Studio.Set(currentRoom, true, 0, 3, false);
    }
    public void Init()
    {
        if (L != null) return;
        L = LevelD.Load(data);
        environment=temple.GetComponent<EnvironmentLayers>();
        PalaceAssembly.Install(this);
        foreach (Transform room in temple)
        {
            foreach (Transform g in room)
            {
                if (g.name.Contains("内容")) content.Add(g);
                else if (g.name.Contains("仪轨牌")) signs.Add(g);
            }
        }
        foreach (var t in temple.GetComponentsInChildren<Transform>(true)) { if (t.name.StartsWith("中枢大厅_门扇") || t.name.StartsWith("中枢大厅_门铁件")) if (Mathf.Abs(-t.position.z - 118.46f) < .1f) leaves.Add(t); if (t.name.StartsWith("中枢大厅_门闩")) bar.Add(t.gameObject); }
    }
    void Awake() { Init(); }
    void OnDestroy() { Studio?.Dispose(); }
    void LateUpdate() { Studio?.Tick(); }
    void Look() { Studio?.ForRoom(currentRoom); }
    public void Flip()
    {
        rebuildBounds=clipDirty=true;
        back = !back; foreach (var c in content) { var s = c.localScale; s.x = -s.x; c.localScale = s; }
        foreach (var t in signs) { var p = t.localPosition; p.x = -p.x; t.localPosition = p; var q = t.localRotation; t.localRotation = new Quaternion(q.x, -q.y, -q.z, q.w); }
        if (marks) { var s = marks.localScale; s.x = -s.x; marks.localScale = s; }
        if(environment)environment.PoseContacts(back);
        Look(); Physics.SyncTransforms();
    }
    public Vector3 Mir(Vector3 p) => back ? new Vector3(-p.x, p.y, p.z) : p;
    public void Unlock() { if (unlocked) return; unlocked = true; foreach (var g in bar) g.SetActive(false); }
    public bool showAll;
    readonly int[] visible=new int[15];
    readonly Renderer[][] pieces=new Renderer[15][];
    int previousMask=-1;
    void CacheRooms()
    {
        foreach(Transform child in temple)
        {
            if(child.name.Length>=3 && int.TryParse(child.name.Substring(1,2),out int number) && number>=1 && number<=15)
                pieces[number-1]=child.GetComponentsInChildren<Renderer>(true);
        }
        int[] links=new int[15];
        for(int i=0;i<L.rooms.Length;i++)
        {
            links[i]=1<<i;
            foreach(var code in L.rooms[i].adj.Split(' '))
            for(int j=0;j<L.rooms.Length;j++) if(L.rooms[j].code==code)links[i]|=1<<j;
        }
        // Identical two-hop visibility as the approved walk. Only update rooms
        // entering or leaving the set, including the first and last free-flight frame.
        for(int i=0;i<15;i++)
        for(int j=0;j<15;j++)
            if((links[i]&(1<<j))!=0) visible[i]|=links[j];
        // The drain well and the bedchamber share a vertical sight line through
        // the bronze grille. A view through this bore never creates a walk link.
        visible[0] |= 1<<13;
        visible[13] |= 1<<0;
        // The facing portals run from R03 through R04 & R05 into R06.
        // The upper classroom is the working courtyard's bridge roof.
        visible[2] |= 1<<5;
        visible[5] |= 1<<2;
        visible[10] |= 1<<4;
        visible[9] |= 1<<4;
        visible[4] |= 1<<10;
        PrepareVisibility();
    }
    public void SetRoom(int i)
    {
        if(i<0 || i>=L.rooms.Length)return;
        currentRoom=i;
        if(previousMask<0)CacheRooms();
        int mask=showAll ? 0x7fff:visible[i];
        int changed=previousMask<0?0x7fff:previousMask^mask;
        for(int j=0;j<15;j++)
        {
            if((changed&(1<<j))==0 || pieces[j]==null)continue;
            bool culled=(mask&(1<<j))==0;
            foreach(var r in pieces[j])r.forceRenderingOff=culled;
        }
        if(changed!=0)clipDirty=true;
        previousMask=mask;
        Look();
    }
    void Update()
    {
        if (unlocked && open < 1) { float o = Mathf.Min(1, open + Time.deltaTime * .8f), a = (o - open) * 100; open = o; foreach (var t in leaves) t.RotateAround(t.position, Vector3.up, t.position.x > 0 ? a : -a); Physics.SyncTransforms(); }
    }
    public void OpenNow() { Unlock(); if (open < 1) { float a = (1 - open) * 100; open = 1; foreach (var t in leaves) t.RotateAround(t.position, Vector3.up, t.position.x > 0 ? a : -a); } Physics.SyncTransforms(); }
}
