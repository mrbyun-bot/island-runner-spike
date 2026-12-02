#!/usr/bin/env bash
# 시뮬레이터 촬영 순서 (맥 러너에서 실행). 한 실행에 케이스를 몰아서 찍는다.
#
# 사용: tools/ci/run_cases.sh <UDID> <OUT_DIR> <STAGE> <INCLUDE_MAX> <SCREENSHOTS>
#   STAGE: probe | all | p0 | p1 | p2 | p3   (G1·G2 는 항상 먼저 찍는다)
#     probe = 2회차 원인 가르기 묶음(정지 대조 → probe0~3 → p0/p0w → sprite/spritew), 케이스마다 8~10초.
#             G1·G2 도 짧게(5초, 8초) 찍고 J5·J6·J7·P3 쉼은 찍지 않는다(마스크가 안 보이면 판정할 게 없음).
#   INCLUDE_MAX: 12/1 5단계에서 12fps 최고 단계를 뺐다. true 여도 찍지 않고 errors.log 에 한 줄 남긴다.
#   단계 번호(-speedTier, islandrunner://tier/N): 0 쉼, 1 걷기, 2 느림, 3 보통, 4 빠름 (12/1 전에는 1 보통, 2 빠름)
#   SCREENSHOTS: true 면 녹화와 같이 0.3~0.7초 무작위 간격 연속 스크린샷
#
# 순서: G1 대조 → G2 교정 → P0(짝홀 폰트, 3나머지 폰트) → P1 → P2(5단계, J6 단계 바꾸기, J5 뒤 60초) → P3(선 사람, J8 정지)
# 남기는 것 (OUT_DIR 아래)
#   video/<케이스>.mp4         simctl recordVideo (kill -INT 로 끝냄)
#   shots/<케이스>/NNNN.png    연속 스크린샷, shots.csv 에 찍기 전·후 호스트 시각
#   timeline.csv               호스트 시각,사건,케이스  (녹화 시작·끝, 앱 실행, 단계 바꾸기 호출)
#   cases.csv                  케이스,판정용 단계,그림,녹화 초,메모
# 이 스크립트는 중간에 실패해도 다음 케이스로 넘어간다(set -e 를 쓰지 않음).

set -uo pipefail
# 작업 제어를 켠다. 끄면 비대화형 bash 가 백그라운드 명령의 SIGINT 를 무시하게 만들어
# recordVideo 를 kill -INT 로 끝낼 수 없다(리눅스에서 가짜 xcrun 으로 시험해 확인).
set -m

UDID="$1"; OUT="$2"; STAGE="${3:-all}"; INCLUDE_MAX="${4:-false}"; SHOTS="${5:-true}"
BUNDLE="com.mrbyun.islandrunner"  # project.yml APP_BUNDLE_ID (12/2 정식 ID)
SETTINGS="com.apple.Preferences"
mkdir -p "$OUT/video" "$OUT/shots"
echo "host_time,event,case" > "$OUT/timeline.csv"
echo "case,tier,art,seconds,note" > "$OUT/cases.csv"
echo "case,index,host_before,host_after,file" > "$OUT/shots.csv"

now() { python3 -c 'import time; print(f"{time.time():.3f}")'; }

# 촬영 내내 우리 로그를 실시간으로 받는다(확장 프로세스는 짧게 떴다 사라져 log show 로는 놓칠 수 있다).
# WidgetLog 는 Logger.notice 와 앞머리 IRSPIKE 의 NSLog 를 같이 남긴다.
xcrun simctl spawn "$UDID" log stream --level debug --style compact \
  --predicate 'subsystem == "com.islandrunner.spike" OR eventMessage BEGINSWITH "IRSPIKE"' \
  > "$OUT/oslog-stream.txt" 2>&1 &
STREAM_PID=$!
stop_stream() { kill -INT "$STREAM_PID" 2>/dev/null; sleep 1; kill -TERM "$STREAM_PID" 2>/dev/null; true; }
trap stop_stream EXIT
mark() { echo "$(now),$1,${2:-}" >> "$OUT/timeline.csv"; }
want() { [ "$STAGE" = "all" ] || [ "$STAGE" = "$1" ]; }

launch_app() {
  # 이미 떠 있으면 끄고 다시 띄운다. 앱은 켜지자마자 실행 인자대로 시작·갱신한다.
  mark "launch_app" "$*"
  xcrun simctl launch --terminate-running-process "$UDID" "$BUNDLE" "$@" >> "$OUT/launch.log" 2>&1 \
    || echo "앱 실행 실패: $*" | tee -a "$OUT/errors.log"
}

to_background() {
  # 설정 앱을 앞으로 띄워 우리 앱을 뒤로 보낸다 → 아일랜드 축소 칸이 보인다.
  mark "to_background" "$1"
  xcrun simctl launch "$UDID" "$SETTINGS" >> "$OUT/launch.log" 2>&1 \
    || echo "설정 앱 실행 실패" | tee -a "$OUT/errors.log"
}

screenshot_loop() {
  local name="$1" secs="$2" i=0
  mkdir -p "$OUT/shots/$name"
  local deadline
  deadline=$(python3 -c "import time; print(time.time() + $secs)")
  while python3 -c "import sys, time; sys.exit(0 if time.time() < $deadline else 1)"; do
    i=$((i + 1))
    local f="$OUT/shots/$name/$(printf '%04d' "$i").png"
    local t0 t1
    t0=$(now)
    xcrun simctl io "$UDID" screenshot --type=png "$f" > /dev/null 2>&1
    t1=$(now)
    echo "$name,$i,$t0,$t1,shots/$name/$(basename "$f")" >> "$OUT/shots.csv"
    sleep "$(python3 -c 'import random; print(f"{random.uniform(0.3, 0.7):.3f}")')"
  done
}

record() {
  # record <케이스> <초> <단계> <그림> [메모]
  local name="$1" secs="$2"
  echo "$name,$3,$4,$secs,${5:-}" >> "$OUT/cases.csv"
  local file="$OUT/video/$name.mp4" errlog="$OUT/video/$name.log"
  xcrun simctl io "$UDID" recordVideo --codec=h264 --force "$file" 2> "$errlog" &
  local pid=$!
  # "Recording started" 가 찍힐 때까지 최대 10초 기다린다(녹화가 실제로 시작된 시각을 남기려고).
  for _ in $(seq 1 50); do
    grep -q "Recording started" "$errlog" 2>/dev/null && break
    sleep 0.2
  done
  mark "record_start" "$name"
  local shots_pid=""
  if [ "$SHOTS" = "true" ]; then
    screenshot_loop "$name" "$secs" &
    shots_pid=$!
  fi
  sleep "$secs"
  mark "record_stop_call" "$name"
  kill -INT "$pid" 2>/dev/null
  # 10초 안에 안 끝나면 TERM (영상 끝부분이 깨질 수 있어 errors.log 에 남김)
  for _ in $(seq 1 50); do kill -0 "$pid" 2>/dev/null || break; sleep 0.2; done
  if kill -0 "$pid" 2>/dev/null; then
    echo "녹화가 INT 로 안 끝나 TERM 보냄: $name" | tee -a "$OUT/errors.log"
    kill -TERM "$pid" 2>/dev/null
  fi
  wait "$pid" 2>/dev/null
  mark "record_stopped" "$name"
  if [ -n "$shots_pid" ]; then wait "$shots_pid"; fi
  [ -s "$file" ] || echo "녹화 파일 비어 있음: $name" | tee -a "$OUT/errors.log"
}

still_shot() {
  mark "screenshot" "$1"
  xcrun simctl io "$UDID" screenshot --type=png "$OUT/$1.png" > /dev/null 2>&1 \
    || echo "스크린샷 실패: $1" | tee -a "$OUT/errors.log"
}

settle() { sleep "${1:-2}"; }

# ---- G1 대조: 우리 앱을 띄우지 않은 화면(설정 앱) ----
xcrun simctl terminate "$UDID" "$BUNDLE" > /dev/null 2>&1
to_background "g1"
settle 3
if [ "$STAGE" = "probe" ]; then G1_SECS=5; G2_SECS=8; else G1_SECS=10; G2_SECS=10; fi
record g1_control "$G1_SECS" - - "앱 없음, 같은 영역 변화 0 이어야 함"

# ---- G2 교정: 앱 안 8Hz 두 색 교대 ----
launch_app -calibrate 8
settle 3
record g2_calibrate_8hz "$G2_SECS" - - "화면 전체 8Hz 교대, 측정 8±0.8"
xcrun simctl terminate "$UDID" "$BUNDLE" > /dev/null 2>&1

# ---- probe: 2회차 원인 가르기 (Shared/SpriteView.swift 머리말의 모드 표) ----
# 케이스마다: 앱 실행(-reset 으로 새 활동) → 앱 화면 캡처(<케이스>_app.png, 같은 뷰가 앱 안에서 그려지는지)
#            → 설정 앱으로 보내 아일랜드 축소 칸 캡처(<케이스>_compact.png) → 녹화
# cases.csv 의 tier 칸에는 판정 단계 대신 방식 이름을 적는다(sprite 계열만 단계 숫자).
probe_case() {
  # probe_case <케이스> <방식> <그림> <단계> <초> <cases.csv tier 칸> <메모>
  local name="$1" mode="$2" art="$3" tier="$4" secs="$5" col="$6" note="$7"
  launch_app -autostart -reset -mode "$mode" -art "$art" -speedTier "$tier"
  settle 3
  still_shot "${name}_app"
  to_background "$name"
  settle 2
  still_shot "${name}_compact"
  record "$name" "$secs" "$col" "$art" "$note"
}

if [ "$STAGE" = "probe" ]; then
  probe_case q_still     still   stick   3 6  still   "대조군: 1회차에 보인 정지 그림, 보여야 함"
  probe_case q_probe0    probe0  shape   3 8  probe0  "주황 사각형: 칸이 그려지는지, 보이는 높이"
  probe_case q_probe1    probe1  shape   3 8  probe1  "주황 + 흰 글자 가1: 일반 글자"
  probe_case q_probe2    probe2  shape   3 10 probe2  "주황 + 시스템 폰트 타이머: 1초마다 숫자가 바뀌어야 함"
  probe_case q_probe3    probe3  shape   3 10 probe3  "회색 + 마스크 폰트 타이머 작게 통째로: 흰 네모 줄, 폰트·정렬 확인"
  probe_case q_p0        p0      shape   3 10 p0      "1회차 배치(fixedSize): 1회차는 빈칸"
  probe_case q_p0w       p0w     shape   3 10 p0w     "애플 문서 배치(넓은 틀): 흰 칸 1초 켜짐 1초 꺼짐"
  probe_case q_p0w3      p0w3    shape   3 12 p0w3    "3나머지 폰트(합자): 흰 칸 1초 켜짐 2초 꺼짐. 늘 비면 합자 안 먹음"
  probe_case q_sprite    sprite  shape   3 10 3       "1회차 배치 도형 보통"
  probe_case q_spritew   spritew shape   3 10 3       "넓은 틀 배치 도형 보통, 한 바퀴 1.0초"
  probe_case q_spritew_s spritew shape   2 12 2       "넓은 틀 배치 도형 느림, 한 바퀴 1.5초(3나머지 폰트)"
  probe_case q_spritew_h spritew stick   4 10 4       "넓은 틀 배치 선 사람 빠름(보여 줄 영상)"
fi

# ---- P0: 타이머 글자 1개 + 마스크 폰트 (흰 칸이 1초마다 켜졌다 꺼짐) ----
if want p0; then
  launch_app -autostart -reset -mode p0 -speedTier 3
  settle 3
  to_background "p0"
  settle 2
  still_shot p0_compact
  record p0_timer_font 10 p0 - "J4 폭, 폰트 로드"

  # 3나머지 폰트(느림 단계용, 초 두 자리 합자). 1초 켜짐 2초 꺼짐이어야 한다.
  launch_app -autostart -reset -mode p0w3 -speedTier 2
  settle 3
  to_background "p0w3"
  settle 2
  still_shot p0w3_compact
  record p0w3_timer_font3 12 p0w3 - "3나머지 폰트 합자: 1초 켜짐 2초 꺼짐"
fi

# ---- P1: 1색 도형 4장, 보통 단계 ----
if want p1; then
  launch_app -autostart -reset -art shape -speedTier 3
  settle 3
  to_background "p1"
  settle 2
  record p1_shape_normal 20 3 shape "포즈 4종 순서, 변화율 3/초 이상"
fi

# ---- P2: 쉼·걷기·느림·보통·빠름, 단계 바꾸기(J6), 뒤에서 60초(J5) ----
if want p2; then
  launch_app -autostart -reset -art shape -speedTier 0
  settle 3
  to_background "p2_rest"
  settle 2
  record p2_shape_rest 20 0 shape "한 바퀴 2.0초"

  launch_app -autostart -art shape -speedTier 1
  settle 3
  to_background "p2_walk"
  settle 2
  record p2_shape_walk 20 1 shape "걷기 한 바퀴 2.0초(장당 0.5초)"

  launch_app -autostart -art shape -speedTier 2
  settle 3
  to_background "p2_slow"
  settle 2
  record p2_shape_slow 30 2 shape "느림 한 바퀴 1.5초(장당 0.375초, 3나머지 폰트), 20바퀴"

  launch_app -autostart -art shape -speedTier 3
  settle 3
  to_background "p2_normal"
  settle 2
  record p2_shape_normal 25 3 shape "한 바퀴 1.0초"

  launch_app -autostart -art shape -speedTier 4
  settle 3
  to_background "p2_fast"
  settle 2
  record p2_shape_fast 20 4 shape "J1 판정 단계, 한 바퀴 0.5초"

  # J6: 보통으로 돌리다가 앱을 앞으로 불러 빠름으로 갱신 → 다시 뒤로. 녹화는 끊지 않는다.
  launch_app -autostart -art shape -speedTier 3
  settle 3
  to_background "p2_j6"
  settle 2
  (
    sleep 8
    mark "tier_change_call" "p2_j6_switch tier=4"
    xcrun simctl openurl "$UDID" "islandrunner://tier/4" >> "$OUT/launch.log" 2>&1
    sleep 2
    to_background "p2_j6_after"
  ) &
  j6_pid=$!
  record p2_j6_switch 30 "3->4" shape "8초 뒤 단계 바꾸기 호출, 앱 로그 update_call 시각과 비교"
  wait "$j6_pid"

  # J5: 빠름 단계로 뒤에서 60초
  record p2_fast_bg60 60 4 shape "J5 백그라운드 60초 멈춤 없음"
fi

# ---- (P2b 12fps 최고 단계는 12/1 5단계에서 뺐다) ----
if [ "$INCLUDE_MAX" = "true" ]; then
  echo "include_max: 12fps 최고 단계는 12/1 5단계에서 빠져 찍지 않음" | tee -a "$OUT/errors.log"
fi

# ---- P3: 선 사람 흰색 PNG, 정지 포즈(J8) ----
if want p3; then
  launch_app -autostart -reset -art stick -speedTier 0
  settle 3
  to_background "p3_rest"
  settle 2
  record p3_stick_rest 10 0 stick "사용자 보기용 쉼"

  launch_app -autostart -art stick -speedTier 2
  settle 3
  to_background "p3_slow"
  settle 2
  record p3_stick_slow 10 2 stick "사용자 보기용 느림"

  launch_app -autostart -art stick -speedTier 3
  settle 3
  to_background "p3_normal"
  settle 2
  record p3_stick_normal 10 3 stick "사용자 보기용 보통"

  launch_app -autostart -art stick -speedTier 4
  settle 3
  to_background "p3_fast"
  settle 2
  record p3_stick_fast 20 4 stick "사용자 보기용 빠름 20초, P2 숫자 유지 확인"

  launch_app -autostart -reset -art stick -mode still -speedTier 4
  settle 3
  to_background "p3_still"
  settle 2
  still_shot j8_still_compact
  record j8_still 5 still stick "정지 포즈 한 장, 변화 0 이어야 함"
fi

# ---- J7 시도: 잠금 화면 (공개된 simctl 잠금 명령을 확인 못 함. 안 되면 확인 못 함으로 기록) ----
if want p3; then
  launch_app -autostart -reset -art stick -speedTier 4
  settle 3
  to_background "j7"
  settle 2
  mark "lock_attempt" "j7"
  xcrun simctl spawn "$UDID" notifyutil -p com.apple.springboard.lockcomplete >> "$OUT/launch.log" 2>&1 \
    || echo "잠금 시도 명령 실패" >> "$OUT/errors.log"
  settle 3
  still_shot j7_lock_attempt
  record j7_lock_attempt 10 4 stick "잠금 화면이 보이면 J7 잠금 판정, 아니면 확인 못 함"
fi

mark "cases_done" "$STAGE"
echo "촬영 끝: $(grep -c record_stopped "$OUT/timeline.csv")개 녹화"
