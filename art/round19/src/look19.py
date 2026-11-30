"""작업용(19라운드): 남녀 하늘 조합, 7장 _L 240 + 36px 3배."""
import sys, os
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import core19 as C, animals19 as A, build19 as B, outfits19 as O
cid = sys.argv[1] if len(sys.argv) > 1 else "sky"
bg = sys.argv[2] if len(sys.argv) > 2 else "black"
out = Image.new("RGB", (7 * 160, 4 * 160), (0, 0, 0))
for r, sx in enumerate(("m", "f")):
    F, s = C.fit(A.build("runner_" + sx), B.LW)
    for c, k in enumerate(B.KEYS):
        L = C.render(F[k], O.pal(cid), 240, B.LW, outline=O.OUTLINE)
        base = Image.new("RGBA", L.size, (0, 0, 0, 255) if bg == "black" else (225, 225, 220, 255))
        out.paste(Image.alpha_composite(base, L).convert("RGB").resize((160, 160), Image.LANCZOS), (c * 160, r * 320))
        out.paste(C.x3(C.to36(C.render(F[k], O.pal(cid), 108, B.LW, outline=O.OUTLINE))).resize((160, 160), Image.NEAREST), (c * 160, r * 320 + 160))
    print(sx, "배율", round(s, 2))
out.save("/tmp/claude-1001/-home-mrbyun11-remote/ace10244-59c5-53b2-84f1-6d84d107abdc/scratchpad/look19.png")
