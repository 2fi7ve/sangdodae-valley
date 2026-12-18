"""뒤에서 본 모자를 머리 모양에 맞춰 새로 그려요 (만화풍: 굵은 외곽선 + 단계 그림자).
draw(kind, W, H, cx, top, rx, hh) -> RGBA float 배열
  cx: 머리 가운데 x, top: 머리 꼭대기 y, rx: 머리 반폭, hh: 머리 높이
"""
import math
import numpy as np
import cairocffi as cairo
from PIL import Image

OL = (0.14, 0.11, 0.12)
CAMO = None


def _camo_pattern(path, scale):
    global CAMO
    im = Image.open(path).convert('RGBA')
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    a = np.array(im)
    bgra = bytearray(np.ascontiguousarray(a[..., [2, 1, 0, 3]]).tobytes())
    surf = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, im.width, im.height, im.width * 4)
    CAMO = (surf, bgra)
    p = cairo.SurfacePattern(surf)
    p.set_extend(cairo.EXTEND_REFLECT)
    return p


def _to_np(surf, W, H):
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32)
    a = buf[..., 3:4]
    rgb = np.where(a > 0, buf[..., [2, 1, 0]] * 255 / np.maximum(a, 1), 0)
    return np.concatenate([rgb, a], -1)


def _rgb(c):
    return tuple(v / 255 for v in c)


def _shade(ctx, x0, x1, y0, y1, dark=0.28):
    """옆·아래를 살짝 어둡게"""
    g = cairo.LinearGradient(x0, 0, x1, 0)
    g.add_color_stop_rgba(0, 0, 0, 0, dark)
    g.add_color_stop_rgba(0.25, 0, 0, 0, 0)
    g.add_color_stop_rgba(0.62, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, dark * 1.2)
    ctx.set_source(g); ctx.fill_preserve()
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.10)
    g.add_color_stop_rgba(0.45, 1, 1, 1, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.18)
    ctx.set_source(g); ctx.fill_preserve()


def _outline(ctx, lw):
    ctx.set_source_rgb(*OL); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()


def draw(kind, W, H, cx, top, rx, hh, K=2, camo_path=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    lw = 2.6 * K
    if kind in ('winterdress', 'summer'):
        navy = _rgb((44, 54, 96))
        yb0, yb1 = top + 0.27 * hh, top + 0.40 * hh       # 모자 띠
        bw = rx * 1.0
        Wt = rx * 1.42
        yc = top - 0.12 * hh                                 # 윗면 높이
        # 윗부분(크라운): 띠 위에서 넓게 퍼져요
        ctx.move_to(cx - bw, yb0 + 2)
        ctx.curve_to(cx - bw * 1.12, yb0 - 0.06 * hh, cx - Wt, yc + 0.2 * hh, cx - Wt, yc + 0.1 * hh)
        ctx.curve_to(cx - Wt * 0.98, yc - 0.06 * hh, cx - Wt * 0.5, yc - 0.1 * hh, cx, yc - 0.1 * hh)
        ctx.curve_to(cx + Wt * 0.5, yc - 0.1 * hh, cx + Wt * 0.98, yc - 0.06 * hh, cx + Wt, yc + 0.1 * hh)
        ctx.curve_to(cx + Wt, yc + 0.2 * hh, cx + bw * 1.12, yb0 - 0.06 * hh, cx + bw, yb0 + 2)
        ctx.close_path()
        ctx.set_source_rgb(*navy); ctx.fill_preserve()
        _shade(ctx, cx - Wt, cx + Wt, yc - 0.1 * hh, yb0)
        _outline(ctx, lw)
        # 윗면 테두리(위에서 내려다본 원판 느낌)
        ctx.move_to(cx - Wt * 0.95, yc + 0.1 * hh)
        ctx.curve_to(cx - Wt * 0.5, yc + 0.2 * hh, cx + Wt * 0.5, yc + 0.2 * hh, cx + Wt * 0.95, yc + 0.1 * hh)
        ctx.set_source_rgba(0.06, 0.07, 0.14, 0.55); ctx.set_line_width(1.6 * K); ctx.stroke()
        ctx.move_to(cx - Wt * 0.7, yc - 0.03 * hh)
        ctx.curve_to(cx - Wt * 0.35, yc - 0.075 * hh, cx + Wt * 0.1, yc - 0.075 * hh, cx + Wt * 0.3, yc - 0.06 * hh)
        ctx.set_source_rgba(1, 1, 1, 0.22); ctx.set_line_width(2.2 * K); ctx.stroke()
        # 띠
        ctx.move_to(cx - bw, yb0)
        ctx.curve_to(cx - bw * 0.5, yb0 + 0.06 * hh, cx + bw * 0.5, yb0 + 0.06 * hh, cx + bw, yb0)
        ctx.line_to(cx + bw * 0.98, yb1)
        ctx.curve_to(cx + bw * 0.5, yb1 + 0.07 * hh, cx - bw * 0.5, yb1 + 0.07 * hh, cx - bw * 0.98, yb1)
        ctx.close_path()
        ctx.set_source_rgb(*_rgb((30, 30, 38))); ctx.fill_preserve()
        g = cairo.LinearGradient(0, yb0, 0, yb1)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.16); g.add_color_stop_rgba(0.5, 1, 1, 1, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.2)
        ctx.set_source(g); ctx.fill_preserve()
        _outline(ctx, lw)
    elif kind == 'combat':
        yb = top + 0.47 * hh
        w = rx * 1.1
        yt = top - 0.12 * hh
        def dome():
            ctx.move_to(cx - w, yb)
            ctx.curve_to(cx - w * 1.04, top + 0.08 * hh, cx - w * 0.72, yt, cx, yt)
            ctx.curve_to(cx + w * 0.72, yt, cx + w * 1.04, top + 0.08 * hh, cx + w, yb)
            ctx.curve_to(cx + w * 0.5, yb + 0.05 * hh, cx - w * 0.5, yb + 0.05 * hh, cx - w, yb)
            ctx.close_path()
        dome()
        pat = _camo_pattern(camo_path, 1.1 * K / 2)
        ctx.set_source(pat); ctx.fill_preserve()
        ctx.set_source_rgba(0.42, 0.45, 0.34, 0.18); ctx.fill_preserve()
        _shade(ctx, cx - w, cx + w, yt, yb, 0.32)
        _outline(ctx, lw)
        # 천 이음선
        for s in (-1, 1):
            ctx.move_to(cx + s * w * 0.12, yt + 0.01 * hh)
            ctx.curve_to(cx + s * w * 0.45, top + 0.05 * hh, cx + s * w * 0.55, top + 0.25 * hh, cx + s * w * 0.55, yb + 0.03 * hh)
            ctx.set_source_rgba(*OL, 0.45); ctx.set_line_width(1.2 * K); ctx.stroke()
        # 뒤쪽 조절 구멍 + 끈
        ow, oh = w * 0.3, 0.17 * hh
        ctx.move_to(cx - ow, yb + 0.03 * hh)
        ctx.curve_to(cx - ow, yb - oh, cx + ow, yb - oh, cx + ow, yb + 0.03 * hh)
        ctx.close_path()
        ctx.set_source_rgb(*_rgb((86, 62, 50))); ctx.fill_preserve(); _outline(ctx, lw * 0.8)
        sx0, sx1, sy0, sy1 = cx - ow * 1.25, cx + ow * 1.25, yb - 0.065 * hh, yb + 0.005 * hh
        r = 0.02 * hh
        ctx.new_path(); ctx.arc(sx0 + r, sy0 + r, r, math.pi, 1.5 * math.pi); ctx.arc(sx1 - r, sy0 + r, r, 1.5 * math.pi, 0)
        ctx.arc(sx1 - r, sy1 - r, r, 0, 0.5 * math.pi); ctx.arc(sx0 + r, sy1 - r, r, 0.5 * math.pi, math.pi); ctx.close_path()
        ctx.set_source(pat); ctx.fill_preserve(); ctx.set_source_rgba(0, 0, 0, 0.2); ctx.fill_preserve(); _outline(ctx, lw * 0.7)
    elif kind == 'ceremonial':
        yb = top + 0.36 * hh
        wb, wt = rx * 1.0, rx * 1.1
        yt = top - 0.5 * hh
        er = 0.07 * hh
        ctx.move_to(cx - wb, yb)
        ctx.line_to(cx - wt, yt)
        ctx.curve_to(cx - wt * 0.6, yt + er * 1.3, cx + wt * 0.6, yt + er * 1.3, cx + wt, yt)
        ctx.line_to(cx + wb, yb)
        ctx.curve_to(cx + wb * 0.5, yb + 0.07 * hh, cx - wb * 0.5, yb + 0.07 * hh, cx - wb, yb)
        ctx.close_path()
        ctx.set_source_rgb(*_rgb((246, 247, 250))); ctx.fill_preserve()
        _shade(ctx, cx - wt, cx + wt, yt, yb, 0.16)
        _outline(ctx, lw)
        # 윗면(타원)
        ctx.save(); ctx.translate(cx, yt); ctx.scale(wt, er); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(*_rgb((228, 230, 236))); ctx.fill_preserve(); _outline(ctx, lw)
        # 아래 남색 띠
        bh = 0.08 * hh
        ctx.move_to(cx - wb * 1.005, yb - bh)
        ctx.curve_to(cx - wb * 0.5, yb - bh + 0.07 * hh, cx + wb * 0.5, yb - bh + 0.07 * hh, cx + wb * 1.005, yb - bh)
        ctx.line_to(cx + wb, yb)
        ctx.curve_to(cx + wb * 0.5, yb + 0.07 * hh, cx - wb * 0.5, yb + 0.07 * hh, cx - wb, yb)
        ctx.close_path(); ctx.set_source_rgb(*_rgb((32, 42, 92))); ctx.fill_preserve(); _outline(ctx, lw * 0.8)
    else:  # 근무복 모자(개리슨): 뒤에서 보면 위로 좁아지는 쐐기
        navy = _rgb((46, 56, 98))
        yb = top + 0.33 * hh
        w = rx * 0.98
        yt = top - 0.34 * hh
        tw = rx * 0.16
        ctx.save(); ctx.translate(cx, yb); ctx.rotate(-0.12); ctx.translate(-cx, -yb)
        ctx.move_to(cx - w, yb)
        ctx.curve_to(cx - w * 0.98, top, cx - tw * 2.2, yt + 0.05 * hh, cx - tw, yt)
        ctx.curve_to(cx - tw * 0.4, yt - 0.03 * hh, cx + tw * 0.4, yt - 0.03 * hh, cx + tw, yt)
        ctx.curve_to(cx + tw * 2.2, yt + 0.05 * hh, cx + w * 0.98, top, cx + w, yb)
        ctx.curve_to(cx + w * 0.5, yb + 0.06 * hh, cx - w * 0.5, yb + 0.06 * hh, cx - w, yb)
        ctx.close_path()
        ctx.set_source_rgb(*navy); ctx.fill_preserve()
        _shade(ctx, cx - w, cx + w, yt, yb, 0.3)
        _outline(ctx, lw)
        # 가운데 접힌 선
        ctx.move_to(cx, yt + 0.02 * hh)
        ctx.curve_to(cx + 0.02 * rx, top + 0.05 * hh, cx, top + 0.18 * hh, cx - 0.01 * rx, yb - 0.08 * hh)
        ctx.set_source_rgba(*OL, 0.5); ctx.set_line_width(1.4 * K); ctx.stroke()
        ctx.restore()
    surf.flush()
    return _to_np(surf, W, H)
