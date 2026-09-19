# 장비 목록과 IP 배정

누가 어느 PC 를 쓰고 어느 주소인지의 **기준 표**. 다른 문서는 이 표를 가리킨다. 바뀌면 여기부터 고친다.

## 장비 6대, 케이블 4개

| 별칭 | 누구 | GitHub | 유선 IP | 유선 슬롯 | 하는 일 |
| --- | --- | --- | --- | --- | --- |
| `master01` (마스터 1) | 공용 | 없음 | `10.10.0.1` | 포트 1 상시 | Isaac Sim 씬·물리·센서, `/clock` |
| `master02` (마스터 2) | 공용 | 없음 | `10.10.0.2` | 포트 2 상시 | YOLO 추론, 오케스트레이터, 메트릭 |
| `dev01` | 임재범 | [@jaebeom](https://github.com/jaebeom) | `10.10.0.11` | 포트 3·4 교대 | 개발 |
| `dev02` | 전제환 | [@JeonJehwan](https://github.com/JeonJehwan) | `10.10.0.12` | 포트 3·4 교대 | 개발 |
| `dev03` | 이태규 | [@Taegyu-Lee1117](https://github.com/Taegyu-Lee1117) | `10.10.0.13` | 포트 3·4 교대 | 개발 |
| `dev04` | 박세준 | [@parksejun12](https://github.com/parksejun12) | `10.10.0.14` | 포트 3·4 교대 | 개발 |

<img width="672" height="422" alt="image" src="https://github.com/user-attachments/assets/bc517f1a-0bfd-46ae-a2b8-e24af85ad3be" />

- 스위치: TP-Link TL-SG105S-M2 (5포트, 2.5G). 케이블 4개. 마스터가 2개를 상시 점유하므로 **개인 노트북은 동시에 2대**.
- Tailscale: 6대 모두 연결. 주소는 `100.x.x.x` 로 자동 배정되며 유선 IP 와 무관하다. `tailscale status` 로 확인.
- 별칭(`master01`, `dev01`)은 실행 기록(`evidence/runs/`)에서 장비를 가리키는 ID 다. 사람 이름 대신 쓴다.
- GitHub handle 은 PR 리뷰 요청과 이슈 배정에 쓴다. `inbox/personal/` 의 디렉토리 이름은 이 handle 을
  소문자로 쓴 것이다([이름 규칙](../process/naming.md)이 디렉토리를 소문자로 정한다).
- 전화번호와 개인 이메일은 저장소에 두지 않는다. 팀 Notion 페이지에 있다.

## 주소는 케이블이 아니라 PC 에 붙는다

케이블은 4개지만 주소는 6개를 다 예약한다. 두 대가 같은 IP 로 동시에 붙으면 ARP 충돌로 둘 다 끊기기 때문에
주소를 나눠 쓰지 않는다. 케이블만 교대한다.

9/14 까지는 개인 노트북이 `.3`(이태규/박세준), `.4`(임재범/전제환)를 둘씩 나눠 썼다.
**아직 `.3`/`.4` 로 설정된 PC 는 위 표의 자기 주소로 바꾼다.** 절차는 [유선망 문서 1번](ros2-wired-network.md#1-고정-ip-설정).

## 첫날에 채울 것

각 PC 에서 아래를 실행해 결과를 이 표 아래에 붙인다. 실측 전까지 사양 칸은 비워 둔다.

| 별칭 | OS / 커널 | CPU / RAM | GPU / VRAM / 드라이버 | Isaac | ROS·RMW | 확인일 |
| --- | --- | --- | --- | --- | --- | --- |
| `master01` (`IsaacSim14`) | Ubuntu 24.04.4 / 6.14.0-27-generic | 24 코어 / 62G | RTX 5080 Laptop / 16303 MiB / 580.173.02 | 5.1.0-rc.19+release.26219.9c81211b | Jazzy(`/opt/ros/jazzy`) / `rmw_fastrtps_cpp` | 2026-09-20 (맥마클) |
| `master02` (`IsaacSim07`) | Ubuntu 24.04.4 / 6.14.0-27 | 24 코어 / 62G / NVMe 937G | RTX 5080 Laptop / 16303 MiB / 580.173.02 | 5.1.0-rc.19+release.26219 (홈 디렉토리 `isaacsim/VERSION`) | Jazzy / `rmw_fastrtps_cpp` | 2026-09-17 (마클2) |
| `dev01` (`romanty-LOQ-15AHP10`, Lenovo LOQ 15AHP10) | Ubuntu 26.04.1 LTS / 커널 미확인 | AMD Ryzen 7 250 / 16 GiB / 512 GB | Radeon 780M 내장 (NVIDIA 없음) | 해당 없음 | 미확인 — **26.04 라 Jazzy 설치 가능 여부 확인 필요** | 2026-09-15 |
| `dev02` | | | | | | |
| `dev03` | | | | | | |
| `dev04` | | | | | | |

```bash
hostnamectl; uname -r
lscpu | grep 'Model name'; free -h | head -2
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
ip -br addr; sysctl net.ipv4.ip_local_port_range
printenv ROS_DISTRO RMW_IMPLEMENTATION ROS_DOMAIN_ID
tailscale version
```

GPU 가 없는 노트북은 `nvidia-smi` 가 실패하는 게 정상이다. 그대로 "없음"이라고 적는다.
`dev01` 은 설정 → 정보 화면 기준이며 커널·ROS 는 위 명령으로 다시 채운다.
마스터는 Ubuntu 24.04 인데 노트북이 26.04 면 ROS 2 Jazzy 공식 패키지(24.04 용)가 안 잡힐 수 있다. `ls /opt/ros` 로 확인하고 없으면 24.04 Docker 또는 듀얼부팅을 검토한다.
로그인 이메일, 키, 토큰은 표에 넣지 않는다.

## 마스터 9/17 실측

위 표의 `master02` 줄과, 아래 `master01` 9/17 칸은 그날 각 마스터의 관측 세션(마클1 은 `master01`, 마클2 는 `master02`)이 확인한 값이다.
`master01` 표 줄의 지금 값은 9/20 재확인이다(아래 「`master01` 9/20 재확인」).
기록 세션은 마스터에서 직접 확인하지 않았다. "미확인" 칸은 그날 명령을 돌리지 않은 것이다.

두 대 공통:

| 항목 | 값 |
| --- | --- |
| `ROS_DOMAIN_ID` | `115` |
| `RMW_IMPLEMENTATION` | `rmw_fastrtps_cpp` |
| `FASTRTPS_DEFAULT_PROFILES_FILE` | 홈 디렉토리 `.ros/fastdds_whitelist.xml`, `.bashrc` 에서 설정 |
| 방화벽 | ufw `ENABLED=no` |

`master01`:

| 항목 | 값 |
| --- | --- |
| 유선 | `10.10.0.1`, 인터페이스 `enp131s0` |
| Isaac (9/17) | 빌드 번호는 그날 미확인. GUI 창 제목은 Isaac Sim Full 5.1.0 |

`master02`:

| 항목 | 값 |
| --- | --- |
| 유선 | `10.10.0.2` |
| tmux | 3.4. 9/17 재범 설치 |
| ultralytics·`nvcc` | 둘 다 없음(9/17). 설치 요청은 9/18 스크럼 안건 |
| unattended-upgrades | 활성. `Automatic-Reboot` 줄은 모두 주석이다 |

`dev02`-`dev04` 는 아직 비어 있다.

## `master01` 9/20 재확인

기록 세션은 master01 에서 직접 확인하지 않았다.
값은 master01 관측 세션(맥마클)이 읽기·조회 명령으로 얻은 결과다.
출처는 슬롯 이슈 #240 댓글, 작전 세션이 전한 맥마클 보고, 그리고 9/20 08:53 에 master01 관측 세션이 읽기 명령으로 보낸 값이다.

| 항목 | 값 |
| --- | --- |
| 커널 | `6.14.0-27-generic` |
| CPU / RAM | 24 코어 / 62G |
| GPU / VRAM / 드라이버 | RTX 5080 Laptop / 16303 MiB / 580.173.02 |
| Isaac | 5.1.0-rc.19+release.26219.9c81211b |
| ROS 2 | Jazzy, `/opt/ros/jazzy` |
| tmux | **없음**(9/20 02시). 설치는 재범 결정 대기 |
| `tools/demo_v2.sh up` | tmux 가 없어 지금은 이 스크립트로 띄우지 못한다 |
| release 워크트리 | 9/20 02시 기준 **없었다**. 그날 처음 만든다([배포 runbook](../runbooks/deployment.md)). 08:53 에는 셋이다: `release/20260920-419b20b`(실습10), `-2c68b73`(실습11 ①-③), `-13a2dfd`(실습11 ④ 진단) |
| 유선 밖 인터페이스 | `wlp128s20f3` `172.18.0.61/24`, `tailscale0` `100.77.227.62`. Tailscale 1.102.4 |
| `net.ipv4.ip_local_port_range` | `32768 60999` |
| `ROS_DISTRO` | 비대화형 셸에서 비어 있다. `/opt/ros/jazzy` 는 있다. runbook 은 명령마다 `source` 하므로 실행에는 영향이 없다고 본다(관측 세션 판단, 미확인) |
| ufw | 미확인. `sudo -n ufw status` 가 비밀번호를 요구해 돌리지 않았다(sudo 는 재범). 위 두 대 공통 표의 `ENABLED=no` 는 9/17 값이다 |
| 개발 클론 | `/home/rokey/Dev/cobot3_ws/ROKEY_P3_A3`, `main` `462b143`(#206 머지 커밋), 08:53 기준 `origin/main` 보다 210 커밋 뒤. fetch 만 하고 merge 하지 않았다. **이 클론에서 빌드·실행하면 옛 코드다** |
| 저장소에 없는 파일 | 개발 클론 워킹트리에 untracked 로 `sim/Collected_hospital_custome/`, `sim/standalone/hospital_main.py`·`README_hospital.md`·`conveyor_config.example.json`·`test_conveyor_routes.py`, `sim/standalone/p3sim/hospital_assets.py`·`hospital_scene.py`·`sorter.py`, `src/m0609/` 가 있다. 병원 씬 작업의 잔여물로 보인다(관측 세션 가설). 작성자와 처리 방침은 해당 레인(세준·Simu) 결정 |

## 삼성 PC (웹 세션, 9/17)

프론트·백엔드 세션이 쓰는 PC 다. 값은 그 세션들의 보고를 작전 세션이 전달한 것이고, 기록 세션은 확인하지 않았다.
위 장비 표의 별칭·유선 IP 는 아직 없다.

| 항목 | 값 |
| --- | --- |
| 호스트명 | `rokey-550XBE-350XBE` |
| Python | 3.12.3 |
| ROS 2 | Jazzy 있음 |
| GitHub | 이 PC 의 키가 등록되지 않았다. 재범 등록 대기 |

## `master02` 공유 사용 관측 (9/17)

- 관측(작전 세션 전달, 기록 세션 미확인): 16:11-16:29 에 우리 팀이 띄우지 않은 M0617 Isaac 프로세스가 몇 분 간격으로 다시 떴다.
- 추정: 같은 PC 를 쓰는 다른 사용자다. 누구인지는 확인하지 않았다.
- 판단: 우리 스택을 띄우기 전에 다른 Isaac 이 떠 있는지 본다. 떠 있으면 띄우지 않는다([보충 장면 runbook](../runbooks/master02-m0609-refill-stage.md)). 시간 창을 나눌지는 재범 결정 대기다.
