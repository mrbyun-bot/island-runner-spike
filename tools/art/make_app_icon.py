#!/usr/bin/env python3
"""앱 아이콘 1024px 만들기 (12/2, 1.0 출시판).

검정 바탕(#000000)에 선 사람(흰색 #F4F1EC, 달리기 run_2 자세 = stick(1)). 그림은 tools/art/ideas_ecg_stick.py 의
stick 함수를 그대로 쓴다(앱 안 캐릭터와 같은 선 굵기·비율). 먼 쪽 팔다리 회색(#8E8A84)도 앱 그림과 같다.
Inkscape 로 렌더한 뒤 알파를 없앤 RGB PNG 로 저장한다(애플 규칙: 투명 없음, 둥근 모서리는 애플이 씌움).

  python3 tools/art/make_app_icon.py            → App/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png
  python3 tools/art/make_app_icon.py --preview  → 위 파일 + 둥근 모서리·작은 크기 미리보기(저장소 밖 임시 폴더)

배치: 그림의 실제 테두리(렌더 후 잰 값)를 캔버스 가운데에 두고, 긴 변이 캔버스의 FILL 비율이 되게 키운다.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import ideas_ecg_stick as ideas  # noqa: E402

SIZE = 1024
FILL = 0.70          # 그림 긴 변 / 캔버스
OUT = ROOT / "App" / "Assets.xcassets" / "AppIcon.appiconset" / "AppIcon-1024.png"


def render(svg_text, png_path, size):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg_text)
        svg_path = f.name
    subprocess.run(["inkscape", svg_path, "--export-type=png", f"--export-filename={png_path}",
                    f"--export-width={size}", f"--export-height={size}"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    Path(svg_path).unlink()


def figure_bbox(fragment, work):
    """투명 바탕에 100×100 좌표계 그림을 1000px 로 그려 실제 테두리(100 좌표계)를 잰다."""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" viewBox="0 0 100 100">{fragment}</svg>'
    png = work / "bbox.png"
    render(svg, png, 1000)
    box = Image.open(png).getchannel("A").getbbox()
    return [v / 10 for v in box]  # x0, y0, x1, y1 (100 좌표계)


def main(argv):
    fragment = ideas.stick(1)  # run_2
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        x0, y0, x1, y1 = figure_bbox(fragment, work)
        w, h = x1 - x0, y1 - y0
        scale = FILL * SIZE / max(w, h)
        tx = SIZE / 2 - scale * (x0 + w / 2)
        ty = SIZE / 2 - scale * (y0 + h / 2)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">'
               f'<rect width="{SIZE}" height="{SIZE}" fill="#000000"/>'
               f'<g transform="translate({tx:.2f},{ty:.2f}) scale({scale:.4f})">{fragment}</g></svg>')
        raw = work / "icon.png"
        render(svg, raw, SIZE)
        img = Image.open(raw).convert("RGBA")
        flat = Image.new("RGB", img.size, (0, 0, 0))
        flat.paste(img, mask=img.getchannel("A"))
        OUT.parent.mkdir(parents=True, exist_ok=True)
        flat.save(OUT, optimize=True)
        print(f"저장: {OUT.relative_to(ROOT)} {flat.size} {flat.mode}, 그림 테두리 {w:.1f}×{h:.1f} → 배율 {scale:.2f}")

    if "--preview" in argv:
        prev_dir = Path(tempfile.gettempdir()) / "island-runner-icon-preview"
        prev_dir.mkdir(exist_ok=True)
        icon = Image.open(OUT).convert("RGB")
        mask = Image.new("L", icon.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, SIZE - 1, SIZE - 1], radius=int(SIZE * 0.2237), fill=255)
        sheet = Image.new("RGB", (SIZE + 40 + 180 + 40 + 120 + 40 + 60 + 40, SIZE + 80), (242, 242, 242))
        x = 40
        for px in (SIZE, 180, 120, 60):
            im = icon.resize((px, px), Image.LANCZOS)
            m = mask.resize((px, px), Image.LANCZOS)
            sheet.paste(im, (x, 40), m)
            x += px + 40
        path = prev_dir / "icon-preview.png"
        sheet.save(path)
        print(f"미리보기: {path}")


if __name__ == "__main__":
    main(sys.argv[1:])
