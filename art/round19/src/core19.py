#!/usr/bin/env python3
"""19라운드 공용: 부위별 윤곽선이 있는 옆모습 동물을 108px(@3x) 칸에 그린다.

좌표 약속
- 설계 좌표: 앞(달리는 방향)은 +x, 아래는 +y. 각도는 '바로 아래'가 0, 앞으로 기울면 +.
- 장(pose)마다 가장 낮은 점이 y=-lift 가 되게 내려 앉힌다(접지, 공중 장은 lift>0).
- 동물마다 7장을 합친 테두리로 배율을 한 번 정해 아일랜드 보이는 영역(y15~93px)에 넣는다.
- 선 두께·눈 크기는 배율을 받지 않는 px 값(108 기준)이다.

그리기 순서(화가 방식)
- 부위(Part)마다: 그 부위 다각형들의 '선'(바깥으로 lw px)을 먼저 모두 칠하고, 그 위에 면을 칠한다.
  → 먼 다리 → 꼬리 → 몸(목·머리 포함 한 덩어리) → 가까운 다리 → 갈기·귀 순으로 겹치면
    몸 안쪽에 다리를 가르는 선이 저절로 생긴다.
- patch: 가까운 다리 윗부분이 몸 안에서 만드는 선을 몸색으로 덮어 지운다(몸∪다리 안쪽만).
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LINE = (20, 16, 22)        # #141016
SS = 4                     # 슈퍼샘플 배수
GROUND_PX = 92.0           # 땅 줄(px, 108 기준). 선 아래 끝이 93 안에 들게 아래에서 다시 맞춤
VIS_TOP, VIS_BOT = 15, 93  # 아일랜드에서 보이는 줄(위 포함, 아래 제외)


# ---------------------------------------------------------------- 도형
def ell(cx, cy, rx, ry, rot=0.0, n=40):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


def cap(p1, p2, r1, r2=None, n=12):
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


def ribbon(ctrl, w0, w1, n=10):
    """중심선 ctrl 을 따라 굵기 w0→w1 로 가늘어지는 띠(꼬리·갈기·뿔)."""
    c = curve(ctrl, n)
    m = len(c)
    L, R = [], []
    for i, (x, y) in enumerate(c):
        a = c[min(i + 1, m - 1)]
        b = c[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        w = (w0 + (w1 - w0) * i / (m - 1)) / 2
        L.append((x + nx * w, y + ny * w))
        R.append((x - nx * w, y - ny * w))
    return L + R[::-1]


def rot(pts, piv, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    px, py = piv
    return [(px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c) for x, y in pts]


def tr(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


def dirv(theta):
    t = math.radians(theta)
    return math.sin(t), math.cos(t)


def chain(root, segs):
    """segs: [(길이, 각도, r시작, r끝)] 각도는 절대(아래 0, 앞 +). → (다각형들, 마디 점들)."""
    pts = [root]
    polys = []
    x, y = root
    for L, a, r1, r2 in segs:
        d = dirv(a)
        nx, ny = x + L * d[0], y + L * d[1]
        polys.append(cap((x, y), (nx, ny), r1, r2))
        x, y = nx, ny
        pts.append((x, y))
    return polys, pts


# ---------------------------------------------------------------- 장
class Part:
    def __init__(self, polys, fill, stroke=True, kind="poly", width=0.0):
        self.polys = polys          # 다각형 목록(설계 좌표)
        self.fill = fill            # 'body' 'far' 'acc' 'acc2' 'line' 'eye' 'bone' 'white' 또는 (r,g,b)
        self.stroke = stroke
        self.kind = kind            # poly | patch | dot | stroke(열린 선, width px)
        self.width = width
        self.clip = None            # patch 전용: 이 부위 인덱스들의 합 안에서만
        self.snap = False           # 눈: 중심을 36px 칸 가운데(3k+1.5)에 맞춰 작은 점이 한 칸에 진하게 떨어지게


class Pose:
    def __init__(self, lift=0.0):
        self.parts = []
        self.lift = lift
        self.anchors = {}           # 확인용 기준점(머리 중심·얼굴 위 눈 자리). 그리지 않는다

    def add(self, polys, fill, stroke=True):
        if polys and isinstance(polys[0][0], (int, float)):
            polys = [polys]
        self.parts.append(Part(polys, fill, stroke))
        return len(self.parts) - 1

    def patch(self, poly, fill, clip_idx):
        p = Part([poly], fill, False, "patch")
        p.clip = clip_idx
        self.parts.append(p)

    def dot(self, c, r_px, fill="line", snap=False):
        """눈·콧구멍: 중심(설계 좌표), 반지름(px, 108 기준)."""
        p = Part([[c]], fill, False, "dot", r_px)
        p.snap = snap
        self.parts.append(p)

    def line(self, pts, w_px, fill="line"):
        p = Part([pts], fill, False, "stroke", w_px)
        self.parts.append(p)

    def allpts(self):
        for p in self.parts:
            if p.kind == "poly":
                for poly in p.polys:
                    yield from poly

    def mapped(self, f):
        q = Pose(self.lift)
        q.anchors = {k: f(v) for k, v in self.anchors.items()}
        for p in self.parts:
            n = Part([[f(pt) for pt in poly] for poly in p.polys], p.fill, p.stroke, p.kind, p.width)
            n.clip = p.clip
            n.snap = p.snap
            q.parts.append(n)
        return q

    def grounded(self):
        ys = [p[1] for p in self.allpts()]
        dy = -self.lift - max(ys)
        return self.mapped(lambda pt: (pt[0], pt[1] + dy))


def fit(poses, lw, xpad=1.0):
    """7장 합친 테두리로 배율을 정해 108px 좌표로 바꾼다. 선 두께만큼 여유를 둔다."""
    g = {k: p.grounded() for k, p in poses.items()}
    xs = [x for p in g.values() for x, _ in p.allpts()]
    ys = [y for p in g.values() for _, y in p.allpts()]
    W, H = max(xs) - min(xs), -min(ys)
    bot = VIS_BOT - 0.6 - lw          # 땅(가장 낮은 면 끝)
    top = VIS_TOP + 0.6 + lw
    s = min((bot - top) / H, (108 - 2 * (xpad + lw)) / W)
    xm = (max(xs) + min(xs)) / 2
    out = {k: p.mapped(lambda pt: (54 + s * (pt[0] - xm), bot + s * pt[1])) for k, p in g.items()}
    if SNAP_EYES:
        for p in out.values():
            snap_eyes(p)
    return out, s


# 19라운드: 눈 격자 맞춤을 끈다. 켜면 눈이 머리와 따로 36px 칸에 붙어, 머리가 1~2px 움직이는 장에서
# 눈만 제자리에 남는다(18라운드 사람 "눈이 안 움직여" 원인). eye_track.md 참고.
SNAP_EYES = False


def snap_eyes(pose):
    """눈 중심을 36px 칸 가운데(3k+1.5)로 옮긴다 → 지름 3px 점 눈이 36px 에서 흐린 4칸이 아니라 진한 1칸으로 남는다."""
    for p in pose.parts:
        if p.kind == "dot" and p.snap:
            (x, y), = p.polys[0]
            p.polys = [[(round((x - 1.5) / 3) * 3 + 1.5, round((y - 1.5) / 3) * 3 + 1.5)]]


# ---------------------------------------------------------------- 색
def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mul(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def palette(body, far=None, line=LINE, extra=None):
    pal = {
        "body": body,
        "far": far or mul(body, 0.70),
        "acc": mul(body, 0.58),        # 갈기·꼬리 끝·발굽
        "acc2": mul(body, 0.84),       # 돼지 코판 등 살짝 어두운 면
        "line": line,
        "eye": LINE,
        "bone": (227, 214, 188),       # 사슴 뿔(몸색과 무관한 고정색)
        "white": (246, 244, 240),
    }
    if extra:
        pal.update(extra)
    return pal


# ---------------------------------------------------------------- 그리기
def _poly_mask(polys, W, k, off):
    im = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(im)
    for poly in polys:
        if len(poly) >= 3:
            d.polygon([((x + off) * k, (y + off) * k) for x, y in poly], fill=255)
    return im


def _stroke_mask(polys, W, k, off, lw):
    im = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(im)
    w = max(1, int(round(2 * lw * k)))
    for poly in polys:
        if len(poly) >= 3:
            q = [((x + off) * k, (y + off) * k) for x, y in poly]
            d.polygon(q, fill=255)
            d.line(q + [q[0]], fill=255, width=w, joint="curve")
            r = w / 2
            for x, y in q[:: max(1, len(q) // 24)]:
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return im


def render(pose, pal, size=108, lw=2.5, line_rgb=None, outline=True):
    """pose 는 108px 좌표. size=240 이면 2배로(216 칸을 240 가운데)."""
    k0 = 1.0 if size == 108 else 2.0
    off = 0.0 if size == 108 else 6.0      # 240 = 12px 여백 / 2배
    W = size * SS
    k = k0 * SS
    lwk = lw                                # 선 두께(px@108) → _stroke_mask 안에서 k 배
    canvas = np.zeros((W, W, 4), np.float32)
    lrgb = np.array(line_rgb or pal["line"], np.float32) / 255

    if outline == "outer" and lwk > 0:
        # 바깥 윤곽선만: 모든 부위의 선을 먼저 한 판에 깔고, 면은 그 위에 선 없이 칠한다(부위 사이 선 없음)
        for p in pose.parts:
            if p.kind == "poly" and p.stroke:
                sm = np.asarray(_stroke_mask(p.polys, W, k, off, lwk), np.float32) / 255
                canvas[..., :3] = canvas[..., :3] * (1 - sm[..., None]) + lrgb * sm[..., None]
                canvas[..., 3] = np.maximum(canvas[..., 3], sm)
    masks = []
    for i, p in enumerate(pose.parts):
        col = p.fill if isinstance(p.fill, tuple) else pal[p.fill]
        c = np.array(col, np.float32) / 255
        if p.kind == "poly":
            m = np.asarray(_poly_mask(p.polys, W, k, off), np.float32) / 255
            masks.append(m)
            if p.stroke and outline is True and lwk > 0:
                sm = np.asarray(_stroke_mask(p.polys, W, k, off, lwk), np.float32) / 255
                canvas[..., :3] = canvas[..., :3] * (1 - sm[..., None]) + lrgb * sm[..., None]
                canvas[..., 3] = np.maximum(canvas[..., 3], sm)
            canvas[..., :3] = canvas[..., :3] * (1 - m[..., None]) + c * m[..., None]
            canvas[..., 3] = np.maximum(canvas[..., 3], m)
        elif p.kind == "patch":
            masks.append(None)
            m = np.asarray(_poly_mask(p.polys, W, k, off), np.float32) / 255
            u = np.zeros_like(m)
            for j in p.clip:
                if masks[j] is not None:
                    u = np.maximum(u, masks[j])
            # 합 안쪽으로 선 두께만큼 줄여서 바깥 윤곽은 남긴다
            ui = Image.fromarray((u * 255).astype(np.uint8))
            shrink = int(round(lwk * k * 0.5)) * 2 + 1
            ui = ui.filter(ImageFilter.MinFilter(max(3, shrink)))
            m = m * (np.asarray(ui, np.float32) / 255)
            canvas[..., :3] = canvas[..., :3] * (1 - m[..., None]) + c * m[..., None]
        elif p.kind == "dot":
            masks.append(None)
            im = Image.new("L", (W, W), 0)
            d = ImageDraw.Draw(im)
            (x, y), = p.polys[0]
            r = p.width * k0 * SS
            X, Y = (x + off) * k, (y + off) * k
            d.ellipse([X - r, Y - r, X + r, Y + r], fill=255)
            m = np.asarray(im, np.float32) / 255
            canvas[..., :3] = canvas[..., :3] * (1 - m[..., None]) + c * m[..., None]
            canvas[..., 3] = np.maximum(canvas[..., 3], m)
        elif p.kind == "stroke":
            masks.append(None)
            im = Image.new("L", (W, W), 0)
            d = ImageDraw.Draw(im)
            q = [((x + off) * k, (y + off) * k) for x, y in p.polys[0]]
            w = max(1, int(round(p.width * k0 * SS)))
            d.line(q, fill=255, width=w, joint="curve")
            r = w / 2
            for x, y in (q[0], q[-1]):
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
            m = np.asarray(im, np.float32) / 255
            canvas[..., :3] = canvas[..., :3] * (1 - m[..., None]) + c * m[..., None]
            canvas[..., 3] = np.maximum(canvas[..., 3], m)
    # 미리 곱한 알파로 줄이기
    pre = canvas.copy()
    pre[..., :3] *= pre[..., 3:4]
    im = Image.fromarray((np.clip(pre, 0, 1) * 255).astype(np.uint8), "RGBA")
    im = im.resize((size, size), Image.BOX)
    a = np.asarray(im, np.float32)
    al = a[..., 3:4] / 255
    rgb = np.where(al > 0, a[..., :3] / np.maximum(al, 1e-6), 0)
    out = np.concatenate([np.clip(rgb, 0, 255), a[..., 3:4]], -1).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------- 확인용
def on_black(im):
    bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
    return Image.alpha_composite(bg, im).convert("RGB")


def to36(im108):
    return on_black(im108).resize((36, 36), Image.BOX)


def x3(im):
    return im.resize((im.width * 3, im.height * 3), Image.NEAREST)


def sil36(im108, th=40):
    """검정 위 36px 에서 '보이는' 칸(밝기 > th)."""
    a = np.asarray(to36(im108).convert("L"), np.int32)
    return a > th


def frame_diff(a, b):
    u = (a | b).sum()
    return float((a ^ b).sum()) / max(1, u)


def outside_px(im108):
    a = np.asarray(im108)[..., 3]
    bad = a.copy()
    bad[VIS_TOP:VIS_BOT, :] = 0
    return int((bad > 0).sum())


def leg_runs(im108, y0, y1, th=60):
    """36px 검정 위에서 y0~y1(36px 줄) 사이 각 줄의 '밝은 조각' 수 중 최댓값 → 다리가 몇 개로 갈려 보이는지."""
    a = np.asarray(to36(im108).convert("L"), np.int32) > th
    best = 0
    for y in range(int(y0), int(y1)):
        row = a[y]
        n = int(((row[1:] & ~row[:-1])).sum() + row[0])
        best = max(best, n)
    return best
