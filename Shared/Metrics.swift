// 지표 종류와 속도 단계 규칙. Foundation 만 쓰므로 단위 테스트 타깃도 컴파일한다.
// 실제 측정(Mach API, UIDevice)은 앱 쪽 App/MetricsReader.swift 에 있다.

import Foundation

/// 위젯·Live Activity 가 따르는 지표. 설정 화면에서 고른다(기본 CPU).
public enum MetricKind: String, Codable, CaseIterable, Identifiable {
    case cpu
    case ram
    case battery

    public var id: String { rawValue }

    /// 짧은 이름(아일랜드·지표 띠 머리)
    public var title: String {
        switch self {
        case .cpu: return "CPU"
        case .ram: return "메모리"
        case .battery: return "배터리"
        }
    }
}

public enum SpeedRule {
    /// 단계 경계(%). 사용자 결정(12/1) 5단계 제안값.
    ///   0 ≤ 값 < 10 쉼, 10 ≤ 값 < 30 걷기, 30 ≤ 값 < 50 느림, 50 ≤ 값 < 80 보통, 80 ≤ 값 빠름
    /// 경계값은 위 단계로 간다(10 은 걷기). 히스테리시스(오르내릴 때 경계를 다르게 두는 것)는 없다.
    /// 단계가 자주 바뀌는 것은 RunnerModel 의 갱신 규칙(단계 변화는 직전 전송 뒤 2초 이상)이 막는다.
    public static let bounds = [10, 30, 50, 80]

    /// 값을 모를 때(nil) 쓰는 단계
    public static let unknownTier = FrameSchedule.normal

    /// 0~100 값 → 단계(0 쉼, 1 걷기, 2 느림, 3 보통, 4 빠름). 값을 모르면(nil) 보통.
    /// 실수로 받는 이유: 경계(9.9 / 10)를 정확히 시험하려고. 앱은 반올림한 정수 % 를 넘긴다(아래 Int 판).
    public static func tier(forValue value: Double?) -> Int {
        guard let value = value, !value.isNaN else { return unknownTier }
        var tier = 0
        for bound in bounds where value >= Double(bound) {
            tier += 1
        }
        return FrameSchedule.displayTier(tier)
    }

    /// 정수 % (MetricsReader 가 반올림한 값)
    public static func tier(forPercent value: Int?) -> Int {
        tier(forValue: value.map { Double($0) })
    }

    /// 단계 이름 (FrameSchedule.tiers 순서)
    public static let names = ["쉼", "걷기", "느림", "보통", "빠름"]

    public static func name(_ tier: Int) -> String {
        names[FrameSchedule.clampTier(tier)]
    }

    /// "느림 · 한 바퀴 1.5초" 같은 한 줄. 초는 FrameSchedule 계산에서 바로 만든다.
    public static func label(_ tier: Int) -> String {
        let plan = FrameSchedule.plan(tier: FrameSchedule.displayTier(tier))
        return "\(name(plan.tier)) · 한 바퀴 \(secondsText(plan.loopSeconds))초"
    }

    /// 2.0 → "2", 1.5 → "1.5", 0.5 → "0.5", 0.333… → "0.33"
    static func secondsText(_ seconds: Double) -> String {
        let hundredths = Int((seconds * 100).rounded())
        let whole = hundredths / 100
        let frac = hundredths % 100
        if frac == 0 { return "\(whole)" }
        if frac % 10 == 0 { return "\(whole).\(frac / 10)" }
        let pad = frac < 10 ? "0" : ""
        return "\(whole).\(pad)\(frac)"
    }

    /// 단계 자·띠의 칸 비율(%): [0, 경계..., 100] 사이 폭. [10, 20, 20, 30, 20]
    public static var segmentWeights: [Int] {
        let edges = [0] + bounds + [100]
        return (0..<(edges.count - 1)).map { edges[$0 + 1] - edges[$0] }
    }

    /// 표시용 값 문자열. 모르면 "–"
    public static func percentText(_ value: Int?) -> String {
        guard let value = value else { return "–" }
        return "\(min(max(value, 0), 100))%"
    }
}
