using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.TextCore.LowLevel;
using UnityEngine.TextCore.Text;
using UnityEngine.UI;
using Object = UnityEngine.Object;

// 只在系统字库不含中文时使用。直接从随包文件取字，避免将路径当作已安装字体的名称。
public sealed class TempleGlyphs : IDisposable
{
    const int SampleSize=48;
    const int Padding=3;
    const int CacheLimit=512;
    readonly Dictionary<char,Mark> marks=new Dictionary<char,Mark>();
    readonly Dictionary<Layout,Run> cache=new Dictionary<Layout,Run>();
    Texture2D atlas;
    Material ink;
    int nextId;
    public Font Plaque { get; private set; }

    struct Mark
    {
        public float left,top,width,height,advance;
        public float u0,v0,u1,v1;
    }

    public TempleGlyphs(string absolutePath,string repertoire)
    {
        if(string.IsNullOrEmpty(absolutePath) || !Path.IsPathRooted(absolutePath) || !File.Exists(absolutePath))
            throw new FileNotFoundException("找不到随包字库",absolutePath);
        var chars=new HashSet<char>();
        foreach(char c in (repertoire??"")+" ?□\u3000")
            if(!char.IsControl(c)&&!char.IsSurrogate(c)&&c!='\ufeff')chars.Add(c);
        var wanted=new char[chars.Count];
        chars.CopyTo(wanted);
        Array.Sort(wanted);
        int w=1024,h=1024;
        while((long)w*h<(long)chars.Count*55*55)
        {
            if(w==h)w*=2;
            else h*=2;
        }
        if(w>SystemInfo.maxTextureSize || h>SystemInfo.maxTextureSize)
            throw new InvalidOperationException("字表超出当前图形设备可容纳的范围");
        FontAsset asset=null;
        try
        {
            asset=FontAsset.CreateFontAsset(absolutePath.Replace('\\','/'),0,SampleSize,Padding,
                GlyphRenderMode.SMOOTH_HINTED,w,h);
            if(!asset)throw new InvalidDataException("无法打开随包字库");
            asset.isMultiAtlasTexturesEnabled=false;
            asset.TryAddCharacters(new string(wanted),out string missing,false);
            if(!string.IsNullOrEmpty(missing))Debug.LogWarning("字库缺字或图集未能容纳 "+missing);
            var source=asset.atlasTexture;
            if(!source || source.width==0 || source.format!=TextureFormat.Alpha8)
                throw new InvalidDataException("未能取得中文 Alpha8 字形图集");
            w=source.width; h=source.height;
            var plate=new List<CharacterInfo>(chars.Count);
            // 字模按单字居中。竖排每个 TextMesh 使用一个字，行距由告示牌自己设置。
#pragma warning disable CS0618
            foreach(var c in asset.characterTable)
#pragma warning restore CS0618
            {
                var glyph=c.glyph;
                if(c.unicode>char.MaxValue || glyph==null || glyph.atlasIndex!=0)continue;
                char code=(char)c.unicode;
                var box=glyph.glyphRect;
                var m=glyph.metrics;
                int pad=box.width>0 && box.height>0?1:0;
                int x=box.x-pad, y=box.y-pad;
                int width=box.width+pad*2, height=box.height+pad*2;
                var mark=new Mark
                {
                    left=m.horizontalBearingX-pad,top=m.horizontalBearingY+pad,
                    width=width,height=height,advance=m.horizontalAdvance,
                    u0=(float)x/w, v0=(float)y/h, u1=(float)(x+width)/w, v1=(float)(y+height)/h
                };
                marks[code]=mark;
                int advance=Mathf.RoundToInt(mark.advance);
                var info=new CharacterInfo { index=code, advance=advance };
                info.minX=(advance-width)/2;
                info.maxX=info.minX+width;
                info.maxY=height/2;
                info.minY=info.maxY-height;
                info.uvBottomLeft=new Vector2(mark.u0,mark.v0);
                info.uvBottomRight=new Vector2(mark.u1,mark.v0);
                info.uvTopLeft=new Vector2(mark.u0,mark.v1);
                info.uvTopRight=new Vector2(mark.u1,mark.v1);
                plate.Add(info);
            }
            if(!marks.ContainsKey('?'))throw new InvalidDataException("缺少字形替代符");
            atlas=Thicken(source);
            var prototype=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            ink=new Material(prototype.material){name="戒文 · 随包字库",mainTexture=atlas};
            Plaque=new Font{ name="戒文单字",material=ink,characterInfo=plate.ToArray() };
        }
        catch {Dispose();throw;}
        finally
        {
            if(asset)
            {
                if(asset.material)Object.Destroy(asset.material);
                foreach(var t in asset.atlasTextures)if(t)Object.Destroy(t);
                Object.Destroy(asset);
            }
        }
    }

    // 可变字重字库经旧版 TextCore 取出时为细体，略加边缘覆盖并生成小字号所需的 mip 层。
    static Texture2D Thicken(Texture2D source)
    {
        int w=source.width,h=source.height;
        var result=new Texture2D(w,h,TextureFormat.Alpha8,true,true)
        {
            name="中文备用图集",wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Trilinear
        };
        byte[] pixels=source.GetRawTextureData();
        var alpha=new byte[w*h];
        for(int y=1;y<h-1;++y)
        {
            int start=y*w+1;
            for(int i=start;i<start+w-2;++i)
            {
                int adjacent=Math.Max(Math.Max(pixels[i-1],pixels[i+1]),Math.Max(pixels[i-w],pixels[i+w]));
                alpha[i]=(byte)Math.Min(255, (pixels[i]*302+adjacent*101)>>8);
            }
        }
        result.SetPixelData(alpha,0);
        result.Apply(true,true);
        return result;
    }
    public bool Has(char c)=>c=='\n'||c=='\r'||c=='\t'||marks.ContainsKey(c);
    Mark Glyph(char c)
    {
        if(marks.TryGetValue(c,out var value))return value;
        if(c=='\t')return new Mark{advance=SampleSize*2};
        return marks.TryGetValue('□',out var square)?square:marks['?'];
    }

    readonly struct Layout:IEquatable<Layout>
    {
        public readonly string text;
        public readonly int width,height,px;
        public readonly TextAnchor align;
        public Layout(string text,int width,int height,int px,TextAnchor align)
        {
            this.text=text;this.width=width;this.height=height;this.px=px;this.align=align;
        }
        public bool Equals(Layout other)=>px==other.px && width==other.width && height==other.height
            && align==other.align && text==other.text;
        public override bool Equals(object other)=>other is Layout key && Equals(key);
        public override int GetHashCode()
        {
            unchecked {return (((text.GetHashCode()*397+px)*397+width)*397+height)*31+(int)align;}
        }
    }

    public int Draw(TempleCanvas canvas,string text,Rect rect,int px,Color color,TextAnchor align)
    {
        if(!atlas || string.IsNullOrEmpty(text) || px<=0)return 0;
        var key=new Layout(text,Mathf.Max(1,Mathf.RoundToInt(rect.width)),Mathf.Max(1,Mathf.RoundToInt(rect.height)),px,align);
        if(!cache.TryGetValue(key,out var run))
        {
            // 画布可能稍后才请求网格。每次排版都保留独立数据，不能覆盖上一个控件的行表。
            if(cache.Count>=CacheLimit)cache.Clear();
            cache[key]=run=new Run(this,key,++nextId);
        }
        if(rect.width>0 && rect.height>0 && color.a>0)
            canvas.GlyphRun(atlas,rect,run.id,run.build,color);
        return run.height;
    }

    sealed class Run
    {
        readonly TempleGlyphs font;
        readonly Layout layout;
        readonly float scale,step;
        readonly List<Line> lines=new List<Line>(2);
        public readonly int id,height;
        public readonly Func<VertexHelper,bool> build;
        struct Line
        {
            public int start,end;
            public float width;
        }
        public Run(TempleGlyphs font,Layout layout,int number)
        {
            this.font=font;this.layout=layout;
            id=number;build=Fill;
            scale=(float)layout.px/SampleSize;
            step=layout.px*1.25f;
            Wrap();
            height=Mathf.CeilToInt(layout.px+step*(lines.Count-1));
        }

        static bool Word(char c)=>(c>='0'&&c<='9')||(c>='a'&&c<='z')||(c>='A'&&c<='Z')||c=='_'||c=='-';
        static bool Break(char left,char right)
        {
            if(Word(left)&&Word(right))return false;
            return "（《「『【〔“‘([{".IndexOf(left)<0 && "，。？！：；、）》」』】〕”’…,.!?;:)]}".IndexOf(right)<0;
        }

        void Wrap()
        {
            string text=layout.text;
            float width=0,priorWidth=0;
            int start=0,legal=-1;
            int i=0;
            while(i<text.Length)
            {
                char c=text[i];
                if(c=='\n'||c=='\r')
                {
                    lines.Add(new Line{start=start,end=i,width=width});
                    if(c=='\r' && i+1<text.Length && text[i+1]=='\n')++i;
                    start=++i;width=0;legal=-1;
                    continue;
                }
                if(i>start && Break(text[i-1],c)){legal=i;priorWidth=width;}
                float advance=font.Glyph(c).advance*scale;
                if(i>start && width+advance>layout.width+.01f)
                {
                    if(legal>start){i=legal;width=priorWidth;}
                    lines.Add(new Line{start=start,end=i,width=width});
                    while(i<text.Length && text[i]==' ')i++;
                    start=i;width=0;legal=-1;
                    continue;
                }
                width+=advance;i++;
            }
            lines.Add(new Line{start=start,end=i,width=width});
        }

        bool Fill(VertexHelper mesh)
        {
            if(!font.atlas)return false;
            int horizontal=(int)layout.align%3,vertical=(int)layout.align/3;
            float y=Mathf.Round((layout.height-height)*.5f*vertical+layout.px*.87f);
            foreach(var line in lines)
            {
                float x=Mathf.Round((layout.width-line.width)*.5f*horizontal);
                for(int i=line.start;i<line.end;++i)
                {
                    var glyph=font.Glyph(layout.text[i]);
                    if(glyph.width>0&&glyph.height>0)Quad(mesh,glyph,x,y);
                    x+=glyph.advance*scale;
                }
                y+=step;
            }
            return mesh.currentVertCount>0;
        }
        void Quad(VertexHelper mesh,Mark glyph,float x,float y)
        {
            float left=x+glyph.left*scale,top=y-glyph.top*scale;
            float w=glyph.width*scale,h=glyph.height*scale;
            float x0=Mathf.Max(0,left),x1=Mathf.Min(layout.width,left+w);
            float y0=Mathf.Max(0,top),y1=Mathf.Min(layout.height,top+h);
            if(x1<=x0||y1<=y0)return;
            float u0=Mathf.Lerp(glyph.u0,glyph.u1,(x0-left)/w);
            float u1=Mathf.Lerp(glyph.u0,glyph.u1,(x1-left)/w);
            float v0=Mathf.Lerp(glyph.v1,glyph.v0,(y0-top)/h);
            float v1=Mathf.Lerp(glyph.v1,glyph.v0,(y1-top)/h);
            int start=mesh.currentVertCount;
            var white=new Color32(255,255,255,255);
            mesh.AddVert(new Vector3(x0,-y0),white,new Vector2(u0,v0));
            mesh.AddVert(new Vector3(x1,-y0),white,new Vector2(u1,v0));
            mesh.AddVert(new Vector3(x1,-y1),white,new Vector2(u1,v1));
            mesh.AddVert(new Vector3(x0,-y1),white,new Vector2(u0,v1));
            mesh.AddTriangle(start,start+1,start+2);
            mesh.AddTriangle(start,start+2,start+3);
        }
    }
    public void Dispose()
    {
        cache.Clear();
        marks.Clear();
        if(Plaque)Object.Destroy(Plaque);
        if(ink)Object.Destroy(ink);
        if(atlas)Object.Destroy(atlas);
        Plaque=null;
        ink=null;
        atlas=null;
    }
}
