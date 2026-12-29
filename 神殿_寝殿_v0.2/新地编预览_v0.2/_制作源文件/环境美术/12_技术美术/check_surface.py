"""Windows x64, Python 3.10+ with numpy + Pillow. Run with -B.
Render test fixtures through Direct3D 11 WARP in memory. No Unity or GPU required.
Uses the live HLSL, original assets and uncompressed single-mip SRVs. Does not
model Unity texture import, camera optics, actual baked lighting or GPU timing.
"""
from pathlib import Path
import ctypes as c
import json
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
if __name__ != '__main__':
    raise ImportError('Run this fixture as a standalone script')
from check_urp import compile_hlsl, SHADERS

assert sys.platform == "win32" and c.sizeof(c.c_void_p) == 8 and __debug__
P, U, H, F = c.c_void_p, c.c_uint, c.c_long, c.c_float


# Only the D3D11 methods needed for a full-screen triangle and a staging readback.
def call(obj, slot, out, types, *args):
    address = c.cast(obj, c.POINTER(c.POINTER(P)))[0][slot]
    result = c.WINFUNCTYPE(out, P, *types)(address)(obj, *args)
    if out == H and result < 0:
        raise OSError(f"D3D11 slot {slot}: {result & 0xffffffff:08x}")
    return result


def make(slot, types, *args):
    result = P()
    call(dev, slot, H, (*types, P), *args, c.byref(result))
    return result


def texture(w, h, bind_flags, fmt=2, init=b'', stride=16):
    usage, access = (0, 0) if bind_flags else (3, 0x20000)  # default or staging
    desc = (U * 11)(w, h, 1, 1, fmt, 1, 0, usage, bind_flags, access, 0)
    data = (P * 2)(c.cast(c.c_char_p(init), P), w * stride)
    return make(5, (P, P), desc, data if init else None)


def view(slot, tex):
    return make(slot, (P, P), tex, None)


def shader(slot, code):
    return make(slot, (P, c.c_size_t, P), code, len(code), None)


def raster(source, w, h):
    ps = shader(15, compile_hlsl(source, "frag", "ps_5_0"))
    call(ctx, 9, None, (P, P, U), ps, None, 0)
    target = texture(w, h, 32)
    rtv = view(9, target)
    call(ctx, 33, None, (U, P, P), 1, c.byref(rtv), None)
    call(ctx, 44, None, (U, P), 1, (F * 6)(0, 0, w, h, 0, 1))
    call(ctx, 13, None, (U, U), 3, 0)
    staging = texture(w, h, 0)
    call(ctx, 47, None, (P, P), staging, target)
    out = (P * 2)()
    call(ctx, 14, H, (P, U, U, U, P), staging, 0, 1, 0, out)
    pitch = out[1] & 0xffffffff
    result = b''.join(c.string_at(out[0] + pitch*i, w*16) for i in range(h))
    call(ctx, 15, None, (P, U), staging, 0)
    for obj in (staging, rtv, target, ps):
        call(obj, 2, U, ())
    return result


def bind(index, tex):
    srv = view(7, tex)
    call(ctx, 8, None, (U, U, P), index, 1, c.byref(srv))
    for obj in (srv, tex):
        call(obj, 2, U, ())


def solid(index, vals):
    bind(index, texture(1, 1, 8, 2, struct.pack("4f", *vals)))


def read_tex(index, path, srgb):
    with Image.open(path) as img:
        raw = np.asarray(img)
    h, w, channels = raw.shape
    assert channels in (3, 4)
    rgba = np.full((h, w, 4), 255, dtype=np.uint8)
    rgba[:, :, :channels] = raw
    # Unity UV0 starts at bottom left. 29 is RGBA8 sRGB and 28 is RGBA8 UNorm.
    bind(index, texture(w, h, 8, 29 if srgb else 28, rgba[::-1].tobytes(), 4))
    return raw


dev, ctx = P(), P()
hr = c.windll.d3d11.D3D11CreateDevice(None, 5, None, 0, None, 0, 7, c.byref(dev), None, c.byref(ctx))
assert hr == 0, hr  # D3D_DRIVER_TYPE_WARP
vs = shader(12, compile_hlsl("""
float4 vert(uint id:SV_VertexID):SV_Position {
    return float4((id==1?3:-1), (id==2?-3:1), .5, 1);
}
""", "vert", "vs_5_0"))
call(ctx, 11, None, (P, P, U), vs, None, 0)
call(ctx, 24, None, (U,), 4)
for i, mode in enumerate((1, 3)):  # wrap / clamp
    desc = struct.pack("4If2I6f", 21, mode, mode, mode, 0, 1, 1, 0, 0, 0, 0, 0, 12)
    sampler = make(23, (P,), desc)
    call(ctx, 10, None, (U, U, P), i, 1, c.byref(sampler))
    call(sampler, 2, U, ())

common="""
#define _ScanAlbedo_slot t0
#define _ScanNRA_slot t1
#define _Fresco_slot t2
#define sampler_ScanAlbedo_slot s0
#define sampler_Fresco_slot s1
#define TEXTURE2D(x) Texture2D x : register(x##_slot)
#define SAMPLER(x) SamplerState x : register(x##_slot)
#define SAMPLE_TEXTURE2D_GRAD(tex,samp,uv,dx,dy) tex.SampleGrad(samp,uv,dx,dy)
#define UNITY_BRANCH [branch]
static float4 _A=float4(.56,.475,.402,1),_BaseColor=1;
static float4 _ScanMean=float4(.25,.5,.125,1), _ScanParams=float4(1,1,1,1);
static float _PanelRatio=.72,_FrescoRatio=.72,_YQuality=3,_YuanBack=0,_YClock=0;
static float4x4 pose=float4x4(1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1);
float4x4 GetObjectToWorldMatrix(){return pose;}
float4 YGrain(float2 uv){return .5;}
#include "TempleSurface.hlsl"
#include "EnvironmentSurface.hlsl"
"""
def probe(main,w,h,pre=common):
    raw=raster(pre+'\nfloat4 frag(float4 pixel:SV_POSITION):SV_Target {\n'+main+'\n}',w,h)
    out=np.frombuffer(raw,dtype=np.float32).reshape(h,w,4)
    assert np.isfinite(out).all()
    return out
solid(0,[.25,.5,.125,1])
solid(1,[.6,.65,.73,.42])
solid(2,[.64,.25,.09,1])

# Check flat, sloped and rotating probes on both sides of the mirror.
test="""
uint row=((uint)pixel.y)/4;
uint output=row%3;
row/=3;
float side=(row%2==0)?1:-1;
row/=2;
float signN=(row%2==0)?1:-1;
row/=2;
float angle=(pixel.x - .5)*.00613592315;
float3 n=signN*float3(sin(angle),0,cos(angle));
if(row==1) n=signN*float3(0,1,0);
if(row==2) n=normalize(n + .7*signN*float3(0,1,0));
float3 mv=float3(side,1,1);
float3 N=n*mv, nn=N;
float3 obj=float3(pixel.x*.001,pixel.y*.001,.3);
float3 pos=obj;
float3 color=.4;
float g=.18,m=0,cav=1;
float mode=0;
if(row==3) {mode=4;pose[0][0]=side*1.5;}
if(row==4) {mode=13;pose=float4x4(0,0,side,0, 0,1,0,0, -1,0,0,0, 0,0,0,1);}
if(row==5) {mode=9;}
if(row==6) {pos*=100;}
if(row==7) {_ScanParams.y=0;}
if(row==8) {_ScanParams.z=0;}
if(row==9) {_ScanParams.w=0;}
YApplyEnvironment(pos,N,mv,obj,mode,color,nn,g,m,cav);
if(output==0) return float4(nn*mv,g);
if(output==1) return float4(color,cav);
return float4(n,m);
"""
def run_norm(flat):
    out=probe(test,1024,480)[1::4,:,:].reshape(10,2,2,3,1024,4)
    assert np.allclose(out[:,:,0],out[:,:,1],atol=1e-5)
    out=out[:,:,0]
    nn,g=out[:,:,0,:,:3],out[:,:,0,:,3]
    color,cav=out[:,:,1,:,:3],out[:,:,1,:,3]
    base=out[:,:,2,:,:3]
    assert np.allclose(np.linalg.norm(nn,axis=-1),1,atol=2e-6)
    assert np.allclose(color,.4)
    assert np.allclose(g[:4],.27) and np.allclose(g[[5,7,9]],.18)
    assert np.allclose(cav[:4],1-.84*.58) and np.allclose(cav[[5,7]],1)
    assert np.allclose(nn[[5,6,7,8]],base[[5,6,7,8]],atol=1e-6)
    if flat:
        assert np.allclose(nn,base,atol=1e-6)
    else:
        assert nn[0,0,0,0]>0 and nn[0,1,0,0]>0 and nn[0,0,0,1]>0
        assert nn[0,0,256,2]>0 and nn[0,0,256,1]>0
        assert nn[1,0,0,0]>0 and nn[1,0,0,2]>0
        assert nn[3,0,0,0]<0 and nn[3,0,0,1]>0
        assert nn[4,0,0,0]<0 and nn[4,0,0,1]>0
        bend=np.max(np.linalg.norm(np.diff(nn[[0,2,3]],axis=-2),axis=-1))
        print('peak neighbouring normal distance, 1024 steps',round(float(bend),6))
        assert bend<.025
    print('WARP normal/axis/rotation/mirror/roughness/AO/LOD OK', 'flat' if flat else 'relief')
run_norm(False)
solid(1,[.5,.5,.73,.42])
run_norm(True)

# Compare the eight paintings to an independent bilinear reference in linear RGB.
base=SHADERS.parent
assets=base.parent.parent/'环境美术'/'07_壁画'
manifest=json.loads((assets/'Fresco.json').read_text(encoding='utf-8-sig'))
source="""
_FrescoRatio=ASPECT;
float2 uv = pixel.xy/float2(360,500);
float3 c=1;
float g=.2, m=0;
YApplyFresco(uv,0,c,g,m);
return float4(c,m);
"""
def output(r):
    return probe(source.replace('ASPECT',str(float(r))),360,500)
assert len(manifest['files'])==8
assert (probe("return float4(YFrescoBounce(float3(0,0,0)),0);",2,2)==0).all()
yy,xx=np.mgrid[:500,:360]
x,y=(xx+.5-180)/500,(yy+.5-250)/500
v=np.arange(256)/255.
lut=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
for f in manifest['files']:
    r=f['width']/f['height']
    h=min((.72-.046*.72)/r,1-.046*.72)
    w=r*h
    assert min(.72-w,1-h)>.03311
    art=read_tex(2,base.parent/f['asset_path'],True)
    assert art.shape[:2]==(f['height'],f['width'])
    result=output(r)
    assert result.min()>=0 and result.max()<1.001
    inner=(abs(x)<w/2-.002)&(abs(y)<h/2-.002)
    assert result[inner,3].max()==0 and result[:,:,3].max()>.2
    # Reference uses bottom-left UV0, bilinear filtering of linear samples,
    # and neutral lime grain. Test a sparse grid across the entire picture.
    rows,cols=np.nonzero(inner & (xx%4==0) & (yy%4==0))
    a, b = x[rows,cols]/w+.5, .5-y[rows,cols]/h
    ix, iy = a*f['width']-.5, b*f['height']-.5
    left, top = ix.astype(int), iy.astype(int)
    fx, fy = (ix-left)[:,None], (iy-top)[:,None]
    upper = lut[art[top,left]]*(1-fx) + lut[art[top,left+1]]*fx
    lower = lut[art[top+1,left]]*(1-fx) + lut[art[top+1,left+1]]*fx
    rgb = upper*(1-fy) + lower*fy
    ref=(.69*rgb+.31*np.sqrt(rgb))*.984 + .016*np.array([.56,.475,.402])
    e=np.abs(result[rows,cols,:3]-ref)
    print(f['file'], 'grid',len(rows),'panel %', round(w/.72*100,1),round(h*100,1),'mean linear error',round(e.mean(),6))
    assert e.mean()<.002 and e.max()<.025
print('All 8 actual fresco textures: whole-image placement/orientation, frame, black bounce passed')


def test_material(key,mode,params):
    root=base/'Environment/Surfaces'
    tex=read_tex(0,root/(key+'_Albedo.jpg'),True)
    nra=read_tex(1,root/(key+'_NRA.png'),False)
    assert tex.shape[:2]==nra.shape[:2] and nra.shape[2]==4
    mean=np.array([np.bincount(x.ravel(),minlength=256)@lut for x in tex.transpose(2,0,1)])/(tex.shape[0]*tex.shape[1])
    fmt=lambda arr: ','.join(str(float(i)) for i in arr)
    # Probe albedo response, normal, gloss and AO on a planar surface.
    out=probe("""
    float2 t=float2(pixel.x,fmod(pixel.y,256.0))/256;
    _ScanMean=float4("""+fmt(mean)+""",1);
    _ScanParams=float4("""+fmt(params)+""");
    float3 obj=float3(t*_ScanParams.x,0);
    float3 n=float3(0,0,1), nn=n, color=.4;
    float gloss=.32,metal=0,occlusion=1;
    YApplyEnvironment(obj,n,1,obj,"""+str(mode)+""",color,nn,gloss,metal,occlusion);
    return pixel.y<256 ? float4(color,occlusion) : float4(nn,gloss);
    """,256,512)
    normal=out[256:,:,:3]
    colors=out[:256,:,:3]
    gloss=out[256:,:,3]
    ao=out[:256,:,3]
    assert np.allclose(np.linalg.norm(normal,axis=-1),1,atol=2e-6)
    assert normal[:,:,2].min()>.7 and ao.min()>0 and ao.max()<=1
    assert gloss.min()>=0 and gloss.max()<=1 and colors.min()>0
    assert np.max(np.abs(colors.mean(axis=(0,1))-.4))<.025
    spread, relief = np.std(colors[:,:,1]), np.std(normal[:,:,:2])
    assert spread>.006 and relief>.002 and np.std(gloss)>.00005
    print(key,'linear mean',mean.round(6),'color std',round(float(spread),5),'normal std',round(float(relief),5),'avg gloss/AO',round(float(gloss.mean()),4),round(float(ao.mean()),4))
for case in [
    ('Plaster',2,[2.8,.62,.42,.59]),
    ('Limestone',0,[2.18,.84,.81,.64]),
    ('Slate',5,[2.35,.71,.74,.52]),
    ('Oak',4,[1.04,.81,.56,.37]),
    ('Linen',11,[.31,.51,.61,.36]),
    ('Velvet',10,[.31,.46,.41,.20])]:
    test_material(*case)
print('All 6 real scan pairs: non-flat, bounded and normalized')

# Exercise the original weather and lighting functions with deterministic fixtures,
# without allocating the scene's baked volumes or importing any Unity assets.
fixture = """
#define TEXTURE2D(x) Texture2D x
#define TEXTURE3D(x) Texture3D x
#define SAMPLER(x) SamplerState x
#define SAMPLE_TEXTURE2D_GRAD(tex,samp,uv,dx,dy) float4(.55,.54,.73,.81)
#define SAMPLE_TEXTURE2D(tex,samp,uv) sampleGrain(uv)
#define SAMPLE_TEXTURE3D_LOD(tex,samp,uvw,lod) float4(.45,.52,.61,.32)
#define UNITY_BRANCH [branch]
float4 sampleGrain(float2 p) {return .5 + .47 * sin(p.x*float4(15,37,82,75)+p.y*float4(21,39,51,80));}
float3 GetWorldSpaceViewDir(float3 p){ return float3(0,14.5,-8.5)-p; }
""" + common[common.index('static float4 _A'):common.index('static float _PanelRatio')] + """
static float _PanelRatio=.72, _FrescoRatio=0;
""" + common[common.index('static float4x4 pose'):common.index('float4 YGrain')]
# Assign scene globals per test cell instead of per draw.
chapel=(SHADERS/'ChapelIrradiance.hlsl').read_text(encoding='utf8')
fixture+=chapel.replace('float _YQuality,','static float _YQuality,').replace('float4 _YFire,','static float4 _YFire,')
fixture+='\n#include "TempleSurface.hlsl"\n#include "EnvironmentSurface.hlsl"\n'
weather="""
    uint row=(uint)pixel.y/8;
    _YGrime=row%5;row/=5;
    _YuanBack=row%2;row/=2;
    _YNight=row%2;row/=2;
    _YQuality=row%4;row/=4;
    float mode=row;
    _YClock=4;
    _YFire=float4(1,.52,.18,1);
    _YVaultTint=lerp(float4(.08,.09,.171,1),float4(.049,.073,.16,1),_YNight);
    _YAperture=lerp(float4(1.55,.88,.365,1),float4(.19,.35,.93,1),_YNight);
    _YAirColor=float4(.047,.062,.158,.011);
    _YGreatAxis=float4(.1,-.8,1,0);
    _ScanMean=float4(.55,.54,.73,1);_ScanParams=float4(2,.71,.78,.48);
    if(mode==8 || mode==16) _ScanParams.y=0;
    float3 w=float3(pixel.x*.003-.09,14+fmod(pixel.y,8)*.003,-4);
    float3 mv=float3(1-2*_YuanBack,1,1);
    float3 N=float3(0,0,-1);
    float3 c=float3(.41,.29,.17),nn=N;
    float g=.28,metal=mode==8||mode==16?.75:0,ao=1;
    pose[0][0]=mv.x;
    TempleSurface(w,N,w,mode,.46,1.02,.011,c,nn,g,metal,ao);
    YApplyEnvironment(w,N,mv,w,mode,c,nn,g,metal,ao);
    YWeather(w,N*mv,mode,c,g,ao);
    float3 L=YLightAt(w,N*mv,float4(.12,.23,.11,.7),float3(0,0,-1));
    return float4(YAir(c*L*ao,w*mv),g);
"""
states=probe(weather,64,8*5*2*2*4*17,fixture).reshape(17,4,2,2,5,8,64,4)
assert states.min()>=0 and states.max()<=1
for k in range(17):
    delta=np.max(np.abs(states[k,:,:,:,0]-states[k,:,:,:,4]))
    if k==9:
        # Back-side lighting still desaturates with dirt, even over clean water.
        assert np.allclose(states[k,:,:,0,0],states[k,:,:,0,4])
        assert np.allclose(states[k,:,:,:,0,:,:,3],states[k,:,:,:,4,:,:,3])
    else:
        assert delta>.001
    assert np.max(np.abs(states[k,:,:,0]-states[k,:,:,1]))>.001
    assert np.max(np.abs(states[k,:,0]-states[k,:,1]))>.001
print('17 modes x 4 quality levels x 2 times x 2 sides x 5 dirt stages: all 1360 fixture states finite, D0/D4 alter dry surfaces, leave water gloss unchanged')

for handle in (vs, ctx, dev):
    call(handle, 2, U, ())
