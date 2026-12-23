"""제복에서 약장을 뺀 장식(명찰·핀 배지·조종복 패치·동정복 깃 휘장·남은 넥타이 자국)을 떼어요.
python3 strip_deco.py REPO BASE_DIR(원본 동근무복 시트)"""
import sys, numpy as np, cv2
from PIL import Image
from scipy import ndimage
REPO, BASE = sys.argv[1], sys.argv[2]
FW, FH = 320, 560
KINDS = ['dong', 'ceremonial', 'combat', 'winterdress', 'summer', 'flight']
def ld(p): return np.array(Image.open(p).convert('RGBA')).astype(np.float32)
ref = ld(f'{BASE}/attention.webp')[:, :FW]
_rng = np.random.default_rng(0).random((FH, FW)).astype(np.float32) * 40
gray = lambda f: np.where(f[..., 3] > 20, f[..., :3].mean(-1), _rng).astype(np.float32)
# 동근무복 차렷 1장면 기준 위치 (2배 좌표)
PLATE = (112, 306, 150, 340)   # 명찰 + 아래 작은 핀
TIE = (147, 288, 175, 370)     # 넥타이 세로 줄
def track(F, box, scales=np.linspace(0.8, 1.06, 14)):
    x0, y0, x1, y1 = box
    T = gray(ref)[y0:y1, x0:x1]
    G = gray(F)
    best = None
    for s in scales:
        t = cv2.resize(T, (max(4, int((x1 - x0) * s)), max(4, int((y1 - y0) * s))))
        r = cv2.matchTemplate(G, t, cv2.TM_CCOEFF_NORMED)
        r[~np.isfinite(r)] = -1
        _, mv, _, ml = cv2.minMaxLoc(r)
        if best is None or mv > best[0]: best = (mv, ml, t.shape)
    mv, (x, y), (h, w) = best
    return mv, (x, y, x + w, y + h)
def fill_cloth(fr, mask, tile=None, bright=False):
    """주변 옷감 색으로 자연스럽게 채워요 (밝은 장식·어두운 선 제외)"""
    if not mask.any(): return
    L = fr[..., :3].mean(-1)
    near = ndimage.binary_dilation(mask, iterations=16) & ~mask & (fr[..., 3] > 200) & (L > 30)
    near &= ~((fr[..., 0] > 200) & (fr[..., 1] > 150) & (fr[..., 0] > fr[..., 2] + 25))
    if near.sum() < 20: return
    cloth = np.median(fr[near][:, :3], 0)
    ring = near & (np.abs(fr[..., :3] - cloth).sum(-1) < 70)
    if tile is not None:
        Lb = cv2.GaussianBlur(L * ring, (0, 0), 6) / np.maximum(cv2.GaussianBlur(ring.astype(np.float32), (0, 0), 6), 1e-3)
        t = np.tile(tile, (FH // tile.shape[0] + 1, FW // tile.shape[1] + 1, 1))[:FH, :FW]
        val = t * np.clip(Lb / max(t[..., :3].mean(), 1), 0.7, 1.2)[..., None]
    else:
        w = ring.astype(np.float32)
        val = cv2.GaussianBlur(fr[..., :3] * w[..., None], (0, 0), 6) / np.maximum(cv2.GaussianBlur(w, (0, 0), 6), 1e-3)[..., None]
    if bright:
        hi = np.percentile(fr[ring][:, :3], 80, 0)
        val = val * 0.35 + hi * 0.65
    soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.2)
    a = np.where(mask, 1.0, soft)[..., None] * (fr[..., 3:4] > 0)
    fr[..., :3] = val * a + fr[..., :3] * (1 - a)
camo = np.array(Image.open(f'{REPO}/camo_tile.png').convert('RGB')).astype(np.float32)
for an in ['attention', 'parade_rest', 'salute']:
    base = ld(f'{BASE}/{an}.webp'); n = base.shape[1] // FW
    sheets = {k: ld(f'{REPO}/{"" if k == "dong" else k + "_"}{an}.webp') for k in KINDS}
    for i in range(n):
        bf = base[:, i * FW:(i + 1) * FW]
        mv, (px0, py0, px1, py1) = track(bf, PLATE)
        tv, (tx0, ty0, tx1, ty1) = track(bf, TIE)
        yy, xx = np.mgrid[0:FH, 0:FW]
        plate = (xx >= px0 - 2) & (xx <= px1 + 2) & (yy >= py0 - 2) & (yy <= py1 + 1)
        tie = (xx >= tx0 + 1) & (xx <= tx1 - 1) & (yy >= ty0 + 8) & (yy <= ty1 - 2)
        for k, sh in sheets.items():
            fr = sh[:, i * FW:(i + 1) * FW]
            if mv > 0.5:
                pm = plate & (fr[..., 3] > 40) & ~((np.abs(fr[..., :3] - bf[..., :3]).sum(-1) > 120) & (k == 'dong'))
                fill_cloth(fr, pm, camo if k == 'combat' else None, k == 'summer')
            if k in ('summer', 'ceremonial', 'combat', 'flight') and tv > 0.4:
                fill_cloth(fr, tie & (fr[..., 3] > 40), camo if k == 'combat' else None, k == 'summer')
            r_, g_, b_ = fr[..., 0], fr[..., 1], fr[..., 2]
            body = (yy > py0 - 40) & (yy < ty1 + 20) & (fr[..., 3] > 200)
            if k == 'flight':   # 이름표·학교 패치
                mx_, mn_ = fr[..., :3].max(-1), fr[..., :3].min(-1)
                patch = body & ((((b_ > r_ + 25) & (b_ > g_ + 5)) | ((r_ > 150) & (b_ < 90) & (r_ - b_ > 70)) | (mx_ - mn_ > 70)) )
                patch = ndimage.binary_closing(patch, iterations=3)
                lab, nn = ndimage.label(patch)
                pm = np.zeros_like(patch)
                for q in range(1, nn + 1):
                    m = lab == q
                    if m.sum() > 80: pm |= ndimage.binary_dilation(ndimage.binary_fill_holes(m), iterations=7)
                fill_cloth(fr, pm & (fr[..., 3] > 40))
            if k == 'winterdress':   # 깃 휘장 (금색, 목 가까이)
                gold = body & (r_ > 150) & (g_ > 110) & (b_ < 120) & (r_ - b_ > 60) & (yy < py0 + 4)
                lab, nn = ndimage.label(ndimage.binary_closing(gold, iterations=2))
                pm = np.zeros_like(gold)
                for q in range(1, nn + 1):
                    m = lab == q
                    if m.sum() > 20: pm |= ndimage.binary_dilation(m, iterations=4)
                fill_cloth(fr, pm & (fr[..., 3] > 40))
    for k, sh in sheets.items():
        Image.fromarray(sh.clip(0, 255).astype(np.uint8)).save(f'{REPO}/{"" if k == "dong" else k + "_"}{an}.webp', quality=92, method=6)
    print(an, 'done')
