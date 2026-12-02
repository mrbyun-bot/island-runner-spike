// 러너 탭: 검정 무대(캐릭터 + 큰 숫자 + 60초 그래프) → 지표 띠 → 속도 단계 자 → 아일랜드 상태 줄.
// 디자인: design-round1 브랜치 design/spec-for-dev.md 1절, screens/home-dark.png

import SwiftUI
import UIKit

struct HomeView: View {
    @ObservedObject var model: RunnerModel
    @ObservedObject var activity: ActivityController
    /// 설정 탭으로 옮기기
    let openSettings: () -> Void

    @ScaledMetric(relativeTo: .largeTitle) private var readoutSize: CGFloat = 56
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                stage
                MetricStrip(snapshot: model.snapshot)

                VStack(alignment: .leading, spacing: 0) {
                    SectionHeader(title: "속도 단계",
                                  trailing: model.manualTier == nil ? "\(model.basis.title) 값으로 정해짐" : "개발: 단계 고정")
                    TierRuler(tier: model.tier, value: model.basisValue)

                    SectionHeader(title: "다이내믹 아일랜드")
                    LiveActivityRow(model: model, activity: activity)

                    Text("iOS는 아일랜드를 8시간까지만 띄웁니다. 8시간이 지나 꺼졌으면 앱을 열 때 다시 켜집니다.")
                        .font(.footnote)
                        .foregroundStyle(IR.text2)
                        .padding(.horizontal, 16)
                        .padding(.top, 12)

                    Button(action: openSettings) {
                        HStack {
                            VStack(alignment: .leading, spacing: 2) {
                                Text("위젯·잠금 화면 기준")
                                    .font(.headline)
                                    .foregroundStyle(IR.text1)
                                Text("앱을 닫으면 마지막으로 잰 값이 남습니다")
                                    .font(.footnote)
                                    .foregroundStyle(IR.text2)
                            }
                            Spacer()
                            Text(model.basis.title)
                                .font(.body)
                                .foregroundStyle(IR.text2)
                            Image(systemName: "chevron.right")
                                .font(.footnote.weight(.semibold))
                                .foregroundStyle(IR.text3)
                        }
                        .padding(16)
                        .background(RoundedRectangle(cornerRadius: 14).fill(IR.surface))
                    }
                    .buttonStyle(.plain)
                    .padding(.top, 16)
                    .padding(.bottom, 24)
                }
                .padding(.horizontal, 16)
            }
        }
        .background(IR.background)
        .navigationTitle("러너")
        .navigationBarTitleDisplayMode(.large)
    }

    // MARK: 무대

    private var stage: some View {
        VStack(alignment: .leading, spacing: 0) {
            if dynamicTypeSize >= .accessibility1 {
                VStack(alignment: .leading, spacing: 16) {
                    character
                    readout
                }
            } else {
                HStack(alignment: .center, spacing: 16) {
                    character
                    readout
                    Spacer(minLength: 0)
                }
            }
            Sparkline(values: model.history.map { $0.value(for: model.basis) },
                      color: IR.stageColor(for: model.basis, value: model.basisValue))
                .frame(height: 44)
                .padding(.top, 14)
            HStack {
                Text("60초 전")
                Spacer()
                Text(model.isSampling ? "지금" : "멈춤")
            }
            .font(.caption2)
            .foregroundStyle(IR.stageText3)
            .padding(.top, 6)
            .padding(.bottom, 10)
        }
        .padding(.horizontal, 16)
        .padding(.top, 16)
        .background(IR.stage)
        .environment(\.colorScheme, .dark)
        .accessibilityElement(children: .combine)
    }

    private var character: some View {
        AppRunnerSprite(art: model.effectiveArt, color: model.effectiveColor, tier: model.tier, size: 132)
            .accessibilityLabel("\(model.selectedCharacter.name), \(SpeedRule.name(model.tier)) 속도로 달리는 중")
    }

    private var readout: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("기기 전체 \(model.basis.title)")
                .font(.caption2.weight(.medium))
                .tracking(0.6)
                .foregroundStyle(IR.stageText2)
            HStack(alignment: .firstTextBaseline, spacing: 2) {
                Text(model.basisValue.map { "\($0)" } ?? "–")
                    .font(.system(size: readoutSize, weight: .semibold))
                    .monospacedDigit()
                    .contentTransition(.numericText())
                    .animation(.default, value: model.basisValue)
                Text("%")
                    .font(.title2.weight(.semibold))
            }
            .foregroundStyle(IR.stageColor(for: model.basis, value: model.basisValue))
            .lineLimit(1)
            .minimumScaleFactor(0.6)
            Text(SpeedRule.label(model.tier))
                .font(.subheadline)
                .foregroundStyle(IR.stageText)
        }
    }
}

/// 아일랜드 상태 줄: 점 + 제목 + 설명 + 오른쪽 버튼
struct LiveActivityRow: View {
    @ObservedObject var model: RunnerModel
    @ObservedObject var activity: ActivityController

    var body: some View {
        HStack(alignment: .center, spacing: 12) {
            Circle()
                .fill(activity.isRunning ? IR.accent : IR.text3)
                .frame(width: 8, height: 8)
            VStack(alignment: .leading, spacing: 2) {
                Text(title)
                    .font(.headline)
                    .foregroundStyle(IR.text1)
                detail
                    .font(.footnote)
                    .foregroundStyle(IR.text2)
            }
            Spacer(minLength: 8)
            if !activity.activitiesEnabled {
                Button("설정 열기") {
                    if let url = URL(string: UIApplication.openSettingsURLString) {
                        UIApplication.shared.open(url)
                    }
                }
                .font(.headline)
                .foregroundStyle(IR.accentText)
            } else if activity.isRunning {
                Button("중지") {
                    Task { await model.stopActivity() }
                }
                .buttonStyle(IRButtonStyle(kind: .secondary))
            } else {
                Button("시작") {
                    Task { await model.startActivity() }
                }
                .buttonStyle(IRButtonStyle(kind: .primary))
            }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 12)
        .background(RoundedRectangle(cornerRadius: 14).fill(IR.surface))
    }

    private var title: String {
        if !activity.activitiesEnabled { return "실시간 현황이 꺼져 있음" }
        return activity.isRunning ? "달리는 중" : "꺼져 있음"
    }

    @ViewBuilder
    private var detail: some View {
        if !activity.activitiesEnabled {
            Text("iPhone 설정 > 아일랜드 러너에서 켜 주세요")
        } else if activity.isRunning, let endsAt = model.activityEndsAt {
            let soon = endsAt.timeIntervalSinceNow < 30 * 60
            Text("잠금 화면에도 보임 · \(remainingText(until: endsAt)) 남음")
                .foregroundStyle(soon ? IR.accentText : IR.text2)
        } else if activity.isRunning {
            Text("잠금 화면에도 보임")
        } else {
            Text("\(model.selectedCharacter.name) · 아일랜드와 잠금 화면에 띄웁니다")
        }
    }
}
