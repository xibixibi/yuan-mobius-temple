# 后期：泛光、暗部偏紫、反差、清晰度。用法 post.py 输入 输出 [back] [bloom=1.0] [con=1.0]
import sys, numpy as np, cv2
def imread(p): return cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED)
def imwrite(p, im, q=95):
    ok, b = cv2.imencode('.' + p.rsplit('.', 1)[1], im, [cv2.IMWRITE_JPEG_QUALITY, q]); b.tofile(p)
def grade(im, back=False, bloom=1.0, con=1.0, vig=.20, sat=1.12, clarity=.22):
    x = im[..., :3].astype(np.float32) / (65535 if im.dtype == np.uint16 else 255); h, w = x.shape[:2]; k = h / 1080
    L = x @ np.array([.07, .72, .21], np.float32); hi = x * (np.clip((L - .62) / .38, 0, 1) ** 1.6)[..., None]; gl = np.zeros_like(x)
    for s, a in ((3, .30), (9, .26), (28, .24), (80, .22), (200, .14)):
        d = max(1, int(s * k / 6)); q = cv2.resize(hi, (max(8, w // d), max(8, h // d)), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), s * k / d); gl += a * cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC)
    gl *= bloom * (np.array([.62, .84, 1.12], np.float32) if not back else np.array([1.12, 1.0, .82], np.float32)); x = 1 - (1 - np.clip(x, 0, 1)) * (1 - np.clip(gl, 0, .95))
    L = (x @ np.array([.07, .72, .21], np.float32)); b = cv2.GaussianBlur(L, (0, 0), 38 * k); x = x * (1 + clarity * (L - b) / np.maximum(L + .12, .12) * (1 - np.clip(L, 0, 1)))[..., None]
    x = np.clip(x, 0, 1); c = .22 * con; x = x + c * (x - .5) * (1 - np.abs(2 * x - 1)) * 1.6 - .012 * con; x = np.clip(x, 0, 1)
    L = (x @ np.array([.07, .72, .21], np.float32))[..., None]; sh = (1 - np.clip(L / .42, 0, 1)) ** 1.5; hl = np.clip((L - .45) / .5, 0, 1)
    x = x + sh * np.array([.050, -.006, .016], np.float32) * L.clip(0, .14) / .14 + (hl * np.array([-.022, .0, .016], np.float32) if not back else hl * np.array([.012, .0, -.010], np.float32))
    L = (x @ np.array([.07, .72, .21], np.float32))[..., None]; x = L + (x - L) * sat
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r2 = ((xx / w - .5) ** 2 + ((yy / h - .5) * .86) ** 2) / .5; x *= (1 - vig * np.clip(r2 * 1.5, 0, 1) ** 1.4)[..., None]
    s = cv2.GaussianBlur(x, (0, 0), 1.1 * k); x = x + .38 * (x - s); x += np.random.default_rng(3).normal(0, .0035, x.shape[:2])[..., None]
    return np.clip(x, 0, 1)
if __name__ == '__main__':
    kw = {}; back = 'back' in sys.argv[3:]
    for a in sys.argv[3:]:
        if '=' in a: q, v = a.split('='); kw[q] = float(v)
    o = grade(imread(sys.argv[1]), back, **kw); imwrite(sys.argv[2], (o * 255 + .5).astype(np.uint8))
