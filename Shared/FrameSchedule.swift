// 프레임 배치 계산 (순수 함수, Foundation 만 쓴다)
//
// 원리: Text(timerInterval:) 는 시스템이 1초마다 숫자를 바꿔 그린다. 시작 시각을
// 1/8초(또는 1/12초)씩 어긋나게 잡은 타이머 여러 개를 두면 각 타이머는 서로 다른
// 순간에 숫자가 바뀐다. 마스크 폰트는 마지막 숫자가 짝수(또는 홀수)일 때만 칸을
// 채우므로, 타이머 하나는 "2초 주기 중 정해진 1초 동안 열리는 창"이 된다.
// 창 두 개를 겹치면(마스크의 마스크 = 곱) 원하는 짧은 구간만 열린다.
//
// 원리 참고(코드는 보지 않고 새로 씀, 둘 다 MIT):
//   https://github.com/littleboy1941/widget-anim-lab  (PhaseWindow, 깜빡임 마스크 폰트)
//   https://github.com/brycebostwick/WidgetAnimation
//
// 시간 기호
//   w = 지금 - anchor (초). 단계마다 주기 P(초)가 있고 모든 창은 v = w mod P 위에서 정의한다.
//   offset o 인 타이머가 보여 주는 값 S = floor(w - o) + 60 (leadSeconds, 모든 P 의 배수).
//   R_r(o): S mod P == r  <=>  (w - o) mod P ∈ [r, r + 1)
//     P = 2: R_0 = Even(IRMaskEven), R_1 = Odd(IRMaskOdd)  — 11/27 부터 쓰던 짝홀 폰트
//     P = 3: R_0/R_1/R_2 = IRMask3R0/R1/R2                 — 12/1 추가, 초 두 자리를 합자로 읽는 폰트
//   구간 [a, b) (0 < b - a < 1)  = R_0(a) ∧ R_(P-1)(b)   ([a, a+1) ∩ [b-1, b) = [a, b))
//   구간 [a, a + 1)              = R_0(a)
// 주기 P 는 한 바퀴가 P 를 나누도록 고른다. 쉼·걷기·보통·빠름(2.0 / 2.0 / 1.0 / 0.5초)은 P = 2,
// 느림(1.5초)은 2초를 나누지 않아(2초 주기이면서 1.5초 주기면 0.5초 주기가 된다) P = 3.
//
// 같은 계산을 tools/schedule.py 가 파이썬으로 한다. 둘을 고치면 같이 고친다.

import Foundation

public enum MaskParity: String, Codable, Equatable {
    case even   // IRMaskEven 폰트: 마지막 숫자가 짝수면 칸을 채움
    case odd    // IRMaskOdd 폰트: 마지막 숫자가 홀수면 칸을 채움
}

/// 타이머 글자 하나가 만드는 1초짜리 창. 타이머 값 S 를 modulus 로 나눈 나머지가 residue 일 때 열린다.
public struct TimerCondition: Equatable {
    /// 타이머 시작을 anchor 에서 몇 격자 칸 늦출지 (0 ..< gridFPS)
    public let offsetCells: Int
    /// 창 주기(초) = 폰트가 보는 나머지의 법. 2 또는 3.
    public let modulus: Int
    /// 0 ..< modulus
    public let residue: Int

    public init(offsetCells: Int, modulus: Int, residue: Int) {
        self.offsetCells = offsetCells
        self.modulus = modulus
        self.residue = residue
    }

    /// 짝홀 폰트(법 2) 조건
    public init(offsetCells: Int, parity: MaskParity) {
        self.init(offsetCells: offsetCells, modulus: 2, residue: parity == .even ? 0 : 1)
    }

    /// 이 조건을 그리는 마스크 폰트 이름 (Fonts/*.ttf, project.yml UIAppFonts)
    public var fontName: String { FrameSchedule.fontName(modulus: modulus, residue: residue) }
}

/// 창 1~2개를 곱해 만든 구간 하나. 이 구간 동안 해당 프레임이 보인다.
public struct MaskCell: Equatable {
    /// 2초 주기 안에서 [startCell, endCell) (격자 칸 단위)
    public let startCell: Int
    public let endCell: Int
    public let conditions: [TimerCondition]
}

public struct TierPlan: Equatable {
    public let tier: Int
    public let name: String
    public let gridFPS: Int
    public let frameCount: Int
    public let holdCells: Int
    /// 창 주기(초). 2 또는 3(느림).
    public let cycleSeconds: Int
    /// frames[i] = i 번 프레임을 비추는 구간들
    public let frames: [[MaskCell]]
    /// 창을 겹쳐 만들었는지(겹침 방식이면 SpriteView 가 번호가 작은 프레임을 위에 쌓는다)
    public let overlap: Bool

    public var holdSeconds: Double { Double(holdCells) / Double(gridFPS) }
    public var loopSeconds: Double { holdSeconds * Double(frameCount) }
    /// 이 단계를 그릴 때 화면에 놓이는 타이머 글자 수
    public var timerTextCount: Int { frames.reduce(0) { $0 + $1.reduce(0) { $0 + $1.conditions.count } } }
}

public enum FrameSchedule {
    /// 사용자 결정(12/1) 5단계. 0 쉼, 1 걷기, 2 느림, 3 보통, 4 빠름. 빠름만 16 격자, 나머지는 8 격자.
    /// (11/27 의 12fps "최고" 단계는 이번에 뺐다. gridFPS 12 도 계산은 그대로 된다.)
    public static let tiers: [(name: String, gridFPS: Int, frameCount: Int, holdCells: Int, cycleSeconds: Int)] = [
        ("rest", 8, 2, 8, 2),     // 쉼   한 바퀴 2.0초, 장당 1.0초
        ("walk", 8, 4, 4, 2),     // 걷기 한 바퀴 2.0초, 장당 0.5초
        ("slow", 8, 4, 3, 3),     // 느림 한 바퀴 1.5초, 장당 0.375초 (3초 주기, IRMask3R* 폰트)
        ("normal", 8, 4, 2, 2),   // 보통 한 바퀴 1.0초, 장당 0.25초
        ("fast", 16, 4, 2, 2),    // 빠름 한 바퀴 0.5초, 장당 0.125초 (16 격자: 겹침 D 를 장당의 절반 62ms 로 두려고. 12/3)
    ]

    /// 단계 번호 (테스트·실행 인자·주소 islandrunner://tier/N 이 같은 번호를 쓴다)
    public static let rest = 0
    public static let walk = 1
    public static let slow = 2
    public static let normal = 3
    public static let fast = 4

    public static func clampTier(_ tier: Int) -> Int { min(max(tier, 0), tiers.count - 1) }

    /// 느림 단계(1.5초, 3초 주기 합자 폰트)를 쓸지. 실기기에서 아직 확인하지 못했다(12/1 보고 7절 3번).
    /// 맥북에서 느림 칸이 비거나 이상하면 이 값 하나만 false 로 바꾼다. 그러면 30~50% 도 걷기(2.0초)로 달리고,
    /// 이미 느림 번호(2)로 떠 있는 활동도 위젯이 걷기로 그린다. 단계 자·띠의 칸 수(5칸)는 그대로다.
    public static let slowTierEnabled = true

    /// 실제로 그릴 단계. 범위를 맞추고, 느림이 꺼져 있으면 걷기로 바꾼다.
    public static func displayTier(_ tier: Int) -> Int {
        let t = clampTier(tier)
        return (t == slow && !slowTierEnabled) ? walk : t
    }

    /// (법, 나머지) -> 폰트 이름. tools/schedule.py FONT_NAMES, tools/fontgen.py FAMILIES 와 같다.
    public static func fontName(modulus: Int, residue: Int) -> String {
        switch (modulus, residue) {
        case (2, 0): return "IRMaskEven"
        case (2, _): return "IRMaskOdd"
        default: return "IRMask\(modulus)R\(residue)"
        }
    }

    /// 쓰는 폰트 이름 전체 (로그·테스트용)
    public static var allFontNames: [String] {
        ["IRMaskEven", "IRMaskOdd", "IRMask3R0", "IRMask3R1", "IRMask3R2"]
    }

    /// 겹침(12/3). 실기기 녹화(4초, 30fps)에서 장면이 바뀌는 15번 중 4번(27%)이 한 프레임 빈 화면이었다.
    /// 장면 창의 가장자리는 서로 다른 타이머 글자가 정하고 시스템이 글자를 조금씩 다른 순간에 갱신하기 때문이다.
    /// 창을 겹치게 늘리고, 그림을 검정 배경으로 불투명하게(tools/flatten_black.py) 만들고, 쌓는 순서를
    /// "번호가 작을수록 위"로 한다(SpriteView). 보이는 것 = 열린 프레임 중 번호가 가장 작은 것.
    ///   프레임 0:        [s, e)          원래 구간
    ///   프레임 1 ..< n-1: [s - D, e)      D칸 먼저 켜 두고 바로 위 프레임 밑에서 기다림
    ///   프레임 n-1:      [s - D, e + D)  먼저 켜 두고 끝도 늘려, 0번이 켜질 때까지 비지 않게 함
    /// 타이머가 흔들리지 않으면 보이는 프레임은 설계와 정확히 같다. 같은 계산: tools/schedule.py.
    /// 문제가 생기면 overlapEnabled 만 false 로 바꾸면 이전 방식(창을 맞붙임)으로 돌아간다.
    public static let overlapEnabled = true
    /// D (격자 칸). 장당 칸이 2D 이상이어야 세 프레임이 한꺼번에 열려 순서가 꼬이는 일이 없다.
    public static let overlapCells = 1

    public static func plan(tier rawTier: Int, overlap: Bool = FrameSchedule.overlapEnabled) -> TierPlan {
        let tier = clampTier(rawTier)
        let t = tiers[tier]
        let cellsPerCycle = t.cycleSeconds * t.gridFPS
        precondition(cellsPerCycle % (t.holdCells * t.frameCount) == 0, "한 바퀴가 주기를 나누지 않음")
        let ov = overlap ? overlapCells : 0

        var frames = Array(repeating: [MaskCell](), count: t.frameCount)
        var start = 0
        while start < cellsPerCycle {
            let frame = (start / t.holdCells) % t.frameCount
            var lo = start
            var hi = start + t.holdCells
            if frame >= 1 { lo -= ov }
            if frame == t.frameCount - 1 { hi += ov }
            if lo < 0 {            // 음수 칸은 쓰지 않는다(Swift 의 % 는 음수에서 다르다). 한 주기 뒤로 옮긴다.
                lo += cellsPerCycle
                hi += cellsPerCycle
            }
            var a = lo
            while a < hi {         // 창 하나는 1초(= gridFPS 칸)를 넘을 수 없어 나눈다. 같은 프레임의 창들은 합집합.
                let b = min(hi, a + t.gridFPS)
                frames[frame].append(MaskCell(startCell: a, endCell: b,
                                              conditions: conditions(start: a, end: b, gridFPS: t.gridFPS,
                                                                     modulus: t.cycleSeconds)))
                if b >= hi { break }
                a = b - ov         // 나눈 창끼리도 D칸 겹친다(맞붙이면 그 자리가 다시 빈 프레임이 된다)
            }
            start += t.holdCells
        }
        return TierPlan(tier: tier, name: t.name, gridFPS: t.gridFPS, frameCount: t.frameCount,
                        holdCells: t.holdCells, cycleSeconds: t.cycleSeconds, frames: frames, overlap: overlap)
    }

    /// [start, end) 구간을 타이머 조건으로 바꾼다. 길이는 1초 이하여야 한다. (cells >= 0)
    static func conditions(start: Int, end: Int, gridFPS: Int, modulus: Int) -> [TimerCondition] {
        let length = end - start
        precondition(length > 0 && length <= gridFPS, "구간이 1초보다 김")
        if length == gridFPS { return [normalized(residue: 0, cells: start, gridFPS: gridFPS, modulus: modulus)] }
        return [normalized(residue: 0, cells: start, gridFPS: gridFPS, modulus: modulus),
                normalized(residue: modulus - 1, cells: end, gridFPS: gridFPS, modulus: modulus)]
    }

    /// offset 을 0 ..< 1초로 줄인다. 1초를 뺄 때마다 나머지가 1 늘어난다 (R_r(o) = R_(r+1)(o - 1)).
    /// 법 2 에서는 짝홀이 뒤집히는 11/27 계산과 같다.
    static func normalized(residue: Int, cells: Int, gridFPS: Int, modulus: Int) -> TimerCondition {
        let wholeSeconds = cells / gridFPS
        return TimerCondition(offsetCells: cells % gridFPS, modulus: modulus,
                              residue: (residue + wholeSeconds) % modulus)
    }

    // MARK: - 시험용 계산 (단위 테스트와 로그에서 쓴다)

    /// 타이머가 보여 줄 값의 나머지를 그대로 흉내 낸다. w = 지금 - anchor (초)
    /// (화면 값은 여기에 leadSeconds 60 이 더해지지만 60 은 2·3 의 배수라 나머지가 같다)
    public static func isOpen(_ c: TimerCondition, gridFPS: Int, elapsed w: Double) -> Bool {
        let o = Double(c.offsetCells) / Double(gridFPS)
        let s = Int(floor(w - o))
        return ((s % c.modulus) + c.modulus) % c.modulus == c.residue
    }

    /// w 순간에 보이는 프레임 번호들. 정상이면 항상 정확히 하나.
    public static func visibleFrames(_ plan: TierPlan, elapsed w: Double) -> [Int] {
        var out: [Int] = []
        for (i, cells) in plan.frames.enumerated() {
            let on = cells.contains { cell in
                cell.conditions.allSatisfy { isOpen($0, gridFPS: plan.gridFPS, elapsed: w) }
            }
            if on { out.append(i) }
        }
        return out
    }

    /// 화면에 실제로 보이는 프레임. 겹침 방식은 열린 프레임 중 번호가 가장 작은 것(맨 위), 열린 것이 없으면 nil.
    public static func shownFrame(_ plan: TierPlan, elapsed w: Double) -> Int? {
        visibleFrames(plan, elapsed: w).min()
    }

    /// 설계상 w 순간에 보여야 할 프레임 (결정 문서 정의: floor(w / 장당 유지) mod 프레임 수)
    /// 음수 w 에서도 맞도록 바닥 나눗셈을 쓴다. Swift 의 Int `/` 는 0 쪽으로 버려서
    /// (-15 / 8 = -1) 1회차 테스트가 w < 0 구간에서 실패했다(쉼 140건, 보통 80건).
    /// 마스크 창 계산(isOpen, plan)은 floor 를 이미 써서 틀린 곳이 없었다.
    public static func designedFrame(_ plan: TierPlan, elapsed w: Double) -> Int {
        let cell = Int(floor(w * Double(plan.gridFPS)))
        let hold = floorDiv(cell, plan.holdCells)
        return ((hold % plan.frameCount) + plan.frameCount) % plan.frameCount
    }

    /// 바닥 나눗셈 (b > 0). floorDiv(-15, 8) = -2
    public static func floorDiv(_ a: Int, _ b: Int) -> Int {
        let q = a / b
        return (a % b != 0 && a < 0) ? q - 1 : q
    }

    /// 타이머의 시작 시각. 60초를 앞당겨 anchor 직후에도 이미 세고 있게 한다.
    /// 모든 주기(2, 3)의 배수여야 한다(나머지가 그대로). 테스트 testLeadSecondsIsMultipleOfEveryCycle.
    public static let leadSeconds: Double = 60

    public static func timerStart(anchor: Date, condition c: TimerCondition, gridFPS: Int) -> Date {
        anchor.addingTimeInterval(Double(c.offsetCells) / Double(gridFPS) - leadSeconds)
    }

    /// 시험 모드(probe2·probe3) 타이머 범위. p0 의 타이머(offset 0)와 같은 값이 보이게 한다.
    public static func probeRange(anchor: Date) -> ClosedRange<Date> {
        let start = anchor.addingTimeInterval(-leadSeconds)
        return start...start.addingTimeInterval(12 * 60 * 60)
    }
}
