#!/usr/bin/env python3
"""19라운드 동물 4종(말·치타·돼지·사슴)의 뼈대와 7장 자세.

모든 동물은 오른쪽(+x)을 향한다. 단위는 설계 단위(몸통 길이 ≈ 9~11).
다리 각도는 '바로 아래 0, 앞 +'(절대각). tilt 는 +면 코가 내려감.
flex 는 척추 굽힘(+면 등이 둥글게 말리며 엉덩이가 내려감, -면 쭉 펴짐).
"""
import math
from core19 import (Pose, ell, cap, blob, curve, ribbon, rot, tr, dirv, chain)


def _pt(p, piv, deg):
    return rot([p], piv, deg)[0]


def bend(pts, flex, x0=0.0, L=5.0, piv_y=-1.0):
    """x<x0 인 뒷몸을 x 에 비례해 돌려 척추를 굽힌다."""
    out = []
    for x, y in pts:
        if x < x0:
            a = flex * min(1.0, (x0 - x) / L)
            out.append(_pt((x, y), (x0, piv_y), -a))
        else:
            out.append((x, y))
    return out


def leg(P, root, segs, fill, body_idx=None, patch=None, hoof=None):
    polys, j = chain(root, segs)
    hp = None
    if hoof:
        a = segs[-1][1]
        w, h = hoof[:2]
        end = j[-1]
        d = dirv(a)
        hp = cap(end, (end[0] + d[0] * h, end[1] + d[1] * h), w * 0.9, w, 8)
        if len(hoof) < 3:
            polys.append(hp)
            hp = None
    idx = P.add(polys, fill)
    if hp is not None:
        P.add([hp], hoof[2] if fill != "far" else "acc")
    if patch and body_idx is not None:
        rx, ry, dy = patch
        P.patch(ell(root[0], root[1] + dy, rx, ry), fill, [body_idx, idx])
    return idx, j


def quad(S, p):
    """S: 동물 명세, p: 자세. 공통 그리기 순서: 먼 다리 → 꼬리 → 몸(몸통·목·머리) → 가까운 다리 → 장식."""
    P = Pose(p.get("lift", 0.0))
    t = p.get("tilt", 0.0)
    fx = p.get("flex", 0.0)
    C = S["C"]
    sx, sy = p.get("sx", 1.0), p.get("sy", 1.0)      # 몸통 늘이기·누르기(squash & stretch)
    sq = lambda q: (C[0] + (q[0] - C[0]) * sx, C[1] + (q[1] - C[1]) * sy)
    B = lambda q: _pt(sq(bend([q], fx, S.get("bx", 0.0), S.get("bL", 5.0), C[1])[0]), C, t)
    torso = [_pt(sq(q), C, t) for q in bend(blob(S["torso"]), fx, S.get("bx", 0.0), S.get("bL", 5.0), C[1])]

    # 목과 머리
    nb_top, nb_bot = B(S["neck_top"]), B(S["neck_bot"])
    na = math.radians(p.get("neck", S.get("neck", 50)) - t)
    nl = S["nl"]
    poll = (nb_top[0] + nl * math.cos(na) + S.get("poll_dx", 0.3), nb_top[1] - nl * math.sin(na))
    ha = p.get("head", S.get("head", 50))
    u = (math.cos(math.radians(ha)), math.sin(math.radians(ha)))
    v = (-u[1], u[0])
    hs = S.get("head_scale", 1.0)
    H = lambda a, b: (poll[0] + hs * (a * u[0] + b * v[0]), poll[1] + hs * (a * u[1] + b * v[1]))
    head = blob([H(a, b) for a, b in S["head_pts"]])
    body_polys = [torso, head]
    if nl > 0.01:
        th = H(*S["throat"])
        crest = ((nb_top[0] + poll[0]) / 2 - S.get("crest", 0.5) * math.sin(na),
                 (nb_top[1] + poll[1]) / 2 - S.get("crest", 0.5) * math.cos(na))
        neck = blob([nb_top, crest, H(*S["neck_join"][0]), H(*S["neck_join"][1]), th,
                     ((th[0] + nb_bot[0]) / 2 + 0.25, (th[1] + nb_bot[1]) / 2 + 0.1), nb_bot,
                     B(S["neck_in"])], 8)
        body_polys.insert(1, neck)
    else:
        crest = poll
    ctx = dict(face=S.get("face"), B=B, H=H, poll=poll, nb_top=nb_top, crest=crest, na=na, u=u, v=v, t=t)

    def segs(kind, ang):
        return [(L, a, r1, r2) for (L, r1, r2), a in zip(S[kind], ang)]

    # 먼 다리
    leg(P, B(S["fore_root_far"]), segs("fore", p["ff"]), "far", hoof=S.get("hoof"))
    leg(P, B(S["hind_root_far"]), segs("hind", p["hf"]), "far", hoof=S.get("hoof"))
    if "before_body" in S:
        S["before_body"](P, ctx, p)
    b = P.add(body_polys, "body")
    ctx["b"] = b
    leg(P, B(S["hind_root"]), segs("hind", p["hn"]), "body", b, S["hind_patch"], S.get("hoof"))
    leg(P, B(S["fore_root"]), segs("fore", p["fn"]), "body", b, S["fore_patch"], S.get("hoof"))
    if "after_body" in S:
        S["after_body"](P, ctx, p)
    # 눈
    P.dot(H(*S["eye"]), S.get("eye_r", 1.5), "eye", snap=True)
    hp = head
    P.anchors["head"] = (sum(x for x, _ in hp) / len(hp), sum(y for _, y in hp) / len(hp))
    P.anchors["eye"] = H(*S["eye"])
    return P


# ======================================================================= 말
def _mane(P, c, p, lobes, depth, sweep, fill="acc2"):
    """목덜미 위 봉우리 덩어리 하나(몸 뒤에 깔려 바깥 봉우리만 보인다)."""
    poll, top = c["poll"], c["nb_top"]
    ax, ay = top[0] - poll[0], top[1] - poll[1]
    L = math.hypot(ax, ay) or 1
    ax, ay = ax / L, ay / L
    nx, ny = (ay, -ax) if -ax < 0 else (-ay, ax)
    if ny > 0:
        nx, ny = -nx, -ny
    q = lambda s, o, b=0.0: (poll[0] + ax * L * s + nx * o + ax * b, poll[1] + ay * L * s + ny * o + ay * b)
    pts = [q(-0.05, -0.6)]
    n = len(lobes)
    for j, (s0, d) in enumerate(lobes):
        pts.append(q(s0, depth * d, sweep * d))
        if j < n - 1:
            pts.append(q((s0 + lobes[j + 1][0]) / 2 + sweep * 0.05, depth * 0.35))
    pts += [q(1.02, 0.1), q(1.0, -0.7), q(0.5, -0.8)]
    P.add(blob(pts, 8), fill)


def _horse_before(P, c, p):
    B = c["B"]
    ta = p.get("tail", 30)
    tb = B((-4.7, -2.7))
    d = (-math.cos(math.radians(ta)), math.sin(math.radians(ta)))
    w = p.get("twob", 0.4)
    # 꼬리: 굵은 몸색 계열 한 덩어리
    P.add(ribbon([tb, (tb[0] + 1.4 * d[0], tb[1] + 1.4 * d[1] - 0.45),
                  (tb[0] + 2.9 * d[0] + w * 0.4, tb[1] + 2.9 * d[1] - w),
                  (tb[0] + 4.3 * d[0] - 0.2, tb[1] + 4.3 * d[1] + w * 0.5)], 1.9, 0.9), "acc2")
    # 갈기: 봉우리 3개, 바람(mane)에 뒤로 쏠림
    mw = p.get("mane", 0.0)
    _mane(P, c, p, [(0.1, 1.0), (0.45, 1.3), (0.82, 1.1)], 1.35, 0.95 + 0.5 * mw)


def _horse_after(P, c, p):
    H, poll, top, b = c["H"], c["poll"], c["nb_top"], c["b"]
    # 귀
    e0 = H(0.2, -0.35)
    ear = [(e0[0] - 0.5, e0[1] + 0.3), (e0[0] - 0.3, e0[1] - 1.5), (e0[0] + 0.5, e0[1] + 0.1)]
    ei = P.add(blob(ear, 6), "body")
    P.patch(ell(e0[0], e0[1] + 0.4, 0.55, 0.4), "body", [b, ei])
    # 입·콧구멍
    P.line([H(3.85, 0.8), H(3.4, 0.86), H(3.0, 0.72)], 1.0)
    P.dot(H(4.3, 0.2), 0.8)


HORSE_S = dict(
    C=(0.0, -1.2),
    torso=[(4.4, 0.5), (4.9, -1.3), (4.2, -2.9), (2.6, -3.5), (0.4, -3.0), (-2.2, -3.0), (-3.9, -3.3),
           (-5.0, -2.5), (-5.0, -0.6), (-3.8, 0.7), (-1.6, 0.6), (0.9, 0.9), (3.1, 1.1)],
    neck_top=(2.5, -3.35), neck_bot=(4.8, -1.2), neck_in=(3.0, -1.2), nl=4.9, crest=0.55,
    head_pts=[(-0.2, -0.3), (1.0, -0.6), (2.8, -0.55), (4.3, -0.3), (4.8, 0.35), (4.5, 1.05),
              (3.6, 1.15), (2.7, 1.05), (1.7, 1.95), (0.6, 2.15), (-0.35, 1.25)],
    throat=(0.2, 1.8), neck_join=[(-0.1, -0.2), (0.5, 1.3)],
    eye=(1.45, 0.32), head_scale=1.15,
    fore_root=(3.4, -0.4), fore_root_far=(2.9, -0.5), hind_root=(-3.3, -1.0), hind_root_far=(-3.8, -1.1),
    fore=[(2.7, 0.72, 0.46), (2.3, 0.4, 0.38), (0.75, 0.38, 0.46)],
    hind=[(2.9, 0.92, 0.46), (2.4, 0.4, 0.38), (0.75, 0.38, 0.46)],
    fore_patch=(0.95, 1.1, -0.5), hind_patch=(1.3, 1.3, -0.6),
    before_body=_horse_before, after_body=_horse_after,
)

# Muybridge(1878) 원리: 네 발이 모두 뜨는 순간은 다리를 배 밑으로 모았을 때(run_4).
HORSE = {
    "run_1": dict(tilt=-7, neck=50, head=55, tail=10, twob=0.8, mane=1.0,          # 뒷다리 착지, 앞다리 뻗기 시작
                  fn=[80, 25, 50], ff=[60, 5, 30], hn=[30, 0, 15], hf=[5, -20, -5]),
    "run_2": dict(tilt=0, neck=44, head=52, tail=18, twob=0.2, mane=0.6,           # 앞발 뻗음·뒷발 밀기(가장 긺)
                  fn=[45, 45, 55], ff=[22, 12, 25], hn=[-50, -40, -65], hf=[-30, -15, -5]),
    "run_3": dict(tilt=7, neck=36, head=62, tail=30, twob=-0.4, mane=0.0,          # 선도 앞발 디딤, 뒷발 떠오름
                  fn=[0, -4, 12], ff=[-25, -75, -40], hn=[-40, -5, -25], hf=[-55, -25, -45]),
    "run_4": dict(tilt=-2, neck=46, head=52, tail=14, twob=0.4, lift=1.4, mane=0.4,  # 모은 공중
                  fn=[-10, -100, -75], ff=[0, -85, -60], hn=[45, 10, 30], hf=[25, -5, 15]),
    # 쉼: 풀 뜯기(목을 땅까지) + 가까운 뒷발 하나 쉬기(발굽 끝만 땅)
    "rest_1": dict(tilt=3, neck=-34, head=74, tail=70, twob=0.0, mane=-1.0,
                   fn=[-4, -2, 6], ff=[8, 4, 12], hn=[-6, 22, 58], hf=[-16, 8, 10]),
    # 쉼: 고개 반쯤 들어 씹기, 꼬리 휘두름
    "rest_2": dict(tilt=1, neck=22, head=78, tail=40, twob=-0.9, mane=-0.9,
                   fn=[10, 4, 14], ff=[-8, -6, 2], hn=[-6, 22, 58], hf=[-16, 8, 10]),
    # 정지: 앞발 하나 반 걸음 앞, 무게는 뒤로, 고개 듦
    "still": dict(tilt=-1, neck=54, head=64, tail=62, twob=0.3, mane=-0.6,
                  fn=[16, 8, 18], ff=[-6, -4, 6], hn=[-26, 6, 8], hf=[-6, 16, 18]),
}


def horse(p):
    return quad(HORSE_S, p)





def build(name, table=None):
    table = table or TABLES[name]
    return {k: FUNCS[name](v) for k, v in table.items()}


# ======================================================================= 치타
def _cheetah_before(P, c, p):
    B = c["B"]
    tb = B((-4.8, -2.4))
    up = p.get("tail_up", 0.6)           # 꼬리 끝이 위로 휘는 정도
    ta = math.radians(p.get("tail", 10))
    d = (-math.cos(ta), math.sin(ta))
    pts = [tb]
    for i, L in enumerate([1.6, 3.2, 4.6, 5.9]):
        pts.append((tb[0] + L * d[0], tb[1] + L * d[1] - up * (i * i) * 0.24))
    P.add(ribbon(pts, 1.0, 0.75), "body")
    # 꼬리 끝: 검정 고리 두 개(치타 꼬리 끝 무늬)
    for t0, t1 in ((0.62, 0.72), (0.84, 0.95)):
        seg = curve(pts, 10)
        n = len(seg) - 1
        P.line([seg[int(n * t0)], seg[int(n * t1)]], 3.0)
    # 먼 귀
    H, F = c["H"], c["face"]
    P.add(blob([H(*q) for q in F["ear_far"]], 6), "far")
    if F.get("ear_behind"):   # 가까운 귀를 머리 뒤에 깔아 바깥 둥근 부분만 보이게(머리 위에 붙인 단추처럼 안 보이게)
        P.add(blob([H(*q) for q in F["ear"]], 6), "body")


def _cheetah_after(P, c, p):
    H, b, F = c["H"], c["b"], c["face"]
    # 가까운 귀: 작고 둥글게, 머리 뒤쪽 낮게
    if not F.get("ear_behind"):
        ei = P.add(blob([H(*q) for q in F["ear"]], 6), "body")
        P.patch(ell(*H(*F["ear_patch"]), 0.4, 0.28), "body", [b, ei])
    # 눈물 줄: 눈 안쪽에서 입가로(치타의 핵심 신호)
    if "tear_w0" in F:      # 위(눈 안쪽)는 가늘고 입가로 갈수록 굵어지는 띠
        P.add(ribbon([H(*q) for q in F["tear"]], F["tear_w0"], F["tear_w1"]), "line", stroke=False)
    else:
        P.line([H(*q) for q in F["tear"]], F["tear_w"])
    if F.get("mouth"):
        P.line([H(*q) for q in F["mouth"]], 1.2)
    # 코: 작은 검정 점
    P.dot(H(*F["nose"]), F["nose_r"])


# 얼굴 변형(19라운드). 좌표는 머리 좌표(앞 +a, 아래 +b), poll(머리 뒤 위) 기준.
CHEETAH_FACES = {
    "A": dict(name="A 18라운드 그대로", head_scale=1.2, eye=(1.3, 0.1),
              head_pts=[(-0.25, -0.35), (0.9, -0.62), (1.9, -0.5), (2.55, -0.15), (3.0, 0.15), (3.0, 0.6), (2.45, 1.0),
                        (1.3, 1.25), (0.3, 1.3), (-0.35, 0.75)],
              ear=[(-0.3, -0.2), (-0.35, -0.75), (0.15, -0.85), (0.35, -0.25)], ear_patch=(0.0, 0.0),
              ear_far=[(-0.05, -0.15), (-0.15, -0.7), (0.3, -0.75), (0.45, -0.2)],
              tear=[(1.4, 0.45), (1.55, 0.85), (1.85, 1.15)], tear_w=1.8, nose=(2.85, 0.15), nose_r=0.9),
    "B": dict(name="B 작고 둥근 머리·짧은 주둥이·낮은 귀", head_scale=1.0, eye=(1.35, -0.1), ear_behind=True,
              head_pts=[(-0.3, -0.3), (0.55, -0.78), (1.5, -0.8), (2.2, -0.45), (2.6, 0.05), (2.6, 0.55), (2.2, 0.95),
                        (1.3, 1.2), (0.3, 1.25), (-0.35, 0.7)],
              ear=[(-0.3, -0.3), (-0.2, -1.22), (0.35, -1.3), (0.6, -0.5)],
              ear_far=[(0.3, -0.5), (0.45, -1.15), (0.9, -1.12), (1.0, -0.55)],
              tear=[(1.62, 0.0), (1.92, 0.38), (2.2, 0.72), (2.42, 0.95)], tear_w0=0.14, tear_w1=0.44,
              nose=(2.38, 0.18), nose_r=1.3),
    "C": dict(name="C B + 굵은 눈물 줄·머리 1.1배", head_scale=1.1, eye=(1.35, -0.1), ear_behind=True,
              head_pts=[(-0.3, -0.3), (0.55, -0.78), (1.5, -0.8), (2.2, -0.45), (2.6, 0.05), (2.6, 0.55), (2.2, 0.95),
                        (1.3, 1.2), (0.3, 1.25), (-0.35, 0.7)],
              ear=[(-0.3, -0.3), (-0.2, -1.22), (0.35, -1.3), (0.6, -0.5)],
              ear_far=[(0.3, -0.5), (0.45, -1.15), (0.9, -1.12), (1.0, -0.55)],
              tear=[(1.62, 0.0), (1.92, 0.38), (2.2, 0.72), (2.42, 0.95)], tear_w0=0.18, tear_w1=0.6,
              nose=(2.38, 0.18), nose_r=1.45),
    "D": dict(name="D C + 입선(눈물 줄 끝에서 코 밑으로)", head_scale=1.1, eye=(1.35, -0.1), ear_behind=True,
              head_pts=[(-0.3, -0.3), (0.55, -0.78), (1.5, -0.8), (2.2, -0.45), (2.6, 0.05), (2.6, 0.55), (2.2, 0.95),
                        (1.3, 1.2), (0.3, 1.25), (-0.35, 0.7)],
              ear=[(-0.3, -0.3), (-0.2, -1.22), (0.35, -1.3), (0.6, -0.5)],
              ear_far=[(0.3, -0.5), (0.45, -1.15), (0.9, -1.12), (1.0, -0.55)],
              tear=[(1.62, 0.0), (1.92, 0.38), (2.2, 0.72), (2.42, 0.95)], tear_w0=0.18, tear_w1=0.6,
              mouth=[(2.38, 0.95), (2.55, 0.72), (2.58, 0.42)], nose=(2.38, 0.18), nose_r=1.45),
}
CHEETAH_FACE = "C"


CHEETAH_S = dict(
    C=(0.0, -1.5), bx=0.5, bL=5.0,
    torso=[(4.2, 0.1), (4.9, -1.5), (4.3, -2.9), (2.5, -3.25), (0.0, -2.95), (-2.5, -3.05), (-4.3, -3.05),
           (-5.2, -2.2), (-5.0, -0.9), (-3.9, -0.5), (-2.3, -1.5), (0.0, -1.0), (2.4, 0.4)],
    neck_top=(3.9, -3.0), neck_bot=(4.9, -1.2), neck_in=(3.6, -1.4), nl=1.9, crest=0.25, neck=18, head=14,
    head_pts=None, face=None,
    throat=(0.2, 1.25), neck_join=[(-0.2, -0.3), (0.0, 1.0)],
    eye=None, head_scale=None,
    fore_root=(3.0, -0.7), fore_root_far=(2.5, -0.8), hind_root=(-3.7, -1.3), hind_root_far=(-4.2, -1.4),
    fore=[(2.6, 0.62, 0.38), (2.5, 0.34, 0.3), (0.85, 0.3, 0.4)],
    hind=[(3.0, 0.85, 0.4), (2.5, 0.34, 0.3), (0.95, 0.3, 0.4)],
    fore_patch=(0.85, 1.0, -0.5), hind_patch=(1.15, 1.2, -0.6),
    before_body=_cheetah_before, after_body=_cheetah_after,
)

# 회전 질주(rotary gallop): 한 주기에 공중 두 번 — 쭉 편 공중(run_1), 모은 공중(run_3). Hildebrand 1959.
# 회전 질주(rotary gallop): 한 주기에 공중 두 번 — 편 공중(run_1), 모은 공중(run_3). Hildebrand 1959.
# 19라운드: 편 공중은 PUMA 로고(위로 솟는 대각선 몸·위로 휜 꼬리)와 다르게 — 몸 수평, 머리는 등선 높이로 낮게,
# 다리는 앞뒤 아래쪽으로(수평 아님), 꼬리는 낮게 늘어졌다가 끝만 갈고리처럼 든다.
CHEETAH = {
    "run_1": dict(flex=-8, tilt=3, lift=1.0, tail=22, tail_up=1.2, head=16, neck=4,          # 편 공중
                  fn=[50, 36, 62], ff=[40, 26, 52], hn=[-48, -60, -72], hf=[-38, -50, -64]),
    "run_2": dict(flex=4, tilt=5, lift=0.0, tail=18, tail_up=1.0, head=20, neck=8,           # 앞발 착지
                  fn=[12, 2, 25], ff=[-22, -35, -10], hn=[25, -30, -5], hf=[5, -55, -30]),
    "run_3": dict(flex=24, tilt=2, lift=1.1, tail=4, tail_up=1.4, head=18, neck=10,          # 모은 공중
                  fn=[-45, -62, -40], ff=[-32, -55, -30], hn=[62, 28, 50], hf=[50, 18, 40]),
    "run_4": dict(flex=6, tilt=-4, lift=0.0, tail=16, tail_up=0.9, head=12, neck=10,         # 뒷발 밀기
                  fn=[70, 42, 62], ff=[54, 26, 46], hn=[-22, -38, -20], hf=[8, -10, 8]),
    "rest_1": dict(flex=2, tilt=0, lift=0.0, tail=60, tail_up=1.2, head=10, neck=30,
                   fn=[4, 2, 12], ff=[-4, -4, 8], hn=[-22, 10, 10], hf=[-10, 14, 14]),
    "rest_2": dict(flex=2, tilt=0, lift=0.0, tail=52, tail_up=0.4, head=36, neck=10,
                   fn=[4, 2, 12], ff=[-4, -4, 8], hn=[-22, 10, 10], hf=[-10, 14, 14]),
    "still": dict(flex=0, tilt=0, lift=0.0, tail=56, tail_up=1.3, head=12, neck=26,
                  fn=[10, 4, 14], ff=[-6, -4, 8], hn=[-24, 10, 12], hf=[-8, 14, 14]),
}


# ======================================================================= 사슴
def _deer_before(P, c, p):
    H = c["H"]
    # 먼 귀·먼 뿔
    e = H(0.2, -0.2)
    ea = math.radians(p.get("ear", 0))
    P.add(blob([(e[0] - 0.3, e[1] + 0.2), (e[0] - 1.3, e[1] - 0.8 - ea), (e[0] - 0.5, e[1] - 0.6), (e[0] + 0.3, e[1] - 0.2)], 6), "far")
    _deer_antler(P, H(0.85, -0.35), 0.1, "bone", far=True)


def _deer_antler(P, base, lean, fill, far=False):
    """짧고 굵은 뿔 가지 3개: 줄기가 위에서 V로 갈라지고, 아래에 앞으로 뻗는 짧은 가지 하나."""
    k = 0.85 if far else 1.0
    bx, by = base
    f = (bx - 0.35 + lean, by - 1.45 * k)                       # 갈라지는 점
    polys = [ribbon([(bx, by + 0.25), (bx - 0.15 + lean, by - 0.7 * k), f], 0.8 * k, 0.66 * k),
             ribbon([f, (f[0] - 0.55, f[1] - 0.6 * k), (f[0] - 0.85, f[1] - 1.15 * k)], 0.62 * k, 0.48 * k),   # 뒤 가지
             ribbon([f, (f[0] + 0.25, f[1] - 0.65 * k), (f[0] + 0.3, f[1] - 1.2 * k)], 0.62 * k, 0.48 * k),    # 위 가지
             ribbon([(bx - 0.1 + lean * 0.5, by - 0.45 * k), (bx + 0.4, by - 0.85 * k), (bx + 0.75, by - 1.05 * k)], 0.55 * k, 0.44 * k)]  # 앞 가지
    P.add(polys, (190, 176, 150) if far else fill)


def _deer_after(P, c, p):
    H, B, b = c["H"], c["B"], c["b"]
    # 꼬리: 달릴 때 들어 올려 흰 안쪽을 보인다(흰꼬리사슴)
    tu = p.get("tail_up", 0)
    tb = B((-4.4, -2.6))
    tip = (tb[0] - 0.9 + 0.2 * tu, tb[1] + 0.9 - 1.9 * tu)
    tp = blob([(tb[0] + 0.35, tb[1] + 0.3), (tb[0] - 0.2, tb[1] - 0.5), tip, (tb[0] - 0.55, tb[1] + 0.55)], 6)
    P.add(tp, "body")
    # 가까운 뿔(뒤 뿔은 머리 뒤에 같은 색으로 살짝 어긋나게)
    _deer_antler(P, H(0.5, -0.4), -0.15, "bone")
    # 가까운 귀
    e = H(-0.15, -0.1)
    ea = p.get("ear", 0) * 0.05
    ei = P.add(blob([(e[0] + 0.3, e[1] + 0.25), (e[0] - 0.6, e[1] - 0.3), (e[0] - 1.55, e[1] - 0.2 - ea), (e[0] - 0.9, e[1] + 0.45),
                     (e[0] - 0.1, e[1] + 0.6)], 6), "body")
    P.patch(ell(e[0] + 0.1, e[1] + 0.35, 0.45, 0.35), "body", [b, ei])
    # 코
    P.dot(H(3.25, 0.1), 1.15, "line")


DEER_S = dict(
    C=(0.0, -1.3), bx=0.3, bL=4.5,
    torso=[(3.7, 0.4), (4.3, -1.2), (3.7, -2.7), (2.0, -3.1), (0.0, -2.8), (-2.2, -2.9), (-3.8, -3.0),
           (-4.6, -2.2), (-4.5, -0.6), (-3.4, 0.4), (-1.4, 0.3), (0.8, 0.55), (2.6, 0.85)],
    neck_top=(3.0, -2.9), neck_bot=(4.3, -1.0), neck_in=(2.6, -1.0), nl=2.9, crest=0.2, neck=60, head=40,
    poll_dx=0.2,
    head_pts=[(-0.3, -0.45), (0.8, -0.75), (1.8, -0.45), (3.2, -0.05), (3.55, 0.3), (3.25, 0.7),
              (2.2, 0.8), (1.3, 1.25), (0.2, 1.45), (-0.5, 0.75)],
    throat=(0.25, 1.35), neck_join=[(-0.15, -0.25), (0.4, 1.0)],
    eye=(1.4, 0.3), head_scale=1.15,
    fore_root=(2.9, -0.2), fore_root_far=(2.4, -0.3), hind_root=(-3.0, -0.8), hind_root_far=(-3.5, -0.9),
    fore=[(2.8, 0.6, 0.36), (2.6, 0.3, 0.26), (0.55, 0.26, 0.28)],
    hind=[(3.1, 0.85, 0.38), (2.8, 0.3, 0.26), (0.55, 0.26, 0.28)],
    hoof=(0.27, 0.32, "acc"),
    fore_patch=(0.8, 0.95, -0.45), hind_patch=(1.15, 1.2, -0.6),
    before_body=_deer_before, after_body=_deer_after,
)

# 19라운드: 도약 장(run_1)을 존디어 로고(앞다리 접고 뒷다리 뻗은 대각선 도약)와 다르게 —
# 앞다리는 접지 않고 앞·아래로 뻗어 착지를 준비, 뒷다리는 뒤로 반쯤 굽힘, 몸 수평, 목은 앞으로 낮게.
DEER = {
    "run_1": dict(flex=-6, tilt=2, lift=1.6, neck=40, head=30, tail_up=1.0, ear=10,  # 편 공중(앞다리 뻗음)
                  fn=[42, 30, 40], ff=[30, 18, 28], hn=[-50, -28, -48], hf=[-40, -18, -38]),
    "run_2": dict(flex=6, tilt=8, lift=0.0, neck=46, head=46, tail_up=0.8, ear=0,     # 앞발 착지
                  fn=[10, 2, 16], ff=[-14, -28, -10], hn=[16, -40, -20], hf=[-6, -52, -30]),
    "run_3": dict(flex=16, tilt=0, lift=1.0, neck=54, head=44, tail_up=1.0, ear=-6,   # 모은 공중
                  fn=[-34, -76, -44], ff=[-24, -64, -34], hn=[54, 16, 36], hf=[42, 6, 26]),
    "run_4": dict(flex=-3, tilt=-8, lift=0.0, neck=50, head=36, tail_up=0.9, ear=6,   # 뒷발 밀기
                  fn=[64, 30, 50], ff=[48, 16, 36], hn=[-28, -34, -24], hf=[-2, -12, 0]),
    "rest_1": dict(flex=0, tilt=0, lift=0.0, neck=66, head=44, tail_up=0.0, ear=0,
                   fn=[2, 0, 8], ff=[-6, -6, 4], hn=[-22, 10, 8], hf=[-8, 12, 12]),
    "rest_2": dict(flex=0, tilt=2, lift=0.0, neck=30, head=74, tail_up=0.5, ear=14,
                   fn=[2, 0, 8], ff=[-6, -6, 4], hn=[-22, 10, 8], hf=[-8, 12, 12]),
    "still": dict(flex=0, tilt=0, lift=0.0, neck=68, head=40, tail_up=0.1, ear=4,
                  fn=[8, 4, 12], ff=[-6, -4, 6], hn=[-24, 10, 10], hf=[-6, 14, 14]),
}


# ======================================================================= 돼지
def _pig_before(P, c, p):
    H, B = c["H"], c["B"]
    # 먼 귀(위로 선 삼각)
    e = H(0.45, -1.0)
    P.add(blob([(e[0] - 0.6, e[1] + 0.3), (e[0] - 0.2, e[1] - 1.3), (e[0] + 0.6, e[1] + 0.1)], 6), "far")
    # 말린 꼬리
    tb = B((-3.9, -2.3))
    w = p.get("twist", 0.0)
    P.add(ribbon([tb, (tb[0] - 0.8, tb[1] - 0.5 - w * 0.2), (tb[0] - 1.25, tb[1] - 1.2 + w * 0.2),
                  (tb[0] - 0.75, tb[1] - 1.55), (tb[0] - 0.55, tb[1] - 1.05)], 0.62, 0.5), "body")


def _pig_after(P, c, p):
    H, b = c["H"], c["b"]
    ha = math.degrees(math.atan2(c["u"][1], c["u"][0]))
    # 코: 머리 앞으로 튀어나온 짧은 원통(실루엣 신호) + 끝판(몸×0.84)
    ci = P.add(cap(H(3.0, 0.5), H(3.95, 0.5), 0.78, 0.78), "body")
    P.patch(ell(*H(3.0, 0.5), 0.55, 0.62, ha), "body", [b, ci])
    s = H(4.05, 0.5)
    P.add(ell(s[0], s[1], 0.38, 0.86, ha), "acc2")
    P.dot(H(4.1, 0.2), 0.95, "line")
    P.dot(H(4.1, 0.8), 0.95, "line")
    # 가까운 귀: 앞으로 접혀 내려온 귀
    e = H(0.75, -1.0)
    fl = p.get("ear", 0.0)
    ei = P.add(blob([(e[0] - 0.75, e[1] + 0.3), (e[0] - 0.2, e[1] - 1.05 - 0.25 * fl), (e[0] + 1.0, e[1] - 0.2 + 0.4 * fl),
                     (e[0] + 0.45, e[1] + 0.35)], 6), "body")
    P.patch(ell(e[0] - 0.15, e[1] + 0.4, 0.5, 0.3), "body", [b, ei])
    P.line([H(2.45, 1.35), H(2.85, 1.5), H(3.15, 1.35)], 1.0)


PIG_S = dict(
    C=(0.0, -2.0), bx=0.0, bL=4.0,
    torso=[(3.2, 0.2), (3.8, -1.9), (2.8, -3.9), (0.4, -4.5), (-2.2, -4.3), (-3.9, -3.4),
           (-4.4, -1.8), (-3.6, -0.1), (-1.8, 0.4), (0.8, 0.5)],
    neck_top=(2.2, -4.0), neck_bot=(3.6, -1.0), neck_in=(2.0, -1.0), nl=0.0, neck=0, head=22, poll_dx=0.0,
    head_pts=[(-0.7, -0.4), (0.6, -1.1), (2.1, -0.95), (3.4, -0.35), (3.75, 0.45), (3.4, 1.35),
              (2.4, 1.85), (1.1, 2.3), (-0.2, 2.25), (-0.9, 1.1)],
    throat=(0.0, 2.0), neck_join=[(0, 0), (0, 1)],
    eye=(1.85, 0.25), head_scale=1.25,
    fore_root=(2.0, -0.4), fore_root_far=(1.5, -0.5), hind_root=(-2.6, -0.6), hind_root_far=(-3.1, -0.7),
    fore=[(1.9, 0.7, 0.5), (1.45, 0.46, 0.34)],
    hind=[(2.1, 0.88, 0.52), (1.45, 0.46, 0.34)],
    hoof=(0.3, 0.36, "acc"),
    fore_patch=(0.85, 0.85, -0.5), hind_patch=(1.1, 1.0, -0.6),
    before_body=_pig_before, after_body=_pig_after,
)

# 바운드: 앞뒤 쌍이 함께. 19라운드는 몸 위아래(lift)·기울기·척추 굽힘·다리 각도를 모두 키워 인접 차이 40% 이상을 노린다.
PIG = {
    "run_1": dict(flex=-12, tilt=-6, lift=3.0, sx=1.14, sy=0.86, head=10, ear=1.0, twist=1.0,     # 쭉 뻗은 공중(가장 높이)
                  fn=[70, 84], ff=[58, 72], hn=[-70, -84], hf=[-58, -72]),
    "run_2": dict(flex=8, tilt=18, lift=0.0, sx=1.06, sy=0.9, head=34, ear=-0.8, twist=0.0,      # 앞발 착지(몸 눌림, 엉덩이 높음)
                  fn=[16, 4], ff=[-18, -8], hn=[-58, -82], hf=[-74, -92]),
    "run_3": dict(flex=20, tilt=14, lift=2.0, sx=0.86, sy=1.12, head=22, ear=-1.0, twist=-1.0,     # 모은 공중(다리 배 밑 교차)
                  fn=[-52, -30], ff=[-38, -18], hn=[58, 36], hf=[44, 24]),
    "run_4": dict(flex=0, tilt=-22, lift=0.0, sx=0.98, sy=1.04, head=2, ear=0.8, twist=0.5,       # 뒷발 밀기(앞이 들림)
                  fn=[78, 58], ff=[60, 40], hn=[-20, -14], hf=[4, 6]),
    "rest_1": dict(flex=0, tilt=0, lift=0.0, head=34, ear=-0.6, twist=0.0,
                   fn=[2, 2], ff=[-6, -4], hn=[-6, 4], hf=[4, 8]),
    "rest_2": dict(flex=0, tilt=6, lift=0.0, head=50, ear=-1.0, twist=1.0,
                   fn=[6, 4], ff=[-6, -4], hn=[-6, 4], hf=[4, 8]),
    "still": dict(flex=0, tilt=0, lift=0.0, head=24, ear=0.0, twist=0.3,
                  fn=[8, 4], ff=[-6, -4], hn=[-10, 4], hf=[4, 8]),
}


def cheetah_spec(face=None):
    F = CHEETAH_FACES[face or CHEETAH_FACE]
    S = dict(CHEETAH_S)
    S.update(face=F, head_pts=F["head_pts"], eye=F["eye"], head_scale=F["head_scale"])
    return S


def cheetah(p, face=None):
    return quad(cheetah_spec(face), p)


def deer(p):
    return quad(DEER_S, p)


def pig(p):
    return quad(PIG_S, p)


# ======================================================================= 사람(runner)
# 사용자 예시 1(달리는 사람 플랫 일러스트·실루엣) 원칙: 실제 인체 비율(약 7등신), 팔다리를 크게 벌린 달리기,
# 머리는 원 하나 + 짧은 머리카락 덩어리 하나 + 점 눈 하나, 한 색 몸 + 검정 윤곽선. 성별·인종을 드러내는 요소 없음.
# 단위: 키 ≈ 14. 각도는 '바로 아래 0, 앞 +'(절대각).
def _limb(P, root, segs, fill, end=None):
    polys, j = chain(root, segs)
    if end is not None:
        r, L, a = end
        d = dirv(a)
        polys.append(cap(j[-1], (j[-1][0] + d[0] * L, j[-1][1] + d[1] * L), r * 0.9, r * 0.75, 8))
    return P.add(polys, fill), j


def runner(p):
    P = Pose(p.get("lift", 0.0))
    lean = p.get("lean", 12)
    hip = (p.get("hip_dx", 0.0), -6.3 + p.get("drop", 0.0))
    ua = math.radians(lean)
    u = (math.sin(ua), -math.cos(ua))        # 척추 위 방향
    v = (math.cos(ua), math.sin(ua))         # 몸 앞 방향
    T = lambda a, b: (hip[0] + a * u[0] + b * v[0], hip[1] + a * u[1] + b * v[1])
    torso = blob([T(-0.5, 0.0), T(-0.1, 1.12), T(1.6, 1.1), T(2.9, 1.4), T(3.95, 1.15), T(4.4, 0.1),
                  T(4.1, -1.2), T(2.4, -1.1), T(0.5, -1.35)], 8)
    sh = T(3.7, -0.05)                       # 어깨
    neck = cap(T(4.1, 0.1), T(4.8, 0.3), 0.5, 0.47)
    ha = math.radians(lean + p.get("head", 0))
    hu = (math.sin(ha), -math.cos(ha))
    hv = (math.cos(ha), math.sin(ha))
    hs = 1.18
    hc0 = T(5.65, 0.32)
    Hd = lambda a, b: (hc0[0] + hs * (a * hu[0] + b * hv[0]), hc0[1] + hs * (a * hu[1] + b * hv[1]))
    head = blob([Hd(math.sin(t) * 1.12 + 0.0, math.cos(t) * 1.0 + (0.12 if math.cos(t) > 0 else 0.0))
                 for t in [i * 2 * math.pi / 14 for i in range(14)]], 6)
    # 팔다리 길이(단위): 허벅지 3.6, 정강이 3.4, 발 1.15 / 위팔 2.45, 아래팔 2.25
    leg = lambda pre: [(3.25, p[pre + "t"], 0.9, 0.64), (3.05, p[pre + "s"], 0.62, 0.46)]
    arm = lambda pre: [(2.2, p[pre + "u"], 0.53, 0.46), (2.05, p[pre + "f"], 0.45, 0.4)]
    foot = lambda pre: (0.48, 1.1, p.get(pre + "ft", p[pre + "s"] + 90))
    hand = lambda pre: (0.5, 0.3, p[pre + "f"])
    # 그리기 순서: 먼 팔 → 먼 다리 → 몸(몸통·목·머리) → 머리카락 → 가까운 다리 → 가까운 팔
    _limb(P, (sh[0] - 0.25, sh[1]), arm("fa"), "far", hand("fa"))
    _limb(P, (hip[0] - 0.15, hip[1]), leg("fl"), "far", foot("fl"))
    # 가까운 팔은 몸통과 한 덩어리(안쪽 선 없음): 36px 에서 몸통이 줄무늬로 쪼개지지 않게
    apolys, _ = chain(sh, arm("na"))
    r, L, a = hand("na")
    d = dirv(a)
    apolys.append(cap(_[-1], (_[-1][0] + d[0] * L, _[-1][1] + d[1] * L), r * 0.9, r * 0.75, 8))
    b = P.add([torso, neck, head] + apolys, "body")
    # 머리카락: 머리 위·뒤를 덮는 짧은 덩어리 하나
    hair = blob([Hd(-0.4, -1.1), Hd(0.45, -1.25), Hd(1.1, -0.75), Hd(1.28, 0.0), Hd(1.1, 0.6), Hd(0.85, 0.72),
                 Hd(0.78, 0.2), Hd(0.5, -0.3), Hd(0.0, -0.6), Hd(-0.35, -0.72)], 6)
    P.add(hair, "acc")
    li, _ = _limb(P, hip, leg("nl"), "body", foot("nl"))
    P.patch(ell(hip[0], hip[1] - 0.3, 0.75, 0.75), "body", [b, li])
    P.dot(Hd(0.05, 0.62), 1.5, "eye", snap=True)
    P.anchors["head"] = hc0
    P.anchors["eye"] = Hd(0.05, 0.62)
    return P


# 달리기 한 주기(두 걸음)를 4등분. 근거: Novacheck 1998 — 달리기 주기 = 지지기(접지·중간 지지·추진/발끝 떼기)
# + 유각기(공중 두 번 포함). 4장으로 접지·공중을 다리를 바꿔 두 번씩: 1 가까운 발 접지(중간 지지로 몸 가장 낮음),
# 2 공중(가까운 발 추진 직후, 다리 최대 벌림), 3 먼 발 접지, 4 공중. 팔은 다리와 반대로(가까운 다리 앞 ↔ 가까운 팔 뒤).
RUNNER = {
    "run_1": dict(lean=10, drop=0.7, head=2,                                      # 가까운 발 접지·중간 지지
                  nlt=18, nls=4, nlft=94, flt=-22, fls=-100, flft=-12,
                  nau=-64, naf=22, fau=50, faf=140),
    "run_2": dict(lean=16, lift=2.0, head=-12,                                       # 공중: 가까운 발 추진 직후
                  nlt=-34, nls=-62, nlft=20, flt=62, fls=0, flft=96,
                  nau=58, naf=150, fau=-68, faf=18),
    "run_3": dict(lean=10, drop=0.7, head=2,                                      # 먼 발 접지·중간 지지
                  flt=18, fls=4, flft=94, nlt=-22, nls=-100, nlft=-12,
                  fau=-64, faf=22, nau=50, naf=140),
    "run_4": dict(lean=16, lift=2.0, head=-12,                                       # 공중: 먼 발 추진 직후
                  flt=-34, fls=-62, flft=20, nlt=62, nls=0, nlft=96,
                  fau=58, faf=150, nau=-68, naf=18),
    # 쉼: 무릎 짚고 숨 고르기(내쉼 ↔ 들이쉼, 상체와 고개가 오르내림)
    "rest_1": dict(lean=62, drop=1.35, head=-30, hip_dx=-0.6,
                   nlt=30, nls=-8, nlft=92, flt=18, fls=-10, flft=88,
                   nau=30, naf=12, fau=24, faf=8),
    "rest_2": dict(lean=50, drop=1.2, head=-46, hip_dx=-0.6,
                   nlt=30, nls=-8, nlft=92, flt=18, fls=-10, flft=88,
                   nau=22, naf=8, fau=16, faf=4),
    # 정지: 똑바로 서서 팔 내림, 한쪽 무릎 살짝 풂
    "still": dict(lean=2, head=0,
                  nlt=6, nls=-2, nlft=90, flt=-4, fls=-2, flft=88,
                  nau=-6, naf=10, fau=4, faf=14),
}


# ======================================================================= 사람 남녀(runner_m, runner_f) — 19라운드
# 사용자 예시 1 위쪽(달리는 사람들 플랫 일러스트 12명) 원칙: 따뜻한 피부 한 가지, 짙은 머리카락,
# 상의·하의는 서로 대비되는 채도 있는 색, 신발은 작은 포인트 색. 성별은 머리 모양(남 짧은 머리, 여 묶은 머리)과
# 옷(남 반팔 티셔츠+무릎 위 반바지, 여 민소매+짧은 반바지)으로만 구분한다. 몸 모양은 남녀 같음.
# 팔레트 키: skin, hair, top, bottom, shoe 와 각각 *_far(먼 팔다리, 같은 색의 어두운 톤).
def person(p, sex="m"):
    P = Pose(p.get("lift", 0.0))
    lean = p.get("lean", 12)
    hip = (p.get("hip_dx", 0.0), -6.3 + p.get("drop", 0.0))
    ua = math.radians(lean)
    u = (math.sin(ua), -math.cos(ua))
    v = (math.cos(ua), math.sin(ua))
    T = lambda a, b: (hip[0] + a * u[0] + b * v[0], hip[1] + a * u[1] + b * v[1])
    torso = blob([T(-0.5, 0.0), T(-0.1, 1.12), T(1.6, 1.1), T(2.9, 1.4), T(3.95, 1.15), T(4.4, 0.1),
                  T(4.1, -1.2), T(2.4, -1.1), T(0.5, -1.35)], 8)
    sh = T(3.7, -0.05)
    neck = cap(T(4.0, 0.15), T(4.8, 0.3), 0.48, 0.46)
    ha = math.radians(lean + p.get("head", 0))
    hu = (math.sin(ha), -math.cos(ha))
    hv = (math.cos(ha), math.sin(ha))
    hs = 1.18
    hc0 = T(5.65, 0.32)
    Hd = lambda a, b: (hc0[0] + hs * (a * hu[0] + b * hv[0]), hc0[1] + hs * (a * hu[1] + b * hv[1]))
    head = blob([Hd(math.sin(t) * 1.12, math.cos(t) * 1.0 + (0.12 if math.cos(t) > 0 else 0.0))
                 for t in [i * 2 * math.pi / 14 for i in range(14)]], 6)
    TL, SL, UL, FL = 3.25, 3.05, 2.2, 2.05
    short_k = 0.62 if sex == "m" else 0.42            # 반바지가 허벅지를 덮는 비율
    sleeve_k = 0.5 if sex == "m" else 0.0              # 소매가 위팔을 덮는 비율(여: 민소매)

    def leg(pre, root, far):
        t, s = p[pre + "t"], p[pre + "s"]
        sfx = "_far" if far else ""
        polys, j = chain(root, [(TL, t, 0.9, 0.64), (SL, s, 0.62, 0.46)])
        P.add(polys, "skin" + sfx)
        fa = p.get(pre + "ft", s + 90)
        d = dirv(fa)
        P.add(cap((j[2][0] - d[0] * 0.15, j[2][1] - d[1] * 0.15), (j[2][0] + d[0] * 1.15, j[2][1] + d[1] * 1.15), 0.52, 0.42, 8), "shoe" + sfx)
        dt = dirv(t)
        k = (j[0][0] + dt[0] * TL * short_k, j[0][1] + dt[1] * TL * short_k)
        return cap(j[0], k, 1.0, 0.82), j

    def arm(pre, root, far, merge=None):
        sfx = "_far" if far else ""
        polys, j = chain(root, [(UL, p[pre + "u"], 0.53, 0.46), (FL, p[pre + "f"], 0.45, 0.4)])
        d = dirv(p[pre + "f"])
        polys.append(cap(j[2], (j[2][0] + d[0] * 0.3, j[2][1] + d[1] * 0.3), 0.5 * 0.9, 0.5 * 0.75, 8))
        P.add(polys, "skin" + sfx)
        if sleeve_k > 0:
            du = dirv(p[pre + "u"])
            P.add(cap(j[0], (j[0][0] + du[0] * UL * sleeve_k, j[0][1] + du[1] * UL * sleeve_k), 0.66, 0.6), "top" + sfx)

    # 먼 팔 → 먼 다리(반바지 조각 포함) → 포니테일 → 목·머리 → 몸통 → 반바지(엉덩이+가까운 허벅지) → 가까운 다리 → 머리카락 → 가까운 팔
    arm("fa", (sh[0] - 0.25, sh[1]), True)
    fshort, _ = leg("fl", (hip[0] - 0.15, hip[1]), True)
    P.add(fshort, "bottom_far")
    if sex == "f":
        sw = p.get("pony", 0.0)                       # 포니테일 흔들림(+ 위로)
        base = Hd(0.55, -1.0)
        tip = Hd(0.2 + 0.9 * sw, -2.6 + 0.2 * abs(sw))
        mid = Hd(0.55 + 0.5 * sw, -1.85)
        P.add(ribbon([base, mid, tip], 0.95, 0.45), "hair")
    P.add([neck, head], "skin")
    ti = P.add(torso, "top")
    # 가까운 다리: 피부·신발 먼저, 그 위에 반바지(엉덩이 + 가까운 허벅지 윗부분) 한 덩어리
    nshort, _ = leg("nl", hip, False)
    hips = blob([T(-0.55, 0.0), T(-0.2, 1.15), T(1.0, 1.15), T(1.15, 0.0), T(1.0, -1.3), T(0.3, -1.4)], 8)
    P.add([hips, nshort], "bottom")
    # 머리카락
    if sex == "m":
        hair = blob([Hd(-0.4, -1.1), Hd(0.45, -1.25), Hd(1.1, -0.75), Hd(1.3, 0.0), Hd(1.12, 0.62), Hd(0.85, 0.75),
                     Hd(0.8, 0.2), Hd(0.5, -0.3), Hd(0.0, -0.6), Hd(-0.35, -0.72)], 6)
    else:
        hair = blob([Hd(-0.15, -1.15), Hd(0.55, -1.25), Hd(1.12, -0.75), Hd(1.3, 0.0), Hd(1.12, 0.6), Hd(0.88, 0.72),
                     Hd(0.82, 0.15), Hd(0.55, -0.35), Hd(0.15, -0.75), Hd(-0.05, -0.95)], 6)
    P.add(hair, "hair")
    if sex == "f":   # 묶은 자리(작은 매듭)
        P.add(ell(*Hd(0.6, -1.12), 0.32, 0.32), "hair")
    arm("na", sh, False)
    P.dot(Hd(0.05, 0.62), 1.5, "eye", snap=True)
    P.anchors["head"] = hc0
    P.anchors["eye"] = Hd(0.05, 0.62)
    return P


def _person_table():
    t = copy.deepcopy(RUNNER)
    # 포니테일: 공중(몸이 올라감)에서는 아래로 처지고, 접지(몸이 내려감)에서는 위로 튐 — 겹침 동작(overlap)
    for k, sw in (("run_1", 0.55), ("run_2", -0.45), ("run_3", 0.55), ("run_4", -0.45),
                  ("rest_1", -0.9), ("rest_2", -0.7), ("still", -1.0)):
        t[k]["pony"] = sw
    # 칸에서 조금 크게: 공중 높이 2.0 → 1.7, 정지는 무릎을 살짝 굽힌 준비 자세(가장 큰 키를 줄임)
    for k in ("run_2", "run_4"):
        t[k]["lift"] = 1.7
    t["still"].update(lean=6, nlt=10, nls=-6, flt=2, fls=-8, head=-4)
    return t


import copy
PERSON = _person_table()


def runner_m(p):
    return person(p, "m")


def runner_f(p):
    return person(p, "f")


FUNCS = {"horse": horse, "cheetah": cheetah, "deer": deer, "pig": pig, "runner": runner, "runner_m": runner_m, "runner_f": runner_f}
TABLES = {"horse": HORSE, "cheetah": CHEETAH, "deer": DEER, "pig": PIG, "runner": RUNNER, "runner_m": PERSON, "runner_f": PERSON}
