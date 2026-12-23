"""옆모습(행진 8장면 + 옆 차렷) 모자를 머리에 맞춰 장면마다 새로 그려요.
머리 위치는 장면마다 동근무복 원본에서 재서, 모자가 머리와 함께 움직여요.
python3 make_side_hats.py REPO ORIG_DIR   (얼굴은 왼쪽을 봐요)"""
import sys, json, math, numpy as np, cairocffi as cairo
from PIL import Image
from scipy import ndimage
REPO, ORIG = sys.argv[1], sys.argv[2]
FW, FH = 320, 560
OL = (0.14, 0.11, 0.12)
EMB = Image.open('/tmp/kafa4/common/emblem.png').convert('RGBA')


def ld(p):
    return np.array(Image.open(p).convert('RGBA')).astype(np.float32)


def classify(f):
    r, g, b, a = [f[..., i] for i in range(4)]
    op = a > 40
    skin = op & (r > 200) & (g > 150) & (b > 120) & (r > b + 20)
    hair = op & (r > 40) & (r < 140) & (r > b + 8) & (g < r) & (r - b < 70) & ((r + g + b) / 3 < 110)
    navy = op & (b > r + 12) & ((r + g + b) / 3 < 150)
    return op, skin, hair, navy


def head_geo(f):
    op, skin, hair, navy = classify(f)
    lab, n = ndimage.label(skin & (np.arange(FH)[:, None] < FH * 0.62))
    sz = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); face = lab == (np.argmax(sz) + 1)
    ys, xs = np.nonzero(face)
    chin = ys.max()
    hr = ndimage.binary_dilation(face, iterations=30) & hair & (np.arange(FH)[:, None] < chin)
    hx = np.nonzero((face | hr).any(0))[0]
    r = (hx.max() - hx.min()) / 2 * 1.12
    cx = (hx.max() + hx.min()) / 2 + 4
    cy = chin - r * 1.02
    return dict(cx=cx, cy=cy, r=r, chin=chin, face=face, hair=hair, skin=skin, navy=navy, op=op)


def clean_head(f, base, g):
    """원래 모자를 지우고 머리를 다시 채워요 (동근무복 원본 머리 + 근무복 모자 자리는 머리카락)"""
    yy, xx = np.mgrid[0:FH, 0:FW]
    top = yy < g['chin'] - 4
    out = f.copy()
    out[top] = base[top]
    # 원본의 근무복 모자 찾기
    cap = g['navy'] & (yy < g['cy'] - 0.1 * g['r']) & ~g['face']
    lab, n = ndimage.label(cap)
    if n:
        sz = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); cap = np.isin(lab, np.nonzero(sz > 60)[0] + 1)
    import cv2
    pts = np.argwhere(cap)[:, ::-1].astype(np.int32)
    hull = np.zeros((FH, FW), np.uint8)
    if len(pts) > 3: cv2.fillPoly(hull, [cv2.convexHull(pts)], 1)
    cap = (hull > 0) & ~g['face']
    cap = ndimage.binary_dilation(cap, iterations=5) & ~g['face'] & ~(g['hair'] & ~(hull > 0)) & top
    circ = ((xx - g['cx']) ** 2 + (yy - g['cy']) ** 2) <= g['r'] ** 2
    hairc = np.array([92, 66, 52], np.float32)
    t = np.clip((yy - (g['cy'] - g['r'])) / (2 * g['r']), 0, 1)
    e = np.clip((xx - g['cx']) / g['r'], -1, 1)
    sh = 1.2 - 0.3 * t + 0.12 * (-e)
    fill = cap & circ
    out[fill, :3] = np.clip(hairc * sh[fill][:, None], 0, 255); out[fill, 3] = 255
    out[cap & ~circ, 3] = 0
    ring = circ & ~ndimage.binary_erosion(circ, iterations=4) & fill
    out[ring, :3] = (36, 26, 24)
    return out


def _to_np(surf):
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(FH, FW, 4).astype(np.float32)
    a = buf[..., 3:4]
    rgb = np.where(a > 0, buf[..., [2, 1, 0]] * 255 / np.maximum(a, 1), 0)
    return np.concatenate([rgb, a], -1)


def _ol(ctx, lw=5.2):
    ctx.set_source_rgb(*OL); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()


def _shade(ctx, x0, x1, y0, y1, d=0.28):
    gr = cairo.LinearGradient(x0, 0, x1, 0)
    gr.add_color_stop_rgba(0, 1, 1, 1, 0.12); gr.add_color_stop_rgba(0.4, 1, 1, 1, 0); gr.add_color_stop_rgba(1, 0, 0, 0, d)
    ctx.set_source(gr); ctx.fill_preserve()
    gr = cairo.LinearGradient(0, y0, 0, y1)
    gr.add_color_stop_rgba(0, 1, 1, 1, 0.08); gr.add_color_stop_rgba(1, 0, 0, 0, 0.16)
    ctx.set_source(gr); ctx.fill_preserve()


def _img(ctx, im, x, y, w, h):
    a = np.array(im.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS))
    pm = a.astype(np.float32); pm[..., :3] *= pm[..., 3:4] / 255
    data = bytearray(np.ascontiguousarray(pm[..., [2, 1, 0, 3]].astype(np.uint8)).tobytes())
    s = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, a.shape[1], a.shape[0], a.shape[1] * 4)
    ctx.set_source_surface(s, x, y); ctx.paint()


CAMO = None


def camo_pat():
    global CAMO
    im = np.array(Image.open(f'{REPO}/camo_tile.png').convert('RGBA'))
    data = bytearray(np.ascontiguousarray(im[..., [2, 1, 0, 3]]).tobytes())
    s = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, im.shape[1], im.shape[0], im.shape[1] * 4)
    CAMO = (s, data)
    p = cairo.SurfacePattern(s); p.set_extend(cairo.EXTEND_REPEAT)
    m = cairo.Matrix(); m.scale(1.1, 1.1); p.set_matrix(m)
    return p


def draw(kind, g):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW, FH)
    ctx = cairo.Context(surf)
    cx, cy, r = g['cx'], g['cy'], g['r']
    rank = None
    if kind in ('winterdress', 'summer'):
        yb0, yb1 = cy - 0.6 * r, cy - 0.38 * r
        fx, bx = cx - 0.97 * r, cx + 0.97 * r
        # 챙 (앞=왼쪽)
        ctx.move_to(fx + 0.05 * r, yb1 - 0.02 * r)
        ctx.curve_to(fx - 0.25 * r, yb1 + 0.0 * r, fx - 0.5 * r, yb1 + 0.1 * r, fx - 0.55 * r, yb1 + 0.2 * r)
        ctx.curve_to(fx - 0.35 * r, yb1 + 0.24 * r, fx + 0.0 * r, yb1 + 0.16 * r, fx + 0.3 * r, yb1 + 0.06 * r)
        ctx.close_path(); ctx.set_source_rgb(0.08, 0.08, 0.1); ctx.fill_preserve(); _ol(ctx)
        ctx.move_to(fx - 0.4 * r, yb1 + 0.15 * r); ctx.curve_to(fx - 0.2 * r, yb1 + 0.12 * r, fx, yb1 + 0.08 * r, fx + 0.15 * r, yb1 + 0.04 * r)
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(2.4); ctx.stroke()
        # 윗부분: 앞뒤로 넓게
        Wf, Wb, yt = 1.28 * r, 1.22 * r, cy - 1.2 * r
        ctx.move_to(fx + 0.02 * r, yb0 + 2)
        ctx.curve_to(fx - 0.15 * r, yb0 - 0.1 * r, cx - Wf, yt + 0.25 * r, cx - Wf, yt + 0.12 * r)
        ctx.curve_to(cx - Wf * 0.95, yt - 0.05 * r, cx - Wf * 0.4, yt - 0.1 * r, cx, yt - 0.08 * r)
        ctx.curve_to(cx + Wb * 0.5, yt - 0.06 * r, cx + Wb, yt + 0.0 * r, cx + Wb, yt + 0.14 * r)
        ctx.curve_to(cx + Wb, yt + 0.28 * r, bx + 0.12 * r, yb0 - 0.08 * r, bx, yb0 + 2)
        ctx.close_path()
        ctx.set_source_rgb(44 / 255, 54 / 255, 96 / 255); ctx.fill_preserve()
        _shade(ctx, cx - Wf, cx + Wb, yt, yb0); _ol(ctx)
        ctx.move_to(cx - Wf * 0.93, yt + 0.13 * r); ctx.curve_to(cx - Wf * 0.4, yt + 0.24 * r, cx + Wb * 0.4, yt + 0.24 * r, cx + Wb * 0.93, yt + 0.15 * r)
        ctx.set_source_rgba(0.06, 0.07, 0.14, 0.5); ctx.set_line_width(3); ctx.stroke()
        # 띠
        ctx.move_to(fx, yb0); ctx.curve_to(cx - 0.3 * r, yb0 + 0.05 * r, cx + 0.3 * r, yb0 + 0.05 * r, bx, yb0)
        ctx.line_to(bx - 0.01 * r, yb1); ctx.curve_to(cx + 0.3 * r, yb1 + 0.06 * r, cx - 0.3 * r, yb1 + 0.06 * r, fx, yb1)
        ctx.close_path(); ctx.set_source_rgb(0.12, 0.12, 0.15); ctx.fill_preserve(); _ol(ctx)
        # 앞쪽 흰 끈
        ctx.move_to(fx + 0.04 * r, yb1 - 0.05 * r); ctx.curve_to(fx + 0.3 * r, yb1 - 0.02 * r, cx - 0.2 * r, yb1 - 0.02 * r, cx + 0.05 * r, yb1 - 0.06 * r)
        ctx.set_source_rgb(0.96, 0.96, 0.98); ctx.set_line_width(5); ctx.stroke()
        # 휘장 (앞에서 비스듬히)
        ew = 0.62 * r; eh = ew * EMB.height / EMB.width
        _img(ctx, EMB, cx - 0.86 * r, cy - 0.98 * r, ew * 0.8, eh)
    elif kind == 'combat':
        yb = cy - 0.34 * r
        fx, bx = cx - 1.0 * r, cx + 1.02 * r
        yt = cy - 1.14 * r
        pat = camo_pat()
        # 챙
        ctx.move_to(fx + 0.1 * r, yb - 0.04 * r)
        ctx.curve_to(fx - 0.25 * r, yb - 0.02 * r, fx - 0.5 * r, yb + 0.04 * r, fx - 0.6 * r, yb + 0.14 * r)
        ctx.curve_to(fx - 0.4 * r, yb + 0.2 * r, fx - 0.05 * r, yb + 0.14 * r, fx + 0.3 * r, yb + 0.06 * r)
        ctx.close_path(); ctx.set_source(pat); ctx.fill_preserve(); ctx.set_source_rgba(0, 0, 0, 0.22); ctx.fill_preserve(); _ol(ctx)
        # 모자 몸통
        ctx.move_to(fx, yb)
        ctx.curve_to(fx - 0.06 * r, cy - 0.85 * r, cx - 0.65 * r, yt, cx + 0.05 * r, yt)
        ctx.curve_to(cx + 0.7 * r, yt, bx + 0.04 * r, cy - 0.85 * r, bx, yb + 0.06 * r)
        ctx.curve_to(cx + 0.4 * r, yb + 0.1 * r, cx - 0.4 * r, yb + 0.04 * r, fx, yb)
        ctx.close_path(); ctx.set_source(pat); ctx.fill_preserve()
        ctx.set_source_rgba(0.42, 0.45, 0.34, 0.15); ctx.fill_preserve()
        _shade(ctx, fx, bx, yt, yb, 0.32); _ol(ctx)
        rank = [cx - 0.78 * r, cy - 0.86 * r, 0.34 * r]
    elif kind == 'ceremonial':
        yb = cy - 0.42 * r
        fx, bx = cx - 0.97 * r, cx + 0.97 * r
        yt = cy - 1.7 * r
        er = 0.12 * r
        # 챙
        ctx.move_to(fx + 0.05 * r, yb - 0.02 * r)
        ctx.curve_to(fx - 0.25 * r, yb, fx - 0.45 * r, yb + 0.1 * r, fx - 0.5 * r, yb + 0.2 * r)
        ctx.curve_to(fx - 0.3 * r, yb + 0.22 * r, fx, yb + 0.14 * r, fx + 0.3 * r, yb + 0.05 * r)
        ctx.close_path(); ctx.set_source_rgb(0.08, 0.08, 0.1); ctx.fill_preserve(); _ol(ctx)
        # 원통
        ctx.move_to(fx, yb); ctx.line_to(fx - 0.08 * r, yt)
        ctx.curve_to(cx - 0.4 * r, yt + er * 1.4, cx + 0.5 * r, yt + er * 1.4, bx + 0.08 * r, yt)
        ctx.line_to(bx, yb); ctx.curve_to(cx + 0.4 * r, yb + 0.08 * r, cx - 0.4 * r, yb + 0.08 * r, fx, yb)
        ctx.close_path(); ctx.set_source_rgb(0.965, 0.97, 0.98); ctx.fill_preserve()
        _shade(ctx, fx, bx, yt, yb, 0.18); _ol(ctx)
        ctx.save(); ctx.translate(cx, yt); ctx.scale(r * 1.05, er); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(0.89, 0.9, 0.93); ctx.fill_preserve(); _ol(ctx)
        bh = 0.14 * r
        ctx.move_to(fx + 0.005 * r, yb - bh); ctx.curve_to(cx - 0.4 * r, yb - bh + 0.08 * r, cx + 0.4 * r, yb - bh + 0.08 * r, bx, yb - bh)
        ctx.line_to(bx, yb); ctx.curve_to(cx + 0.4 * r, yb + 0.08 * r, cx - 0.4 * r, yb + 0.08 * r, fx, yb); ctx.close_path()
        ctx.set_source_rgb(32 / 255, 42 / 255, 92 / 255); ctx.fill_preserve(); _ol(ctx, 4)
        # 깃털 (앞 위, 작게 한 다발)
        px, py = cx - 0.5 * r, yt + 0.04 * r
        for k, (dx, a, sc) in enumerate([(0.0, -0.35, 1.0), (0.1, -0.15, 0.9), (-0.08, -0.55, 0.85)]):
            ctx.save(); ctx.translate(px + dx * r, py); ctx.rotate(a)
            ctx.scale(0.11 * r * sc, 0.32 * r * sc); ctx.arc(0, -0.85, 1, 0, 2 * math.pi); ctx.restore()
            ctx.set_source_rgb(0.98, 0.98, 1); ctx.fill_preserve(); _ol(ctx, 3)
    surf.flush()
    return _to_np(surf), rank


def over(dst, src):
    a = src[..., 3:4] / 255
    out = dst.copy(); out[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a); out[..., 3] = np.maximum(dst[..., 3], src[..., 3]); return out


anchors = {}
for anim, n in (('march', 8), ('side', 1)):
    basesheet = ld(f'{REPO}/side.webp' if anim == 'side' else f'{ORIG}/march.webp')
    geos = [head_geo(basesheet[:, i * FW:(i + 1) * FW]) for i in range(n)]
    for kind in ('winterdress', 'summer', 'combat', 'ceremonial'):
        sh = ld(f'{REPO}/{kind}_side.webp' if anim == 'side' else f'{ORIG}/{kind}_march.webp')
        ranks = []
        for i in range(n):
            g = geos[i]
            f = clean_head(sh[:, i * FW:(i + 1) * FW], basesheet[:, i * FW:(i + 1) * FW], g)
            lay, rank = draw(kind, g)
            sh[:, i * FW:(i + 1) * FW] = over(f, lay)
            ranks.append(rank)
        Image.fromarray(sh.clip(0, 255).astype(np.uint8)).save(f'{REPO}/{kind}_{anim}.webp', quality=92, method=6)
        if kind == 'combat':
            anchors[anim] = [[round(v / 2, 1) for v in rk] for rk in ranks]
json.dump(anchors, open('/tmp/side_cap_anchors.json', 'w'))
print(anchors)
