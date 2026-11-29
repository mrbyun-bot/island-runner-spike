#!/usr/bin/env python3
"""13라운드 토끼 '토도'(가칭): 캐릭터 설계 절차 순서대로 시트와 파일을 만든다.

python3 art/round13/src/build13.py silhouettes  3단계 실루엣 14개 → sheets/silhouettes.png
python3 art/round13/src/build13.py face         4단계 눈·코 변형 7개 → sheets/face_variants.png, proportions.png
python3 art/round13/src/build13.py model        5단계 모델 시트(옆·정면·3/4·뒤) → sheets/model_sheet.png
python3 art/round13/src/build13.py expr         6단계 표정 4종 → sheets/expressions.png
python3 art/round13/src/build13.py final        7단계 7장+_L, 키 포즈·타이밍, GIF, frame_diff.md
python3 art/round13/src/build13.py colorways    색별 세트 → colorways/<id>/, sheets/colorways.png
python3 art/round13/src/build13.py compare      8·9단계 유사성 점검 시트, 12→13 전후 비교
python3 art/round13/src/build13.py all          위 전부
python3 art/round13/src/build13.py --color C99A78 --out 폴더   새 색 하나로 7장+_L

색 규칙: 몸색 하나 + 먼 쪽(먼 다리·뒤 귀) 색. colors.json 에 far 가 있으면 그 색, 없으면 몸색 × SHADE. 눈 #141016·흰 점 고정.
아일랜드에서 보이는 곳은 y 15~93(108 기준). 7장 합친 테두리를 y 16~92 에 맞춘다.
"""
import os, sys, json, math, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rabbit13 import build, shift, bbox, layers, reduce_layers, colorize, EYE, SHADE  # noqa
import design13 as D  # noqa
from gait13 import KEYS, KEYNAMES  # noqa

ROOT = os.path.dirname(HERE)
ART = os.path.dirname(ROOT)
R12F = os.path.join(ART, "round12", "frames")
SHEETS, FRAMES, GIFS, CW = (os.path.join(ROOT, d) for d in ("sheets", "frames", "gif", "colorways"))
BG = (0, 0, 0)
PAPER = (233, 230, 225)
INK = (24, 22, 26)
CPU = (0xFF, 0x9F, 0x0A)
COLORS = json.load(open(os.path.join(HERE, "colors.json")))
DEFAULT = next(c for c in COLORS if c.get("default"))
LOOP = ["K1", "K3", "K5", "K6"]
ALL_FINAL = D.ALL_FINAL
LAB = {"run_1": "run_1 앞발 착지", "run_2": "run_2 몸 말림", "run_3": "run_3 뒷발 박차기", "run_4": "run_4 공중 뻗음",
       "rest_1": "rest_1 쉼(졸음)", "rest_2": "rest_2 쉼(숨)", "still": "still 정지"}


def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cpair(c):
    col = hexrgb(c["hex"])
    far = hexrgb(c["far"]) if c.get("far") else tuple(int(v * SHADE) for v in col)
    return col, far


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


_fit = {}


def pfit(key, p, poses=None):
    """설계값 p 의 7장 전체가 칸에 들어가는 배율(실제 앱 크기)."""
    if key not in _fit:
        poses = poses or D.POSES
        _fit[key] = fit_for([build(p, poses[n]) for n in ALL_FINAL])
    return _fit[key]


_red = {}


def red(key, p, pose, size, cfg=None, poses=None, posekey=None):
    ck = (key, posekey or str(sorted(pose.items())), size)
    if ck not in _red:
        f = pfit(key, p, poses)
        L = layers(shift(build(p, pose), *f), cfg or {})
        for s in (36, 108, 240):
            _red[(key, ck[1], s)] = reduce_layers(L, s)
    return _red[ck]


def paint(R, cp):
    return colorize(R, cp[0], cp[1])


def silhouette(R, ink=INK):
    """층 → 한 색 실루엣(먼 다리·뒤 귀 포함, 눈 없음)."""
    main, farA = [np.asarray(x).astype(float) / 255 for x in R[:2]]
    a = main + farA * (1 - main)
    out = np.zeros(a.shape + (4,)); out[..., :3] = np.array(ink) / 255; out[..., 3] = a
    return Image.fromarray((out * 255 + 0.5).clip(0, 255).astype("uint8"), "RGBA")


def tile(im, size=None, bg=BG):
    t = Image.new("RGBA", im.size, bg + (255,)); t.alpha_composite(im.convert("RGBA")); t = t.convert("RGB")
    return t if size is None else t.resize((size, size), Image.NEAREST)


def band(dr, x, y, s, c=(55, 55, 55)):
    dr.line([x, y + round(15 / 108 * s), x + s - 1, y + round(15 / 108 * s)], fill=c)
    dr.line([x, y + round(93 / 108 * s), x + s - 1, y + round(93 / 108 * s)], fill=c)


def head36(key, p):
    return 2 * p["hr"] * pfit(key, p)[0] / 3


def stats(key, p):
    """36px 기준 수치: 배율, 머리 높이, 눈 지름, 눈/머리, 눈 사이, 귀 길이, 귀/머리, 몸(정지) 높이."""
    s = pfit(key, p)[0] / 3
    e = p["eyePx"]
    (x1, _, rx1, ry1), (x2, _, rx2, ry2) = p["eye1"], p["eye2"]
    w1, w2 = e * rx1 / ry1, e * rx2 / ry2
    h = 2 * p["hr"] * s
    return dict(scale=pfit(key, p)[0], head=h, eye=e, eyeW=(w1, w2), eye_head=e / h,
                gap=(x2 - x1) * s - (w1 + w2) / 2, ear=p["eL"] * s, ear_head=p["eL"] / (2 * p["hr"]))


def alpha_rows(im, thr=60):
    a = np.asarray(im)[..., 3]
    ys = np.nonzero((a > thr).any(axis=1))[0]
    xs = np.nonzero((a > thr).any(axis=0))[0]
    return ys.min(), ys.max(), xs.min(), xs.max()


# ================================================================ 3단계 실루엣
def silhouettes():
    os.makedirs(SHEETS, exist_ok=True)
    n = len(D.SIL); cols = 7
    cw, chh = 250, 250
    W = 40 + cols * cw; H = 120 + math.ceil(n / cols) * chh + 230
    b = Image.new("RGB", (W, H), PAPER); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "3단계 실루엣 탐색: 같은 앉은 자세, 검은 단색 14개", fill=INK, font=font(30, True))
    dr.text((20, 58), "칸마다 108px · 36px 3배 · 36px 실제. 배율 = 7장(달리기 포함) 전체가 아일랜드 칸에 들어가는 실제 앱 배율(클수록 몸이 큼). 머리·귀 = 36px 길이",
            fill=(90, 90, 90), font=font(16))
    res = []
    for i, (k, name, p) in enumerate(D.SIL):
        x = 20 + (i % cols) * cw; y = 100 + (i // cols) * chh
        R108 = red(k, p, D.POSES["still"], 108); R36 = red(k, p, D.POSES["still"], 36)
        s108 = silhouette(R108); s36 = silhouette(R36)
        b.paste(tile(s108, bg=PAPER), (x, y + 30))
        b.paste(tile(s36, 108, bg=PAPER), (x + 114, y + 30))
        b.paste(tile(s36, bg=PAPER), (x + 150, y + 146))
        st = stats(k, p)
        y0, y1, x0, x1 = alpha_rows(s36)
        res.append((k, st))
        pick = k == D.SIL_PICK
        dr.text((x, y), k, fill=(200, 90, 0) if pick else INK, font=font(15, True))
        dr.text((x, y + 2 + 0), "", fill=INK)
        dr.text((x + 44, y + 2), name, fill=(200, 90, 0) if pick else INK, font=font(12))
        dr.text((x, y + 146), f"배율 {st['scale']:.2f}", fill=(80, 80, 80), font=font(13))
        dr.text((x, y + 164), f"전체 높이 {y1 - y0 + 1}px", fill=(80, 80, 80), font=font(13))
        dr.text((x, y + 182), f"머리 {st['head']:.1f} · 귀 {st['ear']:.1f}px", fill=(80, 80, 80), font=font(13))
        dr.text((x, y + 210), SIL_NOTE.get(k, ""), fill=(200, 90, 0) if pick else (60, 60, 60), font=font(13))
    # 36px 실제 크기 한 줄 비교(나란히)
    y = 100 + math.ceil(n / cols) * chh + 10
    dr.text((20, y), "36px 실제 크기 한 줄(검정 아일랜드 위, 흰색 몸, 눈 포함)", fill=INK, font=font(18, True))
    strip = Image.new("RGB", (n * 44 + 8, 44), BG)
    for i, (k, name, p) in enumerate(D.SIL):
        strip.paste(tile(paint(red(k, p, D.POSES["still"], 36), cpair(DEFAULT))), (4 + i * 44, 4))
    b.paste(strip, (20, y + 34)); b.paste(strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST), (20, y + 90))
    for i, (k, _, _) in enumerate(D.SIL):
        dr.text((20 + 14 + i * 88, y + 182), k, fill=INK, font=font(14, True))
    b.save(os.path.join(SHEETS, "silhouettes.png"), optimize=True)
    print("silhouettes.png")
    return res


# 36px 로 보고 매긴 판정(렌더를 본 뒤 적음)
SIL_NOTE = {
    "S1": "토끼○ 귀가 칸을 먹어 몸 작음",
    "S2": "몸 큼, 개성 없음(어디서 본 토끼)",
    "S3": "꺾인 관·깃발처럼 보임",
    "S4": "고름: 짝짝이 귀가 36px에도 남음",
    "S5": "앞 귀가 머리에 붙어 혹처럼",
    "S6": "한 장 귀 = 토끼보다 개·뿔",
    "S7": "숟가락 귀, 36px 에 뭉툭",
    "S8": "벌린 귀, 놀란 표정 같음",
    "S9": "귀가 등에 붙어 오리·물개",
    "S10": "몰랑 계열과 겹침, 귀 안 보임",
    "S11": "머리가 커 아기·인형 느낌↑ 달리기 무거움",
    "S12": "엉덩이 좋지만 앉으면 감자",
    "S13": "늘씬하나 정지에서 족제비",
    "S14": "방울 귀 36px 에 둥근 혹",
}


# ================================================================ 4단계 눈·비율
def face():
    os.makedirs(SHEETS, exist_ok=True)
    cp = cpair(DEFAULT)
    n = len(D.FACE)
    W = 40 + n * 250; H = 760
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "4단계 얼굴 변형: 눈 크기·높이·간격, 흰 점, 코 (흰색, 정지와 run_3)", fill=(235, 235, 235), font=font(28, True))
    dr.text((20, 56), "칸마다 240px(머리만 확대) · 36px 3배 · 36px 실제. 눈/머리 = 36px 눈 지름 ÷ 36px 머리 높이. 기준 30~38%",
            fill=(160, 160, 160), font=font(16))
    for i, (k, name, p, cfg) in enumerate(D.FACE):
        x = 20 + i * 250
        st = stats(k, p)
        pick = k == D.FACE_PICK
        dr.text((x, 92), k, fill=CPU if pick else (230, 230, 230), font=font(15, True))
        dr.text((x + 30, 94), name, fill=CPU if pick else (200, 200, 200), font=font(12))
        # 머리 확대: still 240 에서 머리 쪽 잘라 2배
        R240 = red(k, p, D.POSES["still"], 240, cfg, posekey="still")
        im = tile(paint(R240, cp))
        y0, y1, x0, x1 = alpha_rows(paint(R240, cp))
        crop = im.crop((x1 - 150, y0 + 22, x1 + 10, y0 + 182)).resize((240, 240), Image.LANCZOS)
        b.paste(crop, (x, 124))
        for j, nm in enumerate(("still", "run_3")):
            R36 = red(k, p, D.POSES[nm], 36, cfg, posekey=nm)
            b.paste(tile(paint(R36, cp), 108), (x + j * 120, 380)); band(dr, x + j * 120, 380, 108)
            b.paste(tile(paint(R36, cp)), (x + j * 120 + 36, 500))
        lines = [f"36px 눈 {st['eye']:.1f}px · 머리 {st['head']:.1f}px",
                 f"눈/머리 {st['eye_head']*100:.0f}%",
                 f"눈 사이 {st['gap']:.1f}px",
                 f"흰 점 {'없음' if cfg.get('hl', 1) == 0 else '1px'} · 코 {'있음' if p.get('nose') else '없음'}",
                 FACE_NOTE.get(k, "")]
        for li, t in enumerate(lines):
            dr.text((x, 560 + li * 24), t, fill=CPU if (pick and li == 4) else (170, 170, 170), font=font(14))
    b.save(os.path.join(SHEETS, "face_variants.png"), optimize=True)
    print("face_variants.png")


FACE_NOTE = {
    "E0": "불거짐: 눈이 머리 앞 가장자리에 닿음",
    "E1": "고름: 차분, 36px 에 두 점+흰 점",
    "E2": "36px 에 죽은 눈(구슬)처럼",
    "E3": "36px 에 눈이 한 점으로 뭉침",
    "E4": "가운데로 모여 쥐·날카로움",
    "E5": "높고 큼: 놀란 얼굴, 12라운드와 비슷",
    "E6": "36px 에 코가 입처럼 읽힘(우사기 위험)",
}


def proportions():
    """비율 확정 시트: 정지 240px 에 가이드선과 숫자."""
    k = "FINAL"; p = D.CHAR; cp = cpair(DEFAULT)
    st = stats(k, p)
    R = red(k, p, D.POSES["still"], 240, posekey="still")
    im = paint(R, cp)
    W, H = 1180, 620
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "4단계 비율 확정: 정지 옆모습(108 칸을 240px 로)", fill=(235, 235, 235), font=font(28, True))
    big = tile(im).resize((480, 480), Image.LANCZOS)
    b.paste(big, (20, 70))
    a = np.asarray(im)[..., 3]
    ys = np.nonzero((a > 60).any(axis=1))[0]; top, bot = ys.min() * 2, ys.max() * 2
    # 머리 위·아래, 눈 줄: 도형에서 계산
    fig = shift(build(p, D.POSES["still"]), *pfit(k, p))
    s240 = 240 / 108 * 2
    hb = [pt for poly in fig["head"] for pt in poly]
    htop = min(y for _, y in hb) * s240; hbot = max(y for _, y in hb) * s240
    eb = [pt for poly in fig["ears"] + fig["earsF"] for pt in poly]
    etop = min(y for _, y in eb) * s240
    eyey = sum(e[1] for e in fig["eyes"]) / 2 * s240
    rows = [(etop, "귀 끝"), (htop, "머리 위"), (eyey, "눈 줄"), (hbot, "턱"), (bot, "땅")]
    for yv, t in rows:
        yy = 70 + yv
        dr.line([20, yy, 500, yy], fill=(255, 159, 10) if t == "눈 줄" else (90, 90, 90))
        dr.text((510, yy - 9), t, fill=(200, 200, 200), font=font(15))
    body = bot - hbot; head = hbot - htop; ear = htop - etop
    tx = 640
    lines = [
        "확정 숫자 (36px 실제 크기 기준, 괄호는 비율)",
        f"전체 높이(귀 끝~땅) : 머리 : 몸(턱 아래) = {(bot - etop)/head:.2f} : 1 : {body/head:.2f}",
        f"즉 몸 높이가 머리의 {body/head:.1f}배, 귀를 빼면 약 {(bot - htop)/head:.1f}등신",
        f"머리 높이 {st['head']:.1f}px (12라운드 7.4px)",
        f"귀 길이 = 머리 높이 × {st['ear_head']:.2f} (12라운드 1.52)",
        f"뒤 귀 처짐: 길이 45% 지점에서 80도 뒤로",
        f"눈 지름 {st['eye']:.1f}px, 머리 높이의 {st['eye_head']*100:.0f}% (12라운드 43%)",
        f"눈 중심 = 머리 가운데보다 아래(머리 높이의 {((eyey - htop)/head)*100:.0f}% 지점)",
        f"두 눈 사이 {st['gap']:.1f}px, 먼 눈 폭 = 가까운 눈 × {st['eyeW'][1]/st['eyeW'][0]:.2f}",
        f"먼 눈과 머리 앞 가장자리 사이 여백 ≥ 0.5px (불거짐 방지)",
        "흰 점 1개, 지름 약 1px, 눈의 오른쪽 위",
        "입·코·볼·귀 안쪽 색 없음",
        f"배율 {st['scale']:.2f} (12라운드 1.09)",
    ]
    for i, t in enumerate(lines):
        dr.text((tx, 80 + i * 36), t, fill=(235, 235, 235) if i == 0 else (180, 180, 180), font=font(17, i == 0))
    b.save(os.path.join(SHEETS, "proportions.png"), optimize=True)
    print("proportions.png")
    return dict(body_head=body / head, total_head=(bot - etop) / head, eye_pos=(eyey - htop) / head)


# ================================================================ 5단계 모델 시트
def model():
    import turn13 as T
    T.SCALE = pfit("FINAL", D.CHAR)[0]
    cp = cpair(DEFAULT)
    p = D.CHAR
    S = 360
    views = [("옆모습 (앱에서 쓰는 방향, 얼굴은 3/4)", layers(shift(build(p, D.POSES["still"]), *pfit("FINAL", p)))),
             ("정면", T.front()), ("3/4 (몸을 45° 돌림)", T.three_quarter()), ("뒷모습", T.back())]
    W, H = 60 + 4 * (S + 30) + 40, 1240
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "5단계 모델 시트: 토도(가칭), 앉은 정지 자세 턴어라운드", fill=(235, 235, 235), font=font(30, True))
    dr.text((20, 58), "가로선은 옆모습에서 잰 높이(108 칸 기준). 모든 방향이 같은 선에 맞음. 서 있는 귀 = 오른쪽 귀, 처진 귀 = 왼쪽 귀(정면에서는 보는 사람 오른쪽).",
            fill=(160, 160, 160), font=font(16))
    fig = shift(build(p, D.POSES["still"]), *pfit("FINAL", p))
    hb = [pt for poly in fig["head"] for pt in poly]
    eb = [pt for poly in fig["ears"] for pt in poly]
    guides = [(min(y for _, y in eb), "귀 끝"), (min(y for _, y in hb), "머리 위"),
              (sum(e[1] for e in fig["eyes"]) / 2, "눈 줄"), (max(y for _, y in hb), "턱"), (92, "땅")]
    y0 = 110
    for i, (name, L) in enumerate(views):
        x = 60 + i * (S + 30)
        R = reduce_layers(L, S)
        b.paste(tile(paint(R, cp)), (x, y0))
        dr.text((x, y0 + S + 8), name, fill=(220, 220, 220), font=font(17, True))
    for yv, t in guides:
        yy = y0 + yv * S / 108
        c = (255, 159, 10) if t == "눈 줄" else (80, 80, 80)
        for i in range(4):
            x = 60 + i * (S + 30)
            for xx in range(x, x + S, 8):
                dr.line([xx, yy, xx + 4, yy], fill=c)
        dr.text((8, yy - 8), t, fill=(170, 170, 170), font=font(12))
    # 아일랜드 잘림선
    for i in range(4):
        x = 60 + i * (S + 30)
        band(dr, x, y0, S, (40, 40, 40))
    # 색 지정
    yC = y0 + S + 60
    dr.text((20, yC), "색 지정 (흰색 기본)", fill=(235, 235, 235), font=font(20, True))
    chips = [("몸", DEFAULT["hex"], cp[0]), ("먼 쪽(먼 다리·처진 귀·3/4 뒤 귀)", "#%02X%02X%02X" % cp[1], cp[1]),
             ("눈", "#141016", EYE), ("흰 점", "#FFFFFF", (255, 255, 255))]
    for i, (n, hx, c) in enumerate(chips):
        x = 20 + i * 330
        dr.rectangle([x, yC + 40, x + 56, yC + 96], fill=c, outline=(90, 90, 90))
        dr.text((x + 68, yC + 46), n, fill=(220, 220, 220), font=font(15, True))
        dr.text((x + 68, yC + 70), hx, fill=(160, 160, 160), font=font(15))
    dr.text((20, yC + 112), "없는 것: 윤곽선, 귀 안쪽 색, 볼, 입, 코, 그라데이션, 그림자. 다른 몸색은 먼 쪽 = 몸색 × 0.70, 눈·흰 점은 모든 색에서 같음.",
            fill=(160, 160, 160), font=font(15))
    # 크기별 확인
    yS = yC + 160
    dr.text((20, yS), "크기별 확인: 36px(아일랜드) · 80px(잠금 화면) · 200px(위젯·앱 안)", fill=(235, 235, 235), font=font(20, True))
    x = 20
    for name, L in (views[0], views[1]):
        for sz in (36, 80, 200):
            R = reduce_layers(L, sz)
            b.paste(tile(paint(R, cp)), (x, yS + 40 + (200 - sz)))
            dr.text((x, yS + 250), f"{sz}px", fill=(150, 150, 150), font=font(13))
            x += sz + 24
        x += 40
    # 36px 3배
    for j, (name, L) in enumerate(views):
        R = reduce_layers(L, 36)
        b.paste(tile(paint(R, cp), 108), (x + j * 118, yS + 132))
    dr.text((x, yS + 250), "네 방향 36px 를 3배 확대", fill=(150, 150, 150), font=font(13))
    st = stats("FINAL", p)
    notes = [f"비율: 머리 높이 {st['head']:.1f}px(36px 기준), 귀 = 머리 × {st['ear_head']:.2f}, 눈 = 머리 높이의 {st['eye_head']*100:.0f}%, 눈 중심은 머리 위에서 55%",
             "형태 언어: 몸·머리·엉덩이·꼬리 = 원(느긋함). 귀 = 끝이 둥근 긴 잎. 각진 곳 없음. 달릴 때만 몸이 길어지고 귀가 뒤로 눕는다(속도)."]
    for i, t in enumerate(notes):
        dr.text((20, yS + 290 + i * 26), t, fill=(180, 180, 180), font=font(15))
    b.save(os.path.join(SHEETS, "model_sheet.png"), optimize=True)
    print("model_sheet.png")


# ================================================================ 6단계 표정
EXPR = [("rest", "쉼 · 졸림", "closed", "rest_1", "편히 감은 눈(아래로 둥근 초승달)"),
        ("normal", "보통 · 담담", "open", "run_1", "둥근 눈 + 흰 점(기본 얼굴)"),
        ("fast", "빠름 · 진지", "focus", "run_3", "위 눈꺼풀이 앞쪽으로 내려온 눈"),
        ("done", "완료 · 만족", "happy", "still", "위로 볼록한 눈웃음 ∩")]


def expressions():
    cp = cpair(DEFAULT); p = D.CHAR
    W, H = 40 + 4 * 420, 900
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "6단계 표정 4종: 눈만으로 구분되는가", fill=(235, 235, 235), font=font(30, True))
    dr.text((20, 58), "윗줄 = 같은 정지 자세에 눈만 바꿈(240px 머리 확대 · 36px 3배 · 36px). 아랫줄 = 실제로 쓰는 장면. 입·눈썹 없음.",
            fill=(160, 160, 160), font=font(16))
    eyes36 = {}
    for i, (k, name, mode, scene, desc) in enumerate(EXPR):
        x = 20 + i * 420
        dr.text((x, 96), name, fill=(235, 235, 235), font=font(22, True))
        dr.text((x, 128), desc, fill=(160, 160, 160), font=font(14))
        pose = dict(D.POSES["still"], eyes=mode)
        R240 = red("FINAL", p, pose, 240, posekey=f"still-{mode}")
        im = tile(paint(R240, cp))
        y0_, y1_, x0_, x1_ = alpha_rows(paint(R240, cp))
        b.paste(im.crop((x1_ - 150, y0_ + 22, x1_ + 10, y0_ + 182)).resize((240, 240), Image.LANCZOS), (x, 160))
        R36 = red("FINAL", p, pose, 36, posekey=f"still-{mode}")
        i36 = paint(R36, cp)
        eyes36[k] = np.asarray(tile(i36)).astype(int)
        b.paste(tile(i36, 108), (x + 256, 160)); b.paste(tile(i36), (x + 256 + 36, 290))
        # 실제 장면
        scene_pose = dict(D.POSES[scene], eyes=mode)
        Rs = red("FINAL", p, scene_pose, 240, posekey=f"{scene}-{mode}")
        b.paste(tile(paint(Rs, cp)), (x, 420)); band(dr, x, 420, 240)
        Rs36 = red("FINAL", p, scene_pose, 36, posekey=f"{scene}-{mode}")
        b.paste(tile(paint(Rs36, cp), 108), (x + 256, 420)); band(dr, x + 256, 420, 108)
        b.paste(tile(paint(Rs36, cp)), (x + 256 + 36, 550))
        dr.text((x, 670), f"장면: {LAB[scene] if scene in LAB else scene}", fill=(170, 170, 170), font=font(14))
    # 36px 에서 표정끼리 눈 영역 차이(밝기 차 60 이상인 픽셀 수)
    keys = [e[0] for e in EXPR]
    yT = 710
    dr.text((20, yT), "36px 에서 표정끼리 다른 픽셀 수(같은 자세, 밝기 차 60 이상). 4 이상이면 눈으로 구분된다고 봄", fill=(220, 220, 220), font=font(16, True))
    rows = []
    for a_ in range(4):
        for b_ in range(a_ + 1, 4):
            dif = int((np.abs(eyes36[keys[a_]] - eyes36[keys[b_]]).max(axis=2) > 60).sum())
            rows.append((EXPR[a_][1], EXPR[b_][1], dif))
    for i, (a1, a2, dif) in enumerate(rows):
        dr.text((20 + (i % 3) * 540, yT + 34 + (i // 3) * 26), f"{a1} ↔ {a2}: {dif}px {'구분됨' if dif >= 4 else '약함'}",
                fill=(180, 180, 180) if dif >= 4 else CPU, font=font(15))
    dr.text((20, yT + 110), "앱 파일 7장에 들어가는 표정: run_1~4 = 보통, rest_1·2 = 쉼, still = 보통. 빠름·완료는 다음 단계(장면 추가 시) 쓸 설계.",
            fill=(160, 160, 160), font=font(15))
    b.save(os.path.join(SHEETS, "expressions.png"), optimize=True)
    print("expressions.png")
    return rows


# ================================================================ 7단계 동작·내보내기
def frame_diff(a, b):
    A = np.asarray(a.convert("RGBA")).astype(int); B = np.asarray(b.convert("RGBA")).astype(int)
    union = (A[..., 3] > 40) | (B[..., 3] > 40)
    ch = (np.abs(A - B).max(axis=2) > 48) & union
    return ch.sum() / max(1, union.sum())


def fr(name, size, cp=None):
    return paint(red("FINAL", D.CHAR, D.POSES[name], size, posekey=name), cp or cpair(DEFAULT))


def export_set(cp, outdir, prefix="rabbit"):
    os.makedirs(outdir, exist_ok=True)
    for n in ALL_FINAL:
        fr(n, 108, cp).save(os.path.join(outdir, f"{prefix}_{n}@3x.png"), optimize=True)
        fr(n, 240, cp).save(os.path.join(outdir, f"{prefix}_{n}_L@3x.png"), optimize=True)


TIMING = [("run_1", "앞발 착지", 130, "가까운 앞발이 수직으로 땅을 짚음. 처진 귀 끝이 위로 튐(내려오던 몸이 멈춤)"),
          ("run_2", "몸 말림", 120, "등이 둥글게 굽고 뒷발이 배 밑으로 앞발을 지나감. 귀 끝 떨어짐"),
          ("run_3", "뒷발 박차기", 130, "두 뒷발이 거의 같이 뒤로 밂(half-bound). 앞발은 앞으로"),
          ("run_4", "공중 뻗음", 120, "땅에서 뜸(들림 5). 서 있는 귀가 가장 많이 눕고 처진 귀는 아래로 끌림")]


def final():
    for d in (SHEETS, FRAMES, GIFS):
        os.makedirs(d, exist_ok=True)
    cp = cpair(DEFAULT)
    export_set(cp, FRAMES)
    get = lambda n, s=108: Image.open(os.path.join(FRAMES, f"rabbit_{n}{'_L' if s == 240 else ''}@3x.png")).convert("RGBA")
    run = [get(f"run_{j}") for j in range(1, 5)]
    ds = [frame_diff(run[j], run[(j + 1) % 4]) for j in range(4)]
    drest = frame_diff(get("rest_1"), get("rest_2"))
    dstill = frame_diff(get("run_4"), get("still"))
    clip = {n: int((np.asarray(get(n))[..., 3][:15] > 20).sum() + (np.asarray(get(n))[..., 3][93:] > 20).sum()) for n in ALL_FINAL}
    lows = {n: int(np.nonzero((np.asarray(get(n))[..., 3] > 60).any(axis=1))[0].max()) for n in ALL_FINAL}
    st = stats("FINAL", D.CHAR)
    rows = ["# 13라운드 점검 수치 (108px 기준, 눈·머리는 36px 환산)", "",
            "인접 프레임 차이: 두 장 중 하나라도 불투명한 픽셀 중 채널 차 48 이상 바뀐 비율. 기준 18%.", "",
            "| 구간 | 차이 | 판정 |", "|---|---|---|"]
    for j in range(4):
        rows.append(f"| run_{j+1} → run_{(j+1)%4+1} | {ds[j]*100:.0f}% | {'통과' if ds[j] >= 0.18 else '미달'} |")
    rows.append(f"| rest_1 → rest_2 (숨쉬기, 일부러 작게) | {drest*100:.0f}% | 기준 없음 |")
    rows.append(f"| run_4 ↔ still (정지와 구분) | {dstill*100:.0f}% | {'구분됨' if dstill >= 0.3 else '비슷함'} |")
    rows += ["", f"배율 {st['scale']:.3f} (12라운드 1.09)",
             f"36px 머리 높이 {st['head']:.1f}px (12라운드 7.4px), 눈 {st['eye']:.1f}px = 머리 높이의 {st['eye_head']*100:.0f}% (12라운드 43%), 두 눈 사이 {st['gap']:.1f}px",
             f"귀 길이 = 머리 높이 × {st['ear_head']:.2f} (12라운드 1.52), 36px 귀 {st['ear']:.1f}px", "",
             "아일랜드 칸 밖(y<15, y≥93) 불투명 픽셀 수(0 이면 안 잘림): " + ", ".join(f"{n} {v}" for n, v in clip.items()), "",
             "각 장 가장 낮은 불투명 행(92 가 땅): " + ", ".join(f"{n} {v}" for n, v in lows.items()), "",
             f"기본색 {DEFAULT['hex']}: 검정 대비 {contrast(cp[0], BG):.1f}:1, 눈과 {contrast(cp[0], EYE):.1f}:1, 먼 쪽 {'#%02X%02X%02X' % cp[1]} 검정 대비 {contrast(cp[1], BG):.1f}:1"]
    open(os.path.join(ROOT, "frame_diff.md"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))

    def gif(frames, durs, path):
        ims = [tile(x).convert("P", palette=Image.ADAPTIVE, colors=32) for x in frames]
        ims[0].save(path, save_all=True, append_images=ims[1:], duration=durs, loop=0, disposal=2)
    dur = [t[2] for t in TIMING]
    r240 = [get(f"run_{j}", 240) for j in range(1, 5)]
    gif(r240, dur, os.path.join(GIFS, "rabbit_run_0.5s_8fps.gif"))
    flow = [get("still", 240)] * 4 + r240 * 3 + [get("rest_1", 240), get("rest_2", 240)] * 3
    gif(flow, [130 if i % 2 == 0 else 120 for i in range(len(flow))], os.path.join(GIFS, "final_flow.gif"))
    r36 = [tile(fr(f"run_{j}", 36), 108) for j in range(1, 5)]
    r36[0].save(os.path.join(GIFS, "rabbit_run_36px_x3.gif"), save_all=True, append_images=r36[1:], duration=dur, loop=0)
    # 12 와 13 나란히 36px 3배 GIF
    old36 = [Image.open(os.path.join(R12F, f"rabbit_run_{j}@3x.png")).convert("RGBA").resize((36, 36), Image.BOX) for j in range(1, 5)]
    pair = []
    for j in range(4):
        c = Image.new("RGB", (240, 120), BG)
        c.paste(tile(old36[j], 108), (6, 6)); c.paste(r36[j], (126, 6))
        pair.append(c)
    pair[0].save(os.path.join(GIFS, "r12_vs_r13_36px_x3.gif"), save_all=True, append_images=pair[1:], duration=dur, loop=0)

    # 최종 7장 시트
    W = 20 + 7 * 250
    b = Image.new("RGB", (W, 820), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "13라운드 최종: 토도(가칭) 달리기 4장 · 쉼 2장 · 정지", fill=(235, 235, 235), font=font(32, True))
    dr.text((20, 60), f"기본색 {DEFAULT['hex']} · 36px 눈 {st['eye']:.1f}px(머리의 {st['eye_head']*100:.0f}%) · 머리 {st['head']:.1f}px · 배율 {st['scale']:.2f} · 인접 차이 최소 {min(ds)*100:.0f}%",
            fill=(160, 160, 160), font=font(18))
    for i, n in enumerate(ALL_FINAL):
        x = 20 + i * 250
        b.paste(tile(get(n, 240)), (x, 100)); band(dr, x, 100, 240)
        dr.text((x, 344), LAB[n], fill=(200, 200, 200), font=font(16, True))
        b.paste(tile(fr(n, 36), 108), (20 + i * 118, 400)); band(dr, 20 + i * 118, 400, 108)
        b.paste(tile(fr(n, 36)), (20 + i * 50, 560)); band(dr, 20 + i * 50, 560, 36)
        b.paste(tile(get(n)), (20 + i * 118, 640)); band(dr, 20 + i * 118, 640, 108)
    dr.text((20, 515), "36px 를 3배 확대", fill=(130, 130, 130), font=font(15))
    dr.text((20, 602), "36px 실제 크기", fill=(130, 130, 130), font=font(15))
    dr.text((20, 755), "108px (@3x 내보낸 파일)", fill=(130, 130, 130), font=font(15))
    b.save(os.path.join(SHEETS, "final.png"), optimize=True)

    # 키 포즈 + 타이밍 차트
    W = 20 + 4 * 300
    b = Image.new("RGB", (W, 900), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "7단계 달리기 키 포즈 4장과 타이밍 차트 (한 바퀴 0.5초, 8fps 격자)", fill=(235, 235, 235), font=font(28, True))
    dr.text((20, 56), "근거: 집토끼 고속은 앞발로 시작하는 half-bound(J R Soc Interface 2008, https://pmc.ncbi.nlm.nih.gov/articles/PMC2696142/). 다리 각도는 36px 에서 보이게 과장.",
            fill=(150, 150, 150), font=font(15))
    for i, (n, nm, ms, desc) in enumerate(TIMING):
        x = 20 + i * 300
        dr.text((x, 92), f"{i+1}. {nm} ({n})", fill=CPU, font=font(18, True))
        b.paste(tile(get(n, 240)), (x, 124)); band(dr, x, 124, 240)
        b.paste(tile(fr(n, 36), 108), (x, 376)); b.paste(tile(fr(n, 36)), (x + 124, 412))
        words, line, yy = desc.split(" "), "", 500
        for w_ in words:
            if len(line + w_) > 22:
                dr.text((x, yy), line, fill=(170, 170, 170), font=font(14)); yy += 20; line = ""
            line += w_ + " "
        dr.text((x, yy), line, fill=(170, 170, 170), font=font(14))
        dr.text((x, yy + 26), f"{ms}ms · 다음 장과 차이 {ds[i]*100:.0f}%", fill=(220, 220, 220), font=font(14, True))
    # 타이밍 막대
    yb = 680; x0 = 20; scale = 2.2
    dr.text((20, yb - 34), "타이밍 차트 (ms). 8fps 기준 125ms 격자를 130·120 으로 번갈아 맞춰 0.5초. 빠름 단계는 앱이 같은 4장을 더 빨리 넘김", fill=(220, 220, 220), font=font(16, True))
    t = 0
    for i, (n, nm, ms, _) in enumerate(TIMING * 2):
        w = ms * scale
        c = (255, 159, 10) if i < 4 else (120, 90, 40)
        dr.rectangle([x0 + t * scale, yb, x0 + t * scale + w - 3, yb + 40], fill=c)
        dr.text((x0 + t * scale + 6, yb + 12), n, fill=(0, 0, 0), font=font(13, True))
        t += ms
    for k in range(0, 1001, 125):
        dr.line([x0 + k * scale, yb + 46, x0 + k * scale, yb + 56], fill=(120, 120, 120))
        dr.text((x0 + k * scale - 10, yb + 60), str(k), fill=(120, 120, 120), font=font(12))
    dr.text((20, yb + 100), "쉼: rest_1 ↔ rest_2 를 0.6초씩(숨쉬기 세로 4.5%, 처진 귀 끝이 8도 더 처짐). 정지: still 한 장.", fill=(170, 170, 170), font=font(15))
    dr.text((20, yb + 126), "처진 귀 오버랩: 귀 끝이 몸의 위아래보다 한 장 늦게 따라옴(run_1 +26도, run_2 -12도, run_3 +4도, run_4 -16도)", fill=(170, 170, 170), font=font(15))
    b.save(os.path.join(SHEETS, "keyposes_timing.png"), optimize=True)

    # 아일랜드 한 줄
    st_ = Image.new("RGB", (36 * 7 + 150, 46), BG); sd = ImageDraw.Draw(st_)
    sd.rounded_rectangle([4, 4, st_.width - 5, st_.height - 5], radius=19, outline=(40, 40, 40))
    x = 24
    for n in ["run_1", "run_2", "run_3", "run_4", "still", "rest_1"]:
        st_.paste(tile(fr(n, 36)).crop((0, 5, 36, 31)), (x, 10)); x += 40
    sd.text((x + 8, 14), "42%", fill=CPU, font=font(15, True))
    st_.save(os.path.join(SHEETS, "island_strip_actual.png"))
    st_.resize((st_.width * 3, st_.height * 3), Image.NEAREST).save(os.path.join(SHEETS, "island_strip_x3.png"))
    print("final 완료")
    return ds


def colorways():
    rows = ["| id | 이름 | HEX | 먼 쪽 | 검정 대비 | 먼 쪽 검정 대비 | CPU 주황 ΔE | 장수 | 합계 |", "|---|---|---|---|---|---|---|---|---|"]
    for c in COLORS:
        d = os.path.join(CW, c["id"]); cp = cpair(c)
        export_set(cp, d)
        fs = [os.path.join(d, x) for x in os.listdir(d) if x.endswith(".png")]
        rows.append(f"| {c['id']} | {c['name']} | {c['hex']} | {'#%02X%02X%02X' % cp[1]} | {contrast(cp[0], BG):.1f}:1 | {contrast(cp[1], BG):.1f}:1 | {dE(cp[0], CPU):.0f} | {len(fs)} | {sum(os.path.getsize(x) for x in fs)/1024:.0f}KB |")
    open(os.path.join(CW, "sizes.md"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))
    # 컬러웨이 시트
    W = 20 + 3 * 400
    b = Image.new("RGB", (W, 110 + 3 * 300), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), f"8단계 컬러웨이 {len(COLORS)}색: 같은 모양, 눈·흰 점은 모든 색에서 같음", fill=(235, 235, 235), font=font(28, True))
    dr.text((20, 56), "먼 쪽(먼 다리·처진 귀) = 몸색 × 0.70, 흰색만 회색 직접 지정. 검정 = 아일랜드 검정과 대비(4.5:1 이상), ΔE = CPU 주황 #FF9F0A 와 색 차이", fill=(150, 150, 150), font=font(15))
    for i, c in enumerate(COLORS):
        x = 20 + (i % 3) * 400; y0 = 100 + (i // 3) * 300; cp = cpair(c)
        dr.text((x, y0), c["name"] + (" (기본)" if c.get("default") else ""), fill=CPU if c.get("default") else (230, 230, 230), font=font(20, True))
        dr.text((x, y0 + 28), f"{c['hex']} · 검정 {contrast(cp[0], BG):.1f}:1 · 먼 쪽 {contrast(cp[1], BG):.1f}:1 · ΔE {dE(cp[0], CPU):.0f}", fill=(150, 150, 150), font=font(13))
        b.paste(tile(fr("still", 108, cp)), (x, y0 + 56)); b.paste(tile(fr("run_1", 108, cp)), (x + 112, y0 + 56))
        b.paste(tile(fr("rest_1", 108, cp)), (x + 224, y0 + 56))
        for j, n in enumerate(["run_1", "run_2", "run_3", "run_4", "still", "rest_1"]):
            b.paste(tile(fr(n, 36, cp)), (x + j * 40, y0 + 180))
        dr.text((x + 250, y0 + 186), "42%", fill=CPU, font=font(20, True))
    b.save(os.path.join(SHEETS, "colorways.png"), optimize=True)
    print("colorways.png")


# ================================================================ 8·9단계 유사성 점검, 12→13 비교
SIMILAR = [
    ("라인 프렌즈 코니", "https://en.wikipedia.org/wiki/Line_Friends",
     "흰 몸 + 검은 점 눈 + 곧게 선 긴 두 귀", "우리는 한쪽 귀가 처짐, 옆모습 대표, 입 없음, 흰 점 있는 눈. 흰 기본색이라 겹침 위험은 남음", "중"),
    ("우사마루(sakumaru, LINE 스티커)", "https://www.animenewsnetwork.com/news/2016-08-05/usamaru-line-sticker-character-gets-net-anime-on-friday/.105052",
     "흰 몸 + 작은 점 눈 + 짧은 두 귀, 느긋한 성격", "우리는 귀가 머리보다 길고 한쪽 처짐, 서양배 엉덩이 옆모습, 입·볼 없음. '느긋함' 성격 키워드가 겹침", "중"),
    ("먼작귀 우사기(치이카와)", "https://en.wikipedia.org/wiki/Chiikawa",
     "노랑 몸, 활짝 벌린 입, 긴 두 귀", "노랑 없음, 입 없음, 흰몸+분홍귀 없음. 형태 겹침 낮음", "낮음"),
    ("몰랑(Molang)", "https://en.wikipedia.org/wiki/Molang",
     "흰 둥근 몸, 작은 점 눈, 두 귀가 모두 아래로 처짐", "우리는 한쪽만 처지고 다른 귀는 섬. 실루엣 S10(두 귀 처짐)은 이 이유로 버림", "중"),
    ("미피(Miffy)", "https://en.wikipedia.org/wiki/Miffy",
     "흰 몸, 점 눈, 곧은 두 귀, 정면 X 입", "정면 대표·X 입·대칭 귀 없음. 우리는 옆모습으로 달림", "낮음"),
    ("RunCat 고양이", "https://kyome.io/runcat/",
     "한 색 실루엣, 상태 표시줄에서 달리는 동물", "동물 다름(고양이 귀·긴 꼬리 없음). '달리는 실루엣' 앱 개념은 같음", "개념만"),
]


def compare():
    cp = cpair(DEFAULT)
    # 유사성 점검 시트: 우리 토끼 + 말로 비교(남의 그림은 그리지 않음)
    W, H = 1700, 140 + len(SIMILAR) * 120 + 300
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "9단계 유사성 점검: 가장 닮은 기존 캐릭터 6개와 겹치는 점 (남의 그림은 옮겨 그리지 않고 출처와 말로 비교)", fill=(235, 235, 235), font=font(24, True))
    dr.text((20, 54), "법률 판단 아님(변호사 몫). 기억과 공식·백과 페이지 설명으로 비교했고 원본 그림을 나란히 놓고 보지는 않음.", fill=(150, 150, 150), font=font(15))
    for j, n in enumerate(("still", "run_1", "rest_1")):
        b.paste(tile(fr(n, 240, cp)), (20 + j * 250, 90))
    import turn13 as T
    T.SCALE = pfit("FINAL", D.CHAR)[0]
    b.paste(tile(paint(reduce_layers(T.front(), 240), cp)), (20 + 3 * 250, 90))
    dr.text((20, 336), "우리 토끼: 옆모습 정지 · 달리기 · 쉼 · 정면", fill=(200, 200, 200), font=font(15))
    y = 380
    dr.text((20, y), "캐릭터", fill=(235, 235, 235), font=font(15, True)); dr.text((360, y), "그 캐릭터의 특징", fill=(235, 235, 235), font=font(15, True))
    dr.text((780, y), "우리와 다른 점 / 겹치는 점", fill=(235, 235, 235), font=font(15, True)); dr.text((1580, y), "겹침", fill=(235, 235, 235), font=font(15, True))
    for i, (nm, url, feat, diff, risk) in enumerate(SIMILAR):
        yy = y + 34 + i * 100
        dr.line([20, yy - 6, W - 20, yy - 6], fill=(50, 50, 50))
        dr.text((20, yy), nm, fill=(230, 230, 230), font=font(16, True))
        dr.text((20, yy + 26), url if len(url) < 52 else url[:50] + "…", fill=(120, 150, 200), font=font(11))
        dr.text((360, yy), feat, fill=(180, 180, 180), font=font(14))
        line, yy2 = "", yy
        for w_ in diff.split(" "):
            if len(line + w_) > 44:
                dr.text((780, yy2), line, fill=(180, 180, 180), font=font(14)); yy2 += 22; line = ""
            line += w_ + " "
        dr.text((780, yy2), line, fill=(180, 180, 180), font=font(14))
        dr.text((1580, yy), risk, fill=CPU if risk == "중" else (180, 180, 180), font=font(16, True))
    b.save(os.path.join(SHEETS, "similarity_check.png"), optimize=True)
    print("similarity_check.png")

    # 12 → 13 전후 비교
    def old(n, s):
        return Image.open(os.path.join(R12F, f"rabbit_{n}{'_L' if s == 240 else ''}@3x.png")).convert("RGBA")
    W = 20 + 7 * 250
    b3 = Image.new("RGB", (W, 70 + 2 * 470), BG); d3 = ImageDraw.Draw(b3)
    d3.text((20, 16), "12라운드 → 13라운드, 같은 파일 이름끼리 (둘 다 흰색 기본)", fill=(235, 235, 235), font=font(30, True))
    st = stats("FINAL", D.CHAR)
    for row, (title, g240, g36) in enumerate([
            ("12라운드: 귀 = 머리 × 1.52 · 눈 3.2px(머리의 43%) · 배율 1.09 · 쉼이 길고 낮음 · 정지 앞발 막대",
             lambda n: old(n, 240), lambda n: old(n, 108).resize((36, 36), Image.BOX)),
            (f"13라운드: 귀 = 머리 × {st['ear_head']:.2f}, 왼쪽 귀 처짐 · 눈 {st['eye']:.1f}px(머리의 {st['eye_head']*100:.0f}%), 낮고 넓게 · 배율 {st['scale']:.2f} · 앉아서 조는 쉼",
             lambda n: fr(n, 240), lambda n: fr(n, 36))]):
        y = 70 + row * 470
        d3.text((20, y), title, fill=CPU if row == 1 else (200, 200, 200), font=font(19, True))
        for i, n in enumerate(ALL_FINAL):
            x = 20 + i * 250
            b3.paste(tile(g240(n)), (x, y + 34)); band(d3, x, y + 34, 240)
            d3.text((x, y + 278), n, fill=(170, 170, 170), font=font(14))
            b3.paste(tile(g36(n), 108), (x, y + 302)); band(d3, x, y + 302, 108)
            b3.paste(tile(g36(n)), (x + 125, y + 338)); band(d3, x + 125, y + 338, 36)
    b3.save(os.path.join(SHEETS, "before_after.png"), optimize=True)
    print("before_after.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="all")
    ap.add_argument("--color"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.color:
        out = a.out or os.path.join(CW, a.color.lstrip("#").lower())
        c0 = hexrgb(a.color); export_set((c0, tuple(int(v * SHADE) for v in c0)), out); print(out); sys.exit(0)
    order = [("silhouettes", [silhouettes]), ("face", [face, proportions]), ("model", [model]), ("expr", [expressions]),
             ("final", [final]), ("colorways", [colorways]), ("compare", [compare])]
    for name, fns in order:
        if a.cmd in (name, "all"):
            for fn in fns:
                fn()
