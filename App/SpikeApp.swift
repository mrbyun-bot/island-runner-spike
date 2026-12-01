// 앱 진입점: 탭 3개(러너·캐릭터·설정). 실행 인자로 바로 Live Activity 를 여는 촬영용 기능은 그대로 둔다.
//
// 실행 인자 (xcrun simctl launch <기기> com.islandrunner.spike.app <인자...>)
//   -autostart            켜지자마자 Activity.request (있던 것은 끝내고 새로 엶). 단계는 -speedTier 로 고정된다.
//   -speedTier N          0 쉼, 1 걷기, 2 느림, 3 보통(기본), 4 빠름 (12/1 5단계. 그 전 판은 1 보통, 2 빠름)
//   -art <id>             캐릭터 id(Shared/Characters.swift) 또는 시험용 hamster|shape (기본 horse)
//   -color <색id>         몸 색 id(BodyColorCatalog, 예: rose). 저장하지 않는다. 없으면 저장된 색
//   -mode <방식>          spritew(기본)|sprite|p0|p0w|still|probe0|probe1|probe2|probe3 (SpikeConstants.modes)
//   -reset                시작 전에 있던 활동을 모두 끝냄
//   -calibrate [Hz]       교정 화면(두 색 교대, 기본 8Hz). G2 녹화 검증용
// 주소로 단계 고정 (앱이 앞으로 나오며 갱신): xcrun simctl openurl <기기> islandrunner://tier/4   (0~4, 범위 밖은 가장 가까운 단계)
//   islandrunner://tier/auto 는 고정을 풀고 지표를 따른다.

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
    @Environment(\.scenePhase) private var scenePhase
    @State private var tab: AppTab = .runner
    private let options = LaunchOptions.parse(ProcessInfo.processInfo.arguments)

    var body: some Scene {
        WindowGroup {
            Group {
                if let hz = options.calibrateHz {
                    CalibrationView(hz: hz)
                } else {
                    RootTabView(model: model, activity: model.activity, tab: $tab)
                }
            }
            .task {
                SpikeLog.write("launch", ProcessInfo.processInfo.arguments.dropFirst().joined(separator: " "))
                SpikeLog.logFonts()
                if options.autostart {
                    await model.autostart(options: options)
                }
            }
            .onOpenURL { url in
                // islandrunner://tier/4 , islandrunner://tier/auto (숫자가 아니면 자동으로 돌아간다)
                SpikeLog.write("open_url", url.absoluteString)
                guard url.host == "tier" else { return }
                let last = url.lastPathComponent
                Task { await model.setManualTier(last == "auto" ? nil : Int(last)) }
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
            .tabItem { Label("캐릭터", systemImage: "square.grid.2x2") }
            .tag(AppTab.characters)

            NavigationStack {
                SettingsView(model: model, activity: activity)
            }
            .tabItem { Label("설정", systemImage: "gearshape") }
            .tag(AppTab.settings)
        }
        .tint(IR.accentText)
    }
}
