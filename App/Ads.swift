// 광고: 구글 AdMob 배너 1개(앱 화면 맨 아래). 아일랜드·잠금 화면·위젯에는 광고가 없다(이 파일은 앱 타깃만 컴파일).
//
// 순서 (구글 공식 문서 https://developers.google.com/admob/ios/privacy , quick-start , banner/anchored-adaptive)
//   1. 앱을 켤 때마다 UMP(구글 동의 도구)에 동의 정보 갱신을 요청한다.
//   2. 동의 창이 필요한 지역(유럽 경제 지역·영국·스위스 등, AdMob 콘솔 "개인정보 보호 및 메시지"에 만든 메시지)이면
//      UMP 가 창을 띄운다. 한국 등 그 밖의 지역은 창이 뜨지 않는다.
//   3. canRequestAds 가 참이면 그때 광고 SDK 를 시작(MobileAds.shared.start)하고 배너를 요청한다.
//   4. 설정 탭에 "광고 개인정보 설정" 줄을 둔다(privacyOptionsRequirementStatus == .required 일 때만 보임).
//
// 추적 허용(ATT) 팝업은 띄우지 않는다(사용자 결정 12/2). 그러면 iOS 가 광고 식별자(IDFA)를 0 으로 주고,
// 구글은 IDFA 없이 광고를 보낸다(수익은 ATT 허용 때보다 낮을 수 있음). NSUserTrackingUsageDescription 도 넣지 않는다.
//
// 실패해도 화면이 깨지지 않게: 광고가 허용되면 배너 자리(높이)를 미리 잡고, 못 받으면 그 자리는 빈 검정으로 남는다.
// 광고 등급 상한 G(모든 연령): 앱이 4+ 등급이라(애플 지침 2.5.18 "광고는 앱 연령 등급에 맞게") SDK 시작 전에 건다.
// 동의 갱신이 실패해도(비행기 모드 등) 예전에 받은 동의로 canRequestAds 가 참이면 광고를 요청한다(구글 예제와 같음).
//
// 광고 단위 ID
//   디버그 빌드: 늘 구글 공식 테스트 배너 ID (실수로 내 광고를 눌러 계정이 정지되는 것을 막음)
//   출시 빌드:   Info.plist 의 IRAdMobBannerID = 빌드 설정 ADMOB_BANNER_ID (Config/Local.xcconfig 에 사용자가 넣음)

import GoogleMobileAds
import SwiftUI
import UIKit
import UserMessagingPlatform

enum AdConfig {
    /// 구글 공식 테스트 배너 ID (https://developers.google.com/admob/ios/test-ads)
    static let testBannerID = "ca-app-pub-3940256099942544/2435281174"
    /// 구글 공식 테스트 앱 ID 의 앞부분(게시자 번호). 이 번호면 테스트 ID 다.
    static let testPublisher = "3940256099942544"

    static var bannerID: String {
        #if DEBUG
        return testBannerID
        #else
        let value = (Bundle.main.object(forInfoDictionaryKey: "IRAdMobBannerID") as? String ?? "")
            .trimmingCharacters(in: .whitespaces)
        // 비었거나 $(...) 가 풀리지 않은 채면 테스트 ID 로(빈 ID 로 요청하면 오류만 난다)
        if value.isEmpty || value.hasPrefix("$(") { return testBannerID }
        return value
        #endif
    }
}

@MainActor
final class AdsManager: ObservableObject {
    /// 배너를 요청해도 되는지(동의 확인 + SDK 시작 뒤 true)
    @Published private(set) var canShowAds = false
    /// 설정 탭에 "광고 개인정보 설정" 줄을 보일지
    @Published private(set) var privacyOptionsRequired = false
    /// 설정 탭 "광고 상태" 한 줄(시험 광고 ID 로 만든 빌드에서만 보임). 원인 찾기용.
    @Published private(set) var diagnostic = "시작 전"

    private var prepared = false
    private var sdkStarted = false

    /// 앱이 켜질 때 한 번 부른다(SpikeApp .task).
    func prepare() async {
        guard !prepared else { return }
        prepared = true

        let parameters = RequestParameters()
        #if DEBUG
        // 유럽 동의 창을 시험하려면 아래 두 줄의 주석을 풀고, 콘솔에 찍힌 기기 해시를 넣는다(구글 문서 "Testing").
        // let debug = DebugSettings(); debug.testDeviceIdentifiers = ["콘솔의 해시"]; debug.geography = .EEA
        // parameters.debugSettings = debug
        #endif

        diagnostic = "동의 정보 확인 중"
        let updateError: Error? = await withCheckedContinuation { continuation in
            ConsentInformation.shared.requestConsentInfoUpdate(with: parameters) { error in
                continuation.resume(returning: error)
            }
        }
        if let updateError {
            SpikeLog.write("ads_consent_update_fail", String(describing: updateError))
            let ns = updateError as NSError
            diagnostic = "동의 정보 실패 · 코드 \(ns.code) · \(AdStatus.umpExplanation(ns.code)) · \(AdStatus.short(ns.localizedDescription))"
        } else {
            do {
                try await ConsentForm.loadAndPresentIfRequired(from: nil)
            } catch {
                SpikeLog.write("ads_consent_form_fail", String(describing: error))
            }
        }
        refreshConsentState()
    }

    /// 설정 탭 "광고 개인정보 설정"
    func presentPrivacyOptions() async {
        do {
            try await ConsentForm.presentPrivacyOptionsForm(from: nil)
        } catch {
            SpikeLog.write("ads_privacy_form_fail", String(describing: error))
        }
        refreshConsentState()
    }

    private func refreshConsentState() {
        let info = ConsentInformation.shared
        privacyOptionsRequired = info.privacyOptionsRequirementStatus == .required
        if info.canRequestAds {
            startSDKIfNeeded()
        }
        canShowAds = info.canRequestAds && sdkStarted
        Telemetry.setConsentOK(info.canRequestAds && info.consentStatus != .required)
        if canShowAds {
            if diagnostic == "시작 전" || diagnostic.hasPrefix("동의") { diagnostic = "SDK 시작됨 · 배너 요청 대기" }
        } else {
            diagnostic = "광고 요청 불가(동의 없음)"
        }
        SpikeLog.write("ads_state", "canRequestAds=\(info.canRequestAds) privacyOptions=\(privacyOptionsRequired)")
    }

    /// 배너 쪽(BannerContainer)에서 결과를 알린다.
    func reportBanner(_ text: String) {
        diagnostic = text
    }

    private func startSDKIfNeeded() {
        guard !sdkStarted else { return }
        sdkStarted = true
        // 4+ 앱: 모든 연령 광고만(G). AdMob 콘솔의 차단 설정(등급 G, 민감 카테고리)과 같이 건다.
        // 구글 문서 "Targeting > Ad content filtering" maxAdContentRating
        MobileAds.shared.requestConfiguration.maxAdContentRating = .general
        MobileAds.shared.start(completionHandler: nil)
        SpikeLog.write("ads_start", "banner=\(AdConfig.bannerID)")
    }
}

/// 화면 맨 아래 배너 자리.
///
/// 배치 근거 (변호사·개인정보 점검 12/2 지적 반영)
///   구글 "Discouraged banner implementations" https://support.google.com/admob/answer/6275345 :
///     배너를 버튼·메뉴 같은 누르는 요소 "바로 옆"에 두지 말 것(실수 클릭의 가장 큰 원인). 간격 수치는 정하지 않음.
///   구글 "Ad separated from interactive elements" https://support.google.com/admob/answer/6275335 :
///     화면 위나 아래에 앱 내용과 떨어진 광고 전용 자리를 두고, 경계를 쓰면 눌리지 않는 경계로.
/// 그래서
///   - 탭 막대와 배너 사이에 눌리지 않는 띠(adGap, 12pt)와 1px 선을 둔다. 띠를 눌러도 아무 일도 없다.
///   - 광고가 허용되면(동의 확인 뒤) 광고를 받기 전에도 자리 높이를 미리 잡는다(받는 순간 화면이 밀리며
///     탭 막대 자리에 광고가 끼어드는 일을 막는다). 받기에 실패하면 빈 검정 자리로 남는다(화면은 깨지지 않음).
///   - 광고가 허용되지 않으면(유럽에서 동의 전 등) 자리 높이 0.
///   - 배너는 내용 위에 떠 있지 않고 VStack 의 한 칸이라 스크롤과 함께 움직이지 않는다.
struct AdBannerSlot: View {
    @ObservedObject var ads: AdsManager
    @State private var width: CGFloat = 0
    @State private var loaded = false
    /// 적응형 배너가 "화면에 맞지 않음"으로 거절되면(12/3 iPhone Duo) 표준 320×50 으로 바꿔 다시 요청한다
    @State private var useFallback = false

    /// 탭 막대와 배너 사이 눌리지 않는 띠(pt). 구글은 수치를 정하지 않아 팀 기준(8pt 이상)보다 넉넉히 20(12/3 사용자 확인 뒤 12에서 늘림).
    static let adGap: CGFloat = 20

    /// 지금 창이 놓인 화면의 폭(pt)
    static var screenWidth: CGFloat {
        UIApplication.shared.connectedScenes
            .compactMap { ($0 as? UIWindowScene)?.screen.bounds.width }
            .first ?? 390
    }

    var body: some View {
        // 폭은 화면 폭과 400pt 중 작은 값으로 제한한다(아주 넓은 기기에서 적응형 높이가 커져 거절되는 것을 막음)
        let usable = min(width, Self.screenWidth, 400)
        let size = useFallback ? AdSizeBanner : currentOrientationAnchoredAdaptiveBanner(width: max(usable, 1))
        let active = ads.canShowAds && width > 0
        // 광고를 실제로 받은 뒤에만 자리를 연다(12/3: iPhone Duo 에서 빈 자리가 화면 아래를 가렸다).
        // 받기 전에는 BannerView 를 원래 크기로 두되 높이 0 으로 접어 잘라, 앱 내용을 가리지 않는다.
        let open = active && loaded
        VStack(spacing: 0) {
            if open {
                Rectangle()
                    .fill(IR.hairline)
                    .frame(height: 0.5)
                Color.clear
                    .frame(height: Self.adGap)
                    .contentShape(Rectangle())
                    .onTapGesture {}   // 눌러도 아무 일도 안 일어나게(아래 광고로 눌림이 새지 않게)
                    .accessibilityHidden(true)
            }
            ZStack {
                if active {
                    BannerContainer(adSize: size, loaded: $loaded,
                                    onStatus: { ads.reportBanner("\($0) · 슬롯 \(Int(width))pt · 화면 \(Int(Self.screenWidth))pt\(useFallback ? " · 표준 크기" : "")") },
                                    onFail: { if !useFallback { useFallback = true } })
                        .frame(width: size.size.width, height: size.size.height)
                        .opacity(loaded ? 1 : 0)
                }
            }
            .frame(maxWidth: .infinity)
            .frame(height: open ? size.size.height : 0, alignment: .top)
            .clipped()
        }
        .background(IR.background)
        .background {
            GeometryReader { proxy in
                Color.clear
                    .onAppear { width = proxy.size.width }
                    .onChange(of: proxy.size.width) { _, newWidth in width = newWidth }
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("광고")
    }
}

/// BannerView(UIKit)를 SwiftUI 에 넣는 틀. 구글 SwiftUI 예제(BannerContentView.swift)와 같은 구조.
private struct BannerContainer: UIViewRepresentable {
    let adSize: AdSize
    @Binding var loaded: Bool
    let onStatus: (String) -> Void
    let onFail: () -> Void

    func makeUIView(context: Context) -> BannerView {
        let banner = BannerView(adSize: adSize)
        banner.adUnitID = AdConfig.bannerID
        banner.delegate = context.coordinator
        banner.load(Request())
        DispatchQueue.main.async { onStatus("배너 요청 중 · 폭 \(Int(adSize.size.width))pt") }
        return banner
    }

    func updateUIView(_ uiView: BannerView, context: Context) {
        // 폭이 바뀌면(가로·세로 회전은 막아 뒀지만 대비) 새 크기로 다시 받는다
        if uiView.adSize.size.width != adSize.size.width {
            uiView.adSize = adSize
            uiView.load(Request())
        }
    }

    func makeCoordinator() -> Coordinator {
        Coordinator(loaded: $loaded, onStatus: onStatus, onFail: onFail)
    }

    final class Coordinator: NSObject, BannerViewDelegate {
        var loaded: Binding<Bool>
        let onStatus: (String) -> Void
        let onFail: () -> Void

        init(loaded: Binding<Bool>, onStatus: @escaping (String) -> Void, onFail: @escaping () -> Void) {
            self.loaded = loaded
            self.onStatus = onStatus
            self.onFail = onFail
        }

        func bannerViewDidReceiveAd(_ bannerView: BannerView) {
            loaded.wrappedValue = true
            onStatus("광고 받음 · \(Int(bannerView.adSize.size.width))×\(Int(bannerView.adSize.size.height))pt")
        }

        func bannerView(_ bannerView: BannerView, didFailToReceiveAdWithError error: Error) {
            // 못 받으면 배너를 투명으로 두고 자리(높이)는 그대로 둔다. 앱 화면은 밀리지도 깨지지도 않는다.
            // 뒤에 SDK 가 다시 받아 오면(자동 새로고침) didReceiveAd 로 자리가 열린다. 첫 요청 실패 뒤에도 SDK 가
            // 다시 시도하는지는 확인 못 함. 안 되면 다음에 앱을 열 때(뷰를 새로 만들 때) 다시 요청한다.
            loaded.wrappedValue = false
            SpikeLog.write("ads_banner_fail", error.localizedDescription)
            let ns = error as NSError
            let explain = AdStatus.isGoogleAdsDomain(ns.domain) ? AdStatus.gadExplanation(ns.code) : ns.domain
            onStatus("광고 실패 · 코드 \(ns.code) · \(explain) · \(AdStatus.short(ns.localizedDescription))")
            // 크기 문제(코드 0)이면 표준 크기로 한 번 더. 같은 크기를 되풀이하지 않는다.
            if ns.code == 0 { onFail() }
        }
    }
}
