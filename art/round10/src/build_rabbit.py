#!/usr/bin/env python3
"""10라운드 토끼: 색·비율 재시안 + 실제 질주 순서.

python3 art/round10/src/build_rabbit.py explore      비율 변형 6종(run_1·rest_1) → sheets/explore_variants.png
python3 art/round10/src/build_rabbit.py colors       고른 변형을 colors.json 색 전부로 → sheets/colors.png
python3 art/round10/src/build_rabbit.py keyposes     질주 키 포즈 8장(단계 이름) → sheets/runcycle_keyposes.png
python3 art/round10/src/build_rabbit.py final        기본색 최종 7장+_L, 틴트 원판, GIF, 시트, frame_diff.md, 전/후
python3 art/round10/src/build_rabbit.py colorways    colors.json 색마다 7장+_L → colorways/<id>/
python3 art/round10/src/build_rabbit.py all          위 전부
python3 art/round10/src/build_rabbit.py all --color E2A26C --out /tmp/x   지정 색 하나로 7장+_L 만 (--out 에 저장)

색 규칙: 몸색 하나만 바뀐다. 먼 다리 = 몸색 × 0.66, 눈 #1D1821·흰 점은 고정.
아일랜드에서 보이는 곳은 y 15~93(108 기준). 7장 합친 테두리를 y 16~92 에 맞춘다.
"""
import os, sys, json, math, shutil, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rabbit10 import P, build, shift, bbox, layers, reduce_layers, colorize, tint_template, eyes_overlay, EYE, SHADE  # noqa
from gait import KEYS, KEYNAMES, LOOP, OTHER, ALL_FINAL, pose_for  # noqa

ROOT = os.path.dirname(HERE)
R9 = os.path.join(os.path.dirname(ROOT), "round9", "frames")
SHEETS, FRAMES, GIFS, CW, TINT = (os.path.join(ROOT, d) for d in ("sheets", "frames", "gif", "colorways", "tint"))
BG = (0, 0, 0)
COLORS = json.load(open(os.path.join(HERE, "colors.json")))
DEFAULT = next(c for c in COLORS if c.get("default"))

# ------------------------------------------------------------------ 비율 변형 6종
VARIANTS = [
    ("A", "작은 몸통·긴 뒷발·틈, 큰 눈 하나", P()),
    ("B", "A 에서 틈 없앰(대조)", P(gap=0.0)),
    ("C", "긴 귀, 덜 젖힘", P(eL=24.0, eW=6.6, eA=-14.0, eSp=18.0)),
    ("D", "짧고 넓은 귀, 많이 젖힘", P(eL=15.5, eW=8.4, eA=-40.0, eSp=-30.0)),
    ("E", "눈 두 개(3/4 얼굴)", P(eyes=2, eyeR=5.8, eyeRy=6.4, eyeFwd=0.10)),
    ("F", "머리 작게, 뒷발 더 길게", P(hr=10.5, footL=14.5, thighL=5.5, eyeR=6.2, eyeRy=6.8, hy=-10.0)),
]
PICK = "D"


def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(sz, bold=False):
    f = "/usr/share/fonts/truetype/nanum/" + ("NanumGothicBold.ttf" if bold else "NanumGothic.ttf")
    return ImageFont.truetype(f, sz) if os.path.exists(f) else ImageFont.load_default()


def lum(c):
    c = [x / 255 for x in c]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def fit_for(figs, top=16, bot=92, left=4, right=104):
    b = [bbox(f) for f in figs]
    x0 = min(v[0] for v in b); y0 = min(v[1] for v in b); x1 = max(v[2] for v in b); y1 = max(v[3] for v in b)
    s = min((bot - top) / (y1 - y0), (right - left) / (x1 - x0))
    return s, 54 - (x0 + x1) / 2 * s, bot - y1 * s


_cache = {}


def red(p, name, fit, size):
    """줄인 층(색 없음). 같은 변형·자세는 한 번만 그린다."""
    key = (id(p), name, size)
    if key not in _cache:
        L = layers(shift(build(p, pose_for(name)), *fit))
        for s in (36, 108, 240):
            _cache[(id(p), name, s)] = reduce_layers(L, s)
    return _cache[key]


def vfit(p, names=ALL_FINAL):
    return fit_for([build(p, pose_for(n)) for n in names])


def tile(im, size=None):
    t = Image.new("RGBA", im.size, BG + (255,)); t.alpha_composite(im.convert("RGBA")); t = t.convert("RGB")
    return t if size is None else t.resize((size, size), Image.NEAREST)


def band(dr, x, y, s):
    c = (55, 55, 55)
    dr.line([x, y + round(15 / 108 * s), x + s - 1, y + round(15 / 108 * s)], fill=c)
    dr.line([x, y + round(93 / 108 * s), x + s - 1, y + round(93 / 108 * s)], fill=c)


def eye_px(p, fit):
    return 2 * p["eyeR"] * fit[0] / 3   # 36px 에서 가까운 눈 지름(px)


def put_set(b, dr, x, y, R, col):
    """36 실제 · 36×3 · 108 를 가로로. 폭 290."""
    i36, i108 = colorize(R[36], col), colorize(R[108], col)
    b.paste(tile(i36), (x, y + 36)); band(dr, x, y + 36, 36)
    b.paste(tile(i36, 108), (x + 44, y)); band(dr, x + 44, y, 108)
    b.paste(tile(i108), (x + 160, y)); band(dr, x + 160, y, 108)


# ------------------------------------------------------------------ 변형 비교
SCORES = {  # 36px 기준 5점: 다리 분리 · 토끼로 읽힘 · 귀여움 · 눈 (렌더를 보고 매김)
    "A": "다리 3 · 토끼 4 · 귀여움 3 · 눈 4 = 14",
    "B": "다리 3 · 토끼 4 · 귀여움 3 · 눈 4 = 14  (A 와 거의 같음: 틈 효과가 작다)",
    "C": "다리 3 · 토끼 4 · 귀여움 2 · 눈 3 = 12  (귀가 길어 몸이 작아짐)",
    "D": "다리 3 · 토끼 4 · 귀여움 4 · 눈 5 = 16  고름",
    "E": "다리 3 · 토끼 3 · 귀여움 3 · 눈 2 = 11  (36px 에서 두 눈이 뭉침)",
    "F": "다리 4 · 토끼 4 · 귀여움 2 · 눈 3 = 13  (뒷발은 좋으나 머리가 작아 덜 귀여움)",
}


def explore():
    os.makedirs(SHEETS, exist_ok=True)
    col = hexrgb(DEFAULT["hex"])
    W, ch = 20 + 2 * 620, 230
    H = 170 + len(VARIANTS) * ch
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "10라운드 비율 변형 6종 (같은 색, 같은 포즈)", fill=(235, 235, 235), font=font(30, True))
    dr.text((20, 58), "왼쪽 run_1(앞발 착지) · 오른쪽 rest_1(쉼). 칸마다 36px 실제 · 36px 3배 · 108px. 회색 선 = 아일랜드 잘림(y15·93)",
            fill=(160, 160, 160), font=font(17))
    # 맨 위 36px 한 줄
    x = 20
    for k, _, p in VARIANTS:
        f = vfit(p)
        for n in ("run_1", "rest_1"):
            b.paste(tile(colorize(red(p, n, f, 36), col)), (x, 92)); band(dr, x, 92, 36); x += 40
        dr.text((x - 62, 132), k, fill=(140, 140, 140), font=font(13)); x += 16
    for i, (k, name, p) in enumerate(VARIANTS):
        y = 170 + i * ch
        f = vfit(p)
        sc = SCORES.get(k)
        dr.text((20, y), f"{k}. {name}", fill=(255, 159, 10) if k == PICK else (235, 235, 235), font=font(20, True))
        dr.text((20, y + 28), f"배율 {f[0]:.2f} · 36px 눈 지름 {eye_px(p, f):.1f}px" + (f" · {sc}" if sc else ""),
                fill=(150, 150, 150), font=font(15))
        put_set(b, dr, 20, y + 56, {s: red(p, "run_1", f, s) for s in (36, 108)}, col)
        put_set(b, dr, 330, y + 56, {s: red(p, "rest_1", f, s) for s in (36, 108)}, col)
        put_set(b, dr, 640, y + 56, {s: red(p, "run_4", f, s) for s in (36, 108)}, col)
        put_set(b, dr, 950, y + 56, {s: red(p, "run_2", f, s) for s in (36, 108)}, col)
    dr.text((640, 150), "참고: run_4(공중 뻗음) · run_2(몸 말림)", fill=(120, 120, 120), font=font(14))
    b.save(os.path.join(SHEETS, "explore_variants.png"), optimize=True)
    print("explore_variants.png")


def pickp():
    return next(p for k, _, p in VARIANTS if k == PICK)


def colors():
    p = pickp(); f = vfit(p)
    W = 20 + len(COLORS) * 300
    b = Image.new("RGB", (W, 520), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), f"몸색 후보 {len(COLORS)}종 (변형 {PICK}, 같은 포즈). 눈·흰 점은 모든 색에서 같음",
            fill=(235, 235, 235), font=font(28, True))
    dr.text((20, 56), "검정 대비 = 몸색 대 아일랜드 검정(기준 4.5:1 이상). 눈 대비 = 몸색 대 눈 #1D1821", fill=(150, 150, 150), font=font(16))
    for i, c in enumerate(COLORS):
        x = 20 + i * 300; col = hexrgb(c["hex"])
        dr.text((x, 92), f"{c['name']}" + (" (기본)" if c.get("default") else ""), fill=(255, 159, 10) if c.get("default") else (230, 230, 230), font=font(20, True))
        dr.text((x, 120), f"{c['hex']} · 검정 {contrast(col, BG):.1f}:1 · 눈 {contrast(col, EYE):.1f}:1", fill=(150, 150, 150), font=font(14))
        for j, n in enumerate(("run_1", "rest_1")):
            yy = 150 + j * 150
            i36 = colorize(red(p, n, f, 36), col); i108 = colorize(red(p, n, f, 108), col)
            b.paste(tile(i36), (x, yy + 36)); band(dr, x, yy + 36, 36)
            b.paste(tile(i108), (x + 50, yy)); band(dr, x + 50, yy, 108)
            b.paste(tile(i36, 108), (x + 165, yy)); band(dr, x + 165, yy, 108)
        # 36px 4장 한 줄
        for j in range(4):
            b.paste(tile(colorize(red(p, f"run_{j+1}", f, 36), col)), (x + j * 40, 460))
    b.save(os.path.join(SHEETS, "colors.png"), optimize=True)
    print("colors.png")


def keyposes():
    p = pickp()
    names = list(KEYS)
    f = fit_for([build(p, pose_for(n)) for n in names + ["still"]])
    W, H = 20 + len(names) * 260, 600
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    col = hexrgb(DEFAULT["hex"])
    dr.text((20, 16), "질주 키 포즈 8장: 집토끼 half-bound(앞발 먼저) 한 주기. 주황 = 4장 루프", fill=(235, 235, 235), font=font(28, True))
    dr.text((20, 56), "앞발 둘은 시차를 두고, 뒷발 둘은 거의 함께 닿는다. 몸은 6에서 가장 높고 3·4에서 가장 낮다(말림).",
            fill=(150, 150, 150), font=font(16))
    for i, k in enumerate(names):
        x = 20 + i * 260
        pick = k in LOOP
        dr.text((x, 92), KEYNAMES[k] + (f" → run_{LOOP.index(k)+1}" if pick else ""),
                fill=(255, 159, 10) if pick else (200, 200, 200), font=font(16, True))
        b.paste(tile(colorize(red(p, k, f, 240), col)), (x, 124)); band(dr, x, 124, 240)
        b.paste(tile(colorize(red(p, k, f, 36), col), 108), (x, 380)); band(dr, x, 380, 108)
        b.paste(tile(colorize(red(p, k, f, 36), col)), (x + 130, 416)); band(dr, x + 130, 416, 36)
    dr.text((20, 520), "윗줄 240px · 아래 36px 3배 · 36px 실제. 8장을 한 배율로 맞춰 최종 파일보다 조금 작을 수 있음", fill=(120, 120, 120), font=font(15))
    b.save(os.path.join(SHEETS, "runcycle_keyposes.png"), optimize=True)
    print("runcycle_keyposes.png")


def frame_diff(a, b):
    A = np.asarray(a.convert("RGBA")).astype(int); B = np.asarray(b.convert("RGBA")).astype(int)
    union = (A[..., 3] > 40) | (B[..., 3] > 40)
    ch = (np.abs(A - B).max(axis=2) > 48) & union
    return ch.sum() / max(1, union.sum())


def export_set(p, f, col, outdir, prefix="rabbit"):
    os.makedirs(outdir, exist_ok=True)
    for n in ALL_FINAL:
        colorize(red(p, n, f, 108), col).save(os.path.join(outdir, f"{prefix}_{n}@3x.png"), optimize=True)
        colorize(red(p, n, f, 240), col).save(os.path.join(outdir, f"{prefix}_{n}_L@3x.png"), optimize=True)


def dirsize(d):
    fs = [os.path.join(d, x) for x in os.listdir(d) if x.endswith(".png")]
    return len(fs), sum(os.path.getsize(x) for x in fs)


def final():
    for d in (SHEETS, FRAMES, GIFS, TINT):
        os.makedirs(d, exist_ok=True)
    p = pickp(); f = vfit(p); col = hexrgb(DEFAULT["hex"])
    export_set(p, f, col, FRAMES)
    # 런타임 틴트 원판: 흰 몸 + 회색(×0.66) 먼 다리 / 눈 층
    for n in ALL_FINAL:
        for s, suf in ((108, ""), (240, "_L")):
            tint_template(red(p, n, f, s)).save(os.path.join(TINT, f"rabbit_{n}{suf}_tint@3x.png"), optimize=True)
            eyes_overlay(red(p, n, f, s)).save(os.path.join(TINT, f"rabbit_{n}{suf}_eyes@3x.png"), optimize=True)
    get = lambda n, s=108: Image.open(os.path.join(FRAMES, f"rabbit_{n}{'_L' if s == 240 else ''}@3x.png")).convert("RGBA")

    # 틴트 재현 확인: 원판 × 몸색 + 눈 == colorize
    t = np.asarray(tint_template(red(p, "run_1", f, 108))).astype(float)
    e = np.asarray(eyes_overlay(red(p, "run_1", f, 108))).astype(float)
    rgb = t[..., :3] * np.array(col) / 255
    ea = e[..., 3:] / 255
    rgb = e[..., :3] * ea + rgb * (1 - ea)
    ref = np.asarray(get("run_1")).astype(float)
    m = ref[..., 3] > 200
    tint_err = np.abs(rgb[m] - ref[m][:, :3]).max()

    run = [get(f"run_{j}") for j in range(1, 5)]
    ds = [frame_diff(run[j], run[(j + 1) % 4]) for j in range(4)]
    drest = frame_diff(get("rest_1"), get("rest_2"))
    dstill = frame_diff(get("run_4"), get("still"))
    # 귀 끝 잘림: 7장 모두 알파가 y<15 또는 y>=93 에 있는지(108 기준)
    clip = {}
    for n in ALL_FINAL:
        a = np.asarray(get(n))[..., 3]
        clip[n] = int((a[:15] > 20).sum() + (a[93:] > 20).sum())
    # 몸 높이(공중에서 가장 높은지): 각 장 가장 낮은 불투명 행
    lows = {n: int(np.nonzero((np.asarray(get(n))[..., 3] > 60).any(axis=1))[0].max()) for n in ALL_FINAL}
    rows = ["# 10라운드 점검 수치 (108px 기준)", "",
            "인접 프레임 차이: 두 장 중 하나라도 불투명한 픽셀 중 채널 차 48 이상 바뀐 비율. 기준 18%.", "",
            "| 구간 | 차이 | 판정 |", "|---|---|---|"]
    for j in range(4):
        rows.append(f"| run_{j+1} → run_{(j+1)%4+1} | {ds[j]*100:.0f}% | {'통과' if ds[j] >= 0.18 else '미달'} |")
    rows.append(f"| rest_1 → rest_2 (숨쉬기, 일부러 작게) | {drest*100:.0f}% | 기준 없음 |")
    rows.append(f"| run_4 ↔ still (정지와 구분) | {dstill*100:.0f}% | {'구분됨' if dstill >= 0.3 else '비슷함'} |")
    rows += ["", f"배율 {f[0]:.3f}, 36px 에서 가까운 눈 지름 {eye_px(p, f):.1f}px (기준 5px)", "",
             "아일랜드 칸 밖(y<15, y≥93) 불투명 픽셀 수(0 이면 안 잘림): " + ", ".join(f"{n} {v}" for n, v in clip.items()), "",
             "각 장 가장 낮은 불투명 행(클수록 낮음, 92 가 땅): " + ", ".join(f"{n} {v}" for n, v in lows.items()), "",
             f"기본색 {DEFAULT['hex']}: 검정 대비 {contrast(col, BG):.1f}:1, 눈과 {contrast(col, EYE):.1f}:1, 먼 다리색 검정 대비 {contrast(tuple(int(c*SHADE) for c in col), BG):.1f}:1",
             f"틴트 원판 재현 오차(불투명 부분 최대 채널 차): {tint_err:.1f} / 255"]
    open(os.path.join(ROOT, "frame_diff.md"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))

    # GIF
    def gif(frames, durs, path):
        ims = [tile(x).convert("P", palette=Image.ADAPTIVE, colors=32) for x in frames]
        ims[0].save(path, save_all=True, append_images=ims[1:], duration=durs, loop=0, disposal=2)
    r240 = [get(f"run_{j}", 240) for j in range(1, 5)]
    gif(r240, [130, 120, 130, 120], os.path.join(GIFS, "rabbit_run_0.5s_8fps.gif"))
    gif(r240, 250, os.path.join(GIFS, "rabbit_run_1.0s_8fps.gif"))
    gif(r240, 500, os.path.join(GIFS, "rabbit_run_2.0s_8fps.gif"))
    flow = [get("still", 240)] * 4 + r240 * 3 + [get("rest_1", 240), get("rest_2", 240)] * 3
    gif(flow, [130 if i % 2 == 0 else 120 for i in range(len(flow))], os.path.join(GIFS, "final_flow.gif"))
    # 36px 실제 크기 GIF(3배 확대해서)
    r36 = [tile(colorize(red(p, f"run_{j}", f, 36), col), 108) for j in range(1, 5)]
    r36[0].save(os.path.join(GIFS, "rabbit_run_36px_x3.gif"), save_all=True, append_images=r36[1:], duration=[130, 120, 130, 120], loop=0)

    # 최종 시트
    W = 20 + 7 * 250
    b = Image.new("RGB", (W, 820), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "10라운드 최종 토끼: 달리기 4장 · 쉼 2장 · 정지", fill=(235, 235, 235), font=font(32, True))
    dr.text((20, 60), f"기본색 {DEFAULT['name']} {DEFAULT['hex']} · 36px 눈 {eye_px(p, f):.1f}px · 인접 차이 최소 {min(ds)*100:.0f}% (기준 18%)",
            fill=(160, 160, 160), font=font(18))
    lab = {"run_1": "run_1 앞발 착지", "run_2": "run_2 몸 말림", "run_3": "run_3 뒷발 박차기", "run_4": "run_4 공중 뻗음",
           "rest_1": "rest_1", "rest_2": "rest_2", "still": "still"}
    for i, n in enumerate(ALL_FINAL):
        x = 20 + i * 250
        b.paste(tile(get(n, 240)), (x, 100)); band(dr, x, 100, 240)
        dr.text((x, 344), lab[n], fill=(200, 200, 200), font=font(16, True))
        b.paste(tile(colorize(red(p, n, f, 36), col), 108), (20 + i * 118, 400)); band(dr, 20 + i * 118, 400, 108)
        b.paste(tile(colorize(red(p, n, f, 36), col)), (20 + i * 50, 560)); band(dr, 20 + i * 50, 560, 36)
        b.paste(tile(get(n)), (20 + i * 118, 640)); band(dr, 20 + i * 118, 640, 108)
    dr.text((20, 515), "36px 를 3배 확대", fill=(130, 130, 130), font=font(15))
    dr.text((20, 602), "36px 실제 크기", fill=(130, 130, 130), font=font(15))
    dr.text((20, 755), "108px (@3x 내보낸 파일)", fill=(130, 130, 130), font=font(15))
    b.save(os.path.join(SHEETS, "final.png"), optimize=True)

    # 아일랜드 한 줄
    def strip(get36, path_actual, path_x3):
        pill_h = 26
        st = Image.new("RGB", (36 * 8 + 120, pill_h + 20), BG); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([4, 4, st.width - 5, st.height - 5], radius=(st.height - 8) // 2, outline=(40, 40, 40))
        x = 24
        for n in ["run_1", "run_2", "run_3", "run_4", "still", "rest_1"]:
            st.paste(tile(get36(n)).crop((0, 5, 36, 31)), (x, 10)); x += 44
        if path_actual:
            st.save(path_actual)
        big = st.resize((st.width * 3, st.height * 3), Image.NEAREST); big.save(path_x3)
        return big
    strip(lambda n: colorize(red(p, n, f, 36), col), os.path.join(SHEETS, "island_strip_actual.png"), os.path.join(SHEETS, "island_strip_x3.png"))

    # 루프 이음
    seq = ["run_1", "run_2", "run_3", "run_4", "run_1"]
    b2 = Image.new("RGB", (40 + 5 * 250, 330), BG); d2 = ImageDraw.Draw(b2)
    d2.text((20, 12), "루프 이음 확인: run_1 → 2 → 3 → 4 → 다시 1  (괄호 = 앞 칸과의 차이)", fill=(235, 235, 235), font=font(22, True))
    for i, n in enumerate(seq):
        b2.paste(tile(get(n, 240)), (20 + i * 250, 56)); band(d2, 20 + i * 250, 56, 240)
        d2.text((20 + i * 250, 302), lab[n] + ("" if i == 0 else f" ({ds[(i-1)%4]*100:.0f}%)"), fill=(200, 200, 200), font=font(15))
    b2.save(os.path.join(SHEETS, "loop_check.png"), optimize=True)

    # 9라운드 전/후
    def r9(n, s):
        pth = os.path.join(R9, f"rabbit_{n}{'_L' if s == 240 else ''}@3x.png")
        return Image.open(pth).convert("RGBA")
    W = 20 + 7 * 250
    b3 = Image.new("RGB", (W, 1010), BG); d3 = ImageDraw.Draw(b3)
    d3.text((20, 16), "9라운드(위) → 10라운드(아래), 같은 파일 이름끼리", fill=(235, 235, 235), font=font(30, True))
    for row, (title, g240, g36) in enumerate([
            ("9라운드 하늘색 #A9D7FF", lambda n: r9(n, 240), lambda n: r9(n, 108).resize((36, 36), Image.BOX)),
            (f"10라운드 {DEFAULT['name']} {DEFAULT['hex']}", lambda n: get(n, 240), lambda n: colorize(red(p, n, f, 36), col))]):
        y = 70 + row * 470
        d3.text((20, y), title, fill=(255, 159, 10) if row else (200, 200, 200), font=font(20, True))
        for i, n in enumerate(ALL_FINAL):
            x = 20 + i * 250
            b3.paste(tile(g240(n)), (x, y + 34)); band(d3, x, y + 34, 240)
            d3.text((x, y + 278), n, fill=(170, 170, 170), font=font(14))
            b3.paste(tile(g36(n), 108), (x, y + 302)); band(d3, x, y + 302, 108)
            b3.paste(tile(g36(n)), (x + 125, y + 338)); band(d3, x + 125, y + 338, 36)
    b3.save(os.path.join(SHEETS, "before_after.png"), optimize=True)
    print("final 완료")


def colorways():
    p = pickp(); f = vfit(p)
    rows = ["| id | 이름 | HEX | 장수 | 합계 |", "|---|---|---|---|---|"]
    for c in COLORS:
        d = os.path.join(CW, c["id"])
        export_set(p, f, hexrgb(c["hex"]), d)
        n, sz = dirsize(d)
        rows.append(f"| {c['id']} | {c['name']} | {c['hex']} | {n} | {sz/1024:.0f}KB |")
    n, sz = dirsize(TINT) if os.path.isdir(TINT) else (0, 0)
    rows.append(f"| (틴트 원판) | 흰 몸+눈 층 | - | {n} | {sz/1024:.0f}KB |")
    open(os.path.join(CW, "sizes.md"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="all")
    ap.add_argument("--color", help="몸색 HEX 하나(예: E2A26C). 주면 그 색 7장+_L 만 --out 에 낸다")
    ap.add_argument("--out", help="--color 와 함께: 저장 폴더")
    a = ap.parse_args()
    if a.color:
        out = a.out or os.path.join(CW, a.color.lstrip("#").lower())
        p = pickp(); export_set(p, vfit(p), hexrgb(a.color), out)
        print(f"{out} 에 7장+_L 저장"); sys.exit(0)
    if a.cmd in ("explore", "all"):
        explore()
    if a.cmd in ("colors", "all"):
        colors()
    if a.cmd in ("keyposes", "all"):
        keyposes()
    if a.cmd in ("final", "all"):
        final()
    if a.cmd in ("colorways", "all"):
        colorways()
