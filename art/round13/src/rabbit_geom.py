"""9라운드 토끼 한 마리: 도형·그리기 도구.

좌표는 108×108 단위(=36pt@3x). 2160px(1단위=20px)에 그린 뒤
흐림 → 문턱으로 이음새를 곡선으로 녹이고, 상자 평균으로 줄여 240·108·36px 를 낸다.
모든 윤곽은 베지어(귀 척추·몸 윤곽)나 타원에서 촘촘히 뽑은 점이라 각진 다각형이 없다.
"""
import math
from PIL import Image, ImageDraw, ImageFilter

K = 20
N = 108 * K
EYE = (29, 24, 33)          # 눈 먹색 #1D1821
HL = (255, 255, 255)


# ------------------------------------------------------------------ 기본 도형
def ell(cx, cy, rx, ry, rot=0.0, n=96):
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return out


def circ(cx, cy, r):
    return ell(cx, cy, r, r)


def cap(x1, y1, x2, y2, w, w2=None, n=20):
    """둥근 끝 막대. w2 를 주면 끝쪽 굵기가 달라짐(다리 끝을 조금 통통하게)."""
    w2 = w if w2 is None else w2
    r1, r2 = w / 2, w2 / 2
    a = math.atan2(y2 - y1, x2 - x1)
    pts = []
    for i in range(n + 1):
        t = a + math.pi / 2 + math.pi * i / n
        pts.append((x1 + r1 * math.cos(t), y1 + r1 * math.sin(t)))
    for i in range(n + 1):
        t = a - math.pi / 2 + math.pi * i / n
        pts.append((x2 + r2 * math.cos(t), y2 + r2 * math.sin(t)))
    return pts


def dirv(ang):
    """ang: 위쪽 기준 각도(도), + 는 앞(오른쪽)으로 기욺."""
    a = math.radians(ang)
    return math.sin(a), -math.cos(a)


def ear(bx, by, ang, L, W, bend=0.0, fold=None, root=6.0, n=40, wscale=1.0):
    """토끼 귀 하나. 머리 속에 root 만큼 묻힌 뿌리에서 시작해 L 만큼 뻗는다.
    ang: 뿌리 방향(위=0, 뒤로 기울면 -), bend: 끝까지 더해지는 휨(도, - 면 뒤로 휨),
    fold=(f, fa): 길이 f(0~1) 지점에서 fa 도 꺾임(부드럽게, 접힌 귀).
    폭은 뿌리 쪽이 조금 좁고 40% 쯤에서 가장 넓고 끝은 둥글다(잎 모양)."""
    ux, uy = dirv(ang)
    x, y = bx - ux * root, by - uy * root
    total = L + root
    spine = [(x, y, ang)]
    steps = n
    for i in range(1, steps + 1):
        t = i / steps
        tl = max(0.0, (t * total - root) / L)              # 귀 길이 기준 진행
        a = ang + bend * tl
        if fold:
            f, fa = fold[0], fold[1]
            soft = fold[2] if len(fold) > 2 else 0.06       # 13라운드: 접힘 폭(클수록 둥글게 휨)
            a += fa * (0.5 + 0.5 * math.tanh((tl - f) / soft))
        dx, dy = dirv(a)
        x += dx * total / steps; y += dy * total / steps
        spine.append((x, y, a))

    def width(i):
        tl = max(0.0, (i / steps * total - root) / L)
        prof = 0.78 + 0.32 * math.sin(math.pi * min(1.0, tl / 0.85) * 0.5 + 0.35) - 0.25 * tl ** 2.2
        return W * prof * wscale / 2

    left, right = [], []
    for i, (px, py, a) in enumerate(spine):
        dx, dy = dirv(a)
        nx, ny = -dy, dx
        w = width(i)
        left.append((px + nx * w, py + ny * w)); right.append((px - nx * w, py - ny * w))
    tx, ty, ta = spine[-1]
    w = width(steps)
    dx, dy = dirv(ta)
    base = math.atan2(dy, dx)
    tip = [(tx + w * math.cos(base + math.pi / 2 - math.pi * k / 16), ty + w * math.sin(base + math.pi / 2 - math.pi * k / 16))
           for k in range(17)]
    # 왼쪽(+법선) → 끝 반원 → 오른쪽 거꾸로
    tip = [(tx + w * math.cos(base - math.pi / 2 + math.pi * k / 16), ty + w * math.sin(base - math.pi / 2 + math.pi * k / 16))
           for k in range(17)]
    # 법선 (−dy, dx) 는 진행 방향 기준 오른손 쪽. 반원 방향을 맞춰 하나의 닫힌 선으로.
    poly = left + list(reversed(tip)) + list(reversed(right))
    return poly, spine


def inner_ear(spine, W, t0=0.22, t1=0.80, k=0.42):
    """귀 안쪽 밝은 톤(보조 톤 변형에서만)."""
    n = len(spine) - 1
    i0, i1 = int(n * t0), int(n * t1)
    pts_l, pts_r = [], []
    for i in range(i0, i1 + 1):
        px, py, a = spine[i]
        dx, dy = dirv(a)
        nx, ny = -dy, dx
        tt = (i - i0) / max(1, i1 - i0)
        w = W * k / 2 * math.sin(math.pi * (0.15 + 0.85 * tt)) ** 0.7
        pts_l.append((px + nx * w, py + ny * w)); pts_r.append((px - nx * w, py - ny * w))
    return pts_l + list(reversed(pts_r))


# ------------------------------------------------------------------ 변환
def xform(poly, s=(1, 1), rot=0.0, about=(0, 0), off=(0, 0)):
    """about 기준 늘이기 → 회전(도, + 는 화면에서 시계 반대 = 코가 들림) → 이동."""
    a = -math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    ox, oy = about
    out = []
    for (x, y) in poly:
        x = (x - ox) * s[0]; y = (y - oy) * s[1]
        out.append((ox + x * ca - y * sa + off[0], oy + x * sa + y * ca + off[1]))
    return out


# ------------------------------------------------------------------ 그리기
def _mask(polys):
    m = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon([(x * K, y * K) for x, y in p], fill=255)
    return m


def _smooth(m, sigma):
    if sigma <= 0:
        return m
    return m.filter(ImageFilter.GaussianBlur(sigma * K)).point(lambda v: 255 if v >= 128 else 0)


def _erode(m, g):
    return m.filter(ImageFilter.GaussianBlur(g * K / 1.9)).point(lambda v: 255 if v >= 247 else 0)


def render(fig, color, tone=None):
    """fig: dict(core, thin, tone, eyes, closed). 몸통 덩어리(core)는 크게 녹이고,
    귀·다리(thin)는 살짝만 녹인 뒤 합쳐 한 번 더 이음새를 녹인다."""
    core = _smooth(_mask(fig["core"]), fig.get("s_core", 1.5))
    head = _smooth(_mask(fig.get("head", [])), 0.6)
    thin = _smooth(_mask(fig["thin"]), 0.45)
    both = Image.new("L", (N, N), 0)
    both.paste(255, mask=core); both.paste(255, mask=head); both.paste(255, mask=thin)
    final = _smooth(both, fig.get("s_join", 0.9))
    rgb = Image.new("RGB", (N, N), color)
    if tone and fig.get("tone"):
        tm = _smooth(_mask(fig["tone"]), 0.5)
        inner = _erode(final, 1.0)
        tm2 = Image.new("L", (N, N), 0); tm2.paste(tm, mask=inner)
        rgb.paste(tone, mask=tm2)
    d = ImageDraw.Draw(rgb)
    for (cx, cy, rx, ry) in fig.get("eyes", []):
        d.ellipse([(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K], fill=EYE)
        r = max(0.85, min(rx, ry) * 0.36)
        hx, hy = cx + rx * 0.30, cy - ry * 0.36
        d.ellipse([(hx - r) * K, (hy - r) * K, (hx + r) * K, (hy + r) * K], fill=HL)
    for (cx, cy, w) in fig.get("closed", []):
        pts = [(cx + w * math.cos(t), cy + w * 0.5 * math.sin(t)) for t in [math.pi * i / 20 for i in range(21)]]
        d.line([(x * K, y * K) for x, y in pts], fill=EYE, width=int(2.0 * K), joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = 1.0 * K
            d.ellipse([x * K - r, y * K - r, x * K + r, y * K + r], fill=EYE)
    img = rgb.convert("RGBA")
    img.putalpha(final)
    return img


def shrink(img, color, size):
    f = N // size
    a = img.getchannel("A")
    bg = Image.new("RGB", (N, N), color)
    bg.paste(img.convert("RGB"), mask=a.point(lambda v: 255 if v > 0 else 0))
    if N % size == 0:
        out = bg.reduce(f).convert("RGBA"); out.putalpha(a.reduce(f))
    else:
        out = bg.resize((size, size), Image.BOX).convert("RGBA"); out.putalpha(a.resize((size, size), Image.BOX))
    return out


# ------------------------------------------------------------------ SVG 내보내기(카트멀-롬 → 3차 베지어)
def svg_path(poly, step=3):
    pts = poly[::step]
    if len(pts) < 4:
        pts = poly
    n = len(pts)
    s = f"M{pts[0][0]:.2f},{pts[0][1]:.2f}"
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        s += f" C{c1[0]:.2f},{c1[1]:.2f} {c2[0]:.2f},{c2[1]:.2f} {p2[0]:.2f},{p2[1]:.2f}"
    return s + "Z"
