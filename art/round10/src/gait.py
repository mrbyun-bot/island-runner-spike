"""토끼 질주(집토끼 고속 half-bound, 앞발이 먼저 닿는 형) 키 포즈 8장과 4장 루프, 쉼·정지.

근거(의견서에 출처 URL):
- J R Soc Interface 2008, "half-bound" 비교(PMC2696142): 집토끼 고속은 앞발 시작형.
  뒷발 둘은 거의 동시에 닿고, 앞발 둘은 같이 또는 조금 시차를 두고 닿는다.
- 회전 질주(rotary gallop)의 몸통 굽힘: 등을 말아 뒷발이 앞발 자리 근처·앞까지 나옴.
주기: 앞발 착지(첫발) → 둘째 앞발 → 몸 말림(뒷발이 앞발 쪽으로) → 뒷발 착지 → 뒷발 박차기
      → 공중 뻗음(가장 높음) → 하강 → 앞발 닿기 직전 → 다시 앞발 착지.
귀는 몸보다 한 장 늦게: 공중·하강에선 뒤로 누워 있다가, 착지 다음 장(몸 말림)에서 앞으로 넘친다.
"""

# fN/fF: 앞발 (각도, 길이배)  hN/hF: 뒷발 (허벅지 각, 발 각, 허벅지배, 발배)  0=아래, +=앞
KEYS = {
    "K1": dict(rot=-14, flex=-6, bs=1.04, sx=1.05, sy=0.95, lift=0, headRot=5,
               fN=(10, 1.05), fF=(42, 0.98), hN=(-62, -102, 1.0, 1.0), hF=(-48, -90, 1.0, 1.0),
               earN=-12, earF=-6, earBend=-6, tailUp=2),
    "K2": dict(rot=-9, flex=12, bs=0.96, lift=0, headRot=3,
               fN=(-18, 1.0), fF=(8, 1.04), hN=(-10, -50, 1.0, 1.0), hF=(-2, -40, 1.0, 1.0),
               earN=-10, earF=-8, earBend=-4, tailUp=1),
    "K3": dict(rot=-12, flex=30, bs=0.86, sx=1.04, sy=0.93, lift=1, headRot=-2,
               fN=(-58, 0.95), fF=(-36, 0.95), hN=(72, 84, 0.95, 1.05), hF=(62, 78, 0.95, 1.05),
               earN=10, earF=8, earBend=6, tailUp=0),
    "K4": dict(rot=2, flex=34, bs=0.88, sx=1.03, sy=0.95, lift=0, headRot=-3,
               fN=(-62, 0.9), fF=(-38, 0.9), hN=(38, 92, 0.9, 1.0), hF=(30, 88, 0.9, 1.0),
               earN=6, earF=5, earBend=4, tailUp=0),
    "K5": dict(rot=16, flex=-8, bs=1.08, sx=0.96, sy=1.05, lift=0, headRot=-4,
               fN=(58, 1.1), fF=(32, 1.05), hN=(-34, -58, 1.0, 1.05), hF=(-26, -50, 1.0, 1.05),
               earN=0, earF=-2, earBend=-2, tailUp=1),
    "K6": dict(rot=5, flex=-22, bs=1.16, sx=1.06, sy=0.95, lift=8, headRot=-2,
               fN=(82, 1.15), fF=(58, 1.1), hN=(-76, -100, 1.0, 1.05), hF=(-62, -90, 1.0, 1.05),
               earN=-6, earF=-2, earBend=-6, tailUp=3),
    "K7": dict(rot=-6, flex=-14, bs=1.1, lift=6, headRot=2,
               fN=(40, 1.1), fF=(56, 1.05), hN=(-68, -98, 1.0, 1.0), hF=(-60, -92, 1.0, 1.0),
               earN=-12, earF=-6, earBend=-8, tailUp=3),
    "K8": dict(rot=-12, flex=-8, bs=1.06, lift=2, headRot=4,
               fN=(22, 1.1), fF=(36, 1.05), hN=(-66, -100, 1.0, 1.0), hF=(-56, -94, 1.0, 1.0),
               earN=-14, earF=-8, earBend=-8, tailUp=2),
}
KEYNAMES = {
    "K1": "1 앞발 착지(첫발)", "K2": "2 둘째 앞발 착지", "K3": "3 몸 말림·뒷발 따라옴", "K4": "4 뒷발 착지",
    "K5": "5 뒷발 박차기", "K6": "6 공중 뻗음(최고점)", "K7": "7 하강", "K8": "8 앞발 닿기 직전",
}
LOOP = ["K1", "K3", "K5", "K6"]
# 정지: 앉아서 주위를 봄(엉덩이가 둥근 받침, 앞발 곧게)
SIT = dict(rot=12, flex=30, bs=0.92, lift=0, headRot=-6,
           fN=(0, 0.9), fF=(-8, 0.86), hN=(70, 90, 0.7, 1.0), hF=(60, 90, 0.65, 0.95))
# 쉼: 엎드린 식빵 자세(몸 가로, 앞발 앞으로 접어 땅에, 뒷발 배 밑), 귀는 등 쪽으로 눕힘
LOAF = dict(rot=-2, flex=14, bs=0.98, sx=1.04, sy=0.92, lift=0, headRot=4,
            fN=(80, 0.55), fF=(72, 0.5), hN=(78, 92, 0.6, 0.85), hF=(70, 92, 0.55, 0.8))
OTHER = {
    "still": dict(SIT, earN=0, earF=0),
    "rest_1": dict(LOAF, eyes="closed", earN=-20, earF=-12, earBend=-8, breathe=1.0),
    "rest_2": dict(LOAF, eyes="closed", headRot=6, earN=-25, earF=-16, earBend=-10, breathe=0.955),
}
ALL_FINAL = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]


def pose_for(name, loop=None):
    loop = loop or LOOP
    if name.startswith("run_"):
        return dict(KEYS[loop[int(name[4:]) - 1]])
    if name in KEYS:
        return dict(KEYS[name])
    return dict(OTHER[name])
