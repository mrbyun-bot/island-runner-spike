#!/bin/bash
# 맥북에서 최신 코드를 받아 Xcode 프로젝트를 다시 만들고 연다.
#   ./tools/mac/update.sh
# 순서: git pull → xcodegen generate → open IslandRunnerSpike.xcodeproj
# 서명(팀 ID)은 Config/Local.xcconfig 에 있어 프로젝트를 다시 만들어도 날아가지 않는다.
set -euo pipefail

cd "$(dirname "$0")/../.."

echo "== 1/3 최신 코드 받기 (git pull)"
if ! git pull; then
  echo
  echo "git pull 이 실패했습니다. 위 오류 문구를 캡처해 보내 주세요."
  echo "(내 컴퓨터에서 고친 파일이 있다는 오류면: git stash 로 잠시 치운 뒤 다시 실행)"
  exit 1
fi

echo "== 2/3 Xcode 프로젝트 만들기 (xcodegen generate)"
if ! command -v xcodegen >/dev/null 2>&1; then
  echo
  echo "xcodegen 이 없습니다. 터미널에 아래 한 줄을 붙여 넣어 설치한 뒤 이 스크립트를 다시 실행하세요."
  echo "  brew install xcodegen"
  echo "(brew 도 없다고 나오면 https://brew.sh 첫 화면의 설치 명령을 먼저 실행)"
  exit 1
fi
if [ ! -f Config/Local.xcconfig ]; then
  echo
  echo "주의: Config/Local.xcconfig 가 없습니다. 이대로는 아이폰에 설치할 서명이 없습니다."
  echo "  cp Config/Local.xcconfig.example Config/Local.xcconfig"
  echo "  그다음 Config/Local.xcconfig 를 열어 <본인 팀 ID> 를 바꾸세요(README '처음 한 번')."
  echo
fi
xcodegen generate

echo "== 3/3 Xcode 열기"
open IslandRunnerSpike.xcodeproj
echo "끝. Xcode 위쪽에서 SpikeApp 과 아이폰을 고른 뒤 ▶ 를 누르세요."
