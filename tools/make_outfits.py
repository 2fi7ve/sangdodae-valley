"""동근무복 캐릭터 스프라이트에 예복·전투복을 입혀 새 스프라이트 시트를 만들어요.
python3 make_outfits.py SPRITE_DIR PARTS_DIR OUT_DIR
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage

SPR, PARTS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ANIMS = {"attention": 4, "parade_rest": 6, "salute": 8, "march": 8}
FW, FH = 160, 280


def rgba(p):
    return np.array(Image.open(p).convert("RGBA")).astype(np.float32)


def fill_holes(img):
    """흰 부분이 투명하게 빠진 파츠(예모)를 다시 채워요: 외곽선 틈을 메운 뒤 안쪽을 흰색으로."""
    m = img[..., 3] > 40
    pad = 12
    mp = np.pad(m, pad)
    closed = ndimage.binary_closing(mp, structure=np.ones((3, 3)), iterations=6)
    filled = ndimage.binary_fill_holes(closed)[pad:-pad, pad:-pad]
    base = filled & ~m
    img[base, :3] = (246, 247, 250)
    img[base, 3] = 255
    return img


def place(dst, src, x, y, w, flip=False):
    """src를 폭 w로 줄여 dst의 (x,y)에 알파 합성"""
    im = Image.fromarray(src.astype(np.uint8))
    h = max(1, round(w * im.height / im.width))
    im = im.resize((max(1, round(w)), h), Image.LANCZOS)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    base = Image.fromarray(dst.astype(np.uint8))
    x, y = int(round(x)), int(round(y))
    if y < 0:
        im = im.crop((0, -y, im.width, im.height)); y = 0
    if x < 0:
        im = im.crop((-x, 0, im.width, im.height)); x = 0
    base.alpha_composite(im, (x, y))
    return np.array(base).astype(np.float32), h


def lum(a):
    return 0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]


# 파츠
hat = fill_holes(rgba(f"{PARTS}/ceremonial/hat.png"))
epa = rgba(f"{PARTS}/ceremonial/epaulettes.png")
ex = np.where(epa[..., 3].max(0) > 20)[0]
gap = [i for i in range(1, len(ex)) if ex[i] - ex[i - 1] > 2]
cut = ex[gap[0]] if gap else epa.shape[1] // 2
epaL, epaR = epa[:, :cut], epa[:, cut:]
cap = rgba(f"{PARTS}/combat/cap_blank.png")
jk = rgba(f"{PARTS}/combat/jacket_blank.png")
camo = jk[50:130, 70:135, :3]  # 무늬만 있는 부분
camo_m = lum(camo).mean()
anchors = {}


def classify(f):
    r, g, b, a = f[..., 0], f[..., 1], f[..., 2], f[..., 3]
    L = lum(f)
    op = a > 40
    skin = op & (r > 185) & (g > 135) & (b > 100) & (r > b + 15)
    navy = op & (b - r >= 12) & (b - g >= 8) & (L < 150) & (L > 18)
    warm_dark = op & (r >= g) & (g >= b - 2) & (r - b > 6) & (L < 110)
    neutral_dark = op & (np.abs(b - r) < 13) & (L < 75) & (L > 12)
    light = op & (L > 150) & ~skin
    mx, mn = f[..., :3].max(-1), f[..., :3].min(-1)
    sat = op & ((mx - mn) / np.maximum(mx, 1) > 0.35) & ~skin & (mx > 60)  # 약장처럼 알록달록한 칸
    return dict(L=L, op=op, skin=skin, navy=navy, warm=warm_dark, ndark=neutral_dark, light=light, sat=sat)


def landmarks(f, c, side):
    ys, xs = np.nonzero(c["skin"] & (np.arange(FH)[:, None] < 160))
    lab, n = ndimage.label(c["skin"] & (np.arange(FH)[:, None] < 160))
    big = np.argmax(ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))) + 1
    fy, fx = np.nonzero(lab == big)
    face = (fx.min(), fy.min(), fx.max(), fy.max())
    fx0, fy0, fx1, fy1 = face
    fw, fh = fx1 - fx0, fy1 - fy0
    # 모자: 이마 위쪽에서 위로 이어진 모자 덩어리
    top = fy0 + int(0.16 * fh)
    capm = c["op"] & ~c["skin"] & ~c["warm"] & (np.arange(FH)[:, None] < top)
    lab2, n2 = ndimage.label(capm)
    keep = np.zeros_like(capm)
    for i in range(1, n2 + 1):
        m = lab2 == i
        yy, xx = np.nonzero(m)
        if yy.min() < fy0 and m.sum() > 15:
            keep |= m
    # 몸: 얼굴 아래
    below = np.arange(FH)[:, None] > fy1 - 2
    body_navy = c["navy"] & below
    # 허리띠 줄: 몸통 폭 대비 어두운 무채색이 많은 줄
    cols = np.nonzero(body_navy.any(0))[0]
    bx0, bx1 = cols.min(), cols.max()
    belt = []
    for y in range(fy1 + 25, 250):
        row = c["ndark"][y, bx0:bx1 + 1].sum()
        nav = body_navy[y, bx0:bx1 + 1].sum()
        if row > 0.28 * (bx1 - bx0) and row > nav * 0.6:
            belt.append(y)
    if belt:
        # 가장 긴 연속 구간
        runs, cur = [], [belt[0]]
        for y in belt[1:]:
            if y == cur[-1] + 1:
                cur.append(y)
            else:
                runs.append(cur); cur = [y]
        runs.append(cur)
        run = max(runs, key=len)
        bt, bb = run[0], run[-1]
    else:
        bt = bb = int(fy1 + 0.45 * (250 - fy1))
    trous = body_navy & (np.arange(FH)[:, None] > bb)
    ty = np.nonzero(trous.any(1))[0]
    tbot = ty.max() if len(ty) else 250
    shoes = c["op"] & (c["warm"] | c["ndark"]) & (np.arange(FH)[:, None] > tbot - 3) & ~c["navy"]
    torso = (c["navy"] | c["light"] | c["ndark"] | c["warm"] | c["sat"]) & below & (np.arange(FH)[:, None] < bt) & ~c["skin"]
    torso &= ~(c["L"] < 22)  # 외곽선은 남겨요
    # 어깨: 얼굴 바로 아래 몸통 행의 좌우 끝
    sh_y = fy1 + 6
    row = np.nonzero(body_navy[sh_y])[0]
    shoulder = (row.min(), row.max(), sh_y) if len(row) else (bx0, bx1, sh_y)
    hands = c["skin"] & (np.arange(FH)[:, None] > fy1 + 4)
    return dict(face=face, fw=fw, fh=fh, cap=keep, bt=bt, bb=bb, trous=trous, tbot=tbot, shoes=shoes,
                torso=torso, shoulder=shoulder, hands=hands, bx=(bx0, bx1))


def shade(target_rgb, Lpix, ref, lo=0.6, hi=1.3):
    k = np.clip(Lpix / ref, lo, hi)[..., None]
    return np.clip(np.array(target_rgb, np.float32) * k, 0, 255)


def outfit_frame(f, kind, side, i_anim, key):
    f = f.copy()
    c = classify(f)
    m = landmarks(f, c, side)
    fx0, fy0, fx1, fy1 = m["face"]
    fw, fh = m["fw"], m["fh"]
    cx = (fx0 + fx1) / 2
    navyL = c["L"][c["navy"]].mean() if c["navy"].any() else 50
    # 원래 모자 지우기
    f[m["cap"], 3] = 0
    an = {}
    if kind == "combat":
        tex = np.tile(camo, (FH // camo.shape[0] + 1, FW // camo.shape[1] + 1, 1))[:FH, :FW]
        for mask in (m["torso"] | (c["navy"] & (np.arange(FH)[:, None] > fy1 - 2)),):
            k = np.clip(c["L"] / navyL, 0.55, 1.35)[..., None]
            f[mask, :3] = np.clip(tex[mask] * k[mask] * 0.95, 0, 255)
        # 전투모
        w = fw * 1.32
        x = cx - w / 2 + (fw * 0.04 if side else 0)
        y = fy0 + 0.22 * fh - w * cap.shape[0] / cap.shape[1]
        f, h = place(f, cap, x, y, w, flip=side == "march")
        # 모자 학년장 자리(모자 이미지의 가운데 네모)
        an["cap"] = [round(x + w * 0.37, 1), round(y + h * 0.2, 1), round(w * 0.2, 1)]
        if side != "march":
            an["collar"] = [[round(cx - fw * 0.33, 1), round(fy1 + 4, 1)], [round(cx + fw * 0.2, 1), round(fy1 + 4, 1)], round(fw * 0.13, 1)]
    elif kind == "ceremonial":
        # 상의: 진한 남색, 넥타이·명찰 등 밝은 칸도 남색으로
        f[m["torso"], :3] = shade((30, 38, 92), c["L"][m["torso"]], navyL, 0.7, 1.3)
        # 바지: 흰색 + 남색 옆줄
        tr = m["trous"]
        f[tr, :3] = shade((238, 240, 246), c["L"][tr], navyL, 0.82, 1.05)
        for y in np.nonzero(tr.any(1))[0]:
            xs = np.nonzero(tr[y])[0]
            for x0 in (xs.min() + 1, xs.max() - 3):
                f[y, x0:x0 + 3, :3] = (30, 38, 92)
        # 허리띠 → 노란 띠
        bt, bb = m["bt"], m["bb"]
        bx0, bx1 = m["bx"]
        band = c["op"] & (c["L"] > 22) & (np.arange(FH)[:, None] >= bt - 1) & (np.arange(FH)[:, None] <= bb + 1)
        band[:, :bx0] = False; band[:, bx1 + 1:] = False
        f[band, :3] = shade((242, 194, 27), np.full(band.sum(), 60.0), 60)
        # 구두·장갑 흰색
        sh = m["shoes"] & (c["L"] > 22)
        f[sh, :3] = shade((244, 244, 247), c["L"][sh], 40, 0.85, 1.05)
        hd = m["hands"]
        f[hd, :3] = np.clip(np.array((250, 250, 252), np.float32) * np.clip(c["L"][hd] / 215, 0.85, 1.0)[..., None], 0, 255)
        if side != "march":
            # 은색 단추 두 줄
            tw = m["shoulder"][1] - m["shoulder"][0]
            for dx in (-0.2, 0.2):
                for y in range(int(fy1 + 14), int(bt - 4), 7):
                    x = int(cx + dx * tw)
                    if c["op"][y, x]:
                        f[y - 1:y + 2, x - 1:x + 2, :3] = (205, 210, 220)
            # 금빛 술(띠 끝)
            tx = int(cx + 0.22 * tw)
            f[bb:bb + 16, tx:tx + 4, :3] = (230, 180, 20)
            f[bb:bb + 16, tx:tx + 4, 3] = 255
            # 견장
            l, r_, y = m["shoulder"]
            ew = max(10, tw * 0.26)
            f, _ = place(f, epaL, l - ew * 0.25, y - ew * 0.25, ew)
            f, _ = place(f, epaR, r_ - ew * 0.75, y - ew * 0.25, ew)
        # 예모
        w = fw * 0.98
        hh = w * hat.shape[0] / hat.shape[1]
        y = fy0 + 0.2 * fh - hh
        f, _ = place(f, hat, cx - w / 2 + (fw * 0.06 if side else 0), y, w)
    return f, an


def run():
    meta = {}
    for kind in ("ceremonial", "combat"):
        meta[kind] = {}
        for anim, n in ANIMS.items():
            sheet = rgba(f"{SPR}/{anim}.png")
            out = np.zeros_like(sheet)
            ans = []
            for i in range(n):
                fr = sheet[:, i * FW:(i + 1) * FW]
                side = "march" if anim == "march" else ""
                try:
                    nf, an = outfit_frame(fr, kind, side, i, anim)
                except Exception as e:  # 실패하면 원본 프레임
                    print("fail", kind, anim, i, e); nf, an = fr, {}
                out[:, i * FW:(i + 1) * FW] = nf
                ans.append(an)
            Image.fromarray(out.astype(np.uint8)).save(f"{OUT}/{kind}_{anim}.png")
            meta[kind][anim] = ans
    json.dump(meta, open(f"{OUT}/outfit_anchors.json", "w"), ensure_ascii=False, default=float)


run()
