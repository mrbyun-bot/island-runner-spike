#!/usr/bin/env python3
"""작업용 미리보기: python3 preview16.py horse [색hex]
위: 108 검정, 가운데: 108 밝은 배경, 아래: 36px 3배. 수치(인접 차이·칸 밖·배율) 출력."""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import core19 as C
import animals19 as A
import build19 as B

OUT = "/tmp/claude-1001/-home-mrbyun11-remote/ace10244-59c5-53b2-84f1-6d84d107abdc/scratchpad"


def main(name, body="#F4F1EC"):
    F, s = C.fit(A.build(name), B.LW)
    far = B.WFAR if body.upper() == "#F4F1EC" else None
    pal = C.palette(C.hexrgb(body), far)
    fr = {k: C.render(F[k], pal, 108, B.LW) for k in B.KEYS}
    W = 108 * 2
    sheet = Image.new("RGB", (W * 7, W * 3), (60, 60, 60))
    for i, k in enumerate(B.KEYS):
        im = fr[k]
        sheet.paste(C.on_black(im).resize((W, W), Image.NEAREST), (i * W, 0))
        lb = Image.new("RGBA", im.size, (225, 225, 220, 255))
        sheet.paste(Image.alpha_composite(lb, im).convert("RGB").resize((W, W), Image.NEAREST), (i * W, W))
        sheet.paste(C.to36(im).resize((W, W), Image.NEAREST), (i * W, 2 * W))
    sheet.save(f"{OUT}/pv_{name}.png")
    m = B.metrics(name, fr)
    print(name, "배율", round(s, 2), "인접", [round(a * 100) for a in m["adj"]], "1-3", round(m["r13"] * 100),
          "쉼", round(m["rest"] * 100), "머리", m["bob"], "칸밖", sum(m["out"].values()),
          "다리", [m["legs"][k] for k in B.RUN], "면적", [m["area"][k] for k in B.KEYS])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "#F4F1EC")
