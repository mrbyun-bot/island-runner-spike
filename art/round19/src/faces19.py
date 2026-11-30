"""치타 얼굴 변형 비교 시트(캐러멜): 변형마다 _L 240(정지·run_2 머리 확대 포함) + 108 + 36px 3배."""
import sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import core19 as C, animals19 as A, build19 as B

pal = B.pal_for(B._CID["caramel"])
rows = list(A.CHEETAH_FACES)
cols = ["still", "run_2", "run_3"]
RH = 250
W = 16 + 3 * 244 + 190 + 3 * 112 + 20
im = Image.new("RGB", (W, 40 + RH * len(rows)), B.BG)
d = ImageDraw.Draw(im)
B.label(d, (16, 10), "치타 얼굴 변형(캐러멜). 왼쪽: _L 240px 정지·run_2·run_3, 가운데: 정지 얼굴(_L 확대), 오른쪽: 36px 3배", 13)
for r, f in enumerate(rows):
    poses = {k: A.cheetah(A.CHEETAH[k], f) for k in A.CHEETAH}
    F, _ = C.fit(poses, B.LW)
    y = 40 + r * RH
    for c, k in enumerate(cols):
        L = C.on_black(C.render(F[k], pal, 240, B.LW))
        im.paste(L, (16 + c * 244, y))
        if k == "still":
            hx, hy = F[k].anchors["eye"]
            X, Y = int(hx * 2 + 12), int(hy * 2 + 12)
            crop = L.crop((X - 26, Y - 26, X + 38, Y + 38)).resize((180, 180), Image.LANCZOS)
            im.paste(crop, (16 + 3 * 244, y + 30))
    for c, k in enumerate(cols):
        im.paste(C.x3(C.to36(C.render(F[k], pal, 108, B.LW))), (16 + 3 * 244 + 194 + c * 112, y + 60))
    B.label(d, (16, y + 228), A.CHEETAH_FACES[f]["name"], 13, B.TXT, True)
im.save(os.path.join(B.D["sheets"], "face_cheetah_variants.png"))
