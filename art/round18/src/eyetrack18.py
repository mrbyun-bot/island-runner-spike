"""눈-머리 좌표 표: 격자 맞춤 켬(17) / 끔(18) 두 경우, 108px 좌표."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import core18 as C, animals18 as A, build18 as B


def eye_dot(pose):
    for p in pose.parts:
        if p.kind == "dot" and p.snap:
            return p.polys[0][0]


import copy
# 17라운드 형태 재현: 치타 얼굴 A, 사람 17 자세표(공중 0.8, 접지 drop 0.35)
RUNNER17 = copy.deepcopy(A.RUNNER)
for k, v in (("run_1", dict(lean=12, drop=0.35, head=-6)), ("run_3", dict(lean=12, drop=0.35, head=-6)),
             ("run_2", dict(lean=14, lift=0.8, head=-8)), ("run_4", dict(lean=14, lift=0.8, head=-8))):
    RUNNER17[k].update(v)


def poses(i, form):
    if form == 17 and i == "cheetah":
        return {k: A.cheetah(v, "A") for k, v in A.CHEETAH.items()}
    if form == 17 and i == "runner":
        return {k: A.runner(v) for k, v in RUNNER17.items()}
    return A.build(i)


def table():
    L = ["# 눈-머리 좌표 표 (108px 좌표, 달리기 4장 + 정지)", "",
         "머리 = 머리 도형 중심(사람은 머리 원 중심). 눈(얼굴) = 머리 좌표계에서 계산한 눈 자리. 그린 눈 = 실제 찍힌 점.",
         "어긋남 = 그린 눈 − 눈(얼굴). 0 이면 눈이 머리에 붙어 같이 움직인다. '눈 이동'이 0 인데 '머리 이동'이 0 이 아니면 눈이 머리와 따로 논다.", "",
         "원인: 16라운드에 넣은 `core.snap_eyes()` 가 눈 중심을 36px 칸 격자(17라운드는 칸 가운데 3k+1.5)로 옮겼다. 머리가 3px 미만 움직이는 장에서는",
         "눈이 같은 칸에 남아 머리와 따로 놀았다. 18라운드는 `SNAP_EYES = False` 로 격자 맞춤을 끄고 눈을 머리 좌표 그대로 찍는다.", ""]
    for form in (17, 18):
        L += [f"# {'17라운드 형태(원인 재현)' if form == 17 else '18라운드 최종'}", ""]
        for i in B.IDS:
            L += [f"## {B.KO[i]} ({i})", "", "| 장 | 머리 중심 | 눈(얼굴) | 격자 맞춤 켬: 그린 눈 | 어긋남 | 격자 끔(18): 그린 눈 | 어긋남 | 머리 이동 | 켬일 때 눈 이동 |",
                  "|---|---|---|---|---|---|---|---|---|"]
            res = {}
            for snap in (True, False):
                C.SNAP_EYES = snap
                F, _ = C.fit(poses(i, form), B.LW)
                res[snap] = F
            L += rows(res)
    C.SNAP_EYES = False
    return "\n".join(L)


def rows(res):
    L = []
    if True:
        prev = prev17 = None
        for k in ["run_1", "run_2", "run_3", "run_4", "still"]:
            h = res[False][k].anchors["head"]
            e = res[False][k].anchors["eye"]
            d17 = eye_dot(res[True][k])
            d18 = eye_dot(res[False][k])
            f = lambda q: f"({q[0]:.1f}, {q[1]:.1f})"
            off = lambda d: f"{d[0]-e[0]:+.1f}, {d[1]-e[1]:+.1f}"
            mv = f"{h[0]-prev[0]:+.1f}, {h[1]-prev[1]:+.1f}" if prev and k != "still" else "—"
            mv17 = f"{d17[0]-prev17[0]:+.1f}, {d17[1]-prev17[1]:+.1f}" if prev and k != "still" else "—"
            L.append(f"| {k} | {f(h)} | {f(e)} | {f(d17)} | {off(d17)} | {f(d18)} | {off(d18)} | {mv} | {mv17} |")
            prev, prev17 = h, d17
        L.append("")
    return L


if __name__ == "__main__":
    t = table()
    open(os.path.join(B.D["sheets"], "eye_track.md"), "w").write(t + "\n")
    print(t)
