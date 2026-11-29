"""토끼 한 마리의 생김새(P)와 자세(pose)를 받아 도형 묶음을 만든다.

몸 중심을 (0,0)에 두고 오른쪽을 보는 옆모습(머리는 3/4, 눈 두 개)으로 그린 뒤,
자세의 기울기·늘임·이동을 적용한다. 크기 맞춤(fit)은 build_rabbit.py 가 한다.
"""
import math
from rabbit_geom import ell, circ, cap, ear, inner_ear, xform, dirv

# 기본 생김새(12변형은 여기서 일부만 바꾼다)
BASE = dict(
    color="#9FE5C8", tone=None,
    hr=16.0, hsx=1.08,              # 머리 반지름, 가로 늘임
    hx=9.5, hy=-13.5,               # 몸 중심 기준 머리 위치
    brx=16.0, bry=12.5,             # 몸 반지름
    cheek=0.0,                      # 볼 부풀림(0~1)
    muzzle=0.35,                    # 입 주변 둥근 볼록(옆모습 토끼 코끝)
    # 귀: 가까운 귀(near)·먼 귀(far)
    eL=26.0, eW=8.6, eA=-12.0, eSp=15.0, eBend=-8.0,
    eFoldNear=None, eFoldFar=None,  # (f, 각도)
    eCurl=0.0,                      # 끝이 뒤로 말림(도)
    lop=False,
    eyeR=3.7, eyeRy=4.1, eyeGap=8.4, eyeFwd=0.20, eyeLow=0.10,
    tail=5.0,
    legW=6.0, footL=12.0, frontL=1.0,
    tuft=False,                     # 앞머리 한 가닥(개성)
    belly=False,
    s_core=1.5,
)


def P(**kw):
    p = dict(BASE); p.update(kw); return p


# 자세 기본값: 앉아서 정면을 봄(정지)
STILL = dict(rot=0, sx=1.0, sy=1.0, dy=0, dx=0,
             earN=0, earF=0, earBend=0,               # 귀 각도 더하기(겹침 지연)
             front=(4, 1.0), hind=("sit", 0, 1.0),    # 앞발 각도·길이배, 뒷발 모드
             headRot=0, eyes="open", tailUp=0, breathe=1.0)


def build(p, pose):
    q = dict(STILL); q.update(pose)
    hr, hx, hy = p["hr"], p["hx"], p["hy"]
    brx, bry = p["brx"], p["bry"]
    G = bry                                   # 땅 높이(앉은 자세 기준)
    # 달리기 늘임: 몸통만 길게(머리·눈은 그대로, 앞으로 밀려남)
    bs = q.get("bs", 1.0)
    brx, bry = brx * bs, bry / bs ** 0.6
    hx = hx + p["brx"] * (bs - 1) * 0.9
    hy = hy + q.get("hdy", 0)
    core, thin, tone = [], [], []

    # 몸: 뒤가 무거운 달걀 + 엉덩이 + 꼬리
    core.append(ell(0, 0, brx, bry))
    hm, ha, hl = q["hind"]
    haunch = (-brx * 0.30, bry * 0.22)
    core.append(ell(haunch[0], haunch[1], brx * 0.66, bry * 0.78))
    tx, ty = -brx * (1.0 + p.get("tailOut", 0)), bry * (0.05 - p.get("tailHi", 0)) - q["tailUp"]
    core.append(circ(tx, ty, p["tail"]))

    # 머리(따로 회전할 수 있게 묶음)
    head, hthin, htone = [], [], []
    head.append(ell(hx, hy, hr * p["hsx"], hr))
    if p["muzzle"]:
        m = p["muzzle"]
        head.append(ell(hx + 0.55 * hr, hy + 0.30 * hr, hr * (0.45 + 0.1 * m), hr * (0.42 + 0.1 * m)))
    if p["cheek"] > 0:
        c = p["cheek"]
        head.append(ell(hx + 0.28 * hr, hy + 0.42 * hr, hr * (0.62 + 0.25 * c), hr * (0.48 + 0.2 * c)))
        head.append(ell(hx - 0.25 * hr, hy + 0.45 * hr, hr * (0.55 + 0.2 * c), hr * (0.42 + 0.18 * c)))
    # 귀
    eL, eW = p["eL"], p["eW"]
    nb = (hx - 0.12 * hr, hy - 0.80 * hr)
    fb = (hx - p.get("fbx", 0.50) * hr, hy - p.get("fby", 0.62) * hr)
    if p["lop"]:
        e1, s1 = ear(fb[0], fb[1], -70 + q["earF"], eL, eW, bend=-115 + q["earBend"], root=5)
        e2, s2 = ear(nb[0], nb[1], -40 + q["earN"], eL, eW, bend=-130 + q["earBend"], root=5)
    else:
        e1, s1 = ear(fb[0], fb[1], p["eA"] - p["eSp"] + q["earF"], eL * 0.94, eW,
                     bend=p["eBend"] + p["eCurl"] * 0 + q["earBend"], fold=p["eFoldFar"])
        e2, s2 = ear(nb[0], nb[1], p["eA"] + q["earN"], eL, eW,
                     bend=p["eBend"] + q["earBend"], fold=p["eFoldNear"])
        if p["eCurl"]:
            e1, s1 = ear(fb[0], fb[1], p["eA"] - p["eSp"] + q["earF"], eL * 0.94, eW,
                         bend=p["eBend"] + q["earBend"], fold=(0.72, p["eCurl"]))
            e2, s2 = ear(nb[0], nb[1], p["eA"] + q["earN"], eL, eW,
                         bend=p["eBend"] + q["earBend"], fold=(0.72, p["eCurl"]))
    hthin += [e1, e2]
    if p["tone"]:
        htone.append(inner_ear(s2, eW))
    if p["tuft"]:
        tb = (hx + 0.30 * hr, hy - 0.88 * hr)
        t1, _ = ear(tb[0], tb[1], 38, 6.5, 4.2, bend=40, root=3)
        hthin.append(t1)
    # 눈
    ex = hx + p["eyeFwd"] * hr
    ey = hy + p["eyeLow"] * hr
    g = p["eyeGap"] / 2
    eyes = [(ex - g, ey, p["eyeR"] * 0.94, p["eyeRy"] * 0.94), (ex + g, ey, p["eyeR"], p["eyeRy"])]
    closed = [(ex - g, ey + 0.8, p["eyeR"] * 0.62), (ex + g, ey + 0.8, p["eyeR"] * 0.66)]

    # 머리 끄덕임(목 근처 기준)
    hp = (hx - 0.3 * hr, hy + 0.6 * hr)
    head = [xform(a, rot=q["headRot"], about=hp) for a in head]
    hthin = [xform(a, rot=q["headRot"], about=hp) for a in hthin]
    htone = [xform(a, rot=q["headRot"], about=hp) for a in htone]

    def rp(pt):
        return xform([pt], rot=q["headRot"], about=hp)[0]
    eyes = [(*rp((e[0], e[1])), e[2], e[3]) for e in eyes]
    closed = [(*rp((e[0], e[1])), e[2]) for e in closed]

    if p.get("legacy"):          # 반복 전: 머리도 몸과 같이 크게 녹임
        core += head; headp = []
    else:
        headp = head
    thin += hthin; tone += htone

    # 앞발: 가슴 아래에서 땅까지(앉은 자세), 달리기는 각도·길이배
    fa, fl = q["front"]
    fx, fy = (brx * 0.62, bry * 0.30) if p.get("legacy") else (brx * 0.50, bry * 0.50)
    Lf0 = (G - p["legW"] * 0.5) - fy + p["frontL"]
    L = Lf0 * fl if (hm == "sit" or p.get("legacy")) else p.get("runFront", 9.5) * fl
    ux, uy = math.sin(math.radians(fa)), math.cos(math.radians(fa))
    thin.append(cap(fx, fy, fx + ux * L, fy + uy * L, p["legW"] * 0.95, p["legW"] * 0.85))
    # 뒷발
    if hm == "sit":
        fy2 = G - p["legW"] * 0.5
        thin.append(cap(haunch[0] - 2, fy2, haunch[0] - 2 + p["footL"] * hl, fy2, p["legW"] * 1.0, p["legW"] * 1.0))
    else:
        sx0, sy0 = haunch[0] - 1, haunch[1] + bry * 0.40
        Lh = p["footL"] * hl + 2
        ux, uy = math.sin(math.radians(ha)), math.cos(math.radians(ha))
        thin.append(cap(sx0, sy0, sx0 + ux * Lh, sy0 + uy * Lh, p["legW"] * 1.15, p["legW"] * p.get("footTip", 0.85)))
    if p["belly"] and p["tone"]:
        tone.append(ell(brx * 0.35, bry * 0.35, brx * 0.55, bry * 0.5, rot=-15))

    # 자세 전체: 늘임·기울기·이동 (몸 중심 기준, 숨쉬기는 세로만)
    s = (q["sx"], q["sy"] * q["breathe"])
    about = (0, bry)  # 바닥 쪽을 기준으로 늘여 발이 뜨지 않게

    def T(poly):
        return xform(poly, s=s, rot=q["rot"], about=about, off=(q["dx"], q["dy"]))
    core = [T(a) for a in core]; thin = [T(a) for a in thin]; tone = [T(a) for a in tone]

    # 땅 맞춤: 가장 낮은 점을 땅(G) - lift 에 둔다(발이 땅 밑으로 들어가지 않게)
    headp = [T(a) for a in headp]
    lowest = max(y for a in core + thin + headp for (_, y) in a)
    shy = (G - q.get("lift", 0)) - lowest

    def T(poly, _T=T):
        return [(x, y + shy) for (x, y) in _T(poly)]
    core = [[(x, y + shy) for (x, y) in a] for a in core]
    headp = [[(x, y + shy) for (x, y) in a] for a in headp]
    thin = [[(x, y + shy) for (x, y) in a] for a in thin]
    tone = [[(x, y + shy) for (x, y) in a] for a in tone]

    def Tp(x, y):
        return T([(x, y)])[0]
    eyes = [(*Tp(e[0], e[1]), e[2], e[3]) for e in eyes]
    closed = [(*Tp(e[0], e[1]), e[2]) for e in closed]
    fig = dict(core=core, head=headp, thin=thin, tone=tone, s_core=p["s_core"], s_join=p.get("s_join", 0.9))
    if q["eyes"] == "open":
        fig["eyes"] = eyes
    else:
        fig["closed"] = closed
    return fig


def shift(fig, s, dx, dy):
    """크기 맞춤: 108 칸 안에서 배율 s, 이동 (dx,dy)."""
    def f(poly):
        return [(x * s + dx, y * s + dy) for x, y in poly]
    out = dict(fig)
    for k in ("core", "head", "thin", "tone"):
        out[k] = [f(a) for a in fig.get(k, [])]
    out["eyes"] = [(x * s + dx, y * s + dy, rx * s, ry * s) for (x, y, rx, ry) in fig.get("eyes", [])]
    out["closed"] = [(x * s + dx, y * s + dy, w * s) for (x, y, w) in fig.get("closed", [])]
    out["s_core"] = fig["s_core"] * s
    out["s_join"] = fig["s_join"] * s
    return out


def bbox(fig):
    xs, ys = [], []
    for k in ("core", "head", "thin"):
        for a in fig[k]:
            for x, y in a:
                xs.append(x); ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)
