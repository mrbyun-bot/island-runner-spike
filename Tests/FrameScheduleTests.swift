// FrameSchedule 단위 테스트. tools/schedule.py 의 검증과 같은 내용을 Swift 쪽에서 한다.
// 이 서버에는 Swift 가 없어 R2(첫 맥 실행)에서 처음 돈다.

import XCTest

final class FrameScheduleTests: XCTestCase {
    /// 사용자 결정(12/1) 5단계 표 + 12/3 겹침: (단계, 한 바퀴 초, 격자 fps, 장당 격자 칸, 주기 초, 타이머 글자 수(schedule.py 출력))
    private let expected: [(tier: Int, loop: Double, grid: Int, holdCells: Int, cycle: Int, timers: Int)] = [
        (0, 2.0, 8, 8, 2, 4),      // 쉼 (겹침으로 2 → 4)
        (1, 2.0, 8, 4, 2, 8),      // 걷기
        (2, 1.5, 8, 3, 3, 16),     // 느림 (3초 주기)
        (3, 1.0, 8, 2, 2, 16),     // 보통
        (4, 0.5, 16, 2, 2, 32),    // 빠름 (가장 많음, 11/28 실기기 확인한 개수 그대로. 16 격자)
    ]

    func testLoopAndHoldMatchDecisionTable() {
        XCTAssertEqual(FrameSchedule.tiers.count, 5)
        for e in expected {
            let p = FrameSchedule.plan(tier: e.tier)
            XCTAssertEqual(p.gridFPS, e.grid, "단계 \(e.tier) 격자")
            XCTAssertEqual(p.loopSeconds, e.loop, accuracy: 1e-9, "단계 \(e.tier) 한 바퀴")
            XCTAssertEqual(p.holdCells, e.holdCells, "단계 \(e.tier) 장당 격자 칸")
            XCTAssertEqual(p.cycleSeconds, e.cycle, "단계 \(e.tier) 주기")
            XCTAssertEqual(p.timerTextCount, e.timers, "단계 \(e.tier) 타이머 글자 수")
            XCTAssertLessThanOrEqual(p.timerTextCount, 32, "단계 \(e.tier) 가 빠름(32개)보다 많으면 안 됨")
        }
        XCTAssertEqual(FrameSchedule.rest, 0)
        XCTAssertEqual(FrameSchedule.walk, 1)
        XCTAssertEqual(FrameSchedule.slow, 2)
        XCTAssertEqual(FrameSchedule.normal, 3)
        XCTAssertEqual(FrameSchedule.fast, 4)
    }

    /// 11/27~11/28 에 맥·실기기에서 돈 배치(쉼·보통·빠름)와 같은 시각의 타이머를 쓰는지. 겹침 없는 방식(overlap: false)으로 본다.
    /// 빠름은 12/3 에 16 격자가 됐다(1칸 = 0.0625초). 11/28 의 [0,1) 짝@0 ∧ 홀@1 (8 격자) = [0,2) 짝@0 ∧ 홀@2 (16 격자) 로 같은 시각이다.
    func testFastPlanUnchangedFromDeviceRun() {
        let fast = FrameSchedule.plan(tier: FrameSchedule.fast, overlap: false)
        XCTAssertEqual(fast.frames[0][0], MaskCell(startCell: 0, endCell: 2, conditions: [
            TimerCondition(offsetCells: 0, parity: .even), TimerCondition(offsetCells: 2, parity: .odd)]))
        XCTAssertEqual(fast.frames[0][2], MaskCell(startCell: 16, endCell: 18, conditions: [
            TimerCondition(offsetCells: 0, parity: .odd), TimerCondition(offsetCells: 2, parity: .even)]))
        XCTAssertFalse(fast.overlap)
        let rest = FrameSchedule.plan(tier: FrameSchedule.rest, overlap: false)
        XCTAssertEqual(rest.frames[1], [MaskCell(startCell: 8, endCell: 16, conditions: [
            TimerCondition(offsetCells: 0, parity: .odd)])])
    }

    /// 느림: 3초 주기, 3나머지 폰트만 쓴다. 첫 구간 [0,3) = R0@0 ∧ R2@3, 프레임 3 의 [6,9) = R0@6 ∧ R0@1
    func testSlowUsesThreeSecondFonts() {
        let slow = FrameSchedule.plan(tier: FrameSchedule.slow)
        XCTAssertEqual(slow.frames[0][0], MaskCell(startCell: 0, endCell: 3, conditions: [
            TimerCondition(offsetCells: 0, modulus: 3, residue: 0), TimerCondition(offsetCells: 3, modulus: 3, residue: 2)]))
        XCTAssertEqual(slow.frames[2][0], MaskCell(startCell: 6, endCell: 9, conditions: [
            TimerCondition(offsetCells: 6, modulus: 3, residue: 0), TimerCondition(offsetCells: 1, modulus: 3, residue: 0)]))
        var fonts = Set<String>()
        for cells in slow.frames { for cell in cells { for c in cell.conditions { fonts.insert(c.fontName) } } }
        XCTAssertEqual(fonts, ["IRMask3R0", "IRMask3R1", "IRMask3R2"])
        // 2초 주기 단계는 짝홀 폰트만
        for tier in [FrameSchedule.rest, FrameSchedule.walk, FrameSchedule.normal, FrameSchedule.fast] {
            for cells in FrameSchedule.plan(tier: tier).frames {
                for cell in cells {
                    for c in cell.conditions {
                        XCTAssertTrue(["IRMaskEven", "IRMaskOdd"].contains(c.fontName), "단계 \(tier) \(c.fontName)")
                    }
                }
            }
        }
    }

    func testFontNames() {
        XCTAssertEqual(TimerCondition(offsetCells: 0, parity: .even).fontName, "IRMaskEven")
        XCTAssertEqual(TimerCondition(offsetCells: 0, parity: .odd).fontName, "IRMaskOdd")
        XCTAssertEqual(TimerCondition(offsetCells: 0, modulus: 3, residue: 1).fontName, "IRMask3R1")
        XCTAssertEqual(SpikeConstants.fontFiles,
                       ["IRMaskEven.ttf", "IRMaskOdd.ttf", "IRMask3R0.ttf", "IRMask3R1.ttf", "IRMask3R2.ttf"])
    }

    /// 화면 값 S = floor(w - o) + leadSeconds. leadSeconds 가 모든 주기의 배수여야 나머지가 isOpen 계산과 같다.
    func testLeadSecondsIsMultipleOfEveryCycle() {
        for t in FrameSchedule.tiers {
            XCTAssertEqual(Int(FrameSchedule.leadSeconds) % t.cycleSeconds, 0, t.name)
        }
    }

    /// 여러 주기(음수 시각 포함)를 격자 칸의 1/10 간격 가운데 점으로 훑는다.
    /// 겹침 없는 방식: 항상 정확히 한 프레임이 보이고 설계값과 같다.
    /// 겹침 방식(12/3): 비는 순간이 없고, 한꺼번에 열린 프레임은 2개 이하이며, 번호가 가장 작은(맨 위) 프레임이 설계값과 같다.
    func testExactlyOneFrameVisibleAndMatchesDesign() {
        for tier in 0..<FrameSchedule.tiers.count {
            for overlap in [false, true] {
                let p = FrameSchedule.plan(tier: tier, overlap: overlap)
                let sub = 10
                let steps = 3 * p.cycleSeconds * p.gridFPS * sub
                for k in (-p.cycleSeconds * p.gridFPS * sub)..<steps {
                    let w = (Double(k) + 0.5) / Double(p.gridFPS * sub)
                    let v = FrameSchedule.visibleFrames(p, elapsed: w)
                    let designed = FrameSchedule.designedFrame(p, elapsed: w)
                    if overlap {
                        XCTAssertFalse(v.isEmpty, "겹침 단계 \(tier) w=\(w) 비어 있음")
                        XCTAssertLessThanOrEqual(v.count, 2, "겹침 단계 \(tier) w=\(w) 세 장면이 열림")
                        XCTAssertEqual(FrameSchedule.shownFrame(p, elapsed: w), designed, "겹침 단계 \(tier) w=\(w)")
                        if v.isEmpty || v.count > 2 || FrameSchedule.shownFrame(p, elapsed: w) != designed { return }
                    } else {
                        XCTAssertEqual(v, [designed], "단계 \(tier) w=\(w)")
                        if v.count != 1 { return }
                    }
                }
            }
        }
    }

    /// 겹침 방식은 번호가 작은 프레임이 위에 오게 거꾸로 쌓고, 이전 방식은 순서대로 쌓는다.
    func testFrameDrawOrderFollowsOverlap() {
        XCTAssertTrue(FrameSchedule.overlapEnabled)
        XCTAssertEqual(frameDrawOrder(FrameSchedule.plan(tier: FrameSchedule.normal, overlap: true)), [3, 2, 1, 0])
        XCTAssertEqual(frameDrawOrder(FrameSchedule.plan(tier: FrameSchedule.rest, overlap: true)), [1, 0])
        XCTAssertEqual(frameDrawOrder(FrameSchedule.plan(tier: FrameSchedule.normal, overlap: false)), [0, 1, 2, 3])
    }

    /// 겹침 창: 프레임 0 은 원래 구간 그대로, 맨 아래 프레임은 앞뒤로 D칸 늘어난다.
    func testOverlapWindowsExtendAsDesigned() {
        let normal = FrameSchedule.plan(tier: FrameSchedule.normal, overlap: true)
        XCTAssertEqual(normal.frames[0][0].startCell, 0)
        XCTAssertEqual(normal.frames[0][0].endCell, 2)          // 프레임 0: [0,2)
        XCTAssertEqual(normal.frames[1][0].startCell, 1)
        XCTAssertEqual(normal.frames[1][0].endCell, 4)          // 프레임 1: [1,4) = [2-1, 4)
        XCTAssertEqual(normal.frames[3][0].startCell, 5)
        XCTAssertEqual(normal.frames[3][0].endCell, 9)          // 맨 아래 프레임: [6-1, 8+1)
    }

    func testOffsetsAreInsideOneSecond() {
        for tier in 0..<FrameSchedule.tiers.count {
            let p = FrameSchedule.plan(tier: tier)
            for cells in p.frames {
                for cell in cells {
                    XCTAssertTrue((1...2).contains(cell.conditions.count))
                    for c in cell.conditions {
                        XCTAssertTrue((0..<p.gridFPS).contains(c.offsetCells))
                        XCTAssertEqual(c.modulus, p.cycleSeconds)
                        XCTAssertTrue((0..<c.modulus).contains(c.residue))
                    }
                }
            }
        }
    }

    func testTimerStartIsBeforeAnchor() {
        // 타이머가 anchor 직후부터 이미 세고 있어야 한다(시작 전이면 0:00 에 멈춰 보임).
        let anchor = Date(timeIntervalSince1970: 1_800_000_000)
        let c = TimerCondition(offsetCells: 7, parity: .odd)
        XCTAssertLessThan(FrameSchedule.timerStart(anchor: anchor, condition: c, gridFPS: 8), anchor)
    }

    /// 1회차 실패 원인(정수 나눗셈 방향) 재발 방지
    func testFloorDivAndNegativeDesignedFrame() {
        XCTAssertEqual(FrameSchedule.floorDiv(-15, 8), -2)
        XCTAssertEqual(FrameSchedule.floorDiv(-16, 8), -2)
        XCTAssertEqual(FrameSchedule.floorDiv(15, 8), 1)
        let rest = FrameSchedule.plan(tier: 0)
        // w = -1.86875 → 칸 -15 → 장 -2 → 프레임 0 (1회차에는 1 이 나왔다)
        XCTAssertEqual(FrameSchedule.designedFrame(rest, elapsed: -1.86875), 0)
    }

    func testTierIsClamped() {
        XCTAssertEqual(FrameSchedule.plan(tier: -5).tier, 0)
        XCTAssertEqual(FrameSchedule.plan(tier: 99).tier, 4)
    }

    // MARK: ArtSet (그림 파일 이름)

    func testCharacterArtsReturnAllNamesForBothSizes() {
        for character in CharacterCatalog.all {
            let id = character.id
            for color in ["white", "rose"] {
                for large in [false, true] {
                    let suffix = large ? "_L" : ""
                    for tier in 0..<FrameSchedule.tiers.count {
                        let set = ArtSet.forTier(tier, art: id, color: color, large: large)
                        XCTAssertNil(set.base, "\(id) 는 통그림이라 바탕이 없다")
                        XCTAssertEqual(set.still, "\(id)_\(color)_still\(suffix)")
                        if FrameSchedule.plan(tier: tier).frameCount == 2 {
                            XCTAssertEqual(set.frames, ["\(id)_\(color)_rest_1\(suffix)", "\(id)_\(color)_rest_2\(suffix)"])
                        } else {
                            XCTAssertEqual(set.frames, (1...4).map { "\(id)_\(color)_run_\($0)\(suffix)" })
                        }
                    }
                }
                // run 4 + rest 2 + still 1 = 7장, 큰 것까지 14장. 캐릭터 목록이 말하는 파일과 같아야 한다.
                let all = ArtSet.requiredNames(art: id, color: color)
                XCTAssertEqual(all.count, 14, id)
                XCTAssertEqual(all, Set(CharacterCatalog.fileNames(id: id, color: color)), id)
            }
            // 색을 안 주면 흰색, 목록에 없는 색도 흰색
            XCTAssertEqual(ArtSet.forTier(1, art: id).still, "\(id)_white_still")
            XCTAssertEqual(ArtSet.forTier(1, art: id, color: "gold").still, "\(id)_white_still")
        }
    }

    func testEveryArtHasNonEmptyUniqueFrames() {
        for art in ArtSet.allArts {
            for large in [false, true] {
                for tier in 0..<FrameSchedule.tiers.count {
                    let set = ArtSet.forTier(tier, art: art, large: large)
                    let n = FrameSchedule.plan(tier: tier).frameCount
                    XCTAssertEqual(set.frames.count, n, "\(art) 단계 \(tier)")
                    XCTAssertFalse(set.still.isEmpty)
                    // 쉼 2장은 서로 달라야 호흡이 보인다(shape 는 shape_1, shape_3)
                    XCTAssertEqual(Set(set.frames).count, n, "\(art) 단계 \(tier) 장 이름 중복")
                }
            }
        }
        XCTAssertEqual(ArtSet.allArts.first, ArtSet.defaultArt)
        XCTAssertEqual(ArtSet.defaultArt, CharacterCatalog.defaultID)
    }

    func testDevArtAndUnknownArts() {
        // 시험용 도형(클라우드 맥 촬영용, 출시 번들에서는 빠짐)
        XCTAssertEqual(ArtSet.devArts, ["shape"])
        XCTAssertEqual(ArtSet.forTier(2, art: "shape", large: true).frames, ["shape_1", "shape_2", "shape_3", "shape_4"])
        // 시험용 그림은 색을 무시한다
        XCTAssertEqual(ArtSet.forTier(1, art: "shape", color: "rose").still, "shape_1")
        // 모르는 값(12/2 에 지운 ecg·horse·hamster, 예전 turtle 등)은 기본 캐릭터로. 색은 그대로 받는다.
        let fallback = CharacterCatalog.defaultID
        XCTAssertEqual(ArtSet.forTier(1, art: "없는그림").still, "\(fallback)_white_still")
        XCTAssertEqual(ArtSet.forTier(1, art: "ecg", color: "mint").still, "\(fallback)_mint_still")
        XCTAssertEqual(ArtSet.forTier(1, art: "hamster").frames.count, 4)
        XCTAssertEqual(ArtSet.forTier(0, art: "horse", large: true).still, "\(fallback)_white_still_L")
        XCTAssertFalse(ArtSet.allArts.contains("hamster"))
    }

    // MARK: 느림 단계 끄기 상수 (FrameSchedule.slowTierEnabled)

    func testDisplayTierFollowsSlowSwitch() {
        XCTAssertEqual(FrameSchedule.displayTier(-3), 0)
        XCTAssertEqual(FrameSchedule.displayTier(99), FrameSchedule.fast)
        for t in [FrameSchedule.rest, FrameSchedule.walk, FrameSchedule.normal, FrameSchedule.fast] {
            XCTAssertEqual(FrameSchedule.displayTier(t), t)
        }
        if FrameSchedule.slowTierEnabled {
            XCTAssertEqual(FrameSchedule.displayTier(FrameSchedule.slow), FrameSchedule.slow)
            XCTAssertEqual(SpeedRule.tier(forValue: 40), FrameSchedule.slow)
        } else {
            XCTAssertEqual(FrameSchedule.displayTier(FrameSchedule.slow), FrameSchedule.walk)
            XCTAssertEqual(SpeedRule.tier(forValue: 40), FrameSchedule.walk)
        }
    }
}
