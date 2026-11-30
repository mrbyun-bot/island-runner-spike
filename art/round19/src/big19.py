"""작업용: python3 big18.py still,run_2  → 5종 _L 240px(기본색) 한 장."""
import sys, os
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import core19 as C, animals19 as A, build19 as B
keys = sys.argv[1].split(",")
ids = sys.argv[2].split(",") if len(sys.argv) > 2 else ["horse", "cheetah", "pig", "deer", "runner"]
DEF = {"horse": "white", "cheetah": "caramel", "pig": "rose", "deer": "white", "runner": "white"}
cols = {c["id"]: c for c in B.COLORS}
out = Image.new("RGB", (240 * len(keys), 240 * len(ids)), (0, 0, 0))
for r, i in enumerate(ids):
    if i not in A.FUNCS:
        continue
    F, s = C.fit(A.build(i), B.LW)
    pal = B.pal_for(cols[DEF[i]])
    for j, k in enumerate(keys):
        out.paste(C.on_black(C.render(F[k], pal, 240, B.LW)), (240 * j, 240 * r))
out.save("/tmp/claude-1001/-home-mrbyun11-remote/ace10244-59c5-53b2-84f1-6d84d107abdc/scratchpad/big17.png")
