// 앱의 두뇌: 1초마다 재고(앱이 앞에 있을 때만), 고른 지표로 단계를 정하고, 필요할 때만 Live Activity 를 갱신한다.
// 고른 캐릭터·캐릭터별 몸 색·지표와 마지막 측정값은 UserDefaults 에 저장한다(앱 전용. 확장에는 ContentState 로만 넘긴다).
// 캐릭터·색을 바꾸면 활동을 다시 열지 않고 ContentState(character, color)만 바로 갱신한다.
//
// Live Activity 갱신 규칙 (너무 잦으면 아일랜드가 다시 그려지며 깜빡일 수 있어 아낀다)
//   단계가 바뀜                → 바로 (직전 전송 뒤 2초 이상)
//   값이 5%p 이상 움직임        → 직전 전송 뒤 10초 이상
//   그 밖                      → 60초마다 한 번(측정 시각 갱신)
//   앱이 뒤로 감                → 마지막 값으로 한 번 더 (이후 iOS 가 앱을 재워 더 못 잰다)
//   단계 고정(개발 구역·-autostart) 중에는 단계가 바뀔 때만

import ActivityKit
import Foundation
import SwiftUI
import UIKit

struct MetricSnapshot: Equatable {
    var cpu: Int?
    var ram: Int?
    var ramUsedBytes: UInt64?
    var ramTotalBytes: UInt64?
    var battery: Int?
    var charging: Bool
    var at: Date

    static let empty = MetricSnapshot(cpu: nil, ram: nil, ramUsedBytes: nil, ramTotalBytes: nil,
                                      battery: nil, charging: false, at: Date())

    func value(for metric: MetricKind) -> Int? {
        switch metric {
        case .cpu: return cpu
        case .ram: return ram
        case .battery: return battery
        }
    }
}

@MainActor
final class RunnerModel: ObservableObject {
    // 화면에 보이는 값
    @Published private(set) var snapshot = MetricSnapshot.empty
    /// 최근 60초 기록(1초 1점, 오래된 것부터)
    @Published private(set) var history: [MetricSnapshot] = []
    /// 지금 단계(앱 미리보기·Live Activity 공통). 처음엔 값을 모르므로 보통.
    @Published private(set) var tier = SpeedRule.unknownTier
    /// 앱이 앞에서 재고 있는지
    @Published private(set) var isSampling = false

    // 사용자 설정(저장됨)
    @Published private(set) var selectedCharacterID: String
    /// 고른 캐릭터의 몸 색 id(캐릭터마다 따로 저장, 기본 흰색)
    @Published private(set) var selectedColorID: String
    @Published private(set) var basis: MetricKind
    /// 잠금 화면 카드를 보일지(저장됨, 기본 꺼짐 = 카드가 거의 안 보이게 얇아짐). 12/3 사용자 결정.
    @Published private(set) var showLockCard: Bool
    /// 사용 통계 보내기: nil 이면 아직 안 물음, true/false 는 사용자가 고른 값
    @Published private(set) var statsChoice: Bool?

    // 개발자 시험(저장 안 함): 단계 고정, 시험용 그림, 표시 방식
    @Published private(set) var manualTier: Int? = nil
    @Published private(set) var devArt: String? = nil
    /// 실행 인자 -color (저장 안 함)
    @Published private(set) var devColor: String? = nil
    @Published private(set) var mode = "spritew"

    let activity: ActivityController

    private let defaults = UserDefaults.standard
    private let choices = CharacterChoiceStore(defaults: .standard)
    private var loop: Task<Void, Never>?
    private var lastTicks: CPUTicks?
    private var lastSentAt: Date?
    private var lastSentTier: Int?
    private var lastSentValue: Int?

    private enum Key {
        static let basis = "metricBasis"
        static let wantsRunning = "wantsActivityRunning"
        static let startedAt = "activityStartedAt"
        static let lastMetric = "lastMetric"
        static let lastValue = "lastValue"
        static let lastMeasuredAt = "lastMeasuredAt"
        static let showLockCard = "showLockCard"
        static let statsChoice = "statsChoice"
    }

    init() {
        let activity = ActivityController()
        self.activity = activity
        // 저장된 캐릭터가 목록에 없거나(7라운드 turtle 등) 그림이 아직 없으면(준비 중) 기본 캐릭터
        // self.choices 는 모든 저장 속성이 정해지기 전이라 못 읽으므로 같은 것을 지역 상수로 만든다.
        let store = CharacterChoiceStore(defaults: .standard)
        let character = store.characterID(isUsable: { ArtFiles.isAvailable($0) })
        selectedCharacterID = character
        selectedColorID = ArtFiles.resolvedColor(id: character, color: store.color(for: character))
        let savedBasis = UserDefaults.standard.string(forKey: Key.basis) ?? ""
        basis = MetricKind(rawValue: savedBasis) ?? .cpu
        showLockCard = UserDefaults.standard.object(forKey: Key.showLockCard) as? Bool ?? true
        statsChoice = UserDefaults.standard.object(forKey: Key.statsChoice) as? Bool
        Telemetry.setUserChoice(statsChoice ?? false)
        activity.refresh()
    }

    func setStatsChoice(_ on: Bool) {
        statsChoice = on
        defaults.set(on, forKey: Key.statsChoice)
        Telemetry.setUserChoice(on)
    }

    // MARK: - 보이는 값

    /// Live Activity·미리보기에 쓰는 그림 id
    var effectiveArt: String { devArt ?? selectedCharacterID }

    /// Live Activity·미리보기에 쓰는 몸 색 id(시험용 hamster·shape 이면 의미 없음)
    var effectiveColor: String {
        guard let art = devArt else { return devColor ?? selectedColorID }
        return devColor ?? savedColor(for: art)
    }

    /// 캐릭터 탭에서 이 캐릭터의 색 점에 표시할 색(고른 캐릭터가 아니어도 저장된 색)
    func savedColor(for id: String) -> String {
        ArtFiles.resolvedColor(id: id, color: choices.color(for: id))
    }

    var selectedCharacter: CharacterInfo {
        CharacterCatalog.info(selectedCharacterID) ?? CharacterCatalog.all[0]
    }

    /// 고른 지표의 지금 값
    var basisValue: Int? { snapshot.value(for: basis) }

    /// 앱을 닫기 전 마지막으로 잰 값(저장된 것)
    var lastSaved: (metric: MetricKind, value: Int?, at: Date)? {
        guard let at = defaults.object(forKey: Key.lastMeasuredAt) as? Date else { return nil }
        let metric = MetricKind(rawValue: defaults.string(forKey: Key.lastMetric) ?? "") ?? basis
        let raw = defaults.object(forKey: Key.lastValue) as? Int
        return (metric, raw.flatMap { $0 >= 0 ? $0 : nil }, at)
    }

    /// 지금 떠 있는 활동이 끝날 시각(추정, 시작 + 8시간)
    var activityEndsAt: Date? {
        activity.startedAt.map { $0.addingTimeInterval(SpikeConstants.activityLifetime) }
    }

    // MARK: - 측정 루프

    /// 앱이 앞에 올 때 부른다.
    func becameActive() {
        activity.refresh()
        startSampling()
        Task { await restartIfExpired() }
    }

    /// 앱이 뒤로 갈 때 부른다. 마지막 값으로 아일랜드를 한 번 맞추고 측정을 멈춘다.
    func movedToBackground() {
        stopSampling()
        // 단계 고정(촬영) 중에는 보내지 않는다. 촬영은 앱을 뒤로 보낸 직후 시작한다.
        guard manualTier == nil else { return }
        // 단계가 바뀌지 않았으면 보내지 않는다(12/3 사용자 관찰: [시작] 직후 홈으로 나갈 때 아일랜드가 잠깐 어색함).
        // 아일랜드 작은 칸은 단계·캐릭터·색만 쓰고 값 글자는 없다. 값은 펼친 아일랜드·잠금 화면에만 있고
        // 그곳은 측정 시각을 함께 보여 주므로 조금 묵은 값이어도 거짓이 아니다. 그리고 이 시점의 갱신이
        // 아일랜드가 나타나는 전환 애니메이션과 겹쳐 다시 그려지는 것이 어색함의 유력한 원인(추정, 확인 못 함).
        let stageChanged = tier != lastSentTier
        Task { await pushToActivity(force: stageChanged) }
    }

    func startSampling() {
        guard loop == nil else { return }
        isSampling = true
        lastTicks = MetricsReader.cpuTicks()
        loop = Task { [weak self] in
            while !Task.isCancelled {
                try? await Task.sleep(nanoseconds: 1_000_000_000)
                if Task.isCancelled { break }
                await self?.tick()
            }
        }
    }

    func stopSampling() {
        loop?.cancel()
        loop = nil
        isSampling = false
    }

    private func tick() async {
        let now = Date()
        var cpu: Int?
        if let ticks = MetricsReader.cpuTicks() {
            if let previous = lastTicks {
                cpu = MetricsReader.cpuPercent(previous: previous, current: ticks)
            }
            lastTicks = ticks
        }
        let memory = MetricsReader.memory()
        let battery = MetricsReader.battery()
        let next = MetricSnapshot(cpu: cpu ?? snapshot.cpu,
                                  ram: memory?.percent,
                                  ramUsedBytes: memory?.usedBytes,
                                  ramTotalBytes: memory?.totalBytes,
                                  battery: battery.percent,
                                  charging: battery.charging,
                                  at: now)
        snapshot = next
        history.append(next)
        if history.count > 60 {
            history.removeFirst(history.count - 60)
        }
        tier = manualTier ?? SpeedRule.tier(forPercent: next.value(for: basis))
        saveLast()
        await pushToActivity(force: false)
    }

    private func saveLast() {
        defaults.set(basis.rawValue, forKey: Key.lastMetric)
        defaults.set(basisValue ?? -1, forKey: Key.lastValue)
        defaults.set(snapshot.at, forKey: Key.lastMeasuredAt)
    }

    // MARK: - Live Activity

    private func pushToActivity(force: Bool) async {
        guard activity.current != nil else { return }
        let now = Date()
        let value = basisValue
        let since = lastSentAt.map { now.timeIntervalSince($0) } ?? .infinity
        let tierChanged = tier != lastSentTier
        let moved = abs((value ?? -1) - (lastSentValue ?? -1)) >= 5
        let due: Bool
        if manualTier != nil {
            // 단계 고정(개발·클라우드 맥 촬영) 중에는 값 갱신을 보내지 않는다. 촬영 영상에 갱신이 끼지 않게.
            due = force || tierChanged
        } else {
            due = force || (tierChanged && since >= 2) || (moved && since >= 10) || since >= 60
        }
        guard due else { return }
        lastSentAt = now
        lastSentTier = tier
        lastSentValue = value
        await activity.update(tier: tier, metric: basis, value: value, measuredAt: snapshot.at,
                              character: effectiveArt, color: effectiveColor, lockCard: showLockCard)
    }

    private func currentState(anchor: Date) -> RunnerAttributes.ContentState {
        RunnerAttributes.ContentState(speedTier: tier, anchor: anchor, metric: basis,
                                      value: basisValue ?? -1, measuredAt: snapshot.at,
                                      character: effectiveArt, color: effectiveColor, lockCard: showLockCard)
    }

    /// 설정 > 잠금 화면 카드. 떠 있는 활동에 바로 반영한다(활동을 다시 열지 않는다).
    func setShowLockCard(_ on: Bool) async {
        showLockCard = on
        defaults.set(on, forKey: Key.showLockCard)
        Telemetry.log("lock_card_toggled", ["on": on ? 1 : 0])
        await pushToActivity(force: true)
    }

    /// [아일랜드에서 시작]
    func startActivity() async {
        let now = Date()
        await activity.start(art: effectiveArt, mode: mode, state: currentState(anchor: now))
        Telemetry.log("activity_started")
        lastSentAt = now
        lastSentTier = tier
        lastSentValue = basisValue
        defaults.set(activity.isRunning, forKey: Key.wantsRunning)
        if activity.isRunning {
            defaults.set(now, forKey: Key.startedAt)
        }
    }

    /// [중지]
    func stopActivity() async {
        Telemetry.log("activity_stopped")
        defaults.set(false, forKey: Key.wantsRunning)
        await activity.endAll()
    }

    /// 앱을 열었을 때: 8시간이 다 돼 시스템이 끝낸 활동은 다시 연다. 30분 안쪽으로 남았으면 미리 새로 연다.
    /// 사용자가 8시간 전에 직접 내린 경우는 다시 열지 않는다.
    private func restartIfExpired() async {
        guard defaults.bool(forKey: Key.wantsRunning) else { return }
        let now = Date()
        if let endsAt = activityEndsAt {
            if endsAt.timeIntervalSince(now) < 30 * 60 {
                SpikeLog.write("auto_restart", "남은 시간 30분 미만")
                await startActivity()
            }
            return
        }
        let started = defaults.object(forKey: Key.startedAt) as? Date
        let expired = started.map { now.timeIntervalSince($0) >= SpikeConstants.activityLifetime - 10 * 60 } ?? false
        if expired {
            SpikeLog.write("auto_restart", "8시간이 지나 시스템이 끝낸 활동")
            await startActivity()
        } else {
            defaults.set(false, forKey: Key.wantsRunning)
        }
    }

    // MARK: - 설정 바꾸기

    /// 무료(또는 산) 캐릭터 고르기. 그림이 없는(준비 중) 캐릭터는 고를 수 없다.
    /// 아일랜드가 떠 있으면 ContentState 만 갱신한다(다시 열지 않음).
    func selectCharacter(_ id: String) async {
        guard let info = CharacterCatalog.info(id), info.isFree, ArtFiles.isAvailable(id) else { return }
        selectedCharacterID = id
        selectedColorID = savedColor(for: id)
        choices.setCharacterID(id)
        devArt = nil
        devColor = nil
        await pushToActivity(force: true)
    }

    /// 고른 캐릭터의 몸 색 바꾸기. 그 색 그림이 없으면 무시. 캐릭터마다 따로 저장한다.
    func selectColor(_ color: String) async {
        guard color != selectedColorID, ArtFiles.isAvailable(selectedCharacterID, color: color) else { return }
        guard choices.setColor(color, for: selectedCharacterID) else { return }
        selectedColorID = color
        devColor = nil
        Telemetry.log("color_changed", ["color": color])
        await pushToActivity(force: true)
    }

    func setBasis(_ metric: MetricKind) async {
        guard metric != basis else { return }
        basis = metric
        defaults.set(metric.rawValue, forKey: Key.basis)
        Telemetry.log("basis_changed", ["metric": metric.rawValue])
        tier = manualTier ?? SpeedRule.tier(forPercent: basisValue)
        saveLast()
        await pushToActivity(force: true)
    }

    // MARK: - 개발자 시험 (설정 > 개발, 실행 인자, islandrunner://tier/N)

    /// nil 이면 자동(지표 따라)
    func setManualTier(_ value: Int?) async {
        manualTier = value.map { FrameSchedule.clampTier($0) }
        tier = manualTier ?? SpeedRule.tier(forPercent: basisValue)
        await pushToActivity(force: true)
    }

    /// 시험용 그림(hamster, shape)이나 nil(고른 캐릭터). 아일랜드가 떠 있으면 ContentState 만 갱신한다.
    func setDevArt(_ art: String?) async {
        devArt = art
        await pushToActivity(force: true)
    }

    func setMode(_ value: String) async {
        guard SpikeConstants.modes.contains(value), value != mode else { return }
        mode = value
        if activity.current != nil {
            await startActivity()
        }
    }

    /// 실행 인자 -autostart (클라우드 맥 촬영용). 단계는 고정으로 둔다.
    func autostart(options: LaunchOptions) async {
        mode = options.mode
        devColor = options.color
        manualTier = options.speedTier
        tier = options.speedTier
        if CharacterCatalog.info(options.art) == nil {
            devArt = options.art
        } else {
            devArt = options.art == selectedCharacterID ? nil : options.art
        }
        if options.reset {
            await activity.endAll()
        }
        await startActivity()
    }
}
