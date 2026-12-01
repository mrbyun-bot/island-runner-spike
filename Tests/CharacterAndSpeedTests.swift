// 캐릭터·몸 색 목록, 파일 이름 규칙, 색 저장/복원(Shared/Characters.swift)과 속도 단계 경계(Shared/Metrics.swift) 테스트.
// 테스트 타깃은 앱에 붙지 않고 Shared 의 순수 파일만 같이 컴파일한다(project.yml SpikeTests).

import XCTest

final class CharacterAndSpeedTests: XCTestCase {
    // MARK: 캐릭터 목록 (11/30 확정: 말·치타·돼지·사슴·사람)

    func testFiveCharactersWithUniqueIDs() {
        let ids = CharacterCatalog.all.map { $0.id }
        XCTAssertEqual(ids, ["ecg", "stick", "horse", "cheetah", "pig", "deer", "runnerm", "runnerf"])
        XCTAssertEqual(Set(ids).count, ids.count, "id 중복")
        XCTAssertEqual(CharacterCatalog.info(CharacterCatalog.defaultID)?.isFree, true, "기본 캐릭터는 무료여야 한다")
        XCTAssertEqual(CharacterCatalog.defaultID, "ecg")
        for character in CharacterCatalog.all {
            XCTAssertFalse(character.name.isEmpty)
            XCTAssertEqual(character.isFree, character.pack == .free)
            XCTAssertFalse(character.id.contains("_"), "id 에 밑줄 금지: \(character.id)")
            XCTAssertNotNil(BodyColorCatalog.info(character.defaultColor), "\(character.id) 기본색이 목록에 없음")
        }
    }

    func testBodyColors() {
        let ids = BodyColorCatalog.all.map { $0.id }
        XCTAssertEqual(ids, ["white", "milktea", "stone", "caramel", "mugwort", "mint", "sky", "lavender", "rose"])
        XCTAssertEqual(Set(ids).count, ids.count)
        XCTAssertEqual(BodyColorCatalog.defaultID, "white")
        XCTAssertEqual(BodyColorCatalog.info("white")?.name, "흰색")
        XCTAssertEqual(BodyColorCatalog.info("white")?.hex, 0xF4F1EC)
        for color in BodyColorCatalog.all {
            XCTAssertFalse(color.id.contains("_"), "색 id 에 밑줄 금지: \(color.id)")
            XCTAssertFalse(color.name.isEmpty)
            XCTAssertLessThanOrEqual(color.hex, 0xFFFFFF)
        }
        // 기본색(사용자 확정 2026-11-30): 치타 캐러멜, 돼지 장미, 나머지 흰색
        let expected = ["ecg": "mint", "stick": "white", "horse": "white", "cheetah": "caramel", "pig": "rose", "deer": "white", "runnerm": "sky", "runnerf": "sky"]
        for character in CharacterCatalog.all {
            XCTAssertEqual(CharacterCatalog.defaultColor(for: character.id), expected[character.id], character.id)
        }
        XCTAssertEqual(CharacterCatalog.defaultColor(for: "없는캐릭터"), "white")
    }

    /// 파일 이름 규칙 {id}_{색id}_{run_1..4, rest_1..2, still}[_L] (확장자·@3x 는 번들이 붙인다)
    func testFileNameRule() {
        XCTAssertEqual(CharacterCatalog.fileName(id: "horse", color: "white", pose: "run_1", large: false),
                       "horse_white_run_1")
        XCTAssertEqual(CharacterCatalog.fileName(id: "pig", color: "rose", pose: "still", large: true),
                       "pig_rose_still_L")
        let allowed = Set(CharacterCatalog.poses)
        for character in CharacterCatalog.all {
            for color in BodyColorCatalog.all {
                let names = CharacterCatalog.fileNames(id: character.id, color: color.id)
                XCTAssertEqual(names.count, 14, character.id)
                XCTAssertEqual(Set(names).count, 14, "\(character.id) \(color.id) 이름 중복")
                let prefix = "\(character.id)_\(color.id)_"
                for name in names {
                    XCTAssertTrue(name.hasPrefix(prefix), name)
                    var pose = String(name.dropFirst(prefix.count))
                    if pose.hasSuffix("_L") {
                        pose = String(pose.dropLast(2))
                    }
                    XCTAssertTrue(allowed.contains(pose), name)
                }
                XCTAssertEqual(names.filter { $0.hasSuffix("_L") }.count, 7, character.id)
            }
            XCTAssertEqual(CharacterCatalog.fileNames(id: character.id).count, 14 * BodyColorCatalog.all.count)
        }
        // 캐릭터·색끼리 파일 이름이 겹치면 번들(평평하게 복사)에서 충돌한다. 시험용 그림 이름과도 겹치면 안 된다.
        let every = CharacterCatalog.all.flatMap { CharacterCatalog.fileNames(id: $0.id) }
        XCTAssertEqual(every.count, 5 * 9 * 14)
        XCTAssertEqual(Set(every).count, every.count)
        let dev = ArtSet.devArts.flatMap { ArtSet.requiredNames(art: $0) }
        XCTAssertTrue(Set(every).isDisjoint(with: dev))
    }

    // MARK: 고른 캐릭터·몸 색 저장/복원

    private func freshDefaults() -> (UserDefaults, String) {
        let suite = "CharacterChoiceStoreTests.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defaults.removePersistentDomain(forName: suite)
        return (defaults, suite)
    }

    func testColorSaveAndRestore() {
        let (defaults, suite) = freshDefaults()
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = CharacterChoiceStore(defaults: defaults)
        // 처음에는 캐릭터 기본색(흰색)
        XCTAssertEqual(store.color(for: "pig"), "white")
        XCTAssertTrue(store.setColor("rose", for: "pig"))
        XCTAssertTrue(store.setColor("caramel", for: "cheetah"))
        // 새로 만든 저장소(앱을 다시 켠 것과 같음)에서도 캐릭터마다 따로 복원
        let reopened = CharacterChoiceStore(defaults: defaults)
        XCTAssertEqual(reopened.color(for: "pig"), "rose")
        XCTAssertEqual(reopened.color(for: "cheetah"), "caramel")
        XCTAssertEqual(reopened.color(for: "horse"), "white")
        XCTAssertEqual(defaults.string(forKey: CharacterChoiceStore.colorKey(for: "pig")), "rose")
    }

    func testInvalidColorIsRejectedAndIgnored() {
        let (defaults, suite) = freshDefaults()
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = CharacterChoiceStore(defaults: defaults)
        XCTAssertFalse(store.setColor("gold", for: "pig"), "목록에 없는 색은 저장하지 않는다")
        XCTAssertFalse(store.setColor("rose", for: "turtle"), "목록에 없는 캐릭터는 저장하지 않는다")
        XCTAssertEqual(store.color(for: "pig"), "white")
        // 옛 버전·손으로 넣은 잘못된 값이 있어도 기본색으로
        defaults.set("gold", forKey: CharacterChoiceStore.colorKey(for: "deer"))
        XCTAssertEqual(store.color(for: "deer"), "white")
    }

    func testCharacterSaveAndRestore() {
        let (defaults, suite) = freshDefaults()
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = CharacterChoiceStore(defaults: defaults)
        XCTAssertEqual(store.characterID(), CharacterCatalog.defaultID)
        store.setCharacterID("deer")
        XCTAssertEqual(CharacterChoiceStore(defaults: defaults).characterID(), "deer")
        // 그림이 없는(준비 중) 캐릭터가 저장돼 있으면 기본 캐릭터
        store.setCharacterID("runnerf")
        XCTAssertEqual(store.characterID(isUsable: { $0 != "runnerf" }), CharacterCatalog.defaultID)
        XCTAssertEqual(store.characterID(isUsable: { _ in true }), "runnerf")
        // 7라운드 id(turtle)가 남아 있으면 기본 캐릭터
        defaults.set("turtle", forKey: CharacterChoiceStore.characterKey)
        XCTAssertEqual(store.characterID(), CharacterCatalog.defaultID)
    }

    func testStoreKeysAreStable() {
        // 키를 바꾸면 사용자가 고른 값이 사라진다. 11/29 판 키(selectedCharacterID)를 그대로 쓴다.
        XCTAssertEqual(CharacterChoiceStore.characterKey, "selectedCharacterID")
        XCTAssertEqual(CharacterChoiceStore.colorKey(for: "pig"), "bodyColor.pig")
    }

    // MARK: 속도 단계 경계 (12/1 5단계: <10 쉼, 10~ 걷기, 30~ 느림, 50~ 보통, 80~ 빠름)

    func testTierBoundaries() {
        let cases: [(value: Double, tier: Int)] = [
            (0, 0), (9.9, 0),
            (10, 1), (29.9, 1),
            (30, 2), (49.9, 2),
            (50, 3), (79.9, 3),
            (80, 4), (100, 4),
            (-5, 0), (150, 4),
        ]
        for c in cases {
            XCTAssertEqual(SpeedRule.tier(forValue: c.value), c.tier, "값 \(c.value)")
        }
        XCTAssertEqual(SpeedRule.tier(forValue: nil), 3, "모르면 보통")
        XCTAssertEqual(SpeedRule.tier(forValue: Double.nan), 3, "NaN 은 모름과 같음")
        XCTAssertEqual(SpeedRule.bounds, [10, 30, 50, 80])
        XCTAssertEqual(SpeedRule.segmentWeights, [10, 20, 20, 30, 20])
    }

    /// 앱이 실제로 넘기는 정수 % (반올림 값)
    func testTierBoundariesForIntegerPercent() {
        let cases: [(value: Int, tier: Int)] = [
            (9, 0), (10, 1), (29, 1), (30, 2), (49, 2), (50, 3), (79, 3), (80, 4),
        ]
        for c in cases {
            XCTAssertEqual(SpeedRule.tier(forPercent: c.value), c.tier, "값 \(c.value)")
        }
        XCTAssertEqual(SpeedRule.tier(forPercent: nil), FrameSchedule.normal, "모르면 보통")
    }

    func testTierNames() {
        XCTAssertEqual((0..<FrameSchedule.tiers.count).map { SpeedRule.name($0) }, ["쉼", "걷기", "느림", "보통", "빠름"])
        XCTAssertEqual(SpeedRule.name(-1), "쉼")
        XCTAssertEqual(SpeedRule.name(9), "빠름")
    }

    func testLabelsAndPercentText() {
        XCTAssertEqual(SpeedRule.label(0), "쉼 · 한 바퀴 2초")
        XCTAssertEqual(SpeedRule.label(1), "걷기 · 한 바퀴 2초")
        XCTAssertEqual(SpeedRule.label(2), "느림 · 한 바퀴 1.5초")
        XCTAssertEqual(SpeedRule.label(3), "보통 · 한 바퀴 1초")
        XCTAssertEqual(SpeedRule.label(4), "빠름 · 한 바퀴 0.5초")
        XCTAssertEqual(SpeedRule.secondsText(1.0 / 3.0), "0.33")
        XCTAssertEqual(SpeedRule.secondsText(0.05), "0.05")
        XCTAssertEqual(SpeedRule.percentText(42), "42%")
        XCTAssertEqual(SpeedRule.percentText(nil), "–")
        XCTAssertEqual(SpeedRule.percentText(130), "100%")
    }

    func testMetricKindRawValuesAreStable() {
        // ContentState 에 문자열로 저장된다. 바꾸면 떠 있던 활동을 못 읽는다.
        XCTAssertEqual(MetricKind.allCases.map { $0.rawValue }, ["cpu", "ram", "battery"])
    }
}
