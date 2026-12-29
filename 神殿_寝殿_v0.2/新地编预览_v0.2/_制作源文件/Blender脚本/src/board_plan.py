# 平面关卡图：三层俯视拼图 + 路线、视锥、藏点、捷径、灯龛、45 件道具
# 用法: python -s src/board_plan.py 输出jpg [贴图前缀]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from draw import *
import plan_stitch as ps
from level_data import *
OUT = sys.argv[1]; PRE = sys.argv[2] if len(sys.argv) > 2 else 'P_'; K, S0, W = ps.K, ps.S0, ps.W; SS = 2
HX = dict(up=15.6, low=20.4, deep=15.2); HEAD, GAP, TAB = 340, 26, 900; ps.STRIP = {k: (HX[k], v[1]) for k, v in ps.STRIP.items()}
FLOOR = dict(up=[('c', 8.5, 7.5), ('r', 17, 27, 5.5), ('r', 28, 45, 7), ('r', 46, 62, 10), ('r', 63, 78, 6), ('r', 79, 118, 12), ('c', 124.5, 5.5), ('r', 15.8, 17.2, 1.1), ('r', 26.8, 28.2, 1.1), ('r', 44.8, 46.2, 1.1), ('r', 61.8, 63.2, 1.1), ('r', 77.8, 79.2, 1.1), ('r', 117.8, 119.4, 1.1)],
             low=[('r', 28, 45, 7), ('r', 46, 57, 8), ('c', 60.5, 2.4), ('r', 63.9, 67, 4.2), ('r', 68, 79.3, 16), ('r', 79, 92, 12), ('c', 105.5, 12.5), ('c', 124.5, 5.5), ('r', 44.8, 46.2, 1.1), ('r', 56.8, 58.6, .85), ('r', 62.4, 64.1, .9), ('r', 66.8, 68.2, 1.1), ('r', 91.8, 93.4, 1.1), ('r', 117.6, 119.4, 1.1)],
             deep=[('c', 8.5, 6), ('r', 13.4, 14.8, 3.8), ('r', 14.5, 31, 6), ('r', 30.8, 32.2, 4.3), ('r', 32, 43, 6), ('r', 42.8, 49.8, 1.1), ('c', 60.5, 11), *[('b', s - .62, s + .62, a, b) for s in (17.6, 21.6, 25.5, 29.2) for a, b in ((5.9, 6.95), (-6.95, -5.9))]])


def poly_mask(name, grow=0.0):
    hx = HX[name]; M = np.zeros((int(2 * hx * K), W), np.uint8); q = lambda s, x: (int(round((s - S0) * K)), int(round((hx - x) * K)))
    for f in FLOOR[name]:
        if f[0] == 'b': cv2.rectangle(M, q(f[1] - grow, f[4] + grow), q(f[2] + grow, f[3] - grow), 255, -1)
        elif f[0] == 'c': cv2.circle(M, q(f[1], 0), int(round((f[2] + grow) * K)), 255, -1, cv2.LINE_AA)
        else: cv2.rectangle(M, q(f[1] - grow, f[3] + grow), q(f[2] + grow, -f[3] - grow), 255, -1)
    return M.astype(np.float32) / 255


def base(name):
    hx = HX[name]; H = int(2 * hx * K); rgb, al = ps.strip(name, PRE); fl = poly_mask(name); wall = poly_mask(name, .5); rg = np.random.RandomState(5); n = cv2.resize(rg.rand(H // 24, W // 24).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); n2 = rg.rand(H, W).astype(np.float32)
    bg = np.ones((H, W, 3), np.float32) * np.array([.045, .042, .075]); bg += (n[..., None] - .5) * .012
    for k, a in ((1, .016), (5, .034)):
        for s in range(int(S0), 134, k): x = int((s - S0) * K); bg[:, x:x + 1] += a
        for j in range(-int(hx), int(hx) + 1, k): y = int((hx - j) * K); bg[y:y + 1] += a
    w = wall[..., None]; col = np.array([.36, .31, .30]) * (.84 + .26 * n[..., None] + .08 * (n2[..., None] - .5)); im = bg * (1 - w) + col * w
    # 阴影让墙浮起来
    sh = cv2.GaussianBlur(wall, (0, 0), 16)[..., None] * (1 - w); im = im * (1 - .55 * sh)
    hole = (al < .5) & (fl > .5) if name == 'deep' else np.zeros_like(fl, bool); rgb = np.where(hole[..., None], np.array([.15, .16, .17], np.float32), rgb)
    f = fl[..., None]; d = cv2.distanceTransform((fl > .5).astype(np.uint8), cv2.DIST_L2, 5); ao = (1 - .42 * np.exp(-d / 13))[..., None]; t = rgb ** .92 * 1.04; lum = t.mean(2, keepdims=True); t = lum + (t - lum) * .92; im = im * (1 - f) + t * ao * f
    S_, X_ = np.meshgrid(np.arange(W) / K + S0, hx - np.arange(H) / K)
    if name == 'deep':
        wt = ((np.abs(X_) < 2.2) & (((S_ > 16) & (S_ < 31.4)) | ((S_ > 32.3) & (S_ < 40.3))) & ~((S_ > 22.02) & (S_ < 23.9))) | (((X_ ** 2 + (S_ - 8.5) ** 2) < 36) & ((X_ ** 2 + (S_ - 8.5) ** 2) > 2.28 ** 2) & ~((np.abs(X_) < .86) & (S_ > 8.5)) & (S_ < 14.6))
        wt = cv2.GaussianBlur((wt & (fl > .5)).astype(np.float32), (0, 0), 1)[..., None]; rip = .5 + .5 * np.sin(S_ * 7 + np.sin(X_ * 3 + S_) * 1.6)[..., None]; im = im * (1 - wt * .55) + np.array([.030, .165, .205]) * (.75 + .35 * rip) * wt
    e = cv2.GaussianBlur(cv2.morphologyEx((fl > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.1)[..., None]; im += e * np.array([1, .80, .50]) * .55
    e = cv2.GaussianBlur(cv2.morphologyEx((wall > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)[..., None]; im += e * .22
    return Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))


def overlay(name, im, fx=1):
    if fx < 0: im = im.transpose(Image.FLIP_TOP_BOTTOM)
    hx = HX[name]; H = im.height; big = im.resize((W * SS, H * SS), Image.BICUBIC).convert('RGBA'); k = K * SS; P = lambda x, s: ((s - S0) * k, (hx - fx * x) * k); PP = lambda L: [P(q[0], q[1]) for q in L]
    new = lambda: Image.new('RGBA', big.size, (0, 0, 0, 0))
    # 视锥（按 v0.2 原数的比例），墙外的部分裁掉
    clip = Image.fromarray((poly_mask(name) * 255).astype(np.uint8)).resize(big.size, Image.BILINEAR); L = new(); d = ImageDraw.Draw(L); D2 = new(); e = ImageDraw.Draw(D2); tags = []
    def eye(who, x, s, ang):
        a, R, r0 = VIEW[who]; p = P(x, s); col = (255, 236, 214) if who == '寻神者' else (RED if who == '守卫' else (255, 150, 90))
        if who == '寻神者': sector(d, p, ang, 15, 12 * k, (255, 255, 255, 96)); sector(d, p, ang, a / 2, R * k, (255, 120, 90, 78), (255, 170, 140, 210), 4)
        else: sector(d, p, ang, a / 2, R * k, (*col, 84), (*col, 220), 4)
        d.ellipse((p[0] - r0 * k, p[1] - r0 * k, p[0] + r0 * k, p[1] + r0 * k), outline=(*col, 150), width=3); tags.append((who, p, ang, col))
    for who, lay, pts, f in PATROL:
        if lay != name: continue
        C = PP(pts + pts[:1] if len(pts) > 2 else pts); dashed(e, C, (255, 96, 74, 235), 7, 34, 24); Q = resample(C, 6); i = min(len(Q) - 4, int(f * len(Q))); a, b = Q[i], Q[i + 3]; eye(who, fx * (hx - Q[i][1] / k), Q[i][0] / k + S0, math.atan2(b[1] - a[1], b[0] - a[0]))
    for who, lay, x, s, o in POSTS:
        if lay == name: eye(who, x, s, {0: 0, 90: -fx * math.pi / 2, 180: math.pi, 270: fx * math.pi / 2}[o])
    L.putalpha(Image.fromarray(np.minimum(np.asarray(L.getchannel('A')), np.asarray(clip)))); big.alpha_composite(L); big.alpha_composite(D2)
    # 中轴：镜面
    ax = ImageDraw.Draw(big); xx = 150 * SS
    while xx < W * SS - 40: ax.line([(xx, hx * k), (xx + 70, hx * k)], fill=(226, 232, 255, 120), width=4); ax.line([(xx + 92, hx * k), (xx + 104, hx * k)], fill=(226, 232, 255, 120), width=4); xx += 126
    # 路线
    mains = dict(up=[MAIN_UP + MAIN_UP2[:36]], low=[MAIN_UP2[36:] + MAIN_LOW[:1], MAIN_LOW + MAIN_DEEP[:8]], deep=[MAIN_DEEP[30:]])[name]; firsts = dict(up=[FIRST_UP], low=[FIRST_LOW], deep=[])[name]; br = BRANCH_LOW if name == 'low' else None
    for R_ in mains: Q = PP(R_); glow(big, lambda g: line(g, Q, (*GOLD, 255), 30), 20, .75)
    d = ImageDraw.Draw(big)
    for R_ in mains: Q = PP(R_); line(d, Q, (90, 52, 10), 19); line(d, Q, GOLD, 12); arrows(d, Q, (255, 246, 220), 21, 460, 300)
    for R_ in firsts: Q = PP(R_); dashed(d, Q, (60, 36, 8), 17, 30, 26); dashed(d, Q, (255, 226, 160), 10, 30, 26); arrows(d, Q, (255, 246, 220), 18, 620, 330)
    if br: Q = PP(br); dashed(d, Q, (30, 60, 34), 17, 30, 26); dashed(d, Q, (176, 240, 176), 10, 30, 26); arrows(d, Q, (226, 255, 226), 18, 520, 420)
    for t, lay, pts in SHORT:
        if lay != name: continue
        Q = smooth(PP(pts)); glow(big, lambda g: line(g, Q, (*VIOLET, 255), 24), 16, .6); d = ImageDraw.Draw(big); dashed(d, Q, (52, 22, 92), 17, 26, 20); dashed(d, Q, VIOLET, 11, 26, 20); a, b = Q[-4], Q[-1]; arrow(d, b, math.atan2(b[1] - a[1], b[0] - a[0]), VIOLET, 30)
    # 图标
    R0 = 30
    for r, x, s, z in LAMPS:
        lay = 'up' if z >= 8 else ('low' if z > -1 else 'deep')
        if lay == name: p = P(x, s); glow(big, lambda g: g.ellipse((p[0] - 70, p[1] - 70, p[0] + 70, p[1] + 70), fill=(255, 190, 80, 255)), 34, .8); d = ImageDraw.Draw(big); d.ellipse((p[0] - 40, p[1] - 40, p[0] + 40, p[1] + 40), fill=(60, 32, 8), outline=GOLD, width=6); flame(d, (p[0], p[1] - 1), 26); text(d, (p[0] + 52, p[1]), '灯龛' + ('（挑台下）' if r == 'R03' else ''), font(44 if r != 'R03' else 34, 800), GOLD, 'lm', 6)
    if name == 'deep': p = P(0, 8.5); glow(big, lambda g: g.ellipse((p[0] - 150, p[1] - 150, p[0] + 150, p[1] + 150), fill=(255, 220, 140, 255)), 60, .8); d = ImageDraw.Draw(big); d.ellipse((p[0] - 78, p[1] - 78, p[0] + 78, p[1] + 78), outline=GOLD, width=14); d.ellipse((p[0] - 52, p[1] - 52, p[0] + 52, p[1] + 52), fill=(70, 40, 10), outline=(255, 240, 200), width=5); flame(d, p, 36)
    for r, (x, s, z) in SIGNS.items():
        lay = 'up' if (z >= 8) else ('low' if z > -1 else 'deep')
        if lay == name: p = P(x, s); d.rounded_rectangle((p[0] - 25, p[1] - 33, p[0] + 25, p[1] + 33), 22, fill=IVORY, outline=(120, 76, 30), width=5); text(d, (p[0], p[1] - 2), '轨', font(36, 800), (40, 24, 14), 'mm')
    for r, t, x, s, z in HIDES:
        lay = 'up' if z >= 8 else ('low' if z > -1 else 'deep')
        if lay == name: badge(d, P(x, s), '藏', 29, BLUE, (6, 22, 44), (230, 244, 255))
    for c, (n, x, s, z) in ITEMS.items():
        lay = 'deep' if c[:3] in ('R13', 'R14', 'R15') else ('low' if c[:3] in ('R08', 'R09', 'R10', 'R11', 'R12', 'R07') else 'up')
        if lay == name: badge(d, P(x, s), c[-1], 24, dict(A=GREEN, B=(255, 252, 240), C=AMBERC)[c[-1]], (14, 14, 22), (20, 18, 28), shape='d')
    for num, t, L_ in LINKS:
        for lay, x, s in L_:
            if lay == name: p = P(x, s); (num == '⑤' and name == 'deep') and (p := P(3.6, 6.2)); badge(d, p, '12345'['①②③④⑤'.index(num)], 33, (250, 250, 255), (30, 20, 60), (150, 110, 230)); text(d, (p[0] + 42, p[1]), t, font(36, 700), (226, 214, 255), 'lm', 6)
    if name == 'deep':
        for x, s in ((6.06, 21.6), (6.06, 29.2), (-6.06, 17.6), (-6.06, 25.5)): a, b = P(x, s - .6), P(x, s + .6); d.line([a, b], fill=(20, 20, 26), width=15); [d.line([(a[0] + (b[0] - a[0]) * t / 6, a[1] - 13), (a[0] + (b[0] - a[0]) * t / 6, a[1] + 13)], fill=(188, 196, 214), width=5) for t in range(7)]
    if name == 'low': p = P(0, 118.5); d.rounded_rectangle((p[0] - 34, p[1] - 14, p[0] + 34, p[1] + 34), 8, fill=(255, 92, 70), outline=(255, 235, 225), width=4); d.arc((p[0] - 22, p[1] - 46, p[0] + 22, p[1] + 8), 180, 360, fill=(255, 235, 225), width=9)
    for who, p, ang, col in tags:
        d.ellipse((p[0] - 19, p[1] - 19, p[0] + 19, p[1] + 19), fill=(40, 10, 10), outline=col, width=7); arrow(d, (p[0] + 16 * math.cos(ang), p[1] + 16 * math.sin(ang)), ang, col, 15); text(d, (p[0] - 46 * math.cos(ang), p[1] - 46 * math.sin(ang) + 2), who, font(38, 800), (255, 238, 228), 'mm', 6)
    return big.resize((W, H), Image.LANCZOS).convert('RGB'), P


def labels(name, im):
    d = ImageDraw.Draw(im); hx = HX[name]; B = dict(up=dict(R01=(1, 8.1, 15.6), R02=(17, 5.9, 10.4), R03=(28.1, 7.6, 17), R04=(46.1, 10.6, 16), R05=(63.1, 6.6, 15), R06=(79.1, 12.7, 39), R07=(119.2, 6.2, 13.4)), low=dict(R12=(28, 7.6, 17), R09=(46, 8.6, 12.6), R10=(59.9, 5.0, 8.0), R11=(68.1, 16.7, 24), R08=(95.2, 13.0, 23), R07=(119.2, 6.2, 13.4)), deep=dict(R14=(14.2, 8.2, 17.4), R13=(32.2, 8.2, 12), R15=(49.8, 11.5, 22)))[name]
    for r, (s, top, wid) in B.items():
        x = (s - S0) * K; f1, f2, f3 = font(50, 900, True), font(44, 800, True), font(29, 500); H_ = ['规矩要涉水，', '走两侧干路就是越轨'] if r == 'R02' else wrap(HOOK[r] if not (name == 'low' and r == 'R07') else '下口的闩在大厅这一侧', f3, wid * K - 10); y = (hx - top) * K - 14 - 38 * len(H_); text(d, (x, y - 10), r, f1, GOLD, 'ls', 3); text(d, (x + tw(r, f1) + 16, y - 10), ROOMS[r] + ('（下层）' if name == 'low' and r == 'R07' else ''), f2, (255, 248, 232), 'ls', 3)
        for i, h in enumerate(H_): text(d, (x, y + 4 + 38 * i), h, f3, (206, 200, 214), 'la', 2)
    t, z = dict(up=('上层', '高 8–13 米'), low=('下层', '高 0–3 米'), deep=('地下', '深 5–9 米'))[name]
    for i, ch in enumerate(t): text(d, (70, im.height / 2 - 92 + i * 96), ch, font(84, 900, True), (255, 236, 200), 'mm')
    text(d, (70, im.height / 2 + 82), z[:1], font(28, 500), (190, 184, 200), 'mm'); text(d, (70, im.height / 2 + 118), z[2:], font(28, 600), (190, 184, 200), 'mm')
    return im


def note(d, p, q, t, col=(236, 230, 240), f=None, w=360):
    """带引线的小注：从 p 指到 q 处的文字"""
    f = f or font(29, 600); d.line([p, q], fill=col, width=3); d.ellipse((p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6), fill=col)
    for i, l in enumerate(t.split('\n')): text(d, (q[0] + 8, q[1] - 4 + i * 37), l, f, col, 'la', 3)


def flip_panel(B, up, box):
    """翻面对照：同一间餐厅，正面、反面、叠在一起"""
    x0, y0, x1, y1 = box; d = ImageDraw.Draw(B); d.rounded_rectangle(box, 22, fill=(24, 22, 38), outline=(92, 80, 116), width=3); text(d, (x0 + 46, y0 + 72), '翻面以后：墙和门一个不动，只有屋里的东西左右互换', font(50, 900, True), (255, 240, 212), 'lm')
    base_, f1 = up; hx = HX['up']; crop = lambda im: im.crop((int((45.2 - S0) * K), int((hx - 11.1) * K), int((62.8 - S0) * K), int((hx + 11.1) * K))); f2 = overlay('up', base_, -1)[0]; a, b = crop(f1), crop(f2)
    b = Image.fromarray(np.clip(np.asarray(b).astype(np.float32) * np.array([.82, .91, 1.10]), 0, 255).astype(np.uint8)); g = crop(base_); m = np.asarray(g).astype(np.float32); m = (m + np.asarray(g.transpose(Image.FLIP_TOP_BOTTOM)).astype(np.float32)) / 2; m = m.mean(2, keepdims=True) * np.array([.50, .50, .56]); c = Image.fromarray(m.astype(np.uint8)).convert('RGB').resize((a.width * 2, a.height * 2), Image.BICUBIC); e = ImageDraw.Draw(c); k = 2 * K; q = lambda x, s: ((s - 45.2) * k, (11.1 - x) * k)
    R_ = [(x, s) for x, s, *_ in MAIN_UP if 45.0 <= s <= 63.0]
    for sg, col in ((1, GOLD), (-1, SILVER)): L = [q(sg * x, s) for x, s in R_]; line(e, L, col, 12); arrows(e, L, (255, 250, 235), 22, 420, 260)
    for s in (45.5, 62.5): p = q(0, s); e.rounded_rectangle((p[0] - 62, p[1] - 96, p[0] + 62, p[1] + 96), 18, outline=GREEN, width=11)
    c = c.resize(a.size, Image.LANCZOS); n = 3; sc = min(((x1 - x0) - 92 - 2 * 56) / 3 / a.width, (y1 - y0 - 300) / a.height); w, h = int(a.width * sc), int(a.height * sc); gap = ((x1 - x0) - 92 - 3 * w) / 2
    for i, (im, t1, t2) in enumerate(((a, '正面（第一圈）', '红毯和你在东，守卫在西'), (b, '反面（第二圈）', '红毯和你在西，守卫在东'), (c, '叠在一起', '两面的路都从同两扇门进出'))):
        x = int(x0 + 46 + i * (w + gap)); y = y0 + 128; B.paste(im.resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w, y + h), outline=(GOLD, SILVER, GREEN)[i], width=5); text(d, (x + 4, y + h + 40), t1, font(40, 800, True), (GOLD, SILVER, GREEN)[i], 'lm'); text(d, (x + 4, y + h + 90), t2, font(32, 500), (214, 208, 224), 'lm')


STEPS = ('寝殿醒来，沿红毯往南：净足所、长楼梯、餐厅、授课厅、圣堂。', '下大楼梯。底下的门从另一边闩着，过不去。', '折回餐厅，钻传菜梯下厨房，经石阶间进杂役院。', '到中枢大厅拨开门闩，上下两层从此连成一圈。', '回石阶间往下走：墓窖、水闸室、暗渠。', '走到结算灯。选“结算”，进结局；选“继续”，沿月光井回寝殿，整座神殿左右翻面，再走一遍。')


def steps_panel(B, box):
    x0, y0, x1, y1 = box; d = ImageDraw.Draw(B); d.rounded_rectangle(box, 22, fill=(24, 22, 38), outline=(92, 80, 116), width=3); text(d, (x0 + 44, y0 + 70), '一圈怎么走', font(54, 900, True), (255, 240, 212), 'lm'); y = y0 + 146; f = font(35, 600)
    for i, t in enumerate(STEPS):
        L = wrap(t, f, x1 - x0 - 170); badge(d, (x0 + 74, y + 24), str(i + 1), 26, GOLD, (50, 28, 6)); [text(d, (x0 + 122, y + 4 + 50 * j), l, f, (236, 230, 240), 'la') for j, l in enumerate(L)]; y += 50 * len(L) + 28
    y += 6; d.line([(x0 + 44, y), (x1 - 44, y)], fill=(92, 80, 116), width=2); y += 26; badge(d, (x0 + 74, y + 24), '越', 26, VIOLET, (34, 12, 66))
    for j, l in enumerate(wrap('走紫线就是越轨：当前这间房立刻左右翻面（子环），要逆解或硬解才出得去。', f, x1 - x0 - 170)): text(d, (x0 + 122, y + 4 + 50 * j), l, f, (226, 206, 255), 'la')


def main():
    H = HEAD + sum(int(2 * HX[k] * K) + GAP for k in HX) + TAB; B = Image.new('RGB', (W, H), INK); d = ImageDraw.Draw(B)
    text(d, (150, 150), '圆 · 莫比乌斯环', font(60, 700, True), (206, 196, 214), 'ls'); text(d, (150, 276), '新地编 平面关卡图', font(112, 900, True), (255, 240, 212), 'ls'); text(d, (1190, 268), '三层俯视，北在左、东在上；细格 1 米，粗格 5 米', font(34, 500), (190, 184, 204), 'ls'); text(d, (1190, 212), '白色点划线是镜面：所有的门都开在这条线上', font(34, 500), (226, 232, 255), 'ls')
    # 图例
    x0, y0 = 2330, 84; f = font(33, 600)
    def it(col, row, fn, t): x, y = x0 + [0, 620, 1290, 1960, 2500][col], y0 + row * 78; fn(x, y); text(d, (x + 104, y), t, f, (232, 226, 238), 'lm')
    it(0, 0, lambda x, y: (line(d, [(x, y), (x + 80, y)], GOLD, 8), arrow(d, (x + 44, y), 0, (255, 246, 220), 13)), '一圈的主路线'); it(0, 1, lambda x, y: dashed(d, [(x, y), (x + 84, y)], (255, 226, 160), 7, 18, 12), '头一回的绕路（先开锁）'); it(0, 2, lambda x, y: dashed(d, [(x, y), (x + 84, y)], (176, 240, 176), 7, 18, 12), '奉献库支线')
    it(1, 0, lambda x, y: (dashed(d, [(x, y), (x + 70, y)], VIOLET, 8, 16, 11), arrow(d, (x + 78, y), 0, VIOLET, 17)), '捷径：越轨，进子环'); it(1, 1, lambda x, y: dashed(d, [(x, y), (x + 84, y)], (255, 96, 74), 6, 18, 12), '巡逻路线'); it(1, 2, lambda x, y: sector(d, (x + 4, y), 0, 30, 78, (150, 54, 44), RED, 3), '视锥，按策划案原数画')
    def lamp(x, y): d.ellipse((x + 22, y - 24, x + 70, y + 24), fill=(60, 32, 8), outline=GOLD, width=4); flame(d, (x + 46, y), 15)
    def fin(x, y): d.ellipse((x + 16, y - 30, x + 76, y + 30), outline=GOLD, width=6); flame(d, (x + 46, y), 16)
    def sg(x, y): d.rounded_rectangle((x + 30, y - 24, x + 64, y + 24), 15, fill=IVORY, outline=(120, 76, 30), width=3); text(d, (x + 47, y - 1), '轨', font(24, 800), (40, 24, 14), 'mm')
    it(2, 0, lamp, '灯龛：存档、躲避'); it(2, 1, fin, '结算灯：结算或再走一圈'); it(2, 2, sg, '仪轨牌'); it(3, 0, lambda x, y: badge(d, (x + 46, y), '藏', 23, BLUE, (6, 22, 44), (230, 244, 255)), '藏点'); it(3, 1, lambda x, y: badge(d, (x + 46, y), '1', 23, (250, 250, 255), (30, 20, 60), (150, 110, 230)), '上下层接口'); it(3, 2, lambda x, y: (d.rounded_rectangle((x + 28, y - 6, x + 66, y + 24), 6, fill=RED), d.arc((x + 35, y - 26, x + 59, y + 6), 180, 360, fill=(255, 235, 225), width=6)), '先锁后开')
    for i, (c, t) in enumerate((('A', '道具 · 通行'), ('B', '道具 · 证物'), ('C', '道具 · 生路'))): it(4, i, lambda x, y: badge(d, (x + 50, y), c, 19, dict(A=GREEN, B=(255, 252, 240), C=AMBERC)[c], (14, 14, 22), shape='d'), t)
    y = HEAD; pos = {}
    for k in ('up', 'low', 'deep'):
        bs = base(k); im, P = overlay(k, bs); (k == 'up') and (keep := (bs, im.copy())); im = labels(k, im); B.paste(im, (0, y)); pos[k] = y; y += im.height + GAP
    flip_panel(B, keep, (int((74.2 - S0) * K), pos['deep'] + 40, W - 60, pos['deep'] + int(2 * HX['deep'] * K) - 10)); steps_panel(B, (150, pos['low'] + 300, int((26.4 - S0) * K), pos['low'] + 1200))
    d = ImageDraw.Draw(B); Q = lambda k, x, s: ((s - S0) * K, pos[k] + (HX[k] - x) * K)
    # 引注
    note(d, Q('up', -8.6, 108), Q('up', -13.3, 104.0), '走侧廊：不踩红毯就是越轨，圣堂当场翻面', VIOLET); note(d, Q('up', -7.7, 88.6), Q('up', -13.3, 80.4), '寻神者一圈横穿红毯两次，卡着空当过', (255, 176, 150)); note(d, Q('up', -3.4, 24.4), Q('up', -7.6, 17.2), '走干路：不涉水\n也是越轨', VIOLET); note(d, Q('up', -5.2, 36.4), Q('up', -9.0, 31.0), '从旧轿底下钻过去', VIOLET); note(d, Q('up', -7.1, 50.6), Q('up', -11.6, 46.4), '西传菜梯被木箱堵着，要撬棍', VIOLET); note(d, Q('up', -4.6, 56.5), Q('up', -11.6, 57.2), '守卫走桌子西侧，\n你走东侧', (255, 176, 150))
    note(d, Q('low', -4.7, 29.2), Q('low', -9.2, 27.2), '活板直落暗渠南端，\n省掉墓窖和水闸室', VIOLET); note(d, Q('low', 11.3, 72.8), Q('low', 14.9, 80.4), '从床单中间穿过去：\n影子比人先到', VIOLET); note(d, Q('low', 0, 118.5), Q('low', -8.2, 119.2), '头一回从上面下来打不开；\n从厨房绕到大厅，拨开闩，\n上下层才连成一圈', (255, 176, 150)); note(d, Q('low', -1.0, 59.2), Q('low', -6.2, 57.0), '竖井一路通到墓窖', (226, 214, 255))
    note(d, Q('deep', 0, 8.5), Q('deep', -8.0, 1.0), '结算灯：选“结算”进结局；\n选“继续”，沿月光井回到寝殿，\n整座神殿左右翻面', GOLD); note(d, Q('deep', -6.95, 21.6), Q('deep', -9.6, 16.4), '矮龛两侧都有，一半封着铁栅；翻面时铁栅换边', BLUE); note(d, Q('deep', 0, 50.2), Q('deep', -8.6, 36.2), '第十七个龛是空的，它就是出口', GOLD)
    # 表
    y0 = H - TAB + 20; cw = (W - 300) / 8; text(d, (150, y0 + 30), '45 件道具落点与牌文样例', font(44, 900, True), (255, 240, 212), 'lm'); text(d, (760, y0 + 34), '道具按策划案的房间语义落位；牌文是样例，黑字两条明规第一圈就有，红字暗规从第二圈起生效', font(30, 500), (190, 184, 204), 'lm')
    for i, r in enumerate(ROOMS):
        x, yy = 150 + (i % 8) * cw, y0 + 86 + (i // 8) * 388; d.rounded_rectangle((x, yy, x + cw - 18, yy + 368), 14, fill=(27, 24, 40), outline=(74, 64, 92), width=2); text(d, (x + 22, yy + 40), r, font(34, 900, True), GOLD, 'lm'); text(d, (x + 110, yy + 40), ROOMS[r], font(32, 800, True), (255, 248, 232), 'lm')
        for j, c in enumerate('ABC'): yj = yy + 92 + j * 50; badge(d, (x + 42, yj), c, 17, dict(A=GREEN, B=(255, 252, 240), C=AMBERC)[c], (14, 14, 22), shape='d'); text(d, (x + 76, yj), ITEMS['%s-%s' % (r, c)][0], font(30, 600), (238, 232, 240), 'lm')
        a, b, c = RULES[r]; d.rounded_rectangle((x + 20, yy + 236, x + cw - 38, yy + 350), 10, fill=(240, 232, 214)); text(d, (x + 38, yy + 268), a + ' ／ ' + b, font(28, 700), (44, 30, 20), 'lm'); text(d, (x + 38, yy + 318), c, font(28, 700), (176, 34, 30), 'lm')
    x, yy = 150 + 7 * cw, y0 + 86 + 388; d.rounded_rectangle((x, yy, x + cw - 18, yy + 368), 14, fill=(38, 30, 52), outline=VIOLET, width=2)
    for i, l in enumerate(wrap('巡逻路线、藏点、捷径和牌文都是先摆的建议，等关卡组定。视锥照策划案的数：守卫 60°、7米；寻神者 70°、8米，外加 12米白灯；侍祭 120°、6米。寻神者、侍祭、老厨娘还没有定稿人设，模型里是占位。', font(29, 600), cw - 66)): text(d, (x + 24, yy + 26 + i * 42), l, font(29, 600), (232, 222, 246), 'la')
    B.save(OUT, quality=93, subsampling=0); print('OK', B.size)


if __name__ == '__main__': main()
