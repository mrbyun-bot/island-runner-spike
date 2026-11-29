#!/usr/bin/env python3
"""14라운드 최종 2종(모두 tofu, 포실 puff): 앱 파일·모델 시트·표정·점 그림 대 벡터·색 세트·GIF."""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from core14 import (render, on_black, fit, to36, x3, sil36, frame_diff, Pose, circ, ell, squircle, cap,
                    blob, leg, GROUND, place_eyes)  # noqa
from chars14 import puff, tofu  # noqa
from build14 import (font, SHEETS, GIFS, FRAMES, CW, COLORS, WHITE, WFAR, BG, TXT, DIM, ACC, RUN, ALL,
                     save_gif, cpair, metrics)  # noqa

FINALS = [
    dict(id="tofu", name="모두", fn=tofu,
         v=dict(A=6.9, B=5.9, n=4.2, leg=2.6, legr=1.25, ey=1.0, ex=-0.3),
         names="두부 / 네모 / 모두"),
    dict(id="puff", name="포실", fn=puff,
         v=dict(fur="tail", tuft="none", legr=0.95, bump=1.7, bumpw=0.35, ey=0.9),
         names="쌩이 / 콩다리 / 포실"),
]
LAB = {"run_1": "run_1 가까운 발 착지", "run_2": "run_2 박차고 공중", "run_3": "run_3 먼 발 착지",
       "run_4": "run_4 공중", "rest_1": "rest_1 쉼(숨 내쉼)", "rest_2": "rest_2 쉼(숨 들이쉼)", "still": "still 정지"}


def poses(f, color=None):
    P, s = fit(f["fn"](f["v"]))
    return P, s


# ------------------------------------------------------------ 앱 파일
def export(f, outdir, color=WHITE, far=WFAR):
    P, s = poses(f)
    os.makedirs(outdir, exist_ok=True)
    for key in ALL:
        render(P[key], color, far, "vector", 108).save(os.path.join(outdir, f"{f['id']}_{key}@3x.png"))
        render(P[key], color, far, "vector", 240).save(os.path.join(outdir, f"{f['id']}_{key}_L@3x.png"))
    return P, s


def check_box(P):
    """아일랜드 보이는 칸(y15~93) 밖 픽셀 수."""
    bad = 0
    for key in ALL:
        a = np.asarray(render(P[key], WHITE, WFAR, "vector", 108).split()[-1])
        bad += int((a[:15] > 8).sum() + (a[93:] > 8).sum())
    return bad


# ------------------------------------------------------------ 최종 7장 시트
def final_sheet(f, P, s, m):
    W, H = 1220, 760
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 16), f"{f['name']} ({f['id']}) 최종 7장 · 흰색 기본", fill=TXT, font=font(28, True))
    d.text((20, 56), "1줄: 108px(아일랜드 실제 픽셀)를 2배 · 2줄: 36px 실제 크기 · 3줄: 36px 3배. 빨간 선 = 아일랜드에서 보이는 칸(y15~93).",
           fill=DIM, font=font(16))
    for k, key in enumerate(ALL):
        x = 20 + k * 170
        big = on_black(render(P[key], WHITE, WFAR, "vector")).resize((162, 162), Image.NEAREST)
        dd = ImageDraw.Draw(big)
        dd.line([(0, 22), (161, 22)], fill=(120, 30, 30))
        dd.line([(0, 186 * 0 + 139), (161, 139)], fill=(120, 30, 30))
        im.paste(big, (x, 96))
        d.text((x, 264), LAB[key], fill=TXT, font=font(13))
        t36 = to36(render(P[key], WHITE, WFAR, "vector"))
        im.paste(t36, (x + 63, 296))
        im.paste(x3(t36), (x + 27, 346))
    y = 480
    d.text((20, y), "달리기 순서와 시간", fill=TXT, font=font(18, True))
    d.text((20, y + 30), "보통: run_1, 2, 3, 4 순서로 장당 0.25초(한 바퀴 1초) · 빠름: 같은 4장을 장당 0.125초(한 바퀴 0.5초) · 쉼: rest_1, rest_2 를 장당 0.6초",
           fill=DIM, font=font(15))
    d.text((20, y + 70), "36px 실루엣 수치", fill=TXT, font=font(18, True))
    lines = [
        "인접 장 차이 " + " · ".join(f"{a * 100:.0f}%" for a in m["adj"]) + "  (13라운드 토끼 61·61·72·71%)",
        f"run_1↔run_3 {m['r13'] * 100:.0f}% · run_2↔run_4 {m['r24'] * 100:.0f}%  (가까운/먼 다리 색과 몸 기울기로 4장이 서로 다름)",
        f"머리 꼭대기 위아래 {m['bob']}칸(={m['bob'] * 3}px) · 쉼 두 장 {m['rest'] * 100:.0f}% · 정지↔run_1 {m['still'] * 100:.0f}%",
        f"설계 배율 {s:.2f} · 아일랜드 칸 밖 픽셀 {check_box(P)}개",
    ]
    for i, l in enumerate(lines):
        d.text((20, y + 100 + i * 26), l, fill=TXT, font=font(15))
    im.save(os.path.join(SHEETS, f"final_{f['id']}.png"))


# ------------------------------------------------------------ 모델 시트
def views(f, s):
    """정면·뒤·완전 옆. 같은 배율 s, 같은 땅."""
    v = f["v"]
    out = {}
    if f["id"] == "tofu":
        A, B, n, L, R = v["A"], v["B"], v["n"], v["leg"], v["legr"]
        cy = -B + 1.3
        W2 = A * 0.86
        for name in ("front", "back", "profile"):
            p = Pose(0)
            w = W2 if name != "profile" else A
            if name == "profile":
                p.add("far", cap((-1.8, -0.2), (-1.8, 2 * L), R, R)); p.add("far", ell(-1.4, 2 * L + 0.15, 1.45, 1.0))
            else:
                for sx in (-2.2, 2.2):
                    p.add("body", cap((sx, -0.2), (sx, 2 * L), R, R)); p.add("body", ell(sx, 2 * L + 0.15, 1.3, 1.0))
            p.add("body", squircle(0.0, cy, w, B, n))
            if name == "profile":
                p.add("body", cap((1.6, -0.2), (1.6, 2 * L), R, R)); p.add("body", ell(2.0, 2 * L + 0.15, 1.45, 1.0))
                p.eye(w - 1.6, cy + v["ey"], "open")
            elif name == "front":
                p.eye(-1.6, cy + v["ey"], "open"); p.eye(1.6, cy + v["ey"], "open")
            out[name] = p
    else:
        R0 = 6.6
        cy = -R0 + 1.2
        L = 4.0
        for name in ("front", "back", "profile"):
            p = Pose(0)
            hips = (-1.4, 1.4) if name != "profile" else (-0.6, 1.4)
            for k, hx in enumerate(hips):
                lay = "far" if (name == "profile" and k == 0) else "body"
                for pts in leg((hx, 0), L, L + 0.1, 0, 0, v["legr"], (1.35 if name == "profile" else 1.1, 0.95)):
                    p.add(lay, pts)
            ctrl = []
            for k in range(16):
                a = 2 * math.pi * k / 16
                r = R0
                if name == "profile" and k == 8:
                    r += v["bump"]
                ctrl.append((r * math.cos(a), cy + r * math.sin(a)))
            p.add("body", blob(ctrl, 6))
            if name == "front":
                p.eye(-1.6, cy + v["ey"], "open"); p.eye(1.6, cy + v["ey"], "open")
            elif name == "profile":
                p.eye(R0 - 1.7, cy + v["ey"], "open")
            out[name] = p
    res = {}
    for k, p in out.items():
        g = p.grounded()
        xs = [x for x, _ in g.allpts()]
        xm = (max(xs) + min(xs)) / 2
        q = Pose(0)
        q.ops = [(l, o, [(18 + s * (x - xm), GROUND + s * y) for x, y in pts]) for l, o, pts in g.ops]
        q.eyes = [dict(e, x=18 + s * (e["x"] - xm), y=GROUND + s * e["y"]) for e in g.eyes]
        res[k] = q
    return res


def grid_numbers(P):
    """정지 자세에서 36칸 격자로 잰 숫자."""
    a = sil36(render(P["still"], WHITE, WFAR, "vector"))
    rows = np.where(a.any(1))[0]; cols = np.where(a.any(0))[0]
    eyes = place_eyes(P["still"].eyes, a)
    ey = [y0 for _, _, y0 in eyes]
    ex = sorted(x0 for _, x0, _ in eyes)
    return dict(h=int(rows[-1] - rows[0] + 1), w=int(cols[-1] - cols[0] + 1), top=int(rows[0]), bottom=int(rows[-1]),
                eye_top=min(ey), eye_gap=(ex[1] - ex[0] - 2) if len(ex) > 1 else 0)


def model_sheet(f, P, s):
    V = views(f, s)
    W, H = 1240, 900
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 16), f"{f['name']} ({f['id']}) 모델 시트", fill=TXT, font=font(28, True))
    d.text((20, 56), "240px(_L 크기). 가는 선 = 36칸 격자 3칸마다. 가로선: 파랑 = 머리 위, 노랑 = 눈 위, 회색 = 땅.", fill=DIM, font=font(16))
    items = [("옆(앱 방향, 얼굴 3/4)", P["still"]), ("정면", V["front"]), ("뒤", V["back"]), ("완전 옆", V["profile"])]
    gn = grid_numbers(P)
    for k, (lab, p) in enumerate(items):
        x = 20 + k * 300
        img = on_black(render(p, WHITE, WFAR, "vector", 240))
        dd = ImageDraw.Draw(img)
        u = 240 / 36
        for g in range(0, 37, 3):
            dd.line([(g * u, 0), (g * u, 239)], fill=(34, 34, 40))
            dd.line([(0, g * u), (239, g * u)], fill=(34, 34, 40))
        for yy, col in ((gn["top"], (90, 160, 255)), (gn["eye_top"], (255, 200, 60)), (GROUND, (120, 120, 120))):
            dd.line([(0, yy * u), (239, yy * u)], fill=col)
        im.paste(Image.alpha_composite(Image.new("RGBA", img.size), img.convert("RGBA")).convert("RGB"), (x, 96))
        # 그림을 선 위에 다시 얹기
        top = render(p, WHITE, WFAR, "vector", 240)
        im.paste(top, (x, 96), top)
        d.text((x, 344), lab, fill=TXT, font=font(16, True))
    y = 390
    d.text((20, y), "36칸 격자 숫자(정지, 1칸 = 1pt = 3px)", fill=TXT, font=font(18, True))
    nums = [f"전체 높이 {gn['h']}칸 · 폭 {gn['w']}칸 · 머리 위 y{gn['top']} · 땅 y30 (보이는 칸 y5~30)",
            f"눈 2x2칸(6x6.7px 타원) · 두 눈 사이 {gn['eye_gap']}칸 · 눈 위 끝 y{gn['eye_top']}(머리 위에서 {gn['eye_top'] - gn['top']}칸)",
            "눈은 늘 격자 칸에 맞춰 찍는다(벡터라도 눈 자리는 칸 단위). 먼 눈과 앞 가장자리 사이 1칸 이상."]
    if f["id"] == "tofu":
        v = f["v"]
        nums.append(f"몸 가로:세로 = {v['A'] / v['B']:.2f}:1, 모서리 지수 {v['n']}(4 = 둥근 네모, 2 = 타원) · 다리 길이 {2 * v['leg'] * s:.1f}칸 · 다리 굵기 {2 * v['legr'] * s:.1f}칸")
        nums.append("형태 언어: 몸 = 네모(듬직), 다리 끝 = 원. 각진 모서리는 만들지 않는다. 눈은 몸 가운데보다 아래.")
    else:
        v = f["v"]
        nums.append(f"몸 지름 {2 * 6.6 * s:.1f}칸 · 다리 길이 {2 * 4.0 * s:.1f}칸(몸 지름의 {8.0 / 13.2:.2f}배) · 다리 굵기 {2 * v['legr'] * s:.1f}칸 · 뒤통수 털 {v['bump'] * s:.1f}칸")
        nums.append("형태 언어: 몸 = 원, 뒤통수 털 = 뒤로 누운 삼각, 다리 = 가는 직선 둘. 정면·뒤에서는 털이 몸에 가려 둥근 공으로 보인다.")
    for i, l in enumerate(nums):
        d.text((20, y + 34 + i * 26), l, fill=TXT, font=font(15))
    y = 560
    d.text((20, y), "색 지정", fill=TXT, font=font(18, True))
    for i, (lab, c) in enumerate([("몸 #F4F1EC (사용자 선택)", WHITE), ("먼 다리 #B8B4AE (몸색 x0.70 규칙, 흰색만 지정값)", WFAR), ("눈 #141016 (모든 색 같음)", (20, 16, 22))]):
        d.rectangle([20, y + 34 + i * 34, 48, y + 60 + i * 34], fill=c, outline=(90, 90, 90))
        d.text((60, y + 38 + i * 34), lab, fill=TXT, font=font(15))
    d.text((20, y + 150), "하지 않는 것: 입, 코, 볼 터치, 윤곽선, 그라데이션, 그림자, 눈 반짝이, 눈이 몸 가장자리에 닿는 배치", fill=DIM, font=font(15))
    # 크기별
    y = 560
    x0 = 640
    d.text((x0, y), "크기별 (36 · 80 · 200)", fill=TXT, font=font(18, True))
    big = render(P["still"], WHITE, WFAR, "vector", 240)
    for i, sz in enumerate((36, 80, 200)):
        t = on_black(big).resize((sz, sz), Image.LANCZOS)
        im.paste(t, (x0 + [0, 50, 150][i], y + 40 + (200 - sz)))
    im.save(os.path.join(SHEETS, f"model_sheet_{f['id']}.png"))


# ------------------------------------------------------------ 표정
def expressions(f, P):
    modes = [("쉼 · 졸림", "closed"), ("보통 · 담담", "open"), ("빠름 · 진지", "focus"), ("완료 · 만족", "happy")]
    W, H = 900, 470
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 16), f"{f['name']} 표정 4종 (같은 정지 자세, 눈만 바꿈)", fill=TXT, font=font(24, True))
    d.text((20, 52), "위 108px 2배 · 아래 36px 실제 크기와 3배. 앱 7장에는 쉼(감은 눈)·보통(둥근 눈)만 들어간다.", fill=DIM, font=font(15))
    S = []
    for k, (lab, mode) in enumerate(modes):
        p = Pose(0); p.ops = P["still"].ops; p.eyes = [dict(e, mode=mode) for e in P["still"].eyes]
        r = render(p, WHITE, WFAR, "vector")
        im.paste(on_black(r).resize((200, 200), Image.NEAREST), (20 + k * 215, 84))
        t = to36(r)
        im.paste(t, (20 + k * 215, 300)); im.paste(x3(t), (70 + k * 215, 300))
        d.text((20 + k * 215, 420), lab, fill=TXT, font=font(16, True))
        S.append(np.asarray(t).astype(int))
    pairs = []
    for i in range(4):
        for j in range(i + 1, 4):
            pairs.append(f"{modes[i][0].split()[0]}↔{modes[j][0].split()[0]} {int((np.abs(S[i] - S[j]).sum(2) > 60).sum())}")
    d.text((20, 446), "36px 에서 다른 칸 수: " + " · ".join(pairs), fill=DIM, font=font(13))
    im.save(os.path.join(SHEETS, f"expressions_{f['id']}.png"))
    return pairs


# ------------------------------------------------------------ 점 그림 대 벡터
def edge_stats(im108):
    t = np.asarray(im108.split()[-1].resize((36, 36), Image.BOX)).astype(float) / 255
    part = ((t > 0.15) & (t < 0.85)).sum() / max((t > 0.15).sum(), 1)
    rgb = np.asarray(to36(im108)).astype(float)
    return part


def eye_dark(im108, P_key_eyes, sil):
    t = np.asarray(to36(im108)).astype(float).mean(2)
    vals = []
    for e, x0, y0 in place_eyes(P_key_eyes, sil):
        vals.append(t[y0:y0 + 2, x0:x0 + 2].max())
    return max(vals) if vals else 0


def pixel_vs_vector(data):
    W, H = 1260, 120 + 330 * len(data)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 16), "① 실제 크기 점 그림(36칸 → 정수 3배) 대 ② 매끈한 벡터(108px 직접)", fill=TXT, font=font(24, True))
    d.text((20, 54), "같은 도형, 같은 눈 자리. 왼쪽 묶음 = ① 점 그림, 오른쪽 묶음 = ② 벡터. 각 묶음: 108px 2배(아일랜드 실제 픽셀) · 36px · 240px(_L) 절반.",
           fill=DIM, font=font(15))
    rows = []
    for r, (f, P, s) in enumerate(data):
        y = 96 + r * 330
        d.text((20, y), f"{f['name']} ({f['id']}) · run_1 / still", fill=TXT, font=font(18, True))
        stats = {}
        for j, mode in enumerate(("pixel", "vector")):
            x = 20 + j * 620
            d.text((x, y + 28), "① 점 그림" if mode == "pixel" else "② 벡터", fill=ACC, font=font(16, True))
            for k, key in enumerate(("run_1", "still")):
                r108 = render(P[key], WHITE, WFAR, mode, 108)
                im.paste(on_black(r108).resize((216, 216), Image.NEAREST), (x + k * 300, y + 54))
                im.paste(to36(r108), (x + k * 300 + 224, y + 54))
                im.paste(on_black(render(P[key], WHITE, WFAR, mode, 240)).resize((120, 120), Image.LANCZOS), (x + k * 300 + 224 - 50, y + 150))
            r108 = render(P["run_1"], WHITE, WFAR, mode, 108)
            stats[mode] = (edge_stats(r108), eye_dark(r108, P["run_1"].eyes, sil36(r108)))
        d.text((20, y + 280), f"36px 가장자리 회색 칸 비율: ① {stats['pixel'][0] * 100:.0f}%  ② {stats['vector'][0] * 100:.0f}%   ·   "
               f"36px 눈 칸 중 가장 밝은 값(낮을수록 또렷): ① {stats['pixel'][1]:.0f}  ② {stats['vector'][1]:.0f}", fill=TXT, font=font(15))
        rows.append((f["id"], stats))
    im.save(os.path.join(SHEETS, "pixel_vs_vector.png"))
    return rows


# ------------------------------------------------------------ GIF
def gifs(data):
    for f, P, s in data:
        fr = []
        for key in RUN:
            t = x3(to36(render(P[key], WHITE, WFAR, "vector")))
            g = Image.new("RGB", (132, 150), BG); g.paste(t, (12, 12))
            ImageDraw.Draw(g).text((12, 126), f"{f['name']} 0.5초", fill=DIM, font=font(13)); fr.append(g)
        save_gif(fr, os.path.join(GIFS, f"final_{f['id']}_36px_x3.gif"), [120, 130, 120, 130])
    # 두 후보 x 쉼·보통·빠름, 위 108px 실제 픽셀, 아래 36px 3배. 0.125초 박자, 24박(3초)
    frames = []
    for t in range(24):
        g = Image.new("RGB", (3 * 124 * 2 + 60, 2 * 300 + 40), BG)
        dd = ImageDraw.Draw(g)
        dd.text((14, 8), "쉼(장당 0.625초) · 보통(장당 0.25초) · 빠름(장당 0.125초)  — 위 108px 실제 픽셀, 아래 36px 3배", fill=TXT, font=font(14, True))
        for r, (f, P, s) in enumerate(data):
            keys = [("rest_1", "rest_2")[(t // 5) % 2], RUN[(t // 2) % 4], RUN[t % 4]]
            for j, key in enumerate(keys):
                x = 14 + r * 400 + j * 124
                rr = render(P[key], WHITE, WFAR, "vector")
                g.paste(on_black(rr), (x, 40))
                g.paste(x3(to36(rr)), (x, 160))
                dd.text((x, 272), ["쉼", "보통", "빠름"][j], fill=DIM, font=font(13))
            dd.text((14 + r * 400, 296), f"{f['name']} ({f['id']})", fill=TXT, font=font(16, True))
        frames.append(g.crop((0, 0, g.width, 330)))
    save_gif(frames, os.path.join(GIFS, "finals_speeds.gif"), [120, 130] * 12)


# ------------------------------------------------------------ 진입점
def finals():
    data, report = [], []
    for f in FINALS:
        P, s = export(f, FRAMES)
        m = metrics(P, "vector")
        final_sheet(f, P, s, m)
        model_sheet(f, P, s)
        ex = expressions(f, P)
        data.append((f, P, s))
        report.append((f["id"], s, m, ex, check_box(P), grid_numbers(P)))
    pv = pixel_vs_vector(data)
    gifs(data)
    with open(os.path.join(SHEETS, "frame_diff.md"), "w") as fp:
        fp.write("# 14라운드 최종 2종 수치 (36px 실루엣, 벡터)\n\n")
        for cid, s, m, ex, bad, gn in report:
            fp.write(f"## {cid}\n- 배율 {s:.2f}, 아일랜드 칸 밖 픽셀 {bad}\n")
            fp.write("- 인접 장 차이 " + " · ".join(f"{a * 100:.0f}%" for a in m["adj"]) + "\n")
            fp.write(f"- run_1↔run_3 {m['r13'] * 100:.0f}%, run_2↔run_4 {m['r24'] * 100:.0f}%, 머리 위아래 {m['bob']}칸, 쉼 두 장 {m['rest'] * 100:.0f}%, 정지↔run_1 {m['still'] * 100:.0f}%\n")
            fp.write(f"- 격자 숫자 {gn}\n- 표정 36px 다른 칸: {', '.join(ex)}\n\n")
        fp.write("## 점 그림 대 벡터(run_1)\n")
        for cid, st in pv:
            fp.write(f"- {cid}: 가장자리 회색 칸 ① {st['pixel'][0] * 100:.0f}% ② {st['vector'][0] * 100:.0f}%, 눈 가장 밝은 칸 ① {st['pixel'][1]:.0f} ② {st['vector'][1]:.0f}\n")
    for r in report:
        print(r)
    print(pv)


def _lum(c):
    def l(v):
        v = v / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * l(c[0]) + 0.7152 * l(c[1]) + 0.0722 * l(c[2])


def contrast_black(c):
    return (_lum(c) + 0.05) / 0.05


def colorways():
    W = 40 + 9 * 130
    H = 120 + len(FINALS) * 290 + 60
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 16), "색 9종 (13라운드 colors.json 그대로) · 눈은 모든 색에서 같음", fill=TXT, font=font(24, True))
    d.text((20, 52), "칸마다: 정지·run_2(108px) · 36px. 아래 숫자 = 몸/먼 다리의 검정 대비. CPU 주황 #FF9F0A 와의 거리(RGB).", fill=DIM, font=font(15))
    info = []
    for r, f in enumerate(FINALS):
        P, s = poses(f)
        y = 96 + r * 290
        d.text((20, y), f"{f['name']} ({f['id']})", fill=TXT, font=font(18, True))
        for k, c in enumerate(COLORS):
            col, far = cpair(c)
            out = os.path.join(CW, f["id"], c["id"])
            export(f, out, col, far)
            x = 20 + k * 130
            for j, key in enumerate(("still", "run_2")):
                im.paste(on_black(render(P[key], col, far, "vector")).resize((60, 60), Image.LANCZOS), (x + j * 62, y + 30))
            big = on_black(render(P["run_2"], col, far, "vector"))
            im.paste(big, (x, y + 96))
            im.paste(to36(render(P["still"], col, far, "vector")), (x + 86, y + 204))
            cb, cf = contrast_black(col), contrast_black(far)
            dist = math.dist(col, (255, 159, 10))
            d.text((x, y + 206), c["name"], fill=TXT, font=font(14, True))
            d.text((x, y + 228), f"{cb:.1f}:1 / {cf:.1f}:1", fill=TXT if cf >= 4.5 else ACC, font=font(12))
            d.text((x, y + 246), f"주황과 {dist:.0f}", fill=DIM, font=font(12))
            if r == 0:
                info.append((c["id"], round(cb, 1), round(cf, 1), round(dist)))
    im.save(os.path.join(SHEETS, "colorways.png"))
    json.dump(COLORS, open(os.path.join(CW, "colors.json"), "w"), ensure_ascii=False, indent=1)
    print(info)


if __name__ == "__main__":
    finals()
    colorways()
