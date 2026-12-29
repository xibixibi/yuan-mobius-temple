# 把 17 张俯视图拼成三条（上层 / 下层 / 地下），s 朝右、东在上；带网格的版本只给我自己读坐标
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from post import imread
K = 40; S0, S1 = -3.0, 133.0; W = int((S1 - S0) * K)
TILE = dict(R01=(.4, 16.6, 8.1), R02=(16.4, 27.6, 6.1), R03=(27.4, 45.6, 7.6), R04=(45.4, 62.6, 10.6), R05=(62.4, 78.6, 6.6), R06=(78.4, 118.6, 12.6), R07=(118.4, 130.6, 6.1), R12=(27.4, 45.6, 7.6), R09=(45.4, 57.6, 8.6), R10=(57.4, 67.6, 4.8), R11=(67.4, 92.6, 16.6), R08=(92.4, 118.6, 13.1), R07b=(118.4, 130.6, 6.1), R14=(2.0, 31.6, 6.6), R13=(31.4, 43.6, 6.6), R13b=(43.2, 49.8, 1.6), R15=(49.0, 72.0, 11.8))
STRIP = dict(up=(13.5, ['R01', 'R02', 'R03', 'R04', 'R05', 'R06', 'R07']), low=(17.2, ['R12', 'R09', 'R10', 'R11', 'R08', 'R07b']), deep=(12.5, ['R13b', 'R14', 'R13', 'R15']))
GAMMA = dict(R05=1.3, R07=1.3, R10=1.35, R11=1.2, R14=1.35, R13=1.25, R13b=1.4, R02=1.1, R01=1.1)


def strip(name, pre='P_'):
    hx, rooms = STRIP[name]; H = int(2 * hx * K); rgb = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32)
    for r in rooms:
        s0, s1, h = TILE[r]; a = imread('out/%s%s.png' % (pre, r)).astype(np.float32) / 65535; c, t = a[..., 2::-1], a[..., 3]; c = np.rot90(c, 1); t = np.rot90(t, 1); tw, th = round((s1 - s0) * K), round(2 * h * K); c = cv2.resize(c, (tw, th), interpolation=cv2.INTER_AREA); t = cv2.resize(t, (tw, th), interpolation=cv2.INTER_AREA); c = np.clip(c, 0, 1) ** (1 / GAMMA.get(r, 1.0))
        x = round((s0 - S0) * K); y = round((hx - h) * K); x1, y1 = min(W, x + tw), min(H, y + th); t = t[:y1 - y, :x1 - x]; c = c[:y1 - y, :x1 - x]; solid = (t > .5)
        m = t[..., None]; rgb[y:y1, x:x1] = rgb[y:y1, x:x1] * (1 - m) + c * m; al[y:y1, x:x1] = np.maximum(al[y:y1, x:x1], t)
    return rgb, al


if __name__ == '__main__':
    F = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 22)
    for n in STRIP:
        rgb, al = strip(n); hx = STRIP[n][0]; im = Image.fromarray((np.clip(rgb * 1.25, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); H = im.height
        for s in range(0, 133): x = (s - S0) * K; d.line([(x, 0), (x, H)], fill=(0, 190, 255) if s % 5 == 0 else (0, 70, 95), width=1); (s % 5 == 0) and [d.text((x + 3, yy), str(s), font=F, fill=(255, 255, 0)) for yy in (2, H // 2 - 12, H - 26)]
        for k in range(-int(hx), int(hx) + 1): y = (hx - k) * K; d.line([(0, y), (W, y)], fill=(0, 190, 255) if k % 5 == 0 else (0, 70, 95), width=1); (k % 2 == 0) and [d.text((x, y + 1), str(k), font=F, fill=(120, 255, 120)) for x in range(4, W, 440)]
        im.save('out/grid_%s.png' % n); print(n, im.size)
