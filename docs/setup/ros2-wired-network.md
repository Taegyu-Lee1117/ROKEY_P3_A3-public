# ROS 2 유선 실험망 구성

상태: **현장 적용 전 검증 절차**. 기존 교육 자료의 고정 IP·DDS 설정 예시는 유지하되,
전역 방화벽 해제, 일괄 sysctl 수정, 사람별 공유 IP를 기본 절차에서 제외했다.
이 문서의 명령은 Linux/Ubuntu 현장 호스트용이며 이 PR에서 실행하지 않았다.

## 전제와 변경 기록

| 항목 | 초기 후보 / 확인 상태 |
| --- | --- |
| OS / ROS | Ubuntu 24.04 / Jazzy, 호스트별 설치 버전 미확인 |
| Isaac Sim | 계획의 5.1, 정확한 설치·패치 버전 미확인 |
| RMW | 기존 후보 `rmw_fastrtps_cpp`, 실제 DDS 버전 확인 필요 |
| Domain ID | 기존 잠정 합의 `115`; 배정 범위 `115`~`121`는 담당자 재확인 |
| 유선 대역 | 기존 후보 `10.10.0.0/24`, 현장 경로 중복 확인 필요 |
| 물리 연결 | 포트 1·2 마스터 상시, 포트 3·4 팀원 PC 교대 |

ROS 2의 "마스터 PC"는 팀의 장비 별칭이다. ROS 1 `roscore`와 같은 등록 서버를 의미하지 않는다.
동일 domain ID만으로 통신 성공이나 접근 통제가 보장되지 않는다. 도메인 ID는 논리적 분리이며 인증 수단이 아니다.

변경 전 현재 IP·route, 방화벽 규칙, DDS 파일·환경, 커널 포트 설정을 기록한다.
한 번에 한 계층만 변경하고 전후 결과를 같은 실행 기록에 남긴다.
WSL2·컨테이너는 별도 네트워크 구성이 필요하며 네이티브 Ubuntu 절차를 그대로 적용했다고 보지 않는다.

## 1. 고정 IP와 기본 경로

주소는 [호스트 인벤토리](host-inventory.md)의 현장 확인된 배정을 따른다.
동시 유선 슬롯이 2개인 개인 PC 4대에도 각자 고유 IP를 예약한다.
다음은 기존 대역을 유지하기로 한 경우의 Ubuntu GUI 절차다.

1. 케이블 연결 후 `ip -br addr`로 실제 유선 NIC를 확인한다.
2. Settings → Network → Wired → IPv4에서 Manual을 선택한다.
3. 자기 호스트 주소와 `/24` 또는 `255.255.255.0`을 입력한다.
4. 인터넷에 연결되지 않은 실험망은 gateway·DNS를 비운다.
5. 해당 UI에 있으면 "Use this connection only for resources on its network"를 선택한다.
6. 연결을 재적용하고 아래 결과를 확인한다. 원격 연결을 끊을 수 있는 재설정은 현장 복구 경로를 확보한다.

```bash
ip -br addr
ip route
ip route get 10.10.0.1  # 자기 주소가 아닌 유선 peer로 변경
ip route get 1.1.1.1   # 인터넷 연결 쪽 NIC인지 확인
ping -c 3 10.10.0.1    # 자기 주소가 아닌 peer로 변경
curl -I https://github.com
```

유선 기본 경로가 생기는지는 NetworkManager 설정에 따라 다르므로 위 출력으로 판단한다.
ICMP 무응답은 주소·링크·라우팅·필터링 중 하나의 증상이지 케이블 장애의 확정 진단이 아니다.

## 2. 방화벽은 범위를 제한해서 확인

```bash
sudo ufw status verbose
sudo ufw status numbered
```

UFW 활성 여부만으로 DDS 허용 여부를 판정하지 않는다. 실제 규칙·인터페이스·패킷을 확인한다.
호스트에 적용된 다른 방화벽과 컨테이너 규칙도 있을 수 있다.
유선망의 초기 통신 검증에 규칙이 필요하면 아래처럼 **유선 NIC와 송신 대역**으로 한정한 규칙을 먼저 검토한다.

```bash
P3_WIRED_IF=enp4s0  # 예시: 반드시 이 호스트에서 확인한 NIC 이름으로 바꾼다
sudo ufw --dry-run allow in on "$P3_WIRED_IF" from 10.10.0.0/24 to any proto udp
```

`--dry-run`은 적용하지 않는다. 기존 규칙, 실제 대역, 원격 SSH 유지 여부를 검토한 뒤
필요한 현장 변경에서만 `--dry-run`을 제거한다. 위 예시는 해당 NIC·대역의 전체 UDP를 허용하므로
domain과 participant 범위가 정해지면 계산된 포트 범위로 더 좁힌다. 별도 outgoing 제한이 있으면 송신도 확인한다.
등록한 규칙과 번호를 기록해 필요 시 해당 규칙만 되돌린다. 전역 `ufw disable`은 기본 해결책으로 쓰지 않는다.
([Ubuntu UFW 공식 문서](https://documentation.ubuntu.com/server/how-to/security/firewalls/index.html))

## 3. Domain 115와 ephemeral 포트

기본 DDS 포트 계산은 다음과 같다. `D`는 domain ID, `P`는 0부터 시작하는 participant ID다.

| 용도 | 계산식 | D=115, P=0 |
| --- | --- | --- |
| discovery multicast | `7400 + 250×D` | `36150` |
| user multicast | `7401 + 250×D` | `36151` |
| discovery unicast | `7410 + 250×D + 2×P` | `36160` |
| user unicast | `7411 + 250×D + 2×P` | `36161` |

일반적인 Linux ephemeral 범위 `32768–60999`와 겹친다. 겹침은 **충돌 가능성**이며
간헐적 discovery 실패의 원인이 확정됐다는 뜻은 아니다. 현재 호스트에서 먼저 읽는다.

```bash
sysctl net.ipv4.ip_local_port_range
sysctl net.ipv4.ip_local_reserved_ports
ss -uapn
```

기본 계산에서 participant는 호스트의 ROS node 개수와 동일하다고 가정하지 않는다.
composed node, 여러 ROS context, daemon과 실행 프로세스를 함께 확인한다.
P=119의 마지막 포트는 domain 115에서 `36399`, domain 121에서 `37899`다.
P=120부터는 다음 domain의 포트와 겹칠 수 있다.
([ROS 2 Jazzy 공식 포트 계산 원문](https://raw.githubusercontent.com/ros2/ros2_documentation/jazzy/source/Concepts/Intermediate/About-Domain-ID.rst))

팀 배정 변경이 가능하면 충돌 없는 낮은 domain을 협의하는 것이 한 선택지다.
115를 유지해야 하면 필요한 포트 범위와 실제 커널 설정을 바탕으로 예약 포트 또는 ephemeral 범위 조정을 검토한다.
기존 예약 값을 덮어쓰지 않으며, 변경 이유·전후 값·롤백 방법을 기록한다.
이전 문서의 `40000 60999` 일괄 적용은 participant 범위와 다른 서비스 영향을 검토하지 않아 기본값에서 제거했다.

## 4. Fast DDS의 유선 인터페이스 제한

`interfaceWhiteList`는 **로컬 송수신 인터페이스 목록**이다. 상대 호스트의 접속 허용 목록이나 인증 규칙이 아니다.
각 PC에 자기 유선 주소만 넣으면 다른 PC 주소가 바뀌어도 이 로컬 목록을 수정할 필요는 없다.
아래는 `master01=10.10.0.1`일 때의 기본 UDP 프로파일 예시다.
다른 호스트는 `10.10.0.1`을 자신의 확인된 유선 주소로 바꾼다.

```bash
mkdir -p ~/.ros
cat > ~/.ros/fastdds_whitelist.xml <<'XML'
<?xml version="1.0" encoding="UTF-8" ?>
<profiles xmlns="http://www.eprosima.com/XMLSchemas/fastRTPS_Profiles">
  <transport_descriptors>
    <transport_descriptor>
      <transport_id>p3_wired_udp</transport_id>
      <type>UDPv4</type>
      <interfaceWhiteList>
        <address>127.0.0.1</address>
        <address>10.10.0.1</address>
      </interfaceWhiteList>
    </transport_descriptor>
  </transport_descriptors>
  <participant profile_name="p3_wired" is_default_profile="true">
    <rtps>
      <userTransports><transport_id>p3_wired_udp</transport_id></userTransports>
      <useBuiltinTransports>false</useBuiltinTransports>
    </rtps>
  </participant>
</profiles>
XML
sha256sum ~/.ros/fastdds_whitelist.xml
```

loopback은 같은 호스트의 UDP 통신 확인에 사용한다.
이 예시는 builtin transport를 끄므로 builtin shared-memory transport도 사용하지 않는다.
따라서 성능 최적화가 끝난 프로파일이 아니다. 같은 호스트의 대용량 전송 병목이 확인되면
공유 메모리를 포함한 프로파일을 별도 비교하고 설정 해시를 구분한다.
`interfaceWhiteList`는 Fast DDS 2.14.5 공식 문서에 지원 기능으로 설명되어 있다.
Jazzy라는 이름만으로 실제 DDS 버전을 단정하거나 다른 버전의 XML 문법을 섞지 않는다.
([Fast DDS 2.14.5 인터페이스 설정](https://fast-dds.docs.eprosima.com/en/v2.14.5/fastdds/transport/whitelist.html))

## 5. 실행 셸과 discovery 설정

아래는 **외부 ROS 노드의 유선 통합 테스트용 셸** 예시다.
설정을 바꾼 뒤에는 기존 프로세스를 종료하고 같은 환경으로 다시 실행한다.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=115
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export FASTRTPS_DEFAULT_PROFILES_FILE="$HOME/.ros/fastdds_whitelist.xml"
unset ROS_LOCALHOST_ONLY ROS_STATIC_PEERS ROS_DISCOVERY_SERVER
export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET

printenv ROS_DISTRO ROS_DOMAIN_ID RMW_IMPLEMENTATION FASTRTPS_DEFAULT_PROFILES_FILE ROS_AUTOMATIC_DISCOVERY_RANGE
sha256sum "$FASTRTPS_DEFAULT_PROFILES_FILE"
ros2 daemon stop
ros2 daemon start
```

`SUBNET`은 DDS middleware에서 multicast로 발견 가능한 범위를 사용한다.
멀티캐스트를 쓰지 않는 대안으로 Jazzy의 `LOCALHOST` + `ROS_STATIC_PEERS` 또는
Fast DDS Discovery Server가 있으나, 주소·프로파일·운영 방식이 달라진다.
초기에는 한 방식만 검증하고, 바꿀 때 Isaac의 bundled RMW에서도 지원·동작하는지 확인한다.
([Jazzy discovery 설정 원문](https://raw.githubusercontent.com/ros2/ros2_documentation/jazzy/source/Tutorials/Advanced/Improved-Dynamic-Discovery.rst))

Isaac Sim 5.1은 내부 ROS/Python 환경이 다르다. **위의 `/opt/ros/jazzy/setup.bash`를 source한 셸에서
무조건 Isaac을 실행하지 않는다.** 네이티브 ROS가 자동 source되지 않는 깨끗한 환경에서
NVIDIA의 내부 Jazzy 라이브러리 경로 절차를 따른다. `bash --norc`만으로는 상속된 환경 변수가 없어지지 않는다.
Domain/RMW/프로파일 경로는 Isaac 실행 프로세스에도 명시하고 Bridge·ROS2 Context 설정을 확인한다.
GUI·tmux·서비스·컨테이너는 `~/.bashrc`를 읽는지 다르므로 셸 파일의 존재를 적용 증거로 삼지 않는다.
([Isaac Sim 5.1 설치·환경 설정](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/install_ros.html))

## 6. 통신을 단계별로 검증

같은 PC에서 시작한 뒤 두 마스터 사이, 유선에 연결한 개인 PC 순서로 확인한다.
각 터미널에 5번 환경이 적용되어 있어야 한다.

```bash
# 터미널 A
ros2 run demo_nodes_cpp talker
# 터미널 B
ros2 run demo_nodes_cpp listener
```

```bash
ros2 node list
ros2 topic list -t
ros2 topic info /chatter --verbose
ros2 topic echo /chatter
```

1. 송신·수신 양방향과 재시작 후 재발견을 확인한다. 메시지 수·기간·중단 여부를 기록한다.
2. 실제 사용하는 서비스·액션도 각각 호출해 본다. 토픽 성공이 모든 DDS 동작의 성공을 뜻하지 않는다.
3. Isaac의 `/clock` 수신, 단일 발행자, 관련 노드의 `use_sim_time`, TF timestamp와 reset 동작을 확인한다.
4. 최소 센서에서 목표 센서 부하로 올리며 QoS, topic 도착률·대역폭, RTF, GPU·VRAM을 측정한다.
   `ros2 topic hz` 결과는 수신 측 관측값이며 센서 설정 주기 자체의 증거가 아니다.
5. 프로파일이 실제 유선만 사용했는지 packet capture로 확인한다. 예: 유선·무선·`tailscale0`에서
   DDS 헤더의 `RTPS` signature와 주소·포트를 비교한다. 포트 번호만으로 Tailscale 외부 암호화 패킷을
   ROS 유출로 판정하지 않는다. 원본 캡처는 접근 제한된 증거로 보관한다.

## 트러블슈팅: 원인 후보와 확인 증거

| 증상 | 확인할 후보 / 다음 관측 |
| --- | --- |
| ping 실패 | 링크·주소 중복·대역·route·ICMP 필터링; `ip -br addr`, `ip route`, 상대 호스트 상태 |
| ping 성공, 노드 안 보임 | domain, discovery 방식, 프로파일 실제 적용, UDP 규칙, DDS 오류 로그 |
| 노드는 보임, 데이터 없음 | 토픽·타입·QoS 호환, 송신 상태, 데이터 경로·MTU·부하 |
| 간헐적 discovery 실패 | 포트 점유, 프로세스 재시작, 손실·리소스 부족 등; 실패 시각과 패킷·로그 대조 |
| 유선 재연결 후 장애 | 중복 IP, NIC 주소 변경, 오래된 프로파일·daemon·참가자 상태 |
| `/clock`은 옴, TF 오류 | `use_sim_time`, 센서 timestamp, reset·시간 점프, clock 발행자 중복 |
| 새 터미널에서만 실패 | 환경과 파일 해시 비교; shell startup·서비스 환경 차이 |

Humble과 Jazzy는 교차 버전 통신을 무조건 불가능하다고 단정하지 않는다.
P3는 검증 범위를 줄이기 위해 합의한 Jazzy·메시지 버전을 맞추며 예외는 별도 시험한다.

공식 자료 확인일: **2026-09-15**. 현장 검증일: **미확인**.
