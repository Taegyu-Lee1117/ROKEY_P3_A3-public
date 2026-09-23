# 리하08 — 골든-4 `aca8840` 확정 · 골든-3 합본 2대 재현 2/2(촬영 2대 판정 확정)

> 원문: #240 [5801268218](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5801268218)(master01 회차35), [5801363458](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5801363458)(master01 회차36), [5801972839](https://github.com/jaebeom/ROKEY_P3_A3/issues/240#issuecomment-5801972839)(master02). 확정: #576 [5801973227](https://github.com/jaebeom/ROKEY_P3_A3/issues/576#issuecomment-5801973227).
> 원문에 없는 칸은 **보고되지 않았다**. 칸 규칙·판정 단계는 [README](README.md)에 있다.

## A — 골든-4 = `aca8840` 확정(재범 결정 ① 충족)

`aca8840` 은 골든-3 `5a51804` 다. #639 를 더했다. 접근점에서 회전한다. 정차 자리까지는 방향을 고정한 옆걸음이다. 10건 연속의 실패 자리를 겨눈 수정이다. bed_a3 다. 협탁 접촉은 57 이다. yaw 는 4분 초과다. 리하07 A 다.

| 항목 | master01 회차35 | master01 회차36 | master02 |
| --- | --- | --- | --- |
| 주문 · 침상 | `ord-0003` → bed_a3(D3) | `ord-0001` → bed_a1 | `ord-0001` N=1 |
| 기동 | 04:07:05 | 04:14:18 → up 04:14:58 | 04:27:23 |
| 다섯 장면 · DELIVERED | 5/5 · DELIVERED | 5/5 · DELIVERED | 5/5 · DELIVERED |
| AMR touch · ArmRiser↔협탁 | 0 · **0** | 0 · **0** | 0 · **0** |
| rtf | 0.699 | 0.663 | 0.444 |
| 복도 `DEPARTED`→`ARRIVED` | 85 s | 78 s 다. 골든-3 회차28 은 72 s 다. +6 s 다. 접근점 옆걸음 몫이다. 게시자 해석이다 | 보고되지 않았다 |
| yaw 맞춤 끝(fleet) · 옆걸음 | load 4.6 s(0.364 m) · bed_a3 5.2 s(0.263 m) · dock_1 4.6 s(0.320 m) | load 4.6 s(0.365 m) · bed_a1 4.5 s(0.349 m) · dock_1 4.8 s(0.322 m) | 3.9 s(0.362 m) · 4.5 s(0.348 m) · 4.7 s(0.322 m) |
| 녹화 | `screen.mp4` 35,555,335 B `9e112596c808e5ab…` | `screen.mp4` 35,451,797 B · 417.1 s `fcf7a7dda546a9ef…` | `clip-1.mkv` 66,190,574 B `4f98beeb53367a62…` |
| 판정 단계 | 계약 합격 | 계약 합격 | 계약 합격 |

**승격 판정**이다. 골든-4 는 `aca8840` 이다. 확정이다. 이후 회차 기준 SHA 다. exp 는 `79a0800` 이다. Play/Stop 이다. 스테이지 seed 다.
**RC 조합 필수**: #636(epoch 0 허용) — `aca8840` 에는 없다. 없으면 약통 확인이 `stale_epoch` 로 한 번 거부될 수 있다(리하06 B 회차38, 1/3).

## B — 골든-3 `5a51804` 합본 2대 재현 2/2 → **촬영 2대 판정 확정**

| 회차 | 원문 | 결과 | 녹화 |
| --- | --- | --- | --- |
| 1 · 03:48:19 | 5801263234(리하07 B) | 5/5 · DELIVERED · touch 0 · rtf 0.397 · 100 % 10줄 | `c62f38f6144c7742…` — 앞 약 3분 결손 |
| 2 · 04:14:47 | 5801972839 | 5/5 · DELIVERED · /Amr/ touch 0 · rtf **0.392** · 100 % 9줄 | **완전** `clip-1.mkv` 89,053,524 B `66f5be79b0d9260e…` |

- **촬영 2대 판정(rtf ≥ 0.35 · touch 0 · DELIVERED) 확정** — 골든-3 에서 2/2. 판정 단계: 회차 2 **계약 합격**.
- 촬영은 합본 2대(배송 1 + dock 대기 1)로 간다([촬영 계획](../presentation/hospital-demo-shotlist.md) 2-1). 촬영 SHA 는 골든-4 기준으로 다시 고른다(작전).

## 곁 회차 — 10건 재실행(진행 중)

master02 다. 04:39 이다. `50b658a` 다. 10건을 이미 기동했다. 완주 중이다. boot 는 통과다. dry-run 은 통과다. `50b658a` 는 epoch 0 허용이 없다. #636 이다. `stale_epoch` 재시도가 나면 관측으로 적는다. 작전이다. 결과는 다음 리하에 적는다.
