// 캐릭터 탭: 위 미리보기 무대(쉼·걷기·느림·보통·빠름 + 몸 색 9개) + 아래 칸(팩별, 캐릭터가 없는 팩은 숨김).
// 디자인: design-round1 브랜치 design/spec-for-dev.md 2절, components.md 2·3·10절, screens/characters-dark.png
// 몸 색 줄은 스펙에 없어 같은 방향(검정 무대 안, 뼈색 글자, 선택은 주황 고리)으로 더했다.
// MVP 라 구매는 없다. 잠긴 칸은 미리보기만 되고, 팩 시트의 구매 버튼은 꺼진 자리만 있다.
// 그림 파일이 아직 없는 캐릭터(ArtFiles.isAvailable == false, 예: 16라운드 전 사람)는 "준비 중" 칸으로 보이고 누를 수 없다.
//
// 1.0(12/2): 캐릭터가 선 사람 하나뿐이라(CharacterCatalog.isSingle) 이 탭은 "색 고르기" 화면이 된다.
//   위 무대(미리보기·속도 5칸) + 아래 색 9칸(그 색으로 그린 선 사람 정지 그림 + 색 이름). 팩 칸·"이 캐릭터로" 버튼은 숨긴다.
//   캐릭터를 다시 늘리면 코드를 고치지 않아도 예전 모양으로 돌아간다.

import SwiftUI

struct CharactersView: View {
    @ObservedObject var model: RunnerModel
    @ObservedObject var activity: ActivityController

    /// 미리보기 중인 캐릭터(화면 안에서만). nil 이면 고른 캐릭터.
    @State private var previewID: String? = nil
    /// 미리보기 속도(0 쉼 … 4 빠름). nil 이면 지금 단계.
    @State private var previewTier: Int? = nil
    @State private var sheetPack: PackID? = nil

    @Environment(\.dynamicTypeSize) private var dynamicTypeSize

    private var shown: CharacterInfo {
        previewID.flatMap { CharacterCatalog.info($0) } ?? model.selectedCharacter
    }

    /// 무대에 보일 몸 색. 고른 캐릭터면 지금 색, 미리보기 중이면 그 캐릭터에 저장된 색.
    private var shownColor: String {
        shown.id == model.selectedCharacterID ? model.selectedColorID : model.savedColor(for: shown.id)
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                PreviewStage(character: shown,
                             color: shownColor,
                             isSelected: shown.id == model.selectedCharacterID,
                             single: CharacterCatalog.isSingle,
                             tier: previewTier ?? model.tier,
                             onTier: { previewTier = $0 },
                             onColor: { color in Task { await model.selectColor(color) } },
                             onChoose: { choose(shown) },
                             onOpenPack: { sheetPack = shown.pack })

                if CharacterCatalog.isSingle {
                    ColorGrid(characterID: model.selectedCharacterID,
                              selected: model.selectedColorID,
                              columns: columns,
                              onSelect: { color in Task { await model.selectColor(color) } })
                        .padding(.horizontal, 16)
                        .padding(.bottom, 24)
                } else {
                    VStack(alignment: .leading, spacing: 0) {
                        ForEach(PackID.allCases) { pack in
                            packSection(pack)
                        }
                    }
                    .padding(.horizontal, 16)
                    .padding(.bottom, 24)
                }
            }
        }
        .background(IR.background)
        .navigationTitle(CharacterCatalog.isSingle ? "색 고르기" : "캐릭터")
        .navigationBarTitleDisplayMode(.large)
        .sensoryFeedback(.selection, trigger: model.selectedCharacterID)
        .sensoryFeedback(.selection, trigger: model.selectedColorID)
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
        if !characters.isEmpty {
            packHeader(pack, count: characters.count)
            LazyVGrid(columns: columns, alignment: .leading, spacing: 16) {
                ForEach(characters) { character in
                    let ready = ArtFiles.isAvailable(character.id)
                    CharacterTile(character: character,
                                  color: model.savedColor(for: character.id),
                                  isSelected: character.id == model.selectedCharacterID,
                                  isPreviewing: previewID == character.id && !character.isFree,
                                  isLocked: !character.isFree,
                                  isReady: ready)
                        .onTapGesture { tap(character) }
                }
            }
        }
    }

    @ViewBuilder
    private func packHeader(_ pack: PackID, count: Int) -> some View {
        HStack(alignment: .firstTextBaseline) {
            Text(pack.title)
                .font(.headline)
                .foregroundStyle(IR.text1)
            Spacer()
            if pack == .free {
                Text("무료 \(count)종")
                    .font(.footnote)
                    .foregroundStyle(IR.text2)
            } else {
                Button {
                    sheetPack = pack
                } label: {
                    HStack(spacing: 4) {
                        Text("\(count)종 보기")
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
    }

    private func tap(_ character: CharacterInfo) {
        // 그림이 아직 없는 캐릭터는 미리보기도 고르기도 안 된다
        guard ArtFiles.isAvailable(character.id) else { return }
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
    let color: String
    let isSelected: Bool
    /// 캐릭터가 하나뿐인지. true 면 이름 아래 줄에 색 이름을 보이고, 색 점 줄·고르기 버튼은 숨긴다(아래 색 칸이 대신함).
    var single: Bool = false
    let tier: Int
    let onTier: (Int) -> Void
    let onColor: (String) -> Void
    let onChoose: () -> Void
    let onOpenPack: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .top, spacing: 16) {
                AppRunnerSprite(art: character.id, color: color, tier: tier, size: 116)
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
            // 몸 색은 고른 캐릭터에만 바꿀 수 있다(잠긴 캐릭터 미리보기 중에는 숨김). 캐릭터가 하나면 아래 색 칸이 대신한다.
            if isSelected && !single {
                BodyColorPicker(characterID: character.id, selected: color, onSelect: onColor)
            }
            HStack(spacing: 8) {
                Text("아일랜드에서는")
                    .font(.footnote)
                    .foregroundStyle(IR.stageText2)
                // 축소 아일랜드 실제 크기 흉내: 캐릭터 36pt(그림 108px 그대로)
                HStack {
                    AppRunnerSprite(art: character.id, color: color, tier: tier, size: SpikeConstants.compactSize)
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
        if single { return "몸 색 · \(BodyColorCatalog.info(color)?.name ?? "")" }
        if !character.isFree { return "미리보기 · \(character.pack.title)" }
        return isSelected ? "사용 중" : "무료"
    }

    @ViewBuilder
    private var actionButton: some View {
        if single {
            EmptyView()
        } else if !character.isFree {
            Button("\(character.pack.title) 보기", action: onOpenPack)
                .buttonStyle(StageButtonStyle(primary: true))
        } else if !isSelected {
            Button("이 캐릭터로", action: onChoose)
                .buttonStyle(StageButtonStyle(primary: true))
        }
    }
}

/// 쉼·걷기·느림·보통·빠름 5칸. 미리보기 속도만 바뀐다(아일랜드에는 영향 없음).
struct SpeedPicker: View {
    let tier: Int
    let onTier: (Int) -> Void

    var body: some View {
        HStack(spacing: 2) {
            ForEach(0..<FrameSchedule.tiers.count, id: \.self) { i in
                Button {
                    onTier(i)
                } label: {
                    Text(SpeedRule.name(i))
                        .font(.subheadline.weight(i == tier ? .semibold : .regular))
                        .foregroundStyle(i == tier ? IR.stageText : IR.stageText2)
                        .lineLimit(1)
                        .minimumScaleFactor(0.8)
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

/// 몸 색 9개: 제목 줄("몸 색 · 흰색") + 색 점 한 줄. 색만으로 구분하지 않도록 고른 색 이름을 글자로도 보인다.
/// 점은 지름 24pt, 누르는 곳은 칸 폭 × 44pt(9칸이라 393pt 기기에서 폭 약 40pt).
/// 그 색 그림이 번들에 없으면 흐리게 보이고 누를 수 없다.
struct BodyColorPicker: View {
    let characterID: String
    let selected: String
    let onSelect: (String) -> Void

    var body: some View {
        let available = ArtFiles.availableColors(for: characterID)
        VStack(alignment: .leading, spacing: 2) {
            HStack(spacing: 6) {
                Text("몸 색")
                    .foregroundStyle(IR.stageText2)
                Text(BodyColorCatalog.info(selected)?.name ?? "")
                    .fontWeight(.semibold)
                    .foregroundStyle(IR.stageText)
            }
            .font(.footnote)
            HStack(spacing: 0) {
                ForEach(BodyColorCatalog.all) { color in
                    let isOn = color.id == selected
                    let canUse = available.contains(color.id)
                    Button {
                        onSelect(color.id)
                    } label: {
                        ColorDot(hex: color.hex, isOn: isOn)
                            .opacity(canUse ? 1 : 0.25)
                            .frame(maxWidth: .infinity, minHeight: 44)
                            .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                    .disabled(!canUse)
                    .accessibilityLabel(canUse ? color.name : "\(color.name), 준비 중")
                    .accessibilityAddTraits(isOn ? .isSelected : [])
                }
            }
        }
    }
}

/// 색 점 하나. 고른 색은 바깥에 주황 고리(2pt, 점과 3pt 띄움).
struct ColorDot: View {
    let hex: UInt32
    let isOn: Bool

    var body: some View {
        ZStack {
            Circle()
                .strokeBorder(isOn ? IR.accent : Color.clear, lineWidth: 2)
                .frame(width: 34, height: 34)
            Circle()
                .fill(Color(uiColor: IR.hex(hex)))
                .frame(width: 24, height: 24)
        }
    }
}

// MARK: - 색 칸 (캐릭터가 하나일 때)

/// 몸 색 9칸. 칸마다 그 색으로 그린 정지 그림과 색 이름. 고른 칸은 주황 테두리와 체크.
/// 그 색 그림이 번들에 없으면 "준비 중"으로 흐리게 보이고 누를 수 없다.
struct ColorGrid: View {
    let characterID: String
    let selected: String
    let columns: [GridItem]
    let onSelect: (String) -> Void

    var body: some View {
        let available = ArtFiles.availableColors(for: characterID)
        VStack(alignment: .leading, spacing: 8) {
            Text("몸 색")
                .font(.headline)
                .foregroundStyle(IR.text1)
                .padding(.top, 20)
            LazyVGrid(columns: columns, alignment: .leading, spacing: 16) {
                ForEach(BodyColorCatalog.all) { color in
                    let canUse = available.contains(color.id)
                    let isOn = color.id == selected
                    Button {
                        onSelect(color.id)
                    } label: {
                        ColorTile(characterID: characterID, color: color, isOn: isOn, canUse: canUse)
                    }
                    .buttonStyle(.plain)
                    .disabled(!canUse)
                    .accessibilityLabel(canUse ? color.name : "\(color.name), 준비 중")
                    .accessibilityAddTraits(isOn ? [.isButton, .isSelected] : [.isButton])
                }
            }
        }
    }
}

struct ColorTile: View {
    let characterID: String
    let color: BodyColor
    let isOn: Bool
    let canUse: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            ZStack(alignment: .topTrailing) {
                ZStack {
                    IR.stage
                    if canUse {
                        SpriteImage(name: CharacterCatalog.fileName(id: characterID, color: color.id,
                                                                    pose: "still", large: true),
                                    size: 72)
                    } else {
                        Text("준비 중")
                            .font(.footnote)
                            .foregroundStyle(IR.stageText3)
                    }
                }
                .aspectRatio(1, contentMode: .fit)
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .overlay {
                    RoundedRectangle(cornerRadius: 12)
                        .strokeBorder(isOn ? IR.accent : IR.stageEdge, lineWidth: isOn ? 2 : 0.5)
                }
                if isOn {
                    Image(systemName: "checkmark")
                        .font(.system(size: 11, weight: .bold))
                        .foregroundStyle(IR.accentInk)
                        .frame(width: 22, height: 22)
                        .background(Circle().fill(IR.accent))
                        .padding(8)
                }
            }
            HStack(spacing: 6) {
                Circle()
                    .fill(Color(uiColor: IR.hex(color.hex)))
                    .frame(width: 10, height: 10)
                Text(color.name)
                    .font(.subheadline.weight(isOn ? .semibold : .regular))
                    .foregroundStyle(canUse ? IR.text1 : IR.text3)
                    .lineLimit(1)
            }
        }
        .contentShape(Rectangle())
    }
}

// MARK: - 캐릭터 칸

struct CharacterTile: View {
    let character: CharacterInfo
    /// 칸 그림의 몸 색(그 캐릭터에 저장된 색)
    let color: String
    let isSelected: Bool
    let isPreviewing: Bool
    let isLocked: Bool
    /// 그림 파일이 번들에 있는지. false 면 "준비 중"
    let isReady: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            ZStack(alignment: .topTrailing) {
                ZStack {
                    IR.stage
                    if isReady {
                        // 칸 안 그림은 정지 포즈(칸 여러 개가 한꺼번에 움직이면 산만하다)
                        SpriteImage(name: CharacterCatalog.fileName(id: character.id, color: color,
                                                                    pose: "still", large: true),
                                    size: 72)
                            .opacity(isLocked && !isPreviewing ? 0.45 : 1)
                    } else {
                        Text("준비 중")
                            .font(.footnote)
                            .foregroundStyle(IR.stageText3)
                    }
                }
                .aspectRatio(1, contentMode: .fit)
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .overlay { border }

                badge
                    .padding(8)
            }
            Text(character.name)
                .font(.subheadline.weight(.semibold))
                .foregroundStyle(isReady ? IR.text1 : IR.text3)
                .lineLimit(1)
                .minimumScaleFactor(0.8)
            Text(stateText)
                .font(.caption)
                .foregroundStyle(isSelected || isPreviewing ? IR.accentText : IR.text2)
        }
        .contentShape(Rectangle())
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(accessibilityText)
        .accessibilityAddTraits(traits)
    }

    private var traits: AccessibilityTraits {
        if !isReady { return [] }
        return isSelected ? [.isButton, .isSelected] : [.isButton]
    }

    private var stateText: String {
        if !isReady { return "그림 준비 중" }
        if isSelected { return "사용 중" }
        if isPreviewing { return "미리보는 중" }
        return isLocked ? "팩에 포함" : "무료"
    }

    private var accessibilityText: String {
        if !isReady { return "\(character.name), 준비 중. 아직 고를 수 없음" }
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
                            SpriteImage(name: CharacterCatalog.fileName(
                                            id: character.id,
                                            color: ArtFiles.resolvedColor(id: character.id,
                                                                          color: CharacterCatalog.defaultColor(for: character.id)),
                                            pose: "still", large: true),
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
