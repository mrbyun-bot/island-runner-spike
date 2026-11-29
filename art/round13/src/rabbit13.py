"""13라운드 토끼(캐릭터 설계판). 12라운드 rabbit12.py 에서 시작해 다음을 더함:
- 귀 접힘(eFoldN/eFoldF = (접히는 위치 0~1, 꺾임 각도)), 자세별 추가 꺾임(foldN/foldF)
- 앞발 끝 둥근 발(paw): 막대처럼 보이던 앞발에 발 덩어리
- 코(nose) 선택, 눈 모드 open/closed/focus/happy

12라운드 설명: 긴 귀 두 개, 작은 눈, 작은 둥근 머리, 둥근 엉덩이와 솜뭉치 꼬리.

11라운드에서 바뀐 점
- 귀: 길이 = 머리 높이의 약 1.6배, 잎 모양에 끝이 둥글고 살짝 뒤로 휨. 뒤 귀는 먼 다리와 같은 어두운 톤 층(far)에 그려
  두 귀가 겹쳐도 "귀 두 개"로 갈라져 보인다.
- 눈: 36px 에서 지름 eyePx(3~3.5px)로 고정(모양 크기와 무관하게 맞춘 뒤 크기로 정함). 하이라이트 1px.
- 머리: 눈이 작아져 머리를 줄임(몸이 주인공, 머리는 둥근 공).
- 꼬리: 엉덩이 위쪽 솜뭉치 하나(한 색이라 윤곽의 둥근 혹으로 읽힘).
- 색: 몸색 하나 + 먼 쪽(먼 다리·뒤 귀) 색. 흰 몸은 회색을 직접 지정, 나머지는 몸색 × SHADE.
"""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from rabbit_geom import ell, circ, cap, ear, xform, N, K

EYE = (20, 16, 22)     # #141016 거의 검정 고정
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


def leg_front(sx, sy, a, L, w, paw=0.0):
    ux, uy = dv(a)
    ex, ey = sx + ux * L, sy + uy * L
    out = [cap(sx, sy, ex, ey, w[0], w[1])]
    if paw:
        # 발끝 덩어리: 다리 끝에서 앞(진행 방향 오른쪽)으로 조금 내민 타원 → 막대 끝이 '발'로 읽힘
        r = w[1] * 0.5 * paw
        out.append(ell(ex + r * 0.55, ey - r * 0.15, r * 1.25, r * 0.95))
    return out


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
    tx, ty, th = at(sp, p, -0.97, p.get("tailSide", 0.55))
    r = math.radians(th)
    to = p.get("tailOff", 2.2)
    body.append(circ(tx - math.cos(r) * to, ty + math.sin(r) * to - q["tailUp"] * 0.6, p["tail"]))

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
    def fold(key, extra):
        f = p.get(key)
        if not f and not extra:
            return None
        f = f or (0.55, 0.0)
        return (f[0], f[1] + extra) + tuple(f[2:])
    e1, _ = ear(*loc([p["eFar"]])[0], p["eA"] - p["eSp"] + q["earF"], p["eL"] * p.get("eFarL", 0.92), p["eW"] * 0.95,
                bend=p["eBend"] + q["earBend"], fold=fold("eFoldF", q.get("foldF", 0)))
    e2, _ = ear(*loc([p["eNear"]])[0], p["eA"] + q["earN"], p["eL"] * p.get("eNearL", 1.0), p["eW"],
                bend=p["eBend"] + q["earBend"], fold=fold("eFoldN", q.get("foldN", 0)))
    R = lambda poly: xform(poly, rot=psi, about=(hcx, hcy))
    head = [R(a) for a in head]
    ears_far, ears = [R(e1)], [R(e2)]
    eyes = []
    nose = []
    if p.get("nose"):
        nx0, ny0, nr = p["nose"]
        (x, y), = R([(hcx + nx0, hcy + ny0)])
        nose.append(circ(x, y, nr))
    for (ex, ey, erx, ery) in (p["eye1"], p["eye2"]):
        (x, y), = R([(hcx + ex, hcy + ey)])
        eyes.append((x, y, erx, ery, psi))

    # 다리
    shx, shy, _ = at(sp, p, 0.66, -0.55)
    hpx, hpy, _ = at(sp, p, -0.55, -0.45)
    fo, ho = p["farFront"], p["farHip"]
    near = leg_front(shx, shy, q["fN"][0], p["frontL"] * q["fN"][1], p["frontW"], q.get("paw", 0))
    near += leg_hind(hpx, hpy, q["hN"][0], q["hN"][1], p, q["hN"][2], q["hN"][3])
    far = leg_front(shx + fo[0], shy + fo[1], q["fF"][0], p["frontL"] * q["fF"][1] * 1.05, (p["frontW"][0] * 0.95, p["frontW"][1] * 0.95), q.get("paw", 0))
    far += leg_hind(hpx + ho[0], hpy + ho[1], q["hF"][0], q["hF"][1], p, q["hF"][2], q["hF"][3] * 1.04)

    groups = dict(body=body, head=head, ears=ears, earsF=ears_far, near=near, far=far + ears_far, nose=nose)
    allpts = [pt for g in groups.values() for a in g for pt in a]
    low = max(y for _, y in allpts)
    mid = (min(x for x, _ in allpts) + max(x for x, _ in allpts)) / 2
    s = (q["sx"], q["sy"] * q["breathe"])
    S = lambda poly: xform(poly, s=s, about=(mid, low), off=(0, -low - q["lift"]))
    out = {k: [S(a) for a in g] for k, g in groups.items()}
    out["eyes"] = [(*S([(e[0], e[1])])[0], e[2] * q["sx"], e[3] * q["sy"], e[4]) for e in eyes]
    out["eyemode"] = q["eyes"]
    out["eyePx"] = p.get("eyePx")
    return out


GEOM = ("body", "head", "ears", "earsF", "near", "far")
ALLG = GEOM + ("nose",)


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
    elif mode == "focus":
        # 집중(빠름): 위 눈꺼풀이 앞쪽으로 비스듬히 내려와 윗부분을 자름 → 앞을 노려보는 진지한 눈
        full = [(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
        cut = lambda x: -ry * 0.22 + x / rx * ry * 0.34     # 뒤(왼쪽)가 높고 앞이 낮은 선, 아래 약 55%를 남김
        loc = [(x, max(y, cut(x))) for x, y in full]
    elif mode == "happy":
        # 완료(만족): 위로 볼록한 눈웃음 ∩. 입과 헷갈리지 않게 눈 자리 위쪽에 두께 있게
        rx2, ry2 = rx * 0.95, ry * 0.85
        loc = [(-rx2 * math.cos(math.pi * i / n), -ry2 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        loc += [(-rx2 * 0.45 * math.cos(math.pi * i / n), -ry2 * 0.35 * math.sin(math.pi * i / n)) for i in range(n, -1, -1)]
        loc = [(x, y + ry2 * 0.35) for x, y in loc]
    else:
        # 12라운드: 편히 감은 눈. 아래는 둥근 호, 위(눈꺼풀)도 가운데가 살짝 내려온 호 → 양끝이 가는 작은 초승달.
        # 위가 평평한 반원은 둘이 나란하면 노려보는 눈썹처럼 보여서 버림.
        rx, ry = rx * 0.80, ry * 0.72      # 36px 에서도 감은 눈이 보이게 두께를 줌
        loc = [(rx * math.cos(math.pi * i / n), ry * math.sin(math.pi * i / n)) for i in range(n + 1)]
        loc += [(rx * math.cos(math.pi * i / n), ry * 0.18 * math.sin(math.pi * i / n)) for i in range(n, -1, -1)]
    for x, y in loc:
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def layers(fig, cfg=None):
    """→ (몸 알파 L, 먼 다리 알파 L, 눈 RGBA)."""
    cfg = cfg or {}
    s = fig.get("scale", 1.0)
    trunk = _smooth(_or(_mask(fig["body"]), _mask(fig["head"])), cfg.get("s_trunk", 1.6) * s)
    ears = _smooth(_mask(fig["ears"]), 0.3 * s)
    near = _smooth(_mask(fig["near"]), 0.3 * s)
    main = _fill_holes(_smooth(_or(trunk, ears, near), cfg.get("s_join", 0.55) * s))
    far = _smooth(_mask(fig["far"]), 0.3 * s)
    farA = ImageChops.subtract(far, _dilate(main, cfg.get("gap_far", 1.1) * s))
    eye = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(eye)
    for (cx, cy, rx, ry, a) in fig["eyes"]:
        if fig.get("eyePx"):
            k = rx / max(ry, 1e-6)
            ry = fig["eyePx"] * 1.5; rx = ry * k      # 36px 1px = 108 단위 3
        d.polygon([(x * K, y * K) for x, y in eye_poly(cx, cy, rx, ry, a, fig["eyemode"])], fill=EYE + (255,))
        if fig["eyemode"] == "open" and cfg.get("hl", 1.45) > 0:
            r = cfg.get("hl", 1.45)                 # 36px 에서 약 1px
            hx, hy = cx + rx * 0.28, cy - ry * 0.30
            d.ellipse([(hx - r) * K, (hy - r) * K, (hx + r) * K, (hy + r) * K], fill=HL + (255,))
    if fig.get("nose"):
        for poly in fig["nose"]:
            d.polygon([(x * K, y * K) for x, y in poly], fill=EYE + (255,))
    eye.putalpha(ImageChops.multiply(eye.getchannel("A"), main))
    return main, farA, eye


def reduce_layers(L, size):
    main, farA, eye = L
    f = N // size
    r = (lambda im: im.reduce(f)) if N % size == 0 else (lambda im: im.resize((size, size), Image.BOX))
    ea = eye.getchannel("A")
    rgb = Image.new("RGB", (N, N), (0, 0, 0)); rgb.paste(eye.convert("RGB"), mask=ea)
    return r(main), r(farA), r(rgb), r(ea)


def colorize(R, color, far=None):
    import numpy as np
    main, farA, ergb, ea = [np.asarray(x).astype(float) / 255 for x in R]
    c = np.array(color, float) / 255
    cs = (np.array(far, float) / 255) if far is not None else c * SHADE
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
