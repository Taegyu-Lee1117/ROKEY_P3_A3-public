# Pegasus의 P3-STAT 적용 검토

- 상태: unreviewed / 계획 보강 제안. 교차 검토·설치·비행 채택은 미완료.
- 날짜: 2026-09-20.
- P3 기준: `0ab13374096b024394e6fb1b5fb0426c7ff6b124`.
- Pegasus 기준: `v5.1.0` → `644da37e9d5268e5f9a34e78bdcfd57a8bab82b4`.
- 입력: 사용자가 전달한 Gemini 보고서, [기존 STAT 계획](../planning/p3-stat-implementation-plan.md), [STAT S0 계약](../architecture/stat-delivery-contract-v1.md).
- 관측 범위: 1차 문서·고정 소스·이슈·PR의 정적 대조. GPU/ROS/PX4 현장 실행과 실물 시험은 미실행.

## 판단

Pegasus 도입 가치는 있다. 비행 동역학·센서·PX4 연결을 재사용하면 P3 팀이 직접 구현할 범위를 줄일 수 있다. 다만 보고서의 "ROS2Backend 한 줄 수정으로 단기간 완성"과 "Joint 생성만으로 적재 효과 자동 완성"은 필요한 제어·관측·실패 처리를 빠뜨린다.

| 핵심 판단 | 관측 근거 | 반영 위치 |
| --- | --- | --- |
| 기존 PX4 우선안을 유지 | ROS2Backend 입력은 로터 각속도이며 위치/자세 controller가 없음 | 계획 §13.6, 소스 PG4–PG6 |
| 실내 장면과 GPS-denied 항법의 증거 분리 | 기본 GPS는 시뮬 위치 재투영·noise/bias, 실내 전파 모델이 아님 | §13.7, PG3/PX1/PX2 |
| #146을 GPS 문제의 증거로 쓰지 않음 | 기체/추력 불일치 보고. release 예제는 이미 Iris | §19.2·24.4, PG7/PG11 |
| ROS·Isaac 호환성은 재현 전까지 미확인 | 설치 문서 시험 OS는 22.04, `isaac_run`은 shell 함수, #144는 dev 브랜치 대상 OPEN PR | §13.8, PG1/PG2/PG10 |
| 기구 인계와 동역학 검증을 분리 | FixedJoint는 제약. controller 변경·적재 안정성·실물 래치 강도를 보증하지 않음 | §17.5, USD1/PG6/PG13 |
| 실제 S0 진행을 이어받음 | 기준 main에 계약·stat_intake·stat_ledger 존재, #358은 조회 시 OPEN | §3.1–3.2 |

출처 PG/PX/USD 번호와 직접 링크는 계획 §24.4에 모았다. 이슈 원인은 작성자의 보고이고 P3 재현 결과가 아니다. 수치 예시는 모델 가정의 계산이며 실행 측정값이 아니다.

## 다음 구현 순서와 소유권

1. 이번 시연은 S0/S1을 유지한다. 기존 계약·원장·접수·진행 중 stub PR을 중복 작성하지 않는다.
2. S2 착수 시 C0에 1인일을 배정해 환경·자산·PX4 연결만 조사한다. 미달이면 진단과 대안 ADR을 남긴다.
3. C1 빈 기체 → C2 지상 결합 → C3 적재 비행 → C4 수납·복구 → 병원 회랑 순서로 검증한다. 정상 결과뿐 아니라 소실·재시작·오인계 차단을 남긴다.
4. navigation은 비행 스택/임무, simulation은 단일 World·모의 센서·constraint, manipulation은 팔/지지 전이, orchestration은 승인·custody/journal을 소유한다. 공용 ROS/launch 변경은 통합 담당과 계약 개정 후 진행한다.

직접 제어 경로는 이미 시험한 제어기가 있거나 PX4 의존성 문제가 확인된 경우 비용을 다시 비교한다. PX4 실패를 만난 즉시 별도 controller를 작성하는 자동 fallback은 제안하지 않는다. 각 경로의 CPU/VRAM/RTF 우열도 측정 전에는 확정하지 않는다.

## 검토자가 확인할 사항

- S0 계약 §2·4의 fresh 관측 commit, §5–6의 crash/fence, §7의 취소와 새 결합·해제 계획이 충돌하지 않는가.
- `DELIVERED`와 임무 종료, 모의 GPS와 실제 실내 항법, constraint 모델과 실제 래치 성능이 분리되어 있는가.
- 1인일 상한이 C0에만 적용되고 비행·기구 전체 일정의 약속으로 읽히지 않는가.
- C2/C4의 적용/관측/원장 경계에서 잘못된 body·중복 constraint·결과 유실을 시험할 수 있는가.
- 기존 T01–T44가 보존되고 PG-T01–PG-T07이 미실행 하위 명세로 표시되어 있는가.

이번 변경은 계획 문서와 검토 기록이다. 실행 코드·의존성·인터페이스·launch·스텁·계약 본문은 바꾸지 않는다. 저장소 검증 명령과 결과는 이 변경 PR에 기록하며, ROS L2와 Isaac/PX4 L3는 미실행이다.
