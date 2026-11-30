#!/usr/bin/env python3
"""19라운드 산출물 만들기.

python3 art/round19/src/build19.py            모두 (5종: horse cheetah pig deer runner)
  frames     흰색 기본 7장 + _L          → frames/{id}_{run_1..4,rest_1..2,still}@3x.png
  colorways  9색 세트                    → colorways/<id>/<색id>/  (15라운드와 같은 구조)
  sheets     15→16 비교·키 포즈·7장·색 시트, frame_diff.md
  gif        달리기 GIF(36px 3배·108 실제), 아일랜드 띠
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import core19 as C
import animals19 as A
import outfits19 as O

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
D = {k: os.path.join(ROOT, k) for k in ("frames", "colorways", "sheets", "gif")}
for d in D.values():
    os.makedirs(d, exist_ok=True)

IDS = ["horse", "cheetah", "pig", "deer", "runner_m", "runner_f"]     # 시트·GIF 에 보이는 6종
GEN = ["runner_m", "runner_f"]      # 19라운드에서 새로 그리는 것. 동물 4종·옛 runner 는 18라운드 파일을 복사해 둠
PEOPLE = {"runner", "runner_m", "runner_f"}
KO = {"horse": "말", "cheetah": "치타", "pig": "돼지", "deer": "사슴", "runner": "사람", "runner_m": "남자", "runner_f": "여자"}
KEYS = ["still", "run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2"]
RUN = ["run_1", "run_2", "run_3", "run_4"]
PHASE = {
    "horse": ["뒷발 착지", "앞발 뻗음·뒷발 밀기", "선도 앞발 디딤", "모은 공중"],
    "cheetah": ["편 공중", "앞발 착지", "모은 공중", "뒷발 밀기"],
    "pig": ["뻗은 공중", "앞발 착지", "모은 공중", "뒷발 밀기"],
    "deer": ["편 공중", "앞발 착지", "모은 공중", "뒷발 밀기"],
    "runner": ["가까운 발 접지", "공중(추진 뒤)", "먼 발 접지", "공중(추진 뒤)"],
    "runner_m": ["가까운 발 접지", "공중(추진 뒤)", "먼 발 접지", "공중(추진 뒤)"],
    "runner_f": ["가까운 발 접지", "공중(추진 뒤)", "먼 발 접지", "공중(추진 뒤)"],
}
LW = 2.5            # 확정 선 두께(px@108). 15라운드 line_width 시험으로 정함
COLORS = json.load(open(os.path.join(ROOT, "src", "colors.json")))
WHITE = C.hexrgb("#F4F1EC")
WFAR = C.hexrgb("#B8B4AE")
BG = (12, 12, 12)
TXT = (200, 200, 196)
DIM = (130, 130, 126)


def font(sz, bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/nanum/" + ("NanumGothicBold.ttf" if bold else "NanumGothic.ttf"), sz)


def pal_for(c):
    body = C.hexrgb(c["hex"])
    far = C.hexrgb(c["far"]) if c.get("far") else None
    return C.palette(body, far)


WPAL = C.palette(WHITE, WFAR)
# 앱 기본색(사용자 결정 11/30). 파일 세트는 9색 그대로, 시트·GIF 만 이 색으로 보여 준다.
DEFAULT = {"horse": "white", "cheetah": "caramel", "pig": "rose", "deer": "white", "runner": "white",
           "runner_m": O.DEFAULT, "runner_f": O.DEFAULT}
_CID = {c["id"]: c for c in COLORS}


def pal_id(i, cid):
    """같은 색 id 를 동물은 몸색, 사람은 옷 조합으로 해석."""
    return O.pal(cid) if i in ("runner_m", "runner_f") else pal_for(_CID[cid])


def dpal(i):
    return pal_id(i, DEFAULT[i])
_FIT = {}


def fitted(i, lw=LW):
    if (i, lw) not in _FIT:
        _FIT[(i, lw)] = C.fit(A.build(i), lw)
    return _FIT[(i, lw)]


def frames_of(i, pal=None, size=108, lw=LW, line_rgb=None):
    """pal 없으면 frames/ 기본(동물 흰색, 사람 기본 옷 조합). 사람은 바깥 윤곽선만."""
    F, _ = fitted(i, lw)
    person = i in ("runner_m", "runner_f")
    if pal is None:
        pal = O.pal(O.DEFAULT) if person else WPAL
    ol = O.OUTLINE if person else True
    return {k: C.render(F[k], pal, size, lw, line_rgb, outline=ol) for k in KEYS}


# ------------------------------------------------------------------ 측정
def leg_band(im_still):
    a = C.sil36(im_still)
    ys = np.where(a.any(1))[0]
    top, bot = ys[0], ys[-1]
    return int(bot - (bot - top) * 0.30), int(bot)


def metrics(i, fr):
    S = {k: C.sil36(fr[k]) for k in KEYS}
    run = [S[k] for k in RUN]
    adj = [C.frame_diff(run[j], run[(j + 1) % 4]) for j in range(4)]
    tops = [int(np.where(r.any(1))[0][0]) for r in run]
    y0, y1 = leg_band(fr["still"])
    return dict(adj=adj, r13=C.frame_diff(run[0], run[2]), r24=C.frame_diff(run[1], run[3]),
                bob=max(tops) - min(tops), rest=C.frame_diff(S["rest_1"], S["rest_2"]),
                out={k: C.outside_px(fr[k]) for k in KEYS},
                legs={k: C.leg_runs(fr[k], y0, y1) for k in KEYS},
                area={k: int(S[k].sum()) for k in KEYS})


# ------------------------------------------------------------------ 파일
def do_frames():
    for i in GEN:
        for size, suf in ((108, ""), (240, "_L")):
            for k, im in frames_of(i, size=size).items():
                im.save(os.path.join(D["frames"], f"{i}_{k}{suf}@3x.png"))
    print("frames ok")


def _cw_job(arg):
    i, c = arg
    d = os.path.join(D["colorways"], i, c["id"])
    os.makedirs(d, exist_ok=True)
    pal = pal_id(i, c["id"])
    for size, suf in ((108, ""), (240, "_L")):
        for k, im in frames_of(i, pal, size).items():
            im.save(os.path.join(d, f"{i}_{k}{suf}@3x.png"))
    return i, c["id"]


def do_colorways():
    from multiprocessing import Pool
    json.dump(COLORS, open(os.path.join(D["colorways"], "colors.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(O.as_json(), open(os.path.join(D["colorways"], "runner_outfits.json"), "w"), ensure_ascii=False, indent=1)
    with Pool(2) as pool:
        for i, cid in pool.imap_unordered(_cw_job, [(i, c) for i in GEN for c in COLORS]):
            print("colorways", i, cid, flush=True)
    print("colorways ok")


# ------------------------------------------------------------------ 시트
def label(d, xy, s, sz=13, col=TXT, bold=False):
    d.text(xy, s, fill=col, font=font(sz, bold))


def sheet_keys(i, fr, m):
    """정지 + 키 포즈 4장: 108 실제, 36 실제 1배, 36×3."""
    W, H = 16 + 5 * 120, 44 + 114 + 46 + 114 + 40
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    label(d, (16, 10), f"{KO[i]}({i}) — 정지와 달리기 키 포즈. 위: 108px 실제, 가운데: 36px 1배, 아래: 36px 3배", 13, TXT, True)
    names = ["정지"] + [f"{j+1} {PHASE[i][j]}" for j in range(4)]
    for c, k in enumerate(["still"] + RUN):
        x = 16 + c * 120
        im.paste(C.on_black(fr[k]), (x, 44))
        im.paste(C.to36(fr[k]), (x + 36, 44 + 114 + 4))
        im.paste(C.x3(C.to36(fr[k])), (x, 44 + 114 + 46))
        label(d, (x, 44 + 114 + 46 + 112), names[c], 11, DIM)
    a = m["adj"]
    label(d, (16, 26), f"인접 장 차이 {a[0]*100:.0f}·{a[1]*100:.0f}·{a[2]*100:.0f}·{a[3]*100:.0f}%  1↔3 {m['r13']*100:.0f}%  칸 밖 픽셀 {sum(m['out'].values())}", 11, DIM)
    im.save(os.path.join(D["sheets"], f"{i}_keys.png"))


def sheet_all7(i, fr, frL):
    W, H = 16 + 7 * 246, 40 + 240 + 10 + 114 + 30
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    label(d, (16, 10), f"{KO[i]}({i}) 7장 — 위: _L 240px, 아래: 108px 실제", 13, TXT, True)
    for c, k in enumerate(KEYS):
        x = 16 + c * 246
        im.paste(C.on_black(frL[k]), (x, 34))
        im.paste(C.on_black(fr[k]), (x + 66, 34 + 246))
        label(d, (x, 34 + 246 + 112), k, 11, DIM)
    im.save(os.path.join(D["sheets"], f"{i}_all7.png"))


def sheet_colorways():
    W, H = 150 + len(COLORS) * 114, 40 + len(IDS) * 2 * 112
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    label(d, (16, 10), "색 id 9종 × 6종 — 108px 실제(정지, run_2). 동물은 몸색, 사람은 옷 조합(피부·머리카락 공통)", 13)
    for c, col in enumerate(COLORS):
        label(d, (150 + c * 114, 26), col["name"], 11, DIM)
    for r, i in enumerate(IDS):
        y = 42 + r * 224
        label(d, (16, y + 50), KO[i], 14, TXT, True)
        for c, col in enumerate(COLORS):
            fr = frames_of(i, pal_id(i, col["id"]))
            im.paste(C.on_black(fr["still"]), (150 + c * 114, y))
            im.paste(C.on_black(fr["run_2"]), (150 + c * 114, y + 110))
    im.save(os.path.join(D["sheets"], "colorways.png"))


R18 = os.path.join(ROOT, "..", "round18", "colorways")


def sheet_before_after():
    """18라운드 사람(흰색 한 색) ↔ 19라운드 남녀(기본 옷 조합). 108 실제 + 36px 3배, 끝에 _L 240(정지·run_2)."""
    ks = ["still", "run_1", "run_2", "run_3", "run_4", "rest_1"]
    cw = 114
    rh = 248
    rows = [("runner", "사람 18"), ("runner_m", "남자 19"), ("runner_f", "여자 19")]
    W, H = 110 + len(ks) * 2 * cw + 2 * 244, 40 + len(rows) * rh
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    label(d, (16, 10), "18라운드 사람(위)과 19라운드 남녀(기본 옷 조합). 칸마다 108px 실제 + 36px 3배, 오른쪽 두 칸 _L 240px(정지·run_2)", 13)
    for r, (i, tag) in enumerate(rows):
        y = 40 + r * rh
        label(d, (16, y + 40), tag, 14, DIM if r == 0 else TXT, r > 0)
        if i == "runner":
            get = lambda k, suf="": Image.open(os.path.join(R18, "runner", "white", f"runner_{k}{suf}@3x.png")).convert("RGBA")
        else:
            new, newL = frames_of(i, dpal(i)), frames_of(i, dpal(i), 240)
            get = lambda k, suf="", new=new, newL=newL: (newL if suf else new)[k]
        for c, k in enumerate(ks):
            fr = get(k)
            x = 110 + c * 2 * cw
            im.paste(C.on_black(fr), (x, y))
            im.paste(C.x3(C.to36(fr)), (x + cw, y))
            if r == 0:
                label(d, (x, 26), k, 11, DIM)
        for c, k in enumerate(("still", "run_2")):
            im.paste(C.on_black(get(k, "_L")), (110 + len(ks) * 2 * cw + 4 + c * 244, y))
    im.save(os.path.join(D["sheets"], "before_after.png"))


def sheet_outfits():
    """옷 조합 9개 × 남녀: 240px(run_2) + 36px 3배(run_2·still)."""
    cw = 244
    W, H = 90 + len(COLORS) * cw, 70 + 2 * (240 + 120)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    label(d, (16, 10), "사람 옷 조합 9개(앱 색 id 그대로) × 남녀. 위 240px run_2, 아래 36px 3배(run_2·정지). 피부·머리카락은 모두 같음. 기본: " + O.DEFAULT, 13)
    for c, col in enumerate(COLORS):
        x = 90 + c * cw
        nm = O.OUTFITS[col["id"]][3]
        label(d, (x, 30), col["id"] + (" (기본)" if col["id"] == O.DEFAULT else ""), 12, TXT, True)
        label(d, (x, 48), nm, 10, DIM)
        for r, i in enumerate(("runner_m", "runner_f")):
            y = 70 + r * 360
            if c == 0:
                label(d, (16, y + 100), KO[i], 14, TXT, True)
            pal = O.pal(col["id"])
            im.paste(C.on_black(frames_of(i, pal, 240)["run_2"]), (x, y))
            fr = frames_of(i, pal)
            im.paste(C.x3(C.to36(fr["run_2"])), (x, y + 244))
            im.paste(C.x3(C.to36(fr["still"])), (x + 116, y + 244))
    im.save(os.path.join(D["sheets"], "runner_mf_outfits.png"))


def do_sheets():
    sheet_before_after()
    sheet_outfits()
    import eyetrack19      # 눈-머리 표(6종, 19라운드 최종)
    open(os.path.join(D["sheets"], "eye_track.md"), "w").write(eyetrack19.table() + "\n")
    allm = {}
    for i in IDS:
        fr = frames_of(i, dpal(i))
        frL = frames_of(i, dpal(i), size=240)
        m = metrics(i, frames_of(i))
        allm[i] = m
        sheet_keys(i, fr, m)
        sheet_all7(i, fr, frL)
    sheet_colorways()
    # 수치 기록
    L = ["# 19라운드 수치 (36px 검정 위, 밝기 > 40 인 칸 기준)", "",
         "인접 장 차이 = 바뀐 칸 ÷ 두 장을 합친 칸. 기준 18% 이상. 칸 밖 픽셀 = 108px 에서 y15~92 밖의 불투명 픽셀.", "",
         "| 동물 | 배율(px/단위) | run1→2 | 2→3 | 3→4 | 4→1 | 1↔3 | 2↔4 | 머리 위아래(칸) | 쉼 두 장 | 칸 밖 | 36px 다리 조각 run1~4 / 정지 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        m = allm[i]
        s = fitted(i)[1]
        a = m["adj"]
        L.append(f"| {KO[i]} | {s:.2f} | {a[0]*100:.0f}% | {a[1]*100:.0f}% | {a[2]*100:.0f}% | {a[3]*100:.0f}% | {m['r13']*100:.0f}% | "
                 f"{m['r24']*100:.0f}% | {m['bob']} | {m['rest']*100:.0f}% | {sum(m['out'].values())} | "
                 f"{[m['legs'][k] for k in RUN]} / {m['legs']['still']} |")
    open(os.path.join(D["sheets"], "frame_diff.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


# ------------------------------------------------------------------ GIF
def save_gif(frames, path, dur):
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=96) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=dur, loop=0, disposal=1, optimize=False)


def island(fr_fast, fr_norm, tick, scale=3, value="CPU 42%"):
    """아일랜드 축소 모양: 250×37pt 알약, 왼쪽 36pt 칸에 그림, 오른쪽에 값."""
    Wp, Hp = 250, 37
    W, H = Wp * scale, Hp * scale
    im = Image.new("RGB", (W + 40, H + 30), (28, 28, 30))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 15, 20 + W, 15 + H], radius=H // 2, fill=(0, 0, 0))
    k = RUN[tick % 4] if fr_fast else None
    src = fr_fast[k] if fr_fast else fr_norm[RUN[(tick // 2) % 4]]
    slot = C.on_black(src)
    if scale != 3:
        slot = slot.resize((36 * scale, 36 * scale), Image.BOX)
    # 108 칸의 y15~93 이 알약 안(37pt)에 들어가게: 칸 위를 알약 위보다 (15/3)pt 올림
    layer = im.copy()
    layer.paste(slot, (20 + 10 * scale, 15 - 4 * scale))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([20, 15, 20 + W, 15 + H], radius=H // 2, fill=255)
    im.paste(layer, (0, 0), mask)
    d = ImageDraw.Draw(im)
    d.text((20 + W - 20 * scale, 15 + H // 2), value, fill=(255, 159, 10), font=font(13 * scale, True), anchor="rm")
    return im


def do_gif():
    big = []
    for i in IDS:
        fr = frames_of(i, dpal(i))
        r36 = [C.x3(C.to36(fr[k])) for k in RUN]
        save_gif(r36, os.path.join(D["gif"], f"{i}_run_36px_x3_fast.gif"), 125)
        save_gif([C.on_black(fr[k]) for k in RUN], os.path.join(D["gif"], f"{i}_run_108_fast.gif"), 125)
        # 보통(1.0초)·빠름(0.5초)·쉼 나란히, 36px 3배
        seq = []
        for t in range(8):
            row = Image.new("RGB", (3 * 108 + 40, 108 + 22), BG)
            dd = ImageDraw.Draw(row)
            row.paste(C.x3(C.to36(fr["rest_1" if (t // 4) % 2 == 0 else "rest_2"])), (0, 0))
            row.paste(C.x3(C.to36(fr[RUN[(t // 2) % 4]])), (128, 0))
            row.paste(C.x3(C.to36(fr[RUN[t % 4]])), (256, 0))
            for x, s in ((0, "쉼"), (128, "보통 1.0초"), (256, "빠름 0.5초")):
                dd.text((x + 4, 110), s, fill=DIM, font=font(11))
            seq.append(row)
        save_gif(seq, os.path.join(D["gif"], f"{i}_speeds_36px_x3.gif"), 125)
        big.append(fr)
        # 아일랜드 띠(3배 + 실제 크기 1배), 빠름
        frames = []
        for t in range(8):
            a = island(fr, None, t, 3)
            b = island(None, fr, t, 3, "RAM 61%")
            c1 = island(fr, None, t, 1)
            canvas = Image.new("RGB", (a.width, a.height * 2 + c1.height + 30), (28, 28, 30))
            canvas.paste(a, (0, 0)); canvas.paste(b, (0, a.height))
            canvas.paste(c1, (0, a.height * 2 + 10))
            dd = ImageDraw.Draw(canvas)
            dd.text((20, a.height - 14), "빠름 0.5초 (3배)", fill=DIM, font=font(11))
            dd.text((20, 2 * a.height - 14), "보통 1.0초 (3배)", fill=DIM, font=font(11))
            dd.text((c1.width + 10, a.height * 2 + 20), "왼쪽: 실제 크기(1pt=1px)", fill=DIM, font=font(11))
            frames.append(canvas)
        save_gif(frames, os.path.join(D["gif"], f"island_{i}.gif"), 125)
    # 6종 한 줄, 빠름, 36px 3배
    seq = []
    for t in range(4):
        row = Image.new("RGB", (len(IDS) * 116, 108 + 20), BG)
        dd = ImageDraw.Draw(row)
        for c, i in enumerate(IDS):
            row.paste(C.x3(C.to36(big[c][RUN[t]])), (c * 116, 0))
            dd.text((c * 116 + 4, 110), KO[i], fill=DIM, font=font(11))
        seq.append(row)
    save_gif(seq, os.path.join(D["gif"], "all6_run_36px_x3_fast.gif"), 125)
    print("gif ok")


if __name__ == "__main__":
    st = sys.argv[1] if len(sys.argv) > 1 else "all"
    if st in ("frames", "all"):
        do_frames()
    if st in ("sheets", "all"):
        do_sheets()
    if st in ("gif", "all"):
        do_gif()
    if st in ("colorways", "all"):
        do_colorways()
