# 최종 발표 자료

9/30 최종 발표(영상)용 자료다. 점수 기준은 [평가 기준](../reference/tutor/final-presentation-evaluation.md) 110점이다. 증거 목록 원본은 [#527](https://github.com/jaebeom/ROKEY_P3_A3/issues/527)이다.
이 폴더는 발표용 정리다. 결정·합격선·실행 기록이 아니다. 수치는 `evidence/` 의 배포 기록 · run 기록에서 옮긴다.

| 문서 | 내용 | 상태 |
| --- | --- | --- |
| [튜터 평가 대응 — 본 발표 7쪽](tutor-main.html) | 평가 항목 하나에 한 쪽이다. 큰 숫자 둘 · 캡처가 있다. 순서는 과제, 방법, 결과다 | **본 발표** |
| [발표 5점 슬라이드 3장](tech-3.html) | 로봇별 제어 flowchart · 시스템 아키텍처 · 기술 스택. 근거는 [tech-3 근거](tech-3-sources.md)(파일:줄, 쓰지 않는 말) | **본 발표** |
| [5분 영상 편집 계획](edit-plan-5min.md) | 300 s 시간표. 안전판 = v0.5.0 등록 run 녹화 6개. 컷마다 run_id · sha256 · 배속 | **본 발표** |
| [튜터 평가 대응 — 근거 부록](tutor-response.html) | 평가 항목 7개 = 7쪽. 요구마다 원문 · 상태 · 증거 · 남은 것. 검토 원본은 [md](tutor-response.md). 생성기는 `tutor-deck/` | 질의응답 |
| [챌린지 리포트 ①](challenge-hospital-nav2.md) | 병원 Nav2 0/6 → 6/6: 문제 → 가설 → 방법 → 결과 → 한계 | 제출 |
| [챌린지 리포트 ②](challenge-report-0925.md) | 병원 시뮬 rtf 0.34 → 0.69 — 한 변수씩 시도, 장비별 결과 | 제출(본문 일부 미작성) |
| [챌린지 재료: 가장 까다로웠던 예외처리](challenge-exceptions.md) | 팀원 회고 원문(지도 서버 · 도크 복귀 · 정지 규칙 · 도크 출발 · r6 오탐) + 저장소 근거 | 재료 |
| [챌린지 재료: rtf 지렛대](challenge-rtf-levers.md) | 무엇을 바꿨고 얼마나 올랐나, 기각한 것, 한계 | 재료 |
| [챌린지 재료: 다중 PC 벤치](challenge-multipc-bench.md) | 9/24 → 25 밤 다중 PC 회차와 단일 기준 비교 | 기록(동결) |
| [약통 QR 판독 회차](qr-reading-rounds.md) | M0609 손 카메라 약통 QR 판독 개선 회차 | 기록 |
| [병원 데모 촬영 계획](hospital-demo-shotlist.md) | 카메라 여섯 · 장면표 · 테이크 규칙(v5). 본촬영 기록은 없다 | 기록(동결) |
| [발표 5분 구성](talk-5min.md) | 9/24 분량 안. 편집 계획으로 대체됐다 | 기록(동결) |
| [점수표 대응표](scorecard.md) | 9/23 기준 세부 기준 × 증거 | 기록(동결) |
| [평가표 110점 빈칸 목록](gaps-110.md) | 9/24 01:00 스냅숏 | 기록(동결) |
| [슬라이드 골격](slides.html) | 9/23 기준 20장 골격. 발표에 쓰지 않는다 | 기록(동결) |

## 지금 사실(2026-09-28)

| 무엇 | 값 | 출처 |
| --- | --- | --- |
| v1.0.0 | 태그 대상 `a5d1107`. 회전 7(protocol v4, `9760d9d` 트리) master01 14/14 PASS. attempt 12 · 13(다중 PC)은 미실행 확정 | [v1.0.0 배포 기록](../../evidence/deployments/2026-09-28-jaebeom-v1-0-0.md) |
| v0.5.0 | 회전 1–5(v1 · v2): 63 run · PASS 53 · FAIL 10(robot 1 · infra 6 · operator 3). 무실패 회전은 없다. 새 clone 재현은 PASS 2 | [v0.5.0 배포 기록](../../evidence/deployments/2026-09-27-jaebeom-v0-5-0.md) |
| 회전 6 | 중단. attempt 1–3 은 FAIL operator(watchdog 오탐) | v1.0.0 배포 기록 |
| 알려진 미해결 | 감속기 정지 규칙(#752) — v1.0.1 로 미룬다 | v1.0.0 배포 기록 |
| 발표 | 5분 영상. 편집본과 리허설 시간 기록은 미실행 | [편집 계획](edit-plan-5min.md) 4절 |

발표 · 자막에 쓰지 않는 말은 [tech-3 근거](tech-3-sources.md) 4절이다. '기록(동결)' 문서는 본문을 고치지 않는다. 지금 사실은 위 표와 배포 기록으로 본다.
