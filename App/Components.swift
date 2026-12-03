// 화면 부품. 이름과 값은 design-round1 브랜치 design/components.md 를 따른다.
// 무대(검정)는 다크·라이트와 상관없이 검정이고, 무대 안 글자는 뼈색·주황 고정.

import SwiftUI

// MARK: - 앱 안 캐릭터 (TimelineView 로 부드럽게)

/// 앱 안에서는 위젯 제약이 없으므로 마스크 타이머 대신 TimelineView 로 프레임을 바꾼다.
/// 프레임 순서·한 바퀴 시간은 위젯과 같은 FrameSchedule 계산(designedFrame)을 쓴다.
/// 손쉬운 사용 "동작 줄이기"가 켜져 있으면 정지 포즈 한 장.
struct AppRunnerSprite: View {
    let art: String
    var color: String = BodyColorCatalog.defaultID
    let tier: Int
    let size: CGFloat
    @State private var anchor = Date()
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let plan = FrameSchedule.plan(tier: tier)
        let assets = ArtSet.forTier(tier, art: art, color: ArtFiles.resolvedColor(id: art, color: color),
                                    large: size > SpikeConstants.compactSize)
        Group {
            if reduceMotion {
                SpriteImage(name: assets.still, size: size)
            } else {
                // 장당 0.125초(빠름)와 0.375초(느림)를 모두 늦지 않게 1/24초마다 다시 그린다.
                TimelineView(.animation(minimumInterval: 1.0 / 24.0, paused: false)) { context in
                    let elapsed = context.date.timeIntervalSince(anchor)
                    let index = FrameSchedule.designedFrame(plan, elapsed: elapsed)
                    ZStack {
                        if let base = assets.base {
                            SpriteImage(name: base, size: size)
                        }
                        SpriteImage(name: assets.frames[min(index, assets.frames.count - 1)], size: size)
                    }
                }
            }
        }
        .frame(width: size, height: size)
        .accessibilityHidden(true)
    }
}

// MARK: - 지표 띠 (CPU · 메모리 · 배터리)

struct MetricStrip: View {
    let snapshot: MetricSnapshot

    var body: some View {
        HStack(spacing: 0) {
            MetricCell(metric: .cpu, value: snapshot.cpu, unit: "%", charging: false)
            Rectangle().fill(IR.hairline).frame(width: 0.5)
            MetricCell(metric: .ram, value: snapshot.ram, unit: "%", charging: false)
            Rectangle().fill(IR.hairline).frame(width: 0.5)
            MetricCell(metric: .battery, value: snapshot.battery, unit: "%", charging: snapshot.charging)
        }
        .fixedSize(horizontal: false, vertical: true)
        .overlay(alignment: .bottom) {
            Rectangle().fill(IR.hairline).frame(height: 0.5)
        }
    }
}

struct MetricCell: View {
    let metric: MetricKind
    let value: Int?
    let unit: String
    let charging: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(metric.title)
                .font(.caption2.weight(.medium))
                .tracking(0.6)
                .foregroundStyle(IR.text3)
            HStack(alignment: .firstTextBaseline, spacing: 2) {
                Text(value.map { "\($0)" } ?? "–")
                    .font(.title2.weight(.semibold))
                    .monospacedDigit()
                    .foregroundStyle(isLow ? IR.background : IR.color(for: metric, value: value))
                    .padding(.horizontal, isLow ? 4 : 0)
                    .background(isLow ? IR.text1 : Color.clear)
                Text(unit)
                    .font(.footnote)
                    .foregroundStyle(IR.text2)
                if charging {
                    Image(systemName: "bolt.fill")
                        .font(.system(size: 12))
                        .foregroundStyle(IR.text2)
                }
            }
            // 액정 세그먼트처럼 10칸으로 끊은 막대. 칸 하나 = 10%
            HStack(spacing: 2) {
                ForEach(0..<10, id: \.self) { i in
                    Rectangle().fill(i < filledCells ? IR.text1 : IR.surface2)
                }
            }
            .frame(height: 4)
        }
        .padding(.vertical, 14)
        .padding(.horizontal, 16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(metric.title) \(value.map { "\($0)퍼센트" } ?? "모름")")
    }

    private var filledCells: Int {
        guard let v = value else { return 0 }
        return min(10, max(0, Int((Double(v) / 10).rounded())))
    }

    /// 배터리 20% 이하: 색 대신 반전 칸(액정색 바탕에 먹 글자)
    private var isLow: Bool {
        metric == .battery && (value ?? 100) <= 20
    }
}

// MARK: - 속도 단계 자

/// 5칸 비율 10:20:20:30:20 (쉼 0~9 / 걷기 10~29 / 느림 30~49 / 보통 50~79 / 빠름 80~100, SpeedRule.bounds).
/// 지금 칸만 액정색 채움, 2pt 세로선이 실제 값 위치.
struct TierRuler: View {
    let tier: Int
    let value: Int?

    private let weights: [CGFloat] = SpeedRule.segmentWeights.map { CGFloat($0) }

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            GeometryReader { proxy in
                let gap: CGFloat = 2
                let usable = proxy.size.width - gap * CGFloat(weights.count - 1)
                ZStack(alignment: .leading) {
                    HStack(spacing: gap) {
                        ForEach(0..<weights.count, id: \.self) { i in
                            ZStack(alignment: .leading) {
                                Rectangle().fill(i == tier ? IR.text1 : IR.surface2)
                                Text(SpeedRule.name(i))
                                    .font(.footnote.weight(i == tier ? .semibold : .regular))
                                    .foregroundStyle(i == tier ? IR.background : IR.text2)
                                    .lineLimit(1)
                                    .minimumScaleFactor(0.7)
                                    .padding(.leading, 6)
                            }
                            .frame(width: usable * weights[i] / 100)
                        }
                    }
                    if let v = value {
                        // 현재 칸이 액정색 채움이라 같은 색 선은 안 보였다(12/3). 바탕색 선에 액정색 테두리를 둘러,
                        // 칸 안에서는 어두운 선으로, 칸 밖(위아래로 튀어나온 부분)에서는 밝은 윤곽으로 보이게 한다.
                        Rectangle()
                            .fill(IR.background)
                            .overlay(Rectangle().stroke(IR.text1, lineWidth: 1))
                            .frame(width: 4, height: proxy.size.height + 12)
                            .offset(x: markerX(v, usable: usable, gap: gap) - 2)
                    }
                }
            }
            .frame(height: 32)
            // 눈금 글자: 칸 경계(10%, 30%, 50%, 80%) 바로 아래에 왼쪽을 맞춘다.
            GeometryReader { proxy in
                let bounds = SpeedRule.bounds
                let usable = proxy.size.width - 2 * CGFloat(bounds.count)
                ZStack(alignment: .topLeading) {
                    Text("0")
                    ForEach(0..<bounds.count, id: \.self) { i in
                        Text("\(bounds[i])%")
                            .offset(x: usable * CGFloat(bounds[i]) / 100 + 2 * CGFloat(i + 1))
                    }
                }
                .font(.caption2)
                .monospacedDigit()
                .foregroundStyle(IR.text3)
            }
            .frame(height: 18)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("속도 단계 \(SpeedRule.name(tier))")
    }

    private func markerX(_ v: Int, usable: CGFloat, gap: CGFloat) -> CGFloat {
        let p = CGFloat(min(max(v, 0), 100))
        var x = usable * p / 100
        for bound in SpeedRule.bounds where v >= bound {
            x += gap
        }
        return x
    }
}

// MARK: - 최근 60초 그래프

struct Sparkline: View {
    let values: [Int?]
    let color: Color

    var body: some View {
        GeometryReader { proxy in
            let w = proxy.size.width
            let h = proxy.size.height
            ZStack {
                ForEach([25, 50, 75], id: \.self) { line in
                    Path { p in
                        let y = h - h * CGFloat(line) / 100
                        p.move(to: CGPoint(x: 0, y: y))
                        p.addLine(to: CGPoint(x: w, y: y))
                    }
                    .stroke(IR.stageEdge, lineWidth: 0.5)
                }
                Path { p in
                    var started = false
                    // 오른쪽 끝이 지금, 왼쪽 끝이 60초 전. 기록이 60개보다 적으면 오른쪽부터 채운다.
                    for (i, value) in values.enumerated() {
                        guard let v = value else { continue }
                        let x = w * CGFloat(60 - values.count + i) / 59
                        let y = h - h * CGFloat(min(max(v, 0), 100)) / 100
                        if started {
                            p.addLine(to: CGPoint(x: x, y: y))
                        } else {
                            p.move(to: CGPoint(x: x, y: y))
                            started = true
                        }
                    }
                }
                .stroke(color, style: StrokeStyle(lineWidth: 1.5, lineCap: .round, lineJoin: .round))
            }
        }
    }
}

// MARK: - 버튼

enum IRButtonKind {
    case primary
    case secondary
    case disabled
}

struct IRButtonStyle: ButtonStyle {
    let kind: IRButtonKind

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.headline)
            .padding(.horizontal, 18)
            .frame(minHeight: 40)
            .foregroundStyle(foreground)
            .background(Capsule().fill(background))
            .contentShape(Capsule())
            .opacity(configuration.isPressed ? 0.8 : 1)
            .frame(minHeight: 44)
    }

    private var foreground: Color {
        switch kind {
        case .primary: return IR.accentInk
        case .secondary: return IR.text1
        case .disabled: return IR.text2
        }
    }

    private var background: Color {
        switch kind {
        case .primary: return IR.accent
        case .secondary, .disabled: return IR.surface2
        }
    }
}

/// 무대 안 보조 버튼(무대는 늘 검정이라 다크 값 고정)
struct StageButtonStyle: ButtonStyle {
    let primary: Bool

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.headline)
            .padding(.horizontal, 18)
            .frame(minHeight: 40)
            .foregroundStyle(primary ? IR.accentInk : IR.stageText2)
            .background(Capsule().fill(primary ? IR.accent : Color(white: 0.133)))
            .contentShape(Capsule())
            .opacity(configuration.isPressed ? 0.8 : 1)
            .frame(minHeight: 44)
    }
}

/// 구역 제목 (왼쪽 제목, 오른쪽 보조 글)
struct SectionHeader: View {
    let title: String
    var trailing: String?

    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(title)
                .font(.headline)
                .foregroundStyle(IR.text1)
            Spacer()
            if let trailing = trailing {
                Text(trailing)
                    .font(.footnote)
                    .foregroundStyle(IR.text2)
            }
        }
        .padding(.top, 20)
        .padding(.bottom, 8)
    }
}

/// 남은 시간 "5시간 48분"
func remainingText(until end: Date, now: Date = Date()) -> String {
    let seconds = max(0, Int(end.timeIntervalSince(now)))
    let h = seconds / 3600
    let m = (seconds % 3600) / 60
    if h > 0 { return "\(h)시간 \(m)분" }
    return "\(m)분"
}
