"""빠른 확인: python3 preview.py out.png [변형키] → 7장 240px + 36px×3 + 36px (흰 몸)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from rabbit12 import build, shift, bbox, layers, reduce_layers, colorize
from gait12 import pose_for, ALL_FINAL
import variants12 as variants

def fit_for(figs, top=16, bot=92, left=4, right=104):
    b = [bbox(f) for f in figs]
    x0 = min(v[0] for v in b); y0 = min(v[1] for v in b); x1 = max(v[2] for v in b); y1 = max(v[3] for v in b)
    s = min((bot - top) / (y1 - y0), (right - left) / (x1 - x0))
    return s, 54 - (x0 + x1) / 2 * s, bot - y1 * s

key = sys.argv[2] if len(sys.argv) > 2 else variants.PICK
p, cfg = variants.get(key)
figs = [build(p, pose_for(n)) for n in ALL_FINAL]
f = fit_for(figs)
col, far = (0xF4, 0xF1, 0xEC), (0xB8, 0xB4, 0xAE)
W = 7 * 250 + 20
b = Image.new("RGB", (W, 440), (0, 0, 0)); d = ImageDraw.Draw(b)
for i, fig in enumerate(figs):
    L = layers(shift(fig, *f), cfg)
    im240 = colorize(reduce_layers(L, 240), col, far); im36 = colorize(reduce_layers(L, 36), col, far)
    x = 10 + i * 250
    t = Image.new("RGBA", (240, 240), (0, 0, 0, 255)); t.alpha_composite(im240); b.paste(t.convert("RGB"), (x, 10))
    d.line([x, 10 + 15 * 240 // 108, x + 239, 10 + 15 * 240 // 108], fill=(60, 60, 60)); d.line([x, 10 + 93 * 240 // 108, x + 239, 10 + 93 * 240 // 108], fill=(60, 60, 60))
    t = Image.new("RGBA", (36, 36), (0, 0, 0, 255)); t.alpha_composite(im36); t = t.convert("RGB")
    b.paste(t.resize((108, 108), Image.NEAREST), (x, 270)); b.paste(t, (x + 130, 306))
d.text((10, 400), f"{key} scale {f[0]:.3f}", fill=(200, 200, 200))
b.save(sys.argv[1])
print(key, round(f[0], 3))
