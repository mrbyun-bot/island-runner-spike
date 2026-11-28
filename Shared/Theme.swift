// 색. 디자인 토큰(design-round1 브랜치 design/tokens.md) 그대로. 앱과 위젯 확장이 같이 쓴다.
// 방향 "검정 무대 + 계기판": 색은 검정(무대), CPU 주황 #FF9F0A, 뼈색 #F4F1EA 셋. 배터리 초록·빨강은 배터리 값에만.
// Asset 카탈로그 대신 코드로 다크/라이트 두 값을 둔다(UIColor dynamicProvider, iOS 13+).
// 그라데이션·그림자는 쓰지 않는다.

import SwiftUI
import UIKit

public enum IR {
    static func hex(_ value: UInt32) -> UIColor {
        UIColor(red: CGFloat((value >> 16) & 0xFF) / 255,
                green: CGFloat((value >> 8) & 0xFF) / 255,
                blue: CGFloat(value & 0xFF) / 255,
                alpha: 1)
    }

    static func dynamic(dark: UInt32, light: UInt32) -> Color {
        let d = hex(dark)
        let l = hex(light)
        return Color(uiColor: UIColor { traits in traits.userInterfaceStyle == .dark ? d : l })
    }

    public static let background = dynamic(dark: 0x000000, light: 0xF2F2F2)
    public static let surface = dynamic(dark: 0x161616, light: 0xFFFFFF)
    public static let surface2 = dynamic(dark: 0x222222, light: 0xE6E6E6)
    public static let hairline = dynamic(dark: 0x2E2E2E, light: 0xD4D4D4)
    public static let text1 = dynamic(dark: 0xF4F1EA, light: 0x111111)
    public static let text2 = dynamic(dark: 0xA39F97, light: 0x55524D)
    public static let text3 = dynamic(dark: 0x8A867F, light: 0x6B6862)
    /// 바탕 위 주황 글자(라이트에서는 #FF9F0A 가 흰 바탕 2.06:1 이라 어두운 주황)
    public static let accentText = dynamic(dark: 0xFF9F0A, light: 0xA34A00)
    public static let memory = dynamic(dark: 0xF4F1EA, light: 0x111111)
    public static let battery = dynamic(dark: 0x30D158, light: 0x248A3D)
    public static let batteryLow = dynamic(dark: 0xFF453A, light: 0xD70015)

    // 모드와 상관없이 같은 색 (무대·채움)
    public static let stage = Color.black
    public static let accent = Color(uiColor: hex(0xFF9F0A))
    public static let accentInk = Color.black
    /// 무대 안 글자(뼈색)·보조 글자. 무대는 늘 검정이라 다크 값 고정.
    public static let stageText = Color(uiColor: hex(0xF4F1EA))
    public static let stageText2 = Color(uiColor: hex(0xA39F97))
    public static let stageText3 = Color(uiColor: hex(0x8A867F))
    public static let stageEdge = Color(uiColor: hex(0x2E2E2E))
    public static let stageBattery = Color(uiColor: hex(0x30D158))
    public static let stageBatteryLow = Color(uiColor: hex(0xFF453A))

    /// 검정 무대 위에서 지표 숫자 색 (숫자 색 = 지표 색: CPU 주황, 메모리 뼈색, 배터리 초록, 20% 이하 빨강)
    public static func stageColor(for metric: MetricKind, value: Int?) -> Color {
        switch metric {
        case .cpu: return accent
        case .ram: return stageText
        case .battery:
            if let v = value, v <= 20 { return stageBatteryLow }
            return stageBattery
        }
    }

    /// 화면 바탕(다크/라이트) 위 지표 숫자 색
    public static func color(for metric: MetricKind, value: Int?) -> Color {
        switch metric {
        case .cpu: return accentText
        case .ram: return text1
        case .battery:
            if let v = value, v <= 20 { return batteryLow }
            return battery
        }
    }
}
