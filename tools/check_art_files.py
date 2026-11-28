#!/usr/bin/env python3
"""그림 파일 점검. Shared/Characters.swift 의 캐릭터 id 목록을 읽어 실제 파일과 대조한다.

  python3 tools/check_art_files.py            캐릭터 10종 + 시험용 hamster·shape 모두 점검
  python3 tools/check_art_files.py dog duck   몇 가지만 (캐릭터 id, hamster, shape)

없는 파일, 크기가 다른 파일(작은 것 108×108, _L 240×240), PNG 가 아닌 파일, 번들에서 겹치는 파일 이름,
목록에 없는 캐릭터 그림(남은 옛 파일)이 있으면 종료 코드 1.
(번들에는 하위 폴더 구조 없이 평평하게 복사되므로 폴더가 달라도 이름이 같으면 충돌한다.)
파일 이름 규칙은 Shared/Characters.swift(CharacterCatalog.fileName)와 같다. 바꾸면 같이 바꾼다.
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRAMES = ROOT / "Assets" / "frames"
CHAR_DIR = FRAMES / "characters"
CATALOG = ROOT / "Shared" / "Characters.swift"
POSES = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]
DEV_ARTS = ["hamster", "shape"]
SMALL, LARGE = 108, 240


def character_ids():
    """Characters.swift 의 CharacterInfo(id: "...", ...) 줄에서 id 를 순서대로 읽는다."""
    text = CATALOG.read_text(encoding="utf-8")
    ids = re.findall(r'CharacterInfo\(id:\s*"([a-z0-9_]+)"', text)
    if not ids:
        raise SystemExit(f"{CATALOG.relative_to(ROOT)} 에서 캐릭터 id 를 찾지 못함")
    return ids


def required(art, chars):
    """{파일 이름(확장자·@3x 없이): (찾을 폴더, 기대 크기)}"""
    out = {}
    if art in chars:
        for suffix, px in (("", SMALL), ("_L", LARGE)):
            for pose in POSES:
                out[f"{art}_{pose}{suffix}"] = (CHAR_DIR, px)
    elif art == "hamster":
        names = [f"hamsterold_run_{i}" for i in range(1, 5)] + ["hamsterold_rest_1", "hamsterold_rest_2",
                                                                 "hamsterold_still", "hamsterold_bg"]
        for n in names:
            out[n] = (FRAMES, SMALL)
    elif art == "shape":
        for i in range(1, 5):
            out[f"shape_{i}"] = (FRAMES, SMALL)
    else:
        raise SystemExit(f"모르는 art: {art} (캐릭터 id: {' '.join(chars)}, 시험용: {' '.join(DEV_ARTS)})")
    return out


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", head[16:24])


def bundle_names():
    """번들에 들어가는 PNG(src/, preview/, preview-*.png 제외 — project.yml excludes 와 같게)의 이름 → 경로 목록"""
    seen = {}
    for p in sorted(FRAMES.rglob("*.png")):
        rel = p.relative_to(FRAMES)
        if "src" in rel.parts or "preview" in rel.parts or p.name.startswith("preview-"):
            continue
        seen.setdefault(p.name, []).append(rel)
    return seen


def main(argv):
    chars = character_ids()
    arts = argv or (chars + DEV_ARTS)
    problems = []
    for art in arts:
        for name, (folder, px) in sorted(required(art, chars).items()):
            path = folder / f"{name}@3x.png"
            if not path.exists():
                problems.append(f"[{art}] 없음: {path.relative_to(ROOT)}")
                continue
            size = png_size(path)
            if size is None:
                problems.append(f"[{art}] PNG 아님: {path.relative_to(ROOT)}")
            elif size != (px, px):
                problems.append(f"[{art}] 크기 {size[0]}×{size[1]} (기대 {px}×{px}): {path.relative_to(ROOT)}")
    for fname, paths in bundle_names().items():
        if len(paths) > 1:
            problems.append("번들에서 이름 겹침: " + fname + " ← " + ", ".join(str(p) for p in paths))
    # characters/ 안에 목록에 없는 파일이 남아 있으면 알린다(옛 라운드 그림이 번들에 딸려 들어가는 것 방지)
    if not argv:
        expected = {f"{c}_{pose}{suffix}@3x.png" for c in chars for pose in POSES for suffix in ("", "_L")}
        for p in sorted(CHAR_DIR.glob("*.png")):
            if p.name not in expected:
                problems.append(f"목록에 없는 그림: {p.relative_to(ROOT)}")
    n = sum(len(required(a, chars)) for a in arts)
    if problems:
        print(f"실패: 문제 {len(problems)}건 (점검한 파일 {n}개)")
        for line in problems:
            print("  " + line)
        return 1
    print(f"통과: {', '.join(arts)} — 파일 {n}개 모두 있고 크기가 맞음, 이름 겹침 없음")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
