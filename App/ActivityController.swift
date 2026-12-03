// Live Activity 시작·갱신·종료. 모든 호출의 시각과 결과를 SpikeLog 에 남긴다.
// 무엇을 언제 보낼지는 RunnerModel 이 정하고, 이 파일은 ActivityKit 호출만 한다.

import ActivityKit
import Foundation

@MainActor
final class ActivityController: ObservableObject {
    @Published private(set) var status: String = "대기"
    /// 떠 있는 활동이 있는지(활성 또는 오래됨 상태)
    @Published private(set) var isRunning = false
    /// 떠 있는 활동의 시작 시각(= ContentState.anchor)
    @Published private(set) var startedAt: Date? = nil

    /// 끝났거나 내려간 활동은 빼고 본다.
    var current: Activity<RunnerAttributes>? {
        Activity<RunnerAttributes>.activities.first { $0.activityState == .active || $0.activityState == .stale }
    }

    /// iPhone 설정에서 실시간 현황(Live Activity)을 허용했는지
    var activitiesEnabled: Bool { ActivityAuthorizationInfo().areActivitiesEnabled }

    /// 떠 있는 활동이 지금 그리는 그림 id (없으면 nil). 상태의 character, 비어 있으면 열 때의 art.
    var currentArt: String? {
        guard let activity = current else { return nil }
        return activity.content.state.art(fallback: activity.attributes.art)
    }

    func refresh() {
        let activity = current
        isRunning = activity != nil
        startedAt = activity?.content.state.anchor
    }

    /// 있던 활동을 모두 끝내고 새로 연다. art·mode 는 정적 속성이라 바꾸려면 이 방법뿐이다.
    func start(art: String, mode: String, state: RunnerAttributes.ContentState) async {
        SpikeLog.write("enabled", "areActivitiesEnabled=\(activitiesEnabled)")
        await endAll(updateStatus: false)
        let attributes = RunnerAttributes(art: art, mode: mode)
        let plan = FrameSchedule.plan(tier: state.speedTier)
        SpikeLog.write("request_call", "tier=\(state.speedTier) art=\(art) color=\(state.color) mode=\(mode) metric=\(state.metric.rawValue) value=\(state.value) anchor=\(state.anchor.timeIntervalSince1970) timers=\(plan.timerTextCount)")
        do {
            let activity = try Activity.request(attributes: attributes,
                                                content: ActivityContent(state: state, staleDate: nil),
                                                pushType: nil)
            status = "시작됨"
            SpikeLog.write("request_ok", "id=\(activity.id)")
        } catch {
            status = "시작 실패: \(error.localizedDescription)"
            SpikeLog.write("request_fail", String(describing: error))
        }
        refresh()
    }

    /// 떠 있는 활동의 단계·값·캐릭터·색을 바꾼다. anchor 는 그대로 둔다(애니메이션 위상 유지).
    func update(tier: Int, metric: MetricKind, value: Int?, measuredAt: Date, character: String, color: String,
                lockCard: Bool = false) async {
        guard let activity = current else {
            refresh()
            return
        }
        let anchor = activity.content.state.anchor
        let state = RunnerAttributes.ContentState(speedTier: FrameSchedule.clampTier(tier), anchor: anchor,
                                                  metric: metric, value: value ?? -1, measuredAt: measuredAt,
                                                  character: character, color: color, lockCard: lockCard)
        if state == activity.content.state { return }
        SpikeLog.write("update_call", "id=\(activity.id) tier=\(state.speedTier) metric=\(metric.rawValue) value=\(state.value) art=\(character) color=\(color)")
        await activity.update(ActivityContent(state: state, staleDate: nil))
        SpikeLog.write("update_done", "id=\(activity.id) tier=\(state.speedTier)")
        status = "갱신 \(SpeedRule.name(state.speedTier))"
        refresh()
    }

    func endAll(updateStatus: Bool = true) async {
        for activity in Activity<RunnerAttributes>.activities {
            SpikeLog.write("end_call", "id=\(activity.id)")
            await activity.end(nil, dismissalPolicy: .immediate)
        }
        if updateStatus {
            status = "종료됨"
        }
        refresh()
    }
}
