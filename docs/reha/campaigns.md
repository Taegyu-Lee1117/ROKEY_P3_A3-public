# acceptance campaign 장부 — hospital-full-acceptance-v1

> 작성 세션: 발표(LOQ)-P3A3/0923. 기준 2026-09-27 06:50 KST.
> protocol 은 [hospital-full-acceptance-v1](../../experiments/protocols/hospital-full-acceptance-v1.json)(frozen 2026-09-24T23:14:44Z)이다. attempt 는 16개다. seed 7 한 블록이다. 14 · 15 는 seed 11 · 23 이다.
> run 기록은 `evidence/runs/` 에 있다. 이 장부는 campaign 별 합계와 **등록하지 못한 attempt** 를 모은다. 판정은 마1검증이 한다. PR 이 열려 있는 run 은 "판정됨 · 병합 전" 으로 적는다.

## 1. campaign 별 합계

| campaign | 코드 | 등록 attempt | PASS | FAIL(인프라) | FAIL(로봇 · 시스템) | 보류 | 미실행 · 보고 전 | run PR |
| --- | --- | ---: | ---: | --- | --- | --- | --- | --- |
| 1 | `64e5ab7`(RC-4) | 14 | 12 | 1(3 — 관측자 스크립트 조기 종료) | 1(6 — 병실 묶음 보관함 present 누락, fed2373) | — | 12 · 13 취소(재범 "빨리") | #710 · #711 · #713 · #716 |
| 2 | `0b1319b`(main) | 15 | 12 | 1(10 — Isaac 세그폴트) | 0 | 12 · 13 — v1 FAIL 유지(protocol 문구 결함, 결정 (C)) | 16 | #717 · #718 · #723 · #726 |
| 3 | `a4b1a4e`(더미 ON) | 11 | 11 | 0 | 0 | 14 · 15 등록 불가(2절) · 재실행 대기 | 12 · 13 · 16 | #724 · #727 · #730 |
| 4 | `a4b1a4e` | 9 | 9 | 0 | 0 | — | 6 · 9 · 10 · 11 · 12 · 13 · 16 | #729 · #731 · 15 는 PR 전 |
| 합 | — | 49 | 44 | 2 | 1 | 2 | — | — |

- 누적 성공률은 44/49 다. 보류 2건을 포함한 등록 run 기준이다. 기준 시각은 2026-09-27 06:50 KST 다. 반복 수는 합의로 정한 값이다. 신뢰도 주장이 아니다(protocol 3절).
- campaign 2 attempt 12 · 13 은 배송 · 도크 복귀까지 됐다. 그러나 protocol v1 FAIL(#726)로 그대로 둔다(작전 결정 (C), #576 5851441169). 사유는 protocol 문구 결함이다. v1 (c) 가 phase E 비-stage host 의 viewport SKIP 을 예외로 두지 않았다(마1검증 #726 5848434922). 병합된 run 은 고치지 않는다. v2 로 supersedes 를 걸 수 없다. correction 은 protocol 이 같아야 한다.
- campaign 3 · 4 의 12 · 13(다중 PC)은 protocol v2(#733)를 동결한 뒤에 돌린다. v2 로 등록한다. 동결은 다중 root scene 지표 null 버그 수정 뒤다.
- campaign 2 master02 attempt 6 · 9 · 10 · 11 은 더미 OFF · 보행자 ON 이다. 마1검증은 protocol 1)절이 허용한다고 판정했다(#723 5848424289). attempt 10 의 사람 개입 수는 검토 정정으로 1 이다.

## 2. 등록하지 못한 attempt

| campaign | attempt | 무엇 | 등록 안 된 사유 | 원문 #240 |
| --- | ---: | --- | --- | --- |
| 3 | 14(회차144) | bed_a1 seed 11 | 기동 전에 끝났다. 마클1 배경 스크립트가 워크트리에 추적 안 된 파일(mpc-agg-wait.out)을 남겼다. 트리 확인이 dirty 로 중단했다. 산출물은 deployment · SUMMARY · tally · versions 뿐이다. aggregate 는 exit 1 이다. aborted run 을 만들었다. `evidence.py validate` 가 "acceptance run requires a clean code commit" 으로 거부했다. dirty 를 false 로 바꾸지 않았다(작전 결정 (a')). 정정 재실행분을 정식 run 으로 등록한다 | 5848378839 · 정정 5848391500 · aggregate 불가 5848434901 |
| 3 | 15(회차145) | bed_a1 seed 23 | 14 와 같은 원인 · 같은 처리 | 5848381881 · 5848391500 · 5848434901 |
