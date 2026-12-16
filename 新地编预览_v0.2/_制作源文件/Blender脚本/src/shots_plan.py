# 俯视平面：每间房单独从上往下拍，剖切高度各不相同，后面再拼
from shots_down import *
from shots import base, shut
import shots_all

# 房间: (函数, s0, s1, 半宽, 剖切高度z, 最低z, 补光高度z)
TILE = dict(R01=(r01, .4, 16.6, 8.1, 15.6, 12.4, 18.0), R02=(r02, 16.4, 27.6, 6.1, 15.4, 12.0, 16.0), R03=(r03, 27.4, 45.6, 7.6, 14.6, 7.5, 18.0), R04=(r04, 45.4, 62.6, 10.6, 11.2, 4.0, 13.5), R05=(r05, 62.4, 78.6, 6.6, 11.0, 7.5, 12.0),
            R06=(r06, 78.4, 118.6, 12.6, 11.6, 7.5, 12.6), R07=(r07, 118.4, 130.6, 6.1, 10.4, -.3, 14.0),
            R12=(r12, 27.4, 45.6, 7.6, 4.6, -.5, 5.6), R09=(r09, 45.4, 57.6, 8.6, 5.75, 2.7, 6.6), R10=(r10, 57.4, 67.6, 4.8, 2.35, -5.6, 3.2), R11=(r11, 67.4, 92.6, 16.6, 3.1, -.5, 5.2), R08=(r08, 92.4, 118.6, 13.1, 3.0, -.5, 4.4), R07b=(r07, 118.4, 130.6, 6.1, 3.1, -.5, 4.2),
            R14=(r14, 2.0, 31.6, 6.6, -5.6, -10.0, -4.6), R13=(r13, 31.4, 43.6, 6.6, -3.5, -10.0, -2.6), R13b=(r13, 43.2, 49.8, 1.6, -3.2, -5.8, -2.4), R15=(r15, 49.0, 72.0, 11.8, -3.2, -5.9, -2.9))
K = 40          # 每米像素
GAIN = dict(R10=10, R14=9, R15=5.5, R13=9, R13b=10, R12=6, R09=6.5, R11=3.2, R08=4.6, R07b=6, R06=4.2, R05=5.5)


def tile(name):
    def f():
        fn, s0, s1, hx, zc, zb, zl = TILE[name]; m = MM('front'); r = fn(m); relight(r, 1.0); base((.16, .17, .26), .55); sc = bpy.context.scene
        for o in list(sc.objects):
            if o.type == 'MESH' and any(k in o.name for k in ('吊灯', '灯链', '莫比乌斯灯', '灯蜡', '灯火', '铁挂架', '铜锅')): o.visible_camera = False; o.visible_shadow = False
        w, h = 2 * hx, s1 - s0; n = max(1, round(h / 7))
        for k in range(n): area((0, -(s0 + h * (k + .5) / n), zl), (0, -(s0 + h * (k + .5) / n), zb), (w * .9, h / n), (1, .90, .80), w * h / n * GAIN.get(name, 4.6), spread=175)
        if name == 'R11': sun((.35, .25, -.9), (.60, .70, 1), 2.2, .4)
        if name in ('R10',): area((0, -60.5, -.8), (0, -60.5, -5), (3.5, 3.5), (.6, .7, 1), 90, spread=170)
        if name in ('R07',): area((0, -124.5, 3.5), (0, -124.5, 0), (3.5, 3.5), (1, .85, .7), 110, spread=170)
        cd = bpy.data.cameras.new('P'); cd.type = 'ORTHO'; cd.ortho_scale = max(w, h); cd.clip_start = .05; cd.clip_end = zc - zb + 14; o = bpy.data.objects.new('P', cd); sc.collection.objects.link(o); o.location = (0, -(s0 + s1) / 2, zc); o.rotation_euler = (0, 0, 0); sc.camera = o
        sc.render.film_transparent = True; return dict(exp=.25, bounces=4, look='AgX - Medium High Contrast', plan=(round(w * K), round(h * K)))
    return f


PLAN = {'plan_' + k: tile(k) for k in TILE}
