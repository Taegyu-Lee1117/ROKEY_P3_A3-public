# Tailscale 접속과 운영 경계

사용자 설명상 마스터 2대와 팀원 PC 4대는 이미 Tailscale로 연결되어 있다.
**기존 연결을 먼저 확인**하고, 아래 설치 절차는 신규 장비에만 적용한다.
장비 수와 동시 유선 포트 수는 [인벤토리](host-inventory.md)에서 구분한다.

## 접속 주체와 권한

같은 로그인 계정을 공유해야 연결되는 것은 아니다. 팀원 각자를 tailnet에 초대하고
접근 정책으로 마스터 접속을 허용하는 구성을 권장한다. 외부 사용자에게 특정 장비를 공유하는 기능도 있다.
팀이 바뀌면 이전 사용자·장비 접근권을 현장 관리자와 확인한다.
([Tailscale 장비 공유](https://tailscale.com/docs/features/sharing))

Tailscale IP는 자동 배정되며 유선 `10.10.0.x`와 별개다.
`master01` 등의 이름은 논리 별칭이므로 실제 MagicDNS 이름이 등록·해결되는지 확인한다.
아래의 `rokey`도 예시이며 실제 허용된 호스트 계정을 사용한다.

## 현재 연결 확인

```bash
tailscale version
tailscale status
tailscale ip -4
tailscale ping master01  # 실제 peer 이름으로 변경
tailscale netcheck
```

`tailscale status`에서 상대가 보이는 것, `tailscale ping` 성공, SSH 로그인 성공은 서로 다른 검증이다.
`direct`, `relay`, `peer-relay`를 기록하고 측정 시각을 남긴다. 경로는 실행 중에도 바뀔 수 있다.
Tailscale이 항상 느리거나 대역폭이 항상 부족하다고 단정하지 않는다. direct와 relay는 경로 특성이 다르다.
([Tailscale 연결 방식](https://tailscale.com/docs/reference/connection-types))

출력을 공유할 때 로그인 이메일·실제 운영 주소 등은 필요한 범위만 공개한다.
인증 URL·auth key·토큰은 Git 저장소나 에이전트 보고서에 복사하지 않는다.

## 신규 Linux 장비 설치

인터넷 연결을 확인한 후 [공식 Linux 설치 지침](https://tailscale.com/docs/install/linux)의
호스트 OS에 맞는 절차를 따른다. 공식 설치 스크립트를 쓰는 경우:

```bash
curl -fsSL https://tailscale.com/install.sh -o /tmp/p3-tailscale-install.sh
less /tmp/p3-tailscale-install.sh
sh /tmp/p3-tailscale-install.sh
sudo tailscale up
```

표시된 URL을 사용자가 브라우저에서 열어 팀의 tailnet에 로그인한다.
기존 장비를 등록 해제·재인증할 필요가 없는지 먼저 확인한다.

## SSH 방식 선택

두 방식 중 현재 구성에 맞는 것을 사용한다.

| 방식 | 인증과 확인 사항 |
| --- | --- |
| 일반 OpenSSH over Tailscale | 기존 sshd·호스트 계정·SSH 키/정책 사용; tailnet의 네트워크 접근 허용 필요 |
| Tailscale SSH | 목적지의 SSH 기능 활성화, TCP 22 네트워크 허용, 별도의 SSH 정책·허용 호스트 사용자 필요 |

Tailscale SSH를 새로 켜는 **Linux 목적지에서만** 다음을 사용한다.
기존 Tailscale 주소의 SSH 세션에 영향을 줄 수 있으므로 현장 콘솔 등 복구 경로에서 전환한다.

```bash
sudo tailscale set --ssh
```

Tailscale SSH는 사용자 SSH 키 전달을 대신하지만 정책에 따라 브라우저 재인증(check mode)을 요구할 수 있다.
"`--ssh`를 켜면 누구나 비밀번호·확인 없이 들어간다"는 설명은 맞지 않는다.
공용 마스터는 필요 시 관리된 tag를 부여하고 팀원·허용 Unix 계정에 좁힌 정책을 검토한다.
`--operator`는 로컬 사용자의 Tailscale 조작 권한 설정이므로 단순 접속에 꼭 필요한 옵션이 아니다.
([Tailscale SSH](https://tailscale.com/docs/features/tailscale-ssh),
[Tailscale CLI](https://tailscale.com/kb/1080/cli))

```bash
ssh rokey@master01  # 실제 계정과 MagicDNS 이름으로 변경
hostname
exit
```

장비 연결, SSH 방식, 허용 계정, 읽기/배포 권한은 서로 구분해 기록한다.
마스터 에이전트의 업무는 배포 지원과 진단·수치 수집이며 원격 접근이 코드 수정 권한을 자동으로 의미하지 않는다.

## 긴 실행은 tmux에서 유지

호스트에 tmux가 준비되어 있으면 SSH 세션 종료와 실험 프로세스를 분리할 수 있다.

```bash
ssh rokey@master01
tmux new -s p3-observe
# 검증된 실행 명령을 사용하고 실행 ID·Git SHA·설정·로그 위치를 기록
# Ctrl+B, D: detach
```

다시 붙을 때:

```bash
ssh rokey@master01
tmux attach -t p3-observe
```

tmux는 재부팅 후 복구, 프로세스 건강 상태, 배포 버전 일치를 보장하지 않는다.
이미 실행 중인 동일 역할의 프로세스가 있는지 확인한 뒤 실행한다.

## ROS 2 데이터 경로

P3 기본 구성에서 Tailscale은 SSH·배포 지원·로그 전송에 사용하고 DDS는 유선 실험망을 사용한다.
Tailscale은 Layer 3 오버레이이므로 LAN broadcast/multicast discovery가 그대로 확장된다고 가정하지 않는다.
원격 DDS가 필요해지면 unicast discovery, 실제 지연·손실·처리량, 접근 정책을 별도 실험·ADR로 검증한다.
([Tailscale과 OSI 계층](https://tailscale.com/docs/concepts/tailscale-osi))

[Fast DDS 프로파일](ros2-wired-network.md)은 이를 읽은 프로세스에만 적용된다.
`tailscale0`가 존재하거나 XML 파일이 있다는 사실만으로 DDS 경로 분리가 검증되지는 않는다.
GUI 영상 스트리밍이 필요하면 Isaac 버전·클라이언트·포트·접근 정책과 성능을 별도 확인한다.

## 접속 장애와 종료

| 증상 | 확인 |
| --- | --- |
| peer가 안 보임 | 로그인 tailnet, 장비 online·승인·키 만료, 접근 정책 |
| ping 성공, SSH 실패 | 일반 SSH/Tailscale SSH 방식, 목적지 SSH 활성화·정책·Unix 계정 |
| 갑자기 느려짐 | `tailscale ping/status/netcheck`, direct↔relay 변화, 현장 인터넷·호스트 부하 |
| 이름만 실패 | 실제 MagicDNS 이름·설정 확인, `tailscale status` 주소로 비교 |

로컬 또는 대체 접근 경로가 있는 상태에서만 필요 시 연결을 끈다.

```bash
sudo tailscale down  # 현재 원격 접속이 끊길 수 있음
sudo tailscale up    # 로컬에서 기존 설정 확인 후 재접속
```

공식 자료 확인일: **2026-09-15**. 개별 호스트·tailnet 정책 검증: **미실시**.
