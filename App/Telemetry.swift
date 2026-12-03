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
//   - 사용자가 첫 실행 질문(또는 설정 "사용 통계 보내기")에서 허락했고, 광고 동의 도구(UMP)가 허용(canRequestAds 이고
//     동의 필요 상태가 아님)했을 때만 켠다. 한쪽이라도 거부하면 끈다(변호사·개인정보 점검 12/3).
//   - 광고 식별자(IDFA)는 쓰지 않는다: 광고 관련 동의 값은 모두 거부, IDFV 수집 끔(project.yml Info.plist 키),
//     링크는 IDFA 지원이 없는 FirebaseAnalyticsCore.
//   - 추적 허용(ATT) 팝업은 띄우지 않는다.

import FirebaseAnalytics
import FirebaseCore
import Foundation

@MainActor
enum Telemetry {
    /// 사용자가 고른 값(첫 실행 질문 또는 설정). 안 물었으면 false.
    private static var optIn = false
    /// 광고 동의 도구가 허용한 상태(동의가 필요한데 아직 안 정해졌으면 false)
    private static var consentOK = false
    private static var active = false

    /// 설정 파일이 번들에 있는지(없으면 통계는 꺼진 채, 질문도 하지 않는다)
    static var isAvailable: Bool {
        Bundle.main.path(forResource: "GoogleService-Info", ofType: "plist") != nil
    }

    static func setUserChoice(_ on: Bool) {
        optIn = on
        update()
    }

    static func setConsentOK(_ ok: Bool) {
        consentOK = ok
        update()
    }

    /// 켜기: 사용자 동의 + 광고 동의 도구 허용 둘 다 있을 때만. 하나라도 빠지면 끈다.
    private static func update() {
        guard isAvailable else { return }
        let enabled = optIn && consentOK
        if enabled, FirebaseApp.app() == nil {
            FirebaseApp.configure()
        }
        if FirebaseApp.app() != nil {
            Analytics.setConsent([
                .analyticsStorage: enabled ? .granted : .denied,
                .adStorage: .denied,
                .adUserData: .denied,
                .adPersonalization: .denied,
            ])
            Analytics.setAnalyticsCollectionEnabled(enabled)
        }
        active = enabled
    }

    static func log(_ name: String, _ parameters: [String: Any]? = nil) {
        guard active else { return }
        Analytics.logEvent(name, parameters: parameters)
    }
}
