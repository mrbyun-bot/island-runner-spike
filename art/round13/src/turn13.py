"""13라운드 모델 시트용 정면·3/4·뒷모습. 옆모습과 같은 숫자(머리 반지름 11.5, 귀 27, 눈 머리 높이의 29%, 눈 중심 55% 지점)로
타원·귀 도형을 놓고, 옆모습과 같은 방식(흐림→문턱으로 이음새 녹임, 먼 쪽 어두운 톤, 눈 층)으로 칠한다.

방향 약속: 앱에서 토끼는 오른쪽을 보고 달린다. 이때 보이는 쪽은 토끼의 오른쪽 몸이다.
→ 서 있는 귀 = 오른쪽 귀(가까운 귀), 처진 귀 = 왼쪽 귀(먼 귀).
  정면에서는 처진 귀가 보는 사람의 오른쪽, 뒷모습에서는 왼쪽에 온다.
"""
import math
from PIL import Image, ImageDraw, ImageChops
from rabbit_geom import ell, circ, ear, N, K
from rabbit13 import _mask, _smooth, _dilate, _or, EYE, HL
import design13 as D

C = D.CHAR
HR, HSX = C["hr"], C["hsx"]
EAR_L, EAR_W = C["eL"], C["eW"]
FOLD = D.FOLD
EYE_FR = 0.29          # 눈 지름 / 머리 높이
EYE_Y = 0.55           # 눈 중심 높이(머리 위에서)


SCALE = 1.184          # 옆모습 7장 배율과 같게(build13 이 실제 값으로 덮어씀)


def _frame(groups, eyes, tail_gap=None, s=None, ground=92.0, cx=54.0):
    s = s or SCALE
    """pre-scale 도형 → 108 칸 좌표(땅 y=92, 가로 가운데)."""
    pts = [pt for g in groups.values() for poly in g for pt in poly]
    low = max(y for _, y in pts); mx = (min(x for x, _ in pts) + max(x for x, _ in pts)) / 2
    T = lambda poly: [(cx + (x - mx) * s, ground + (y - low) * s) for x, y in poly]
    out = {k: [T(p) for p in g] for k, g in groups.items()}
    E = [(cx + (x - mx) * s, ground + (y - low) * s, rx * s, ry * s, mode) for (x, y, rx, ry, mode) in eyes]
    return out, E


def _arch(polys, gap):
    """도형 둘레 홈 중 위쪽 반(∩)만 남긴 얇은 선 마스크. 앞발·꼬리를 테두리 없이 '덩어리'로 읽히게."""
    out = Image.new("L", (N, N), 0)
    for p in polys:
        m = _smooth(_mask([p]), 0.3)
        ring = ImageChops.subtract(_dilate(m, gap), m)
        cy = sum(y for _, y in p) / len(p)
        top = Image.new("L", (N, N), 0)
        ImageDraw.Draw(top).rectangle([0, 0, N, int(cy * K)], fill=255)
        out = _or(out, ImageChops.multiply(ring, top))
    return out


def _layers(g, E, cfg=None):
    cfg = cfg or {}
    main = _smooth(_or(_mask(g["body"]), _mask(g["head"])), 1.4)
    if g.get("ears"):
        main = _smooth(_or(main, _smooth(_mask(g["ears"]), 0.3)), 0.5)
    for key in ("paws", "tail"):
        if g.get(key):
            main = _or(main, _smooth(_mask(g[key]), 0.3))
            main = ImageChops.subtract(main, _arch(g[key], 0.55))
    if g.get("bump"):
        main = _smooth(_or(main, _smooth(_mask(g["bump"]), 0.3)), 0.4)
    far = _smooth(_mask(g.get("far", [])), 0.3) if g.get("far") else Image.new("L", (N, N), 0)
    farA = ImageChops.subtract(far, _dilate(main, 1.0))
    eye = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(eye)
    for (cx, cy, rx, ry, mode) in E:
        d.ellipse([(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K], fill=EYE + (255,))
        r = 1.45
        hx, hy = cx + rx * 0.28, cy - ry * 0.30
        d.ellipse([(hx - r) * K, (hy - r) * K, (hx + r) * K, (hy + r) * K], fill=HL + (255,))
    eye.putalpha(ImageChops.multiply(eye.getchannel("A"), main))
    return main, farA, eye


def front():
    hcx, hcy = 0.0, -28.6
    head = [ell(hcx, hcy, HR * HSX, HR)]
    body = [ell(0, -11, 19.0, 11.5), ell(0, -18, 13.5, 8.0)]
    feet = [ell(-13.0, -2.6, 5.6, 2.8), ell(13.0, -2.6, 5.6, 2.8)]
    body += feet
    paws = [ell(-4.0, -4.6, 3.4, 4.4), ell(4.0, -4.6, 3.4, 4.4)]
    # 귀: 보는 사람 왼쪽 = 토끼 오른쪽 귀(섬), 오른쪽 = 왼쪽 귀(처짐, 바깥으로)
    e_r, _ = ear(hcx - 4.6, hcy - HR + 3.0, -8.0, EAR_L, EAR_W, bend=-4.0)
    e_l, _ = ear(hcx + 4.6, hcy - HR + 3.0, 10.0, EAR_L * 0.92, EAR_W * 0.95, bend=4.0, fold=(FOLD[0], 118.0, FOLD[2]))
    ery = HR * 2 * EYE_FR / 2
    ey = hcy - HR + 2 * HR * EYE_Y
    eyes = [(-5.4, ey, ery * 0.92, ery, "open"), (5.4, ey, ery * 0.92, ery, "open")]
    g, E = _frame(dict(body=body, head=head, ears=[e_r, e_l], paws=paws), eyes)
    return _layers(g, E)


def back():
    hcx, hcy = 0.0, -28.6
    head = [ell(hcx, hcy, HR * HSX, HR)]
    body = [ell(0, -11, 19.0, 11.5), ell(0, -18, 13.5, 8.0), ell(-13.0, -2.6, 5.6, 2.8), ell(13.0, -2.6, 5.6, 2.8)]
    tail = [circ(0, -6.0, 5.0)]
    # 뒷모습: 처진 왼쪽 귀가 보는 사람 왼쪽
    e_r, _ = ear(hcx + 4.6, hcy - HR + 3.0, 8.0, EAR_L, EAR_W, bend=4.0)
    e_l, _ = ear(hcx - 4.6, hcy - HR + 3.0, -10.0, EAR_L * 0.92, EAR_W * 0.95, bend=-4.0, fold=(FOLD[0], -118.0, FOLD[2]))
    g, E = _frame(dict(body=body, head=head, ears=[e_r, e_l], tail=tail), [])
    return _layers(g, E)


def three_quarter():
    """몸을 보는 사람 쪽으로 45° 돌린 앉은 자세(오른쪽 앞을 봄). 처진 귀는 머리 뒤로 반쯤 가려 어두운 톤."""
    hcx, hcy = 4.0, -28.6
    head = [ell(hcx, hcy, HR * 1.08, HR)]
    body = [ell(-3.0, -11, 16.5, 11.5), ell(1.5, -18, 11.5, 8.0), ell(-13.5, -3.0, 5.0, 2.8), ell(6.0, -2.6, 5.4, 2.8)]
    paws = [ell(2.0, -4.6, 3.3, 4.4), ell(8.6, -5.0, 3.0, 4.1)]
    bump = [circ(-19.0, -8.0, 3.8)]
    e_r, _ = ear(hcx - 1.0, hcy - HR + 3.0, -14.0, EAR_L, EAR_W, bend=-6.0)
    e_l, _ = ear(hcx - 6.0, hcy - HR + 4.6, -26.0, EAR_L * 0.92, EAR_W * 0.95, bend=-6.0, fold=(FOLD[0], -80.0, FOLD[2]))
    ery = HR * 2 * EYE_FR / 2
    ey = hcy - HR + 2 * HR * EYE_Y
    eyes = [(hcx - 1.4, ey, ery * 0.92, ery, "open"), (hcx + 8.4, ey - 0.2, ery * 0.74, ery * 0.98, "open")]
    g, E = _frame(dict(body=body + paws, head=head, ears=[e_r], far=[e_l], bump=bump), eyes)
    return _layers(g, E)
