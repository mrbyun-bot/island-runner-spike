"""작업용: 윤곽선 있음/없음 × 머리카락 3안, 남녀, sky 조합. 240px + 36px 3배."""
import sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import core19 as C, animals19 as A, build19 as B, outfits19 as O
hairs = [("#0D0A36", "예시 그대로 짙은 남색"), ("#3D3566", "밝힌 남색"), ("#5A3A2C", "짙은 갈색")]
rows = [(sx, ol, h) for sx in ("m", "f") for ol in (True, False) for h in hairs]
ks = ["run_1", "run_2", "still"]
im = Image.new("RGB", (330 + 3 * 244 + 3 * 112, 34 + len(rows) * 246), B.BG)
d = ImageDraw.Draw(im)
B.label(d, (16, 10), "사람 스타일 비교(하늘 조합): 윤곽선 있음/없음 × 머리카락 3안. 왼쪽 240px, 오른쪽 36px 3배", 13)
for r, (sx, ol, (h, hn)) in enumerate(rows):
    F, _ = C.fit(A.build("runner_" + sx), B.LW)
    pal = O.pal("sky", hair=h)
    y = 34 + r * 246
    B.label(d, (16, y + 100), f"{'남' if sx == 'm' else '여'} · {'검정 윤곽선' if ol else '윤곽선 없음'}", 13, B.TXT, True)
    B.label(d, (16, y + 122), f"머리 {h} {hn}", 12, B.DIM)
    for c, k in enumerate(ks):
        im.paste(C.on_black(C.render(F[k], pal, 240, B.LW, outline=ol)), (330 + c * 244, y))
        im.paste(C.x3(C.to36(C.render(F[k], pal, 108, B.LW, outline=ol))), (330 + 3 * 244 + c * 112, y + 60))
im.save(os.path.join(B.D["sheets"], "runner_style_compare.png"))
