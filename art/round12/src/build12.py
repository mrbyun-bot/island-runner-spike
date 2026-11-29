#!/usr/bin/env python3
"""12라운드 토끼: 긴 귀 두 개·작은 눈·작은 머리·둥근 엉덩이(11라운드 달리기 4단계 유지), 기본색 흰색.

python3 art/round12/src/build12.py explore     실루엣·얼굴 변형 4가지 + 고른 것 → sheets/explore_variants.png
python3 art/round12/src/build12.py colors      8색 → sheets/colors.png
python3 art/round12/src/build12.py keyposes    질주 키 포즈 8장 → sheets/runcycle_keyposes.png
python3 art/round12/src/build12.py final       기본색 7장+_L, GIF, 시트, frame_diff.md, 9·10·11 전/후
python3 art/round12/src/build12.py colorways   colors.json 색마다 7장+_L → colorways/<id>/
python3 art/round12/src/build12.py all         위 전부
python3 art/round12/src/build12.py --color C99A78 --out 폴더   새 색 하나로 7장+_L

색 규칙: 몸색 하나 + 먼 쪽(먼 다리·뒤 귀) 색. colors.json 에 far 가 있으면 그 색(흰 몸 회색), 없으면 몸색 × SHADE. 눈 #141016·흰 점 고정.
아일랜드에서 보이는 곳은 y 15~93(108 기준). 7장 합친 테두리를 y 16~92 에 맞춘다.
"""
import os, sys, json, math, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rabbit12 import build, shift, bbox, layers, reduce_layers, colorize, EYE, SHADE  # noqa
from gait12 import KEYS, KEYNAMES, LOOP, ALL_FINAL, pose_for  # noqa
import variants12 as variants  # noqa

ROOT = os.path.dirname(HERE)
ART = os.path.dirname(ROOT)
R10, R11 = os.path.join(ART, "round10", "frames"), os.path.join(ART, "round11", "frames")
SHEETS, FRAMES, GIFS, CW = (os.path.join(ROOT, d) for d in ("sheets", "frames", "gif", "colorways"))
BG = (0, 0, 0)
CPU = (0xFF, 0x9F, 0x0A)
COLORS = json.load(open(os.path.join(HERE, "colors.json")))
DEFAULT = next(c for c in COLORS if c.get("default"))


def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cpair(c):
    """colors.json 항목 → (몸색, 먼 쪽 색)."""
    col = hexrgb(c["hex"])
    far = hexrgb(c["far"]) if c.get("far") else tuple(int(v * SHADE) for v in col)
    return col, far


def paint(R, cp):
    return colorize(R, cp[0], cp[1])


def font(sz, bold=False):
    f = "/usr/share/fonts/truetype/nanum/" + ("NanumGothicBold.ttf" if bold else "NanumGothic.ttf")
    return ImageFont.truetype(f, sz) if os.path.exists(f) else ImageFont.load_default()


def _lin(c):
    c = c / 255; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(c):
    r, g, b = (_lin(x) for x in c); return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + 0.05) / (lb + 0.05)


def lab(c):
    r, g, b = (_lin(x) for x in c)
    X = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047; Y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    Z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))


def dE(a, b):
    return math.dist(lab(a), lab(b))


def fit_for(figs, top=16, bot=92, left=4, right=104):
    b = [bbox(f) for f in figs]
    x0 = min(v[0] for v in b); y0 = min(v[1] for v in b); x1 = max(v[2] for v in b); y1 = max(v[3] for v in b)
    s = min((bot - top) / (y1 - y0), (right - left) / (x1 - x0))
    return s, 54 - (x0 + x1) / 2 * s, bot - y1 * s


_cache = {}


def red(key, name, size):
    """변형 key, 자세 name 의 줄인 층(색 없음). 한 번만 그린다."""
    if (key, name, size) not in _cache:
        p, cfg = variants.get(key)
        f = vfit(key)
        L = layers(shift(build(p, pose_for(name)), *f), cfg)
        for s in (36, 108, 240):
            _cache[(key, name, s)] = reduce_layers(L, s)
    return _cache[(key, name, size)]


_fit = {}


def vfit(key):
    if key not in _fit:
        p, _ = variants.get(key)
        _fit[key] = fit_for([build(p, pose_for(n)) for n in ALL_FINAL])
    return _fit[key]


def eye_stats(key):
    """36px 에서 눈 지름(가로·세로)과 두 눈 사이(px). 눈 크기는 eyePx 로 고정(세로 지름), 가로는 rx/ry 비."""
    p, _ = variants.get(key); s = vfit(key)[0] / 3
    (x1, _, rx1, ry1), (x2, _, rx2, ry2) = p["eye1"], p["eye2"]
    e = p["eyePx"]
    w1, w2 = e * rx1 / ry1, e * rx2 / ry2
    return dict(near=(w1, e), far=(w2, e), gap=(x2 - x1) * s - (w1 + w2) / 2)


def ear_stats(key):
    """귀 길이 ÷ 머리 높이(2×hr), 36px 귀 길이·폭(px)."""
    p, _ = variants.get(key); s = vfit(key)[0] / 3
    return dict(ratio=p["eL"] / (2 * p["hr"]), len=p["eL"] * s, w=p["eW"] * s * 0.9, head=2 * p["hr"] * s)


def leg_px(key):
    p, _ = variants.get(key); s = vfit(key)[0] / 3
    return min(p["frontW"][1], p["footW"][0], p["thighW"][1]) * s


def tile(im, size=None):
    t = Image.new("RGBA", im.size, BG + (255,)); t.alpha_composite(im.convert("RGBA")); t = t.convert("RGB")
    return t if size is None else t.resize((size, size), Image.NEAREST)


def band(dr, x, y, s):
    c = (55, 55, 55)
    dr.line([x, y + round(15 / 108 * s), x + s - 1, y + round(15 / 108 * s)], fill=c)
    dr.line([x, y + round(93 / 108 * s), x + s - 1, y + round(93 / 108 * s)], fill=c)


def put_set(b, dr, x, y, key, name, col):
    """36 실제 · 36×3 · 108. 폭 290."""
    i36, i108 = paint(red(key, name, 36), col), paint(red(key, name, 108), col)
    b.paste(tile(i36), (x, y + 36)); band(dr, x, y + 36, 36)
    b.paste(tile(i36, 108), (x + 44, y)); band(dr, x + 44, y, 108)
    b.paste(tile(i108), (x + 160, y)); band(dr, x + 160, y, 108)


# 36px 기준 5점: 토끼로 읽힘 · 귀(긴 귀 두 개) · 눈(작고 또렷) · 다리 · 귀여움 (렌더를 보고 매김)
SCORES = {
    "A": "토끼 4 · 귀 4 · 눈 3 · 다리 5 · 귀여움 4 = 20  (36px 에서 뒤 귀가 앞 귀에 붙는 장면 있음)",
    "B": "토끼 5 · 귀 5 · 눈 3 · 다리 5 · 귀여움 4 = 22  고름 (긴 귀 두 개가 가장 또렷)",
    "C": "토끼 4 · 귀 4 · 눈 2 · 다리 5 · 귀여움 4 = 19  (넓은 귀는 36px 에 굵게 남지만 눈 3.5px 가 여전히 큼)",
    "D": "토끼 4 · 귀 3 · 눈 4 · 다리 4 · 귀여움 4 = 19  (평행한 귀가 달릴 때 한 개로 겹침)",
    "B2": "토끼 5 · 귀 5 · 눈 4 · 다리 5 · 귀여움 4 = 23  최종 (입처럼 보이던 홈 없앰, 눈을 머리 안으로)",
}


def explore():
    """변형 4가지 + B2: 정지·run_3 두 장면, 36px 실제·36px 3배·108px, 검정 위."""
    os.makedirs(SHEETS, exist_ok=True)
    col = cpair(DEFAULT)
    rows = [(k, n) for k, n, _, _ in variants.VARIANTS] + [(variants.FINAL[0], variants.FINAL[1])]
    W, ch = 20 + 2 * 310 + 560, 210
    H = 120 + len(rows) * ch
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "12라운드 귀·머리·눈 변형 4가지 + 고른 것 다듬은 B2 (흰색)", fill=(235, 235, 235), font=font(28, True))
    dr.text((20, 56), "칸마다 36px 실제 · 36px 3배 · 108px. 왼쪽 still 정지, 오른쪽 run_3 뒷발 박차기. 회색 선 = 아일랜드 잘림(y15·93)",
            fill=(160, 160, 160), font=font(16))
    for i, (k, name) in enumerate(rows):
        y = 100 + i * ch
        e, ea = eye_stats(k), ear_stats(k)
        dr.text((20, y), f"{k}. {name}", fill=(255, 159, 10) if k == variants.PICK else (235, 235, 235), font=font(19, True))
        for j, n in enumerate(("still", "run_3")):
            put_set(b, dr, 20 + j * 310, y + 34, k, n, col)
        tx = 20 + 2 * 310 + 10
        for li, line in enumerate([
                f"배율 {vfit(k)[0]:.2f}",
                f"36px 눈 {e['near'][0]:.1f}×{e['near'][1]:.1f} / {e['far'][0]:.1f}×{e['far'][1]:.1f}px · 눈 사이 {e['gap']:.1f}px",
                f"귀 = 머리 높이 × {ea['ratio']:.2f} · 36px 귀 길이 {ea['len']:.1f}px · 폭 {ea['w']:.1f}px · 머리 {ea['head']:.1f}px",
                f"다리 {leg_px(k):.1f}px",
                SCORES.get(k, "")]):
            dr.text((tx, y + 40 + li * 24), line, fill=(255, 159, 10) if (li == 4 and k == variants.PICK) else (170, 170, 170), font=font(15))
    b.save(os.path.join(SHEETS, "explore_variants.png"), optimize=True)
    print("explore_variants.png")


def colors():
    k = variants.PICK
    W = 20 + 4 * 300
    b = Image.new("RGB", (W, 120 + math.ceil(len(COLORS) / 4) * 300), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), f"몸색 {len(COLORS)}종 (같은 모양). 눈·흰 점은 모든 색에서 같음", fill=(235, 235, 235), font=font(28, True))
    dr.text((20, 56), f"검정 = 아일랜드 검정과 대비(4.5:1 이상) · ΔE = CPU 주황 #FF9F0A 와 색 차이(클수록 덜 헷갈림, 55 이상만 남김. 흰색은 먼 다리·뒤 귀를 회색 #B8B4AE 로 지정, 장미도 귀 안쪽 분홍 없음)",
            fill=(150, 150, 150), font=font(15))
    for i, c in enumerate(COLORS):
        x = 20 + (i % 4) * 300; y0 = 100 + (i // 4) * 300; col = cpair(c)
        dr.text((x, y0), c["name"] + (" (기본)" if c.get("default") else ""), fill=(255, 159, 10) if c.get("default") else (230, 230, 230), font=font(20, True))
        dr.text((x, y0 + 28), f"{c['hex']} · 검정 {contrast(col[0], BG):.1f}:1 · ΔE {dE(col[0], CPU):.0f}", fill=(150, 150, 150), font=font(14))
        i108 = paint(red(k, "run_1", 108), col)
        b.paste(tile(i108), (x, y0 + 56)); band(dr, x, y0 + 56, 108)
        b.paste(tile(paint(red(k, "run_1", 36), col), 108), (x + 120, y0 + 56)); band(dr, x + 120, y0 + 56, 108)
        for j in range(4):
            b.paste(tile(paint(red(k, f"run_{j+1}", 36), col)), (x + j * 40, y0 + 180))
        # 오른쪽 숫자 옆에 붙였을 때(CPU 주황 글자)
        dr.text((x + 170, y0 + 186), "42%", fill=CPU, font=font(22, True))
    b.save(os.path.join(SHEETS, "colors.png"), optimize=True)
    print("colors.png")


def keyposes():
    k = variants.PICK; p, cfg = variants.get(k)
    names = list(KEYS)
    f = fit_for([build(p, pose_for(n)) for n in names + ["still"]])
    col = cpair(DEFAULT)
    W = 20 + len(names) * 260
    b = Image.new("RGB", (W, 560), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "질주 키 포즈 8장: 집토끼 half-bound(앞발 먼저) 한 주기. 주황 = 4장 루프", fill=(235, 235, 235), font=font(28, True))
    dr.text((20, 56), "10라운드와 같은 순서. 다리 각도를 크게 벌려 36px 에서도 앞발·뒷발이 몸 밖으로 보이게 함.", fill=(150, 150, 150), font=font(16))
    for i, n in enumerate(names):
        x = 20 + i * 260
        L = layers(shift(build(p, pose_for(n)), *f), cfg)
        R240, R36 = reduce_layers(L, 240), reduce_layers(L, 36)
        pick = n in LOOP
        dr.text((x, 92), KEYNAMES[n] + (f" → run_{LOOP.index(n)+1}" if pick else ""), fill=(255, 159, 10) if pick else (200, 200, 200), font=font(16, True))
        b.paste(tile(paint(R240, col)), (x, 124)); band(dr, x, 124, 240)
        b.paste(tile(paint(R36, col), 108), (x, 380)); band(dr, x, 380, 108)
        b.paste(tile(paint(R36, col)), (x + 130, 416)); band(dr, x + 130, 416, 36)
    b.save(os.path.join(SHEETS, "runcycle_keyposes.png"), optimize=True)
    print("runcycle_keyposes.png")


def frame_diff(a, b):
    A = np.asarray(a.convert("RGBA")).astype(int); B = np.asarray(b.convert("RGBA")).astype(int)
    union = (A[..., 3] > 40) | (B[..., 3] > 40)
    ch = (np.abs(A - B).max(axis=2) > 48) & union
    return ch.sum() / max(1, union.sum())


def export_set(col, outdir, prefix="rabbit"):
    os.makedirs(outdir, exist_ok=True)
    k = variants.PICK
    for n in ALL_FINAL:
        paint(red(k, n, 108), col).save(os.path.join(outdir, f"{prefix}_{n}@3x.png"), optimize=True)
        paint(red(k, n, 240), col).save(os.path.join(outdir, f"{prefix}_{n}_L@3x.png"), optimize=True)


def dirsize(d):
    fs = [os.path.join(d, x) for x in os.listdir(d) if x.endswith(".png")]
    return len(fs), sum(os.path.getsize(x) for x in fs)


LAB = {"run_1": "run_1 앞발 착지", "run_2": "run_2 몸 말림", "run_3": "run_3 뒷발 박차기", "run_4": "run_4 공중 뻗음",
       "rest_1": "rest_1 쉼", "rest_2": "rest_2 쉼(숨)", "still": "still 정지"}


def final():
    for d in (SHEETS, FRAMES, GIFS):
        os.makedirs(d, exist_ok=True)
    k = variants.PICK; col = cpair(DEFAULT); f = vfit(k)
    export_set(col, FRAMES)
    get = lambda n, s=108: Image.open(os.path.join(FRAMES, f"rabbit_{n}{'_L' if s == 240 else ''}@3x.png")).convert("RGBA")
    c36 = lambda n: paint(red(k, n, 36), col)

    run = [get(f"run_{j}") for j in range(1, 5)]
    ds = [frame_diff(run[j], run[(j + 1) % 4]) for j in range(4)]
    drest = frame_diff(get("rest_1"), get("rest_2"))
    dstill = frame_diff(get("run_4"), get("still"))
    clip = {n: int((np.asarray(get(n))[..., 3][:15] > 20).sum() + (np.asarray(get(n))[..., 3][93:] > 20).sum()) for n in ALL_FINAL}
    lows = {n: int(np.nonzero((np.asarray(get(n))[..., 3] > 60).any(axis=1))[0].max()) for n in ALL_FINAL}
    e = eye_stats(k)
    far = col[1]
    rows = ["# 12라운드 점검 수치 (108px 기준, 눈·다리는 36px 환산)", "",
            "인접 프레임 차이: 두 장 중 하나라도 불투명한 픽셀 중 채널 차 48 이상 바뀐 비율. 기준 18%.", "",
            "| 구간 | 차이 | 판정 |", "|---|---|---|"]
    for j in range(4):
        rows.append(f"| run_{j+1} → run_{(j+1)%4+1} | {ds[j]*100:.0f}% | {'통과' if ds[j] >= 0.18 else '미달'} |")
    rows.append(f"| rest_1 → rest_2 (숨쉬기, 일부러 작게) | {drest*100:.0f}% | 기준 없음 |")
    rows.append(f"| run_4 ↔ still (정지와 구분) | {dstill*100:.0f}% | {'구분됨' if dstill >= 0.3 else '비슷함'} |")
    rows += ["", f"배율 {f[0]:.3f}",
             f"36px 눈: 가까운 눈 {e['near'][0]:.1f}×{e['near'][1]:.1f}px, 먼 눈 {e['far'][0]:.1f}×{e['far'][1]:.1f}px (기준 3~3.5px), 두 눈 사이 {e['gap']:.1f}px (도형 기준)",
             f"36px 다리 가장 가는 곳 {leg_px(k):.1f}px (기준 2.6px 이상)",
             f"귀 길이 = 머리 높이 × {ear_stats(k)['ratio']:.2f} (기준 1.5~2), 36px 귀 길이 {ear_stats(k)['len']:.1f}px · 폭 {ear_stats(k)['w']:.1f}px, 머리 높이 {ear_stats(k)['head']:.1f}px", "",
             "아일랜드 칸 밖(y<15, y≥93) 불투명 픽셀 수(0 이면 안 잘림): " + ", ".join(f"{n} {v}" for n, v in clip.items()), "",
             "각 장 가장 낮은 불투명 행(클수록 낮음, 92 가 땅): " + ", ".join(f"{n} {v}" for n, v in lows.items()), "",
             f"기본색 {DEFAULT['hex']}: 검정 대비 {contrast(col[0], BG):.1f}:1, 눈과 {contrast(col[0], EYE):.1f}:1, CPU 주황과 ΔE {dE(col[0], CPU):.0f}, 먼 쪽 색 {'#%02X%02X%02X' % far} 검정 대비 {contrast(far, BG):.1f}:1"]
    open(os.path.join(ROOT, "frame_diff.md"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))

    def gif(frames, durs, path):
        ims = [tile(x).convert("P", palette=Image.ADAPTIVE, colors=32) for x in frames]
        ims[0].save(path, save_all=True, append_images=ims[1:], duration=durs, loop=0, disposal=2)
    r240 = [get(f"run_{j}", 240) for j in range(1, 5)]
    gif(r240, [130, 120, 130, 120], os.path.join(GIFS, "rabbit_run_0.5s_8fps.gif"))
    gif(r240, 250, os.path.join(GIFS, "rabbit_run_1.0s_8fps.gif"))
    flow = [get("still", 240)] * 4 + r240 * 3 + [get("rest_1", 240), get("rest_2", 240)] * 3
    gif(flow, [130 if i % 2 == 0 else 120 for i in range(len(flow))], os.path.join(GIFS, "final_flow.gif"))
    r36 = [tile(c36(f"run_{j}"), 108) for j in range(1, 5)]
    r36[0].save(os.path.join(GIFS, "rabbit_run_36px_x3.gif"), save_all=True, append_images=r36[1:], duration=[130, 120, 130, 120], loop=0)

    W = 20 + 7 * 250
    b = Image.new("RGB", (W, 820), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "12라운드 최종 토끼: 달리기 4장 · 쉼 2장 · 정지", fill=(235, 235, 235), font=font(32, True))
    dr.text((20, 60), f"기본색 {DEFAULT['name']} {DEFAULT['hex']} · 36px 눈 {e['near'][0]:.1f}/{e['far'][0]:.1f}px · 다리 {leg_px(k):.1f}px · 인접 차이 최소 {min(ds)*100:.0f}% (기준 18%)",
            fill=(160, 160, 160), font=font(18))
    for i, n in enumerate(ALL_FINAL):
        x = 20 + i * 250
        b.paste(tile(get(n, 240)), (x, 100)); band(dr, x, 100, 240)
        dr.text((x, 344), LAB[n], fill=(200, 200, 200), font=font(16, True))
        b.paste(tile(c36(n), 108), (20 + i * 118, 400)); band(dr, 20 + i * 118, 400, 108)
        b.paste(tile(c36(n)), (20 + i * 50, 560)); band(dr, 20 + i * 50, 560, 36)
        b.paste(tile(get(n)), (20 + i * 118, 640)); band(dr, 20 + i * 118, 640, 108)
    dr.text((20, 515), "36px 를 3배 확대", fill=(130, 130, 130), font=font(15))
    dr.text((20, 602), "36px 실제 크기", fill=(130, 130, 130), font=font(15))
    dr.text((20, 755), "108px (@3x 내보낸 파일)", fill=(130, 130, 130), font=font(15))
    b.save(os.path.join(SHEETS, "final.png"), optimize=True)

    # 아일랜드 한 줄: 캐릭터 + 오른쪽 숫자(CPU 주황)
    pill_h = 26
    st = Image.new("RGB", (36 * 7 + 150, pill_h + 20), BG); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([4, 4, st.width - 5, st.height - 5], radius=(st.height - 8) // 2, outline=(40, 40, 40))
    x = 24
    for n in ["run_1", "run_2", "run_3", "run_4", "still", "rest_1"]:
        st.paste(tile(c36(n)).crop((0, 5, 36, 31)), (x, 10)); x += 40
    sd.text((x + 8, 14), "42%", fill=CPU, font=font(15, True))
    st.save(os.path.join(SHEETS, "island_strip_actual.png"))
    st.resize((st.width * 3, st.height * 3), Image.NEAREST).save(os.path.join(SHEETS, "island_strip_x3.png"))

    seq = ["run_1", "run_2", "run_3", "run_4", "run_1"]
    b2 = Image.new("RGB", (40 + 5 * 250, 330), BG); d2 = ImageDraw.Draw(b2)
    d2.text((20, 12), "루프 이음 확인: run_1 → 2 → 3 → 4 → 다시 1  (괄호 = 앞 칸과의 차이)", fill=(235, 235, 235), font=font(22, True))
    for i, n in enumerate(seq):
        b2.paste(tile(get(n, 240)), (20 + i * 250, 56)); band(d2, 20 + i * 250, 56, 240)
        d2.text((20 + i * 250, 302), LAB[n] + ("" if i == 0 else f" ({ds[(i-1)%4]*100:.0f}%)"), fill=(200, 200, 200), font=font(15))
    b2.save(os.path.join(SHEETS, "loop_check.png"), optimize=True)

    def old(d, n, s):
        return Image.open(os.path.join(d, f"rabbit_{n}{'_L' if s == 240 else ''}@3x.png")).convert("RGBA")
    W = 20 + 7 * 250
    b3 = Image.new("RGB", (W, 70 + 2 * 470), BG); d3 = ImageDraw.Draw(b3)
    d3.text((20, 16), "11라운드 → 12라운드, 같은 파일 이름끼리", fill=(235, 235, 235), font=font(30, True))
    for row, (title, g240, g36) in enumerate([
            ("11라운드 캐러멜: 귀 짧고 비스듬(뿔처럼) · 눈 5.1px · 머리 큼 · 공중 장면 일자", lambda n: old(R11, n, 240), lambda n: old(R11, n, 108).resize((36, 36), Image.BOX)),
            (f"12라운드 {DEFAULT['name']} {DEFAULT['hex']}: 긴 귀 두 개(뒤 귀 회색) · 눈 3.2px · 작은 머리 · 둥근 엉덩이와 꼬리", lambda n: get(n, 240), c36)]):
        y = 70 + row * 470
        d3.text((20, y), title, fill=(255, 159, 10) if row == 1 else (200, 200, 200), font=font(20, True))
        for i, n in enumerate(ALL_FINAL):
            x = 20 + i * 250
            b3.paste(tile(g240(n)), (x, y + 34)); band(d3, x, y + 34, 240)
            d3.text((x, y + 278), n, fill=(170, 170, 170), font=font(14))
            b3.paste(tile(g36(n), 108), (x, y + 302)); band(d3, x, y + 302, 108)
            b3.paste(tile(g36(n)), (x + 125, y + 338)); band(d3, x + 125, y + 338, 36)
    b3.save(os.path.join(SHEETS, "before_after.png"), optimize=True)
    print("final 완료")


def colorways():
    rows = ["| id | 이름 | HEX | 검정 대비 | CPU 주황 ΔE | 장수 | 합계 |", "|---|---|---|---|---|---|---|"]
    for c in COLORS:
        d = os.path.join(CW, c["id"]); col = cpair(c)
        export_set(col, d)
        n, sz = dirsize(d)
        rows.append(f"| {c['id']} | {c['name']} | {c['hex']} | {contrast(col[0], BG):.1f}:1 | {dE(col[0], CPU):.0f} | {n} | {sz/1024:.0f}KB |")
    open(os.path.join(CW, "sizes.md"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="all")
    ap.add_argument("--color"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.color:
        out = a.out or os.path.join(CW, a.color.lstrip("#").lower())
        c0 = hexrgb(a.color); export_set((c0, tuple(int(v * SHADE) for v in c0)), out); print(out); sys.exit(0)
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
