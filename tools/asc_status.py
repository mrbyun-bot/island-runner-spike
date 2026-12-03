#!/usr/bin/env python3
"""앱스토어 커넥트의 이 앱 버전·심사 상태를 읽어 ::notice:: 로 남긴다(읽기 전용). 환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH, APP_ID"""
import json, os, time, urllib.request, urllib.error
import jwt

BASE = "https://api.appstoreconnect.apple.com"
now = int(time.time())
TOKEN = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                   open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256",
                   headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def get(path):
    req = urllib.request.Request(BASE + path)
    req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        print(f"::error::{path} -> {e.code} {' '.join(e.read().decode().split())[:300]}")
        return {"data": []}


app = os.environ["APP_ID"]
for v in get(f"/v1/apps/{app}/appStoreVersions?limit=10")["data"]:
    a = v["attributes"]
    print(f"::notice::버전 {a.get('versionString')} 상태 {a.get('appStoreState')} / 심사 상태 {a.get('appVersionState')} / 만든 날 {str(a.get('createdDate'))[:16]}")
for s in get(f"/v1/apps/{app}/reviewSubmissions?limit=10")["data"]:
    a = s["attributes"]
    print(f"::notice::심사 제출 상태 {a.get('state')} / 제출 시각 {str(a.get('submittedDate'))[:16]}")
for b in get(f"/v1/builds?filter[app]={app}&sort=-uploadedDate&limit=3")["data"]:
    a = b["attributes"]
    print(f"::notice::빌드 {a.get('version')} 처리 {a.get('processingState')} 업로드 {str(a.get('uploadedDate'))[:16]}")
