// Live Activity 위젯 확장. 위젯은 이것 하나만 둔다
// (위젯이 여러 개면 아일랜드가 안 뜬다는 보고를 피하려는 결정 문서 L1).
//
// 확장은 앱의 UserDefaults 를 못 본다(무료 계정이라 App Group 없음). 그리는 값은 모두 context.state 에서 온다.
// 캐릭터·몸 색도 state.character·state.color 에서 온다. 그림 파일은 확장 번들에도 같은 이름으로 들어 있다
// ({id}_{색id}_{포즈}[_L]@3x.png, project.yml). 그 색 파일이 없으면 ArtFiles.resolvedColor 가 있는 색으로 그린다.
// 축소 왼쪽 캐릭터(sprite, 넓은 틀 + 오른쪽 정렬 마스크 타이머)는 깜빡임 조사 중이라 구조를 바꾸지 않았다.
// 디자인: design-round1 브랜치 design/spec-for-dev.md 4절, screens/island-expanded.png, lockscreen-live-activity.png

import ActivityKit
import SwiftUI
import WidgetKit

@main
struct RunnerLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: RunnerAttributes.self) { context in
            // 잠금 화면 카드: 설정(기본 꺼짐)에 따라 얇은 카드 또는 거의 안 보이는 얇은 줄.
            // 애플은 카드를 완전히 없애는 방법을 주지 않는다. 꺼짐이면 배경도 투명으로 둔다.
            LockScreenView(context: context)
                .activityBackgroundTint(context.state.lockCard ? Color.black : Color.clear)
                .activitySystemActionForegroundColor(IR.stageText)
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    sprite(context, place: "expanded", size: SpikeConstants.largeSize)
                }
                DynamicIslandExpandedRegion(.trailing) {
                    ExpandedValue(state: context.state)
                }
                DynamicIslandExpandedRegion(.center) {
                    TierLine(tier: context.state.speedTier)
                }
                DynamicIslandExpandedRegion(.bottom) {
                    VStack(alignment: .leading, spacing: 6) {
                        TierStrip(tier: context.state.speedTier)
                        MeasuredLine(state: context.state)
                    }
                }
            } compactLeading: {
                sprite(context, place: "compactLeading")
            } compactTrailing: {
                // 값 글자는 뺐다(사용자 결정 12/3: "숫자는 안 나와도 될 것 같은데").
                // 세로 알약 기기에서 "29%" 의 % 가 가장자리에 잘렸고, 값은 펼친 화면·잠금 화면에 그대로 있다.
                EmptyView()
            } minimal: {
                sprite(context, place: "minimal")
            }
            .keylineTint(IR.accent.opacity(0.3))
        }
    }

    private func sprite(_ context: ActivityViewContext<RunnerAttributes>, place: String,
                        size: CGFloat = SpikeConstants.compactSize) -> some View {
        let plan = FrameSchedule.plan(tier: context.state.speedTier)
        _ = WidgetLog.startupCheck
        let art = context.state.art(fallback: context.attributes.art)
        WidgetLog.write("render", "\(place) tier=\(plan.tier) timers=\(plan.timerTextCount) art=\(art) color=\(context.state.color) mode=\(context.attributes.mode) value=\(context.state.value) anchor=\(context.state.anchor.timeIntervalSince1970)")
        return RunnerSprite(tier: context.state.speedTier, anchor: context.state.anchor,
                            art: art, color: context.state.color, mode: context.attributes.mode,
                            size: size)
    }
}

/// 확장 오른쪽: 지표 이름(작게) + 큰 숫자
struct ExpandedValue: View {
    let state: RunnerAttributes.ContentState

    var body: some View {
        VStack(alignment: .trailing, spacing: 0) {
            Text(state.metric.title)
                .font(.caption2.weight(.medium))
                .foregroundStyle(IR.stageText3)
            Text(SpeedRule.percentText(state.knownValue))
                .font(.system(size: 34, weight: .semibold))
                .monospacedDigit()
                .lineLimit(1)
                .minimumScaleFactor(0.6)
                .foregroundStyle(IR.stageColor(for: state.metric, value: state.knownValue))
        }
        .padding(.trailing, 6)
    }
}

/// "느림 · 한 바퀴 1.5초"
struct TierLine: View {
    let tier: Int

    var body: some View {
        Text(SpeedRule.label(tier))
            .font(.subheadline)
            .foregroundStyle(IR.stageText)
            .lineLimit(1)
            .minimumScaleFactor(0.8)
    }
}

/// 단계 띠(높이 4, 5칸 비율 10:20:20:30:20 = SpeedRule.bounds, 지금 칸만 주황)
struct TierStrip: View {
    let tier: Int
    private let weights: [CGFloat] = SpeedRule.segmentWeights.map { CGFloat($0) }

    var body: some View {
        GeometryReader { proxy in
            let usable = proxy.size.width - 2 * CGFloat(weights.count - 1)
            HStack(spacing: 2) {
                ForEach(0..<weights.count, id: \.self) { i in
                    Rectangle()
                        .fill(i == FrameSchedule.clampTier(tier) ? IR.accent : Color(white: 0.2))
                        .frame(width: usable * weights[i] / 100)
                }
            }
        }
        .frame(height: 4)
    }
}

/// "9:38 측정 · 앱을 닫으면 값이 멈춤 · 17:20에 꺼짐"
/// 백그라운드에서는 CPU·메모리를 못 재므로 마지막으로 잰 값과 시각을 보여 준다는 한계를 짧게 적는다.
struct MeasuredLine: View {
    let state: RunnerAttributes.ContentState

    var body: some View {
        HStack(spacing: 0) {
            Text(state.measuredAt, style: .time)
            Text(" 측정 · 앱을 닫으면 값이 멈춤")
            Spacer(minLength: 4)
            Text(state.endsAt, style: .time)
            Text("에 꺼짐")
        }
        .font(.footnote)
        .foregroundStyle(IR.stageText2)
        .lineLimit(1)
        .minimumScaleFactor(0.8)
    }
}

/// 잠금 화면 카드.
/// - 설정에서 카드를 켠 경우: 한 줄짜리 얇은 카드(36pt 러너 + 값 + 단계 이름 + 측정 시각).
/// - 꺼진 경우(기본): 높이 2pt 의 투명한 줄. Live Activity 는 잠금 화면 모양이 필수라 완전히 없앨 수는 없다.
///   아일랜드(작게·최소·펼침)는 이 설정과 상관없이 그대로 나온다.
struct LockScreenView: View {
    let context: ActivityViewContext<RunnerAttributes>

    var body: some View {
        let state = context.state
        Group {
            if state.lockCard {
                HStack(alignment: .center, spacing: 12) {
                    RunnerSprite(tier: state.speedTier, anchor: state.anchor,
                                 art: state.art(fallback: context.attributes.art), color: state.color,
                                 mode: context.attributes.mode, size: SpikeConstants.compactSize)
                    VStack(alignment: .leading, spacing: 2) {
                        HStack(alignment: .firstTextBaseline, spacing: 8) {
                            Text(SpeedRule.percentText(state.knownValue))
                                .font(.system(size: 22, weight: .semibold))
                                .monospacedDigit()
                                .foregroundStyle(IR.stageColor(for: state.metric, value: state.knownValue))
                                .lineLimit(1)
                            Text(SpeedRule.label(state.speedTier))
                                .font(.subheadline)
                                .foregroundStyle(IR.stageText)
                                .lineLimit(1)
                                .minimumScaleFactor(0.8)
                        }
                        HStack(spacing: 0) {
                            Text("\(state.metric.title) 기준 · ")
                            Text(state.measuredAt, style: .time)
                            Text(" 측정 · 앱을 닫으면 값이 멈춤")
                        }
                        .font(.caption2)
                        .foregroundStyle(IR.stageText3)
                        .lineLimit(1)
                        .minimumScaleFactor(0.8)
                    }
                    Spacer(minLength: 0)
                }
                .padding(.horizontal, 14)
                .padding(.vertical, 8)
            } else {
                Color.clear
                    .frame(maxWidth: .infinity)
                    .frame(height: 2)
            }
        }
        // 잠금 화면은 라이트·다크 모두 검정 배경(캐릭터가 검정 기준으로 그려짐)
        .environment(\.colorScheme, .dark)
    }
}
