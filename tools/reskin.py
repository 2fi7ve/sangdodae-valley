"""제복을 깨끗하게 다시 칠해요: 동근무복 원본의 선과 명암을 그대로 쓰고, 옷감마다 단색 + 3단 그림자로 칠한 뒤
단추·띠 같은 세부를 선명하게 그려요. 모자·얼굴·머리는 지금 시트 것을 그대로 둬요.
python3 reskin.py REPO OUT_DIR anim [anim...]"""
import sys, math, numpy as np, cv2, cairocffi as cairo
from PIL import Image
from scipy import ndimage
REPOD, OUTD = sys.argv[1], sys.argv[2]
ANIMS_RUN = sys.argv[3:]
src = open('/home/claude/outfits/make_outfits.py').read()
src = src[:src.index('def run():')]
sys.argv = ['x', '/tmp/kafa2x', '/tmp/kafa2', '/tmp/o', '/tmp/kafa4', '/tmp/kafa5', '2']
exec(src)
K = 2
OLC = np.array([28, 24, 34], np.float32)
PAL = {
    'winterdress': dict(jacket=(33, 41, 76), trousers=(33, 41, 76), shirt=(244, 245, 248), tie=(22, 22, 28), belt=(26, 26, 30), buckle=(214, 178, 72), shoes=(26, 24, 28)),
    'summer': dict(jacket=(246, 247, 250), trousers=(40, 50, 90), shirt=(246, 247, 250), tie=(246, 247, 250), belt=(26, 26, 30), buckle=(205, 208, 214), shoes=(26, 24, 28)),
    'flight': dict(jacket=(112, 119, 82), trousers=(112, 119, 82), shirt=(112, 119, 82), tie=(112, 119, 82), belt=(88, 94, 64), buckle=(150, 152, 140), shoes=(32, 30, 30)),
    'ceremonial': dict(jacket=(30, 40, 98), trousers=(246, 247, 250), shirt=(30, 40, 98), tie=(30, 40, 98), belt=(242, 192, 30), buckle=(236, 200, 70), shoes=(246, 247, 250)),
    'combat': dict(jacket='camo', trousers='camo', shirt='camo', tie='camo', belt=(30, 30, 32), buckle=(150, 152, 150), shoes=(28, 26, 26)),
}
CAMO = np.array(Image.open(f'{REPOD}/camo_tile.png').convert('RGB')).astype(np.float32)


def ld(p):
    return np.array(Image.open(p).convert('RGBA')).astype(np.float32)


def tone_map(L, mask, smooth=2.6):
    """동근무복 밝기를 옷감 기준으로 3단 그림자로 (자글자글하지 않게)"""
    if not mask.any():
        return np.ones_like(L)
    w = mask.astype(np.float32)
    Ls = cv2.GaussianBlur(L * w, (0, 0), smooth) / np.maximum(cv2.GaussianBlur(w, (0, 0), smooth), 1e-3)
    Ls = np.where(mask, Ls, 0)
    med = np.median(Ls[mask])
    v = Ls / max(med, 1)
    t = np.where(v < 0.84, 0.76, np.where(v > 1.14, 1.13, 1.0)).astype(np.float32)
    t = cv2.medianBlur(cv2.medianBlur((t * 100).astype(np.uint8), 7), 5).astype(np.float32) / 100
    # 단계 경계를 아주 살짝만 부드럽게
    return cv2.GaussianBlur(t, (0, 0), 0.7)


def paint(out, mask, color, tone):
    if not mask.any():
        return
    if isinstance(color, str):
        t = np.tile(CAMO, (FH // CAMO.shape[0] + 1, FW // CAMO.shape[1] + 1, 1))[:FH, :FW]
        col = t * 1.02
    else:
        col = np.broadcast_to(np.array(color, np.float32), out[..., :3].shape)
    out[mask, :3] = np.clip(col[mask] * tone[mask][:, None], 0, 255)


def details(kind, m, side, cx, chin, bt):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW, FH)
    ctx = cairo.Context(surf)
    if side:
        surf.flush(); return surf
    def dot(x, y, r, fill, ol=(0.12, 0.1, 0.14)):
        ctx.arc(x, y, r, 0, 2 * math.pi); ctx.set_source_rgb(*fill); ctx.fill_preserve()
        ctx.set_source_rgb(*ol); ctx.set_line_width(1.3); ctx.stroke()
        ctx.arc(x - r * 0.3, y - r * 0.35, r * 0.35, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 0.7); ctx.fill()
    span = bt - chin
    if kind == 'winterdress':
        for k in range(3):
            dot(cx, chin + span * (0.48 + 0.17 * k), 3.6, (0.86, 0.7, 0.26))
    elif kind == 'ceremonial':
        for s in (-1, 1):
            for k in range(5):
                dot(cx + s * 0.13 * m['fw'], chin + span * (0.2 + 0.15 * k), 3.2, (0.86, 0.88, 0.92))
    elif kind == 'flight':
        ctx.move_to(cx, chin + span * 0.12); ctx.line_to(cx, bt - 2)
        ctx.set_source_rgba(0.85, 0.86, 0.8, 0.9); ctx.set_line_width(2.2); ctx.stroke()
        ctx.move_to(cx + 1.6, chin + span * 0.12); ctx.line_to(cx + 1.6, bt - 2)
        ctx.set_source_rgba(0.2, 0.22, 0.15, 0.6); ctx.set_line_width(1); ctx.stroke()
    surf.flush()
    return surf


def surf_np(surf):
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(FH, FW, 4).astype(np.float32)
    a = buf[..., 3:4]
    rgb = np.where(a > 0, buf[..., [2, 1, 0]] * 255 / np.maximum(a, 1), 0)
    return rgb, a[..., 0] / 255


def reskin(bf, of, kind, side):
    c = classify(bf)
    m = landmarks(bf, c, side)
    fx0, fy0, fx1, fy1 = m['face']
    chin = fy1
    cx = (fx0 + fx1) / 2
    bt, bb, tbot = m['bt'], m['bb'], m['tbot']
    yy, xx = np.mgrid[0:FH, 0:FW]
    L = c['L']
    a = bf[..., 3]
    op = a > 0
    head = (yy < chin + 2 * K) & ~(c['navy'] & (yy > fy0 + 0.5 * m['fh']))   # 머리·모자는 그대로
    skin = c['skin'] | ndimage.binary_dilation(c['skin'], iterations=1) & (L > 120) & (bf[..., 0] > bf[..., 2] + 20)
    body = op & ~skin & ~m['cap'] & (yy > fy0 + 0.6 * m['fh']) & ~(c['warm'] & (yy < chin + 2 * K) & (L > 30))
    hands = c['skin'] & (yy > chin + 4 * K)
    line = np.clip((50 - L) / 24, 0, 1)
    # 영역
    l0, l1 = m['legs']
    if side: l0, l1 = 0, FW
    beltz = body & (yy >= bt - K) & (yy <= bb + K)
    # 허리띠 가로 범위: 가운데 줄에서 허리띠(검정) 구간
    ymid = int((bt + bb) / 2); rowd = (c['ndark'][ymid] | (L[ymid] > 110)) & op[ymid]
    xc = int(round(cx)); x0b = xc; x1b = xc; gap = 0
    while x0b > 0 and gap <= 3:
        x0b -= 1; gap = 0 if rowd[x0b] else gap + 1
    gap = 0
    while x1b < FW - 1 and gap <= 3:
        x1b += 1; gap = 0 if rowd[x1b] else gap + 1
    if not side: beltz &= (xx >= x0b) & (xx <= x1b)
    beltz = beltz & ndimage.binary_closing(ndimage.binary_dilation(c['ndark'] & beltz, iterations=K) | (beltz & (L > 110) & (np.abs(xx - cx) < 0.16 * m['fw'])), iterations=2)
    buckle = beltz & (L > 110) & (np.abs(xx - cx) < 0.14 * m['fw']) & (not side)
    shoes = body & (yy > tbot - 4 * K) & ~(c['navy'] & (yy < tbot))
    tieband = (np.abs(xx - cx) < 15) & (yy > chin + 4 * K) & (yy < bt - K) & (not side)
    shirt = body & c['light'] & (yy < chin + 0.42 * (bt - chin)) & (np.abs(xx - cx) < 0.3 * m['fw']) & (not side)
    jacket = body & (yy < bt - K) & ~shirt & ~beltz
    trousers = body & (yy > bb + K) & ~shoes
    P = PAL[kind]
    out = of.copy()
    lines_mask = body & (line > 0)
    # 넥타이가 없는 옷: 넥타이 선·무늬는 상의로
    has_tie = kind in ('winterdress',)
    if not has_tie:
        jacket |= body & tieband & (yy < bt - K)
        line = np.where(tieband & body & (np.abs(xx - cx) < 13), 0, line)
    tie = np.zeros_like(body)
    if has_tie and not side:
        nl = body & tieband & (line < 0.5) & ~beltz
        lab, nn = ndimage.label(nl)
        q = lab[int((chin + bt) / 2), int(round(cx))]
        if q: tie = ndimage.binary_dilation(lab == q, iterations=1) & body & tieband
    jacket &= ~tie
    shirt &= ~tie
    if not has_tie: shirt &= ~(tieband & (yy > chin + 0.2 * (bt - chin)))
    jacket &= ~shirt
    # 하정복: 아래 팔은 맨살
    arm_skin = np.zeros_like(body)
    if kind == 'summer' and not side:
        sh = m['shoulder'][2]
        l0, l1 = m['legs']
        arm_skin = jacket & ((xx < l0 - 1) | (xx > l1 + 1)) & (yy > sh + 0.42 * (bt - sh))
        jacket &= ~arm_skin
    # 넥타이 무늬가 그림자로 남지 않게, 넥타이 자리 밝기는 주변 상의 밝기로
    Lp = L.copy()
    if not has_tie and not side:
        band = body & tieband
        w = (jacket & ~band & (line < 0.3)).astype(np.float32)
        fill = cv2.GaussianBlur(L * w, (0, 0), 8) / np.maximum(cv2.GaussianBlur(w, (0, 0), 8), 1e-3)
        Lp = np.where(band, fill, L)
    if not side and PLATEBOX is not None:
        pb = PLATEBOX & body
        w = (jacket & ~pb & (line < 0.3)).astype(np.float32)
        fill = cv2.GaussianBlur(Lp * w, (0, 0), 8) / np.maximum(cv2.GaussianBlur(w, (0, 0), 8), 1e-3)
        Lp = np.where(pb, fill, Lp); line = np.where(pb, 0, line)
    if not side and RIBBOX is not None:
        rb = RIBBOX & body
        w = (jacket & ~rb & (line < 0.3)).astype(np.float32)
        fill = cv2.GaussianBlur(Lp * w, (0, 0), 8) / np.maximum(cv2.GaussianBlur(w, (0, 0), 8), 1e-3)
        Lp = np.where(rb, fill, Lp); line = np.where(rb, 0, line)
        jacket |= rb & ~shirt & ~tie
    L_ = Lp
    # 칠하기
    for msk, col in ((jacket, P['jacket']), (trousers, P['trousers']), (shirt, P['shirt']), (tie, P['tie']), (beltz, P['belt']), (shoes, P['shoes'])):
        paint(out, msk, col, tone_map(L_, msk))
    if arm_skin.any():
        paint(out, arm_skin, (252, 219, 190), tone_map(L_, arm_skin))
        cuff = arm_skin & ~np.roll(arm_skin, 1, 0)
        cuff = ndimage.binary_dilation(cuff, structure=np.ones((3, 1))) & (arm_skin | jacket)
        out[cuff, :3] = OLC
    paint(out, buckle, P['buckle'], tone_map(L, buckle) * 1.05)
    if kind == 'ceremonial':
        paint(out, hands, (246, 247, 250), tone_map(L, hands))
        # 바지 옆 남색 줄: 양쪽 다리 바깥선을 따라
        tr = trousers
        hy = np.nonzero(hands.any(1))[0]
        ystart = int(max(bb + 2 * K, (hy.max() + 3 * K) if len(hy) else 0))
        for y in range(ystart, int(tbot - 2 * K)):
            xs = np.nonzero(tr[y] & (np.arange(FW) >= l0 - 6 * K) & (np.arange(FW) <= l1 + 6 * K))[0]
            if len(xs) < 8: continue
            lx, rx = xs.min(), xs.max()
            out[y, lx + 5:lx + 10, :3] = (32, 42, 96)
            out[y, rx - 9:rx - 4, :3] = (32, 42, 96)
    # 선 (동근무복 원본 선을 그대로)
    lm = (body | hands) & (line > 0)
    lv = line[..., None]
    if kind in ('ceremonial',):
        lv = np.where(beltz[..., None], np.clip((24 - L) / 12, 0, 1)[..., None], lv)
    out[..., :3] = np.where(lm[..., None], out[..., :3] * (1 - lv) + OLC * lv, out[..., :3])
    out[body | hands, 3] = a[body | hands]
    # 원래 시트에서 몸 밖으로 삐져나온 장식(깃 휘장 등)은 지워요
    extra = (of[..., 3] > 0) & (a == 0) & (yy > chin - 2 * K)
    if kind != 'ceremonial': out[extra, 3] = 0
    # 예복: 금색 견장은 원래 시트에서 가져와요
    if kind == 'ceremonial':
        r_, g_, b_ = of[..., 0], of[..., 1], of[..., 2]
        gold = (of[..., 3] > 40) & (r_ > 150) & (g_ > 110) & (b_ < 110) & (r_ - b_ > 60) & (yy < chin + 0.35 * (bt - chin))
        gold = ndimage.binary_dilation(gold, iterations=2) & (of[..., 3] > 40) & (yy < chin + 0.4 * (bt - chin))
        out[gold] = of[gold]
    # 세부
    rgb, al = surf_np(details(kind, m, side, cx, chin, bt))
    out[..., :3] = rgb * al[..., None] + out[..., :3] * (1 - al[..., None])
    return out


REF = ld('/tmp/pre_blank/attention.webp')[:, :FW]
_rng = np.random.default_rng(0).random((FH, FW)).astype(np.float32) * 40
def _g(f): return np.where(f[..., 3] > 20, f[..., :3].mean(-1), _rng).astype(np.float32)
def plate_box(bf):
    x0, y0, x1, y1 = 112, 306, 150, 340
    T = _g(REF)[y0:y1, x0:x1]; G = _g(bf); best = None
    for s_ in np.linspace(0.8, 1.06, 14):
        t = cv2.resize(T, (max(4, int((x1 - x0) * s_)), max(4, int((y1 - y0) * s_))))
        r = cv2.matchTemplate(G, t, cv2.TM_CCOEFF_NORMED); r[~np.isfinite(r)] = -1
        _, mv, _, ml = cv2.minMaxLoc(r)
        if best is None or mv > best[0]: best = (mv, ml, t.shape)
    mv, (x, y), (h, w) = best
    if mv < 0.5: return None
    yy, xx = np.mgrid[0:FH, 0:FW]
    return (xx >= x - 3) & (xx <= x + w + 3) & (yy >= y - 3) & (yy <= y + h + 2)
PLATEBOX = None
RIBBOX = None
SCH = {'attention': [[95, 160.5]] * 4, 'parade_rest': [[94, 171.5], [95, 171.5], [93, 170.5], [95, 170.5], [95, 169.5], [94, 168.5]],
       'salute': [[92, 168.5], [92, 168.5], [94, 168.5], [97, 168.5], [96, 169.5], [96, 168.5], [93, 169.5], [94, 169.5]]}
def rib_box(an, i):
    if an not in SCH: return None
    x, y = SCH[an][i][0] * 2, SCH[an][i][1] * 2
    yy, xx = np.mgrid[0:FH, 0:FW]
    return (np.abs(xx - x) < 24) & (yy > y - 18) & (yy < y + 6)
for an in ANIMS_RUN:
    base = ld(f'{REPOD}/{an}.webp'); n = base.shape[1] // FW
    side = 'march' if an in ('march', 'side') else ''
    import os
    PRE = ld(f'/tmp/pre_blank/{an}.webp') if os.path.exists(f'/tmp/pre_blank/{an}.webp') and not side else None
    for kind in PAL:
        sh = ld(f'{REPOD}/{kind}_{an}.webp')
        for i in range(n):
            try:
                PLATEBOX = plate_box(PRE[:, i * FW:(i + 1) * FW]) if PRE is not None else None
                RIBBOX = rib_box(an, i)
                sh[:, i * FW:(i + 1) * FW] = reskin(base[:, i * FW:(i + 1) * FW], sh[:, i * FW:(i + 1) * FW], kind, side)
            except Exception as e:
                print('fail', kind, an, i, e)
        Image.fromarray(sh.clip(0, 255).astype(np.uint8)).save(f'{OUTD}/{kind}_{an}.webp', quality=95, method=6)
    print(an, 'done')
