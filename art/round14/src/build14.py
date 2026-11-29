#!/usr/bin/env python3
"""14라운드 시트·GIF·최종 파일.

python3 art/round14/src/build14.py concepts   후보 7종: sheets/concepts_6.png, concepts_run_36px.png, gif/concept_<id>_36px_x3.gif, gif/concepts_all_36px_x3.gif
python3 art/round14/src/build14.py finals     최종 2종: frames/, final_<id>.png, model_sheet_<id>.png, expressions_<id>.png, pixel_vs_vector.png, gif
python3 art/round14/src/build14.py colorways  최종 2종 색 9종: colorways/<id>/<색id>/, sheets/colorways.png
python3 art/round14/src/build14.py all
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from core14 import render, on_black, fit, to36, x3, sil36, frame_diff  # noqa
from chars14 import CONCEPTS  # noqa

ROOT = os.path.dirname(HERE)
SHEETS, GIFS, FRAMES, CW = (os.path.join(ROOT, d) for d in ("sheets", "gif", "frames", "colorways"))
for d in (SHEETS, GIFS, FRAMES, CW):
    os.makedirs(d, exist_ok=True)
COLORS = json.load(open(os.path.join(HERE, "colors.json")))
WHITE, WFAR = (0xF4, 0xF1, 0xEC), (0xB8, 0xB4, 0xAE)
BG, PANEL, TXT, DIM, ACC = (18, 18, 20), (0, 0, 0), (232, 230, 226), (150, 148, 144), (255, 159, 10)
RUN = ["run_1", "run_2", "run_3", "run_4"]
ALL = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]

# 스스로 매긴 점수(움직임 읽힘, 귀여움, 기존 캐릭터와 다름). 근거는 의견서.
SCORES = {
    "puff": (4, 3, 3), "tofu": (4, 4, 4), "wheel": (3, 3.5, 3), "ember": (4, 3, 3),
    "inchy": (3, 2, 4), "kkori": (5, 3, 1.5), "konpe": (3, 3.5, 3),
}


def font(sz, bold=False):
    f = "/usr/share/fonts/truetype/nanum/" + ("NanumGothicBold.ttf" if bold else "NanumGothic.ttf")
    return ImageFont.truetype(f, sz)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cpair(c):
    col = hexrgb(c["hex"])
    return col, (hexrgb(c["far"]) if c.get("far") else tuple(int(v * 0.70) for v in col))


def metrics(P, mode="pixel"):
    S = {k: sil36(render(P[k], WHITE, WFAR, mode)) for k in P}
    run = [S[k] for k in RUN]
    adj = [frame_diff(run[i], run[(i + 1) % 4]) for i in range(4)]
    tops = [int(np.where(r.any(1))[0][0]) for r in run]
    return dict(adj=adj, r13=frame_diff(run[0], run[2]), r24=frame_diff(run[1], run[3]),
                bob=max(tops) - min(tops), rest=frame_diff(S["rest_1"], S["rest_2"]),
                still=frame_diff(S["still"], run[0]))


def tile36(im108, mode):
    """36px 실제 크기: 점 그림은 격자 그대로, 벡터는 108 을 칸 평균."""
    return to36(im108)


def save_gif(frames, path, durs):
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=64) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=durs, loop=0, disposal=1, optimize=False)


# ------------------------------------------------------------------ 후보 단계
def concepts():
    cs = CONCEPTS
    data = []
    for c in cs:
        P, s = fit(c["fn"]())
        data.append((c, P, s, metrics(P)))

    # 1) 콘셉트 시트
    cwid, chei = 1400, 240
    W, H = 40 + cwid, 120 + chei * len(cs)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 18), "14라운드 후보 7종: 움직임이 먼저 보이는 캐릭터", fill=TXT, font=font(30, True))
    d.text((20, 62), "왼쪽: 정지(108px 를 2배) · 가운데: 36px 실제 크기 정지·달리기 4장 · 오른쪽: 달리기 4장(108px, 아일랜드 실제 픽셀). 몸 흰색 #F4F1EC, 먼 다리 #B8B4AE. 격자 1칸 = 1pt.",
           fill=DIM, font=font(17))
    for r, (c, P, s, m) in enumerate(data):
        y = 110 + r * chei
        d.rectangle([20, y, 20 + cwid, y + chei - 12], fill=(28, 28, 31))
        st = on_black(render(P["still"], WHITE, WFAR, "vector")).resize((216, 216), Image.LANCZOS)
        im.paste(st, (30, y + 4))
        im.paste(to36(render(P["still"], WHITE, WFAR, "pixel")), (260, y + 10))
        for k, key in enumerate(RUN):
            im.paste(to36(render(P[key], WHITE, WFAR, "pixel")), (260 + k * 42, y + 60))
        d.text((260, y + 108), "36px 실제 크기", fill=DIM, font=font(13))
        d.text((260, y + 126), "(점 그림)", fill=DIM, font=font(13))
        for k, key in enumerate(RUN):
            im.paste(on_black(render(P[key], WHITE, WFAR, "vector")), (cwid - 222 + (k % 2) * 112, y + 2 + (k // 2) * 112))
        tx = 440
        d.text((tx, y + 10), f'{r + 1}. {c["name"]}  ({c["id"]})', fill=TXT, font=font(24, True))
        d.text((tx, y + 48), c["one"], fill=TXT, font=font(18))
        d.text((tx, y + 82), "성격  " + c["traits"], fill=DIM, font=font(16))
        d.text((tx, y + 108), "형태  " + c["shape"], fill=DIM, font=font(16))
        d.text((tx, y + 134), "움직임  " + c["move"], fill=DIM, font=font(16))
        sc = SCORES[c["id"]]
        d.text((tx, y + 172), f"점수  움직임 {sc[0]} · 귀여움 {sc[1]} · 다름 {sc[2]}   "
               f"(인접 장 차이 평균 {np.mean(m['adj']) * 100:.0f}% · 1↔3장 {m['r13'] * 100:.0f}% · 위아래 {m['bob']}칸)",
               fill=ACC if c["id"] in ("tofu", "puff") else DIM, font=font(16, True))
    im.save(os.path.join(SHEETS, "concepts_6.png"))

    # 2) 36px 달리기 비교 시트
    rowh = 150
    W, H = 1240, 120 + rowh * len(cs)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 16), "36px 실제 크기 달리기 비교 (위: 36px 그대로, 아래: 같은 것 3배)", fill=TXT, font=font(26, True))
    d.text((20, 54), "정지 · run_1 · run_2 · run_3 · run_4. 인접 장 차이 = 36px 실루엣에서 바뀐 칸 ÷ 두 장 합친 칸. 1↔3장 차이가 작으면 4장이 2장처럼 보인다.",
           fill=DIM, font=font(16))
    for r, (c, P, s, m) in enumerate(data):
        y = 96 + r * rowh
        d.text((20, y + 6), f'{c["name"]}', fill=TXT, font=font(22, True))
        d.text((20, y + 36), c["id"], fill=DIM, font=font(15))
        for k, key in enumerate(["still"] + RUN):
            t = to36(render(P[key], WHITE, WFAR, "pixel"))
            im.paste(t, (140 + k * 44, y + 8))
            im.paste(x3(t), (140 + 5 * 44 + 20 + k * 114, y + 8))
        tx = 140 + 5 * 44 + 20 + 5 * 114 + 10
        d.text((tx, y + 8), "인접 " + " · ".join(f"{a * 100:.0f}" for a in m["adj"]) + "%", fill=TXT, font=font(15))
        d.text((tx, y + 32), f"1↔3장 {m['r13'] * 100:.0f}% · 2↔4장 {m['r24'] * 100:.0f}%", fill=TXT, font=font(15))
        d.text((tx, y + 56), f"머리 위아래 {m['bob']}칸 · 배율 {s:.2f}", fill=TXT, font=font(15))
        sc = SCORES[c["id"]]
        d.text((tx, y + 84), f"움직임 {sc[0]} · 귀여움 {sc[1]} · 다름 {sc[2]}", fill=ACC, font=font(15, True))
    im.save(os.path.join(SHEETS, "concepts_run_36px.png"))

    # 3) 후보별 GIF: 36px 3배, 한 바퀴 0.5초(8fps)
    for c, P, s, m in data:
        fr = []
        for key in RUN:
            t = x3(to36(render(P[key], WHITE, WFAR, "pixel")))
            f = Image.new("RGB", (132, 150), BG)
            f.paste(t, (12, 12))
            ImageDraw.Draw(f).text((12, 126), f'{c["name"]} 0.5초', fill=DIM, font=font(13))
            fr.append(f)
        save_gif(fr, os.path.join(GIFS, f"concept_{c['id']}_36px_x3.gif"), [120, 130, 120, 130])

    # 4) 한 장 비교 GIF: 후보마다 보통(장당 0.25초)·빠름(0.125초)
    cell_w, cell_h = 260, 170
    cols = 4
    rows = (len(data) + cols - 1) // cols
    frames = []
    for t in range(8):
        f = Image.new("RGB", (cols * cell_w + 20, rows * cell_h + 50), BG)
        dd = ImageDraw.Draw(f)
        dd.text((14, 10), "36px 3배 · 왼쪽 보통(한 바퀴 1초) · 오른쪽 빠름(한 바퀴 0.5초)", fill=TXT, font=font(16, True))
        for n, (c, P, s, m) in enumerate(data):
            cx, cy = 10 + (n % cols) * cell_w, 40 + (n // cols) * cell_h
            for j, key in enumerate([RUN[(t // 2) % 4], RUN[t % 4]]):
                f.paste(x3(to36(render(P[key], WHITE, WFAR, "pixel"))), (cx + j * 120, cy))
            dd.text((cx, cy + 114), f'{n + 1}. {c["name"]} ({c["id"]})', fill=TXT, font=font(15, True))
        frames.append(f)
    save_gif(frames, os.path.join(GIFS, "concepts_all_36px_x3.gif"), [120, 130] * 4)
    for c, P, s, m in data:
        print(c["id"], f"s={s:.2f}", {k: (round(v * 100) if not isinstance(v, list) and k != 'bob' else v) for k, v in m.items() if k != 'adj'},
              [round(a * 100) for a in m["adj"]])


if __name__ == "__main__":
    st = sys.argv[1] if len(sys.argv) > 1 else "all"
    if st in ("concepts", "all"):
        concepts()
    if st in ("finals", "all"):
        import finals14
        finals14.finals()
    if st in ("colorways", "all"):
        import finals14
        finals14.colorways()
