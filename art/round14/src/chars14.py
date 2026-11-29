#!/usr/bin/env python3
"""14라운드 후보 캐릭터 7종. 모든 숫자는 격자 칸(1칸 = 1pt = 3px) 단위.

각 후보: poses(variant) → {"still", "run_1".."run_4", "rest_1", "rest_2"} 의 Pose.
CONCEPTS 에 이름·한 문장·성격·형태 언어·움직임 아이디어를 함께 적는다.
"""
import math
from core14 import Pose, ell, circ, cap, blob, curve, squircle, xf, xpt, leg

# 두 다리 달리기 4장: (가까운 다리 허벅지각, 무릎), (먼 다리), 들림, 몸 늘림
RUN2 = [
    dict(n=(34, 6), f=(-40, 48), lift=0.0, sx=1.06, sy=0.93),    # 1 가까운 발 착지(낮음)
    dict(n=(-30, 22), f=(44, 104), lift=2.4, sx=0.95, sy=1.07),  # 2 박차고 공중(높음)
    dict(n=(-40, 48), f=(34, 6), lift=0.0, sx=1.06, sy=0.93),    # 3 먼 발 착지(낮음)
    dict(n=(44, 104), f=(-30, 22), lift=2.4, sx=0.95, sy=1.07),  # 4 공중(높음)
]
STILL2 = dict(n=(6, 0), f=(-6, 0), lift=0.0, sx=1.0, sy=1.0)


def _biped(p, g, body_fn, legcfg, lean, ph, eyes_mode="open", rest=False):
    """body_fn(p, ph) → (shapes, eyes, extra_far). 원점은 엉덩이 줄 가운데."""
    shapes, eyes, far_extra = body_fn(ph)
    piv = (0.0, 0.0)
    kw = dict(piv=piv, rot=lean, sx=g["sx"], sy=g["sy"])
    T, S, R, hx_n, hx_f = legcfg["thigh"], legcfg["shin"], legcfg["r"], legcfg["hn"], legcfg["hf"]
    foot = legcfg.get("foot", (1.3, 0.9))
    if not rest:
        for pts in leg((hx_f, 0), T, S, g["f"][0], g["f"][1], R, foot):
            p.add("far", pts)
    for pts in far_extra:
        p.add("far", xf(pts, **kw))
    for pts in shapes:
        p.add("body", xf(pts, **kw))
    if not rest:
        for pts in leg((hx_n, 0), T, S, g["n"][0], g["n"][1], R, foot):
            p.add("body", pts)
    else:
        # 쉼: 다리를 접어 몸 아래에 발끝만
        p.add("far", ell(hx_f + 1.2, 0.2, foot[0] + 0.2, foot[1], 0))
        p.add("body", ell(hx_n + 1.8, 0.2, foot[0] + 0.3, foot[1], 0))
    for (x, y, near) in eyes:
        ex, ey = xpt((x, y), **kw)
        p.eye(ex, ey, eyes_mode, near)
    return p


def _set(build):
    out = {"still": build("still", 0, STILL2)}
    for i, g in enumerate(RUN2):
        out[f"run_{i + 1}"] = build("run", i, g)
    out["rest_1"] = build("rest", 0, dict(n=(0, 0), f=(0, 0), lift=0.0, sx=1.07, sy=0.90))
    out["rest_2"] = build("rest", 1, dict(n=(0, 0), f=(0, 0), lift=0.0, sx=1.0, sy=1.0))
    return out


# ---------------------------------------------------------------- 1 포실(puff)
def puff(v=None):
    v = v or {}
    R = v.get("R", 6.6)
    cy = -R + 1.2

    def body(ph):
        fur, tuft = v.get("fur", "top3"), v.get("tuft", "leaf")
        N = 24 if fur == "back" else 16
        bumps = {"top3": (9, 11, 13), "back": (10, 12, 14, 16), "none": (), "top2": (13, 15),
                 "crown1": (11,), "crown2": (10, 12), "tail": (8,)}[fur]
        ctrl = []
        for k in range(N):
            a = 2 * math.pi * k / N
            r = R * (v.get("sx", 1.0) if abs(math.cos(a)) > 0.7 else 1.0)
            if k in bumps:
                r += v.get("bump", 1.05) + v.get("bumpw", 0.0) * math.sin(math.radians(ph))
            ctrl.append((0.3 + r * math.cos(a), cy + r * math.sin(a)))
        shp = [blob(ctrl, 6)]
        sw = 14 * math.sin(math.radians(ph))
        if tuft == "leaf":
            base = (1.2, cy - R + 0.3)
            a1 = math.radians(-140 + sw)
            mid = (base[0] + 2.6 * math.cos(a1), base[1] + 2.6 * math.sin(a1))
            a2 = math.radians(-195 + sw * 1.6)
            tip = (mid[0] + 2.2 * math.cos(a2), mid[1] + 2.2 * math.sin(a2))
            shp += [cap(base, mid, 1.0, 0.8), cap(mid, tip, 0.8, 0.6)]
        elif tuft == "curl":
            # 정수리 앞쪽에서 뒤로 넘어가는 짧은 털 두 가닥(바람에 눕는 앞머리)
            for off, ln in ((0.0, 3.0), (-2.2, 2.4)):
                base = (1.8 + off, cy - R + 0.6)
                a1 = math.radians(-115 + sw * 0.8 + off * 6)
                tip = (base[0] + ln * math.cos(a1), base[1] + ln * math.sin(a1))
                a2 = math.radians(-185 + sw * 1.5)
                tip2 = (tip[0] + 1.2 * math.cos(a2), tip[1] + 1.2 * math.sin(a2))
                shp += [cap(base, tip, 1.0, 0.75), cap(tip, tip2, 0.75, 0.55)]
        ey, ex = v.get("ey", 0.6), v.get("ex", 0.0)
        eyes = [(2.0 + ex, cy + ey, True), (4.9 + ex, cy + ey - 0.2, False)]
        return shp, eyes, []

    lc = dict(thigh=v.get("leg", 4.0), shin=v.get("leg", 4.0) + 0.1, r=v.get("legr", 0.8), hn=1.4, hf=-0.6,
              foot=(1.35, 0.8 + (v.get("legr", 0.8) - 0.8)))

    def build(kind, i, g):
        p = Pose(g["lift"])
        if kind == "rest":
            return _biped(p, g, lambda ph: _sit(body(ph), 2.6 if i == 0 else 2.2), lc, -3, 0, "closed", True)
        lean = 0 if kind == "still" else 9
        return _biped(p, g, body, lc, lean, i * 90 + 30, "open")

    def _sit(res, drop):
        shp, eyes, fe = res
        shp = [xf(s, dy=drop) for s in shp]
        eyes = [(x, y + drop, n) for x, y, n in eyes]
        return shp, eyes, fe

    return _set(build)


# ---------------------------------------------------------------- 2 모두(tofu)
def tofu(v=None):
    v = v or {}
    A, B = v.get("A", 7.0), v.get("B", 5.9)
    cy = -B + 1.3

    def body(ph):
        shp = [squircle(0.2, cy, A, B, v.get("n", 3.6))]
        ey, ex = v.get("ey", 0.2), v.get("ex", 0.0)
        eyes = [(2.3 + ex, cy + ey, True), (5.1 + ex, cy + ey - 0.1, False)]
        return shp, eyes, []

    L = v.get("leg", 2.7)
    lc = dict(thigh=L, shin=L, r=v.get("legr", 1.15), hn=1.6, hf=-1.8, foot=(1.45, 1.0))

    def build(kind, i, g):
        p = Pose(g["lift"])
        if kind == "rest":
            def sb(ph):
                s, e, f = body(ph)
                return [xf(x, dy=2.4 + 0.3 * i) for x in s], [(a, b + 2.4 + 0.3 * i, n) for a, b, n in e], f
            return _biped(p, g, sb, lc, 0, 0, "closed", True)
        if kind == "still":
            return _biped(p, g, body, lc, 0, 0)

        def sheared(ph):
            s, e, f = body(ph)
            k = 0.16 if i % 2 == 0 else 0.10
            s = [xf(x, piv=(0, 0), shear=k) for x in s]
            e = [(xpt((a, b), piv=(0, 0), shear=k)) + (n,) for a, b, n in e]
            return s, e, f
        return _biped(p, g, sheared, lc, 4, 0)

    return _set(build)


# ---------------------------------------------------------------- 3 구르미(wheel)
def wheel(v=None):
    v = v or {}
    WR = v.get("WR", 4.5)
    RX, RY = v.get("RX", 5.9), v.get("RY", 5.4)

    def make(kind, i):
        p = Pose(0.0)
        hub = (0.0, -WR)
        alpha = (i * 22.5) if kind == "run" else 0.0
        # 바퀴(몸색): 테 + 살 4 + 축
        p.add("body", circ(hub[0], hub[1], WR, 48))
        p.add("body", circ(hub[0], hub[1], WR - 1.25, 40), "sub")
        for k in range(4):
            a = math.radians(alpha + 45 + 90 * k)
            p.add("body", cap(hub, (hub[0] + (WR - 0.6) * math.cos(a), hub[1] + (WR - 0.6) * math.sin(a)), 0.5))
        p.add("body", circ(hub[0], hub[1], 1.15))
        if kind == "run":
            lean, bob, sw = 11, (-0.7 if i % 2 else 0.0), [-22, -34, -26, -40][i]
            sq = (1.04, 0.95) if i % 2 == 0 else (0.97, 1.04)
        elif kind == "rest":
            lean, bob, sw, sq = -6, 0.8 + 0.3 * i, 35, (1.03, 0.96) if i == 0 else (1.0, 1.0)
        else:
            lean, bob, sw, sq = 0, 0.0, -8, (1.0, 1.0)
        top = []
        cy = hub[1] - WR - 1.3 - RY + bob
        top.append(cap(hub, (0.0, cy + RY - 0.4), 0.75))
        top.append(ell(0.0, cy, RX, RY))
        # 더듬이: 위로 섰다가 속도에 따라 뒤로 눕고 끝이 한 박자 늦게 따라옴
        b0 = (-0.6, cy - RY + 0.4)
        a1 = math.radians(-90 + sw * 0.6)
        m = (b0[0] + 2.4 * math.cos(a1), b0[1] + 2.4 * math.sin(a1))
        a2 = math.radians(-90 + sw * 1.4)
        t = (m[0] + 2.0 * math.cos(a2), m[1] + 2.0 * math.sin(a2))
        top += [cap(b0, m, 0.55), cap(m, t, 0.55), circ(t[0], t[1], 1.15)]
        kw = dict(piv=hub, rot=lean, sx=sq[0], sy=sq[1])
        for s in top:
            p.add("body", xf(s, **kw))
        mode = "closed" if kind == "rest" else "open"
        for (x, y, n) in [(1.9, cy + 0.6, True), (4.5, cy + 0.4, False)]:
            ex, ey = xpt((x, y), **kw)
            p.eye(ex, ey, mode, n)
        return p

    out = {"still": make("still", 0)}
    for i in range(4):
        out[f"run_{i + 1}"] = make("run", i)
    out["rest_1"], out["rest_2"] = make("rest", 0), make("rest", 1)
    return out


# ---------------------------------------------------------------- 4 부싯(ember)
def ember(v=None):
    v = v or {}
    R = v.get("R", 6.0)
    cy = -R + 1.0

    def body_at(ph, tipk=1.0):
        w = math.sin(math.radians(ph))
        w2 = math.sin(math.radians(ph + 120))
        tip = (-6.2 - 1.4 * w * tipk, cy - R - 6.0 * tipk + 1.0 * w2)
        tip2 = (-1.0 - 0.6 * w2, cy - R - 2.6 * tipk)
        ctrl = [(R + 0.2, cy), (R * 0.72, cy + R * 0.72), (0, cy + R), (-R * 0.72, cy + R * 0.72), (-R, cy + 0.2),
                (-R * 0.95, cy - R * 0.55), tip, (-R * 0.42, cy - R * 0.80), tip2, (R * 0.42, cy - R * 0.88),
                (R * 0.86, cy - R * 0.45)]
        shp = [blob(ctrl, 8)]
        eyes = [(1.8, cy + 0.9, True), (4.6, cy + 0.7, False)]
        return shp, eyes, []

    lc = dict(thigh=2.4, shin=2.5, r=1.0, hn=1.2, hf=-1.4, foot=(1.3, 0.85))

    def build(kind, i, g):
        p = Pose(g["lift"])
        if kind == "rest":
            def sb(ph):
                s, e, f = body_at(200 + 90 * i, 0.35)
                return [xf(x, dy=2.2) for x in s], [(a, b + 2.2, n) for a, b, n in e], f
            return _biped(p, g, sb, lc, 0, 0, "closed", True)
        if kind == "still":
            return _biped(p, g, lambda ph: body_at(0, 0.75), lc, 0, 0)
        return _biped(p, g, lambda ph: body_at(i * 90, 1.0), lc, 10, 0)

    return _set(build)


# ---------------------------------------------------------------- 5 꼬물(inchy)
def inchy(v=None):
    v = v or {}
    TH = v.get("TH", 3.1)

    def make(kind, i):
        p = Pose(0.0)
        if kind == "run":
            c = [-7.5, -3.0, 1.5, 6.0][i]
            h = [5.5, 6.5, 6.5, 4.5][i]
            comp = [0.86, 0.82, 0.82, 0.9][i]
            headlift = [0.0, 0.0, 0.6, 2.2][i]
        elif kind == "rest":
            c, h, comp, headlift = 0, 0.0, 1.0, -0.2 + 0.3 * i
        else:
            c, h, comp, headlift = 0, 1.2, 0.95, 0.8
        xs = [-10 + 19 * k / 24 for k in range(25)]
        pts = []
        for k, x in enumerate(xs):
            y = -TH - h * math.exp(-((x - c) / 3.2) ** 2)
            if k > 18:
                y -= headlift * (k - 18) / 6
            pts.append((x * comp + (1 - comp) * 6, y))
        # 몸: 가시 위의 원 합집합 → 앞 끝(머리)이 조금 굵음
        for k, (x, y) in enumerate(pts):
            r = TH * (0.82 + 0.28 * k / 24)
            if kind == "rest":
                r *= 1.0 + 0.04 * (1 - i)
            p.add("body", circ(x, y, r, 28))
        hx, hy = pts[-1]
        mode = "closed" if kind == "rest" else "open"
        p.eye(hx - 0.4, hy - 0.4, mode, True)
        p.eye(hx + 2.1, hy - 0.5, mode, False)
        return p

    out = {"still": make("still", 0)}
    for i in range(4):
        out[f"run_{i + 1}"] = make("run", i)
    out["rest_1"], out["rest_2"] = make("rest", 0), make("rest", 1)
    return out


# ---------------------------------------------------------------- 6 꼬리(kkori)
def kkori(v=None):
    v = v or {}
    R = v.get("R", 6.2)
    cy = -R + 1.1

    def body(ph, amp=2.6, lift=0.0):
        shp = [circ(1.2, cy, R, 48)]
        n = 14
        for k in range(n + 1):
            u = k / n
            x = -3.6 - 11.0 * u
            y = cy + 1.0 - lift * u + amp * u * math.sin(2 * math.pi * 0.95 * u - math.radians(ph))
            r = 2.3 * (1 - u) + 0.65 * u
            shp.append(circ(x, y, r, 24))
        eyes = [(3.0, cy + 0.5, True), (5.8, cy + 0.3, False)]
        return shp, eyes, []

    lc = dict(thigh=2.5, shin=2.5, r=1.0, hn=2.3, hf=0.2, foot=(1.3, 0.85))

    def build(kind, i, g):
        p = Pose(g["lift"])
        if kind == "rest":
            def sb(ph):
                s, e, f = body(90 * i, 0.6, -1.5)
                return [xf(x, dy=2.2) for x in s], [(a, b + 2.2, n) for a, b, n in e], f
            return _biped(p, g, sb, lc, 0, 0, "closed", True)
        if kind == "still":
            return _biped(p, g, lambda ph: body(0, 1.2, 1.5), lc, 0, 0)
        return _biped(p, g, lambda ph: body(i * 90, 2.6, 0.5), lc, 8, 0)

    return _set(build)


# ---------------------------------------------------------------- 7 별콩(konpe)
def konpe(v=None):
    v = v or {}
    RO, RI = v.get("RO", 7.4), v.get("RI", 5.7)

    def make(kind, i):
        lift = 0.0
        if kind == "run":
            al, lift, sq = i * 18.0, [0.0, 1.3, 0.0, 1.3][i], [(1.05, 0.95), (0.97, 1.03)][i % 2]
        elif kind == "rest":
            al, sq = 0.0, [(1.05, 0.93), (1.02, 0.97)][i]
        else:
            al, sq = 0.0, (1.0, 1.0)
        p = Pose(lift)
        c = (0.0, -RO)
        ctrl = []
        for k in range(10):
            a = math.radians(-90 + al + 36 * k)
            r = RO if k % 2 == 0 else RI
            ctrl.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
        shp = xf(blob(ctrl, 8), piv=(0, 0), sx=sq[0], sy=sq[1])
        p.add("body", shp)
        mode = "closed" if kind == "rest" else "open"
        for (x, y, n) in [(1.9, c[1] + 0.9, True), (4.6, c[1] + 0.7, False)]:
            ex, ey = xpt((x, y), piv=(0, 0), sx=sq[0], sy=sq[1])
            p.eye(ex, ey, mode, n)
        return p

    out = {"still": make("still", 0)}
    for i in range(4):
        out[f"run_{i + 1}"] = make("run", i)
    out["rest_1"], out["rest_2"] = make("rest", 0), make("rest", 1)
    return out


CONCEPTS = [
    dict(id="puff", name="포실", fn=puff,
         one="털 볼록 셋이 달린 공에 긴 다리 두 개, 머리 위 털 한 가닥이 뒤로 휘날리는 털뭉치",
         traits="겁 많음 · 부지런함 · 금방 들뜸", shape="원(몸) + 가는 선(다리·털 가닥)",
         move="긴 두 다리 가위 교차, 몸이 착지 때 납작·공중에 길쭉, 털 가닥이 한 박자 늦게 따라옴"),
    dict(id="tofu", name="모두", fn=tofu,
         one="모서리만 둥근 네모 몸에 짧고 굵은 다리, 뛰면 몸이 앞으로 비스듬히 기우는 두부 같은 꼬마",
         traits="묵묵함 · 고집 · 성실", shape="사각(몸) + 원(다리 끝)",
         move="짧은 다리 교차, 몸이 평행사변형으로 기울고 위아래로 찌그러짐"),
    dict(id="wheel", name="구르미", fn=wheel,
         one="달걀 몸이 외바퀴 위에 올라탄 정령, 더듬이 끝 방울이 속도만큼 뒤로 눕는다",
         traits="호기심 · 신남 · 덜렁댐", shape="원(몸·바퀴) + 선(더듬이)",
         move="바퀴 살 4개가 돌아가고(한 장에 22.5도), 몸이 앞으로 기울고, 더듬이가 뒤로"),
    dict(id="ember", name="부싯", fn=ember,
         one="폰이 바빠질수록 머리 불꽃 끝이 길어지는 작은 불씨 정령",
         traits="성급함 · 열정 · 잘 삐침", shape="원(몸 아래) + 삼각(불꽃 끝)",
         move="짧은 다리 교차, 불꽃 끝 두 갈래가 한 바퀴에 한 번 너울"),
    dict(id="inchy", name="꼬물", fn=inchy,
         one="다리 없이 등에 혹을 굴려 앞으로 가는 말랑한 떡 벌레",
         traits="느긋함 · 끈기 · 순함", shape="둥근 막대",
         move="등의 혹이 뒤에서 앞으로 지나가고 마지막 장에 고개를 듦"),
    dict(id="kkori", name="꼬리", fn=kkori,
         one="동그란 몸보다 긴 꼬리를 물결치며 달리는 올챙이 닮은 꼬마",
         traits="장난꾸러기 · 산만함 · 빠름", shape="원(몸) + 가늘어지는 곡선(꼬리)",
         move="꼬리 물결이 한 장에 90도씩 뒤로 흘러가고 짧은 다리 교차"),
    dict(id="konpe", name="별콩", fn=konpe,
         one="별사탕 껍데기를 굴리며 다니는 작은 정령, 얼굴만 늘 바로 서 있다",
         traits="태평함 · 단순함 · 굴러가면 신남", shape="둥근 별(오각)",
         move="껍데기가 한 장에 18도씩 구르고 뿔이 땅에 닿을 때 통통 튐"),
]
