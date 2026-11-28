// 캐릭터 목록(Shared/Characters.swift)과 속도 단계 경계(Shared/Metrics.swift) 테스트.
// 테스트 타깃은 앱에 붙지 않고 Shared 의 순수 파일만 같이 컴파일한다(project.yml SpikeTests).

import XCTest

final class CharacterAndSpeedTests: XCTestCase {
    // MARK: 캐릭터 목록

    func testTenCharactersWithUniqueIDs() {
        let ids = CharacterCatalog.all.map { $0.id }
        XCTAssertEqual(ids.count, 10)
        XCTAssertEqual(Set(ids).count, ids.count, "id 중복")
        XCTAssertEqual(Set(ids), ["dog", "rabbit", "turtle", "duck", "squirrel",
                                  "train", "bike", "skateboard", "balloon", "rocket"])
    }

    func testFreeCharactersAndPacks() {
        XCTAssertEqual(CharacterCatalog.characters(in: .free).map { $0.id }, ["turtle", "duck", "rocket"])
        XCTAssertEqual(Set(CharacterCatalog.characters(in: .animals).map { $0.id }), ["dog", "rabbit", "squirrel"])
        XCTAssertEqual(Set(CharacterCatalog.characters(in: .vehicles).map { $0.id }),
                       ["train", "bike", "skateboard", "balloon"])
        XCTAssertEqual(CharacterCatalog.info(CharacterCatalog.defaultID)?.isFree, true, "기본 캐릭터는 무료여야 한다")
        for character in CharacterCatalog.all {
            XCTAssertFalse(character.name.isEmpty)
            XCTAssertEqual(character.isFree, character.pack == .free)
        }
    }

    /// 파일 이름 규칙 {id}_{run_1..4, rest_1..2, still}[_L] (확장자·@3x 는 번들이 붙인다)
    func testFileNameRule() {
        XCTAssertEqual(CharacterCatalog.fileName(id: "dog", pose: "run_1", large: false), "dog_run_1")
        XCTAssertEqual(CharacterCatalog.fileName(id: "dog", pose: "still", large: true), "dog_still_L")
        let allowed = Set(["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"])
        for character in CharacterCatalog.all {
            let names = CharacterCatalog.fileNames(id: character.id)
            XCTAssertEqual(names.count, 14, character.id)
            XCTAssertEqual(Set(names).count, 14, "\(character.id) 이름 중복")
            for name in names {
                XCTAssertTrue(name.hasPrefix(character.id + "_"), name)
                var pose = String(name.dropFirst(character.id.count + 1))
                if pose.hasSuffix("_L") {
                    pose = String(pose.dropLast(2))
                }
                XCTAssertTrue(allowed.contains(pose), name)
            }
            XCTAssertEqual(names.filter { $0.hasSuffix("_L") }.count, 7, character.id)
        }
        // 서로 다른 캐릭터끼리 파일 이름이 겹치면 번들(평평하게 복사)에서 충돌한다.
        let every = CharacterCatalog.all.flatMap { CharacterCatalog.fileNames(id: $0.id) }
        XCTAssertEqual(Set(every).count, every.count)
    }

    // MARK: 속도 단계 경계 (0~9 쉼, 10~49 보통, 50~79 빠름, 80~ 최고)

    func testTierBoundaries() {
        let cases: [(value: Int, tier: Int)] = [
            (0, 0), (9, 0),
            (10, 1), (49, 1),
            (50, 2), (79, 2),
            (80, 3), (100, 3),
            (-5, 0), (150, 3),
        ]
        for c in cases {
            XCTAssertEqual(SpeedRule.tier(forPercent: c.value), c.tier, "값 \(c.value)")
        }
        XCTAssertEqual(SpeedRule.tier(forPercent: nil), 1, "모르면 보통")
        XCTAssertEqual(SpeedRule.bounds, [10, 50, 80])
    }

    func testLabelsAndPercentText() {
        XCTAssertEqual(SpeedRule.label(0), "쉼 · 한 바퀴 2초")
        XCTAssertEqual(SpeedRule.label(1), "보통 · 한 바퀴 1초")
        XCTAssertEqual(SpeedRule.percentText(42), "42%")
        XCTAssertEqual(SpeedRule.percentText(nil), "–")
        XCTAssertEqual(SpeedRule.percentText(130), "100%")
    }

    func testMetricKindRawValuesAreStable() {
        // ContentState 에 문자열로 저장된다. 바꾸면 떠 있던 활동을 못 읽는다.
        XCTAssertEqual(MetricKind.allCases.map { $0.rawValue }, ["cpu", "ram", "battery"])
    }
}
