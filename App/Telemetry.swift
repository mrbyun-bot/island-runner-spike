// 사용 통계: 구글 애널리틱스(파이어베이스). 앱 타깃만 컴파일한다(아일랜드·위젯 확장에는 넣지 않음).
//
// 무엇을 세나(이름과 값만, 사용자 식별 정보 없음)
//   color_changed(color)      몸색을 바꿈 — 유료 색 상품을 정할 근거
//   basis_changed(metric)     기준 지표를 바꿈
//   lock_card_toggled(on)     잠금 화면 카드를 켜거나 끔
//   activity_started / activity_stopped
//   그 밖에 SDK 가 자동으로 세는 것(앱 열림·세션·기기 종류 등)
//
// 지키는 것
//   - GoogleService-Info.plist 가 번들에 없으면 아무것도 하지 않는다(빌드에 파일을 넣을 때만 켜짐).
//   - 광고 동의 도구(UMP)에서 canRequestAds 가 참이 된 뒤에만 시작한다(AdsManager 가 부름).
//   - 광고 식별자(IDFA)는 쓰지 않는다: 광고 관련 동의 값은 모두 거부, IDFV 수집 끔(project.yml Info.plist 키),
//     링크는 IDFA 지원이 없는 FirebaseAnalyticsCore.
//   - 추적 허용(ATT) 팝업은 띄우지 않는다.

import FirebaseAnalytics
import FirebaseCore
import Foundation

@MainActor
enum Telemetry {
    private static var started = false

    /// 설정 파일이 번들에 있는지(없으면 통계는 꺼진 채)
    static var isAvailable: Bool {
        Bundle.main.path(forResource: "GoogleService-Info", ofType: "plist") != nil
    }

    /// 동의가 확인된 뒤 한 번 부른다.
    static func startIfAllowed() {
        guard !started, isAvailable else { return }
        started = true
        if FirebaseApp.app() == nil {
            FirebaseApp.configure()
        }
        Analytics.setConsent([
            .analyticsStorage: .granted,
            .adStorage: .denied,
            .adUserData: .denied,
            .adPersonalization: .denied,
        ])
        Analytics.setAnalyticsCollectionEnabled(true)
    }

    static func log(_ name: String, _ parameters: [String: Any]? = nil) {
        guard started else { return }
        Analytics.logEvent(name, parameters: parameters)
    }
}
