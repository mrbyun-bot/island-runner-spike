"""12라운드 토끼 질주 자세. 10라운드의 4단계 구조(앞발 착지 → 몸 말림 → 뒷발 박차기 → 공중 뻗음)를 유지.

근거: J R Soc Interface 2008 half-bound 비교(https://pmc.ncbi.nlm.nih.gov/articles/PMC2696142/).
집토끼 고속은 앞발로 시작하는 half-bound. 뒷발 둘은 거의 같이, 앞발 둘은 조금 시차를 두고 닿는다.
RunCat 원칙에 맞춰 단순화: 다리 각도를 실제보다 크게 벌려(과장) 36px 에서도 '앞발/뒷발'이 몸 밖으로 보이게.
fN/fF: 앞발 (각도, 길이배)  hN/hF: 뒷발 (허벅지 각, 발 각, 허벅지배, 발배). 0=아래, +=앞.
"""
KEYS = {
    "K1": dict(rot=-13, bend=-2, bs=1.02, sx=1.04, sy=0.96, lift=0, headRot=8,
               fN=(6, 1.05), fF=(40, 1.0), hN=(-72, -44, 1.0, 1.0), hF=(-60, -30, 1.0, 1.0),
               earN=-10, earF=-6, earBend=-6, tailUp=2),
    "K2": dict(rot=-8, bend=14, bs=0.95, lift=0, headRot=4,
               fN=(-20, 1.0), fF=(8, 1.02), hN=(-20, -10, 1.0, 1.0), hF=(-8, 0, 1.0, 1.0),
               earN=-8, earF=-6, earBend=-4, tailUp=1),
    "K3": dict(rot=-4, bend=30, bs=0.86, sx=1.03, sy=0.96, lift=0, headRot=0,
               fN=(-26, 1.1), fF=(-12, 1.05), hN=(50, 80, 0.9, 1.12), hF=(40, 72, 0.9, 1.06),
               earN=8, earF=6, earBend=6, tailUp=0),
    "K4": dict(rot=2, bend=34, bs=0.86, sx=1.03, sy=0.95, lift=0, headRot=-2,
               fN=(-56, 0.9), fF=(-36, 0.9), hN=(30, 80, 0.9, 1.0), hF=(24, 76, 0.9, 1.0),
               earN=6, earF=5, earBend=4, tailUp=0),
    "K5": dict(rot=8, bend=-4, bs=1.06, sx=0.98, sy=1.03, lift=0, headRot=-3,
               fN=(74, 1.1), fF=(48, 1.05), hN=(-44, -70, 1.0, 1.08), hF=(-32, -58, 1.0, 1.06),
               earN=-10, earF=-8, earBend=-2, tailUp=1),
    "K6": dict(rot=1, bend=18, bs=1.04, sx=1.03, sy=0.98, lift=8, headRot=-6,
               fN=(58, 1.12), fF=(40, 1.06), hN=(-64, -40, 1.0, 1.06), hF=(-52, -30, 1.0, 1.04),
               earN=-22, earF=-18, earBend=-8, tailUp=3),
    "K7": dict(rot=-6, bend=-8, bs=1.08, lift=6, headRot=3,
               fN=(42, 1.1), fF=(58, 1.05), hN=(-74, -56, 1.0, 1.0), hF=(-62, -46, 1.0, 1.0),
               earN=-12, earF=-6, earBend=-8, tailUp=3),
    "K8": dict(rot=-11, bend=-4, bs=1.05, lift=2, headRot=6,
               fN=(22, 1.1), fF=(38, 1.05), hN=(-72, -48, 1.0, 1.0), hF=(-60, -38, 1.0, 1.0),
               earN=-14, earF=-8, earBend=-8, tailUp=2),
}
KEYNAMES = {
    "K1": "1 앞발 착지(첫발)", "K2": "2 둘째 앞발 착지", "K3": "3 몸 말림·뒷발 따라옴", "K4": "4 뒷발 착지",
    "K5": "5 뒷발 박차기", "K6": "6 공중 뻗음(최고점)", "K7": "7 하강", "K8": "8 앞발 닿기 직전",
}
LOOP = ["K1", "K3", "K5", "K6"]
# 앉은 토끼: 엉덩이를 둥글게 깔고 가슴을 세움, 앞발은 가슴 밑에 곧게, 귀는 세움
SIT = dict(rot=24, bend=36, bs=0.74, fat=1.28, lift=0, headRot=-10,
           fN=(6, 1.05), fF=(0, 1.0), hN=(70, 92, 0.6, 0.55), hF=(60, 92, 0.55, 0.5))
# 쉼: 같은 앉은 자세에서 몸을 낮추고(가슴 덜 세움) 앞발을 접어 넣음, 귀는 세운 채 살짝 뒤로
REST = dict(rot=12, bend=34, bs=0.74, fat=1.3, sx=1.03, sy=0.97, lift=0, headRot=-4,
            fN=(60, 0.5), fF=(50, 0.45), hN=(72, 92, 0.6, 0.6), hF=(62, 92, 0.55, 0.55))
OTHER = {
    "still": dict(SIT, earN=2, earF=2),
    "rest_1": dict(REST, eyes="closed", earN=-8, earF=-6, earBend=-2, breathe=1.0),
    "rest_2": dict(REST, eyes="closed", headRot=-1, earN=-14, earF=-11, earBend=-6, breathe=0.955),
}
ALL_FINAL = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]


def pose_for(name, loop=None):
    loop = loop or LOOP
    if name.startswith("run_"):
        return dict(KEYS[loop[int(name[4:]) - 1]])
    if name in KEYS:
        return dict(KEYS[name])
    return dict(OTHER[name])
