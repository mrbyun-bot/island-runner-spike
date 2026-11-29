"""폴짝 달리기 키 포즈 8장과 루프 4장, 쉼·정지.
각도: 앞발·뒷발은 아래 기준(+ 앞), 귀는 기본 각도에 더하는 값(- 면 뒤로 젖힘). rot + 는 코가 들림.
lift: 가장 낮은 점을 땅에서 띄우는 높이(단위).
귀는 몸보다 한 박자 늦게(겹침): 몸이 솟을 때(박차기) 아직 서 있다가 공중에서 뒤로 눕고,
몸이 내려올 때(착지) 늦게 일어나 다음 장면(뒷발 당김)에서 앞으로 넘친다.
세계 기준 귀 각도는 -55°~-10° 안(더 누우면 등과 붙어 한 덩어리가 됨)."""

KEYS = {
    "K1": dict(rot=-4, bs=0.92, lift=0, front=(-14, 0.95), hind=("kick", 60, 0.95), earN=4, earF=2, earBend=4),
    "K2": dict(headRot=5, tailUp=1, rot=8, bs=1.10, lift=1, front=(40, 1.20), hind=("kick", -64, 1.30), earN=0, earF=2, earBend=-4),
    "K3": dict(headRot=2, tailUp=3, rot=2, bs=1.18, lift=4, front=(50, 1.45), hind=("kick", -58, 1.65), earN=-16, earF=-10, earBend=-12),
    "K4": dict(headRot=0, tailUp=2, rot=0, bs=0.95, lift=4, front=(22, 0.95), hind=("kick", 45, 0.95), earN=-20, earF=-14, earBend=-8),
    "K5": dict(headRot=-5, tailUp=2, rot=-10, bs=1.06, lift=0, front=(-12, 1.10), hind=("kick", -58, 1.30), earN=-6, earF=-2, earBend=-10),
    "K6": dict(headRot=-3, tailUp=0, rot=-3, bs=0.94, sx=1.05, sy=0.93, lift=0, front=(30, 0.95), hind=("sit", 0, 1.35), earN=6, earF=4, earBend=6),
    "K7": dict(headRot=3, tailUp=3, rot=2, bs=1.10, lift=5, front=(35, 1.15), hind=("kick", -30, 1.20), earN=-18, earF=-12, earBend=-10),
    "K8": dict(rot=4, bs=0.94, lift=0, front=(5, 1.00), hind=("kick", 25, 1.00), earN=-2, earF=-2, earBend=0),
}
# 고르기 직후(반복 전) 자세: 몸 전체를 늘이고, 귀가 -60° 넘게 눕고, 다리가 짧았다. 회차 비교용으로만 남김.
KEYS_V0 = {
    "K1": dict(rot=-4, sx=0.88, sy=1.05, lift=0, front=(-10, 0.80), hind=("kick", 50, 0.80), earN=8, earF=6, earBend=6),
    "K2": dict(rot=14, sx=1.08, sy=0.95, lift=2, front=(40, 0.90), hind=("kick", -40, 1.15), earN=-12, earF=-12, earBend=-10),
    "K3": dict(rot=4, sx=1.16, sy=0.90, lift=6, front=(70, 1.00), hind=("kick", -75, 1.20), earN=-32, earF=-30, earBend=-18),
    "K5": dict(rot=-14, sx=1.06, sy=0.96, lift=2, front=(-15, 1.05), hind=("kick", -50, 1.00), earN=-12, earF=-10, earBend=-4),
}
KEYNAMES = {"K1": "웅크림", "K2": "박차기", "K3": "공중 뻗음", "K4": "공중 모음",
            "K5": "앞발 착지", "K6": "웅크려 착지", "K7": "고점", "K8": "도약 준비"}
LOOP = ["K2", "K3", "K5", "K6"]
OTHER = {
    "still": dict(),
    "rest_1": dict(eyes="closed", earN=-4, earF=-2, earBend=-4, breathe=1.0),
    "rest_2": dict(eyes="closed", earN=-9, earF=-5, earBend=-8, breathe=0.965),
}


def pose_for(name, p=None):
    if p is not None and p.get("legacy") and name in KEYS_V0:
        return dict(KEYS_V0[name])
    if name.startswith("run_"):
        return dict(KEYS[LOOP[int(name[4:]) - 1]])
    if name in KEYS:
        return dict(KEYS[name])
    return dict(OTHER[name])
