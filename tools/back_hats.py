"""뒤에서 본 모자: 챙·휘장·장식 없이 (원본 파츠에서 만들어요)"""
import numpy as np, cv2
from PIL import Image
from scipy import ndimage

def rgba(p):
    return np.array(Image.open(p).convert('RGBA')).astype(np.float32)

def outline_bottom(a, th=2):
    """잘라낸 아래 가장자리에 외곽선"""
    op = a[..., 3] > 40
    edge = op & ~np.roll(op, -1, 0)
    for k in range(th):
        e = np.roll(edge, -k, 0) & op
        a[e, :3] = (24, 22, 26)
    return a

def peaked(path):
    a = rgba(path)
    a[67:, :, 3] = 0
    op = a[..., 3] > 40
    inner = ndimage.binary_erosion(op, iterations=3)
    H, W = op.shape
    yy, xx = np.mgrid[0:H, 0:W]
    navy = np.array([46, 56, 98], np.float32)
    cx = W / 2
    shade = 1.05 - 0.25 * (yy / 50) + 0.18 * np.exp(-((xx - cx * 0.6) / 25) ** 2) * (yy < 40) - 0.18 * (np.abs(xx - cx) / cx) ** 2
    crown = inner & (yy < 50)
    a[crown, :3] = np.clip(navy * shade[crown][:, None], 0, 255)
    band = inner & (yy >= 50)
    a[band, :3] = np.clip(np.array([30, 30, 36], np.float32) * (1 + 0.25 * np.exp(-((yy[band] - 54) / 3) ** 2))[:, None], 0, 255)
    seam = inner & (yy >= 49) & (yy <= 50)
    a[seam, :3] = (20, 20, 26)
    return outline_bottom(a, 3)

def combat(path):
    a = rgba(path)
    L = a[..., :3].mean(-1)
    H, W = L.shape
    xs = np.array([20, 40, 60, 90, 110, 130, 140, 150]); ys = np.array([80, 69, 64, 64, 68, 76, 80, 85])
    pf = np.polyfit(xs, ys, 2)
    for x in range(W):
        a[min(86, int(np.polyval(pf, x))) + 2:, x, 3] = 0
    # 가운데 계급장 칸 지우기: 옆 무늬로 덮어요
    src_ = a[10:60, 105:150].copy(); dst = a[10:60, 55:100]
    ok = (src_[..., 3] > 200) & (dst[..., 3] > 200) & (dst[..., :3].mean(-1) > 45)
    dst[ok, :3] = src_[ok, :3]
    op = a[..., 3] > 40
    inn = ndimage.binary_erosion(op, iterations=4)
    L = a[..., :3].mean(-1)
    dk = ndimage.binary_dilation(inn & (L < 42), iterations=1) & inn
    rgb = np.ascontiguousarray(a[..., :3].astype(np.uint8))
    a[..., :3] = cv2.inpaint(rgb, dk.astype(np.uint8), 4, cv2.INPAINT_TELEA)
    return outline_bottom(a, 2)

def shako(img):
    a = img.copy()
    a[:126, :, 3] = 0  # 깃털
    L = a[..., :3].mean(-1)
    op = a[..., 3] > 40
    vis = op & (L < 110)
    vis[:200] = False
    lab, n = ndimage.label(vis)
    if n:
        sz = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); big = np.argmax(sz) + 1
        a[ndimage.binary_dilation(lab == big, iterations=2), 3] = 0
    a[236:, :, 3] = 0
    op = a[..., 3] > 40
    body = ndimage.binary_opening(op, structure=np.ones((1, 25)))
    body = ndimage.binary_fill_holes(body)
    for y in range(body.shape[0]):
        xs = np.nonzero(body[y])[0]
        if len(xs): body[y, xs.min():xs.max() + 1] = True
    body = ndimage.binary_opening(body, structure=np.ones((9, 1)))
    rows = np.nonzero(body.any(1))[0]
    ymid = int(rows.min() + 0.6 * (rows.max() - rows.min()))
    xs = np.nonzero(body[ymid])[0]
    body[:, :xs.min()] = False; body[:, xs.max() + 1:] = False
    a[body, 3] = 255
    a[op & ~body, 3] = 0
    op = body & op
    inner = ndimage.binary_erosion(op, iterations=3)
    yy = np.arange(a.shape[0])[:, None] * np.ones((1, a.shape[1]))
    a[inner, :3] = np.clip(np.array([246, 247, 250]) * (0.9 + 0.1 * np.clip((yy[inner] - 126) / 100, 0, 1))[:, None] * 1.0, 0, 255)
    ring = op & ~inner
    a[ring, :3] = (28, 26, 30)
    # 윗면 타원 테두리
    top = op & (yy < 150) & ~np.roll(op, 6, 0)
    return a

if __name__ == '__main__':
    import sys
    sys.path.insert(0, '.')
    p = peaked('/tmp/kafa4/common/cap.png'); c = combat('/tmp/kafa2/combat/cap_blank.png')
    W = Image.new('RGBA', (360, 140), 'white')
    W.alpha_composite(Image.fromarray(p.astype(np.uint8)), (0, 0)); W.alpha_composite(Image.fromarray(c.astype(np.uint8)), (180, 0))
    W.resize((720, 280)).save('/tmp/bh.png')
