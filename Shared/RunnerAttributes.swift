// Live Activity 데이터 정의. 앱과 위젯 확장 둘 다 이 파일을 컴파일한다.
// 상태 데이터는 4KB 한도(애플 문서)가 있으므로 작은 값만 넣는다.
//
// 무료 애플 계정(Personal Team)이라 App Group 을 쓸 수 없다. 그래서 앱과 확장은 UserDefaults 를 같이 못 보고,
// 확장이 그리는 데 필요한 값(캐릭터·몸 색·지표 종류·값·잰 시각)은 모두 이 ContentState 로 넘긴다.
// 캐릭터·색을 ContentState 에 두어서, 바꿀 때 활동을 끝내고 다시 열 필요 없이 update 한 번이면 된다
// (다시 열면 아일랜드가 잠깐 빈다). 그림 파일은 앱·확장 번들 양쪽에 같은 이름으로 들어 있다.

import ActivityKit
import Foundation

public struct RunnerAttributes: ActivityAttributes {
    public struct ContentState: Codable, Hashable {
        /// 0 쉼, 1 걷기, 2 느림, 3 보통, 4 빠름 (12/1 5단계). FrameSchedule.tiers 참고.
        /// 12/1 전 판의 번호(1 보통, 2 빠름, 3 최고)와 뜻이 다르다. 옛 앱이 띄운 활동은 다음 갱신 때 바로잡힌다.
        public var speedTier: Int
        /// 프레임 배치의 기준 시각. 단계를 바꿔도 그대로 둔다(창 배치만 바뀐다). 시작 시각이기도 해서
        /// anchor + 8시간 = 시스템이 활동을 끝내는 시각(남은 시간 표시에 쓴다).
        public var anchor: Date
        /// 단계를 정한 지표(설정에서 고름, 기본 CPU)
        public var metric: MetricKind
        /// 그 지표 값 0~100. 모르면 -1 (시뮬레이터 배터리 등)
        public var value: Int
        /// 값을 잰 시각. 앱이 뒤로 가면 더 재지 못하므로 화면에 "9:38 측정" 처럼 보인다.
        public var measuredAt: Date
        /// 그릴 캐릭터 id(Shared/Characters.swift) 또는 시험용 "hamster"·"shape". 빈 문자열이면 attributes.art.
        public var character: String
        /// 몸 색 id(BodyColorCatalog). 시험용 그림에서는 쓰지 않는다.
        public var color: String
        /// 잠금 화면 카드를 보일지(설정, 기본 꺼짐). 꺼지면 카드가 거의 보이지 않게 얇아진다. 아일랜드는 그대로.
        /// 애플은 잠금 화면 카드를 완전히 없애는 방법을 주지 않는다(Live Activity 는 잠금 화면 모양이 필수).
        public var lockCard: Bool

        public init(speedTier: Int, anchor: Date, metric: MetricKind = .cpu, value: Int = -1, measuredAt: Date = Date(),
                    character: String = "", color: String = BodyColorCatalog.defaultID, lockCard: Bool = false) {
            self.speedTier = speedTier
            self.anchor = anchor
            self.metric = metric
            self.value = value
            self.measuredAt = measuredAt
            self.character = character
            self.color = color
            self.lockCard = lockCard
        }

        enum CodingKeys: String, CodingKey {
            case speedTier, anchor, metric, value, measuredAt, character, color, lockCard
        }

        /// 옛 형식(speedTier, anchor 둘뿐)도 읽는다. 앱을 새로 깔기 전 떠 있던 활동이 있어도 확장이 죽지 않게.
        public init(from decoder: Decoder) throws {
            let c = try decoder.container(keyedBy: CodingKeys.self)
            speedTier = try c.decode(Int.self, forKey: .speedTier)
            anchor = try c.decode(Date.self, forKey: .anchor)
            // Swift 5 의 try? 는 겹 옵셔널을 한 겹으로 편다(SE-0230). 그래서 결과는 String? / Int? / Date?.
            let rawMetric: String? = try? c.decodeIfPresent(String.self, forKey: .metric)
            metric = rawMetric.flatMap { MetricKind(rawValue: $0) } ?? .cpu
            let rawValue: Int? = try? c.decodeIfPresent(Int.self, forKey: .value)
            value = rawValue ?? -1
            let rawMeasured: Date? = try? c.decodeIfPresent(Date.self, forKey: .measuredAt)
            measuredAt = rawMeasured ?? anchor
            let rawCharacter: String? = try? c.decodeIfPresent(String.self, forKey: .character)
            character = rawCharacter ?? ""
            let rawColor: String? = try? c.decodeIfPresent(String.self, forKey: .color)
            color = rawColor ?? BodyColorCatalog.defaultID
            let rawLockCard: Bool? = try? c.decodeIfPresent(Bool.self, forKey: .lockCard)
            lockCard = rawLockCard ?? false
        }

        public func encode(to encoder: Encoder) throws {
            var c = encoder.container(keyedBy: CodingKeys.self)
            try c.encode(speedTier, forKey: .speedTier)
            try c.encode(anchor, forKey: .anchor)
            try c.encode(metric.rawValue, forKey: .metric)
            try c.encode(value, forKey: .value)
            try c.encode(measuredAt, forKey: .measuredAt)
            try c.encode(character, forKey: .character)
            try c.encode(color, forKey: .color)
            try c.encode(lockCard, forKey: .lockCard)
        }

        /// 실제로 그릴 art. 상태에 캐릭터가 없으면(옛 형식) 활동을 열 때 정한 attributes.art.
        public func art(fallback: String) -> String {
            character.isEmpty ? fallback : character
        }

        /// 값을 모르면 nil
        public var knownValue: Int? { value >= 0 ? value : nil }
        /// 시스템이 활동을 끝낼 시각(추정)
        public var endsAt: Date { anchor.addingTimeInterval(SpikeConstants.activityLifetime) }
    }

    /// 활동을 열 때의 캐릭터 id 또는 시험용 "hamster"(옛 임시 햄스터), "shape"(1색 도형 4장).
    /// 정적 속성이라 바뀌지 않는다. 지금 그리는 캐릭터는 ContentState.character 가 정한다(비어 있을 때만 이 값).
    public var art: String
    /// 표시 방식: "spritew"(기본, 넓은 틀 마스크 애니메이션), "sprite", "p0", "p0w", "still", "probe0"~"probe3"
    /// (전체 목록 SpikeConstants.modes, 뜻은 Shared/SpriteView.swift 머리말)
    public var mode: String

    public init(art: String, mode: String) {
        self.art = art
        self.mode = mode
    }
}
