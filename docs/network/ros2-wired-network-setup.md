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

조원 4명이 주소 2개를 나눠 쓴다. **같은 주소를 배정받은 두 사람이 동시에 연결하지 않도록 확인할 것**
(같은 IP 가 둘이면 ARP 충돌로 양쪽 다 통신이 끊긴다).

IP 는 노트북의 네트워크 설정에 들어가는 값이지 케이블에 붙어 있는 것이 아니다.
어느 케이블을 꽂든 같은 스위치의 같은 브로드캐스트 도메인이므로, 케이블을 나눠 쓰는 것만으로는 충돌이 막히지 않는다.
예를 들어 `.3` 을 배정받은 두 사람이 남은 케이블을 한 가닥씩 잡으면 그대로 충돌한다.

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

ROS 2 토픽이 무선이나 가상 인터페이스(Tailscale, Docker 등)로 새지 않고 유선 스위치망으로만 오가도록 인터페이스를 제한한다.
`ip addr show` 에 `tailscale0`, `docker0` 같은 어댑터가 보인다면 이 설정이 특히 중요하다 —
화이트리스트가 없으면 참가자가 그 주소들까지 광고해서 상대가 닿지 않는 경로로 연결을 시도한다.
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
| Tailscale·Docker 켠 뒤로 안 됨 | `tailscale0`, `docker0` 등 가상 인터페이스가 잡힌 상태. 화이트리스트 XML 이 실제로 로드됐는지 `echo $FASTRTPS_DEFAULT_PROFILES_FILE` 로 확인 |
| 아까는 됐는데 새 터미널에서 안 됨 | 환경 변수를 `~/.bashrc` 에 넣지 않음 |
| 간헐적으로 노드가 안 보임 | ephemeral 포트 충돌 (4번 항목 적용) |
| 유선 연결 후 인터넷 끊김 | IPv4 에 Gateway 입력했거나 "only for resources on its network" 미체크 |
| `/opt/ros/jazzy/setup.bash: No such file` | 해당 PC 의 ROS 2 배포판이 다름. 전 PC 배포판이 같아야 한다 |

---

## 부록: 이 설정을 왜 하는가

### 목적

여러 대의 PC 를 **하나의 ROS 2 시스템처럼** 동작하게 만드는 것이다.
Isaac Sim 을 돌리는 GPU PC 와 개인 노트북에서 띄운 노드가 같은 토픽을 주고받아야 하는데,
그러려면 모든 장비가 같은 네트워크 위에서 서로를 발견할 수 있어야 한다.
위 1~7번은 그 조건을 만드는 절차다.

### ROS 2 에는 마스터가 없다

ROS 1 은 `roscore` 가 중앙 등록소 역할을 해서, 모든 노드가 `ROS_MASTER_URI` 로 한 곳을 바라봤다.
ROS 2 는 그게 없다. 대신 DDS 가 **분산 디스커버리**를 한다 —
노드가 뜨면 네트워크에 "나 여기 있다"를 멀티캐스트로 뿌리고, 그걸 받은 다른 노드가 직접 연결을 맺는다.

여기서 두 가지가 따라 나온다.

- 설정 파일에 상대 PC 의 주소를 적을 곳이 없다. **같은 네트워크에 있고 도메인 ID 가 같으면 자동으로 붙는다.**
- 반대로, 격리해 주는 장치도 없다. 옆 조가 같은 망에 같은 도메인 ID 로 들어오면 그쪽 토픽이 그대로 섞인다.

`ROS_DOMAIN_ID` 가 조별로 배정되는 이유가 이것이다. 도메인 ID 는 DDS 가 쓰는 UDP 포트 번호를 결정하고
(`7400 + 250 × 도메인 ID` 부터), 번호가 다르면 애초에 서로의 패킷을 듣지 않는다.
**팀 내에서 한 명이라도 값이 다르면 그 사람만 아무것도 안 보인다.**

### 왜 굳이 유선인가

무선으로도 원리상 되지만, 실제로는 잘 깨진다.

- DDS 디스커버리는 멀티캐스트에 의존하는데, Wi-Fi 에서 멀티캐스트는 가장 낮은 전송률로 나가고 재전송이 없다.
  패킷이 조용히 사라져서 "노드가 떴다 사라졌다" 하는 증상이 나온다.
- 교육장 AP 는 클라이언트 간 통신을 막아두는 경우가 많다. 그러면 ping 도 안 된다.
- Isaac Sim 의 카메라·포인트클라우드 토픽은 수십~수백 Mbps 를 쉽게 넘긴다. 공용 AP 로는 감당이 안 되고,
  같은 AP 를 쓰는 다른 조까지 느려진다.

그래서 **ROS 트래픽은 유선 스위치, 인터넷은 무선**으로 역할을 나눈다.
스위치는 외부와 연결되지 않은 폐쇄망이라 다른 조 트래픽이 섞일 일도 없다.

### 각 단계가 막는 것

| 단계 | 없으면 생기는 일 |
| --- | --- |
| 고정 IP (`10.10.0.X/24`) | DHCP 서버가 없는 폐쇄망이라 주소를 못 받는다. 링크로컬(`169.254.x.x`)로 떨어져 서로 다른 대역이 된다 |
| Gateway 비우기 + "only for resources on its network" | 유선이 기본 경로를 가져가는데 그 너머에 인터넷이 없어서 웹·apt 가 전부 죽는다 |
| `ufw disable` | DDS 는 동적 UDP 포트를 쓴다. 방화벽이 인바운드를 막으면 ping 은 되는데 토픽만 안 온다 |
| ephemeral 포트 조정 | 도메인 115 의 포트(36150~)를 다른 프로그램이 먼저 점유하면 그 PC 만 간헐적으로 디스커버리에 실패한다 |
| FastDDS 화이트리스트 | 참가자가 유선·무선 주소를 **둘 다** 광고한다. 상대가 닿지 않는 무선 주소로 연결을 시도하다 타임아웃을 기다려 디스커버리가 느려지거나 실패한다 |
| `~/.bashrc` 에 기록 | 터미널을 새로 열 때마다 설정이 사라진다. `ros2 launch` 를 여러 터미널에서 띄우는 순간 일부만 통신된다 |
| 전 PC 동일 배포판 | Humble 과 Jazzy 는 DDS 버전과 메시지 정의가 달라 서로 붙지 않는다 |

### 이걸 알아야 하는 이유

프로젝트 중 가장 자주 만나는 장애가 **"노드는 떴는데 토픽이 안 온다"** 이고,
그 원인의 대부분은 코드가 아니라 이 문서의 네트워크 계층에 있다.
원인을 모르면 멀쩡한 콜백 함수를 몇 시간씩 들여다보게 된다.

증상을 계층으로 나눠서 접근하면 빠르다.

1. **케이블·IP 계층** — `ip addr show` 로 내 주소 확인 → 상대에게 `ping`.
   여기서 막히면 ROS 문제가 아니다.
2. **도메인·방화벽 계층** — `echo $ROS_DOMAIN_ID` 로 팀원과 값 대조, `sudo ufw status` 확인.
   ping 은 되는데 `ros2 node list` 에 상대가 안 보이면 대개 여기다.
3. **DDS 설정 계층** — `echo $FASTRTPS_DEFAULT_PROFILES_FILE` 로 프로파일이 실제로 적용됐는지,
   화이트리스트에 내 IP 가 있는지 확인.
4. **ROS 계층** — 여기까지 통과했는데 안 되면 그제야 토픽 이름, QoS, 메시지 타입을 본다.

1~3 을 건너뛰고 4 부터 보는 것이 시간을 가장 많이 잡아먹는다.

### 시연 전 체크리스트

각자 자기 PC 에서 아래를 실행하고 결과를 맞춰본다.

```bash
ip addr show | grep 10.10.0     # 내 IP 가 배정표와 같은가
ping -c 3 10.10.0.1             # 공용 PC 에 닿는가
sudo ufw status                 # inactive 인가
echo $ROS_DOMAIN_ID             # 팀 전원 같은 값인가
echo $FASTRTPS_DEFAULT_PROFILES_FILE
ros2 node list                  # 팀원 노드가 보이는가
```

마지막 줄에서 팀원 노드가 보이면 준비 완료다.
