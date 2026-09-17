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
| `master01` | | | | | | |
| `master02` | | | | | | |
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
