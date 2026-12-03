// 앱 진입점: 탭 3개(러너·캐릭터(색)·설정) + 화면 맨 아래 광고 배너 1개(App/Ads.swift).
// 실행 인자·주소로 바로 Live Activity 를 여는 촬영용 기능은 디버그 빌드에서만 된다(출시 빌드는 무시).
//
// 실행 인자 (xcrun simctl launch <기기> <앱 번들 ID> <인자...>, 번들 ID 는 project.yml APP_BUNDLE_ID)
//   -autostart            켜지자마자 Activity.request (있던 것은 끝내고 새로 엶). 단계는 -speedTier 로 고정된다.
//   -speedTier N          0 쉼, 1 걷기, 2 느림, 3 보통(기본), 4 빠름 (12/1 5단계. 그 전 판은 1 보통, 2 빠름)
//   -art <id>             캐릭터 id(Shared/Characters.swift, 지금은 stick 하나) 또는 시험용 shape (기본 stick)
//   -color <색id>         몸 색 id(BodyColorCatalog, 예: rose). 저장하지 않는다. 없으면 저장된 색
//   -mode <방식>          spritew(기본)|sprite|p0|p0w|still|probe0|probe1|probe2|probe3 (SpikeConstants.modes)
//   -reset                시작 전에 있던 활동을 모두 끝냄
//   -calibrate [Hz]       교정 화면(두 색 교대, 기본 8Hz). G2 녹화 검증용
// 주소로 단계 고정 (앱이 앞으로 나오며 갱신): xcrun simctl openurl <기기> islandrunner://tier/4   (0~4, 범위 밖은 가장 가까운 단계)
//   islandrunner://tier/auto 는 고정을 풀고 지표를 따른다.
// URL 스킴 islandrunner 는 출시판에도 등록돼 있다(나중에 위젯·알림에서 앱을 여는 데 쓸 자리). 출시판에서는 앱만 열리고
// 단계는 바뀌지 않는다.

import SwiftUI

struct LaunchOptions {
    var autostart = false
    var speedTier = FrameSchedule.normal
    var art = ArtSet.defaultArt
    var mode = "spritew"
    var color: String? = nil
    var reset = false
    var calibrateHz: Double? = nil

    static func parse(_ args: [String]) -> LaunchOptions {
        var o = LaunchOptions()
        #if !DEBUG
        // 출시 빌드는 실행 인자를 보지 않는다
        return o
        #else
        func value(after flag: String) -> String? {
            guard let i = args.firstIndex(of: flag), i + 1 < args.count, !args[i + 1].hasPrefix("-") else { return nil }
            return args[i + 1]
        }
        o.autostart = args.contains("-autostart")
        o.reset = args.contains("-reset")
        if let v = value(after: "-speedTier"), let n = Int(v) { o.speedTier = FrameSchedule.clampTier(n) }
        if let v = value(after: "-art"), ArtSet.allArts.contains(v) { o.art = v }
        if let v = value(after: "-mode"), SpikeConstants.modes.contains(v) { o.mode = v }
        if let v = value(after: "-color"), BodyColorCatalog.info(v) != nil { o.color = v }
        if args.contains("-calibrate") {
            o.calibrateHz = value(after: "-calibrate").flatMap(Double.init) ?? 8
        }
        return o
        #endif
    }
}

enum AppTab: Hashable {
    case runner
    case characters
    case settings
}

@main
struct SpikeApp: App {
    @StateObject private var model = RunnerModel()
    @StateObject private var ads = AdsManager()
    @Environment(\.scenePhase) private var scenePhase
    @State private var tab: AppTab = .runner
    @State private var askStats = false
    private let options = LaunchOptions.parse(ProcessInfo.processInfo.arguments)

    var body: some Scene {
        WindowGroup {
            Group {
                if let hz = options.calibrateHz {
                    CalibrationView(hz: hz)
                } else {
                    // 광고는 화면 맨 아래 전용 자리에 하나만 둔다(탭마다 두면 보이지 않는 탭에서도 광고를 받는다).
                    // 탭 막대와는 눌리지 않는 띠 12pt + 선으로 떨어뜨린다(구글 배치 지침, App/Ads.swift AdBannerSlot).
                    VStack(spacing: 0) {
                        RootTabView(model: model, activity: model.activity, ads: ads, tab: $tab)
                        AdBannerSlot(ads: ads)
                    }
                    .background(IR.background)
                }
            }
            .task {
                SpikeLog.write("launch", ProcessInfo.processInfo.arguments.dropFirst().joined(separator: " "))
                SpikeLog.logFonts()
                if options.autostart {
                    await model.autostart(options: options)
                }
            }
            .task {
                // 교정 화면(촬영)에서는 광고·동의 창을 띄우지 않는다
                if options.calibrateHz == nil && !options.autostart {
                    await ads.prepare()
                }
            }
            .task {
                // 첫 실행에 한 번만 묻는다(설정 파일이 없는 빌드는 통계 자체가 없어 묻지 않는다)
                if options.calibrateHz == nil && !options.autostart && Telemetry.isAvailable && model.statsChoice == nil {
                    askStats = true
                }
            }
            .alert("사용 통계를 보내시겠어요?", isPresented: $askStats) {
                Button("보내기") { model.setStatsChoice(true) }
                Button("보내지 않기", role: .cancel) { model.setStatsChoice(false) }
            } message: {
                Text("몸색 바꾸기, 기준 지표 바꾸기처럼 어떤 기능이 쓰였는지와 기기 종류·iOS 버전이 구글 애널리틱스로 전송됩니다. 이름·연락처·위치·CPU 측정값은 보내지 않습니다. 설정에서 언제든 바꿀 수 있습니다.")
            }
            .onOpenURL { url in
                // islandrunner://tier/4 , islandrunner://tier/auto (숫자가 아니면 자동으로 돌아간다). 디버그 빌드만.
                #if DEBUG
                SpikeLog.write("open_url", url.absoluteString)
                guard url.host == "tier" else { return }
                let last = url.lastPathComponent
                Task { await model.setManualTier(last == "auto" ? nil : Int(last)) }
                #endif
            }
            // initial: true — 첫 실행 때 이미 active 라 변화가 없어도 한 번 부른다(View.onChange, iOS 17).
            .onChange(of: scenePhase, initial: true) { _, phase in
                switch phase {
                case .active:
                    model.becameActive()
                case .background:
                    model.movedToBackground()
                default:
                    break
                }
            }
        }
    }
}

struct RootTabView: View {
    @ObservedObject var model: RunnerModel
    @ObservedObject var activity: ActivityController
    @ObservedObject var ads: AdsManager
    @Binding var tab: AppTab

    var body: some View {
        TabView(selection: $tab) {
            NavigationStack {
                HomeView(model: model, activity: activity, openSettings: { tab = .settings })
            }
            .tabItem { Label("러너", systemImage: "gauge.with.needle") }
            .tag(AppTab.runner)

            NavigationStack {
                CharactersView(model: model, activity: activity)
            }
            // 캐릭터가 하나뿐인 1.0 은 "색" 탭(몸 색 고르기), 둘 이상이면 예전처럼 "캐릭터" 탭
            .tabItem {
                if CharacterCatalog.isSingle {
                    Label("색", systemImage: "paintpalette")
                } else {
                    Label("캐릭터", systemImage: "square.grid.2x2")
                }
            }
            .tag(AppTab.characters)

            NavigationStack {
                SettingsView(model: model, activity: activity, ads: ads)
            }
            .tabItem { Label("설정", systemImage: "gearshape") }
            .tag(AppTab.settings)
        }
        .tint(IR.accentText)
    }
}
