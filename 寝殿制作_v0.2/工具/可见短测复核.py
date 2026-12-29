"""Validate foreground end-of-frame traces in place. Never certifies scan-out."""
import argparse, csv, hashlib, io, json, math, os, re, struct, zlib
from pathlib import Path

W=Path(__file__).resolve().parents[1]
def guard():
    try: os.lstat(W.parent/'环境暂停.flag')
    except FileNotFoundError: return
    raise SystemExit('STOP')

def need(ok,msg):
    if not ok: raise ValueError(msg)

def num(s):
    n=float(s)
    need(math.isfinite(n),'nonfinite')
    return n

def stats(rows):
    ms=sorted((num(r['interval_ms']) for r in rows),reverse=True)
    n=len(ms)
    need(n,'empty phase')
    k=(n+99)//100
    total=math.fsum(ms)
    return dict(frames=n,seconds=round(total/1000,5),fps=round(1000*n/total,2),
                low1=round(1000*k/math.fsum(ms[:k]),2),max_ms=round(ms[0],2),slow_n=k)

def png(blob):
    guard()
    need(blob[:8]==b'\x89PNG\r\n\x1a\n' and len(blob)>10000,'PNG signature')
    pos=8
    compressed=bytearray()
    channels=0
    while pos<len(blob):
        size,kind=struct.unpack_from('>I4s',blob,pos)
        data=blob[pos+8:pos+8+size]
        crc,=struct.unpack_from('>I',blob,pos+8+size)
        need(zlib.crc32(data,zlib.crc32(kind))==crc,'PNG CRC')
        if kind==b'IHDR':
            w,h,b,t,c,f,i=struct.unpack('>IIBBBBB',data)
            need(pos==8 and (w,h,b,c,f,i)==(2560,1600,8,0,0,0) and t in (2,6),'PNG shape')
            channels=4 if t==6 else 3
        if kind==b'IDAT': compressed.extend(data)
        pos+=12+size
        if kind==b'IEND': break
    need(channels and kind==b'IEND' and size==0 and pos==len(blob),'PNG framing')
    stride=2560*channels+1
    dec=zlib.decompressobj()
    pixels=dec.decompress(compressed,1600*stride+1)
    need(dec.eof and not dec.unused_data and len(pixels)==1600*stride,'PNG scanlines')
    need(all(f<=4 for f in pixels[::stride]),'PNG filters')
    # A flat image has identical per-channel residuals after pixel zero on each scanline,
    # including Sub/Up/Average/Paeth filters. Inspect RGB only, ignoring alpha.
    textured=0
    for y in range(0,1600,16):
        start=y*stride+1
        if any(len(set(pixels[start+channels+j:start+stride-1:channels]))>4 for j in range(3)):
            textured+=1
    need(textured>10,'uniform readback')
    return dict(width=2560,height=1600,nonflat_sample_rows=textured,
                scanline_sha256=hashlib.sha256(pixels).hexdigest())

FIELDS='run frame end_s interval_ms dt phase ready back night dirt hand hand_power environment max_range node move x y z travel grounded rendered_frame camera_begins camera_callbacks backbuffer focused uncloaked contained client_x client_y client_w client_h quality fsr_requested screen_w screen_h camera_w camera_h desktop_w desktop_h urp_render_scale urp_fsr vsync target_fps scaled_w scaled_h unity_frame timing_frame_start cpu_latest_ms gpu_latest_ms draw_calls rendered_triangles batches'.split()
GOALS=[(2.15,-7.7),(2.2,-8.9),(1.5,-10.3),(.3,-11.4),(0,-12.4)]

def inspect(p):
    hashes={}
    def src(path):
        guard()
        need(path.resolve()==path and path.is_file(),'missing or redirected '+path.name)
        b=path.read_bytes()
        hashes[path.name]=hashlib.sha256(b).hexdigest()
        return b
    log=src(p.parent/'player.log').decode('utf-8-sig')
    warning='d3d12: failed to query info queue interface (0x80004002).'
    clean='\n'.join(line for line in log.splitlines() if line.strip()!=warning)
    need(not re.search(r'exception|fatal|device lost|\bfail(?:ed)?\b|\berror\b|assertion|crash!',clean,re.I),'abnormal Player log')
    info=src(p/'visible.txt').decode('utf-8-sig').splitlines()
    m=re.fullmatch(r'SHORT_VISIBLE build=([a-fA-F0-9]{32}) pid=([1-9]\d*) hwnd=([1-9]\d*) mode=(Windowed|FullScreenWindow) batch=False api=Direct3D(11|12) gpu=(NVIDIA (?:GeForce )?RTX 5070 Laptop GPU)',info[0])
    need(m and int(m[1],16),'visible device / PID / window metadata')
    build,pid,hwnd,mode,api,gpu=m.groups()
    match=re.fullmatch(r'frames=(\d+) begins=(\d+) ends=(\d+) first_png_frame=(\d+) last_png_frame=(\d+) lamps=(\d+) timer_hz=(\d+)',info[1])
    need(match,'missing totals')
    n,b,e,first,last,lamps,hz=map(int,match.groups())
    need(n==b==e and n>0 and lamps>=5 and hz>0,'invalid counters')
    mark=f'R01_VISIBLE PASS frames={n} callbacks={n} pid={pid}'
    need(log.count('R01_VISIBLE PASS')==1 and mark in log.splitlines() and
         'CodeReloadManager destroyed' in log.split(mark)[1] and
         re.search(r'Renderer:\s*'+re.escape(gpu)+r'\b',log) and
         re.search(r'Version:\s*Direct3D '+api+r'\b',log),'log/run mismatch')
    reader=csv.DictReader(io.StringIO(src(p/'visible.csv').decode('utf-8-sig')),strict=True)
    need(reader.fieldnames==FIELDS,'schema')
    rows=list(reader)
    need(len(rows)==n,'frame total')
    prev=None
    for i,r in enumerate(rows):
        if i%256==0:guard()
        def verify(ok,what): need(ok,f'row {i+2} {what}')
        verify(None not in r and None not in r.values(),'malformed')
        run,ph,f,render,node=[int(r[k]) for k in ('run','phase','frame','rendered_frame','node')]
        t,ms,dt,x,y,z,travel,power=[num(r[k]) for k in ('end_s','interval_ms','dt','x','y','z','travel','hand_power')]
        verify(0<=run<8 and ph in (0,1,2) and 0<=node<5,'run/phase/node')
        verify(0<t<=65 and 0<ms<=1000*t+.001 and dt>0 and f>0 and render>=0,'time')
        verify(int(r['unity_frame'])==f and int(r['camera_begins'])==int(r['camera_callbacks'])==i+1,'camera')
        verify(all(r[k]=='True' for k in ('backbuffer','focused','uncloaked','contained')),'foreground')
        int(r['client_x']);int(r['client_y'])
        verify(all((int(r[k+'_w']),int(r[k+'_h']))==(2560,1600) for k in ('client','screen','camera','scaled')),'pixels')
        verify([num(r[k]) for k in ('quality','urp_render_scale','target_fps','vsync','fsr_requested','urp_fsr')]==[3,1,-1,0,0,0],'quality')
        verify(r['back']==str(bool(run&2)) and r['night']==str(bool(run&1)) and
               r['hand']==str(run>=4) and int(r['dirt'])==(4 if run>=4 else 0),'state')
        verify(r['ready']==str(ph>0) and r['move']==str(ph==2) and 0<=int(r['environment'])<=4 and
               0<num(r['max_range'])<=5.0001 and power>=0 and (run>=4 or power==0),'light/readiness')
        verify(abs(y-13)<.25 and 0<=travel<=2.6*dt+.012,'movement')
        if prev:
            verify(f==pf+1 and render==pr+1 and abs(1000*(t-pt)-ms)<.001,'frame clock')
            verify(run in (pk,pk+1) and (run!=pk or ph>=pp),'order')
            if run==pk:verify(abs(math.hypot(x-px,z-pz)-travel)<.001,'position continuity')
        if ph==2:
            verify(int(r['environment'])==4 and (power>0)==(run>=4) and r['grounded']=='True','walk')
        else:
            verify(node==0 and abs(x-(-1.6 if run&2 else 1.6))<.04 and abs(z+7)<.04,'spawn')
        prev=r
        pf,pr,pt,pk,pp,px,pz=f,render,t,run,ph,x,z
    if (p/'display.txt').exists():
        need(first<int(rows[0]['frame']) and last==int(rows[-1]['frame']),'external readbacks')
    else:
        need(first==next(int(r['frame']) for r in rows if r['ready']=='True') and last==int(rows[-1]['frame']),'readback frame')
    states=[]
    for run in range(8):
        part=[r for r in rows if int(r['run'])==run]
        walk=[r for r in part if r['phase']=='2']
        warm=[r for r in part if r['phase']=='1']
        need(warm and walk and num(warm[-1]['end_s'])-num(warm[0]['end_s'])>=.54999,'warmup')
        ids=[int(r['node']) for r in walk]
        distance=math.fsum(num(r['travel']) for r in walk)
        need(ids==sorted(ids) and set(ids)==set(range(5)) and 5<distance<7,'route')
        for j,goal in enumerate(GOALS):
            r=walk[len(ids)-1-ids[::-1].index(j)]
            need(math.dist((num(r['x'])*(-1 if run&2 else 1),num(r['z'])),goal)<.0901,'missed goal')
        states.append(dict(run=run,face='B' if run&2 else 'A',hour='night' if run&1 else 'dawn',
                           dirt=4 if run>=4 else 0,hand=run>=4,metres=round(distance,4),**stats(walk)))
    shots=[dict(frame=f,**png(src(p/name))) for f,name in ((first,'first.png'),(last,'last.png'))]
    need(shots[0]['scanline_sha256']!=shots[1]['scanline_sha256'],'duplicate readback')
    phases=[stats([r for r in rows if int(r['phase'])==j]) for j in range(3)]
    return dict(kind='SHORT_VISIBLE',basis='Foreground default camera output. Phase 2 CPU wall times at WaitForEndOfFrame. Two screen readbacks only. No DXGI Present, DWM, occlusion, scan-out or sustained certification.',
                build=build,pid=int(pid),hwnd=int(hwnd),mode=mode,gpu=gpu,api='Direct3D'+api,
                walk=phases[2],transition=phases[0],warmup=phases[1],all_phases=stats(rows),
                states=states,readbacks=shots,source=hashes['visible.csv'],sha256=hashes,
                warnings=[warning] if warning in log else [])

def main():
    guard()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('folder')
    parser.add_argument('--save',action='store_true')
    opt=parser.parse_args()
    need(re.fullmatch(r'[BT][0-9]+[A-Za-z0-9_-]*',opt.version) and re.fullmatch(r'visible[0-9A-Za-z_-]*',opt.folder),'invalid path')
    p=W/'取证'/opt.version/opt.folder/'capture'
    need(p.resolve()==p,'redirected capture')
    rec=inspect(p)
    guard()
    data=json.dumps(rec,indent=2,allow_nan=False)
    if opt.save:
        guard()
        with (p/'short.json').open('x',encoding='utf8') as f:
            guard()
            f.write(data+'\n')
    guard()
    print(data)

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,IndexError,StopIteration,csv.Error,zlib.error,struct.error) as err:
        raise SystemExit('REJECT '+str(err))