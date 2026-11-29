#!/usr/bin/env python3
"""다듬기 단계 변형 비교: sheets/variants_<id>.png
칸마다: 정지·run_1·run_2 (108px 벡터) / 같은 셋 36px 실제 크기 / 36px 3배(점 그림)."""
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from core14 import render, on_black, fit, to36, x3
from chars14 import puff, tofu
from build14 import font, SHEETS, BG, TXT, DIM, WHITE, WFAR

VARS = {
    "puff": [
        ("P1 처음(털 볼록 셋+잎 가닥)", dict()),
        ("P2 볼록 없음+앞머리 두 가닥", dict(fur="none", tuft="curl")),
        ("P3 엉덩이 털 넷, 가닥 없음", dict(fur="back", tuft="none")),
        ("P4 엉덩이 털 넷+앞머리", dict(fur="back", tuft="curl")),
        ("P5 정수리 털 둘, 다리 굵게", dict(fur="top2", tuft="none", legr=0.95, bump=1.2)),
        ("P6 P4+다리 짧고 굵게+눈 낮게", dict(fur="back", tuft="curl", legr=1.0, leg=3.5, ey=1.2)),
    ],
    "puff2": [
        ("Q1 지금(앞 위 볼록 둘)", dict(fur="top2", tuft="none", legr=0.95, bump=1.2, ey=0.9)),
        ("Q2 정수리 뒤 볼록 하나", dict(fur="crown1", tuft="none", legr=0.95, bump=1.6, ey=0.9)),
        ("Q3 정수리 뒤 볼록 둘", dict(fur="crown2", tuft="none", legr=0.95, bump=1.2, ey=0.9)),
        ("Q4 볼록 없음", dict(fur="none", tuft="none", legr=0.95, ey=0.9)),
        ("Q5 뒤통수 볼록 하나(꼬리깃)", dict(fur="tail", tuft="none", legr=0.95, bump=1.7, ey=0.9)),
        ("Q6 Q2 + 눈 더 낮게", dict(fur="crown1", tuft="none", legr=0.95, bump=1.6, ey=1.5)),
    ],
    "tofu": [
        ("T1 처음(가로 1.19배)", dict()),
        ("T2 정사각", dict(A=6.4, B=6.4)),
        ("T3 납작·다리 길게", dict(A=7.4, B=5.4, leg=3.1)),
        ("T4 모서리 더 둥글게·다리 길게", dict(n=2.8, leg=3.2)),
        ("T5 눈 낮고 뒤로", dict(ey=1.3, ex=-0.6)),
        ("T6 더 각지게·다리 짧고 굵게", dict(A=6.8, B=6.0, n=4.6, leg=2.4, legr=1.3)),
    ],
}


def sheet(cid):
    fn = {"puff": puff, "puff2": puff, "tofu": tofu}[cid]
    vs = VARS[cid]
    cw, ch = 390, 380
    W, H = 20 + cw * 3, 70 + ch * 2
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((16, 14), f"{cid} 변형 비교: 위 108px(아일랜드 실제 픽셀) · 가운데 36px 실제 크기 · 아래 36px 3배", fill=TXT, font=font(20, True))
    for n, (lab, v) in enumerate(vs):
        P, s = fit(fn(v))
        x0, y0 = 12 + (n % 3) * cw, 56 + (n // 3) * ch
        d.text((x0, y0), lab + f"  (배율 {s:.2f})", fill=TXT, font=font(15, True))
        for k, key in enumerate(["still", "run_1", "run_2"]):
            v108 = render(P[key], WHITE, WFAR, "vector")
            im.paste(on_black(v108), (x0 + k * 124, y0 + 26))
            im.paste(to36(v108), (x0 + k * 124 + 36, y0 + 142))
            im.paste(x3(to36(render(P[key], WHITE, WFAR, "pixel"))), (x0 + k * 124, y0 + 188))
    im.save(os.path.join(SHEETS, f"variants_{cid}.png"))


if __name__ == "__main__":
    for c in sys.argv[1:] or ["puff", "tofu"]:
        sheet(c)
