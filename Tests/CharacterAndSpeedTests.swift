// 캐릭터·몸 색 목록, 파일 이름 규칙, 색 저장/복원(Shared/Characters.swift)과 속도 단계 경계(Shared/Metrics.swift) 테스트.
// 테스트 타깃은 앱에 붙지 않고 Shared 의 순수 파일만 같이 컴파일한다(project.yml SpikeTests).

import XCTest

final class CharacterAndSpeedTests: XCTestCase {
    // MARK: 캐릭터 목록 (12/2 1.0 출시판: 선 사람 하나)

    func testCatalogForLaunch() {
        let ids = CharacterCatalog.all.map { $0.id }
        XCTAssertEqual(ids, ["stick"])
        XCTAssertTrue(CharacterCatalog.isSingle)
        XCTAssertEqual(Set(ids).count, ids.count, "id 중복")
        XCTAssertEqual(CharacterCatalog.info(CharacterCatalog.defaultID)?.isFree, true, "기본 캐릭터는 무료여야 한다")
        XCTAssertEqual(CharacterCatalog.defaultID, "stick")
        XCTAssertEqual(CharacterCatalog.info("stick")?.name, "선 사람")
        // 지운 캐릭터는 목록에 없다(그림이 번들에 없으므로)
        for gone in ["ecg", "horse", "cheetah", "pig", "deer", "runnerm", "runnerf", "hamster"] {
            XCTAssertNil(CharacterCatalog.info(gone), gone)
        }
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
        // 선 사람 기본색 흰색
        let expected = ["stick": "white"]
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
        XCTAssertEqual(every.count, CharacterCatalog.all.count * 9 * 14)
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
        XCTAssertEqual(store.color(for: "stick"), "white")
        XCTAssertTrue(store.setColor("rose", for: "stick"))
        // 새로 만든 저장소(앱을 다시 켠 것과 같음)에서도 복원
        let reopened = CharacterChoiceStore(defaults: defaults)
        XCTAssertEqual(reopened.color(for: "stick"), "rose")
        XCTAssertEqual(defaults.string(forKey: CharacterChoiceStore.colorKey(for: "stick")), "rose")
        XCTAssertTrue(store.setColor("mugwort", for: "stick"))
        XCTAssertEqual(CharacterChoiceStore(defaults: defaults).color(for: "stick"), "mugwort")
    }

    func testInvalidColorIsRejectedAndIgnored() {
        let (defaults, suite) = freshDefaults()
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = CharacterChoiceStore(defaults: defaults)
        XCTAssertFalse(store.setColor("gold", for: "stick"), "목록에 없는 색은 저장하지 않는다")
        XCTAssertFalse(store.setColor("rose", for: "pig"), "목록에 없는 캐릭터(12/2 에 뺌)는 저장하지 않는다")
        XCTAssertEqual(store.color(for: "stick"), "white")
        // 옛 버전·손으로 넣은 잘못된 값이 있어도 기본색으로
        defaults.set("gold", forKey: CharacterChoiceStore.colorKey(for: "stick"))
        XCTAssertEqual(store.color(for: "stick"), "white")
    }

    func testCharacterSaveAndRestore() {
        let (defaults, suite) = freshDefaults()
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = CharacterChoiceStore(defaults: defaults)
        XCTAssertEqual(store.characterID(), CharacterCatalog.defaultID)
        store.setCharacterID("stick")
        XCTAssertEqual(CharacterChoiceStore(defaults: defaults).characterID(), "stick")
        // 이전 판에서 심전도·말을 골라 두었던 사용자도 선 사람으로(지운 캐릭터)
        for old in ["ecg", "horse", "runnerf", "turtle"] {
            defaults.set(old, forKey: CharacterChoiceStore.characterKey)
            XCTAssertEqual(store.characterID(), CharacterCatalog.defaultID, old)
        }
        // 저장된 캐릭터의 그림이 번들에 없으면(isUsable false) 기본 캐릭터
        store.setCharacterID("stick")
        XCTAssertEqual(store.characterID(isUsable: { _ in true }), "stick")
        XCTAssertEqual(store.characterID(isUsable: { _ in false }), CharacterCatalog.defaultID)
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
        // (30~49.9 가 느림인 것은 slowTierEnabled 가 true 일 때. false 로 바꾸면 이 테스트의 느림 줄을 걷기로 고친다)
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
