// 캐릭터 목록. 캐릭터를 더하거나 빼거나 팩을 옮길 때는 이 파일의 `all` 만 고친다.
// Foundation 만 쓰므로 단위 테스트 타깃(SpikeTests)도 이 파일을 컴파일한다.
//
// 그림 파일 규칙 (그래픽 디자이너와 맞춘 것, 모두 @3x PNG, 투명 배경)
//   작은 칸(아일랜드 축소·최소, 36pt)   {id}_{run_1..4, rest_1..2, still}@3x.png   108×108px
//   큰 칸(확장·잠금 화면·앱, 80pt)       {id}_{...}_L@3x.png                         240×240px
// 파일은 Assets/frames/characters/ 에 평평하게 둔다. 다음 라운드 그림은 같은 이름으로 덮어쓰기만 하면 된다.
// tools/check_art_files.py 가 이 파일의 id 목록을 읽어 파일·크기를 점검한다.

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

public struct CharacterInfo: Identifiable, Hashable {
    /// 파일 이름 앞부분과 같다. 예: "dog" → dog_run_1@3x.png
    public let id: String
    /// 화면에 보이는 한글 이름
    public let name: String
    public let pack: PackID

    public init(id: String, name: String, pack: PackID) {
        self.id = id
        self.name = name
        self.pack = pack
    }

    public var isFree: Bool { pack == .free }
}

public enum CharacterCatalog {
    /// 화면에 보이는 순서 그대로. 무료 3종 후보(turtle, duck, rocket)는 사용자 확정 전 임시값.
    public static let all: [CharacterInfo] = [
        CharacterInfo(id: "turtle", name: "거북이", pack: .free),
        CharacterInfo(id: "duck", name: "오리", pack: .free),
        CharacterInfo(id: "rocket", name: "로켓", pack: .free),
        CharacterInfo(id: "dog", name: "강아지", pack: .animals),
        CharacterInfo(id: "rabbit", name: "토끼", pack: .animals),
        CharacterInfo(id: "squirrel", name: "다람쥐", pack: .animals),
        CharacterInfo(id: "train", name: "기차", pack: .vehicles),
        CharacterInfo(id: "bike", name: "자전거", pack: .vehicles),
        CharacterInfo(id: "skateboard", name: "스케이트보드", pack: .vehicles),
        CharacterInfo(id: "balloon", name: "풍선", pack: .vehicles),
    ]

    /// 처음 켰을 때 고른 캐릭터. 무료여야 한다(테스트가 확인).
    public static let defaultID = "turtle"

    /// 한 캐릭터가 갖는 그림 7가지(달리기 4, 쉼 2, 정지 1)
    public static let poses = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]

    public static func info(_ id: String) -> CharacterInfo? {
        all.first { $0.id == id }
    }

    public static func characters(in pack: PackID) -> [CharacterInfo] {
        all.filter { $0.pack == pack }
    }

    /// 파일 이름(확장자·@3x 없이). 예: fileName(id: "dog", pose: "run_1", large: true) = "dog_run_1_L"
    public static func fileName(id: String, pose: String, large: Bool) -> String {
        "\(id)_\(pose)\(large ? "_L" : "")"
    }

    /// 이 캐릭터의 그림 파일 이름 14개(작은 것 7 + 큰 것 7)
    public static func fileNames(id: String) -> [String] {
        [false, true].flatMap { large in poses.map { fileName(id: id, pose: $0, large: large) } }
    }
}
