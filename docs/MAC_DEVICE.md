> 12/2부터 유료 개발자 팀으로 서명하고 출시판을 올리는 순서는 `docs/MAC_RELEASE.md` 를 본다. 아래는 무료 계정 시절 절차다.

# 맥북에서 아이폰에 직접 설치해 보기 (무료 애플 계정)

준비물: 맥북(Xcode 설치됨), 아이폰(iOS 17 이상, 다이내믹 아일랜드 있는 기종), 충전 케이블, 애플 계정(무료).
주의: 서명 팀은 반드시 **본인 이름의 "(Personal Team)"**. 회사(Hotel Lotte) 팀을 고르지 않는다.

## 1. 코드 받기와 프로젝트 만들기
터미널(응용 프로그램 > 유틸리티 > 터미널)에서 한 줄씩.

```
git clone https://github.com/mrbyun-bot/island-runner-spike.git
cd island-runner-spike
brew install xcodegen      # brew 가 없다고 나오면 https://brew.sh 안내대로 먼저 설치
xcodegen generate
open IslandRunnerSpike.xcodeproj
```

`xcodegen generate` 끝에 "Created project at ..." 가 나오면 된다. 프로젝트 파일 이름이 다르면 `ls *.xcodeproj` 로 확인(이름은 IslandRunnerSpike.xcodeproj 일 것).

## 2. 서명 설정 (한 번만, 2026-11-29부터 파일로)
예전에는 Xcode 화면에서 Team 을 골랐지만, `xcodegen generate` 를 다시 할 때마다 그 설정이 지워졌다. 이제는 파일 하나에 적어 둔다.
1. 메뉴 Xcode > Settings > Accounts > 왼쪽 아래 `+` > Apple ID 로그인(이미 했으면 넘어감).
2. 팀 ID 찾기: 열린 프로젝트에서 TARGETS 의 `SpikeApp` > Signing & Capabilities > Team 을 **(Personal Team)** 으로 고른 뒤, 같은 타깃의 Build Settings 탭 검색창에 `DEVELOPMENT_TEAM` 을 쳐서 나온 10자리 값을 복사.
3. 터미널에서:
   ```
   cp Config/Local.xcconfig.example Config/Local.xcconfig
   open -e Config/Local.xcconfig
   ```
   `<본인 팀 ID>` 를 2번 값으로 바꾸고 저장. 이 파일은 git 에 올라가지 않는다.
4. 이후에는 매번 `./tools/mac/update.sh` 한 줄(받기 → 프로젝트 만들기 → Xcode 열기). 서명은 그대로 남는다.
5. 빨간 오류가 나오면 오류 문구를 캡처해서 알려 준다(번들 ID 가 이미 쓰인다는 오류면 이름을 바꿔 준다).

## 3. 아이폰 준비
1. 케이블로 맥북에 연결, 아이폰에서 "이 컴퓨터를 신뢰" 허용.
2. 아이폰 설정 > 개인정보 보호 및 보안 > 맨 아래 **개발자 모드** 켜기 > 재시동 > 다시 켜기 허용.
3. 설정 > (앱 목록에서 스파이크 앱이 설치된 뒤) Live Activity 허용.

## 4. 실행
1. Xcode 위쪽 가운데에서 실행 대상(Scheme)을 `SpikeApp`, 기기를 연결한 아이폰으로 고른다.
2. ▶ 실행. 처음 한 번은 아이폰 설정 > 일반 > VPN 및 기기 관리 > 개발자 앱 > **신뢰**.
3. 앱 러너 탭에서 **시작**. 아이폰 홈 화면으로 나가서 아일랜드 왼쪽(캐릭터)과 오른쪽(값, 예: 42%)을 본다. 캐릭터 탭에서 말·치타·돼지·사슴을 바꿔 보고, 몸 색 점을 눌러 색을 바꿔 본다(사람은 "준비 중").

## 5. 봐 줄 것 (사장님 눈으로)
- 아일랜드 왼쪽에서 캐릭터가 계속 달리는가, CPU 값이 바뀌면 속도가 바뀌는가(앱이 앞에 있을 때만 잼).
- 홈 화면에서 5분 두었을 때 계속 움직이는가. 화면을 잠갔다가 켰을 때는?
- 아일랜드를 길게 눌러 펼친 화면, 잠금 화면에서의 모습.
- 폭이 늘어나거나 글자가 깨지는 곳, 앱이 뜨거워지는지.
- 가능하면 화면 녹화(제어 센터)로 20초 찍어서 보내 주기.

설치한 앱은 7일 뒤 꺼진다(무료 계정). 그때 ▶ 를 다시 누르면 된다.
