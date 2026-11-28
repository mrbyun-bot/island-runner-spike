// 앱의 두뇌: 1초마다 재고(앱이 앞에 있을 때만), 고른 지표로 단계를 정하고, 필요할 때만 Live Activity 를 갱신한다.
// 고른 캐릭터·지표와 마지막 측정값은 UserDefaults 에 저장한다(앱 전용. 확장에는 ContentState 로만 넘긴다).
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
    /// 지금 단계(앱 미리보기·Live Activity 공통)
    @Published private(set) var tier = 1
    /// 앱이 앞에서 재고 있는지
    @Published private(set) var isSampling = false

    // 사용자 설정(저장됨)
    @Published private(set) var selectedCharacterID: String
    @Published private(set) var basis: MetricKind

    // 개발자 시험(저장 안 함): 단계 고정, 시험용 그림, 표시 방식
    @Published private(set) var manualTier: Int? = nil
    @Published private(set) var devArt: String? = nil
    @Published private(set) var mode = "spritew"

    let activity: ActivityController

    private let defaults = UserDefaults.standard
    private var loop: Task<Void, Never>?
    private var lastTicks: CPUTicks?
    private var lastSentAt: Date?
    private var lastSentTier: Int?
    private var lastSentValue: Int?

    private enum Key {
        static let character = "selectedCharacterID"
        static let basis = "metricBasis"
        static let wantsRunning = "wantsActivityRunning"
        static let startedAt = "activityStartedAt"
        static let lastMetric = "lastMetric"
        static let lastValue = "lastValue"
        static let lastMeasuredAt = "lastMeasuredAt"
    }

    init() {
        let activity = ActivityController()
        self.activity = activity
        let savedCharacter = UserDefaults.standard.string(forKey: Key.character) ?? ""
        selectedCharacterID = CharacterCatalog.info(savedCharacter)?.isFree == true
            ? savedCharacter : CharacterCatalog.defaultID
        let savedBasis = UserDefaults.standard.string(forKey: Key.basis) ?? ""
        basis = MetricKind(rawValue: savedBasis) ?? .cpu
        activity.refresh()
    }

    // MARK: - 보이는 값

    /// Live Activity·미리보기에 쓰는 그림 id
    var effectiveArt: String { devArt ?? selectedCharacterID }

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
        Task { await pushToActivity(force: true) }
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
        await activity.update(tier: tier, metric: basis, value: value, measuredAt: snapshot.at)
    }

    private func currentState(anchor: Date) -> RunnerAttributes.ContentState {
        RunnerAttributes.ContentState(speedTier: tier, anchor: anchor, metric: basis,
                                      value: basisValue ?? -1, measuredAt: snapshot.at)
    }

    /// [아일랜드에서 시작]
    func startActivity() async {
        let now = Date()
        await activity.start(art: effectiveArt, mode: mode, state: currentState(anchor: now))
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

    /// 무료(또는 산) 캐릭터 고르기. 아일랜드가 떠 있으면 새 캐릭터로 끝내고 다시 연다.
    func selectCharacter(_ id: String) async {
        guard let info = CharacterCatalog.info(id), info.isFree else { return }
        selectedCharacterID = id
        defaults.set(id, forKey: Key.character)
        devArt = nil
        if activity.current != nil, activity.currentArt != id {
            await startActivity()
        }
    }

    func setBasis(_ metric: MetricKind) async {
        guard metric != basis else { return }
        basis = metric
        defaults.set(metric.rawValue, forKey: Key.basis)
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

    /// 시험용 그림(hamster, shape)이나 nil(고른 캐릭터). 아일랜드가 떠 있으면 다시 연다.
    func setDevArt(_ art: String?) async {
        devArt = art
        if activity.current != nil, activity.currentArt != effectiveArt {
            await startActivity()
        }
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
