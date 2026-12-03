#!/usr/bin/env python3
"""캐릭터 그림을 검정 배경으로 불투명하게 만든다 (겹침 방식에 필요, 12/3).

왜: 장면 창을 겹쳐 켜면(Shared/FrameSchedule.swift overlapEnabled) 두 장면이 잠깐 같은 칸에 같이 열린다.
그림이 투명하면 두 장면이 겹쳐 비쳐 보이고, 불투명하면 위에 쌓인(번호가 작은) 장면이 아래 장면을 완전히 덮는다.
아일랜드·잠금 화면 카드·앱 무대 배경이 모두 검정(#000)이라 눈에 띄지 않는다.

  python3 tools/flatten_black.py                 Assets/frames/characters/*.png 를 제자리에서 바꿈(이미 불투명하면 건너뜀)
  python3 tools/flatten_black.py --check         바꾸지 않고 투명한 파일이 있는지만 본다(있으면 종료 코드 1)
"""
import io
import sys
from pathlib import Path

CHAR_DIR = Path(__file__).resolve().parent.parent / "Assets" / "frames" / "characters"


def is_opaque(data):
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    if im.mode in ("RGB", "L"):
        return True
    return im.convert("RGBA").getchannel("A").getextrema()[0] == 255


def flatten_black(data):
    """PNG 바이트를 검정 배경에 합성한 RGB PNG 바이트로. 이미 불투명하면 그대로."""
    from PIL import Image
    if is_opaque(data):
        return data
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
    bg.alpha_composite(im)
    out = io.BytesIO()
    bg.convert("RGB").save(out, "PNG", optimize=True)
    return out.getvalue()


def main():
    check = "--check" in sys.argv
    files = sorted(CHAR_DIR.glob("*.png"))
    transparent = [p for p in files if not is_opaque(p.read_bytes())]
    if check:
        print(f"투명한 그림 {len(transparent)}개 / 전체 {len(files)}개")
        for p in transparent[:10]:
            print("  " + p.name)
        return 1 if transparent else 0
    for p in transparent:
        p.write_bytes(flatten_black(p.read_bytes()))
    print(f"검정 배경으로 불투명하게 바꾼 그림 {len(transparent)}개 (이미 불투명 {len(files) - len(transparent)}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
