"""빠른 확인용: 키 포즈 8장 + 정지·쉼을 240px·36px 로 한 장에. python3 preview.py OUT.png [color]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from rabbit10 import P, build, shift, bbox, layers, reduce_layers, colorize
from gait import KEYS, OTHER, pose_for

def fit_for(figs, top=16, bot=92, left=4, right=104):
    b = [bbox(f) for f in figs]
    x0 = min(v[0] for v in b); y0 = min(v[1] for v in b); x1 = max(v[2] for v in b); y1 = max(v[3] for v in b)
    s = min((bot - top) / (y1 - y0), (right - left) / (x1 - x0))
    return s, 54 - (x0 + x1) / 2 * s, bot - y1 * s

if __name__ == "__main__":
    p = P()
    col = tuple(int(sys.argv[2][i:i+2], 16) for i in (0, 2, 4)) if len(sys.argv) > 2 else (226, 162, 108)
    names = list(KEYS) + ["still", "rest_1"]
    figs = [build(p, pose_for(n)) for n in names]
    fit = fit_for(figs)
    W = len(names) * 250 + 20
    b = Image.new("RGB", (W, 330), (0, 0, 0)); d = ImageDraw.Draw(b)
    for i, (n, f) in enumerate(zip(names, figs)):
        L = layers(shift(f, *fit))
        im240 = colorize(reduce_layers(L, 240), col); im36 = colorize(reduce_layers(L, 36), col)
        b.paste(im240, (10 + i * 250, 10), im240)
        b.paste(im36, (10 + i * 250, 270), im36)
        b.paste(im36.resize((108, 108), Image.NEAREST), (60 + i * 250, 215), im36.resize((108, 108), Image.NEAREST))
        d.text((10 + i * 250, 250), n, fill=(200, 200, 200))
    b.save(sys.argv[1]); print("scale", fit[0])
