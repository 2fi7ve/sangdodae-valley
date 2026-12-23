import numpy as np, cv2
from scipy import ndimage
FW, FH = 320, 560
def face_mask(f):
    r, g, b, a = [f[..., i] for i in range(4)]
    op = a > 40
    skin = op & (r > 200) & (g > 150) & (b > 120) & (r > b + 20)
    yy = np.arange(FH)[:, None]
    lab, n = ndimage.label(skin & (yy < FH * 0.62))
    sz = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); face = lab == (np.argmax(sz) + 1)
    filled = ndimage.binary_fill_holes(ndimage.binary_closing(face, iterations=3))
    return face, filled, skin
def features(f):
    face, filled, skin = face_mask(f)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    L = f[..., :3].mean(-1)
    inner = ndimage.binary_erosion(filled, iterations=5)
    feat = inner & ~face                      # 눈·입처럼 피부가 아닌 곳
    blush = inner & (r > 200) & (r - g > 45) & (r - b > 45)
    lab, n = ndimage.label(ndimage.binary_dilation(feat, iterations=2) & inner)
    comps = []
    for q in range(1, n + 1):
        m = lab == q; ys, xs = np.nonzero(m)
        if m.sum() < 25: continue
        comps.append(dict(x=xs.mean(), y=ys.mean(), w=xs.max() - xs.min() + 1, h=ys.max() - ys.min() + 1, n=int(m.sum()), dark=float(L[m].mean())))
    comps.sort(key=lambda c: c['y'])
    eyes = [c for c in comps if c['h'] > 18 and c['dark'] < 120]
    eyes = sorted(sorted(eyes, key=lambda c: -c['n'])[:2], key=lambda c: c['x'])
    ey = np.mean([e['y'] for e in eyes]) if eyes else 0
    mouth = [c for c in comps if c['y'] > ey + 15 and c not in eyes]
    mouth = max(mouth, key=lambda c: c['n']) if mouth else None
    return dict(eyes=eyes, mouth=mouth, face=face, filled=filled, inner=inner, feat=feat, blush=blush)
