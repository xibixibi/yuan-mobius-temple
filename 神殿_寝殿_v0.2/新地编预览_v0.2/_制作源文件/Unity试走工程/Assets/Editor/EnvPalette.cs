using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;

// Colour and painted panels have sRGB mips. Tangent slopes, roughness and AO stay unmodified.
class EnvironmentTextureImport : AssetPostprocessor
{
    void OnPreprocessTexture()
    {
        if (!assetPath.StartsWith("Assets/Environment/")) return;
        var i=(TextureImporter)assetImporter;
        bool panel=assetPath.Contains("/Fresco/");
        bool nra=assetPath.EndsWith("_NRA.png");
        i.textureType=TextureImporterType.Default;
        i.sRGBTexture=!nra;
        i.alphaSource=nra?TextureImporterAlphaSource.FromInput:TextureImporterAlphaSource.None;
        i.alphaIsTransparency=false;i.isReadable=false;
        i.wrapMode=panel?TextureWrapMode.Clamp:TextureWrapMode.Repeat;
        i.mipmapEnabled=true;i.anisoLevel=6;i.filterMode=FilterMode.Trilinear;
        i.npotScale=TextureImporterNPOTScale.ToNearest;
        i.maxTextureSize=2048;
        i.textureCompression=TextureImporterCompression.CompressedHQ;
        i.compressionQuality=65;
    }
}
static class EnvPalette
{
    const string Root="Assets/Environment/";
    const string MatDir="Assets/新地编/材质/";
    static readonly Dictionary<string,Material> library=new();
    static readonly Dictionary<string,Vector4> mean=new();
    // Linear albedos of the original materials. The colour picker and .mat files store sRGB.
    readonly struct Finish
    {
        public readonly Color c;public readonly int mode;public readonly float gloss;
        public Finish(int mode,float r,float g,float b,float gloss=.23f){this.mode=mode;c=new Color(r,g,b,1);this.gloss=gloss;}
    }
    static readonly Dictionary<string,Finish> table=new(){
        ["Runner"]=new(6,.205f,.022f,.031f,.145f),["PassageRunner"]=new(6,.159f,.018f,.026f,.15f),
        ["Statuary"]=new(2,.611f,.542f,.461f,.29f),
        ["Ashlar"]=new(2,.38f,.329f,.286f),["Ivory"]=new(2,.595f,.51f,.394f),["Marble"]=new(2,.66f,.592f,.508f,.46f),
        ["Basalt"]=new(2,.086f,.078f,.093f),["Verdant"]=new(2,.044f,.083f,.076f,.45f),["Plaster"]=new(2,.56f,.475f,.402f,.14f),
        ["Midnight"]=new(2,.023f,.046f,.136f,.16f),["Earth"]=new(12,.293f,.129f,.082f),
        ["Oak"]=new(4,.202f,.106f,.063f),["Walnut"]=new(13,.124f,.065f,.043f,.395f),
        ["Ebony"]=new(13,.053f,.034f,.027f,.42f),["Honey"]=new(4,.35f,.179f,.063f),
        ["Bark"]=new(4,.149f,.081f,.051f),["Leather"]=new(3,.17f,.054f,.03f,.33f),
        ["Gilt"]=new(16,.825f,.427f,.096f,.54f),["BrightGold"]=new(16,.98f,.630f,.221f,.74f),
        ["Bronze"]=new(8,.405f,.206f,.078f,.38f),["Brass"]=new(16,.74f,.410f,.122f,.48f),
        ["Copper"]=new(16,.675f,.222f,.111f,.49f),["Iron"]=new(8,.115f,.106f,.101f,.36f),
        ["Silver"]=new(16,.692f,.687f,.645f,.66f),["Patina"]=new(8,.115f,.233f,.197f,.31f),
        ["Wine"]=new(10,.205f,.018f,.035f,.20f),["Scarlet"]=new(10,.368f,.027f,.022f,.21f),
        ["Indigo"]=new(10,.041f,.072f,.196f,.14f),["Linen"]=new(11,.51f,.392f,.268f,.13f),
        ["Pearl"]=new(10,.742f,.619f,.489f,.28f),["Cord"]=new(11,.382f,.234f,.12f,.11f),
        ["Parchment"]=new(3,.692f,.493f,.302f,.17f),["Ink"]=new(3,.024f,.014f,.011f,.10f),
        ["Wax"]=new(3,.632f,.465f,.247f,.37f),["Flame"]=new(3,1f,.48f,.12f,.09f)
    };
    public static void Reset(){library.Clear();mean.Clear();boardLUT=null;}
    // AD E07_02 e02d1a9019a7. Only the four named R01 mural materials
    // receive a private row; other rooms and all shared sources stay at zero.
    static readonly int[][] boardEdges={
        // Fresco01. Triplets = axis coordinate, minimum edge, maximum edge (1/10000).
        new int[]{5,4913,4975,14,4894,5007,40,4742,5156,81,4592,5338,148,4370,5622,242,4094,5917,376,3745,6295,551,3352,6699,752,2962,7078,981,2566,7533,1236,2176,7915,1478,1856,8221,1733,1565,8479,2002,1299,8799,2203,1117,8977,2418,943,9105,2687,753,9330,2955,571,9491,3224,422,9632,3493,295,9742,3761,186,9829,4030,109,9894,4299,47,9934,4500,0,9938,4917,22,9942,5911,55,9949,6985,55,9967,8060,66,9978,9404,73,9978,9976,69,9978},
        new int[]{0,5,9976,5000,5,9984,9000,5,9989,10000,5,9976},
        // Fresco05. Triplets = axis coordinate, minimum edge, maximum edge (1/10000).
        new int[]{75,4995,5184,80,4743,5205,90,4481,5241,150,4313,5435,213,4124,5635,325,3841,5965,475,3468,6333,675,3048,6779,900,2613,7219,1150,2209,7639,1425,1836,8033,1750,1438,8447,2000,1170,8709,2250,950,8930,2500,750,9124,2750,603,9286,3000,472,9412,3250,357,9544,3550,262,9654,3775,226,9706,4075,194,9769,4450,189,9806,5000,178,9822,5750,168,9848,6500,152,9827,7500,152,9827,8500,168,9822,9500,189,9837,9925,210,9832},
        new int[]{0,75,9910,5000,75,9927,9500,75,9925,10000,75,9910},
        // Fresco04. Triplets = axis coordinate, minimum edge, maximum edge (1/10000).
        new int[]{340,530,9683,362,497,9696,395,461,9702,515,435,9728,800,442,9732,1175,429,9719,1750,412,9696,2300,399,9689,3000,383,9693,3875,347,9693,4750,311,9683,5000,307,9679,5875,343,9666,7000,347,9679,8200,304,9670,9000,327,9689,9500,321,9715,9595,317,9686,9625,350,9657},
        new int[]{320,620,9610,458,398,9645,507,355,9650,546,332,9650,658,310,9655,981,300,9655,1505,315,9668,2126,290,9670,2682,285,9680,3304,270,9690,3991,262,9690,4874,272,9700,5725,265,9685,6215,282,9678,7066,285,9672,7818,278,9672,8276,270,9682,8865,290,9692,9388,305,9702,9519,312,9700,9601,328,9672,9650,335,9642,9699,392,9570,9750,500,9480},
        // Fresco03. Triplets = axis coordinate, minimum edge, maximum edge (1/10000).
        new int[]{210,156,9852,1275,159,9849,3625,166,9841,5000,166,9836,6000,169,9836,7625,174,9841,9500,169,9841,9680,164,9841},
        new int[]{160,250,9680,2174,248,9680,4477,240,9678,6293,230,9670,7342,220,9672,8954,210,9668,9850,210,9662},
    };
    static Texture2D boardLUT;
    static ushort EdgeValue(int[] line,int t,int column)
    {
        int i=0;
        while(i+3<line.Length && line[i+3]<t)i+=3;
        double v=line[i+column];
        if(i+3<line.Length && t>line[i])
            v+=(double)(line[i+3+column]-line[i+column])*(t-line[i])/(line[i+3]-line[i]);
        return checked((ushort)Math.Round(v*65535.0/10000,MidpointRounding.AwayFromZero));
    }
    static Texture2D BoardTexture()
    {
        if(boardLUT)return boardLUT;
        const int width=2001;
        const string path=MatDir+"Env_R01BoardLUT.asset";
        const UnityEngine.Experimental.Rendering.GraphicsFormat format=UnityEngine.Experimental.Rendering.GraphicsFormat.R16G16B16A16_UNorm;
        var pixels=new ushort[width*4*4];
        for(int row=0;row<4;row++)for(int x=0;x<width;x++)
        {
            int k=(row*width+x)*4;
            for(int c=0;c<4;c++)pixels[k+c]=EdgeValue(boardEdges[row*2+c/2],x*5,1+c%2);
            if(pixels[k]>=pixels[k+1] || pixels[k+2]>=pixels[k+3])
                throw new InvalidDataException($"R01 board bounds {row}/{x}");
        }
        var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        bool create=!tex;
        if(create)tex=new Texture2D(width,4,format,UnityEngine.Experimental.Rendering.TextureCreationFlags.None){name="R01BoardLUT"};
        if(tex.width!=width || tex.height!=4 || tex.mipmapCount!=1 || tex.graphicsFormat!=format || !tex.isReadable)
            throw new InvalidDataException("R01 board LUT requires linear RGBA16 without mips");
        tex.wrapMode=TextureWrapMode.Clamp;
        tex.filterMode=FilterMode.Bilinear;
        tex.anisoLevel=0;
        tex.SetPixelData(pixels,0);
        tex.Apply(false,false);
        if(create)AssetDatabase.CreateAsset(tex,path);
        else EditorUtility.SetDirty(tex);
        if(!AssetDatabase.Contains(tex))throw new InvalidDataException("R01 board LUT not persisted");
        Debug.Log("R01_BOARD_LUT rows=01,05,04,03 width=2001 RGBA16 linear");
        return boardLUT=tex;
    }
    static Material BoardMaterial(string name,int row)
    {
        string id="R01_Board_"+name;
        if(library.TryGetValue(id,out var old))return old;
        var source=Resolve(name);
        if(!source.HasProperty("_R01Board")||!source.HasProperty("_R01BoardLUT"))
            throw new InvalidDataException("R01 board properties missing on "+name);
        var table=BoardTexture();
        var copy=new Material(source){name=id};
        copy.SetTexture("_R01BoardLUT",table);
        if(copy.GetTexture("_R01BoardLUT")!=table)throw new InvalidDataException("R01 board texture missing on "+name);
        copy.SetFloat("_R01Board",row);
        AssetDatabase.CreateAsset(copy,MatDir+"Env_"+id+".mat");
        Debug.Log($"R01_BOARD_BIND {name} row={row}");
        return library[id]=copy;
    }
    static Vector4 Mean(string filename){
        if(mean.TryGetValue(filename,out Vector4 existing))return existing;
        var sample=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
        if(!ImageConversion.LoadImage(sample,File.ReadAllBytes(filename)))throw new IOException(filename);
        var all=sample.GetPixels32(); Color sum=Color.black;int num=0;
        for(int y=2;y<sample.height;y+=9)
        for(int x=2;x<sample.width;x+=9){Color c=all[y*sample.width+x];sum+=c.linear;num++;}
        UnityEngine.Object.DestroyImmediate(sample);
        return mean[filename]=new Vector4(sum.r/num,sum.g/num,sum.b/num,1);
    }
    public static void Layer(Material mat,string name,int mode)
    {
        if(!mat.HasProperty("_ScanParams"))return;
        (string scan,float tile,float amount,float relief,float rough) opt=mode switch {
            0 or 1=>("Limestone",2.18f,.84f,.81f,.64f),
            2 when name=="Plaster"||name.StartsWith("Fresco")||name=="Midnight"||name=="拱顶石"=>("Plaster",2.8f,.62f,.42f,.59f),
            2 when name=="Statuary"=>("Limestone",.73f,.21f,.16f,.24f),
            2 when name=="Marble"||name=="Verdant"=>("Limestone",1.72f,.46f,.19f,.25f),
            2=>("Limestone",1.63f,.54f,.47f,.46f),
            4 or 13=>("Oak",1.04f,mode==13?.61f:.81f,.56f,.37f),
            5 or 7 or 14 or 15=>("Slate",2.35f,.71f,.74f,.52f),
            6 or 11=>("Linen",.31f,.51f,.61f,.36f),
            10=>("Velvet",.31f,.46f,.41f,.20f),
            8 or 16=>("Bronze",.85f,mode==8?.50f:.31f,.28f,.25f),
            _=>("",0,0,0,0)};
        if(opt.scan=="")return;
        string stem=Root+"Surfaces/"+opt.scan;
        if(opt.scan=="Velvet"&&!File.Exists(stem+"_NRA.png"))stem=Root+"Surfaces/Linen";
        // Oxidation remains procedural on non-scanned alloys.
        if(opt.scan=="Bronze"&&!File.Exists(stem+"_NRA.png"))return;
        string file=stem+"_Albedo.jpg";
        var albedo=AssetDatabase.LoadAssetAtPath<Texture2D>(file);
        var packed=AssetDatabase.LoadAssetAtPath<Texture2D>(stem+"_NRA.png");
        if(!albedo || !packed)throw new FileNotFoundException("扫描材质缺少双通道资源 "+stem);
        mat.SetTexture("_ScanAlbedo",albedo);mat.SetTexture("_ScanNRA",packed);
        mat.SetVector("_ScanMean",Mean(file));
        mat.SetVector("_ScanParams",new Vector4(opt.tile,opt.amount,opt.relief,opt.rough));
    }
    // Different surface treatments on the same dyed yarn are a property
    // of the exported part, not a threshold on its colour or world height.
    public static Material ForModel(string name,string module,string mesh)
    {
        if(module=="03" && (mesh=="R01_S_MuralsNorthEast" || mesh=="R01_S_MuralsSouthWest"))
        {
            int row=name switch {"Fresco01"=>1,"Fresco05"=>2,"Fresco04"=>3,"Fresco03"=>4,_=>0};
            if(row!=0)return BoardMaterial(name,row);
        }
        if(name!="Wine" || !mesh.StartsWith("R01_"))return Resolve(name);
        int treatment=module=="42"?1:module=="04" && mesh.Contains("SilkRoof")?2:
            module=="04" && mesh.Contains("CeremonialThrow")?3:
            module=="04" && mesh.Contains("TuftedBack")?4:0;
        if(treatment==0)return Resolve(name);
        string key="R01_Weave"+treatment;
        if(library.TryGetValue(key,out var found))return found;
        var mat=new Material(Resolve(name)){name=key};
        mat.SetFloat("_R01Thread",treatment);
        AssetDatabase.CreateAsset(mat,MatDir+"Env_"+key+".mat");
        return library[key]=mat;
    }
    public static Material Resolve(string n)
    {
        if(library.TryGetValue(n,out var existing))return existing;
        int tissue=n switch {"Vein"=>0,"Membrane"=>1,"Fibre"=>2,_=>-1};
        string shader=n=="Oculus"||n=="HoistGlass"?"Yuan/Glass":tissue>=0?"Yuan/EnvironmentTissue":"Yuan/Stone";
        var sh=Shader.Find(shader);
        if(sh==null)throw new InvalidDataException("找不到着色器 "+shader);
        var m=new Material(sh){name=n};
        if(n=="Oculus"||n=="HoistGlass") m.SetFloat("_Mode",1);
        else if(tissue>=0) m.SetFloat("_Tissue",tissue);
        else{
            bool fresco=n.StartsWith("Fresco");
            var f=table[fresco?"Plaster":n];
            m.SetColor("_A",f.c.gamma);m.SetFloat("_Mode",f.mode);
            m.SetFloat("_Joint",0);m.SetFloat("_Smooth",f.gloss);
            m.SetFloat("_Metal",f.mode==16?.82f:f.mode==8?.59f:0);
            if(n=="Statuary")m.SetFloat("_Conservation",.54f);
            if(n=="Flame")m.SetFloat("_Emit",1);
            if(n=="Runner"||n=="PassageRunner")m.SetFloat("_Course",n=="Runner"?-2.9f:-1.4f);
            Layer(m,n,f.mode);
            if(fresco){
                string path=Root+"Fresco/"+n+".jpg";
                var image=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if(!image)throw new FileNotFoundException(path);
                var imp=(TextureImporter)AssetImporter.GetAtPath(path);
                imp.GetSourceTextureWidthAndHeight(out var w,out var h);
                m.SetTexture("_Fresco",image);m.SetFloat("_FrescoRatio",(float)w/h);
                m.SetFloat("_PanelRatio",.72f);
                m.SetFloat("_PigmentLift",n=="Fresco08"?.86f:0f);
            }
        }
        AssetDatabase.CreateAsset(m,MatDir+"Env_"+n+".mat");
        return library[n]=m;
    }
}
