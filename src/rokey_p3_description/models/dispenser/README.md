# 조제기 — 정면 투입구와 컨베이어 개구부

2026-09-22 임재범의 화면 검토로 승인한 **시각 에셋**. 양쪽 돌출부를 본체 경계에서 절단하고, 왼쪽 정면 외판에 실제 컨베이어가 들어가는 개구부와 내부 테두리를 만들었다. 유리창 아래 오른쪽 금속 패널에 알약 투입기와 모듈 투입기를 밀착 배치했다. 색상 변경과 데코는 후속 작업이다.

`dispenser.usdc` 하나에 본체·재질·투입기·개구부가 들어 있다. 외부 참조·payload·텍스처 파일 의존성은 없다. 레일, M0609, 병원, 컨베이어 본체는 포함하지 않는다.

## 사용과 좌표

- defaultPrim: `/Dispenser`, Z-up, 미터 단위, 루트 transform은 identity.
- 정면은 −Y, 알약 삽입 방향은 −Z, 모듈 삽입 방향은 +Y.
- `/Dispenser/Anchors/PillOpening`: 알약 투입기 테두리 중심.
- `/Dispenser/Anchors/ModuleEntry`: 모듈 입구 중심.
- `/Dispenser/Anchors/ConveyorOpening`: 컨베이어 개구부 전면 중심. 벨트 상면/배출 제어점이 아니다.
- 각 앵커의 로컬 좌표, bbox, SHA-256은 `asset.json`에 기록했다.

#484 기준 병원 씬에 배치할 때 아래 위치로 참조하고, 기존 `/World/machine`은 별도 합성 레이어에서 비활성화한다. 이 PR은 실행 기본 씬을 자동 교체하지 않는다.

```usda
#usda 1.0
(
    metersPerUnit = 1
    upAxis = "Z"
)
def Xform "Dispenser" (
    prepend references = @dispenser.usdc@
)
{
    double3 xformOp:translate = (-8.78522324, 11.7254655, 0)
    uniform token[] xformOpOrder = ["xformOp:translate"]
}
```

위 예는 이 폴더 안에서의 상대 경로다. 다른 씬에서는 이 파일까지의 상대 경로를 사용한다. `models/`는 기존 CMake 설치 규칙으로 패키지 share에 포함된다.

## 출처와 변경 이력

- 원본: 현장 병원 자산 묶음 `hospital_custome-20260921`의 `material/etc/Automatic+Blister+Packing+Machine+(DPB-80)/model.usd`. 원본 해시는 `asset.json`에 기록했다.
- 배치 기준: #476을 포함한 `321c069`, #484 병합 `db9d9ad`에서 조제기 transform 동일함을 대조했다.
- 원본 제작자·배포 라이선스는 별도 확인되지 않았다. 이 변경이 새 라이선스나 원본 제작자 표기를 부여하지 않는다.
- 좌우 절단: 병원 좌표 X −10.18522324..−7.38522324 m.
- 컨베이어 개구부 절삭 범위: X −10.145..−9.500, Y 11.245..11.900, Z 0.820..1.390 m. 개구부 안쪽 테두리와 뒷면을 추가했다.
- 알약 입구 중심: 병원 좌표 (−8.05, 11.115, 0.98) m.
- 모듈 입구 중심: 병원 좌표 (−7.70, 11.11546546, 1.02) m.
- 알약 내경 0.12 m, 모듈 입구 0.08 × 0.16 m, 깊이 0.15 m. 빈월드 임시 투입기 치수를 유지했다. 실제 약통 모델 적합성은 미검증이다.

## 검증 범위

Isaac USD로 재개방, 외부 참조 없음, 관계 대상 유효성, 메시 인덱스, 루트 identity와 앵커를 검사했다. 마스터 화면에서 외형을 확인했다. 물리 collision, 메시 수밀성, 실제 약통 삽입·보충·로봇 이동, #484 합성 런타임 L3는 **미실행**이다. 이 에셋을 충돌 검증 완료 모델로 사용하지 않는다.

보충 제어는 빈월드와 병원 씬의 상대 좌표 및 레일 범위를 대조하는 후속 작업이다. 임시 레일 배치나 명목 IK 해를 이 에셋의 동작 검증으로 포함하지 않는다.

2026-09-22 master02 확인: repository check, evidence 구조 검사, unittest 188개, Ruff 0.15.8 통과. `colcon build --packages-select rokey_p3_description`와 설치본 바이트 대조 통과. 해당 패키지 `colcon test`는 등록 테스트 0개이므로 동작 검증을 의미하지 않는다. Isaac Sim 5.1에서 최종 패키지 파일을 새로 열어 조제기·개구부·투입기 표시를 확인했다. 구조 검증은 `asset.json`의 해시에 해당한다.
