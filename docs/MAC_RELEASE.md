# 맥북에서 1.0 출시판 올리기 (TestFlight 까지)

준비: 유료 애플 개발자 프로그램(개인) 승인, 맥북 Xcode 27.2, 아이폰 케이블.
팀 ID·AdMob ID 는 `Config/Local.xcconfig` 에만 적는다. 대화·문서·캡처에 남기지 않는다.

## 1. 코드 받기

```
cd ~/island-runner-spike
./tools/mac/update.sh
```

- 번들 ID 가 `com.mrbyun.islandrunner` 로 바뀌어 아이폰에는 새 앱으로 따로 깔린다. 예전 "러너 스파이크" 앱은 지워도 된다.
- 처음 열 때 Xcode 가 구글 광고 패키지(GoogleMobileAds 13.12.0, UMP 3.1.0)를 내려받는다. 왼쪽 아래 "Resolving Package Graph" 가 끝날 때까지 몇 분 기다린다. 실패하면 메뉴 File > Packages > Reset Package Caches.

## 2. 서명 팀 바꾸기 (한 번)

1. https://developer.apple.com/account 에 로그인 > Membership details > **Team ID**(영문·숫자 10자리) 복사.
2. 터미널에서 `open -e Config/Local.xcconfig` (파일이 없으면 먼저 `cp Config/Local.xcconfig.example Config/Local.xcconfig`).
3. `DEVELOPMENT_TEAM = ` 뒤를 새 Team ID 로 바꾸고 저장. 롯데면세점 팀 ID 가 아닌지 한 번 더 본다.
4. Xcode 메뉴 Xcode > Settings > Accounts 에 같은 애플 계정이 있고, 팀 목록에 본인 이름(Individual)이 보이면 된다.

## 3. AdMob ID 넣기

1. https://admob.google.com > 앱 > 앱 추가 > iOS, "앱스토어에 등록돼 있나요?" 는 **아니요**, 앱 이름 `아일랜드 러너`.
2. 만든 앱의 **앱 ID**(`ca-app-pub-…~…`) 복사.
3. 그 앱 > 광고 단위 > 광고 단위 추가 > **배너** > 이름 `하단 배너` > 만들기 > **광고 단위 ID**(`ca-app-pub-…/…`) 복사.
4. `Config/Local.xcconfig` 의 두 줄 맨 앞 `//` 를 지우고 `< >` 자리에 붙여 넣어 저장:
   `ADMOB_APP_ID = ca-app-pub-…~…`
   `ADMOB_BANNER_ID = ca-app-pub-…/…`
5. AdMob 설정 세 가지
   - 앱 > 차단 관리 > 광고 콘텐츠 등급 상한 **G**, 민감한 카테고리(도박·데이트·주류 등) 차단.
   - 개인정보 보호 및 메시지 > 유럽 규정(GDPR) 메시지 만들기 > 게시. (없으면 유럽 사용자에게 광고가 안 나간다.)
   - 설정 > 테스트 기기 > 내 아이폰 추가. 출시 빌드 광고를 본인 폰에서 누르지 않는다(계정 정지 사유).

개발 빌드(▶ 실행)는 늘 구글 **테스트 광고**가 나온다. Archive 때 테스트 ID 가 남아 있으면 "AdMob 테스트 ID 가 남아 있습니다" 오류로 멈춘다.

## 4. 아이폰에서 먼저 확인

1. 아이폰을 연결, Xcode 위쪽에서 `SpikeApp` 과 내 아이폰을 고르고 ▶.
2. 볼 것: 홈 화면 이름 "아일랜드 러너"와 검정 아이콘, 화면 맨 아래 "Test Ad" 배너, 탭 막대와 배너 사이 빈 띠, 색 탭에서 9색, 아일랜드 시작.
3. 설정 탭 > 개인정보 처리방침·문의를 눌러 사파리로 열리는지.

## 5. App Store Connect 에 앱 만들기 (한 번)

1. https://appstoreconnect.apple.com > 앱 > 왼쪽 위 **+** > 신규 앱.
2. 플랫폼 iOS, 이름 `아일랜드 러너`, 기본 언어 한국어, 번들 ID `com.mrbyun.islandrunner`(4번에서 ▶ 한 번 하면 목록에 생긴다), SKU `island-runner`, 사용자 액세스 전체 > 생성.
3. 앱 정보 > 개인정보 처리방침 URL: `https://mrbyun-bot.github.io/island-runner-spike/privacy.html`

## 6. Archive → 업로드

1. Xcode 위쪽 기기 칸에서 **Any iOS Device (arm64)** 를 고른다.
2. 메뉴 Product > **Archive**. 몇 분 뒤 Organizer 창이 열린다.
3. (한 번) 아카이브를 오른쪽 클릭 > Generate Privacy Report > PDF 를 팀에 보낸다(라벨 대조용).
4. **Distribute App** > **App Store Connect** > Distribute(또는 Upload) > 자동 서명 그대로 다음 > **Upload**.
5. "Upload Symbols Failed" 경고는 구글 SDK 때문에 나는 것이라 무시해도 된다(구글 문서).

## 7. TestFlight

1. App Store Connect > 아일랜드 러너 > **TestFlight** 탭. 빌드 1.0 (1) 이 "처리 중" → 10~30분 뒤 사용 가능.
2. 내부 테스트 > **+** 로 그룹 만들기 > 내 계정 추가 > 빌드 1.0 (1) 추가.
3. 아이폰에 **TestFlight** 앱(앱스토어에서 설치) > 아일랜드 러너 > 설치.

## 다시 올릴 때

같은 1.0 을 고쳐 다시 올리면 빌드 번호를 올려야 한다. `Config/Local.xcconfig` 의 `// CURRENT_PROJECT_VERSION = 2` 에서 `//` 를 지우고 2, 3, 4 … 로 올린 뒤 6절부터.

## 막힐 때

| 보이는 글 | 할 일 |
|---|---|
| No account for team / Signing requires a development team | 2절 Team ID 다시 확인, `./tools/mac/update.sh` 다시 |
| … bundle identifier is not available | 다른 사람이 쓰는 ID. `Local.xcconfig` 맨 아래 `// APP_BUNDLE_ID` 줄을 열어 예: `com.mrbyun.islandrunner2` 로. 팀에 알린다 |
| ADMOB_APP_ID 가 비었거나 형식… / AdMob 테스트 ID 가 남아 있습니다 | 3절 4번 |
| Missing package product 'GoogleMobileAds' | File > Packages > Reset Package Caches 후 다시 빌드 |

오류 문구는 캡처해서 보내 준다(팀 ID·AdMob ID 가 보이면 가리고).
