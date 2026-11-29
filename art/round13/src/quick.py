"""빠른 확인 도구: quick.py out.png '<json 덮어쓰기>' [자세들]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from rabbit13 import build, shift, bbox, layers, reduce_layers, colorize
import design13 as D

def fit_for(figs, top=16, bot=92, left=4, right=104):
    b = [bbox(f) for f in figs]
    x0 = min(v[0] for v in b); y0 = min(v[1] for v in b); x1 = max(v[2] for v in b); y1 = max(v[3] for v in b)
    s = min((bot - top) / (y1 - y0), (right - left) / (x1 - x0))
    return s, 54 - (x0 + x1) / 2 * s, bot - y1 * s

def sheet(out, p, names, cfg=None, poses=None):
    poses = poses or D.POSES
    figs = [build(p, poses[n]) for n in names]
    f = fit_for(figs)
    col, far = (0xF4, 0xF1, 0xEC), (0xB8, 0xB4, 0xAE)
    W = len(names) * 250 + 20
    b = Image.new("RGB", (W, 440), (0, 0, 0)); d = ImageDraw.Draw(b)
    for i, fig in enumerate(figs):
        L = layers(shift(fig, *f), cfg or {})
        im240 = colorize(reduce_layers(L, 240), col, far); im36 = colorize(reduce_layers(L, 36), col, far)
        x = 10 + i * 250
        t = Image.new("RGBA", (240, 240), (0, 0, 0, 255)); t.alpha_composite(im240); b.paste(t.convert("RGB"), (x, 10))
        for yy in (15, 93):
            d.line([x, 10 + yy * 240 // 108, x + 239, 10 + yy * 240 // 108], fill=(60, 60, 60))
        t = Image.new("RGBA", (36, 36), (0, 0, 0, 255)); t.alpha_composite(im36); t = t.convert("RGB")
        b.paste(t.resize((108, 108), Image.NEAREST), (x, 270)); b.paste(t, (x + 130, 306))
    d.text((10, 400), f"scale {f[0]:.3f} head36={2*p['hr']*f[0]/3:.2f}px eye36={p.get('eyePx',0)} ratio={p.get('eyePx',0)/(2*p['hr']*f[0]/3):.2f}", fill=(200, 200, 200))
    b.save(out)
    return f

if __name__ == "__main__":
    p = dict(D.CHAR)
    if len(sys.argv) > 2 and sys.argv[2]:
        p.update(json.loads(sys.argv[2]))
    names = sys.argv[3].split(",") if len(sys.argv) > 3 else D.ALL_FINAL
    f = sheet(sys.argv[1], p, names)
    print(round(f[0], 3), "head36", round(2 * p["hr"] * f[0] / 3, 2))
