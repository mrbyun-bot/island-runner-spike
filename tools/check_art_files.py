#!/usr/bin/env python3
"""그림 파일 점검. Shared/Characters.swift 의 캐릭터 id·몸 색 id 를 읽어 실제 파일과 대조한다.

  python3 tools/check_art_files.py            캐릭터(1.0 은 선 사람 1종) × 9색 + 시험용 shape 모두 점검
  python3 tools/check_art_files.py stick      몇 가지만 (캐릭터 id, shape)
  python3 tools/check_art_files.py --strict   그림이 아직 없는 캐릭터(준비 중)도 실패로 본다

파일 규칙 (Shared/Characters.swift CharacterCatalog.fileName 과 같다. 바꾸면 같이 바꾼다)
  Assets/frames/characters/{id}_{색id}_{run_1..4, rest_1..2, still}@3x.png     108×108
  Assets/frames/characters/{id}_{색id}_{...}_L@3x.png                           240×240

판정
  실패(종료 코드 1): 한 색의 14장 중 일부만 있음, 크기가 다름, PNG 아님, 번들에서 겹치는 이름,
                    목록에 없는 그림(남은 옛 파일), 기본 캐릭터의 기본색이 없음
  알림(통과):        캐릭터 그림이 하나도 없음 → 앱에서 "준비 중"(예: 16라운드 전 runner),
                    어떤 색만 통째로 없음 → 그 색 점이 흐리게
(번들에는 하위 폴더 구조 없이 평평하게 복사되므로 폴더가 달라도 이름이 같으면 충돌한다.)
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
DEV_ARTS = ["shape"]  # 옛 햄스터(hamster)는 12/2 출시 정리 때 지움
SMALL, LARGE = 108, 240


def catalog():
    """Characters.swift 에서 캐릭터 id, 색 id, 기본 캐릭터, 캐릭터별 기본색을 읽는다."""
    text = CATALOG.read_text(encoding="utf-8")
    chars = re.findall(r'CharacterInfo\(id:\s*"([a-z0-9_]+)"', text)
    colors = re.findall(r'BodyColor\(id:\s*"([a-z0-9_]+)"', text)
    default = re.search(r'CharacterCatalog[\s\S]*?defaultID\s*=\s*"([a-z0-9_]+)"', text)
    default_color = re.search(r'BodyColorCatalog[\s\S]*?defaultID\s*=\s*"([a-z0-9_]+)"', text)
    char_colors = dict(re.findall(r'CharacterInfo\(id:\s*"([a-z0-9_]+)"[^)]*defaultColor:\s*"([a-z0-9_]+)"', text))
    if not chars or not colors or not default or not default_color:
        raise SystemExit(f"{CATALOG.relative_to(ROOT)} 에서 캐릭터·색 목록을 읽지 못함")
    return chars, colors, default.group(1), default_color.group(1), char_colors


def names_for(cid, color):
    return {f"{cid}_{color}_{pose}{suffix}": px for suffix, px in (("", SMALL), ("_L", LARGE)) for pose in POSES}


def dev_required(art):
    if art == "shape":
        return {f"shape_{i}": SMALL for i in range(1, 5)}
    raise KeyError(art)


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", head[16:24])


def png_color_type(path):
    """PNG 색 종류 바이트(IHDR). 0 회색, 2 RGB, 3 팔레트, 4 회색+투명, 6 RGBA."""
    with open(path, "rb") as f:
        head = f.read(26)
    return head[25] if len(head) >= 26 else None


def overlap_enabled():
    """Shared/FrameSchedule.swift 의 overlapEnabled (겹침 방식이면 캐릭터 그림이 불투명해야 한다)"""
    text = (ROOT / "Shared" / "FrameSchedule.swift").read_text(encoding="utf-8")
    m = re.search(r"overlapEnabled\s*=\s*(true|false)", text)
    return bool(m and m.group(1) == "true")


def bundle_names():
    """번들에 들어가는 PNG(src/, preview/, preview-*.png 제외 — project.yml excludes 와 같게)의 이름 → 경로 목록"""
    seen = {}
    for p in sorted(FRAMES.rglob("*.png")):
        rel = p.relative_to(FRAMES)
        if "src" in rel.parts or "preview" in rel.parts or p.name.startswith("preview-"):
            continue
        seen.setdefault(p.name, []).append(rel)
    return seen


OVERLAP = overlap_enabled()


def check_file(path, px, tag, problems):
    if OVERLAP and path.exists() and CHAR_DIR in path.parents and png_color_type(path) in (4, 6):
        problems.append(f"[{tag}] 투명 배경 그림(겹침 방식은 검정 배경 불투명 필요, python3 tools/flatten_black.py): {path.relative_to(ROOT)}")
    size = png_size(path)
    if size is None:
        problems.append(f"[{tag}] PNG 아님: {path.relative_to(ROOT)}")
    elif size != (px, px):
        problems.append(f"[{tag}] 크기 {size[0]}×{size[1]} (기대 {px}×{px}): {path.relative_to(ROOT)}")


def main(argv):
    strict = "--strict" in argv
    argv = [a for a in argv if a != "--strict"]
    chars, colors, default_char, default_color, char_colors = catalog()
    problems, notes = [], []

    for c in chars + colors:
        if "_" in c:
            problems.append(f"id 에 밑줄 금지(파일 이름이 헷갈림): {c}")
    if default_char not in chars:
        problems.append(f"기본 캐릭터 {default_char} 가 목록에 없음")

    arts = argv or (chars + DEV_ARTS)
    checked = 0
    ready = {}
    for art in arts:
        if art in DEV_ARTS:
            for name, px in sorted(dev_required(art).items()):
                path = FRAMES / f"{name}@3x.png"
                checked += 1
                if not path.exists():
                    problems.append(f"[{art}] 없음: {path.relative_to(ROOT)}")
                else:
                    check_file(path, px, art, problems)
            continue
        if art not in chars:
            raise SystemExit(f"모르는 art: {art} (캐릭터 id: {' '.join(chars)}, 시험용: {' '.join(DEV_ARTS)})")
        ok_colors, empty_colors = [], []
        for color in colors:
            need = names_for(art, color)
            present = {n: px for n, px in need.items() if (CHAR_DIR / f"{n}@3x.png").exists()}
            checked += len(need)
            if not present:
                empty_colors.append(color)
                continue
            for n in sorted(set(need) - set(present)):
                problems.append(f"[{art}/{color}] 없음(14장 중 일부만 있음): Assets/frames/characters/{n}@3x.png")
            for n, px in sorted(present.items()):
                check_file(CHAR_DIR / f"{n}@3x.png", px, f"{art}/{color}", problems)
            if len(present) == len(need):
                ok_colors.append(color)
        ready[art] = ok_colors
        if len(empty_colors) == len(colors):
            msg = f"[{art}] 그림 없음 → 앱에서 \"준비 중\" (그림이 오면 tools/import_art.py 로 넣기)"
            (problems if strict or art == default_char else notes).append(msg)
        elif empty_colors:
            notes.append(f"[{art}] 색 {len(empty_colors)}개 그림 없음(흐린 점): {', '.join(empty_colors)}")
        want = char_colors.get(art, default_color)
        if ok_colors and want not in ok_colors and default_color not in ok_colors:
            notes.append(f"[{art}] 기본색 {want}·{default_color} 그림이 없어 {ok_colors[0]} 로 보임")
    if default_char in ready and default_color not in ready[default_char]:
        problems.append(f"기본 캐릭터 {default_char} 의 기본색 {default_color} 그림이 없음(처음 화면이 빈다)")

    # Assets/frames 맨 위에 시험용 도형 말고 다른 PNG 가 남아 있으면(지운 햄스터 등) 알린다
    if not argv:
        allowed_top = {f"{n}@3x.png" for a in DEV_ARTS for n in dev_required(a)}
        for p in sorted(FRAMES.glob("*.png")):
            if p.name not in allowed_top and not p.name.startswith("preview-"):
                problems.append(f"쓰지 않는 그림(번들에 들어감): {p.relative_to(ROOT)}")

    for fname, paths in bundle_names().items():
        if len(paths) > 1:
            problems.append("번들에서 이름 겹침: " + fname + " ← " + ", ".join(str(p) for p in paths))
    # characters/ 안에 규칙에 없는 파일(옛 라운드 그림, 목록에 없는 캐릭터·색)이 남아 있으면 알린다
    if not argv:
        expected = {f"{n}@3x.png" for c in chars for col in colors for n in names_for(c, col)}
        for p in sorted(CHAR_DIR.glob("*")):
            if p.name not in expected and p.name != ".gitkeep":
                problems.append(f"목록에 없는 그림: {p.relative_to(ROOT)}")

    total = sum(p.stat().st_size for p in CHAR_DIR.glob("*.png"))
    count = len(list(CHAR_DIR.glob("*.png")))
    summary = ", ".join(f"{a} {len(ready[a])}색" for a in ready)
    for line in notes:
        print("알림: " + line)
    if problems:
        print(f"실패: 문제 {len(problems)}건 (점검한 자리 {checked}개)")
        for line in problems:
            print("  " + line)
        return 1
    dev = " ".join(a for a in arts if a in DEV_ARTS)
    print(f"통과: {', '.join(x for x in (summary, dev) if x)} — 있는 파일은 모두 크기가 맞고 이름 겹침 없음")
    print(f"  characters/ 파일 {count}개, {total/1024/1024:.2f}MB (앱·확장 두 번들이면 약 {2*total/1024/1024:.2f}MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
