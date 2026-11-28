// 그림 파일 이름을 정하는 단 한 곳. 뷰·위젯·테스트는 모두 여기서 이름을 받는다.
// Foundation 만 쓰므로 단위 테스트 타깃(SpikeTests)도 이 파일을 컴파일한다.
//
// art 값과 파일 (모두 @3x PNG, 번들 맨 위에 평평하게 복사됨 — project.yml 머리말 참고)
//   캐릭터 10종  id 와 파일 규칙은 Shared/Characters.swift (CharacterCatalog) 한 곳.
//                작은 칸(compact·minimal) 108px, 큰 칸(확장·잠금 화면·앱) 이름 끝 _L 240px. 바탕(base) 없음.
//   개발자 시험용(선택 화면에는 안 보임, 실행 인자 -art 와 설정 > 개발에서만)
//     hamster   옛 임시 햄스터 Assets/frames/hamsterold_*.png (바탕 hamsterold_bg 를 따로 깐다)
//     shape     1색 도형      Assets/frames/shape_1..4.png (CI 촬영 기본)
//   큰 칸 그림이 없는 시험용 두 묶음은 큰 칸에서도 같은 파일을 쓴다.
//   2라운드 그림(hamster2·penguin)은 11/29 정리했다. 모르는 값은 shape 로 그린다.

import Foundation

/// 그림 파일 이름. 파일은 Assets/frames/ (그래픽 디자이너 담당).
public struct ArtSet {
    /// 움직임 층 밑에 고정으로 깔 바탕 (없으면 nil)
    public let base: String?
    public let frames: [String]
    public let still: String

    /// 개발자 시험용 art 값
    public static let devArts = ["hamster", "shape"]
    /// 앱이 받아들이는 art 값 전체. 캐릭터 10종 + 시험용.
    public static var allArts: [String] { CharacterCatalog.all.map { $0.id } + devArts }
    public static var defaultArt: String { CharacterCatalog.defaultID }

    /// 단계별로 쓸 그림. 쉼은 호흡 2장, 나머지는 달리기 4장.
    /// large 가 true 면 확장·잠금 화면·앱용 큰 파일(_L, 240px)을 돌려준다.
    public static func forTier(_ tier: Int, art: String, large: Bool = false) -> ArtSet {
        let rest = FrameSchedule.plan(tier: tier).frameCount == 2
        if CharacterCatalog.info(art) != nil {
            let poses = rest ? ["rest_1", "rest_2"] : ["run_1", "run_2", "run_3", "run_4"]
            return ArtSet(base: nil,
                          frames: poses.map { CharacterCatalog.fileName(id: art, pose: $0, large: large) },
                          still: CharacterCatalog.fileName(id: art, pose: "still", large: large))
        }
        if art == "hamster" {
            if rest {
                return ArtSet(base: nil, frames: ["hamsterold_rest_1", "hamsterold_rest_2"], still: "hamsterold_still")
            }
            return ArtSet(base: "hamsterold_bg",
                          frames: ["hamsterold_run_1", "hamsterold_run_2", "hamsterold_run_3", "hamsterold_run_4"],
                          still: "hamsterold_still")
        }
        if rest {
            return ArtSet(base: nil, frames: ["shape_1", "shape_3"], still: "shape_1")
        }
        return ArtSet(base: nil, frames: ["shape_1", "shape_2", "shape_3", "shape_4"], still: "shape_1")
    }

    /// 이 art 가 모든 단계·두 크기에서 쓰는 파일 이름(확장자·@3x 없이) 전체. 테스트와 tools/check_art_files.py 가 쓴다.
    public static func requiredNames(art: String) -> Set<String> {
        var names = Set<String>()
        for large in [false, true] {
            for tier in 0..<FrameSchedule.tiers.count {
                let set = forTier(tier, art: art, large: large)
                names.formUnion(set.frames)
                names.insert(set.still)
                if let base = set.base { names.insert(base) }
            }
        }
        return names
    }
}

public enum SpikeConstants {
    public static let logSubsystem = "com.islandrunner.spike"
    public static let evenFont = "IRMaskEven"
    public static let oddFont = "IRMaskOdd"
    public static let fontFiles = ["IRMaskEven.ttf", "IRMaskOdd.ttf"]
    /// 축소 칸 캐릭터 크기(pt). 그림은 @3x 108px 이므로 표시 크기와 정확히 같다.
    public static let compactSize: CGFloat = 36
    /// 확장·잠금 화면 캐릭터 크기(pt). 그림은 @3x 240px.
    public static let largeSize: CGFloat = 80
    /// 아일랜드 축소 오른쪽 값 글자("42%")의 고정 폭(pt). 값이 바뀌어도 아일랜드 폭이 출렁이지 않게 한다.
    /// 14pt 반굵게 고정폭 숫자로 "42%" 가 약 29pt 라 20pt 로는 잘린다. 34pt 로 두고 "100%" 는 줄여 맞춘다.
    public static let trailingValueWidth: CGFloat = 34
    /// Live Activity 최대 수명(애플 문서: 8시간 동안 활성, 그 뒤 시스템이 끝냄)
    public static let activityLifetime: TimeInterval = 8 * 60 * 60
    /// 실행 인자 -mode 로 받을 수 있는 값 (뜻은 Shared/SpriteView.swift 머리말)
    public static let modes = ["sprite", "spritew", "p0", "p0w", "still", "probe0", "probe1", "probe2", "probe3"]
}
