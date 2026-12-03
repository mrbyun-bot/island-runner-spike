// 광고 상태와 진단 문구(순수 코드, 광고 SDK 를 import 하지 않는다). 단위 테스트가 이 파일만 같이 컴파일한다(project.yml SpikeTests).
//
// 설정 탭 맨 아래 "광고 상태" 한 줄은 시험 광고 ID 로 만든 빌드(TestFlight 시험판, 개발 빌드)에서만 보인다.
// 실제 AdMob ID 로 만든 앱스토어 제출용 빌드에서는 숨는다. 따로 켜고 끄는 빌드 설정을 두지 않고
// Info.plist 에 들어간 광고 ID(GADApplicationIdentifier, IRAdMobBannerID)가 구글 테스트 ID 인지로 가른다.
// 그래서 Local.xcconfig 에 실제 ID 를 넣는 순간 자동으로 사라지고, 사용자가 따로 바꿀 설정이 없다.

import Foundation

enum AdStatus: Equatable {
    /// 앱이 막 켜짐(아직 아무것도 안 함)
    case idle
    /// UMP 동의 정보 갱신 중
    case consentChecking
    /// 동의 정보 갱신 실패(네트워크 등). 예전 동의가 없으면 광고를 요청할 수 없다.
    case consentUpdateFailed(code: Int, message: String)
    /// 동의 창이 필요한데 아직 동의를 받지 못함(유럽 등)
    case consentRequired
    /// 동의 창은 끝났지만 광고 요청이 허용되지 않음(거부 등)
    case consentDenied
    /// 광고 SDK 초기화 중(MobileAds.start 완료 대기)
    case sdkStarting
    /// 배너 요청 중(폭 pt)
    case requesting(width: Int)
    /// 광고 받음(배너 크기 pt)
    case loaded(width: Int, height: Int)
    /// 광고 요청 실패. hadAd 가 참이면 예전에 받은 광고가 그대로 보이는 중(새로고침 실패).
    case failed(domain: String, code: Int, message: String, hadAd: Bool)

    /// 설정 탭에 보일 한 줄
    var diagnosticText: String {
        switch self {
        case .idle:
            return "시작 전"
        case .consentChecking:
            return "동의 정보 확인 중"
        case let .consentUpdateFailed(code, message):
            return "동의 정보 실패 · 코드 \(code) · \(AdStatus.umpExplanation(code)) · \(AdStatus.short(message))"
        case .consentRequired:
            return "동의 대기(동의 창 응답 전)"
        case .consentDenied:
            return "동의 거부 · 광고 요청 안 함"
        case .sdkStarting:
            return "초기화 중"
        case let .requesting(width):
            return "요청 중 · 폭 \(width)"
        case let .loaded(width, height):
            return "성공 · \(width)×\(height)"
        case let .failed(domain, code, message, hadAd):
            let head = hadAd ? "새로고침 실패(이전 광고 유지)" : "실패"
            let explain = AdStatus.isGoogleAdsDomain(domain) ? AdStatus.gadExplanation(code) : domain
            return "\(head) · 코드 \(code) · \(explain) · \(AdStatus.short(message))"
        }
    }

    /// 구글 광고 SDK 오류인지(GADErrorDomain). 구글 문서의 오류 예시가 "Error Domain=com.google.admob Code=1" 이다.
    /// 헤더에는 상수 이름만 있고 값이 없어(GADRequestError.h) 이름에 google 이 들어가면 구글 오류로 본다.
    /// 아니면 영역 이름(예: NSURLErrorDomain)을 그대로 보인다.
    static func isGoogleAdsDomain(_ domain: String) -> Bool {
        domain == "com.google.admob" || domain.lowercased().contains("google")
    }

    /// 구글 광고 오류 코드 한 줄 설명. 코드 값은 SDK 13.12.0 헤더 GADRequestError.h 의 GADErrorCode.
    static func gadExplanation(_ code: Int) -> String {
        switch code {
        case 0: return "잘못된 요청(광고 단위 ID·앱 ID 확인)"
        case 1: return "보낼 광고 없음(no fill)"
        case 2: return "네트워크 오류(광고 차단 앱·DNS·VPN 확인)"
        case 3: return "광고 서버 오류"
        case 4: return "iOS 버전 낮음"
        case 5: return "시간 초과"
        case 7, 8, 10: return "미디에이션 오류"
        case 11: return "SDK 내부 오류"
        case 12: return "잘못된 값(광고 크기 등)"
        case 19: return "이미 쓴 광고 객체"
        case 20: return "앱 ID 없음(Info.plist GADApplicationIdentifier)"
        case 21: return "잘못된 광고 응답"
        default: return "알 수 없는 오류"
        }
    }

    /// 구글 동의 도구(UMP) 오류 코드 한 줄 설명. SDK 3.1.0 헤더 UMPError.h
    static func umpExplanation(_ code: Int) -> String {
        switch code {
        case 1: return "UMP 내부 오류"
        case 2: return "앱 ID 가 잘못됨"
        case 3: return "네트워크 오류"
        case 4: return "잘못된 사용"
        case 5: return "동의 창 내부 오류"
        case 6: return "동의 창 이미 사용됨"
        case 7: return "동의 창 없음"
        case 8: return "동의 창 시간 초과"
        default: return "알 수 없는 오류"
        }
    }

    /// 오류 문장이 길면 앞부분만(한 줄에 들어가게)
    static func short(_ message: String, limit: Int = 240) -> String {
        let flat = message.replacingOccurrences(of: "\n", with: " ").trimmingCharacters(in: .whitespaces)
        if flat.count <= limit { return flat }
        return String(flat.prefix(limit)) + "…"
    }

    /// 광고 자리(높이)를 차지해야 하는지. 광고를 실제로 받았을 때만(받은 광고가 남아 있는 새로고침 실패 포함).
    var hasAd: Bool {
        switch self {
        case .loaded: return true
        case let .failed(_, _, _, hadAd): return hadAd
        default: return false
        }
    }

    /// 앱이 다시 앞으로 왔을 때 다시 시도할 만한 상태인지
    var shouldRetryOnForeground: Bool {
        switch self {
        case .consentUpdateFailed: return true
        case let .failed(_, _, _, hadAd): return !hadAd
        default: return false
        }
    }
}

enum AdDiagnostics {
    /// 구글 공식 테스트 ID 의 게시자 번호(https://developers.google.com/admob/ios/test-ads)
    static let testPublisher = "3940256099942544"

    /// 진단 줄을 보일지. 디버그 빌드는 늘, 출시 빌드는 앱 ID 나 배너 ID 가 테스트 ID 일 때만.
    /// - appID: Info.plist GADApplicationIdentifier, bannerID: 실제로 요청에 쓰는 배너 ID
    static func shouldShow(isDebug: Bool, appID: String?, bannerID: String) -> Bool {
        if isDebug { return true }
        let app = appID ?? ""
        // 앱 ID 가 비었거나 $(...) 가 안 풀린 이상한 빌드도 보이게 한다(원인 찾기용)
        if app.isEmpty || app.hasPrefix("$(") { return true }
        return app.contains(testPublisher) || bannerID.contains(testPublisher)
    }
}
