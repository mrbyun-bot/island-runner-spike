#!/usr/bin/env python3
"""9라운드: 토끼 한 마리를 처음부터.

python3 art/round9/src/build_rabbit.py explore      12변형 정지 포즈 → sheets/explore_12.png
python3 art/round9/src/build_rabbit.py iter         반복 개선 회차별 시트 → sheets/iter_N.png
python3 art/round9/src/build_rabbit.py keyposes     달리기 키 포즈 8장 → sheets/runcycle_keyposes.png
python3 art/round9/src/build_rabbit.py final        최종 7장·GIF·시트·아일랜드 한 줄·frame_diff.md·SVG
python3 art/round9/src/build_rabbit.py all          위 전부

규칙: 한 가지 몸색(+ 고른 경우만 같은 계열 밝은 톤 하나), 윤곽선·음영 없음, 눈은 먹색 + 작은 흰 점.
아일랜드에서 보이는 곳은 y 15~93(108 기준). 7장 합친 테두리를 y 16~92 에 맞춘다.
"""
import math, os, sys, json
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rabbit_geom import render, shrink, N, K, EYE, svg_path   # noqa: E402
from rabbit_model import P, build, shift, bbox, STILL           # noqa: E402

ROOT = os.path.dirname(HERE)
SHEETS = os.path.join(ROOT, "sheets")
FRAMES = os.path.join(ROOT, "frames")
GIFS = os.path.join(ROOT, "gif")
SVGD = os.path.join(ROOT, "svg")
BG = (0, 0, 0)


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def font(sz, bold=False):
    f = "/usr/share/fonts/truetype/nanum/" + ("NanumGothicBold.ttf" if bold else "NanumGothic.ttf")
    return ImageFont.truetype(f, sz) if os.path.exists(f) else ImageFont.load_default()


# ------------------------------------------------------------------ 12변형
VARIANTS = [
    ("A", "곧은 귀(기준)", P()),
    ("B", "먼 귀 끝만 접힘", P(color="#A9D7FF", eFoldFar=(0.55, -70))),
    ("C", "처진 귀(롭)", P(color="#E9BA8C", lop=True, eL=22, eW=9.5)),
    ("D", "귀 끝이 뒤로 말림", P(color="#BCDDA2", eCurl=-55, eL=27)),
    ("E", "아주 긴 귀", P(color="#FFC4A0", eL=34, eW=8.0)),
    ("F", "짧고 넓은 잎 귀", P(color="#9FE5C8", eL=20, eW=11.5, eSp=26)),
    ("G", "큰 눈, 낮게", P(color="#A9D7FF", eyeR=4.6, eyeRy=5.1, eyeGap=10.4, eyeLow=0.22)),
    ("H", "볼 통통(찹쌀떡 얼굴)", P(color="#FFC4A0", cheek=0.8, hsx=1.12)),
    ("I", "큰 꼬리 방울", P(color="#BCDDA2", tail=8.0)),
    ("J", "몸 통통, 머리 작게", P(color="#E9BA8C", hr=14.5, brx=18, bry=14.5, hx=11, hy=-13)),
    ("K", "보조 톤(귀 안·배)", P(color="#FFC4A0", tone="#FFE0CC", belly=True)),
    ("L", "앞머리 한 가닥", P(color="#9FE5C8", tuft=True)),
]


def fit_for(figs, top=16, bot=92, left=4, right=104):
    xs0, ys0, xs1, ys1 = zip(*[bbox(f) for f in figs])
    x0, y0, x1, y1 = min(xs0), min(ys0), max(xs1), max(ys1)
    s = min((bot - top) / (y1 - y0), (right - left) / (x1 - x0))
    dy = bot - y1 * s
    dx = 54 - (x0 + x1) / 2 * s
    return s, dx, dy


def draw(p, pose, fit):
    f = shift(build(p, pose), *fit)
    tone = hexrgb(p["tone"]) if p["tone"] else None
    return render(f, hexrgb(p["color"]), tone)


def tile(im, size=None):
    t = Image.new("RGBA", im.size, BG + (255,)); t.alpha_composite(im)
    t = t.convert("RGB")
    return t if size is None else t.resize((size, size), Image.NEAREST)


def band(dr, x, y, s):
    """아일랜드에서 잘리는 위아래(15/108, 15/108) 를 회색 선으로 표시."""
    c = (55, 55, 55)
    dr.line([x, y + round(15 / 108 * s), x + s - 1, y + round(15 / 108 * s)], fill=c)
    dr.line([x, y + round(93 / 108 * s), x + s - 1, y + round(93 / 108 * s)], fill=c)


def _explore_job(i):
    key, name, p = VARIANTS[i]
    p = dict(p, legacy=True)       # 탐색 당시 그리는 방식 그대로(반복에서 바꾼 머리 녹이기·앞발 위치 빼고)
    fig = build(p, {})
    big = draw(p, {}, fit_for([fig]))
    return i, {s: shrink(big, hexrgb(p["color"]), s) for s in (36, 108, 240)}


def explore():
    os.makedirs(SHEETS, exist_ok=True)
    with Pool(2) as pool:
        res = dict(pool.imap_unordered(_explore_job, range(len(VARIANTS))))
    scores = json.load(open(os.path.join(HERE, "explore_scores.json"))) if os.path.exists(
        os.path.join(HERE, "explore_scores.json")) else {}
    cw, ch, cols = 640, 330, 3
    rows = math.ceil(len(VARIANTS) / cols)
    W, H = cols * cw + 40, 210 + rows * ch
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 18), "9라운드 탐색: 토끼 12변형 (정지 포즈)", fill=(235, 235, 235), font=font(32, True))
    dr.text((20, 64), "칸마다 왼쪽부터 36px 실제 크기 · 36px 3배 확대 · 108px · 240px.  회색 선 = 아일랜드에서 잘리는 위아래(y 15, 93)",
            fill=(160, 160, 160), font=font(18))
    # 맨 위 한 줄: 12개 36px 실제 크기 나란히
    x = 20
    for i in range(len(VARIANTS)):
        b.paste(tile(res[i][36]), (x, 100)); dr.text((x + 12, 140), VARIANTS[i][0], fill=(140, 140, 140), font=font(14))
        band(dr, x, 100, 36)
        x += 52
    dr.text((x + 10, 110), "36px 12개 한 줄", fill=(120, 120, 120), font=font(15))
    for i, (key, name, p) in enumerate(VARIANTS):
        cx = 20 + (i % cols) * cw; cy = 180 + (i // cols) * ch
        sc = scores.get(key)
        head = f"{key}. {name}"
        dr.text((cx, cy), head, fill=(235, 235, 235), font=font(22, True))
        dr.text((cx, cy + 30), f"{p['color']}" + (f" + {p['tone']}" if p["tone"] else ""), fill=(140, 140, 140), font=font(14))
        y = cy + 56
        b.paste(tile(res[i][36]), (cx, y + 36)); band(dr, cx, y + 36, 36)
        b.paste(tile(res[i][36], 108), (cx + 46, y)); band(dr, cx + 46, y, 108)
        b.paste(tile(res[i][108]), (cx + 164, y)); band(dr, cx + 164, y, 108)
        b.paste(tile(res[i][240]), (cx + 282, y - 10)); band(dr, cx + 282, y - 10, 240)
        if sc:
            dr.text((cx, y + 124), f"읽힘 {sc[0]} · 귀여움 {sc[1]} · 개성 {sc[2]} · 달리기 {sc[3]} = {sum(sc[:4])}",
                    fill=(255, 159, 10) if len(sc) > 4 and sc[4] == "pick" else (200, 200, 200), font=font(16, True))
            if len(sc) > 5:
                dr.text((cx, y + 148), sc[5], fill=(150, 150, 150), font=font(14))
    b.save(os.path.join(SHEETS, "explore_12.png"), optimize=True)
    print("explore_12.png 저장")


# ------------------------------------------------------------------ 반복 개선
from iterations import ITERS, NOTES   # noqa: E402

POSES_ITER = [("정지", {}), ("뻗음(시험)", None), ("모음(시험)", None)]


def _iter_job(arg):
    n, pz = arg
    p = ITERS[n]
    from runcycle import pose_for
    poses = [pose_for(k, p) for k in ("still", "K3", "K5")]
    fit = fit_for([build(p, q) for q in poses])
    big = draw(p, poses[pz], fit)
    return (n, pz), {s: shrink(big, hexrgb(p["color"]), s) for s in (36, 108, 240)}


def iters():
    os.makedirs(SHEETS, exist_ok=True)
    jobs = [(n, pz) for n in range(len(ITERS)) for pz in range(3)]
    with Pool(2) as pool:
        res = dict(pool.imap_unordered(_iter_job, jobs))
    for n in range(1, len(ITERS)):
        top = 70 + len(NOTES[n]) * 24
        W, H = 1500, top + 620
        b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
        dr.text((20, 16), f"반복 {n}회차: 전(윗줄) > 후(아랫줄)", fill=(235, 235, 235), font=font(30, True))
        for k, line in enumerate(NOTES[n]):
            dr.text((20, 62 + k * 24), line, fill=(180, 180, 180), font=font(17))
        for row, m in enumerate((n - 1, n)):
            y = top + 10 + row * 300
            dr.text((20, y + 100), "전" if row == 0 else "후", fill=(255, 159, 10), font=font(28, True))
            x = 70
            for pz in range(3):
                im = res[(m, pz)]
                b.paste(tile(im[36]), (x, y + 36)); band(dr, x, y + 36, 36)
                b.paste(tile(im[36], 108), (x + 44, y)); band(dr, x + 44, y, 108)
                b.paste(tile(im[240]), (x + 160, y)); band(dr, x + 160, y, 240)
                x += 470
            dr.text((70, y + 246), "정지 / 공중 뻗음 / 앞발 착지  (각 36px · 3배 · 240px)", fill=(120, 120, 120), font=font(14))
        b.save(os.path.join(SHEETS, f"iter_{n}.png"), optimize=True)
        print(f"iter_{n}.png 저장")


# ------------------------------------------------------------------ 키 포즈와 최종
from runcycle import KEYS, KEYNAMES, LOOP, pose_for   # noqa: E402

FINAL = ITERS[-1]
ALL_FINAL = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]


def final_fit():
    """실제로 내보내는 7장만으로 크기를 맞춘다(모든 장면이 같은 배율)."""
    return fit_for([build(FINAL, pose_for(k, FINAL)) for k in ALL_FINAL])


def key_fit():
    return fit_for([build(FINAL, pose_for(k, FINAL)) for k in list(KEYS) + ["still"]])


def _key_job(k):
    big = draw(FINAL, pose_for(k, FINAL), key_fit())
    return k, {s: shrink(big, hexrgb(FINAL["color"]), s) for s in (36, 108, 240)}


def keyposes():
    with Pool(2) as pool:
        res = dict(pool.imap_unordered(_key_job, list(KEYS)))
    W, H = 40 + len(KEYS) * 260, 560
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "폴짝 달리기 키 포즈 8장 (주황 = 루프에 고른 4장)", fill=(235, 235, 235), font=font(30, True))
    for i, k in enumerate(KEYS):
        x = 20 + i * 260
        pick = k in LOOP
        dr.text((x, 64), f"{k} {KEYNAMES[k]}" + (f"  → run_{LOOP.index(k)+1}" if pick else ""),
                fill=(255, 159, 10) if pick else (200, 200, 200), font=font(17, True))
        b.paste(tile(res[k][240]), (x, 96)); band(dr, x, 96, 240)
        b.paste(tile(res[k][36], 108), (x, 350)); band(dr, x, 350, 108)
        b.paste(tile(res[k][36]), (x + 130, 386)); band(dr, x + 130, 386, 36)
    dr.text((20, 470), "윗줄 240px · 아래 36px 3배 확대 · 36px 실제. 8장을 한 배율로 맞춰 최종 파일보다 조금 작음", fill=(120, 120, 120), font=font(15))
    b.save(os.path.join(SHEETS, "runcycle_keyposes.png"), optimize=True)
    print("runcycle_keyposes.png 저장")


def _final_job(name):
    big = draw(FINAL, pose_for(name, FINAL), final_fit())
    col = hexrgb(FINAL["color"])
    os.makedirs(FRAMES, exist_ok=True)
    shrink(big, col, 108).save(os.path.join(FRAMES, f"rabbit_{name}@3x.png"), optimize=True)
    shrink(big, col, 240).save(os.path.join(FRAMES, f"rabbit_{name}_L@3x.png"), optimize=True)
    return name, shrink(big, col, 36)


def frame_diff(a, b):
    A = np.asarray(a.convert("RGBA")).astype(int); B = np.asarray(b.convert("RGBA")).astype(int)
    union = (A[..., 3] > 40) | (B[..., 3] > 40)
    ch = (np.abs(A - B).max(axis=2) > 48) & union
    return ch.sum() / max(1, union.sum())


def lum(c):
    c = [x / 255 for x in c]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def final():
    for d in (SHEETS, FRAMES, GIFS, SVGD):
        os.makedirs(d, exist_ok=True)
    with Pool(2) as pool:
        s36 = dict(pool.imap_unordered(_final_job, ALL_FINAL))
    get = lambda n, s: Image.open(os.path.join(FRAMES, f"rabbit_{n}{'_L' if s == 240 else ''}@3x.png")).convert("RGBA")

    # 프레임 차이
    rows = ["# 인접 프레임 픽셀 차이 (9라운드 토끼, 108px)", "",
            "계산: 두 장 중 하나라도 불투명한 픽셀 가운데 색·투명도가 눈에 띄게(채널 차 48 이상) 바뀐 비율. 기준 18% 이상.", "",
            "| 구간 | 차이 | 판정 |", "|---|---|---|"]
    run = [get(f"run_{j}", 108) for j in range(1, 5)]
    ds = []
    for j in range(4):
        d = frame_diff(run[j], run[(j + 1) % 4]); ds.append(d)
        rows.append(f"| run_{j+1} → run_{(j+1)%4+1} | {d*100:.0f}% | {'통과' if d >= 0.18 else '미달'} |")
    dr_ = frame_diff(get("rest_1", 108), get("rest_2", 108))
    rows.append(f"| rest_1 → rest_2 (쉼 숨쉬기, 일부러 작게) | {dr_*100:.0f}% | 기준 없음 |")
    col = hexrgb(FINAL["color"])
    rows += ["", f"몸색 {FINAL['color']}: 검정 바탕 대비 {contrast(col, (0,0,0)):.1f}:1, 눈 먹색 #1D1821 과 {contrast(col, EYE):.1f}:1"]
    if FINAL["tone"]:
        rows.append(f"보조 톤 {FINAL['tone']}: 검정 대비 {contrast(hexrgb(FINAL['tone']), (0,0,0)):.1f}:1")
    open(os.path.join(ROOT, "frame_diff.md"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))

    # GIF: 8fps 한 바퀴 0.5초(4장), 1.0초(8장, 4장 두 번), 2.0초(4장 각 2번씩 = 느린 걸음)
    def gif(frames, durs, path, size):
        ims = [tile(f).convert("P", palette=Image.ADAPTIVE, colors=32) for f in frames]
        ims[0].save(path, save_all=True, append_images=ims[1:], duration=durs, loop=0, disposal=2)
    run240 = [get(f"run_{j}", 240) for j in range(1, 5)]
    # GIF 시간 단위가 10ms 라 125ms 는 120ms 로 깎임 → 130·120 을 번갈아 한 바퀴 정확히 500ms
    gif(run240, [130, 120, 130, 120], os.path.join(GIFS, "rabbit_run_0.5s_8fps.gif"), 240)
    gif(run240, 250, os.path.join(GIFS, "rabbit_run_1.0s_8fps.gif"), 240)
    gif(run240, 500, os.path.join(GIFS, "rabbit_run_2.0s_8fps.gif"), 240)
    # 흐름: 정지 → 달리기 3바퀴 → 쉼 숨쉬기
    flow = [get("still", 240)] * 4 + run240 * 3 + [get("rest_1", 240), get("rest_2", 240)] * 3
    gif(flow, [130 if i % 2 == 0 else 120 for i in range(len(flow))], os.path.join(GIFS, "final_flow.gif"), 240)

    # 최종 시트
    W, H = 20 + 7 * 250, 900
    b = Image.new("RGB", (W, H), BG); dr = ImageDraw.Draw(b)
    dr.text((20, 16), "9라운드 최종 토끼: 달리기 4장 · 쉼 2장 · 정지", fill=(235, 235, 235), font=font(32, True))
    dr.text((20, 60), f"몸색 {FINAL['color']}" + (f" + 보조 톤 {FINAL['tone']}" if FINAL["tone"] else "")
            + f" · 검정 대비 {contrast(col,(0,0,0)):.1f}:1 · 인접 프레임 차이 최소 {min(ds)*100:.0f}% (기준 18%)",
            fill=(160, 160, 160), font=font(18))
    x = 20
    for n in ALL_FINAL:
        b.paste(tile(get(n, 240)), (x, 100)); band(dr, x, 100, 240)
        dr.text((x, 344), n, fill=(200, 200, 200), font=font(16, True))
        x += 250
    x = 20
    for n in ALL_FINAL:
        b.paste(tile(s36[n], 108), (x, 400)); band(dr, x, 400, 108)
        x += 118
    dr.text((20, 515), "36px 를 3배 확대", fill=(130, 130, 130), font=font(15))
    x = 20
    for n in ALL_FINAL:
        b.paste(tile(s36[n]), (x, 560)); band(dr, x, 560, 36)
        x += 50
    dr.text((20, 602), "36px 실제 크기", fill=(130, 130, 130), font=font(15))
    x = 20
    for n in ALL_FINAL:
        b.paste(tile(get(n, 108)), (x, 640)); band(dr, x, 640, 108)
        x += 118
    dr.text((20, 755), "108px (@3x 내보낸 파일)", fill=(130, 130, 130), font=font(15))
    b.save(os.path.join(SHEETS, "final.png"), optimize=True)

    # 7장이 240 줄에 다 안 들어가면 두 줄로: 위 코드에서 6장 이후는 겹치지 않게 다시 배치
    # 아일랜드 한 줄(실제 칸 높이로 잘라서): 검은 알약 안에 36px 토끼, 위아래 15px(108 기준 → 36 기준 5px) 잘림
    pill_h = 36 - 10
    strip = Image.new("RGB", (36 * 8 + 120, pill_h + 20), BG)
    sd = ImageDraw.Draw(strip)
    sd.rounded_rectangle([4, 4, strip.width - 5, strip.height - 5], radius=(strip.height - 8) // 2, outline=(40, 40, 40))
    x = 24
    for n in ["run_1", "run_2", "run_3", "run_4", "still", "rest_1"]:
        strip.paste(tile(s36[n]).crop((0, 5, 36, 31)), (x, 10)); x += 44
    strip.save(os.path.join(SHEETS, "island_strip_actual.png"))
    strip.resize((strip.width * 3, strip.height * 3), Image.NEAREST).save(os.path.join(SHEETS, "island_strip_x3.png"))
    import shutil
    shutil.copy(os.path.join(SHEETS, "island_strip_x3.png"), os.path.join(ROOT, "island_strip_x3.png"))

    # 4장 이음 확인 시트(run_1..4, run_1 다시)
    seq = ["run_1", "run_2", "run_3", "run_4", "run_1"]
    b2 = Image.new("RGB", (40 + 5 * 250, 330), BG); d2 = ImageDraw.Draw(b2)
    d2.text((20, 12), "루프 이음 확인: run_1 → 2 → 3 → 4 → 다시 1  (각 칸 아래 숫자 = 앞 칸과의 차이)", fill=(235, 235, 235), font=font(22, True))
    for i, n in enumerate(seq):
        b2.paste(tile(get(n, 240)), (20 + i * 250, 56)); band(d2, 20 + i * 250, 56, 240)
        d2.text((20 + i * 250, 302), n + ("" if i == 0 else f"  ({ds[(i-1)%4]*100:.0f}%)"), fill=(200, 200, 200), font=font(16))
    b2.save(os.path.join(SHEETS, "loop_check.png"), optimize=True)

    # SVG 원본(정지·달리기 4장): 겹친 도형 + 가우시안 흐림·문턱 필터로 이음새를 녹인 구조
    for n in ALL_FINAL:
        fig = shift(build(FINAL, pose_for(n, FINAL)), *final_fit())
        write_svg(fig, os.path.join(SVGD, f"rabbit_{n}.svg"))
    print("final 완료")


def write_svg(fig, path):
    col = FINAL["color"]
    s_core = fig["s_core"]; s_join = fig["s_join"]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108" width="108" height="108">',
           '<defs>',
           f'<filter id="goo" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur in="SourceAlpha" stdDeviation="{s_core:.2f}"/>'
           '<feComponentTransfer result="a"><feFuncA type="discrete" tableValues="0 1"/></feComponentTransfer>'
           f'<feFlood flood-color="{col}"/><feComposite in2="a" operator="in"/></filter>',
           f'<filter id="join" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur in="SourceAlpha" stdDeviation="{s_join:.2f}"/>'
           '<feComponentTransfer result="a"><feFuncA type="discrete" tableValues="0 1"/></feComponentTransfer>'
           f'<feFlood flood-color="{col}"/><feComposite in2="a" operator="in"/></filter>',
           '</defs>',
           f'<g id="body" fill="{col}" filter="url(#join)">',
           '<g id="core" filter="url(#goo)">']
    for a in fig["core"]:
        out.append(f'<path d="{svg_path(a)}"/>')
    out.append('</g><g id="head">')
    for a in fig["head"]:
        out.append(f'<path d="{svg_path(a)}"/>')
    out.append('</g><g id="ears-legs">')
    for a in fig["thin"]:
        out.append(f'<path d="{svg_path(a, 2)}"/>')
    out.append('</g></g><g id="eyes">')
    for (cx, cy, rx, ry) in fig.get("eyes", []):
        r = max(0.85, min(rx, ry) * 0.36)
        out.append(f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="#1D1821"/>')
        out.append(f'<circle cx="{cx + rx*0.30:.2f}" cy="{cy - ry*0.36:.2f}" r="{r:.2f}" fill="#FFFFFF"/>')
    for (cx, cy, w) in fig.get("closed", []):
        out.append(f'<path d="M{cx-w:.2f},{cy:.2f} Q{cx:.2f},{cy + w:.2f} {cx+w:.2f},{cy:.2f}" fill="none" '
                   f'stroke="#1D1821" stroke-width="2.0" stroke-linecap="round"/>')
    out.append('</g></svg>')
    open(path, "w").write("\n".join(out))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("explore", "all"):
        explore()
    if cmd in ("iter", "all"):
        iters()
    if cmd in ("keyposes", "all"):
        keyposes()
    if cmd in ("final", "all"):
        final()
