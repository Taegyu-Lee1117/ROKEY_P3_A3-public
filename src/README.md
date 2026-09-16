# src

ROS 2 패키지를 두는 colcon 워크스페이스의 소스 디렉토리다.
저장소 루트에서 `colcon build` 를 실행하면 여기 있는 패키지를 빌드한다.

```bash
colcon build --symlink-install
source install/setup.bash
```

`build/`, `install/`, `log/` 는 빌드 산출물이라 추적하지 않는다.

## 패키지 만들기

```bash
cd src
ros2 pkg create --build-type ament_python <패키지명>
```

## 현재 패키지

| 패키지 | 내용 | 담당 |
| --- | --- | --- |
| [`rokey_p3_description`](rokey_p3_description/README.md) | Isaac Sim USD 씬과 자산 | simulation |
| [`rokey_p3_interfaces`](rokey_p3_interfaces/README.md) | 메시지·서비스·액션 초안. 공용 | orchestration |
| [`rokey_p3_orchestrator`](rokey_p3_orchestrator/README.md) | 요청·배차·조제기 재고·종료 상태·메트릭 | orchestration |
| [`rokey_p3_bringup`](rokey_p3_bringup/README.md) | 기동 조합(launch). 공용 | orchestration |
| [`rokey_p3_manipulation`](rokey_p3_manipulation/README.md) | M0609 보충, UR5 픽·플레이스 | manipulation |
| [`rokey_p3_perception`](rokey_p3_perception/README.md) | 봉투 YOLO·QR, 사람 인식 기록 | manipulation |
| [`rokey_p3_navigation`](rokey_p3_navigation/README.md) | 맵·Nav2·keepout·도킹·대기 열 | navigation |

`rokey_p3_description` 을 뺀 여섯은 뼈대다. 노드는 로그만 남기고, 순수 로직 한 조각과 L1 테스트만 들어 있다.
담당과 공용 패키지 변경 절차는 [Git 가이드](../docs/process/git-start-guide.md#병렬-작업에서-충돌-줄이기).

역할이 다르면 패키지를 나눈다. 인터페이스(msg/srv)는 별도 패키지로 두어야
다른 패키지에서 순환 의존 없이 참조할 수 있다.

런치 파일·설정·모델 파일은 **패키지 안에 두고 install 로 share 에 설치한다.**
설치하지 않으면 `ros2 launch` 가 찾지 못한다 — 파일이 `src/` 에 있어도 마찬가지다.
실행 시점에는 `get_package_share_directory()` 로 경로를 얻는다.

## 여기 두지 않는 것

| 대상 | 위치 |
| --- | --- |
| Isaac Sim standalone 스크립트 | [`sim/`](../sim/README.md) — Isaac 의 `python.sh` 로 실행되므로 colcon 빌드 대상과 섞지 않는다 |
| 강사 배포 자료 | [`docs/reference/tutor/`](../docs/reference/tutor/README.md) |
| 정리 전 메모·초안 | [`inbox/`](../inbox/README.md) |
