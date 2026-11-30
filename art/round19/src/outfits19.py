"""사람(runner_m, runner_f) 옷 색 조합. 앱의 9개 색 id 를 '옷 조합'으로 해석한다(colors.json 은 그대로).
피부·머리카락은 모든 조합에서 같다. 피부 톤은 SKIN 변수 하나(나중에 피부 톤 선택을 붙일 자리)."""
import core19 as C

SKIN = "#E09A7E"      # 예시 1 피부(측정 #E39885)에 가까운 따뜻한 중간 톤. 피부 톤 선택을 추가할 때 이 값만 바꿔 세트를 만든다
HAIR = "#5A3A2C"      # 예시는 짙은 남색(#0D0A36)이나 검정 배경에서 머리 모양이 사라져 짙은 갈색으로(비교: sheets/runner_style_compare.png)
FAR = 0.72            # 먼 팔다리 = 같은 색 × 0.72

# 사람은 부위 사이 선 없이 면으로 나누고 바깥 윤곽선만 쓴다(OUTLINE). 하의는 검정 배경에서 사라지지 않게 중간 밝기 이상.
OUTLINE = "outer"
# id: (상의, 하의, 신발, 이름)
OUTFITS = {
    "white":    ("#F4F1EC", "#3D5296", "#E8664F", "흰 상의 + 남색 반바지 + 산호 신발"),
    "milktea":  ("#E6CDB4", "#3F8580", "#F4F1EC", "밀크티 상의 + 청록 반바지 + 흰 신발"),
    "stone":    ("#B9B1A8", "#50505E", "#F2C14E", "돌회색 상의 + 먹색 반바지 + 노랑 신발"),
    "caramel":  ("#B5703E", "#3A4A80", "#F4F1EC", "캐러멜 상의 + 남색 반바지 + 흰 신발"),
    "mugwort":  ("#A6BF8E", "#4F5C7A", "#F4F1EC", "쑥색 상의 + 회청 반바지 + 흰 신발"),
    "mint":     ("#8FD9BE", "#3D5296", "#E8664F", "민트 상의 + 남색 반바지 + 산호 신발"),
    "sky":      ("#A9D7FF", "#34478A", "#F4F1EC", "하늘 상의 + 남색 반바지 + 흰 신발"),
    "lavender": ("#BDB4E8", "#504785", "#F2C14E", "라벤더 상의 + 보라남색 반바지 + 노랑 신발"),
    "rose":     ("#E9A9B8", "#55505F", "#F4F1EC", "장미 상의 + 먹색 반바지 + 흰 신발"),
}
DEFAULT = "sky"


def pal(cid, skin=SKIN, hair=HAIR):
    top, bottom, shoe, _ = OUTFITS[cid]
    base = {"skin": C.hexrgb(skin), "hair": C.hexrgb(hair), "top": C.hexrgb(top),
            "bottom": C.hexrgb(bottom), "shoe": C.hexrgb(shoe)}
    P = C.palette(base["top"])
    for k, c in base.items():
        P[k] = c
        P[k + "_far"] = C.mul(c, FAR)
    return P


def as_json():
    return {"note": "사람(runner_m, runner_f) 전용. 앱 색 id 를 옷 조합으로 해석. 피부·머리카락은 모든 조합 공통.",
            "skin": SKIN, "hair": HAIR, "far_multiplier": FAR, "default": DEFAULT,
            "outfits": [{"id": k, "top": v[0], "bottom": v[1], "shoe": v[2], "name": v[3]} for k, v in OUTFITS.items()]}
