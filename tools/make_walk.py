"""앞·뒷모습 걷기 4프레임: 왼발·오른발을 번갈아 들고 팔을 반대로 흔들어요.
python3 make_walk.py REPO_DIR"""
import sys, numpy as np, cv2
from PIL import Image
REPO = sys.argv[1]
src = open(__file__.replace('make_walk.py', 'make_outfits.py')).read()
src = src[:src.index('def run():')]
sys.argv = ['x', '/tmp/kafa2x', '/tmp/kafa2', '/tmp/o', '/tmp/kafa4', '/tmp/kafa5', '2']
exec(src)
K = 2

def ld(n):
    return np.array(Image.open(f'{REPO}/{n}.webp').convert('RGBA')).astype(np.float32)

def squash_mask(f, own, y0, y1, amt):
    """own(불리언 2D) 부분만 떼어 y0~y1 구간을 amt 만큼 위로 줄여 다시 붙여요"""
    layer = f * own[..., None]
    rest = f * (~own)[..., None]
    band = layer[y0:y1 + 1]
    nh = max(2, band.shape[0] - amt)
    small = cv2.resize(band, (band.shape[1], nh), interpolation=cv2.INTER_AREA)
    lay2 = layer.copy(); lay2[y0:y1 + 1] = 0; lay2[y0:y0 + nh] = small
    a = lay2[..., 3:4] / 255
    out = rest.copy()
    out[..., :3] = lay2[..., :3] * a + rest[..., :3] * (1 - a)
    out[..., 3] = np.maximum(rest[..., 3], lay2[..., 3])
    return out

def frames(f0, geo, back):
    cx, bb, lx0, lx1, sy, fbot = geo
    yy, xx = np.mgrid[0:FH, 0:FW]
    shoe = yy > fbot - 28 * K
    y0 = bb + 3 * K
    legL = (yy >= y0) & (xx < cx) & ((xx >= lx0 - 2 * K) | (shoe & (xx >= lx0 - 14 * K)))
    legR = (yy >= y0) & (xx >= cx) & ((xx <= lx1 + 2 * K) | (shoe & (xx <= lx1 + 14 * K)))
    armL = (xx < lx0 - 2 * K) & (yy >= sy) & ~shoe
    armR = (xx > lx1 + 2 * K) & (yy >= sy) & ~shoe
    lift, swing = 16 * K, 10 * K
    ya = fbot - 28 * K
    a = squash_mask(squash_mask(f0, legL, y0, fbot, lift), armR, sy, ya, swing)
    b = squash_mask(squash_mask(f0, legR, y0, fbot, lift), armL, sy, ya, swing)
    return [a, f0, b, f0]

base = ld('attention')[:, :FW]
c = classify(base); m = landmarks(base, c, '')
fx0, fy0, fx1, fy1 = m['face']
op = base[..., 3] > 20
fbot = int(np.nonzero(op.any(1))[0].max())
geo = (int(round((fx0 + fx1) / 2)), int(m['bb']), int(m['legs'][0]), int(m['legs'][1]), int(fy1 + 12 * K), fbot)
print('geo', geo)
for kind in ['dong', 'ceremonial', 'combat', 'winterdress', 'summer', 'flight']:
    pre = '' if kind == 'dong' else kind + '_'
    for srcn, outn in (('attention', 'walkf'), ('back', 'walkb')):
        f0 = ld(pre + srcn)[:, :FW]
        fr = frames(f0, geo, outn == 'walkb')
        Image.fromarray(np.concatenate(fr, 1).astype(np.uint8)).save(f'{REPO}/{pre}{outn}.webp', quality=92, method=6)
