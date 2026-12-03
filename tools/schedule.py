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
    ("fast", "빠름", 16, 4, 2, 2),   # 한 바퀴 0.5초, 장당 0.125초 (16 격자: 겹침 D 를 장당의 절반 62ms 로 두려고. 12/3)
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


# 겹침(12/3): 장면 창의 가장자리는 서로 다른 타이머 글자가 정하고, 시스템이 글자를 아주 조금씩 다른 순간에 갱신한다.
# 창이 딱 맞붙어 있으면 이전 장면이 먼저 꺼질 때 빈 프레임(깜빡임), 새 장면이 먼저 켜질 때 두 장면이 겹쳐 보인다.
# 실기기 녹화(4초, 30fps)에서 전환의 27%(15번 중 4번)가 빈 프레임이었다.
# 그래서 창을 겹치게 늘리고, 그림을 검정 배경으로 불투명하게 만들고, 쌓는 순서를 "번호가 작을수록 위"로 한다.
#   프레임 0 (맨 위):      [s, e)            원래 구간 그대로
#   프레임 1 .. n-2:       [s - D, e)        앞으로 D칸 먼저 켜 둔다(바로 위의 이전 프레임 밑에서 기다린다)
#   프레임 n-1 (맨 아래):  [s - D, e + D)    먼저 켜 두고, 끝도 D칸 늘려 한 바퀴를 돌아 0번이 켜질 때까지 비지 않게 한다
# 보이는 것은 열려 있는 프레임 중 번호가 가장 작은 것이다. 타이머가 흔들리지 않으면 설계와 정확히 같다.
# 켜진 순간에 보이는 그림이 바뀌는 시각은 모두 "위에 있는 프레임이 꺼지는 순간"(0번은 켜지는 순간)이라 설계 시각 그대로다.
OVERLAP_ENABLED = True   # FrameSchedule.overlapEnabled 와 같게. 문제가 생기면 둘 다 False.
OVERLAP_CELLS = 1        # D. 격자 1칸. 8 격자 단계는 0.125초, 빠름(16 격자)은 0.0625초. 타이머 흔들림(약 0.03초)보다 크다.
# 세 프레임이 한꺼번에 열려 순서가 꼬이지 않으려면 장당 칸 >= 2 * D 여야 한다(맨 아래 프레임의 꼬리와 1번 프레임의 먼저 켜기가 겹치면 안 됨).


def plan(tier, overlap=None):
    if overlap is None:
        overlap = OVERLAP_ENABLED
    name, ko, fps, n, hold, cycle = TIERS[tier]
    cells_per_cycle = cycle * fps
    assert cells_per_cycle % (hold * n) == 0, f"한 바퀴가 {cycle}초를 나누지 않음"
    ov = OVERLAP_CELLS if overlap else 0
    frames = [[] for _ in range(n)]
    start = 0
    while start < cells_per_cycle:
        frame = (start // hold) % n
        lo, hi = start, start + hold
        if frame >= 1:
            lo -= ov
        if frame == n - 1:
            hi += ov
        if lo < 0:                      # 음수 칸은 쓰지 않는다(Swift 의 % 는 음수에서 다르다). 한 주기 뒤로 옮긴다.
            lo += cells_per_cycle
            hi += cells_per_cycle
        a = lo
        while a < hi:                   # 창 하나는 1초(= fps 칸)를 넘을 수 없어 나눈다. 같은 프레임의 창들은 합집합.
            b = min(hi, a + fps)
            frames[frame].append({"startCell": a, "endCell": b, "conditions": conditions(a, b, fps, cycle)})
            if b >= hi:
                break
            a = b - ov                  # 나눈 창끼리도 D칸 겹친다(맞붙이면 그 자리가 다시 빈 프레임이 된다)
        start += hold
    return {"tier": tier, "name": name, "ko": ko, "gridFPS": fps, "frameCount": n, "holdCells": hold,
            "cycleSeconds": cycle, "frames": frames, "overlap": bool(overlap)}


def is_open(cond, fps, w):
    o = Fraction(cond["offsetCells"], fps)
    s = floor(w - o)
    return s % cond["modulus"] == cond["residue"]


def visible(p, w):
    fps = p["gridFPS"]
    return [i for i, cells in enumerate(p["frames"])
            if any(all(is_open(c, fps, w) for c in cell["conditions"]) for cell in cells)]


def shown(p, w):
    """화면에 보이는 프레임. 겹침 방식에서는 열린 프레임 중 번호가 가장 작은 것(맨 위), 없으면 None."""
    v = visible(p, w)
    return min(v) if v else None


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
        top = min(v) if v else None
        if len(v) > 1:
            overlap += step
        if len(v) > 2:
            boundary_bad += 1000            # 한 번에 세 장면이 열리면 쌓는 순서가 꼬일 수 있다(위 주석)
        if len(v) == 0:
            gap += step
        if top != designed(p, mid):
            mismatch += step
        if visible(p, k * step) != v:
            boundary_bad += 1
        if k >= 0 and top is not None and (not seq or seq[-1][1] != top):
            seq.append((k * step, top))
    holds = [seq[i + 1][0] - seq[i][0] for i in range(len(seq) - 1)]
    # 한 바퀴: 0번 프레임이 다시 시작하는 간격
    starts0 = [t for t, f in seq if f == 0]
    loops = [starts0[i + 1] - starts0[i] for i in range(len(starts0) - 1)]
    order_ok = all(seq[i + 1][1] == (seq[i][1] + 1) % p["frameCount"] for i in range(len(seq) - 1))
    return {"overlap": overlap, "gap": gap, "mismatch": mismatch, "boundary_bad": boundary_bad,
            "hold_set": sorted(set(holds)), "loop_set": sorted(set(loops)), "order_ok": order_ok}


def jitter_sim(p, jitter_ms=35, seeds=12, step_ms=1):
    """타이머 글자마다 갱신이 최대 jitter_ms 만큼 일찍·늦게 일어난다고 하고(글자마다 독립, 고정 값),
    한 주기 동안 1ms 간격으로 훑어 (빈 시간 ms, 엉뚱한 프레임이 보인 시간 ms) 를 센다.
    엉뚱한 프레임 = 설계 프레임과 이웃(앞뒤 한 장)이 아닌 프레임. 이웃이 먼저/늦게 보이는 것은 흔들림만큼의 시차라 허용한다."""
    import random
    fps = p["gridFPS"]
    cyc = p["cycleSeconds"]
    conds = [c for cells in p["frames"] for cell in cells for c in cell["conditions"]]
    gap = wrong = 0
    n = p["frameCount"]
    for seed in range(seeds):
        rnd = random.Random(seed)
        eps = {id(c): Fraction(rnd.randint(-jitter_ms, jitter_ms), 1000) for c in conds}
        for t_ms in range(0, cyc * 1000 * 2, step_ms):
            w = Fraction(t_ms, 1000) + Fraction(1, 2000)
            open_frames = [i for i, cells in enumerate(p["frames"])
                           if any(all(floor(w - eps[id(c)] - Fraction(c["offsetCells"], fps)) % c["modulus"] == c["residue"]
                                      for c in cell["conditions"]) for cell in cells)]
            if not open_frames:
                gap += step_ms
                continue
            d = designed(p, w)
            top = min(open_frames) if p.get("overlap") else (open_frames[0] if len(open_frames) == 1 else None)
            if top is None:
                wrong += step_ms             # 겹침 없는 방식에서 둘 이상 열리면 두 장면이 섞여 보인다
            elif top not in (d, (d + 1) % n, (d - 1) % n):
                wrong += step_ms
            elif not p.get("overlap") and top != d and len(open_frames) > 1:
                wrong += step_ms
    return gap, wrong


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
        top = [min(v_swift)] if v_swift else []
        if top != [swift_designed(p, w, fixed=True)]:
            bad_fixed += 1
        if top != [swift_designed(p, w, fixed=False)]:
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
        jg, jw = jitter_sim(p, jitter_ms=35, seeds=4, step_ms=3)
        # 겹침 방식: 겹침 시간은 설계(0 이 아니어도 됨). 빈 시간·설계와 다름·타이머 ±35ms 흔들림에서의 빈 시간·엉뚱한 프레임이 0.
        good = ((r["overlap"] == 0 or p.get("overlap")) and r["gap"] == 0 and r["mismatch"] == 0 and r["boundary_bad"] == 0
                and jg == 0 and jw == 0
                and r["hold_set"] == [hold] and r["loop_set"] == [loop] and loop == DESIGN_LOOP[p["name"]]
                and r["order_ok"] and LEAD_SECONDS % p["cycleSeconds"] == 0)
        ok &= good
        print(f"{p['ko']} | {p['cycleSeconds']} | {p['gridFPS']} | {p['frameCount']} | {p['holdCells']} | {fmt(hold)} | "
              f"측정 {','.join(fmt(x) for x in r['loop_set'])} | {fmt(DESIGN_LOOP[p['name']])} | "
              f"{fmt(p['frameCount'] / loop)} | {text_count(p)} | {fmt(r['overlap'])} | {fmt(r['gap'])} | "
              f"{fmt(r['mismatch'])} | {r['boundary_bad']} | {'정상' if r['order_ok'] else '틀림'} | 흔들림±35ms 빈 {jg}ms 엉뚱 {jw}ms"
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
