"""11라운드 토끼 질주 자세. 10라운드의 4단계 구조(앞발 착지 → 몸 말림 → 뒷발 박차기 → 공중 뻗음)를 유지.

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
    "K6": dict(rot=3, bend=-10, bs=1.14, sx=1.05, sy=0.96, lift=8, headRot=-3,
               fN=(76, 1.15), fF=(56, 1.1), hN=(-76, -62, 1.0, 1.08), hF=(-64, -50, 1.0, 1.06),
               earN=-10, earF=-4, earBend=-6, tailUp=3),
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
SIT = dict(rot=18, bend=34, bs=0.76, fat=1.25, lift=0, headRot=-8,
           fN=(2, 0.95), fF=(-6, 0.9), hN=(66, 92, 0.7, 1.0), hF=(56, 92, 0.65, 0.95))
LOAF = dict(rot=-3, bend=20, bs=0.72, fat=1.35, loaf=(2.0, -3.0, 14.0, 10.5), sx=1.05, sy=0.92, lift=0, headRot=2,
            fN=(82, 0.6), fF=(74, 0.55), hN=(80, 92, 0.6, 0.85), hF=(72, 92, 0.55, 0.8))
OTHER = {
    "still": dict(SIT, earN=-6, earF=-4),
    "rest_1": dict(LOAF, eyes="closed", earN=-14, earF=-8, earBend=-6, breathe=1.0),
    "rest_2": dict(LOAF, eyes="closed", headRot=5, earN=-20, earF=-13, earBend=-8, breathe=0.955),
}
ALL_FINAL = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]


def pose_for(name, loop=None):
    loop = loop or LOOP
    if name.startswith("run_"):
        return dict(KEYS[loop[int(name[4:]) - 1]])
    if name in KEYS:
        return dict(KEYS[name])
    return dict(OTHER[name])
