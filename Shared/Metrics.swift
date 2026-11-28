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
    /// 단계 경계(%). 0~9 쉼, 10~49 보통, 50~79 빠름, 80~100 최고. 디자인 스펙 1절·5절과 같다.
    public static let bounds = [10, 50, 80]

    /// 0~100 값 → 단계(0 쉼, 1 보통, 2 빠름, 3 최고). 값을 모르면(nil) 보통.
    public static func tier(forPercent value: Int?) -> Int {
        guard let value = value else { return 1 }
        var tier = 0
        for bound in bounds where value >= bound {
            tier += 1
        }
        return tier
    }

    /// 단계 이름
    public static func name(_ tier: Int) -> String {
        ["쉼", "보통", "빠름", "최고"][FrameSchedule.clampTier(tier)]
    }

    /// "보통 · 한 바퀴 1초" 같은 한 줄
    public static func label(_ tier: Int) -> String {
        let plan = FrameSchedule.plan(tier: tier)
        let seconds: String
        switch plan.tier {
        case 0: seconds = "2초"
        case 1: seconds = "1초"
        case 2: seconds = "0.5초"
        default: seconds = "0.33초"
        }
        return "\(name(plan.tier)) · 한 바퀴 \(seconds)"
    }

    /// 표시용 값 문자열. 모르면 "–"
    public static func percentText(_ value: Int?) -> String {
        guard let value = value else { return "–" }
        return "\(min(max(value, 0), 100))%"
    }
}
