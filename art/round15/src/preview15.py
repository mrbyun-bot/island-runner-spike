#!/usr/bin/env python3
"""작업용 미리보기: python3 preview15.py horse [out.png]  (108 검정·밝은 배경 ×3, 36px ×3)."""
import sys, os
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import core15 as C
import animals15 as A

ORDER = ["still", "run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2"]


def main(name, out, lw=2.5, body="#F4F1EC"):
    P = A.build(name, A.TABLES[name])
    F, s = C.fit(P, lw)
    pal = C.palette(C.hexrgb(body))
    W = 108 * 3
    sheet = Image.new("RGB", (W * len(ORDER), W * 3), (60, 60, 60))
    for i, k in enumerate(ORDER):
        im = C.render(F[k], pal, 108, lw)
        sheet.paste(C.x3(C.on_black(im)), (i * W, 0))
        lb = Image.new("RGBA", im.size, (225, 225, 220, 255))
        sheet.paste(C.x3(Image.alpha_composite(lb, im).convert("RGB")), (i * W, W))
        sheet.paste(C.x3(C.x3(C.to36(im))), (i * W, 2 * W))
        print(k, "칸밖", C.outside_px(im))
    sheet.save(out)
    print("scale", round(s, 2))


if __name__ == "__main__":
    name = sys.argv[1]
    main(name, sys.argv[2] if len(sys.argv) > 2 else f"/tmp/claude-1001/-home-mrbyun11-remote/ace10244-59c5-53b2-84f1-6d84d107abdc/scratchpad/pv_{name}.png",
         float(sys.argv[3]) if len(sys.argv) > 3 else 2.5, sys.argv[4] if len(sys.argv) > 4 else "#F4F1EC")
