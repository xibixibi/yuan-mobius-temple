"""E13_02 — synthetic fixtures only. No write, Unity process or project-source execution."""
import sys
sys.dont_write_bytecode = True

from itertools import product
from pathlib import Path
import unittest
from unittest.mock import patch
import audit_frozen as f


TAP = 'float4 local=SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_YVault,transportUV,0);'
SHAFT = 'spill=_YAperture.rgb*baked.b*(.05+.95*aperture)*lerp(1.23,1.11,daylight)*(.27+.73*directSky);'
HLSL = """
TEXTURE3D(_YBedroomBounce);
float3 YLightAt(float3 w,float3 n,float4 baked,float3 eye,float4 fixture) {
    if (w.y>12 && w.z>-16.5) {
        float2 radial=float2(w.x,w.z+8.5);
        float height=w.y-13;
        float3 transportUV=(w+n*bias+float3(8,-12.5,16.5))/float3(16,13,16);
        @READ
        if(masonry>.02) {
            float4 flanks=SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_YVault,transportUV+offset,0)
                         +SAMPLE_TEXTURE3D_LOD(_YBedroomBounce,sampler_YVault,transportUV-offset,0);
            local=lerp(local,flanks*.5,masonry*.57);
            if (q) { float u=0; } // } premature }
        }
        /* } return; if(other){ */
        float directSky=local.b;
        float skyReturn=local.g*local.g;
        float candleReturn=local.r*local.r;
        float3 toward=float3(-radial.x,11.79-height,-radial.y);
        float aperture=saturate(dot(toward*rsqrt(max(.0001,dot(toward,toward))),n));
        bloom=diffuseSky*skyReturn*aperture;
        @SHAFT
        glow=fireTint*candleReturn*access;
        float returned=1;
        @EXTRA
    }
    if(other){ @ELSE }
    float3 L=base*ambientRoom+glow+bloom+spill+rim;
    return lerp(L,luma,ash*.038);
}
"""


def shader(tap=TAP, beam=SHAFT, extra='', other=''):
    return f.check_return(HLSL.replace('@READ',tap).replace('@SHAFT',beam)
                          .replace('@EXTRA',extra).replace('@ELSE',other))


class Transport(unittest.TestCase):
    def test_nested_masonry_and_later_shaft(self):
        ok, detail = shader()
        self.assertIs(ok, True)
        self.assertEqual(detail['taps'],3)
        self.assertTrue(detail['checks']['shaft'])

    def test_later_main_sample_after_nesting(self):
        ok, _ = shader('if(p){if(q){int a=1;}}\n'+TAP)
        self.assertIs(ok,True)

    def test_comments_and_quoted_delimiters(self):
        self.assertIsNot(shader(tap='/* '+TAP+' */', beam='" } '+SHAFT+' { "')[0],True)
        self.assertIs(shader(extra='print("} // deskLight and pressLight");')[0], True)

    def test_other_room_or_only_flank_taps(self):
        self.assertIs(shader(tap='',other=TAP+SHAFT)[0],False)
        self.assertIsNot(shader(beam='',other=SHAFT)[0],True)

    def test_missing_sample_or_disconnected_shaft(self):
        self.assertIs(shader(tap='')[0],False)
        self.assertIs(shader(beam=SHAFT.replace('baked.b','1'))[0],False)

    def test_wrong_texture_or_disabled_branch(self):
        self.assertIsNot(shader(tap=TAP.replace('_YBedroomBounce','_YVault'))[0],True)
        self.assertIsNot(shader(tap='if(false){'+TAP+'}')[0],True)

    def test_side_mask_reaches_colour(self):
        old = 'float deskRay=1; float3 penumbra=deskRay*sun; rim+=penumbra;'
        ok, detail = shader(extra=old)
        self.assertIs(ok,False)
        line, evidence = detail['side']['connected'][0]
        self.assertGreater(line,detail['lines'][0])
        self.assertIn('rim+=',evidence)
        self.assertIs(shader(other=old)[0],True)
        self.assertIsNone(shader(extra='float pressRay=0;')[0])

    def test_extra_window_in_holy_air(self):
        holy = 'void Sync(){int mask=1<<(i==15?13:i);} void Place(int index){switch(index){case 0: Window(x);break;case 1:break;}}'
        value, result = f.side_sources('void Bake(){}',holy)
        self.assertIs(value,False)
        self.assertEqual(result['side'][0][0],'HolyAir.cs')

    def test_shared_glass_disconnected(self):
        a = f.Review()
        a.add('M.SIDE','fixtures','absent',True,[])
        ok, d = a.shared_glass('if (i.p.z>-16.45 && i.p.y>14 && _Mode!=1){ glass*=2; }')
        self.assertTrue(ok and d['branch_present'])

    def test_globals_not_a_log_message(self):
        src = '''bool HasTransfer=>radiance&&grain&&traffic&&bedroom;
          public LightingStudio(){
            bedroom=Resources.Load<Texture3D>("BedroomBounce");
            radiance=Resources.Load<Texture3D>("VaultRadiance");
            if(!HasTransfer) throw new Exception();
            Shader.SetGlobalTexture("_YVault",radiance);
            Shader.SetGlobalTexture("_YBedroomBounce",bedroom);
          }
          public void Set(){ Color sun=night?a:b; Shader.SetGlobalVector("_YAperture",sun); }'''
        self.assertTrue(f.load_source(src)[0])
        bad = src.replace('Shader.SetGlobalTexture("_YBedroomBounce"','//Shader.SetGlobalTexture("_YBedroomBounce"')
        self.assertIs(f.load_source(bad)[0],False)


def table():
    out = []
    for face,day,dirt,hand in product(('A','B'),('dawn','night'),range(5),(0,1)):
        names = list(reversed(f.NAMES4))+[f.HAND]*hand
        out.append(dict(face=face, check=f'lights_{day}_D{dirt}_hand{hand}',
                        observed=f'live {4+hand} peak {4+hand} soft 2 ready 9 ' + ' '.join(names),
                        **{'pass':'1'}))
    return out


class Points(unittest.TestCase):
    def test_all_keys_and_ignore_pool(self):
        obs = table()+[dict(face='A',check='points_only',observed='15',**{'pass':'1'})]
        ok,d = f.lights(obs)
        self.assertIs(ok,True)
        self.assertEqual(d['unique'],40)
        self.assertEqual(d['stats']['hand0']['peak'],[4])
        self.assertEqual(d['stats']['hand1']['live'],[5])

    def test_duplicate_masks_gap(self):
        rows = table()
        rows[-1]=rows[0]
        ok,d = f.lights(rows)
        self.assertIs(ok,False)
        self.assertEqual(d['missing'],['B/night/D4/hand1'])
        self.assertEqual(d['repeated'],{'A/dawn/D0/hand0':2})

    def test_extra_lamp_hand_off(self):
        rows = table()
        rows[0]['observed'] = rows[1]['observed']
        self.assertIs(f.lights(rows)[0],False)

    def test_peak_only_violation(self):
        rows = table()
        rows[0]['observed'] = rows[0]['observed'].replace('peak 4','peak 5')
        self.assertIs(f.lights(rows)[0],False)

    def test_dropped_ready_soft_unknown_name_and_pass(self):
        for old,new in [('ready 9','ready 8'),('soft 2','soft 0'),(f.HAND,f.NAMES4[1]),('live 5','live 4')]:
            rows = table()
            rows[1]['observed'] = rows[1]['observed'].replace(old,new)
            self.assertIs(f.lights(rows)[0],False)
        rows = table()
        rows[0]['pass'] = '0'
        self.assertIs(f.lights(rows)[0],False)

    def test_endpoint_and_player_mismatch(self):
        self.assertIsNone(f.lights([{'check':'main_8'}])[0])
        self.assertIs(f.qa_log(table(),'R01_AUDIT checks=95 errors=0')[0],False)


def lamp_lines():
    def stage(call):
        return ''.join(
            f'R01_LAMP {k} (7.1952, {y}, -11.4071) -> (6.6757, {y}, -11.1972)\n'
            f'EnvAssembler:Retire ()\n{call} ()\n'+'stack\n'*11
            for k,y in zip(f.LAMP,('14.3831','14.4533')))
    return (stage('YuanBaker:Bake')+'RADIANCE baked 501940 cells | 70 apertures | 1 s\n'+
            stage('LoopBuilder:Scene')+'R01_SHELL_PASS rays=1413 core=Y02_00016\n')


class Evidence(unittest.TestCase):
    def test_binding_rejects_copy_and_mix(self):
        self.assertIs(f.bind('B02',f.PINS['B02'])[0],True)
        self.assertIs(f.bind('B02',f.PINS['B03'])[0],False)
        for k in ('log',f.QA,f.REG,f.PLAYER):
            mixed = dict(f.PINS['B02'])
            mixed[k] = f.PINS['B03'][k]
            self.assertIs(f.bind('B02',mixed)[0],False)
        self.assertIsNone(f.bind('B99',{f.REG:'a'*64})[0])

    def test_independent_lamp_history(self):
        wrong = dict(f.PINS['B02'])
        wrong[f.QA] = f.PINS['B03'][f.QA]
        self.assertIs(f.bind('B02',wrong)[0],False)
        self.assertTrue(f.pre_correction(wrong))
        wrong['log'] = f.PINS['B03']['log']
        self.assertFalse(f.pre_correction(wrong))

    def test_assembly_registration_and_duplicate(self):
        header = 'file,bytes,sha256\n'
        line = 'Build/Managed/Assembly-CSharp.dll,8,'+'c'*64+'\n'
        db = f.registry(header+line)
        self.assertTrue(f.assembly(db,'C'*64+'\n')[0])
        self.assertIs(f.assembly(db,'a'*64)[0],False)
        for extra in [line,line.replace('/Managed/','/../')]:
            with self.assertRaises(ValueError):
                f.registry(header+line+extra)

    def test_changed_tree_cannot_supply_frozen_source(self):
        audit = f.Review(Path('test'))
        key = 'Assets/Editor/EnvAssembler.cs'
        audit.entries = {key:(1,'a'*64)}
        with patch.object(audit,'read',side_effect=AssertionError('禁止退回现行树')):
            with self.assertRaises(ValueError):
                audit.source(key)

    def test_frozen_bytes_and_hash_only(self):
        batch = Path('B02')
        a = f.Review(batch)
        model = f.MODELS+'Env02.json'
        a.entries = {model:(1,f.sha256(b'1').hexdigest()),'Build/x.dll':(5,'a'*64)}
        def fake(root, rel, **kwargs):
            if rel not in (model,'工程/Env02.json'):
                return None
            data = b'2' if root==f.U else b'1'
            a.inputs[('U/' if root==f.U else 'batch/')+rel] = f.sha256(data).hexdigest()
            return data
        with patch.object(a,'read',side_effect=fake):
            result, detail = a.compare()
            self.assertIsNone(result)
            self.assertEqual(detail['current'],{'changed':1,'absent':1})
            self.assertEqual(a.source(model),b'1')
            self.assertEqual(detail['unverified'],['Build/x.dll'])
            a.entries[model]=(1,'0'*64)
            self.assertIs(a.compare()[0],False)
            self.assertNotIn(model,a.files)
            self.assertIs(a.binding,False)

    def test_exact_room_and_total(self):
        line = ' 冷窗 名称 (0.00, 2.00, 3.00) (2.00, 3.00, 0.00)\n'
        legal = ''.join(str(k)+line for k in range(10,16))
        self.assertTrue(f.windows(legal,6)[0])
        self.assertIs(f.windows(legal,7)[0],False)
        self.assertIs(f.windows(legal+'1'+line,7)[0],False)
        self.assertIsNone(f.windows(legal)[0])

    def test_lamp_before_and_after(self):
        trace = lamp_lines()
        base = 'RADIANCE baked 501940 cells\nR01_SHELL_PASS rays=1413\n'
        self.assertIsNone(f.lamp_log(base,old=True)[0])
        self.assertIs(f.lamp_log(base)[0],False)
        self.assertTrue(f.lamp_log(trace)[0])
        self.assertIs(f.lamp_log(trace.replace('6.6757','7.1952',1))[0],False)
        self.assertIs(f.lamp_log(trace.replace('R01_LAMP ','missing ',1))[0],False)

    def test_rebake_required(self):
        trace = ('-bakeVault\nR01_BOUNCE samples=750000 near=120000 lit=81000 seconds=4.8\n'
                 'R01 Oculus | grille B peak=0.615\nRADIANCE baked 501940 cells | 70 apertures | 12.30 s\n'
                 'R01_SHELL_PASS rays=1413 core=Y02_00016\nENVIRONMENT layers=02,03 meshes=2\n'
                 'ENVIRONMENT BUILD Succeeded errors=0 warnings=0 bytes=534083311\n')
        self.assertTrue(f.bake_log(trace)[0])
        self.assertIsNone(f.bake_log(trace.replace('R01_BOUNCE','absent'))[0])
        self.assertIs(f.bake_log(trace.replace('peak=0.615','peak=0'))[0],False)
        self.assertIs(f.bake_log(trace+'R01 烘焙排除 1 个残留侧窗\n')[0],False)


if __name__ == '__main__':
    unittest.main()
