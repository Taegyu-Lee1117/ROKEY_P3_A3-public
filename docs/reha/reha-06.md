# 리하06 — 골든-3 `5a51804` 확정 · seed 23(랜덤 스폰 첫 회차) · 촬영 SHA master02 캡처 회차

> 원문: #240 [5798769352](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5798769352)(master02 5a51804 · 캡처 회차), [5799586820](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5799586820)(master01 회차28), [5799443133](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5799443133)(seed 23). 확정: #576 [5799587136](https://github.com/jaebeom/ROKEY_P3_A3/issues/576#issuecomment-5799587136).
> 원문에 없는 칸은 **보고되지 않았다**. 칸 규칙·판정 단계는 [README](README.md)에 있다.

## A — 골든-3 = `5a51804` 확정(재범 결정 ① 충족)

`5a51804` = 골든-2 `138cbac` + 감속기 "넓다" 판정(#631).

| 항목 | master02 | master01 회차28 |
| --- | --- | --- |
| #240 | 5798769352 | 5799586820 |
| 폴더 · SHA256SUMS | `~/markle_tmp/m2-hf-full-5a51804/` · `a1ca872c42fa` | `~/markle_tmp/m1-hospital-v0-5a51804-28/` · 보고되지 않았다 |
| 기동 | 01:29:06, 캐시 18/18 | 02:19:11 → up 02:19:51, 캐시 18/18, boot_check OK |
| 다섯 장면 | **5/5** | **5/5** 다. 집기는 02:21:36 이다. `DEPARTED` 는 02:22:06 다. `ARRIVED` 는 02:23:18 이다. `POUCH_PLACED` 는 02:23:50 이다. `ORDER_DONE` 도 02:23:50 이다. `DOCKED` 는 02:25:21 다 |
| DELIVERED | state 2 | DELIVERED |
| touch | /Amr/ 0 · M0609 비약통 0 · 낙하 없음 | AMR 0 |
| rtf · loop_hz · stall | 0.446 · 26.46 · 1 | **0.700** · 41.58 · 0 |
| 감속기 | `speed limit 100%` 는 **10줄**이다. 138cbac 은 2줄이다. `여유 ≥1.80 m` 는 9줄이다. `모름(창에 장애물 0)` 은 4줄이다. odom 최고는 1.000 이다 | 현황은 59줄이다. 100 % 는 **9줄**이다. 138cbac 은 1줄이다. `여유 ≥1.80 m` 는 **9줄**이다. 원문은 처음 0 으로 셌다. 9 로 고쳤다. #240 5799625628 이다. `여유 모름` 은 5줄이다. odom 최고는 1.00 이다. **중앙은 0.74** 다 |
| 복도 `DEPARTED`→`ARRIVED` | 보고되지 않았다 | **72 s**(138cbac 99 s) |
| 녹화 | `clip-1.mkv` 70,882,109 B · sha256 `f410acd7aa8e20e7…`(#240 5800810827) | `screen.mp4` 33,122,724 B · 390.1 s · sha256 `0b30b1b42f4d9c09dc448a10a62e8453d68c3155b375d2fa147a3e832fe9b9ca`(#240 5799625628) |
| 판정 단계 | **계약 합격** — 5/5 · DELIVERED · touch 0 · 녹화 | **계약 합격** — 5/5 · DELIVERED · touch 0 · 녹화 |

회차27(master01)은 boot_check record FAIL(ffmpeg 옵션 실수)로 따로 두었다 — 판정에 쓰지 않는다(원문).

## B — seed 23: 진열이 바뀌어도 한 바퀴(랜덤 스폰 첫 회차)

| 항목 | 값 |
| --- | --- |
| SHA · 장비 | `138cbac`(골든-2) · master02 |
| 바꾼 것 | `v2_seed:=23` 하나 — 모듈 shelf_75/r0c0 · 원통 shelf_71/r0c0(**seed 7 과 다른 칸**) |
| 결과 | **5/5** 다. `/orders/status` state 는 2 다. DELIVERED 다. /Amr/ touch 는 0 이다. M0609 touch 는 0 이다. 낙하는 없다. rtf 는 0.443 이다. stall 은 1 이다. 감속기 전환이 있다. `DOCKED` 는 245.22 다 |
| 폴더 · SHA256SUMS | `~/markle_tmp/m2-hf-full-138cbac-seed23/` · `58c5e610801b` |
| 녹화 | 보고되지 않았다 |
| 판정 단계 | **L3 관측** — 평가표 "동적 대응(물체 위치가 매번 달라져도)"의 첫 회차 증거(작전). seed 11(master01, `5a51804` 위)은 대기 |

## C — 촬영 SHA `f736213` master02 캡처 회차(정지 캡처 셋)

| 카메라 | 기동 | 결과 | 캡처 파일 · sha256 |
| --- | --- | --- | --- |
| `m0609_shelf` | 00:5x | DELIVERED · touch 0 · rtf 0.457 | 보고되지 않았다 |
| `m0609_dispenser` | 01:06:23 | DELIVERED · touch 0 · rtf 0.451 | 보고되지 않았다 |
| `a1_pick` | 01:17:42 | DELIVERED · touch 0 · rtf 0.451 | 보고되지 않았다 |

- 셋 다 감속기 50 % 고정이다 — scan 수정 전 트리라서다(원문).
- master01 셋(회차21–23)과 합쳐 촬영 SHA 는 **여섯 바퀴 모두 DELIVERED · touch 0**이다. 촬영 뷰가 동작을 바꾸지 않는다.

## 곁 회차 — 데코 켬(`c35a056`, 골든-1 위, master01 회차25)

5/5 · DELIVERED · touch 0 · rtf 0.676(회차24 와 같다) · VRAM 6.90 GB. 데코 strips 17 · labels 16, WARN 0, 깜빡임 안 보임. 채택은 재범 캡처 검토와 함께(#240 5798773260).
