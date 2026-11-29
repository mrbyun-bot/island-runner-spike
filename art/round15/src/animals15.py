#!/usr/bin/env python3
"""15라운드 동물 4종(말·치타·돼지·사슴)의 뼈대와 7장 자세.

모든 동물은 오른쪽(+x)을 향한다. 단위는 설계 단위(몸통 길이 ≈ 9~11).
다리 각도는 '바로 아래 0, 앞 +'(절대각). tilt 는 +면 코가 내려감.
flex 는 척추 굽힘(+면 등이 둥글게 말리며 엉덩이가 내려감, -면 쭉 펴짐).
"""
import math
from core15 import (Pose, ell, cap, blob, curve, ribbon, rot, tr, dirv, chain)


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
    B = lambda q: _pt(bend([q], fx, S.get("bx", 0.0), S.get("bL", 5.0), C[1])[0], C, t)
    torso = [_pt(q, C, t) for q in bend(blob(S["torso"]), fx, S.get("bx", 0.0), S.get("bL", 5.0), C[1])]

    # 목과 머리
    nb_top, nb_bot = B(S["neck_top"]), B(S["neck_bot"])
    na = math.radians(p.get("neck", S.get("neck", 50)) - t)
    nl = S["nl"]
    poll = (nb_top[0] + nl * math.cos(na) + S.get("poll_dx", 0.3), nb_top[1] - nl * math.sin(na))
    ha = p.get("head", S.get("head", 50))
    u = (math.cos(math.radians(ha)), math.sin(math.radians(ha)))
    v = (-u[1], u[0])
    H = lambda a, b: (poll[0] + a * u[0] + b * v[0], poll[1] + a * u[1] + b * v[1])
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
    ctx = dict(B=B, H=H, poll=poll, nb_top=nb_top, crest=crest, na=na, u=u, v=v, t=t)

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
    P.dot(H(*S["eye"]), S.get("eye_r", 1.5))
    return P


# ======================================================================= 말
def _horse_before(P, c, p):
    B = c["B"]
    ta = p.get("tail", 30)
    tb = B((-4.7, -2.7))
    d = (-math.cos(math.radians(ta)), math.sin(math.radians(ta)))
    w = p.get("twob", 0.4)
    P.add(ribbon([tb, (tb[0] + 1.5 * d[0], tb[1] + 1.5 * d[1] - 0.5),
                  (tb[0] + 3.0 * d[0] + w * 0.4, tb[1] + 3.0 * d[1] - w),
                  (tb[0] + 4.6 * d[0] - 0.2, tb[1] + 4.6 * d[1] + w * 0.5)], 1.55, 0.4), "acc")


def _horse_after(P, c, p):
    H, poll, top, b = c["H"], c["poll"], c["nb_top"], c["b"]
    mw = p.get("mane", 0.0)
    # 갈기: 목덜미에서 뒤로 날리는 세 갈래(목 위 가장자리에 뿌리)
    for s, L in [(0.15, 1.5), (0.5, 1.9), (0.82, 1.4)]:
        a = (poll[0] + (top[0] - poll[0]) * s, poll[1] + (top[1] - poll[1]) * s)
        a = (a[0] - 0.45 * math.sin(c["na"]) * 0.2, a[1] - 0.15)
        P.add(ribbon([(a[0] + 0.35, a[1] + 0.45), (a[0] - 0.4, a[1] - 0.25 - 0.15 * mw),
                      (a[0] - L, a[1] - 0.05 + 0.45 * mw)], 0.8, 0.2), "acc")
    # 앞머리(이마 갈기) 한 가닥
    f = H(0.3, -0.35)
    P.add(ribbon([(f[0] - 0.2, f[1] + 0.2), (f[0] + 0.4, f[1] - 0.2), (f[0] + 1.1, f[1] + 0.25)], 0.8, 0.25), "acc")
    # 귀
    e0 = H(0.2, -0.35)
    ear = [(e0[0] - 0.45, e0[1] + 0.3), (e0[0] - 0.3, e0[1] - 1.55), (e0[0] + 0.45, e0[1] + 0.1)]
    ei = P.add(blob(ear, 6), "body")
    P.patch(ell(e0[0], e0[1] + 0.4, 0.55, 0.4), "body", [b, ei])
    # 입·콧구멍
    P.line([H(3.85, 0.8), H(3.4, 0.86), H(3.0, 0.72)], 0.85)
    P.dot(H(4.3, 0.2), 0.6)


HORSE_S = dict(
    C=(0.0, -1.2),
    torso=[(4.4, 0.5), (4.9, -1.3), (4.2, -2.9), (2.6, -3.5), (0.4, -3.0), (-2.2, -3.0), (-3.9, -3.3),
           (-5.0, -2.5), (-5.0, -0.6), (-3.8, 0.7), (-1.6, 0.6), (0.9, 0.9), (3.1, 1.1)],
    neck_top=(2.5, -3.35), neck_bot=(4.8, -1.2), neck_in=(3.0, -1.2), nl=4.9, crest=0.55,
    head_pts=[(-0.2, -0.3), (1.0, -0.6), (2.8, -0.55), (4.3, -0.3), (4.8, 0.35), (4.5, 1.05),
              (3.6, 1.15), (2.7, 1.05), (1.7, 1.95), (0.6, 2.15), (-0.35, 1.25)],
    throat=(0.2, 1.8), neck_join=[(-0.1, -0.2), (0.5, 1.3)],
    eye=(1.45, 0.32), eye_r=1.45,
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
    "rest_1": dict(tilt=0, neck=58, head=62, tail=64, twob=0.2, mane=-0.4,
                   fn=[2, 0, 8], ff=[-6, -6, 2], hn=[-26, 8, 6], hf=[-14, 10, 12]),
    "rest_2": dict(tilt=1, neck=34, head=80, tail=50, twob=-0.6, mane=-0.7,
                   fn=[2, 0, 8], ff=[-6, -6, 2], hn=[-26, 8, 6], hf=[-14, 10, 12]),
    "still": dict(tilt=0, neck=60, head=58, tail=60, twob=0.3, mane=-0.2,
                  fn=[6, 2, 12], ff=[-4, -4, 6], hn=[-24, 8, 10], hf=[-8, 12, 14]),
}


def horse(p):
    return quad(HORSE_S, p)





def build(name, table=None):
    table = table or TABLES[name]
    return {k: FUNCS[name](v) for k, v in table.items()}


# ======================================================================= 치타
def _cheetah_before(P, c, p):
    B = c["B"]
    tb = B((-4.8, -2.5))
    up = p.get("tail_up", 0.6)           # 꼬리 끝이 위로 휘는 정도
    ta = math.radians(p.get("tail", 10))
    d = (-math.cos(ta), math.sin(ta))
    pts = [tb]
    for i, L in enumerate([1.6, 3.2, 4.8, 6.2]):
        pts.append((tb[0] + L * d[0], tb[1] + L * d[1] - up * (i * i) * 0.22))
    P.add(ribbon(pts, 0.95, 0.6), "body")
    # 꼬리 끝(어두운 털)
    q = pts[-2:]
    m = ((q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2)
    P.add(ribbon([m, q[1], (q[1][0] + (q[1][0] - m[0]) * 0.25, q[1][1] + (q[1][1] - m[1]) * 0.25)], 0.68, 0.55), "acc")
    # 먼 귀
    e = c["H"](0.25, -0.35)
    P.add(blob([(e[0] - 0.75, e[1] + 0.3), (e[0] - 0.55, e[1] - 0.6), (e[0] + 0.05, e[1] - 0.55), (e[0] + 0.1, e[1] + 0.3)], 6), "far")


def _cheetah_after(P, c, p):
    B, H, b = c["B"], c["H"], c["b"]
    # 가까운 귀(낮고 둥근 귀)
    e = H(-0.05, -0.25)
    ei = P.add(blob([(e[0] - 0.55, e[1] + 0.35), (e[0] - 0.5, e[1] - 0.6), (e[0] + 0.15, e[1] - 0.7), (e[0] + 0.45, e[1] + 0.25)], 6), "body")
    P.patch(ell(e[0], e[1] + 0.35, 0.5, 0.35), "body", [b, ei])
    # 얼룩: 등 쪽에 성글게
    for x, y in [(3.2, -2.3), (1.6, -2.5), (0.1, -2.2), (-1.4, -2.5), (-2.9, -2.2), (-4.0, -1.6),
                 (2.4, -1.4), (-0.8, -1.5), (-2.4, -1.2)]:
        P.dot(B((x, y)), 1.15, "acc")
    # 눈물 줄(눈 앞에서 입꼬리로)
    P.line([H(1.35, 0.42), H(1.65, 0.85), H(2.0, 1.15)], 1.0)
    P.dot(H(2.35, 0.2), 0.7)


CHEETAH_S = dict(
    C=(0.0, -1.5), bx=0.5, bL=5.0,
    torso=[(4.2, -0.1), (4.9, -1.5), (4.3, -2.9), (2.5, -3.25), (0.0, -2.95), (-2.5, -3.05), (-4.3, -3.05),
           (-5.2, -2.2), (-5.0, -0.8), (-3.9, -0.2), (-2.5, -0.9), (0.0, -0.55), (2.4, 0.25)],
    neck_top=(3.9, -3.0), neck_bot=(4.9, -1.2), neck_in=(3.6, -1.4), nl=1.9, crest=0.25, neck=18, head=14,
    head_pts=[(-0.25, -0.35), (0.9, -0.6), (1.9, -0.45), (2.6, 0.0), (2.65, 0.55), (2.15, 1.05),
              (1.2, 1.25), (0.3, 1.3), (-0.35, 0.75)],
    throat=(0.2, 1.25), neck_join=[(-0.2, -0.3), (0.0, 1.0)],
    eye=(1.3, 0.22), eye_r=1.45,
    fore_root=(3.0, -0.7), fore_root_far=(2.5, -0.8), hind_root=(-3.7, -1.3), hind_root_far=(-4.2, -1.4),
    fore=[(2.6, 0.62, 0.38), (2.5, 0.34, 0.3), (0.85, 0.3, 0.4)],
    hind=[(3.0, 0.85, 0.4), (2.5, 0.34, 0.3), (0.95, 0.3, 0.4)],
    fore_patch=(0.85, 1.0, -0.5), hind_patch=(1.15, 1.2, -0.6),
    before_body=_cheetah_before, after_body=_cheetah_after,
)

# 회전 질주(rotary gallop): 한 주기에 공중 두 번 — 쭉 편 공중(run_1), 모은 공중(run_3). Hildebrand 1959.
CHEETAH = {
    "run_1": dict(flex=-10, tilt=0, lift=1.3, tail=6, tail_up=0.4, head=10,          # 편 공중
                  fn=[66, 58, 74], ff=[54, 44, 62], hn=[-64, -72, -84], hf=[-52, -62, -76]),
    "run_2": dict(flex=4, tilt=4, lift=0.0, tail=12, tail_up=0.9, head=18,           # 앞발 착지
                  fn=[12, 2, 25], ff=[-22, -35, -10], hn=[25, -30, -5], hf=[5, -55, -30]),
    "run_3": dict(flex=22, tilt=2, lift=1.0, tail=-4, tail_up=1.0, head=16,          # 모은 공중
                  fn=[-45, -62, -40], ff=[-32, -55, -30], hn=[62, 28, 50], hf=[50, 18, 40]),
    "run_4": dict(flex=6, tilt=-5, lift=0.0, tail=14, tail_up=0.7, head=10,          # 뒷발 밀기
                  fn=[72, 42, 62], ff=[56, 26, 46], hn=[-22, -38, -20], hf=[8, -10, 8]),
    "rest_1": dict(flex=2, tilt=0, lift=0.0, tail=42, tail_up=0.9, head=10, neck=28,
                   fn=[4, 2, 12], ff=[-4, -4, 8], hn=[-22, 10, 10], hf=[-10, 14, 14]),
    "rest_2": dict(flex=2, tilt=0, lift=0.0, tail=46, tail_up=0.3, head=34, neck=12,
                   fn=[4, 2, 12], ff=[-4, -4, 8], hn=[-22, 10, 10], hf=[-10, 14, 14]),
    "still": dict(flex=0, tilt=0, lift=0.0, tail=40, tail_up=1.1, head=12, neck=24,
                  fn=[6, 2, 14], ff=[-6, -4, 8], hn=[-24, 10, 12], hf=[-8, 14, 14]),
}


# ======================================================================= 사슴
def _deer_before(P, c, p):
    H = c["H"]
    # 먼 귀·먼 뿔
    e = H(0.2, -0.2)
    ea = math.radians(p.get("ear", 0))
    P.add(blob([(e[0] - 0.3, e[1] + 0.2), (e[0] - 1.4, e[1] - 1.2 - ea), (e[0] - 0.5, e[1] - 0.7), (e[0] + 0.3, e[1] - 0.2)], 6), "far")
    _deer_antler(P, H(0.75, -0.3), 0.15, "bone", far=True)


def _deer_antler(P, base, lean, fill, far=False):
    """뒤로 휘는 줄기 하나에 앞가지 둘. far 면 조금 작고 어둡게."""
    k = 0.85 if far else 1.0
    bx, by = base
    L = [(bx, by + 0.2), (bx - 0.35 + lean, by - 1.3 * k), (bx - 1.0 + lean, by - 2.4 * k), (bx - 1.2 + lean, by - 3.1 * k)]
    polys = [ribbon(L, 0.62 * k, 0.42 * k)]
    for i, (dx, dy) in [(1, (0.75, -0.75)), (2, (0.7, -0.85))]:
        m = L[i]
        polys.append(ribbon([(m[0] - 0.1, m[1] + 0.2), (m[0] + dx * 0.6 * k, m[1] + dy * 0.6 * k), (m[0] + dx * k, m[1] + dy * k * 1.3)], 0.5 * k, 0.38 * k))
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
    _deer_antler(P, H(0.55, -0.35), -0.25, "bone")
    # 가까운 귀
    e = H(0.05, -0.15)
    ea = p.get("ear", 0) * 0.05
    ei = P.add(blob([(e[0] + 0.35, e[1] + 0.2), (e[0] - 0.7, e[1] - 0.55), (e[0] - 1.9, e[1] - 0.75 - ea), (e[0] - 1.0, e[1] + 0.25),
                     (e[0] - 0.1, e[1] + 0.55)], 6), "body")
    P.patch(ell(e[0] + 0.1, e[1] + 0.35, 0.45, 0.35), "body", [b, ei])
    # 코
    P.dot(H(3.25, 0.1), 1.15, "line")


DEER_S = dict(
    C=(0.0, -1.3), bx=0.3, bL=4.5,
    torso=[(3.7, 0.4), (4.3, -1.2), (3.7, -2.7), (2.0, -3.1), (0.0, -2.8), (-2.2, -2.9), (-3.8, -3.0),
           (-4.6, -2.2), (-4.5, -0.6), (-3.4, 0.4), (-1.4, 0.3), (0.8, 0.55), (2.6, 0.85)],
    neck_top=(3.0, -2.9), neck_bot=(4.3, -1.0), neck_in=(2.6, -1.0), nl=3.9, crest=0.2, neck=66, head=40,
    poll_dx=0.2,
    head_pts=[(-0.3, -0.45), (0.8, -0.75), (1.8, -0.45), (3.2, -0.05), (3.55, 0.3), (3.25, 0.7),
              (2.2, 0.8), (1.3, 1.25), (0.2, 1.45), (-0.5, 0.75)],
    throat=(0.25, 1.35), neck_join=[(-0.15, -0.25), (0.4, 1.0)],
    eye=(1.2, 0.25), eye_r=1.5,
    fore_root=(2.9, -0.2), fore_root_far=(2.4, -0.3), hind_root=(-3.0, -0.8), hind_root_far=(-3.5, -0.9),
    fore=[(2.8, 0.6, 0.36), (2.6, 0.3, 0.26), (0.55, 0.26, 0.28)],
    hind=[(3.1, 0.85, 0.38), (2.8, 0.3, 0.26), (0.55, 0.26, 0.28)],
    hoof=(0.27, 0.32, "acc"),
    fore_patch=(0.8, 0.95, -0.45), hind_patch=(1.15, 1.2, -0.6),
    before_body=_deer_before, after_body=_deer_after,
)

DEER = {
    "run_1": dict(flex=-8, tilt=-6, lift=1.8, neck=54, head=32, tail_up=1.0, ear=10,  # 도약(앞다리 접고 뒷다리 뻗음)
                  fn=[72, -40, -10], ff=[60, -50, -20], hn=[-58, -70, -80], hf=[-46, -62, -72]),
    "run_2": dict(flex=6, tilt=6, lift=0.0, neck=58, head=48, tail_up=0.8, ear=0,     # 앞발 착지
                  fn=[14, 4, 18], ff=[-12, -26, -8], hn=[12, -40, -20], hf=[-6, -52, -30]),
    "run_3": dict(flex=14, tilt=2, lift=0.8, neck=62, head=44, tail_up=1.0, ear=-6,   # 모은 공중
                  fn=[-32, -72, -42], ff=[-22, -62, -32], hn=[52, 16, 36], hf=[40, 6, 26]),
    "run_4": dict(flex=-3, tilt=-6, lift=0.0, neck=56, head=36, tail_up=0.9, ear=6,   # 뒷발 밀기
                  fn=[76, 36, 56], ff=[60, 22, 42], hn=[-26, -32, -22], hf=[0, -10, 2]),
    "rest_1": dict(flex=0, tilt=0, lift=0.0, neck=70, head=44, tail_up=0.0, ear=0,
                   fn=[2, 0, 8], ff=[-6, -6, 4], hn=[-22, 10, 8], hf=[-8, 12, 12]),
    "rest_2": dict(flex=0, tilt=2, lift=0.0, neck=50, head=66, tail_up=0.5, ear=14,
                   fn=[2, 0, 8], ff=[-6, -6, 4], hn=[-22, 10, 8], hf=[-8, 12, 12]),
    "still": dict(flex=0, tilt=0, lift=0.0, neck=72, head=42, tail_up=0.1, ear=4,
                  fn=[4, 2, 10], ff=[-6, -4, 6], hn=[-24, 10, 10], hf=[-6, 14, 14]),
}


# ======================================================================= 돼지
def _pig_before(P, c, p):
    H, B = c["H"], c["B"]
    # 먼 귀(위로 선 삼각)
    e = H(0.9, -1.0)
    P.add(blob([(e[0] - 0.6, e[1] + 0.3), (e[0] - 0.2, e[1] - 1.3), (e[0] + 0.6, e[1] + 0.1)], 6), "far")
    # 말린 꼬리
    tb = B((-3.9, -2.3))
    w = p.get("twist", 0.0)
    P.add(ribbon([tb, (tb[0] - 0.8, tb[1] - 0.5 - w * 0.2), (tb[0] - 1.25, tb[1] - 1.2 + w * 0.2),
                  (tb[0] - 0.75, tb[1] - 1.55), (tb[0] - 0.55, tb[1] - 1.05)], 0.62, 0.5), "body")


def _pig_after(P, c, p):
    H, b = c["H"], c["b"]
    # 코판
    s = H(3.55, 0.45)
    ha = math.degrees(math.atan2(c["u"][1], c["u"][0]))
    P.add(ell(s[0], s[1], 0.5, 0.82, ha), "acc2")
    P.dot(H(3.62, 0.18), 0.85, "line")
    P.dot(H(3.62, 0.74), 0.85, "line")
    # 가까운 귀: 앞으로 접혀 내려온 귀
    e = H(1.15, -1.0)
    fl = p.get("ear", 0.0)
    ei = P.add(blob([(e[0] - 0.75, e[1] + 0.3), (e[0] - 0.2, e[1] - 1.05 - 0.2 * fl), (e[0] + 1.0, e[1] - 0.2 + 0.35 * fl),
                     (e[0] + 0.45, e[1] + 0.35)], 6), "body")
    P.patch(ell(e[0] - 0.15, e[1] + 0.4, 0.5, 0.3), "body", [b, ei])
    P.line([H(2.55, 1.3), H(2.95, 1.45), H(3.25, 1.3)], 0.85)


PIG_S = dict(
    C=(0.0, -2.0), bx=0.0, bL=4.0,
    torso=[(3.2, 0.2), (3.8, -1.9), (2.8, -3.9), (0.4, -4.5), (-2.2, -4.3), (-3.9, -3.4),
           (-4.4, -1.8), (-3.6, -0.1), (-1.8, 0.4), (0.8, 0.5)],
    neck_top=(2.2, -4.0), neck_bot=(3.6, -1.0), neck_in=(2.0, -1.0), nl=0.0, neck=0, head=22, poll_dx=0.0,
    head_pts=[(-0.7, -0.4), (0.6, -1.1), (2.1, -0.95), (3.4, -0.35), (3.75, 0.45), (3.4, 1.35),
              (2.4, 1.85), (1.1, 2.3), (-0.2, 2.25), (-0.9, 1.1)],
    throat=(0.0, 2.0), neck_join=[(0, 0), (0, 1)],
    eye=(1.75, 0.15), eye_r=1.5,
    fore_root=(2.0, -0.4), fore_root_far=(1.5, -0.5), hind_root=(-2.6, -0.6), hind_root_far=(-3.1, -0.7),
    fore=[(1.5, 0.7, 0.52), (1.15, 0.5, 0.46)],
    hind=[(1.7, 0.88, 0.55), (1.15, 0.5, 0.46)],
    hoof=(0.46, 0.32, "acc"),
    fore_patch=(0.85, 0.85, -0.5), hind_patch=(1.1, 1.0, -0.6),
    before_body=_pig_before, after_body=_pig_after,
)

PIG = {
    "run_1": dict(flex=-8, tilt=-3, lift=1.2, head=16, ear=1.0, twist=1.0,     # 쭉 뻗은 공중
                  fn=[62, 78], ff=[50, 66], hn=[-60, -76], hf=[-48, -64]),
    "run_2": dict(flex=4, tilt=6, lift=0.0, head=28, ear=-0.6, twist=0.0,      # 앞발 착지(몸 눌림)
                  fn=[12, 4], ff=[-16, -10], hn=[-35, -60], hf=[-50, -72]),
    "run_3": dict(flex=12, tilt=0, lift=0.9, head=22, ear=-1.0, twist=-1.0,    # 모은 공중
                  fn=[-42, -28], ff=[-30, -18], hn=[48, 30], hf=[36, 20]),
    "run_4": dict(flex=2, tilt=-6, lift=0.0, head=14, ear=0.6, twist=0.5,      # 뒷발 밀기
                  fn=[62, 44], ff=[46, 30], hn=[-28, -22], hf=[-6, -2]),
    "rest_1": dict(flex=0, tilt=0, lift=0.0, head=34, ear=-0.6, twist=0.0,
                   fn=[2, 2], ff=[-6, -4], hn=[-6, 4], hf=[4, 8]),
    "rest_2": dict(flex=0, tilt=5, lift=0.0, head=58, ear=-1.0, twist=1.0,
                   fn=[2, 2], ff=[-6, -4], hn=[-6, 4], hf=[4, 8]),
    "still": dict(flex=0, tilt=0, lift=0.0, head=24, ear=0.0, twist=0.3,
                  fn=[4, 2], ff=[-6, -4], hn=[-8, 4], hf=[4, 8]),
}


def cheetah(p):
    return quad(CHEETAH_S, p)


def deer(p):
    return quad(DEER_S, p)


def pig(p):
    return quad(PIG_S, p)


FUNCS = {"horse": horse, "cheetah": cheetah, "deer": deer, "pig": pig}
TABLES = {"horse": HORSE, "cheetah": CHEETAH, "deer": DEER, "pig": PIG}
