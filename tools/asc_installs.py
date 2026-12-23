#!/usr/bin/env python3
"""앱스토어 커넥트에서 이 앱의 날짜별 다운로드 수를 읽어 JSON 으로 남긴다(읽기 + 분석 보고서 요청 생성만).

두 가지 길을 쓴다.
1) 분석 보고서 API(App Downloads Standard): 앱 ID 만 있으면 된다. 처음 한 번 ONGOING 요청을 만들고,
   애플이 보고서를 만들기까지 하루 이틀 걸린다.
2) 판매·추세 보고서 API(salesReports): 환경변수 ASC_VENDOR_NUMBER 가 있을 때만. 키에 판매(Sales) 권한이 필요하다.

환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH, APP_ID, [ASC_VENDOR_NUMBER], OUT_DIR
결과: OUT_DIR/installs.json (숫자, 암호화해서만 내보낸다), OUT_DIR/status.txt (숫자 없는 상태 한 줄씩)
"""
import csv, datetime as dt, gzip, io, json, os, time, urllib.error, urllib.request
import jwt

BASE = "https://api.appstoreconnect.apple.com"
APP = os.environ["APP_ID"]
OUT = os.environ.get("OUT_DIR", "out")
LAUNCH = dt.date(2026, 12, 4)
os.makedirs(OUT, exist_ok=True)
status = []


def token():
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                      open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(path_or_url, method="GET", body=None, raw=False):
    url = path_or_url if path_or_url.startswith("http") else BASE + path_or_url
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None)
    if url.startswith(BASE):
        req.add_header("Authorization", "Bearer " + token())
    if body:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    return data if raw else json.loads(data.decode() or "{}")


def read_table(blob):
    try:
        blob = gzip.decompress(blob)
    except OSError:
        pass
    text = blob.decode("utf-8-sig", "replace")
    delim = "\t" if text.split("\n", 1)[0].count("\t") else ","
    return list(csv.DictReader(io.StringIO(text), delimiter=delim))


def ensure(reqs, access):
    have = [r for r in reqs if r["attributes"].get("accessType") == access and not r["attributes"].get("stoppedDueToInactivity")]
    if have:
        return have[0]["id"]
    r = call("/v1/analyticsReportRequests", "POST", {"data": {"type": "analyticsReportRequests",
             "attributes": {"accessType": access},
             "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})
    status.append(f"분석 보고서 요청 {access} 를 새로 만듦(첫 보고서까지 하루 이틀 걸림)")
    return r["data"]["id"]


def read_request(rid, days):
    reports = call(f"/v1/analyticsReportRequests/{rid}/reports?filter[category]=COMMERCE&limit=200")["data"]
    rep = [r for r in reports if r["attributes"].get("name") == "App Downloads Standard"]
    if not rep:
        status.append(f"  상업 보고서 {len(reports)}종 중 App Downloads Standard 없음")
        return 0
    got, seen = {}, 0
    url = f"/v1/analyticsReports/{rep[0]['id']}/instances?filter[granularity]=DAILY&limit=200"
    while url:
        page = call(url)
        for inst in page["data"]:
            seen += 1
            for s in call(f"/v1/analyticsReportInstances/{inst['id']}/segments")["data"]:
                for row in read_table(call(s["attributes"]["url"], raw=True)):
                    d = (row.get("Date") or "")[:10]
                    if not d:
                        continue
                    kind = (row.get("Download Type") or "").lower()
                    n = int(float(row.get("Counts") or 0))
                    slot = got.setdefault(d, {"first": 0, "re": 0})
                    if kind.startswith("first"):
                        slot["first"] += n
                    elif kind.startswith("redownload"):
                        slot["re"] += n
        url = page.get("links", {}).get("next")
    status.append(f"  App Downloads Standard 있음, 애플이 만든 일별 묶음 {seen}개")
    for d, v in got.items():  # 두 요청에 같은 날짜가 있으면 큰 쪽(늦게 확정된 쪽)
        cur = days.get(d)
        if not cur or v["first"] + v["re"] > cur["first"] + cur["re"]:
            days[d] = v
    return len(got)


def analytics():
    """날짜별 {first, re}. 매일 쌓이는 요청(ONGOING) + 출시 이후 과거분(ONE_TIME_SNAPSHOT)."""
    reqs = call(f"/v1/apps/{APP}/analyticsReportRequests")["data"]
    days = {}
    for access in ("ONE_TIME_SNAPSHOT", "ONGOING"):
        n = read_request(ensure(reqs, access), days)
        status.append(f"분석 {access}: 날짜 {n}일치")
    return days


def sales():
    vendor = os.environ.get("ASC_VENDOR_NUMBER")
    if not vendor:
        status.append("판매 보고서: 판매자 번호(ASC_VENDOR_NUMBER) 없음, 건너뜀")
        return {}
    days, d, today = {}, LAUNCH, dt.date.today()
    while d < today:
        q = (f"/v1/salesReports?filter[frequency]=DAILY&filter[reportType]=SALES&filter[reportSubType]=SUMMARY"
             f"&filter[vendorNumber]={vendor}&filter[reportDate]={d.isoformat()}&filter[version]=1_1")
        try:
            rows = read_table(call(q, raw=True))
        except urllib.error.HTTPError as e:
            if e.code == 404:  # 그날 판매 없음 또는 아직 안 나옴
                rows = []
            else:
                raise
        slot = days.setdefault(d.isoformat(), {"first": 0, "re": 0})
        for row in rows:
            if row.get("Apple Identifier") != APP:
                continue
            t, n = row.get("Product Type Identifier", ""), int(float(row.get("Units") or 0))
            if t.startswith("1"):
                slot["first"] += n
            elif t.startswith("3"):
                slot["re"] += n
        d += dt.timedelta(days=1)
    status.append(f"판매 보고서: 날짜 {len(days)}일치 읽음")
    return days


result = {"checked": dt.datetime.utcnow().isoformat(timespec="minutes") + "Z", "sources": {}}
for name, fn in (("analytics", analytics), ("sales", sales)):
    try:
        result["sources"][name] = fn()
    except urllib.error.HTTPError as e:
        msg = " ".join(e.read().decode(errors="replace").split())[:200]
        status.append(f"{name}: HTTP {e.code} {msg}")
    except Exception as e:  # noqa: BLE001
        status.append(f"{name}: 오류 {type(e).__name__} {str(e)[:150]}")

json.dump(result, open(os.path.join(OUT, "installs.json"), "w"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "status.txt"), "w").write(result["checked"] + "\n" + "\n".join(status) + "\n")
print("\n".join(status))
