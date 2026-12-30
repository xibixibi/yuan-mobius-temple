using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Two independent irradiance bands, aperture visibility and local clearance.
// The grid is authored in the physical, front-side coordinates of the fixed hall.
// World bounds [-18,-12,-134] to [18,32,2], texels centred every 50 cm.
public static class YuanBaker
{
    const int W=72,H=88,D=272, Stride=W*H, Count=W*H*D;
    const string Root="Assets/Resources/";
    const string Map=Root+"VaultRadiance.asset";
    const string Grain=Root+"LimeWash.asset";
    const string Wear=Root+"FootTraffic.asset";
    static readonly int[] offset = {-1,1,-W,W,-Stride,Stride};
    static readonly Vector3 origin=new(-18,-12,-134);
    struct Sample { public float red, sky, shaft, solid; }
    struct Pane { public Bounds rect; public bool rose; }
    static int Index(int x,int y,int z) => x+y*W+z*Stride;
    static float Sq(float x)=>x*x;
    static float Sat(float x)=>Mathf.Clamp01(x);

    // R01 · 双烛托床。固定天窗对轴铜栅，陈设与烛火按正面取样。
    // _YVault 解码沿用 R² 烛火返光、G² 天光散射与返光、B 透射光斑、A 开敞度。
    // 这里只存无色权重。晨夜、翻面、污损在 YLightAt 着色一次。
    static class Bedroom
    {
        const float GlassY=24.790f, Radius=1.04f, FloorY=13f, AxisZ=-8.5f;
        // RoomLights 的四个环境灯芯，手灯不参与烘焙。Range 与实时光一致。
        public static readonly (Vector3 point,float range,float power)[] flames={
            (new Vector3( 3.05f,15.42f, -5.90f),4.60f,2.65f),
            (new Vector3(-3.05f,15.42f, -5.90f),3.65f,1.40f),
            (new Vector3( 6.48f,14.52f,-11.12f),4.00f,1.85f),
            (new Vector3( 1.79f,15.25f,-13.77f),2.15f, .42f)
        };
        public static void BakeLocal() => BedroomLightBake.Bake(flames);
        static readonly Vector3[] pane=Disc();
        static Vector3[] Disc()
        {
            // 镜像成对，按等面积环带交错取点。轴心有铜结，单射线会误判封死。
            var taps=new Vector3[24];
            for(int i=0;i<12;i++)
            {
                float r=Radius*Mathf.Sqrt(((i*5)%12+.5f)/12f), a=.31f+2.399963f*i;
                float x=r*Mathf.Cos(a), z=AxisZ+r*Mathf.Sin(a);
                taps[2*i]=new Vector3(x,GlassY,z);
                taps[2*i+1]=new Vector3(-x,GlassY,z);
            }
            return taps;
        }

        // 网格按 x、y、z 递增，负方向的边已由前一个格子记录。双面射线
        // 防止薄帘、柜门和墙面恰好夹在 0.5 m 采样点之间而导通扩散。
        static void Edge(byte[] stop,int k,int axis,Vector3 p,Vector3 dir)
        {
            if(!Physics.Raycast(p,dir,.5f))return;
            stop[k]|=(byte)(2<<axis);
            stop[k+offset[axis+1]]|=(byte)(1<<axis);
        }

        public static Sample Read(Vector3 p,int k,byte[] stop,bool occupied,(Vector3 point,float range,float power)[] lights)
        {
            Edge(stop,k,0,p,Vector3.right);
            Edge(stop,k,2,p,Vector3.up);
            Edge(stop,k,4,p,Vector3.forward);
            float h=GlassY-p.y, r2=Sq(p.x)+Sq(p.z-AxisZ);
            if(h<=0 || r2>Sq(7.5f) || (p.y<FloorY && r2>Sq(1.12f)))
            {
                stop[k]=63;
                return new Sample{solid=1};
            }

            // 玻璃本身透射。终点仅退 2 mm，保留其下真实的辐条、铜结、肋和家具。
            // 1.04 m 净孔至地坪扩展为 1.60 m 半亮半径，外圈只算宽角散射。
            float radius=Mathf.Lerp(Radius,1.60f,h/(GlassY-FloorY));
            float edge=Sat(.5f+(radius-Mathf.Sqrt(r2))/.68f);
            int count=edge>0 ? pane.Length : 8, visible=0;
            for(int i=0;i<count;i++)
            {
                var to=pane[i]-p;
                if(!Physics.Raycast(p,to,to.magnitude-.002f))visible++;
            }
            float transmission=.82f*visible/count;
            float beam=transmission*edge*edge*(3-2*edge);
            float diffuse=transmission*h/Mathf.Sqrt(Sq(h)+r2)/(1+.10f*(Sq(h)+r2));
            // 把照到实体附近的能量注入原扩散器。向下半格命中铜栅/石板才有地面反弹，
            // 井孔不充当反光面。侧向贴面的热色由可见火芯决定。
            bool near=occupied || stop[k]!=0;
            float sky=diffuse*(near ? 1f : .65f)+((stop[k]&4)!=0 ? .32f*beam : 0);
            float fire=0;
            foreach(var light in lights)
            {
                var to=light.point-p;
                float d2=to.sqrMagnitude;
                if(d2>=Sq(light.range))continue;
                if(d2>.01f && Physics.Raycast(p,to,Mathf.Sqrt(d2)-.08f))continue;
                fire+=light.power*Sq(1-d2/Sq(light.range))/(1+.67f*d2);
            }
            return new Sample{red=1-Mathf.Exp(-fire*(near ? .63f : .18f)),
                sky=1-Mathf.Exp(-sky),shaft=beam,solid=occupied?1:0};
        }
    }

    public static void Prepare()
    {
        Directory.CreateDirectory(Root);
        AssetDatabase.Refresh();
        if(!AssetDatabase.LoadAssetAtPath<Texture2D>(Grain)) MakeGrain();
        if(!AssetDatabase.LoadAssetAtPath<Texture3D>(BedroomLightBake.PathName)||!AssetDatabase.LoadAssetAtPath<Texture3D>(Map)||!AssetDatabase.LoadAssetAtPath<Texture3D>(Wear)||AssetDatabase.LoadAssetAtPath<Texture3D>(Wear).graphicsFormat!=UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm||Array.IndexOf(Environment.GetCommandLineArgs(),"-bakeVault")>=0) Bake();
    }
    [MenuItem("圆环境/重算房间辐照体缓存（请先保存场景）")]
    public static void Bake()=>BakeInternal(false);

    [MenuItem("圆环境/R01 / 重烘宗座宫天光与反弹光")]
    public static void BakePalace()
    {
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        var setup=EditorSceneManager.GetSceneManagerSetup();
        try { BakeInternal(true); }
        finally { if(!Application.isBatchMode && setup.Length>0 && setup.All(x=>!string.IsNullOrEmpty(x.path)))EditorSceneManager.RestoreSceneManagerSetup(setup); }
    }

    static void BakeInternal(bool palace)
    {
        Directory.CreateDirectory(Root);
        var clock=System.Diagnostics.Stopwatch.StartNew();
        var level=LevelD.Load(AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/新地编/data.json"));
        var src=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/新地编/整座神殿.fbx");
        if(src==null) throw new FileNotFoundException("请先准备共用 FBX");
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var temple=(GameObject)PrefabUtility.InstantiatePrefab(src);
        EnvAssembler.Retire(temple);
        var panes=Enumerable.Range(0,15).Select(_=>new List<Pane>()).ToArray();
        int oldBedroomPanes=0;
        var trace=new System.Text.StringBuilder();
        foreach(Transform room in temple.transform)
        {
            int rid=int.Parse(room.name.Substring(1,2))-1;
            foreach(var r in room.GetComponentsInChildren<MeshRenderer>())
            {
                if(!r.sharedMaterial) continue;
                var n=r.sharedMaterial.name;
                var box=r.bounds;
                if(n.EndsWith("窗")||n=="玫瑰"||r.name.Contains("玻璃"))
                {
                    if(rid==0){oldBedroomPanes++;continue;}
                    panes[rid].Add(new Pane{rect=box,rose=n=="玫瑰"});
                    trace.AppendLine($"{rid+1} {n} {r.name} {box.center:F2} {box.size:F2}");
                    continue;
                }
                if(box.size.sqrMagnitude<2.25f || n=="星穹" || n=="水" || n=="暗渠水" || n=="灯火" || n=="火苗" || r.name.Contains("花格")||r.name.Contains("烛丛")||r.name.Contains("地毯")||r.name.Contains("旗帜")||r.name.Contains("圣毯"))continue;
                var mesh=r.GetComponent<MeshFilter>().sharedMesh;
                if(mesh && mesh.vertexCount>=3) r.gameObject.AddComponent<MeshCollider>().sharedMesh=mesh;
            }
        }
        EnvAssembler.Mount(temple,true);
        Vector3[] accents=null;
        if(palace)accents=PalaceAssembly.MountLightGeometry(temple.transform.Cast<Transform>().Single(r=>r.name.StartsWith("R01_")));
        else File.WriteAllText("glass-bounds.txt",trace.ToString());
        var lights=palace?RoomLights.PalaceBakeLights():Bedroom.flames;
        Physics.SyncTransforms();
        var cells=new Sample[Count];
        var active=new List<int>(480000);
        var membership=new byte[Count];
        var bedroomStops=new byte[Count];
        float grillePeak=0;
        var lamps=level.rooms.Select(r=>level.lights.Where(q=>q.code==r.code).ToArray()).ToArray();
        int totalPanes=panes.Sum(p=>p.Count);
        if(totalPanes<12) throw new InvalidDataException("窗洞输入缺失");
        var small=Vector3.one*.177f;
        bool old=Physics.queriesHitBackfaces;
        Physics.queriesHitBackfaces=true;
        try {
            if(palace){
                foreach(var lamp in lights) Debug.Log($"PALACE_LIGHT {lamp.point:F3} range={lamp.range} power={lamp.power}");
                BedroomLightBake.Bake(lights,Root+"PalaceBounce.asset",accents);
            }
            else Bedroom.BakeLocal();
            for(int z=1;z<D-1;z++)
            for(int y=1;y<H-1;y++)
            for(int x=1;x<W-1;x++)
            {
                var p=origin+new Vector3(x+.5f,y+.5f,z+.5f)*.5f;
                int rid=level.Where(p);
                if(rid<0 || (palace && rid!=0))continue;
                int ix=Index(x,y,z);
                active.Add(ix);
                membership[ix]=(byte)(rid+1);
                float sun=0,sky=0,lum=0;
                bool occupied=Physics.CheckBox(p,small);
                if(rid==0)
                {
                    var s=Bedroom.Read(p,ix,bedroomStops,occupied,lights);
                    cells[ix]=s;
                    if(p.y==13.25f && Sq(p.x)+Sq(p.z+8.5f)<1)grillePeak=Mathf.Max(grillePeak,s.shaft);
                    continue;
                }
                foreach(var f in lamps[rid])
                {
                    var v=new Vector3(f.x,f.z+.10f,f.y)-p;
                    float r2=v.sqrMagnitude;
                    if(r2>25)continue;
                    float k=f.kind=="hearth"?1.85f:f.kind=="chand"?1.45f:f.kind=="lamp"?1.15f:f.kind=="cluster"?1f:f.kind=="wick"?.31f:.60f;
                    float t=k*(.35f+.65f*Mathf.Min(f.k,1.6f))*Sq(1-r2*.04f)/(1+r2*.67f);
                    if(t>.012f&&r2>.4f&&Physics.Raycast(p,v,Mathf.Sqrt(r2)-.26f))t*=.085f;
                    lum+=t;
                }
                foreach(var win in panes[rid])
                {
                    var b=win.rect;
                    var dif=b.ClosestPoint(p)-p;
                    float r2=dif.sqrMagnitude;
                    bool greatWindow=rid==5 && b.center.z<-117.8f;
                    if(r2>(greatWindow?1050f:300f))continue;
                    float area=Mathf.Max(b.size.x*b.size.y,Mathf.Max(b.size.y*b.size.z,b.size.x*b.size.z));
                    float k=Mathf.Min(area*.19f+1.4f,10);
                    float v=.81f*k/(k+r2)*Sq(Sat(1-r2/(greatWindow?1050f:300f)));
                    if(v>.025f && r2>.16f && Physics.Raycast(p,dif,Mathf.Sqrt(r2)-.34f))v*=.06f;
                    sky+=v;
                    bool alongX=b.size.x<b.size.z;
                    var q=b.center;
                    float h=alongX?Mathf.Abs(q.x-p.x):Mathf.Abs(q.z-p.z);
                    // Only a splayed aperture can throw a patch. Its own lintel, jambs
                    // and the real bench, column and stair meshes stop the transfer.
                    if(h>(greatWindow?29:17)||q.y<p.y-.2f)continue;
                    if(greatWindow) {q.x=p.x-h*HolyAir.Clerestory.x;q.y=p.y-h*HolyAir.Clerestory.y;}
                    else if(rid==6) {
                        var mid=new Vector3(0,q.y,-124.5f);
                        var axis=(b.center-mid).normalized;
                        float distance=Vector3.Dot(b.center-p,axis);
                        if(distance<0 || distance>8.5f)continue;
                        q=p+axis*distance+Vector3.up*(distance*.70f);
                    }
                    else if(alongX) {
                        float slope=rid==1?.68f:rid==4?.50f:.75f;
                        q.z=p.z-h*(rid==4?-.175f:rid==1?-.075f:.20f);
                        q.y=p.y+h*slope;
                    }
                    else {q.x=p.x+h*(rid==11?-.055f:.055f);q.y=p.y+h*(rid==11?.46f:.589f);}
                    float dist=alongX?Mathf.Abs(q.z-b.center.z):Mathf.Abs(q.x-b.center.x);
                    float width=alongX?b.extents.z:b.extents.x;
                    float mask=Sat((width-dist+.38f)*1.35f)*Sat((b.extents.y-Mathf.Abs(q.y-b.center.y)+.32f)*1.3f);
                    if(win.rose)mask*=Sat(2.6f-((q-b.center).sqrMagnitude*.139f));
                    if(mask<.001f)continue;
                    Vector3 to=q-p;
                    if(!Physics.Raycast(p,to,Mathf.Max(.02f,to.magnitude-.42f)))sun=Mathf.Max(sun,mask*Sat(1.12f-h*(greatWindow?.012f:.041f)));
                }
                if(rid==10&&p.y>-.6f) {
                    bool open=!Physics.Raycast(p,Vector3.up,15f);
                    sky+=open?.66f:.12f;
                    if(!Physics.Raycast(p,new Vector3(.7f,.8f,-.36f),23f))sun=Mathf.Max(sun,.78f);
                }
                // R14 保留独立的井底入射，不能从 R01 的铜栅跨层扩散。
                if(rid==13&&Mathf.Abs(p.z+8.5f)<6) {
                    float r=Sq(p.x)+Sq(p.z+8.5f);
                    sky+=.8f/(1+r*.33f);
                    sun=Mathf.Max(sun,.54f*Sat((4-r)*.36f));
                }
                cells[ix]=new Sample{red=1-Mathf.Exp(-lum*1.33f),sky=1-Mathf.Exp(-sky*1.05f),shaft=sun,solid=occupied?1:0};
            }
        } finally {Physics.queriesHitBackfaces=old;}
        if(oldBedroomPanes>0)Debug.LogWarning($"R01 烘焙排除 {oldBedroomPanes} 个残留侧窗，请核对旧件移除清单。");
        Debug.Log($"R01 Oculus | grille B peak={grillePeak:F3}");
        if(grillePeak<=0)Debug.LogError("R01 铜栅上方天光全黑，请检查 OculusGlass 碰撞排除和 RoseLeadwork。");
        var ids=active.ToArray();
        var a=(Sample[])cells.Clone();
        var b2=new Sample[Count];
        // Jacobi diffusion over open cells, separated by floor, room and wall.
        // Exposure and reflected firelight stay independent when the hour changes.
        for(int step=0;step<26;step++)
        {
            int pass=step;
            Parallel.For(0,(ids.Length+2047)/2048,block=>{
                int last=Math.Min(ids.Length,block*2048+2048);
                for(int j=block*2048;j<last;j++) {
                    int k=ids[j];
                    float ar=0,ag=0,ab=0,free=0;
                    int stop=membership[k]==1 ? bedroomStops[k] : 0;
                    for(int side=0;side<offset.Length;side++) {
                        if((stop & (1<<side))!=0)continue;
                        int n=k+offset[side];
                        if(membership[n]!=membership[k])continue;
                        float tr=1-.93f*cells[n].solid;
                        ar+=tr*a[n].red;ag+=tr*a[n].sky;ab+=tr*a[n].shaft;free+=tr;
                    }
                    Sample s=cells[k];
                    b2[k]=new Sample{
                        red=.072f*s.red+ar*(.915f/6),
                        sky=.064f*s.sky+ag*(.932f/6),
                        shaft=membership[k]==1 ? s.shaft : pass<2 ? .74f*s.shaft+ab*(.26f/6) : a[k].shaft,
                        solid=free/6
                    };
                }
            });
            (a,b2)=(b2,a);
        }
        var pixels=new Color32[Count];
        byte Pack(float v)=>(byte)Mathf.RoundToInt(255*Sat(v));
        foreach(int k in ids){
            var q=a[k];var s=cells[k];
            pixels[k]=new Color32(Pack(Mathf.Sqrt(.30f*s.red+.83f*q.red)),Pack(Mathf.Sqrt(.21f*s.sky+.89f*q.sky)),Pack(q.shaft),Pack(q.solid));
        }
        // Extend the outermost texel only into unused space at a room boundary.
        foreach(int k in ids)foreach(int d in offset)if(membership[k+d]==0)pixels[k+d]=pixels[k];
        if(palace){
            // Aligned with the fine grid: lower corner (-8,12.5,-16.5), 16 x 13 x 16 metres.
            if(grillePeak<=0||ids.Length<4000)throw new InvalidDataException("R01 light volume empty or skylight blocked");
            const int nx=32,ny=26,nz=32;
            var cropped=new Color32[nx*ny*nz];
            for(int z=0;z<nz;z++)for(int y=0;y<ny;y++)
                Array.Copy(pixels,Index(20,49+y,235+z),cropped,nx*(y+ny*z),nx);
            var volume=new Texture3D(nx,ny,nz,UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm,UnityEngine.Experimental.Rendering.TextureCreationFlags.None)
                {wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Bilinear,name="PalaceVault"};
            volume.SetPixels32(cropped);
            volume.Apply(false,true);
            Save(volume,Root+"PalaceVault.asset");
            Debug.Log($"PALACE_BAKED cells={ids.Length} peak={grillePeak:F3} seconds={clock.Elapsed.TotalSeconds:F2}");
            UnityEngine.Object.DestroyImmediate(temple);
            return;
        }
        var map=new Texture3D(W,H,D,UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm,UnityEngine.Experimental.Rendering.TextureCreationFlags.None){wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Bilinear,name="VaultRadiance"};
        map.SetPixels32(pixels);map.Apply(false,true);
        Save(map,Map);
        TraceTraffic(level,membership);
        Debug.Log($"RADIANCE baked {ids.Length} cells | {totalPanes} apertures | {clock.Elapsed.TotalSeconds:F2} s");
        UnityEngine.Object.DestroyImmediate(temple);
    }
    // Each polyline is in the approved level file. Accumulate shoe wear
    // around its crossings without marking a floor directly above another.
    static void TraceTraffic(LevelD level,byte[] membership)
    {
        var traffic=new float[Count];
        foreach(var path in level.paths)
        {
            float[] pt=path.p;
            Vector3 Foot(int k)=>new Vector3(pt[k],pt[k+2],-pt[k+1]);
            for(int k=3;k<pt.Length;k+=3)
            {
                Vector3 a=Foot(k-3),b=Foot(k),line=b-a;
                float len=line.magnitude;
                if(len<.02f)continue;
                int count=Mathf.CeilToInt(len*4);
                for(int i=0;i<count;i++)
                {
                    Vector3 at=a+line*((i+.5f)/count);
                    Vector3 grid=(at-origin)*2;
                    int gx=Mathf.FloorToInt(grid.x),gy=Mathf.FloorToInt(grid.y),gz=Mathf.FloorToInt(grid.z);
                    for(int z=Mathf.Max(0,gz-3);z<=Math.Min(D-1,gz+3);z++)
                    for(int y=Mathf.Max(0,gy-2);y<=Math.Min(H-1,gy+2);y++)
                    for(int x=Mathf.Max(0,gx-3);x<=Math.Min(W-1,gx+3);x++)
                    {
                        Vector3 d=origin+new Vector3(x+.5f,y+.5f,z+.5f)*.5f-at;
                        float weight=Mathf.Exp(-2.85f*(d.x*d.x+d.z*d.z)-6.2f*d.y*d.y);
                        traffic[Index(x,y,z)]+=weight*len/count;
                    }
                }
            }
        }
        // One interpolated texture, one read per surface. R = traffic,
        // G = accumulated moisture, B/A = soft return from the surrounding
        // warm / cool facing. Overlapping threads must never stack energy.
        var channel=new Color32[Count];
        byte Quant(float x)=>(byte)Mathf.RoundToInt(255*Sat(x));
        for(int i=0;i<Count;i++) channel[i]=new Color32(Quant(traffic[i]*1.13f),0,0,0);
        void Gather(Vector3 centre,Vector3 radius,float amber,float blue,bool salt=false)
        {
            Vector3 grid=(centre-origin)*2;
            int gx=Mathf.FloorToInt(grid.x),gy=Mathf.FloorToInt(grid.y),gz=Mathf.FloorToInt(grid.z);
            int rx=Mathf.CeilToInt(radius.x*4.0f),ry=Mathf.CeilToInt(radius.y*4.0f),rz=Mathf.CeilToInt(radius.z*4.0f);
            Vector3 inv=new(1/radius.x,1/radius.y,1/radius.z);
            for(int z=Math.Max(0,gz-rz);z<=Math.Min(D-1,gz+rz);z++)
            for(int y=Math.Max(0,gy-ry);y<=Math.Min(H-1,gy+ry);y++)
            for(int x=Math.Max(0,gx-rx);x<=Math.Min(W-1,gx+rx);x++)
            {
                Vector3 d=origin+new Vector3(x+.5f,y+.5f,z+.5f)*.5f-centre;
                float q=Vector3.Scale(d,inv).sqrMagnitude;
                if(q>=4)continue;
                int k=Index(x,y,z);
                float weight=Sq(1-q*.25f)/(1+q);
                Color32 cell=channel[k];
                if(salt)cell.g=Math.Max(cell.g,Quant(1.59f*Mathf.Exp(-4.3f*d.sqrMagnitude)));
                // 仅 R01 的暖冷反弹改由 _YVault 提供；脚印、潮痕和邻室维持原样。
                if(membership[k]!=1)
                {
                    cell.b=Math.Max(cell.b,Quant(amber*weight));
                    cell.a=Math.Max(cell.a,Quant(blue*weight));
                }
                channel[k]=cell;
            }
        }
        int anchors=0;
        foreach(var (c,damp) in EnvAssembler.WallFittings())
        {
            bool below=c.y<-.5f;
            Gather(c,new Vector3(1.44f,1.86f,1.42f),damp?.18f:.53f,below?.98f:damp?.62f:.47f,damp);
            ++anchors;
        }
        Debug.Log("WALL RETURN fittings="+anchors+" | wear, moisture, ochre, vault");
        var tex=new Texture3D(W,H,D,UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm,
            UnityEngine.Experimental.Rendering.TextureCreationFlags.None) {name="FootTraffic",wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Bilinear};
        tex.SetPixels32(channel);
        tex.Apply(false,true);
        Save(tex,Wear);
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
