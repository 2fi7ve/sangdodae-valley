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
    # 1) 머리 전체를 뒷머리로 새로 칠해요
    face = ndimage.binary_fill_holes(m['facem'])
    face = ndimage.binary_closing(face, iterations=2 * K) & (bf[..., 3] > 40)
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    hairs = c['warm'] & (yy < fy0 + 0.3 * fh) & ~face & (c['L'] > 35)
    hair_rgb = np.percentile(bf[hairs][:, :3], 70, 0) if hairs.sum() > 30 else np.array([96, 70, 54], np.float32)
    warm_b = c['warm'] & (yy < fy1)
    same = np.abs(of[..., :3] - bf[..., :3]).sum(-1) < 40
    hatpix = (of[..., 3] > 0) & (yy < fy0 + 0.26 * fh) & ~face & ~(warm_b & same & (of[..., 3] > 200))
    hcy, hrx, hry = fy0 + 0.36 * fh, 0.47 * fw, 0.5 * fw
    ell = (((xx - cx) / hrx) ** 2 + ((yy - hcy) / hry) ** 2 <= 1) & (yy <= fy1)
    earskin = c['skin'] & ~ell & (np.abs(xx - cx) > 0.38 * fw) & (yy > fy0) & (yy < fy1)
    head = (ell | (face & ~earskin))
    if kind in BACKHAT:
        f[hatpix, 3] = 0           # 앞모습 모자는 지우고 나중에 뒷모습 모자를 씌워요
        paint = head
    else:
        paint = head & ~hatpix     # 근무복 모자는 그대로
    u = (xx - cx) / (0.2 * fw)
    nape = head & (np.abs(u) < 1) & (yy > fy1 - 0.06 * fh - 0.1 * fh * (1 - u ** 2))
    hairm = paint & ~nape
    t = np.clip((yy - (hcy - hry)) / (fy1 - (hcy - hry)), 0, 1)
    edge = np.clip(np.abs(xx - cx) / hrx, 0, 1)
    shade = 1.25 - 0.36 * t - 0.3 * edge ** 2
    shade = shade + np.exp(-((t - 0.3) / 0.08) ** 2) * (1 - edge ** 2) * 0.3 + 0.05 * np.sin((xx - cx) / hrx * 9 + t * 2.5) * (0.3 + t)
    f[hairm, :3] = np.clip(hair_rgb * shade[hairm][:, None], 0, 255); f[hairm, 3] = 255
    f[nape & paint, :3] = np.clip(np.array([246, 210, 186], np.float32) * (0.95 - 0.1 * edge[nape & paint])[:, None], 0, 255)
    f[nape & paint, 3] = 255
    line = hairm & ndimage.binary_dilation(nape, iterations=K)
    f[line, :3] = (52, 36, 30)
    ring = paint & ~ndimage.binary_erosion(head, iterations=2 * K)
    f[ring, :3] = (36, 26, 24); f[ring, 3] = 255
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
    if kind in BACKHAT:
        wh = (yy < fy0 + 0.3 * fh) & (f[..., 3] > 0) & ~head & ~earskin
        f[wh & ((co['L'] > 170) | (f[..., 3] < 250)), 3] = 0
    else:  # 근무복 모자: 휘장 자국(밝은 점) 지우기
        br = hatpix & (f[..., :3].mean(-1) > 120)
        lab, n = ndimage.label(br)
        sp = np.zeros_like(br)
        for q in range(1, n + 1):
            r = lab == q; xs_ = np.nonzero(r.any(0))[0]
            if xs_.max() - xs_.min() < 0.12 * fw: sp |= r
        sp = ndimage.binary_dilation(sp, iterations=2 * K) & hatpix
        if sp.any():
            rgb = np.ascontiguousarray(f[..., :3].astype(np.uint8))
            f[..., :3] = cv2.inpaint(rgb, sp.astype(np.uint8), 4 * K, cv2.INPAINT_TELEA).astype(np.float32)
    # 2-2) 뒤에서 본 모자를 머리 위에 새로 그려 씌워요
    top_ = hcy - hry
    lay = BH2.draw(kind, FW, FH, cx, top_, hrx, fy1 - top_, K, '/home/claude/sangdodae-valley/camo_tile.png')
    al = lay[..., 3:4] / 255
    f[..., :3] = lay[..., :3] * al + f[..., :3] * (1 - al)
    f[..., 3] = np.maximum(f[..., 3], lay[..., 3])
    # 3) 상의 앞쪽 장식 지우기: 가슴 판 전체 + 팔 소매
    lx0, lx1 = m['legs']
    bt = m['bt']
    op = bf[..., 3] > 40
    nearbg = ndimage.binary_dilation(~op, iterations=2 * K)
    box = op & (xx > lx0 + 3 * K) & (xx < lx1 - 3 * K) & (yy > fy1 + 2 * K) & (yy < bt - K) & ~c['skin'] & ~nearbg
    arms = m['torso'] & ~box & (co['L'] > 22) & ~co['skin']
    sel = box | arms
    if kind != 'ceremonial':  # 깃 모표 등 앞쪽 금장 장식은 뒤에서 안 보여요
        R_, G_, B_ = of[..., 0], of[..., 1], of[..., 2]
        gd = (R_ > 130) & (G_ > 95) & (B_ < 130) & (R_ - B_ > 45) & (yy > fy1 - 6 * K) & (yy < fy1 + 0.35 * fh) & (of[..., 3] > 40)
        sel |= ndimage.binary_dilation(gd, iterations=2 * K) & (of[..., 3] > 40) & ~c['skin']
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
    # 떨어진 작은 점 지우기
    lab, n = ndimage.label(f[..., 3] > 20)
    if n > 1:
        sz = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        for q in range(n):
            if sz[q] < 150 * K * K: f[lab == q + 1, 3] = 0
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

import back_hats as BH
_pk = BH.peaked('/tmp/kafa4/common/cap.png'); _cb = BH.combat('/tmp/kafa2/combat/cap_blank.png'); _sk = BH.shako(hat)
BACKHAT = {k: 1 for k in ['dong', 'flight', 'winterdress', 'summer', 'combat', 'ceremonial']}
import back_hats2 as BH2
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
