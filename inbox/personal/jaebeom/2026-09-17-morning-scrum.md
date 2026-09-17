# 9/17 모닝 스크럼 준비 — 임재범 (orchestration + 저장소)

- 상태: unreviewed
- 작성자: 임재범
- 작성일: 2026-09-17
- 출처: [일정 9/17 표](../../../docs/planning/schedule.md#917-목-p2-준비), [Release v0.2.0](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.2.0), 계약 v1(proposed), ADR 0001(proposed)
- 검토 기한: 2026-09-17 스크럼
- 관련 이슈: 없음
- 승격 위치: 미정. 스크럼 뒤 버려도 된다

안건은 [모닝 스크럼](../../topics/morning-scrum/README.md). 진행은 내가 한다.

## 스크럼에서 말할 것 (1분 + 2분)

- 선언: "v0.2.0 은 어제 저녁 CI 통과. 오늘 판정은 Isaac 브릿지가 뜨고 실물 노드 하나가 스텁 하나를 대신한다."
- 스텁 한 바퀴 결과(아래 명령): 성공/실패, run 기록 경로.
- 어제 한 것: 태그 `v0.1.0`(702bc2a)·`v0.2.0`(1ce5a02)과 Release. 일정 9/17 을 P2 준비로 고침(#44).
- 오늘 할 것: 보호 규칙, 슬롯 예약 이슈, 유선망 교대 주관, ADR 0001 정정, 저녁 실물 교체 지휘.
- 막힌 것: 브릿지가 뜨면 `/clock` 을 브릿지와 stub_sim 둘이 낸다. 계약 4절은 `/clock` 작성자 하나. stub_sim 에 끄는 파라미터가 없다(`clock_rate_hz` 만 있다). 낮에 bringup PR 로 `publish_clock` 파라미터를 붙인다

## 아침 스텁 한 바퀴

```bash
rm -rf build install log && colcon build && source install/setup.bash
ros2 launch rokey_p3_bringup stub_loop.launch.py
```

계약 v1·ADR 0001 을 accepted 로 바꾸는 조건(결정 1)은 이 명령을 사람이 한 번 돌리는 것이다.
`dev01` 은 Ubuntu 26.04 라 Jazzy 가 안 잡히면 master02 에서 돌린다([장비 목록](../../../docs/setup/host-inventory.md) dev01 행).

## 스크럼 전에 볼 것 (5분)

전원 공통:

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [일정](../../../docs/planning/schedule.md#917-목-p2-준비) | "9/17 (목) P2 준비" 표 | 내 행. "판정이 미달일 때" 9/17 행 |
| [Git 가이드](../../../docs/process/git-start-guide.md#매일-아침-3분) | "매일 아침 3분" | 오늘은 interfaces 가 v1.1 이라 `rm -rf build install log` 뒤 재빌드 |
| [Release v0.2.0](https://github.com/jaebeom/ROKEY_P3_A3/releases/tag/v0.2.0) | "알려진 문제" | 스크럼에서 그대로 읽는다 |
| [bringup README](../../../src/rokey_p3_bringup/README.md#스텁-한-바퀴) | "스텁 한 바퀴" 인자 표 | 저녁 첫 교체는 `use_stub_fleet:=false`(일정). 그 다음 순서는 스크럼에서 정한다. `use_stub_sim` 은 오늘 못 끈다: 브릿지 v0 에 `Dispense`·`gripper/holding`·`/evaluator/cabinet` 이 없다 |
| [유선망](../../../docs/setup/ros2-wired-network.md#7-통신-테스트) | 7절 통신 테스트 | 낮에 4 PC 교대 확인을 내가 주관한다 |

orchestration + 저장소:

| 파일 | 볼 곳 | 확인할 것 |
| --- | --- | --- |
| [ADR 0001](../../../docs/adr/0001-orchestrator-trip-fsm.md) | status, `AUTHENTICATING`, `LOAD_DONE`/`DEPARTED`/`RETURNED` | proposed. 정정 두 곳: `AUTHENTICATING` 에 base_stopped 가드가 없다. 세 이벤트 발행 시점이 코드(#40)와 다르다. 낮에 정정 PR |
| [orchestrator README](../../../src/rokey_p3_orchestrator/README.md) | orchestrator, event_logger | 파라미터 `order_pool_file`, `dispenser_file`, `log_dir`. run 기록이 어디 쌓이는지 |
| [GitHub 적용 상태](../../../docs/process/github-governance.md#첫-적용-체크) | "첫 적용 체크" | 보호 규칙 켠 뒤 "조회한 상태" 절을 오늘 날짜로 갱신 |
| [장비 목록](../../../docs/setup/host-inventory.md) | 사양 표 | master01·02, dev02·03·04 가 비어 있다. 스크럼에서 각자 채우라고 한다 |
| [P2 선별 목록](2026-09-16-p2-port-inventory.md) | 비밀값 5개 파일 | 오늘 값 교체 여부를 정한다. 값은 어디에도 옮기지 않는다 |
| [배포 runbook](../../../docs/runbooks/deployment.md) | worktree 배포 | 저녁 실물 교체 전 마스터 배포 절차 |

## 오늘 할 일 (일정 9/17 표)

1. 아침: 스텁 한 바퀴. 태그·Release 는 끝. 보호 규칙(사람 리뷰 1명, up-to-date 필수, 봇 머지 금지). 슬롯 예약 이슈.
2. 낮: 유선망 4 PC 교대 확인 주관. ADR 0001 표를 코드에 맞춰 정정하는 PR. stub_sim 에 `publish_clock` 파라미터를 붙이는 bringup PR(저녁 교체 전에 머지).
3. 저녁: 브릿지가 뜨면 `use_stub_fleet:=false` 부터 실물 교체 지휘.

## 받을 것 → 넘길 것

- 받을 것: 세준 → `/clock` 수신 확인 결과. 태규 → 맵 파일 위치. 제환 → QR 실측값.
- 넘길 것: 스텁 한 바퀴 결과, 보호 규칙 적용 사실, ADR 정정 PR 링크.

## 판정 미달이면

브릿지가 안 뜨면 세준과 둘이 9/18 오전까지 붙는다. 9/18 오후에도 안 뜨면 P2 판정을 9/19 슬롯으로 미룬다.
([일정의 "판정이 미달일 때"](../../../docs/planning/schedule.md#판정이-미달일-때))
