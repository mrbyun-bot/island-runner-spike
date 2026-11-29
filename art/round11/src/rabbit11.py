"""11라운드 토끼: RunCat 원칙(한 색 매끈한 실루엣, 한 줄 윤곽, 둥근 두 눈, 단순한 달리기)으로 다시 그림.

10라운드와 달라진 점
- 몸통: 가슴·엉덩이·허리 타원을 겹치던 방식(등에 혹) → 척추 곡선 하나를 따라 폭을 입힌 '쓸기(sweep)' 한 덩어리.
  등 쪽 폭(wt)과 배 쪽 폭(wb)을 따로 줘서 등선은 한 줄 곡선, 배만 허리에서 들어간다.
- 얼굴: 옆모습 큰 눈 하나 → 앞을 보는 둥근 두 눈(3/4). 머리를 크게 해 36px 에서 눈 하나 5px 이상, 사이 1px 이상.
- 다리: 1~2px → 36px 에서 2.5px 이상 되게 굵고 끝이 둥근 막대. 각도를 크게 벌려(과장) 몸 밖으로 뺀다.
- 쉼 눈: 웃는 입처럼 보이던 ‿ 선 → 아래 반쪽만 남은 둥근 눈(눈꺼풀이 내려온 모양).
- 색: 10라운드와 같이 모양 층을 먼저 만들고 몸색만 칠한다(색별 파일 세트). 먼 다리 = 몸색 × SHADE.

좌표: 모델 단위(맞춤 전). y 아래가 +, 오른쪽을 본다.
각도: 다리는 아래=0, + 는 앞(오른쪽). rot·bend 는 + 가 화면에서 시계 반대(코가 들림 / 등이 굽음).
"""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from rabbit_geom import ell, circ, cap, ear, xform, N, K

EYE = (29, 24, 33)     # #1D1821 고정
HL = (255, 255, 255)
SHADE = 0.70

BASE = dict(
    # 몸통(쓸기)
    L=13.0,                       # 허리에서 양 끝까지(척추 반 길이)
    wt=(7.2, 6.0, 5.8),           # 등 쪽 폭: 엉덩이·허리·가슴 (등선이 한 줄로 이어지게 완만히)
    wb=(8.6, 3.6, 5.4),           # 배 쪽 폭 (엉덩이 쪽이 두꺼움 = 허벅지 덩어리, 허리만 들어감)
    tail=3.0,
    # 머리
    hr=14.5, hsx=1.16, hx=3.0, hy=8.5,   # 반지름(세로)·가로배·가슴 끝 기준 위치(앞, 위)
    muz=(13.5, 5.2, 6.4, 5.4),    # 주둥이 (x, y, rx, ry) 머리 기준
    # 귀
    eL=15.5, eW=7.8, eA=-16.0, eSp=26.0, eBend=-8.0,
    eNear=(-1.5, -12.5), eFar=(-7.0, -11.0),  # 귀 뿌리(머리 기준). 가까운 귀는 서고 먼 귀는 뒤로 → V
    # 눈 (머리 기준, rx·ry)
    eye1=(-3.8, 1.2, 6.4, 7.0),   # 가까운 눈
    eye2=(10.4, 0.4, 6.1, 6.8),   # 먼 눈(살짝 좁게 = 3/4 원근)
    # 다리
    frontL=13.0, frontW=(6.6, 5.8),
    thighL=7.0, thighW=(9.0, 6.8), footL=15.0, footW=(6.2, 6.4),
    farFront=(2.5, -1.0), farHip=(3.2, -1.2),   # 먼 다리 뿌리 오프셋
)


def P(**kw):
    p = dict(BASE); p.update(kw); return p


def dv(a):
    r = math.radians(a)
    return math.sin(r), math.cos(r)


def lerp3(v, t):
    """t∈[-1,1] 에서 (엉덩이, 허리, 가슴) 세 값 사이를 부드럽게."""
    a, b, c = v
    if t < 0:
        u = t + 1; s = u * u * (3 - 2 * u); return a + (b - a) * s
    s = t * t * (3 - 2 * t); return b + (c - b) * s


def spine(p, q, n=60):
    """허리 원점 기준 척추 점과 진행각. bend + 면 등이 둥글게 굽음(양 끝이 내려감)."""
    L = p["L"] * q["bs"]
    pts = []
    # 허리에서 앞뒤로 적분
    def walk(sign):
        x = y = 0.0; out = [(0.0, 0.0, q["rot"])]
        for i in range(1, n + 1):
            t = sign * i / n
            th = q["rot"] - q["bend"] * t / 2
            r = math.radians(th)
            ds = L / n
            x += sign * math.cos(r) * ds; y -= sign * math.sin(r) * ds
            out.append((x, y, th))
        return out
    back = walk(-1)[::-1]; front = walk(1)[1:]
    pts = back + front
    m = len(pts) - 1
    return [(x, y, th, -1 + 2 * i / m) for i, (x, y, th) in enumerate(pts)]


def sweep(sp, p):
    top, bot = [], []
    for x, y, th, t in sp:
        r = math.radians(th)
        nx, ny = -math.sin(r), -math.cos(r)      # 위쪽 법선(화면)
        wt, wb = lerp3(p["wt"], t), lerp3(p["wb"], t)
        top.append((x + nx * wt, y + ny * wt)); bot.append((x - nx * wb, y - ny * wb))
    poly = top + bot[::-1]
    caps = []
    for (x, y, th, t) in (sp[0], sp[-1]):
        r = math.radians(th); nx, ny = -math.sin(r), -math.cos(r)
        wt, wb = lerp3(p["wt"], t), lerp3(p["wb"], t)
        c = (wt - wb) / 2
        caps.append(circ(x + nx * c, y + ny * c, (wt + wb) / 2))
    return [poly] + caps


def at(sp, p, t, side):
    """척추 t 위치에서 법선 방향 side(+ 위, - 아래, 폭 배수) 점."""
    i = min(range(len(sp)), key=lambda k: abs(sp[k][3] - t))
    x, y, th, tt = sp[i]
    r = math.radians(th); nx, ny = -math.sin(r), -math.cos(r)
    w = lerp3(p["wt"], tt) if side > 0 else lerp3(p["wb"], tt)
    return x + nx * w * side, y + ny * w * side, th


def leg_front(sx, sy, a, L, w):
    ux, uy = dv(a)
    ex, ey = sx + ux * L, sy + uy * L
    return [cap(sx, sy, ex, ey, w[0], w[1])]


def leg_hind(hx, hy, aT, aF, p, kT=1.0, kF=1.0):
    ux, uy = dv(aT)
    kx, ky = hx + ux * p["thighL"] * kT, hy + uy * p["thighL"] * kT
    fx, fy = dv(aF)
    tx, ty = kx + fx * p["footL"] * kF, ky + fy * p["footL"] * kF
    return [cap(hx, hy, kx, ky, p["thighW"][0], p["thighW"][1]),
            cap(kx, ky, tx, ty, p["footW"][0], p["footW"][1])]


POSE0 = dict(rot=0, bend=0, bs=1.0, fat=1.0, sx=1.0, sy=1.0, lift=0, headRot=0,
             fN=(5, 1.0), fF=(5, 1.0), hN=(60, 90, 1.0, 1.0), hF=(60, 90, 1.0, 1.0),
             earN=0, earF=0, earBend=0, eyes="open", breathe=1.0, tailUp=0)


def build(p, pose):
    q = dict(POSE0); q.update(pose)
    if q["fat"] != 1.0:
        p = dict(p, wt=tuple(v * q["fat"] for v in p["wt"]), wb=tuple(v * q["fat"] for v in p["wb"]))
    sp = spine(p, q)
    body = sweep(sp, p)
    if q.get("loaf"):
        # 식빵 자세: 엉덩이와 머리 사이 등이 꺼지지 않게 둥근 등 한 덩어리를 채운다
        lx, ly, lrx, lry = q["loaf"]
        body.append(ell(lx, ly, lrx, lry))
    # 꼬리: 엉덩이 끝 위쪽에 작은 방울
    tx, ty, th = at(sp, p, -0.97, 0.55)
    r = math.radians(th)
    body.append(circ(tx - math.cos(r) * 2.2, ty + math.sin(r) * 2.2 - q["tailUp"] * 0.6, p["tail"]))

    # 머리: 가슴 끝 기준, 진행각의 40% + headRot 만큼 돈다
    cx, cy, cth, _ = sp[-1]
    rr = math.radians(cth)
    ux, uy = math.cos(rr), -math.sin(rr)        # 앞
    nx, ny = -math.sin(rr), -math.cos(rr)       # 위
    hcx = cx + ux * p["hx"] + nx * p["hy"]; hcy = cy + uy * p["hx"] + ny * p["hy"]
    psi = cth * 0.4 + q["headRot"]
    hr = p["hr"]
    loc = lambda pts: [(hcx + x, hcy + y) for x, y in pts]
    head = [ell(hcx, hcy, hr * p["hsx"], hr)]
    mx, my, mrx, mry = p["muz"]
    head.append(ell(hcx + mx, hcy + my, mrx, mry))
    e1, _ = ear(*loc([p["eFar"]])[0], p["eA"] - p["eSp"] + q["earF"], p["eL"] * 0.92, p["eW"] * 0.95, bend=p["eBend"] + q["earBend"])
    e2, _ = ear(*loc([p["eNear"]])[0], p["eA"] + q["earN"], p["eL"], p["eW"], bend=p["eBend"] + q["earBend"])
    R = lambda poly: xform(poly, rot=psi, about=(hcx, hcy))
    head = [R(a) for a in head]
    ears_far, ears = [R(e1)], [R(e2)]
    eyes = []
    for (ex, ey, erx, ery) in (p["eye1"], p["eye2"]):
        (x, y), = R([(hcx + ex, hcy + ey)])
        eyes.append((x, y, erx, ery, psi))

    # 다리
    shx, shy, _ = at(sp, p, 0.66, -0.55)
    hpx, hpy, _ = at(sp, p, -0.55, -0.45)
    fo, ho = p["farFront"], p["farHip"]
    near = leg_front(shx, shy, q["fN"][0], p["frontL"] * q["fN"][1], p["frontW"])
    near += leg_hind(hpx, hpy, q["hN"][0], q["hN"][1], p, q["hN"][2], q["hN"][3])
    far = leg_front(shx + fo[0], shy + fo[1], q["fF"][0], p["frontL"] * q["fF"][1] * 1.05, (p["frontW"][0] * 0.95, p["frontW"][1] * 0.95))
    far += leg_hind(hpx + ho[0], hpy + ho[1], q["hF"][0], q["hF"][1], p, q["hF"][2], q["hF"][3] * 1.04)

    groups = dict(body=body, head=head, ears=ears, earsF=ears_far, near=near, far=far)
    allpts = [pt for g in groups.values() for a in g for pt in a]
    low = max(y for _, y in allpts)
    mid = (min(x for x, _ in allpts) + max(x for x, _ in allpts)) / 2
    s = (q["sx"], q["sy"] * q["breathe"])
    S = lambda poly: xform(poly, s=s, about=(mid, low), off=(0, -low - q["lift"]))
    out = {k: [S(a) for a in g] for k, g in groups.items()}
    out["eyes"] = [(*S([(e[0], e[1])])[0], e[2] * q["sx"], e[3] * q["sy"], e[4]) for e in eyes]
    out["eyemode"] = q["eyes"]
    return out


GEOM = ("body", "head", "ears", "earsF", "near", "far")


def bbox(fig):
    xs, ys = [], []
    for k in GEOM:
        for a in fig[k]:
            for x, y in a:
                xs.append(x); ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def shift(fig, s, dx, dy):
    out = dict(fig)
    for k in GEOM:
        out[k] = [[(x * s + dx, y * s + dy) for x, y in a] for a in fig[k]]
    out["eyes"] = [(x * s + dx, y * s + dy, rx * s, ry * s, a) for (x, y, rx, ry, a) in fig["eyes"]]
    out["scale"] = s
    return out


# ------------------------------------------------------------------ 층
def _mask(polys):
    m = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon([(x * K, y * K) for x, y in p], fill=255)
    return m


def _smooth(m, sigma):
    return m.filter(ImageFilter.GaussianBlur(sigma * K)).point(lambda v: 255 if v >= 128 else 0)


def _dilate(m, g):
    return m.filter(ImageFilter.GaussianBlur(g * K * 0.55)).point(lambda v: 255 if v >= 10 else 0)


def _or(*ms):
    out = ms[0]
    for m in ms[1:]:
        out = ImageChops.lighter(out, m)
    return out


def _fill_holes(m):
    """실루엣 안에 생긴 작은 구멍(다리 뿌리 사이)을 메운다. 1/4 크기에서 바깥을 칠해 찾음."""
    f = 4
    sm = m.reduce(f).point(lambda v: 255 if v >= 128 else 0)
    bg = sm.copy()
    ImageDraw.floodfill(bg, (0, 0), 128)
    holes = bg.point(lambda v: 255 if v == 0 else 0)
    if holes.getbbox() is None:
        return m
    big = holes.resize(m.size, Image.NEAREST).filter(ImageFilter.MaxFilter(9))
    return _or(m, ImageChops.multiply(big, _dilate(m, 1.0)))


def eye_poly(cx, cy, rx, ry, ang, mode, n=48):
    """열린 눈: 타원. 쉼 눈: 아래 반쪽(눈꺼풀이 위에서 내려와 평평하게 덮음)."""
    a = -math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    pts = []
    if mode == "open":
        loc = [(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
    else:
        # 반쯤 감은 눈: 크기 80%, 눈꺼풀 선은 가운데보다 조금 아래 → 납작한 반달(입꼬리처럼 휘지 않게 윗변은 곧게)
        rx, ry = rx * 0.82, ry * 0.82
        lid = ry * 0.08
        loc = [(rx * math.cos(math.pi * i / n), ry * math.sin(math.pi * i / n)) for i in range(n + 1)]
        loc = [(x, max(y, lid)) for x, y in loc]
    for x, y in loc:
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def layers(fig, cfg=None):
    """→ (몸 알파 L, 먼 다리 알파 L, 눈 RGBA)."""
    cfg = cfg or {}
    s = fig.get("scale", 1.0)
    trunk = _smooth(_or(_mask(fig["body"]), _mask(fig["head"])), cfg.get("s_trunk", 1.6) * s)
    ears = _smooth(_mask(fig["ears"]), 0.3 * s)
    earsF = _smooth(_mask(fig["earsF"]), 0.3 * s)
    near = _smooth(_mask(fig["near"]), 0.3 * s)
    main = _fill_holes(_smooth(_or(trunk, ears, earsF, near), cfg.get("s_join", 0.55) * s))
    far = _smooth(_mask(fig["far"]), 0.3 * s)
    farA = ImageChops.subtract(far, _dilate(main, cfg.get("gap_far", 1.1) * s))
    eye = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(eye)
    for (cx, cy, rx, ry, a) in fig["eyes"]:
        d.polygon([(x * K, y * K) for x, y in eye_poly(cx, cy, rx, ry, a, fig["eyemode"])], fill=EYE + (255,))
        if fig["eyemode"] == "open":
            r = max(0.9, min(rx, ry) * 0.34)
            hx, hy = cx + rx * 0.30, cy - ry * 0.36
            d.ellipse([(hx - r) * K, (hy - r) * K, (hx + r) * K, (hy + r) * K], fill=HL + (255,))
    eye.putalpha(ImageChops.multiply(eye.getchannel("A"), main))
    return main, farA, eye


def reduce_layers(L, size):
    main, farA, eye = L
    f = N // size
    r = (lambda im: im.reduce(f)) if N % size == 0 else (lambda im: im.resize((size, size), Image.BOX))
    ea = eye.getchannel("A")
    rgb = Image.new("RGB", (N, N), (0, 0, 0)); rgb.paste(eye.convert("RGB"), mask=ea)
    return r(main), r(farA), r(rgb), r(ea)


def colorize(R, color):
    import numpy as np
    main, farA, ergb, ea = [np.asarray(x).astype(float) / 255 for x in R]
    c = np.array(color, float) / 255
    cs = c * SHADE
    rgb = cs[None, None, :] * farA[..., None]
    a = farA
    rgb = c[None, None, :] * main[..., None] + rgb * (1 - main[..., None])
    a = main + a * (1 - main)
    rgb = ergb + rgb * (1 - ea[..., None])
    a = ea + a * (1 - ea)
    out = np.zeros(rgb.shape[:2] + (4,))
    safe = np.where(a > 0, a, 1)
    out[..., :3] = rgb / safe[..., None]
    out[..., 3] = a
    return Image.fromarray((out * 255 + 0.5).clip(0, 255).astype("uint8"), "RGBA")
