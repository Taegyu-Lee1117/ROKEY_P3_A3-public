# P3 실행 환경과 장비 역할

**장비는 6대, 동시에 유선에 붙는 장비는 4대, 상시 실행 역할의 권장 목표는 마스터 2대다.**
이 세 가지를 구분한다. 이 문서는 설계 제안이며 실제 호스트의 설정을 변경하거나 검증했다는 기록이 아니다.
계획에 나온 CPU·GPU 사용량과 네트워크 성능은 실측 전까지 가정으로 취급한다.

- [장비 인벤토리](host-inventory.md) — 확인된 사실, 미확인 값, 주소 제안
- [ROS 2 유선망 구성](ros2-wired-network.md) — IP, 방화벽, DDS, 통신 검증
- [Tailscale 설정](tailscale.md) — 원격 접속과 진단
- [워크스페이스 배치](../process/workspace-layout.md) — 개발·실행 공간

## 확인된 제약과 제안

사용자가 확인한 구성은 **마스터 PC 2대 + 팀원 PC 4대가 Tailscale로 연결**되어 있고,
물리적 유선 연결은 동시에 4대이며 1·2번 포트는 마스터가 상시 점유한다는 것이다.
스위치 모델, 링크 속도, 개인 PC 사양, 실제 IP, 담당자는 아직 이 문서에서 확인하지 않았다.
이전 문서에 있던 이름·장비 모델·주소는 현장 인벤토리 확인 없이 확정값으로 재사용하지 않는다.

```mermaid
flowchart TB
    D1["dev01"] -. "Tailscale: SSH·로그" .-> M1["master01: 시뮬레이터 후보"]
    D2["dev02"] -.-> M1
    D3["dev03"] -.-> M2["master02: 런타임 후보"]
    D4["dev04"] -.-> M2
    M1 --- P1["유선 포트 1: 고정"]
    M2 --- P2["유선 포트 2: 고정"]
    P1 --- SW["동시 유선 연결 4대"]
    P2 --- SW
    SW --- P3["포트 3: 팀원 PC 교대"]
    SW --- P4["포트 4: 팀원 PC 교대"]
```

그림의 Tailscale 선은 예시 접속 경로다. 실제 접근 가능 대상은 tailnet 접근 정책으로 결정한다.
팀원이 자기 PC에서 개발하는 것과 그 PC가 시연 중 필수 노드를 실행하는 것은 별개다.

## 권장 배치: 성능을 측정한 뒤 확정

| 논리 호스트 | 권장 역할 | 확정 조건 |
| --- | --- | --- |
| `master01` | Isaac Sim, 씬·물리·센서, ROS 2 Bridge, 시뮬레이션 `/clock` | 대상 씬에서 GPU·VRAM·RAM, RTF, 센서 발행률 측정 |
| `master02` | 비전 추론, 제어·Nav2·오케스트레이터, 메트릭 수집 | 전체 런타임을 함께 실행했을 때 자원·지연 목표 충족 |
| `dev01`~`dev04` | 코드·테스트·리뷰, 원격 로그 확인, 필요한 때 유선 통합 실험 | 개인 PC가 빠져도 정식 시연이 재현되는 배포 구성 확보 |

마스터를 분리하면 자원 경합을 줄일 수 있다는 것이 **설계 가설**이다. 특정 GPU가 항상 포화되거나,
분리가 유일한 해법이거나, 모든 제어 노드가 CPU만으로 충분하다고 단정하지 않는다.
학습·합성 데이터 생성은 평가 실행과 분리된 시간대에 배치해 결과 비교 조건을 유지한다.
Isaac Sim 요구 사양과 공식 벤치마크는 출발점이며 우리 씬의 성능 결과를 대신하지 않는다.
([NVIDIA 요구 사양](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/requirements.html),
[5.1 벤치마크](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/reference_material/benchmarks.html))

현재 계획의 "마스터 2대 + 제어 담당 개인 PC + Nav2 담당 개인 PC" 배치는 **전환 단계의 실험 배치**로 남긴다.
먼저 그 구성의 기준 실행을 기록하고, 제어·Nav2를 하나씩 `master02`로 옮겨 동일 시나리오를 비교한다.
자원이나 성능 기준을 못 맞추면 원래 배치로 되돌리고 증거와 대안을 ADR로 검토한다.
새 배치가 검증될 때까지 개인 PC 의존성이 제거되었다고 표현하지 않는다.

## 네트워크를 용도별로 구분

| 경로 | 기본 용도 | 검증할 것 |
| --- | --- | --- |
| 유선 실험망 | DDS discovery, 토픽·서비스·액션, 센서 데이터 | 실제 인터페이스·주소, 링크 속도, 손실·처리량, DDS 설정 적용 |
| 인터넷 연결 | GitHub, 패키지·에셋 다운로드 | 실제 기본 경로; Wi-Fi 사용 여부는 현장 확인 |
| Tailscale | SSH, 배포 지원, 로그·증거 파일 전송 | 접속 권한, direct/relay 경로, 필요 전송량 |

Tailscale은 인터넷 연결 위의 오버레이이므로 별도 물리 NIC가 필요한 것은 아니다.
기본 실험망에서 DDS를 유선으로 제한하는 이유는 경로와 부하를 일정하게 만들기 위해서다.
"무선이면 실패한다", "Tailscale은 항상 느리다"는 측정 결과가 아니다.
Tailscale을 같은 LAN의 multicast망으로 가정해서도 안 된다.
([Tailscale 네트워크 계층 설명](https://tailscale.com/docs/concepts/tailscale-osi))

Fast DDS의 인터페이스 제한은 **설정을 읽은 해당 프로세스**에만 적용된다.
파일이 존재하는 것만으로 모든 ROS·컨테이너·Isaac 프로세스가 보호되는 것은 아니다.
실행 환경과 프로파일 해시를 기록하고 유선·비유선 인터페이스에서 트래픽을 확인한다.

## 버전과 시간도 실행 조건이다

기존 계획의 후보 조합은 Ubuntu 24.04 + ROS 2 Jazzy + Isaac Sim 5.1이다.
NVIDIA 5.1 문서에서 Ubuntu 24.04의 Jazzy를 권장하지만, Isaac 내부 Python은 **3.11**,
기본 Jazzy 외부 노드는 **3.12**다. 표준 메시지는 DDS로 통신할 수 있다.
Isaac 안에서 사용하는 custom interface/package는 Isaac용 빌드도 필요하다.
따라서 외부 ROS 셸을 무조건 Isaac 실행 셸에 상속하지 않는다.
([Isaac Sim 5.1 ROS 설치](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/install_ros.html))

실행마다 OS·커널, GPU 드라이버, Isaac 정확한 버전, ROS/RMW·DDS 패키지 버전,
Git SHA, 설정·씬·모델 해시와 실제 호스트 배치를 [evidence 실행 기록](../../evidence/README.md)에 남긴다.
"Jazzy 최신"은 고정 버전이 아니다. 의도한 배포 설정과 관측된 환경값을 구분하고,
호스트별 운영 설정은 [config/local](../../config/local/README.md)의 경계를 따른다.

시뮬레이션의 시간 기준은 Isaac의 `/clock`과 관련 노드의 `use_sim_time=true`로 맞춘다.
센서 timestamp 설정, reset 때 시간이 되돌아가는지, `/clock` 발행자 수도 확인한다.
([Isaac Sim 5.1 Clock](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/ros2_tutorials/tutorial_ros2_clock.html))
호스트 로그 비교를 위해 OS 시간 동기화 상태도 별도로 기록한다.
성능 보고에서 시뮬레이션 시간, 실제 경과 시간, 센서 timestamp를 섞지 않는다.

## 마스터의 에이전트 역할

마스터에 붙은 에이전트는 정해진 Git SHA 배포 지원, 실행·중지·롤백,
수치·로그 수집과 근거가 붙은 진단을 맡는다. 코드 수정과 설계 변경은 클라우드 에이전트가 PR로 제안한다.
진단에서도 관측과 가설을 구분하고, 현장 임시 설정을 자동으로 새 기준으로 승격하지 않는다.
관련 작업 흐름은 [개발 프로세스](../process/development-process.md)를 따른다.

## 설정 완료의 기준

단순한 ping이나 `ros2 node list` 성공은 전체 준비 완료를 뜻하지 않는다.
같은 호스트·호스트 사이의 pub/sub, 실제 서비스·액션, QoS, `/clock`·TF,
목표 센서 부하에서의 지연·손실·RTF를 단계적으로 확인한다.
성공·실패 로그에 실행 조건을 붙여 다음 PR에서 같은 조건으로 비교할 수 있게 한다.

공식 자료 확인일: **2026-09-15**. 링크의 제품 버전과 현장 설치 버전이 다르면 해당 절차를 다시 검증한다.
