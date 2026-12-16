# 整座神殿：纵剖面（从 x=0 剖开，向东看）
from shots_down import *
from shots import base, shut


def build_all(mode='front', ruin=False):
    m = MM(mode); R = {}
    for f in (r01, r02, r03, r04, r05, r06, r07, r08, r09, r10, r11, r12, r13, r14, r15):
        r = f(m, mode, ruin) if f is r06 else f(m, mode); R[r.code] = r
    return m, R


SEC = dict(s0=-3.0, s1=133.0, z0=-13.5, z1=30.5)


def sec_cam(W):
    """正交机位：x=0 以西剪掉"""
    w, h = SEC['s1'] - SEC['s0'], SEC['z1'] - SEC['z0']; cd = bpy.data.cameras.new('Sec'); cd.type = 'ORTHO'; cd.ortho_scale = w; cd.clip_start = 60.0; cd.clip_end = 200; o = bpy.data.objects.new('Sec', cd); bpy.context.scene.collection.objects.link(o)
    o.location = (-60.0 + .004, -(SEC['s0'] + SEC['s1']) / 2, (SEC['z0'] + SEC['z1']) / 2); o.rotation_euler = (math.pi / 2, 0, -math.pi / 2); bpy.context.scene.camera = o; return o


def section():
    m, R = build_all('front'); G = (1, .70, .40); C = (.50, .64, 1); V = (.36, .36, .95)
    K = dict(R01=1.6, R02=1.8, R03=1.8, R04=1.1, R05=1.5, R06=1.5, R07=1.6, R08=1.3, R09=1.3, R10=2.0, R11=1.6, R12=1.5, R13=2.4, R14=2.2, R15=1.5)
    for k, r in R.items(): relight(r, K[k])
    base((.06, .07, .16), .35)
    # 每间房一层柔光，从剖面这一侧往里打，保证看得清
    for s_, z, w, h, c, p in ((8.5, 17.5, 13, 7, (.55, .60, 1), 420), (22, 15.6, 9, 3.5, (.75, .62, .80), 180), (36.5, 15, 15, 11, (.72, .62, .85), 900), (54, 13, 15, 9, (1, .72, .46), 620), (70.5, 11.8, 14, 6, (1, .74, .50), 420), (98.5, 17, 37, 16, (1, .74, .50), 3000), (124.5, 10, 10, 18, (.62, .62, 1), 900),
                             (105.5, 3.4, 23, 5.5, (1, .70, .44), 720), (80, 3.2, 23, 5, (.46, .58, 1), 620), (65.4, 1.8, 3, 2.6, (1, .66, .36), 50), (51.5, 5.2, 10, 3, (1, .60, .30), 190), (36.5, 3.2, 16, 5, (1, .68, .38), 420), (37.5, -4.6, 10, 7, (.34, .70, .95), 480), (19, -6.4, 24, 4.5, (.34, .62, .95), 520), (60.5, -3.4, 21, 3.4, (.66, .56, .95), 420)):
        area((-3.5 if s_ not in (98.5, 105.5) else -5.0, -s_, z), (6, -s_, z - .6), (w, h), c, p, spread=150)
    sun((-.05, .80, -.42), SUNG, 20, .5); spot((0, -8.5, 40), (0, -8.5, -9), (.62, .76, 1), 260000, 3.4, .2, .12)
    area((0, -117.0, 19), (0, -92, 10), (8, 8), SUNG, 900, spread=110); fog((0, -98.5, 17), (24, 38.8, 18.6), .0065, .55, (1, .95, .93)); fog((0, -8.5, 16.0), (14.4, 14.4, 5.6), .010, .2); fog((0, -8.5, 5.4), (1.9, 1.9, 13.6), .05, .0)
    # 木屋顶、拱顶补一层往上打的光
    for s_, z0_, z1_, w, c, p in ((54, 13.5, 21, 14, (1, .74, .46), 520), (70.5, 12.2, 17, 13, (1, .76, .52), 300), (36.5, 15.5, 22, 14, (.74, .62, .86), 260), (8.5, 17.5, 25, 11, (.42, .48, 1), 420), (60.5, -4.2, -1, 20, (.70, .58, .95), 120)): area((-2.4, -s_, z0_), (3.2, -s_, z1_), (w, 1.2), c, p, spread=160)
    for s_, z_, w, h, c, p in ((46.4, -3.9, 5.4, 2.6, (1, .66, .36), 60), (30.1, 10.2, 3.8, 3.6, (1, .66, .38), 40), (73.5, 3.6, 10.5, 6, (.42, .54, 1), 420), (24, -5.6, 13, 5, (.26, .74, .95), 420), (8.5, -6.0, 11, 5, (1, .70, .42), 160), (70.5, 13.8, 13.5, 5, (1, .78, .54), 260)): area((-3.2, -s_, z_), (6, -s_, z_), (w, h), c, p, spread=150)
    # 甬道、门洞、水闸平台底下：灯要放在剖面线这一侧的里面，不然被西墙挡住
    area((-.82, -46.4, -3.7), (.9, -46.4, -4.3), (5.4, 2.2), (1, .70, .42), 46, spread=150); area((-1.8, -41.7, -7.9), (4, -41.7, -8.4), (2.2, 1.4), (.30, .78, .95), 70, spread=150); area((-3.0, -30.1, 10.2), (4, -30.1, 9.8), (3.6, 3.4), (1, .70, .42), 110, spread=150)
    for s_, z_ in ((16.5, 13), (27.5, 13), (45.5, 8), (62.5, 8), (78.5, 8), (118.5, 8), (118.5, 0), (92.5, 0), (67.5, 0), (63.3, 0), (57.7, 3.2), (45.5, 3.2)): area((-.80, -s_, z_ + 1.7), (.9, -s_, z_ + 1.5), (.95, 3.2), (1, .80, .60), 12, spread=160)
    figures(m)
    nt = bpy.data.materials['课窗'].node_tree; em = [n for n in nt.nodes if n.type == 'EMISSION'][0]; q = nt.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = .40      # 课窗在剖面里太亮，压一压
    nt.links.new(em.inputs['Strength'].links[0].from_socket, q.inputs[0]); nt.links.new(q.outputs[0], em.inputs['Strength'])
    sec_cam(0); return dict(exp=.15, look='AgX - Medium High Contrast', bounces=4)


def figures(m):
    """剖面里的人：只当比例尺，也标出谁在哪儿巡"""
    f = lambda fn, x, s_, z, deg: fn(m, T(x, -s_, z) @ Rz(math.radians(deg)))
    f(seeker_fig, 1.0, 93.5, 8.02, 180); f(acolyte_fig, 3.6, 106.4, 8.0, 180); f(acolyte_fig, 5.0, 60.3, 8.0, 180); f(guard_fig, 3.2, 41.6, 8.0, 200); f(guard_fig, 3.9, 96.95, 0, 160); f(guard_fig, 6.0, 73.4, 0, 180); f(guard_fig, 4.8, 88.0, 0, 180); f(cook_fig, .6, 52.6, 3.2, 0); f(guard_fig, 3.4, 57.0, -5.5, 200); f(seeker_fig, 3.9, 26.0, -9.0, 180); f(guard_fig, 3.5, 35.5, 0, 180)


def section_mask():
    """第二遍：哪些像素是被剖开的实心（看到的是背面）"""
    m, R = build_all('front'); OPEN = ('拱顶', '星穹', '穹顶', '浅穹', '筒拱', '砖拱', '光井', '接口拱', '甬道顶', '井顶', '玻璃', '帘', '帐', '旗', '布', '火', '毯', '被', '床单', '干草', '水', '巾', '望板')
    g = N_('剖'); geo = g.n('NewGeometry'); e = g.n('Emission', Color=(1, 1, 1), Strength=geo.outputs['Backfacing']); g.t.links.new(e.outputs[0], g.o.inputs[0]); k = N_('黑'); e2 = k.n('Emission', Color=(0, 0, 0), Strength=0.0); k.t.links.new(e2.outputs[0], k.o.inputs[0])
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        nm = o.name.split('_', 1)[-1]
        mt = k.m if any(t in nm for t in OPEN) else g.m; me = o.data
        for i in range(len(me.materials)): me.materials[i] = mt
    base((0, 0, 0), 0); sec_cam(0); bpy.context.scene.view_settings.view_transform = 'Raw'; return dict(raw=True, bounces=0, noise=.05)


ALL = dict(section=section, section_mask=section_mask)


def t_lock():
    """试看：大厅一侧的门闩"""
    m = MM(); r = r08(m); relight(r, 1.2); base(p=.25); area((0, -112.5, 3.6), (0, -118, 1.4), (2, 1), (1, .8, .6), 120); camera((-1.3, -113.2, 1.62), (.1, -118.4, 1.5), 22); return dict(exp=.4)


ALL['t_lock'] = t_lock
