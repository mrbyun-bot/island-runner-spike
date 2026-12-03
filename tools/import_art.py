#!/usr/bin/env python3
"""그림 브랜치(art-roundN)의 색별 그림을 앱 자산 폴더로 가져온다.

  python3 tools/import_art.py --round 15              15라운드 그림 전부 (말·치타·돼지·사슴)
  python3 tools/import_art.py --round 16              16라운드에 있는 것만 덮어쓰기 (예: 사람 runner)
  python3 tools/import_art.py --round 16 --only runner
  python3 tools/import_art.py --round 15 --dry-run    무엇을 할지만 출력
  python3 tools/import_art.py --round 16 --src ~/island-runner-spike-r16   브랜치 대신 작업 폴더에서

가져오는 곳 (그림 브랜치 규칙, 15라운드 기준)
  art/roundN/colorways/<id>/<색id>/<id>_<포즈>[_L]@3x.png    색별 14장(작은 108px 7 + 큰 240px 7)
  art/roundN/colorways/colors.json                           색 목록 (id, name, hex)
  colorways 에 그 캐릭터가 없고 art/roundN/frames/<id>_<포즈>... 만 있으면 기본색(흰색)으로만 가져온다.

넣는 곳 (Shared/Characters.swift 규칙)
  Assets/frames/characters/<id>_<색id>_<포즈>[_L]@3x.png    (앱·위젯 확장 두 번들에 같은 이름으로 들어감)

하는 일
  1) Characters.swift 의 캐릭터 id·색 id 를 읽고, 그 라운드 colors.json 과 색 id·이름·hex 를 대조(다르면 멈춤)
  2) 캐릭터·색마다 14장이 다 있는지, PNG 인지, 크기(108/240)가 맞는지 검사. 한 장이라도 빠진 색은 가져오지 않는다
  3) 복사하면서 optipng 로 무손실 압축(있을 때만). 압축 전후 픽셀이 같은지 PIL 로 확인(있을 때만)
  4) 이번에 가져온 캐릭터의 옛 파일, 목록에 없는 캐릭터의 파일(7라운드 turtle 등)을 지운다
  5) 캐릭터별 개수·크기, 빠진 것, 번들 두 개 합계 용량을 출력
  끝나면 python3 tools/check_art_files.py 를 돌린다.
같은 라운드를 다시 돌려도 결과가 같다(덮어쓰기).
"""
import argparse
import io
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAR_DIR = ROOT / "Assets" / "frames" / "characters"
CATALOG = ROOT / "Shared" / "Characters.swift"
POSES = ["run_1", "run_2", "run_3", "run_4", "rest_1", "rest_2", "still"]
SMALL, LARGE = 108, 240


def catalog():
    text = CATALOG.read_text(encoding="utf-8")
    chars = re.findall(r'CharacterInfo\(id:\s*"([a-z0-9]+)"', text)
    colors = re.findall(r'BodyColor\(id:\s*"([a-z0-9]+)",\s*name:\s*"([^"]+)",\s*hex:\s*0x([0-9A-Fa-f]{6})\)', text)
    if not chars or not colors:
        raise SystemExit(f"{CATALOG.relative_to(ROOT)} 에서 캐릭터 id 나 색을 찾지 못함")
    return chars, [(i, n, h.upper()) for i, n, h in colors]


def png_size(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


class GitSource:
    """그림 브랜치에서 바로 읽는다(작업 폴더를 바꾸지 않음)."""

    def __init__(self, ref):
        self.ref = ref
        out = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", ref],
                             capture_output=True, text=True)
        if out.returncode != 0:
            raise FileNotFoundError(out.stderr.strip())
        self.files = set(out.stdout.splitlines())

    def exists(self, path):
        return path in self.files

    def read(self, path):
        return subprocess.run(["git", "-C", str(ROOT), "show", f"{self.ref}:{path}"],
                              capture_output=True, check=True).stdout

    def label(self):
        return f"브랜치 {self.ref}"


class DirSource:
    def __init__(self, base):
        self.base = Path(base).expanduser().resolve()
        if not self.base.is_dir():
            raise FileNotFoundError(f"폴더 없음: {self.base}")

    def exists(self, path):
        return (self.base / path).is_file()

    def read(self, path):
        return (self.base / path).read_bytes()

    def label(self):
        return f"폴더 {self.base}"


def open_source(args):
    if args.src:
        return DirSource(args.src)
    refs = [args.ref] if args.ref else [f"origin/art-round{args.round}", f"art-round{args.round}"]
    errors = []
    # origin 을 먼저: 다른 세션이 올린 최신 그림. 없으면 이 서버의 로컬 브랜치.
    subprocess.run(["git", "-C", str(ROOT), "fetch", "-q", "origin"], capture_output=True)
    for ref in refs:
        try:
            return GitSource(ref)
        except FileNotFoundError as e:
            errors.append(f"{ref}: {e}")
    raise SystemExit("그림 브랜치를 못 찾음:\n  " + "\n  ".join(errors))


def flat(data):
    """겹침 방식(FrameSchedule.overlapEnabled)은 그림이 불투명해야 한다. 검정 배경에 합성한다(tools/flatten_black.py)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from flatten_black import flatten_black
        return flatten_black(data)
    except ImportError:
        return data


def optimize(data):
    """optipng 무손실 압축. 없거나 실패하면 원본. 픽셀이 바뀌면 원본(안전)."""
    if not shutil.which("optipng"):
        return data, False
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "a.png"
        path.write_bytes(data)
        r = subprocess.run(["optipng", "-quiet", "-o5", "-strip", "all", str(path)], capture_output=True)
        if r.returncode != 0:
            return data, False
        out = path.read_bytes()
    try:
        from PIL import Image
        a = Image.open(io.BytesIO(data)).convert("RGBA").tobytes()
        b = Image.open(io.BytesIO(out)).convert("RGBA").tobytes()
        if a != b:
            return data, False
    except ImportError:
        pass
    return (out, True) if len(out) < len(data) else (data, False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--ref", help="git ref (기본 origin/art-roundN, 없으면 art-roundN)")
    ap.add_argument("--src", help="브랜치 대신 읽을 작업 폴더(그 안에 art/roundN/ 이 있어야 함)")
    ap.add_argument("--only", nargs="+", help="이 캐릭터 id 만")
    ap.add_argument("--no-optimize", action="store_true", help="optipng 압축 안 함")
    ap.add_argument("--keep-alpha", action="store_true", help="투명 배경 그대로 둠(겹침 방식에서는 쓰지 말 것)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    chars, colors = catalog()
    color_ids = [c[0] for c in colors]
    src = open_source(args)
    base = f"art/round{args.round}"
    print(f"가져오는 곳: {src.label()} {base}/")

    # 1) 색 목록 대조
    cj = f"{base}/colorways/colors.json"
    if src.exists(cj):
        theirs = json.loads(src.read(cj).decode("utf-8"))
        theirs = [(c["id"], c["name"], c["hex"].lstrip("#").upper()) for c in theirs]
        if theirs != colors:
            print("멈춤: 그림 브랜치 colors.json 과 Shared/Characters.swift BodyColorCatalog 가 다름")
            print("  그림:", theirs)
            print("  앱  :", colors)
            print("  Characters.swift 의 색 목록을 먼저 맞추세요(순서·이름·hex).")
            return 1
        print(f"색 목록 일치: {len(colors)}색 ({', '.join(color_ids)})")
    else:
        print(f"주의: {cj} 없음 — 색 목록 대조를 건너뜀")

    targets = args.only or chars
    unknown = [t for t in targets if t not in chars]
    if unknown:
        print(f"멈춤: 목록에 없는 id {unknown} (Characters.swift: {chars})")
        return 1

    # 2) 검사하며 모으기
    plan = {}        # 대상 파일 이름 → bytes
    report = []      # (id, 가져온 색 수, 빠진 색)
    problems = []
    for cid in targets:
        got, missing = [], []
        has_colorways = any(src.exists(f"{base}/colorways/{cid}/{c}/{cid}_still@3x.png") for c in color_ids)
        for color in color_ids:
            if has_colorways:
                folder = f"{base}/colorways/{cid}/{color}"
            elif color == "white":
                folder = f"{base}/frames"   # 색별 폴더가 없으면 frames 를 흰색으로
            else:
                missing.append(color)
                continue
            files = {}
            bad = []
            for suffix, px in (("", SMALL), ("_L", LARGE)):
                for pose in POSES:
                    path = f"{folder}/{cid}_{pose}{suffix}@3x.png"
                    if not src.exists(path):
                        bad.append(f"없음 {path}")
                        continue
                    data = src.read(path)
                    size = png_size(data)
                    if size is None:
                        bad.append(f"PNG 아님 {path}")
                    elif size != (px, px):
                        bad.append(f"크기 {size[0]}×{size[1]} (기대 {px}×{px}) {path}")
                    else:
                        files[f"{cid}_{color}_{pose}{suffix}@3x.png"] = data
            if bad and len(bad) == 14 and not files:
                missing.append(color)
            elif bad:
                problems += [f"[{cid}/{color}] {b}" for b in bad]
                missing.append(color)
            else:
                plan.update(files)
                got.append(color)
        report.append((cid, got, missing))

    # 3) 쓰기
    removed = []
    if CHAR_DIR.exists():
        for p in sorted(CHAR_DIR.glob("*.png")):
            owner = p.name.split("_", 1)[0]
            imported_now = owner in targets and any(owner == cid and got for cid, got, _ in report)
            if owner not in chars or (imported_now and p.name not in plan):
                removed.append(p)
    before = sum(p.stat().st_size for p in CHAR_DIR.glob("*.png")) if CHAR_DIR.exists() else 0
    written = optimized = 0
    raw_total = out_total = 0
    if not args.dry_run:
        CHAR_DIR.mkdir(parents=True, exist_ok=True)
        for p in removed:
            p.unlink()
        for name, data in sorted(plan.items()):
            if not args.keep_alpha:
                data = flat(data)
            out, done = (data, False) if args.no_optimize else optimize(data)
            (CHAR_DIR / name).write_bytes(out)
            written += 1
            optimized += done
            raw_total += len(data)
            out_total += len(out)

    # 4) 보고
    print()
    for cid, got, missing in report:
        n = len(got) * 14
        size = sum(len(plan[k]) for k in plan if k.startswith(cid + "_"))
        line = f"  {cid:8s} 색 {len(got)}/{len(color_ids)}  파일 {n:3d}장  원본 {size/1024:6.0f}KB"
        if missing:
            line += f"  빠짐: {', '.join(missing)}"
        print(line)
    if problems:
        print(f"\n문제 {len(problems)}건 (이 색들은 가져오지 않음):")
        for p in problems[:40]:
            print("  " + p)
    print(f"\n지운 옛 파일 {len(removed)}개" + (f" (예: {removed[0].name})" if removed else ""))
    if args.dry_run:
        print(f"[dry-run] 쓸 파일 {len(plan)}개, 아무것도 바꾸지 않음")
        return 1 if problems else 0
    after_files = sorted(CHAR_DIR.glob("*.png"))
    after = sum(p.stat().st_size for p in after_files)
    small = sum(p.stat().st_size for p in after_files if not p.name.endswith("_L@3x.png"))
    print(f"쓴 파일 {written}개 (optipng 압축 {optimized}개), 원본 {raw_total/1024/1024:.2f}MB → {out_total/1024/1024:.2f}MB")
    print(f"characters/ 전체: 파일 {len(after_files)}개, {after/1024/1024:.2f}MB "
          f"(작은 108px {small/1024/1024:.2f}MB + 큰 _L {(after-small)/1024/1024:.2f}MB), 이전 {before/1024/1024:.2f}MB")
    print(f"앱·위젯 확장 두 번들 합계(그림만): 약 {2*after/1024/1024:.2f}MB")
    print("\n다음: python3 tools/check_art_files.py")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
