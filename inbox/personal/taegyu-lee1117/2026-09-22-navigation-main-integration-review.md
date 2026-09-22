# GitHub main navigation 통합 검토

- 상태: unreviewed
- 작성자: Codex / navigation 현황 검토
- 작성일: 2026-09-22
- 출처: `origin/main` `d27cabf`, `src/rokey_p3_navigation/`, RFC 0001, 이태규 개인 메모 `m0920-ridgeback-nav2-navigation-test-v1.md`
- 검토 기한: 미정
- 관련 이슈: #239, #232
- 승격 위치: 검토 후 navigation 이슈 또는 `docs/analysis/`

## 목적

이태규의 저장소 밖 Ridgeback/Nav2 실습 결과를 현재 GitHub `main`의 navigation 구현과 비교해,
기존 계약을 덮어쓰지 않고 병합할 수 있는 항목을 정리한다. 이 메모는 승인된 설계나 완료 판정이 아니다.

## 관측·인용

### 현재 main에 구현된 것

- `base_driver`는 `/<ns>/cmd_vel`을 dummy x/y/yaw 조인트 속도로 바꾸고, `joint_states`에서
  `/<ns>/odom`과 `odom -> base_link` TF를 만든다.
- `fleet`은 `GoToZone` 서버이며 Nav2 `NavigateToPose` 또는 빈월드 `waypoints` backend를 사용한다.
- 출발 인터락, 도착 자세·정지 판정, stale odom, 취소·timeout·reset/epoch, 늦은 Nav2 수락 취소가 연결돼 있다.
- `RESET_DONE` 뒤 `initialpose`를 발행하고 global/local costmap clear 서비스를 비동기로 호출한다.
- `zones_tf`는 pharmacy, cabinet, tag 고정 프레임의 단일 작성자다.
- AMCL, map server, Navfn, DWB, local/global costmap과 lifecycle launch가 있다.
- 빈월드용 `zones.emptyworld.yaml`, `routes.emptyworld.yaml` 및 고정 waypoint follower가 있다.
- `topology.py`의 계층 경로/Dijkstra와 `passage.py`의 문 폭 판정은 구현됐지만, 실제 경로 계산은
  아직 `fleet`에 연결되지 않았다.

### 현재 main에서 아직 막힌 것

- 기본 병원 map인 `hospital.yaml`과 map image가 저장소에 없다.
- 기본 `zones.yaml`의 좌표·공차가 모두 0이고, 주문 목적지 중 `bed_a2`, `bed_b1`, `bed_b2`가 없다.
- `hospital_topology.yaml`과 map/zones/topology revision manifest가 없다.
- `publish_docking_state` 기본값은 false이고 `amcl_max_age_s`는 0이라, 활성화해도 L3 측정 전에는
  `DockingState.UNKNOWN`이다.
- 저장소 문서는 병원 합성 stage에서 이동 베이스·라이다·AMCL·Nav2 L3가 미실행이라고 기록한다.
- footprint 1.10 x 0.90 m에는 수납 팔·상판·적재물이 포함되지 않았다.
- `/amr_1/scan`, `amr_1/lidar_link`, map origin, Nav2 Jazzy plugin/parameter 이름은 통합 환경에서 재확인이 필요하다.

### 이태규 개인 실습 자료에서 확인할 수 있는 것

`m0920-ridgeback-nav2-navigation-test-v1.md`에는 저장소 밖 `~/test_amr`에서 다음을 확인했다고 기록돼 있다.

- Isaac Sim 5.1 병원 환경의 Ridgeback UR5 dummy x/y/yaw 구동
- `/scan`, `/odom`, `/tf`, `/cmd_vel`, `/clock` 연결
- holonomic DWB 설정과 RViz Nav2 Goal 주행
- 병원 occupancy map과 예시 station 좌표
- Action Graph `Ridgeback_Scan`, `Ridgeback_TF_Odom`, `Velocity_Controller`

이 기록은 통합 후보의 출처이지만, 원본 map·USD·launch·로그·커밋 해시가 이 저장소에 없어 현재 main의
L3 통과 증거로 승격할 수는 없다.

### 로컬 브랜치 비교

- `taegyu/navigation-test-v1`: 현재 `origin/main`에 없는 고유 navigation 커밋이 없다.
- `taegyu/m0617-pick-place-tests`: 현재 `origin/main`에 없는 고유 navigation 커밋이 없다.
- `codex/hospital-nav-integration`의 costmap clear 변경은 PR #482로 이미 main에 병합됐다.

## 검사

2026-09-22에 `origin/main` `1409647` 기준으로 다음을 실행했다.

```text
PYTHONPATH=src/rokey_p3_navigation:src/rokey_p3_interfaces \
python3 -m pytest -q -p no:cacheprovider src/rokey_p3_navigation/test
```

결과는 `280 passed, 34 skipped`였다. checkout이 colcon 빌드되지 않아 ROS 생성 인터페이스,
`tf2_ros`, `nav2_msgs`가 필요한 노드/L2 시험은 건너뛰었다. Isaac L3는 실행하지 않았다.

## 의견·가설

기존 `fleet_node.py`, `base_driver_node.py`, reset/cancel/epoch 로직을 개인 실습 코드로 교체하는 방식은
회귀 위험이 크다. 최신 main을 기준으로 다음 산출물만 작은 단위로 이식하는 편이 안전하다.

1. 병원 occupancy map과 생성 조건
2. 실제 병원 좌표의 zones 파일
3. Isaac의 namespaced scan 및 lidar TF
4. 병원용 routes 또는 topology/manifest
5. 현재 fleet의 `GoToZone` 계약을 유지한 topology 경유 실행
6. 적재 상태 footprint, 문 폭, 도킹 공차, AMCL 신선도 실측값
7. 같은 커밋·map·scene을 식별할 수 있는 L3 실행 기록

## 제안 통합 순서

1. 최신 `main`에서 navigation 통합 브랜치를 만든다.
2. `~/test_amr` 원본의 파일 목록, Git 상태, map/scene 해시와 실행 환경을 보존한다.
3. 기존 코드와 인터페이스 이름을 바꾸지 않고 map·scan·TF만 연결하는 첫 PR을 만든다.
4. 병원 zones와 주문 목적지 네 개의 일치 여부를 별도 PR에서 검증한다.
5. topology를 fleet에 연결하는 변경은 경유 중 취소·reset·전체 timeout L2와 함께 제출한다.
6. colcon build/test 뒤 Isaac L3에서 lifecycle, TF, scan, 주행, 도착, reset/costmap을 확인한다.

## 결정할 질문

- `~/test_amr`의 병원 map과 USD를 저장소에 직접 넣을 수 있는 라이선스·용량·출처 조건을 충족하는가?
- map 원점과 `hospital-v2` 합성 좌표계가 같은가?
- Isaac가 `/amr_1/scan`과 `amr_1/lidar_link`를 직접 내도록 바꿀지 adapter를 둘지?
- 병원 경로는 우선 `routes`로 통합할지, `hospital_topology.yaml`을 바로 fleet에 연결할지?
- 이동 베이스 포함 합성 stage의 담당과 L3 실행 장비·시간은 누구에게 배정할지?
- DockingState 활성화 전에 `amcl_max_age_s`와 도킹 공차를 어떤 protocol로 측정할지?
