# 用法: blender -b --factory-startup --python shot.py -- 名字 宽 高 采样 输出png
import sys, time
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from style import *
import importlib
a = sys.argv[sys.argv.index('--') + 1:]; name, W, H, SP, OUT = a[0], int(a[1]), int(a[2]), int(a[3]), a[4]
reset(); sc = bpy.context.scene; t0 = time.time()
import shots
S_ = dict(shots.SHOTS)
if name not in S_: import shots_all, shots_plan; S_.update(shots_all.ALL); S_.update(shots_plan.PLAN)
cfg = S_[name]() or {}
if 'plan' in cfg: W, H = (int(q * W / 100) for q in cfg['plan'])      # 平面图：宽度参数当百分比用
setup_cycles(sc, W, H, SP, cfg.get('exp', 0.0), cfg.get('look', 'AgX - Medium High Contrast'), cfg.get('bounces', 5), cfg.get('clamp', 4.0), cfg.get('noise', .02), cfg.get('vol', 1))
if cfg.get('raw'): sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.cycles.use_denoising = False
sc.render.image_settings.color_depth = '16'; sc.cycles.volume_step_rate = 2.0
print('BUILD %.1fs' % (time.time() - t0)); stats(); render(OUT)
