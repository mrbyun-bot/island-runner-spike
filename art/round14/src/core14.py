#!/usr/bin/env python3
"""14라운드 공용: 36칸 격자(1칸 = 1pt = @3x 3px) 위의 도형과 두 가지 그리기 방식.

좌표 약속
- 설계 좌표는 격자 칸 단위. 땅은 y=0, 위쪽이 음수. 앞(달리는 방향)은 +x.
- 각 장(pose)은 가장 낮은 점이 y=-lift 가 되도록 자동으로 내려 앉힌다(접지).
- 캐릭터마다 7장 전체를 합친 테두리가 아일랜드에서 보이는 칸(격자 y 5.3~30, x 1~35)에
  들어가도록 한 번만 배율 s(≤1)를 정한다. 눈 크기는 배율을 받지 않는다(늘 같은 칸 수).

그리기 방식
- pixel  : 36x36 격자에서 칸마다 덮인 비율 ≥ 0.5 이면 칠함 → 정수 3배(108) / 6배(216, 240 칸 가운데) 확대.
           눈은 도형이 아니라 칸 단위로 직접 찍는다(2x2 칸 등).
- vector : 같은 도형을 108px(또는 240px)에서 4배 슈퍼샘플로 매끈하게 그림. 눈은 타원.
"""
import math
import numpy as np
from PIL import Image, ImageDraw

GROUND = 30.0          # 격자에서 땅 줄(=90px)
TOP = 5.4              # 보이는 위 끝(15px) 바로 아래
XL, XR = 1.0, 35.0
EYE = (20, 16, 22)     # #141016
HL = (255, 255, 255)
SHADE = 0.70


# ---------- 도형 ----------
def ell(cx, cy, rx, ry, rot=0.0, n=44):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


def circ(cx, cy, r, n=40):
    return ell(cx, cy, r, r, 0, n)


def cap(p1, p2, r1, r2=None, n=14):
    """두 점을 잇는 둥근 막대(끝 반지름 r1→r2)."""
    r2 = r1 if r2 is None else r2
    (x1, y1), (x2, y2) = p1, p2
    a = math.atan2(y2 - y1, x2 - x1)
    pts = []
    for i in range(n + 1):
        t = a - math.pi / 2 + math.pi * i / n
        pts.append((x2 + r2 * math.cos(t), y2 + r2 * math.sin(t)))
    for i in range(n + 1):
        t = a + math.pi / 2 + math.pi * i / n
        pts.append((x1 + r1 * math.cos(t), y1 + r1 * math.sin(t)))
    return pts


def blob(ctrl, n=10):
    """닫힌 Catmull-Rom 곡선."""
    out, m = [], len(ctrl)
    for i in range(m):
        p0, p1, p2, p3 = ctrl[i - 1], ctrl[i], ctrl[(i + 1) % m], ctrl[(i + 2) % m]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    return out


def curve(ctrl, n=10):
    """열린 Catmull-Rom(끝점 반복)."""
    c = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(1, len(c) - 2):
        p0, p1, p2, p3 = c[i - 1], c[i], c[i + 1], c[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(ctrl[-1])
    return out


def squircle(cx, cy, a, b, n=4.0, k=64):
    out = []
    for i in range(k):
        t = 2 * math.pi * i / k
        c, s = math.cos(t), math.sin(t)
        out.append((cx + a * math.copysign(abs(c) ** (2 / n), c), cy + b * math.copysign(abs(s) ** (2 / n), s)))
    return out


def xf(pts, piv=(0, 0), rot=0.0, sx=1.0, sy=1.0, dx=0.0, dy=0.0, shear=0.0):
    """피벗 기준 늘이기 → 기울이기(위쪽이 앞으로) → 돌리기 → 옮기기."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    px, py = piv
    out = []
    for x, y in pts:
        x, y = (x - px) * sx, (y - py) * sy
        x = x - shear * y
        x, y = x * c - y * s, x * s + y * c
        out.append((x + px + dx, y + py + dy))
    return out


def xpt(p, **kw):
    return xf([p], **kw)[0]


def dirv(theta):
    """아래 방향 기준 각도(앞으로 +)의 단위 벡터."""
    t = math.radians(theta)
    return math.sin(t), math.cos(t)


def leg(hip, thigh, shin, th, kn, r, foot=(1.3, 0.9), r2=None):
    """두 마디 다리. th: 허벅지 각(아래 0, 앞 +), kn: 무릎 접힘(정강이가 뒤로)."""
    hx, hy = hip
    d1 = dirv(th)
    knee = (hx + thigh * d1[0], hy + thigh * d1[1])
    d2 = dirv(th - kn)
    ank = (knee[0] + shin * d2[0], knee[1] + shin * d2[1])
    r2 = r if r2 is None else r2
    polys = [cap(hip, knee, r, r2), cap(knee, ank, r2, r2)]
    if foot:
        fa = -(th - kn) * 0.35          # 발은 땅과 거의 평행
        polys.append(ell(ank[0] + 0.45, ank[1] + 0.15, foot[0], foot[1], fa))
    return polys


# ---------- 장 하나 ----------
class Pose:
    def __init__(self, lift=0.0):
        self.ops = []      # (layer, op, pts)  layer: far/body, op: add/sub
        self.eyes = []     # dict(x, y, mode, near)
        self.lift = lift

    def add(self, layer, pts, op="add"):
        if pts and isinstance(pts[0][0], (int, float)):
            self.ops.append((layer, op, pts))
        else:
            for p in pts:
                self.ops.append((layer, op, p))
        return self

    def eye(self, x, y, mode="open", near=True):
        self.eyes.append(dict(x=x, y=y, mode=mode, near=near))
        return self

    def allpts(self):
        for _, op, pts in self.ops:
            if op == "add":
                yield from pts

    def grounded(self):
        ys = [p[1] for p in self.allpts()]
        dy = -self.lift - max(ys)
        q = Pose(self.lift)
        q.ops = [(l, o, [(x, y + dy) for x, y in pts]) for l, o, pts in self.ops]
        q.eyes = [dict(e, y=e["y"] + dy) for e in self.eyes]
        return q


def fit(poses, xpad=0.0):
    """7장 합친 테두리로 배율·위치를 한 번 정한다 → 격자 좌표 Pose 들."""
    g = {k: p.grounded() for k, p in poses.items()}
    xs = [x for p in g.values() for x, _ in p.allpts()]
    ys = [y for p in g.values() for _, y in p.allpts()]
    W, H = max(xs) - min(xs), -min(ys)
    s = min((GROUND - TOP) / H, (XR - XL - xpad) / W)
    xm = (max(xs) + min(xs)) / 2
    out = {}
    for k, p in g.items():
        q = Pose(p.lift)
        q.ops = [(l, o, [(18 + s * (x - xm), GROUND + s * y) for x, y in pts]) for l, o, pts in p.ops]
        q.eyes = [dict(e, x=18 + s * (e["x"] - xm), y=GROUND + s * e["y"]) for e in p.eyes]
        out[k] = q
    return out, s


# ---------- 그리기 ----------
def _mask(ops, layer, size, scale):
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    for l, op, pts in ops:
        if l != layer:
            continue
        d.polygon([(x * scale, y * scale) for x, y in pts], fill=255 if op == "add" else 0)
    return im


def _eye_pixel(e, mode_override=None):
    """눈을 칸 단위로: (칸 x, 칸 y) 목록과 흰 점 칸 목록."""
    mode = mode_override or e["mode"]
    cx, cy = e["x"], e["y"]
    x0, y0 = int(round(cx - 1)), int(round(cy - 1))
    if mode == "open":
        return [(x0, y0), (x0 + 1, y0), (x0, y0 + 1), (x0 + 1, y0 + 1)], []
    if mode == "tall":   # 2x3
        y0 = int(round(cy - 1.5))
        return [(x0 + i, y0 + j) for i in (0, 1) for j in (0, 1, 2)], []
    if mode == "closed":  # 아래로 둥근 감은 눈: 가운데 칸 두 개 + 양끝 위로
        return [(x0, y0 + 1), (x0 + 1, y0 + 1)], []
    if mode == "focus":   # 뒤쪽 위 칸을 깎은 눈
        return [(x0, y0 + 1), (x0 + 1, y0 + 1), (x0 + 1, y0)], []
    if mode == "happy":   # 위로 볼록: 가운데 위 두 칸 + 양끝 아래
        return [(x0, y0), (x0 + 1, y0)], []
    return [], []


def place_eyes(eyes, sil):
    """점 그림 눈 자리: 2x2 칸, 두 눈 사이 1칸 이상, 앞 가장자리와 1칸 이상 띄움."""
    if not eyes:
        return []
    ordered = sorted(eyes, key=lambda e: -e["x"])          # 앞쪽(먼 눈)부터
    out, limit = [], None
    for e in ordered:
        x0, y0 = int(round(e["x"] - 1)), int(round(e["y"] - 1))
        if limit is not None:
            x0 = min(x0, limit)
        for _ in range(6):
            ok = all(0 <= y0 + j < 36 and 0 <= x0 + i < 36 and sil[y0 + j, x0 + i] for i in (0, 1, 2) for j in (0, 1))
            if ok:
                break
            x0 -= 1
        out.append((e, x0, y0))
        limit = x0 - 3
    return out


def render(pose, color, far=None, mode="vector", size=108, hl=False, snap=True):
    """RGBA 한 장. size 108 또는 240."""
    far = far or tuple(int(v * SHADE) for v in color)
    if mode == "pixel":
        ss = 16
        cells = {}
        for layer in ("far", "body"):
            m = _mask(pose.ops, layer, 36 * ss, ss).resize((36, 36), Image.BOX)
            cells[layer] = (np.asarray(m) >= 128)
        body, farm = cells["body"], cells["far"] & ~cells["body"]
        rgb = np.zeros((36, 36, 3), np.uint8)
        rgb[farm] = far
        rgb[body] = color
        a = (body | farm)
        for e, x0, y0 in place_eyes(pose.eyes, body | farm):
            pts, hls = _eye_pixel(dict(e, x=x0 + 1, y=y0 + 1))
            for x, y in pts:
                if 0 <= x < 36 and 0 <= y < 36:
                    rgb[y, x] = EYE
        img = np.dstack([rgb, (a * 255).astype(np.uint8)])
        im = Image.fromarray(img, "RGBA")
        if size == 108:
            return im.resize((108, 108), Image.NEAREST)
        big = im.resize((216, 216), Image.NEAREST)
        out = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
        out.paste(big, (12, 12))
        return out
    # vector
    ss = 4
    scale = size / 36 * ss
    S = size * ss
    mb = np.asarray(_mask(pose.ops, "body", S, scale).resize((size, size), Image.BOX)).astype(float) / 255
    mf = np.asarray(_mask(pose.ops, "far", S, scale).resize((size, size), Image.BOX)).astype(float) / 255
    a = mb + mf * (1 - mb)
    col = np.array(color, float)
    fc = np.array(far, float)
    rgb = (col[None, None] * mb[..., None] + fc[None, None] * (mf * (1 - mb))[..., None]) / np.maximum(a, 1e-6)[..., None]
    em = Image.new("L", (S, S), 0)
    hm = Image.new("L", (S, S), 0)
    d, dh = ImageDraw.Draw(em), ImageDraw.Draw(hm)
    k = scale
    eyes = pose.eyes
    if snap and eyes:
        sil = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((36, 36), Image.BOX)) >= 128
        eyes = [dict(e, x=x0 + 1.0, y=y0 + 1.0) for e, x0, y0 in place_eyes(pose.eyes, sil)]
    for e in eyes:
        x, y = e["x"] * k, e["y"] * k
        rx, ry = 1.0 * k, 1.12 * k
        if e["mode"] in ("open", "tall"):
            if e["mode"] == "tall":
                ry = 1.45 * k
            d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=255)
            if hl:
                r = 0.36 * k
                dh.ellipse([x + 0.25 * k - r, y - 0.42 * k - r, x + 0.25 * k + r, y - 0.42 * k + r], fill=255)
        elif e["mode"] == "closed":
            w = 0.62 * k
            d.arc([x - 1.15 * k, y - 0.9 * k, x + 1.15 * k, y + 0.75 * k], 20, 160, fill=255, width=int(w))
        elif e["mode"] == "focus":
            # 위 눈꺼풀이 앞쪽으로 내려온 눈(진지함)
            d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=255)
            d.polygon([(x - rx - 2, y - ry - 2), (x + rx + 2, y - ry - 2), (x + rx + 2, y - 0.05 * k), (x - rx - 2, y - 0.75 * k)], fill=0)
        elif e["mode"] == "happy":
            w = 0.62 * k
            d.arc([x - 1.15 * k, y - 0.55 * k, x + 1.15 * k, y + 1.3 * k], 200, 340, fill=255, width=int(w))
    em = np.asarray(em.resize((size, size), Image.BOX)).astype(float)[..., None] / 255
    hm = np.asarray(hm.resize((size, size), Image.BOX)).astype(float)[..., None] / 255
    rgb = rgb * (1 - em) + np.array(EYE, float) * em
    rgb = rgb * (1 - hm) + np.array(HL, float) * hm
    img = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), np.clip(a * 255, 0, 255).astype(np.uint8)])
    return Image.fromarray(img, "RGBA")


def on_black(im):
    bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
    return Image.alpha_composite(bg, im).convert("RGB")


def to36(im108):
    """108 → 36px 실제 크기 보기(칸 평균)."""
    return on_black(im108).resize((36, 36), Image.BOX)


def x3(im36):
    return im36.resize((108, 108), Image.NEAREST)


def sil36(im108):
    a = np.asarray(im108.split()[-1].resize((36, 36), Image.BOX))
    return a >= 128


def frame_diff(a, b):
    u = (a | b).sum()
    return float((a ^ b).sum()) / max(u, 1)
