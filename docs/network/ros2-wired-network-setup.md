# ROS 2 유선 폐쇄망 구성 (스위치 + FastDDS 화이트리스트)

교육 자료 "GPU-개인PC—ROS 네트워크 구성 및 설정"을 실제 환경에 맞게 정정한 버전.

## 전제

| 항목 | 값 |
| --- | --- |
| OS | Ubuntu 24.04 |
| ROS 2 | Jazzy |
| RMW | `rmw_fastrtps_cpp` |
| ROS_DOMAIN_ID | 우리 조 배정 `115`~`121` 중 하나 (팀 전원 동일) - 잠정적으로 115를 사용하기로 합의 |
| 유선 대역 | `10.10.0.0/24` (스위치 폐쇄망) - `255.255.255.0`을 CIDR 표기로 쓴 것 |
| 무선 | rokey3 AP (인터넷 전용, ROS 트래픽 없음) |

### 원본 자료 대비 정정 사항

- 원본 헤더의 `WSL2 humble` 은 오기. 실제 환경은 Ubuntu 24.04 + Jazzy 이며 본문 명령의 `jazzy` 경로가 맞다.
  WSL2는 기본 NAT 모드라 `10.10.0.X` 고정 IP를 가질 수 없어 이 절차가 성립하지 않는다.
- `export ROS_DISTRO=...` 는 제거. `setup.bash` 가 자동으로 설정하는 변수라 수동 지정 시 소싱 순서에 따라 rmw 로딩이 꼬인다.
- 원본은 환경 변수를 현재 셸에만 설정한다. `~/.bashrc` 에 기록하지 않으면 새 터미널에서 전부 사라진다.
- FastDDS 화이트리스트는 `10.10.0.1`~`10.10.0.4` 유지. 스위치에 실제로 붙는 장비가 4대뿐이다.
- `mkdir ~/.ros` → `mkdir -p ~/.ros`.
- `ifconfig` 미설치 안내가 원본은 "주소가 맞는지 확인"으로 잘못 적혀 있다. `net-tools` 설치 문제이며 `ip addr show` 로 대체 가능.

## IP 배정

유선 포트가 4개뿐이고 그중 2개를 공용 PC 가 상시 점유한다. 따라서 개인 노트북이 쓸 수 있는 주소는 2개다.

| 장비 | IP |
| --- | --- |
| 공용(마스터) PC 1 | `10.10.0.1` |
| 공용(마스터) PC 2 | `10.10.0.2` |
| 개인 노트북 — 이태규 / 박세준 | `10.10.0.3` |
| 개인 노트북 — 임재범 / 전재환 | `10.10.0.4` |

조원 4명이 슬롯 2개를 나눠 쓴다. 같은 슬롯을 쓰는 두 사람이 동시에 연결하지 않도록 확인할 것
(같은 IP 가 둘이면 ARP 충돌로 양쪽 다 통신이 끊긴다).

Netmask 는 전부 `255.255.255.0`, Gateway 는 **비워둔다** (인터넷은 무선으로 나가야 하므로).

### 물리적 제약

스위치는 TP-Link TL-SG105S-M2, 사용 가능한 유선 포트는 4개다.
공용 PC 2대가 2개를 상시 점유하므로 개인 노트북은 동시에 2대까지만 붙는다.

조원 4명이 동시에 유선으로 붙어야 한다면 8포트 이상(TL-SG108S-M2 등)으로 교체하거나
5포트 스위치를 하나 더 캐스케이드하고, LAN 케이블 2개를 추가로 확보해야 한다
(2.5G 스위치이므로 Cat5e 이상). 그 경우 IP 를 `.5`, `.6` 까지 늘리고
아래 화이트리스트 XML 에도 같은 주소를 추가한다.

## 1. 고정 IP 설정

1. LAN 케이블을 PC와 스위치에 연결한다.
2. Settings → Network → Wired 의 톱니바퀴 아이콘 클릭.
3. IPv4 탭에서 **Manual** 선택.
4. Address / Netmask 를 위 표대로 입력하고 Gateway 는 비워둔다.
5. **"Use this connection only for resources on its network" 를 체크한다.**
   체크하지 않으면 유선이 기본 경로를 잡아채 무선 인터넷이 끊긴다.
6. Apply 후, 유선 연결 토글을 OFF → ON 하여 재적용한다.

확인:

```bash
ip addr show        # net-tools 없이 확인
# 또는
sudo apt install net-tools && ifconfig
```

## 2. 유·무선 분리 검증

둘 다 성공해야 한다.

```bash
# (a) 폐쇄망 - 본인 외 다른 PC 로 ping
ping 10.10.0.3

# (b) 인터넷 - 무선으로 나가는지
ping 8.8.8.8
curl -I https://www.google.com
```

`Destination Host Unreachable` 또는 무응답이면 케이블이 빠졌거나 대역이 다르다.

## 3. 방화벽

물리적으로 ping 이 되어도 방화벽이 DDS 트래픽을 막는다.

```bash
sudo ufw disable
sudo ufw status     # Status: inactive
```

## 4. ephemeral 포트 범위 조정

Linux 기본 ephemeral 포트 범위는 `32768-60999` 이고, ROS 도메인 ID `102`~`214` 의 DDS 포트가 이 구간과 겹친다.
우리 조 배정(`115`~`121`)이 여기 해당하므로, 간헐적 디스커버리 실패를 막으려면 하한을 올린다.
도메인 121이 쓰는 최대 포트가 약 37,900 이므로 40000 이면 충분하다.

```bash
echo 'net.ipv4.ip_local_port_range = 40000 60999' | sudo tee /etc/sysctl.d/99-ros-domain.conf
sudo sysctl --system
cat /proc/sys/net/ipv4/ip_local_port_range   # 40000  60999
```

**스위치에 붙는 전 PC 에 동일하게 적용할 것.**

## 5. FastDDS 유선 전용 설정

ROS 2 토픽이 무선으로 새지 않고 유선 스위치망으로만 오가도록 인터페이스를 제한한다.
화이트리스트는 *자기 PC 의 로컬 인터페이스* 주소만 매칭하므로, 아래 파일을 전 PC 에 그대로 복사해 쓰면 된다.

```bash
mkdir -p ~/.ros
cat > ~/.ros/fastdds_whitelist.xml << 'EOF'
<?xml version="1.0" encoding="UTF-8" ?>
<dds xmlns="http://www.eprosima.com/XMLSchemas/fastRTPS_Profiles">
    <profiles>
        <transport_descriptors>
            <transport_descriptor>
                <transport_id>wired_udp</transport_id>
                <type>UDPv4</type>
                <interfaceWhiteList>
                    <address>127.0.0.1</address>
                    <address>10.10.0.1</address>
                    <address>10.10.0.2</address>
                    <address>10.10.0.3</address>
                    <address>10.10.0.4</address>
                </interfaceWhiteList>
            </transport_descriptor>
        </transport_descriptors>
        <participant profile_name="wired_only" is_default_profile="true">
            <rtps>
                <userTransports>
                    <transport_id>wired_udp</transport_id>
                </userTransports>
                <useBuiltinTransports>false</useBuiltinTransports>
            </rtps>
        </participant>
    </profiles>
</dds>
EOF
```

`127.0.0.1` 은 반드시 포함한다. `useBuiltinTransports=false` 로 공유메모리 전송이 꺼지므로,
같은 PC 안의 노드 간 통신이 localhost UDP 로 이루어진다.

> `interfaceWhiteList` 는 Fast DDS 2.14(Jazzy)에서 아직 동작하지만 deprecated 이며,
> 향후 `<interfaces><allowlist>` 형식으로 옮겨야 한다.

확인:

```bash
ls -l ~/.ros/fastdds_whitelist.xml
```

## 6. 환경 변수 등록

원본과 달리 `~/.bashrc` 에 직접 기록한다. 새 터미널에서도 유지되어야 한다.

```bash
cat >> ~/.bashrc << 'EOF'
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=115
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export FASTRTPS_DEFAULT_PROFILES_FILE=$HOME/.ros/fastdds_whitelist.xml
EOF
source ~/.bashrc
```

확인 후 데몬 재시작:

```bash
echo "ROS_DOMAIN_ID=$ROS_DOMAIN_ID"
echo "RMW_IMPLEMENTATION=$RMW_IMPLEMENTATION"
echo "FASTRTPS_DEFAULT_PROFILES_FILE=$FASTRTPS_DEFAULT_PROFILES_FILE"

ros2 daemon stop && ros2 daemon start
```

## 7. 통신 테스트

같은 PC 안에서 먼저 확인한다.

```bash
# 터미널 A
ros2 run demo_nodes_py talker

# 터미널 B
ros2 run demo_nodes_py listener
```

그다음 PC 간 확인 — 한 대에서 talker, 나머지에서 listener 를 띄운다.
`[INFO] I heard: [Hello World: N]` 이 출력되면 성공.

노드가 보이는지 확인:

```bash
ros2 node list
ros2 topic list
ros2 topic echo /chatter
```

## 트러블슈팅

| 증상 | 원인 |
| --- | --- |
| ping 은 되는데 토픽이 안 옴 | 화이트리스트에 본인 IP 누락 / `ROS_DOMAIN_ID` 불일치 / ufw 활성 |
| 갑자기 양쪽 다 통신 끊김 | `.3`, `.4` 를 두 사람이 동시에 쓰고 있는지 확인 (IP 충돌) |
| 아까는 됐는데 새 터미널에서 안 됨 | 환경 변수를 `~/.bashrc` 에 넣지 않음 |
| 간헐적으로 노드가 안 보임 | ephemeral 포트 충돌 (4번 항목 적용) |
| 유선 연결 후 인터넷 끊김 | IPv4 에 Gateway 입력했거나 "only for resources on its network" 미체크 |
| `/opt/ros/jazzy/setup.bash: No such file` | 해당 PC 의 ROS 2 배포판이 다름. 전 PC 배포판이 같아야 한다 |
