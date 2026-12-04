#!/usr/bin/env python3
"""앱스토어 커넥트 API 로 1.0 버전의 한국어 문구를 올린다(심사 제출은 하지 않는다).

환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH(.p8 파일 경로), APP_ID(숫자), COPYRIGHT(선택), DRY_RUN(1이면 읽기만),
         ATTACH_BUILD(1이면 가장 새 처리 완료 빌드를 버전에 연결), SCREENSHOT_DIR(선택, 6.9인치 PNG 폴더)
비밀 값은 출력하지 않는다. 한 단계가 실패해도 다음 단계로 간다(실패 내용은 ::error:: 로 남김).
"""
import hashlib, json, os, sys, time, urllib.request, urllib.error, glob

import jwt  # PyJWT

BASE = "https://api.appstoreconnect.apple.com"
DRY = os.environ.get("DRY_RUN") == "1"
failures = []


def token():
    key = open(os.environ["ASC_KEY_PATH"]).read()
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900,
                       "aud": "appstoreconnect-v1"}, key, algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


TOKEN = token()


def call(method, path, body=None, raw=None, headers=None, url=None):
    req = urllib.request.Request(url or (BASE + path), method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    if raw is not None:
        data = raw
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, data=data, timeout=60) as r:
            txt = r.read().decode() or "{}"
            return json.loads(txt) if txt.strip().startswith("{") else {}
    except urllib.error.HTTPError as e:
        detail = " ".join(e.read().decode().split())[:900]
        raise RuntimeError(f"{method} {path or url} -> {e.code} {detail}")


def step(name):
    def deco(fn):
        try:
            print(f"== {name}")
            fn()
        except Exception as e:  # noqa
            failures.append(name)
            print(f"::error::{name} 실패: {e}")
    return deco


app = os.environ["APP_ID"]
meta = json.load(open("store/metadata_ko.json", encoding="utf-8"))
state = {}


@step("1.0 버전 찾기")
def _():
    r = call("GET", f"/v1/apps/{app}/appStoreVersions?filter[appStoreState]=PREPARE_FOR_SUBMISSION,REJECTED,METADATA_REJECTED,DEVELOPER_REJECTED,INVALID_BINARY&limit=5")
    items = r["data"]
    if not items:
        raise RuntimeError("제출 준비 중인 버전이 없습니다")
    v = items[0]
    state["version"] = v["id"]
    print("버전", v["attributes"].get("versionString"), v["attributes"].get("appStoreState"))


@step("한국어 설명·키워드·주소 입력")
def _():
    vid = state["version"]
    locs = call("GET", f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50")["data"]
    ko = next((l for l in locs if l["attributes"]["locale"] == "ko"), None)
    attrs = {"description": meta["description"], "keywords": meta["keywords"],
             "promotionalText": meta["promotionalText"], "supportUrl": meta["supportUrl"],
             "marketingUrl": meta["marketingUrl"]}
    if DRY:
        print("(읽기 전용) 올릴 항목:", list(attrs), "기존 ko 있음" if ko else "ko 없음")
        state["loc"] = ko["id"] if ko else None
        return
    if ko:
        call("PATCH", f"/v1/appStoreVersionLocalizations/{ko['id']}",
             {"data": {"type": "appStoreVersionLocalizations", "id": ko["id"], "attributes": attrs}})
        state["loc"] = ko["id"]
    else:
        r = call("POST", "/v1/appStoreVersionLocalizations",
                 {"data": {"type": "appStoreVersionLocalizations",
                           "attributes": dict(attrs, locale="ko"),
                           "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": vid}}}}})
        state["loc"] = r["data"]["id"]
    print("입력 완료")


@step("저작권")
def _():
    c = os.environ.get("COPYRIGHT", "").strip()
    if not c:
        print("COPYRIGHT 비어 있음: 건너뜀")
        return
    if DRY:
        print("(읽기 전용) 저작권 입력 예정")
        return
    call("PATCH", f"/v1/appStoreVersions/{state['version']}",
         {"data": {"type": "appStoreVersions", "id": state["version"], "attributes": {"copyright": c}}})
    print("입력 완료")


@step("심사 메모(로그인 필요 꺼짐)")
def _():
    vid = state["version"]
    try:
        d = call("GET", f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")["data"]
    except RuntimeError:
        d = None
    attrs = {"notes": meta["reviewNotes"], "demoAccountRequired": False}
    if DRY:
        print("(읽기 전용) 심사 메모 입력 예정")
        return
    if d:
        call("PATCH", f"/v1/appStoreReviewDetails/{d['id']}",
             {"data": {"type": "appStoreReviewDetails", "id": d["id"], "attributes": attrs}})
    else:
        call("POST", "/v1/appStoreReviewDetails",
             {"data": {"type": "appStoreReviewDetails", "attributes": attrs,
                       "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": vid}}}}})
    print("입력 완료(연락처 이름·전화·이메일은 화면에서 직접 확인)")


@step("앱 정보: 이름·부제·처리방침 주소")
def _():
    infos = call("GET", f"/v1/apps/{app}/appInfos")["data"]
    attrs = {"name": meta["name"], "subtitle": meta["subtitle"], "privacyPolicyUrl": meta["privacyPolicyUrl"]}
    for info in infos:
        locs = call("GET", f"/v1/appInfos/{info['id']}/appInfoLocalizations?limit=50")["data"]
        ko = next((l for l in locs if l["attributes"]["locale"] == "ko"), None)
        if DRY:
            print("(읽기 전용) 앱 정보", info["attributes"].get("appStoreState"), "ko 있음" if ko else "ko 없음")
            continue
        if ko:
            call("PATCH", f"/v1/appInfoLocalizations/{ko['id']}",
                 {"data": {"type": "appInfoLocalizations", "id": ko["id"], "attributes": attrs}})
            print("입력 완료", info["attributes"].get("appStoreState"))
            return


@step("빌드 연결")
def _():
    if os.environ.get("ATTACH_BUILD") != "1":
        print("ATTACH_BUILD 꺼짐: 건너뜀")
        return
    r = call("GET", f"/v1/builds?filter[app]={app}&filter[processingState]=VALID&sort=-uploadedDate&limit=1")["data"]
    if not r:
        raise RuntimeError("처리 완료된 빌드가 없습니다")
    b = r[0]
    print("가장 새 빌드 번호", b["attributes"].get("version"))
    if DRY:
        return
    call("PATCH", f"/v1/appStoreVersions/{state['version']}/relationships/build",
         {"data": {"type": "builds", "id": b["id"]}})
    print("연결 완료")


def upload_screenshot(set_id, path):
    size = os.path.getsize(path)
    name = os.path.basename(path)
    r = call("POST", "/v1/appScreenshots",
             {"data": {"type": "appScreenshots", "attributes": {"fileName": name, "fileSize": size},
                       "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": set_id}}}}})
    sid = r["data"]["id"]
    blob = open(path, "rb").read()
    for op in r["data"]["attributes"]["uploadOperations"]:
        part = blob[op["offset"]: op["offset"] + op["length"]]
        hdrs = {h["name"]: h["value"] for h in op["requestHeaders"]}
        req = urllib.request.Request(op["url"], data=part, method=op["method"])
        for k, v in hdrs.items():
            req.add_header(k, v)
        urllib.request.urlopen(req, timeout=120).read()
    call("PATCH", f"/v1/appScreenshots/{sid}",
         {"data": {"type": "appScreenshots", "id": sid,
                   "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(blob).hexdigest()}}})


@step("스크린샷(6.9인치)")
def _():
    folder = os.environ.get("SCREENSHOT_DIR", "").strip()
    files = sorted(glob.glob(os.path.join(folder, "*.png"))) if folder else []
    if not files:
        print("스크린샷 폴더 없음 또는 비어 있음: 건너뜀")
        return
    if DRY:
        print("(읽기 전용) 올릴 파일", len(files), "개")
        return
    loc = state.get("loc")
    if not loc:
        raise RuntimeError("한국어 문구 입력이 먼저 되어야 합니다")
    sets = call("GET", f"/v1/appStoreVersionLocalizations/{loc}/appScreenshotSets?limit=50")["data"]
    s = next((x for x in sets if x["attributes"]["screenshotDisplayType"] == "APP_IPHONE_67"), None)
    if s:
        old = call("GET", f"/v1/appScreenshotSets/{s['id']}/appScreenshots?limit=50")["data"]
        for o in old:
            call("DELETE", f"/v1/appScreenshots/{o['id']}")
    else:
        s = call("POST", "/v1/appScreenshotSets",
                 {"data": {"type": "appScreenshotSets", "attributes": {"screenshotDisplayType": "APP_IPHONE_67"},
                           "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": loc}}}}})["data"]
    for f in files:
        upload_screenshot(s["id"], f)
        print("올림", os.path.basename(f))


def editable_app_info():
    infos = call("GET", f"/v1/apps/{app}/appInfos")["data"]
    for info in infos:
        if info["attributes"].get("appStoreState") in ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED"):
            return info
    return infos[0] if infos else None


BASICS = os.environ.get("SETUP_BASICS") == "1"


@step("카테고리(유틸리티 / 엔터테인먼트)")
def _():
    if not BASICS:
        print("SETUP_BASICS 꺼짐: 건너뜀")
        return
    info = editable_app_info()
    if DRY:
        print("(읽기 전용) 카테고리 입력 예정")
        return
    call("PATCH", f"/v1/appInfos/{info['id']}",
         {"data": {"type": "appInfos", "id": info["id"], "relationships": {
             "primaryCategory": {"data": {"type": "appCategories", "id": "UTILITIES"}},
             "secondaryCategory": {"data": {"type": "appCategories", "id": "ENTERTAINMENT"}}}}})
    print("입력 완료")


@step("연령 등급(모든 항목 없음, 광고 있음)")
def _():
    if not BASICS:
        print("SETUP_BASICS 꺼짐: 건너뜀")
        return
    info = editable_app_info()
    d = call("GET", f"/v1/appInfos/{info['id']}/ageRatingDeclaration")["data"]
    attrs = {
        "alcoholTobaccoOrDrugUseOrReferences": "NONE", "contests": "NONE", "gamblingSimulated": "NONE",
        "gunsOrOtherWeapons": "NONE", "horrorOrFearThemes": "NONE", "matureOrSuggestiveThemes": "NONE",
        "medicalOrTreatmentInformation": "NONE", "profanityOrCrudeHumor": "NONE",
        "sexualContentGraphicAndNudity": "NONE", "sexualContentOrNudity": "NONE",
        "violenceCartoonOrFantasy": "NONE", "violenceRealistic": "NONE",
        "violenceRealisticProlongedGraphicOrSadistic": "NONE",
        "gambling": False, "lootBox": False, "unrestrictedWebAccess": False, "userGeneratedContent": False,
        "messagingAndChat": False, "healthOrWellnessTopics": False, "parentalControls": False,
        "ageAssurance": False, "advertising": True, "socialMedia": False,
    }
    if DRY:
        print("(읽기 전용) 연령 등급 입력 예정", list(attrs)[:3], "...")
        return
    call("PATCH", f"/v1/ageRatingDeclarations/{d['id']}",
         {"data": {"type": "ageRatingDeclarations", "id": d["id"], "attributes": attrs}})
    print("입력 완료")


@step("가격 무료(대한민국 기준)")
def _():
    if not BASICS:
        print("SETUP_BASICS 꺼짐: 건너뜀")
        return
    pts = call("GET", f"/v1/apps/{app}/appPricePoints?filter[territory]=KOR&limit=200")["data"]
    free = next((p for p in pts if str(p["attributes"].get("customerPrice")) in ("0.0", "0", "0.00")), None)
    if not free:
        raise RuntimeError("무료 가격 지점을 찾지 못했습니다")
    if DRY:
        print("(읽기 전용) 무료 가격 지점", free["id"][:12])
        return
    call("POST", "/v1/appPriceSchedules",
         {"data": {"type": "appPriceSchedules", "relationships": {
             "app": {"data": {"type": "apps", "id": app}},
             "baseTerritory": {"data": {"type": "territories", "id": "KOR"}},
             "manualPrices": {"data": [{"type": "appPrices", "id": "${price1}"}]}}},
          "included": [{"type": "appPrices", "id": "${price1}", "attributes": {"startDate": None},
                        "relationships": {"appPricePoint": {"data": {"type": "appPricePoints", "id": free["id"]}}}}]})
    print("입력 완료")


@step("판매 국가(대한민국만)")
def _():
    if not BASICS:
        print("SETUP_BASICS 꺼짐: 건너뜀")
        return
    if DRY:
        print("(읽기 전용) 판매 국가 입력 예정")
        return
    terr = []
    url = "/v1/territories?limit=200"
    while url:
        r = call("GET", url)
        terr += [t["id"] for t in r["data"]]
        nxt = r.get("links", {}).get("next")
        url = nxt.replace(BASE, "") if nxt else None
    if "KOR" not in terr:
        raise RuntimeError("대한민국(KOR) 지역을 찾지 못했습니다")
    print("지역", len(terr), "개 중 판매는 KOR 만")
    data = [{"type": "territoryAvailabilities", "id": "${ta%d}" % i} for i in range(len(terr))]
    included = [{"type": "territoryAvailabilities", "id": "${ta%d}" % i, "attributes": {"available": t == "KOR"},
                 "relationships": {"territory": {"data": {"type": "territories", "id": t}}}}
                for i, t in enumerate(terr)]
    call("POST", "/v2/appAvailabilities",
         {"data": {"type": "appAvailabilities", "attributes": {"availableInNewTerritories": False},
                   "relationships": {"app": {"data": {"type": "apps", "id": app}},
                                     "territoryAvailabilities": {"data": data}}},
          "included": included})
    print("입력 완료")


print()
if failures:
    print("실패한 단계:", ", ".join(failures))
    sys.exit(1)
print("모두 끝났습니다. 앱스토어 커넥트 화면을 새로고침해서 확인하세요.")
