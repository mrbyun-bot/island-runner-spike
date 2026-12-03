# TestFlight 자동 업로드 설정 (한 번만)

GitHub 의 클라우드 맥이 빌드해서 TestFlight 에 올립니다. 저장소가 공개라 맥 실행 시간은 무료입니다.
비밀 값(키·팀 ID)은 채팅이나 문서에 적지 말고 GitHub Secrets 에만 넣습니다.

## 1. App Store Connect API 키 만들기
1. https://appstoreconnect.apple.com → **사용자 및 액세스** → 위쪽 **통합** 탭 → **App Store Connect API**.
2. 처음이면 "액세스 요청"을 누릅니다(계정 소유자만 가능).
3. **키 생성(+)**: 이름 `github-testflight`, 액세스 **앱 관리자(App Manager)**. 만든 뒤 줄 오른쪽 **다운로드**로 `AuthKey_XXXXXXXXXX.p8` 을 받습니다. **한 번만 받을 수 있으니 안전한 곳에 보관**하세요.
4. 같은 화면 위쪽에 **Issuer ID**(긴 글자열)가, 키 줄에 **키 ID**(10자리)가 있습니다.

## 2. GitHub Secrets 넣기
https://github.com/mrbyun-bot/island-runner-spike/settings/secrets/actions → **New repository secret** 4개:

| 이름 | 값 |
|---|---|
| `ASC_KEY_ID` | 키 ID 10자리 |
| `ASC_ISSUER_ID` | Issuer ID |
| `ASC_KEY_P8` | `.p8` 파일을 텍스트 편집기로 열어 **내용 전체**(`-----BEGIN PRIVATE KEY-----` 줄부터 `-----END PRIVATE KEY-----` 줄까지) |
| `TEAM_ID` | 유료 개발자 팀 ID(developer.apple.com/account > Membership details) |

실제 광고 ID 로 올릴 때만 `ADMOB_APP_ID`, `ADMOB_BANNER_ID` 도 넣습니다.

## 3. 올리기
https://github.com/mrbyun-bot/island-runner-spike/actions/workflows/testflight.yml → **Run workflow**.
- `real_ads` 끄기(기본): 구글 시험 광고로 올립니다(TestFlight 시험용).
- 끝나면 10~30분 뒤 TestFlight 에 새 빌드가 보입니다. 아이폰 TestFlight 앱에서 **업데이트**.
- 빌드 번호는 `100 + 실행 번호` 로 자동으로 커집니다.
- 실패하면 실행 화면 아래 Artifacts 의 `testflight-logs` 를 받아 알려 주세요(비밀 값은 들어 있지 않습니다).

## 문제가 생기면
- 키를 잃어버렸거나 노출됐다고 생각하면 App Store Connect 에서 그 키를 **폐기**하고 새로 만듭니다.
- 키를 만든 뒤 쓰지 않을 때도 폐기하면 안전합니다.
