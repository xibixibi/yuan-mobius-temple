import sys, numpy as np, cv2
sys.path.insert(0, __import__('os').path.dirname(__file__))
from post import imread, imwrite
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = [imread(p) for p in sys.argv[4:]]; ims = [(i / 257).astype(np.uint8)[..., :3] if i.dtype == np.uint16 else i[..., :3] for i in ims]
c = []
for im in ims: h = int(w * im.shape[0] / im.shape[1]); c.append(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA))
H = max(i.shape[0] for i in c); rows = []
for k in range(0, len(c), cols):
    row = [np.pad(i, ((0, H - i.shape[0]), (0, 6), (0, 0))) for i in c[k:k + cols]]
    while len(row) < cols: row.append(np.zeros((H, w + 6, 3), np.uint8))
    rows.append(np.pad(np.hstack(row), ((0, 6), (0, 0), (0, 0))))
imwrite(out, np.vstack(rows), 90)
