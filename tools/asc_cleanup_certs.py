#!/usr/bin/env python3
"""CI 가 만들어 둔 오래된 개발 인증서를 지운다(애플 계정은 개발 인증서 개수 상한이 있다).

CI 는 빌드할 때마다 새 러너에서 서명 인증서를 새로 만들기 때문에 쌓여서 "maximum number of certificates" 오류가 난다.
이름에 "Created via API" 가 들어간 개발 인증서(DEVELOPMENT / IOS_DEVELOPMENT)만 지운다. 사람이 만든 인증서와
배포(DISTRIBUTION) 인증서는 건드리지 않는다. 지우는 개수와 이름만 출력하고 키는 출력하지 않는다.
환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH
"""
import json, os, time, urllib.request, urllib.error
import jwt

BASE = "https://api.appstoreconnect.apple.com"
now = int(time.time())
TOKEN = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                   open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256",
                   headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(method, path):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode()
            return json.loads(txt) if txt.strip() else {}
    except urllib.error.HTTPError as e:
        print(f"::error::인증서 정리 실패 {method} {path} -> {e.code} {' '.join(e.read().decode().split())[:400]}"
              " (키 권한이 관리자가 아니면 403. 개발자 사이트에서 직접 지우세요)", flush=True)
        raise SystemExit(1)


items = call("GET", "/v1/certificates?limit=200")["data"]
print("인증서", len(items), "개")
deleted = 0
for c in items:
    a = c["attributes"]
    kind = a.get("certificateType", "")
    name = a.get("name", "") + " " + a.get("displayName", "")
    print(" -", kind, "|", a.get("displayName") or a.get("name"), "|", a.get("expirationDate", "")[:10])
    if kind in ("DEVELOPMENT", "IOS_DEVELOPMENT") and "Created via API" in name:
        call("DELETE", f"/v1/certificates/{c['id']}")
        deleted += 1
print("지운 개발 인증서", deleted, "개")
