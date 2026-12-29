# 剖面总图：渲染 + 剖切墙体、山体、夜空、路线、标注
# 用法: python -s src/board_section.py 渲染png 输出jpg
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random
import numpy as np, cv2
from draw import *
from post import imread
from level_data import *
SRC, OUT = sys.argv[1], sys.argv[2]
S0, S1, RZ0, RZ1 = -3.0, 133.0, -13.5, 30.5; ZT, ZB = 37.0, -19.0
raw = imread(SRC); raw = raw[..., 2::-1].astype(np.float32) / (65535 if raw.dtype == np.uint16 else 255); W = raw.shape[1]; K = W / (S1 - S0); H = int(round((ZT - ZB) * K))
P = lambda s, z: ((s - S0) * K, (ZT - z) * K)


def arch2d(s, r, n=18):
    h = s / 2
    if r > h + 1e-6:
        c = (r * r - h * h) / s; R = h + c; a1 = math.pi - math.atan2(r, c); L = [(c + R * math.cos(math.pi + (a1 - math.pi) * i / n), R * math.sin(math.pi + (a1 - math.pi) * i / n)) for i in range(n + 1)]; return L + [(-x, z) for x, z in reversed(L[:-1])]
    R = (h * h + r * r) / (2 * r); p0 = math.asin(min(1, h / R)); return [(R * math.sin(-p0 + 2 * p0 * i / (2 * n)), r - R + R * math.cos(-p0 + 2 * p0 * i / (2 * n))) for i in range(2 * n + 1)]


arc = lambda c, w, z, r: [(c - x, z + q) for x, q in arch2d(w, r)]                 # 从 s 大的一侧走到小的一侧
def dome(c, R, z, r, eye, top):
    D = arc(c, 2 * R, z, r); L = [p for p in D if p[0] - c >= eye]; M = [p for p in D if c - p[0] >= eye]; return L + ([(c + eye, top), (c - eye, top)] if eye else [p for p in D if abs(p[0] - c) < eye]) + M


V = []; A = lambda *p: V.append(list(p))
A((1, 13), (16, 13), *dome(8.5, 7.5, 19.0, 5.6, 1.1, 26.2)); A((7.42, 13.05), (9.58, 13.05), (9.58, -2.2), (7.42, -2.2))
A((17, 13), (18.5, 13), (18.5, 12.4), (25.5, 12.4), (25.5, 13), (27, 13), *arc(24.5, 5, 15.85, 2.75), *arc(19.5, 5, 15.85, 2.75))
A((28, 13), (32.2, 13), (32.2, 12.5), (28, 12.5), (28, 8), (45, 8), (45, 21.8), (42.2, 22.3), (39.3, 21.8), (36.5, 22.3), (33.7, 21.8), (30.8, 22.3), (28, 21.8)); A((46, 8), (62, 8), (62, 21.2), (46, 21.2)); A((63, 8), (78, 8), (78, 17.3), (63, 17.3))
A((79, 8), (107, 8), *[(107 + .36 * (i // 2 + (1 if i % 2 else 0) - (1 if i % 2 else 0)), 8 + .175 * ((i + 1) // 2)) for i in range(12)], (109, 9.05), (114.9, 9.05), (114.9, 8), (118, 8), *[(118 - 3.25 * i, 26.5 + (.6 if i % 2 else 0)) for i in range(13)])
A((119, 0), (130, 0), *dome(124.5, 5.5, 15.4, 4.6, .8, 20.6))
A((93, 0), (118, 0), *arc(115.5, 5, 4.2, 2.35), (112.95, 4.7), (112.42, 4.9), *dome(105.5, 6.92, 5.3, 1.95, 1.3, 7.38), (98.58, 4.9), (98.05, 4.7), *arc(95.5, 5, 4.2, 2.35))
A((68, 0), (79.4, 0), (79.4, 7.38), (68, 7.38)); A((79, 0), (92, 0), *[q for c in (89.9, 85.7, 81.5) for q in arc(c, 4.2, 3.4, 3.25)], (79, 3.4))
A((58.1, -5.5), (62.9, -5.5), *dome(60.5, 2.4, 6.0, 1.3, 0, 0)); A((63.9, 0), (67, 0), *arc(65.45, 3.1, 2.35, 1.7))
A((46, 3.2), (57, 3.2), (57, 7.15), (46, 7.15)); A((28, 0), (39.3, 0), *[q for i in range(16) for q in ((39.3 + .3 * i, .2 * (i + 1)), (39.6 + .3 * i, .2 * (i + 1)))], (45, 3.2), (45, 6.8), (28, 6.8))
A((32, -9.6), (43, -9.6), (43, -7.4), (41.9, -6.35), (40.4, -6.05), (40.4, -5.5), (43, -5.5), (43, -.85), (32, -.85)); A((14.5, -9.9), (31, -9.9), (31, -2.7), (14.5, -2.7)); A((2.5, -9.9), (14.5, -9.9), *dome(8.5, 6.0, -4.1, 2.5, 1.0, -1.4))
A((49.5, -5.5), (71.5, -5.5), *arc(69.3, 4.1, -2.75, 1.75), *arc(65.3, 3.5, -2.75, 1.55), (63.3, -2.75), (63.3, -1.3), (57.7, -1.3), (57.7, -2.75), *arc(55.7, 3.5, -2.75, 1.55), *arc(51.7, 4.1, -2.75, 1.75))
for a, b, z, h in ((16, 17, 13, 3.9), (27, 28, 13, 3.9), (45, 46, 8, 3.9), (62, 63, 8, 3.9), (78, 79, 8, 3.9), (118, 119, 8, 3.9), (118, 119, 0, 3.9), (92, 93, 0, 3.9), (67, 68, 0, 3.9), (62.7, 63.9, 0, 3.2), (57, 58.4, 3.2, 3.2), (45, 46, 3.2, 3.6), (43, 49.6, -5.5, 3.4), (31, 32, -9.9, 5.7), (14.3, 14.7, -9.9, 5.3)): A((a - .02, z), (b + .02, z), (b + .02, z + h), (a - .02, z + h))


def mask(polys, ss=2):
    M = Image.new('L', (W * ss, H * ss), 0); d = ImageDraw.Draw(M); [d.polygon([(x * ss, y * ss) for x, y in (P(*q) for q in p)], fill=255) for p in polys]; return np.asarray(M.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


def base():
    void = mask(V); y0 = int(round((ZT - RZ1) * K)); cut = np.zeros((H, W), np.uint8); cm = imread('out/F_mask.png').astype(np.float32)[..., 0] / 65535; n0 = min(cm.shape[0], H - y0)
    bgc = raw[4:40, 4:40].reshape(-1, 3).mean(0); gap = np.abs(raw - bgc).max(2) < .006; zr = RZ1 - np.arange(raw.shape[0])[:, None] / K; sr = np.arange(W)[None] / K + S0; yard = (sr > 67.9) & (sr < 79.45) & (zr > -.1) & (zr < 7.4); blk = raw.max(2) < .0075; pool = ((zr < -9.40) & (sr < 43.2)) | ((zr < 12.95) & (zr > 12.2) & (sr > 18.3) & (sr < 25.7))
    global SKYM, WATM; SKYM, WATM = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); SKYM[y0:y0 + n0] = (gap & yard)[:n0]; WATM[y0:y0 + n0] = (blk & pool)[:n0]
    cut[y0:y0 + n0] = (((cm > .4) & (raw.max(2) < .035)) | (gap & ~yard) | (blk & ~pool))[:n0]; cut = cv2.morphologyEx(cut, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); n_, lab, st, _ = cv2.connectedComponentsWithStats(cut, connectivity=4)
    for i in range(1, n_):
        if st[i][4] < 70 or min(st[i][2], st[i][3]) < 4: cut[lab == i] = 0      # 太碎的不填
    cutf = cv2.GaussianBlur(cut.astype(np.float32), (0, 0), .8); r = int(.95 * K); ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); body = cv2.dilate((void > .5).astype(np.uint8), ker)
    roofs = [[(27.05, 18), (45.95, 18), (45.95, 23.5), (27.05, 23.5)], [(78.05, 20), (118.95, 20), (118.95, 28.3), (78.05, 28.3)], [(16, 16), (28, 16), (28, 19.7), (16, 19.7)]]; body |= (mask(roofs, 1) > .5).astype(np.uint8)
    # 净足所底下的托拱、室与室之间的夹缝都填实；只留寝殿与主楼之间的小天井
    A2 = [(16.2, 12.2), (27.6, 12.2), (27.6, 6.0), *arc(21.95, 10.4, 6.0, 5.2), (16.2, 6.0)]; body |= (mask([A2], 1) > .5).astype(np.uint8)
    mouth = mask([[(-3.2, -9.9), (2.52, -9.9), (2.52, -6.3), (2.0, -6.25), (-3.2, -6.25)]], 1); body[mouth > .5] = 0      # 暗渠尽头的洞口直通外海
    inv = (1 - body).astype(np.uint8); n_, lab, st, ce = cv2.connectedComponentsWithStats(inv, connectivity=4)
    for i in range(1, n_):
        x, y, w, h, a = st[i]; cs, cz = ce[i][0] / K + S0, ZT - ce[i][1] / K
        if a < W * H * .25 and not (14 < cs < 28 and cz > -2.5) and cs > 3: body[lab == i] = 1
    body = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 1.2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); ss, zz = xx / K + S0, ZT - yy / K; rg = np.random.RandomState(7); up = lambda a, b, s_: cv2.resize(np.random.RandomState(s_).rand(a, b).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); n1, n2, n3 = up(40, 100, 7), up(230, 560, 8), rg.rand(H, W).astype(np.float32)
    ground = np.interp(ss + (n1 - .5) * .9 + (n2 - .5) * .25, [-3, -.3, .1, .7, 1.6, 16.22, 16.26, 17.0, 17.3, 18.0, 133], [-19, -19, -9.8, 4.0, 12.4, 12.4, 5.95, 5.95, 3.0, -.05, -.05]); ground = np.where((ss > 16.3) & (ss < 17.0), 5.95, ground); ground = np.where(ss > 18.4, -.05, ground); earth = (np.clip((ground - zz) * K / 2, 0, 1) * (1 - mouth))[..., None]
    t = np.clip((zz - ZB) / (ZT - ZB), 0, 1)[..., None]; sky = np.array([.060, .064, .150]) * (1 - t) + np.array([.020, .024, .062]) * t
    sky += np.exp(-((ss - 99) / 36) ** 2 - ((zz - 24) / 12) ** 2)[..., None] * np.array([.17, .095, .04]) * .55 + np.exp(-((ss - 8.5) / 15) ** 2 - ((zz - 31) / 10) ** 2)[..., None] * np.array([.09, .12, .25]) * .9; sky += (n1[..., None] - .5) * .02
    star = np.zeros((H, W), np.float32); rs = random.Random(3)
    for _ in range(900): star[rs.randrange(int((ZT - 8) * K)), rs.randrange(W)] = rs.random() ** 4 * 1.3
    sky += cv2.GaussianBlur(star, (0, 0), 1.15)[..., None] * 5 * np.array([.75, .82, 1.0]); md = np.hypot(ss - 8.5, zz - 33.6); moon = np.clip((1.25 - md) * K / 2, 0, 1)[..., None]; sky += np.exp(-(md / 3.4) ** 2)[..., None] * np.array([.30, .36, .52]) * .55; sky = sky * (1 - moon) + np.array([.90, .93, 1.0]) * (.90 + .16 * n2[..., None]) * moon
    warp = (zz * 1.0 + 1.1 * np.sin(ss * .13 + .6) + .9 * (n1 - .5)); s1_, s2_, s3_ = up(150, 34, 11), up(420, 90, 12), up(900, 260, 13); strata = .5 + .5 * np.sin(warp * 5.2 + 3 * s1_); rk = .50 + .24 * strata + .52 * (s1_ - .5) + .40 * (s2_ - .5) + .30 * (s3_ - .5); rock = np.array([.172, .146, .168]) * rk[..., None] + (n3[..., None] - .5) * .018; rock = rock * (.40 + .70 * np.clip((zz - ZB) / (2 - ZB), 0, 1)[..., None]); ed = np.clip((ground - zz) * 1.1, 0, 1)[..., None]; rock = rock * (1 + .55 * np.exp(-ed * 3.2))
    solid = np.array([.290, .240, .225]) * (.84 + .22 * n2[..., None] + .10 * (n3[..., None] - .5)) * (1 - .10 * ((np.floor(zz / .46) % 2)[..., None])); joint = ((np.abs((zz / .46) % 1 - .5) > .47) | (np.abs(((ss + .45 * (np.floor(zz / .46) % 2)) / .9) % 1 - .5) > .485))[..., None]; solid = solid * np.where(joint, .80, 1.0)
    wat = np.clip((-9.45 - zz) * K / 2, 0, 1)[..., None] * (ss < 2.0)[..., None]; sky = sky * (1 - wat) + np.array([.045, .115, .160]) * (1 + .35 * np.sin(zz * 20 + ss * 2)[..., None]) * np.clip(1 + (zz[..., None] + 9.45) / 14, .25, 1) * wat
    bg = sky * (1 - earth) + rock * earth; b = body[..., None]; bg = bg * (1 - b) + solid * b
    full = np.zeros((H, W, 3), np.float32); full[y0:y0 + raw.shape[0]] = raw[:min(raw.shape[0], H - y0)]
    dist = cv2.distanceTransform((void > .5).astype(np.uint8), cv2.DIST_L2, 5); ao = (1 - .42 * np.exp(-dist / (K * .15)))[..., None]; lit = np.clip(full * 1.20, 0, 1) ** .90; v = void[..., None]
    full_w = cv2.GaussianBlur(WATM, (0, 0), 1)[..., None]; full_s = cv2.GaussianBlur(SKYM, (0, 0), .8)[..., None]; lit = lit + .020 * (1 - lit); lit = lit * (1 - full_s) + np.array([.050, .062, .150]) * full_s; lit = lit * (1 - full_w) + np.array([.030, .120, .150]) * full_w
    im = bg * (1 - v) + lit * ao * v; c_ = cutf[..., None] * v; im = im * (1 - c_) + solid * 1.06 * c_
    # 一柱月光，从天上穿过寝殿地心，直落结算灯
    beam = np.exp(-((ss - 8.5) / .85) ** 4) * ((zz < 32.4) & (zz > -9.4)) * np.interp(zz, [-9.4, 0, 13, 26, 32.4], [.50, .42, .26, .18, .02]); beam = cv2.GaussianBlur(beam.astype(np.float32), (0, 0), 5)[..., None] * (1 - b * (1 - v)); im = im + beam * np.array([.52, .66, 1.0]) * .62
    e = cv2.GaussianBlur(cv2.morphologyEx(((void > .5) & (cut == 0)).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.25)[..., None]; im += e * np.array([1.0, .80, .52]) * .78
    e = cv2.GaussianBlur(cv2.morphologyEx((body > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)[..., None]; im += e * np.array([.8, .70, .66]) * .34 * (1 - v)
    return Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))


def main():
    im = base(); SS = 2; big = im.resize((W * SS, H * SS), Image.BICUBIC).convert('RGBA'); k = K * SS; Q = lambda s, z: ((s - S0) * k, (ZT - z) * k); d = ImageDraw.Draw(big)
    # 屋脊小尖
    def crest(a, b, z, st=1.25, h=.55, cross=True):
        n = int((b - a) / st)
        for i in range(n + 1): s = a + (b - a) * i / n; x, y = Q(s, z); d.polygon([(x - 9, y), (x, y - h * k), (x + 9, y)], fill=(92, 78, 76)); d.ellipse((x - 8, y - h * k - 8, x + 8, y - h * k + 8), fill=(150, 118, 84))
        if cross:
            for s in (a, b): x, y = Q(s, z); d.line([(x, y), (x, y - 1.9 * k)], fill=(150, 118, 84), width=9); d.ellipse((x - 24, y - 1.62 * k - 24, x + 24, y - 1.62 * k + 24), outline=(196, 152, 92), width=7)
    crest(27.6, 45.4, 23.5); crest(78.6, 118.4, 28.3); crest(16.8, 27.2, 19.7, cross=False); crest(46.6, 61.4, 22.15, cross=False); crest(63.6, 77.4, 18.25, cross=False)
    off = lambda R, h: [(s, z + h) for s, z in R]; up = [(8.5, 13.0), (32.3, 13), (40.6, 8), (118.4, 8), (120.2, 8)] + [(s, z) for x, s, z in MAIN_UP2]; low = [(119.6, 0), (64.2, 0), (62.2, 0)] + [(s, z) for x, s, z in MAIN_DEEP[:51]] + [(59.0, -5.5), (49.6, -5.5), (40.4, -5.5), (35.2, -9), (15.6, -9), (11.0, -9), (9.9, -8.84)]
    G, B_ = off(up + low, 1.02), off(up + low, .58); g1, b1 = [Q(*q) for q in G], [Q(*q) for q in B_]
    glow(big, lambda g: line(g, g1, (*GOLD, 255), 26), 18, .85); d = ImageDraw.Draw(big); line(d, b1, (24, 30, 60), 14); line(d, b1, SILVER, 8); line(d, g1, (84, 46, 8), 18); line(d, g1, GOLD, 11); arrows(d, g1, (255, 248, 226), 22, 520, 330); arrows(d, b1, (236, 244, 255), 15, 520, 600)
    # 月光井里的半个扭转：一条带子，正面金、背面银
    n = 90; za, zb = -7.2, 13.6; L = []
    for i in range(n + 1): t = i / n; z = za + (zb - za) * t; ph = math.pi * (.5 - .5 * math.cos(math.pi * max(0, min(1, (t - .08) / .84)))); w = .46 * math.cos(ph); L.append((8.5 - w, 8.5 + w, z, w, ph))
    glow(big, lambda g: [g.polygon([Q(a[0], a[2]), Q(a[1], a[2]), Q(b[1], b[2]), Q(b[0], b[2])], fill=(230, 226, 255, 255)) for a, b in zip(L, L[1:])], 22, .55); d = ImageDraw.Draw(big)
    for a, b in zip(L, L[1:]):
        f = a[3] > 0; sh = .55 + .45 * abs(math.cos(a[4])); c = tuple(int(v * sh) for v in (GOLD if f else SILVER)); d.polygon([Q(a[0], a[2]), Q(a[1], a[2]), Q(b[1], b[2]), Q(b[0], b[2])], fill=c)
    for side in (0, 1): d.line([Q(q[side], q[2]) for q in L], fill=(255, 250, 235), width=4)
    for z in (-4.2, -1.4): arrow(d, Q(8.5, z), -math.pi / 2, (90, 50, 10), 20)
    for z in (7.4, 10.4): arrow(d, Q(8.5, z), -math.pi / 2, (36, 46, 92), 20)
    # 头一回的绕路、活板捷径
    fd = [Q(*q) for q in off([(46.6, 8), (47.4, 8), (54.4, 3.2), (57.2, 3.2), (58.6, 3.2), (61.6, 1.6), (59.6, .8), (62.6, 0), (66.8, 0)], 1.55)]; dashed(d, fd, (60, 36, 8), 16, 30, 22); dashed(d, fd, (255, 226, 160), 9, 30, 22); arrow(d, fd[-1], 0, (255, 240, 206), 24)
    br = [Q(*q) for q in off([(48.6, 3.2), (45, 3.2), (39.4, 0), (29.7, 0)], 1.0)]; dashed(d, br, (30, 60, 34), 16, 30, 22); dashed(d, br, (176, 240, 176), 9, 30, 22); hv = [Q(29.6, .9), Q(29.6, -7.6)]; glow(big, lambda g: line(g, hv, (*VIOLET, 255), 22), 14, .7); d = ImageDraw.Draw(big); dashed(d, hv, (52, 22, 92), 18, 26, 18); dashed(d, hv, VIOLET, 11, 26, 18); arrow(d, hv[1], math.pi / 2, VIOLET, 30)
    def lampicon(s, z, t=None):
        nonlocal d; p = Q(s, z); glow(big, lambda g: g.ellipse((p[0] - 60, p[1] - 60, p[0] + 60, p[1] + 60), fill=(255, 190, 80, 255)), 26, .8); d = ImageDraw.Draw(big); d.ellipse((p[0] - 36, p[1] - 36, p[0] + 36, p[1] + 36), fill=(60, 32, 8), outline=GOLD, width=6); flame(d, p, 23); t and text(d, (p[0] + 48, p[1]), t, font(40, 800), GOLD, 'lm', 6)
    lampicon(11.4, 17.9, '灯龛'); lampicon(28.9, 11.55, '灯龛'); lampicon(101.2, 3.6, '灯龛（在西墙）'); lampicon(70.0, -2.6); p = Q(8.5, -8.2 + .9); glow(big, lambda g: g.ellipse((p[0] - 130, p[1] - 130, p[0] + 130, p[1] + 130), fill=(255, 214, 130, 255)), 52, .75); d = ImageDraw.Draw(big); d.ellipse((p[0] - 62, p[1] - 62, p[0] + 62, p[1] + 62), fill=(58, 32, 8), outline=GOLD, width=12); flame(d, p, 38); text(d, (p[0] + 84, p[1] - 6), '结算灯', font(54, 900, True), GOLD, 'lm', 7)
    p = Q(118.5, 2.5); d.rounded_rectangle((p[0] - 32, p[1] - 12, p[0] + 32, p[1] + 34), 8, fill=RED, outline=(255, 235, 225), width=4); d.arc((p[0] - 21, p[1] - 44, p[0] + 21, p[1] + 8), 180, 360, fill=(255, 235, 225), width=9)
    im = big.resize((W, H), Image.LANCZOS).convert('RGB'); d = ImageDraw.Draw(im)
    # 房间名
    LB = dict(R01=(-1.6, 31.0, 8.6), R02=(17.2, 22.6, 10), R03=(28.2, 27.0, 17), R04=(46.2, 25.6, 16), R05=(63.2, 21.4, 15), R06=(79.2, 31.6, 39), R07=(118.4, 24.6, 14), R12=(17.6, 5.4, 9.6), R09=(46.2, 1.15, 11), R10=(73.4, -5.6, 14), R11=(73.4, -2.2, 20), R08=(94.2, -2.2, 24), R15=(50.2, -7.9, 22), R13=(32.2, -12.4, 13.4), R14=(13.2, -12.4, 18))
    LINK_ = dict(R10=[(73.1, -5.2), (70.4, -1.9), (66.2, -.6)], R12=[(26.0, 5.75), (27.5, 5.75)])
    HK = dict(HOOK, R01='起点灯龛。\n地心铜栅正对着终点那盏灯', R02='规矩要涉水，\n走两侧干路就是越轨', R09='两口大灶，一口烧着，\n一口冷的能躲')
    for r, (s, z, w) in LB.items():
        x, y = P(s, z); f1, f2, f3 = font(46, 900, True), font(42, 800, True), font(28, 500); text(d, (x, y), r, f1, GOLD, 'ls', 3); text(d, (x + tw(r, f1) + 14, y), ROOMS[r], f2, (255, 248, 232), 'ls', 3)
        for i, h in enumerate([q for l in HK[r].split('\n') for q in wrap(l, f3, w * K + 200)]): text(d, (x, y + 14 + i * 36), h, f3, (214, 208, 222), 'la', 3)
        if r in LINK_: L_ = [P(*q) for q in LINK_[r]]; d.line(L_, fill=(214, 208, 222), width=2); d.ellipse((L_[-1][0] - 5, L_[-1][1] - 5, L_[-1][0] + 5, L_[-1][1] + 5), fill=(214, 208, 222))
    def note(s, z, t, col, a='la'):
        for i, l in enumerate(t.split('\n')): x, y = P(s, z); text(d, (x, y + i * 36), l, font(28, 700), col, a, 4)
    note(30.3, -.55 - .55, '活板：省掉墓窖和水闸室', VIOLET); note(10.2, 7.8, '月光井\n半个扭转', (226, 226, 255)); note(117.6, -1.35, '头一回闩着，要绕到大厅这边拨开', (255, 176, 150), 'ra'); note(57.6, 10.3, '', GOLD)
    text(d, P(45.4, 34.9), '圆 · 莫比乌斯环', font(58, 700, True), (206, 196, 214), 'ms'); text(d, P(45.4, 31.2), '新地编 整座剖面', font(118, 900, True), (255, 240, 212), 'ms'); text(d, P(45.4, 29.5), '从中轴剖开往东看，北在左。15 间房全部按机制策划案 v0.2 重排', font(34, 500), (196, 190, 210), 'ms')
    # 读图
    x0, y0 = P(96.2, -6.4); x1, y1 = P(131.6, -18.0); d.rounded_rectangle((x0, y0, x1, y1), 18, fill=(20, 18, 32), outline=(92, 80, 116), width=3); x, y = x0 + 44, y0 + 58; f = font(33, 600)
    for c, w, t in ((GOLD, 9, '第一圈：正面'), (SILVER, 7, '第二圈：反面，整座神殿左右镜像')): line(d, [(x, y), (x + 96, y)], c, w); arrow(d, (x + 52, y), 0, (255, 252, 240), 13); text(d, (x + 122, y), t, f, (236, 230, 240), 'lm'); y += 54
    for c, t in (((255, 226, 160), '头一回的绕路'), ((176, 240, 176), '奉献库支线'), (VIOLET, '捷径（越轨，触发子环）')): dashed(d, [(x, y), (x + 100, y)], c, 8, 20, 14); text(d, (x + 122, y), t, f, (236, 230, 240), 'lm'); y += 54
    for i, l in enumerate(('金线和银线其实是同一条带子。走到结算灯选“继续”，', '顺着月光井转半圈，从寝殿出来时左右全反；', '再走一圈又翻回来。这就是莫比乌斯环。')): text(d, (x, y + 8 + i * 44), l, font(31, 500), (214, 208, 224), 'la')
    def ic(row, fn, t): xx, yy = x1 - 470, y0 + 218 + row * 62; fn(xx, yy); text(d, (xx + 44, yy), t, f, (236, 230, 240), 'lm')
    ic(0, lambda a, b: (d.ellipse((a - 22, b - 22, a + 22, b + 22), fill=(60, 32, 8), outline=GOLD, width=4), flame(d, (a, b), 14)), '灯龛：存档、躲避'); ic(1, lambda a, b: (d.ellipse((a - 27, b - 27, a + 27, b + 27), outline=GOLD, width=6), flame(d, (a, b), 15)), '结算灯：终点'); ic(2, lambda a, b: (d.rounded_rectangle((a - 19, b - 5, a + 19, b + 22), 5, fill=RED, outline=(255, 235, 225), width=2), d.arc((a - 12, b - 25, a + 12, b + 6), 180, 360, fill=(255, 235, 225), width=6)), '先锁后开的门')
    xs, ys = x1 - 480, y0 + 96; d.line([(xs, ys), (xs + 10 * K, ys)], fill=(240, 234, 244), width=5); [d.line([(xs + q * K, ys - 11), (xs + q * K, ys + 11)], fill=(240, 234, 244), width=4) for q in (0, 5, 10)]; text(d, (xs, ys + 16), '0', font(26, 600), (214, 208, 224), 'ma'); text(d, (xs + 5 * K, ys + 16), '5', font(26, 600), (214, 208, 224), 'ma'); text(d, (xs + 10 * K, ys + 16), '10 米', font(26, 600), (214, 208, 224), 'ma'); figure(d, (xs + 30, ys - 6), 1.7 * K, (255, 226, 170)); text(d, (xs + 60, ys - 40), '玩家 1.7 米', font(26, 600), (214, 208, 224), 'lm')
    im.save(OUT, quality=93, subsampling=0); print('OK', im.size)


main()
