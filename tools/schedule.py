#!/usr/bin/env python3
"""프레임 배치 계산 (Shared/FrameSchedule.swift 와 같은 계산을 파이썬으로).

실행:  python3 tools/schedule.py            # 표 출력 + 검증, 실패하면 종료 코드 1
       python3 tools/schedule.py --json     # 계산 결과를 JSON 으로 (fontgen 검사, QC 분석용)

검증은 분수(Fraction)로 정확히 한다. 창이 바뀔 수 있는 순간은 모두 1/gridFPS 의 배수이므로
주기(2초 또는 3초)를 1/gridFPS 칸으로 나눈 각 칸의 가운데 한 점만 보면 그 칸 전체 결과와 같다.
경계 순간 자체도 따로 본다(경계에서는 새 칸의 결과와 같아야 한다).

주기와 폰트 (12/1, 5단계)
- 짝홀 폰트(IRMaskEven/Odd)로 만든 창은 모두 2초 주기다. 그래서 한 바퀴가 2초를 나누는 단계
  (2.0 / 1.0 / 0.5초)만 만들 수 있다. 느림(한 바퀴 1.5초)은 2초를 나누지 않아 만들 수 없다
  (2초 주기이면서 1.5초 주기이면 0.5초 주기가 되어 버린다).
- 느림은 3초 주기로 돌린다. 창 = "타이머 값 S 를 3으로 나눈 나머지가 r" (폰트 IRMask3R0/R1/R2).
  S mod 3 은 초 두 자리(SS)만 보면 된다(60 이 3의 배수). 폰트는 두 자리를 합자(liga, rlig)로 읽는다.
"""
import json
import sys
from fractions import Fraction
from math import floor

# 사용자 결정(12/1) 5단계: (이름, 한국어, 격자 fps, 프레임 수, 장당 격자 칸, 주기 초 = 폰트 나머지 법)
TIERS = [
    ("rest", "쉼", 8, 2, 8, 2),      # 한 바퀴 2.0초, 장당 1.0초
    ("walk", "걷기", 8, 4, 4, 2),    # 한 바퀴 2.0초, 장당 0.5초
    ("slow", "느림", 8, 4, 3, 3),    # 한 바퀴 1.5초, 장당 0.375초 (3초 주기, 3나머지 폰트)
    ("normal", "보통", 8, 4, 2, 2),  # 한 바퀴 1.0초, 장당 0.25초
    ("fast", "빠름", 8, 4, 1, 2),    # 한 바퀴 0.5초, 장당 0.125초
]
DESIGN_LOOP = {"rest": Fraction(2), "walk": Fraction(2), "slow": Fraction(3, 2), "normal": Fraction(1),
               "fast": Fraction(1, 2)}
# 타이머 시작을 anchor 보다 이만큼 앞당긴다(FrameSchedule.leadSeconds). 모든 주기의 배수여야
# 화면 값 S 의 나머지가 floor(w - o) 의 나머지와 같다.
LEAD_SECONDS = 60
# 폰트 이름: (나머지 법, 나머지) -> 폰트. 법 2 는 11/27 의 짝홀 폰트 그대로.
FONT_NAMES = {(2, 0): "IRMaskEven", (2, 1): "IRMaskOdd",
              (3, 0): "IRMask3R0", (3, 1): "IRMask3R1", (3, 2): "IRMask3R2"}


def cycle_of(tier):
    return TIERS[tier][5]


def normalized(residue, cells, fps, modulus):
    """offset 을 0 ..< 1초로 줄인다. 1초를 뺄 때마다 나머지가 1 늘어난다 (R_r(o) = R_(r+1)(o - 1))."""
    whole = cells // fps
    r = (residue + whole) % modulus
    return {"offsetCells": cells % fps, "modulus": modulus, "residue": r, "font": FONT_NAMES[(modulus, r)]}


def conditions(start, end, fps, modulus):
    """[start, end) = R_0(start) ∧ R_(m-1)(end).  R_r(o): floor(w - o) mod m == r  <=>  w ∈ [o + r, o + r + 1) mod m.
    R_0(a) = [a, a+1), R_(m-1)(b) = [b-1, b) 이므로 0 < b - a < 1 이면 교집합이 정확히 [a, b) (m >= 2)."""
    length = end - start
    assert 0 < length <= fps, "구간이 1초보다 김"
    if length == fps:
        return [normalized(0, start, fps, modulus)]
    return [normalized(0, start, fps, modulus), normalized(modulus - 1, end, fps, modulus)]


def plan(tier):
    name, ko, fps, n, hold, cycle = TIERS[tier]
    cells_per_cycle = cycle * fps
    assert cells_per_cycle % (hold * n) == 0, f"한 바퀴가 {cycle}초를 나누지 않음"
    frames = [[] for _ in range(n)]
    start = 0
    while start < cells_per_cycle:
        frame = (start // hold) % n
        end = start + 1
        while end < cells_per_cycle and (end // hold) % n == frame:
            end += 1
        frames[frame].append({"startCell": start, "endCell": end,
                              "conditions": conditions(start, end, fps, cycle)})
        start = end
    return {"tier": tier, "name": name, "ko": ko, "gridFPS": fps, "frameCount": n, "holdCells": hold,
            "cycleSeconds": cycle, "frames": frames}


def is_open(cond, fps, w):
    o = Fraction(cond["offsetCells"], fps)
    s = floor(w - o)
    return s % cond["modulus"] == cond["residue"]


def visible(p, w):
    fps = p["gridFPS"]
    return [i for i, cells in enumerate(p["frames"])
            if any(all(is_open(c, fps, w) for c in cell["conditions"]) for cell in cells)]


def designed(p, w):
    cell = floor(w * p["gridFPS"])
    return (cell // p["holdCells"]) % p["frameCount"]


def verify(p, cycles=3):
    """여러 주기에 걸쳐(음수 시각 포함) 칸마다 보이는 프레임을 센다."""
    fps = p["gridFPS"]
    cyc = p["cycleSeconds"]
    step = Fraction(1, fps)
    overlap = Fraction(0)
    gap = Fraction(0)
    mismatch = Fraction(0)
    boundary_bad = 0
    seq = []  # (시작 시각, 프레임)
    total_cells = cycles * cyc * fps
    for k in range(-cyc * fps, total_cells):  # 한 주기 앞(음수)부터: 음수 floor 처리도 확인
        mid = (k + Fraction(1, 2)) * step
        v = visible(p, mid)
        if len(v) > 1:
            overlap += step
        if len(v) == 0:
            gap += step
        if v != [designed(p, mid)]:
            mismatch += step
        if visible(p, k * step) != v:
            boundary_bad += 1
        if k >= 0 and len(v) == 1 and (not seq or seq[-1][1] != v[0]):
            seq.append((k * step, v[0]))
    holds = [seq[i + 1][0] - seq[i][0] for i in range(len(seq) - 1)]
    # 한 바퀴: 0번 프레임이 다시 시작하는 간격
    starts0 = [t for t, f in seq if f == 0]
    loops = [starts0[i + 1] - starts0[i] for i in range(len(starts0) - 1)]
    order_ok = all(seq[i + 1][1] == (seq[i][1] + 1) % p["frameCount"] for i in range(len(seq) - 1))
    return {"overlap": overlap, "gap": gap, "mismatch": mismatch, "boundary_bad": boundary_bad,
            "hold_set": sorted(set(holds)), "loop_set": sorted(set(loops)), "order_ok": order_ok}


def swift_div(a, b):
    """Swift Int `/`: 0 쪽으로 버림 (-15 / 8 = -1). 파이썬 // 와 음수에서 다르다."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def swift_mod(a, b):
    """Swift Int `%`: 부호가 왼쪽 수를 따른다 (-3 % 2 = -1)."""
    return a - b * swift_div(a, b)


def swift_is_open(cond, fps, w):
    """FrameSchedule.isOpen 을 Swift 정수 규칙 그대로 옮긴 것."""
    s = floor(w - Fraction(cond["offsetCells"], fps))
    m = cond["modulus"]
    return swift_mod(swift_mod(s, m) + m, m) == cond["residue"]


def swift_designed(p, w, fixed=True):
    """FrameSchedule.designedFrame 을 Swift 정수 규칙으로. fixed=False 는 1회차 코드(cell / holdCells)."""
    cell = floor(w * p["gridFPS"])
    n, hold = p["frameCount"], p["holdCells"]
    h = swift_div(cell, hold)
    if fixed and swift_mod(cell, hold) != 0 and cell < 0:   # FrameSchedule.floorDiv
        h -= 1
    return swift_mod(swift_mod(h, n) + n, n)


def verify_swift(p, cycles=3, sub=10):
    """Swift 단위 테스트(testExactlyOneFrameVisibleAndMatchesDesign)와 같은 점을 Swift 정수 규칙으로 훑는다.
    돌려주는 값: (고친 코드 불일치 수, 1회차 코드 불일치 수, Swift isOpen 과 파이썬 is_open 불일치 수, 가장 작은 w)"""
    fps = p["gridFPS"]
    cyc = p["cycleSeconds"]
    bad_fixed = bad_old = bad_open = 0
    first_w = None
    for k in range(-cyc * fps * sub, cycles * cyc * fps * sub):
        w = (k + Fraction(1, 2)) / (fps * sub)
        first_w = w if first_w is None else first_w
        v_swift = [i for i, cells in enumerate(p["frames"])
                   if any(all(swift_is_open(c, fps, w) for c in cell["conditions"]) for cell in cells)]
        if v_swift != visible(p, w):
            bad_open += 1
        if v_swift != [swift_designed(p, w, fixed=True)]:
            bad_fixed += 1
        if v_swift != [swift_designed(p, w, fixed=False)]:
            bad_old += 1
    return bad_fixed, bad_old, bad_open, first_w


def timer_value_range(p, hours=8):
    """화면에 가는 타이머 값 = (지금 - 타이머 시작) = w - o + 60초 (FrameSchedule.leadSeconds).
    활동이 열린 뒤에는 w >= 0 이므로 가장 작은 값은 w=0 이고 o 가 가장 클 때다. 음수가 되는지 본다."""
    fps = p["gridFPS"]
    offsets = [Fraction(c["offsetCells"], fps) for cells in p["frames"] for cell in cells for c in cell["conditions"]]
    lead = LEAD_SECONDS
    return lead - max(offsets), hours * 3600 + lead - min(offsets)


def text_count(p):
    return sum(len(cell["conditions"]) for cells in p["frames"] for cell in cells)


def cond_label(c):
    if c["modulus"] == 2:
        return "짝" if c["residue"] == 0 else "홀"
    return f"셋{c['residue']}"


def fmt(fr):
    return f"{float(fr):.4f}".rstrip("0").rstrip(".") if fr != 0 else "0"


def font_requirements(plans):
    used = sorted({(c["modulus"], c["residue"]) for p in plans for cells in p["frames"] for cell in cells
                   for c in cell["conditions"]})
    return {
        # 쓰는 폰트: [{"name", "modulus", "residue"}]. 폰트는 타이머 값 S 를 modulus 로 나눈 나머지가
        # residue 일 때 칸을 채운다. 법 2 는 마지막 숫자 하나, 법 3 은 초 두 자리(합자)로 정한다.
        "fonts_used": [{"name": FONT_NAMES[k], "modulus": k[0], "residue": k[1]} for k in used],
        "note": "격자 fps 는 타이머 시작 시각에만 들어가고 폰트에는 들어가지 않는다.",
    }


def main():
    plans = [plan(i) for i in range(len(TIERS))]
    if "--json" in sys.argv:
        print(json.dumps({"leadSeconds": LEAD_SECONDS, "tiers": plans, "font": font_requirements(plans)},
                         ensure_ascii=False, indent=1))
        return 0
    ok = True
    print("단계 | 주기(초) | 격자 fps | 프레임 | 장당 격자 칸 | 장당 유지(초) | 한 바퀴(초) | 설계 한 바퀴 | 변화율(회/초) | 타이머 글자 수 | 겹침(초) | 빈 시간(초) | 설계와 다름(초) | 경계 불일치 | 순서")
    for p in plans:
        r = verify(p)
        hold = Fraction(p["holdCells"], p["gridFPS"])
        loop = hold * p["frameCount"]
        good = (r["overlap"] == 0 and r["gap"] == 0 and r["mismatch"] == 0 and r["boundary_bad"] == 0
                and r["hold_set"] == [hold] and r["loop_set"] == [loop] and loop == DESIGN_LOOP[p["name"]]
                and r["order_ok"] and LEAD_SECONDS % p["cycleSeconds"] == 0)
        ok &= good
        print(f"{p['ko']} | {p['cycleSeconds']} | {p['gridFPS']} | {p['frameCount']} | {p['holdCells']} | {fmt(hold)} | "
              f"측정 {','.join(fmt(x) for x in r['loop_set'])} | {fmt(DESIGN_LOOP[p['name']])} | "
              f"{fmt(p['frameCount'] / loop)} | {text_count(p)} | {fmt(r['overlap'])} | {fmt(r['gap'])} | "
              f"{fmt(r['mismatch'])} | {r['boundary_bad']} | {'정상' if r['order_ok'] else '틀림'}"
              f"  -> {'통과' if good else '실패'}")
    print()
    for p in plans:
        print(f"[{p['ko']}] 프레임별 구간 ({p['cycleSeconds']}초 주기, 격자 칸 [시작, 끝) : 조건 폰트@offset칸)")
        for i, cells in enumerate(p["frames"]):
            parts = []
            for cell in cells:
                cs = " ∧ ".join(f"{cond_label(c)}@{c['offsetCells']}" for c in cell["conditions"])
                parts.append(f"[{cell['startCell']},{cell['endCell']}) {cs}")
            print(f"  프레임 {i + 1}: " + "; ".join(parts))
    print()
    print("Swift 정수 규칙 대조 (Swift 의 Int / 와 % 는 0 쪽으로 버림. 단위 테스트와 같은 점: 한 주기 앞부터 세 주기까지 칸의 1/10 간격)")
    print("단계 | 고친 designedFrame 불일치 | 1회차 designedFrame 불일치 | Swift isOpen vs 파이썬 | 가장 작은 w | 화면에 가는 타이머 값(초) 최소~최대(8시간)")
    for p in plans:
        bad_fixed, bad_old, bad_open, first_w = verify_swift(p)
        lo, hi = timer_value_range(p)
        good = bad_fixed == 0 and bad_open == 0 and lo > 0
        ok &= good
        print(f"{p['ko']} | {bad_fixed} | {bad_old} | {bad_open} | {float(first_w):.5f} | "
              f"{fmt(lo)} ~ {fmt(hi)}  -> {'통과' if good else '실패'}")
    print("  1회차 맥 단위 테스트 실패 수(쉼 140, 보통 80)가 '1회차' 열과 같으면 원인이 맞다.")
    fr = font_requirements(plans)
    print()
    print(f"폰트 요구: {[f['name'] for f in fr['fonts_used']]}")
    print(f"  {fr['note']}")
    print()
    print("참고: 느림(장당 3칸, 4장)을 짝홀 폰트의 2초 주기에 두면")
    try:
        name, ko, fps, n, hold, _ = TIERS[2]
        TIERS.append((name, ko, fps, n, hold, 2))
        plan(len(TIERS) - 1)
        print("  만들어짐 (예상과 다름)")
        ok = False
    except AssertionError as e:
        print(f"  만들 수 없음: {e}. 그래서 3초 주기로 둔다.")
    finally:
        TIERS.pop()
    print()
    print("전체:", "통과" if ok else "실패")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
