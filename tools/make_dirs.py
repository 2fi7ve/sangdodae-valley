"""앞모습 스프라이트로 뒷모습(back, 4프레임)과 옆으로 선 모습(side, 1프레임)을 만들어요.
python3 make_dirs.py REPO_DIR  (2배 해상도 webp 시트가 있는 곳)"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage
REPO = sys.argv[1]
# make_outfits.py의 분석 함수 재사용 (K=2)
src = open(__file__.replace('make_dirs.py', 'make_outfits.py')).read()
src = src[:src.index('def run():')]
sys.argv = ['x', '/tmp/kafa2x', '/tmp/kafa2', '/tmp/o', '/tmp/kafa4', '/tmp/kafa5', '2']
exec(src)
K = 2

def ld(name):
    return np.array(Image.open(f'{REPO}/{name}.webp').convert('RGBA')).astype(np.float32)

def smooth_recolor(f, mask, base_rgb, L, tex=None):
    Lb = ndimage.gaussian_filter(np.where(mask, L, np.nan_to_num(L)), 5 * K)
    ref = np.median(L[mask]) if mask.any() else 60
    k = np.clip(Lb / max(ref, 1), 0.78, 1.15)[..., None]
    col = (tex if tex is not None else np.broadcast_to(np.array(base_rgb, np.float32), f[..., :3].shape))
    f[mask, :3] = np.clip(col[mask] * k[mask], 0, 255)

def back_frame(bf, of, kind):
    """bf: 동근무복 원본 프레임(위치 분석용), of: 입힐 옷 프레임"""
    f = of.copy()
    c = classify(bf); m = landmarks(bf, c, '')
    co = classify(of)
    fx0, fy0, fx1, fy1 = m['face']; fw, fh = m['fw'], m['fh']
    yy, xx = np.mgrid[0:FH, 0:FW]
    # 1) 얼굴 → 뒷머리
    face = ndimage.binary_fill_holes(m['facem'])
    face = ndimage.binary_closing(face, iterations=2 * K) & (bf[..., 3] > 40)
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    ear = ((xx - cx) / (0.44 * fw)) ** 2 + ((yy - cy) / (0.6 * fh)) ** 2 > 1
    hairs = c['warm'] & (yy < fy0 + 0.3 * fh) & ~face & (c['L'] > 35)
    hair_rgb = np.percentile(bf[hairs][:, :3], 70, 0) if hairs.sum() > 30 else np.array([96, 70, 54], np.float32)
    nape = face & ~ear & (yy > fy0 + 0.9 * fh) & (np.abs(xx - cx) < 0.22 * fw)
    hairm = face & ~ear & ~nape
    t = np.clip((yy - fy0) / max(fh, 1), 0, 1)
    edge = np.clip(np.abs(xx - cx) / (0.5 * fw), 0, 1)
    shade = 1.25 - 0.32 * t - 0.3 * edge ** 2
    hl = np.exp(-((t - 0.25) / 0.08) ** 2) * (1 - edge ** 2) * 0.35          # 윤기
    strand = 0.06 * np.sin((xx - cx) / (0.5 * fw) * 9 + t * 2.5) * (0.3 + t)  # 머리결
    shade = shade + hl + strand
    f[hairm, :3] = np.clip(hair_rgb * shade[hairm][:, None], 0, 255)
    f[nape, :3] = np.clip(np.array([246, 210, 186], np.float32) * (0.95 - 0.1 * edge[nape])[:, None], 0, 255)
    line = hairm & ndimage.binary_dilation(nape, iterations=K)
    f[line, :3] = (52, 36, 30)
    # 2) 모자 앞 휘장 지우기 (주변 색으로 메워요)
    import cv2
    hatz = (yy < fy0 + 0.15 * fh) & (of[..., 3] > 40) & ~face
    R_, G_, B_ = of[..., 0], of[..., 1], of[..., 2]
    gold = hatz & (R_ > 140) & (G_ > 95) & (B_ < 120) & (R_ - B_ > 60)
    lab, n = ndimage.label(ndimage.binary_closing(gold, iterations=K))
    em = np.zeros_like(gold)
    if n:
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); big = np.argmax(sizes) + 1
        if sizes[big - 1] > 15 * K * K:
            ys_, xs_ = np.nonzero(lab == big)
            gx, gy, gw, gh = xs_.mean(), ys_.mean(), xs_.max() - xs_.min() + 1, ys_.max() - ys_.min() + 1
            box = (np.abs(xx - gx) < max(gw * 1.35, 0.17 * fw)) & (yy > gy - max(gh * 1.3, 0.14 * fh)) & (yy < gy + max(gh * 0.8, 0.1 * fh)) & hatz
            cand = box & ((co['L'] > 95) | gold | ((of[..., :3].max(-1) - of[..., :3].min(-1)) > 50))
            lab2, n2 = ndimage.label(cand)
            for q in range(1, n2 + 1):
                r = lab2 == q; xs2 = np.nonzero(r.any(0))[0]
                if xs2.max() - xs2.min() < 0.5 * fw: em |= r
            nb = ndimage.binary_dilation(of[..., 3] < 40, iterations=6 * K)
            em = box & hatz & ~nb & (yy < gy + gh * 0.6) & ndimage.binary_dilation(em, iterations=4 * K)
    if kind != 'ceremonial' and em.any():
        em = ndimage.binary_dilation(em, iterations=2 * K) & hatz
        rgb = np.ascontiguousarray(f[..., :3].astype(np.uint8))
        f[..., :3] = cv2.inpaint(rgb, em.astype(np.uint8), 9 * K, cv2.INPAINT_NS).astype(np.float32)
        bl = cv2.GaussianBlur(f[..., :3], (0, 0), 2 * K)
        f[em, :3] = bl[em]
    if kind == 'ceremonial':  # 예모 뒤쪽은 무늬 없이 흰색
        nv = hatz & (of[..., 2] > of[..., 0] + 12) & (co['L'] > 22) & (co['L'] < 140) & (yy < fy0)
        nv = ndimage.binary_dilation(nv, iterations=K) & hatz & (co['L'] > 22)
        f[nv, :3] = np.clip(np.array([244, 245, 249], np.float32) * np.full(nv.sum(), 0.97)[:, None], 0, 255)
    # 3) 상의 앞쪽 장식 지우기: 가슴 판 전체 + 팔 소매
    lx0, lx1 = m['legs']
    bt = m['bt']
    op = bf[..., 3] > 40
    nearbg = ndimage.binary_dilation(~op, iterations=2 * K)
    box = op & (xx > lx0 + 3 * K) & (xx < lx1 - 3 * K) & (yy > fy1 + 2 * K) & (yy < bt - K) & ~c['skin'] & ~nearbg
    arms = m['torso'] & ~box & (co['L'] > 22) & ~co['skin']
    sel = box | arms
    if kind == 'ceremonial':
        gold = co['sat'] & (of[..., 0] > 150) & (of[..., 2] < 120)
        sel &= ~ndimage.binary_dilation(gold, iterations=K)
    ref = sel & ~co['sat'] & (co['L'] > 18) & ~co['skin'] & ((co['L'] < 140) | (kind == 'summer'))
    if kind == 'summer':
        ref &= co['L'] > 170
    base = np.median(of[ref][:, :3], 0) if ref.sum() > 50 else np.array([42, 50, 88], np.float32)
    texc = None
    if kind == 'combat':
        texc = np.tile(camo, (FH // camo.shape[0] + 1, FW // camo.shape[1] + 1, 1))[:FH, :FW] * 0.95
    Lr = np.where(box & ((co['L'] < 40) | co['sat'] | (co['L'] > 150)), np.median(co['L'][ref]) if ref.any() else 60, co['L'])
    Lr = ndimage.median_filter(Lr, 5 * K)
    smooth_recolor(f, sel, base, Lr, texc)
    # 등 가운데 솔기와 허리 주름
    x = int(round(cx))
    ys = np.arange(int(fy1 + 12 * K), int(bt - 2 * K)); ok = box[ys, x]
    f[ys[ok], x, :3] *= (0.9 if kind == 'summer' else 0.75)
    # 4) 허리띠 버클 지우기
    bt, bb = m['bt'], m['bb']
    bx0, bx1 = m['bx']
    beltz = (yy >= bt - K) & (yy <= bb + K) & (np.abs(xx - cx) < 0.18 * (bx1 - bx0)) & (of[..., 3] > 40)
    rows = (yy >= bt) & (yy <= bb) & (np.abs(xx - cx) > 0.2 * (bx1 - bx0)) & (np.abs(xx - cx) < 0.32 * (bx1 - bx0)) & (co['L'] > 18)
    if rows.sum() > 10:
        bc = np.median(of[rows][:, :3], 0)
        bz = beltz & (np.abs(co['L'] - np.median(co['L'][rows])) > 18)
        f[bz, :3] = bc
    return f

def side_frame(sheet, n):
    best, bi = 1e9, 0
    for i in range(n):
        fr = sheet[:, i * FW:(i + 1) * FW]
        a = fr[FH - 70 * K:FH - 8 * K, :, 3] > 40
        xs = np.nonzero(a.any(0))[0]
        w = xs.max() - xs.min() if len(xs) else 1e9
        if w < best: best, bi = w, i
    return sheet[:, bi * FW:(bi + 1) * FW], bi

base = ld('attention')
for kind in ['dong', 'ceremonial', 'combat', 'winterdress', 'summer', 'flight']:
    pre = '' if kind == 'dong' else kind + '_'
    sh = ld(pre + 'attention')
    out = np.zeros_like(sh)
    for i in range(4):
        out[:, i * FW:(i + 1) * FW] = back_frame(base[:, i * FW:(i + 1) * FW], sh[:, i * FW:(i + 1) * FW], kind)
    Image.fromarray(out.astype(np.uint8)).save(f'{REPO}/{pre}back.webp', quality=92, method=6)
    ms = ld(pre + 'march')
    sf, bi = side_frame(ms, 8)
    Image.fromarray(sf.astype(np.uint8)).save(f'{REPO}/{pre}side.webp', quality=92, method=6)
    print(kind, 'side frame', bi)
