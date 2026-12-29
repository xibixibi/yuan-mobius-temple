// Windows Imaging Component. Keep encoded sample values, with straight alpha.
using System;
using System.IO;
using System.Windows.Media;
using System.Windows.Media.Imaging;

public static class SurfacePack {
    sealed class Raster {
        public readonly int W, H, Step;
        public readonly PixelFormat Format;
        public readonly byte[] Bytes;
        public Raster(string path, int width=0, int height=0) {
            using (var file=File.OpenRead(path)) {
                var b=BitmapDecoder.Create(file, BitmapCreateOptions.PreservePixelFormat |
                    BitmapCreateOptions.IgnoreColorProfile, BitmapCacheOption.OnLoad).Frames[0];
                W=b.PixelWidth; H=b.PixelHeight; Format=b.Format;
                if (W<1 || H<1 || W>4096 || H>4096 || (width>0 && (W!=width || H!=height)))
                    throw new InvalidDataException("Unexpected dimensions: " + path);
                Step=Format.BitsPerPixel/8;
                Bytes=new byte[W*H*Step];
                b.CopyPixels(Bytes, W*Step, 0);
            }
        }

        // WIC stores 16-bit samples in native byte order. Quantize to nearest UNorm8.
        public void CopyChannel(byte[] bgra, int dst, int src) {
            int at=src;
            bool wide=Format==PixelFormats.Rgb48 || Format==PixelFormats.Rgba64 || Format==PixelFormats.Gray16;
            if (wide) at=2*src;
            else if (Format==PixelFormats.Bgr24 || Format==PixelFormats.Bgra32) at=2-src;
            else if (Format!=PixelFormats.Gray8 && Format!=PixelFormats.Rgb24)
                throw new InvalidDataException("Unsupported format: " + Format);
            if (at<0 || at+(wide?2:1)>Step) throw new InvalidDataException("Missing channel");
            for (int i=at, j=dst; j<bgra.Length; i+=Step, j+=4)
                bgra[j]=wide ? (byte)((Bytes[i]+256*Bytes[i+1]+128)/257) : Bytes[i];
        }
    }

    static byte[] Pack(int w, int h, string normal, string rough, string ao) {
        var n=new Raster(normal,w,h);
        var rgba=new byte[4*w*h]; // memory order BGRA, PNG file order RGBA
        n.CopyChannel(rgba,2,0);
        n.CopyChannel(rgba,1,1);
        new Raster(rough,w,h).CopyChannel(rgba,0,0);
        if (!String.IsNullOrEmpty(ao)) new Raster(ao,w,h).CopyChannel(rgba,3,0);
        else for (int i=3; i<rgba.Length; i+=4) rgba[i]=255;
        return rgba;
    }

    static byte[] Encode(int w, int h, byte[] bytes) {
        var b=BitmapSource.Create(w,h,96,96,PixelFormats.Bgra32,null,bytes,w*4);
        var encoder=new PngBitmapEncoder();
        encoder.Frames.Add(BitmapFrame.Create(b));
        using (var stream=new MemoryStream()) {
            encoder.Save(stream);
            // WIC tags new PNG files as sRGB. Keep only the mandatory RGBA
            // data chunks and their original CRCs. No transfer curve on NRA.
            byte[] src=stream.ToArray();
            using(var raw=new MemoryStream()) {
                raw.Write(src,0,8);
                for(int offset=8; offset<src.Length;) {
                    int length=checked(12+(src[offset]<<24)+(src[offset+1]<<16)+
                        (src[offset+2]<<8)+src[offset+3]);
                    if(length<12 || length>src.Length-offset) throw new InvalidDataException("PNG chunk");
                    if((src[offset+4]&32)==0) raw.Write(src,offset,length);
                    offset+=length;
                }
                return raw.ToArray();
            }
        }
    }

    // Mean absolute difference across a wrap divided by that at interior neighbours.
    static double Edge(Raster im, bool vertical, int c) {
        long edge=0, inside=0;
        int length=vertical ? im.H : im.W, lines=vertical ? im.W : im.H;
        int step=vertical ? im.W*im.Step : im.Step, line=vertical ? im.Step : im.W*im.Step;
        byte[] data=im.Bytes;
        for (int i=0; i<lines; ++i) {
            int start=i*line+c, last=start+(length-1)*step;
            edge+=Math.Abs(data[start]-data[last]);
            for (int k=start; k<last; k+=step) inside+=Math.Abs(data[k]-data[k+step]);
        }
        return inside==0 ? (edge==0 ? 0 : Double.PositiveInfinity) : edge*(length-1.0)/inside;
    }

    public sealed class Result {
        public int width, height, nraBytes;
        public double[] meanSRGB, meanNRA, edgeAlbedo, edgeNRA;
        public double lightPatch;
    }
    static double[] Means(Raster im, int channels) {
        double[] means=new double[channels];
        for (int c=0;c<channels;c++) {
            long total=0;
            for (int j=c<3?2-c:3;j<im.Bytes.Length;j+=im.Step) total+=im.Bytes[j];
            means[c]=Math.Round(total/(double)(im.W*im.H),4);
        }
        return means;
    }
    static double[] Edges(Raster im,int channels) {
        double[] result=new double[2];
        for(int a=0;a<2;a++)
            for(int c=0;c<channels;c++) result[a]=Math.Max(result[a],Math.Round(Edge(im,a==1,c),3));
        return result;
    }
    static double LightPatch(Raster color) {
        double overall=0, brightest=0;
        for (int y=0;y<16;y++) for (int x=0;x<16;x++) {
            double sum=0;
            int count=0;
            for(int j=y*color.H/16;j<(y+1)*color.H/16;j++)
                for(int i=x*color.W/16;i<(x+1)*color.W/16;i++) {
                    int p=(j*color.W+i)*3;
                    sum+=0.2126*color.Bytes[p+2]+0.7152*color.Bytes[p+1]+0.0722*color.Bytes[p];
                    ++count;
                }
            brightest=Math.Max(brightest,sum/count);
            overall+=sum;
        }
        return Math.Round(brightest-overall/(color.W*color.H),3);
    }

    public static Result Run(string jpg, string normal, string rough, string ao, string png, bool build) {
        var color=new Raster(jpg);
        if(color.Format!=PixelFormats.Bgr24) throw new InvalidDataException("Expected RGB JPEG");
        int w=color.W,h=color.H;
        byte[] expected=Pack(w,h,normal,rough,ao);
        if (build && !File.Exists(png)) {
            var encoded=Encode(w,h,expected);
            if (encoded.Length+new FileInfo(jpg).Length>18000000)
                throw new InvalidDataException("Pair exceeds 18 MB: " + encoded.Length + " PNG bytes");
            using(var file=new FileStream(png,FileMode.CreateNew,FileAccess.Write))
                file.Write(encoded,0,encoded.Length);
        }
        using(var f=File.OpenRead(png)) {
            using(var reader=new BinaryReader(f)) {
                byte[] header=reader.ReadBytes(26);
                if(header.Length!=26 || header[0]!=137 || header[24]!=8 || header[25]!=6)
                    throw new InvalidDataException("Not an 8-bit RGBA PNG");
                f.Position=8;
                while (f.Position<f.Length) {
                    int size=System.Net.IPAddress.NetworkToHostOrder(reader.ReadInt32());
                    var chunk=new string(reader.ReadChars(4));
                    if ((chunk!="IHDR" && chunk!="IDAT" && chunk!="IEND") ||
                        size<0 || size>f.Length-f.Position-4)
                        throw new InvalidDataException("Unexpected PNG chunk: "+chunk);
                    f.Position+=size+4;
                }
            }
        }
        var packed=new Raster(png,w,h);
        if (packed.Format!=PixelFormats.Bgra32) throw new InvalidDataException("Expected RGBA8 PNG");
        for(int i=0;i<expected.Length;i++) if(packed.Bytes[i]!=expected[i])
            throw new InvalidDataException("NRA differs at byte "+i);
        return new Result {width=w,height=h,nraBytes=checked((int)new FileInfo(png).Length),
            meanSRGB=Means(color,3), meanNRA=Means(packed,4),
            edgeAlbedo=Edges(color,3), edgeNRA=Edges(packed,4), lightPatch=LightPatch(color)};
    }
}
