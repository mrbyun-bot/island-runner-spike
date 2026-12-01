#!/usr/bin/env python3
"""깜빡임 마스크 폰트 5개를 만든다 (fontTools, 리눅스에서 실행).

실행:  python3 tools/fontgen.py            # Fonts/IRMask*.ttf 생성 + 검사
       python3 tools/fontgen.py --check    # 만들지 않고 있는 파일만 검사

설계
- IRMaskEven: 짝수 숫자(0 2 4 6 8) = 칸 전체를 채운 사각형, 홀수 숫자 = 빈 글리프.
- IRMaskOdd : 반대.
- 숫자는 모두 폭 1000(1em). 앱에서 글자 크기 = 칸 크기(36pt)로 쓰고 오른쪽 정렬 후 잘라 내면
  마지막 숫자 한 칸만 남는다. 콜론·공백 등 숫자 아닌 글자는 폭 0, 빈 글리프.
- 숫자 아닌 글자를 cmap 에 넣는 이유: 폰트에 없는 글자는 iOS 가 다른 폰트로 대신 그려서
  마스크에 구멍이 뚫릴 수 있다. 그래서 타이머에 나올 만한 글자를 모두 "빈 글리프"로 받는다.
- 지역 설정에 따라 숫자가 아라비아-인도 숫자 등으로 나올 수 있어 그 숫자들도 같은 짝홀로 넣었다.
- 격자 fps(8, 12)는 폰트와 관계없다. 12fps 용 폰트는 따로 만들지 않는다(tools/schedule.py --json 의 font.note).
- 외부 글꼴을 쓰지 않는다. 사각형 하나만 직접 그린다.

3나머지 폰트 (12/1, 5단계의 느림 = 3초 주기)
- IRMask3R0 / R1 / R2: 타이머 값 S(초)를 3으로 나눈 나머지가 0 / 1 / 2 이면 칸을 채운다.
- 화면 글자는 "M:SS". 60 이 3의 배수라 S mod 3 = SS mod 3 이고, 이것은 마지막 숫자 하나로는 못 정한다.
  그래서 숫자 두 개를 합자(GSUB 합자 대체, liga·rlig·ccmp 세 기능에 모두 걸어 둠)로 글리프 하나(폭 1em)로 바꾼다.
  "SS" 는 콜론 바로 뒤에서 시작하므로 왼쪽부터 짝을 지으면 초 두 자리가 반드시 한 짝이 된다
  (분 자리도 짝지어지지만 왼쪽이라 잘려 나간다).
- 합자가 안 먹으면 숫자 글리프는 모두 빈 칸(폭 1em)이라 느림 단계 그림이 통째로 안 보인다.
  맥에서 p0w3 모드(Shared/SpriteView.swift)로 먼저 확인한다: 흰 칸이 1초 켜지고 2초 꺼져야 한다.
- 짝홀 폰트(IRMaskEven/Odd)는 11/27 파일과 같은 바이트로 다시 만들어진다(시각 고정). 바뀌면 검사가 알린다.
"""
import io
import json
import os
import subprocess
import sys

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "Fonts")
UPM = 1000
ASCENT, DESCENT = 800, -200          # 줄 높이 = 1000 = 글자 크기
FILL_Y = (-1000, 1800)               # 세로는 넉넉히 채운다(앱에서 칸 높이로 잘라 냄)
# 폰트 이름 -> (나머지 법, 나머지). tools/schedule.py FONT_NAMES 와 같아야 한다(검사함).
FAMILIES = {"IRMaskEven": (2, 0), "IRMaskOdd": (2, 1),
            "IRMask3R0": (3, 0), "IRMask3R1": (3, 1), "IRMask3R2": (3, 2)}

# 숫자 묶음: (이름 접두, 0 의 코드포인트)
DIGIT_SETS = [
    ("d", 0x0030),        # ASCII 0-9
    ("ar", 0x0660),       # 아라비아-인도 숫자
    ("fa", 0x06F0),       # 확장 아라비아-인도 숫자
    ("dv", 0x0966),       # 데바나가리 숫자
    ("fw", 0xFF10),       # 전각 숫자
]
# 폭 0 빈 글리프로 받을 글자: ASCII 인쇄 가능 문자 중 숫자 아닌 것 + 타이머에 나올 수 있는 공백·기호
BLANK_EXTRA = [0x00A0, 0x2007, 0x2008, 0x2009, 0x200A, 0x200B, 0x202F, 0x2212, 0x2236, 0xFF1A, 0x066B, 0x066C,
               0x200E, 0x200F, 0x061C, 0x2066, 0x2067, 0x2068, 0x2069]


def blank_codepoints():
    cps = [c for c in range(0x20, 0x7F) if not (0x30 <= c <= 0x39)]
    return cps + BLANK_EXTRA


def build(family, modulus, residue):
    if modulus == 2:
        return build_parity(family, "even" if residue == 0 else "odd")
    return build_pairs(family, modulus, residue)


def build_parity(family, parity):
    glyph_order = [".notdef", "blank", "fill_digit", "empty_digit"]
    cmap = {}
    for prefix, zero in DIGIT_SETS:
        for d in range(10):
            filled = (d % 2 == 0) == (parity == "even")
            cmap[zero + d] = "fill_digit" if filled else "empty_digit"
    for cp in blank_codepoints():
        cmap[cp] = "blank"

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)

    def empty():
        return TTGlyphPen(None).glyph()

    pen = TTGlyphPen(None)
    x0, x1 = 0, UPM
    y0, y1 = FILL_Y
    pen.moveTo((x0, y0)); pen.lineTo((x0, y1)); pen.lineTo((x1, y1)); pen.lineTo((x1, y0)); pen.closePath()
    glyphs = {".notdef": empty(), "blank": empty(), "fill_digit": pen.glyph(), "empty_digit": empty()}
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({".notdef": (0, 0), "blank": (0, 0), "fill_digit": (UPM, 0), "empty_digit": (UPM, 0)})
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, lineGap=0)
    fb.setupNameTable({
        "familyName": family,
        "styleName": "Regular",
        "uniqueFontIdentifier": f"{family}-spike-1",
        "fullName": family,
        "psName": family,
        "version": "Version 1.000",
        "copyright": "Island Runner spike, original mask font (no third-party outlines)",
    })
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=DESCENT, sTypoLineGap=0,
                usWinAscent=FILL_Y[1], usWinDescent=-FILL_Y[0], fsType=0)
    fb.setupPost()
    return save(fb.font, family)


def save(font, family):
    # 같은 입력이면 같은 파일이 나오게 시각 고정 (2026-11-27 00:00 UTC, 1904 기준 초)
    fixed = 3847219200
    font["head"].created = fixed
    font["head"].modified = fixed
    font.recalcTimestamp = False
    path = os.path.join(OUT_DIR, f"{family}.ttf")
    font.save(path)
    return path


def fill_glyph():
    pen = TTGlyphPen(None)
    y0, y1 = FILL_Y
    pen.moveTo((0, y0)); pen.lineTo((0, y1)); pen.lineTo((UPM, y1)); pen.lineTo((UPM, y0)); pen.closePath()
    return pen.glyph()


def pair_fills(modulus, residue):
    """두 자리 "td" -> 채움 여부. (10t + d) mod m == residue"""
    return {(t, d): (10 * t + d) % modulus == residue for t in range(10) for d in range(10)}


def build_pairs(family, modulus, residue):
    """숫자 글리프 n0..n9(빈 칸, 폭 1em) + 두 자리 합자 -> pair_fill / pair_empty (폭 1em)."""
    digits = [f"n{d}" for d in range(10)]
    glyph_order = [".notdef", "blank"] + digits + ["pair_fill", "pair_empty"]
    cmap = {}
    for prefix, zero in DIGIT_SETS:
        for d in range(10):
            cmap[zero + d] = digits[d]
    for cp in blank_codepoints():
        cmap[cp] = "blank"

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    empty = lambda: TTGlyphPen(None).glyph()
    glyphs = {".notdef": empty(), "blank": empty(), "pair_fill": fill_glyph(), "pair_empty": empty()}
    glyphs.update({g: empty() for g in digits})
    fb.setupGlyf(glyphs)
    metrics = {".notdef": (0, 0), "blank": (0, 0), "pair_fill": (UPM, 0), "pair_empty": (UPM, 0)}
    metrics.update({g: (UPM, 0) for g in digits})
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, lineGap=0)
    fb.setupNameTable({
        "familyName": family,
        "styleName": "Regular",
        "uniqueFontIdentifier": f"{family}-spike-1",
        "fullName": family,
        "psName": family,
        "version": "Version 1.000",
        "copyright": "Island Runner spike, original mask font (no third-party outlines)",
    })
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=DESCENT, sTypoLineGap=0,
                usWinAscent=FILL_Y[1], usWinDescent=-FILL_Y[0], fsType=0)
    fb.setupPost()
    rules = "\n".join(f"    sub n{t} n{d} by {'pair_fill' if on else 'pair_empty'};"
                      for (t, d), on in sorted(pair_fills(modulus, residue).items()))
    fea = f"""languagesystem DFLT dflt;
languagesystem latn dflt;
languagesystem arab dflt;
languagesystem deva dflt;
languagesystem dev2 dflt;
lookup PAIRS {{
{rules}
}} PAIRS;
feature ccmp {{ lookup PAIRS; }} ccmp;
feature rlig {{ lookup PAIRS; }} rlig;
feature liga {{ lookup PAIRS; }} liga;
"""
    addOpenTypeFeaturesFromString(fb.font, fea)
    return save(fb.font, family)


def ligature_map(font):
    """GSUB 의 합자 표를 {(첫 글리프, 둘째 글리프): 결과 글리프} 로 읽는다."""
    out = {}
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            for first, ligs in sub.ligatures.items():
                for lig in ligs:
                    if len(lig.Component) == 1:
                        out[(first, lig.Component[0])] = lig.LigGlyph
    return out


def shape(font, text, ligs):
    """왼쪽부터 두 글리프씩 합자를 적용한 글리프 줄(가장 단순한 GSUB 합자 동작 흉내).
    iOS(CoreText)의 실제 모양 잡기는 확인 못 함. 맥에서 p0w3 로 확인한다."""
    cmap = font.getBestCmap()
    glyphs = [cmap.get(ord(ch), ".notdef") for ch in text]
    out = []
    i = 0
    while i < len(glyphs):
        if i + 1 < len(glyphs) and (glyphs[i], glyphs[i + 1]) in ligs:
            out.append(ligs[(glyphs[i], glyphs[i + 1])])
            i += 2
        else:
            out.append(glyphs[i])
            i += 1
    return out


def load_schedule():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "schedule.py"), "--json"],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def ttx_dump(path):
    """ttx 로 cmap·hmtx·GlyphOrder 를 XML 로 덤프한다 (fontTools.ttx, ttx 명령과 같음)."""
    xml_path = path[:-4] + ".ttx"
    tables = ["-t", "cmap", "-t", "hmtx", "-t", "GlyphOrder", "-t", "name"]
    if "GSUB" in TTFont(path):
        tables += ["-t", "GSUB"]
    subprocess.run([sys.executable, "-m", "fontTools.ttx", "-q", "-o", xml_path] + tables + [path], check=True)
    return xml_path


def check(path, modulus, residue):
    if modulus == 2:
        return check_parity(path, "even" if residue == 0 else "odd")
    return check_pairs(path, modulus, residue)


def check_pairs(path, modulus, residue):
    """타이머가 8시간+α 동안 보일 수 있는 모든 글자("1:00" ~ "720:59", 다른 숫자 묶음 포함)를 흉내 내
    오른쪽 끝 1em 글리프가 S mod m == residue 일 때만 채움인지 본다."""
    font = TTFont(path)
    problems = []
    ligs = ligature_map(font)
    hmtx = font["hmtx"].metrics
    if len(ligs) != 100:
        problems.append(f"합자 {len(ligs)}개, 기대 100")
    feats = sorted({fr.FeatureTag for fr in font["GSUB"].table.FeatureList.FeatureRecord})
    if feats != ["ccmp", "liga", "rlig"]:
        problems.append(f"GSUB 기능 {feats}")
    scripts = sorted(sr.ScriptTag for sr in font["GSUB"].table.ScriptList.ScriptRecord)
    if "DFLT" not in scripts or "latn" not in scripts:
        problems.append(f"GSUB 문자 체계 {scripts}")
    checked = 0
    for prefix, zero in DIGIT_SETS:
        tr = str.maketrans("0123456789", "".join(chr(zero + d) for d in range(10)))
        for minutes in range(1, 721):
            for sec in range(60):
                text = f"{minutes}:{sec:02d}".translate(tr)
                g = shape(font, text, ligs)
                want = "pair_fill" if (60 * minutes + sec) % modulus == residue else "pair_empty"
                width = sum(hmtx[x][0] for x in g)
                if g[-1] != want:
                    problems.append(f"{text!r} 끝 글리프 {g[-1]}, 기대 {want}")
                if width > 8 * UPM:
                    problems.append(f"{text!r} 폭 {width} > 8em (넓은 틀을 넘음)")
                checked += 1
                if len(problems) > 20:
                    return problems
    for g in [f"n{d}" for d in range(10)] + ["pair_fill", "pair_empty"]:
        if hmtx[g][0] != UPM:
            problems.append(f"{g} 폭 {hmtx[g][0]}")
    if hmtx["blank"][0] != 0:
        problems.append("blank 폭이 0 이 아님")
    glyf = font["glyf"]
    if (glyf["pair_fill"].xMin, glyf["pair_fill"].xMax) != (0, UPM):
        problems.append("채움 합자 가로 범위가 0..1em 이 아님")
    for g in [f"n{d}" for d in range(10)] + ["pair_empty", "blank", ".notdef"]:
        if glyf[g].numberOfContours != 0:
            problems.append(f"{g} 가 비어 있지 않음")
    ps = font["name"].getDebugName(6)
    size = os.path.getsize(path)
    ttx = ttx_dump(path)
    print(f"{os.path.relpath(path, ROOT)}: PostScript 이름 {ps}, 합자 {len(ligs)}개, 기능 {feats}, 문자 체계 {scripts}, "
          f"흉내 낸 타이머 글자 {checked}개, 파일 {size} 바이트, ttx 덤프 {os.path.relpath(ttx, ROOT)}")
    if size > 100 * 1024:
        problems.append(f"파일이 100KB 초과: {size}")
    if ps != os.path.basename(path)[:-4]:
        problems.append(f"PostScript 이름 {ps} 가 파일 이름과 다름")
    return problems


def check_parity(path, parity):
    font = TTFont(path)
    problems = []
    order = font.getGlyphOrder()
    cmap = font.getBestCmap()
    hmtx = font["hmtx"].metrics
    filled_expected = {0, 2, 4, 6, 8} if parity == "even" else {1, 3, 5, 7, 9}
    for prefix, zero in DIGIT_SETS:
        for d in range(10):
            g = cmap.get(zero + d)
            want = "fill_digit" if d in filled_expected else "empty_digit"
            if g != want:
                problems.append(f"U+{zero + d:04X} -> {g}, 기대 {want}")
    for cp in blank_codepoints():
        if cmap.get(cp) != "blank":
            problems.append(f"U+{cp:04X} 가 빈 글리프가 아님")
    if hmtx["fill_digit"][0] != UPM or hmtx["empty_digit"][0] != UPM or hmtx["blank"][0] != 0:
        problems.append(f"폭이 틀림: {hmtx}")
    glyf = font["glyf"]
    fill = glyf["fill_digit"]
    if (fill.xMin, fill.xMax) != (0, UPM):
        problems.append(f"채움 사각형 가로 범위 {fill.xMin}..{fill.xMax}")
    for g in (".notdef", "blank", "empty_digit"):
        if glyf[g].numberOfContours != 0:
            problems.append(f"{g} 가 비어 있지 않음")
    ps = font["name"].getDebugName(6)
    size = os.path.getsize(path)
    ttx = ttx_dump(path)
    print(f"{os.path.relpath(path, ROOT)}: PostScript 이름 {ps}, 글리프 {len(order)}개 {order}, "
          f"cmap {len(cmap)}개 (채움 {sum(1 for v in cmap.values() if v == 'fill_digit')}, "
          f"빈 숫자 {sum(1 for v in cmap.values() if v == 'empty_digit')}, 폭 0 {sum(1 for v in cmap.values() if v == 'blank')}), "
          f"파일 {size} 바이트, ttx 덤프 {os.path.relpath(ttx, ROOT)}")
    if size > 100 * 1024:
        problems.append(f"파일이 100KB 초과: {size}")
    if ps != os.path.basename(path)[:-4]:
        problems.append(f"PostScript 이름 {ps} 가 파일 이름과 다름")
    return problems


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    schedule = load_schedule()
    used = {(f["modulus"], f["residue"]): f["name"] for f in schedule["font"]["fonts_used"]}
    paths = {}
    for family, (modulus, residue) in FAMILIES.items():
        path = os.path.join(OUT_DIR, f"{family}.ttf")
        if "--check" not in sys.argv:
            path = build(family, modulus, residue)
        paths[family] = (path, modulus, residue)
    all_problems = []
    for family, (path, modulus, residue) in paths.items():
        if (modulus, residue) not in used:
            print(f"주의: {family} 는 schedule 에서 쓰지 않음")
        elif used[(modulus, residue)] != family:
            all_problems.append(f"schedule 폰트 이름 {used[(modulus, residue)]} 와 {family} 가 다름")
        all_problems += [f"{family}: {p}" for p in check(path, modulus, residue)]
    missing = [name for key, name in used.items() if key not in FAMILIES.values()]
    if missing:
        all_problems.append(f"schedule 이 쓰는데 폰트가 없음: {missing}")
    print("schedule.py 가 요구한 폰트:", sorted(used.values()), "-> 만든 폰트:", list(FAMILIES))
    if all_problems:
        print("검사 실패:")
        for p in all_problems:
            print("  -", p)
        return 1
    print("검사 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
