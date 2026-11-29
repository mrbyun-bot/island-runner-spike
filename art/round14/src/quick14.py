#!/usr/bin/env python3
"""빠른 확인: 후보마다 한 줄(정지, 달리기 4, 쉼 2). 위: 점 그림 36칸 x4, 아래: 벡터 108."""
import sys, os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from core14 import render, on_black, fit
from chars14 import CONCEPTS

WHITE = (0xF4, 0xF1, 0xEC)
FAR = (0xB8, 0xB4, 0xAE)
KEYS = ["still", "run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2"]


def main(out, ids=None):
    cs = [c for c in CONCEPTS if not ids or c["id"] in ids]
    cw = 148
    W, H = 20 + cw * len(KEYS), len(cs) * 270 + 10
    sheet = Image.new("RGB", (W, H), (40, 40, 44))
    d = ImageDraw.Draw(sheet)
    for r, c in enumerate(cs):
        poses, s = fit(c["fn"]())
        d.text((10, r * 270 + 2), f'{c["id"]} s={s:.2f}', fill=(255, 200, 0))
        for k, key in enumerate(KEYS):
            px = on_black(render(poses[key], WHITE, FAR, "pixel")).resize((144, 144), Image.NEAREST)
            vc = on_black(render(poses[key], WHITE, FAR, "vector"))
            x = 10 + k * cw
            sheet.paste(px, (x, r * 270 + 14))
            sheet.paste(vc, (x + 18, r * 270 + 160))
            # 보이는 칸 표시선
            d.line([(x, r * 270 + 14 + 20), (x + 143, r * 270 + 14 + 20)], fill=(90, 30, 30))
            d.line([(x, r * 270 + 14 + 124), (x + 143, r * 270 + 14 + 124)], fill=(90, 30, 30))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or None)
