"""Conservative recognizers for R01 source contracts. Never import or invoke reviewed code."""
import re
import math
from collections import Counter
from pathlib import Path

U = Path('Unity试走工程')
LEDGER = U/'美术/光位表.md'
B = U/'glass-bounds.txt'
SITES = 'Assets/Scripts/Lighting/RoomLights.cs'
REF = {
    '床帐主烛': ('Candle',3.05,5.90,15.42,4.60,2.65),
    '床帐辅烛': ('Candle',-3.05,5.90,15.42,3.65,1.40),
    '起点灯龛': ('Lamp',6.48,11.12,14.52,4.00,1.85),
    '门牌灯芯': ('Wick',1.79,13.77,15.25,2.15,.42)
}
NUMBER = r'-?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?[fF]?'


def compact(text):
    # Preserve literals for named mesh/site checks, remove comments.
    def keep(m):
        return m[0] if m[0].startswith('"') else ' '
    return re.sub(r'\s+','',re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/',keep,text,flags=re.S))


def numeric(value):
    if not re.fullmatch(NUMBER,value):
        raise ValueError('无法解析数值 '+value)
    f = float(value.rstrip('fF'))
    if not math.isfinite(f):
        raise ValueError('非有限数值')
    return f


def table(src):
    match = re.search(r'Site\[\]sites=\{(.*?)\};',src)
    if not match:
        raise ValueError('未找到 sites')
    entries = []
    for item in re.finditer(r'new(?:Site)?\(([^()]*)\)',match[1]):
        fields = item[1].split(',')
        room,name,kind = fields[:3]
        values = list(map(numeric,fields[3:8]))
        if len(values)!=5 or not kind.startswith('Source.'):
            raise ValueError('光位字段不完整')
        extras = dict(from_id=0,shadow=0)
        for i,p in enumerate(fields[8:]):
            k,sep,v = p.partition(':')
            key = ('from_id' if k=='from' else k) if sep else ['from_id','shadow'][i]
            if key not in extras:
                raise ValueError('未知灯参数')
            extras[key] = int(v if sep else k)
        entries.append(dict(room=int(room),name=name.strip('"'),kind=kind[7:],
                            values=values,**extras))
    if not entries or len(entries)!=match[1].count('new'):
        raise ValueError('有光位未解析')
    return entries


def plan(entries):
    return {s['name']:(s['kind'],*s['values']) for s in entries if s['room']==1}


def bad_ranges(entries):
    return [[s['room'],s['name'],s['values'][3]] for s in entries if not 0<s['values'][3]<=5]


def schedule(src,entries):
    """Only recognize a proved variant. Do not infer a budget from capacity or a constant."""
    here = [s for s in entries if s['room']==1]
    near = [s for s in entries if s['from_id']==1]
    basin = [s for s in entries if s['room']==2]
    extra = [s for s in entries if s['from_id']==2]
    pool = re.search(r'constintCapacity=(\d+);',src)
    info = {'pool':int(pool[1]) if pool else None,'R01_local':len(here),
            'from1_candidates':[[s['room'],s['name']] for s in near],
            'R02_beyond_gate_candidates':len(basin)+len(extra)}
    match = re.search(r'Seats=\{([^{}]+)\};',src)
    if not match:
        if all(t in src for t in ('boolhere=s.room==current;', 'boolnear=s.from==current;',
                                   'here?1f:near?.93f:0f','l.enabled=s.gain>0f;',
                                   'Mathf.MoveTowards(s.gain,s.goal,step)', 's.room!=previous)Release(i)')):
            active = len(here)+len(near)
            info.update(mode='全预亮，非 snap 过门短时保留上一室有余量灯',R01=active,
                        R02_to_R01=active+sum(s['from_id']!=1 for s in basin),
                        R01_to_R02=len(basin)+len(extra)+sum(s['from_id']!=2 for s in here))
            return (False if active>4 else None), info
        return None,dict(info,mode='未知调度')
    pairs = [(int(i),int(j)) for i,j in re.findall(r'\((\d+),(\d+)\)',match[1])]
    info['seats'] = pairs
    if len(pairs)!=4 or sorted(i for i,j in pairs)!=[i for i,s in enumerate(entries) if s['room']==1] or \
       sorted(j for i,j in pairs)!=[i for i,s in enumerate(entries) if s['room']==2]:
        return False,dict(info,mode='四席配对不覆盖两房或重复')
    guards = ('limit=room==1||(room==2&&(prelight==0f||','Schedule(room,limit);',
              'if(live[i].room!=start)Release(i);','Exchange(true,!shared);shared=true;return;',
              'for(inti=0;i<Seats.Length;i++)','sites[offset<0?pair.bedroom:pair.basin]',
              'sites[offset<0?pair.basin:pair.bedroom]','if(prior.light)Release(live.IndexOf(prior));',
              'Bind(next,1f,instant||!next.light);','s.light.enabled=false;','s.light.intensity=0f;',
              'Mathf.Clamp01((-eye.position.z-17.5f)*2f)','if(!shared&&prelight==0f)Schedule(2,true);',
              'if(current==2&&cursor==Duration&&prelight>0f)Schedule(2,false);',
              'current==1?0f:Duration','s.power*s.gain*weight*flicker','s.light.enabled=power>0f;',
              'next.weight=u*u*(3f-2f*u);','Bind(s,here?1f:near?.93f:0f,jump);')
    missing = [t for t in guards if t not in src]
    timing = re.search(r'constfloatFade=('+NUMBER+'),Stagger=('+NUMBER+r'),Duration=2\*Fade\+3\*Stagger;',src)
    if missing or not timing or src.count('Bind(')!=3 or src.count('pool.Pop(')!=1 or (
        src.find('if(prior.light)Release(')>src.find('Bind(next,')):
        return None,dict(info,mode='交接代码变更，需复读',missing=missing)
    fade,stagger = map(numeric,timing.groups())
    if min(fade,stagger)<=0:
        return False,dict(info,mode='交接时序异常')
    info.update(mode='先释放后换座；R01 稳态不叠加邻室预亮，门区可折返',
                R01=4,R01_prelight=0,threshold='R02 s≤17.50 或交接未完，17.50–18.00 恢复邻室',
                fade_seconds=round(2*fade+3*stagger,5),transition_max=4,
                exchange=[[entries[i]['name'],entries[j]['name']] for i,j in pairs])
    return True,info


def lights(a):
    src,studio,loop = (a.code[k] for k in ('RoomLights','LightingStudio','LoopBuilder'))
    entries = table(src)
    selected = [s for s in entries if s['room']==1]
    sizes = Counter(s['room'] for s in entries)
    a.put('L.PLAN','R01 (x,s,z,半径,基值)','M1 双烛、灯龛、门牌，四灯均有可见来源',
          plan(entries),len(selected)==4 and plan(entries)==REF and
          all(s['shadow']==0 for s in selected if s['values'][0]<0),SITES+' + M1/照明方向.md')
    bad = bad_ranges(entries)
    assigns = re.findall(r'\b(?:l|s\.light)\.range=([^;]+);',src)
    assign_ok = 's.range' in assigns and all(v=='s.range' or
                    re.fullmatch(NUMBER,v) and 0<numeric(v)<=5 for v in assigns)
    overrides = [v for v in assigns if re.fullmatch(NUMBER,v) and not 0<numeric(v)<=5]
    a.put('L.RANGE','声明半径','所有候选光位 (0,5] m，不能靠构造器截断掩盖越界',
          {'bad':bad,'assignments':assigns,'rows':len(entries),'by_room':dict(sizes)},
          False if bad or overrides else True if sizes==Counter({i:4 for i in range(1,16)}) and assign_ok else None,SITES)
    bound,info = schedule(src,entries)
    wired = 'lights.Sync(id,night,Back,dirt,quality,previousTorch);' in studio and 'lights.Tick(' in studio
    a.put('L.SLOTS','R01 和门槛环境灯','常态、交接和余光合计 ≤4；点亮条件为强度>0',
          dict(info,studio_calls=wired),bound if wired or bound is False else None,SITES+' Sync/Schedule/Tick + LightingStudio')
    a.guard('IO.LEDGER',LEDGER,ledger,a,entries,info)
    a.guard('IO.MIRROR','灯与实物',mirror,a,src,studio)
    a.guard('IO.HAND','手持及类型',hand,a,src,studio,loop)


def hand(a,src,studio,loop):
    bad,unknown = [],[]
    for name,code in a.code.items():
        for kind in re.findall(r'\.type=LightType\.(\w+);',code):
            if kind!='Point':
                bad.append([name,kind])
        if re.search(r'LightType\.(?:Spot|Directional)\b',code) and not any(t[0]==name for t in bad):
            unknown.append(name)
        if 'AddComponent<Light>()' in code and name not in ('RoomLights','LoopBuilder'):
            unknown.append(name)
    wired = all(t in c for t,c in [('l.type=LightType.Point;',src),('torch.type=LightType.Point;',studio),
                                    ('tl.type=LightType.Point;',loop)])
    a.put('L.TYPE','点光类型','仅 Point，无 Directional/Spot',
          {'forbidden':bad,'other_factories':unknown,'wired':wired},
          False if bad else True if wired and not unknown else None,'RoomLights + LightingStudio + LoopBuilder + 运行脚本')
    values = [numeric(v) for c in (studio,loop) for v in re.findall(r'(?:torch|tl)\.range=([^;]+);',c)]
    a.put('L.HAND','手持单列','唯一手灯，初始与同步半径 4.5 m',
          {'ranges':values,'creation':loop.count('AddComponent<Light>()')},
          values==[4.5,4.5] and loop.count('AddComponent<Light>()')==1 if values else None,
          'LightingStudio + LoopBuilder')


def ledger(a,entries,info):
    text = a.load(LEDGER)
    rows = []
    for raw in text.splitlines():
        fields = [s.strip() for s in raw.strip().strip('|').split('|')]
        if len(fields)==9 and re.match(r'R0[12]\b',fields[0]):
            room = int(fields[0][1:3])
            rows.append((room,fields[1],*map(numeric,fields[2:7]),
                         0 if fields[-1]=='无' else int(re.search(r'R(\d+)',fields[-1])[1])))
    coded = [(s['room'],s['name'],*s['values'],s['from_id']) for s in entries if s['room']<=2]
    a.put('L.LEDGER','光位表 R01/R02','坐标、半径、功率与 from 候选相符',
          {'rows':len(rows),'delta':sorted(set(coded)^set(rows))},Counter(rows)==Counter(coded) if rows else None,LEDGER)
    old = bool(re.search(r'在\s*R01\s*时[，,][^\n]*沿用\s*93%\s*预亮',text))
    gate = '17.5' in text and '四席' in text
    a.put('L.DOC','光位表调度文字','预亮和交接条件与实际调度一致',
          {'full_prelight_claim':old,'shared_gate':gate},
          False if old and info.get('R01_prelight')==0 else True if gate and 'seats' in info
          and info.get('R01_prelight')==0 else None,LEDGER)


def mirror(a,src,studio):
    temple,env = a.code['TempleLoop'],a.code['EnvAssembler']
    ref = [('立烛台火_01','内容',-3.05),('立烛台火_02','内容',3.05),
           ('灯龛火焰_01','内容',7.16),('灯芯火_01','仪轨牌',1.95)]
    problems = []
    for name,group,x in ref:
        n = '寝殿_'+name
        v = a.orig['R01'][n]
        if n not in a.net or group not in v['group'] or not v['min'][0]-.01<=x<=v['max'][0]+.01:
            problems.append(n)
    pieces = [q for m,l in a.layers.items() if m in ('22','27','40') for q in l['objects']
              if q['room']=='R01' and not q['lod'] and re.search('LanternFerrules|Rubric|Candelabrum',q['name'])]
    problems.extend(q['name'] for q in pieces if q['state']!='C')
    signs = temple.count('p.x=-p.x;')
    transforms = (src.count('p.x=-p.x;'),temple.count('s.x=-s.x;c.localScale=s;'),signs)
    known = ('front=newVector3(x,z,-s);' in src and 'Vector3p=s.front;' in src and
             re.search(r'if\((?:back|lastBack)&&s\.source!=Source\.Window\)p\.x=-p\.x;',src) and
             'l.transform.position=p;' in src and 'Back=world.back;' in studio and
             'state=="C"?"内容":"壳"' in env and 'foreach(varcincontent)' in temple and
             'foreach(vartinsigns)' in temple and len(pieces)>=7)
    a.put('L.MIRROR','A/B 实物与光位','内容组缩放一次，牌位移一次，实时灯独立取反一次',
          {'counts':transforms,'physical_parts':len(pieces),'problems':problems},
          False if problems or any(n!=1 for n in transforms) else True if known else None,
          'RoomLights.Bind + LightingStudio + TempleLoop.Flip + baseline + Env22/27/40')

def case(src,index):
    m = re.search(r'case'+str(index)+r':(.*?)break;',src)
    if not m:
        raise ValueError('缺少 case '+str(index))
    return m[1]


def air(a):
    src = a.code['HolyAir']
    zero,drain = case(src,0),case(src,15)
    old = re.findall(r'(?:Round|Window)\([^;]*;',zero)
    sky = ('Volume(newVector3(0,24.79f,-8.5f),Vector3.right*1.04f,Vector3.forward*1.04f,'
           'Vector3.down*(24.79f-floor)' in zero and ',Skylight);' in zero and 'constintSkylight=5;' in src)
    mask = 'intmask=1<<(i==15?13:i);' in src and '(mask&(1<<room))!=0' in src
    a.put('L.AIR','HolyAir.Place case 0','仅轴向 Skylight，不含 Round、Window 或额外体积',
          {'axis':sky,'side':old,'volumes':zero.count('Volume(')},
          not old and sky and zero.count('Volume(')==1,'HolyAir.cs case 0')
    a.put('L.DRAIN','HolyAir case 15','保留暗渠光井，仅派发给索引 13，R01 不邻接 R14',
          {'mask':mask,'drain':drain[:180]},
          (mask and 'newVector3(0,24.65f,-8.5f)' in drain and
           'R14' not in a.rooms['R01']['adj'].split()) if 'intmask=' in src else None,
          'HolyAir.Sync + data.json/adj')


def bake(a):
    src = a.code['YuanBaker']
    raw = [x for x in a.data['lights'] if x['code']=='R01']
    kinds = Counter(q['kind'] for q in raw)
    a.put('L.INPUT','地编灯记录','R01 原始 5 条，独立于实时席位',
          raw,kinds==Counter(candle=3,lamp=1,wick=1),'data.json/lights')
    m = re.search(r'\[\]flames=\{(.*?)\};',src)
    if not m:
        raise ValueError('未识别 Bedroom.flames')
    tuples = [tuple(map(numeric,(pos+','+other).split(',')))
              for pos,other in re.findall(r'\(newVector3\(([^)]+)\),([^)]+)\)',m[1])]
    expected = [(x,z,-s,r,power) for k,x,s,z,r,power in REF.values()]
    top = all(t in src for t in ('GlassY=24.790f,Radius=1.04f,FloorY=13f,AxisZ=-8.5f',
                                'if(rid==0){oldBedroomPanes++;continue;}',
                                'EnvAssembler.Retire(temple);','EnvAssembler.Mount(temple,true);',
                                'if(rid==0){vars=Bedroom.Read(', 'foreach(varlightinflames)'))
    a.put('L.BAKE','YuanBaker.Bedroom','天窗单独采集，跳过 R01 侧投，四个火源与双烛表对齐',
          {'dedicated_top':top,'flames':tuples},top and sorted(tuples)==sorted(expected),
          'YuanBaker.cs Bedroom.Read/Bake')


def read_bounds(text):
    rows = Counter()
    bad = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split(maxsplit=1)
        if len(parts)!=2 or not re.fullmatch(r'\d+',parts[0]) or not 1<=int(parts[0])<=15:
            raise ValueError('窗表格式错误')
        room = int(parts[0])
        rows[room] += 1
        if room==1:
            bad.append(line.strip())
    if not rows:
        raise ValueError('窗表为空')
    return rows,bad


def bounds(a):
    if not (a.src/B).is_file():
        a.put('L.BOUNDS','烘焙窗表','首列整数 1 的记录为零','缺 glass-bounds.txt，待重烘复验',None,B)
        return
    rows,bad = read_bounds(a.load(B))
    deps = [a.src/rel for rel in a.stats if rel.endswith(('Env02.fbx','Env02.json','YuanBaker.cs'))]
    newer = [p.name for p in deps if p.stat().st_mtime_ns>(a.src/B).stat().st_mtime_ns]
    a.put('L.BOUNDS','烘焙窗表','首列整数为 1 的行数为零，核旧数据',
          {'R01':bad,'by_room':dict(rows),'newer_sources':newer},
          False if bad else None if newer or not deps else True,B)


def residual(a):
    chapel = compact(a.load(U/'Assets/Shaders/ChapelIrradiance.hlsl'))
    glass = compact(a.load(U/'Assets/Shaders/Glass.shader'))
    room = re.search(r'if\(w\.y>12&&w\.z>-16\.5\)\{(.*?)\}',chapel)
    if not room:
        raise ValueError('未识别 R01 表面返光分支')
    local = room[1]
    old = re.findall(r'(?:float|float3)(?:press|desk)\w*=',local)
    key = 'float2radial=float2(w.x,w.z+8.5)' in local and 'baked.b' in local and 'aperture=' in local
    night = 'if(i.p.z>-16.45&&i.p.y>14&&_Mode!=1)' in glass
    remains = sorted(n for n in a.net if '窗玻璃' in n or '星穹' in n)
    side = [q['name'] for l in a.layers.values() for q in l['objects'] if q['room']=='R01'
            and any(m in ('HoistGlass','Glass','冷窗','彩窗','暖窗','南窗','课窗') for m in q['mats'])]
    a.put('L.RETURN','R01 表面光与旧玻璃分支','轴光有据，侧窗入口无有效对象',
          {'top_return':key,'named_legacy':old,'old_non_oculus_branch_present':night,
           'old_inputs':remains,'new_side_inputs':side},
          False if remains or side else True if key and not old and '02' in a.trust else None,
          'ChapelIrradiance.hlsl + Glass.shader + 原件净集')
