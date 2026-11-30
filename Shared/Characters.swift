// 캐릭터·몸 색 목록. 캐릭터나 색을 더하거나 빼거나 팩을 옮길 때는 이 파일만 고친다.
// Foundation 만 쓰므로 단위 테스트 타깃(SpikeTests)도 이 파일을 컴파일한다.
//
// 그림 파일 규칙 (모두 @3x PNG, 투명 배경). 색은 앱에서 칠하지 않고 색마다 따로 그린 파일을 쓴다.
//   작은 칸(아일랜드 축소·최소, 36pt)   {id}_{색id}_{run_1..4, rest_1..2, still}@3x.png     108×108px
//   큰 칸(확장·잠금 화면·앱, 80pt)       {id}_{색id}_{...}_L@3x.png                           240×240px
//   예: horse_white_run_1@3x.png, pig_rose_still_L@3x.png
// 파일은 Assets/frames/characters/ 에 평평하게 둔다(번들도 평평하게 복사되므로 이름에 색을 넣어 겹치지 않게 했다).
// 그림은 tools/import_art.py --round N 이 그림 브랜치(art-roundN)에서 가져와 이 이름으로 넣는다.
// tools/check_art_files.py 가 이 파일의 캐릭터 id·색 id 를 읽어 파일·크기를 점검한다.
// id 와 색 id 에는 밑줄(_)을 쓰지 않는다(파일 이름을 나눌 때 헷갈리지 않게, 테스트가 확인).

import Foundation

/// 캐릭터가 속한 묶음. 무료가 아닌 팩은 StoreKit 상품이 될 자리(MVP 는 구매 없음).
public enum PackID: String, Codable, CaseIterable, Identifiable {
    case free
    case animals
    case vehicles

    public var id: String { rawValue }

    public var title: String {
        switch self {
        case .free: return "기본"
        case .animals: return "동물 팩"
        case .vehicles: return "탈것·사물 팩"
        }
    }
}

/// 몸 색 하나. hex 는 앱의 색 점에만 쓴다(그림은 색별 파일).
public struct BodyColor: Identifiable, Hashable {
    public let id: String
    /// 화면에 보이는 한국어 이름
    public let name: String
    /// 색 점 색(0xRRGGBB). 그림 브랜치 colors.json 의 hex 와 같아야 한다(tools/import_art.py 가 대조).
    public let hex: UInt32

    public init(id: String, name: String, hex: UInt32) {
        self.id = id
        self.name = name
        self.hex = hex
    }
}

public enum BodyColorCatalog {
    /// 화면에 보이는 순서 그대로 (art/round15/colorways/colors.json 순서)
    public static let all: [BodyColor] = [
        BodyColor(id: "white", name: "흰색", hex: 0xF4F1EC),
        BodyColor(id: "milktea", name: "밀크티", hex: 0xD9BCA3),
        BodyColor(id: "stone", name: "돌회색", hex: 0xB9B1A8),
        BodyColor(id: "caramel", name: "캐러멜", hex: 0xC99A78),
        BodyColor(id: "mugwort", name: "쑥", hex: 0xA6BF8E),
        BodyColor(id: "mint", name: "민트", hex: 0x8FD9BE),
        BodyColor(id: "sky", name: "하늘", hex: 0xA9D7FF),
        BodyColor(id: "lavender", name: "라벤더", hex: 0xBDB4E8),
        BodyColor(id: "rose", name: "장미", hex: 0xE9A9B8),
    ]

    /// 모든 캐릭터가 갖는 색. 캐릭터 기본색이 없거나 잘못됐을 때도 이 색.
    public static let defaultID = "white"

    public static func info(_ id: String) -> BodyColor? {
        all.first { $0.id == id }
    }
}

public struct CharacterInfo: Identifiable, Hashable {
    /// 파일 이름 앞부분과 같다. 예: "horse" → horse_white_run_1@3x.png
    public let id: String
    /// 화면에 보이는 한글 이름
    public let name: String
    public let pack: PackID
    /// 처음 골랐을 때의 몸 색(사용자가 바꾸면 그 색이 저장된다)
    public let defaultColor: String

    public init(id: String, name: String, pack: PackID, defaultColor: String = BodyColorCatalog.defaultID) {
        self.id = id
        self.name = name
        self.pack = pack
        self.defaultColor = defaultColor
    }

    public var isFree: Bool { pack == .free }
}

public enum CharacterCatalog {
    /// 화면에 보이는 순서 그대로 (사용자 확정 11/30: 말·치타·돼지·사슴·사람).
    /// 팩 구분은 아직 정하지 않아 모두 기본(무료)으로 둔다. 팩이 정해지면 pack 만 고친다.
    /// 기본색(사용자 확정 2026-11-30): 치타 캐러멜, 돼지 장미, 나머지 흰색.
    /// 사람은 남자(runnerm)·여자(runnerf). 색 id 9개를 옷 조합으로 쓴다(art/round19/colorways/runner_outfits.json).
    /// 12/1 사용자 선택: 심전도(ecg)·선 사람(stick)을 맨 앞에, 처음 켜면 심전도.
    public static let all: [CharacterInfo] = [
        CharacterInfo(id: "ecg", name: "심전도", pack: .free, defaultColor: "mint"),
        CharacterInfo(id: "stick", name: "선 사람", pack: .free, defaultColor: "white"),
        CharacterInfo(id: "horse", name: "말", pack: .free, defaultColor: "white"),
        CharacterInfo(id: "cheetah", name: "치타", pack: .free, defaultColor: "caramel"),
        CharacterInfo(id: "pig", name: "돼지", pack: .free, defaultColor: "rose"),
        CharacterInfo(id: "deer", name: "사슴", pack: .free, defaultColor: "white"),
        CharacterInfo(id: "runnerm", name: "남자", pack: .free, defaultColor: "sky"),
        CharacterInfo(id: "runnerf", name: "여자", pack: .free, defaultColor: "sky"),
    ]

    /// 처음 켰을 때 고른 캐릭터. 무료이고 그림이 있어야 한다(테스트·check_art_files.py 가 확인).
    public static let defaultID = "ecg"

    /// 한 캐릭터가 갖는 그림 7가지(달리기 4, 쉼 2, 정지 1)
    public static let poses = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]

    public static func info(_ id: String) -> CharacterInfo? {
        all.first { $0.id == id }
    }

    public static func characters(in pack: PackID) -> [CharacterInfo] {
        all.filter { $0.pack == pack }
    }

    /// 이 캐릭터의 기본 몸 색 id. 목록에 없는 색이 적혀 있으면 흰색.
    public static func defaultColor(for id: String) -> String {
        guard let color = info(id)?.defaultColor, BodyColorCatalog.info(color) != nil else {
            return BodyColorCatalog.defaultID
        }
        return color
    }

    /// 파일 이름(확장자·@3x 없이). 예: fileName(id: "pig", color: "rose", pose: "run_1", large: true) = "pig_rose_run_1_L"
    public static func fileName(id: String, color: String, pose: String, large: Bool) -> String {
        "\(id)_\(color)_\(pose)\(large ? "_L" : "")"
    }

    /// 한 캐릭터·한 색의 그림 파일 이름 14개(작은 것 7 + 큰 것 7)
    public static func fileNames(id: String, color: String) -> [String] {
        [false, true].flatMap { large in poses.map { fileName(id: id, color: color, pose: $0, large: large) } }
    }

    /// 한 캐릭터의 모든 색 파일 이름(14 × 9 = 126개)
    public static func fileNames(id: String) -> [String] {
        BodyColorCatalog.all.flatMap { fileNames(id: id, color: $0.id) }
    }
}

/// 고른 캐릭터와 캐릭터별 몸 색 저장. 앱 전용 UserDefaults(무료 계정이라 App Group 없음).
/// 확장은 이것을 못 읽으므로 ContentState(character, color)로 넘긴다.
/// 테스트에서 UserDefaults(suiteName:) 를 넣어 저장·복원을 확인한다.
public struct CharacterChoiceStore {
    public static let characterKey = "selectedCharacterID"
    public static let colorKeyPrefix = "bodyColor."

    private let defaults: UserDefaults

    public init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    public static func colorKey(for id: String) -> String { colorKeyPrefix + id }

    /// 저장된 캐릭터 id. 없거나 목록에 없거나 무료가 아니거나 isUsable 이 false(그림 없음)면 기본 캐릭터.
    public func characterID(isUsable: (String) -> Bool = { _ in true }) -> String {
        let saved = defaults.string(forKey: Self.characterKey) ?? ""
        if let info = CharacterCatalog.info(saved), info.isFree, isUsable(saved) {
            return saved
        }
        return CharacterCatalog.defaultID
    }

    public func setCharacterID(_ id: String) {
        defaults.set(id, forKey: Self.characterKey)
    }

    /// 이 캐릭터에 저장된 색. 없거나 목록에 없는 색이면 캐릭터 기본색.
    public func color(for id: String) -> String {
        if let saved = defaults.string(forKey: Self.colorKey(for: id)), BodyColorCatalog.info(saved) != nil {
            return saved
        }
        return CharacterCatalog.defaultColor(for: id)
    }

    /// 목록에 없는 색은 저장하지 않는다(false).
    @discardableResult
    public func setColor(_ color: String, for id: String) -> Bool {
        guard BodyColorCatalog.info(color) != nil, CharacterCatalog.info(id) != nil else { return false }
        defaults.set(color, forKey: Self.colorKey(for: id))
        return true
    }
}
