# 正反两面 + 十五间房总览
# 用法: python -s src/board_misc.py split|rooms 输出jpg
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from draw import *
from level_data import *
WHAT, OUT = sys.argv[1], sys.argv[2]


def shade(im, box, a0, a1, vert=True):
    """局部压暗，给字垫底"""
    x0, y0, x1, y1 = box; n = (y1 - y0) if vert else (x1 - x0); g = np.linspace(a0, a1, n); m = np.repeat(g[:, None], x1 - x0, 1) if vert else np.repeat(g[None], y1 - y0, 0); r = np.asarray(im.crop(box)).astype(np.float32); r = r * (1 - m[..., None]) + np.array([8, 7, 14]) * m[..., None]; im.paste(Image.fromarray(r.astype(np.uint8)), (x0, y0))


def split():
    a, b = Image.open('out/F_split_front.jpg').convert('RGB'), Image.open('out/F_split_back.jpg').convert('RGB'); W, H = a.size; A, B = np.asarray(a).astype(np.float32), np.asarray(b).astype(np.float32)
    x = np.arange(W); m = np.clip((x - W / 2) / 3 + .5, 0, 1)[None, :, None]; im = A * (1 - m) + B * m; d_ = np.abs(x - W / 2); glow_ = (np.exp(-(d_ / 4) ** 2) * .95 + np.exp(-(d_ / 34) ** 2) * .13)[None, :, None]; y = np.arange(H)[:, None, None] / H; fade = np.clip(np.minimum(y / .10, (1 - y) / .16), 0, 1); col = np.where(x < W / 2, 1, 0)[None, :, None] * np.array([255, 214, 140]) + np.where(x >= W / 2, 1, 0)[None, :, None] * np.array([206, 222, 255]); im = im + glow_ * fade * col * .85; im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    shade(im, (0, 0, W, 420), .72, 0); shade(im, (0, H - 620, W, H), 0, .90); d = ImageDraw.Draw(im)
    text(d, (130, 118), '圆 · 莫比乌斯环', font(52, 700, True), (214, 204, 220), 'lm', 4); text(d, (130, 214), '同一座圣堂，正面和反面', font(96, 900, True), (255, 240, 212), 'lm', 5)
    for sg, c, t1, t2, L_ in ((0, GOLD, '正面', '第一圈', ('金光，规矩两条，守着就能走', '红毯拐向东侧的小门，牌子在东边')), (1, SILVER, '反面', '第二圈', ('月光，多一条红字暗规，脏一层、塌一处', '红毯拐向西侧的小门，牌子到了西边'))):
        x0 = 130 if not sg else W - 130; y0 = H - 300; k = 'r' if sg else 'l'; text(d, (x0, y0), t1, font(110, 900, True), c, k + 's', 5); text(d, (x0 + (-250 if sg else 250), y0), t2, font(54, 800, True), c, k + 's', 4)
        for i, l in enumerate(L_): text(d, (x0, y0 + 34 + i * 58), l, font(42, 600), (244, 238, 232), k + 'a', 4)
    text(d, (W // 2, H - 66), '墙、柱、门、窗一个不动，只有里面的东西左右互换；牌子上的字永远不翻', font(44, 700), (255, 248, 236), 'mm', 5); im.save(OUT, quality=94, subsampling=0); print('OK', im.size)


FILES = dict(R06='hero'); LAY = dict(R01='上层', R02='上层', R03='上层', R04='上层', R05='上层', R06='上层', R07='上下层之间', R08='下层', R09='下层', R10='下层到地下', R11='下层', R12='下层', R13='地下', R14='地下', R15='地下')


def rooms():
    n, tw_, gp, mg, head = 5, 1020, 36, 98, 300; th = tw_ * 9 // 16; cell = th + 178; W = mg * 2 + n * tw_ + (n - 1) * gp; H = head + 3 * cell + 60; im = Image.new('RGB', (W, H), INK); d = ImageDraw.Draw(im); text(d, (mg, 104), '圆 · 莫比乌斯环', font(54, 700, True), (206, 196, 214), 'lm'); text(d, (mg, 206), '新地编 十五间房', font(100, 900, True), (255, 240, 212), 'lm'); text(d, (mg + 860, 222), '全部由同一套模型直接渲染。每间下面写的是它在这套机制里的玩法重点', font(36, 500), (194, 188, 208), 'lm')
    for i, r in enumerate(ROOMS):
        x, y = mg + (i % n) * (tw_ + gp), head + (i // n) * cell; t = Image.open('out/F_%s.jpg' % FILES.get(r, r.lower())).convert('RGB').resize((tw_, th), Image.LANCZOS); im.paste(t, (x, y)); d.rectangle((x - 1, y - 1, x + tw_, y + th), outline=(96, 84, 116), width=3); f1, f2 = font(46, 900, True), font(42, 800, True); text(d, (x + 2, y + th + 42), r, f1, GOLD, 'lm'); text(d, (x + 18 + tw(r, f1), y + th + 42), ROOMS[r], f2, (255, 248, 232), 'lm'); text(d, (x + tw_ - 2, y + th + 44), LAY[r], font(28, 600), (160, 152, 178), 'rm')
        for j, l in enumerate(wrap(HOOK[r], font(31, 500), tw_ - 8)): text(d, (x + 2, y + th + 78 + j * 40), l, font(31, 500), (214, 208, 224), 'la')
    im.save(OUT, quality=93, subsampling=0); print('OK', im.size)


dict(split=split, rooms=rooms)[WHAT]()
