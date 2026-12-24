"""예복 예모 깃털이 프레임 위로 잘리던 문제: 시트 위쪽에 여백(PAD)을 붙이고 예모를 같은 자리에 다시 그려요.
python3 fix_shako.py REPO PAD"""
import sys, numpy as np
from PIL import Image
REPOD, PAD = sys.argv[1], int(sys.argv[2])
src = open('/home/claude/outfits/make_outfits.py').read(); src = src[:src.index('def run():')]
sys.argv = ['x', '/tmp/kafa2x', '/tmp/kafa2', '/tmp/o', '/tmp/kafa4', '/tmp/kafa5', '2']
exec(src)
for an in ['attention', 'parade_rest', 'salute']:
    base = rgba(f'/tmp/kafa2x/{an}.png'); n = base.shape[1] // FW
    fws = []
    for i in range(n):
        fr = base[:, i * FW:(i + 1) * FW]; fws.append(landmarks(fr, classify(fr), '')['fw'])
    fwm = float(np.median(fws))
    sh = np.array(Image.open(f'{REPOD}/ceremonial_{an}.webp').convert('RGBA')).astype(np.float32)
    out = np.zeros((FH + PAD, sh.shape[1], 4), np.float32)
    out[PAD:] = sh
    for i in range(n):
        fr = base[:, i * FW:(i + 1) * FW]
        m = landmarks(fr, classify(fr), '')
        fx0, fy0, fx1, fy1 = m['face']; fw, fh = m['fw'], m['fh']
        if an == 'salute' and fw < 0.95 * fwm: fx0 = fx1 - fwm; fw = fwm
        cx = (fx0 + fx1) / 2
        w = fw * 0.98; hh = w * hat.shape[0] / hat.shape[1]
        y = fy0 + 0.2 * fh - hh
        canvas = np.zeros((FH + PAD, FW, 4), np.float32)
        canvas[...] = out[:, i * FW:(i + 1) * FW]
        globals_FH = FH
        # place() 는 FH 높이 기준이라, 여백 포함 캔버스에서 직접 붙여요
        hw, hhh = int(round(w)), int(round(hh))
        im = np.array(Image.fromarray(hat.astype(np.uint8)).resize((hw, hhh), Image.LANCZOS)).astype(np.float32)
        x0, y0 = int(round(cx - w / 2)), int(round(y)) + PAD
        ys0, xs0 = max(0, -y0), max(0, -x0)
        ys1, xs1 = min(hhh, FH + PAD - y0), min(hw, FW - x0)
        tgt = canvas[y0 + ys0:y0 + ys1, x0 + xs0:x0 + xs1]
        s_ = im[ys0:ys1, xs0:xs1]; a = s_[..., 3:4] / 255
        tgt[..., :3] = s_[..., :3] * a + tgt[..., :3] * (1 - a); tgt[..., 3] = np.maximum(tgt[..., 3], s_[..., 3])
        out[:, i * FW:(i + 1) * FW] = canvas
        print(an, i, 'hat top', y0, 'cut' if y0 < 0 else 'ok')
    Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(f'{REPOD}/ceremonial_{an}.webp', quality=95, method=6)
