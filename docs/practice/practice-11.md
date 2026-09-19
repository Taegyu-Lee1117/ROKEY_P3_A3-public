# 실습11 — master01, v0.3.0 후보 `2c68b73` 슬롯(증거 실행, 확정 대본, L3-2)

| 항목 | 값 |
| --- | --- |
| 번호 | 실습11 |
| 날짜·시각 | 2026-09-20 03:10-05:30 슬롯(KST). ② 증거 실행 03:11:05-03:14:45 |
| 장소 | `master01`(IsaacSim14), 도메인 117 |
| 돌린 사람 | 맥마클1(새 세션, 03:15 에 다시 붙음) |
| 출처 | 이슈 #240 댓글([보류 해제·슬롯 순서](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5744225396), [증거 실행](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5744270086), 작전(Fable-Mac) 대리 게시). 수치가 다르면 #240 이 맞다 |
| 원본 | `master01` 로컬(저장소 밖) |
| 기록 세션 | `master01` 을 직접 보지 않았다 |

## 목적

v0.3.0 후보 SHA `2c68b73` 한 트리로 슬롯 항목 넷을 돈다(#240 보류 해제 댓글의 순서).

1. `2c68b73` 빌드
2. 증거 실행(protocol `pharmacy-lap-pilot-v1`, frozen)
3. 확정 대본 실행(창 모드: 자동 긴급 → 웹 1인 `ord-0001` → 묶음 `ord-0003`+`ord-0004`)
4. L3-2(UR5 selfdemo 픽)

이전 맥마클1 세션은 03:08 무렵 끊겼고, 그때 L3-2 는 돌지 않았다(#240). 실습10 의 범위는 두 회차 그대로다.

## 구성

| 부분 | 값 |
| --- | --- |
| 트리 | `release/20260920-2c68b73`(`2c68b73cd0f1`, 커밋 안 한 변경 0), colcon build 12 s exit 0. 기록 세션이 `2c68b73` 이 `main` 에 있는 것을 확인했다 |
| 절차 | ② [증거 실행 runbook](../runbooks/evidence-run-pharmacy-lap.md) 그대로. ③ [시연 runbook](../runbooks/demo-0921-v2.md) 3절. ④ [L3 팔·인식 runbook](../runbooks/l3-arm-perception.md) 분류표 |
| 웹 python | 지난 세션의 `release/20260920-419b20b/web/backend/.venv` |
| protocol | `pharmacy-lap-pilot-v1`, frozen(`frozen_at` 2026-09-19T17:44:12Z, #301 머지 2026-09-19T18:07Z), sha256 `7fcf25bd65adbfcea349a75767fd8316c9e731789e0b03e9010cdf9df7c4be05` |

## 관측

### ② 증거 실행 — headless (맥마클1, #240)

웹 요청은 넣지 않았다(자동 요청만). 리셋은 웹 `POST /api/reset`(202) 3번이고, 매번 `DOCKED`·`REFILL_DONE`·`DISPENSER_RESUMED` 뒤에 했다.

| 시행 | epoch | run ID | lap_s | load_s | dispense_to_end_s | return_s | refill_s | pick_attempts |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 분모 제외(not_a_trial) | 1 | `20260919T181215Z-master01-1cefc5f8` | 12.533 | | | | 19.933 | |
| 1(seed 0) | 2 | `20260919T181249Z-master01-8d458d4e` | 12.867 | 11.333 | 9.117 | 1.017 | 23.050 | 1 |
| 2(seed 1) | 3 | `20260919T181328Z-master01-123c263d` | 12.917 | 11.450 | 9.667 | 1.017 | 21.333 | 1 |
| 3(seed 2) | 4 | `20260919T181358Z-master01-154727c1` | 12.683 | 11.100 | 9.317 | 1.017 | 22.517 | 1 |

- 시행 3개 모두 `status=trial`, `lap_success=1`.
- 기동: `demo_v2 up` 03:11:05, PLAY 8 s, 계획 캐시 16/16(59.8 s, 새로 풂), stack 1 s, web 1 s.
- epoch 1: 자동 `ord-0002` → `DOCKED` 78.533 → `REFILL_DONE` 87.0 → `DISPENSER_RESUMED` 90.833 sim s. 시행마다 `RESET_DONE` → `REQUEST_ACCEPTED` 는 3.8-4.3 sim s.
- run `created_at`(18:12-18:13Z)은 `frozen_at` 17:44:12Z 보다 뒤다.
- down 03:14:36-45, web·stack·arm·stage 모두 `exit 0`. run 디렉토리 5개에 파일 5개씩. 남은 프로세스·tmux 없음.
- WARN/ERROR: arm 0/0, web 0/0, stack 1/0(SIGINT 종료 안내), stage 119/0(kit 경고). adapter·orchestrator 종료 로그에 dropped·wait 줄 없음.

runbook 과 다른 점(관측자는 고치지 않았다):

- (a) 스테이지 로그의 scene 줄이 `scene base_usd=- base_usd_sha256=- meters_per_unit=- up_axis=-` 다. preset `demo-ros-refill-v2` 의 `base_usd` 가 null 이라 scene 해시가 없다. 이 줄은 둘째 줄이 아니라 넷째 줄이다.
- (b) `cabinet.jsonl` 이 다섯 run 모두 0 바이트다.
- (c) Isaac 쪽에 seed 파라미터가 없어 seed 는 시행 번호로만 썼다(시드 미적용). 팔은 `v2_seed=7` 고정이다.
- (d) aggregate 출력의 `trip_limit_s` 는 600.0 이다. runbook 1절은 protocol timeout 900 s wall 을 말한다.

### ③ 확정 대본 실행 — 창 모드

맥마클1 보고 대기.

### ④ L3-2 UR5 selfdemo 픽

맥마클1 보고 대기.

## 해석 (작전, #240)

- 합격선은 protocol 에 없다. 일정표의 "3회 연속 성공" 을 "시행 3개가 모두 `lap_success`" 로 읽으면(#239 결정 기록) ② 는 그 조건을 채운다.
- **공식 기록은 통합&정비의 manifests PR 이 `evidence.py validate` 를 통과하고 머지돼야 확정된다.** manifests 는 보호 경로라 재범 승인 대기다. 이 실습 기록은 evidence 가 아니다.
- (a)-(d)는 통합&정비가 protocol·schema 와 대조한다. (c) 시드 미적용은 manifests 에 제한으로 적는다. protocol 은 frozen 이라 고치지 않는다.
- `2c68b73` 의 기본 동작은 `419b20b`(실습10) 때와 같은 범위다(트립 12.5-12.9 s, 보충 19.9-23.1 s).

## 문제

| P | 내용 | 출처 | 담당 | PR |
| --- | --- | --- | --- | --- |
| P26 | 증거 실행에서 runbook 과 다른 점 넷: scene 해시 없음(a), `cabinet.jsonl` 0 바이트(b), 시드 미적용(c), `trip_limit_s` 600 과 timeout 900 s 불일치(d) | 맥마클1 실습11 ② | 통합&정비(protocol·schema 대조, manifests 에 제한 기록) | manifests PR 대기 |

## 다음 실습에서 확인할 것

- ③·④ 결과(맥마클1 보고 대기).
- manifests PR 의 `evidence.py validate` 결과와 머지.
