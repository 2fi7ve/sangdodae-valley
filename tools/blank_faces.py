"""스프라이트 얼굴의 눈·눈썹·입·볼터치를 지우고(피부로 메움), 장면마다 얼굴 위치를 저장해요.
표정은 앱에서 SVG로 다시 그려요. python3 blank_faces.py REPO"""
import sys, json, numpy as np, cv2
from PIL import Image
from scipy import ndimage
sys.path.insert(0, '/home/claude/outfits')
from face_feat import features, FW, FH
REPO = sys.argv[1]
KINDS = ['dong', 'ceremonial', 'combat', 'winterdress', 'summer', 'flight']
ANIMS = ['attention', 'parade_rest', 'salute', 'march', 'side']
def ld(p): return np.array(Image.open(p).convert('RGBA')).astype(np.float32)
out = {}
for an in ANIMS:
    base = ld(f'{REPO}/{an}.webp'); n = base.shape[1] // FW
    side = an in ('march', 'side')
    sheets = {k: ld(f'{REPO}/{"" if k == "dong" else k + "_"}{an}.webp') for k in KINDS}
    anc = []
    for i in range(n):
        bf = base[:, i * FW:(i + 1) * FW]
        F = features(bf)
        eyes = F['eyes'][:1] if side else F['eyes']
        if side and len(F['eyes']) > 1: eyes = [min(F['eyes'], key=lambda e: e['x'])]
        ex = np.mean([e['x'] for e in eyes]); ey = np.mean([e['y'] for e in eyes]); eh = np.mean([e['h'] for e in eyes]); ew = np.mean([e['w'] for e in eyes])
        if side: mx, my = ex - 0.25 * ew, ey + 0.95 * eh
        else: mx, my = ex, ey + 0.88 * eh
        yy, xx = np.mgrid[0:FH, 0:FW]
        L = bf[..., :3].mean(-1)
        filled = F['filled']
        near = ndimage.binary_dilation(filled, iterations=4)
        m = np.zeros((FH, FW), bool)
        for e in eyes:   # 눈
            m |= (((xx - e['x']) / (e['w'] * 0.75)) ** 2 + ((yy - e['y']) / (e['h'] * 0.72)) ** 2 <= 1)
        # 눈썹: 눈 위 짙은 작은 덩어리
        dark = near & (L < 120) & (yy < ey - 0.3 * eh) & (yy > ey - 1.6 * eh)
        lab, k = ndimage.label(dark)
        for q in range(1, k + 1):
            r = lab == q
            if r.sum() < 900 and np.abs(np.nonzero(r)[1].mean() - ex) < (ew * 2.6 if not side else ew * 1.6):
                m |= ndimage.binary_dilation(r, iterations=3)
        # 입
        mbox = (np.abs(xx - mx) < (ew * 0.9 if not side else ew * 0.6)) & (np.abs(yy - my) < eh * 0.35) & filled & ~F['face']
        m |= ndimage.binary_dilation(mbox, iterations=3) & filled
        m |= ndimage.binary_dilation(F['blush'], iterations=3) & filled
        m = ndimage.binary_dilation(m, iterations=2) & near & ~(ndimage.binary_dilation(~near, iterations=4))
        for kd, sh in sheets.items():
            fr = sh[:, i * FW:(i + 1) * FW]
            same = np.abs(fr[..., :3] - bf[..., :3]).sum(-1) < 90
            mm = m & same
            # 피부색만 모아 부드럽게 번지게 (머리카락 색이 섞이지 않게)
            r_, g_, b_ = fr[..., 0], fr[..., 1], fr[..., 2]
            sk = (F['face'] & ~m & (r_ > 200) & (g_ > 150) & (r_ - g_ < 45)).astype(np.float32)
            num = cv2.GaussianBlur(fr[..., :3] * sk[..., None], (0, 0), 9)
            den = cv2.GaussianBlur(sk, (0, 0), 9)[..., None]
            fill = num / np.maximum(den, 1e-3)
            w = cv2.GaussianBlur(mm.astype(np.float32), (0, 0), 1.5)[..., None]
            w = np.where(mm[..., None], 1.0, w * (F['face'] | mm)[..., None])
            fr[..., :3] = fill * w + fr[..., :3] * (1 - w)
        anc.append(dict(e=[[round(e['x'] / 2, 1), round(e['y'] / 2, 1), round(e['w'] / 2, 1), round(e['h'] / 2, 1)] for e in eyes], m=[round(mx / 2, 1), round(my / 2, 1)], s=1 if side else 0))
    for kd, sh in sheets.items():
        Image.fromarray(sh.clip(0, 255).astype(np.uint8)).save(f'{REPO}/{"" if kd == "dong" else kd + "_"}{an}.webp', quality=92, method=6)
    out[an] = anc
json.dump(out, open('/tmp/face_anchors.json', 'w'))
print({k: v[0] for k, v in out.items()})
