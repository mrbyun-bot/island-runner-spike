// 설정 탭: 아일랜드·위젯이 따르는 값(CPU/메모리/배터리), 아일랜드 8시간 안내, 광고 개인정보(필요한 지역만), 정보·문의, (디버그 빌드만) 개발 구역.
// 디자인: design-round1 브랜치 design/spec-for-dev.md 3절, screens/settings-dark.png
// 디자인은 "배터리 기본"이었으나 사용자 결정(11/29)으로 CPU 기본, 세 가지 중 고름.

import SwiftUI
import UIKit

struct SettingsView: View {
    @ObservedObject var model: RunnerModel
    @ObservedObject var activity: ActivityController
    @ObservedObject var ads: AdsManager
    /// 버전 줄을 1.5초 길게 누르면 광고 진단 줄이 나타난다(출시판에서 광고가 안 나올 때 원인을 보려는 숨은 기능)
    @State private var showHiddenAdDiagnostics = false

    /// "광고 상태" 줄을 보일지: 개발 중(디버그) 빌드에서만. 12/3 광고가 정상으로 나오는 것을 확인해
    /// TestFlight 시험판에서도 숨겼다. 광고가 다시 안 나올 때 보려면 workflow 의 debug_bounds 처럼 별도 옵션을 만든다.
    static var showAdDiagnostics: Bool {
        #if DEBUG
        return true
        #else
        return false
        #endif
    }

    /// 광고 ID 요약: 끝 4자리만 보여 준다(AdMob 화면과 눈으로 맞춰 보는 용도, 전체 값은 노출하지 않음)
    static var adIDSummary: String {
        let app = Bundle.main.object(forInfoDictionaryKey: "GADApplicationIdentifier") as? String ?? ""
        let banner = AdConfig.bannerID
        let isTest = app.contains(AdConfig.testPublisher) || banner.contains(AdConfig.testPublisher)
        return "앱 ID …\(String(app.suffix(4))) · 광고 단위 …\(String(banner.suffix(4))) · \(isTest ? "시험 ID" : "실제 ID")"
    }

    /// 개인정보 처리방침·문의 페이지 (GitHub Pages, 12/2)
    static let privacyURL = URL(string: "https://mrbyun-bot.github.io/island-runner-spike/privacy.html")!
    static let supportURL = URL(string: "https://mrbyun-bot.github.io/island-runner-spike/support.html")!

    var body: some View {
        Form {
            Section {
                ForEach(MetricKind.allCases) { metric in
                    Button {
                        Task { await model.setBasis(metric) }
                    } label: {
                        HStack {
                            Text(rowTitle(metric))
                                .foregroundStyle(IR.text1)
                            Spacer()
                            if metric == model.basis {
                                Image(systemName: "checkmark")
                                    .font(.body.weight(.semibold))
                                    .foregroundStyle(IR.accentText)
                            }
                        }
                        .contentShape(Rectangle())
                    }
                    .accessibilityAddTraits(metric == model.basis ? .isSelected : [])
                }
            } header: {
                Text("아일랜드·잠금 화면이 따르는 값")
            } footer: {
                Text("앱이 뒤에 있거나 닫혀 있으면 iOS가 앱을 재워서 CPU·메모리를 잴 수 없습니다. 그때 아일랜드에는 마지막으로 잰 값과 그 시각이 남고, 캐릭터는 그 값의 속도로 계속 달립니다. 앱을 열면 다시 1초마다 잽니다.")
            }

            Section {
                HStack {
                    Text("상태")
                    Spacer()
                    Text(activityStatus)
                        .foregroundStyle(IR.text2)
                }
                if let saved = model.lastSaved {
                    HStack {
                        Text("마지막 측정")
                        Spacer()
                        HStack(spacing: 0) {
                            Text("\(saved.metric.title) \(SpeedRule.percentText(saved.value)) · ")
                            Text(saved.at, style: .time)
                        }
                        .foregroundStyle(IR.text2)
                    }
                }
            } header: {
                Text("다이내믹 아일랜드")
            } footer: {
                Text("iOS는 아일랜드를 최대 8시간 띄우고 내립니다. 8시간이 지나 내려간 뒤 앱을 열면 자동으로 다시 켭니다. 30분 안쪽으로 남았을 때 앱을 열어도 새로 켭니다.")
            }

            // 잠금 화면 카드(기본 켜짐, 얇은 한 줄). 끄면 거의 안 보이는 얇은 줄로 줄인다(애플은 카드를 완전히 없애는 방법을 주지 않는다).
            Section {
                Toggle("잠금 화면에 카드 보이기", isOn: Binding(
                    get: { model.showLockCard },
                    set: { value in Task { await model.setShowLockCard(value) } }))
                    .tint(IR.accent)
                    .foregroundStyle(IR.text1)
                if let url = URL(string: UIApplication.openSettingsURLString) {
                    linkRow("iPhone 설정에서 실시간 현황 끄기", url)
                }
            } header: {
                Text("잠금 화면")
            } footer: {
                Text("잠금 화면에 얇은 한 줄로 러너와 지금 값이 나옵니다. 위 스위치를 끄면 그 줄이 거의 보이지 않게 줄어들고, 다이내믹 아일랜드에는 그대로 나옵니다. 카드를 완전히 없애는 방법은 애플이 앱에 주지 않습니다. 아이폰 설정 > 아일랜드 러너 > 실시간 현황을 끄면 카드와 아일랜드가 모두 사라집니다.")
            }

            // 사용 통계(구글 애널리틱스). 설정 파일이 들어간 빌드에서만 보인다.
            if Telemetry.isAvailable {
                Section {
                    Toggle("사용 통계 보내기", isOn: Binding(
                        get: { model.statsChoice ?? false },
                        set: { model.setStatsChoice($0) }))
                        .tint(IR.accent)
                        .foregroundStyle(IR.text1)
                } header: {
                    Text("사용 통계")
                } footer: {
                    Text("몸색·기준 지표를 바꿨는지 같은 사용 기록과 기기 종류가 구글 애널리틱스로 전송됩니다. CPU 측정값·이름·위치는 보내지 않습니다. 끄면 바로 보내기를 멈춥니다.")
                }
            }

            // 유럽 등 동의가 필요한 지역에서만 보인다(구글 UMP 가 정함). 한국에서는 보이지 않는다.
            if ads.privacyOptionsRequired {
                Section {
                    Button("광고 개인정보 설정") {
                        Task { await ads.presentPrivacyOptions() }
                    }
                    .foregroundStyle(IR.text1)
                } header: {
                    Text("광고")
                } footer: {
                    Text("맞춤 광고 동의를 바꿀 수 있습니다.")
                }
            }

            // 시험 광고 ID 로 만든 빌드(TestFlight 시험판·개발 빌드)에서만 보인다. 실제 광고 ID 빌드에서는 숨는다.
            if Self.showAdDiagnostics || showHiddenAdDiagnostics {
                Section {
                    Text(Self.adIDSummary)
                        .font(.footnote)
                        .foregroundStyle(IR.text3)
                    Text(ads.diagnostic)
                        .font(.footnote)
                        .foregroundStyle(IR.text2)
                        .lineLimit(nil)
                        .fixedSize(horizontal: false, vertical: true)
                        .textSelection(.enabled)
                } header: {
                    Text("광고 상태")
                }
            }

            Section {
                HStack {
                    Text("버전")
                    Spacer()
                    Text(versionText)
                        .foregroundStyle(IR.text2)
                }
                .contentShape(Rectangle())
                .onLongPressGesture(minimumDuration: 1.5) { showHiddenAdDiagnostics.toggle() }
                // 외부 브라우저(사파리)로 연다. 애플 지침 5.1.1(i): 처리방침 링크를 앱 안 쉽게 찾는 곳에.
                // 사이트는 gh-pages 브랜치(변호사·개인정보 담당 관리, docs/team/2026-12-02-launch/2-legal-privacy.md)
                linkRow("개인정보 처리방침", Self.privacyURL)
                linkRow("문의", Self.supportURL)
            } header: {
                Text("정보")
            } footer: {
                Text("화면 아래 광고는 구글 AdMob 이 보여 줍니다. 아일랜드와 잠금 화면에는 광고가 없습니다.")
            }

            #if DEBUG
            DevSection(model: model, activity: activity)
            #endif
        }
        .scrollContentBackground(.hidden)
        .background(IR.background)
        .navigationTitle("설정")
        .navigationBarTitleDisplayMode(.large)
    }

    /// 누르면 사파리로 여는 줄. Link 는 앱 밖 기본 브라우저로 연다.
    private func linkRow(_ title: String, _ url: URL) -> some View {
        Link(destination: url) {
            HStack {
                Text(title)
                    .foregroundStyle(IR.text1)
                Spacer()
                Image(systemName: "arrow.up.right")
                    .font(.footnote.weight(.semibold))
                    .foregroundStyle(IR.text3)
            }
        }
        .accessibilityHint("사파리에서 열림")
    }

    private func rowTitle(_ metric: MetricKind) -> String {
        switch metric {
        case .cpu: return "CPU 사용률"
        case .ram: return "메모리 사용률"
        case .battery: return "배터리 잔량"
        }
    }

    private var activityStatus: String {
        guard activity.activitiesEnabled else { return "iPhone 설정에서 꺼짐" }
        guard activity.isRunning else { return "꺼져 있음" }
        if let endsAt = model.activityEndsAt {
            return "\(remainingText(until: endsAt)) 남음"
        }
        return "달리는 중"
    }

    private var versionText: String {
        let info = Bundle.main.infoDictionary
        let version = info?["CFBundleShortVersionString"] as? String ?? "?"
        let build = info?["CFBundleVersion"] as? String ?? "?"
        return "\(version) (\(build))"
    }
}

#if DEBUG
/// 개발 구역: 예전 시험 화면의 단계 버튼·표시 방식·시험용 그림·모두 종료. 디버그 빌드에서만 보인다.
struct DevSection: View {
    @ObservedObject var model: RunnerModel
    @ObservedObject var activity: ActivityController

    var body: some View {
        Section {
            Picker("단계", selection: tierBinding) {
                Text("자동").tag(-1)
                ForEach(0..<FrameSchedule.tiers.count, id: \.self) { i in
                    Text(SpeedRule.name(i)).tag(i)
                }
            }
            Picker("표시 방식", selection: modeBinding) {
                ForEach(SpikeConstants.modes, id: \.self) { mode in
                    Text(mode).tag(mode)
                }
            }
            Picker("시험용 그림", selection: artBinding) {
                Text("고른 캐릭터").tag("")
                ForEach(ArtSet.devArts, id: \.self) { art in
                    Text(art).tag(art)
                }
                ForEach(CharacterCatalog.all.filter { !$0.isFree }) { character in
                    Text("\(character.name)(잠김)").tag(character.id)
                }
            }
            Button("Live Activity 모두 종료") {
                Task { await model.stopActivity() }
            }
            Text("상태: \(activity.status) · 그림 \(model.effectiveArt) · 방식 \(model.mode)")
                .font(.footnote)
                .foregroundStyle(IR.text2)
        } header: {
            Text("개발")
        } footer: {
            Text("디버그 빌드에서만 보입니다. 실행 인자 -autostart -art -mode -speedTier 와 주소 islandrunner://tier/N 도 그대로 됩니다.")
        }
    }

    private var tierBinding: Binding<Int> {
        Binding(get: { model.manualTier ?? -1 },
                set: { value in Task { await model.setManualTier(value < 0 ? nil : value) } })
    }

    private var modeBinding: Binding<String> {
        Binding(get: { model.mode },
                set: { value in Task { await model.setMode(value) } })
    }

    private var artBinding: Binding<String> {
        Binding(get: { model.devArt ?? "" },
                set: { value in Task { await model.setDevArt(value.isEmpty ? nil : value) } })
    }
}
#endif

/// G2 교정 화면: 화면 전체가 hz 마다 검정·흰색으로 바뀐다(8Hz 면 초당 8번 변화).
/// 앱 안이라 TimelineView 가 제대로 돈다. 녹화 영상에서 변화율이 8±0.8 이면 녹화가 믿을 만하다.
struct CalibrationView: View {
    let hz: Double

    var body: some View {
        TimelineView(.animation) { context in
            let phase = Int(floor(context.date.timeIntervalSince1970 * hz))
            (phase % 2 == 0 ? Color.black : Color.white)
                .ignoresSafeArea()
        }
        .onAppear { SpikeLog.write("calibrate_start", "hz=\(hz)") }
    }
}
