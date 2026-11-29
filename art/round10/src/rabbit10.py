"""10라운드 토끼: 생김새(P)·자세(pose) → 도형 묶음 → 층(몸 알파, 먼 다리 알파, 눈 층).

9라운드와 달라진 점
- 몸통을 가슴·엉덩이 두 덩어리로 나눠 등을 말고(flex +) 펼 수 있게 함(질주의 몸 말림·뻗음).
- 다리 4개를 따로 그림. 가까운 다리는 몸색, 먼 다리는 몸색을 어둡게(SHADE 배) 깔아 뒤에 둔다.
- 가까운 다리 둘레를 몸에서 틈(gap) 만큼 파내 몸과 다리가 녹아 붙지 않게 한다.
- 색은 맨 마지막에 칠한다(colorize). 같은 층으로 몸색만 바꿔 여러 색 세트를 낸다.
  눈·눈 하이라이트는 색과 무관하게 항상 같다.

좌표: 108 단위(36pt@3x). 몸 기준 원점은 허리, y 아래가 +. 오른쪽을 본다.
각도: 다리는 아래=0, + 는 앞(오른쪽). rot·flex + 는 화면에서 시계 반대(가슴이 들림 / 엉덩이가 내려가 등이 굽음).
"""
import math
from PIL import Image, ImageDraw, ImageFilter
from rabbit_geom import ell, circ, cap, ear, xform, N, K

EYE = (29, 24, 33)     # #1D1821 고정
HL = (255, 255, 255)   # 고정
SHADE = 0.66           # 먼 다리 = 몸색 × 0.66 (모든 색에 같은 배수 → 틴트로도 재현 가능)

BASE = dict(
    hr=11.5, hsx=1.06, hx=11.5, hy=-11.0,      # 머리 반지름·가로 늘임, 가슴 기준 머리 위치
    crx=10.0, cry=9.4, rrx=12.0, rry=11.4,      # 가슴·엉덩이 반지름
    span=6.5,                                # 허리에서 가슴·엉덩이 중심까지
    eL=19.0, eW=7.4, eA=-24.0, eSp=20.0, eBend=-10.0,
    eyeR=6.7, eyeRy=7.3, eyeFwd=0.24, eyeY=0.02, eyes=1,
    muzzle=0.4, tail=3.6,
    thighL=4.5, thighW=8.0, footL=12.0, footW=5.2,
    frontL=8.5, frontW=4.8,
    gap=2.7,              # 몸·다리 사이 틈(최종 108 단위)
    cut_head=False,       # 머리와 몸 사이에도 틈
)


def P(**kw):
    p = dict(BASE); p.update(kw); return p


def dv(a):
    r = math.radians(a)
    return math.sin(r), math.cos(r)


def limb_front(sx, sy, a, L, w):
    ux, uy = dv(a)
    ex, ey = sx + ux * L, sy + uy * L
    return [cap(sx, sy, ex, ey, w, w * 0.92), circ(ex + ux * 0.4, ey + uy * 0.2, w * 0.56)]


def limb_hind(hx, hy, aT, aF, p, kL=1.0, fL=1.0):
    ux, uy = dv(aT)
    L = p["thighL"] * kL
    kx, ky = hx + ux * L, hy + uy * L
    fx, fy = dv(aF)
    Lf = p["footL"] * fL
    tx, ty = kx + fx * Lf, ky + fy * Lf
    return [cap(hx, hy, kx, ky, p["thighW"], p["thighW"] * 0.62),
            cap(kx, ky, tx, ty, p["footW"], p["footW"] * 1.12)]


POSE0 = dict(rot=0, flex=0, bs=1.0, sx=1.0, sy=1.0, lift=0, headRot=0,
             fN=(5, 1.0), fF=(5, 1.0),                 # 앞발 가까운·먼 (각도, 길이배)
             hN=(70, 90, 1.0, 1.0), hF=(70, 90, 1.0, 1.0),  # 뒷발 (허벅지 각, 발 각, 허벅지배, 발배)
             earN=0, earF=0, earBend=0, eyes="open", breathe=1.0, tailUp=0)


def build(p, pose):
    q = dict(POSE0); q.update(pose)
    sp = p["span"] * q["bs"]
    rot, flex = q["rot"], q["flex"]
    # 몸통 국소 좌표 → 세계: 엉덩이는 허리 기준 flex 만큼 더 돌아간다
    def Tc(poly):
        return xform(poly, rot=rot)
    def Tr(poly):
        return xform(xform(poly, rot=flex), rot=rot)
    chest = Tc([*ell(sp, 0, p["crx"] * q["bs"] ** 0.3, p["cry"] / q["bs"] ** 0.3)])
    rump = Tr([*ell(-sp, 0.6, p["rrx"], p["rry"])])
    waist = Tc(ell(0, 0.2, sp + 1.0, (p["cry"] + p["rry"]) / 2 * 0.9))   # 가슴·엉덩이 잇기
    tail = Tr(circ(-sp - p["rrx"] * 0.93, -p["rry"] * 0.02 - q["tailUp"] * 0.5, p["tail"]))
    body = [chest, rump, waist, tail]

    # 머리: 가슴에 붙고, 몸 기울기의 60% + headRot 만큼 돈다
    (hcx, hcy), = Tc([(sp + p["hx"] - 5.0, p["hy"])])
    hrot = rot * 0.6 + q["headRot"]
    hr = p["hr"]
    head = [ell(hcx, hcy, hr * p["hsx"], hr)]
    if p["muzzle"]:
        head.append(ell(hcx + 0.62 * hr, hcy + 0.28 * hr, hr * 0.42, hr * 0.40))
    neck = (hcx - 0.2 * hr, hcy + 0.7 * hr)
    nb = (hcx - 0.10 * hr, hcy - 0.82 * hr)
    fb = (hcx - 0.42 * hr, hcy - 0.70 * hr)
    eA = p["eA"]
    e1, _ = ear(fb[0], fb[1], eA - p["eSp"] + q["earF"], p["eL"] * 0.93, p["eW"], bend=p["eBend"] + q["earBend"])
    e2, _ = ear(nb[0], nb[1], eA + q["earN"], p["eL"], p["eW"], bend=p["eBend"] + q["earBend"])
    ears = [e1, e2]
    ex, ey = hcx + p["eyeFwd"] * hr, hcy + p["eyeY"] * hr
    eyes = [(ex, ey, p["eyeR"], p["eyeRy"])]
    if p["eyes"] == 2:
        eyes.append((ex + p["eyeR"] * 1.9, ey - 0.3, p["eyeR"] * 0.70, p["eyeRy"] * 0.78))
    closed = [(ex, ey + 0.8, p["eyeR"] * 0.85)]
    R = lambda poly: xform(poly, rot=hrot, about=neck)
    head = [R(a) for a in head]; ears = [R(a) for a in ears]
    eyes = [(*R([(e[0], e[1])])[0], e[2], e[3]) for e in eyes]
    closed = [(*R([(c[0], c[1])])[0], c[2]) for c in closed]

    # 다리 뿌리
    (shN), = Tc([(sp + p["crx"] * 0.30, p["cry"] * 0.45)])
    (shF), = Tc([(sp + p["crx"] * 0.40, p["cry"] * 0.60)])
    (hpN), = Tr([(-sp + p["rrx"] * 0.05, p["rry"] * 0.25)])
    (hpF), = Tr([(-sp + p["rrx"] * 0.40, p["rry"] * 0.40)])
    near = limb_front(*shN, q["fN"][0], p["frontL"] * q["fN"][1], p["frontW"])
    near_h = limb_hind(*hpN, *q["hN"][:2], p, *q["hN"][2:])
    far = limb_front(*shF, q["fF"][0], p["frontL"] * q["fF"][1] * 1.12, p["frontW"] * 0.95)
    hf = q["hF"]
    far += limb_hind(*hpF, hf[0], hf[1], p, hf[2], hf[3] * 1.08)

    # 다리 뿌리: 뿌리에서 몸 쪽 반원은 틈을 파지 않는다 → 다리가 몸에서 빠져나오는 모양
    def half(cx, cy, a, R, n=24):
        ux, uy = dv(a)
        base = math.atan2(-uy, -ux)          # 다리 반대 방향(몸 쪽)
        pts = [(cx + R * math.cos(base - math.pi / 2 + math.pi * i / n), cy + R * math.sin(base - math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
        return pts
    roots = [half(*hpN, q["hN"][0], p["thighW"] * 0.5 + 3.0), half(*shN, q["fN"][0], p["frontW"] * 0.5 + 3.0)]
    groups = dict(body=body, head=head, ears=ears, near=near, near_h=near_h, far=far, roots=roots)
    # 스쿼시·스트레치 + 숨쉬기: 바닥 기준
    allpts = [pt for g in groups.values() for a in g for pt in a]
    low = max(y for _, y in allpts)
    cx = (min(x for x, _ in allpts) + max(x for x, _ in allpts)) / 2
    s = (q["sx"], q["sy"] * q["breathe"])
    S = lambda poly: xform(poly, s=s, about=(cx, low), off=(0, -low - q["lift"]))
    out = {k: [S(a) for a in g] for k, g in groups.items()}
    Sp = lambda x, y: S([(x, y)])[0]
    out["eyes"] = [(*Sp(e[0], e[1]), e[2] * q["sx"], e[3] * q["sy"]) for e in eyes] if q["eyes"] == "open" else []
    out["closed"] = [(*Sp(c[0], c[1]), c[2]) for c in closed] if q["eyes"] != "open" else []
    out["gap"] = p["gap"]; out["cut_head"] = p["cut_head"]
    return out


GEOM = ("body", "head", "ears", "near", "near_h", "far")
ALLG = GEOM + ("roots",)


def bbox(fig):
    xs, ys = [], []
    for k in GEOM:
        for a in fig[k]:
            for x, y in a:
                xs.append(x); ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def shift(fig, s, dx, dy):
    out = dict(fig)
    for k in ALLG:
        out[k] = [[(x * s + dx, y * s + dy) for x, y in a] for a in fig[k]]
    out["eyes"] = [(x * s + dx, y * s + dy, rx * s, ry * s) for (x, y, rx, ry) in fig["eyes"]]
    out["closed"] = [(x * s + dx, y * s + dy, w * s) for (x, y, w) in fig["closed"]]
    out["scale"] = s
    return out


# ------------------------------------------------------------------ 층 만들기(색 없음)
def _mask(polys):
    m = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon([(x * K, y * K) for x, y in p], fill=255)
    return m


def _smooth(m, sigma):
    return m.filter(ImageFilter.GaussianBlur(sigma * K)).point(lambda v: 255 if v >= 128 else 0)


def _dilate(m, g):
    # 흐림 후 낮은 문턱 = 약 g 단위 넓힘
    return m.filter(ImageFilter.GaussianBlur(g * K * 0.55)).point(lambda v: 255 if v >= 10 else 0)


def _erode(m, g):
    return m.filter(ImageFilter.GaussianBlur(g * K * 0.55)).point(lambda v: 255 if v >= 245 else 0)


def _sub(a, b):
    from PIL import ImageChops
    return ImageChops.subtract(a, b)


def _or(*ms):
    from PIL import ImageChops
    out = ms[0]
    for m in ms[1:]:
        out = ImageChops.lighter(out, m)
    return out


def layers(fig):
    """→ (몸 알파 L, 먼 다리 알파 L, 눈 RGBA). 몸 알파에는 가까운 다리 포함."""
    s = fig.get("scale", 1.0)
    g = fig["gap"]
    body = _smooth(_mask(fig["body"]), 1.3 * s)
    head = _smooth(_mask(fig["head"]), 0.5 * s)
    ears = _smooth(_mask(fig["ears"]), 0.35 * s)
    nf = _smooth(_mask(fig["near"]), 0.3 * s)
    nh = _smooth(_mask(fig["near_h"]), 0.45 * s)
    far = _smooth(_mask(fig["far"]), 0.35 * s)
    trunk = _smooth(_or(body, head), 0.7 * s)
    if fig["cut_head"]:
        trunk = _or(_sub(trunk, _dilate(head, g * 0.7)), head)
    # 가까운 다리 둘레를 몸에서 파냄 → 다리를 위에 얹음
    roots = _mask(fig["roots"])
    # 틈은 몸 가장자리 띠(안쪽 edge 단위) 안에서만 판다: 배 한가운데 긁힌 자국이 남지 않게
    edge = fig.get("edge", 4.5) * s
    band = _sub(trunk, _erode(trunk, edge))
    from PIL import ImageChops
    cut = ImageChops.multiply(_sub(_dilate(_or(nh, nf), g), roots), band)
    trunk = _sub(trunk, cut)
    main = _or(trunk, ears, nh, nf)
    # 먼 다리: 몸 뒤. 몸과 닿는 곳에 반 틈
    farA = _sub(far, _dilate(main, g * 0.5))
    # 눈 층
    eye = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(eye)
    for (cx, cy, rx, ry) in fig["eyes"]:
        d.ellipse([(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K], fill=EYE + (255,))
        r = max(0.9, min(rx, ry) * 0.38)
        hx, hy = cx + rx * 0.28, cy - ry * 0.34
        d.ellipse([(hx - r) * K, (hy - r) * K, (hx + r) * K, (hy + r) * K], fill=HL + (255,))
    for (cx, cy, w) in fig["closed"]:
        pts = [(cx + w * math.cos(t), cy + w * 0.45 * math.sin(t)) for t in [math.pi * i / 20 for i in range(21)]]
        lw = int(2.2 * K)
        d.line([(x * K, y * K) for x, y in pts], fill=EYE + (255,), width=lw, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x * K - lw / 2, y * K - lw / 2, x * K + lw / 2, y * K + lw / 2], fill=EYE + (255,))
    ea = eye.getchannel("A")
    from PIL import ImageChops
    eye.putalpha(ImageChops.multiply(ea, main))
    return main, farA, eye


def reduce_layers(L, size):
    """층을 size px 로 줄인다(상자 평균). 색 칠하기 전에 줄여 색마다 다시 그릴 필요 없게."""
    main, farA, eye = L
    f = N // size
    r = (lambda im: im.reduce(f)) if N % size == 0 else (lambda im: im.resize((size, size), Image.BOX))
    # 눈은 미리곱(premultiplied)으로 줄여야 테두리가 검게 번지지 않음
    e = eye.copy()
    ea = e.getchannel("A")
    rgb = Image.new("RGB", (N, N), (0, 0, 0)); rgb.paste(e.convert("RGB"), mask=ea)
    return r(main), r(farA), r(rgb), r(ea)


def colorize(R, color):
    """줄인 층 + 몸색 → RGBA. 먼 다리 = 몸색 × SHADE. 눈은 고정."""
    import numpy as np
    main, farA, ergb, ea = [np.asarray(x).astype(float) / 255 for x in R]
    c = np.array(color, float) / 255
    cs = c * SHADE
    # 먼 다리 위에 몸(겹치지 않게 파냈지만 경계 섞임 대비 over 합성)
    A1 = farA; A2 = main
    rgb = cs[None, None, :] * A1[..., None]
    a = A1
    rgb = c[None, None, :] * A2[..., None] + rgb * (1 - A2[..., None])
    a = A2 + a * (1 - A2)
    # 눈(미리곱) 덮기
    rgb = ergb + rgb * (1 - ea[..., None])
    a = ea + a * (1 - ea)
    out = np.zeros(rgb.shape[:2] + (4,))
    safe = np.where(a > 0, a, 1)
    out[..., :3] = rgb / safe[..., None]
    out[..., 3] = a
    return Image.fromarray((out * 255 + 0.5).clip(0, 255).astype("uint8"), "RGBA")


def tint_template(R):
    """런타임 틴트용: 흰 몸 + 회색(SHADE) 먼 다리, 눈 없음. 몸색을 곱하면 colorize 와 같은 색."""
    return colorize((R[0], R[1], R[2].point(lambda v: 0), R[3].point(lambda v: 0)), (255, 255, 255))


def eyes_overlay(R):
    import numpy as np
    ergb = np.asarray(R[2]).astype(float); ea = np.asarray(R[3]).astype(float) / 255
    out = np.zeros(ergb.shape[:2] + (4,))
    safe = np.where(ea > 0, ea, 1)
    out[..., :3] = ergb / safe[..., None]; out[..., 3] = ea * 255
    return Image.fromarray(out.clip(0, 255).astype("uint8"), "RGBA")
