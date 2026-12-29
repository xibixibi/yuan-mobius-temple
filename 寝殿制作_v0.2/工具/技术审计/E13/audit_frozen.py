"""E13_02. Read only the active U and, if requested, one explicit evidence directory."""
import sys
sys.dont_write_bytecode = True

import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path
import re
import unittest

import audit_shell as first

ROOT = first.ROOT
U = first.DEFAULT / first.U
MODELS = 'Assets/Environment/Models/'
EDIT = 'Assets/Editor/'
LIGHT = 'Assets/Scripts/Lighting/'
SH = 'Assets/Shaders/'
BB = 'Assets/Resources/BedroomBounce.asset'
REG = '工程/hashes.csv'
GLASS = '工程/glass-bounds.txt'
QA = 'verify/qa.csv'
PLAYER = 'verify/player.log'
DLL = 'Assembly-CSharp.dll'
LAMP = ('寝殿_灯龛铜灯_01', '寝殿_灯龛火焰_01')
HEX = re.compile(r'[0-9a-fA-F]{64}')
PROBLEMS = first.ERRORS + (csv.Error,)
# hashes.csv does not cover the log, window list or QA. Pin the snapshots
# actually inspected here. An unrecognised future capture remains unbound.
WINDOW_SHA = 'd69d5bbad93a0291e6903ac15d4c33e6383daf972d482edd801744fac283ce86'
PINS = {
    'B02': {REG: '9ed5d94d08aab679b1d6644c5bafab82cca64abe6a36e4bffbd8d9b37c5d975a',
            'log': '631ecab29638467f8a0f203fc706af593a896b1c566f01179a5f30c82ee5c4e3',
            QA: '0e6fd5f754f390ef186370efcb31f720ddc723c56ff1c8b37fd879404e50618a',
            PLAYER: 'ba82f47260257f18beb9ad40bf25c0c2e78b8843000157d58f9eb2b802a8418b',
            GLASS: WINDOW_SHA},
    'B03': {REG: '50dce3e1bad5bba90d569e2f86adf2f89bdec4ff6162f0c13751c9c0afe85813',
            'log': '55c436b5afbcd2155312b27b7992298763e6115ecab4d912e4f1dcb3f5779ad2',
            QA: '8ac39b7287f1d9caa4fa21a8dc7d6716596589fdaeee1cd7a11fec698c4314f4',
            PLAYER: '46aef72d45ac06ce59ae0145907b83913153a73240d5084df6c87e37abb30a01',
            GLASS: WINDOW_SHA},
}


class Pause(Exception):
    pass


def guard():
    if first.stopped():
        raise Pause()


def status(value):
    return 'UNKNOWN' if value is None else 'PASS' if value else 'FAIL'


def error_text(exc):
    if isinstance(exc, OSError):
        return type(exc).__name__
    return str(exc)[:200] or type(exc).__name__


def rows(text, header):
    r = csv.DictReader(StringIO(text, newline=''), strict=True)
    if r.fieldnames != header:
        raise ValueError('表头无法识别')
    data = list(r)
    if not data or any(None in row or None in row.values() for row in data):
        raise ValueError('空表或列数错误')
    return data


def registry(text):
    entries, seen = {}, set()
    for row in rows(text, ['file', 'bytes', 'sha256']):
        path = row['file'].replace('\\', '/')
        parts = path.split('/')
        if (parts[0] not in ('Assets', 'Build') or any(c in path for c in ':*?"<>|\0') or
                any(not p or p.endswith(('.', ' ')) for p in parts) or path.casefold() in seen):
            raise ValueError('越界、重名或非法登记路径 '+path)
        seen.add(path.casefold())
        if not HEX.fullmatch(row['sha256']) or not row['bytes'].isdigit() or int(row['bytes']) <= 0:
            raise ValueError('字节数或摘要无效 '+path)
        entries[path] = (int(row['bytes']), row['sha256'].lower())
    return entries


def bind(name, fingerprints):
    match = next((k for k,v in PINS.items() if v[REG] == fingerprints.get(REG)), None)
    known = name.upper() if name.upper() in PINS else match
    if not known:
        return None, {'registry': None, 'pin': '新批次未登记本地快照'}
    want = PINS[known]
    missing = sorted(set(want)-set(fingerprints))
    different = [key for key in want if key in fingerprints and fingerprints[key] != want[key]]
    if match and re.fullmatch('B[0-9]+', name.upper()) and name.upper() != match:
        different.append('批号目录')
    return False if different else None if missing else True, {
        'registry': match, 'snapshot': known, 'missing': missing, 'different': different}


def pre_correction(prints):
    # A QA or window-table mismatch cannot rewrite the lamp history.
    return all(prints.get(k)==PINS['B02'][k] for k in (REG,'log'))


def assembly(entries, text):
    dll = [v[1] for k,v in entries.items() if k.split('/')[-1] == DLL]
    value = text.strip().lower()
    return len(dll) == 1 and dll[0] == value and bool(HEX.fullmatch(value)), {
        'dll_registry': dll, 'assembly.sha256': value}


# Keep delimiters and newlines stable. Code inside literals (including log messages)
# never participates in shader or C# matches. Only exact resource names are tokens.
QUOTED = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|@"(?:""|[^"])*"|"(?:\\.|[^"\\])*"|'
                    r"'(?:\\.|[^'\\])*'")
NAMES = {'BedroomBounce', BB, 'VaultRadiance', '_YBedroomBounce', '_YVault', '_YAperture',
         'ChapelIrradiance.hlsl', '窗', '玻璃', '-bakeVault', *LAMP}


def clean(src, names=False):
    def replace(m):
        x = m[0]
        if names and x[1:-1] in NAMES and x.startswith('"'):
            return x
        blank = re.sub(r'[^\n]', ' ', x)
        return blank if x.startswith('/') else '@' + blank[1:]
    code = QUOTED.sub(replace, src)
    if '/*' in code or '*/' in code:
        raise ValueError('注释未闭合')
    return code


def compact(s):
    return re.sub(r'\s+', '', s)


def block(s, head):
    """Find one header ending before an opening brace. Return body and relative span."""
    matches = list(re.finditer(head+r'\s*\{', s))
    if len(matches) != 1:
        raise ValueError('分支或函数格式无法唯一定位 '+head)
    start = matches[0].end()
    depth = 1
    for m in re.finditer('[{}]', s[start:]):
        depth += 1 if m[0] == '{' else -1
        if not depth:
            end = start + m.start()
            return s[start:end], start, end
    raise ValueError('花括号不平衡')


def outer(body):
    # Match only statements in this lexical scope. Keep offsets for line evidence.
    depth = 0
    out = []
    for c in body:
        if c == '{':
            depth += 1
        if c == '}':
            depth -= 1
        out.append(' ' if depth or c == '}' else c)
    return ''.join(out)


def function(code, name):
    return block(code, r'\b'+name+r'\s*\([^;{}]*?\)\s*(?::\s*SV_Target)?')[0]


def has(s, *fragments):
    return all(p in s for p in fragments)


def ordered(s, *fragments):
    i = 0
    for p in fragments:
        at = s.find(p, i)
        if at < 0:
            return False
        i = at + len(p)
    return True


def check_return(src):
    """Only YLightAt's actual R01 directly-scoped contribution can certify the path."""
    code = clean(src)
    fun, f, _ = block(code, r'\bfloat3\s+YLightAt\s*\([^;{}]*\)')
    room, start, end = block(fun, r'\bif\s*\(\s*w\.y\s*>\s*12\s*&&\s*w\.z\s*>\s*-\s*16\.5\s*\)')
    base = code[:f+start].count('\n') + 1
    info = {'lines': [base, base+room.count('\n')]}
    if re.search(r'(?m)^\s*#\s*if\s+(?:0|false)\b', code):
        return None, dict(info, reason='含禁用预处理分支，待复读')
    if fun[:start].count('{')-fun[:start].count('}') != 1 or re.search(r'(?m)^\s*#', fun):
        return None, dict(info, reason='嵌套房间或条件编译需复读')
    top = compact(outer(room))
    air = re.findall(r'(?:^|;)spill=([^;]+);', top)
    sample = 'float4local=SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_YVault,transportUV,0);'
    tap = '_YBedroomBounce,sampler_YVault,transportUV'
    checks = {
        'texture': 'TEXTURE3D(_YBedroomBounce);' in compact(code[:f]),
        'sample': ordered(top, 'float3transportUV=(w+n*bias+float3(8,-12.5,16.5))/float3(16,13,16);', sample),
        'axis': ordered(top, 'float2radial=float2(w.x,w.z+8.5);', 'floatheight=w.y-13;',
                        'float3toward=float3(-radial.x,11.79-height,-radial.y);',
                        'floataperture=saturate(dot(toward*rsqrt(max(.0001,dot(toward,toward))),n));'),
        'channels': ordered(top, sample, 'floatdirectSky=local.b;', 'floatskyReturn=local.g*local.g;',
                            'floatcandleReturn=local.r*local.r;', 'bloom=diffuseSky*', 'skyReturn*',
                            'spill=', 'glow=fireTint*', 'candleReturn*'),
        'shaft': len(air) == 1 and bool(re.fullmatch(
            r'_YAperture\.rgb\*baked\.b\*\(\.05\+\.95\*aperture\)\*lerp\(1\.23,1\.11,daylight\)\*\(\.27\+\.73\*directSky\)', air[0])),
        'output': not re.search(r'\b(?:return\b|spill\s*=)',re.split(r'\bfloat3\s+L\s*=',outer(fun[end+1:]))[0]) and
                  ordered(compact(outer(fun[end+1:])), 'float3L=base*ambientRoom+glow+bloom+spill+rim;',
                          'returnlerp(L,luma,ash*.038);')
    }
    sub = compact(room)
    if 'if(masonry' in sub:
        masonry = compact(block(room, r'\bif\s*\(\s*masonry\s*>\s*\.02\s*\)')[0])
        checks['masonry'] = has(masonry, tap+'+offset,0)', tap+'-offset,0)', 'local=lerp(local,flanks*.5,')
    info.update(checks=checks, taps=sub.count('SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,'),
                spill=air, side=legacy(room, base))
    if info['side']['connected']:
        return False, info
    # A familiar code path with a removed read or disconnected B channel is
    # a defect. A renamed, conditional or structurally different path is undecided.
    if 'float2radial=' in top and ('SAMPLE_TEXTURE3D' not in top or
                                   ('floatdirectSky=local.b;' in top and 'float4local=' not in top) or
                                   (air and 'baked.b' not in air[0]) or
                                   'SAMPLE_TEXTURE3D_LOD(_YVault,' in top and not info['taps']):
        return False, info
    if (info['side']['unresolved'] or re.search(r'\breturn\b', room)
            or len(re.findall(r'\b(?:local|directSky|aperture|spill)\s*=(?!=)', outer(room))) != 4
            or re.search(r'\bif\s*\(\s*(false|0)\s*\)',room)):
        return None, info
    return True if all(checks.values()) else None, info


def legacy(room, base):
    """Old press/desk and window masks must reach a colour term to be a failure."""
    tokens = re.compile(r'\b(?:press|desk|sideWindow|sidePane|sideLight|lancet|window|oldPane|sideProjection|pane|sideGlass|sideBeam|sideSpill|lateral)\w*', re.I)
    traced, hits, suspects = set(), [], []
    for m in re.finditer(r'\b(\w+)(?:\.[rgbaxyzw]+)?\s*([+*/-]?=)(?!=)([^;{}]+);', room):
        name, op, expr = m.groups()
        line = base+room[:m.start()].count('\n')
        used = set(re.findall(r'\b\w+\b', expr))
        if tokens.fullmatch(name) or tokens.search(expr) or used & traced:
            if name in {'glow','spill','bloom','rim','base','L','directSky','skyReturn','local','aperture'}:
                hits.append([line, compact(m[0])[:180]])
            else:
                traced.add(name)
                suspects.append([line, name])
        elif op == '=':
            traced.discard(name)
    return {'connected': hits, 'unresolved': suspects if not hits else []}


def bake_source(builder, baker, producer):
    loop, yuan, emit = [clean(t, True) for t in (builder, baker, producer)]
    room = block(yuan, r'\bclass\s+Bedroom\b')[0]
    y = compact(function(yuan, 'Bake'))
    read = compact(function(room, 'Read'))
    b = compact(function(emit, 'Bake'))
    g = compact(function(emit, 'Glass'))
    checks = {
        'build': 'Scene();' in compact(function(loop, 'Build')) and
                 'Configure();' in compact(function(loop, 'Scene')) and
                 'YuanBaker.Prepare();' in compact(function(loop, 'Configure')) and
                 '"-bakeVault")>=0)Bake();' in compact(function(yuan, 'Prepare')),
        'producer': 'BakeLocal()=>BedroomLightBake.Bake(flames);' in compact(room) and
                    ordered(y, 'EnvAssembler.Retire(temple);', 'EnvAssembler.Mount(temple,true);',
                            'Bedroom.BakeLocal();', 'vars=Bedroom.Read(', 'cells[ix]=s;'),
        'disc': has(g, '24.788f,-8.5f+r*Mathf.Sin(angle)', 'returnpoints;') and
                has(compact(emit), 'Disc=Glass();','Width=112,Height=91','Cell=1f/7f;',
                    'Min=new(-8,12.5f,-16.5f);'),
        'local_channels': ordered(b, 'varray=Disc[', 'Physics.Raycast(p,ray,', 'sky++;',
                'visible=sky/(float)samples;', 'skylight=visible*wide/', 'channel[id]=newVector4(',
                ',skylight,visible,', 'vara0=channel;', 'Vector4sample=a0[i];',
                'pixels[i]=newColor(Mathf.Sqrt(sample.x),Mathf.Sqrt(sample.y),sample.z,sample.w);'),
        'asset': 'PathName="'+BB+'";' in compact(emit) and
                 ordered(b, 'newTexture3D(Width,Height,Width,', 'volume.SetPixels32(pixels);',
                         'volume.Apply(', 'CopySerialized(volume,prior);',
                         'AssetDatabase.CreateAsset(volume,PathName);','AssetDatabase.SaveAssets();'),
        'vault_axis': 'GlassY=24.790f,Radius=1.04f,FloorY=13f,AxisZ=-8.5f;' in compact(room) and
                      ordered(read, 'r2=Sq(p.x)+Sq(p.z-AxisZ);', 'varto=pane[i]-p;',
                              'Physics.Raycast(p,to,', 'visible++;', 'transmission=.82f*visible/count;',
                              'beam=transmission*edge*edge*(3-2*edge);', 'shaft=beam,') and
                      ordered(y, 'shaft=membership[k]==1?s.shaft:', 'Pack(q.shaft),', 'Save(map,Map);')
    }
    return True if all(checks.values()) else None, checks


def load_source(studio):
    c = clean(studio, True)
    ctor = compact(function(c, 'LightingStudio'))
    checks = {'resources': has(ctor, 'bedroom=Resources.Load<Texture3D>("BedroomBounce");',
                               'radiance=Resources.Load<Texture3D>("VaultRadiance");'),
              'globals': has(ctor, 'Shader.SetGlobalTexture("_YBedroomBounce",bedroom);',
                             'Shader.SetGlobalTexture("_YVault",radiance);'),
              'sun': ordered(compact(function(c,'Set')), 'Colorsun=night?', 'Shader.SetGlobalVector("_YAperture",sun);'),
              'ready': 'HasTransfer=>radiance&&grain&&traffic&&bedroom;' in compact(c)
                       and 'if(!HasTransfer)throw' in ctor}
    if checks['resources'] and not checks['globals'] and 'Shader.SetGlobalTexture(' in ctor:
        return False, checks
    return True if all(checks.values()) else None, checks


def surface(src):
    code = clean(src, True)
    frag = compact(function(code, 'frag'))
    calls = re.findall(r'float3(\w+)=YLightAt\(w,\w+,baked,V,', frag)
    checks = {'include': '#include"ChapelIrradiance.hlsl"' in compact(code),
              'entry': '#pragmafragmentfrag' in compact(code),
              'gi': len(calls) == 1 and ordered(frag, 'float4baked=SAMPLE_TEXTURE3D_LOD(_YVault,sampler_YVault,uvw,0);',
                        calls[0]+'=YLightAt(', 'input.bakedGI='+calls[0]+';', 'UniversalFragmentPBR(input,')}
    return True if all(checks.values()) else None, checks


def side_sources(baker, holy):
    full = clean(baker, True)
    y = function(full, 'Bake')
    h = clean(holy)
    place = function(h, 'Place')
    case = re.search(r'\bcase\s+0\s*:(.*?)\b(?:case\s+\d+|default)\s*:', place, re.S)
    if not case:
        raise ValueError('未定位 HolyAir.Place case 0')
    zone = compact(case[1])
    b = compact(y)
    checks = {
        'skip_old': ordered(b, 'if(rid==0){oldBedroomPanes++;continue;}', 'panes[rid].Add('),
        'only_top': ordered(b, 'if(rid==0){vars=Bedroom.Read(', 'cells[ix]=s;',
                            'continue;}foreach(varfinlamps[rid])', 'foreach(varwininpanes[rid])'),
        'air': zone.count('Volume(')==1 and has(zone, 'Volume(newVector3(0,24.79f,-8.5f)',
                        'Vector3.down*(24.79f-floor)', ',Skylight);break;'),
        'drain': 'intmask=1<<(i==15?13:i);' in compact(function(h,'Sync'))
    }
    bad = []
    for source, body, pattern in [('HolyAir.cs', case[1], r'\b(?:Window|Round)\s*\('),
                                  ('YuanBaker.cs', y, r'\bpanes\s*\[\s*0\s*\]\s*\.\s*Add\s*\(')]:
        for hit in re.finditer(pattern, body):
            text = h if source=='HolyAir.cs' else full
            bad.append([source, text[:text.find(body)+hit.start()].count('\n')+1,
                        compact(body[hit.start():hit.start()+91])])
    if ('if(rid==0){vars=Bedroom.Read(' in b and 'foreach(varwininpanes[rid])' in b and
            'continue;' not in b.split('if(rid==0){vars=Bedroom.Read(')[1].split('}')[0]):
        line = full[:full.find(y)+y.find('Bedroom.Read')].count('\n')+1
        bad.append(['YuanBaker.cs', line, 'Bedroom.Read 后落入通用投窗循环'])
    return False if bad else True if all(checks.values()) else None, dict(checks, side=bad)


def lamp_source(assembler, builder, baker):
    seg = compact(function(clean(assembler, True), 'Retire'))
    checks = {'targets': all('"'+k+'"' in seg for k in LAMP),
              'translation': 'Vector3correction=new(-.51949f,0,.20988f);' in seg and
                             seg.count('piece.transform.position+=correction;') == 1,
              'assembly': 'EnvAssembler.Retire(go);' in compact(function(clean(builder), 'Scene')),
              'bake': 'EnvAssembler.Retire(temple);' in compact(function(clean(baker), 'Bake'))}
    return True if all(checks.values()) else None, dict(checks, scope='仅源码，未证移动或实机可见')


# Offline capture records. Compare named counts to observations even when the
# recorder marked the row as passed. A pool size and route endpoints are not lights.
NAMES4 = ['R01_灯_'+n for n in ('床帐主烛', '床帐辅烛', '起点灯龛', '门牌灯芯')]
HAND = '便携校灯'
STATE = re.compile(r'lights_(dawn|night)_D([0-4])_hand([01])')
OBS = re.compile(r'live (\d+) peak (\d+) soft (\d+) ready (\d+) (.+)')
KEYS = {f'{face}/{time}/D{dirt}/hand{hand}'
        for face,time,dirt,hand in product('AB', ('dawn','night'), range(5), range(2))}


def lights(table):
    seen, invalid, details = Counter(), [], []
    for i, row in enumerate(table, 2):
        if not row['check'].startswith('lights_'):
            continue
        m = STATE.fullmatch(row['check'])
        if not m or row['face'] not in ('A','B'):
            invalid.append([i, row['face'], row['check']])
            continue
        time, dirt, hand = m.groups()
        key = f"{row['face']}/{time}/D{dirt}/hand{hand}"
        seen[key] += 1
        v = OBS.fullmatch(row['observed'])
        if not v:
            invalid.append([i, key, row['observed']])
            continue
        live, peak, soft, ready = map(int, v.groups()[:4])
        names = v[5].split()
        expected = NAMES4+([HAND] if hand=='1' else [])
        if (row['pass'] != '1' or live != len(expected) or peak != live or
                not 0 < soft <= live or ready < 9 or Counter(names) != Counter(expected)):
            invalid.append([i, key, row['pass'], row['observed']])
        details.append(dict(key=key, live=live, peak=peak, soft=soft, ready=ready, names=names, line=i))
    missing = sorted(KEYS-set(seen))
    duplicate = dict((k,n) for k,n in seen.items() if n != 1)
    summary = {}
    for hand in ('hand0','hand1'):
        group = [d for d in details if d['key'].endswith(hand)]
        summary[hand] = dict(count=len(group), **{
            k: sorted({d[k] for d in group}) for k in ('live','peak','soft','ready')})
    ok = not (invalid or missing or duplicate)
    return ok if seen or invalid else None, dict(unique=len(seen), missing=missing, repeated=duplicate,
               invalid=invalid, stats=summary, states=details)


def qa_log(table, log):
    values = re.findall(r'(?m)^R01_AUDIT checks=(\d+) errors=(\d+)\s*$', log)
    keys = Counter((r['face'], r['check']) for r in table)
    bad = sum(r['pass'] != '1' for r in table)
    info = dict(records=len(table), unique=len(keys), rows_failed=bad, player=values)
    if not values:
        return None, info
    return len(keys) == len(table) and values == [(str(len(table)), str(bad))], info


def bake_log(text):
    patterns = {
        'samples': r'R01_BOUNCE samples=(\d+) near=(\d+) lit=(\d+) seconds=[\d.]+',
        'oculus': r'R01 Oculus \| grille B peak=([\d.]+)',
        'radiance': r'RADIANCE baked (\d+) cells \| (\d+) apertures \| [\d.]+ s',
        'core': r'R01_SHELL_PASS rays=(\d+) core=(\w+)',
        'layers': r'ENVIRONMENT layers=([\d,]+) .+',
        'build': r'ENVIRONMENT BUILD (\w+) errors=(\d+) warnings=(\d+) bytes=(\d+)'}
    lines = text.splitlines()
    records = {}
    for k, regex in patterns.items():
        rows_found = [(i,m.groups()) for i,s in enumerate(lines,1) if (m:=re.fullmatch(regex,s.strip()))]
        if len(rows_found) == 1:
            records[k] = rows_found[0]
    info = dict(records=records, forced='-bakeVault' in lines,
                old_panes=[s for s in lines if s.startswith('R01 烘焙排除 ')])
    if info['old_panes'] or any(s.startswith('ENVIRONMENT BUILD Failed') for s in lines):
        return False, info
    if len(records) != len(patterns):
        return None, info
    nums = [n for n,_ in records.values()]
    points, near, lit = map(int, records['samples'][1])
    build, errors, warnings, size = records['build'][1]
    ok = (nums == sorted(nums) and points >= near >= 5000 and points >= lit >= 800
          and float(records['oculus'][1][0]) > 0 and int(records['radiance'][1][0]) > 0
          and int(records['core'][1][0]) > 0 and build=='Succeeded' and int(size)>0 and errors=='0')
    return ok if not ok or info['forced'] else None, info


def windows(text, expected=None):
    counts, bad = first.lighting.read_bounds(text)
    v = r'\(-?\d+(?:\.\d+)?, -?\d+(?:\.\d+)?, -?\d+(?:\.\d+)?\)'
    fmt = re.compile(r'\d+\s+\S+\s+\S+\s+'+v+r'\s+'+v)
    malformed = [s for s in text.splitlines() if s.strip() and not fmt.fullmatch(s.strip())]
    count = sum(counts.values())
    info = {'by_room': dict(counts), 'R01': bad, 'total': count,
            'logged': expected, 'malformed': malformed[:2]}
    if bad or (expected is not None and count != expected):
        return False, info
    return None if malformed or expected is None else True, info


def lamp_log(text, old=False):
    # The two Retire invocations are on different instances. Use call stacks
    # as well as order to distinguish the bake from final assembly.
    lines = text.splitlines()
    bake = [i for i,s in enumerate(lines) if s.startswith('RADIANCE baked ')]
    shell = [i for i,s in enumerate(lines) if s.startswith('R01_SHELL_PASS ')]
    stages = {'bake': {}, 'assembly': {}}
    errors, unknown = [], []
    for i, line in enumerate(lines):
        if not line.startswith('R01_LAMP '):
            continue
        m = re.fullmatch(r'R01_LAMP (\S+) \(([-.,\d ]+)\) -> \(([-.,\d ]+)\)', line)
        if not m or len(bake)!=1 or len(shell)!=1:
            unknown.append(i+1)
            continue
        key = m[1]
        before, after = [list(map(float,s.split(','))) for s in m.groups()[1:]]
        stack = '\n'.join(lines[i+1:i+12])
        if 'EnvAssembler:Retire ' not in stack:
            unknown.append(i+1)
            continue
        if 'YuanBaker:Bake ' in stack and i < bake[0]:
            step = 'bake'
        elif 'LoopBuilder:Scene ' in stack and bake[0] < i < shell[0] and 'YuanBaker:Bake ' not in stack:
            step = 'assembly'
        else:
            errors.append([i+1, '调用栈或次序异常'])
            continue
        if key not in LAMP or key in stages[step] or len(before)!=3 or len(after)!=3:
            errors.append([i+1, key, '异常或重复'])
            continue
        y = 14.3831 if key==LAMP[0] else 14.4533
        want = (7.1952,y,-11.4071,6.6757,y,-11.1972)
        if max(abs(x-y0) for x,y0 in zip(before+after,want)) > .0002:
            errors.append([i+1,key,'起止中心偏差超过 0.2 mm'])
        stages[step][key] = dict(line=i+1, before=before, after=after)
    complete = all(set(v)==set(LAMP) for v in stages.values())
    info = {'phase':'修正前' if old else '要求双阶段修正', 'records': stages,
            'errors': errors, 'unparsed': unknown, 'runtime': '未证明玩家可见或焰光对位'}
    if old:
        return (False if any(stages.values()) or errors else None), info
    if errors:
        return False, info
    if unknown or len(bake)!=1 or len(shell)!=1:
        return None, info
    return complete, info


class Review:
    def __init__(self, evidence=None):
        self.batch = evidence
        self.name = evidence.name if evidence else 'current'
        self.checks = []
        self.inputs = {}
        self.tracked = {}
        self.entries = {}
        self.matches = {}
        self.binding = None
        self.files = {}
        self.modules = set()

    def add(self, key, basis, expected, value, result):
        self.checks.append(dict(id=key, basis=basis, expected=expected, actual=result, status=status(value)))

    def run(self, key, basis, expected, fn, *args):
        guard()
        try:
            value, result = fn(*args)
        except PROBLEMS as e:
            value, result = None, {'unavailable': error_text(e)}
        self.add(key, basis, expected, value, result)
        return result

    def read(self, root, rel, raw=False, optional=False):
        guard()
        path = (root / rel).resolve()
        if not path.is_relative_to(root):
            raise ValueError('越出输入目录 '+rel)
        if not path.is_file() and optional:
            return None
        k = ('U/' if root==U else 'batch/')+rel
        stamp = path.stat()
        self.tracked.setdefault(path, (k,stamp.st_size,stamp.st_mtime_ns))
        data = path.read_bytes()
        self.inputs[k] = sha256(data).hexdigest()
        return data if raw else data.decode('utf-8-sig')

    def source(self, rel):
        if self.batch:
            if rel not in self.files:
                raise ValueError('未取得本批同摘要文件 '+rel)
            root, path = self.files[rel]
        else:
            root, path = U, rel
        data = self.read(root, path, raw=True)
        if self.batch and self.entries[rel] != (len(data), sha256(data).hexdigest()):
            raise ValueError('读取中输入变化 '+rel)
        return data

    def compare(self):
        """Keep 'current U changed' separate from 'could verify frozen bytes'."""
        bad, missing = [], []
        counts = Counter()
        for rel, (size, want) in self.entries.items():
            info = {'bytes':size,'sha256':want}
            self.matches[rel] = info
            data = self.read(U, rel, raw=True, optional=True)
            now = self.inputs.get('U/'+rel)
            bucket = 'absent' if data is None else 'same' if (len(data),now)==(size,want) else 'changed'
            info.update(current=bucket, current_sha256=now)
            counts[bucket] += 1
            if bucket=='same':
                self.files[rel] = (U, rel)
            # Frozen Env manifests are flattened. Also accept an actual file
            # at its registered relative path inside 工程, never a basename guess.
            flat = rel.startswith(MODELS) and '/' not in rel[len(MODELS):]
            candidates = ['工程/'+rel]
            if flat:
                candidates.insert(0,'工程/'+rel.split('/')[-1])
            corrupted = False
            for candidate in candidates:
                saved = self.read(self.batch, candidate, raw=True, optional=True)
                if saved is None:
                    continue
                if (len(saved),self.inputs['batch/'+candidate]) != (size,want):
                    bad.append(candidate)
                    corrupted = True
                else:
                    self.files[rel] = (self.batch,candidate)
            if corrupted:
                self.files.pop(rel, None)
                self.binding = False
            info['verified_from'] = ('batch/'+self.files[rel][1] if self.files[rel][0]==self.batch else
                                     'U/'+rel) if rel in self.files else None
            if rel not in self.files:
                missing.append(rel)
        return False if bad else None if missing else True, {
            'current':dict(counts), 'verified':len(self.files), 'unverified':missing, 'frozen_mismatch':bad}

    def models(self):
        if self.batch:
            names = [k for k in self.entries if k.startswith(MODELS)]
            frozen = {p.name for p in (self.batch/'工程').glob('Env*.json')}
        else:
            names = [MODELS+p.name for p in (U/MODELS).glob('Env*') if p.suffix in ('.json','.fbx')]
            frozen = set()
        layers = {m[1] for k in names if (m:=re.fullmatch(MODELS+r'Env(\d\d)\.json',k))}
        binaries = {m[1] for k in names if (m:=re.fullmatch(MODELS+r'Env(\d\d)\.fbx',k))}
        self.modules = layers
        expected = {'Env'+i+'.json' for i in layers}
        diff = sorted(layers ^ binaries)
        odd = sorted(frozen-expected)
        missing = sorted(expected-frozen) if self.batch else []
        bad, unknown, linked, verified, frozen_count = [], [], [], [], 0
        retired, stale = [], []
        for i in sorted(layers & binaries):
            prefix = MODELS+'Env'+i
            j, f = prefix+'.json', prefix+'.fbx'
            try:
                raw = self.source(j)
                if self.batch and self.files[j][0]==self.batch:
                    frozen_count += 1
                obj = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=first.no_duplicates)
                expected_hash = obj['sha256'].lower()
                if (obj['module'] != i or not HEX.fullmatch(expected_hash)
                        or (self.batch and self.entries[f][1] != expected_hash)):
                    bad.append([i,'模块或 FBX 登记摘要不符'])
                    continue
                items = obj['objects']
                residues, _, broken = first.stale_windows(items)
                stale.extend([[i, *row] for row in residues])
                stale.extend([[i, row['node'],row['name'],'HoistGlass'] for row in items
                              if row['room']=='R01' and 'HoistGlass' in row['mats']])
                retired.extend(r['name'] for r in obj['remove'] if r['room']=='R01')
                refs = {p.get('source') or p['node'] for p in items}
                if broken or len({p['node'] for p in items}) != len(items) or not refs:
                    bad.append([i,'无效 source/main 或实例',broken])
                    continue
                linked.append(i)
                data = self.source(f)
                if sha256(data).hexdigest() != expected_hash:
                    bad.append([i,'FBX 与清单摘要不符'])
                    continue
                binary = first.geo.Binary(data)
                invalid = [n for n in refs & binary.index.keys()
                           if len(binary.meshes[binary.index[n]])!=1 or
                           binary.meshes[binary.index[n]][0] not in binary.geo]
                if refs != set(binary.index) or invalid:
                    bad.append([i, '模型或几何引用不合', sorted(refs ^ set(binary.index)), invalid])
                else:
                    verified.append(i)
            except PROBLEMS as exc:
                unknown.append([i,error_text(exc)])
        ok = not (diff or odd or bad)
        full = bool(layers) and len(linked)==len(layers) and not diff
        self.add('M.MANIFEST', 'Env*.json ↔ *.fbx', '模块、引用、摘要及本批清单齐全',
                 False if not ok else True if full and not missing else None,
                 dict(total=len(layers), linked=len(linked), frozen=frozen_count, missing=missing,
                      unpaired=diff, extra=odd, invalid=bad))
        self.add('M.FBX', '同摘要 FBX 的 Model、Geometry 与 OO 连接', '每个 source 唯一连接几何',
                 False if bad else True if full and not unknown else None,
                 dict(verified=len(verified), unverified=unknown, invalid=bad))
        wrong = {k:retired.count(k) for k in sorted(first.OLD) if retired.count(k)!=1}
        self.add('M.SIDE', 'R01 remove、LOD、实例及材质', '退役旧墙及十件侧窗，无侧窗输入',
                 False if stale or (full and wrong) else True if full else None,
                 dict(invalid_retirements=wrong, old_side=stale))
        return True if full and ok else None, sorted(layers)

    def code_check(self, key, paths, expected, fn):
        def check():
            return fn(*(self.source(p).decode('utf-8-sig') for p in paths))
        self.run(key, paths, expected, check)

    def shared_glass(self, text):
        shared = 'if(i.p.z>-16.45&&i.p.y>14&&_Mode!=1)' in compact(clean(text))
        side = next((r for r in self.checks if r['id']=='M.SIDE'), None)
        valid = side and side['status']=='PASS'
        return True if valid else None, {
            'branch_present': shared, 'no_side_input_in_manifest': bool(valid),
            'basis': '共享着色分支本身不证明存在侧投，输入残留见 M.SIDE'}

    def code(self):
        loop, yuan = EDIT+'LoopBuilder.cs', EDIT+'YuanBaker.cs'
        self.code_check('L.BAKE',[loop,yuan,EDIT+'BedroomLightBake.cs'],
                        '构建调用、生成双体纹理、顶轴与通道编码',bake_source)
        self.code_check('L.LOAD',[LIGHT+'LightingStudio.cs'],
                        '构造时载入、校验并绑定两项全局纹理',load_source)
        self.code_check('L.RETURN',[SH+'ChapelIrradiance.hlsl'],
                        'YLightAt 的 R01 分支实际采样，轴光经 aperture 与 baked.b 传至输出',check_return)
        for tag,path in [('STONE','Stone.shader'),('TISSUE','EnvironmentTissue.shader')]:
            self.code_check('L.'+tag,[SH+path],'片元采样 Vault 后传给 YLightAt，结果进入 bakedGI',surface)
        self.code_check('L.SIDE',[yuan,LIGHT+'HolyAir.cs'],'跳过旧窗与通用投窗，雾束只留顶轴',side_sources)
        self.code_check('L.GLASS',[SH+'Glass.shader'],'普通窗共享分支与本房接入分开',self.shared_glass)
        self.code_check('L.LAMP.SOURCE',[EDIT+'EnvAssembler.cs',loop,yuan],
                        '组装、重烘两处有同一组平移调用，仅源码',lamp_source)

    def frozen(self):
        # All frozen observations remain labelled, even when matching fails.
        paths = list((self.batch/'工程').glob('Env-*.log'))
        targets = {k:k for k in (REG,GLASS,QA,PLAYER,'assembly.sha256')}
        if len(paths)==1:
            targets['log'] = '工程/'+paths[0].name
        text, prints, missing = {}, {}, []
        for k, path in targets.items():
            try:
                text[k] = self.read(self.batch,path)
                prints[k] = self.inputs['batch/'+path]
            except PROBLEMS:
                missing.append(path)
        if len(paths)!=1:
            missing.append('工程/Env-*.log 应唯一')
        self.add('E.FILES','批次目录','冻结记录齐备且仅一份构建日志',
                 False if len(paths)>1 else None if missing else True, dict(missing=missing))
        self.binding, known = bind(self.name, prints)
        self.add('E.BIND',list(targets.values()),'登记表、工程日志、窗表与定点记录同批',
                 self.binding,known)
        old = pre_correction(prints)
        try:
            self.entries = registry(text[REG])
            required = {BB, EDIT+'EnvAssembler.cs', SH+'ChapelIrradiance.hlsl',
                        LIGHT+'BedroomProof.cs', 'Assets/Resources/VaultRadiance.asset'}
            absent = sorted(required-set(self.entries))
            self.add('E.REGISTRY',REG,'路径、字节、摘要唯一合法，含关键资产',not absent,
                     dict(total=len(self.entries), missing=absent))
        except PROBLEMS as exc:
            self.add('E.REGISTRY',REG,'合法冻结登记',False if REG in text else None,error_text(exc))
        if self.entries:
            self.run('E.BYTES',REG,'逐项独立核验同摘要文件，变化与缺件分列',self.compare)
            self.run('E.ASSEMBLY','assembly.sha256 ↔ '+REG,'与唯一 DLL 登记一致，字节见 E.BYTES',
                     lambda: assembly(self.entries, text['assembly.sha256']))
            if self.checks[-1]['status'] != 'PASS':
                if self.binding is not False:
                    self.binding = False if self.checks[-1]['status']=='FAIL' else None
        info = self.run('E.REBAKE',targets.get('log','工程/Env-*.log'),
                        '强制重烘、返光采样、井轴峰值、格数与成功构建',lambda: bake_log(text['log']))
        self.run('L.LAMP.LOG','R01_LAMP + Retire 调用栈',
                 '修正前批次只列历史，后续批次铜灯与火焰各有两阶段坐标',
                 lambda: lamp_log(text['log'],old))
        records = info.get('records',{})
        if 'layers' in records:
            logged = records['layers'][1][0].split(',')
            registered = sorted(m[1] for k in self.entries if (m:=re.fullmatch(MODELS+r'Env(\d\d)\.json', k)))
            self.add('E.LAYERS',REG+' ↔ ENVIRONMENT layers','工程日志与登记模块一致',
                     sorted(logged)==registered if registered else None,dict(logged=logged, registered=registered))
        number = int(records['radiance'][1][1]) if 'radiance' in records else None
        self.run('L.BOUNDS',GLASS,'本批窗表首列整数 1 为零且总数吻合重烘记录',
                 lambda: windows(text[GLASS], number))
        read_qa = lambda: rows(text[QA], ['check','face','pass','observed'])
        self.run('Q.POINT',QA,'40 个唯一键，四环境灯、手灯、实值和峰值、软影及稳定帧',lambda: lights(read_qa()))
        self.run('Q.LOG',PLAYER,'核 qa.csv 行数、唯一性及日志错误数，不为其它检查项背书',
                 lambda: qa_log(read_qa(),text[PLAYER]))

    def execute(self):
        if self.batch:
            self.frozen()
        else:
            self.run('L.BOUNDS','U/glass-bounds.txt','当前树独立窗表及同批重烘日志',
                     lambda: windows(self.read(U,'glass-bounds.txt')))
            self.add('E.CAPTURE','当前源码','需指定 --evidence 才读取冻结记录',None,
                     '未附批次，重烘、灯龛移动日志及 40 态均未在当前树认证')
        self.run('M.SET',MODELS,'有效的模块集',self.models)
        self.code()
        if self.batch and self.binding is not True:
            for row in self.checks:
                if row['status']=='PASS' and row['id'] in {'E.REBAKE','L.BOUNDS','L.LAMP.LOG','Q.LOG','Q.POINT'}:
                    row['status']='UNKNOWN'
                    row['actual']['record_only']='记录内成立，缺同批绑定'
        changed = []
        for path, (key,size,mtime) in self.tracked.items():
            try:
                after = path.stat()
                if (after.st_size,after.st_mtime_ns)!=(size,mtime):
                    changed.append(key)
            except OSError:
                changed.append(key)
        if changed:
            self.binding = None
        self.add('E.STABLE','所读文件','读取期间大小和修改时间不变',None if changed else True,changed)
        guard()

    def output(self, tests=False):
        counts = Counter(q['status'] for q in self.checks)
        summary = {k:counts[k] for k in ('PASS','FAIL','UNKNOWN')}
        pending = [] if tests else [
            dict(id='Q.GATE',status='UNKNOWN',actual='未测，定点与行走坐标没有双向过门、折返的逐帧灯名、强度、手灯与淡出'),
            dict(id='Q.STRESS',status='UNKNOWN',actual='未测，未提供连续压力期间的逐帧灯表'),
            dict(id='L.VISIBLE',status='UNKNOWN',actual='未测，源代码或组装日志不能证明玩家视角下灯龛或返光效果')]
        return dict(job='E13_02',role='TD/E13',scope='self-test' if tests else 'evidence' if self.batch else 'source',
                    input=self.name if self.batch else '' if tests else U.relative_to(ROOT).as_posix(),
                    bound=self.binding, checks=self.checks, summary=summary, inputs_sha256=self.inputs,
                    bytes=self.matches,runtime_pending=pending,
                    exit_code=1 if counts['FAIL'] else 2 if counts['UNKNOWN'] or not self.checks else 0)


def self_test():
    import test_frozen
    test = unittest.defaultTestLoader.loadTestsFromModule(test_frozen)
    result = unittest.TestResult()
    test.run(result)
    failures = [[str(t), err.splitlines()[-1]] for t,err in result.failures+result.errors]
    return result.wasSuccessful() and result.testsRun>0 and not result.skipped, dict(
        tests=result.testsRun,errors=failures,skipped=len(result.skipped))


def main(argv=None):
    parser = argparse.ArgumentParser(description='E13_02 R01 专属返光与冻结批次复验')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--evidence',type=Path,metavar='批次目录')
    group.add_argument('--self-test',action='store_true')
    parser.add_argument('--json',action='store_true')
    args = parser.parse_args(argv)
    review = Review()
    try:
        guard()
        if args.self_test:
            review.run('TEST','test_frozen.py','内存样例全通过',self_test)
        else:
            if args.evidence:
                evidence = args.evidence.resolve()
                if not evidence.is_dir():
                    raise ValueError('无法读取指定批次目录')
                review = Review(evidence)
            review.execute()
        guard()
    except Pause:
        review = Review()
        review.add('PAUSE','项目根','未暂停',None,'环境暂停.flag 已出现，停止')
    except PROBLEMS as exc:
        review.add('INPUT','输入','可解析',None,error_text(exc))
    doc = review.output(args.self_test)
    if args.json:
        print(json.dumps(doc, ensure_ascii=False, allow_nan=False))
    else:
        print('E13_02',doc['scope'],doc['input'],doc['summary'],'exit',doc['exit_code'])
        if review.batch:
            print('本批快照绑定',status(review.binding),'。各项只说明所列输入，禁止向当前树外推。')
        for row in doc['checks']+doc['runtime_pending']:
            val = row['actual']
            if isinstance(val,dict):
                val = {k:v for k,v in val.items() if k!='states'}
            print(row['status'],row['id'],json.dumps(val,ensure_ascii=False)[:480])
    return doc['exit_code']


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
