# 画图公用：字体、图标、线
import math, re
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter
GOLD, SILVER, VIOLET, RED, BLUE, GREEN, AMBERC, IVORY = (255, 205, 110), (190, 212, 255), (196, 140, 255), (255, 92, 70), (110, 190, 255), (120, 226, 150), (255, 168, 72), (246, 238, 222)
INK = (12, 11, 20)


@lru_cache(None)
def font(size, w=500, serif=False):
    f = ImageFont.truetype('C:/Windows/Fonts/' + ('NotoSerifSC-VF.ttf' if serif else 'NotoSansSC-VF.ttf'), size); f.set_variation_by_axes([w]); return f


def tw(t, f): return f.getlength(t)


def text(d, xy, t, f, fill=IVORY, anchor='la', halo=0, hc=INK):
    d.text(xy, t, font=f, fill=fill, anchor=anchor, stroke_width=halo, stroke_fill=hc)


def resample(P, step):
    """折线按弧长均匀取点"""
    out, acc = [P[0]], 0.0
    for a, b in zip(P, P[1:]):
        L = math.dist(a, b)
        if L < 1e-9: continue
        t = step - acc
        while t <= L: out.append((a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)); t += step
        acc = L - (t - step)
    return out


def smooth(P, r=3, it=2):
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P, P[1:]): Q += [(a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75)]
        P = Q + [P[-1]]
    return P


def line(d, P, col, w): d.line(P, fill=col, width=int(w), joint='curve'); [d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=col) for x, y in (P[0], P[-1])]


def dashed(d, P, col, w, on, off):
    Q = resample(P, max(2.0, on / 8)); st = max(2.0, on / 8); n1, n2 = max(1, round(on / st)), max(1, round(off / st)); i = 0
    while i < len(Q) - 1: seg = Q[i:i + n1 + 1]; (len(seg) > 1) and line(d, seg, col, w); i += n1 + n2


def arrow(d, p, ang, col, s):
    c, q = math.cos(ang), math.sin(ang); f = lambda a, b: (p[0] + a * c - b * q, p[1] + a * q + b * c); d.polygon([f(s, 0), f(-s * .62, s * .74), f(-s * .28, 0), f(-s * .62, -s * .74)], fill=col)


def arrows(d, P, col, s, every, start=None):
    Q = resample(P, every / 8); k = 8; i = int((start if start is not None else every / 2) / (every / 8))
    while i < len(Q) - 2: a, b = Q[max(0, i - 1)], Q[i + 1]; arrow(d, Q[i], math.atan2(b[1] - a[1], b[0] - a[0]), col, s); i += k


def sector(d, p, ang, half, R, fill, outline=None, w=3):
    P = [p] + [(p[0] + R * math.cos(ang + math.radians(-half + 2 * half * i / 40)), p[1] + R * math.sin(ang + math.radians(-half + 2 * half * i / 40))) for i in range(41)]; d.polygon(P, fill=fill); outline and d.line(P + [p], fill=outline, width=w, joint='curve')


def badge(d, p, t, r, fill, ink=INK, ring=None, f=None, shape='o'):
    x, y = p; s = r * .9
    if shape == 'o': d.ellipse((x - r, y - r, x + r, y + r), fill=fill, outline=ring, width=max(2, int(r * .12)))
    elif shape == 'd': q = r * 1.22; d.polygon([(x, y - q), (x + q, y), (x, y + q), (x - q, y)], fill=fill, outline=ring, width=max(2, int(r * .12)))
    else: d.rounded_rectangle((x - s, y - r * 1.15, x + s, y + r * 1.0), r * .9, fill=fill, outline=ring, width=max(2, int(r * .12)))
    f = f or font(int(r * 1.18), 800); text(d, (x, y - r * .06), t, f, ink, 'mm')


def flame(d, p, r, col=(255, 214, 120)):
    x, y = p; P = []
    for i in range(41): t = i / 40 * math.tau; k = (1 - math.cos(t)) / 2; P.append((x + r * .62 * math.sin(t) * (.35 + .65 * k) * 1.0, y + r * .95 - r * 2.1 * (1 - k) ** .9 if False else y - r * 1.05 + r * 2.0 * k))
    d.polygon(P, fill=col)


def glow(im, pts_fn, blur, alpha=1.0):
    """把 pts_fn 画到空层上，模糊后叠加"""
    L = Image.new('RGBA', im.size, (0, 0, 0, 0)); pts_fn(ImageDraw.Draw(L)); L = L.filter(ImageFilter.GaussianBlur(blur))
    if alpha != 1: a = L.getchannel('A').point(lambda v: int(v * alpha)); L.putalpha(a)
    im.alpha_composite(L)


def figure(d, p, h, col):
    """一个人的剪影，比例尺用"""
    x, y = p; d.ellipse((x - h * .075, y - h, x + h * .075, y - h * .85), fill=col); d.polygon([(x - h * .10, y - h * .83), (x + h * .10, y - h * .83), (x + h * .17, y), (x - h * .17, y)], fill=col)


def wrap(t, f, w):
    """按宽度折行；数字、单位不拆开，标点不落在行首"""
    out, cur = [], ''
    for k in re.findall(r'[0-9A-Za-z.°]+[米]?|.', t):
        if cur and tw(cur + k, f) > w and k not in '，。；：、”’）': out.append(cur); cur = k
        else: cur += k
    return out + ([cur] if cur else [])
