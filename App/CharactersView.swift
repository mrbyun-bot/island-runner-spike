// 캐릭터 탭: 위 미리보기 무대(쉼·보통·빠름) + 아래 칸(기본 무료 3종 / 동물 팩 / 탈것·사물 팩).
// 디자인: design-round1 브랜치 design/spec-for-dev.md 2절, components.md 2·3·10절, screens/characters-dark.png
// MVP 라 구매는 없다. 잠긴 칸은 미리보기만 되고, 팩 시트의 구매 버튼은 꺼진 자리만 있다.

import SwiftUI

struct CharactersView: View {
    @ObservedObject var model: RunnerModel
    @ObservedObject var activity: ActivityController

    /// 미리보기 중인 캐릭터(화면 안에서만). nil 이면 고른 캐릭터.
    @State private var previewID: String? = nil
    /// 미리보기 속도(0 쉼, 1 보통, 2 빠름). nil 이면 지금 단계.
    @State private var previewTier: Int? = nil
    @State private var sheetPack: PackID? = nil

    @Environment(\.dynamicTypeSize) private var dynamicTypeSize

    private var shown: CharacterInfo {
        previewID.flatMap { CharacterCatalog.info($0) } ?? model.selectedCharacter
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                PreviewStage(character: shown,
                             isSelected: shown.id == model.selectedCharacterID,
                             tier: previewTier ?? min(model.tier, 2),
                             onTier: { previewTier = $0 },
                             onChoose: { choose(shown) },
                             onOpenPack: { sheetPack = shown.pack })

                VStack(alignment: .leading, spacing: 0) {
                    ForEach(PackID.allCases) { pack in
                        packSection(pack)
                    }
                }
                .padding(.horizontal, 16)
                .padding(.bottom, 24)
            }
        }
        .background(IR.background)
        .navigationTitle("캐릭터")
        .navigationBarTitleDisplayMode(.large)
        .sensoryFeedback(.selection, trigger: model.selectedCharacterID)
        .sheet(item: $sheetPack) { pack in
            PackSheet(pack: pack)
                .presentationDetents([.medium, .large])
                .presentationDragIndicator(.visible)
        }
    }

    private var columns: [GridItem] {
        let count = dynamicTypeSize >= .accessibility1 ? 2 : 3
        return Array(repeating: GridItem(.flexible(), spacing: 8, alignment: .top), count: count)
    }

    @ViewBuilder
    private func packSection(_ pack: PackID) -> some View {
        let characters = CharacterCatalog.characters(in: pack)
        HStack(alignment: .firstTextBaseline) {
            Text(pack.title)
                .font(.headline)
                .foregroundStyle(IR.text1)
            Spacer()
            if pack == .free {
                Text("무료 \(characters.count)종")
                    .font(.footnote)
                    .foregroundStyle(IR.text2)
            } else {
                Button {
                    sheetPack = pack
                } label: {
                    HStack(spacing: 4) {
                        Text("\(characters.count)종 보기")
                        Image(systemName: "chevron.right")
                    }
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(IR.accentText)
                    .frame(minHeight: 44)
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
            }
        }
        .padding(.top, 20)
        .padding(.bottom, 8)

        LazyVGrid(columns: columns, alignment: .leading, spacing: 16) {
            ForEach(characters) { character in
                CharacterTile(character: character,
                              isSelected: character.id == model.selectedCharacterID,
                              isPreviewing: previewID == character.id && !character.isFree,
                              isLocked: !character.isFree)
                    .onTapGesture { tap(character) }
            }
        }
    }

    private func tap(_ character: CharacterInfo) {
        previewID = character.id
        if character.isFree {
            choose(character)
        }
    }

    private func choose(_ character: CharacterInfo) {
        guard character.isFree else { return }
        Task { await model.selectCharacter(character.id) }
    }
}

// MARK: - 미리보기 무대

struct PreviewStage: View {
    let character: CharacterInfo
    let isSelected: Bool
    let tier: Int
    let onTier: (Int) -> Void
    let onChoose: () -> Void
    let onOpenPack: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .top, spacing: 16) {
                AppRunnerSprite(art: character.id, tier: tier, size: 116)
                VStack(alignment: .leading, spacing: 4) {
                    Text(character.name)
                        .font(.title2.weight(.bold))
                        .foregroundStyle(IR.stageText)
                    Text(statusLine)
                        .font(.footnote)
                        .foregroundStyle(character.isFree ? IR.stageText2 : IR.accent)
                    SpeedPicker(tier: tier, onTier: onTier)
                        .padding(.top, 8)
                    actionButton
                        .padding(.top, 4)
                }
            }
            HStack(spacing: 8) {
                Text("아일랜드에서는")
                    .font(.footnote)
                    .foregroundStyle(IR.stageText2)
                // 축소 아일랜드 실제 크기 흉내: 캐릭터 36pt(그림 108px 그대로)
                HStack {
                    AppRunnerSprite(art: character.id, tier: tier, size: SpikeConstants.compactSize)
                    Spacer()
                }
                .padding(.horizontal, 10)
                .frame(width: 120, height: 36)
                .clipped()
                .background(Capsule().stroke(IR.stageEdge, lineWidth: 1))
            }
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(IR.stage)
        .overlay(alignment: .bottom) {
            Rectangle().fill(IR.stageEdge).frame(height: 0.5)
        }
    }

    private var statusLine: String {
        if !character.isFree { return "미리보기 · \(character.pack.title)" }
        return isSelected ? "사용 중" : "무료"
    }

    @ViewBuilder
    private var actionButton: some View {
        if !character.isFree {
            Button("\(character.pack.title) 보기", action: onOpenPack)
                .buttonStyle(StageButtonStyle(primary: true))
        } else if !isSelected {
            Button("이 캐릭터로", action: onChoose)
                .buttonStyle(StageButtonStyle(primary: true))
        }
    }
}

/// 쉼·보통·빠름 3칸. 미리보기 속도만 바뀐다(아일랜드에는 영향 없음).
struct SpeedPicker: View {
    let tier: Int
    let onTier: (Int) -> Void

    var body: some View {
        HStack(spacing: 2) {
            ForEach(0..<3, id: \.self) { i in
                Button {
                    onTier(i)
                } label: {
                    Text(SpeedRule.name(i))
                        .font(.subheadline.weight(i == tier ? .semibold : .regular))
                        .foregroundStyle(i == tier ? IR.stageText : IR.stageText2)
                        .frame(maxWidth: .infinity, minHeight: 32)
                        .background(RoundedRectangle(cornerRadius: 7).fill(i == tier ? Color(white: 0.2) : Color.clear))
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityAddTraits(i == tier ? .isSelected : [])
            }
        }
        .padding(2)
        .background(RoundedRectangle(cornerRadius: 9).fill(Color(white: 0.11)))
        .frame(maxWidth: 260)
    }
}

// MARK: - 캐릭터 칸

struct CharacterTile: View {
    let character: CharacterInfo
    let isSelected: Bool
    let isPreviewing: Bool
    let isLocked: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            ZStack(alignment: .topTrailing) {
                ZStack {
                    IR.stage
                    // 칸 안 그림은 정지 포즈(칸 10개가 한꺼번에 움직이면 산만하다)
                    SpriteImage(name: CharacterCatalog.fileName(id: character.id, pose: "still", large: true), size: 72)
                        .opacity(isLocked && !isPreviewing ? 0.45 : 1)
                }
                .aspectRatio(1, contentMode: .fit)
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .overlay { border }

                badge
                    .padding(8)
            }
            Text(character.name)
                .font(.subheadline.weight(.semibold))
                .foregroundStyle(IR.text1)
                .lineLimit(1)
                .minimumScaleFactor(0.8)
            Text(stateText)
                .font(.caption)
                .foregroundStyle(isSelected || isPreviewing ? IR.accentText : IR.text2)
        }
        .contentShape(Rectangle())
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(accessibilityText)
        .accessibilityAddTraits(isSelected ? [.isButton, .isSelected] : .isButton)
    }

    private var stateText: String {
        if isSelected { return "사용 중" }
        if isPreviewing { return "미리보는 중" }
        return isLocked ? "팩에 포함" : "무료"
    }

    private var accessibilityText: String {
        if isSelected { return "\(character.name), 사용 중" }
        if isLocked { return "\(character.name), \(character.pack.title), 잠김. 누르면 미리보기" }
        return character.name
    }

    @ViewBuilder
    private var border: some View {
        if isSelected {
            RoundedRectangle(cornerRadius: 12).strokeBorder(IR.accent, lineWidth: 2)
        } else if isPreviewing {
            RoundedRectangle(cornerRadius: 12).strokeBorder(IR.accent, style: StrokeStyle(lineWidth: 1, dash: [4, 3]))
        } else {
            RoundedRectangle(cornerRadius: 12).strokeBorder(IR.stageEdge, lineWidth: 0.5)
        }
    }

    @ViewBuilder
    private var badge: some View {
        if isSelected {
            Image(systemName: "checkmark")
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(IR.accentInk)
                .frame(width: 22, height: 22)
                .background(Circle().fill(IR.accent))
        } else if isLocked {
            Image(systemName: "lock.fill")
                .font(.system(size: 10, weight: .semibold))
                .foregroundStyle(Color(white: 0.84))
                .frame(width: 22, height: 22)
                .background(Circle().fill(Color(white: 0.165)))
        }
    }
}

// MARK: - 팩 시트 (MVP: 구매 버튼 꺼짐)

struct PackSheet: View {
    let pack: PackID
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        let characters = CharacterCatalog.characters(in: pack)
        VStack(alignment: .leading, spacing: 16) {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 4) {
                    Text(pack.title)
                        .font(.title2.weight(.bold))
                        .foregroundStyle(IR.text1)
                    Text("\(characters.count)종 · 한 번 사면 계속 사용")
                        .font(.footnote)
                        .foregroundStyle(IR.text2)
                }
                Spacer()
                Button {
                    dismiss()
                } label: {
                    Image(systemName: "xmark")
                        .font(.system(size: 14, weight: .semibold))
                        .foregroundStyle(IR.text2)
                        .frame(width: 44, height: 44)
                        .background(Circle().fill(IR.surface2))
                }
                .buttonStyle(.plain)
                .accessibilityLabel("닫기")
            }
            HStack(spacing: 6) {
                ForEach(characters) { character in
                    VStack(spacing: 4) {
                        ZStack {
                            IR.stage
                            SpriteImage(name: CharacterCatalog.fileName(id: character.id, pose: "still", large: true),
                                        size: 44)
                        }
                        .aspectRatio(1, contentMode: .fit)
                        .clipShape(RoundedRectangle(cornerRadius: 8))
                        Text(character.name)
                            .font(.caption2)
                            .foregroundStyle(IR.text2)
                            .lineLimit(1)
                            .minimumScaleFactor(0.7)
                    }
                }
            }
            VStack(alignment: .leading, spacing: 6) {
                Text("아일랜드, 잠금 화면, 앱에서 모두 쓸 수 있습니다.")
                Text("CPU·메모리·배터리 값에 맞춰 같은 속도로 달립니다.")
            }
            .font(.footnote)
            .foregroundStyle(IR.text2)
            Spacer(minLength: 0)
            Button {
            } label: {
                Text("구매는 다음 업데이트부터")
                    .frame(maxWidth: .infinity)
            }
            .buttonStyle(IRButtonStyle(kind: .disabled))
            .disabled(true)
        }
        .padding(20)
        .background(IR.background)
    }
}
