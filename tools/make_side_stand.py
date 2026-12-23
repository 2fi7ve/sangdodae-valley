"""옆으로 차렷: 행진 4번째 장면에서 두 다리를 곧게 모아 세워요. python3 make_side_stand.py REPO SRC_DIR"""
import sys, numpy as np, cv2
from PIL import Image
REPO, SRC = sys.argv[1], sys.argv[2]
FW, FH, FI = 320, 560, 3
HIP, CROTCH, ANK = 428, 478, 498
def legs_split(op):
    """다리 영역을 앞다리(왼쪽)·뒷다리(오른쪽)로 나눠요"""
    yy, xx = np.mgrid[0:FH, 0:FW]
    split = np.full(FH, 159.0)
    for y in range(CROTCH, FH):
        xs = np.nonzero(op[y, 60:260])[0] + 60
        if len(xs) < 2: continue
        gaps = np.nonzero(np.diff(xs) > 2)[0]
        if len(gaps): split[y] = (xs[gaps[0]] + xs[gaps[0] + 1]) / 2
    legs = op & (yy >= HIP)
    L = legs & (xx < split[:, None]); R = legs & (xx >= split[:, None])
    return L, R
def shear(layer, shift):
    ys = np.arange(FH, dtype=np.float32)
    mapx = (np.arange(FW, dtype=np.float32)[None, :] - shift[:, None]).astype(np.float32)
    mapy = np.repeat(ys[:, None], FW, 1).astype(np.float32)
    return cv2.remap(layer, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
def over(dst, src):
    a = src[..., 3:4] / 255
    out = dst.copy(); out[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a); out[..., 3] = np.maximum(dst[..., 3], src[..., 3]); return out
base = np.array(Image.open(f'{SRC}/march.webp').convert('RGBA')).astype(np.float32)[:, FI * FW:(FI + 1) * FW]
Lm, Rm = legs_split(base[..., 3] > 0)
ys = np.arange(FH, dtype=np.float32); t = np.clip((ys - HIP) / (ANK - HIP), 0, 1)
# 앞다리 축 (150,430)->(110,520) 을 x=146 세로로, 뒷다리 (172,430)->(187,520) 을 x=168 로
sL = (150 - 4) - (150 - 40 * t) ; sL = np.where(ys < HIP, 0, (146 - (150 - 44 * t)))
sR = np.where(ys < HIP, 0, (168 - (172 + 15 * t)))
sL = sL * np.clip((ys - HIP) / 20, 0, 1); sR = sR * np.clip((ys - HIP) / 20, 0, 1)
for kind in ['dong', 'ceremonial', 'combat', 'winterdress', 'summer', 'flight']:
    pre = '' if kind == 'dong' else kind + '_'
    f = np.array(Image.open(f'{SRC}/{pre}march.webp').convert('RGBA')).astype(np.float32)[:, FI * FW:(FI + 1) * FW]
    body = f * (~(Lm | Rm))[..., None]
    left = shear(f * Lm[..., None], sL); right = shear(f * Rm[..., None], sR)
    right[..., :3] *= 0.86
    out = over(over(body, right), left)
    Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(f'{REPO}/{pre}side.webp', quality=92, method=6)
