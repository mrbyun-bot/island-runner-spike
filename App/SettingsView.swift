// 설정 탭: 아일랜드·위젯이 따르는 값(CPU/메모리/배터리), 아일랜드 8시간 안내, 정보, (디버그 빌드만) 개발 구역.
// 디자인: design-round1 브랜치 design/spec-for-dev.md 3절, screens/settings-dark.png
// 디자인은 "배터리 기본"이었으나 사용자 결정(11/29)으로 CPU 기본, 세 가지 중 고름.

import SwiftUI

struct SettingsView: View {
    @ObservedObject var model: RunnerModel
    @ObservedObject var activity: ActivityController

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

            Section {
                HStack {
                    Text("버전")
                    Spacer()
                    Text(versionText)
                        .foregroundStyle(IR.text2)
                }
            } header: {
                Text("정보")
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
