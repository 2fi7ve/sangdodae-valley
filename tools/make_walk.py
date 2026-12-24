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

def warp_mask(f, own, y0, y1, amt, bend=1.0):
    """own 부분만 떼어 y0~y1을 amt만큼 위로 접어요. 아래(정강이·손)일수록 더 많이 접혀서 무릎·팔꿈치가 굽은 느낌"""
    if abs(amt) < 0.5:
        return f
    layer = f * own[..., None]
    rest = f * (~own)[..., None]
    newH = (y1 - y0) - amt
    ys = np.arange(FH, dtype=np.float32)
    u = ys - y0
    src = np.where((u >= 0) & (u <= newH), y0 + u + amt * np.clip(u / newH, 0, 1) ** (1 + bend), np.where(u > newH, -10, ys))
    mapy = np.repeat(src[:, None], FW, 1).astype(np.float32)
    mapx = np.repeat(np.arange(FW, dtype=np.float32)[None, :], FH, 0)
    lay2 = cv2.remap(layer, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = lay2[..., 3:4] / 255
    out = rest.copy()
    out[..., :3] = lay2[..., :3] * a + rest[..., :3] * (1 - a)
    out[..., 3] = np.maximum(rest[..., 3], lay2[..., 3])
    return out

def sway(f, dx, ybody):
    """윗몸을 디딘 발 쪽으로 살짝 옮기고, 허리 아래로 갈수록 0이 되게"""
    ys = np.arange(FH, dtype=np.float32)
    w = np.clip((ybody + 8 * K - ys) / (24 * K), 0, 1)
    mapx = (np.arange(FW, dtype=np.float32)[None, :] - (dx * w)[:, None]).astype(np.float32)
    mapy = np.repeat(ys[:, None], FW, 1).astype(np.float32)
    return cv2.remap(f, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

def bob(f, dy, ybody):
    """윗몸만 살짝 위로 (다리는 땅에 붙어 있어요)"""
    ys = np.arange(FH, dtype=np.float32)
    w = np.clip((ybody + 4 * K - ys) / (16 * K), 0, 1)
    mapy = (ys + dy * w)[:, None].repeat(FW, 1).astype(np.float32)
    mapx = np.repeat(np.arange(FW, dtype=np.float32)[None, :], FH, 0)
    return cv2.remap(f, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

NF = 8
def frames(f0, geo, back):
    cx, bb, lx0, lx1, sy, fbot = geo
    yy, xx = np.mgrid[0:FH, 0:FW]
    shoe = yy > fbot - 28 * K
    y0 = bb + 3 * K
    legL = (yy >= y0) & (xx < cx) & ((xx >= lx0 - 2 * K) | (shoe & (xx >= lx0 - 14 * K)))
    legR = (yy >= y0) & (xx >= cx) & ((xx <= lx1 + 2 * K) | (shoe & (xx <= lx1 + 14 * K)))
    armL = (xx < lx0 - 2 * K) & (yy >= sy) & ~shoe
    armR = (xx > lx1 + 2 * K) & (yy >= sy) & ~shoe
    ya = fbot - 28 * K
    out = []
    for i in range(NF):
        ph = i / NF * 2 * np.pi
        aL, aR = np.sin(ph), -np.sin(ph)      # +: 앞으로 나온 다리(발이 아래로), -: 뒤로 간 다리(뒤꿈치 들림)
        f = f0
        for own, a_ in sorted(((legR, aR), (legL, aL)), key=lambda t: t[1]):
            amt = 19 * K * (-a_) if a_ < 0 else -8 * K * a_
            f = warp_mask(f, own, y0, fbot, amt, 1.2)
        # 팔은 반대 다리와 함께 앞으로
        f = warp_mask(f, armR, sy, ya, 12 * K * max(0, aL), 0.8)
        f = warp_mask(f, armL, sy, ya, 12 * K * max(0, aR), 0.8)
        # 두 발이 벌어질 때 몸이 살짝 내려가고, 모일 때 올라가요
        f = bob(f, -3 * K * (1 - abs(np.sin(ph))), y0)
        f = sway(f, 1.8 * K * np.sin(ph), y0)
        out.append(f)
    return out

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
        FH = f0.shape[0]; off = FH - 560
        g2 = (geo[0], geo[1] + off, geo[2], geo[3], geo[4] + off, geo[5] + off)
        fr = frames(f0, g2, outn == 'walkb')
        FH = 560
        Image.fromarray(np.concatenate(fr, 1).astype(np.uint8)).save(f'{REPO}/{pre}{outn}.webp', quality=92, method=6)
