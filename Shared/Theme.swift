// 색. 디자인 토큰(design-round1 브랜치 design/tokens.md) 그대로. 앱과 위젯 확장이 같이 쓴다.
// 방향 G안 "LCD 시계": 검정 무대 위 액정색 값, 누르는 곳만 빨강(accent).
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

    // G안 "LCD 시계"(2026-12-03 사용자 선택): 회녹 액정색 + 먹 글자, 색은 빨간 누르는 곳 하나뿐.
    // 값(CPU·메모리·배터리)은 모두 같은 액정색, 지표 구분은 이름 글자와 막대 모양으로 한다.
    public static let background = dynamic(dark: 0x121411, light: 0xC7CEBD)
    public static let surface = dynamic(dark: 0x1B1E19, light: 0xD6DCCD)
    public static let surface2 = dynamic(dark: 0x2A2E26, light: 0xB2BAA6)
    public static let hairline = dynamic(dark: 0x343930, light: 0xA6AE99)
    public static let text1 = dynamic(dark: 0xC9D1BC, light: 0x141811)
    public static let text2 = dynamic(dark: 0x9CA493, light: 0x353B2E)
    public static let text3 = dynamic(dark: 0x858D7C, light: 0x41483A)
    /// 바탕 위 강조 글자. G안은 색 대신 액정색(text1)을 쓴다. 빨강은 누르는 곳(accent)만.
    public static let accentText = text1
    public static let memory = text1
    public static let battery = text1
    /// 배터리 20% 이하는 색이 아니라 "반전 칸"(MetricCell)으로 보인다. 색 값은 같다.
    public static let batteryLow = text1

    // 모드와 상관없이 같은 색 (무대·채움)
    public static let stage = Color.black
    public static let accent = dynamic(dark: 0xF0604F, light: 0xB8261A)
    public static let accentInk = dynamic(dark: 0x121411, light: 0xFFFFFF)
    /// 검정 무대 위 값 색(액정색). CPU·메모리·배터리 모두 같다.
    public static let stageLCD = Color(uiColor: hex(0xC9D1BC))
    /// 무대 안 글자(뼈색)·보조 글자. 무대는 늘 검정이라 다크 값 고정.
    public static let stageText = Color(uiColor: hex(0xF4F1EA))
    public static let stageText2 = Color(uiColor: hex(0xA39F97))
    public static let stageText3 = Color(uiColor: hex(0x8A867F))
    public static let stageEdge = Color(uiColor: hex(0x2E2E2E))
    public static let stageBattery = Color(uiColor: hex(0x30D158))
    public static let stageBatteryLow = Color(uiColor: hex(0xFF453A))

    /// 검정 무대 위에서 지표 숫자 색 (숫자 색 = 지표 색: CPU 주황, 메모리 뼈색, 배터리 초록, 20% 이하 빨강)
    public static func stageColor(for metric: MetricKind, value: Int?) -> Color {
        stageLCD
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
